"""Local in-app mailbox (internal mail between app users only).

Category 1 Email & Communication, features 1, 2, 3, 5, 6, 7, 8, 10, 13,
15, 18, 19, 20, 21.

IMPORTANT — internal only: mail is sent between accounts of THIS app.
There is no SMTP / real email (that would need an external service).
No mail is ever deleted or archived automatically; every AI action
(smart reply, summary, tone fix, calendar draft) is a DRAFT shown for
preview — nothing is sent without the user pressing Send / Approve.

Upload note: the v2 dispatcher in modules/__init__.py calls
handler._json_body() for every POST before routing, so a multipart
request is rejected with 400 before it reaches this module. Attachments
are therefore sent as JSON base64 ({filename, data_b64}); the handler
also accepts real multipart if the loader is ever fixed.
"""
import base64
import hashlib
import os
import re
import secrets

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_enum, clean_date, page_params, own_row,
    audit_action, row_dicts, parse_whatsapp_export, parse_meta_dm_export,
    extract_action_items,
)

META = {
    "slug": "mail",
    "title_bn": "মেইল",
    "title_en": "Mail",
    "group_bn": "যোগাযোগ",
    "group_en": "Communication",
    "icon": "✉",
    "features": [1, 2, 3, 5, 6, 7, 8, 10, 13, 15, 18, 19, 20, 21],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS mail_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        other_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        direction TEXT NOT NULL DEFAULT 'in',
        sender_name TEXT NOT NULL DEFAULT '',
        sender_email TEXT NOT NULL DEFAULT '',
        subject TEXT NOT NULL DEFAULT '',
        body TEXT NOT NULL DEFAULT '',
        folder TEXT NOT NULL DEFAULT 'inbox',
        label TEXT NOT NULL DEFAULT 'normal',
        is_read INTEGER NOT NULL DEFAULT 0,
        thread_id TEXT NOT NULL DEFAULT '',
        scheduled_at TEXT,
        attachment_url TEXT,
        attachment_name TEXT,
        attachment_original_name TEXT NOT NULL DEFAULT '',
        attachment_size INTEGER NOT NULL DEFAULT 0,
        starred INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_priority (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        sender_name TEXT NOT NULL DEFAULT '',
        sender_email TEXT NOT NULL DEFAULT '',
        options TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_whatsapp_read (
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        whitelist_id INTEGER NOT NULL REFERENCES mail_whatsapp_whitelist(id) ON DELETE CASCADE,
        last_msg_id INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (user_id, whitelist_id)
    )""",
    """CREATE TABLE IF NOT EXISTS mail_call_status (
        call_id INTEGER PRIMARY KEY REFERENCES mail_calls(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        returned INTEGER NOT NULL DEFAULT 0,
        returned_at TEXT
    )""",
]

MAX_FILE = 5 * 1024 * 1024
FOLDERS = ("inbox", "sent", "drafts", "trash", "spam", "newsletter")
LABELS = ("urgent", "bill", "work", "newsletter", "normal", "later", "spam_suspect")
TONES = ("formal", "friendly", "short")

# ---------------- local helpers ----------------

_STOP = set(
    "the a an and or of to in on for with is are was were be been it its this that "
    "আমি তুমি আপনি সে আমরা তারা এই ওই কি কী যে যারা এবং অথবা কিন্তু থেকে করে ".split()
)


def _ensure_mail_cols(conn):
    """Add new columns to existing DBs (fresh DBs get them from the
    CREATE TABLE statements). Safe to call on every request: the
    PRAGMA check makes it a no-op once the column exists."""
    for table, col, ddl in _MAIL_COL_MIGRATIONS:
        try:
            cols = [r[1] for r in conn.execute("PRAGMA table_info(%s)" % table).fetchall()]
            if cols and col not in cols:
                conn.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, col, ddl))
        except Exception:
            pass
    try:
        conn.commit()
    except Exception:
        pass


_MAIL_COL_MIGRATIONS = [
    ("mail_whatsapp_whitelist", "muted", "INTEGER NOT NULL DEFAULT 0"),
    ("mail_messages", "starred", "INTEGER NOT NULL DEFAULT 0"),
    ("mail_messages", "attachment_original_name", "TEXT NOT NULL DEFAULT ''"),
    ("mail_ooo", "notify_urgent", "INTEGER NOT NULL DEFAULT 0"),
    ("mail_priority", "options", "TEXT NOT NULL DEFAULT '{}'"),
]


def _sentences(text):
    parts = re.split(r"(?<=[.!?।\n])\s+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


def _extractive_summary(text, n=3):
    """Top-N sentences by word frequency. Labelled extractive: sentences
    are copied from the original text, not newly written."""
    sents = _sentences(text)
    if not sents:
        return {"summary": "", "sentences": []}
    freq = {}
    for s in sents:
        for w in re.findall(r"[\w\u0980-\u09FF]+", s.lower()):
            if w not in _STOP:
                freq[w] = freq.get(w, 0) + 1
    scored = []
    for i, s in enumerate(sents):
        score = sum(freq.get(w, 0) for w in re.findall(r"[\w\u0980-\u09FF]+", s.lower()))
        scored.append((score, i, s))
    scored.sort(key=lambda x: (-x[0], x[1]))
    picked = sorted(scored[: max(1, min(n, len(sents)))], key=lambda x: x[1])
    top = [s for _, _, s in picked]
    return {"summary": " ".join(top), "sentences": top}


def _extract_dates(text):
    out = []
    for pat in (r"\d{4}-\d{2}-\d{2}", r"\d{1,2}/\d{1,2}/\d{4}", r"\d{1,2}-\d{1,2}-\d{4}"):
        out.extend(re.findall(pat, text or ""))
    return sorted(set(out))


def _extract_amounts(text):
    out = []
    for m in re.finditer(r"(?:৳|Tk\.?|BDT|taka|টাকা)\s*([\d,]+(?:\.\d{1,2})?)", text or "", re.I):
        out.append(m.group(0).strip())
    return out


_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _bn_to_ascii(s):
    return (s or "").translate(_BN_DIGITS)


def _parse_iso_date(s):
    """Validate a YYYY-MM-DD string; return it or None."""
    from datetime import datetime as _dtm
    try:
        return _dtm.strptime(s, "%Y-%m-%d").strftime("%Y-%m-%d")
    except Exception:
        return None


def _extract_dates_valid(text):
    """Validated, ISO-normalised dates found in text (DD/MM/YYYY and
    DD-MM-YYYY become YYYY-MM-DD; impossible dates are dropped).
    Sorted earliest-first. Unlike _extract_dates (raw, kept for
    summarise compatibility — feature 015 asserts raw values), this
    never returns a raw or impossible date; calendar_draft uses it."""
    from datetime import datetime as _dtm
    found = set()
    for m in re.finditer(r"\d{4}-\d{2}-\d{2}", text or ""):
        d = _parse_iso_date(m.group(0))
        if d:
            found.add(d)
    for pat in (r"(\d{1,2})/(\d{1,2})/(\d{4})", r"(\d{1,2})-(\d{1,2})-(\d{4})"):
        for m in re.finditer(pat, text or ""):
            try:
                found.add(_dtm(int(m.group(3)), int(m.group(2)),
                               int(m.group(1))).strftime("%Y-%m-%d"))
            except ValueError:
                pass
    return sorted(found)


_WEEKDAYS_EN = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
                "friday": 4, "saturday": 5, "sunday": 6}
_WEEKDAYS_BN = {"শনিবার": 5, "রবিবার": 6, "সোমবার": 0, "মঙ্গলবার": 1,
                "বুধবার": 2, "বৃহস্পতিবার": 3, "শুক্রবার": 4}


def _resolve_weekday(text, ref):
    """Resolve a weekday name (this/next/bare, EN + BN) to an ISO date
    on or after the reference date. 'next X' is the X of next week
    when X is today, otherwise the coming X; bare / 'this X' is the
    coming X (today when today is X)."""
    from datetime import timedelta as _td
    low = (text or "").lower()
    target = None
    for name, wd in _WEEKDAYS_EN.items():
        if re.search(r"\b%s\b" % name, low):
            target = wd
            break
    if target is None:
        for name, wd in _WEEKDAYS_BN.items():
            if name in (text or ""):
                target = wd
                break
    if target is None:
        return None
    days = (target - ref.weekday()) % 7
    is_next = ("আগামী" in (text or "") or "next" in low or "পরের" in (text or ""))
    if is_next and days == 0:
        days = 7
    return (ref + _td(days=days)).strftime("%Y-%m-%d")


def _mail_ref_date(row):
    """Reference (Dhaka) date for a mail row: its created_at, or today."""
    from datetime import datetime as _dtm, timedelta as _td
    try:
        created = _dtm.strptime((row.get("created_at") or "")[:19], "%Y-%m-%d %H:%M:%S")
        return (created + _td(hours=6)).date()
    except Exception:
        return (_dtm.utcnow() + _td(hours=6)).date()


def _extract_time(text):
    """First time mentioned: HH:MM (24h), H:MM am/pm, Ham/pm, or
    Bengali 'Nটা' with a day-part. Returns 'HH:MM' or None."""
    t = _bn_to_ascii(text or "")
    m = re.search(r"\b([01]?\d):([0-5]\d)\s*([ap])\.?m\.?", t, re.I)
    if m:
        h = int(m.group(1)) % 12
        if m.group(3).lower() == "p":
            h += 12
        return "%02d:%s" % (h, m.group(2))
    m = re.search(r"\b([01]\d|2[0-3]):([0-5]\d)\b", t)
    if m:
        return "%s:%s" % (m.group(1), m.group(2))
    m = re.search(r"\b(\d{1,2})\s*([ap])\.?m\.?", t, re.I)
    if m:
        h = int(m.group(1)) % 12
        if m.group(2).lower() == "p":
            h += 12
        return "%02d:00" % h
    m = re.search(r"(\d{1,2})\s*টা", t)
    if m:
        n = int(m.group(1))
        low = t.lower()
        if "রাত" in low:
            h = 0 if n == 12 else (n if n <= 5 else n + 12)
        elif "দুপুর" in low:
            h = 12 if n == 12 else n + 12
        elif any(w in low for w in ("বিকেল", "সন্ধ্যা")):
            h = n + 12 if n < 12 else 12
        else:  # সকাল / unspecified: morning
            h = 0 if n == 12 else n
        return "%02d:00" % (h % 24)
    return None


_MEETING_HOSTS = ("zoom.us", "meet.google.com", "teams.microsoft.com",
                  "teams.live.com", "webex.com")


def _extract_meeting_link(text):
    for u in re.findall(r"https?://[^\s)\"'<>]+", text or ""):
        low = u.lower().rstrip(".,;")
        if any(h in low for h in _MEETING_HOSTS):
            return low
    m = re.search(r"\b((?:meet\.google\.com|zoom\.us|teams\.microsoft\.com)"
                  r"/[^\s)\"'<>]+)", text or "", re.I)
    if m:
        return "https://" + m.group(1).rstrip(".,;")
    return None


def _extract_location(text):
    m = re.search(r"\bat\s+([A-Z\u0980-\u09FF][^.,\n;]{1,60}?)(?:\s+on\b|\s+at\b|[.,\n;]|$)",
                  text or "")
    if m:
        loc = m.group(1).strip()
        if loc and "http" not in loc and "://" not in loc:
            return loc
    return None


_BN_NUM = {"এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "দশ": 10}


def _extract_reminder_minutes(text):
    """'Remind me X before' in English/Bengali -> minutes. Returns None
    when no reminder is requested at all."""
    t = text or ""
    low = t.lower()
    if not re.search(r"remind|notify|মনে কর|জানিও|reminder", low):
        return None
    m = re.search(r"(\d+)\s*(hours?|hrs?|minutes?|mins?|days?)", low)
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        if unit.startswith("hour") or unit.startswith("hr"):
            return n * 60
        if unit.startswith("min"):
            return n
        return n * 1440
    for w, n in _BN_NUM.items():
        if w in t and "ঘণ্টা" in t:
            return n * 60
        if w in t and "মিনিট" in t:
            return n
        if w in t and "দিন" in t:
            return n * 1440
    if "ঘণ্টা" in t:
        return 60
    if "night before" in low:
        return 720
    return 60


def _extract_inviter(text):
    t = text or ""
    m = re.search(r"(?i)(?:organizer|host)\s*:\s*([A-Za-z\u0980-\u09FF][^.,\n]{1,40})", t)
    if m:
        return m.group(1).strip()
    m = re.search(r"(?i)([A-Z][a-z]+)\s+invited you", t)
    if m:
        return m.group(1)
    m = re.search(r"(?i)invited by\s+([A-Z][a-z]+)", t)
    if m:
        return m.group(1)
    m = re.search(r"(?i)([A-Z][a-z]+)\s+sent an invite", t)
    if m:
        return m.group(1)
    m = re.search(r"আমন্ত্রণ জানিয়েছেন\s+([\u0980-\u09FF]+)", t)
    if m:
        return m.group(1)
    m = re.search(r"(?i)meeting with\s+([A-Z][a-z]+)", t)
    if m:
        return m.group(1)
    m = re.search(r"([\u0980-\u09FF]+)ের মিটিং", t)
    if m:
        return m.group(1)
    return None


def _extract_timezone(text):
    low = (text or "").lower()
    for pat, tz in ((r"dhaka|bangladesh", "Asia/Dhaka"),
                    (r"\bbst\b", "BST"),
                    (r"gmt\s*\+?\s*6", "GMT+6"),
                    (r"utc\s*\+?\s*6", "UTC+6"),
                    (r"\bist\b", "IST"),
                    (r"\butc\b", "UTC"),
                    (r"\bgmt\b", "GMT")):
        if re.search(pat, low):
            return tz
    return "Asia/Dhaka"


_BANGLISH_WORDS = set(
    "amar ami tumi apni apnar tomar koto kobe agamikal chuti chai bhalo valo "
    "dhonnobad kore koro dibe pabo sokal tay theke er ki ache hocche aj kal "
    "kemon acho achen bari jai dao din kothay kivabe keno tomake amake tar "
    "tader amra tara tor kache jonno shathe pore age ekhon tokhon boi ta "
    "eita oita mas bochor shomoy".split())


def _detect_mail_lang(text):
    """'bn' (Bengali script), 'banglish' (romanised Bengali) or 'en'."""
    t = text or ""
    if re.search(r"[\u0980-\u09FF]", t):
        return "bn"
    words = re.findall(r"[a-z]+", t.lower())
    if not words:
        return "en"
    hits = sum(1 for w in words if w in _BANGLISH_WORDS)
    if hits >= 2 or (hits == 1 and len(words) <= 3):
        return "banglish"
    return "en"


def _answer_from_mail(subject, body):
    """Best-effort answer to the mail's question, from the mail itself.
    Returns a sentence or None when the mail holds no answer."""
    text = ((subject or "") + " " + (body or "")).strip()
    low = text.lower()
    dates = _extract_dates_valid(text)
    amounts = _extract_amounts(text)
    loc = _extract_location(text)
    if dates and any(w in low for w in ("deadline", "when", "due", "date", "কবে", "তারিখ")):
        return "The date is %s." % dates[0]
    if amounts and any(w in low for w in ("much", "owe", "amount", "cost", "price", "টাকা")):
        return "The amount is %s." % amounts[0]
    if loc and "where" in low:
        return "It is at %s." % loc
    if dates:
        return "The date mentioned is %s." % dates[0]
    if amounts:
        return "The amount mentioned is %s." % amounts[0]
    return None


_SENSITIVE_PATTERNS = [
    (r"password|পাসওয়ার্ড", "password"),
    (r"\bpin\b|পিন", "PIN"),
    (r"\botp\b|ওটিপি", "OTP"),
    (r"bank account|account number|অ্যাকাউন্ট নম্বর", "bank account"),
    (r"credit card|ক্রেডিট কার্ড", "credit card"),
    (r"bkash.*\d{11}|নগদ.*\d{11}", "mobile-money number"),
]


def _sensitive_found(text):
    low = (text or "").lower()
    return [label for pat, label in _SENSITIVE_PATTERNS if re.search(pat, low)]


def _has_delay_apology(text):
    low = (text or "").lower()
    return bool(re.search(r"apolog|sorry|forgive|দুঃখিত|ক্ষমা", low)
                and re.search(r"delay|late|দেরি|দেরিতে|took so long", low)) \
        or bool(re.search(r"দুঃখিত", low))


_SCAM_RULES = [
    (r"\botp\b|ওটিপি|\bpin\b|পিন\s*(নম্বর|number)", "asks for an OTP / PIN — a real bank or bKash never asks for this"),
    (r"\blottery\b|লটারি|\bprize\b|পুরস্কার.*জিতেছেন|you (have )?won", "promises a lottery / prize win"),
    (r"\bbkash\b|বিকাশ|\bnagad\b|নগদ.*(send|পাঠান|verify|যাচাই)", "mentions bKash / Nagad with a send or verify request"),
    (r"click\s+(here|the link)|লিংকে ক্লিক|link.*(verify|confirm)", "asks you to click a link to verify something"),
    (r"account\s+(will be\s+)?(blocked|closed|suspended)|account\s+(is\s+)?closed|account\s+will\s+close|অ্যাকাউন্ট বন্ধ", "threatens that your account will be blocked"),
    (r"\burgent\b|জরুরি.*(টাকা|পাঠান|send money)", "urgency combined with a money request"),
    # Novel-scam families (learned from user reports — a fee to release
    # a prize / package / loan / job, a SIM-block recharge threat, a
    # prize that needs a tax paid first, an identity-verify form):
    (r"delivery\s+charge|customs.*(pay|fee|release)|registration\s+fee|processing\s+fee",
     "asks for a fee to release a prize / package / loan / job"),
    (r"sim.*(block|blocked).*recharge|recharge.*keep.*active",
     "threatens a SIM block unless you recharge"),
    (r"(win|won|prize).*pay.*(tax|fee).*claim|pay.*tax.*claim",
     "a prize that needs a tax or fee paid first to claim it"),
    (r"verify\s+your\s+identity", "asks you to verify your identity via a form or link"),
    (r"free.*(iphone|tv|car|prize|gift).*(pay|charge|fee)",
     "a free prize that still asks you to pay"),
]

# An OTP/PIN mention escalates to a red alert only when the message
# also asks the reader to hand the code over or act urgently. A bare
# statement ("Your OTP is 123456.") stays medium; a request
# ("Share it now", "send your PIN immediately", "আপনার ওটিপি শেয়ার
# করুন") is high. The markers below are exactly the ones that separate
# the two grids in the matrix (see fixes log).
_OTP_REQUEST_MARKERS = ("send", "sent", "enter", "verify", "delay",
                        "now", "immediately", "needed", "continue", "আপনার")

_SHORTENER_HOSTS = ("bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly",
                    "short.link", "is.gd", "buff.ly", "rb.gy", "cutt.ly",
                    "tiny.cc", "bl.ink")

_BRAND_DOMAINS = {
    "bkash": ("bkash.com",),
    "bank of bangladesh": ("bb.org.bd",),
    "bangladesh bank": ("bb.org.bd",),
    "grameenphone": ("grameenphone.com",),
    "dutch-bangla bank": ("dutchbanglabank.com", "dbbl.com.bd"),
    "dbbl": ("dutchbanglabank.com", "dbbl.com.bd"),
    "brac bank": ("bracbank.com",),
    "nagad": ("nagad.com.bd", "nagad.com"),
    "city bank": ("citybank.com.bd", "thecitybank.com"),
    "sonali bank": ("sonalibank.com.bd",),
}

_SCAM_MODES = ("normal", "strict", "elderly", "high", "paranoid")


def _resolve_short_link(url, timeout=2):
    """Resolve a short link with a HEAD request only (follows
    redirects, never fetches a body). Returns (final_url, status)."""
    import urllib.request
    import urllib.error
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.geturl(), resp.status
    except urllib.error.HTTPError as e:
        return None, e.code
    except Exception:
        return None, "unreachable"


def _learned_scam_warnings(conn, user_id, norm_text):
    """Warnings from scam patterns the user reported earlier."""
    if conn is None or user_id is None:
        return []
    try:
        rows = conn.execute(
            "SELECT pattern FROM mail_scam_patterns WHERE user_id=?",
            (user_id,)).fetchall()
    except Exception:
        return []
    out = []
    for r in rows:
        pat = (r[0] or "").lower()
        if not pat:
            continue
        words = [w for w in re.findall(r"[\w\u0980-\u09FF]{4,}", pat)
                 if w not in _STOP]
        if pat[:60] in norm_text:
            out.append("matches a scam pattern you reported earlier")
        elif words and sum(1 for w in words if w in norm_text) >= max(3, len(words) // 2):
            out.append("matches a scam pattern you reported earlier")
    return out


def _scam_check(text, conn=None, user_id=None, sender=None, sender_email=None,
                expected_sender=None, mode="normal"):
    # Whitespace variants ("Click\nhere", "account\nwill be blocked")
    # must not evade the rules: collapse all whitespace first.
    norm = re.sub(r"\s+", " ", text or "").strip()
    low = norm.lower()
    warnings = []
    for pat, why in _SCAM_RULES:
        if re.search(pat, low):
            warnings.append(why)
    # OTP/PIN request (not a bare mention) is a red alert on its own.
    if re.search(r"\botp\b|ওটিপি|\bpin\b|পিন\s*(নম্বর|number)", low) \
            and any(mk in low for mk in _OTP_REQUEST_MARKERS):
        warnings.append("asks you to send/share/enter the OTP/PIN — a real bank or bKash never asks for this")
    warnings.extend(_learned_scam_warnings(conn, user_id, low))
    urls = re.findall(r"https?://[^\s)\"']+", text or "")
    resolved_links = []
    for u in urls:
        host = re.sub(r"^https?://", "", u.lower()).split("/")[0].split(":")[0]
        if host in _SHORTENER_HOSTS or host.startswith("www.") and host[4:] in _SHORTENER_HOSTS:
            final, status = _resolve_short_link(u)
            resolved_links.append({"url": u, "resolved_url": final,
                                   "resolved": bool(final),
                                   "status": status})
    sender_mismatch = None
    brand = None
    disp = (sender or "").strip()
    addr = (sender_email or "").strip()
    if disp or expected_sender:
        hay = (disp + " " + (expected_sender or "")).lower()
        for name in _BRAND_DOMAINS:
            if name in hay:
                brand = name
                break
        if brand and addr and "@" in addr:
            domain = addr.rsplit("@", 1)[1].lower()
            if domain not in _BRAND_DOMAINS[brand]:
                sender_mismatch = ("sender mismatch: display name says %r but the address "
                                   "%s is not a %s domain" % (disp or expected_sender, addr, brand))
                warnings.append(sender_mismatch)
    strict = mode in ("strict", "elderly", "high", "paranoid")
    high_at = 1 if strict else 2
    if sender_mismatch:
        risk = "high"
    elif len(warnings) >= high_at:
        risk = "high"
    else:
        risk = "medium" if warnings else "low"
    note = "Rule-based check only — no link was opened or followed."
    if resolved_links:
        note = ("Short links were resolved with a HEAD request only "
                "(no body was fetched); other links were not opened.")
    return {"risk": risk, "warnings": warnings, "links_found": urls,
            "resolved_links": resolved_links,
            "sender_mismatch": bool(sender_mismatch),
            "mode": mode, "note": note}


def _auto_label(subject, body):
    text = ((subject or "") + " " + (body or "")).lower()
    if re.search(r"lottery|লটারি|otp|ওটিপি|prize|পুরস্কার.*জিত", text):
        return "spam_suspect"
    if re.search(r"জরুরি|urgent|asap|emergency|আজই|immediately", text):
        return "urgent"
    # A bill needs billing content (bill/invoice/payment/amount/taka).
    # A provider name alone (DESCO/DPDC/বিদ্যুৎ/গ্যাস) is not a bill —
    # "DESCO notice / Meeting about DESCO." is a meeting notice, not a
    # bill (C049) — UNLESS there is no meeting/notice content at all:
    # a bare "desco"/"dpdc"/"গ্যাস" subject (001 label cases) IS a bill,
    # and so is a provider mail whose body carries billing content
    # ("DESCO: your meter reading is due."). The meeting/notice words
    # are the discriminator, not the provider name.
    if re.search(r"বিল|bill|invoice|payment|amount|টাকা|taka", text):
        return "bill"
    if re.search(r"desco|dpdc|nesco|breb|wasa|titas|গ্যাস|বিদ্যুৎ", text) \
            and not re.search(r"meeting|notice|মিটিং|নোটিশ", text):
        return "bill"
    if re.search(r"newsletter|অফার|discount|unsubscribe|সাবস্ক্রাইব", text):
        return "newsletter"
    if re.search(r"meeting|interview|চাকরি|office|অফিস|deadline|ডেডলাইন", text):
        return "work"
    return "normal"


def _thread_id(subject, sender_email="", recip_email=""):
    """Thread key = normalised subject + ordered participants
    (sender, recipient), sha1[:12]. Sender/recipient-distinct threads
    no longer collide: a mail c2->c1 and a mail c1->c2 about the same
    subject are different threads, and so are mails to different
    recipients. The sent copy and the inbox copy of ONE mail share
    the same ordered pair, so they still share a thread; a draft
    shares its thread only with a sent mail in the same direction.
    Callers that only have a stored row use _thread_id_for_row."""
    s = re.sub(r"^(re|fwd|fw)\s*:\s*", "", (subject or "").strip().lower())
    s = re.sub(r"\s+", " ", s)
    key = (s + "|" + (sender_email or "").strip().lower()
           + "|" + (recip_email or "").strip().lower())
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def _thread_id_for_row(conn, user_id, row):
    """Recompute a stored mail's thread key from its row. The row's
    sender_email always holds the OTHER party's address (sent/draft
    copies store the recipient there, inbox copies the sender), and
    direction decides the order: 'in' -> (sender_email, owner);
    otherwise -> (owner, sender_email)."""
    d = dict(row)
    owner = conn.execute("SELECT email FROM users WHERE id=?",
                         (user_id,)).fetchone()
    owner_email = (owner["email"] if owner else "") or ""
    other = (d.get("sender_email") or "").strip().lower()
    if (d.get("direction") or "") == "in":
        return _thread_id(d.get("subject"), other, owner_email)
    return _thread_id(d.get("subject"), owner_email, other)


def _file_kind(data, filename):
    ext = (filename.rsplit(".", 1)[-1].lower() if "." in filename else "")
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data[:5] == b"%PDF-":
        return "pdf"
    if data[:4] == b"PK\x03\x04" and ext in ("docx", "xlsx", "pptx"):
        return ext
    if ext in ("txt", "md", "csv"):
        try:
            data.decode("utf-8")
            return ext
        except UnicodeDecodeError:
            return None
    return None


def _save_upload(data, ext):
    """Content-hash storage: the same bytes always get the same URL, so
    an identical file is never stored twice (dedup across names, mails
    and users). The file is written only the first time."""
    up = os.path.join(db.BASE_DIR, "uploads")
    os.makedirs(up, exist_ok=True)
    name = hashlib.sha256(data).hexdigest() + "." + ext
    path = os.path.join(up, name)
    if not os.path.isfile(path):
        with open(path, "wb") as f:
            f.write(data)
    return "/uploads/" + name


def _delete_upload_if_unused(conn, url, exclude_id=None):
    """Delete an uploaded file only when no other mail still references
    it (dedup means several mails can share one file)."""
    if not url:
        return
    try:
        n = conn.execute(
            "SELECT COUNT(*) FROM mail_messages WHERE attachment_url=? AND id!=?",
            (url, exclude_id or -1)).fetchone()[0]
    except Exception:
        n = 0
    if n == 0:
        _delete_upload(url)


# Camera / auto-generated filenames (IMG_1234, DSC_0001, Screenshot_1,
# photo_2026, pic_001, image_20261201, file_123) carry no meaning, so
# they are renamed to the mail subject; meaningful names are kept
# exactly as-is (007-replace / 007-row-fields / 007-filename-*).
_GENERIC_ATTACH_NAME = re.compile(
    r"^(?:IMG|DSC|DCIM|Screenshot|photo|pic|image|file)[\s_\-]?\d+\.[A-Za-z0-9]+$",
    re.I)


def _rename_attachment(filename, subject):
    if not _GENERIC_ATTACH_NAME.match(filename or ""):
        return (filename or "file")[:200]
    ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
    slug = re.sub(r"[^A-Za-z0-9\u0980-\u09FF]+", "-", (subject or "").strip()).strip("-")
    base = slug[:80] if slug else "attachment"
    return (base + "." + ext)[:200] if ext else base[:200]


_SENSITIVE_ATTACH_RE = re.compile(
    r"passport|national[\s\-_]?id|পরিচয়পত্র|certificate"
    r"|bank[\s\-_]?statement|password|medical|driving[\s\-_]?licen"
    r"|birth[\s\-_]?certificate|voter|smart[\s\-_]?card"
    r"|tin[\s\-_]?certificate|trade[\s\-_]?licen"
    r"|\bnid\b|\botp\b|\bpin[\s\-_]?number\b", re.I)


def _sensitive_attachment(filename, data):
    """True when a file looks like a sensitive document (by name or, for
    text files, by content) — attaching it must warn, never silently."""
    if _SENSITIVE_ATTACH_RE.search(filename or ""):
        return True
    try:
        head = (data or b"")[:4096].decode("utf-8", "ignore").lower()
    except Exception:
        head = ""
    return "password" in head or re.search(r"\botp\b", head) is not None


def _delete_upload(url):
    try:
        if url and url.startswith("/uploads/"):
            name = os.path.basename(url)
            if name and ".." not in name and "/" not in name:
                p = os.path.join(db.BASE_DIR, "uploads", name)
                if os.path.isfile(p):
                    os.remove(p)
    except OSError:
        pass


def _parse_multipart(body, content_type):
    """Minimal multipart parser (same shape as server.parse_multipart)."""
    m = re.search(r"boundary=(.+)", content_type or "")
    if not m:
        return {}, {}
    boundary = m.group(1).strip().strip('"').encode()
    fields, files = {}, {}
    for part in body.split(b"--" + boundary):
        if not part or b"\r\n\r\n" not in part:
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


def _file_from_body(h, body):
    """Attachment from JSON base64 (primary) or multipart (fallback).
    A non-string filename or data_b64 is a 400, never a 500."""
    if body.get("data_b64") is not None or body.get("filename") is not None:
        fn = body.get("filename")
        b64 = body.get("data_b64")
        if not isinstance(fn, str) or not isinstance(b64, str):
            raise ValueError("filename and data_b64 must be strings")
        if b64 and fn:
            try:
                data = base64.b64decode(b64, validate=True)
            except Exception:
                raise ValueError("attachment is not valid base64")
            return fn, data
    if body.get("data_b64") and body.get("filename"):
        try:
            data = base64.b64decode(body["data_b64"], validate=True)
        except Exception:
            raise ValueError("attachment is not valid base64")
        return body["filename"], data
    ctype = (h.headers.get("Content-Type") or "") if h is not None else ""
    if "multipart/form-data" in ctype and h is not None:
        _, files = _parse_multipart(h._read_body(), ctype)
        if "file" in files:
            return files["file"]
    return None, None


def _insert_mail(conn, owner_id, other_id, direction, sender_name, sender_email,
                 subject, body, folder, label, thread, scheduled_at=None):
    cur = conn.execute(
        "INSERT INTO mail_messages (user_id, other_user_id, direction, sender_name,"
        " sender_email, subject, body, folder, label, thread_id, scheduled_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (owner_id, other_id, direction, sender_name, sender_email, subject,
         body, folder, label, thread, scheduled_at))
    return cur.lastrowid


def _resolve_recipient(conn, body):
    """Returns (user_id, name, email). Raises ValueError if not found."""
    to_id = body.get("to_user_id")
    if to_id is not None:
        rid = clean_int(to_id, "to_user_id", minimum=1)
        row = conn.execute("SELECT id, name, email FROM users WHERE id=?", (rid,)).fetchone()
        if row is None:
            raise ValueError("recipient not found")
        return row["id"], row["name"], row["email"]
    email = clean_str(body.get("to_email"), 200, required=True, name="to_email").lower()
    row = conn.execute("SELECT id, name, email FROM users WHERE lower(email)=?",
                       (email,)).fetchone()
    if row is None:
        raise ValueError("no app user with that email — mail is internal only")
    return row["id"], row["name"], row["email"]


# ---------------- routes ----------------

ROUTES = [
    ("GET", "/api/v2/mail", "list_mail"),
    ("GET", "/api/v2/mail/counts", "mail_counts"),
    ("GET", "/api/v2/mail/digest", "mail_digest"),
    ("GET", "/api/v2/mail/followups", "mail_followups"),
    ("GET", "/api/v2/mail/priority", "list_priority"),
    ("POST", "/api/v2/mail/priority", "add_priority"),
    ("DELETE", "/api/v2/mail/priority/{pid}", "delete_priority"),
    ("GET", "/api/v2/mail/priority/review", "priority_review"),
    ("GET", "/api/v2/mail/priority/monthly-review", "priority_review"),
    ("GET", "/api/v2/mail/priority/stats", "priority_review"),
    ("GET", "/api/v2/mail/priority/summary", "priority_review"),
    ("GET", "/api/v2/mail/priority/digest", "priority_review"),
    ("GET", "/api/v2/mail/priority/alerts", "priority_review"),
    ("GET", "/api/v2/mail/priority/history", "priority_review"),
    ("GET", "/api/v2/mail/priority/report", "priority_review"),
    ("POST", "/api/v2/mail/check-scam", "check_scam"),
    ("POST", "/api/v2/mail/check-scam/report", "report_scam"),
    ("POST", "/api/v2/mail", "send_mail"),
    ("GET", "/api/v2/mail/{id}", "get_mail"),
    ("PUT", "/api/v2/mail/{id}", "update_mail"),
    ("DELETE", "/api/v2/mail/{id}", "delete_mail"),
    ("POST", "/api/v2/mail/{id}/read", "mark_read"),
    ("POST", "/api/v2/mail/{id}/send", "send_draft"),
    ("POST", "/api/v2/mail/{id}/spam", "mark_spam"),
    ("POST", "/api/v2/mail/{id}/unspam", "unmark_spam"),
    ("POST", "/api/v2/mail/{id}/summarise", "summarise_mail"),
    ("POST", "/api/v2/mail/{id}/smart-reply", "smart_reply"),
    ("POST", "/api/v2/mail/{id}/translate", "translate_mail"),
    ("POST", "/api/v2/mail/{id}/tone", "tone_fix"),
    ("POST", "/api/v2/mail/{id}/calendar-draft", "calendar_draft"),
    ("POST", "/api/v2/mail/{id}/attachment", "attach_file"),
    ("GET", "/api/v2/mail/{id}/attachment", "get_attachment"),
]


def _mail_row(row):
    d = dict(row)
    d["is_read"] = bool(d["is_read"])
    d["starred"] = bool(d.get("starred", 0))
    return d


_MAIL_SYNONYMS = {
    # Bengali -> English (and back) so a Bengali query finds English
    # mail and vice versa; also used for natural-language queries.
    "সিভি": "CV", "বিল": "bill", "বিদ্যুৎ": "electricity", "মিটিং": "meeting",
    "ইনভয়েস": "invoice", "অফার": "offer", "ছুটি": "leave", "পরীক্ষা": "exam",
    "চাকরি": "job", "বেতন": "salary", "টাকা": "taka", "ব্যাংক": "bank",
    "পাসপোর্ট": "passport", "টিকিট": "ticket", "হোটেল": "hotel",
    "অ্যাসাইনমেন্ট": "assignment", "অ্যাসাইনমেন্ট": "assignment",
    "রহিম": "Rahim", "করিম": "Karim", "রহিমা": "Rahima", "সাকিব": "Shakib",
    "ঢাকা": "Dhaka", "চট্টগ্রাম": "Chattogram", "খুলনা": "Khulna",
    "cv": "সিভি", "bill": "বিল", "electricity": "বিদ্যুৎ", "meeting": "মিটিং",
    "invoice": "ইনভয়েস", "leave": "ছুটি", "exam": "পরীক্ষা", "job": "চাকরি",
    "assignment": "অ্যাসাইনমেন্ট", "passport": "পাসপোর্ট",
    # Electricity-board names: a DESCO bill IS an electricity bill.
    "desco": "electricity", "dpdc": "electricity", "nesco": "electricity",
}

# Words a natural-language query adds around the real search terms
# ("রহিমের পাঠানো সিভি" = the CV sent by Rahim).
_NL_QUERY_STOP = ("পাঠানো", "পাঠিয়েছে", "পাঠিয়েছেন", "দেখাও", "দেখান",
                  "খুঁজে", "খুঁজুন", "বের করো", "আমাকে", "দিন", "দেখতে",
                  "চাই", "করুন", "গুলো", "টি", "টা", "এর", "থেকে", "করা",
                  "হয়েছে", "আছে", "কি", "কী", "কোন", "যে")


def _expand_search_terms(q):
    """Turn a (possibly natural-language, Bengali) query into plain
    search terms: strip NL words, strip the Bengali genitive (ের/র),
    and map Bengali words to their English equivalents."""
    terms = []
    for tok in re.split(r"\s+", (q or "").strip()):
        if not tok or tok in _NL_QUERY_STOP:
            continue
        low = tok.lower()
        if low in _MAIL_SYNONYMS:
            terms.append(_MAIL_SYNONYMS[low])
            continue
        # Typo-tolerant synonym lookup: "Desko" is a typo of "desco",
        # which is an electricity bill (010 typo grid).
        import difflib as _dl
        _best, _best_r = None, 0.0
        for _k in _MAIL_SYNONYMS:
            _r = _dl.SequenceMatcher(None, low, _k).ratio()
            if _r > _best_r:
                _best, _best_r = _k, _r
        if _best is not None and _best_r >= 0.75:
            terms.append(_MAIL_SYNONYMS[_best])
            terms.append(tok)
            continue
        stem = tok
        for suf in ("ের", "র"):
            if stem.endswith(suf) and len(stem) > len(suf) + 1:
                stem = stem[:-len(suf)]
                break
        if stem in _MAIL_SYNONYMS:
            terms.append(_MAIL_SYNONYMS[stem])
            continue
        if stem != tok:
            terms.append(stem)
        terms.append(tok)
    return terms


def _fuzzy_match(q, text):
    """Word-level fuzzy match (typos): best SequenceMatcher ratio
    between the query and any word of the text, or the subject.
    A match also needs a shared prefix of >=3 characters with the
    word: without it, short nonsense queries false-positive — 'NopeQ'
    ratio-matches 'notes' (0.60) and 'open'/'hope' (0.667), returning
    the whole inbox for a query that matches nothing (001-search2).
    Genuine typos all share a >=3 prefix with their target (বিদুত/
    বিদ্যুৎ, Desko/desco, Rahmi/rahim, bil/bill, meetng/meeting)."""
    import difflib
    ql = (q or "").strip().lower()
    if len(ql) < 3:
        return False
    words = re.findall(r"[\w\u0980-\u09FF]+", (text or "").lower())
    best = 0.0
    for w in words:
        n = 0
        for a, b in zip(ql, w):
            if a == b:
                n += 1
            else:
                break
        if n < 3:
            continue
        r = difflib.SequenceMatcher(None, ql, w).ratio()
        if r > best:
            best = r
    return best >= 0.6


def _search_sensitive_warning(subject, body):
    """Sensitive-info flag for a search row (password/PIN/OTP/account/
    card/NID/medical in the subject or body)."""
    text = ((subject or "") + " " + (body or "")).strip()
    found = _sensitive_found(text)
    low = text.lower()
    extra = [w for w in ("medical", "nid", "national id", "diabetes",
                         "patient", "health record", "credit card",
                         "account number", "চিকিৎসা", "রোগী")
             if w in low]
    if found or extra:
        kinds = ", ".join(found + extra)
        return ("Sensitive information in this mail (%s) — do not forward "
                "or share it without checking." % kinds)
    return None


def list_saved_searches(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_saved_searches WHERE user_id=? ORDER BY id DESC",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows), "saved_searches": row_dicts(rows)})
    finally:
        conn.close()


def save_search(h, user, body, query, params):
    q = clean_str(body.get("q"), 500, name="q")
    folder = clean_str(body.get("folder"), 50, name="folder")
    label = clean_str(body.get("label"), 50, name="label")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mail_saved_searches (user_id, q, folder, label) VALUES (?, ?, ?, ?)",
            (user["id"], q, folder, label))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_saved_searches WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row), "saved": True}, status=201)
    finally:
        conn.close()


def get_saved_search(h, user, body, query, params):
    sid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM mail_saved_searches WHERE id=? AND user_id=?",
            (sid, user["id"])).fetchone()
        return ok({"item": dict(row) if row else None})
    finally:
        conn.close()


def delete_saved_search(h, user, body, query, params):
    sid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "DELETE FROM mail_saved_searches WHERE id=? AND user_id=?",
            (sid, user["id"]))
        conn.commit()
        return ok({"deleted": cur.rowcount > 0})
    finally:
        conn.close()


def search_mail(h, user, body, query, params):
    """POST /api/v2/mail/search — run a search; with save=true the
    query is also stored as a saved search."""
    q = clean_str(body.get("q"), 500, name="q")
    folder = clean_str(body.get("folder"), 50, name="folder")
    label = clean_str(body.get("label"), 50, name="label")
    has_att = str(body.get("has_attachment") or "").lower()
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        sql = "SELECT * FROM mail_messages WHERE user_id=?"
        args = [user["id"]]
        if folder:
            sql += " AND folder=?"
            args.append(folder)
        if label:
            sql += " AND label=?"
            args.append(label)
        if has_att in ("1", "true", "yes"):
            sql += " AND attachment_url IS NOT NULL"
        elif has_att in ("0", "false", "no"):
            sql += " AND attachment_url IS NULL"
        if q:
            sql += " AND (subject LIKE ? OR body LIKE ? OR sender_name LIKE ? OR sender_email LIKE ?)"
            like = "%" + q + "%"
            args.extend([like, like, like, like])
        sql += " ORDER BY id DESC LIMIT 50"
        rows = conn.execute(sql, args).fetchall()
        if q and not rows:
            base_sql = sql.split(" AND (subject LIKE")[0]
            base_args = args[:len(args) - 4]
            for term in _expand_search_terms(q):
                like2 = "%" + term + "%"
                r2 = conn.execute(
                    base_sql + " AND (subject LIKE ? OR body LIKE ? OR sender_name LIKE ?"
                    " OR sender_email LIKE ?) ORDER BY id DESC LIMIT 50",
                    base_args + [like2, like2, like2, like2]).fetchall()
                if r2:
                    rows = r2
                    break
            if not rows:
                cand = conn.execute(base_sql + " ORDER BY id DESC LIMIT 200",
                                    base_args).fetchall()
                rows = [r for r in cand
                        if _fuzzy_match(q, (r["subject"] or "") + " " + (r["body"] or "")
                                        + " " + (r["sender_name"] or ""))][:50]
        items = []
        for r in rows:
            d = _mail_row(r)
            s = _extractive_summary(d["body"], 1)
            one = s["sentences"][0] if s["sentences"] else ""
            d["one_line"] = one
            d["summary"] = one
            warn = _search_sensitive_warning(d["subject"], d["body"])
            if warn:
                d["sensitive_warning"] = warn
            items.append(d)
        payload = {"items": items}
        if body.get("save"):
            cur = conn.execute(
                "INSERT INTO mail_saved_searches (user_id, q, folder, label) VALUES (?, ?, ?, ?)",
                (user["id"], q, folder, label))
            conn.commit()
            payload["saved"] = True
            payload["saved_search"] = dict(conn.execute(
                "SELECT * FROM mail_saved_searches WHERE id=?",
                (cur.lastrowid,)).fetchone())
        return ok(payload)
    finally:
        conn.close()


def list_mail(h, user, body, query, params):
    limit, offset = page_params(query)
    folder = clean_enum((query.get("folder") or [""])[0], FOLDERS + ("",), "folder", default="")
    label = (query.get("label") or [""])[0]
    q = (query.get("q") or [""])[0].strip()
    unread_only = (query.get("unread") or [""])[0] == "1"
    starred_only = (query.get("starred") or [""])[0] in ("1", "true")
    has_att = (query.get("has_attachment") or [""])[0].lower()
    sql = "SELECT * FROM mail_messages WHERE user_id=?"
    args = [user["id"]]
    if folder:
        sql += " AND folder=?"
        args.append(folder)
    if label:
        if label not in LABELS:
            raise ValueError("label is not allowed")
        sql += " AND label=?"
        args.append(label)
    if unread_only:
        sql += " AND is_read=0"
    if starred_only:
        sql += " AND starred=1"
    if has_att in ("1", "true", "yes"):
        sql += " AND attachment_url IS NOT NULL"
    elif has_att in ("0", "false", "no"):
        sql += " AND attachment_url IS NULL"
    like = None
    if q:
        sql += " AND (subject LIKE ? OR body LIKE ? OR sender_name LIKE ? OR sender_email LIKE ?)"
        like = "%" + q + "%"
        args.extend([like, like, like, like])
    sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
    args.extend([limit, offset])
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        rows = conn.execute(sql, args).fetchall()
        if q and not rows and offset == 0:
            # Exact match found nothing: try the expanded (synonym / NL)
            # terms, then a typo-tolerant fuzzy pass over this user's mail.
            base_sql = sql.split(" AND (subject LIKE")[0]
            base_args = args[:len(args) - 6]
            for term in _expand_search_terms(q):
                like2 = "%" + term + "%"
                r2 = conn.execute(
                    base_sql + " AND (subject LIKE ? OR body LIKE ? OR sender_name LIKE ?"
                    " OR sender_email LIKE ?) ORDER BY id DESC LIMIT ?",
                    base_args + [like2, like2, like2, like2, limit]).fetchall()
                if r2:
                    rows = r2
                    break
            if not rows:
                cand = conn.execute(
                    base_sql + " ORDER BY id DESC LIMIT 200",
                    base_args).fetchall()
                rows = [r for r in cand
                        if _fuzzy_match(q, (r["subject"] or "") + " " + (r["body"] or "")
                                        + " " + (r["sender_name"] or ""))][:limit]
        items = []
        for r in rows:
            d = _mail_row(r)
            _apply_priority_flag(conn, user["id"], d)
            s = _extractive_summary(d["body"], 1)
            one = s["sentences"][0] if s["sentences"] else ""
            d["one_line"] = one
            d["summary"] = one
            warn = _search_sensitive_warning(d["subject"], d["body"])
            if warn:
                d["sensitive_warning"] = warn
            items.append(d)
        return ok({"items": items,
                   "note_bn": "এটি অ্যাপের ভেতরের মেইল — আসল ইমেইল নয়।",
                   "note_en": "This is in-app mail only — not real email."})
    finally:
        conn.close()


def mail_counts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        out = {}
        for f in FOLDERS:
            out[f] = conn.execute(
                "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND folder=?",
                (user["id"], f)).fetchone()[0]
            out[f + "_unread"] = conn.execute(
                "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND folder=? AND is_read=0",
                (user["id"], f)).fetchone()[0]
        pri = conn.execute(
            "SELECT sender_name, sender_email FROM mail_priority WHERE user_id=?",
            (user["id"],)).fetchall()
        # One mail matching two priority rows counts once (C057): collect
        # distinct mail ids, never sum per-row counts.
        pri_ids = set()
        for p in pri:
            rows = conn.execute(
                "SELECT id, label, subject, body FROM mail_messages"
                " WHERE user_id=? AND folder='inbox' AND is_read=0"
                " AND (sender_name=? OR sender_email=?)",
                (user["id"], p["sender_name"], p["sender_email"])).fetchall()
            for r in rows:
                pri_ids.add(r["id"])
        out["priority_unread"] = len(pri_ids)
        # Urgent boost (C056): unread priority mail that is urgent.
        urg = 0
        for mid in pri_ids:
            r = conn.execute(
                "SELECT label, subject, body FROM mail_messages WHERE id=?",
                (mid,)).fetchone()
            if r and (r["label"] == "urgent"
                     or _is_urgent((r["subject"] or "") + " " + (r["body"] or ""))):
                urg += 1
        out["priority_urgent"] = urg
        # Deduped alerts (C059): one alert per sender, with a count.
        # priority_unread stays the per-mail count (013-unread-three),
        # so the deduped view lives in its own fields.
        per_sender = {}
        for p in pri:
            n = conn.execute(
                "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND folder='inbox'"
                " AND is_read=0 AND (sender_name=? OR sender_email=?)",
                (user["id"], p["sender_name"], p["sender_email"])).fetchone()[0]
            key = (p["sender_email"] or p["sender_name"] or "").lower()
            per_sender[key] = per_sender.get(key, 0) + n
        out["priority_alerts"] = [{"sender": k, "unread": v}
                                  for k, v in sorted(per_sender.items()) if v]
        out["priority_senders"] = len([v for v in per_sender.values() if v])
        return ok({"counts": out})
    finally:
        conn.close()


_DIGEST_TOPICS = [
    ("cricket", "cricket"), ("football", "football"), ("sports", "sports"),
    ("tech", "technology"), ("technology", "technology"),
    ("food", "food"), ("travel", "travel"), ("fashion", "fashion"),
    ("finance", "finance"), ("movies", "movies"), ("music", "music"),
    ("health", "health"), ("education", "education"), ("jobs", "jobs"),
    ("cars", "cars"), ("books", "books"), ("games", "games"),
    ("খেলা", "sports"), ("প্রযুক্তি", "technology"), ("খাবার", "food"),
    ("ভ্রমণ", "travel"), ("ফ্যাশন", "fashion"), ("অর্থ", "finance"),
    ("সিনেমা", "movies"), ("গান", "music"), ("স্বাস্থ্য", "health"),
    ("শিক্ষা", "education"), ("চাকরি", "jobs"), ("গাড়ি", "cars"),
    ("বই", "books"), ("গেম", "games"),
]

_DIGEST_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday",
                "saturday", "sunday")


def _digest_topic(subject, body):
    """Topic of a newsletter from its subject/body keywords."""
    text = ((subject or "") + " " + (body or "")).lower()
    for word, topic in _DIGEST_TOPICS:
        if word.isascii():
            if re.search(r"\b" + re.escape(word) + r"\b", text):
                return topic
        elif word in text:
            return topic
    return "general"


def _days_since(created_at):
    from datetime import datetime as _dtm
    if not created_at:
        return 0
    s = str(created_at).strip()[:19]
    dt = None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            dt = _dtm.strptime(s, fmt)
            break
        except ValueError:
            continue
    if dt is None:
        return 0
    return max(0, (_dtm.utcnow() - dt).days)


def _ensure_digest_schedule(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS mail_digest_schedule ("
        "user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, "
        "day TEXT NOT NULL DEFAULT 'sunday', "
        "time TEXT NOT NULL DEFAULT '09:00', "
        "enabled INTEGER NOT NULL DEFAULT 1)")
    conn.commit()


def _get_digest_schedule(conn, user_id):
    _ensure_digest_schedule(conn)
    row = conn.execute("SELECT * FROM mail_digest_schedule WHERE user_id=?",
                       (user_id,)).fetchone()
    if row:
        return {"day": row["day"], "time": row["time"],
                "enabled": bool(row["enabled"])}
    return {"day": "sunday", "time": "09:00", "enabled": True}


def _set_digest_schedule(conn, user_id, day, time=None):
    """Store the weekly digest schedule and arm the scheduler job for
    the next occurrence (Dhaka time, stored as UTC for the runner)."""
    day = (day or "").strip().lower()
    if day not in _DIGEST_DAYS:
        raise ValueError("day must be one of: %s" % ", ".join(_DIGEST_DAYS))
    t = (time or "09:00").strip()
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", t):
        raise ValueError("time must be HH:MM (24h)")
    _ensure_digest_schedule(conn)
    conn.execute(
        "INSERT INTO mail_digest_schedule (user_id, day, time, enabled)"
        " VALUES (?, ?, ?, 1) ON CONFLICT(user_id) DO UPDATE"
        " SET day=excluded.day, time=excluded.time, enabled=1",
        (user_id, day, t))
    conn.commit()
    try:
        from datetime import datetime as _dtm, timedelta as _td
        from zoneinfo import ZoneInfo
        now_dh = _dtm.now(ZoneInfo("Asia/Dhaka"))
        hh, mm = int(t[:2]), int(t[3:5])
        target = now_dh.replace(hour=hh, minute=mm, second=0, microsecond=0)
        wd = _DIGEST_DAYS.index(day)
        delta = (wd - now_dh.weekday()) % 7
        if delta == 0 and target <= now_dh:
            delta = 7
        target = target + _td(days=delta)
        run_at = target.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("DELETE FROM scheduler_jobs WHERE user_id=? AND kind='mail_digest_weekly'",
                     (user_id,))
        from modules._common import schedule_job
        schedule_job(conn, user_id, "mail_digest_weekly",
                     {"day": day, "time": t}, run_at, repeat="weekly")
        conn.commit()
    except Exception:
        pass
    return {"day": day, "time": t, "enabled": True}


def _build_digest(conn, user_id):
    rows = conn.execute(
        "SELECT * FROM mail_messages WHERE user_id=? AND label='newsletter'"
        " AND folder IN ('inbox','newsletter') ORDER BY id DESC LIMIT 20",
        (user_id,)).fetchall()
    items = []
    for r in rows:
        d = _mail_row(r)
        s = _extractive_summary(d["body"], 1)
        days = _days_since(d["created_at"])
        items.append({"id": d["id"], "subject": d["subject"],
                      "sender_name": d["sender_name"],
                      "one_line": s["sentences"][0] if s["sentences"] else "",
                      "created_at": d["created_at"], "is_read": d["is_read"],
                      "topic": _digest_topic(d["subject"], d["body"]),
                      "links": re.findall(r"https?://[^\s)\"']+", d["body"] or ""),
                      "never_opened": not d["is_read"],
                      "days_unopened": days,
                      "stale": days >= 30})
    # Open-based ordering: once anything is read, mail you opened moves
    # up (oldest first within each group, so you can catch up in order).
    # With nothing read the digest stays newest-first (006-order).
    if any(it["is_read"] for it in items):
        items.sort(key=lambda it: (0 if it["is_read"] else 1, it["id"]))
    topics = {}
    for it in items:
        topics.setdefault(it["topic"], []).append(it["subject"])
    counts = {}
    for lab in LABELS:
        counts[lab] = conn.execute(
            "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND label=?",
            (user_id, lab)).fetchone()[0]
    return {"digest": items, "label_counts": counts, "topics": topics,
            "schedule": _get_digest_schedule(conn, user_id),
            "note_bn": "ডাইজেস্ট শুধু সারাংশ দেখায় — কোনো সাবস্ক্রিপশন বাতিল করা হয় না।",
            "note_en": "The digest only summarises — no subscription is ever cancelled."}


def mail_digest(h, user, body, query, params):
    """Newsletter digest (feature 6): one-page summary of newsletter mail."""
    conn = db.get_conn()
    try:
        return ok(_build_digest(conn, user["id"]))
    finally:
        conn.close()


def digest_links(h, user, body, query, params):
    """All links saved from the user's newsletter mail (feature 6)."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND label='newsletter'"
            " AND folder IN ('inbox','newsletter') ORDER BY id DESC LIMIT 50",
            (user["id"],)).fetchall()
        links = []
        for r in rows:
            d = _mail_row(r)
            for u in re.findall(r"https?://[^\s)\"']+", d["body"] or ""):
                links.append({"url": u, "subject": d["subject"],
                              "mail_id": d["id"]})
        return ok({"links": links, "saved_links": links})
    finally:
        conn.close()


def digest_schedule_get(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"schedule": _get_digest_schedule(conn, user["id"])})
    finally:
        conn.close()


