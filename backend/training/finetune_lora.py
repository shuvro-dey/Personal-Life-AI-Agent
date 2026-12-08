#!/usr/bin/env python3
"""finetune_lora.py — LoRA fine-tune Qwen2.5-7B-Instruct on the collected data.

IMPORTANT — READ FIRST:
  The model is NOT trained yet. This script is the documented Phase 2
  GPU step. The app shipped in Phase 1 runs on the LOCAL rule +
  retrieval engine (app/ai_engine.py) and uses NO trained model.
  Run this script only on a machine with a GPU (see training/README.md).

What it does:
  * Loads the collectors' JSONL (schema: id / doc_id / chunk_id / text /
    source / lang / title / url / license / tokens_est / collected_at).
    Each chunk becomes one continued-pretraining example (domain
    adaptation on Bengali + English open-source text). This is NOT
    instruction tuning — instruction / Q&A data written by Shuvro is a
    later step; do not claim this script produces a chat assistant.
  * Trains a LoRA adapter (PEFT) on Qwen/Qwen2.5-7B-Instruct with
    trl.SFTTrainer. Only the adapter (~0.5–2% of weights) is saved, so
    the output is small and the base model is never modified.
  * Chunks are re-checked with the REAL Qwen tokenizer and truncated
    at --max-seq-len (default 2048), so the collectors' estimated token
    counts never overflow training.

Install first (GPU machine only):
    pip install -r requirements-gpu.txt

Example:
    python3 finetune_lora.py --data ../data/sample/en_sample.jsonl \\
        --output-dir ./runs/qwen2.5-7b-lora-v1 --epochs 2
    python3 finetune_lora.py --data ../data/ --output-dir ./runs/v1 \\
        --load-in-4bit --lora-r 32 --epochs 3
"""

import argparse
import glob
import json
import os
import random

# These imports exist only on the GPU machine (requirements-gpu.txt).
# If they fail, the error message below tells the user exactly what to do
# instead of a bare ImportError traceback.
try:
    import torch
    from datasets import Dataset
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, TrainingArguments
    from trl import SFTTrainer
except ImportError as exc:  # pragma: no cover - GPU-machine-only path
    raise SystemExit(
        "Missing GPU training packages. On the GPU machine run:\n"
        "    pip install -r requirements-gpu.txt\n"
        f"Original error: {exc}"
    ) from exc

DEFAULT_MODEL = "Qwen/Qwen2.5-7B-Instruct"


