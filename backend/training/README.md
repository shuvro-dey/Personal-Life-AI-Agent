# Training — LoRA fine-tune (Phase 2, GPU only)

## ⚠️ The model is NOT trained yet

This folder contains the **script and instructions** to train the model
later. Nothing in `app/` currently uses a trained model: the shipped
Phase 1 app answers with the **local rule + retrieval engine**
(`app/ai_engine.py`) — Wikipedia / OpenStreetMap / the Bangladesh places
and service-numbers databases, all with no external AI API and no cost.
Running `finetune_lora.py` is a separate, later step on a GPU machine.
Do not tell users the app "uses the fine-tuned model" until the steps
in "After training" below are actually done and verified.

## What the script trains

`finetune_lora.py` does **continued pretraining / domain adaptation**:
each collected JSONL chunk (Bengali + English open-source text) becomes
one training example for Qwen2.5-7B-Instruct with a LoRA adapter. It
does **not** do instruction tuning — the model will not magically learn
to follow instructions, answer questions, or refuse safely from this
data alone. Instruction / Q&A data written by Shuvro (or from the app's
own approved examples) is a later step, and any adapter must pass an
evaluation before it is wired into the app.

## Hardware you need

| Setup | VRAM needed | Notes |
|---|---|---|
| **Recommended: QLoRA (`--load-in-4bit`)** | **~24 GB** (e.g. RTX 3090 / 4090, A10) | Base model in 4-bit NF4 + LoRA. This is the tested path. |
| bf16 LoRA, no quantisation | ~48 GB+ (e.g. A40 / 2× 3090) | Full-precision base weights + optimiser states. Do not try on 24 GB. |

Also: ~30 GB free disk (base model ~15 GB + adapter/checkpoints),
16 GB+ system RAM, and a stable internet connection for the one-time
model download from Hugging Face (the base model is free to download;
downloading it is not "using someone's API" — no API calls are made at
run time, and the weights run locally).

## How long will it take? (honest estimates)

Training speed depends on the card, sequence length and batch size.
Measured rule of thumb for 7B QLoRA on a single RTX 4090, seq 2048:
**~1,500–2,500 tokens/second**. That gives:

| Data | Estimated tokens | Time on 1× RTX 4090, 2 epochs |
|---|---|---|
| Sample files in `app/data/sample/` (~500 chunks) | ~0.7 M | ~10–20 min (smoke test only — far too little to change the model) |
| 10 M tokens | 10 M | ~2–4 h |
| 100 M tokens | 100 M | ~1–1.5 days |
| Full pilot corpus, 234 M tokens | 234 M | ~2.5–4 days |

These are **estimates, not promises**. Measure the real throughput on
your machine from the first 100 logged steps (`it/s` in the log) and
re-calculate before committing to a multi-day run. A sensible plan is:
smoke-test on the sample files first (minutes), then a 10 M-token run,
evaluate, and only then scale up.

## Steps to run

```bash
# 1. On the GPU machine, in this repo:
cd app/training
pip install -r requirements-gpu.txt

# 2. Smoke test on the shipped samples (fast, proves the pipeline works):
python3 finetune_lora.py \
  --data ../data/sample/en_sample.jsonl \
  --output-dir ./runs/smoke-en \
  --epochs 1 --load-in-4bit

# 3. Real run on the full collected corpus (example):
python3 finetune_lora.py \
  --data ../data/bn_full.jsonl ../data/en_full.jsonl \
  --output-dir ./runs/qwen2.5-7b-lora-v1 \
  --epochs 2 --lora-r 16 --lora-alpha 32 --load-in-4bit

# 4. Check the run: loss should fall steadily; a flat or exploding loss
#    means stop, lower --lr (try 1e-4), and check the data first.
```

Useful flags: `--lora-r / --lora-alpha` (adapter size), `--epochs`,
`--lr` (default 2e-4), `--batch-size` + `--grad-accum` (effective
batch = batch-size × grad-accum; default 1 × 16 = 16), `--max-seq-len`
(default 2048), `--no-bf16`, `--save-steps`.

## After training (do NOT skip)

1. **Evaluate before using it.** Compare the base model and the adapter
   on held-out chunks (perplexity) and on a fixed set of Bengali/English
   prompts written by Shuvro. If the adapter is not clearly better, do
   not ship it.
2. **Safety check.** The training text is public web text; the adapter
   can repeat biases or errors from it. Test refusal / "don't know"
   behaviour and the Bangladesh numbers/places rules (never invent a
   phone number or coordinates) before any user sees it.
3. **Wire-in is a separate task.** Loading the adapter in the app needs
   a GPU at run time and a new inference path in `ai_engine.py` — it is
   not done by this script. Until then, the app keeps using the local
   engine and the adapter stays an experiment in `training/runs/`.

## Troubleshooting

- `No CUDA GPU found` — you are on a CPU-only machine (like the dev VM
  this was written on). Training cannot run there; copy the data + this
  folder to the GPU machine.
- `pip` conflict on torch — install torch from the CUDA index first
  (see `requirements-gpu.txt` header), then the rest.
- Out-of-memory — add `--load-in-4bit`, lower `--batch-size` to 1 and
  raise `--grad-accum`, or lower `--max-seq-len` to 1024.
- Loss is `nan` — lower `--lr` to 1e-4 and check the data for a corrupt
  chunk (run the collectors' verification step in `app/data/README.md`).
