"""Shared helpers for v2 modules — Personal Life AI Agent.

Stdlib only. Every module imports these (never server.py — that would
be a circular import). Handlers return (status, payload) tuples.
"""
import re
from datetime import date as _date, datetime, timedelta as _td

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def ok(payload=None, status=200):
    d = {"ok": True}
    if payload:
        d.update(payload)
    return status, d


def err(msg, status=400):
    return status, {"ok": False, "error": str(msg)}


def clean_str(v, max_len, required=False, name="field"):
    if v is None:
        v = ""
    if not isinstance(v, str):
        raise ValueError("%s must be text" % name)
    v = v.strip()
    if required and not v:
        raise ValueError("%s is required" % name)
    if len(v) > max_len:
        raise ValueError("%s is too long" % name)
    return v


def clean_int(v, name="field", minimum=None, maximum=None, default=None):
    if v is None:
        if default is not None:
            return default
        raise ValueError("%s is required" % name)
    if isinstance(v, bool):
        raise ValueError("%s must be a number" % name)
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise ValueError("%s must be a whole number" % name)
    if minimum is not None and n < minimum:
        raise ValueError("%s is too small" % name)
    if maximum is not None and n > maximum:
        raise ValueError("%s is too large" % name)
    return n


def clean_float(v, name="field", minimum=None, maximum=None, default=None):
    if v is None:
        if default is not None:
            return default
        raise ValueError("%s is required" % name)
    if isinstance(v, bool):
        raise ValueError("%s must be a number" % name)
    try:
        n = float(v)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number" % name)
    if minimum is not None and n < minimum:
        raise ValueError("%s is too small" % name)
    if maximum is not None and n > maximum:
        raise ValueError("%s is too large" % name)
    return n


def clean_date(v, name="date", required=False):
    """YYYY-MM-DD or empty. Raises ValueError on anything else."""
    if v is None or v == "":
        if required:
            raise ValueError("%s is required" % name)
        return None
    if not isinstance(v, str) or not DATE_RE.match(v):
        raise ValueError("%s must be YYYY-MM-DD" % name)
    try:
        datetime.strptime(v, "%Y-%m-%d")
    except ValueError:
        raise ValueError("%s is not a real date" % name)
    return v


HHMM_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def clean_hhmm(v, name="time", required=True):
    """HH:MM 24-hour wall-clock time. Raises ValueError otherwise."""
    if v is None or v == "":
        if required:
            raise ValueError("%s is required" % name)
        return None
    if not isinstance(v, str) or not HHMM_RE.match(v):
        raise ValueError("%s must be HH:MM (00:00-23:59)" % name)
    return v


def clean_enum(v, allowed, name="field", default=None):
    if v is None or v == "":
        if default is not None:
            return default
        raise ValueError("%s is required" % name)
    if v not in allowed:
        raise ValueError("%s is not allowed" % name)
    return v


def parse_multipart(body, content_type):
    """Minimal multipart/form-data parser (copy of server.py's, kept here
    so v2 modules can use it without importing server.py).
    Returns (fields, files): fields {name: str}, files {name: (filename, bytes)}."""
    m = re.search(r"boundary=(.+)", content_type or "")
    if not m:
        return {}, {}
    boundary = m.group(1).strip().strip('"').encode()
    fields, files = {}, {}
    parts = body.split(b"--" + boundary)
    for part in parts:
        if not part or part in (b"--", b"--\r\n", b"\r\n"):
            continue
        if b"\r\n\r\n" not in part:
            continue
        head, content = part.split(b"\r\n\r\n", 1)
        if content.endswith(b"\r\n"):
            content = content[:-2]
        if content.endswith(b"--"):
            content = content[:-2]
        disp = re.search(rb'Content-Disposition:\s*form-data;\s*name="([^"]+)"'
                         rb'(?:;\s*filename="([^"]*)")?', head)
        if not disp:
            continue
        name = disp.group(1).decode("utf-8", "replace")
        filename = disp.group(2).decode("utf-8", "replace") if disp.group(2) else None
        if filename is not None:
            files[name] = (filename, content)
        else:
            fields[name] = content.decode("utf-8", "replace")
    return fields, files


