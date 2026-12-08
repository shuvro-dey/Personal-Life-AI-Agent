"""Build corpus-derived spell-check wordlists — Personal Life AI Agent.

Reads ONLY data the app already collected (no downloads, no invented
words):
  - app/data/sample/bn_sample.jsonl + en_sample.jsonl (Wikipedia chunks)
  - app/data/small_model_training.jsonl (BN/EN/Banglish request templates)
  - app/data/places.json + numbers.json (names, for coverage)

Writes:
  - app/data/wordlist_en.json (sorted list of lowercase a-z words)
  - app/data/wordlist_bn.json (sorted list of Bengali-script words)

Filters: length 2..20, no digits, no single letters. Words are real words
that appear in the collected text; the checker (modules/_common.py
check_text) treats a word as "known" only if it is in one of these lists,
and suggests near-matches with difflib. This is a wordlist spell-checker,
not a full dictionary — rare/proper words may be flagged; the UI must say
so. Re-run after the sample data grows.

Run:  python3 scripts/build_wordlists.py   (from app/)
"""
import json
import os
import re

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read_jsonl(path):
    rows = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    except OSError:
        pass
    return rows


def main():
    en_words, bn_words = set(), set()
    for name in ("bn_sample.jsonl", "en_sample.jsonl"):
        for row in _read_jsonl(os.path.join(APP_DIR, "data", "sample", name)):
            text = row.get("text", "")
            for w in re.findall(r"[a-z]+", text.lower()):
                if 2 <= len(w) <= 20:
                    en_words.add(w)
            for w in re.findall(r"[\u0980-\u09FF]+", text):
                if 2 <= len(w) <= 20:
                    bn_words.add(w)
    for row in _read_jsonl(os.path.join(APP_DIR, "data", "small_model_training.jsonl")):
        text = row.get("text", "")
        for w in re.findall(r"[a-z]+", text.lower()):
            if 2 <= len(w) <= 20:
                en_words.add(w)
        for w in re.findall(r"[\u0980-\u09FF]+", text):
            if 2 <= len(w) <= 20:
                bn_words.add(w)
    # place / service names add real proper nouns (coverage, not invention)
    for fname in ("places.json", "numbers.json"):
        try:
            with open(os.path.join(APP_DIR, "data", fname), "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = None
        if isinstance(data, dict):
            blob = json.dumps(data, ensure_ascii=False)
        elif isinstance(data, list):
            blob = json.dumps(data, ensure_ascii=False)
        else:
            blob = ""
        for w in re.findall(r"[a-z]+", blob.lower()):
            if 2 <= len(w) <= 20:
                en_words.add(w)
        for w in re.findall(r"[\u0980-\u09FF]+", blob):
            if 2 <= len(w) <= 20:
                bn_words.add(w)
    # drop tokens that are clearly fragments of glued-together words
    # (sample data has artefacts like "tagorergora1961" -> long tokens;
    # the 20-char cap already removes most; also drop any token with a digit).
    # NOTE: str.isalpha() is NOT used for Bengali — Bengali vowel signs
    # (e.g. U+09BE) are category Mn, so isalpha() rejects almost every
    # real Bengali word. Filter by script range instead.
    en_words = {w for w in en_words if w.isalpha()}
    bn_words = {w for w in bn_words
                if all("\u0980" <= ch <= "\u09ff" for ch in w)}
    out_en = os.path.join(APP_DIR, "data", "wordlist_en.json")
    out_bn = os.path.join(APP_DIR, "data", "wordlist_bn.json")
    with open(out_en, "w", encoding="utf-8") as f:
        json.dump(sorted(en_words), f, ensure_ascii=False)
    with open(out_bn, "w", encoding="utf-8") as f:
        json.dump(sorted(bn_words), f, ensure_ascii=False)
    print("wordlist_en.json: %d words (%d KB)" % (
        len(en_words), os.path.getsize(out_en) // 1024))
    print("wordlist_bn.json: %d words (%d KB)" % (
        len(bn_words), os.path.getsize(out_bn) // 1024))


if __name__ == "__main__":
    main()
