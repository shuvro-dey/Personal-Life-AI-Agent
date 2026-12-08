# Data — Personal Life AI Agent (Phase 1 + v2)

Collected from **direct open sources only**. No pre-made datasets, no
paid/third-party AI API, zero cost. The 3.06 GB Bengali pilot
(`workspace/your_files/personal-life-ai-agent-bengali-dataset-direct/`)
is reference only and is **not** copied into this app.

## Sample files shipped in this app (v3, updated 2026-12-01)

| File | Contents | Size | How it was made |
|---|---|---|---|
| `sample/bn_sample.jsonl` | 152 Bengali chunks, 106 docs (Wikipedia + Wikisource) | 2.8 MB | `python3 ../scripts/collect_bengali.py --limit 50 --append` |
| `sample/en_sample.jsonl` | 235 English chunks, 120 docs (Wikipedia + Wikisource) | 1.7 MB | `python3 ../scripts/collect_english.py --limit 50 --append` |

Combined: **387 chunks, 226 docs, ~589,627 estimated tokens, ~4.5 MB.**

v3 re-ran both collectors with `--limit 50 --append` (2026-12-01):
- BN +66 chunks (76 docs kept into records, +103,993 estimated tokens;
  50 Wikipedia + 50 Wikisource fetched, 2 dropped by the Bengali-ratio
  gate, 21 too short, 1 exact duplicate, 1 URL redacted).
- EN +73 chunks (70 docs kept, +110,790 estimated tokens;
  50 Wikipedia + 50 Wikisource fetched, 30 too short, 0 PII hits).
- Gutenberg still returned **0 books in v3** (gutenberg.org HTTP 503
  from this machine — third version in a row; Gutendex catalogue query
  returned HTTP 301; direct text downloads of *Pride and Prejudice* and
  *Frankenstein* failed with 503) — Wikipedia + Wikisource only; no data
  invented to fill the gap.

v3 verification (2026-12-01, counted, not estimated): BN 152 lines /
106 unique titles / tokens_est 513–2048 / total 220,074; EN 235 lines /
120 unique titles / tokens_est 514–2048 / total 369,553. Email grep on
both files: 0 hits. Assamese spot-check: 6/152 BN chunks contain ৰ/ৱ —
all are old-print Bengali Wikisource literature (Bankim Chandra 1870,
Mahabharata, 1941 essays) where the characters are OCR artefacts of
archaic Bengali, not Assamese spam; the >2% gate rule kept them because
the characters are rare inside those chunks. Doc counts are unique
titles — `doc_id` is fetch-index-based, so titles are the reliable
document proxy across runs.

Both are small samples (well under 5 MB together) for pipeline testing
and the fine-tune smoke test — **not** training corpora. A few hundred
chunks cannot change a 7 B model; see `../training/README.md`.

## Sources

| Source | What is collected | Licence | How it is fetched | Notes |
|---|---|---|---|---|
| Bengali Wikipedia (`bn.wikipedia.org`) | Random articles, raw wikitext via MediaWiki API (`prop=revisions`), stripped locally | CC BY-SA 4.0 | `list=random` + batched revisions (10/batch), 0.5 s sleep, project User-Agent | Attribution: keep `title` + `url` fields in every record. TextExtracts API (`prop=extracts`) proved unreliable from this machine (same article: full extract once, empty the next), so wikitext is used instead. |
| English Wikipedia (`en.wikipedia.org`) | Same as above | CC BY-SA 4.0 | Same | Same. |
| Bengali Wikisource (`bn.wikisource.org`) | Random pages, rendered HTML via MediaWiki API (`action=parse`), tags stripped locally | CC BY-SA 4.0 for wiki text; individual works public domain / CC as marked | `list=random` + one parse call per page, 0.5 s sleep | Old-print OCR: old spellings and artefacts are kept as-is, not corrected. Raw wikitext is only a transclusion stub on Wikisource, hence `action=parse`. |
| English Wikisource (`en.wikisource.org`) | Random pages, rendered HTML via `action=parse` (public-domain books/texts) | Public domain or CC BY-SA 4.0 per work (see source page) | Same as Bengali Wikisource | Main public-domain book source in this build. |
| Project Gutenberg (`gutenberg.org`, via Gutendex `gutendex.com`) | Public-domain books, plain text | Public domain (US) | Gutendex catalogue → `text/plain` download; header/footer stripped | **Best effort.** From the dev machine Gutenberg is currently unreachable (gutenberg.org returns HTTP 503, Gutendex times out). The collectors log this and continue with Wikipedia + Wikisource. Re-run later or from another network to include Gutenberg books. No data is ever invented to fill the gap. |

No source is fetched behind a login, and no API key is used anywhere.
All requests carry the project User-Agent and sleep between calls
(default 0.5 s; `--sleep` to raise it). If a source rate-limits us
(HTTP 429), the fetch retries with back-off and then skips that source
— the run still completes with the other sources.

## Record schema (one JSON object per line)

```json
{"id": "bn_wikipedia-00000000-c0", "doc_id": "bn_wikipedia-00000000",
 "chunk_id": 0, "text": "...", "source": "wikipedia", "lang": "bn",
 "title": "...", "url": "https://bn.wikipedia.org/wiki/...",
 "license": "CC BY-SA 4.0 (...)", "tokens_est": 1234,
 "collected_at": "2026-12-01"}
```

Same schema as the earlier Bengali pilot, so pilot tooling and the
fine-tune script (`../training/finetune_lora.py`) can read these files
unchanged. `id` is unique per chunk; `doc_id` groups chunks from one
source document.

