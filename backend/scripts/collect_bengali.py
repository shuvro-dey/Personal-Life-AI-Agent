#!/usr/bin/env python3
"""collect_bengali.py — collect Bengali text from free open sources.

Sources (all free, no API key, no login):
  1. Bengali Wikipedia  (bn.wikipedia.org, MediaWiki API) — CC BY-SA 4.0
     (raw wikitext via prop=revisions, stripped locally; see clean_common)
  2. Bengali Wikisource (bn.wikisource.org, MediaWiki API) — CC BY-SA 4.0
     for the wiki text; individual works are public domain / CC as marked.
     (rendered HTML via action=parse, tags stripped locally)
  3. Project Gutenberg Bengali public-domain books, found through the
     Gutendex catalogue (gutendex.com) and downloaded from gutenberg.org
     — public domain (US). BEST EFFORT: from this machine Gutenberg is
     currently unreachable (gutenberg.org returns HTTP 503 and Gutendex
     times out); when it fails the script logs the failure and continues
     with Wikipedia + Wikisource instead of crashing.

Rules: zero cost, no third-party AI API, no pre-made datasets, PII
redacted, exact + near-dup removal, chunks of 512–2048 estimated
tokens (see clean_common.py for the honest token approximation).

Usage:
    python3 collect_bengali.py --limit 50
    python3 collect_bengali.py --limit 200 --out ../data/bn_full.jsonl
    python3 collect_bengali.py --limit 10 --dry-run
    python3 collect_bengali.py --limit 50 --append   # grow an existing file
"""

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from clean_common import (  # noqa: E402
    Deduper,
    bengali_ratio,
    clean_text,
    fetch_json,
    fetch_text,
    looks_assamese,
    make_records,
    wikimedia_random_extracts,
    write_jsonl,
)

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.normpath(os.path.join(HERE, "..", "data", "sample", "bn_sample.jsonl"))

WIKI_LICENSE = "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/)"
GUTENBERG_LICENSE = "Public domain (Project Gutenberg, US)"


def gutenberg_bengali_books(max_books, sleep=1.0):
    """Find Bengali books via the Gutendex catalogue and download their
    plain-text versions from Project Gutenberg. Returns a list of docs.
    Returns [] (with a printed warning) when Gutenberg is unreachable —
    the caller continues with the Wikimedia sources."""
    docs = []
    catalogue = fetch_json(
        "https://gutendex.com/books?languages=bn&sort=popular",
        timeout=20, retries=1,  # fail fast: Gutenberg is often unreachable; don't stall the run
    )
    if not catalogue:
        print("  [gutenberg] Gutendex catalogue unreachable — skipping Gutenberg "
              "(Wikipedia + Wikisource still collected).")
        return docs
    for book in catalogue.get("results", [])[:max_books]:
        formats = book.get("formats", {})
        txt_url = formats.get("text/plain; charset=utf-8") or formats.get("text/plain")
        if not txt_url:
            continue
        raw = fetch_text(txt_url, timeout=120, retries=2)
        if raw is None:
            print(f"  [gutenberg] download failed: {book.get('title')}")
            continue
        text = strip_gutenberg_boilerplate(raw)
        if len(text.split()) < 500:
            continue
        docs.append(
            {
                "title": book.get("title", ""),
                "text": text,
                "source": "gutenberg",
                "url": txt_url,
                "license": GUTENBERG_LICENSE,
            }
        )
        print(f"  [gutenberg] collected: {book.get('title')} "
              f"({len(text.split())} words)")
        time.sleep(sleep)
    return docs