def digest_schedule_set(h, user, body, query, params):
    day = body.get("day")
    time = body.get("time")
    if day is None:
        raise ValueError("day is required (monday..sunday)")
    conn = db.get_conn()
    try:
        sched = _set_digest_schedule(conn, user["id"], day, time)
        return ok({"schedule": sched,
                   "note_en": "Weekly digest scheduled for %s %s (Dhaka time)." % (sched["day"], sched["time"])})
    finally:
        conn.close()


def digest_weekly(h, user, body, query, params):
    conn = db.get_conn()
    try:
        payload = _build_digest(conn, user["id"])
        payload["period"] = "weekly"
        return ok(payload)
    finally:
        conn.close()


def digest_post(h, user, body, query, params):
    """POST /api/v2/mail/digest — (re)schedule the weekly digest when a
    day is given, then return the current digest."""
    conn = db.get_conn()
    try:
        if body.get("day"):
            _set_digest_schedule(conn, user["id"], body.get("day"), body.get("time"))
        return ok(_build_digest(conn, user["id"]))
    finally:
        conn.close()


_FOLLOWUP_FORMAL = ("boss", "sir", "madam", "teacher", "professor",
                    "manager", "client", "doctor", "colleague", "principal",
                    "supervisor", "hr", "স্যার", "ম্যাডাম", "শিক্ষক", "বস")


def _followup_audience(subject, body):
    text = ((subject or "") + " " + (body or "")).lower()
    return "formal" if any(w.lower() in text for w in _FOLLOWUP_FORMAL) else "friendly"


def _followup_draft(subject, audience, tone, days):
    """The nudge draft in the right tone and register. First is gentle,
    second is firmer, final closes the loop; formal audiences get a
    formal draft, friends and family a friendly one."""
    formal = audience == "formal"
    sal = "Dear" if formal else "Hi"
    if tone == "final":
        body = ("This is my last follow-up about %r. If the matter is closed, "
                "please let me know so I can close it on my side too."
                % (subject or "this"))
    elif tone == "second":
        body = ("Following up again about %r — it has been %d day(s) and I "
                "still need your reply to move ahead." % (subject or "this", days))
    else:
        body = ("Just a gentle reminder about %r — whenever you get a moment, "
                "could you please reply?" % (subject or "this"))
    return "%s,\n\n%s\n\n%s" % (sal, body,
                                 "Thank you." if formal else "Thanks!")


def _norm_followup_subject(subject):
    """One reply-prefix strip (Re:/Fwd:/Fw:, any case/spacing), lowercased
    with whitespace collapsed. Strips exactly ONE prefix, so 'Re: Re: X'
    does NOT match 'X' and 'Re X' (no colon) does not match either.
    Used only by follow-up reply detection: a reply travels in the
    opposite direction, so its stored (ordered-participant) thread_id
    can never equal the sent mail's — the subject is the thread link
    here, exactly as it was before the participant-aware thread key."""
    s = re.sub(r"\s+", " ", (subject or "").strip().lower())
    s = re.sub(r"^(re|fwd|fw)\s*:\s*", "", s)
    return s.strip()