## PII policy

The cleaning step (`scripts/clean_common.py::redact_pii`) redacts, never
corrects or completes:
- email addresses → `[EMAIL REDACTED]`
- URLs → `[URL REDACTED]`
- phone numbers (Bangladesh `+880` / `01X` in Latin or Bengali digits,
  and `+`-prefixed international numbers) → `[PHONE REDACTED]`
- NID-like numbers (standalone 10 / 13 / 17-digit runs, Latin or
  Bengali digits) and digit runs of 18+ → `[ID NUMBER REDACTED]`

Years (1971), date ranges and ordinary counts are **not** redacted —
the patterns are deliberately narrow so real text survives. Redaction
counts are printed by every collector run. Spot-check before any large
run: `grep -E "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"` on the
output should return nothing.

## Chunking rule

- Text is split at sentence boundaries into chunks of **512–2048
  estimated tokens** (`clean_common.chunk_text`).
- **Token counts are estimates, not exact:** `tokens_est = words × 1.35`
  (see `clean_common.py` header). There is no tokenizer in the Python
  standard library, so the collectors cannot count real tokens; Bengali
  chunks may in reality be up to ~1.5× the estimate. The fine-tune
  script re-checks every chunk with the real Qwen tokenizer and
  truncates at 2048, so no chunk can overflow training.
- A trailing fragment under 512 tokens is merged into the previous
  chunk if it still fits, otherwise dropped; a single sentence over
  2048 tokens is hard-split by words.
- Minimum document size: 100 words (shorter docs are dropped).

## Dedup

- **Exact:** SHA-256 of whitespace-normalised text.
- **Near:** 8-word shingles, sampled min-hash style (16 smallest hashes
  per doc); a doc is dropped when its sampled shingle overlap with a
  seen doc is ≥ 0.7. This is a *sampled approximation* of Jaccard
  similarity, not exact Jaccard — same approach as the pilot.
- Dedup is per-run by default; `--append` loads an existing file's
  hashes first so repeated runs dedup against earlier data.

## Bengali quality gate (collect_bengali.py only)

- Keep a doc only if ≥ 50% of its non-space characters are in the
  Bengali Unicode block (U+0980–U+09FF).
- Drop docs where the Assamese-only letters ৰ (U+09F0) / ৱ (U+09F1)
  are > 2% of Bengali-block characters — the pilot found random web
  text in this block is often Assamese/SEO spam, not Bengali.

## How to run the collectors (grow toward 10 GB)

```bash
cd app/scripts
python3 collect_bengali.py --help
python3 collect_english.py --help

# Small test first (writes the shipped samples):
python3 collect_bengali.py --limit 100
python3 collect_english.py --limit 100

# Grow the corpus — repeat with --append (dedups against earlier runs):
python3 collect_bengali.py --limit 500 --out ../data/bn_full.jsonl --append
python3 collect_english.py --limit 500 --out ../data/en_full.jsonl --append

# Skip Gutenberg explicitly, or raise the sleep if a source throttles:
python3 collect_bengali.py --limit 500 --gutenberg-books 0 --sleep 1.0
```

**Scale note (honest):** the pilot reached 3.06 GB from full Wikipedia /
Wikisource dumps. These API collectors fetch random articles, which is
slower per GB and will repeat articles across runs (dedup catches the
repeats, but each repeat still costs a request). Rough guide: ~100
random docs ≈ 150–300 chunks ≈ 0.5–1 MB. Reaching the remaining ~7 GB
by random-API sampling alone would take very many runs; for the full
10 GB the realistic next step is the **dump-based** route (download the
`bnwiki` / `enwiki` and Wikisource XML dumps once, parse locally with
the same `clean_common` functions) or targeted collection from
Bengali news archives — the collectors' cleaning/chunking code is
reusable for that, but the dump parser itself is not in this delivery.
Do not claim the 10 GB target is met until `du -sh` on the real files
says so.

## Known limitations of these samples (read before scaling up)

- **Template holes in Wikipedia text.** The collectors strip raw
  wikitext with stdlib regex only (no `mwparserfromhell`, no Parsoid).
  Template contents are deleted wholesale, so a sentence like
  "{{Nihongo|Ōtsuki|大月市}} is a city ..." loses the name/numbers
  that lived inside the template ("is a city located in ...,
  the city had an estimated population of ... in ... households").
  The text is real and readable, but some chunks have small holes
  where an infobox/template value was. At dump scale this should be
  replaced by proper parsing (Parsoid HTML or `mwparserfromhell`),
  which keeps template display text.
- **Wikisource header/nav residue.** `action=parse` HTML includes some
  navigation/header text; most is stripped, a little may survive.
- **Gutenberg unreachable from the dev machine** (see Sources table) —
  no Gutenberg books are in these samples; v3 confirmed it again
  (gutenberg.org HTTP 503, third version in a row).

## Verify a collected file

```bash
wc -l sample/bn_sample.jsonl sample/en_sample.jsonl
python3 -c "
import json
for f in ['sample/bn_sample.jsonl', 'sample/en_sample.jsonl']:
    toks = [json.loads(l)['tokens_est'] for l in open(f, encoding='utf-8')]
    print(f, len(toks), 'chunks, tokens_est min/max:', min(toks), max(toks))
"
# every chunk must be 512..2048 estimated tokens; no emails should survive:
grep -cE "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}" sample/*.jsonl || echo "no emails found (good)"
```