def page_params(query, default_limit=50, max_limit=200):
    """(limit, offset) from ?limit=&offset= — always bounded."""
    try:
        limit = int((query.get("limit") or [str(default_limit)])[0])
    except ValueError:
        limit = default_limit
    try:
        offset = int((query.get("offset") or ["0"])[0])
    except ValueError:
        offset = 0
    return max(1, min(max_limit, limit)), max(0, offset)


def own_row(conn, table, row_id, user_id, id_col="id"):
    """Fetch a row the user owns, or raise the right error.
    Returns the row dict. 404 if missing, 403 if someone else's."""
    row = conn.execute(
        "SELECT * FROM %s WHERE %s=?" % (table, id_col), (row_id,)
    ).fetchone()
    if row is None:
        raise LookupError("not found")
    d = dict(row)
    if d.get("user_id") != user_id:
        raise PermissionError("not yours")
    return d


def audit_action(conn, user_id, action, detail=""):
    conn.execute(
        "INSERT INTO audit_log (user_id, action, detail) VALUES (?, ?, ?)",
        (user_id, action, detail[:1000]),
    )


# ---------- shared local helpers (v3 audit: partial-feature completion) ----------
# Pure stdlib, no network, no third-party APIs. These are used by several
# modules so the same parsing/summarising logic is not copied per module.

import difflib as _difflib
import json as _json2
import os as _os

_BN_DIGITS_MAP = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

_WA_LINE_RES = [
    # [12/01/26, 10:30 AM] Name: message   (iOS / newer Android)
    re.compile(r"^\[\d{1,2}/\d{1,2}/\d{2,4},\s*\d{1,2}:\d{2}(?:\s*[APap][Mm])?\]\s*([^:]{1,80}):\s*(.*)$"),
    # 12/01/2026, 10:30 AM - Name: message  (older Android)
    re.compile(r"^\d{1,2}/\d{1,2}/\d{2,4},\s*\d{1,2}:\d{2}(?:\s*[APap][Mm])?\s*-\s*([^:]{1,80}):\s*(.*)$"),
]


_WA_SYSTEM_PREFIXES = (
    "messages are end-to-end encrypted",
    "your security code with",
    "created this group",
    "added ",
    "removed ",
    "left the group",
    "missed voice call",
    "missed video call",
    "changed the group",
)


def parse_whatsapp_export(text):
    """Parse a WhatsApp 'Export chat' .txt file into [{sender, body, when}].
    The user exports the chat themselves in WhatsApp and pastes/uploads
    the text — no live WhatsApp access. Continuation lines are folded
    into the previous message; system lines are skipped. Returns [] when
    nothing parses (the caller must report that honestly)."""
    if not text or not isinstance(text, str):
        return []
    out = []
    for raw in text.splitlines():
        line = raw.strip("\ufeff").rstrip()
        if not line:
            continue
        m = None
        for rx in _WA_LINE_RES:
            m = rx.match(line)
            if m:
                break
        if m:
            sender = m.group(1).strip()
            body = m.group(2).strip()
            # system lines have no real sender (e.g. "Messages are ...")
            if sender.lower().startswith("messages are") or \
                    "end-to-end encrypted" in sender.lower():
                continue
            out.append({"sender": sender[:100], "body": body[:5000],
                        "when": line.split("]")[0].strip("[") if line.startswith("[") else ""})
        elif out and not line.lower().startswith(_WA_SYSTEM_PREFIXES):
            # continuation of the previous message (multi-line message)
            prev = out[-1]
            if len(prev["body"]) < 5000:
                prev["body"] = (prev["body"] + "\n" + line)[:5000]
    return out