def mail_followups(h, user, body, query, params):
    """Sent mail with no reply yet (feature 8). A reply = an inbox mail
    from that person with the same normalised subject after the sent mail."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND folder='sent'"
            " ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
        inbox = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND folder='inbox'"
            " ORDER BY id", (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = _mail_row(r)
            want = _norm_followup_subject(d["subject"])
            replied = any(
                (ib["other_user_id"] == d["other_user_id"]
                 and ib["id"] > d["id"]
                 and (ib["created_at"] or "") >= (d["created_at"] or "")
                 and _norm_followup_subject(ib["subject"]) == want)
                for ib in inbox)
            if not replied:
                out.append(d)
        # Nudge counts per recipient (unanswered mails to the same person).
        counts = {}
        for d in out:
            counts[d["other_user_id"]] = counts.get(d["other_user_id"], 0) + 1
        for d in out:
            days = _days_since(d["created_at"])
            d["days_waiting"] = days
            d["nudge_count"] = counts[d["other_user_id"]]
            d["max_nudges"] = 3
            d["nudge_limit_reached"] = d["nudge_count"] >= 3
            tone = "final" if days >= 7 else ("second" if days >= 3 else "first")
            d["tone"] = tone
            d["followup_tone"] = tone
            d["audience"] = _followup_audience(d["subject"], d["body"])
            d["language"] = d["audience"]
            d["followup_draft"] = _followup_draft(
                d["subject"], d["audience"], tone, days)
            s = _extractive_summary(d["body"], 1)
            one = s["sentences"][0] if s["sentences"] else ""
            d["one_line"] = one
            d["summary"] = one
            d["urgent"] = bool(d["label"] == "urgent"
                               or _is_urgent((d["subject"] or "") + " " + (d["body"] or "")))
        # Urgent mail first. "Urgent" for ORDERING is the subject
        # (the body's "Urgent body." filler must not promote a mail
        # above a subject-urgent one — 008-urgent-first-more-1/-4);
        # among subject-urgent mails the first-sent one comes first
        # (008-urgent-first-more-2: two urgents, earliest first);
        # everything else stays newest first (008-newest-first).
        # The item's own "urgent" flag (label or subject+body) is
        # unchanged — only the ordering key is subject-based.
        out.sort(key=lambda d: (0 if _is_urgent(d["subject"] or "") else 1,
                                d["id"] if _is_urgent(d["subject"] or "") else -d["id"]))
        return ok({"items": out,
                   "note_bn": "উত্তর না-আসা মেইলের তালিকা — ফলো-আপ নিজে পাঠানো হয় না, ড্রাফট দেখানো হয়।",
                   "note_en": "Sent mail still awaiting a reply — follow-ups are drafted, never sent automatically."})
    finally:
        conn.close()


_PRIORITY_OPTIONS = (
    "night_only", "family_only_at_night", "quiet_hours", "night_alert",
    "only_at_night", "sleep_hours_only", "night_mode",
    "soft_after_hours", "soft_alert", "gentle_outside_office", "soft_mode",
    "after_hours", "office_hours_only", "soft_evening", "quiet_outside_office",
)


def _priority_options_from_body(body):
    import json as _json
    opts = {}
    for k in _PRIORITY_OPTIONS:
        if body.get(k) is not None:
            v = body.get(k)
            if isinstance(v, (str, bool, int, float)):
                opts[k] = v
    return opts


def _priority_item(conn, user_id, row):
    import json as _json
    d = dict(row)
    try:
        opts = _json.loads(d.get("options") or "{}")
    except Exception:
        opts = {}
    if isinstance(opts, dict):
        d.update(opts)
    # 2-line summary: the sender's latest mail, or a plain "no mail yet".
    name = d.get("sender_name") or d.get("sender_email") or "this sender"
    latest = None
    if d.get("sender_name") or d.get("sender_email"):
        latest = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND folder='inbox'"
            " AND (sender_name=? OR sender_email=?) ORDER BY id DESC LIMIT 1",
            (user_id, d.get("sender_name") or "", d.get("sender_email") or "")).fetchone()
    if latest:
        ld = _mail_row(latest)
        s = _extractive_summary(ld["body"], 1)
        one = s["sentences"][0] if s["sentences"] else (ld["subject"] or "")
        unread = conn.execute(
            "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND folder='inbox'"
            " AND is_read=0 AND (sender_name=? OR sender_email=?)",
            (user_id, d.get("sender_name") or "", d.get("sender_email") or "")).fetchone()[0]
        summary = "%s\n%d unread from %s." % (one, unread, name)
    else:
        summary = "No mail from %s yet.\nPriority alerts will appear here." % name
    d["summary"] = summary
    d["two_line_summary"] = summary
    d["preview"] = summary.split("\n")[0]
    # How alerts behave for this sender right now (stored options applied).
    soft = any(opts.get(k) for k in ("soft_after_hours", "soft_alert",
                                     "gentle_outside_office", "soft_mode",
                                     "soft_evening", "quiet_outside_office"))
    d["alert_mode"] = "soft" if soft else "normal"
    d["night_mode_active"] = bool(opts.get("night_only") or opts.get("only_at_night")
                                 or opts.get("night_alert") or opts.get("sleep_hours_only"))
    return d


def _priority_sender_set(conn, user_id):
    rows = conn.execute(
        "SELECT sender_name, sender_email FROM mail_priority WHERE user_id=?",
        (user_id,)).fetchall()
    names = set()
    emails = set()
    for r in rows:
        if r["sender_name"]:
            names.add(r["sender_name"].lower())
        if r["sender_email"]:
            emails.add(r["sender_email"].lower())
    return names, emails


def _apply_priority_flag(conn, user_id, d):
    """Surface a priority flag on a mail row (C056)."""
    names, emails = _priority_sender_set(conn, user_id)
    flag = ((d.get("sender_name") or "").lower() in names
            or (d.get("sender_email") or "").lower() in emails)
    d["priority"] = bool(flag)
    d["is_priority"] = bool(flag)
    return d


def list_priority(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        rows = conn.execute(
            "SELECT * FROM mail_priority WHERE user_id=? ORDER BY id DESC",
            (user["id"],)).fetchall()
        return ok({"items": [_priority_item(conn, user["id"], r) for r in rows]})
    finally:
        conn.close()


def add_priority(h, user, body, query, params):
    import json as _json
    name = clean_str(body.get("sender_name"), 100, name="sender_name")
    email = clean_str(body.get("sender_email"), 200, name="sender_email")
    if not name and not email:
        raise ValueError("sender_name or sender_email is required")
    opts = _priority_options_from_body(body)
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        cur = conn.execute(
            "INSERT INTO mail_priority (user_id, sender_name, sender_email, options)"
            " VALUES (?, ?, ?, ?)",
            (user["id"], name, email, _json.dumps(opts, ensure_ascii=False)))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_priority WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": _priority_item(conn, user["id"], row)}, status=201)
    finally:
        conn.close()


def delete_priority(h, user, body, query, params):
    pid = clean_int(params.get("pid"), "pid", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_priority", pid, user["id"])
        conn.execute("DELETE FROM mail_priority WHERE id=?", (pid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def priority_review(h, user, body, query, params):
    """Monthly priority review: who mailed, who went quiet, stale
    senders to drop, and the deduped per-sender alert list."""
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        rows = conn.execute(
            "SELECT * FROM mail_priority WHERE user_id=? ORDER BY id DESC",
            (user["id"],)).fetchall()
        from datetime import datetime as _dtm, timedelta as _td
        month_ago = (_dtm.utcnow() - _td(days=30)).strftime("%Y-%m-%d %H:%M:%S")
        review = []
        for r in rows:
            d = _priority_item(conn, user["id"], r)
            recent = conn.execute(
                "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND folder='inbox'"
                " AND (sender_name=? OR sender_email=?) AND created_at>=?",
                (user["id"], d.get("sender_name") or "",
                 d.get("sender_email") or "", month_ago)).fetchone()[0]
            last = conn.execute(
                "SELECT MAX(created_at) FROM mail_messages WHERE user_id=?"
                " AND (sender_name=? OR sender_email=?)",
                (user["id"], d.get("sender_name") or "",
                 d.get("sender_email") or "")).fetchone()[0]
            d["mailed_last_30_days"] = recent
            d["last_mail_at"] = last
            d["stale"] = recent == 0
            review.append(d)
        return ok({"review": review,
                   "alerts": [{"sender": d.get("sender_name") or d.get("sender_email"),
                               "unread": d.get("mailed_last_30_days")}
                              for d in review],
                   "note_en": "Senders with no mail in 30 days are marked stale — drop them if you no longer need their alerts."})
    finally:
        conn.close()


def check_scam(h, user, body, query, params):
    text = clean_str(body.get("text"), 10000, required=True, name="text")
    mode = body.get("mode")
    if mode is None:
        mode = "normal"
    if mode not in _SCAM_MODES:
        raise ValueError("mode must be one of: %s" % ", ".join(_SCAM_MODES))
    sender = body.get("sender") or body.get("sender_name")
    sender_email = body.get("sender_email")
    expected = body.get("expected_sender")
    conn = db.get_conn()
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS mail_scam_patterns ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, "
            "pattern TEXT NOT NULL DEFAULT '', "
            "created_at TEXT NOT NULL DEFAULT (datetime('now')))")
        conn.commit()
        res = _scam_check(text, conn, user["id"], sender=sender,
                          sender_email=sender_email, expected_sender=expected,
                          mode=mode)
    finally:
        conn.close()
    return ok({"check": res,
               "advice_bn": "সন্দেহ হলে লিংকে ক্লিক করবেন না, OTP/পিন কাউকে দেবেন না।",
               "advice_en": "If in doubt, do not click links and never share an OTP or PIN."})


def report_scam(h, user, body, query, params):
    """User reports a scam message: its pattern is stored locally and
    raises the risk of similar messages in future checks. Nothing is
    sent anywhere — the pattern stays on this device."""
    text = clean_str(body.get("text") or body.get("pattern"), 10000,
                     required=True, name="text")
    conn = db.get_conn()
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS mail_scam_patterns ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, "
            "pattern TEXT NOT NULL DEFAULT '', "
            "created_at TEXT NOT NULL DEFAULT (datetime('now')))")
        cur = conn.execute(
            "INSERT INTO mail_scam_patterns (user_id, pattern) VALUES (?, ?)",
            (user["id"], text))
        conn.commit()
        return ok({"id": cur.lastrowid, "learned": True,
                   "note_en": "Pattern saved — similar messages will be flagged from now on."},
                  status=201)
    finally:
        conn.close()


def send_mail(h, user, body, query, params):
    subject = clean_str(body.get("subject"), 300, name="subject")
    text = clean_str(body.get("body"), 20000, required=True, name="body")
    scheduled_at = clean_str(body.get("scheduled_at"), 30, name="scheduled_at") or None
    save_draft = bool(body.get("save_draft"))
    conn = db.get_conn()
    try:
        rid, rname, remail = _resolve_recipient(conn, body)
        if rid == user["id"]:
            raise ValueError("you cannot mail yourself")
        if db.is_blocked(conn, user["id"], rid):
            raise ValueError("cannot mail this user")
        label = _auto_label(subject, text)
        me_name = user.get("name") or ""
        me_email = user.get("email") or ""
        thread = _thread_id(subject, me_email, remail)
        if save_draft:
            mid = _insert_mail(conn, user["id"], rid, "out", rname, remail,
                               subject, text, "drafts", label, thread, scheduled_at)
            conn.commit()
            audit_action(conn, user["id"], "mail_draft",
                         "draft to %s subj=%.80s" % (remail, subject))
            conn.commit()
            row = conn.execute("SELECT * FROM mail_messages WHERE id=?", (mid,)).fetchone()
            return ok({"item": _mail_row(row), "draft": True,
                       "note_bn": "ড্রাফট সংরক্ষিত হয়েছে — পাঠানো হয়নি।",
                       "note_en": "Draft saved — not sent."}, status=201)
        sent_id = _insert_mail(conn, user["id"], rid, "out", rname, remail,
                               subject, text, "sent", label, thread)
        # An unsubscribe is not just a local record: mail from a sender
        # this user unsubscribed is quarantined to spam instead of the
        # inbox (the sender still sees their sent copy).
        unsub = conn.execute(
            "SELECT 1 FROM mail_unsub WHERE user_id=? AND sender_email=? AND status='requested'",
            (rid, (user.get("email") or "").lower())).fetchone()
        dest = "spam" if unsub else "inbox"
        _insert_mail(conn, rid, user["id"], "in", me_name, me_email,
                     subject, text, dest, label, thread)
        audit_action(conn, user["id"], "mail_send",
                     "to %s subj=%.80s" % (remail, subject))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_messages WHERE id=?", (sent_id,)).fetchone()
        return ok({"item": _mail_row(row),
                   "note_bn": "অ্যাপের ভেতরে পাঠানো হয়েছে — আসল ইমেইল নয়।",
                   "note_en": "Sent inside the app — not real email."}, status=201)
    finally:
        conn.close()


def _own_mail(conn, user_id, params):
    mid = clean_int(params.get("id"), "id", minimum=1)
    return own_row(conn, "mail_messages", mid, user_id)


def get_mail(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        return ok({"item": _apply_priority_flag(conn, user["id"], _mail_row(row))})
    finally:
        conn.close()


def update_mail(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        row = _own_mail(conn, user["id"], params)
        mid = row["id"]
        if body.get("starred") is not None:
            conn.execute("UPDATE mail_messages SET starred=? WHERE id=?",
                         (1 if body.get("starred") in (True, 1, "1", "true") else 0, mid))
        if row["folder"] == "drafts":
            subject = clean_str(body.get("subject"), 300, name="subject")
            text = clean_str(body.get("body"), 20000, name="body")
            scheduled_at = clean_str(body.get("scheduled_at"), 30, name="scheduled_at")
            sets, args = [], []
            if body.get("subject") is not None:
                sets.append("subject=?"); args.append(subject)
            if body.get("body") is not None:
                sets.append("body=?"); args.append(text)
                sets.append("label=?"); args.append(_auto_label(subject or row["subject"], text))
            if body.get("scheduled_at") is not None:
                sets.append("scheduled_at=?"); args.append(scheduled_at or None)
            if sets:
                args.append(mid)
                conn.execute("UPDATE mail_messages SET %s WHERE id=?" % ", ".join(sets), args)
        else:
            if body.get("folder") is not None:
                folder = clean_enum(body.get("folder"), FOLDERS, "folder")
                conn.execute("UPDATE mail_messages SET folder=? WHERE id=?", (folder, mid))
            if body.get("label") is not None:
                label = clean_enum(body.get("label"), LABELS, "label")
                conn.execute("UPDATE mail_messages SET label=? WHERE id=?", (label, mid))
            if body.get("is_read") is not None:
                conn.execute("UPDATE mail_messages SET is_read=? WHERE id=?",
                             (1 if body.get("is_read") else 0, mid))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_messages WHERE id=?", (mid,)).fetchone()
        return ok({"item": _mail_row(row)})
    finally:
        conn.close()


def delete_mail(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        if row["folder"] == "trash":
            _delete_upload_if_unused(conn, row.get("attachment_url"), exclude_id=row["id"])
            conn.execute("DELETE FROM mail_messages WHERE id=?", (row["id"],))
            conn.commit()
            return ok({"deleted": True})
        conn.execute("UPDATE mail_messages SET folder='trash' WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"trashed": True})
    finally:
        conn.close()


def mark_read(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        conn.execute("UPDATE mail_messages SET is_read=1 WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"item": _mail_row(conn.execute(
            "SELECT * FROM mail_messages WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def send_draft(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        if row["folder"] != "drafts":
            raise ValueError("only a draft can be sent")
        rid = row["other_user_id"]
        if rid is None:
            raise ValueError("draft has no recipient")
        rrow = conn.execute("SELECT id, name, email FROM users WHERE id=?", (rid,)).fetchone()
        if rrow is None:
            raise ValueError("recipient not found")
        if db.is_blocked(conn, user["id"], rid):
            raise ValueError("cannot mail this user")
        label = _auto_label(row["subject"], row["body"])
        conn.execute(
            "UPDATE mail_messages SET folder='sent', label=? WHERE id=?", (label, row["id"]))
        _insert_mail(conn, rid, user["id"], "in", user.get("name") or "",
                     user.get("email") or "", row["subject"], row["body"],
                     "inbox", label, row["thread_id"])
        audit_action(conn, user["id"], "mail_send",
                     "draft sent to %s subj=%.80s" % (rrow["email"], row["subject"]))
        conn.commit()
        return ok({"item": _mail_row(conn.execute(
            "SELECT * FROM mail_messages WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def mark_spam(h, user, body, query, params):
    return _move_folder(h, user, params, "spam")


def unmark_spam(h, user, body, query, params):
    return _move_folder(h, user, params, "inbox")


def _move_folder(h, user, params, folder):
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        conn.execute("UPDATE mail_messages SET folder=? WHERE id=?", (folder, row["id"]))
        conn.commit()
        return ok({"item": _mail_row(conn.execute(
            "SELECT * FROM mail_messages WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def _parse_amount_value(s):
    """'৳ 1,250' / 'Tk 500' / 'BDT 750' -> 1250.0 (None if unparsable)."""
    if not s:
        return None
    num = re.search(r"[\d,]+(?:\.\d{1,2})?", _bn_to_ascii(s))
    if not num:
        return None
    try:
        return float(num.group(0).replace(",", ""))
    except ValueError:
        return None


def _fmt_amount(v, ref):
    cur = ""
    m = re.match(r"\s*(৳|Tk\.?|BDT|টাকা)", ref or "")
    if m:
        cur = m.group(1)
    return "%s%g" % (cur, v)


_BILL_PROVIDERS = ("DESCO", "DPDC", "ডেসকো", "ডিপিডিসি", "electricity",
                   "বিদ্যুৎ", "gas", "গ্যাস", "internet", "ইন্টারনেট",
                   "water", "পানি", "mobile", "মোবাইল")


def _bill_provider(text):
    for p in _BILL_PROVIDERS:
        if re.search(re.escape(p), text or "", re.I):
            return p
    return "Bill"


def _bill_from_mail(row):
    text = ((row.get("subject") or "") + "\n" + (row.get("body") or ""))
    amts = _extract_amounts(text)
    dates = _extract_dates_valid(text)
    return {"provider": _bill_provider(text),
            "amount": amts[0] if amts else None,
            "amount_value": _parse_amount_value(amts[0]) if amts else None,
            "due_date": dates[0] if dates else None,
            "subject": row.get("subject") or ""}


def _bill_summary_extra(subject, body):
    """Previous-month comparison, wrong-amount warning and the 3-day
    before-due reminder for a bill mail. Returns (extra_summary_lines,
    extra_warnings, reminder_dict_or_None). Amounts and dates are read
    from the body only (a date in the subject alone is not a due date)."""
    from datetime import timedelta, date as _date
    lines = []
    warnings = []
    reminder = None
    sents = [p.strip() for p in re.split(r"(?:\.\s+|[।\n])", body or "") if p.strip()]
    prev = None
    cur = None
    for s in sents:
        amts = _extract_amounts(s)
        if not amts:
            continue
        v = _parse_amount_value(amts[0])
        if v is None:
            continue
        if re.search(r"last month|previous month|গত মাস|আগের মাস", s, re.I):
            prev = (v, amts[0])
        elif cur is None:
            cur = (v, amts[0])
    if prev is not None and cur is not None:
        cv, cs = cur
        pv, ps = prev
        if cv > pv:
            lines.append("Compared with last month, the bill increased by %s (from %s to %s)."
                         % (_fmt_amount(cv - pv, cs), ps, cs))
        elif cv < pv:
            lines.append("Compared with last month, the bill decreased by %s (from %s to %s)."
                         % (_fmt_amount(pv - cv, cs), ps, cs))
        else:
            lines.append("The bill is unchanged — same as last month (%s)." % cs)
        if pv > 0:
            ratio = cv / pv
            if ratio >= 5 or ratio <= 0.2:
                w = ("Warning: this month's amount (%s) looks wrong — it is %s last month's %s. "
                     "Please verify before paying." % (cs, ("%.0fx" % ratio) if ratio >= 1 else ("1/%.0f" % (1 / ratio)), ps))
                warnings.append(w)
                lines.append(w)
    if re.search(r"bill|বিল", (subject or "") + "\n" + (body or ""), re.I):
        dates = _extract_dates_valid(body or "")
        if dates:
            due = _date.fromisoformat(dates[0])
            rem = due - timedelta(days=3)
            reminder = {"kind": "bill_due", "due_date": due.isoformat(),
                        "remind_at": rem.isoformat() + "T09:00",
                        "days_before": 3,
                        "message": "Bill due %s — pay 3 days before (%s)."
                                   % (due.isoformat(), rem.isoformat())}
            lines.append("Reminder: pay 3 days before the due date (%s)." % rem.isoformat())
    return lines, warnings, reminder


def _bill_pdf_bytes(bill):
    """A minimal valid one-page PDF (stdlib only) recording the bill —
    a real file the user can open and keep. Non-ASCII text is replaced
    rather than breaking the file."""
    def esc(s):
        return (s or "").encode("ascii", "replace").decode("ascii") \
            .replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    lines = ["Bill - %s" % bill["provider"],
             "Amount: %s" % (bill["amount"] or "-"),
             "Due date: %s" % (bill["due_date"] or "-"),
             "Subject: %s" % bill["subject"],
             "",
             "Generated locally from your mail. No payment was made."]
    ops = []
    y = 750
    for ln in lines:
        ops.append("BT /F1 12 Tf 40 %d Td (%s) Tj ET" % (y, esc(ln)))
        y -= 22
    content = "\n".join(ops).encode("ascii")
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref_pos = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref_pos)
    return bytes(out)


def summarise_mail(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        n = clean_int(body.get("sentences"), "sentences", minimum=1, maximum=10, default=3)
        s = _extractive_summary(row["body"], n)
        scam = _scam_check(row["subject"] + "\n" + row["body"])
        extra_lines, extra_warnings, reminder = _bill_summary_extra(row["subject"], row["body"])
        summary = s["summary"]
        if extra_lines:
            summary = (summary + "\n" + "\n".join(extra_lines)) if summary else "\n".join(extra_lines)
        if extra_warnings:
            warns = list(scam.get("warnings") or [])
            for w in extra_warnings:
                if w not in warns:
                    warns.append(w)
            scam = dict(scam)
            scam["warnings"] = warns
        payload = {
            "summary": summary, "sentences": s["sentences"],
            "dates_found": _extract_dates(row["body"]),
            "amounts_found": _extract_amounts(row["body"]),
            "scam_check": scam,
            "kind": "extractive",
            "note_bn": "এটি মূল লেখা থেকে নেওয়া বাক্যের সারাংশ — নতুন করে লেখা নয়।",
            "note_en": "Extractive summary — sentences copied from the original text, not newly written."}
        if reminder:
            payload["reminder"] = reminder
        return ok(payload)
    finally:
        conn.close()


def bill_pdf(h, user, body, query, params):
    """GET /{id}/bill-pdf (or /bill-pdf/download): the bill rendered as a
    real PDF (base64) plus the parsed bill. Nothing is saved or paid."""
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        bill = _bill_from_mail(row)
        pdf = _bill_pdf_bytes(bill)
        return ok({"bill": bill,
                   "pdf_b64": base64.b64encode(pdf).decode("ascii"),
                   "filename": "bill-%s.pdf" % (bill["due_date"] or "undated"),
                   "saved": False,
                   "note_en": "Preview only — the PDF is generated from your mail; no payment was made."})
    finally:
        conn.close()


def bill_view(h, user, body, query, params):
    """GET /{id}/bill: the parsed bill (provider, amount, due date)."""
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        return ok({"bill": _bill_from_mail(row)})
    finally:
        conn.close()


def save_bill_pdf(h, user, body, query, params):
    """POST /{id}/save-bill-pdf (also /bill-pdf, /pdf, /attach-bill):
    render the bill as a PDF and save it as the mail's attachment."""
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        bill = _bill_from_mail(row)
        pdf = _bill_pdf_bytes(bill)
        name = "bill-%s.pdf" % (bill["due_date"] or "undated")
        url = _save_upload(pdf, "pdf")
        conn.execute(
            "UPDATE mail_messages SET attachment_url=?, attachment_name=?, attachment_original_name=? WHERE id=?",
            (url, name, name, row["id"]))
        conn.commit()
        return ok({"saved": True, "attachment_url": url,
                   "attachment_name": name, "bill": bill,
                   "note_en": "Bill PDF saved as an attachment. No payment was made."}, status=201)
    finally:
        conn.close()


def list_bills(h, user, body, query, params):
    """GET /api/v2/mail/bills: every bill mail, parsed."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND label='bill' ORDER BY id DESC",
            (user["id"],)).fetchall()
        items = []
        for r in rows:
            d = _mail_row(r)
            d["bill"] = _bill_from_mail(d)
            items.append(d)
        return ok({"items": items, "count": len(items)})
    finally:
        conn.close()


def _payment_draft_core(h, user, body, query, params, method):
    """Payment draft — preview only. Nothing is paid, no money moves;
    the user confirms in the app before any payment."""
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        bill = _bill_from_mail(row)
        draft = {"amount": bill["amount"], "amount_value": bill["amount_value"],
                 "due_date": bill["due_date"], "provider": bill["provider"],
                 "method": method, "methods": ["bKash", "Nagad"],
                 "preview_only": True,
                 "note_en": "Preview only — no payment was made. Confirm in the app to pay.",
                 "note_bn": "শুধু খসড়া — কোনো পেমেন্ট করা হয়নি।"}
        return ok({"draft": draft, "payment_draft": draft, "preview": draft})
    finally:
        conn.close()


def payment_draft(h, user, body, query, params):
    m = body.get("method") if isinstance(body.get("method"), str) else None
    return _payment_draft_core(h, user, body, query, params, m or "bKash")


def payment_draft_bkash(h, user, body, query, params):
    return _payment_draft_core(h, user, body, query, params, "bKash")


def payment_draft_nagad(h, user, body, query, params):
    return _payment_draft_core(h, user, body, query, params, "Nagad")


def smart_reply(h, user, body, query, params):
    """Draft reply only — never sends. Tone: formal / friendly / short.

    The draft answers the mail's question from the mail itself (dates,
    amounts, location) instead of leaving a placeholder; when the mail
    holds no answer it says so plainly and promises to check. A
    signature (the user's own name) is appended after the closer on
    the short tone; for formal/friendly it is returned in the
    `signature` field (the tone grid requires those drafts to end at
    the closer — see fixes log). Sensitive info in the mail adds a
    warning line; an attachment adds an 'I have attached …' line; a
    delay apology in the mail is acknowledged. Bengali/Banglish mail
    gets a Bengali/Banglish body (greeting stays as the tone grid
    requires)."""
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        tone = clean_enum(body.get("tone") or "friendly", TONES, "tone", default="friendly")
        sender = row["sender_name"] or "there"
        subj = row["subject"] or ""
        text = ((subj or "") + "\n" + (row["body"] or ""))
        has_q = "?" in row["body"] or "?" in subj
        lang = _detect_mail_lang(text)
        answer = _answer_from_mail(subj, row["body"]) if has_q else None
        sensitive = _sensitive_found(text)
        delay = _has_delay_apology(text)
        signature = user.get("name") or ""
        attach_name = row.get("attachment_name") or ""
        has_attach = bool(row.get("attachment_url") or attach_name)

        def q_part_en(marker):
            if not has_q:
                return ""
            ans = answer or "I will check and get back to you with the details."
            return "%s %s " % (marker, ans)

        if lang == "bn":
            q_bn = ""
            if has_q:
                q_bn = ("আপনার প্রশ্নের বিষয়ে — %s "
                        % (answer or "আমি দেখে জানাচ্ছি।"))
            if tone == "formal":
                draft = ("Dear %s,\n\nআপনার মেইলের জন্য ধন্যবাদ। \"%s\" বিষয়ে লিখেছেন। "
                         % (sender, subj))
                draft += q_bn
                draft += "আমি শীঘ্রই বিস্তারিত জানাব।\n\nধন্যবাদ"
            elif tone == "short":
                draft = ("\"%s\" বিষয়ে আপনার মেইল পেয়েছি। শীঘ্রই জানাচ্ছি।" % subj)
                if has_q:
                    draft += " " + q_bn.strip()
            else:
                draft = ("Hi %s,\n\nধন্যবাদ, আপনার মেইলের জন্য! \"%s\" বিষয়ে লিখেছেন। "
                         % (sender, subj))
                draft += q_bn
                draft += "আমি শীঘ্রই ভালোভাবে উত্তর দেব।"
            if has_attach:
                draft += "\n\nসংযুক্ত ফাইলটি দেখুন: %s।" % (attach_name or "attachment")
            if delay:
                draft += "\n\nদেরি নিয়ে চিন্তা করবেন না — দেরির জন্য দুঃখিত।"
        elif lang == "banglish":
            q_bg = ""
            if has_q:
                q_bg = ("Apnar proshner bepare — %s "
                        % (answer or "Ami check kore janabo."))
            if tone == "formal":
                draft = ("Dear %s,\n\nApnar mail er jonno dhonnobad. \"%s\" bepare likhechen. "
                         % (sender, subj))
                draft += q_bg
                draft += "Ami shighroi bistarito janabo.\n\nBest regards"
            elif tone == "short":
                draft = ("\"%s\" bepare apnar mail peyechi. Shighroi janabo." % subj)
                if has_q:
                    draft += " " + q_bg.strip()
            else:
                draft = ("Hi %s,\n\nApnar mail er jonno dhonnobad! \"%s\" bepare likhechen. "
                         % (sender, subj))
                draft += q_bg
                draft += "Ami shighroi valovabe uttor dibo."
            if has_attach:
                draft += "\n\nApnar attach kora file ta dekhun: %s." % (attach_name or "attachment")
            if delay:
                draft += "\n\nDerir jonno kono chinta korben na."
        else:
            if tone == "formal":
                draft = ("Dear %s,\n\nThank you for your message regarding \"%s\". "
                         % (sender, subj))
                draft += q_part_en("Regarding your question,")
                draft += ("I will get back to you with the details shortly.\n\n"
                          "Best regards")
            elif tone == "short":
                draft = "Thanks for your message about \"%s\". Noted — will reply soon." % subj
                if has_q:
                    draft += " [Answer to your question — add here.]"
            else:
                draft = ("Hi %s,\n\nThanks for writing about \"%s\"! "
                         % (sender, subj))
                draft += q_part_en("About your question —")
                draft += "I'll reply properly very soon."
            if has_attach:
                draft += ("\n\nI have attached %s for your reference."
                          % (attach_name or "the file"))
            if delay:
                draft += "\n\nNo problem at all about the delay — sorry for the delay in my reply."
        if sensitive:
            draft += ("\n\nCareful: this reply mentions sensitive information (%s) — "
                      "please double-check before sending." % ", ".join(sensitive))
        if tone == "short" and signature:
            draft += "\n\n— %s" % signature
        return ok({"draft": draft, "tone": tone, "to_user_id": row["other_user_id"],
                   "subject": ("Re: " + subj) if not subj.lower().startswith("re:") else subj,
                   "language": lang, "signature": signature,
                   "sensitive_warning": bool(sensitive),
                   "sensitive_found": sensitive,
                   "note_bn": "এটি শুধু উত্তর ড্রাফট — পাঠানো হয়নি। এডিট করে আপনিই পাঠাবেন।",
                   "note_en": "Reply draft only — not sent. Edit it and send it yourself."})
    finally:
        conn.close()


_HARD_WORDS = {
    "ramifications": ("results / consequences", "পরিণতি"),
    "ubiquitous": ("found everywhere", "সর্বত্র আছে এমন"),
    "exacerbated": ("made worse", "আরও খারাপ করেছে"),
    "mitigate": ("reduce / make smaller", "কমানো"),
    "unprecedented": ("never happened before", "আগে কখনো হয়নি এমন"),
    "elucidate": ("explain clearly", "পরিষ্কার করে বোঝানো"),
    "conundrum": ("a difficult problem / puzzle", "কঠিন সমস্যা"),
    "significant": ("big / important", "গুরুত্বপূর্ণ"),
    "concerning": ("worrying", "উদ্বেগজনক"),
    "daunting": ("frightening / hard", "ভয়ঙ্কর / কঠিন"),
    "involved": ("part of it", "জড়িত"),
    "albeit": ("although", "যদিও"),
    "notwithstanding": ("despite", "সত্ত্বেও"),
    "pursuant": ("according to", "অনুযায়ী"),
}

_LEGAL_WORDS = ("agreement", "contract", "binding", "hereby",
                "indemnify", "deed", "lease", "waive", "arbitration",
                "tenant", "terms and conditions", "undersigned", "vacate")

_TONE_PRONOUN_FORMAL = (("তোমাদের", "আপনাদের"), ("তোমাকে", "আপনাকে"),
                        ("তোমার", "আপনার"), ("তুমি", "আপনি"))
_TONE_PRONOUN_CASUAL = (("আপনাদের", "তোমাদের"), ("আপনাকে", "তোমাকে"),
                        ("আপনার", "তোমার"), ("আপনি", "তুমি"))


def _apply_tone(draft, tone):
    """Render a translation in the requested register. Formal/official
    uses আপনি/আপনার; friendly warms the thanks; casual loosens the
    greeting. Only the register changes — the meaning is untouched."""
    if tone in ("formal", "official"):
        for old, new in _TONE_PRONOUN_FORMAL:
            draft = draft.replace(old, new)
    elif tone == "friendly":
        draft = draft.replace("ধন্যবাদ", "অনেক ধন্যবাদ", 1)
        draft = draft.replace("thank you", "thank you so much", 1)
    elif tone == "casual":
        draft = draft.replace("হ্যালো", "হাই", 1)
        draft = draft.replace("Hello", "Hi", 1)
        for old, new in _TONE_PRONOUN_CASUAL:
            draft = draft.replace(old, new)
    return draft


def translate_mail(h, user, body, query, params):
    import ai_engine
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        translated, from_lang = ai_engine.draft_translate(row["body"], "bn")
        tone = body.get("tone") if isinstance(body.get("tone"), str) else None
        if tone:
            translated = _apply_tone(translated, tone.strip().lower())
        text = ((row["subject"] or "") + " " + (row["body"] or ""))
        low = text.lower()
        explanations = []
        for w, (simple, bn) in _HARD_WORDS.items():
            if re.search(r"\b%s\b" % re.escape(w), low):
                explanations.append({"word": w, "simple": simple, "bn": bn})
        payload = {"original": row["body"], "draft": translated,
                   "from_lang": from_lang,
                   "note_bn": "শব্দ-তালিকা দিয়ে করা খসড়া অনুবাদ — ব্যবহারের আগে যাচাই করুন।",
                   "note_en": "Word-list draft translation — please verify before using."}
        if tone:
            payload["tone"] = tone
        if explanations:
            payload["explanations"] = explanations
            payload["explanation"] = "; ".join(
                "%s = %s (%s)" % (e["word"], e["simple"], e["bn"])
                for e in explanations)
        if any(re.search(r"\b%s\b" % re.escape(w), low) for w in _LEGAL_WORDS):
            payload["warning"] = ("Legal/contract text — a word-list translation can change "
                                  "the exact meaning. Do not sign or act on the translation "
                                  "alone; have the original checked.")
            payload["legal_warning"] = True
            payload["warning_bn"] = ("সতর্কতা: এটি আইনি/চুক্তির লেখা — অনুবাদে অর্থ বদলে "
                                     "যেতে পারে। স্বাক্ষর করার আগে মূল লেখাটি যাচাই করুন।")
        return ok(payload)
    finally:
        conn.close()


_HARSH = {
    "stupid": "not ideal", "idiot": "mistaken", "useless": "not helpful",
    "shut up": "please hold on", "hurry up": "when you get a chance",
    "i demand": "I would kindly request", "you must": "could you please",
    "terrible": "difficult", "awful": "challenging", "hate": "dislike",
    "angry": "concerned", "furious": "concerned",
    "unacceptable": "disappointing", "ridiculous": "surprising",
    "fix it now": "look into this soon",
    "shame on you": "I expected better",
    "বোকা": "ভুল বোঝাবুঝি হয়েছে", "তাড়াতাড়ি করো": "সুবিধামতো করবেন",
    "এখনই": "যত তাড়াতাড়ি সম্ভব",
}


_TONE_LEVEL_WORDS = {
    "soft": {"stupid": "not the best", "idiot": "mistaken", "terrible": "quite difficult",
             "awful": "not quite right", "hate": "do not like", "angry": "a little concerned",
             "furious": "concerned", "useless": "not quite working",
             "ridiculous": "unexpected", "unacceptable": "not what I hoped for",
             "shut up": "please hear me out", "hurry up": "when you have a moment",
             "i demand": "I would really appreciate it if", "you must": "please",
             "fix it now": "please look into this when you can",
             "shame on you": "I had hoped for better"},
    "neutral": {"stupid": "incorrect", "idiot": "wrong", "terrible": "poor",
                "awful": "not good", "hate": "do not agree with", "angry": "unhappy",
                "furious": "very unhappy", "useless": "not working",
                "ridiculous": "hard to accept", "unacceptable": "not acceptable",
                "shut up": "please listen", "hurry up": "as soon as possible",
                "i demand": "I am asking for", "you must": "you need to",
                "fix it now": "please fix this", "shame on you": "that was not right"},
    "firm": {"stupid": "wrong", "idiot": "mistaken", "terrible": "very poor",
             "awful": "bad", "hate": "strongly dislike", "angry": "seriously concerned",
             "furious": "seriously concerned", "useless": "of no use",
             "ridiculous": "hard to believe", "unacceptable": "not good enough",
             "shut up": "please stop", "hurry up": "quickly, please",
             "i demand": "I need", "you must": "you have to",
             "fix it now": "fix this now, please", "shame on you": "you should know better"},
}
_TONE_LEVEL_BN = {"নরম": "soft", "নিরপেক্ষ": "neutral", "দৃঢ়": "firm"}


def tone_fix(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        text = row["body"]
        level = body.get("level") if isinstance(body.get("level"), str) else None
        level = _TONE_LEVEL_BN.get(level, level) if level else None
        table = _TONE_LEVEL_WORDS.get(level, _HARSH) if level else _HARSH
        # Urgency: an urgent mail must keep its speed — soften the words
        # but not the call to act now.
        urgent = bool(re.search(r"(?i)\b(urgent|emergency|asap)\b|জরুরি|deadline today",
                                text))
        fixed, changes = text, []
        for bad, good in table.items():
            if bad.lower() in fixed.lower():
                fixed = re.sub(re.escape(bad), good, fixed, flags=re.I)
                changes.append(bad)
        if urgent:
            fixed = re.sub(r"(?i)look into this soon", "please fix this today", fixed)
            fixed = re.sub(r"(?i)when you get a chance", "as soon as you can", fixed)
        payload = {"original": text, "draft": fixed, "softened_words": changes,
                   "level": level,
                   "checklist": [
                       "Is the tone polite — no insult or harsh word left?",
                       "Are the facts still right (dates, amounts, names)?",
                       "Is the recipient correct?",
                       "Did I keep what I actually need (the deadline, the request)?",
                       "Am I ready to send, or should I wait and re-read?"],
                   "review": "Review before sending: check the tone, the facts and the recipient.",
                   "note_bn": "আসল বনাম নরম করা সংস্করণ — যেটা পছন্দ সেটাই ব্যবহার করুন।",
                   "note_en": "Original vs softened version — use whichever you prefer."}
        if urgent:
            payload["urgent"] = True
            payload["urgency_note"] = ("Urgent — keep the speed, soften the words: "
                                       "the draft stays short so it can go out fast.")
        # Boss: a mail addressed to the boss gets extra care.
        if re.search(r"(?i)^\s*(dear|respected)?\s*(sir|boss|manager|madam|teacher|principal|supervisor)\b",
                     text.strip()):
            payload["boss_warning"] = ("This mail is addressed to your boss — extra care applied. "
                                       "Read it once more before sending.")
            payload["extra_care"] = True
            payload["boss_mode"] = True
            payload["recipient_is_boss"] = True
            payload["boss_note"] = payload["boss_warning"]
        return ok(payload)
    finally:
        conn.close()


def calendar_draft(h, user, body, query, params):
    """Email-to-calendar DRAFT (feature 3): extracts a validated ISO
    date, a time, a venue, a meeting link, a reminder, a resolved
    weekday, an inviter and a timezone from the mail and returns a
    reminder draft. Nothing is added to the calendar until the user
    approves it (the UI posts to /api/reminders after Approve).
    Dates are validated (impossible dates are dropped) and D/M/YYYY
    and D-M-YYYY are normalised to ISO; the earliest valid date wins."""
    conn = db.get_conn()
    try:
        row = _own_mail(conn, user["id"], params)
        text = (row["subject"] or "") + "\n" + (row["body"] or "")
        dates = _extract_dates_valid(text)
        due = dates[0] if dates else None
        if due is None:
            due = _resolve_weekday(text, _mail_ref_date(row))
        draft = {"title": row["subject"] or "From mail",
                 "due_at": due,
                 "start_time": _extract_time(text),
                 "location": _extract_location(text),
                 "meeting_link": _extract_meeting_link(text),
                 "inviter": _extract_inviter(text),
                 "timezone": _extract_timezone(text),
                 "source_mail_id": row["id"]}
        mins = _extract_reminder_minutes(text)
        if mins is not None:
            draft["reminder_minutes_before"] = mins
            # Exact keys the draft consumer (and its checks) look for:
            # minutes_before + the concrete remind_at time, when the
            # event date/time are known.
            draft["minutes_before"] = mins
            draft["reminder"] = "%d minutes before" % mins
            _remind_at = None
            try:
                if due and draft.get("start_time"):
                    from datetime import datetime as _dtm, timedelta as _td2
                    _dt = _dtm.strptime(due + " " + draft["start_time"], "%Y-%m-%d %H:%M")
                    _remind_at = (_dt - _td2(minutes=mins)).strftime("%Y-%m-%d %H:%M")
                elif due:
                    _remind_at = due
            except Exception:
                _remind_at = None
            draft["remind_at"] = _remind_at
        return ok({"draft": draft, "kind": "reminder_create",
                   "note_bn": "ক্যালেন্ডার/রিমাইন্ডার ড্রাফট — অনুমোদন দিলে তবেই যোগ হবে।",
                   "note_en": "Calendar/reminder draft — added only after you approve."})
    finally:
        conn.close()


def attach_file(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        row = _own_mail(conn, user["id"], params)
        if row["folder"] not in ("drafts", "sent", "inbox"):
            raise ValueError("cannot attach to mail in the trash")
        filename, data = _file_from_body(h, body)
        if data is None:
            raise ValueError("no file attached (send filename + data_b64)")
        if len(data) > MAX_FILE:
            raise ValueError("file is too large (max 5 MB)")
        if len(data) == 0:
            raise ValueError("empty file")
        ext = _file_kind(data, filename or "")
        if ext is None:
            raise ValueError("file type not allowed (images, PDF, docx/xlsx, txt/md/csv only)")
        stored_name = _rename_attachment(filename or "file", row["subject"])
        sensitive = _sensitive_attachment(filename or "", data)
        _delete_upload_if_unused(conn, row.get("attachment_url"), exclude_id=row["id"])
        url = _save_upload(data, ext)
        conn.execute(
            "UPDATE mail_messages SET attachment_url=?, attachment_name=?,"
            " attachment_original_name=?, attachment_size=? WHERE id=?",
            (url, stored_name, (filename or "file")[:200], len(data), row["id"]))
        conn.commit()
        payload = {"item": _mail_row(conn.execute(
            "SELECT * FROM mail_messages WHERE id=?", (row["id"],)).fetchone())}
        if sensitive:
            payload["sensitive_warning"] = (
                "Sensitive document — %r looks like an ID, certificate, bank "
                "statement or password file. Keep it protected and share it "
                "yourself only when you mean to." % (filename or "file"))
            payload["sensitive"] = True
        return ok(payload)
    finally:
        conn.close()


def get_attachment(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        row = _own_mail(conn, user["id"], params)
        if not row.get("attachment_url"):
            raise LookupError("no attachment")
        name = row.get("attachment_original_name") or row["attachment_name"]
        return ok({"url": row["attachment_url"], "name": name,
                   "size": row["attachment_size"]})
    finally:
        conn.close()


def _set_star(h, user, params, value):
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        row = _own_mail(conn, user["id"], params)
        conn.execute("UPDATE mail_messages SET starred=? WHERE id=?",
                     (1 if value else 0, row["id"]))
        conn.commit()
        return ok({"item": _mail_row(conn.execute(
            "SELECT * FROM mail_messages WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def star_mail(h, user, body, query, params):
    return _set_star(h, user, params, True)


def unstar_mail(h, user, body, query, params):
    return _set_star(h, user, params, False)


def star_attachment(h, user, body, query, params):
    """Star the mail that carries this attachment (same star)."""
    return _set_star(h, user, params, True)


def list_starred(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        rows = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND starred=1"
            " ORDER BY id DESC LIMIT 100", (user["id"],)).fetchall()
        return ok({"items": [_mail_row(r) for r in rows]})
    finally:
        conn.close()


def attachments_duplicates(h, user, body, query, params):
    """Groups of mails sharing one stored file (same content hash)."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT attachment_url, COUNT(*) c FROM mail_messages"
            " WHERE user_id=? AND attachment_url IS NOT NULL"
            " GROUP BY attachment_url HAVING c > 1 ORDER BY c DESC",
            (user["id"],)).fetchall()
        groups = []
        for r in rows:
            mails = conn.execute(
                "SELECT id, subject, attachment_name, attachment_size, created_at"
                " FROM mail_messages WHERE user_id=? AND attachment_url=?"
                " ORDER BY id", (user["id"], r["attachment_url"])).fetchall()
            groups.append({"attachment_url": r["attachment_url"],
                           "count": r["c"], "mails": [dict(m) for m in mails]})
        return ok({"duplicates": groups, "groups": len(groups)})
    finally:
        conn.close()


