"""Train the small intent classifier — Personal Life AI Agent (v3).

TF-IDF-weighted Multinomial Naive Bayes, PURE PYTHON STDLIB ONLY.
No NumPy, no pip installs.

Run from the app/ folder:
    python3 training/train_small_model.py

What it does:
  1. Loads data/small_model_training.jsonl
     ({"text": ..., "label": ..., "lang": "bn"|"en"|"bg"}).
  2. Stratified 80/20 train/test split (seed 42, per label).
  3. Trains TF-IDF-weighted Multinomial Naive Bayes (alpha smoothing).
  4. Evaluates on the held-out split: overall accuracy, per-label
     precision/recall/F1, and a short confusion note on the weakest
     labels. Prints all metrics.
  5. Retrains on ALL examples (the 80/20 model is for measurement
     only) and saves that final model as plain JSON to
     data/small_model.json (vocabulary, idf, log-priors,
     log-likelihoods, labels). The saved file records test_accuracy
     from the 80/20 run plus trained_on_all_data=True, so the
     held-out figure is never mistaken for the shipped model's own
     accuracy. Keeps the file small (vocab is a few hundred features).

The tokeniser is shared with app/small_model.py (the inference
module) so training and inference can never drift apart.
"""
import json
import math
import os
import random
import sys
from collections import Counter, defaultdict

# Make app/ importable (this script lives in app/training/).
APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

try:
    from small_model import tokenize
except ImportError:  # pragma: no cover - fallback if run standalone
    import re as _re
    _BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
    _TOKEN_RE = _re.compile(r"[\u0980-\u09FF]+|[a-z]+|[0-9]+")

    def tokenize(text):
        if not text:
            return []
        toks = _TOKEN_RE.findall(text.translate(_BN_DIGITS).lower())
        feats = list(toks)
        for a, b in zip(toks, toks[1:]):
            feats.append(a + "_" + b)
        return feats

TRAINING_PATH = os.path.join(APP_DIR, "data", "small_model_training.jsonl")
MODEL_PATH = os.path.join(APP_DIR, "data", "small_model.json")
SEED = 42
ALPHA = 0.5  # Laplace-style smoothing (tuned: 1.0 over-smooths on 700 docs)