def parse_meta_dm_export(data):
    """Parse a Facebook/Instagram data-download messages export (JSON).
    Format: {"messages": [{"sender_name": ..., "timestamp_ms": ...,
    "content": ...}]} or a bare list of such objects. Returns
    [{sender, body, when}] (when = ISO date from timestamp_ms)."""
    if isinstance(data, dict):
        msgs = data.get("messages")
        if not isinstance(msgs, list):
            return []
    elif isinstance(data, list):
        msgs = data
    else:
        return []
    out = []
    for m in msgs:
        if not isinstance(m, dict):
            continue
        sender = str(m.get("sender_name") or m.get("sender") or "").strip()
        body = str(m.get("content") or m.get("body") or m.get("text") or "").strip()
        if not body:
            continue
        when = ""
        ts = m.get("timestamp_ms") or m.get("timestamp")
        try:
            if ts:
                when = datetime.fromtimestamp(int(ts) / 1000).strftime("%Y-%m-%d %H:%M")
        except (TypeError, ValueError):
            when = ""
        out.append({"sender": sender[:100] or "unknown", "body": body[:5000], "when": when})
    return out


_SENT_SPLIT_RE = re.compile(r"(?<=[।!?])\s+|(?<=[.!?])\s+")

# (english keyword, bengali keyword, kind)
_ACTION_KEYWORDS = [
    ("assignment", "অ্যাসাইনমেন্ট", "assignment"),
    ("homework", "হোমওয়ার্ক", "assignment"),
    ("exam", "পরীক্ষা", "exam"),
    ("test", "পরীক্ষা", "exam"),
    ("deadline", "শেষ তারিখ", "deadline"),
    ("submit", "জমা", "deadline"),
    ("due", "জমা", "deadline"),
    ("meeting", "মিটিং", "meeting"),
    ("class", "ক্লাস", "meeting"),
    ("routine", "রুটিন", "routine"),
    ("fee", "ফি", "payment"),
    ("pay", "টাকা", "payment"),
    ("bring", "আনতে", "task"),
    ("read", "পড়", "task"),
]
_DATE_RE = re.compile(
    r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
    r"|tomorrow|today|tonight|next\s+\w+|আগামীকাল|আজ|কাল|পরশু)", re.IGNORECASE)


def split_sentences(text):
    """Split Bengali/English text into sentences (keeps the delimiters)."""
    if not text:
        return []
    parts = _SENT_SPLIT_RE.split(text.strip())
    return [p.strip() for p in parts if p and p.strip()]


def extract_action_items(text, limit=20):
    """Find action/deadline items in pasted chat/notice text. Returns
    [{text, kind, has_date}]. Pure keyword+date matching on text the
    user supplied — it never invents dates: has_date is False unless a
    date word/pattern is literally present."""
    out = []
    for sent in split_sentences(text or ""):
        low = sent.lower()
        has_date = bool(_DATE_RE.search(sent))
        kind = None
        # A dated submission is a deadline, not just an assignment:
        # "submit the assignment by 15 Dec 2026" must classify as
        # "deadline" (311-action-items). Deadline keywords therefore
        # win on dated sentences; dateless sentences keep the old
        # first-match order (a plain "submit the assignment" stays
        # "assignment").
        if has_date:
            for en_kw, bn_kw, k in _ACTION_KEYWORDS:
                if k == "deadline" and (en_kw in low or bn_kw in sent):
                    kind = "deadline"
                    break
        if kind is None:
            for en_kw, bn_kw, k in _ACTION_KEYWORDS:
                if en_kw in low or bn_kw in sent:
                    kind = k
                    break
        if kind or has_date:
            out.append({"text": sent[:300], "kind": kind or "dated",
                        "has_date": has_date})
        if len(out) >= limit:
            break
    return out


def extractive_summary_common(text, n=5):
    """Extractive summary: top-n sentences by keyword + position score.
    Sentences are copied verbatim from the supplied text (never written
    by the model). Returns {"sentences": [...]}."""
    sents = split_sentences(text or "")
    if not sents:
        return {"sentences": []}
    scored = []
    for i, s in enumerate(sents):
        low = s.lower()
        score = 0.0
        if i == 0:
            score += 1.0
        for en_kw, bn_kw, _k in _ACTION_KEYWORDS:
            if en_kw in low or bn_kw in s:
                score += 2.0
        if _DATE_RE.search(s):
            score += 1.5
        if "?" in s:
            score += 1.0
        words = len(s.split())
        if 4 <= words <= 40:
            score += 0.5
        scored.append((score, i, s))
    scored.sort(key=lambda x: (-x[0], x[1]))
    top = sorted(scored[:max(1, n)], key=lambda x: x[1])
    return {"sentences": [s for _sc, _i, s in top]}