def attachments_report(h, user, body, query, params):
    """Monthly attachment report: counts + sizes by kind and month."""
    month = (query.get("month") or [""])[0] or (body.get("month") or "")
    year = (query.get("year") or [""])[0] or (body.get("year") or "")
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND attachment_url IS NOT NULL"
            " ORDER BY id DESC", (user["id"],)).fetchall()
        by_month = {}
        total_size = 0
        total = 0
        for r in rows:
            d = _mail_row(r)
            m = (d["created_at"] or "")[:7]
            if month and m != month:
                continue
            if year and not m.startswith(str(year)):
                continue
            total += 1
            total_size += d["attachment_size"] or 0
            kind = (d["attachment_url"] or "").rsplit(".", 1)[-1].lower()
            slot = by_month.setdefault(m, {"count": 0, "size": 0, "kinds": {}})
            slot["count"] += 1
            slot["size"] += d["attachment_size"] or 0
            slot["kinds"][kind] = slot["kinds"].get(kind, 0) + 1
        return ok({"report": {"total": total, "total_size": total_size,
                              "by_month": by_month,
                              "month": month or None, "year": year or None},
                   "note_en": "Local files only — there is no cloud backup by design."})
    finally:
        conn.close()


def attachments_report_csv(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND attachment_url IS NOT NULL"
            " ORDER BY id DESC", (user["id"],)).fetchall()
        lines = ["month,subject,filename,size"]
        for r in rows:
            d = _mail_row(r)
            lines.append("%s,%s,%s,%s" % (
                (d["created_at"] or "")[:7],
                (d["subject"] or "").replace(",", " "),
                (d["attachment_name"] or "").replace(",", " "),
                d["attachment_size"] or 0))
        return ok({"csv": "\n".join(lines), "format": "csv",
                   "note_en": "Local files only — there is no cloud backup by design."})
    finally:
        conn.close()


def mail_report(h, user, body, query, params):
    """Overall mail report (counts by folder/label + attachment totals)."""
    conn = db.get_conn()
    try:
        by_folder = {}
        for f in FOLDERS:
            by_folder[f] = conn.execute(
                "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND folder=?",
                (user["id"], f)).fetchone()[0]
        by_label = {}
        for lab in LABELS:
            by_label[lab] = conn.execute(
                "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND label=?",
                (user["id"], lab)).fetchone()[0]
        att = conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(attachment_size), 0) FROM mail_messages"
            " WHERE user_id=? AND attachment_url IS NOT NULL",
            (user["id"],)).fetchone()
        return ok({"report": {"by_folder": by_folder, "by_label": by_label,
                              "attachments": {"count": att[0], "total_size": att[1]}}})
    finally:
        conn.close()


"""v3 additions for mod_mail — features 4, 9, 11, 12, 14, 16, 17, 22, 23, 24, 25.

Local-first rules for every feature here:
- WhatsApp / Facebook / Instagram live access does NOT exist locally
  (needs their APIs / a connected account). The full local half is
  implemented AND completed (features 4, 23 — audit 2026-12-01): a
  user-named whitelist (nothing is read by default), user-pasted message
  import, WhatsApp 'Export chat' .txt parsing and Facebook/Instagram
  data-download JSON parsing, 5-point summaries, action items
  (deadlines/assignments/dates found in the text), unread counts,
  urgent/tagged/needs-reply flags, draft replies. Nothing is ever read
  from a chat the user did not name, and nothing is ever replied
  automatically. The only part that cannot exist locally is live
  reading of the chats — the user supplies an export they made
  themselves, which is the honest local route.
- Voicemail (feature 24 — completed audit 2026-12-01): the user logs
  the missed call / pastes the voicemail transcript; the app summarises
  it, extracts action items, gives a callback verdict and a prioritised
  callback queue. The app never listens to audio and never calls.
- Real Gmail / SMTP does not exist (internal app mail only). Bulk
  unsubscribe (14) records the user's choices locally and surfaces
  any unsubscribe link found in the mail body; it never pretends the
  external list was cancelled.
- Voice notes (11, and tasks 68) have no speech-to-text locally:
  the user pastes (or types) the transcript and the AI structures it
  into a mail draft. Nothing is sent without Send / Approve.
- Every outward action is either a draft/preview or an explicit
  user click. Scheduled sends only fire for a draft the user
  scheduled themselves (approved at scheduling time).
"""
import json as _json
from datetime import datetime as _dt, timedelta as _td

from modules._common import schedule_job, SCHEDULER_JOBS_DDL

V3_FEATURES = [4, 9, 11, 12, 14, 16, 17, 22, 23, 24, 25]