def load_jsonl(paths):
    """Load one JSONL file or all *.jsonl under a directory. Returns a
    list of dicts in the collectors' schema. Skips malformed lines and
    chunks whose text is empty; keeps source/lang/title for logging."""
    files = []
    for path in paths:
        if os.path.isdir(path):
            files.extend(sorted(glob.glob(os.path.join(path, "*.jsonl"))))
        else:
            files.append(path)
    records = []
    for path in files:
        with open(path, "r", encoding="utf-8") as fh:
            for line_no, line in enumerate(fh, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    print(f"  skip {path}:{line_no}: malformed JSON")
                    continue
                text = (rec.get("text") or "").strip()
                if not text:
                    continue
                records.append(
                    {
                        "text": text,
                        "source": rec.get("source", "?"),
                        "lang": rec.get("lang", "?"),
                        "title": rec.get("title", ""),
                    }
                )
    return records


def build_dataset(records, tokenizer, max_seq_len, seed=42):
    """Tokenise with the real Qwen tokenizer, drop chunks that tokenise
    to fewer than 64 tokens (too short to learn from), truncate the rest
    at max_seq_len. Shuffles with a fixed seed so runs are reproducible."""
    random.Random(seed).shuffle(records)
    texts, kept, dropped_short = [], 0, 0
    for rec in records:
        n = len(tokenizer(rec["text"], add_special_tokens=False)["input_ids"])
        if n < 64:
            dropped_short += 1
            continue
        texts.append(rec["text"][: max_seq_len * 6])  # rough char cap, tokenizer truncates
        kept += 1
    print(f"  dataset: {kept} examples kept, {dropped_short} dropped (<64 real tokens)")
    return Dataset.from_dict({"text": texts})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", nargs="+", required=True,
                        help="JSONL file(s) or directory(ies) from the collectors")
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        help="base model (default Qwen/Qwen2.5-7B-Instruct)")
    parser.add_argument("--output-dir", required=True, help="where to save the LoRA adapter")
    parser.add_argument("--lora-r", type=int, default=16, help="LoRA rank (default 16)")
    parser.add_argument("--lora-alpha", type=int, default=32, help="LoRA alpha (default 32)")
    parser.add_argument("--lora-dropout", type=float, default=0.05)
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--lr", type=float, default=2e-4, help="learning rate (default 2e-4)")
    parser.add_argument("--batch-size", type=int, default=1, help="per-device train batch size")
    parser.add_argument("--grad-accum", type=int, default=16, help="gradient accumulation steps")
    parser.add_argument("--max-seq-len", type=int, default=2048)
    parser.add_argument("--bf16", action="store_true", default=True,
                        help="bf16 mixed precision (default on)")
    parser.add_argument("--no-bf16", dest="bf16", action="store_false")
    parser.add_argument("--gradient-checkpointing", action="store_true", default=True)
    parser.add_argument("--no-gradient-checkpointing", dest="gradient_checkpointing",
                        action="store_false")
    parser.add_argument("--load-in-4bit", action="store_true",
                        help="QLoRA: load base model in 4-bit (bitsandbytes). "
                             "Recommended on a 24 GB card; without it you need ~48 GB+.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--save-steps", type=int, default=200)
    parser.add_argument("--logging-steps", type=int, default=10)
    args = parser.parse_args()

    if not torch.cuda.is_available():
        raise SystemExit(
            "No CUDA GPU found. This script needs a GPU — see training/README.md. "
            "The shipped app does NOT need this script; it runs on the local engine."
        )

    print(f"Loading tokenizer + model: {args.model}")
    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model_kwargs = {
        "torch_dtype": torch.bfloat16 if args.bf16 else torch.float16,
        "trust_remote_code": True,
        "attn_implementation": "sdpa",
    }
    if args.load_in_4bit:
        from transformers import BitsAndBytesConfig

        model_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )
        model_kwargs.pop("torch_dtype", None)

    model = AutoModelForCausalLM.from_pretrained(args.model, **model_kwargs)
    model.config.use_cache = False
    if args.load_in_4bit or args.gradient_checkpointing:
        model = prepare_model_for_kbit_training(
            model, use_gradient_checkpointing=args.gradient_checkpointing
        )

    peft_config = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        lora_dropout=args.lora_dropout,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, peft_config)
    model.print_trainable_parameters()

    print(f"Loading data from: {args.data}")
    records = load_jsonl(args.data)
    if not records:
        raise SystemExit("No usable records found in --data. Check the path.")
    from collections import Counter

    print("  by source:", dict(Counter(r["source"] for r in records)))
    print("  by lang:", dict(Counter(r["lang"] for r in records)))
    dataset = build_dataset(records, tokenizer, args.max_seq_len, seed=args.seed)

    training_args = TrainingArguments(
        output_dir=args.output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_ratio=0.03,
        bf16=args.bf16,
        gradient_checkpointing=args.gradient_checkpointing,
        logging_steps=args.logging_steps,
        save_steps=args.save_steps,
        save_total_limit=3,
        optim="paged_adamw_8bit" if args.load_in_4bit else "adamw_torch",
        report_to=[],
        seed=args.seed,
    )

    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=dataset,
        dataset_text_field="text",
        max_seq_length=args.max_seq_len,
        packing=False,
        tokenizer=tokenizer,
    )
    trainer.train()

    print(f"Saving LoRA adapter + tokenizer to {args.output_dir}")
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    print("Done. The adapter alone is NOT a usable chatbot — see "
          "training/README.md for how it must be evaluated and wired in.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
