"""Small intent-classification model — Personal Life AI Agent (v3).

TF-IDF-weighted Multinomial Naive Bayes, PURE PYTHON STDLIB ONLY
(math, json, re, os). No NumPy, no pip installs: this module must run
inside the shipped app on a plain Python 3.12 install.

What it is: an intent ROUTER. It takes a chat message and returns the
most likely intent label (the same intent names handle_chat() in
ai_engine.py already uses). It does NOT generate text, answer questions,
or look anything up — the rule engine in ai_engine.py still does all
the real work. The coordinator should call classify() only when the
rule engine finds no match (or with low confidence), and use the
result only when confidence >= 0.55.

It is NOT the 7B fine-tuned model (see training/finetune_lora.py):
that remains a documented GPU-only step. This is a small, honestly
labelled local classifier trained on ~700 hand-written template
examples (see data/small_model_training.jsonl).

Usage:
    from small_model import classify, load
    label, confidence = classify("ঢাকা বিশ্ববিদ্যালয় কোথায়?")
    # -> ("place", 0.93)

The model file (data/small_model.json) is loaded lazily and cached.
If it is missing or unreadable, load() returns False and classify()
returns (None, 0.0) instead of raising, so the app keeps working on
the rule engine alone.
"""
import json
import math
import os
import re

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(_BASE_DIR, "data", "small_model.json")

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
# Bengali words, Latin words, numbers (Bengali digits normalised first).
_TOKEN_RE = re.compile(r"[\u0980-\u09FF]+|[a-z]+|[0-9]+")

_MODEL = None       # parsed model dict, or False when unavailable
_MODEL_LOADED = False


def tokenize(text):
    """Split a message into unigram + bigram features.

    Handles Bengali script, English (lowercased) and Banglish (Roman
    Bengali, treated as ordinary Latin words). Bengali digits are
    normalised to ASCII so '৫০০' and '500' are the same token.
    Bigrams (joined with '_') help separate e.g. 'total expense'
    from 'add expense' and 'remind me' from 'my reminders'.
    """
    if not text:
        return []
    text = text.translate(_BN_DIGITS).lower()
    toks = _TOKEN_RE.findall(text)
    if not toks:
        return []
    feats = list(toks)
    for a, b in zip(toks, toks[1:]):
        feats.append(a + "_" + b)
    return feats


def load():
    """Load (and cache) the model file. Returns True on success."""
    global _MODEL, _MODEL_LOADED
    if _MODEL_LOADED:
        return _MODEL is not None
    _MODEL_LOADED = True
    try:
        with open(MODEL_PATH, "r", encoding="utf-8") as f:
            model = json.load(f)
        # sanity-check the shape before trusting it
        if not isinstance(model, dict) or "vocab" not in model \
                or "log_likelihood" not in model or "labels" not in model:
            _MODEL = None
            return False
        _MODEL = model
        return True
    except (OSError, ValueError):
        _MODEL = None
        return False


def _log_probs(text):
    """Return {label: log-probability} or None when no model / no tokens."""
    if not load():
        return None
    feats = tokenize(text)
    if not feats:
        return None
    vocab = _MODEL["vocab"]
    idf = _MODEL.get("idf", {})
    labels = _MODEL["labels"]
    log_prior = _MODEL["log_prior"]
    log_likelihood = _MODEL["log_likelihood"]
    # term frequency weighted by idf (same weighting as training)
    tf = {}
    for tok in feats:
        if tok in vocab:
            tf[tok] = tf.get(tok, 0) + 1
    if not tf:
        return None
    scores = {}
    for label in labels:
        ll = log_likelihood[label]
        s = log_prior[label]
        for tok, count in tf.items():
            w = count * idf.get(tok, 1.0)
            s += w * ll[vocab[tok]]
        scores[label] = s
    return scores


def classify(text):
    """Classify a message. Returns (label, confidence).

    label is one of the ai_engine.py intent names, or None when the
    model is unavailable / the text has no known tokens.
    confidence is a 0..1 float: the softmax probability of the top
    label over all labels.
    """
    scores = _log_probs(text)
    if not scores:
        return (None, 0.0)
    best = max(scores, key=scores.get)
    # softmax (numerically stable via max subtraction)
    top = scores[best]
    denom = sum(math.exp(v - top) for v in scores.values())
    confidence = 1.0 / denom if denom > 0 else 0.0
    return (best, confidence)


def model_info():
    """Small dict describing the loaded model (for diagnostics)."""
    if not load():
        return {"loaded": False}
    return {
        "loaded": True,
        "labels": _MODEL["labels"],
        "vocab_size": len(_MODEL["vocab"]),
        "alpha": _MODEL.get("alpha"),
        "trained_on": _MODEL.get("trained_on"),
        "test_accuracy": _MODEL.get("test_accuracy"),
    }


if __name__ == "__main__":
    # Smoke test: 5 sample messages across BN / EN / Banglish.
    samples = [
        "ঢাকা বিশ্ববিদ্যালয় কোথায়?",          # BN -> place
        "What is the weather in Dhaka?",       # EN -> weather
        "kal sokal 9tay amake oshudh khawa mone koriye dio",  # Banglish -> reminder_create
        "Spent 500 taka on food today",        # EN -> expense_add
        "অনুবাদ করো: আমি ভালো আছি",            # BN -> translate
    ]
    print("small_model smoke test (model loaded: %s)" % load())
    for msg in samples:
        label, conf = classify(msg)
        print("  %-55s -> %-16s %.3f" % (msg, label, conf))
