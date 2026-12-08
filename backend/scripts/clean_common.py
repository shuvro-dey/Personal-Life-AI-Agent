"""
clean_common.py — shared cleaning / redaction / dedup / chunking helpers
for the Personal Life AI Agent dataset collectors.

STDLIB ONLY (urllib, json, re, hashlib, ...). No pip installs needed:
    python3 collect_bengali.py --limit 50
    python3 collect_english.py --limit 50

JSONL schema produced by the collectors (compatible with the earlier
Bengali pilot at workspace/your_files/.../data_direct/clean/):
    {
      "id":          "<lang>_<source>-<doc_index:08d>-c<chunk_id>",  # unique
      "doc_id":      "<lang>_<source>-<doc_index:08d>",
      "chunk_id":    0,                       # index of the chunk in its doc
      "text":        "...",                    # cleaned, PII-redacted text
      "source":      "wikipedia" | "wikisource" | "gutenberg",
      "lang":        "bn" | "en",
      "title":       "<source document title>",
      "url":         "<source URL, when known>",
      "license":     "<licence string for the source>",
      "tokens_est":  1234,                    # estimated, see estimate_tokens()
      "collected_at": "2026-12-01"            # UTC date of collection
    }

HONEST APPROXIMATION — token counts
-----------------------------------
There is no tokenizer in the standard library, so `estimate_tokens()`
approximates: 1 word ~= 1.35 tokens (English sub-word tokenisers average
~1.3 tokens/word; Bengali text tokenises less efficiently, so the same
factor is a *lower* bound for Bengali — Bengali chunks may in reality be
up to ~1.5x the estimate). Chunking therefore targets 512–2048
*estimated* tokens; a chunk that is 2048 estimated tokens is at most
~2048 real tokens for English and may be somewhat more for Bengali.
When the GPU fine-tune runs, the real Qwen tokenizer re-checks every
chunk and truncates at max_seq_len=2048, so no chunk can overflow
training. Never present `tokens_est` as an exact tokenizer count.
"""

import hashlib
import html
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

USER_AGENT = (
    "PersonalLifeAIAgent/1.0 (zero-cost open-source dataset collection; "
    "contact: local project, no commercial use) Python-urllib/3.12"
)

MIN_TOKENS = 512
MAX_TOKENS = 2048

# ---------------------------------------------------------------- HTTP ---

def fetch_json(url, timeout=30, retries=3, sleep=1.0):
    """GET a URL and parse JSON. Returns dict/list, or None after retries."""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8", "replace"))
        except Exception as exc:  # noqa: BLE001 - network is best-effort
            if attempt == retries - 1:
                print(f"  [fetch_json] FAILED {url[:120]}: {type(exc).__name__}: {exc}")
                return None
            time.sleep(sleep * (attempt + 1))
    return None


def fetch_text(url, timeout=60, retries=2, sleep=1.0):
    """GET a URL and return decoded text, or None after retries."""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                return raw.decode("utf-8", "replace")
        except Exception as exc:  # noqa: BLE001 - network is best-effort
            if attempt == retries - 1:
                print(f"  [fetch_text] FAILED {url[:120]}: {type(exc).__name__}: {exc}")
                return None
            time.sleep(sleep * (attempt + 1))
    return None