_SMS_AMOUNT_RE = re.compile(
    # (479) "টাকা" (Bengali) was missing — a Bengali-amount SMS
    # ("২,০০০ টাকা") found no amount at all.
    r"(?:Tk\.?|BDT|৳|taka|টাকা)\s*([\d,]+\.?\d*)", re.IGNORECASE)
# Bengali word order puts the amount first: "২,০০০ টাকা".
_SMS_AMOUNT_RE_AFTER = re.compile(
    r"([\d,]+\.?\d*)\s*(?:টাকা|taka|Tk\.?|BDT|৳)", re.IGNORECASE)
_SMS_PHONE_RE = re.compile(r"01[3-9]\d{8}")
_SMS_TRX_RE = re.compile(r"TrxID[:\s]*([A-Za-z0-9]+)", re.IGNORECASE)


def parse_iso_dt(s):
    """Parse an expires_at / timestamp stored in either of the two
    formats this codebase has used ("YYYY-MM-DD HH:MM:SS" from
    server.iso(), "YYYY-MM-DDTHH:MM:SS" from the module preview
    creators). Returns a naive datetime or None. (494) Comparing
    the two formats as STRINGS is wrong — " " (0x20) < "T" (0x54) —
    so a space-format expiry always looked expired against a
    T-format now, and a T-format expiry never looked expired
    against a space-format now."""
    if not isinstance(s, str):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s.strip(), fmt)
        except ValueError:
            continue
    return None


def parse_sms_transaction(text):
    """Parse a pasted bKash / Nagad / bank SMS (or e-mail snippet) into a
    transaction draft. The user pastes the message text themselves — the
    app never reads SMS. Returns None when no amount is found.
    Amounts/directions come only from the pasted text; nothing is
    invented. Direction words are matched in English and transliterated
    forms; Bengali digits are normalised first."""
    if not text or not isinstance(text, str):
        return None
    norm = text.translate(_BN_DIGITS_MAP)
    m = _SMS_AMOUNT_RE.search(norm)
    if not m:
        m = _SMS_AMOUNT_RE_AFTER.search(norm)
    if not m:
        return None
    try:
        amount = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    low = norm.lower()
    direction = "other"
    if any(w in low for w in ("you have received", "received tk", "credited", "credit")):
        direction = "received"
    elif any(w in low for w in ("cash out", "cashout", "debited", "debit", "send money", "sent tk")):
        direction = "sent"
    elif "pay" in low or "paid" in low:
        # (479) A bill-due SMS says "Please pay", not "payment"/"paid"
        # — bare "pay" must count as a payment direction too.
        direction = "payment"
    phone = _SMS_PHONE_RE.search(norm)
    trx = _SMS_TRX_RE.search(norm)
    bal = re.search(r"balance\s*(?:tk\.?|bdt|৳)?\s*([\d,]+\.?\d*)", norm, re.IGNORECASE)
    # counterparty: phone number, or the word after "from"/"to"
    counterparty = phone.group(0) if phone else ""
    if not counterparty:
        cm = re.search(r"\b(?:from|to)\s+([A-Za-z][A-Za-z .]{2,40}?)(?:\.|,|;|successful|trx|$)",
                       norm, re.IGNORECASE)
        if cm:
            counterparty = cm.group(1).strip()
    channel = "other"
    if "bkash" in low or "বিকাশ" in text:
        channel = "bkash"
    elif "nagad" in low or "নগদ" in text:
        channel = "nagad"
    elif "rocket" in low:
        channel = "rocket"
    elif "bank" in low or "a/c" in low or "account" in low:
        channel = "bank"
    return {"amount": amount, "direction": direction, "channel": channel,
            "counterparty": counterparty[:100],
            "trx_id": trx.group(1) if trx else "",
            "balance": float(bal.group(1).replace(",", "")) if bal else None,
            "raw": text[:500]}