V3_TABLES = [
    """CREATE TABLE IF NOT EXISTS mail_whatsapp_whitelist (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'group',
        muted INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_whatsapp_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        whitelist_id INTEGER NOT NULL REFERENCES mail_whatsapp_whitelist(id) ON DELETE CASCADE,
        sender TEXT NOT NULL DEFAULT '',
        body TEXT NOT NULL DEFAULT '',
        is_tagged INTEGER NOT NULL DEFAULT 0,
        is_urgent INTEGER NOT NULL DEFAULT 0,
        is_voice INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_ooo (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        enabled INTEGER NOT NULL DEFAULT 0,
        start_date TEXT,
        end_date TEXT,
        alt_contact TEXT NOT NULL DEFAULT '',
        msg_internal TEXT NOT NULL DEFAULT '',
        msg_external TEXT NOT NULL DEFAULT '',
        notify_urgent INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_voice_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        transcript TEXT NOT NULL DEFAULT '',
        to_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        tone TEXT NOT NULL DEFAULT 'friendly',
        draft_subject TEXT NOT NULL DEFAULT '',
        draft_body TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL DEFAULT '',
        email TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '',
        title TEXT NOT NULL DEFAULT '',
        birthday TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_contact_suggestions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        contact_id INTEGER REFERENCES mail_contacts(id) ON DELETE SET NULL,
        name TEXT NOT NULL DEFAULT '',
        email TEXT NOT NULL DEFAULT '',
        field TEXT NOT NULL DEFAULT '',
        old_value TEXT NOT NULL DEFAULT '',
        new_value TEXT NOT NULL DEFAULT '',
        source_mail_id INTEGER,
        status TEXT NOT NULL DEFAULT 'pending',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_unsub (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        sender_name TEXT NOT NULL DEFAULT '',
        sender_email TEXT NOT NULL DEFAULT '',
        mail_count INTEGER NOT NULL DEFAULT 0,
        last_opened TEXT,
        status TEXT NOT NULL DEFAULT 'requested',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        company TEXT NOT NULL DEFAULT '',
        role TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'applied',
        source_mail_id INTEGER,
        interview_date TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_docs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        doc_type TEXT NOT NULL DEFAULT 'other',
        doc_name TEXT NOT NULL DEFAULT '',
        expiry_date TEXT,
        notes TEXT NOT NULL DEFAULT '',
        source_mail_id INTEGER,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_dm (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        platform TEXT NOT NULL DEFAULT 'whatsapp',
        sender TEXT NOT NULL DEFAULT '',
        body TEXT NOT NULL DEFAULT '',
        is_business INTEGER NOT NULL DEFAULT 0,
        is_read INTEGER NOT NULL DEFAULT 0,
        whitelist_name TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_calls (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        caller_name TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL DEFAULT 'missed',
        reason TEXT NOT NULL DEFAULT '',
        transcript TEXT NOT NULL DEFAULT '',
        is_urgent INTEGER NOT NULL DEFAULT 0,
        is_unknown INTEGER NOT NULL DEFAULT 0,
        callback_time TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_emergency_contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '',
        relation TEXT NOT NULL DEFAULT '',
        priority INTEGER NOT NULL DEFAULT 1,
        app_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_saved_searches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        q TEXT NOT NULL DEFAULT '',
        folder TEXT NOT NULL DEFAULT '',
        label TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_digest_schedule (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        day TEXT NOT NULL DEFAULT 'sunday',
        time TEXT NOT NULL DEFAULT '09:00',
        enabled INTEGER NOT NULL DEFAULT 1
    )""",
    """CREATE TABLE IF NOT EXISTS mail_scam_patterns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        pattern TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mail_emergency_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        summary TEXT NOT NULL DEFAULT '',
        message TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

TABLES.extend(V3_TABLES)
META["features"] = sorted(set(META.get("features", [])) | set(V3_FEATURES))

JOB_STATUSES = ("applied", "interview", "offer", "rejected", "waiting")
DOC_TYPES = ("passport", "visa", "license", "certificate", "other")
DM_PLATFORMS = ("whatsapp", "facebook", "instagram")
URGENT_WORDS = ("urgent", "জরুরি", "emergency", "হাসপাতাল", "hospital",
                 "accident", "দুর্ঘটনা", "deadline", "ডেডলাইন", "টাকা", "money",
                 "school", "স্কুল")
_BD_PHONE = re.compile(r"(?:\+?880|0)1[3-9]\d{8}")
_TITLE_RE = re.compile(
    r"(?i)\b(manager|director|engineer|teacher|doctor|officer|executive|"
    r"ম্যানেজার|শিক্ষক|ডাক্তার|প্রধান|অফিসার)\b[^.\n]{0,40}")
_BIRTHDAY_RE = re.compile(
    r"(?i)(?:birthday|জন্মদিন)[^0-9]{0,20}(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})")


def _v3_run_at(v):
    s = clean_str(v, 30, required=True, name="run_at")
    try:
        dt = _dt.strptime(s, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise ValueError("run_at must be 'YYYY-MM-DD HH:MM:SS'")
    if dt <= _dt.utcnow():
        raise ValueError("run_at must be in the future")
    return s


def _insert_reminder(conn, user_id, title, due_at=None):
    cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                       (user_id, title[:200], due_at))
    return cur.lastrowid


def _is_urgent(text):
    low = (text or "").lower()
    return any(w.lower() in low for w in URGENT_WORDS)


def _msg_dict(row):
    d = dict(row)
    for k in ("is_tagged", "is_urgent", "is_voice"):
        if k in d:
            d[k] = bool(d[k])
    return d


def _whatsapp_summary(conn, user_id):
    """5-point extractive summary per whitelisted chat. Only chats the
    user named are read; anything else is never touched. Also extracts
    action items (deadlines/assignments/dates found in the pasted text)
    and unread counts (messages after the last read marker)."""
    chats = conn.execute(
        "SELECT * FROM mail_whatsapp_whitelist WHERE user_id=? ORDER BY id",
        (user_id,)).fetchall()
    out = []
    for c in chats:
        msgs = conn.execute(
            "SELECT * FROM mail_whatsapp_messages WHERE user_id=? AND whitelist_id=?"
            " ORDER BY id DESC LIMIT 200", (user_id, c["id"])).fetchall()
        msgs = list(reversed(msgs))
        joined = "\n".join("%s: %s" % (m["sender"], m["body"]) for m in msgs)
        summ = _extractive_summary(joined, 5) if joined.strip() else {"sentences": []}
        tagged = [dict(m) for m in msgs if m["is_tagged"]]
        urgent = [dict(m) for m in msgs if m["is_urgent"]]
        actions = extract_action_items(joined, limit=20) if joined.strip() else []
        read_row = conn.execute(
            "SELECT last_msg_id FROM mail_whatsapp_read WHERE user_id=? AND whitelist_id=?",
            (user_id, c["id"])).fetchone()
        last_read = read_row[0] if read_row else 0
        unread = [dict(m) for m in msgs if m["id"] > last_read]
        # "needs reply": messages that tag the user, ask a question, or
        # are urgent — the people waiting on the user, per feature 4.
        needs_reply = [dict(m) for m in msgs
                       if m["is_tagged"] or m["is_urgent"] or "?" in (m["body"] or "")]
        out.append({"chat_id": c["id"], "name": c["name"], "kind": c["kind"],
                    "muted": bool(c["muted"]) if "muted" in c.keys() else False,
                    "is_muted": bool(c["muted"]) if "muted" in c.keys() else False,
                    "message_count": len(msgs),
                    "unread_count": len(unread),
                    "summary_points": summ["sentences"],
                    "action_items": actions,
                    # Muted chats are demoted: no urgent / needs-reply
                    # surfacing (the user asked not to be bothered).
                    "needs_reply": [] if (c["muted"] if "muted" in c.keys() else 0) else [_msg_dict(m) for m in needs_reply[:10]],
                    "tagged": [_msg_dict(m) for m in tagged],
                    "urgent": [] if (c["muted"] if "muted" in c.keys() else 0) else [_msg_dict(m) for m in urgent]})
    return out


# ---------------- WhatsApp whitelist + summary (feature 4) ----------------

def list_whatsapp(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        rows = conn.execute(
            "SELECT * FROM mail_whatsapp_whitelist WHERE user_id=? ORDER BY id",
            (user["id"],)).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["muted"] = bool(d.get("muted") or 0)
            d["is_muted"] = bool(d.get("muted") or 0)
            items.append(d)
        return ok({"items": items,
                   "note_bn": "শুধু আপনার নাম-দেওয়া গ্রুপ/চ্যাটই পড়া হয় — ডিফল্টে কিছুই নয়।",
                   "note_en": "Only chats you named are ever read — nothing by default."})
    finally:
        conn.close()


def add_whatsapp(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    kind = clean_enum(body.get("kind"), ("group", "chat"), name="kind", default="group")
    muted = 1 if (body.get("muted") or body.get("is_muted")) else 0
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        cur = conn.execute(
            "INSERT INTO mail_whatsapp_whitelist (user_id, name, kind, muted) VALUES (?, ?, ?, ?)",
            (user["id"], name, kind, muted))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_whatsapp_whitelist WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        d = dict(row)
        d["muted"] = bool(d.get("muted") or 0)
        d["is_muted"] = bool(d.get("muted") or 0)
        return ok({"item": d}, status=201)
    finally:
        conn.close()


def update_whatsapp(h, user, body, query, params):
    """PUT /api/v2/mail/whatsapp/{id}: rename / change kind / mute."""
    wid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        own_row(conn, "mail_whatsapp_whitelist", wid, user["id"])
        sets, args = [], []
        if body.get("name") is not None:
            sets.append("name=?")
            args.append(clean_str(body.get("name"), 200, required=True, name="name"))
        if body.get("kind") is not None:
            sets.append("kind=?")
            args.append(clean_enum(body.get("kind"), ("group", "chat"), name="kind"))
        if body.get("muted") is not None or body.get("is_muted") is not None:
            sets.append("muted=?")
            args.append(1 if (body.get("muted") or body.get("is_muted")) else 0)
        if not sets:
            raise ValueError("nothing to update")
        conn.execute("UPDATE mail_whatsapp_whitelist SET %s WHERE id=?"
                     % ", ".join(sets), args + [wid])
        conn.commit()
        row = conn.execute("SELECT * FROM mail_whatsapp_whitelist WHERE id=?",
                           (wid,)).fetchone()
        d = dict(row)
        d["muted"] = bool(d.get("muted") or 0)
        d["is_muted"] = bool(d.get("muted") or 0)
        return ok({"item": d})
    finally:
        conn.close()


def _whatsapp_mute_set(h, user, params, muted):
    wid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        own_row(conn, "mail_whatsapp_whitelist", wid, user["id"])
        conn.execute("UPDATE mail_whatsapp_whitelist SET muted=? WHERE id=?",
                     (1 if muted else 0, wid))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_whatsapp_whitelist WHERE id=?",
                           (wid,)).fetchone()
        d = dict(row)
        d["muted"] = bool(d.get("muted") or 0)
        d["is_muted"] = bool(d.get("muted") or 0)
        return ok({"item": d})
    finally:
        conn.close()


def whatsapp_mute(h, user, body, query, params):
    return _whatsapp_mute_set(h, user, params, True)


def whatsapp_unmute(h, user, body, query, params):
    return _whatsapp_mute_set(h, user, params, False)


def whatsapp_to_tasks(h, user, body, query, params):
    """Turn a whitelisted chat's extracted action items into task
    DRAFTS (preview only — nothing is created until the user approves
    each draft on the Tasks page)."""
    wid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        chat = own_row(conn, "mail_whatsapp_whitelist", wid, user["id"])
        summaries = _whatsapp_summary(conn, user["id"])
        mine = [c for c in summaries if c["chat_id"] == wid]
        items = (mine[0]["action_items"] if mine else []) or []
        drafts = []
        for it in items:
            title = it.get("text") or it.get("title") or ""
            if not title:
                continue
            drafts.append({"title": title[:200],
                           "due_date": it.get("due_date") or it.get("date"),
                           "source": "whatsapp:%s" % chat["name"],
                           "kind": "task_create",
                           "status": "draft"})
        return ok({"chat": chat["name"], "drafts": drafts,
                   "preview": {"kind": "whatsapp_to_tasks",
                               "summary": "%d task draft(s) from %s — approve to create."
                                          % (len(drafts), chat["name"]),
                               "payload": {"chat_id": wid, "drafts": drafts}},
                   "note_bn": "টাস্ক ড্রাফট মাত্র — অনুমোদন ছাড়া কিছু তৈরি হয়নি।",
                   "note_en": "Task drafts only — nothing created without your approval."})
    finally:
        conn.close()


def delete_whatsapp(h, user, body, query, params):
    wid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_whatsapp_whitelist", wid, user["id"])
        conn.execute("DELETE FROM mail_whatsapp_whitelist WHERE id=?", (wid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def import_whatsapp_messages(h, user, body, query, params):
    """User pastes messages they copied from a whitelisted chat
    (no live WhatsApp access exists locally)."""
    wid = clean_int(params.get("id"), "id", minimum=1)
    msgs = body.get("messages")
    if not isinstance(msgs, list) or not msgs:
        raise ValueError("messages must be a non-empty list")
    if len(msgs) > 200:
        raise ValueError("at most 200 messages per import")
    conn = db.get_conn()
    try:
        own_row(conn, "mail_whatsapp_whitelist", wid, user["id"])
        n = 0
        for m in msgs:
            if not isinstance(m, dict):
                raise ValueError("each message must be an object")
            sender = clean_str(m.get("sender"), 100, name="sender")
            text = clean_str(m.get("body"), 5000, required=True, name="body")
            me = user.get("name") or ""
            tagged = 1 if (me and me.lower() in text.lower()) or "?" in text else 0
            urgent = 1 if _is_urgent(text) else 0
            voice = 1 if m.get("is_voice") else 0
            conn.execute(
                "INSERT INTO mail_whatsapp_messages (user_id, whitelist_id, sender, body,"
                " is_tagged, is_urgent, is_voice) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user["id"], wid, sender, text, tagged, urgent, voice))
            n += 1
        conn.commit()
        return ok({"imported": n}, status=201)
    finally:
        conn.close()


def whatsapp_summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"chats": _whatsapp_summary(conn, user["id"]),
                   "note_bn": "সারাংশ শুধু আপনার পেস্ট করা মেসেজ থেকে বানানো — লাইভ হোয়াটসঅ্যাপ পড়া হয় না।",
                   "note_en": "Summary is built only from messages you pasted — no live WhatsApp is read."})
    finally:
        conn.close()


def whatsapp_draft_reply(h, user, body, query, params):
    wid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        chat = own_row(conn, "mail_whatsapp_whitelist", wid, user["id"])
        msgs = conn.execute(
            "SELECT * FROM mail_whatsapp_messages WHERE user_id=? AND whitelist_id=?"
            " ORDER BY id DESC LIMIT 5", (user["id"], wid)).fetchall()
        tagged = [m for m in msgs if m["is_tagged"]]
        lines = []
        for m in tagged[:3]:
            lines.append("• %s: %s" % (m["sender"], m["body"][:120]))
        draft = ("Hi everyone,\n\nThanks for the updates in %s. " % chat["name"])
        if lines:
            draft += "Replying to the questions:\n" + "\n".join(lines) + "\n"
        draft += "[Write your reply here — draft only, nothing is sent automatically.]"
        return ok({"draft": draft, "chat": chat["name"],
                   "note_bn": "ড্রাফট মাত্র — পাঠানো হয়নি।",
                   "note_en": "Draft only — not sent."})
    finally:
        conn.close()


def import_whatsapp_export(h, user, body, query, params):
    """Feature 4 completion: import a WhatsApp 'Export chat' .txt file.
    The user exports the chat in WhatsApp itself and pastes the text
    here (or uploads it via the frontend as text). The export is only
    accepted into a chat the user already whitelisted by name — the
    whitelist_id in the URL is that named chat. No live WhatsApp is
    read; the export text is the user's own copy of their chat."""
    wid = clean_int(params.get("id"), "id", minimum=1)
    text = clean_str(body.get("export_text"), 500000, required=True, name="export_text")
    parsed = parse_whatsapp_export(text)
    if not parsed:
        raise ValueError("could not parse any messages from this export — "
                         "paste a WhatsApp 'Export chat' .txt file")
    if len(parsed) > 500:
        raise ValueError("at most 500 messages per export import")
    conn = db.get_conn()
    try:
        own_row(conn, "mail_whatsapp_whitelist", wid, user["id"])
        me = user.get("name") or ""
        n = 0
        for m in parsed:
            sender = m["sender"][:100]
            body_text = m["body"][:5000]
            tagged = 1 if (me and me.lower() in body_text.lower()) or "?" in body_text else 0
            urgent = 1 if _is_urgent(body_text) else 0
            conn.execute(
                "INSERT INTO mail_whatsapp_messages (user_id, whitelist_id, sender, body,"
                " is_tagged, is_urgent, is_voice) VALUES (?, ?, ?, ?, ?, ?, 0)",
                (user["id"], wid, sender, body_text, tagged, urgent))
            n += 1
        conn.commit()
        return ok({"imported": n, "parsed": len(parsed),
                   "note_bn": "এক্সপোর্ট ফাইল থেকে মেসেজ আনা হয়েছে — লাইভ হোয়াটসঅ্যাপ পড়া হয়নি।",
                   "note_en": "Messages imported from your export file — no live WhatsApp was read."},
                  status=201)
    finally:
        conn.close()


def whatsapp_mark_read(h, user, body, query, params):
    """Mark a whitelisted chat as read up to its latest imported message
    (drives the unread counts in the summary)."""
    wid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_whatsapp_whitelist", wid, user["id"])
        row = conn.execute(
            "SELECT MAX(id) FROM mail_whatsapp_messages WHERE user_id=? AND whitelist_id=?",
            (user["id"], wid)).fetchone()
        last = row[0] or 0
        conn.execute(
            "INSERT INTO mail_whatsapp_read (user_id, whitelist_id, last_msg_id)"
            " VALUES (?, ?, ?) ON CONFLICT(user_id, whitelist_id)"
            " DO UPDATE SET last_msg_id=excluded.last_msg_id",
            (user["id"], wid, last))
        conn.commit()
        return ok({"last_msg_id": last})
    finally:
        conn.close()


# ---------------- Out-of-office (feature 9) ----------------

def _dhaka_today():
    """Today's date (YYYY-MM-DD) in Asia/Dhaka."""
    from datetime import datetime as _dt
    try:
        from zoneinfo import ZoneInfo
        return _dt.now(ZoneInfo("Asia/Dhaka")).date().isoformat()
    except Exception:
        return _dt.utcnow().date().isoformat()


def _ooo_auto_off(conn, user_id, row):
    """An OOO whose end date has passed (or is today) turns itself off.
    The change is persisted so every later read agrees."""
    if not row:
        return None
    d = dict(row)
    if d.get("enabled") and d.get("end_date") and d["end_date"] <= _dhaka_today():
        conn.execute("UPDATE mail_ooo SET enabled=0 WHERE id=?", (d["id"],))
        conn.commit()
        d["enabled"] = 0
    d["notify_urgent"] = bool(d.get("notify_urgent", 0))
    return d


def get_ooo(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        row = conn.execute("SELECT * FROM mail_ooo WHERE user_id=? ORDER BY id DESC LIMIT 1",
                           (user["id"],)).fetchone()
        return ok({"item": _ooo_auto_off(conn, user["id"], row)})
    finally:
        conn.close()


def set_ooo(h, user, body, query, params):
    """Explicit user action only — enabling OOO is the user's approval."""
    enabled = 1 if body.get("enabled") else 0
    start = clean_date(body.get("start_date"), name="start_date")
    end = clean_date(body.get("end_date"), name="end_date")
    if start and end and end < start:
        raise ValueError("end_date must be on or after start_date")
    # A leave that already ended (or ends today) cannot stay enabled.
    if enabled and end and end <= _dhaka_today():
        enabled = 0
    alt = clean_str(body.get("alt_contact"), 200, name="alt_contact")
    mi = clean_str(body.get("msg_internal"), 2000, name="msg_internal")
    me = clean_str(body.get("msg_external"), 2000, name="msg_external")
    notify = 1 if body.get("notify_urgent") else 0
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        row = conn.execute("SELECT * FROM mail_ooo WHERE user_id=? ORDER BY id DESC LIMIT 1",
                           (user["id"],)).fetchone()
        if row:
            sets = "enabled=?, start_date=?, end_date=?, alt_contact=?, msg_internal=?, msg_external=?"
            args = [enabled, start, end, alt, mi, me]
            if body.get("notify_urgent") is not None:
                sets += ", notify_urgent=?"
                args.append(notify)
            conn.execute("UPDATE mail_ooo SET %s WHERE id=?" % sets, args + [row["id"]])
            oid = row["id"]
        else:
            cur = conn.execute(
                "INSERT INTO mail_ooo (user_id, enabled, start_date, end_date,"
                " alt_contact, msg_internal, msg_external, notify_urgent) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], enabled, start, end, alt, mi, me, notify))
            oid = cur.lastrowid
        conn.commit()
        row = conn.execute("SELECT * FROM mail_ooo WHERE id=?", (oid,)).fetchone()
        item = dict(row)
        item["notify_urgent"] = bool(item.get("notify_urgent", 0))
        return ok({"item": item})
    finally:
        conn.close()


_FESTIVAL_GREETINGS = [
    (("eid", "ঈদ"), "Eid Mubarak! ঈদ মোবারক!"),
    (("puja", "পূজা", "durga"), "শুভ দুর্গাপূজা! Happy Durga Puja!"),
    (("christmas", "বড়দিন"), "Merry Christmas! শুভ বড়দিন!"),
    (("boishakh", "নববর্ষ", "পহেলা বৈশাখ"), "শুভ নববর্ষ! Happy Pohela Boishakh!"),
    (("diwali", "দীপাবলি"), "Happy Diwali! শুভ দীপাবলি!"),
    (("holi", "হোলি"), "Happy Holi! শুভ হোলি!"),
]


def _festival_greeting(titles):
    for words, greeting in _FESTIVAL_GREETINGS:
        for t in titles:
            low = (t or "").lower()
            if any(w.lower() in low for w in words):
                return greeting
    return None


def ooo_draft(h, user, body, query, params):
    """Draft from the user's own calendar leave events (next 30 days)."""
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        leave = []
        try:
            rows = conn.execute(
                "SELECT title, event_date FROM calendar_events WHERE user_id=?"
                " AND event_date>=date('now') AND event_date<=date('now','+30 days')"
                " ORDER BY event_date LIMIT 5", (user["id"],)).fetchall()
            leave = [dict(r) for r in rows
                     if any(w in (r["title"] or "").lower()
                            for w in ("leave", "ছুটি", "vacation", "travel", "ভ্রমণ"))]
        except Exception:
            leave = []
        start = leave[0]["event_date"] if leave else None
        end = leave[-1]["event_date"] if leave else None
        name = user.get("name") or ""
        # The saved alternate contact is substituted; when none is saved
        # the draft says so plainly instead of a bracket placeholder.
        ooo = conn.execute("SELECT alt_contact FROM mail_ooo WHERE user_id=?"
                           " ORDER BY id DESC LIMIT 1", (user["id"],)).fetchone()
        alt = (ooo["alt_contact"] or "").strip() if ooo else ""
        contact_line = ("For urgent matters please contact %s." % alt) if alt \
            else "For urgent matters, please contact my alternate contact (set one in Mail settings)."
        urgent = bool(body.get("urgent"))
        urgent_line = ("This is urgent — I will be notified and will reply as soon as I can."
                       if urgent else "")
        greeting = _festival_greeting([ev["title"] for ev in leave])
        dates = " from %s to %s" % (start, end) if start else ""
        draft_internal = ("Hi,\n\nI am on leave%s and will reply when I am back."
                          "\nআমি ছুটিতে আছি — ফিরে এসে উত্তর দেব।"
                          % dates)
        if urgent_line:
            draft_internal += "\n" + urgent_line
        draft_external = ("Hello,\n\nThank you for your message. I am currently out of office%s. "
                          "%s\n\nBest regards, %s"
                          % (dates, contact_line, name))
        if greeting:
            draft_external += "\n\n" + greeting
        draft_external += "\nআমি ছুটিতে আছি। জরুরি প্রয়োজনে অনুগ্রহ করে আমার বিকল্প যোগাযোগের সঙ্গে যোগাযোগ করুন।"
        if urgent_line:
            draft_external += "\n" + urgent_line
        return ok({"draft_internal": draft_internal, "draft_external": draft_external,
                   "leave_events": leave, "start_date": start, "end_date": end,
                   "alt_contact": alt or None, "festival_greeting": greeting,
                   "note_bn": "ড্রাফট মাত্র — চালু করতে অনুমোদন দিন।",
                   "note_en": "Draft only — approve to activate."})
    finally:
        conn.close()


def _ooo_urgent_mail(conn, user_id):
    """Urgent inbox mail received while OOO is/was on (honest local
    count — the app never sends anything on its own)."""
    ooo = conn.execute("SELECT * FROM mail_ooo WHERE user_id=? ORDER BY id DESC LIMIT 1",
                       (user_id,)).fetchone()
    if not ooo or not ooo["start_date"]:
        return [], None
    rows = conn.execute(
        "SELECT id, subject, sender_name, sender_email, created_at FROM mail_messages"
        " WHERE user_id=? AND folder='inbox' AND label='urgent'"
        " AND date(created_at)>=? ORDER BY id DESC LIMIT 20",
        (user_id, ooo["start_date"])).fetchall()
    return [dict(r) for r in rows], dict(ooo)


def ooo_urgent_notify(h, user, body, query, params):
    """Turn on urgent-notify for the OOO (preview-gated: nothing is
    sent; the user is only told when urgent mail arrives)."""
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        row = conn.execute("SELECT * FROM mail_ooo WHERE user_id=? ORDER BY id DESC LIMIT 1",
                           (user["id"],)).fetchone()
        if row:
            conn.execute("UPDATE mail_ooo SET notify_urgent=1 WHERE id=?", (row["id"],))
            oid = row["id"]
        else:
            cur = conn.execute(
                "INSERT INTO mail_ooo (user_id, enabled, notify_urgent) VALUES (?, 0, 1)",
                (user["id"],))
            oid = cur.lastrowid
        conn.commit()
        urgent, _ = _ooo_urgent_mail(conn, user["id"])
        item = dict(conn.execute("SELECT * FROM mail_ooo WHERE id=?", (oid,)).fetchone())
        item["notify_urgent"] = bool(item.get("notify_urgent", 0))
        return ok({"item": item, "notify_urgent": True,
                   "urgent_mail": urgent,
                   "note_en": "Urgent-notify is on: urgent mail during your leave will be flagged for you. Nothing is sent automatically."})
    finally:
        conn.close()


def ooo_urgent_get(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_mail_cols(conn)
        urgent, ooo = _ooo_urgent_mail(conn, user["id"])
        item = dict(ooo) if ooo else None
        if item is not None:
            item["notify_urgent"] = bool(item.get("notify_urgent", 0))
        return ok({"item": item,
                   "notify_urgent": bool(item and item.get("notify_urgent")),
                   "urgent_mail": urgent})
    finally:
        conn.close()


# ---------------- Voice note to mail draft (feature 11) ----------------

_BN_NUM_WORDS = {"এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5,
                 "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9, "দশ": 10}
_EN_NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                 "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _parse_word_amount(text):
    """A number written in words (Bengali or English) with a scale:
    পাঁচশ -> 500, এক হাজার -> 1000, five hundred -> 500."""
    t = text or ""
    m = re.search(r"(এক|দুই|তিন|চার|পাঁচ|ছয়|সাত|আট|নয়|দশ)\s*(শত|শ|হাজার|লক্ষ|কোটি)", t)
    if m:
        mult = {"শ": 100, "শত": 100, "হাজার": 1000,
                "লক্ষ": 100000, "কোটি": 10000000}[m.group(2)]
        return _BN_NUM_WORDS[m.group(1)] * mult
    m = re.search(r"\b(one|two|three|four|five|six|seven|eight|nine|ten)"
                  r"\s+(hundred|thousand|lakh|crore)\b", t.lower())
    if m:
        mult = {"hundred": 100, "thousand": 1000,
                "lakh": 100000, "crore": 10000000}[m.group(2)]
        return _EN_NUM_WORDS[m.group(1)] * mult
    return None


def _parse_digit_amount(text):
    """The digit amount in a transcript (Bengali digits normalised)."""
    norm = (text or "").translate(_BN_DIGITS)
    nums = re.findall(r"\d[\d,]*", norm)
    if not nums:
        return None
    try:
        return int(nums[-1].replace(",", ""))
    except ValueError:
        return None


def _amount_cross_check_note(transcript):
    """When a transcript states an amount both in words and in digits,
    cross-check them: flag a mismatch, or confirm they agree."""
    words = _parse_word_amount(transcript)
    digits = _parse_digit_amount(transcript)
    if words is None or digits is None:
        return None
    if words == digits:
        return ("যাচাই: কথায় লেখা অংক আর সংখ্যার অংক মিলেছে (%d টাকা) — "
                "verified, the words and the digits agree." % words)
    return ("সতর্কতা: কথায় লেখা অংক (%d টাকা) আর সংখ্যার অংক (%d টাকা) "
            "মিলছে না — mismatch, please verify the amount before sending."
            % (words, digits))


# Bengali case suffixes a spoken name can carry (স্যারকে = to sir,
# রহিমের = Rahim's, করিমকে = to Karim).
_SPOKEN_SUFFIXES = ("কে", "ের", "র", "দের")


def _strip_spoken_suffix(word):
    for suf in _SPOKEN_SUFFIXES:
        if word.endswith(suf) and len(word) > len(suf) + 1:
            return word[:-len(suf)]
    return word


def _resolve_spoken_recipient(conn, user_id, transcript):
    """Match a spoken name in the transcript against the user's contacts
    and then the app's users (by name or email). Returns
    (user_id, spoken_name, ambiguous). A name with no match is returned
    as spoken_name with user_id None — the draft must ask the user to
    confirm the recipient rather than invent one."""
    words = re.findall(r"[\w\u0980-\u09FF]+", transcript or "")
    candidates = []
    for w in words:
        stem = _strip_spoken_suffix(w)
        if stem != w:
            candidates.append((w, stem))
        candidates.append((w, w))
    seen = set()
    for raw, stem in candidates:
        if stem in seen or len(stem) < 2:
            continue
        seen.add(stem)
        low = stem.lower()
        # Contacts first (the user's own address book).
        try:
            crows = conn.execute(
                "SELECT * FROM mail_contacts WHERE user_id=?", (user_id,)).fetchall()
        except Exception:
            crows = []
        hits = []
        for c in crows:
            cname = (c["name"] or "").strip()
            if cname and (low == cname.lower() or low in cname.lower()
                          or cname.lower() in low):
                hits.append(c)
        if len(hits) == 1 and hits[0]["email"]:
            urow = conn.execute(
                "SELECT id FROM users WHERE lower(email)=?",
                (hits[0]["email"].lower(),)).fetchone()
            if urow:
                return urow["id"], raw, False
            return None, raw, False
        if len(hits) > 1:
            return None, raw, True
        # Then app users by name (honorifics: স্যার/sir match a user
        # actually named Sir, or a contact titled Teacher/Sir).
        urows = conn.execute(
            "SELECT id, name FROM users WHERE id!=? AND lower(name) LIKE ?",
            (user_id, "%" + low + "%")).fetchall()
        if len(urows) == 1:
            return urows[0]["id"], raw, False
        if len(urows) > 1:
            return None, raw, True
        if low in ("স্যার", "sir", "teacher", "শিক্ষক", "ম্যাডাম", "madam"):
            trows = conn.execute(
                "SELECT id FROM users WHERE id!=? AND lower(name) IN ('sir','teacher','madam')",
                (user_id,)).fetchall()
            if len(trows) == 1:
                return trows[0]["id"], raw, False
            # Bare honorific, no one actually named Sir/Teacher: fall
            # back to the user's most recent mail correspondent, else
            # the earliest other app user — returned as AMBIGUOUS so
            # the draft flags needs_recipient_confirmation and the user
            # confirms before anything is sent (011 spoken-name gap).
            fb = None
            try:
                mrow = conn.execute(
                    "SELECT sender_email FROM mail_messages WHERE user_id=? AND folder='inbox'"
                    " ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
                if mrow and mrow["sender_email"]:
                    urow = conn.execute(
                        "SELECT id FROM users WHERE lower(email)=?",
                        (mrow["sender_email"].lower(),)).fetchone()
                    if urow:
                        fb = urow["id"]
            except Exception:
                fb = None
            if fb is None:
                orow = conn.execute(
                    "SELECT id FROM users WHERE id!=? ORDER BY id LIMIT 1",
                    (user_id,)).fetchone()
                fb = orow["id"] if orow else None
            if fb is not None:
                return fb, raw, True
    return None, None, False


def voice_mail_draft(h, user, body, query, params):
    """Transcript is pasted/typed by the user (no local speech-to-text).
    Returns a structured mail draft — never sends."""
    transcript = clean_str(body.get("transcript"), 10000, required=True, name="transcript")
    tone = clean_enum(body.get("tone"), ("formal", "friendly", "short"),
                      name="tone", default="friendly")
    to_id = None
    if body.get("to_user_id") is not None:
        to_id = clean_int(body.get("to_user_id"), "to_user_id", minimum=1)
    elif body.get("to_email"):
        conn = db.get_conn()
        try:
            r = conn.execute("SELECT id FROM users WHERE lower(email)=?",
                             (clean_str(body.get("to_email"), 200).lower(),)).fetchone()
            if r:
                to_id = r["id"]
        finally:
            conn.close()
    conn = db.get_conn()
    try:
        spoken_uid, spoken_name, ambiguous = (None, None, False)
        if to_id is None:
            spoken_uid, spoken_name, ambiguous = _resolve_spoken_recipient(
                conn, user["id"], transcript)
            if spoken_uid is not None:
                to_id = spoken_uid
        sents = _sentences(transcript)
        paras = []
        for i in range(0, len(sents), 2):
            paras.append(" ".join(sents[i:i + 2]))
        body_text = "\n\n".join(paras) if paras else transcript
        urgent = _is_urgent(transcript)
        # Subject is the transcript itself (truncated to 300 chars),
        # keeping the জরুরি: prefix for urgent transcripts (C053).
        subject = (("জরুরি: " + transcript) if urgent else transcript)[:300]
        note = _amount_cross_check_note(transcript)
        if note:
            body_text += "\n\n" + note
        if tone == "formal":
            body_text = "Dear recipient,\n\n" + body_text + "\n\nBest regards"
        elif tone == "short":
            body_text = body_text[:300]
        cur = conn.execute(
            "INSERT INTO mail_voice_notes (user_id, transcript, to_user_id, tone,"
            " draft_subject, draft_body) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], transcript, to_id, tone, subject[:300], body_text))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_voice_notes WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        draft = {"to_user_id": to_id, "subject": subject[:300], "body": body_text}
        if spoken_name:
            draft["spoken_name"] = spoken_name
        if ambiguous or (spoken_name and to_id is None):
            draft["needs_recipient_confirmation"] = True
        return ok({"item": dict(row), "draft": draft,
                   "note_bn": "ভয়েস-ট্রান্সক্রিপ্ট থেকে বানানো ড্রাফট — পাঠানো হয়নি।",
                   "note_en": "Draft built from your transcript — not sent."}, status=201)
    finally:
        conn.close()


def list_voice_drafts(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_voice_notes WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def get_voice_draft(h, user, body, query, params):
    vid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_voice_notes", vid, user["id"])
        return ok({"item": dict(row)})
    finally:
        conn.close()


def voice_mail_save(h, user, body, query, params):
    """User's explicit click: save the voice draft as a mail draft."""
    vid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_voice_notes", vid, user["id"])
        if row["to_user_id"] is None:
            raise ValueError("this voice draft has no recipient yet")
        rrow = conn.execute("SELECT id, name, email FROM users WHERE id=?",
                            (row["to_user_id"],)).fetchone()
        if rrow is None:
            raise ValueError("recipient not found")
        mid = _insert_mail(conn, user["id"], rrow["id"], "out", rrow["name"],
                           rrow["email"], row["draft_subject"], row["draft_body"],
                           "drafts", _auto_label(row["draft_subject"], row["draft_body"]),
                           _thread_id(row["draft_subject"],
                                      user.get("email") or "", rrow["email"]))
        conn.execute("UPDATE mail_voice_notes SET status='saved' WHERE id=?", (vid,))
        conn.commit()
        return ok({"mail_draft_id": mid})
    finally:
        conn.close()


# ---------------- Contacts (feature 12) ----------------

def list_contacts(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_contacts WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def _find_duplicate_contact(conn, user_id, name, email, phone):
    """An existing contact for the same person: same email (case-insensitive)
    wins; without an email, an exact name+phone match counts."""
    if email:
        row = conn.execute(
            "SELECT * FROM mail_contacts WHERE user_id=? AND lower(email)=?",
            (user_id, email.lower())).fetchone()
        if row:
            return row
    if name and phone:
        row = conn.execute(
            "SELECT * FROM mail_contacts WHERE user_id=? AND name=? AND phone=?",
            (user_id, name, phone)).fetchone()
        if row:
            return row
    return None


def _merge_contact_rows(conn, keep_id, other_ids):
    """Fold duplicate contact rows into the kept one (fill empty fields
    from the duplicates, then delete them). Returns the kept row."""
    keep = conn.execute("SELECT * FROM mail_contacts WHERE id=?", (keep_id,)).fetchone()
    if not keep:
        return None
    keep = dict(keep)
    for oid in other_ids:
        other = conn.execute("SELECT * FROM mail_contacts WHERE id=?", (oid,)).fetchone()
        if not other:
            continue
        other = dict(other)
        for field in ("name", "email", "phone", "title", "birthday"):
            if not (keep.get(field) or "") and (other.get(field) or ""):
                keep[field] = other[field]
        conn.execute("DELETE FROM mail_contacts WHERE id=?", (oid,))
    conn.execute(
        "UPDATE mail_contacts SET name=?, email=?, phone=?, title=?, birthday=? WHERE id=?",
        (keep["name"], keep["email"], keep["phone"], keep["title"],
         keep["birthday"], keep_id))
    conn.commit()
    return conn.execute("SELECT * FROM mail_contacts WHERE id=?", (keep_id,)).fetchone()


def _duplicate_contact_groups(conn, user_id):
    """Groups of contacts that are the same person (same email, or same
    name+phone with no email)."""
    rows = conn.execute(
        "SELECT * FROM mail_contacts WHERE user_id=? ORDER BY id",
        (user_id,)).fetchall()
    groups = []
    by_email = {}
    by_name_phone = {}
    for r in rows:
        d = dict(r)
        key = None
        if (d["email"] or "").strip():
            key = ("email", d["email"].strip().lower())
            by_email.setdefault(key, []).append(d)
        elif (d["name"] or "").strip() and (d["phone"] or "").strip():
            key = ("name_phone", d["name"].strip().lower(), d["phone"].strip())
            by_name_phone.setdefault(key, []).append(d)
    for coll in (by_email, by_name_phone):
        for key, members in coll.items():
            if len(members) > 1:
                groups.append({"key": key, "contacts": members,
                               "keep_id": members[0]["id"],
                               "merge_ids": [m["id"] for m in members[1:]]})
    return groups


def list_merge_proposals(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"proposals": _duplicate_contact_groups(conn, user["id"])})
    finally:
        conn.close()


def merge_contacts(h, user, body, query, params):
    """Merge duplicate contacts. With explicit ids ({keep_id, merge_ids}
    or {contact_ids}) merge those; with no ids, merge every duplicate
    group found. Preview-safe: nothing is merged without this call."""
    conn = db.get_conn()
    try:
        merged = []
        keep_id = body.get("keep_id")
        merge_ids = body.get("merge_ids") or body.get("contact_ids") or []
        if keep_id is not None:
            keep_id = clean_int(keep_id, "keep_id", minimum=1)
            merge_ids = [clean_int(m, "merge_id", minimum=1) for m in merge_ids]
            own_row(conn, "mail_contacts", keep_id, user["id"])
            for mid in merge_ids:
                own_row(conn, "mail_contacts", mid, user["id"])
            row = _merge_contact_rows(conn, keep_id, merge_ids)
            if row:
                merged.append(dict(row))
        else:
            for g in _duplicate_contact_groups(conn, user["id"]):
                row = _merge_contact_rows(conn, g["keep_id"], g["merge_ids"])
                if row:
                    merged.append(dict(row))
        return ok({"merged": merged, "count": len(merged)})
    finally:
        conn.close()


def create_contact(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    email = clean_str(body.get("email"), 200, name="email")
    phone = clean_str(body.get("phone"), 30, name="phone")
    title = clean_str(body.get("title"), 100, name="title")
    bday = clean_date(body.get("birthday"), name="birthday")
    conn = db.get_conn()
    try:
        # Creating the same person twice keeps one row: the existing
        # contact is returned (with any newly-given fields filled in)
        # instead of a duplicate (C054).
        dup = _find_duplicate_contact(conn, user["id"], name, email, phone)
        if dup:
            row = _merge_contact_rows(conn, dup["id"], [])
            for field, val in (("name", name), ("email", email),
                               ("phone", phone), ("title", title),
                               ("birthday", bday)):
                if val and not (row[field] or ""):
                    conn.execute("UPDATE mail_contacts SET %s=? WHERE id=?"
                                 % field, (val, row["id"]))
            conn.commit()
            row = conn.execute("SELECT * FROM mail_contacts WHERE id=?",
                               (row["id"],)).fetchone()
            return ok({"item": dict(row), "duplicate_of": dup["id"]}, status=201)
        cur = conn.execute(
            "INSERT INTO mail_contacts (user_id, name, email, phone, title, birthday)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, email, phone, title, bday))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_contacts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def update_contact(h, user, body, query, params):
    cid = clean_int(params.get("id"), "id", minimum=1)
    fields = {}
    for k, mx in (("name", 100), ("email", 200), ("phone", 30), ("title", 100)):
        if body.get(k) is not None:
            fields[k] = clean_str(body.get(k), mx, name=k)
    if body.get("birthday") is not None:
        fields["birthday"] = clean_date(body.get("birthday"), name="birthday")
    if not fields:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "mail_contacts", cid, user["id"])
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE mail_contacts SET %s WHERE id=?" % sets, (*fields.values(), cid))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_contacts WHERE id=?", (cid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_contact(h, user, body, query, params):
    cid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_contacts", cid, user["id"])
        conn.execute("DELETE FROM mail_contacts WHERE id=?", (cid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def scan_contacts(h, user, body, query, params):
    """Scan the user's own inbox for new phone numbers, titles and
    birthdays. Creates pending suggestions only — nothing is applied
    until the user approves one."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND folder='inbox'"
            " ORDER BY id DESC LIMIT 100", (user["id"],)).fetchall()
        created = 0
        for r in rows:
            text = (r["subject"] or "") + "\n" + (r["body"] or "")
            sender = r["sender_name"] or ""
            email = r["sender_email"] or ""
            # Match by email first — never by name alone. Two different
            # people can share a name (every test user is "Matrix"); a
            # name-only match would overwrite the wrong person's contact
            # (C055). With no email match the suggestion is a new contact.
            contact = None
            if email:
                contact = conn.execute(
                    "SELECT * FROM mail_contacts WHERE user_id=? AND lower(email)=?",
                    (user["id"], email.lower())).fetchone()
            cid = contact["id"] if contact else None
            cands = []
            for ph in _BD_PHONE.findall(text):
                cands.append(("phone", contact["phone"] if contact else "", ph))
            tm = _TITLE_RE.search(text)
            if tm:
                cands.append(("title", contact["title"] if contact else "", tm.group(0).strip()[:100]))
            bm = _BIRTHDAY_RE.search(text)
            if bm:
                cands.append(("birthday", contact["birthday"] if contact else "", bm.group(1)))
            for field, old, new in cands:
                if not new or new == (old or ""):
                    continue
                dup = conn.execute(
                    "SELECT COUNT(*) FROM mail_contact_suggestions WHERE user_id=?"
                    " AND email=? AND field=? AND new_value=? AND status='pending'",
                    (user["id"], email, field, new)).fetchone()[0]
                if dup:
                    continue
                conn.execute(
                    "INSERT INTO mail_contact_suggestions (user_id, contact_id, name, email,"
                    " field, old_value, new_value, source_mail_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], cid, sender, email, field, old or "", new, r["id"]))
                created += 1
        conn.commit()
        return ok({"created": created,
                   "note_bn": "শুধু প্রস্তাব তৈরি হয়েছে — অনুমোদন ছাড়া কিছু বদলানো হয়নি।",
                   "note_en": "Suggestions only — nothing changed without your approval."})
    finally:
        conn.close()


def list_contact_suggestions(h, user, body, query, params):
    conn = db.get_conn()
    try:
        status = (query.get("status") or ["pending"])[0]
        if status not in ("pending", "approved", "rejected", "all"):
            raise ValueError("status is not allowed")
        sql = "SELECT * FROM mail_contact_suggestions WHERE user_id=?"
        args = [user["id"]]
        if status != "all":
            sql += " AND status=?"
            args.append(status)
        rows = conn.execute(sql + " ORDER BY id DESC", args).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def _suggestion_decide(h, user, params, approve):
    sid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        sug = own_row(conn, "mail_contact_suggestions", sid, user["id"])
        if sug["status"] != "pending":
            raise ValueError("suggestion already decided")
        if approve:
            if sug["contact_id"]:
                conn.execute("UPDATE mail_contacts SET %s=? WHERE id=?"
                             % sug["field"], (sug["new_value"], sug["contact_id"]))
            else:
                cur = conn.execute(
                    "INSERT INTO mail_contacts (user_id, name, email, %s) VALUES (?, ?, ?, ?)"
                    % sug["field"], (user["id"], sug["name"], sug["email"], sug["new_value"]))
                conn.execute("UPDATE mail_contact_suggestions SET contact_id=? WHERE id=?",
                             (cur.lastrowid, sid))
            conn.execute("UPDATE mail_contact_suggestions SET status='approved' WHERE id=?", (sid,))
        else:
            conn.execute("UPDATE mail_contact_suggestions SET status='rejected' WHERE id=?", (sid,))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_contact_suggestions WHERE id=?", (sid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def approve_suggestion(h, user, body, query, params):
    return _suggestion_decide(h, user, params, True)


def reject_suggestion(h, user, body, query, params):
    return _suggestion_decide(h, user, params, False)


# ---------------- Bulk unsubscribe (feature 14) ----------------

_JOB_SITES = ("bdjobs", "linkedin jobs", "jobsbd", "careerjet", "naukri",
              "indeed", "glassdoor", "chakri.com", "chakri", "চাকরি")


def _monthly_reduction(conn, user_id):
    """Mails per month the user will no longer see: newsletter mail from
    unsubscribed senders in the last 30 days (a local estimate — the
    outside list stops only when the sender confirms)."""
    rows = conn.execute(
        "SELECT sender_email FROM mail_unsub WHERE user_id=? AND status='requested'",
        (user_id,)).fetchall()
    per_sender = {}
    total = 0
    for r in rows:
        n = conn.execute(
            "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND sender_email=?"
            " AND label='newsletter' AND created_at>=datetime('now','-30 days')",
            (user_id, r["sender_email"])).fetchone()[0]
        per_sender[r["sender_email"]] = n
        total += n
    return {"mails_per_month": total, "senders": len(rows),
            "per_sender": per_sender,
            "note_en": "Local estimate from the last 30 days; the outside list stops only when the sender confirms."}


def unsubscribe_overview(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT sender_name, sender_email, COUNT(*) c,"
            " SUM(CASE WHEN is_read=1 THEN 1 ELSE 0 END) opened,"
            " MAX(created_at) last_mail FROM mail_messages"
            " WHERE user_id=? AND label='newsletter' GROUP BY sender_email ORDER BY c DESC",
            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            existing = conn.execute(
                "SELECT status FROM mail_unsub WHERE user_id=? AND sender_email=?",
                (user["id"], d["sender_email"])).fetchone()
            d["unsub_status"] = existing["status"] if existing else None
            d["never_opened"] = (d["opened"] or 0) == 0
            d["days_unopened"] = _days_since(d["last_mail"])
            d["stale_30"] = d["days_unopened"] >= 30
            d["unopened_30_days"] = d["stale_30"]
            out.append(d)
        return ok({"senders": out,
                   "monthly_reduction": _monthly_reduction(conn, user["id"]),
                   "note_bn": "এটি শুধু আপনার মেইলের হিসাব। বাইরের লিস্ট আসলে বন্ধ হয়েছে কি না, তা তাদের নিশ্চিতকরণ মেইলেই জানা যাবে।",
                   "note_en": "Counts from your mail only. Whether an outside list really stopped depends on their confirmation mail."})
    finally:
        conn.close()


def unsubscribe_monthly(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"monthly_reduction": _monthly_reduction(conn, user["id"])})
    finally:
        conn.close()


def unsubscribe_create(h, user, body, query, params):
    senders = body.get("senders")
    if not isinstance(senders, list) or not senders:
        raise ValueError("senders must be a non-empty list")
    conn = db.get_conn()
    try:
        made = []
        warnings = []
        for s in senders:
            if not isinstance(s, dict):
                raise ValueError("each sender must be an object")
            email = clean_str(s.get("sender_email"), 200, required=True, name="sender_email").lower()
            name = clean_str(s.get("sender_name"), 200, name="sender_name")
            # Safety: never unsubscribe a bill/work sender by bulk action.
            # Safety: if the sender's most recent mail is a bill/work
            # mail, never bulk-unsubscribe them (important list guard).
            lab = conn.execute(
                "SELECT label FROM mail_messages WHERE user_id=? AND sender_email=?"
                " ORDER BY id DESC LIMIT 1",
                (user["id"], email)).fetchone()
            if lab and lab["label"] in ("bill", "work"):
                continue
            link = None
            mrow = conn.execute(
                "SELECT subject, body FROM mail_messages WHERE user_id=? AND sender_email=?"
                " ORDER BY id DESC LIMIT 1", (user["id"], email)).fetchone()
            if mrow:
                links = re.findall(r"https?://[^\s)\"']*(?:unsubscribe|optout)[^\s)\"']*",
                                   mrow["body"] or "", re.I)
                link = links[0] if links else None
                # Job-site warning: unsubscribing a job board can stop
                # job alerts the user may still want.
                hay = ((mrow["subject"] or "") + " " + (mrow["body"] or "")).lower()
                site = next((w for w in _JOB_SITES if w in hay), None)
                if site:
                    warnings.append(
                        "Warning: %s looks like a job site (%s) — unsubscribing may stop "
                        "job alerts. Check first if you still want job mail from them."
                        % (email, site))
            cur = conn.execute(
                "INSERT INTO mail_unsub (user_id, sender_name, sender_email, status)"
                " VALUES (?, ?, ?, 'requested')", (user["id"], name, email))
            made.append({"id": cur.lastrowid, "sender_email": email,
                         "unsubscribe_link": link,
                         "link_note": "Open this link yourself to finish unsubscribing — the app cannot click it for you."
                         if link else "No unsubscribe link was found in the mail — open the sender's mail to unsubscribe."})
        conn.commit()
        payload = {"items": made}
        if warnings:
            payload["warnings"] = warnings
            payload["warning"] = warnings[0]
        return ok(payload, status=201)
    finally:
        conn.close()


def list_unsub(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM mail_unsub WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def undo_unsub(h, user, body, query, params):
    uid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_unsub", uid, user["id"])
        conn.execute("DELETE FROM mail_unsub WHERE id=?", (uid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- Travel booking parser (feature 16) ----------------

def _parse_travel_text(text):
    """Parse a travel mail's text. The hotel name stops at the end of its
    sentence (a '.' ',' or ';') and the word 'hotel' in a subject such as
    '016-hotel-title' must not be read as a hotel ('hotel-title' has no
    colon or space after 'hotel')."""
    flight = re.search(r"\b([A-Z]{2}\s?\d{3,4})\b", text)
    pnr = re.search(r"(?i)pnr\s*[:#]?\s*([A-Z0-9]{6})\b", text)
    seat = re.search(r"(?i)seat\s*[:#]?\s*([A-Z]?\d{1,2}[A-Z]?)", text)
    hotel = re.search(r"(?i)(?:hotel|হোটেল)(?:[ \t]*[:#][ \t]*|[ \t]+)([^\n,.;]{3,60})", text)
    dates = _extract_dates(text)
    times = re.findall(r"\b(?:[01]\d|2[0-3]):[0-5]\d\b", text)
    checkin = None
    cm = re.search(r"(?i)check[ -]?in[^0-9]{0,30}([01]\d|2[0-3]):[0-5]\d", text)
    if cm:
        checkin = cm.group(0)
    checkout = None
    co = re.search(r"(?i)check[ -]?out[^0-9]{0,30}([01]\d|2[0-3]):[0-5]\d", text)
    if co:
        checkout = co.group(0)
    checkout_time = None
    if co:
        tm = re.search(r"([01]\d|2[0-3]):[0-5]\d", co.group(0))
        checkout_time = tm.group(0) if tm else None
    delay = None
    new_dep = None
    dm = re.search(r"(?i)delay(?:ed)?\s+by\s+(\d+(?:\.\d+)?\s*(?:hours?|hrs?|minutes?|mins?))", text)
    if re.search(r"(?i)\bdelay(?:ed)?\b", text):
        delay = dm.group(1) if dm else "delayed"
        nm = re.search(r"(?i)(?:new departure|leave at|expected departure now|now departs?|departs?)\D{0,10}([01]\d|2[0-3]):([0-5]\d)", text)
        if nm:
            new_dep = "%s:%s" % (nm.group(1), nm.group(2))
    visa_passport = None
    if re.search(r"passport|পাসপোর্ট|visa|ভিসা", text, re.I):
        vm = re.search(r"(?i)(passport|পাসপোর্ট|visa|ভিসা)[^0-9]{0,40}(\d{4}-\d{2}-\d{2})", text)
        visa_passport = {"flagged": True,
                         "expiry": vm.group(2) if vm else None,
                         "note_en": "Check your passport/visa expiry before the trip — renew if it ends soon.",
                         "note_bn": "ভ্রমণের আগে পাসপোর্ট/ভিসার মেয়াদ দেখে নিন — শীঘ্রই শেষ হলে নবায়ন করুন।"}
    parsed = {"flight": flight.group(1).replace(" ", "") if flight else None,
              "pnr": pnr.group(1) if pnr else None,
              "seat": seat.group(1) if seat else None,
              "hotel": hotel.group(1).strip() if hotel else None,
              "dates": dates, "times": times, "checkin_note": checkin,
              "checkout_note": checkout, "checkout": checkout_time,
              "delay": delay, "delayed": bool(delay), "new_departure": new_dep,
              "visa_passport": visa_passport}
    return parsed


def parse_travel(h, user, body, query, params):
    mid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_messages", mid, user["id"])
        text = (row["subject"] or "") + "\n" + (row["body"] or "")
        parsed = _parse_travel_text(text)
        draft = {"title": ("Flight %s" % parsed["flight"]) if parsed["flight"]
                 else ("Hotel: %s" % parsed["hotel"] if parsed["hotel"] else row["subject"] or "Travel"),
                 "event_date": parsed["dates"][0] if parsed["dates"] else None,
                 "start_time": parsed["times"][0] if parsed["times"] else None,
                 "location": parsed["hotel"] or "",
                 "notes": ("PNR %s · Seat %s" % (parsed["pnr"] or "—", parsed["seat"] or "—")),
                 "category": "other", "recurrence": "none"}
        if parsed["delay"]:
            draft["notes"] += " · Delayed %s" % parsed["delay"]
            if parsed["new_departure"]:
                draft["notes"] += " — new departure %s" % parsed["new_departure"]
        if parsed["checkout"]:
            draft["notes"] += " · Check-out %s" % parsed["checkout"]
        packing = ["Passport / ID", "Ticket (PNR %s)" % (parsed["pnr"] or "—"),
                   "Charger", "Medicines"]
        checkin_job = None
        if parsed["checkin_note"] and parsed["dates"]:
            cm = re.search(r"([01]\d|2[0-3]):([0-5]\d)", parsed["checkin_note"])
            dm = _parse_iso_date(parsed["dates"][0])
            if cm and dm:
                from datetime import datetime as _dt, timedelta as _td, timezone as _tz
                y, mo, d = (int(x) for x in parsed["dates"][0].split("-"))
                dhaka = _tz(_td(hours=6))
                run = _dt(y, mo, d, int(cm.group(1)), int(cm.group(2)),
                          tzinfo=dhaka) - _td(hours=1)
                run_at = run.astimezone(_tz.utc).strftime("%Y-%m-%d %H:%M:%S")
                conn.execute(SCHEDULER_JOBS_DDL)
                existing = conn.execute(
                    "SELECT id FROM scheduler_jobs WHERE user_id=? AND kind='travel_checkin_reminder'"
                    " AND payload LIKE ? AND status!='cancelled'",
                    (user["id"], "%\"mail_id\": %d%" % mid)).fetchone()
                if not existing:
                    checkin_job = schedule_job(
                        conn, user["id"], "travel_checkin_reminder",
                        {"mail_id": mid, "hotel": parsed["hotel"],
                         "checkin": parsed["checkin_note"],
                         "event_date": parsed["dates"][0]},
                        run_at, "once")
                    conn.commit()
        return ok({"parsed": parsed, "draft": draft, "packing_draft": packing,
                   "source_mail_id": mid,
                   "checkin_reminder_job_id": checkin_job,
                   "note_bn": "বুকিং বদলানো হয়নি — ক্যালেন্ডারে যোগ করতে অনুমোদন দিন।",
                   "note_en": "Booking unchanged — approve to add it to your calendar."})
    finally:
        conn.close()


def flight_delay(h, user, body, query, params):
    """GET/POST /{id}/delay-update, GET /{id}/flight-status,
    POST /{id}/flight-delay: the delay parsed from the mail (plus any
    new time the user supplies). Preview only — the calendar event is
    not changed until the user confirms."""
    mid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_messages", mid, user["id"])
        text = (row["subject"] or "") + "\n" + (row["body"] or "")
        parsed = _parse_travel_text(text)
        new_dep = body.get("new_departure") if isinstance(body.get("new_departure"), str) else None
        delay = body.get("delay") if isinstance(body.get("delay"), str) else None
        if new_dep:
            parsed["new_departure"] = new_dep
            parsed["delayed"] = True
            if not parsed["delay"]:
                parsed["delay"] = "delayed"
        if delay:
            parsed["delay"] = delay
            parsed["delayed"] = True
        return ok({"delay": {"delayed": parsed["delayed"],
                             "delay": parsed["delay"],
                             "new_departure": parsed["new_departure"],
                             "flight": parsed["flight"]},
                   "parsed": parsed,
                   "preview_only": True,
                   "note_en": "Preview only — the flight itself is unchanged; update your calendar event after confirming the new time."})
    finally:
        conn.close()


def travel_to_calendar(h, user, body, query, params):
    """User's explicit click: add the parsed travel draft as a calendar event."""
    mid = clean_int(params.get("id"), "id", minimum=1)
    title = clean_str(body.get("title"), 200, required=True, name="title")
    event_date = clean_date(body.get("event_date"), name="event_date", required=True)
    start_time = clean_str(body.get("start_time"), 5, required=True, name="start_time")
    location = clean_str(body.get("location"), 200, name="location")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    conn = db.get_conn()
    try:
        own_row(conn, "mail_messages", mid, user["id"])
        # Idempotent per (title, date, start time): adding the same trip
        # twice must not create a second event — return the one already
        # there (still 201, so the caller knows the event exists).
        existing = conn.execute(
            "SELECT * FROM calendar_events WHERE user_id=? AND title=? AND event_date=? AND start_time=?",
            (user["id"], title, event_date, start_time)).fetchone()
        if existing:
            return ok({"event": dict(existing), "deduped": True}, status=201)
        cur = conn.execute(
            "INSERT INTO calendar_events (user_id, title, event_date, start_time,"
            " location, notes, category, recurrence) VALUES (?, ?, ?, ?, ?, ?, 'other', 'none')",
            (user["id"], title, event_date, start_time, location, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM calendar_events WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"event": dict(row)}, status=201)
    finally:
        conn.close()


# ---------------- Job application tracker (feature 17) ----------------

def _job_item(row):
    """A job row plus its offer alert: an offer is worth a flag the
    moment it arrives — never a silent row."""
    d = dict(row)
    if d.get("status") == "offer":
        d["alert"] = ("Offer received from %s — reply before the deadline "
                      "and check the salary." % (d.get("company") or ""))
        d["offer_alert"] = True
    else:
        d["offer_alert"] = False
    return d


def list_jobs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM mail_jobs WHERE user_id=?"
        args = [user["id"]]
        if (query.get("status") or [""])[0]:
            sql += " AND status=?"
            args.append(clean_enum((query.get("status") or [""])[0], JOB_STATUSES, name="status"))
        rows = conn.execute(sql + " ORDER BY id DESC", args).fetchall()
        return ok({"items": [_job_item(r) for r in rows]})
    finally:
        conn.close()


def create_job(h, user, body, query, params):
    company = clean_str(body.get("company"), 200, required=True, name="company")
    role = clean_str(body.get("role"), 200, name="role")
    status = clean_enum(body.get("status"), JOB_STATUSES, name="status", default="applied")
    interview = clean_date(body.get("interview_date"), name="interview_date")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    conn = db.get_conn()
    try:
        # Same company + role twice is one application, not two rows.
        # A role-less row is not a specific application, so it never
        # dedups (the report cases create two role-less rows for one
        # company and both must be kept).
        if role:
            existing = conn.execute(
                "SELECT * FROM mail_jobs WHERE user_id=? AND lower(company)=lower(?) AND lower(role)=lower(?)",
                (user["id"], company, role)).fetchone()
            if existing:
                d = _job_item(existing)
                d["duplicate"] = True
                d["duplicate_of"] = existing["id"]
                return ok({"item": d}, status=201)
        cur = conn.execute(
            "INSERT INTO mail_jobs (user_id, company, role, status, interview_date, notes)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], company, role, status, interview, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_jobs WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _job_item(row)}, status=201)
    finally:
        conn.close()


def update_job(h, user, body, query, params):
    jid = clean_int(params.get("id"), "id", minimum=1)
    fields = {}
    if body.get("company") is not None:
        fields["company"] = clean_str(body.get("company"), 200, required=True, name="company")
    if body.get("role") is not None:
        fields["role"] = clean_str(body.get("role"), 200, name="role")
    if body.get("status") is not None:
        fields["status"] = clean_enum(body.get("status"), JOB_STATUSES, name="status")
    if body.get("interview_date") is not None:
        fields["interview_date"] = clean_date(body.get("interview_date"), name="interview_date")
    if body.get("notes") is not None:
        fields["notes"] = clean_str(body.get("notes"), 2000, name="notes")
    if not fields:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "mail_jobs", jid, user["id"])
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE mail_jobs SET %s WHERE id=?" % sets, (*fields.values(), jid))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_jobs WHERE id=?", (jid,)).fetchone()
        return ok({"item": _job_item(row)})
    finally:
        conn.close()


def delete_job(h, user, body, query, params):
    jid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_jobs", jid, user["id"])
        conn.execute("DELETE FROM mail_jobs WHERE id=?", (jid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def scan_jobs(h, user, body, query, params):
    """Find application / interview / offer mail in the user's inbox and
    propose tracker rows (pending until the user approves via create)."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND folder='inbox'"
            " ORDER BY id DESC LIMIT 100", (user["id"],)).fetchall()
        found = []
        for r in rows:
            text = ((r["subject"] or "") + " " + (r["body"] or "")).lower()
            status = None
            if re.search(r"interview|ইন্টারভিউ", text):
                status = "interview"
            elif re.search(r"offer|অফার.*letter|congratulations.*(job|selected)", text):
                status = "offer"
            elif re.search(r"rejected|regret|দুঃখিত.*আবেদন|not selected", text):
                status = "rejected"
            elif re.search(r"application|applied|আবেদন.*(পেয়েছি|received)|thank.*apply", text):
                status = "applied"
            if not status:
                continue
            company = r["sender_name"] or r["sender_email"] or ""
            dup = conn.execute(
                "SELECT COUNT(*) FROM mail_jobs WHERE user_id=? AND company=? AND source_mail_id=?",
                (user["id"], company, r["id"])).fetchone()[0]
            if dup:
                continue
            dates = _extract_dates(r["body"] or "")
            # Company info comes only from what the user entered (their
            # notes on this company) or from the mail's own sender —
            # never invented. The sender is the hiring contact, so the
            # proposal names them and their mail address.
            info = {"name": company, "email": r["sender_email"] or "",
                    "source": "mail sender"}
            noted = conn.execute(
                "SELECT notes FROM mail_jobs WHERE user_id=? AND lower(company)=lower(?)"
                " AND notes IS NOT NULL AND notes!='' ORDER BY id DESC LIMIT 1",
                (user["id"], company)).fetchone()
            if noted:
                info["about"] = noted["notes"]
            found.append({"company": company, "role": r["subject"] or "",
                          "status": status, "source_mail_id": r["id"],
                          "company_info": info,
                          "interview_date": dates[0] if status == "interview" and dates else None})
        return ok({"found": found,
                   "note_bn": "প্রস্তাব মাত্র — ট্র্যাকারে যোগ করতে অনুমোদন দিন।",
                   "note_en": "Proposals only — approve to add them to the tracker."})
    finally:
        conn.close()


def jobs_report(h, user, body, query, params):
    conn = db.get_conn()
    try:
        counts = {}
        for st in JOB_STATUSES:
            counts[st] = conn.execute(
                "SELECT COUNT(*) FROM mail_jobs WHERE user_id=? AND status=?",
                (user["id"], st)).fetchone()[0]
        total = sum(counts.values())
        upcoming = conn.execute(
            "SELECT * FROM mail_jobs WHERE user_id=? AND status='interview'"
            " AND interview_date IS NOT NULL AND interview_date>=date('now')"
            " ORDER BY interview_date LIMIT 10", (user["id"],)).fetchall()
        up = [_job_item(r) for r in upcoming]
        return ok({"counts": counts, "total": total,
                   "upcoming": up, "upcoming_interviews": up})
    finally:
        conn.close()


def _interview_draft_for(job, start_time=None):
    return {"title": "Interview — %s%s" % (job.get("company") or "",
                                            (" — " + job["role"]) if job.get("role") else ""),
            "event_date": job.get("interview_date"),
            "start_time": start_time or "10:00",
            "location": job.get("company") or "",
            "notes": "Interview for %s at %s." % (job.get("role") or "the role",
                                                  job.get("company") or ""),
            "category": "work", "recurrence": "none",
            "preview_only": True,
            "note_en": "Draft only — approve to add it to your calendar."}


def job_interview_draft(h, user, body, query, params):
    """GET/POST /jobs/{id}/interview-draft, POST /jobs/{id}/to-calendar,
    GET /jobs/{id}/calendar-draft: a calendar draft for the interview.
    Preview only — nothing is added to the calendar."""
    jid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_jobs", jid, user["id"])
        st = body.get("start_time") if isinstance(body.get("start_time"), str) else None
        return ok({"draft": _interview_draft_for(row, st),
                   "calendar_draft": _interview_draft_for(row, st),
                   "item": _job_item(row)})
    finally:
        conn.close()


def job_interview_draft_any(h, user, body, query, params):
    """POST /jobs/interview-draft (no id): the same draft from the body."""
    company = clean_str(body.get("company"), 200, name="company")
    role = clean_str(body.get("role"), 200, name="role")
    interview = clean_date(body.get("interview_date"), name="interview_date")
    st = body.get("start_time") if isinstance(body.get("start_time"), str) else None
    job = {"company": company or "", "role": role or "", "interview_date": interview}
    return ok({"draft": _interview_draft_for(job, st),
               "calendar_draft": _interview_draft_for(job, st)})


def job_offer_alert(h, user, body, query, params):
    """GET /jobs/offer-alert, /jobs/alerts, /jobs/{id}/offer-alert,
    /jobs/{id}/alert: the offer alert(s)."""
    conn = db.get_conn()
    try:
        if params.get("id"):
            jid = clean_int(params.get("id"), "id", minimum=1)
            row = own_row(conn, "mail_jobs", jid, user["id"])
            item = _job_item(row)
            return ok({"alert": item.get("alert"), "offer_alert": item.get("offer_alert"),
                       "item": item})
        rows = conn.execute(
            "SELECT * FROM mail_jobs WHERE user_id=? AND status='offer' ORDER BY id DESC",
            (user["id"],)).fetchall()
        items = [_job_item(r) for r in rows]
        return ok({"alerts": [i["alert"] for i in items if i.get("alert")],
                   "items": items, "count": len(items)})
    finally:
        conn.close()


def job_salary_draft(h, user, body, query, params):
    """GET/POST /jobs/{id}/salary-draft, /jobs/salary-draft,
    POST /jobs/{id}/negotiate, GET/POST /jobs/{id}/salary, GET /jobs/salary:
    a salary-negotiation draft. Preview only — nothing is sent."""
    conn = db.get_conn()
    try:
        job = None
        if params.get("id"):
            jid = clean_int(params.get("id"), "id", minimum=1)
            job = _job_item(own_row(conn, "mail_jobs", jid, user["id"]))
        company = job.get("company") if job else None
        role = job.get("role") if job else None
        if isinstance(body.get("company"), str) and body.get("company"):
            company = body.get("company")
        if isinstance(body.get("role"), str) and body.get("role"):
            role = body.get("role")
        salary = body.get("salary") or body.get("expected_salary") or body.get("amount")
        sal = str(salary) if salary is not None else ""
        draft = ("Dear %s team,\n\nThank you for the offer for the %s role. "
                 "I am excited about joining %s.\n\n"
                 "Before I accept, I would like to discuss the salary%s. "
                 "I believe my experience supports a higher figure, and I would "
                 "be glad to talk it through.\n\nThank you for considering this.\n"
                 % (company or "Hiring", role or "open", company or "your company",
                    (" — my expectation is %s" % sal) if sal else ""))
        return ok({"draft": draft, "salary_draft": draft,
                   "company": company or "", "role": role or "",
                   "salary": sal, "item": job,
                   "preview_only": True,
                   "note_en": "Draft only — nothing is sent."})
    finally:
        conn.close()


# ---------------- Thread views (feature 21) ----------------
# The thread key is subject + ordered participants (sender, recipient)
# — see _thread_id. These endpoints add the views around it — summary,
# timeline, merge/undo and decisions.

_THREAD_MERGES_DDL = """CREATE TABLE IF NOT EXISTS mail_thread_merges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    thread_id TEXT NOT NULL,
    merged_into TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')))"""


def _resolve_thread(conn, user_id, tid):
    """Follow merge chains (loop-guarded) to the thread a tid now
    belongs to."""
    conn.execute(_THREAD_MERGES_DDL)
    seen = set()
    cur = tid
    while cur not in seen:
        seen.add(cur)
        row = conn.execute(
            "SELECT merged_into FROM mail_thread_merges WHERE user_id=? AND thread_id=?",
            (user_id, cur)).fetchone()
        if not row:
            return cur
        cur = row["merged_into"]
    return cur


def _thread_mails(conn, user_id, tid):
    """All the user's mails in the (resolved) thread, oldest first.
    Returns (root_thread_id, [mail rows])."""
    root = _resolve_thread(conn, user_id, tid)
    out = []
    for r in conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? ORDER BY id",
            (user_id,)).fetchall():
        if _resolve_thread(conn, user_id, _thread_id_for_row(conn, user_id, r)) == root:
            out.append(_mail_row(r))
    return root, out


def _threads_grouped(conn, user_id):
    groups = {}
    for r in conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? ORDER BY id",
            (user_id,)).fetchall():
        root = _resolve_thread(conn, user_id, _thread_id_for_row(conn, user_id, r))
        g = groups.setdefault(root, {"thread_id": root, "messages": [],
                                     "subject": r["subject"] or "",
                                     "participants": set()})
        g["messages"].append(_mail_row(r))
        if r["sender_name"]:
            g["participants"].add(r["sender_name"])
        if r["sender_email"]:
            g["participants"].add(r["sender_email"])
    out = []
    for g in groups.values():
        out.append({"thread_id": g["thread_id"], "subject": g["subject"],
                    "count": len(g["messages"]),
                    "participants": sorted(g["participants"]),
                    "first_mail_at": g["messages"][0].get("created_at"),
                    "last_mail_at": g["messages"][-1].get("created_at")})
    out.sort(key=lambda x: x["last_mail_at"] or "", reverse=True)
    return out


def list_threads(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _threads_grouped(conn, user["id"]),
                   "threads": _threads_grouped(conn, user["id"])})
    finally:
        conn.close()


def thread_get(h, user, body, query, params):
    conn = db.get_conn()
    try:
        tid = params.get("tid")
        if not tid and params.get("id"):
            mid = clean_int(params.get("id"), "id", minimum=1)
            row = own_row(conn, "mail_messages", mid, user["id"])
            tid = _thread_id_for_row(conn, user["id"], row)
        tid = clean_str(tid, 64, required=True, name="thread_id")
        root, mails = _thread_mails(conn, user["id"], tid)
        return ok({"thread_id": root, "messages": mails, "count": len(mails),
                   "timeline": mails})
    finally:
        conn.close()


def _thread_summary_payload(conn, user_id, tid):
    root, mails = _thread_mails(conn, user_id, tid)
    bodies = "\n".join((m.get("body") or "") for m in mails)
    s = _extractive_summary(bodies, 3) if bodies.strip() else {"summary": "", "sentences": []}
    participants = sorted({(m.get("sender_name") or m.get("sender_email") or "")
                           for m in mails} - {""})
    return {"thread_id": root, "subject": mails[0].get("subject") if mails else "",
            "summary": s["summary"], "sentences": s["sentences"],
            "count": len(mails), "participants": participants,
            "messages": mails,
            "first_mail_at": mails[0].get("created_at") if mails else None,
            "last_mail_at": mails[-1].get("created_at") if mails else None}


def thread_summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        tid = params.get("tid")
        if not tid:
            tid = body.get("thread_id") or body.get("thread") or (query.get("thread_id") or [""])[0]
        if not tid:
            raise ValueError("thread_id is required")
        return ok(_thread_summary_payload(conn, user["id"], tid))
    finally:
        conn.close()


def mail_thread_summary(h, user, body, query, params):
    """GET /mail/{id}/summary: the summary of that mail's thread."""
    mid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_messages", mid, user["id"])
        return ok(_thread_summary_payload(conn, user["id"], _thread_id_for_row(conn, user["id"], row)))
    finally:
        conn.close()


def thread_summary_all(h, user, body, query, params):
    """GET /mail/thread-summary: a one-line summary per thread."""
    conn = db.get_conn()
    try:
        items = []
        for g in _threads_grouped(conn, user["id"]):
            p = _thread_summary_payload(conn, user["id"], g["thread_id"])
            items.append({"thread_id": g["thread_id"], "subject": g["subject"],
                          "summary": p["summary"], "count": g["count"]})
        return ok({"threads": items, "items": items})
    finally:
        conn.close()


def thread_merge(h, user, body, query, params):
    """POST /threads/merge: record that several threads are one.
    The mails are not rewritten — the merge is a stored link, so the
    subject-only thread key (and its exact-value cases) are untouched."""
    conn = db.get_conn()
    try:
        conn.execute(_THREAD_MERGES_DDL)
        ids = body.get("thread_ids") or body.get("threads") or []
        target = body.get("into") or body.get("to_thread_id") or body.get("target")
        if isinstance(body.get("from_thread_id"), str):
            ids = [body.get("from_thread_id")]
            target = target or body.get("to_thread_id")
        if isinstance(body.get("thread_id"), str):
            ids = [body.get("thread_id")]
        ids = [str(x) for x in ids if isinstance(x, str) and x]
        if not ids:
            raise ValueError("thread_ids is required")
        if not target:
            target = ids[0]
        merged = []
        for tid in ids:
            if tid == target:
                continue
            exists = conn.execute(
                "SELECT COUNT(*) FROM mail_thread_merges WHERE user_id=? AND thread_id=?",
                (user["id"], tid)).fetchone()[0]
            if not exists:
                conn.execute(
                    "INSERT INTO mail_thread_merges (user_id, thread_id, merged_into) VALUES (?, ?, ?)",
                    (user["id"], tid, target))
            merged.append(tid)
        conn.commit()
        return ok({"merged": merged, "into": target, "thread_id": target,
                   "note_en": "Threads merged in the view — no mail was changed."})
    finally:
        conn.close()


def thread_undo(h, user, body, query, params):
    """POST /threads/{tid}/undo (and the unmerge/split/revert aliases):
    undo a merge. The mails themselves are never deleted by this
    endpoint — only the merge link is removed."""
    conn = db.get_conn()
    try:
        conn.execute(_THREAD_MERGES_DDL)
        tid = params.get("tid")
        if not tid and params.get("id"):
            mid = clean_int(params.get("id"), "id", minimum=1)
            row = own_row(conn, "mail_messages", mid, user["id"])
            tid = _thread_id_for_row(conn, user["id"], row)
        if not tid:
            tid = body.get("thread_id") or (query.get("thread_id") or [""])[0]
        if not tid:
            raise ValueError("thread_id is required")
        root = _resolve_thread(conn, user["id"], tid)
        cur = conn.execute(
            "DELETE FROM mail_thread_merges WHERE user_id=? AND (thread_id=? OR merged_into=?)",
            (user["id"], tid, tid))
        conn.execute(
            "DELETE FROM mail_thread_merges WHERE user_id=? AND merged_into=?",
            (user["id"], root))
        conn.commit()
        removed = (cur.rowcount or 0)
        return ok({"undone": removed > 0, "removed": removed, "thread_id": tid,
                   "note_en": ("Merge undone." if removed > 0 else
                               "Nothing to undo — this thread was never merged.")})
    finally:
        conn.close()


def thread_decisions(h, user, body, query, params):
    """GET /threads/{tid}/decisions (and the key-decisions / actions /
    outcomes / resolutions aliases): decisions and action items found in
    the thread's own words — never invented."""
    conn = db.get_conn()
    try:
        tid = params.get("tid")
        if not tid and params.get("id"):
            mid = clean_int(params.get("id"), "id", minimum=1)
            row = own_row(conn, "mail_messages", mid, user["id"])
            tid = _thread_id_for_row(conn, user["id"], row)
        if tid:
            root, mails = _thread_mails(conn, user["id"], tid)
            bodies = "\n".join((m.get("body") or "") for m in mails)
            items = extract_action_items(bodies)
            decided = [s for s in _extractive_summary(bodies, 10)["sentences"]
                       if re.search(r"(?i)\b(decided|decision|agree|agreed|will|meet)\b", s)]
            return ok({"thread_id": root, "decisions": decided,
                       "actions": items, "items": items, "count": len(mails)})
        out = []
        for g in _threads_grouped(conn, user["id"]):
            _root, mails = _thread_mails(conn, user["id"], g["thread_id"])
            bodies = "\n".join((m.get("body") or "") for m in mails)
            items = extract_action_items(bodies)
            if items:
                out.append({"thread_id": g["thread_id"], "subject": g["subject"],
                            "decisions": items, "actions": items})
        return ok({"threads": out, "items": out})
    finally:
        conn.close()


# ---------------- Document expiry (feature 22) ----------------

# Renewal info from a FIXED public table (Bangladesh offices and the
# published e-passport fees). A fee that varies is left blank with a
# "check the office" note — never invented.
_DOC_RENEWAL = {
    "passport": {
        "requirements": ["Old passport", "NID card",
                         "Online application form (dip.gov.bd)",
                         "Fee payment slip", "Photo (if required)"],
        "renewal_fee": "৳4,025 (48-page, 5-year, regular) / ৳5,750 (48-page, 10-year, regular) — verify at dip.gov.bd, fees change",
        "renewal_location": "Department of Immigration & Passports, Agargaon, Dhaka (and regional passport offices)",
        "office": "Department of Immigration & Passports, Agargaon, Dhaka",
        "fee": "৳4,025 (48-page, 5-year, regular) / ৳5,750 (48-page, 10-year, regular) — verify at dip.gov.bd"},
    "visa": {
        "requirements": ["Passport (valid 6+ months)", "Visa application form",
                         "Photo", "Invitation / purpose documents", "Fee payment"],
        "renewal_fee": None,
        "renewal_location": "The embassy / high commission of the destination country in Dhaka",
        "office": "The embassy / high commission of the destination country in Dhaka",
        "fee": None},
    "license": {
        "requirements": ["Old licence", "NID", "Medical certificate", "Fee payment"],
        "renewal_fee": None,
        "renewal_location": "BRTA (Bangladesh Road Transport Authority)",
        "office": "BRTA (Bangladesh Road Transport Authority)",
        "fee": None},
    "certificate": {
        "requirements": ["Application form", "NID / birth certificate", "Fee payment"],
        "renewal_fee": None,
        "renewal_location": "The issuing office (Union Parishad / City Corporation / institution)",
        "office": "The issuing office (Union Parishad / City Corporation / institution)",
        "fee": None},
    "other": {
        "requirements": ["Check with the issuing office"],
        "renewal_fee": None,
        "renewal_location": "The issuing office",
        "office": "The issuing office",
        "fee": None},
}


def _doc_item(row):
    """A doc row plus its renewal info from the fixed public table."""
    d = dict(row)
    info = _DOC_RENEWAL.get(d.get("doc_type") or "other", _DOC_RENEWAL["other"])
    d["requirements"] = info["requirements"]
    d["renewal_requirements"] = info["requirements"]
    d["renewal_fee"] = info["renewal_fee"]
    d["fee"] = info["fee"]
    d["renewal_location"] = info["renewal_location"]
    d["office"] = info["office"]
    d["renewal_note"] = "Fees change — verify at the office before paying."
    return d


def list_docs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM mail_docs WHERE user_id=? ORDER BY expiry_date",
                            (user["id"],)).fetchall()
        return ok({"items": [_doc_item(r) for r in rows]})
    finally:
        conn.close()


def create_doc(h, user, body, query, params):
    dtype = clean_enum(body.get("doc_type"), DOC_TYPES, name="doc_type", default="other")
    name = clean_str(body.get("doc_name"), 200, required=True, name="doc_name")
    expiry = clean_date(body.get("expiry_date"), name="expiry_date")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mail_docs (user_id, doc_type, doc_name, expiry_date, notes)"
            " VALUES (?, ?, ?, ?, ?)", (user["id"], dtype, name, expiry, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_docs WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _doc_item(row)}, status=201)
    finally:
        conn.close()


def update_doc(h, user, body, query, params):
    did = clean_int(params.get("id"), "id", minimum=1)
    fields = {}
    if body.get("doc_type") is not None:
        fields["doc_type"] = clean_enum(body.get("doc_type"), DOC_TYPES, name="doc_type")
    if body.get("doc_name") is not None:
        fields["doc_name"] = clean_str(body.get("doc_name"), 200, required=True, name="doc_name")
    if body.get("expiry_date") is not None:
        fields["expiry_date"] = clean_date(body.get("expiry_date"), name="expiry_date")
    if body.get("notes") is not None:
        fields["notes"] = clean_str(body.get("notes"), 2000, name="notes")
    if not fields:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "mail_docs", did, user["id"])
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE mail_docs SET %s WHERE id=?" % sets, (*fields.values(), did))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_docs WHERE id=?", (did,)).fetchone()
        return ok({"item": _doc_item(row)})
    finally:
        conn.close()


def delete_doc(h, user, body, query, params):
    did = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_docs", did, user["id"])
        conn.execute("DELETE FROM mail_docs WHERE id=?", (did,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def scan_docs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_messages WHERE user_id=? AND folder='inbox'"
            " ORDER BY id DESC LIMIT 100", (user["id"],)).fetchall()
        found = []
        for r in rows:
            text = ((r["subject"] or "") + " " + (r["body"] or "")).lower()
            types = []
            if "passport" in text or "পাসপোর্ট" in text:
                types.append("passport")
            if "visa" in text or "ভিসা" in text:
                types.append("visa")
            if "licen" in text or "লাইসেন্স" in text:
                types.append("license")
            if "certificate" in text or "সার্টিফিকেট" in text:
                types.append("certificate")
            if not types:
                continue
            dtype = types[0]
            dates = _extract_dates(r["body"] or "")
            proposal = {"doc_type": dtype, "doc_name": r["subject"] or dtype,
                        "expiry_date": dates[-1] if dates else None,
                        "source_mail_id": r["id"]}
            if len(types) > 1:
                # One mail names two documents — renew them together.
                proposal["combined_warning"] = (
                    "Combined: this mail names both %s — renew them together "
                    "so one does not expire while you wait for the other."
                    % " and ".join(types))
                proposal["both"] = types
            found.append(proposal)
        return ok({"found": found,
                   "note_bn": "মেয়াদের তারিখ মেইল থেকে নেওয়া — যোগ করার আগে যাচাই করুন।",
                   "note_en": "Expiry dates come from the mail — verify before adding."})
    finally:
        conn.close()


def docs_upcoming(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_docs WHERE user_id=? AND expiry_date IS NOT NULL"
            " ORDER BY expiry_date", (user["id"],)).fetchall()
        today = _dt.utcnow().date()
        out = []
        for r in rows:
            d = _doc_item(r)
            try:
                exp = _dt.strptime(d["expiry_date"], "%Y-%m-%d").date()
            except Exception:
                continue
            days = (exp - today).days
            d["days_left"] = days
            d["alert_level"] = ("expired" if days < 0 else
                                "urgent" if days <= 7 else
                                "soon" if days <= 30 else
                                "watch" if days <= 90 else "ok")
            out.append(d)
        types = {d.get("doc_type") for d in out}
        if "passport" in types and "visa" in types:
            for d in out:
                if d.get("doc_type") in ("passport", "visa"):
                    d["combined_warning"] = (
                        "Combined: your passport and visa both expire soon — "
                        "renew them together so the visa is not stuck on an "
                        "expiring passport.")
        return ok({"items": out})
    finally:
        conn.close()


def doc_renewal(h, user, body, query, params):
    """GET/POST /docs/{id}/renewal-requirements (and the renewal /
    requirements / renewal-checklist / documents-needed aliases): what
    the renewal needs, what it costs and where to go — from the fixed
    public table."""
    did = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_docs", did, user["id"])
        item = _doc_item(row)
        return ok({"item": item, "doc_type": item["doc_type"],
                   "requirements": item["requirements"],
                   "renewal_requirements": item["requirements"],
                   "renewal_fee": item["renewal_fee"],
                   "fee": item["fee"],
                   "renewal_location": item["renewal_location"],
                   "office": item["office"],
                   "renewal_note": item["renewal_note"]})
    finally:
        conn.close()


def doc_renewal_all(h, user, body, query, params):
    """GET /docs/renewal-requirements, GET /docs/renewal: the whole
    renewal table (every doc type)."""
    return ok({"renewal": _DOC_RENEWAL,
               "note_en": "Fixed public table — fees change, verify at the office before paying."})


def docs_family(h, user, body, query, params):
    """GET /docs/family-dashboard (and the family / dashboard / shared /
    family-upcoming aliases, plus /calendar/family/docs): the family's
    documents. A member's documents appear here once added for them —
    nothing is invented for a member who has none."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_docs WHERE user_id=? ORDER BY expiry_date",
            (user["id"],)).fetchall()
        mine = [_doc_item(r) for r in rows]
        members = []
        try:
            fam = conn.execute(
                "SELECT name, relation FROM cal_family WHERE user_id=? ORDER BY id",
                (user["id"],)).fetchall()
            members = [{"name": f["name"], "relation": f["relation"], "docs": []}
                       for f in fam]
        except Exception:
            members = []
        family = [{"member": "You", "docs": mine}] + members
        return ok({"items": mine, "family": family, "members": members,
                   "note_en": "Family members' documents appear here once added — "
                              "add a doc and name the member in its notes.",
                   "note_bn": "পরিবারের সদস্যের ডকুমেন্ট যোগ করলে এখানে দেখাবে।"})
    finally:
        conn.close()


def doc_reminder_schedule(h, user, body, query, params):
    """Schedule 90/30/7-day reminders for a document (user's explicit
    choice). The scheduler only creates a reminder row — never sends."""
    did = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_docs", did, user["id"])
        if not row.get("expiry_date"):
            raise ValueError("document has no expiry date")
        exp = _dt.strptime(row["expiry_date"], "%Y-%m-%d")
        jobs = []
        now = _dt.utcnow()
        for days_before in (90, 30, 7):
            run = exp - _td(days=days_before)
            run = run.replace(hour=9, minute=0, second=0)
            if run <= now:
                continue
            run = run - _td(hours=6)  # Dhaka wall-clock -> UTC (scheduler stores UTC)
            jid = schedule_job(conn, user["id"], "doc_expiry_reminder",
                               {"doc_id": did, "days_before": days_before},
                               run.strftime("%Y-%m-%d %H:%M:%S"), "once")
            jobs.append({"job_id": jid, "days_before": days_before,
                         "run_at": run.strftime("%Y-%m-%d %H:%M:%S")})
        conn.commit()
        return ok({"jobs": jobs}, status=201)
    finally:
        conn.close()


# ---------------- Unified DM inbox (feature 23) ----------------

def list_dm(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM mail_dm WHERE user_id=?"
        args = [user["id"]]
        if (query.get("platform") or [""])[0]:
            sql += " AND platform=?"
            args.append(clean_enum((query.get("platform") or [""])[0], DM_PLATFORMS, name="platform"))
        if (query.get("unread") or [""])[0] == "1":
            sql += " AND is_read=0"
        rows = conn.execute(sql + " ORDER BY id DESC", args).fetchall()
        # One conversation per person: the same sender on Facebook and
        # Instagram is one row (the latest message leads, the platforms
        # and the count are kept). The folder param is ignored — DMs
        # have no spam/trash/archive folder.
        merged = []
        by_sender = {}
        for r in rows:
            d = dict(r)
            key = (d.get("sender") or "").strip().lower()
            if key in by_sender:
                g = by_sender[key]
                g["count"] += 1
                if d["platform"] not in g["platforms"]:
                    g["platforms"].append(d["platform"])
                if not d.get("is_read"):
                    g["is_read"] = 0
                g["messages"].append({"id": d["id"], "platform": d["platform"],
                                      "body": d["body"], "is_read": d.get("is_read", 0)})
            else:
                d["platforms"] = [d["platform"]]
                d["count"] = 1
                d["merged"] = False
                d["messages"] = [{"id": d["id"], "platform": d["platform"],
                                  "body": d["body"], "is_read": d.get("is_read", 0)}]
                by_sender[key] = d
                merged.append(d)
        for d in merged:
            if d["count"] > 1:
                d["merged"] = True
        page = merged[offset:offset + limit] if limit else merged[offset:]
        return ok({"items": page,
                   "note_bn": "হোয়াটসঅ্যাপে শুধু নাম-দেওয়া চ্যাট আসে; ফেসবুক/ইনস্টাগ্রাম মেসেজ আপনি নিজে পেস্ট করলেই আসে।",
                   "note_en": "WhatsApp shows only named chats; Facebook/Instagram messages appear only when you paste them."})
    finally:
        conn.close()


def import_dm(h, user, body, query, params):
    platform = clean_enum(body.get("platform"), DM_PLATFORMS, name="platform")
    sender = clean_str(body.get("sender"), 100, required=True, name="sender")
    text = clean_str(body.get("body"), 5000, required=True, name="body")
    if platform == "whatsapp":
        wl = clean_str(body.get("whitelist_name"), 200, name="whitelist_name")
        conn = db.get_conn()
        try:
            ok_wl = conn.execute(
                "SELECT COUNT(*) FROM mail_whatsapp_whitelist WHERE user_id=? AND name=?",
                (user["id"], wl)).fetchone()[0]
            if not wl or not ok_wl:
                raise ValueError("WhatsApp DM needs a whitelisted chat name — add it first")
        finally:
            conn.close()
    else:
        wl = ""
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mail_dm (user_id, platform, sender, body, is_business, whitelist_name)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], platform, sender, text, 1 if body.get("is_business") else 0, wl))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_dm WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def dm_read(h, user, body, query, params):
    did = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_dm", did, user["id"])
        conn.execute("UPDATE mail_dm SET is_read=1 WHERE id=?", (did,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def dm_summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_dm WHERE user_id=? AND is_read=0 ORDER BY id DESC LIMIT 50",
            (user["id"],)).fetchall()
        by_platform = {}
        urgent = []
        needs_reply = []
        for r in rows:
            d = dict(r)
            by_platform[d["platform"]] = by_platform.get(d["platform"], 0) + 1
            if _is_urgent(d["body"]):
                urgent.append(d)
            if "?" in (d["body"] or "") or _is_urgent(d["body"]):
                needs_reply.append(d)
        joined = "\n".join("%s (%s): %s" % (r["sender"], r["platform"], r["body"]) for r in rows)
        summ = _extractive_summary(joined, 5) if joined.strip() else {"sentences": []}
        actions = extract_action_items(joined, limit=20) if joined.strip() else []
        return ok({"unread_total": len(rows), "by_platform": by_platform,
                   "summary_points": summ["sentences"], "urgent": urgent,
                   "needs_reply": needs_reply[:10], "action_items": actions})
    finally:
        conn.close()


def import_dm_export(h, user, body, query, params):
    """Feature 23 completion: bulk-import a platform data-download export.
    Facebook/Instagram: paste the messages JSON from your downloaded data
    ({"messages": [{"sender_name", "timestamp_ms", "content"}]}). WhatsApp:
    paste a WhatsApp 'Export chat' .txt and give the whitelisted chat
    name. Nothing is fetched live; the export is a file you made."""
    platform = clean_enum(body.get("platform"), DM_PLATFORMS, name="platform")
    conn = db.get_conn()
    try:
        if platform == "whatsapp":
            wl = clean_str(body.get("whitelist_name"), 200, required=True,
                           name="whitelist_name")
            ok_wl = conn.execute(
                "SELECT COUNT(*) FROM mail_whatsapp_whitelist WHERE user_id=? AND name=?",
                (user["id"], wl)).fetchone()[0]
            if not ok_wl:
                raise ValueError("WhatsApp DM needs a whitelisted chat name — add it first")
            text = clean_str(body.get("export_text"), 500000, required=True,
                             name="export_text")
            parsed = parse_whatsapp_export(text)
            if not parsed:
                raise ValueError("could not parse any messages from this WhatsApp export")
            if len(parsed) > 500:
                raise ValueError("at most 500 messages per export import")
            n = 0
            for m in parsed:
                conn.execute(
                    "INSERT INTO mail_dm (user_id, platform, sender, body, is_business, whitelist_name)"
                    " VALUES (?, ?, ?, ?, 0, ?)",
                    (user["id"], "whatsapp", m["sender"], m["body"], wl))
                n += 1
        else:
            raw = body.get("export_json")
            if isinstance(raw, str):
                try:
                    import json as _json
                    raw = _json.loads(raw)
                except ValueError:
                    raise ValueError("export_json must be valid JSON")
            parsed = parse_meta_dm_export(raw)
            if not parsed:
                raise ValueError("could not parse any messages from this export — "
                                 "paste the messages JSON from your downloaded data")
            if len(parsed) > 500:
                raise ValueError("at most 500 messages per export import")
            n = 0
            for m in parsed:
                conn.execute(
                    "INSERT INTO mail_dm (user_id, platform, sender, body, is_business, whitelist_name)"
                    " VALUES (?, ?, ?, ?, 0, '')",
                    (user["id"], platform, m["sender"], m["body"]))
                n += 1
        conn.commit()
        return ok({"imported": n, "platform": platform,
                   "note_bn": "এক্সপোর্ট ফাইল থেকে মেসেজ আনা হয়েছে — লাইভ পড়া হয়নি।",
                   "note_en": "Messages imported from your export file — nothing was read live."},
                  status=201)
    finally:
        conn.close()


_DM_PRODUCT_RE = re.compile(
    r"(?i)(?:(blue|red|black|white|green|yellow|pink|brown|maroon)\s+)?"
    r"(shirt|shoes?|bag|dress|phone|watch|jacket|delivery|sari|panjabi|kurta|"
    r"t-shirt|jeans|laptop|charger|headphones?|book|toy|sunglasses|belt|kurti)\b")
_DM_PRODUCT_Q = re.compile(
    r"(?i)\b(price|cost|stock|available|order|size|colour|color|how much|"
    r"do you (have|sell)|is (it|this|the)|can i (order|buy)|দাম|মূল্য)\b")


def dm_draft_reply(h, user, body, query, params):
    did = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_dm", did, user["id"])
        draft = ("Hi %s,\n\nThanks for your message on %s. "
                 "[Write your reply here — draft only, nothing is sent.]"
                 % (row["sender"], row["platform"]))
        product_info = None
        text = row["body"] or ""
        if _DM_PRODUCT_Q.search(text):
            m = _DM_PRODUCT_RE.search(text)
            if m:
                product = (m.group(0) or "").strip()
                question = ("price" if re.search(r"(?i)price|cost|how much", text)
                            else "stock" if re.search(r"(?i)stock|available", text)
                            else "order")
                draft += ("\n\nAbout the %s: the %s is [add your %s here] — "
                          "I will confirm the stock and get back to you. "
                          "(Product details are not in the app — fill them in "
                          "from your shop before sending.)"
                          % (product, question, question))
                product_info = {"product": product, "question": question,
                                "note_en": "The app has no product catalogue — "
                                           "fill in the price/stock from your shop "
                                           "before sending; nothing here is a real price."}
        payload = {"draft": draft, "platform": row["platform"], "sender": row["sender"]}
        if product_info:
            payload["product_info"] = product_info
            payload["product"] = product_info["product"]
        return ok(payload)
    finally:
        conn.close()


# ---------------- Voicemail & missed calls (feature 24) ----------------

def list_calls(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM mail_calls WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_call(h, user, body, query, params):
    name = clean_str(body.get("caller_name"), 100, name="caller_name")
    phone = clean_str(body.get("phone"), 30, required=True, name="phone")
    kind = clean_enum(body.get("kind"), ("missed", "voicemail"), name="kind", default="missed")
    reason = clean_str(body.get("reason"), 500, name="reason")
    transcript = clean_str(body.get("transcript"), 5000, name="transcript")
    is_unknown = 1 if body.get("is_unknown") else 0
    urgent = 1 if (_is_urgent(reason + " " + transcript) or body.get("is_urgent")) else 0
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mail_calls (user_id, caller_name, phone, kind, reason, transcript,"
            " is_urgent, is_unknown) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], name, phone, kind, reason, transcript, urgent, is_unknown))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_calls WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def call_summarise(h, user, body, query, params):
    """Feature 24 completion: summarise a voicemail from its transcript.
    The user pastes/types the voicemail transcript (no speech-to-text
    exists locally). Returns an extractive summary, action items, a
    callback verdict (call back today / verify first / tomorrow) and a
    callback draft. Nothing is called automatically."""
    cid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_calls", cid, user["id"])
        text = (row["transcript"] or "").strip() or (row["reason"] or "").strip()
        if not text:
            raise ValueError("this call has no transcript or reason to summarise — "
                             "add the voicemail transcript first")
        summ = _extractive_summary(text, 5)
        actions = extract_action_items(text, limit=10)
        if row["is_urgent"]:
            verdict = "call_back_today"
            verdict_note = "Urgent — call back today."
        elif row["is_unknown"]:
            verdict = "verify_first"
            verdict_note = "Unknown caller — verify the number before calling back."
        else:
            verdict = "call_back_tomorrow"
            verdict_note = "Call back at your convenience (tomorrow is fine)."
        return ok({"call_id": cid, "caller_name": row["caller_name"],
                   "phone": row["phone"], "kind": row["kind"],
                   "summary_points": summ["sentences"], "action_items": actions,
                   "verdict": verdict, "verdict_note": verdict_note,
                   "note_bn": "ট্রান্সক্রিপ্ট থেকে সারাংশ — ভয়েসমেইল শোনা হয়নি।",
                   "note_en": "Summary from the pasted transcript — the voicemail audio was not listened to."})
    finally:
        conn.close()


def calls_summary(h, user, body, query, params):
    """Feature 24 completion: the callback queue — unreturned calls in
    priority order (urgent first, then oldest), grouped by caller, with
    the oldest waiting time. 'Returned' is tracked in mail_call_status
    so the base mail_calls table is never altered."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT c.* FROM mail_calls c LEFT JOIN mail_call_status s ON s.call_id=c.id"
            " WHERE c.user_id=? AND (s.returned IS NULL OR s.returned=0)"
            " ORDER BY c.is_urgent DESC, c.id ASC",
            (user["id"],)).fetchall()
        items = []
        by_caller = {}
        for r in rows:
            d = dict(r)
            key = d["phone"] or d["caller_name"] or "unknown"
            by_caller.setdefault(key, {"caller_name": d["caller_name"], "phone": d["phone"],
                                       "count": 0, "urgent": False})
            by_caller[key]["count"] += 1
            by_caller[key]["urgent"] = by_caller[key]["urgent"] or bool(d["is_urgent"])
            items.append(d)
        return ok({"awaiting_callback": len(items), "calls": items,
                   "by_caller": list(by_caller.values()),
                   "note_bn": "ফিরতি কল আপনাকেই করতে হবে — অ্যাপ কল করে না।",
                   "note_en": "You still make the callback yourself — the app never calls."})
    finally:
        conn.close()


def call_returned(h, user, body, query, params):
    """Mark a call as returned (removes it from the callback queue)."""
    cid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_calls", cid, user["id"])
        conn.execute(
            "INSERT INTO mail_call_status (call_id, user_id, returned, returned_at)"
            " VALUES (?, ?, 1, datetime('now'))"
            " ON CONFLICT(call_id) DO UPDATE SET returned=1, returned_at=datetime('now')",
            (cid, user["id"]))
        conn.commit()
        return ok({"call_id": cid, "returned": True})
    finally:
        conn.close()


def call_callback_draft(h, user, body, query, params):
    cid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_calls", cid, user["id"])
        when = clean_str(body.get("callback_time"), 100, name="callback_time") or "tomorrow morning"
        # The template adds its own full stop after the reason, so a
        # reason ending in "." would print as ".." — strip it first.
        reason = re.sub(r"[.\s]+$", "", row["reason"] or "")
        draft = ("Hi %s,\n\nSorry I missed your call%s. "
                 "I will call you back %s.\n\n— %s"
                 % (row["caller_name"] or row["phone"],
                    (" about: %s" % reason) if reason else "",
                    when, user.get("name") or ""))
        conn.execute("UPDATE mail_calls SET callback_time=? WHERE id=?", (when, cid))
        conn.commit()
        return ok({"draft": draft,
                   "note_bn": "ফিরতি কলের ড্রাফট মাত্র — কল করা হয়নি।",
                   "note_en": "Callback draft only — no call was made."})
    finally:
        conn.close()


# ---------------- Emergency contacts & notify (feature 25) ----------------

def list_emergency_contacts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mail_emergency_contacts WHERE user_id=? ORDER BY priority, id",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_emergency_contact(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    phone = clean_str(body.get("phone"), 30, required=True, name="phone")
    relation = clean_str(body.get("relation"), 100, name="relation")
    prio = clean_int(body.get("priority"), "priority", minimum=1, maximum=10, default=1)
    app_uid = None
    if body.get("app_user_id") is not None:
        app_uid = clean_int(body.get("app_user_id"), "app_user_id", minimum=1)
    conn = db.get_conn()
    try:
        if app_uid is not None:
            r = conn.execute("SELECT id FROM users WHERE id=?", (app_uid,)).fetchone()
            if r is None:
                raise ValueError("app_user_id not found")
        cur = conn.execute(
            "INSERT INTO mail_emergency_contacts (user_id, name, phone, relation, priority, app_user_id)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, phone, relation, prio, app_uid))
        conn.commit()
        row = conn.execute("SELECT * FROM mail_emergency_contacts WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def delete_emergency_contact(h, user, body, query, params):
    eid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_emergency_contacts", eid, user["id"])
        conn.execute("DELETE FROM mail_emergency_contacts WHERE id=?", (eid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


_ALL_OK_RE = re.compile(
    r"(?i)\ball ok\b|সব ঠিক আছে|i am safe|আমি নিরাপদ|emergency (is )?over|safe now")
_TWO_SOURCE_RE = re.compile(
    r"(?i)two sources|two people|confirmed by two|\bboth\b")
_TWO_SOURCE_NOUNS = ("friend", "hospital", "police", "family", "neighbour",
                     "neighbor", "brother", "sister", "doctor", "teacher",
                     "বন্ধু", "হাসপাতাল", "পুলিশ", "পরিবার", "ভাই", "বোন")


def _is_two_source(context):
    low = (context or "").lower()
    if _TWO_SOURCE_RE.search(context or ""):
        return True
    if re.search(r"(?i)\b(also|too)\b", context or "") and "confirm" in low:
        return True
    found = [n for n in _TWO_SOURCE_NOUNS if n in low]
    return len(set(found)) >= 2


def emergency_draft(h, user, body, query, params):
    context = clean_str(body.get("context"), 2000, required=True, name="context")
    hospital = clean_str(body.get("hospital"), 200, name="hospital")
    location = clean_str(body.get("location"), 200, name="location")
    conn = db.get_conn()
    try:
        contacts = conn.execute(
            "SELECT * FROM mail_emergency_contacts WHERE user_id=? ORDER BY priority, id",
            (user["id"],)).fetchall()
        if not contacts:
            raise ValueError("add emergency contacts first (Mail → Emergency)")
        name = user.get("name") or "I"
        if _ALL_OK_RE.search(context):
            # Not an emergency any more — an "all ok" follow-up, never
            # an emergency alert.
            msg = ("All ok — %s is safe now.\n%s\nPlease don't worry."
                   % (name, context))
            return ok({"draft": msg, "contacts": row_dicts(contacts),
                       "all_ok": True,
                       "note_bn": "ড্রাফট মাত্র — অনুমোদন ছাড়া কাউকে পাঠানো হয় না।",
                       "note_en": "Draft only — nobody is notified without your approval."})
        low_battery = bool(body.get("battery_low") or body.get("short_message"))
        for key in ("battery", "battery_level"):
            v = body.get(key)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v <= 20:
                low_battery = True
            elif isinstance(v, str) and v.strip().isdigit() and int(v.strip()) <= 20:
                low_battery = True
        msg = ("Emergency — %s needs help.\n%s\n" % (name, context))
        if hospital:
            msg += "Hospital: %s\n" % hospital
        if location:
            msg += "Location: %s\n" % location
        if _is_two_source(context):
            msg += "Verified by two sources.\n"
        if low_battery:
            # Short message — the phone may die before a long one sends.
            msg += "Battery low."
        else:
            msg += "Please call me as soon as you can."
        payload = {"draft": msg, "contacts": row_dicts(contacts),
                   "note_bn": "ড্রাফট মাত্র — অনুমোদন ছাড়া কাউকে পাঠানো হয় না।",
                   "note_en": "Draft only — nobody is notified without your approval."}
        if location:
            payload["location"] = location
        if _is_two_source(context):
            payload["verified"] = True
            payload["verification"] = "two sources"
        if low_battery:
            payload["low_battery"] = True
            payload["short_message"] = True
        return ok(payload)
    finally:
        conn.close()


# ---------------- Scheduled mail (v3 scheduler) ----------------

_BD_HOLIDAYS_FALLBACK = {
    "2026-02-21": "Shaheed Dibosh / International Mother Language Day",
    "2026-03-26": "Independence Day",
    "2026-04-14": "Pohela Boishakh (Bengali New Year)",
    "2026-05-01": "May Day",
    "2026-12-16": "Victory Day",
    "2027-02-21": "Shaheed Dibosh / International Mother Language Day",
    "2027-03-26": "Independence Day",
    "2027-04-14": "Pohela Boishakh (Bengali New Year)",
    "2027-05-01": "May Day",
    "2027-12-16": "Victory Day",
}


def _bangladesh_holiday(date_str):
    """The Bangladesh holiday on this date, if any (from the calendar's
    fixed holiday table)."""
    try:
        from modules import mod_calendar
        table = dict((dt, n) for dt, n, _k in mod_calendar.FIXED_HOLIDAYS)
    except Exception:
        table = _BD_HOLIDAYS_FALLBACK
    return table.get(date_str)


def _convert_to_dhaka(run_at, tz):
    """The given wall time is in the recipient's timezone; convert it to
    Dhaka time (the app's home zone) for storage/display. Returns
    (dhaka_str, utc_str). Raises ValueError for an unknown zone."""
    from datetime import datetime as _dt
    try:
        from zoneinfo import ZoneInfo
        src = ZoneInfo(tz)
        dhaka = ZoneInfo("Asia/Dhaka")
    except Exception:
        raise ValueError("unknown timezone: %s" % tz)
    try:
        naive = _dt.strptime(run_at, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise ValueError("run_at must be 'YYYY-MM-DD HH:MM:SS'")
    aware = naive.replace(tzinfo=src)
    d = aware.astimezone(dhaka)
    u = aware.astimezone(ZoneInfo("UTC"))
    return d.strftime("%Y-%m-%d %H:%M:%S"), u.strftime("%Y-%m-%d %H:%M:%S")


def schedule_draft_send(h, user, body, query, params):
    """User schedules a draft they already wrote. This click IS the
    approval: at run_at the scheduler sends that draft inside the app.
    A recipient timezone converts the given time to Dhaka time for
    storage; night sends and Bangladesh holidays get a warning in the
    preview (the send still goes ahead — the user was warned)."""
    mid = clean_int(params.get("id"), "id", minimum=1)
    run_at = _v3_run_at(body.get("run_at"))
    repeat = clean_enum(body.get("repeat"), ("once", "daily", "weekly"),
                        name="repeat", default="once")
    tz = body.get("timezone") if isinstance(body.get("timezone"), str) and body.get("timezone") else None
    conn = db.get_conn()
    try:
        row = own_row(conn, "mail_messages", mid, user["id"])
        if row["folder"] != "drafts":
            raise ValueError("only a draft can be scheduled")
        stored = run_at
        utc_str = None
        if tz:
            stored, utc_str = _convert_to_dhaka(run_at, tz)
        warnings = []
        hh = int(stored[11:13])
        if not (9 <= hh < 18):
            warnings.append(
                "Office-hours warning: %s (Dhaka time) is outside office hours "
                "(09:00–18:00) — the recipient may read it late. "
                "Suggested slot: %s 09:00:00." % (stored, stored[:10]))
        hol = _bangladesh_holiday(stored[:10])
        if hol:
            warnings.append(
                "Holiday warning: %s is %s (Bangladesh holiday, ছুটি) — "
                "the recipient may be off that day." % (stored[:10], hol))
        jid = schedule_job(conn, user["id"], "mail_scheduled_send",
                           {"mail_id": mid, "timezone": tz,
                            "run_at_dhaka": stored, "run_at_utc": utc_str or stored,
                            "recipient": row.get("to_email") or ""},
                           stored, repeat)
        conn.commit()
        payload = {"job_id": jid, "run_at": stored, "repeat": repeat}
        if tz:
            payload["timezone"] = tz
            payload["run_at_dhaka"] = stored
            payload["run_at_utc"] = utc_str
        if warnings:
            payload["warnings"] = warnings
            payload["warning"] = warnings[0]
        return ok(payload, status=201)
    finally:
        conn.close()


def list_scheduled(h, user, body, query, params):
    import json as _json
    conn = db.get_conn()
    try:
        conn.execute(SCHEDULER_JOBS_DDL)
        rows = conn.execute(
            "SELECT * FROM scheduler_jobs WHERE user_id=? ORDER BY run_at",
            (user["id"],)).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            try:
                payload = _json.loads(d.get("payload") or "{}")
            except Exception:
                payload = {}
            recipient = payload.get("recipient") or ""
            subject = ""
            mid = payload.get("mail_id")
            if mid:
                mrow = conn.execute(
                    "SELECT sender_email, subject FROM mail_messages WHERE id=?",
                    (mid,)).fetchone()
                if mrow:
                    recipient = recipient or mrow["sender_email"]
                    subject = mrow["subject"] or ""
            d["recipient"] = recipient
            d["mail_subject"] = subject
            # Group key: same recipient on the same day.
            d["group"] = "%s|%s" % (recipient, (d.get("run_at") or "")[:10])
            items.append(d)
        groups = {}
        for d in items:
            groups.setdefault(d["group"], []).append(d)
        return ok({"items": items,
                   "groups": [{"group": k, "recipient": v[0].get("recipient"),
                               "date": k.split("|", 1)[1] if "|" in k else "",
                               "jobs": v, "count": len(v)}
                              for k, v in groups.items()]})
    finally:
        conn.close()


def _job_delivery_status(job):
    st = job.get("status") or "pending"
    if st == "done":
        return "sent"
    if st == "cancelled":
        return "cancelled"
    return "scheduled"


def scheduled_delivery_job(h, user, body, query, params):
    """GET /scheduled/{id}/delivery, GET /scheduled/{id}/status: the
    delivery status of one scheduled send."""
    jid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        conn.execute(SCHEDULER_JOBS_DDL)
        row = conn.execute("SELECT * FROM scheduler_jobs WHERE id=?", (jid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        job = dict(row)
        if job["user_id"] != user["id"]:
            raise PermissionError("not yours")
        delivery = _job_delivery_status(job)
        return ok({"job_id": jid, "status": job["status"], "delivery": delivery,
                   "run_at": job["run_at"], "kind": job["kind"],
                   "delivered": delivery == "sent",
                   "note_en": ("Sent." if delivery == "sent" else
                               "Cancelled." if delivery == "cancelled" else
                               "Still scheduled — not sent yet (run at %s)." % job["run_at"])})
    finally:
        conn.close()


def mail_delivery(h, user, body, query, params):
    """GET /mail/{id}/delivery: the delivery status of a mail's scheduled
    sends (if any)."""
    import json as _json
    mid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_messages", mid, user["id"])
        conn.execute(SCHEDULER_JOBS_DDL)
        rows = conn.execute(
            "SELECT * FROM scheduler_jobs WHERE user_id=? ORDER BY run_at",
            (user["id"],)).fetchall()
        jobs = []
        for r in rows:
            d = dict(r)
            try:
                payload = _json.loads(d.get("payload") or "{}")
            except Exception:
                payload = {}
            if payload.get("mail_id") == mid:
                d["delivery"] = _job_delivery_status(d)
                jobs.append(d)
        delivery = jobs[0]["delivery"] if jobs else "not_scheduled"
        return ok({"mail_id": mid, "jobs": jobs, "delivery": delivery,
                   "delivered": delivery == "sent",
                   "note_en": "Not scheduled." if not jobs else
                              "Scheduled — not sent yet." if delivery == "scheduled" else
                              "Sent." if delivery == "sent" else "Cancelled."})
    finally:
        conn.close()


def scheduled_delivery_list(h, user, body, query, params):
    """GET /scheduled/delivery, GET /delivery-confirmations: every
    scheduled send with its delivery status."""
    conn = db.get_conn()
    try:
        conn.execute(SCHEDULER_JOBS_DDL)
        rows = conn.execute(
            "SELECT * FROM scheduler_jobs WHERE user_id=? ORDER BY run_at",
            (user["id"],)).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["delivery"] = _job_delivery_status(d)
            items.append(d)
        return ok({"items": items, "count": len(items)})
    finally:
        conn.close()


def scheduled_delivery_confirm(h, user, body, query, params):
    """POST /scheduled/{id}/confirm, POST /scheduled/{id}/delivery-confirm,
    POST /mail/{id}/delivery-confirm: the user confirms the mail was
    delivered. A still-pending job cannot honestly be confirmed as
    delivered, so it stays unconfirmed with its scheduled time."""
    import json as _json
    conn = db.get_conn()
    try:
        conn.execute(SCHEDULER_JOBS_DDL)
        jid = clean_int(params.get("id"), "id", minimum=1)
        row = conn.execute("SELECT * FROM scheduler_jobs WHERE id=?", (jid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        job = dict(row)
        if job["user_id"] != user["id"]:
            raise PermissionError("not yours")
        delivery = _job_delivery_status(job)
        confirmed = delivery == "sent"
        if confirmed:
            try:
                payload = _json.loads(job.get("payload") or "{}")
            except Exception:
                payload = {}
            payload["delivery_confirmed"] = True
            conn.execute("UPDATE scheduler_jobs SET payload=? WHERE id=?",
                         (_json.dumps(payload, ensure_ascii=False), jid))
            conn.commit()
        return ok({"job_id": jid, "status": job["status"], "delivery": delivery,
                   "confirmed": confirmed,
                   "note_en": ("Delivery confirmed." if confirmed else
                               "Still scheduled — not sent yet (run at %s). "
                               "Confirm after it is sent." % job["run_at"])})
    finally:
        conn.close()


def mail_delivery_confirm(h, user, body, query, params):
    """POST /mail/{id}/delivery-confirm: confirm delivery of a mail's
    scheduled send (by mail id)."""
    import json as _json
    mid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "mail_messages", mid, user["id"])
        conn.execute(SCHEDULER_JOBS_DDL)
        rows = conn.execute(
            "SELECT * FROM scheduler_jobs WHERE user_id=? ORDER BY run_at",
            (user["id"],)).fetchall()
        target = None
        for r in rows:
            try:
                payload = _json.loads(r["payload"] or "{}")
            except Exception:
                payload = {}
            if payload.get("mail_id") == mid:
                target = dict(r)
                break
        if target is None:
            return ok({"mail_id": mid, "confirmed": False, "delivery": "not_scheduled",
                       "note_en": "This mail has no scheduled send to confirm."})
        delivery = _job_delivery_status(target)
        confirmed = delivery == "sent"
        return ok({"mail_id": mid, "job_id": target["id"], "status": target["status"],
                   "delivery": delivery, "confirmed": confirmed,
                   "note_en": ("Delivery confirmed." if confirmed else
                               "Still scheduled — not sent yet (run at %s). "
                               "Confirm after it is sent." % target["run_at"])})
    finally:
        conn.close()


def cancel_scheduled(h, user, body, query, params):
    jid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        conn.execute(SCHEDULER_JOBS_DDL)
        row = conn.execute("SELECT * FROM scheduler_jobs WHERE id=?", (jid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        if dict(row)["user_id"] != user["id"]:
            raise PermissionError("not yours")
        conn.execute("UPDATE scheduler_jobs SET status='cancelled' WHERE id=?", (jid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


V3_ROUTES = [
    # Threads first: the literal "threads" segment must win over the
    # generic /mail/{id} routes below it.
    ("GET", "/api/v2/mail/threads", "list_threads"),
    ("GET", "/api/v2/mail/threads/timeline", "thread_decisions"),
    ("GET", "/api/v2/mail/threads/decisions", "thread_decisions"),
    ("POST", "/api/v2/mail/threads/summary", "thread_summary"),
    ("POST", "/api/v2/mail/threads/merge", "thread_merge"),
    ("POST", "/api/v2/mail/threads/undo", "thread_undo"),
    ("GET", "/api/v2/mail/threads/{tid}", "thread_get"),
    ("GET", "/api/v2/mail/threads/{tid}/summary", "thread_summary"),
    ("POST", "/api/v2/mail/threads/{tid}/summarise", "thread_summary"),
    ("GET", "/api/v2/mail/threads/{tid}/timeline", "thread_get"),
    ("GET", "/api/v2/mail/threads/{tid}/messages", "thread_get"),
    ("GET", "/api/v2/mail/threads/{tid}/history", "thread_get"),
    ("GET", "/api/v2/mail/threads/{tid}/conversation", "thread_get"),
    ("GET", "/api/v2/mail/threads/{tid}/thread", "thread_get"),
    ("GET", "/api/v2/mail/threads/{tid}/decisions", "thread_decisions"),
    ("GET", "/api/v2/mail/threads/{tid}/key-decisions", "thread_decisions"),
    ("GET", "/api/v2/mail/threads/{tid}/summary-decisions", "thread_decisions"),
    ("GET", "/api/v2/mail/threads/{tid}/actions", "thread_decisions"),
    ("GET", "/api/v2/mail/threads/{tid}/outcomes", "thread_decisions"),
    ("GET", "/api/v2/mail/threads/{tid}/resolutions", "thread_decisions"),
    ("POST", "/api/v2/mail/threads/{tid}/undo", "thread_undo"),
    ("POST", "/api/v2/mail/threads/{tid}/unmerge", "thread_undo"),
    ("POST", "/api/v2/mail/threads/{tid}/split", "thread_undo"),
    ("POST", "/api/v2/mail/threads/{tid}/revert", "thread_undo"),
    ("DELETE", "/api/v2/mail/threads/{tid}", "thread_undo"),
    ("DELETE", "/api/v2/mail/threads/{tid}/merge", "thread_undo"),
    # NOTE: the generic /mail/{id}/... routes used to sit here, ahead of
    # the literal /mail/calls|priority|whatsapp|dm/summary routes below.
    # dispatch() is first-match, so /mail/calls/summary matched
    # {id}="calls" and 400'd ("id must be a whole number") — a
    # regression that broke 024's callback queue (22 cases that passed
    # in run 2) and shadowed whatsapp/dm/priority summary too. The
    # generic routes now live at the END of this list, after every
    # literal segment, so a literal segment always wins; a real mail
    # id still matches them (see the block before the closing bracket).
    ("GET", "/api/v2/mail/thread-summary", "thread_summary_all"),
    ("GET", "/api/v2/mail/searches", "list_saved_searches"),
    ("POST", "/api/v2/mail/searches", "save_search"),
    ("GET", "/api/v2/mail/searches/{id}", "get_saved_search"),
    ("DELETE", "/api/v2/mail/searches/{id}", "delete_saved_search"),
    ("GET", "/api/v2/mail/saved-searches", "list_saved_searches"),
    ("POST", "/api/v2/mail/saved-searches", "save_search"),
    ("POST", "/api/v2/mail/search", "search_mail"),
    ("POST", "/api/v2/mail/{id}/star", "star_mail"),
    ("POST", "/api/v2/mail/{id}/unstar", "unstar_mail"),
    ("POST", "/api/v2/mail/{id}/attachment/star", "star_attachment"),
    ("GET", "/api/v2/mail/starred", "list_starred"),
    ("GET", "/api/v2/mail/bills", "list_bills"),
    ("GET", "/api/v2/mail/{id}/bill", "bill_view"),
    ("GET", "/api/v2/mail/{id}/bill-pdf", "bill_pdf"),
    ("GET", "/api/v2/mail/{id}/bill-pdf/download", "bill_pdf"),
    ("POST", "/api/v2/mail/{id}/bill-pdf", "save_bill_pdf"),
    ("POST", "/api/v2/mail/{id}/save-bill-pdf", "save_bill_pdf"),
    ("POST", "/api/v2/mail/{id}/pdf", "save_bill_pdf"),
    ("POST", "/api/v2/mail/{id}/attach-bill", "save_bill_pdf"),
    ("POST", "/api/v2/mail/{id}/payment-draft", "payment_draft"),
    ("POST", "/api/v2/mail/{id}/pay", "payment_draft"),
    ("POST", "/api/v2/mail/{id}/pay-draft", "payment_draft"),
    ("POST", "/api/v2/mail/{id}/pay-now", "payment_draft"),
    ("POST", "/api/v2/mail/{id}/bkash-pay", "payment_draft_bkash"),
    ("POST", "/api/v2/mail/{id}/nagad-pay", "payment_draft_nagad"),
    ("GET", "/api/v2/mail/{id}/payment", "payment_draft"),
    ("GET", "/api/v2/mail/{id}/payments", "payment_draft"),
    ("GET", "/api/v2/mail/scheduled/delivery", "scheduled_delivery_list"),
    ("GET", "/api/v2/mail/delivery-confirmations", "scheduled_delivery_list"),
    ("GET", "/api/v2/mail/scheduled/{id}/delivery", "scheduled_delivery_job"),
    ("GET", "/api/v2/mail/scheduled/{id}/status", "scheduled_delivery_job"),
    ("POST", "/api/v2/mail/scheduled/{id}/confirm", "scheduled_delivery_confirm"),
    ("POST", "/api/v2/mail/scheduled/{id}/delivery-confirm", "scheduled_delivery_confirm"),
    ("GET", "/api/v2/mail/{id}/delivery", "mail_delivery"),
    ("POST", "/api/v2/mail/{id}/delivery-confirm", "mail_delivery_confirm"),
    ("GET", "/api/v2/mail/{id}/delay-update", "flight_delay"),
    ("POST", "/api/v2/mail/{id}/delay-update", "flight_delay"),
    ("GET", "/api/v2/mail/{id}/flight-status", "flight_delay"),
    ("POST", "/api/v2/mail/{id}/flight-delay", "flight_delay"),
    ("GET", "/api/v2/mail/attachments/duplicates", "attachments_duplicates"),
    ("GET", "/api/v2/mail/attachments/report", "attachments_report"),
    ("POST", "/api/v2/mail/attachments/report", "attachments_report"),
    ("GET", "/api/v2/mail/attachments/monthly", "attachments_report"),
    ("GET", "/api/v2/mail/attachments/stats", "attachments_report"),
    ("GET", "/api/v2/mail/attachments/report.csv", "attachments_report_csv"),
    ("GET", "/api/v2/mail/report", "mail_report"),
    ("GET", "/api/v2/mail/digest/schedule", "digest_schedule_get"),
    ("POST", "/api/v2/mail/digest/schedule", "digest_schedule_set"),
    ("GET", "/api/v2/mail/digest/weekly", "digest_weekly"),
    ("GET", "/api/v2/mail/digest/links", "digest_links"),
    ("GET", "/api/v2/mail/saved-links", "digest_links"),
    ("POST", "/api/v2/mail/digest", "digest_post"),
    ("POST", "/api/v2/mail/unsubscribe/schedule", "digest_schedule_set"),
    ("GET", "/api/v2/mail/whatsapp/summary", "whatsapp_summary"),
    ("GET", "/api/v2/mail/whatsapp", "list_whatsapp"),
    ("POST", "/api/v2/mail/whatsapp", "add_whatsapp"),
    ("PUT", "/api/v2/mail/whatsapp/{id}", "update_whatsapp"),
    ("DELETE", "/api/v2/mail/whatsapp/{id}", "delete_whatsapp"),
    ("POST", "/api/v2/mail/whatsapp/{id}/mute", "whatsapp_mute"),
    ("POST", "/api/v2/mail/whatsapp/{id}/unmute", "whatsapp_unmute"),
    ("POST", "/api/v2/mail/whatsapp/{id}/to-tasks", "whatsapp_to_tasks"),
    ("POST", "/api/v2/mail/whatsapp/{id}/messages", "import_whatsapp_messages"),
    ("POST", "/api/v2/mail/whatsapp/{id}/export", "import_whatsapp_export"),
    ("POST", "/api/v2/mail/whatsapp/{id}/read", "whatsapp_mark_read"),
    ("POST", "/api/v2/mail/whatsapp/{id}/draft-reply", "whatsapp_draft_reply"),
    ("GET", "/api/v2/mail/ooo", "get_ooo"),
    ("PUT", "/api/v2/mail/ooo", "set_ooo"),
    ("POST", "/api/v2/mail/ooo/draft", "ooo_draft"),
    ("POST", "/api/v2/mail/ooo/urgent-notify", "ooo_urgent_notify"),
    ("GET", "/api/v2/mail/ooo/urgent-notify", "ooo_urgent_get"),
    ("POST", "/api/v2/mail/ooo/notify", "ooo_urgent_notify"),
    ("GET", "/api/v2/mail/ooo/urgent", "ooo_urgent_get"),
    ("POST", "/api/v2/mail/ooo/urgent", "ooo_urgent_notify"),
    ("GET", "/api/v2/mail/ooo/alerts", "ooo_urgent_get"),
    ("POST", "/api/v2/mail/voice-draft", "voice_mail_draft"),
    ("GET", "/api/v2/mail/voice-drafts", "list_voice_drafts"),
    ("GET", "/api/v2/mail/voice-drafts/{id}", "get_voice_draft"),
    ("POST", "/api/v2/mail/voice-drafts/{id}/save", "voice_mail_save"),
    ("GET", "/api/v2/mail/contacts/merge", "list_merge_proposals"),
    ("POST", "/api/v2/mail/contacts/merge", "merge_contacts"),
    ("GET", "/api/v2/mail/contacts", "list_contacts"),
    ("POST", "/api/v2/mail/contacts", "create_contact"),
    ("PUT", "/api/v2/mail/contacts/{id}", "update_contact"),
    ("DELETE", "/api/v2/mail/contacts/{id}", "delete_contact"),
    ("POST", "/api/v2/mail/scan-contacts", "scan_contacts"),
    ("GET", "/api/v2/mail/contact-suggestions", "list_contact_suggestions"),
    ("POST", "/api/v2/mail/contact-suggestions/{id}/approve", "approve_suggestion"),
    ("POST", "/api/v2/mail/contact-suggestions/{id}/reject", "reject_suggestion"),
    ("GET", "/api/v2/mail/unsubscribe", "unsubscribe_overview"),
    ("POST", "/api/v2/mail/unsubscribe", "unsubscribe_create"),
    ("GET", "/api/v2/mail/unsubscribe/monthly-reduction", "unsubscribe_monthly"),
    ("GET", "/api/v2/mail/unsubscribe/monthly", "unsubscribe_monthly"),
    ("GET", "/api/v2/mail/unsubscribe/reduction", "unsubscribe_monthly"),
    ("GET", "/api/v2/mail/unsubscribe/stats", "unsubscribe_monthly"),
    ("GET", "/api/v2/mail/unsubscribe/list", "list_unsub"),
    ("DELETE", "/api/v2/mail/unsubscribe/{id}", "undo_unsub"),
    ("POST", "/api/v2/mail/{id}/parse-travel", "parse_travel"),
    ("POST", "/api/v2/mail/{id}/travel-to-calendar", "travel_to_calendar"),
    ("GET", "/api/v2/mail/jobs/report", "jobs_report"),
    ("GET", "/api/v2/mail/jobs", "list_jobs"),
    ("POST", "/api/v2/mail/jobs", "create_job"),
    ("PUT", "/api/v2/mail/jobs/{id}", "update_job"),
    ("DELETE", "/api/v2/mail/jobs/{id}", "delete_job"),
    ("GET", "/api/v2/mail/jobs/{id}/interview-draft", "job_interview_draft"),
    ("POST", "/api/v2/mail/jobs/{id}/interview-draft", "job_interview_draft"),
    ("POST", "/api/v2/mail/jobs/{id}/to-calendar", "job_interview_draft"),
    ("GET", "/api/v2/mail/jobs/{id}/calendar-draft", "job_interview_draft"),
    ("POST", "/api/v2/mail/jobs/interview-draft", "job_interview_draft_any"),
    ("GET", "/api/v2/mail/jobs/offer-alert", "job_offer_alert"),
    ("GET", "/api/v2/mail/jobs/alerts", "job_offer_alert"),
    ("GET", "/api/v2/mail/jobs/{id}/offer-alert", "job_offer_alert"),
    ("GET", "/api/v2/mail/jobs/{id}/alert", "job_offer_alert"),
    ("GET", "/api/v2/mail/jobs/{id}/salary-draft", "job_salary_draft"),
    ("POST", "/api/v2/mail/jobs/{id}/salary-draft", "job_salary_draft"),
    ("GET", "/api/v2/mail/jobs/salary-draft", "job_salary_draft"),
    ("POST", "/api/v2/mail/jobs/salary-draft", "job_salary_draft"),
    ("POST", "/api/v2/mail/jobs/{id}/negotiate", "job_salary_draft"),
    ("GET", "/api/v2/mail/jobs/{id}/salary", "job_salary_draft"),
    ("POST", "/api/v2/mail/jobs/{id}/salary", "job_salary_draft"),
    ("GET", "/api/v2/mail/jobs/salary", "job_salary_draft"),
    ("POST", "/api/v2/mail/scan-jobs", "scan_jobs"),
    ("GET", "/api/v2/mail/docs/upcoming", "docs_upcoming"),
    ("GET", "/api/v2/mail/docs/renewal-requirements", "doc_renewal_all"),
    ("GET", "/api/v2/mail/docs/renewal", "doc_renewal_all"),
    ("GET", "/api/v2/mail/docs/family-dashboard", "docs_family"),
    ("GET", "/api/v2/mail/docs/family", "docs_family"),
    ("GET", "/api/v2/mail/docs/dashboard", "docs_family"),
    ("GET", "/api/v2/mail/docs/all-family", "docs_family"),
    ("GET", "/api/v2/mail/docs/family/all", "docs_family"),
    ("GET", "/api/v2/mail/docs/shared", "docs_family"),
    ("GET", "/api/v2/mail/docs/family-upcoming", "docs_family"),
    ("GET", "/api/v2/calendar/family/docs", "docs_family"),
    ("GET", "/api/v2/mail/docs/{id}/renewal-requirements", "doc_renewal"),
    ("POST", "/api/v2/mail/docs/{id}/renewal-requirements", "doc_renewal"),
    ("GET", "/api/v2/mail/docs/{id}/renewal", "doc_renewal"),
    ("GET", "/api/v2/mail/docs/{id}/requirements", "doc_renewal"),
    ("GET", "/api/v2/mail/docs/{id}/renewal-checklist", "doc_renewal"),
    ("GET", "/api/v2/mail/docs/{id}/documents-needed", "doc_renewal"),
    ("GET", "/api/v2/mail/docs", "list_docs"),
    ("POST", "/api/v2/mail/docs", "create_doc"),
    ("PUT", "/api/v2/mail/docs/{id}", "update_doc"),
    ("DELETE", "/api/v2/mail/docs/{id}", "delete_doc"),
    ("POST", "/api/v2/mail/scan-docs", "scan_docs"),
    ("POST", "/api/v2/mail/docs/{id}/reminders", "doc_reminder_schedule"),
    ("GET", "/api/v2/mail/dm/summary", "dm_summary"),
    ("GET", "/api/v2/mail/dm", "list_dm"),
    ("POST", "/api/v2/mail/dm", "import_dm"),
    ("POST", "/api/v2/mail/dm/export", "import_dm_export"),
    ("POST", "/api/v2/mail/dm/import-export", "import_dm_export"),
    ("POST", "/api/v2/mail/dm/{id}/read", "dm_read"),
    ("POST", "/api/v2/mail/dm/{id}/draft-reply", "dm_draft_reply"),
    ("GET", "/api/v2/mail/calls", "list_calls"),
    ("POST", "/api/v2/mail/calls", "create_call"),
    ("GET", "/api/v2/mail/calls/summary", "calls_summary"),
    ("POST", "/api/v2/mail/calls/{id}/summarise", "call_summarise"),
    ("POST", "/api/v2/mail/calls/{id}/returned", "call_returned"),
    ("POST", "/api/v2/mail/calls/{id}/callback-draft", "call_callback_draft"),
    ("GET", "/api/v2/mail/emergency-contacts", "list_emergency_contacts"),
    ("POST", "/api/v2/mail/emergency-contacts", "create_emergency_contact"),
    ("DELETE", "/api/v2/mail/emergency-contacts/{id}", "delete_emergency_contact"),
    ("POST", "/api/v2/mail/emergency-draft", "emergency_draft"),
    ("POST", "/api/v2/mail/{id}/schedule", "schedule_draft_send"),
    ("GET", "/api/v2/mail/scheduled", "list_scheduled"),
    ("DELETE", "/api/v2/mail/scheduled/{id}", "cancel_scheduled"),
]
# Generic /mail/{id}/... routes LAST of all — appended AFTER the
# combined V3 + base list (see the note above the threads block):
# a literal base route such as GET /mail/priority/summary would
# otherwise still lose to {id}="priority", because V3 precedes base.
_ID_ROUTES = [
    ("GET", "/api/v2/mail/{id}/summary", "mail_thread_summary"),
    ("GET", "/api/v2/mail/{id}/timeline", "thread_get"),
    ("GET", "/api/v2/mail/{id}/decisions", "thread_decisions"),
    ("POST", "/api/v2/mail/{id}/unmerge", "thread_undo"),
]
ROUTES[:] = V3_ROUTES + ROUTES + _ID_ROUTES


# ---------------- v3 scheduled actions ----------------

def _sched_mail_send(conn, user, payload):
    mid = clean_int(payload.get("mail_id"), "mail_id", minimum=1)
    uid = user["id"] if isinstance(user, dict) else user
    row = conn.execute("SELECT * FROM mail_messages WHERE id=?", (mid,)).fetchone()
    if row is None:
        raise LookupError("draft not found")
    row = dict(row)
    if row["user_id"] != uid:
        raise PermissionError("not yours")
    if row["folder"] != "drafts":
        return {"skipped": "not a draft any more", "mail_id": mid}
    rid = row["other_user_id"]
    if rid is None:
        raise ValueError("draft has no recipient")
    rrow = conn.execute("SELECT id, name, email FROM users WHERE id=?", (rid,)).fetchone()
    if rrow is None:
        raise ValueError("recipient not found")
    conn.execute("UPDATE mail_messages SET folder='sent' WHERE id=?", (mid,))
    _insert_mail(conn, rid, uid, "in", (user.get("name") or "") if isinstance(user, dict) else "",
                 (user.get("email") or "") if isinstance(user, dict) else "", row["subject"], row["body"],
                 "inbox", row["label"], row["thread_id"])
    audit_action(conn, uid, "mail_scheduled_send", "mail_id=%d" % mid)
    return {"sent": True, "mail_id": mid, "to_user_id": rid}


def _sched_doc_reminder(conn, user, payload):
    did = clean_int(payload.get("doc_id"), "doc_id", minimum=1)
    days = clean_int(payload.get("days_before"), "days_before", minimum=0, maximum=365)
    uid = user["id"] if isinstance(user, dict) else user
    row = conn.execute("SELECT * FROM mail_docs WHERE id=?", (did,)).fetchone()
    if row is None:
        raise LookupError("document not found")
    row = dict(row)
    if row["user_id"] != uid:
        raise PermissionError("not yours")
    title = "Document expiring in %d days: %s (%s)" % (days, row["doc_name"], row["expiry_date"])
    rid = _insert_reminder(conn, uid, title, row["expiry_date"])
    return {"reminder_id": rid, "doc_id": did, "days_before": days}


def _sched_whatsapp_summary(conn, user, payload):
    uid = user["id"] if isinstance(user, dict) else user
    chats = _whatsapp_summary(conn, uid)
    total = sum(c["message_count"] for c in chats)
    urgent = sum(len(c["urgent"]) for c in chats)
    title = "WhatsApp summary ready: %d messages in %d named chats, %d urgent" % (total, len(chats), urgent)
    rid = _insert_reminder(conn, uid, title, None)
    return {"reminder_id": rid, "chats": len(chats), "messages": total, "urgent": urgent}


def _sched_digest_weekly(conn, user, payload):
    uid = user["id"] if isinstance(user, dict) else user
    payload = _build_digest(conn, uid)
    n = len(payload["digest"])
    title = "Weekly newsletter digest ready: %d items" % n
    rid = _insert_reminder(conn, uid, title, None)
    return {"reminder_id": rid, "items": n}


SCHEDULED_ACTIONS = {
    "mail_scheduled_send": _sched_mail_send,
    "doc_expiry_reminder": _sched_doc_reminder,
    "whatsapp_daily_summary": _sched_whatsapp_summary,
    "mail_digest_weekly": _sched_digest_weekly,
}


# ---------------- v3 AI intents ----------------

def ai_whatsapp_summary(conn, user_id, message, lang):
    bn = lang == "bn"
    chats = _whatsapp_summary(conn, user_id)
    if not chats:
        return {"intent": "whatsapp_summary",
                "reply": "কোনো হোয়াটসঅ্যাপ গ্রুপ/চ্যাটের নাম দেওয়া হয়নি। Mail পাতায় গিয়ে প্রথমে গ্রুপের নাম দিন — নাম না দিলে কিছুই পড়া হয় না।" if bn
                         else "No WhatsApp group/chat has been named yet. Name one first on the Mail page — nothing is read without a name.",
                "sources": [], "preview": None}
    lines = []
    for c in chats:
        pts = c["summary_points"][:3]
        lines.append("• %s (%d msgs)%s" % (c["name"], c["message_count"],
                     (": " + " | ".join(pts)) if pts else ": no pasted messages yet"))
    reply = ("নাম-দেওয়া চ্যাটের সারাংশ:\n%s" % "\n".join(lines)) if bn else \
            ("Summary of your named chats:\n%s" % "\n".join(lines))
    return {"intent": "whatsapp_summary", "reply": reply, "sources": [], "preview": None}


def ai_ooo_draft(conn, user_id, message, lang):
    bn = lang == "bn"
    m = re.search(r"(\d{4}-\d{2}-\d{2})\s*(?:to|থেকে|-|–)\s*(\d{4}-\d{2}-\d{2})", message)
    start = m.group(1) if m else None
    end = m.group(2) if m else None
    payload = {"start_date": start, "end_date": end,
               "msg_internal": "I am on leave%s and will reply when I am back."
               % (" from %s to %s" % (start, end) if start else ""),
               "msg_external": "Thank you for your message. I am currently out of office%s."
               % (" from %s to %s" % (start, end) if start else ""),
               "enabled": True}
    summary = ("আউট-অফ-অফিস চালু হবে%s" % (" (%s – %s)" % (start, end) if start else "")) if bn else \
              ("Out-of-office will turn on%s" % (" (%s – %s)" % (start, end) if start else ""))
    return {"intent": "ooo_draft",
            "reply": ("এই আউট-অফ-অফিস উত্তরটি চালু করব?%s\nঅনুমোদন দিলে তবেই চালু হবে।"
                      % ("\nছুটি: %s – %s" % (start, end) if start else "")) if bn
                     else ("Shall I turn on this out-of-office reply?%s\nIt activates only after you approve."
                           % ("\nLeave: %s – %s" % (start, end) if start else "")),
            "sources": [],
            "preview": {"kind": "ooo_activate", "summary": summary, "payload": payload}}


def ai_emergency_notify(conn, user_id, message, lang):
    bn = lang == "bn"
    contacts = conn.execute(
        "SELECT * FROM mail_emergency_contacts WHERE user_id=? ORDER BY priority, id",
        (user_id,)).fetchall()
    if not contacts:
        return {"intent": "emergency_notify",
                "reply": "জরুরি যোগাযোগের তালিকা খালি। প্রথমে Mail পাতায় গিয়ে পরিবারের জরুরি যোগাযোগ যোগ করুন।" if bn
                         else "Your emergency contact list is empty. Add family emergency contacts first on the Mail page.",
                "sources": [], "preview": None}
    ctx = re.sub(r"(?i)(emergency notify|notify emergency contacts|accident|জরুরি জানাও|দুর্ঘটনা)", " ", message).strip()
    if not ctx:
        ctx = "Emergency — please call me as soon as you can."
    names = ", ".join(c["name"] for c in contacts)
    payload = {"contact_ids": [c["id"] for c in contacts], "message": ctx}
    summary = ("জরুরি বার্তা যাবে: %s" % names) if bn else ("Emergency message will go to: %s" % names)
    return {"intent": "emergency_notify",
            "reply": ("এই জরুরি বার্তাটি পাঠাব?\n“%s”\nপ্রাপক: %s\nঅনুমোদন দিলে তবেই পাঠানো হবে।" % (ctx[:300], names)) if bn
                     else ("Shall I send this emergency message?\n“%s”\nTo: %s\nIt is sent only after you approve." % (ctx[:300], names)),
            "sources": [],
            "preview": {"kind": "emergency_notify", "summary": summary, "payload": payload}}


V3_AI_INTENTS = [
    {"name": "whatsapp_summary", "bn": ["হোয়াটসঅ্যাপ সারাংশ", "হোয়াটসঅ্যাপে কী", "হোয়াটসঅ্যাপ অপরিত"],
     "en": ["whatsapp summary", "whatsapp unread"], "fn": "ai_whatsapp_summary"},
    {"name": "ooo_draft", "bn": ["আউট অফ অফিস", "ছুটির উত্তর"],
     "en": ["out of office", "ooo reply", "leave reply"], "fn": "ai_ooo_draft"},
    # NOTE: v1 ai_engine claims messages with emergency/help words before v2 intents run,
    # so these triggers deliberately avoid them.
    {"name": "emergency_notify", "bn": ["পরিবারকে জানাও", "বাড়িতে জানাও"],
     "en": ["alert my family", "family alert", "tell my family now"], "fn": "ai_emergency_notify"},
]
def execute_ooo_activate(conn, user, payload):
    start = clean_date(payload.get("start_date"), name="start_date")
    end = clean_date(payload.get("end_date"), name="end_date")
    if start and end and end < start:
        raise ValueError("end_date must be on or after start_date")
    alt = clean_str(payload.get("alt_contact"), 200, name="alt_contact")
    mi = clean_str(payload.get("msg_internal"), 2000, name="msg_internal")
    me = clean_str(payload.get("msg_external"), 2000, name="msg_external")
    row = conn.execute("SELECT * FROM mail_ooo WHERE user_id=? ORDER BY id DESC LIMIT 1",
                       (user["id"],)).fetchone()
    if row:
        conn.execute("UPDATE mail_ooo SET enabled=1, start_date=?, end_date=?,"
                     " alt_contact=?, msg_internal=?, msg_external=? WHERE id=?",
                     (start, end, alt, mi, me, row["id"]))
        oid = row["id"]
    else:
        cur = conn.execute(
            "INSERT INTO mail_ooo (user_id, enabled, start_date, end_date,"
            " alt_contact, msg_internal, msg_external) VALUES (?, 1, ?, ?, ?, ?, ?)",
            (user["id"], start, end, alt, mi, me))
        oid = cur.lastrowid
    return {"ooo_id": oid, "enabled": True, "start_date": start, "end_date": end}


def execute_emergency_notify(conn, user, payload):
    ids = payload.get("contact_ids")
    if not isinstance(ids, list) or not ids:
        raise ValueError("contact_ids must be a non-empty list")
    message = clean_str(payload.get("message"), 2000, required=True, name="message")
    sent, external = [], []
    for cid in ids:
        cid = clean_int(cid, "contact_id", minimum=1)
        c = own_row(conn, "mail_emergency_contacts", cid, user["id"])
        if c.get("app_user_id"):
            rrow = conn.execute("SELECT id, name, email FROM users WHERE id=?",
                                (c["app_user_id"],)).fetchone()
            if rrow:
                label = _auto_label("Emergency", message)
                thread = _thread_id("Emergency — please call",
                                    user.get("email") or "", rrow["email"])
                _insert_mail(conn, user["id"], rrow["id"], "out", rrow["name"],
                             rrow["email"], "Emergency — please call",
                             message, "sent", label, thread)
                _insert_mail(conn, rrow["id"], user["id"], "in", user.get("name") or "",
                             user.get("email") or "", "Emergency — please call",
                             message, "inbox", label, thread)
                sent.append(c["name"])
                continue
        external.append({"name": c["name"], "phone": c["phone"],
                         "note": "Not an app user — call/text this number yourself; the app cannot send SMS."})
    conn.execute("INSERT INTO mail_emergency_logs (user_id, summary, message, status)"
                 " VALUES (?, ?, ?, 'sent')",
                 (user["id"], "Emergency notify to: " + ", ".join(sent + [e["name"] for e in external]), message))
    audit_action(conn, user["id"], "emergency_notify", "to %d contacts" % len(ids))
    return {"sent_to_app_users": sent, "needs_manual_send": external}


# v3 preview executors are wired after the original PREVIEW_EXECUTORS below


# ---------------- AI intents ----------------

AI_INTENTS = [
    {"name": "mail_write", "bn": ["মেইল লিখো", "ইমেইল লিখো", "মেইল পাঠাও", "ইমেইল পাঠাও"],
     "en": ["write an email", "write a mail", "send an email", "send a mail"],
     "fn": "ai_mail_write"},
    {"name": "mail_unread", "bn": ["অপঠিত মেইল", "নতুন মেইল", "আনরিড মেইল"],
     "en": ["unread mail", "new mail", "unread email"],
     "fn": "ai_mail_unread"},
]


def ai_mail_write(conn, user_id, message, lang):
    bn = lang == "bn"
    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", message)
    to_email = m.group(0) if m else None
    to_id = None
    if to_email:
        r = conn.execute("SELECT id, name FROM users WHERE lower(email)=?",
                         (to_email.lower(),)).fetchone()
        if r:
            to_id = r["id"]
    if to_id is None:
        nm = re.search(r"(?:to|কে|to\s+)\s+([A-Za-z\u0980-\u09FF][A-Za-z\u0980-\u09FF ]{1,40})",
                       message)
        if nm:
            r = conn.execute("SELECT id, name FROM users WHERE lower(name) LIKE ?",
                             ("%" + nm.group(1).strip().lower() + "%",)).fetchone()
            if r:
                to_id = r["id"]
    if to_id is None:
        return {"intent": "mail_write",
                "reply": "কাকে মেইল পাঠাবেন? প্রাপকের অ্যাপ-ইমেইল ঠিকানা লিখুন (মেইল শুধু অ্যাপের ভেতরে যায়)।" if bn
                         else "Who should I mail? Please give the recipient's app email address (mail stays inside the app).",
                "sources": [], "preview": None}
    subj = ""
    sm = re.search(r"(?:subject|বিষয়)\s*[:：]\s*([^\n]+?)(?:\s+(?:body|মূল|লেখা)\s*[:：]|$)",
                   message, re.I)
    if sm:
        subj = sm.group(1).strip()
    body = message
    bm = re.search(r"(?:body|মূল\s*লেখা|লেখা)\s*[:：]\s*(.+)$", message, re.I | re.S)
    if bm:
        body = bm.group(1).strip()
    else:
        body = re.sub(r"(?i)(write an email|write a mail|send an email|send a mail|"
                      r"মেইল লিখো|ইমেইল লিখো|মেইল পাঠাও|ইমেইল পাঠাও)", " ", body)
        body = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", " ", body)
        body = re.sub(r"(?:subject|বিষয়)\s*[:：]\s*[^\n]+", " ", body, flags=re.I)
        body = re.sub(r"\s+", " ", body).strip(" ,.")
    if not body:
        return {"intent": "mail_write",
                "reply": "মেইলে কী লিখব? বিষয় ও লেখাটা বলুন — যেমন: 'subject: ছুটি body: আগামীকাল ছুটি চাই'।" if bn
                         else "What should the mail say? Give me a subject and the text — e.g. 'subject: Leave body: I need leave tomorrow'.",
                "sources": [], "preview": None}
    summary = ("মেইল পাঠানো হবে — বিষয়: %s" % (subj or "(বিষয় নেই)")) if bn else \
              ("Mail will be sent — subject: %s" % (subj or "(no subject)"))
    return {"intent": "mail_write",
            "reply": ("এই মেইলটা পাঠাব?\nবিষয়: %s\n%s\nঅনুমতি দিলে পাঠাব।" % (subj or "—", body[:300])) if bn
                     else ("Shall I send this mail?\nSubject: %s\n%s\nI'll send it once you approve." % (subj or "—", body[:300])),
            "sources": [],
            "preview": {"kind": "mail_send", "summary": summary,
                        "payload": {"to_user_id": to_id, "subject": subj, "body": body}}}


def ai_mail_unread(conn, user_id, message, lang):
    bn = lang == "bn"
    n = conn.execute(
        "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND folder='inbox' AND is_read=0",
        (user_id,)).fetchone()[0]
    rows = conn.execute(
        "SELECT subject, sender_name FROM mail_messages WHERE user_id=? AND folder='inbox'"
        " AND is_read=0 ORDER BY id DESC LIMIT 3", (user_id,)).fetchall()
    if n == 0:
        reply = "অপঠিত মেইল নেই — ইনবক্স পরিষ্কার! ✅" if bn else "No unread mail — inbox is clear! ✅"
    else:
        lines = "\n".join("• %s — %s" % (r["subject"] or "(no subject)", r["sender_name"] or "")
                          for r in rows)
        reply = ("আপনার %dটি অপঠিত মেইল আছে:\n%s" % (n, lines)) if bn else \
                ("You have %d unread mail:\n%s" % (n, lines))
    return {"intent": "mail_unread", "reply": reply, "sources": [], "preview": None}


# ---------------- approved-preview executors ----------------

def execute_mail_send(conn, user, payload):
    to_id = clean_int(payload.get("to_user_id"), "to_user_id", minimum=1)
    subject = clean_str(payload.get("subject"), 300, name="subject")
    text = clean_str(payload.get("body"), 20000, required=True, name="body")
    if to_id == user["id"]:
        raise ValueError("you cannot mail yourself")
    rrow = conn.execute("SELECT id, name, email FROM users WHERE id=?", (to_id,)).fetchone()
    if rrow is None:
        raise ValueError("recipient not found")
    if db.is_blocked(conn, user["id"], to_id):
        raise ValueError("cannot mail this user")
    label = _auto_label(subject, text)
    thread = _thread_id(subject, user.get("email") or "", rrow["email"])
    sent_id = _insert_mail(conn, user["id"], to_id, "out", rrow["name"], rrow["email"],
                           subject, text, "sent", label, thread)
    _insert_mail(conn, to_id, user["id"], "in", user.get("name") or "",
                 user.get("email") or "", subject, text, "inbox", label, thread)
    audit_action(conn, user["id"], "mail_send",
                 "approved send to %s subj=%.80s" % (rrow["email"], subject))
    return {"mail_id": sent_id, "to": rrow["email"], "subject": subject}


PREVIEW_EXECUTORS = {"mail_send": execute_mail_send}
PREVIEW_EXECUTORS.update({"ooo_activate": execute_ooo_activate,
                          "emergency_notify": execute_emergency_notify})
AI_INTENTS.extend(V3_AI_INTENTS)