def load_rows(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def stratified_split(rows, test_frac=0.20, seed=SEED):
    """Per-label shuffle, then 80/20. Returns (train, test)."""
    rng = random.Random(seed)
    by_label = defaultdict(list)
    for r in rows:
        by_label[r["label"]].append(r)
    train, test = [], []
    for label in sorted(by_label):
        items = by_label[label][:]
        rng.shuffle(items)
        n_test = max(1, round(len(items) * test_frac))
        test.extend(items[:n_test])
        train.extend(items[n_test:])
    rng.shuffle(train)
    rng.shuffle(test)
    return train, test


def train(rows):
    """Return (model_dict, vocab, idf)."""
    labels = sorted({r["label"] for r in rows})
    # document frequencies + per-label weighted counts
    doc_freq = Counter()
    label_counts = {lab: Counter() for lab in labels}
    label_totals = {lab: 0.0 for lab in labels}
    label_docs = Counter()
    tokenised = []
    for r in rows:
        feats = tokenize(r["text"])
        tokenised.append((r["label"], feats))
        label_docs[r["label"]] += 1
        for tok in set(feats):
            doc_freq[tok] += 1
    n_docs = len(rows)
    idf = {tok: math.log((n_docs + 1) / (df + 1)) + 1.0
           for tok, df in doc_freq.items()}
    vocab = {tok: i for i, tok in enumerate(sorted(idf))}
    for label, feats in tokenised:
        tf = Counter(feats)
        for tok, count in tf.items():
            w = count * idf[tok]
            label_counts[label][tok] += w
            label_totals[label] += w
    n_vocab = len(vocab)
    log_prior = {lab: math.log(label_docs[lab] / n_docs) for lab in labels}
    log_likelihood = {}
    for lab in labels:
        total = label_totals[lab]
        row = [0.0] * n_vocab
        for tok, idx in vocab.items():
            row[idx] = math.log(
                (label_counts[lab].get(tok, 0.0) + ALPHA)
                / (total + ALPHA * n_vocab))
        log_likelihood[lab] = row
    model = {
        "version": "small-model-v2",
        "kind": "tfidf-multinomial-nb",
        "alpha": ALPHA,
        "labels": labels,
        "vocab": vocab,
        "idf": idf,
        "log_prior": log_prior,
        "log_likelihood": log_likelihood,
        "trained_on": n_docs,
    }
    return model, vocab, idf


def predict(model, text):
    feats = tokenize(text)
    vocab, idf = model["vocab"], model["idf"]
    tf = Counter(t for t in feats if t in vocab)
    if not tf:
        return None, 0.0
    scores = {}
    for lab in model["labels"]:
        ll = model["log_likelihood"][lab]
        s = model["log_prior"][lab]
        for tok, count in tf.items():
            s += count * idf.get(tok, 1.0) * ll[vocab[tok]]
        scores[lab] = s
    best = max(scores, key=scores.get)
    top = scores[best]
    denom = sum(math.exp(v - top) for v in scores.values())
    return best, 1.0 / denom if denom else 0.0


def evaluate(model, test_rows):
    correct = 0
    confusions = Counter()          # (true, predicted) -> count
    per_label = {lab: {"tp": 0, "fp": 0, "fn": 0} for lab in model["labels"]}
    for r in test_rows:
        pred, _conf = predict(model, r["text"])
        true = r["label"]
        if pred == true:
            correct += 1
            per_label[true]["tp"] += 1
        else:
            confusions[(true, pred)] += 1
            if pred in per_label:
                per_label[pred]["fp"] += 1
            per_label[true]["fn"] += 1
    accuracy = correct / len(test_rows) if test_rows else 0.0
    metrics = {}
    for lab, c in per_label.items():
        prec = c["tp"] / (c["tp"] + c["fp"]) if (c["tp"] + c["fp"]) else 0.0
        rec = c["tp"] / (c["tp"] + c["fn"]) if (c["tp"] + c["fn"]) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        metrics[lab] = {"precision": prec, "recall": rec, "f1": f1,
                        "support": c["tp"] + c["fn"]}
    return accuracy, metrics, confusions


def main():
    rows = load_rows(TRAINING_PATH)
    train_rows, test_rows = stratified_split(rows)
    print("training examples: %d (train %d / test %d, seed %d)"
          % (len(rows), len(train_rows), len(test_rows), SEED))
    counts = Counter(r["label"] for r in rows)
    for lab in sorted(counts):
        print("  %-16s %d" % (lab, counts[lab]))

    model, vocab, _idf = train(train_rows)
    accuracy, metrics, confusions = evaluate(model, test_rows)
    # Final shipped model: retrain on 100% of the examples (standard
    # practice — the 80/20 split above is the measurement, not the
    # product). This puts the test split's tokens into the vocabulary,
    # which fixes the pure-OOV (None) cases and measurably helps
    # genuinely new phrasings (audit 2026-12-01: 48-set 36->37/48,
    # 14-set 10->11/14 at alpha 0.5). The held-out accuracy below is
    # the accuracy of the 80/20 recipe, NOT of this shipped model;
    # the shipped model has seen all 750 examples, so its honest
    # generalisation figures are the new-phrasing sets in
    # SMALL_MODEL_REPORT.md §8/§10, not this number.
    final_model, final_vocab, _idf2 = train(rows)
    final_model["test_accuracy"] = round(accuracy, 4)
    final_model["test_size"] = len(test_rows)
    final_model["trained_on_all_data"] = True
    final_model["test_accuracy_note"] = (
        "Held-out 80/20 accuracy of the same training recipe "
        "(seed 42); shipped model retrained on 100% of examples.")
    model = final_model
    vocab = final_vocab

    with open(MODEL_PATH, "w", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False)
    size = os.path.getsize(MODEL_PATH)

    print("\n== held-out test results (%d examples) ==" % len(test_rows))
    print("overall accuracy: %.4f  (%d/%d)"
          % (accuracy, round(accuracy * len(test_rows)), len(test_rows)))
    print("%-16s %8s %8s %8s %8s" % ("label", "prec", "recall", "f1", "support"))
    for lab in sorted(metrics):
        m = metrics[lab]
        print("%-16s %8.3f %8.3f %8.3f %8d"
              % (lab, m["precision"], m["recall"], m["f1"], m["support"]))
    print("\nconfusions (true -> predicted, count):")
    if confusions:
        for (true, pred), n in confusions.most_common(10):
            print("  %-16s -> %-16s %d" % (true, pred, n))
    else:
        print("  none — every held-out example was classified correctly")
    print("\nmodel saved: %s (%.1f KB, vocab %d tokens, trained on %d examples)"
          % (MODEL_PATH, size / 1024, len(vocab), len(rows)))
    print("model file under 2 MB: %s" % (size < 2 * 1024 * 1024))


if __name__ == "__main__":
    main()