_DUE_MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}
_DUE_MONTHS.update({m[:3]: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])})
_DUE_MONTHS.update({"sept": 9})


def extract_due_date(text, ref=None):
    """Find a due/payment date inside a pasted SMS (or any text).
    Understands '15 Dec 2026', 'Dec 15', '15/12/2026', '15-12' and
    'today'/'tomorrow'. Returns an ISO date or None — a missing date is
    reported as missing, never guessed. A month-day without a year is
    taken as the next occurrence of that date (rolls to next year if
    it already passed). `ref` is the reference date (default: today)."""
    if not text or not isinstance(text, str):
        return None
    if ref is None:
        ref = _date.today()
    norm = text.translate(_BN_DIGITS_MAP)
    low = norm.lower()
    if "tomorrow" in low:
        return (ref + _td(days=1)).isoformat()
    if re.search(r"\btoday\b", low):
        return ref.isoformat()
    months = "|".join(sorted(_DUE_MONTHS, key=len, reverse=True))
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(%s)(?:\s+(\d{4}))?\b" % months, low)
    if m:
        day, mon, year = int(m.group(1)), _DUE_MONTHS[m.group(2)], m.group(3)
        year = int(year) if year else ref.year
        try:
            d = _date(year, mon, day)
        except ValueError:
            return None
        if not m.group(3) and d < ref:
            try:
                d = _date(year + 1, mon, day)
            except ValueError:
                return None
        return d.isoformat()
    m = re.search(r"\b(%s)\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?\b" % months, low)
    if m:
        mon, day, year = _DUE_MONTHS[m.group(1)], int(m.group(2)), m.group(3)
        year = int(year) if year else ref.year
        try:
            d = _date(year, mon, day)
        except ValueError:
            return None
        if not m.group(3) and d < ref:
            try:
                d = _date(year + 1, mon, day)
            except ValueError:
                return None
        return d.isoformat()
    m = re.search(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b", norm)
    if m:
        day, mon, year = int(m.group(1)), int(m.group(2)), m.group(3)
        if not (1 <= mon <= 12):
            return None
        year = int(year) if year else ref.year
        if year < 100:
            year += 2000
        try:
            d = _date(year, mon, day)
        except ValueError:
            return None
        if not m.group(3) and d < ref:
            try:
                d = _date(year + 1, mon, day)
            except ValueError:
                return None
        return d.isoformat()
    return None


_CATEGORY_KEYWORDS = [
    ("food", ["food", "খাবার", "rice", "চাল", "milk", "দুধ", "bazar", "বাজার",
              "grocery", "restaurant", "রেস্টুরেন্ট", "hotel", "tea", "চা"]),
    ("transport", ["bus", "বাস", "rickshaw", "রিকশা", "taxi", "ট্যাক্সি",
                   "fuel", "তেল", "train", "ট্রেন", "uber", "pathao", "petrol"]),
    ("bills", ["bill", "বিল", "electric", "বিদ্যুৎ", "water", "পানি", "gas", "গ্যাস",
               "internet", "ইন্টারনেট", "mobile", "মোবাইল", "recharge"]),
    ("health", ["medicine", "ঔষধ", "doctor", "ডাক্তার", "hospital", "হাসপাতাল",
                "pharmacy", "clinic"]),
    ("education", ["book", "বই", "school", "স্কুল", "tuition", "টিউশন",
                   "exam", "পরীক্ষা", "course"]),
    ("shopping", ["shopping", "কেনাকাটা", "cloth", "dress", "shoe", "market", "বাজার"]),
    ("entertainment", ["movie", "সিনেমা", "game", "concert", "ticket", "টিকিট"]),
    ("family", ["family", "পরিবার", "gift", "উপহার", "wedding", "বিয়ে"]),
]


def suggest_expense_category(text):
    """Keyword-based expense category for a pasted SMS / title.
    Returns a category from the app's list, default 'general'. It is a
    suggestion the user can change — never a claim about the payment."""
    if not text or not isinstance(text, str):
        return "general"
    low = text.lower()
    for cat, keys in _CATEGORY_KEYWORDS:
        if any(k in low for k in keys):
            return cat
    return "general"


_WORDLIST_CACHE = {}
_WORDLIST_DIR = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                              "..", "data")