def wikimedia_random_extracts(site, count, sleep=0.5):
    """Fetch `count` random articles' text from a Wikimedia wiki, e.g.
    site='bn.wikipedia.org'. Returns a list of dicts with
    title / text / pageid.

    NOTE — why two different methods: the TextExtracts API
    (prop=extracts) proved unreliable from this machine — the same
    article returns a full extract on one call and an empty one on the
    next, and the REST plain-text endpoint 404s on existing pages.
    So Wikipedia uses raw wikitext (prop=revisions, batched 10 titles
    per call, redirects resolved) stripped by strip_wikitext(), and
    Wikisource uses action=parse (rendered HTML, one page per call —
    Wikisource main pages transclude their text from Page: namespace,
    so raw wikitext there is only a stub). Both go through clean_text().
    Loops until `count` usable docs are collected or attempts run out
    (random sampling hits stubs/disambiguation pages, which are
    skipped); the caller logs how many were actually fetched."""
    docs = []
    attempts = 0
    max_attempts = max(5, (count // 10 + 2) * 4)
    while len(docs) < count and attempts < max_attempts:
        attempts += 1
        batch = min(10, count - len(docs))
        titles = _random_titles(site, batch)
        if not titles:
            time.sleep(sleep)
            continue
        if "wikisource" in site:
            for title in titles:
                text = _wikisource_parse_text(site, title)
                if text:
                    docs.append({"title": title, "text": text, "pageid": None})
                time.sleep(sleep)
        else:
            for page in _revisions_batch(site, titles):
                text = page.get("text", "")
                if text:
                    docs.append(
                        {"title": page.get("title", ""),
                         "text": text, "pageid": page.get("pageid")}
                    )
            time.sleep(sleep)
    return docs


def _random_titles(site, n):
    """list=random: reliably returns n random main-namespace titles."""
    data = fetch_json(
        f"https://{site}/w/api.php?action=query&list=random"
        f"&rnnamespace=0&rnlimit={n}&format=json&formatversion=2"
    )
    if not data:
        return []
    return [p["title"] for p in data.get("query", {}).get("random", [])]


def _revisions_batch(site, titles):
    """Raw wikitext for up to 10 titles in one call (Wikipedia)."""
    import urllib.parse

    q = urllib.parse.quote("|".join(titles))
    url = (
        f"https://{site}/w/api.php?action=query&prop=revisions"
        f"&rvprop=content&rvslots=main&redirects=1&titles={q}"
        f"&format=json&formatversion=2"
    )
    data = fetch_json(url)
    if not data:
        return []
    out = []
    for page in data.get("query", {}).get("pages", []):
        revs = page.get("revisions") or []
        content = ""
        if revs:
            content = revs[0].get("slots", {}).get("main", {}).get("content", "") or ""
        out.append({"title": page.get("title", ""), "pageid": page.get("pageid"),
                    "text": content})
    return out


def _wikisource_parse_text(site, title):
    """Rendered HTML of one Wikisource page, tags stripped by clean_text()."""
    import urllib.parse

    q = urllib.parse.quote(title)
    url = (f"https://{site}/w/api.php?action=parse&page={q}"
           f"&prop=text&format=json&formatversion=2")
    data = fetch_json(url, timeout=30, retries=2)
    if not data:
        return ""
    return data.get("parse", {}).get("text", "") or ""

# ------------------------------------------------------------- cleaning ---

_BENGALI_RE = re.compile(r"[\u0980-\u09ff]")
# Assamese-only letters that share the Bengali Unicode block (pilot lesson:
# U+0980–U+09FF covers Assamese too; a doc full of these is Assamese spam).
_ASSAMESE_ONLY = ("ৰ", "ৱ")  # U+09F0, U+09F1

_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
# Phone numbers: Bangladesh (+880 1XXX-XXXXXX / 01XXX-XXXXXX, Latin or
# Bengali digits), or an international number with a leading + and a
# grouped structure. Deliberately narrow: years (1971), date ranges
# (2024-2025) and ordinary counts must NEVER be redacted, so a bare
# digit run with no + / 01 prefix is not treated as a phone number —
# 10/13/17-digit bare runs are caught by the NID rule instead.
_BN_DIGITS = "০১২৩৪৫৬৭৮৯"
_PHONE_RE = re.compile(
    r"(?:\+?880[\s\-]?1[3-9]\d{8})"
    r"|(?:\+?৮৮০[\s\-]?১[3-9][০-৯]{8})"
    r"|(?:01[3-9]\d{8})"
    r"|(?:০১[3-9][০-৯]{8})"
    r"|(?:\+\d{1,3}[\s\-]?\(?\d{2,4}\)?[\s\-]?\d{3,4}[\s\-]?\d{4})"
    r"|(?:\b\d{3}[\s\-]\d{3}[\s\-]\d{4}\b)"
)
# NID-like: a standalone run of 10, 13 or 17 digits (Bangladesh NID /
# smart-card lengths), Latin or Bengali digits. Years and ordinary
# numbers are shorter, so they survive.
_NID_RE = re.compile(r"(?<![\d০-৯])(?:\d{10}|\d{13}|\d{17}|[০-৯]{10}|[০-৯]{13}|[০-৯]{17})(?![\d০-৯])")
_LONG_DIGIT_RUN_RE = re.compile(r"[\d০-৯]{18,}")

_STYLE_SCRIPT_RE = re.compile(r"<(style|script)[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_REF_RE = re.compile(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", re.DOTALL | re.IGNORECASE)
_INNER_TEMPLATE_RE = re.compile(r"\{\{[^{}]*\}\}")
_TABLE_RE = re.compile(r"\{\|.*?\|\}", re.DOTALL)
_FILE_LINK_RE = re.compile(r"\[\[(?:File|Image|চিত্র|মিডিয়া|Media):[^\]]*\]\]", re.IGNORECASE)
_WIKI_LINK_RE = re.compile(r"\[\[([^\]|]+)\|([^\]]+)\]\]|\[\[([^\]]+)\]\]")
_EXT_LINK_RE = re.compile(r"\[https?://[^\s\]]+\s+([^\]]+)\]|\[https?://[^\s\]]+\]")
_BOLD_ITALIC_RE = re.compile(r"'{2,5}")
_HEADING_RE = re.compile(r"^=+\s*(.*?)\s*=+\s*$", re.MULTILINE)
_MAGIC_WORD_RE = re.compile(r"__[A-Z]+__")


def strip_wikitext(text):
    """Best-effort wikitext → plain text (stdlib regex only).
    Removes templates (innermost-first loop, up to 20 passes for
    nesting), tables, refs, file links; keeps link display text.
    Some residue can survive deeply nested templates — clean_text()
    drops the worst of it, and chunking/dedup tolerate the rest."""
    if not text:
        return ""
    text = _COMMENT_RE.sub("", text)
    text = _REF_RE.sub("", text)
    for _ in range(20):
        new = _INNER_TEMPLATE_RE.sub("", text)
        if new == text:
            break
        text = new
    for _ in range(5):
        new = _TABLE_RE.sub("", text)
        if new == text:
            break
        text = new
    text = _FILE_LINK_RE.sub("", text)
    text = _WIKI_LINK_RE.sub(lambda m: m.group(2) or m.group(3) or "", text)
    text = _EXT_LINK_RE.sub(lambda m: m.group(1) or "", text)
    text = _BOLD_ITALIC_RE.sub("", text)
    text = _HEADING_RE.sub(r"\1", text)
    text = _MAGIC_WORD_RE.sub("", text)
    # Drop table-row remnants and list markers, keep the text.
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") or stripped.startswith("|-") or stripped.startswith("!"):
            continue
        lines.append(re.sub(r"^[*#;:]+ ?", "", stripped))
    return "\n".join(lines)


_WIKI_MARKUP_RE = re.compile(r"\[\[[^\]|]*\|?([^\]]*)\]\]|\{\{[^{}]*\}\}|<ref[^>]*>.*?</ref>|<[^>]+>")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_BLANK_RE = re.compile(r"\n{3,}")


def clean_text(text):
    """Strip wiki/HTML markup residue, control chars and excess blank
    lines; collapse whitespace. Returns cleaned text (may be '')."""
    if not text:
        return ""
    text = html.unescape(text)
    # Rendered-HTML input (Wikisource action=parse): drop <style>/<script>
    # blocks first, or their CSS/JS would survive as fake text.
    text = _STYLE_SCRIPT_RE.sub("", text)
    text = _COMMENT_RE.sub("", text)
    text = strip_wikitext(text)
    text = _WIKI_MARKUP_RE.sub(lambda m: m.group(1) or "", text)
    text = "".join(ch for ch in text if ch == "\n" or ord(ch) >= 32)
    lines = []
    for line in text.splitlines():
        line = _MULTI_SPACE_RE.sub(" ", line).strip()
        # Drop reference / citation / bare-URL lines and section stubs.
        if not line:
            continue
        if line.startswith(("^", "↑", "==")) and len(line) < 5:
            continue
        lines.append(line)
    text = "\n".join(lines)
    return _MULTI_BLANK_RE.sub("\n\n", text).strip()


def redact_pii(text):
    """Redact emails, URLs, phone numbers and NID-like numbers.
    Returns (redacted_text, counts_dict). Nothing is invented: values
    are replaced, never corrected or completed."""
    counts = {"email": 0, "url": 0, "phone": 0, "nid_like": 0}

    def _sub(pattern, repl, key):
        nonlocal text
        text, n = pattern.subn(repl, text)
        counts[key] += n

    _sub(_EMAIL_RE, "[EMAIL REDACTED]", "email")
    _sub(_URL_RE, "[URL REDACTED]", "url")
    _sub(_PHONE_RE, "[PHONE REDACTED]", "phone")
    _sub(_NID_RE, "[ID NUMBER REDACTED]", "nid_like")
    _sub(_LONG_DIGIT_RUN_RE, "[LONG NUMBER REDACTED]", "nid_like")
    return text, counts


def bengali_ratio(text):
    """Fraction of non-space characters in the Bengali Unicode block."""
    chars = [c for c in text if not c.isspace()]
    if not chars:
        return 0.0
    return sum(1 for c in chars if _BENGALI_RE.match(c)) / len(chars)


def looks_assamese(text):
    """True when Assamese-only letters are a large share of Bengali-block
    chars — the pilot found random web text in this block is often
    Assamese/SEO spam, not Bengali. Threshold: >2% of Bengali chars."""
    bn_chars = [c for c in text if _BENGALI_RE.match(c)]
    if len(bn_chars) < 100:
        return False
    assamese = sum(1 for c in bn_chars if c in _ASSAMESE_ONLY)
    return assamese / len(bn_chars) > 0.02


# -------------------------------------------------------------- tokens ---

def estimate_tokens(text):
    """Estimated token count: words * 1.35. See module docstring — this
    is an APPROXIMATION, not a tokenizer count."""
    words = len(text.split())
    return max(1, int(round(words * 1.35)))


_SENTENCE_SPLIT_RE = re.compile(r"(?<=[।.!?…])\s+|\n+")


def chunk_text(text, min_tokens=MIN_TOKENS, max_tokens=MAX_TOKENS):
    """Split text into chunks of min_tokens..max_tokens *estimated*
    tokens, cutting only at sentence boundaries where possible.
    A trailing fragment < min_tokens is merged into the previous chunk
    when it still fits, otherwise dropped (it is too short to train on
    and keeping it would break the 512-token floor). A single sentence
    longer than max_tokens is hard-split by words. Returns (chunks,
    dropped_short_chars).

    Accounting is done in WORDS with one float estimate (words * 1.35)
    per chunk — never by summing per-sentence rounded token counts,
    which undercounts when sentences are tiny (poetry/dialogue lines)
    and let a few chunks slip past 2048 in an earlier run."""
    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(text) if s.strip()]
    chunks, dropped = [], 0
    current, current_words = [], 0

    def cur_est():
        return current_words * 1.35

    def flush():
        nonlocal current, current_words
        if current:
            chunks.append(" ".join(current))
        current, current_words = [], 0

    for sent in sentences:
        sent_words = len(sent.split())
        sent_est = sent_words * 1.35
        if sent_est > max_tokens:
            # Hard-split one over-long sentence by words.
            flush()
            words = sent.split()
            step = max(1, int(max_tokens / 1.35))  # 1516 words -> <=2047 tokens
            for i in range(0, len(words), step):
                piece = " ".join(words[i : i + step])
                if len(piece.split()) * 1.35 >= min_tokens:
                    chunks.append(piece)
                else:
                    dropped += len(piece)
            continue
        if current and cur_est() + sent_est > max_tokens:
            flush()
        current.append(sent)
        current_words += sent_words

    if current:
        if cur_est() >= min_tokens:
            flush()
        elif chunks and (len(chunks[-1].split()) + current_words) * 1.35 <= max_tokens:
            chunks[-1] = chunks[-1] + " " + " ".join(current)
        else:
            dropped += len(" ".join(current))
    return chunks, dropped


# ---------------------------------------------------------------- dedup ---

def _normalise(text):
    return re.sub(r"\s+", " ", text.lower()).strip()


def _shingles(text, n=8):
    words = _normalise(text).split()
    if len(words) < n:
        return set()
    return {
        hashlib.sha256(" ".join(words[i : i + n]).encode("utf-8")).hexdigest()[:16]
        for i in range(len(words) - n + 1)
    }


class Deduper:
    """Exact dedup by SHA-256 of normalised text, plus near-dup by
    word-shingle overlap (sampled min-hash style: keep the 16 smallest
    shingle hashes per doc, drop when >=70% overlap with a seen doc).
    This is a sampled approximation of Jaccard similarity, not exact
    Jaccard — documented honestly, same as the pilot."""

    def __init__(self):
        self.exact = set()
        self.near = []  # list of frozenset-of-16-hashes

    def is_dup(self, text):
        norm = _normalise(text)
        digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()
        if digest in self.exact:
            return "exact"
        sh = _shingles(text)
        if sh:
            sample = frozenset(sorted(sh)[:16])
            for seen in self.near:
                overlap = len(sample & seen) / max(1, len(sample | seen))
                if overlap >= 0.7:
                    return "near"
            self.near.append(sample)
        self.exact.add(digest)
        return None

    def preload_file(self, path):
        """Load hashes of an existing JSONL file so --append runs dedup
        against earlier runs too. Returns number of records loaded."""
        n = 0
        try:
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    self.is_dup(rec.get("text", ""))
                    n += 1
        except FileNotFoundError:
            pass
        return n


# -------------------------------------------------------------- records ---

def today_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def make_records(docs, lang, deduper, stats):
    """Turn cleaned source docs into JSONL records.
    `docs` is a list of dicts: {title, text, source, url, license}.
    `stats` is a dict the caller owns; counters are updated in place.
    Returns a list of record dicts."""
    records = []
    for doc in docs:
        text = clean_text(doc.get("text", ""))
        if not text:
            stats["drop_empty"] = stats.get("drop_empty", 0) + 1
            continue
        text, pii = redact_pii(text)
        for key, val in pii.items():
            stats[f"pii_{key}"] = stats.get(f"pii_{key}", 0) + val
        if len(text.split()) < 100:
            stats["drop_too_short"] = stats.get("drop_too_short", 0) + 1
            continue
        dup = deduper.is_dup(text)
        if dup:
            stats[f"drop_{dup}_dup"] = stats.get(f"drop_{dup}_dup", 0) + 1
            continue
        chunks, dropped_chars = chunk_text(text)
        stats["dropped_short_chars"] = stats.get("dropped_short_chars", 0) + dropped_chars
        for i, chunk in enumerate(chunks):
            doc_id = f"{lang}_{doc['source']}-{stats['doc_index']:08d}"
            records.append(
                {
                    "id": f"{doc_id}-c{i}",
                    "doc_id": doc_id,
                    "chunk_id": i,
                    "text": chunk,
                    "source": doc["source"],
                    "lang": lang,
                    "title": doc.get("title", ""),
                    "url": doc.get("url", ""),
                    "license": doc.get("license", ""),
                    "tokens_est": estimate_tokens(chunk),
                    "collected_at": today_utc(),
                }
            )
        stats["doc_index"] += 1
        stats["docs_kept"] = stats.get("docs_kept", 0) + 1
    return records


def write_jsonl(records, path):
    with open(path, "w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return len(records)