def strip_gutenberg_boilerplate(text):
    """Remove the standard Project Gutenberg header/footer markers."""
    start_markers = ["*** START OF THE PROJECT GUTENBERG EBOOK",
                     "*** START OF THIS PROJECT GUTENBERG EBOOK"]
    end_markers = ["*** END OF THE PROJECT GUTENBERG EBOOK",
                   "*** END OF THIS PROJECT GUTENBERG EBOOK"]
    lines = text.splitlines()
    start = 0
    for i, line in enumerate(lines):
        if any(m in line for m in start_markers):
            start = i + 1
            break
    end = len(lines)
    for i in range(len(lines) - 1, -1, -1):
        if any(m in lines[i] for m in end_markers):
            end = i
            break
    return "\n".join(lines[start:end])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=50,
                        help="max source documents from each Wikimedia wiki (default 50)")
    parser.add_argument("--out", default=DEFAULT_OUT,
                        help="output JSONL path (default app/data/sample/bn_sample.jsonl)")
    parser.add_argument("--dry-run", action="store_true",
                        help="fetch 2 Wikipedia docs only, print stats, write nothing")
    parser.add_argument("--append", action="store_true",
                        help="append to an existing file, deduping against it")
    parser.add_argument("--sleep", type=float, default=0.5,
                        help="seconds between API requests (default 0.5)")
    parser.add_argument("--gutenberg-books", type=int, default=2,
                        help="max Gutenberg books to try (default 2, 0 to skip)")
    args = parser.parse_args()

    if args.dry_run:
        print("[dry-run] fetching 2 Bengali Wikipedia docs ...")
        docs = wikimedia_random_extracts("bn.wikipedia.org", 2, sleep=args.sleep)
        for d in docs:
            cleaned = clean_text(d["text"])
            print(f"  - {d['title']}: {len(cleaned.split())} words, "
                  f"Bengali ratio {bengali_ratio(cleaned):.2f}")
        print("[dry-run] nothing written. Re-run without --dry-run to collect.")
        return 0

    stats = {"doc_index": 0, "docs_kept": 0}
    deduper = Deduper()
    existing = []
    if args.append and os.path.exists(args.out):
        existing = _load_existing(args.out)
        deduper.preload_file(args.out)
        print(f"[append] loaded {len(existing)} existing records for dedup")

    docs = []
    print("[1/3] Bengali Wikipedia ...")
    for d in wikimedia_random_extracts("bn.wikipedia.org", args.limit, sleep=args.sleep):
        docs.append({**d, "source": "wikipedia",
                     "url": f"https://bn.wikipedia.org/wiki/{d['title'].replace(' ', '_')}",
                     "license": WIKI_LICENSE})
    print(f"      fetched {len(docs)} Wikipedia docs")

    print("[2/3] Bengali Wikisource ...")
    n_before = len(docs)
    for d in wikimedia_random_extracts("bn.wikisource.org", args.limit, sleep=args.sleep):
        docs.append({**d, "source": "wikisource",
                     "url": f"https://bn.wikisource.org/wiki/{d['title'].replace(' ', '_')}",
                     "license": WIKI_LICENSE})
    print(f"      fetched {len(docs) - n_before} Wikisource docs")

    print("[3/3] Project Gutenberg (Bengali) ...")
    if args.gutenberg_books > 0:
        gb = gutenberg_bengali_books(args.gutenberg_books)
        docs.extend(gb)
        print(f"      fetched {len(gb)} Gutenberg books")
    else:
        print("      skipped (--gutenberg-books 0)")

    # Bengali quality gate: keep docs that are mostly Bengali, and drop
    # likely-Assamese text (pilot lesson: the shared Unicode block).
    kept_docs = []
    for d in docs:
        ratio = bengali_ratio(clean_text(d["text"]))
        if d["source"] == "gutenberg":
            kept_docs.append(d)  # Gutenberg language filter already applied
            continue
        if ratio < 0.5:
            stats["drop_low_bengali_ratio"] = stats.get("drop_low_bengali_ratio", 0) + 1
            continue
        if looks_assamese(d["text"]):
            stats["drop_likely_assamese"] = stats.get("drop_likely_assamese", 0) + 1
            continue
        kept_docs.append(d)
    print(f"      kept {len(kept_docs)} docs after Bengali/Assamese gate "
          f"(dropped {len(docs) - len(kept_docs)})")

    records = make_records(kept_docs, "bn", deduper, stats)
    all_records = existing + records if args.append else records

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    write_jsonl(all_records, args.out)

    total_tokens = sum(r["tokens_est"] for r in records)
    print(f"\nWROTE {len(records)} new chunks -> {args.out}")
    print(f"  docs kept: {stats['docs_kept']} | new tokens (est): {total_tokens:,} | "
          f"file size: {os.path.getsize(args.out) / 1024:.0f} KB")
    print(f"  stats: {json.dumps({k: v for k, v in stats.items() if k != 'doc_index'}, sort_keys=True)}")
    print("  Note: tokens are ESTIMATES (words x 1.35); see clean_common.py.")
    return 0


def _load_existing(path):
    records = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


if __name__ == "__main__":
    raise SystemExit(main())