def load_wordlist(lang):
    """Corpus-derived wordlist (see scripts/build_wordlists.py). Lazy,
    cached. Returns a set (possibly empty when the files are absent)."""
    if lang in _WORDLIST_CACHE:
        return _WORDLIST_CACHE[lang]
    path = _os.path.join(_WORDLIST_DIR,
                         "wordlist_%s.json" % ("bn" if lang == "bn" else "en"))
    words = set()
    try:
        with open(path, "r", encoding="utf-8") as f:
            words = set(_json2.load(f))
    except (OSError, ValueError):
        words = set()
    _WORDLIST_CACHE[lang] = words
    return words


_EN_CONFUSIONS = [("their", "there"), ("there", "their"), ("your", "you're"),
                  ("you're", "your"), ("its", "it's"), ("it's", "its"),
                  ("then", "than"), ("than", "then"), ("to", "too"),
                  ("lose", "loose"), ("affect", "effect")]
_EN_GRAMMAR_RES = [
    (re.compile(r"\b(he|she|it)\s+don't\b", re.IGNORECASE),
     "Subject-verb: 'he/she/it' takes 'doesn't', not 'don't'."),
    (re.compile(r"\b(i)\s+is\b", re.IGNORECASE),
     "'I' takes 'am', not 'is'."),
    (re.compile(r"\b(a)\s+[aeiou]\w+", re.IGNORECASE),
     "Use 'an' (not 'a') before a vowel sound."),
    (re.compile(r"\b(an)\s+[^aeiou\s]\w+", re.IGNORECASE),
     "Use 'a' (not 'an') before a consonant sound."),
]


def check_text(text, lang="en", max_suggest=3):
    """Local spelling + grammar check (no external engine).
    Spelling: wordlist lookup from the app's own collected corpus, with
    difflib suggestions. Grammar: small transparent rule list (see
    _EN_GRAMMAR_RES) + mechanical fixes (double spaces, repeated words,
    missing space after punctuation, sentence-start capitalisation for
    English). Bengali: spelling + repeated words + spacing only.
    Returns {"misspellings": [{word, suggestions}], "grammar": [{rule,
    detail}], "fixed": <mechanically fixed text or None>, "words_checked":
    n, "wordlist_size": n}. Never claims to be a full grammar engine."""
    words_list = load_wordlist(lang)
    out = {"misspellings": [], "grammar": [], "fixed": None,
           "words_checked": 0, "wordlist_size": len(words_list),
           "wordlist": bool(words_list)}
    if not text or not isinstance(text, str):
        return out
    fixed = text
    # mechanical fixes (safe, reversible, labelled)
    fixed = re.sub(r" {2,}", " ", fixed)
    fixed = re.sub(r"([,.!?;:])([^\s\d])", r"\1 \2", fixed)
    fixed = re.sub(r"\b(\w+)(\s+\1\b)+", r"\1", fixed, flags=re.IGNORECASE)
    # (514) \w splits Bengali vowel signs (ি is a combining mark, not a
    # word char), so "আমি আমি" never matched the repeat pattern above.
    # Bengali words are runs of U+0980–U+09FF; collapse adjacent repeats
    # of those too (the lookahead keeps "আমি আমির" intact).
    fixed = re.sub(r"([\u0980-\u09FF]+)(\s+\1(?![\u0980-\u09FF]))+", r"\1", fixed)
    if lang != "bn":
        fixed = re.sub(r"(^|[.!?]\s+)([a-z])",
                       lambda m: m.group(1) + m.group(2).upper(), fixed)
    if fixed != text:
        out["fixed"] = fixed
        out["grammar"].append({"rule": "mechanical",
                               "detail": "Fixed double spaces / repeated words /"
                                         " missing space after punctuation"
                                         + (" / sentence capitalisation" if lang != "bn" else "")
                                         + "."})
    if lang == "bn":
        toks = re.findall(r"[\u0980-\u09FF]+", text)
    else:
        toks = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text)
    out["words_checked"] = len(toks)
    seen = set()
    for tok in toks:
        w = tok if lang == "bn" else tok.lower()
        if w in seen or len(w) < 2:
            continue
        seen.add(w)
        if words_list and w not in words_list:
            # skip words with digits/apostrophes and ALL-CAPS acronyms
            if "'" in tok or (lang != "bn" and tok.isupper() and len(tok) <= 5):
                continue
            # difflib alone suggests junk for very short words; require a
            # higher similarity for short words so suggestions stay useful.
            cutoff = 0.85 if len(w) <= 4 else 0.8
            sugg = _difflib.get_close_matches(
                w, words_list, n=max_suggest,
                cutoff=cutoff) if len(words_list) < 60000 else []
            # keep only suggestions that are genuinely close
            sugg = [s for s in sugg
                    if _difflib.SequenceMatcher(None, w, s).ratio() >= cutoff]
            out["misspellings"].append({"word": tok, "suggestions": sugg})
    if lang != "bn":
        for rx, msg in _EN_GRAMMAR_RES:
            if rx.search(text):
                out["grammar"].append({"rule": "grammar", "detail": msg})
    return out


def sentence_overlap(text, docs, threshold=0.85):
    """Sentence-level overlap of `text` against the user's own documents
    (docs = [{title, text}]). A sentence counts as overlapping when its
    word-set Jaccard similarity with a sentence in a doc is >=
    threshold (default 0.85), or the sentences are identical after
    normalisation. Returns [{sentence, doc_title, similarity}]. This is
    a local similarity check against documents the user supplied — it is
    NOT a web plagiarism service and must be labelled as such."""
    def _norm_words(s):
        s = s.translate(_BN_DIGITS_MAP).lower()
        return set(re.findall(r"[\u0980-\u09FF]+|[a-z]+|[0-9]+", s))
    out = []
    for sent in split_sentences(text or ""):
        ws = _norm_words(sent)
        if len(ws) < 4:
            continue
        best = (0.0, "")
        for doc in docs:
            for dsent in split_sentences(doc.get("text") or ""):
                dws = _norm_words(dsent)
                if not dws:
                    continue
                inter = len(ws & dws)
                union = len(ws | dws)
                sim = inter / union if union else 0.0
                if sim > best[0]:
                    best = (sim, doc.get("title") or "")
        if best[0] >= threshold:
            out.append({"sentence": sent[:300], "doc_title": best[1],
                        "similarity": round(best[0], 2)})
    return out


# ---------- background scheduler (v3) ----------
# Jobs run only while the server is running (see app/scheduler.py).
# A job's outward effect must already have been approved by the user at
# scheduling time (e.g. a scheduled post the user previewed), OR the
# scheduled action only creates a preview/notification for later
# approval — never an unapproved send/post. Modules register executors
# in SCHEDULED_ACTIONS; the scheduler calls modules.execute_scheduled.

SCHEDULER_JOBS_DDL = """CREATE TABLE IF NOT EXISTS scheduler_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    payload TEXT NOT NULL DEFAULT '{}',
    run_at TEXT NOT NULL,
    repeat TEXT NOT NULL DEFAULT 'once',
    status TEXT NOT NULL DEFAULT 'pending',
    last_run TEXT,
    last_result TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
)"""


def schedule_job(conn, user_id, kind, payload, run_at, repeat=None):
    """Create a scheduler job. run_at: 'YYYY-MM-DD HH:MM:SS' (UTC).
    repeat: None/'once'/'daily'/'weekly'. Returns the job id."""
    import json as _json
    if repeat not in (None, "", "once", "daily", "weekly"):
        raise ValueError("repeat must be once, daily or weekly")
    conn.execute(SCHEDULER_JOBS_DDL)
    cur = conn.execute(
        "INSERT INTO scheduler_jobs (user_id, kind, payload, run_at, repeat) "
        "VALUES (?, ?, ?, ?, ?)",
        (user_id, kind, _json.dumps(payload or {}, ensure_ascii=False),
         run_at, repeat or "once"))
    return cur.lastrowid


def row_dicts(rows):
    return [dict(r) for r in rows]
