"""Zero-touch Mail — FEATURE 4: bill tracker (ENGINE ONLY).

Reads the user's mail (plain SQL on ``email_messages`` — ``email_connect``
is never imported), triages with the same ``classify_mail`` as Feature 1,
extracts utility bills (electricity / gas / internet, Bengali + English)
and stores one row per mail in ``zt_bills``. Bills due in exactly 3 days
or exactly 1 day fire once per window through the shared due-checker
mechanism (POST /api/bills/check-due + the frontend 30s poll — NOT a
scheduled kind), writing kind ``bill_due`` rows via the server's
_create_notification (injected as a callable — the module never imports
server.py) and recording the warning in ``zt_bill_notices`` so it NEVER
fires twice, even after the notification is read or deleted.

Stdlib only, zero cost. Real sources only — bills, amounts, providers
and due dates come only from the mail's own words, never invented:
- A mail with no amount AND no due date is not a bill.
- A bill with no parseable due date is still stored (due_date NULL,
  shown as "no due date", never reminded) — a date is never guessed.
- Unknown sender + no bill keywords = not a bill.
- One bill per mail (v1): a mail listing two different utilities is
  out of scope — the first detected utility wins; document, don't split.
The app NEVER pays anything: marking a bill "paid" is record-keeping
only (the user pays the provider themselves).

Routes (the UI worker codes against these):
- GET  /api/v2/zerotouch-mail/bills
- POST /api/v2/zerotouch-mail/bills/scan
- POST /api/v2/zerotouch-mail/bills/{id}/paid
- GET  /api/v2/zerotouch-mail/expenses[?month=YYYY-MM] (FEATURE 5)
- GET  /api/v2/zerotouch-mail/expenses/summary[?months=N] (FEATURE 5)
- GET  /api/v2/zerotouch-mail/organize[?category=...&limit=N&offset=M] (FEATURE 6)
- POST /api/v2/zerotouch-mail/organize/scan (FEATURE 6)
- GET  /api/v2/zerotouch-mail/opportunities[?type=...&limit=N&offset=M] (FEATURE 7)
- POST /api/v2/zerotouch-mail/opportunities/scan (FEATURE 7)
Scheduled action: ``zt_mail_scan`` (daily 07:15 Dhaka = 01:15 UTC).
Bill reminders go through POST /api/bills/check-due, NOT a scheduled
kind — same as Feature 2 (deadline watcher).

FEATURE 5 (auto expense log, 2026-12-06): monthly_expenses() aggregates
one YYYY-MM month from three read-only sources — zt_bills due that
month, the v1 expenses table, and paid-receipt mails — recording each
counted receipt once (INSERT OR IGNORE) in zt_expense_records. Lazy:
recording happens in the read path, no new scheduled kind, no scan
change. Totals reconcile exactly; anything undated or unpriced is
excluded from the totals and counted, never guessed.

FEATURE 6 (inbox auto-organize, 2026-12-06): every mail gets exactly
one label (assignment / bill / interview / offer / general) in
zt_mail_labels, written by the deterministic local classifier
classify_organize (BN+EN keywords, no remote call) and read back by
GET /api/v2/zerotouch-mail/organize. Labels are written on demand
(POST .../organize/scan) and piggyback on the existing zt_mail_scan
job (run_mail_scan labels unlabelled mail too — same kind, same
schedule, same return shape). No new scheduled kind. Read/organize
only: never sends, never deletes. Precedence: assignment > bill >
interview > offer > general (see classify_organize); the
named-provider bill gate is weaker than any keyword. Offer means
offer LETTERS only — promos and plain scholarship info are general.

FEATURE 7 (opportunity watcher, 2026-12-06): interview calls,
job offers/appointments and scholarship offers/invitations in one
list (zt_opportunities), notified once each when first found
(kind "zt_opportunity"). One type per mail, precedence interview >
job > scholarship; the exact definition, the job-circular line and
the scholarship-news line are documented in the FEATURE 7 section
below and tested in test_opportunities.py. Scan-time notification
uses zt_common.notify_user (the scan_bills precedent — no new
server.py route: this feature has no due window, so there is no
check-due half). The daily zt_mail_scan job piggybacks the scan,
best-effort, same as Feature 6.
"""
import re
from datetime import date as _date, datetime, timedelta, timezone

import db
from modules._common import (clean_date, clean_int, err, ok, schedule_job,
                             SCHEDULER_JOBS_DDL, extract_due_date)
from modules import zt_common
from modules.mod_zerotouch_daily import classify_mail

META = {
    "slug": "zerotouch-mail",
    "title_bn": "স্বয়ংক্রিয় মেইল",
    "title_en": "Zero-touch Mail",
    "group_bn": "অটোমেশন",
    "group_en": "Automation",
    "icon": "✉",
    "features": [],
}

TABLES = [
    # FEATURE 4: one bill per mail. UNIQUE(user, source_message_id)
    # makes rescans idempotent; status is 'unpaid' / 'paid'.
    """CREATE TABLE IF NOT EXISTS zt_bills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        provider TEXT NOT NULL,
        category TEXT NOT NULL,
        amount REAL,
        due_date TEXT,
        source_message_id INTEGER,
        status TEXT NOT NULL DEFAULT 'unpaid',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, source_message_id)
    )""",
    # FEATURE 4: one row per bill per warning window. The UNIQUE key
    # is the permanent dedup: a warning never fires twice for the same
    # (bill, window), even after the notification is read or deleted.
    """CREATE TABLE IF NOT EXISTS zt_bill_notices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        bill_id INTEGER NOT NULL,
        window TEXT NOT NULL,
        notified_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, bill_id, window)
    )""",
    # FEATURE 5: one row per counted payment-receipt mail (money that
    # actually went out). UNIQUE(user, source_message_id) + INSERT OR
    # IGNORE make the lazy recording in monthly_expenses idempotent.
    # month is the YYYY-MM the receipt was counted in (from the mail's
    # received_at); description is the mail's own subject, never
    # invented. category comes from _detect_provider, "payment" when
    # no utility is named.
    """CREATE TABLE IF NOT EXISTS zt_expense_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        source_message_id INTEGER,
        amount REAL NOT NULL,
        category TEXT NOT NULL,
        month TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, source_message_id)
    )""",
    # FEATURE 6: one label per mail. UNIQUE(user, source_message_id)
    # makes rescans idempotent; a label is written once and never
    # re-classified (scan_organize reports updated=0 always).
    # category is one of assignment / bill / interview / offer /
    # general — enforced by classify_organize, not by a CHECK.
    """CREATE TABLE IF NOT EXISTS zt_mail_labels (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        source_message_id INTEGER NOT NULL,
        category TEXT NOT NULL,
        classified_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, source_message_id)
    )""",
    # FEATURE 7: one opportunity per mail. UNIQUE(user,
    # source_message_id) makes rescans idempotent; opp_type is set
    # once, at first detection, and never re-derived — a mail already
    # recorded keeps its first type even if its text later changes.
    # opp_type is one of interview / job / scholarship (see the
    # FEATURE 7 header). notified_at is set ONLY when the
    # zt_opportunity notification row is actually written, so a
    # failed notification write retries on the next scan instead of
    # being silently lost.
    """CREATE TABLE IF NOT EXISTS zt_opportunities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        source_message_id INTEGER NOT NULL,
        opp_type TEXT NOT NULL,
        title TEXT NOT NULL,
        notified_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, source_message_id)
    )""",
]

ROUTES = [
    ("GET", "/api/v2/zerotouch-mail/bills", "get_bills"),
    ("POST", "/api/v2/zerotouch-mail/bills/scan", "scan_bills_route"),
    ("POST", "/api/v2/zerotouch-mail/bills/{id}/paid", "mark_bill_paid"),
    ("GET", "/api/v2/zerotouch-mail/expenses", "get_expenses"),
    ("GET", "/api/v2/zerotouch-mail/expenses/summary", "get_expenses_summary"),
    ("GET", "/api/v2/zerotouch-mail/organize", "get_organize"),
    ("POST", "/api/v2/zerotouch-mail/organize/scan", "scan_organize_route"),
    ("GET", "/api/v2/zerotouch-mail/opportunities", "get_opportunities"),
    ("POST", "/api/v2/zerotouch-mail/opportunities/scan",
     "scan_opportunities_route"),
]

SCHEDULED_ACTIONS = {"zt_mail_scan": None}  # filled below, after run_mail_scan

__all__ = ["get_bills", "scan_bills_route", "mark_bill_paid",
           "scan_bills", "_extract_bill", "check_bills_due",
           "run_mail_scan", "ensure_zt_mail_jobs",
           "monthly_expenses", "get_expenses", "get_expenses_summary",
           "classify_organize", "scan_organize", "get_organize",
           "scan_organize_route", "_classify_opportunity",
           "scan_opportunities", "get_opportunities",
           "scan_opportunities_route"]

# ---------------------------------------------------------------- small utils

DHAKA_TZ = timezone(timedelta(hours=6))

_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _lang(user):
    try:
        lang = user["lang"]
    except Exception:
        lang = None
    return "bn" if lang == "bn" else "en"


def _user_id(user):
    return user["id"]


def _table_exists(conn, name):
    try:
        row = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (name,)).fetchone()
    except Exception:
        return False
    return row is not None


def _ensure_tables(conn):
    """CREATE IF NOT EXISTS for the Feature 4 + 5 + 6 + 7 tables."""
    try:
        for stmt in TABLES:
            conn.execute(stmt)
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass


def _resolve_ref_date(ref_date):
    """Normalise a ref date (None / 'YYYY-MM-DD' / date) to a date.
    None means today in Dhaka. Raises ValueError on a bad string."""
    if ref_date is None:
        return _date.fromisoformat(zt_common.dhaka_today_str())
    if isinstance(ref_date, _date):
        return ref_date
    return _date.fromisoformat(clean_date(str(ref_date), required=True))


_EN_MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_BN_MONTH_FULL = {1: "জানুয়ারি", 2: "ফেব্রুয়ারি", 3: "মার্চ",
                  4: "এপ্রিল", 5: "মে", 6: "জুন", 7: "জুলাই",
                  8: "আগস্ট", 9: "সেপ্টেম্বর", 10: "অক্টোবর",
                  11: "নভেম্বর", 12: "ডিসেম্বর"}


def _format_due_date(iso_date, lang):
    """'2026-12-09' -> '9 Dec 2026' (EN) / '৯ ডিসেম্বর ২০২৬' (BN)."""
    d = _date.fromisoformat(iso_date)
    if lang == "bn":
        return "%s %s %s" % (str(d.day).translate(_BN_DIGITS),
                             _BN_MONTH_FULL[d.month],
                             str(d.year).translate(_BN_DIGITS))
    return "%d %s %d" % (d.day, _EN_MONTH_ABBR[d.month - 1], d.year)


def _format_amount(amount, lang):
    """1250.0 -> 'Tk 1,250' (EN) / '১,২৫০ টাকা' (BN). None -> ''."""
    if amount is None:
        return ""
    try:
        val = float(amount)
    except (TypeError, ValueError):
        return ""
    if val == int(val):
        num = "%s" % format(int(val), ",")
    else:
        num = "%s" % format(val, ",.2f")
    if lang == "bn":
        return "%s টাকা" % num.translate(_BN_DIGITS)
    return "Tk %s" % num


# ================================================================ FEATURE 4
# Bill tracker — provider detection / _extract_bill / scan_bills /
# check_bills_due / routes / zt_mail_scan job.
# ================================================================

# --- provider detection (BN+EN) ---
# Each entry: (display provider, category, [matchers]). A matcher is
# either a plain substring (lowercased text) or a regex (short
# acronyms use word boundaries so "REB" does not match inside "BREB"
# and "DPDC" does not match inside a longer word). Named providers are
# tried first; generic category words second (provider then falls back
# to the category label — "Electricity" / "Gas" / "Internet" — which
# is a label, never an invented provider name).
_PROVIDER_PATTERNS = [
    ("DESCO", "electricity", [re.compile(r"\bdesco\b", re.IGNORECASE),
                               "ডেসকো"]),
    ("NESCO", "electricity", [re.compile(r"\bnesco\b", re.IGNORECASE),
                              "নেসকো"]),
    ("DPDC", "electricity", [re.compile(r"\bdpdc\b", re.IGNORECASE),
                             "ডিপিডিসি"]),
    ("BREB", "electricity", [re.compile(r"\bbreb\b", re.IGNORECASE)]),
    ("REB", "electricity", [re.compile(r"\breb\b", re.IGNORECASE)]),
    ("Titas", "gas", ["titas", "তিতাস"]),
    ("Bakhrabad", "gas", ["bakhrabad", "বাখরাবাদ"]),
    ("BTCL", "internet", [re.compile(r"\bbtcl\b", re.IGNORECASE),
                          "বিটিসিএল"]),
    ("Link3", "internet", ["link3", "link 3"]),
    ("Amber IT", "internet", ["amber it", "amberit"]),
    ("Carnival", "internet", ["carnival"]),
    ("Dot Internet", "internet", ["dot internet", "dotinternet"]),
]
# Generic category words (no provider named): provider = category label.
_CATEGORY_PATTERNS = [
    ("electricity", ["বিদ্যুৎ", "electricity", "electric bill",
                     "power bill"]),
    ("gas", ["গ্যাস", "gas bill", "gas"]),
    ("internet", ["ইন্টারনেট", "broadband", "ব্রডব্যান্ড", "internet"]),
]
_CATEGORY_LABEL = {"electricity": "Electricity", "gas": "Gas",
                   "internet": "Internet", "other": "Other"}


def _detect_provider(text):
    """(provider, category) from mail text. Named provider first,
    then generic category words, else ("Other", "other"). Never
    invents a provider name: an unnamed bill gets the category label
    (or "Other") as its provider display value."""
    low = (text or "").lower()
    for provider, category, matchers in _PROVIDER_PATTERNS:
        for m in matchers:
            if hasattr(m, "search"):
                if m.search(text or ""):
                    return provider, category
            elif m in low:
                return provider, category
    for category, keywords in _CATEGORY_PATTERNS:
        if any(kw.lower() in low for kw in keywords):
            return _CATEGORY_LABEL[category], category
    return "Other", "other"


# "বিল" (bill) as its own word — NEVER a plain substring: "বিল"
# inside "তহবিল" (fund — as in "শিক্ষা তহবিল", "মেধা তহবিল",
# "প্রাক্তনী তহবিল", extremely common in Bangladeshi
# scholarship-fund names) and "বিলম্ব" (delay — as in "সাক্ষাৎকার
# বিলম্বিত হয়েছে") is not a bill. A plain substring match labelled
# those mails bill, and Feature 7's bill guard then blocked the
# interview / job / scholarship they really were (Feature 7 fix,
# 2026-12-06). The regex matches "বিল" only at a word start, with
# an optional Bengali inflection suffix (বিলের / বিলটি / বিলটা /
# বিলগুলো / ...), and never inside a longer word (তহবিল / বিলম্ব /
# বিলাস / বিলি / বিল্ডিং / অবিলম্বে). Shared by Feature 4
# (_BILL_WORDS below) and Feature 6 (the bill keywords).
_BN_BILL_RE = re.compile(
    r"(?<![A-Za-z0-9_\u0980-\u09FF])বিল"
    r"(?:ের|টি|টা|গুলো|গুলোর|টির|টার|কে|তে|ে)?"
    r"(?![A-Za-z0-9_\u0980-\u09FF])")

# Words that mark a mail as a bill (BN+EN). A mail with none of these
# AND no named provider is not a bill. "বিল" is _BN_BILL_RE (above),
# not a plain string, so "তহবিল" / "বিলম্ব" never count.
_BILL_WORDS = [
    "bill", "invoice", "amount due", "payable", "payment due",
    "pay your bill", "please pay", "payment reminder", "due date",
    "due by", "due on", "last date", "শেষ তারিখ", _BN_BILL_RE,
    "ইনভয়েস", "পরিশোধ",
]

# Words that anchor the amount: the amount is read from the text
# around these first, so a bill total wins over an account / meter /
# bill number elsewhere in the mail.
_AMOUNT_WORDS_RE = re.compile(
    r"total|amount due|payable|বিলের পরিমাণ|মোট|amount|bill amount|"
    r"due amount|\bpay\b|payment", re.IGNORECASE)

# Words that anchor the due date: the date is read from the text
# around these first, so "posted 1 Dec, due 15 Dec" yields 15 Dec.
_DUE_WORDS_RE = re.compile(
    r"due by|due date|due on|last date|pay by|payment due|\bdue\b|"
    r"শেষ তারিখ|জমা দেওয়ার|জমা দিতে", re.IGNORECASE)

_BN_MONTHS = {
    "জানুয়ারি": 1, "জানুয়ারী": 1, "ফেব্রুয়ারি": 2, "ফেব্রুয়ারী": 2,
    "মার্চ": 3, "এপ্রিল": 4, "মে": 5, "জুন": 6, "জুলাই": 7,
    "আগস্ট": 8, "সেপ্টেম্বর": 9, "অক্টোবর": 10, "নভেম্বর": 11,
    "ডিসেম্বর": 12,
}
_BN_MONTH_ALT = "|".join(sorted(_BN_MONTHS, key=len, reverse=True))

_CURRENCY_RE = re.compile(r"(tk\.?|bdt|taka|টাকা|৳)", re.IGNORECASE)
# Bare digit runs that are identifiers, not money: account / meter /
# bill / customer numbers (a run of 7+ digits with no currency marker
# next to it), "Bill No. 123456", "Account: 123456", "Meter 123456".
_LONG_RUN_RE = re.compile(r"\d{7,}")
# A bare 4-digit year (1900-2100) is never money on its own — the
# shared extractor's own rule (see parse_amount_bdt). "Total Tk 1,200
# for 2026" must read 1,200, not 2026.
_BARE_YEAR_RE = re.compile(r"\b(?:19\d{2}|20\d{2}|2100)\b")
_ID_NUMBER_RE = re.compile(
    r"(?:no\.?|number|account|a/c|meter|consumer|customer|bill\s*no)"
    r"\s*[:#]?\s*[\d,]+", re.IGNORECASE)
_DATE_STRIP_RES = [
    # ISO dates and D/M/Y dates are not amounts ("2026-12-15", "15/12/2026").
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    # "15 Dec 2026" / "Dec 15, 2026": the year is not an amount.
    re.compile(r"\b(?:\d{1,2}\s+)?(?:jan|feb|mar|apr|may|jun|jul|aug|sep|"
               r"oct|nov|dec)[a-z]*\s*,?\s*\d{4}\b", re.IGNORECASE),
    re.compile(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)"
               r"[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?\s*,?\s*\d{4}\b",
               re.IGNORECASE),
    # Bengali "৯ ডিসেম্বর ২০২৬" (normalised to "9 ডিসেম্বর 2026"):
    # the year is not an amount either.
    re.compile(r"\b\d{1,2}\s+(?:%s)\s*,?\s*\d{4}\b" % _BN_MONTH_ALT),
    re.compile(r"\b(?:%s)\s+\d{1,2}\s*,?\s*\d{4}\b" % _BN_MONTH_ALT),
    # Bengali month+year only ("ডিসেম্বর ২০২৬", normalised to
    # "ডিসেম্বর 2026") and year-before-month ("২০২৭ সালের জানুয়ারি",
    # normalised to "2027 সালের জানুয়ারি"): the year is not an amount
    # either — without these the bare year (2026/2027) beats the real
    # total, since amount parsing takes the largest number. Mirrors
    # the EN month+year strip above (EN "Dec 2026" was already
    # covered); the full day-month-year patterns above run first, so
    # a real full date is stripped whole before these run.
    re.compile(r"\b(?:%s)\s*,?\s*\d{4}\b" % _BN_MONTH_ALT),
    # NOTE: no trailing \b after the month name here — Bengali month
    # names end in a vowel sign (e.g. জানুয়ারি ends in ি, U+09BF, a
    # non-word char), so \b after the month can never match; with it
    # the pattern silently never fired and the year survived as the
    # amount. The month alternation itself (longest-first) is the
    # boundary.
    re.compile(r"\b\d{4}\s+সালের\s+(?:%s)" % _BN_MONTH_ALT),
    re.compile(r"\b\d{4}\s+(?:%s)" % _BN_MONTH_ALT),
]


def _clean_for_amount(text):
    """Strip from ``text`` everything parse_amount_bdt must not read
    as money: dates (the year in "Dec 2026" would otherwise beat a
    smaller real amount, since it returns the largest number),
    identifier numbers ("Bill No. 123456", "Account: 123456"), bare
    7+ digit runs with no currency marker next to them (account /
    meter numbers), and bare years (1900-2100 with no currency
    marker next to them — "Total Tk 1,200 for 2026" must read
    1,200, not 2026). A 7+ digit run or a year WITH a currency
    marker is kept — it may be a genuine large amount."""
    out = text or ""
    for rx in _DATE_STRIP_RES:
        out = rx.sub(" ", out)
    out = _ID_NUMBER_RE.sub(" ", out)
    # Bare long runs: keep only runs with a currency marker within 4
    # chars on either side.
    def _keep_long(m):
        start, end = m.start(), m.end()
        around = out[max(0, start - 4): end + 4]
        return m.group(0) if _CURRENCY_RE.search(around) else " "
    out = _LONG_RUN_RE.sub(_keep_long, out)
    # Bare years: keep only years with a currency marker within 4
    # chars on either side ("Tk 2026" may be a genuine ৳2,026
    # amount); a year with no marker is never money. Runs after the
    # date strips above, so "Dec 2026" / "15 Dec 2026" are already
    # gone whole and only a truly bare year is left here.
    def _keep_year(m):
        start, end = m.start(), m.end()
        around = out[max(0, start - 4): start] + out[end: end + 4]
        return m.group(0) if _CURRENCY_RE.search(around) else " "
    return _BARE_YEAR_RE.sub(_keep_year, out)


def _extract_amount(text):
    """BDT amount from the mail's own words. Prefers numbers near
    bill words ("total", "amount due", "payable", "বিলের পরিমাণ",
    "মোট") via zt_common.parse_amount_bdt on the surrounding text
    (60 chars before + 100 after each anchor); falls back to a
    currency-marked number anywhere in the text. Returns a float or
    None. Years and account/meter numbers are never amounts (see
    _clean_for_amount)."""
    if not text or not isinstance(text, str):
        return None
    norm = zt_common.bn_to_latin(text)
    for m in _AMOUNT_WORDS_RE.finditer(norm):
        window = norm[max(0, m.start() - 60): m.start() + 100]
        got = zt_common.parse_amount_bdt(_clean_for_amount(window))
        if got is not None:
            return got
    if _CURRENCY_RE.search(norm):
        return zt_common.parse_amount_bdt(_clean_for_amount(norm))
    return None


# Paid anchors for receipt amounts (Feature 5 fix, 2026-12-06). The
# number nearest one of these is the amount PAID — "Paid Tk 1,200
# out of Tk 5,000 due" logs 1,200, not the 5,000 still due.
# "receipt no/number" is deliberately NOT an anchor: it marks an
# identifier, not a payment, so a "Receipt number 88 / Total Tk 450"
# mail falls through to _extract_amount below.
_PAID_AMOUNT_ANCHORS_RE = re.compile(
    r"payment of|has been received|received your payment|"
    r"payment received|\bpaid\b|is paid|have been paid|has been paid",
    re.IGNORECASE)
# A number with an optional currency marker on either side (digits
# already Latin-normalised by the caller).
_RECEIPT_NUMBER_RE = re.compile(
    r"(?:tk\.?|bdt|taka|টাকা|৳)?\s*([0-9][0-9,]*\.?[0-9]*)\s*"
    r"(?:tk\.?|bdt|taka|টাকা|৳)?", re.IGNORECASE)


def _extract_receipt_amount(text):
    """BDT amount actually PAID in a paid-receipt mail. Unlike
    _extract_amount (which returns the LARGEST number — right for an
    unpaid bill, wrong for a partial-payment receipt), this returns
    the number NEAREST a paid anchor ("paid", "payment of", "has
    been received", ...), so "Paid Tk 1,200 out of Tk 5,000 due"
    logs 1,200 and "Your payment of Tk 1,200 has been received.
    Balance due Tk 5,000" logs 1,200. The text is cleaned first
    (_clean_for_amount), so bare years, dates and identifier
    numbers are never candidates; a number followed by "%" is a
    promo percentage, never money. When no number sits near any
    paid anchor (e.g. the receipt is recognised only by "Receipt
    number 88"), falls back to _extract_amount. Returns a float
    or None. Receipt path only — bills keep _extract_amount."""
    if not text or not isinstance(text, str):
        return None
    cleaned = _clean_for_amount(zt_common.bn_to_latin(text))
    anchors = list(_PAID_AMOUNT_ANCHORS_RE.finditer(cleaned))
    if anchors:
        best = None  # ((gap, position), value)
        for m in _RECEIPT_NUMBER_RE.finditer(cleaned):
            raw = m.group(1).replace(",", "")
            try:
                val = float(raw)
            except ValueError:
                continue
            if val <= 0 or val > 10000000:
                continue
            # A digit glued to a letter is part of a name ("Link3"),
            # not money: "Your Link3 payment of Tk 200 ..." must log
            # 200, never the 3 in Link3. (The match may start/end
            # with the \s* of the number pattern, so both checks
            # step over surrounding whitespace first — "received
            # 1,200" must not be rejected for the "d" of "received",
            # and "Tk 1,200 out" must not be rejected for the "o"
            # of "out".)
            start = m.start()
            while start < m.end() and cleaned[start].isspace():
                start += 1
            if start > 0 and cleaned[start - 1].isalnum():
                continue
            end = m.end()
            while end > m.start() and cleaned[end - 1].isspace():
                end -= 1
            if end < len(cleaned) and cleaned[end].isalnum():
                continue
            if cleaned[m.end(): m.end() + 3].lstrip().startswith("%"):
                continue
            gap = min(
                0 if (a.start() <= m.start() < a.end()
                      or m.start() <= a.start() < m.end())
                else (a.start() - m.end() if m.end() <= a.start()
                      else m.start() - a.end())
                for a in anchors)
            if gap > 200:
                continue
            key = (gap, m.start())
            if best is None or key < best[0]:
                best = (key, val)
        if best is not None:
            return best[1]
    return _extract_amount(text)


def _bn_date_from_match(day, mon, year, ref):
    """Build a date from a Bengali day/month/(optional year) match.
    A month-day without a year is the next occurrence of that date
    (rolls to next year if it already passed) — same rule as
    _common.extract_due_date. Returns an ISO date or None."""
    try:
        d = _date(int(year) if year else ref.year, mon, int(day))
    except (ValueError, TypeError):
        return None
    if not year and d < ref:
        try:
            d = _date(ref.year + 1, mon, int(day))
        except ValueError:
            return None
    return d.isoformat()


def _extract_bn_date(text, ref):
    """Find a Bengali date in ``text``. Understands '১৫ ডিসেম্বর',
    '১৫ ডিসেম্বর ২০২৬', 'ডিসেম্বর ১৫', 'আগামীকাল', 'পরশু', 'আজ'.
    Bengali digits are normalised first. Returns an ISO date or
    None — a missing/unparseable date is reported as missing, never
    guessed."""
    if not text or not isinstance(text, str):
        return None
    norm = zt_common.bn_to_latin(text)
    if "আগামীকাল" in norm:
        return (ref + timedelta(days=1)).isoformat()
    if "পরশু" in norm:
        return (ref + timedelta(days=2)).isoformat()
    if re.search(r"আজ", norm):
        return ref.isoformat()
    m = re.search(r"(\d{1,2})(?!\d)\s*(%s)(?:\s*,?\s*(\d{4}))?" % _BN_MONTH_ALT, norm)
    if m:
        got = _bn_date_from_match(m.group(1), _BN_MONTHS[m.group(2)],
                                  m.group(3), ref)
        if got:
            return got
    m = re.search(r"(%s)\s*(\d{1,2})(?!\d)(?:\s*,?\s*(\d{4}))?" % _BN_MONTH_ALT, norm)
    if m:
        got = _bn_date_from_match(m.group(2), _BN_MONTHS[m.group(1)],
                                  m.group(3), ref)
        if got:
            return got
    return None


def _extract_bill_due_date(text, ref):
    """Due date from a mail's own words. Tries, in order:
    1. EN then BN date in the span around a due word ("due by 15 Dec",
       "শেষ তারিখ ১৫ ডিসেম্বর");
    2. EN date anywhere (_common.extract_due_date);
    3. BN date anywhere.
    Returns an ISO date or None. An impossible date ("30 Feb 2026")
    is None, never coerced. ``ref`` is the reference date."""
    if not text or not isinstance(text, str):
        return None
    for m in _DUE_WORDS_RE.finditer(text):
        for window in (text[m.start(): m.start() + 120],
                       text[max(0, m.start() - 40): m.start() + 120]):
            got = extract_due_date(window, ref=ref)
            if got:
                return got
            got = _extract_bn_date(window, ref)
            if got:
                return got
    got = extract_due_date(text, ref=ref)
    if got:
        return got
    return _extract_bn_date(text, ref)


# Paid-receipt / promo indicators (Feature 4 fix, 2026-12-06). A mail
# that says the bill is ALREADY paid, or that offers a discount on a
# bill payment, is not an unpaid bill and must never create a zt_bills
# row. The phrases are exact (never bare "pay"/"paid") so "please pay
# Tk 900" still parses, and a bill that merely says "thank you"
# (without any paid indicator) still parses.
_PAID_RECEIPT_PHRASES = [
    "is paid", "has been paid", "have been paid", "payment received",
    "received your payment", "payment has been received",
    "receipt no", "receipt number",
]
_PROMO_PCT_RE = re.compile(r"\d+\s*%\s*(?:off|discount|offer)",
                           re.IGNORECASE)
_PROMO_PHRASES = ["promo", "use code", "limited time offer"]


def _is_paid_receipt(low):
    """True when ``low`` (lowercased mail text) carries a paid-receipt
    indicator ("is paid", "payment received", "receipt no", ...).
    Shared by Feature 4 (exclusion: a paid receipt is not an unpaid
    bill) and Feature 5 (inclusion: a paid receipt IS money out) —
    both features use this one list, so they can never disagree about
    what counts as paid."""
    return any(p in low for p in _PAID_RECEIPT_PHRASES)


def _is_paid_receipt_or_promo(low):
    """True when ``low`` (lowercased mail text) carries a paid-receipt
    indicator ("is paid", "payment received", "receipt no", ...) or a
    promo indicator (a % figure with off/discount/offer, "promo",
    "use code", "limited time offer")."""
    if _is_paid_receipt(low):
        return True
    if _PROMO_PCT_RE.search(low):
        return True
    return any(p in low for p in _PROMO_PHRASES)


def _extract_bill(subject, body, sender="", ref_date=None):
    """Extract one bill from a mail. Returns {provider, category,
    amount, due_date} or None when the mail is not a bill:
    - unknown sender + no bill keywords = not a bill;
    - no amount AND no due date = not a bill.
    A bill with no parseable due date is still a bill (due_date None);
    a bill with no amount is still a bill (amount None) when a due
    date exists. ``ref_date`` is a test seam (None = today Dhaka)."""
    text = "%s %s %s" % (subject or "", body or "", sender or "")
    low = text.lower()
    # Paid receipts and promos are NOT unpaid bills (Feature 4 fix,
    # 2026-12-06): "Your DESCO bill is paid ... Receipt no. ..." and
    # "50% off your next bill payment! Use code SAVE50 ..." must never
    # create a zt_bills row. Checked first, so scan_bills (which trusts
    # this function) is covered too.
    if _is_paid_receipt_or_promo(low):
        return None
    # _BILL_WORDS mixes plain strings with _BN_BILL_RE, so match
    # through the shared matcher (regex entries search the raw text,
    # string entries are substrings of the lowercased text) instead
    # of a plain `in` check.
    has_bill_word = _organize_match(_BILL_WORDS, text, low)
    provider, category = _detect_provider(text)
    named_provider = provider not in ("Electricity", "Gas", "Internet",
                                      "Other")
    if not has_bill_word and not named_provider:
        return None
    try:
        ref = _resolve_ref_date(ref_date)
    except ValueError:
        return None
    amount = _extract_amount(text)
    due_date = _extract_bill_due_date(text, ref)
    if not has_bill_word:
        # No bill words, named provider only: require an amount with
        # an explicit currency marker, or a due date found next to a
        # due word — a bare "DESCO outage on 15 Dec" is not a bill.
        due_near_word = None
        for m in _DUE_WORDS_RE.finditer(text):
            for window in (text[m.start(): m.start() + 120],
                           text[max(0, m.start() - 40): m.start() + 120]):
                due_near_word = (extract_due_date(window, ref=ref)
                                 or _extract_bn_date(window, ref))
                if due_near_word:
                    break
            if due_near_word:
                break
        has_marked_amount = bool(
            amount is not None and _CURRENCY_RE.search(
                zt_common.bn_to_latin(text)))
        if not has_marked_amount and due_near_word is None:
            return None
        if due_near_word is not None:
            due_date = due_near_word
    if amount is None and due_date is None:
        return None
    return {"provider": provider, "category": category,
            "amount": amount, "due_date": due_date}


def _bill_title(bill):
    """The bill's own words for a notification title, e.g. "DESCO
    bill" / "Titas gas bill" / "Link3 internet bill" /
    "Electricity bill" / "Bill" (unnamed, other category)."""
    provider = bill.get("provider") or "Other"
    category = bill.get("category") or "other"
    if provider in ("Electricity", "Gas", "Internet"):
        return "%s bill" % provider
    if provider == "Other":
        return "Bill"
    if category == "electricity":
        return "%s bill" % provider
    return "%s %s bill" % (provider, category)


def _bill_row(bill):
    """Public shape of one zt_bills row."""
    return {"id": bill["id"], "provider": bill["provider"],
            "category": bill["category"], "amount": bill["amount"],
            "due_date": bill["due_date"], "status": bill["status"],
            "source_message_id": bill["source_message_id"]}


def _list_bills(conn, user_id):
    """All of the user's bills: unpaid first by due_date (NULLs last),
    then paid (same order)."""
    rows = conn.execute(
        "SELECT id, provider, category, amount, due_date, status, "
        "source_message_id FROM zt_bills WHERE user_id=? "
        "ORDER BY CASE WHEN status='unpaid' THEN 0 ELSE 1 END, "
        "(due_date IS NULL), due_date, id",
        (user_id,)).fetchall()
    return [_bill_row(dict(r)) for r in rows]


def scan_bills(conn, user):
    """Scan this user's mail for bills and store any new ones in
    zt_bills. Reads email_messages by plain SQL only (never imports
    email_connect) — read AND unread rows, since a bill matters even
    after the mail was read. A mail is a bill candidate when
    classify_mail triages it as "bill" OR when _extract_bill returns
    a confident bill (a named provider, or a generic utility category
    — Electricity/Gas/Internet label — with an amount and/or a due
    date); classify_mail alone misses phrasings such as "payment is
    due" / "payable by" / "পরিশোধ করতে হবে", so the _extract_bill
    trust rule (2026-12-06) is the primary scan gate. _extract_bill
    already returns None when there is no amount AND no due date,
    and when the mail is a paid receipt or a promo, so an "Other"
    (no utility at all) result is not trusted here. One bill
    per mail (v1): a mail listing two utilities stores the first
    detected one. INSERT OR IGNORE + the UNIQUE(user,
    source_message_id) key make rescans idempotent. Each NEW bill
    writes one deduplicated notification (kind "zt_bill", title
    "<provider> bill: <amount>" or "<provider> bill" when no amount,
    body with the due date or "no due date", link "#/v2/zerotouch",
    ref_token "bill:<message_id>"). Returns {"scanned": n, "added": n}
    where scanned is the number of mail rows read for this user."""
    user_id = _user_id(user)
    lang = _lang(user)
    _ensure_tables(conn)
    if not _table_exists(conn, "email_messages"):
        return {"scanned": 0, "added": 0}
    try:
        rows = conn.execute(
            "SELECT id, sender, subject, snippet, body FROM email_messages "
            "WHERE user_id=? ORDER BY received_at DESC, id DESC",
            (user_id,)).fetchall()
    except Exception:
        return {"scanned": 0, "added": 0}
    scanned = len(rows)
    added = 0
    for row in rows:
        d = dict(row)
        subject = d.get("subject") or ""
        body = d.get("body") or ""
        category = classify_mail(subject, body, d.get("snippet") or "")
        extracted = _extract_bill(subject, body,
                                  sender=d.get("sender") or "")
        if category != "bill":
            # Scan-gate fix (2026-12-06): classify_mail misses bill
            # phrasings such as "payment is due" / "payable by" /
            # "পরিশোধ করতে হবে", so also trust a confident
            # _extract_bill result — a named provider, or a generic
            # utility category (Electricity/Gas/Internet label), with
            # an amount and/or a due date. _extract_bill already
            # returns None with no amount AND no due date, and for
            # paid receipts / promos, so "Other" is not trusted here.
            if extracted is None or extracted["provider"] == "Other":
                continue
        elif extracted is None:
            continue
        try:
            cur = conn.execute(
                "INSERT OR IGNORE INTO zt_bills "
                "(user_id, provider, category, amount, due_date, "
                " source_message_id, status) "
                "VALUES (?, ?, ?, ?, ?, ?, 'unpaid')",
                (user_id, extracted["provider"], extracted["category"],
                 extracted["amount"], extracted["due_date"], d.get("id")))
            if not cur.rowcount:
                continue
            added += cur.rowcount
        except Exception:
            continue
        # Notify once per NEW bill (notify_user dedups on the
        # ref_token while unread, and only fires on insert here).
        amount_txt = _format_amount(extracted["amount"], lang)
        title = "%s bill" % extracted["provider"]
        if amount_txt:
            title = "%s bill: %s" % (extracted["provider"], amount_txt)
        if extracted["due_date"]:
            due_txt = _format_due_date(extracted["due_date"], lang)
            due_part = ("শেষ তারিখ: %s" % due_txt) if lang == "bn" \
                else ("Due: %s" % due_txt)
        else:
            due_part = "শেষ তারিখ নেই" if lang == "bn" else "No due date"
        body_txt = due_part
        if amount_txt:
            body_txt = "%s — %s" % (due_part, amount_txt)
        try:
            zt_common.notify_user(
                conn, user_id, "zt_bill", title, body_txt, "#/v2/zerotouch",
                ref_token="bill:%s" % d.get("id"),
                ref_message_id=d.get("id"))
        except Exception:
            pass
    try:
        conn.commit()
    except Exception:
        pass
    return {"scanned": scanned, "added": added}


def check_bills_due(conn, user, create_notification_fn, ref_date=None):
    """Shared due-checker entry point for the bill tracker
    (mirrors check_deadline_warnings).

    Warn once per bill per window — due in exactly 3 days ("3d") and
    exactly 1 day ("1d"). For each such UNPAID bill, if no
    zt_bill_notices row exists for (user, bill_id, window), write ONE
    notification via ``create_notification_fn`` — the caller injects
    its writer (server.py passes its bound _create_notification; the
    module never imports server.py) with kind "bill_due", title = the
    bill's own words ("DESCO bill" / "Titas gas bill"), body = window
    + amount + due date in the user's language, link "#/v2/zerotouch",
    ref_token "bill:<bill_id>:<window>" — and then insert the notices
    row. A notice row is inserted only when the notification write
    actually returned a real id, so a failed write is retried on the
    next run instead of being silently lost.

    Never fires for paid bills, dateless bills, overdue bills,
    due-today bills, or bills due in 2 or 4+ days. ``ref_date`` is a
    test seam (None = today Dhaka). Returns the fired list [{id (bill
    id), title, due_at (YYYY-MM-DD), notification_id}] — the same
    shape as POST /api/reminders/check-due — or None on failure."""
    try:
        day = _resolve_ref_date(ref_date)
        user_id = _user_id(user)
        lang = _lang(user)
        _ensure_tables(conn)
        try:
            rows = conn.execute(
                "SELECT id, provider, category, amount, due_date, status "
                "FROM zt_bills WHERE user_id=? AND status='unpaid' "
                "AND due_date IS NOT NULL",
                (user_id,)).fetchall()
        except Exception:
            rows = []
        targets = {"3d": (day + timedelta(days=3)).isoformat(),
                   "1d": (day + timedelta(days=1)).isoformat()}
        fired = []
        for row in rows:
            bill = dict(row)
            due = bill.get("due_date")
            window = None
            for w, target in targets.items():
                if due == target:
                    window = w
                    break
            if window is None:
                continue
            try:
                seen = conn.execute(
                    "SELECT 1 FROM zt_bill_notices WHERE user_id=? "
                    "AND bill_id=? AND window=?",
                    (user_id, bill["id"], window)).fetchone()
            except Exception:
                seen = None
            if seen is not None:
                continue
            title = _bill_title(bill)
            due_fmt = _format_due_date(due, lang)
            amount_txt = _format_amount(bill.get("amount"), lang)
            if lang == "bn":
                window_text = ("৩ দিন পর" if window == "3d"
                               else "আগামীকাল")
            else:
                window_text = ("Due in 3 days" if window == "3d"
                               else "Due tomorrow")
            body = "%s — %s" % (window_text, due_fmt)
            if amount_txt:
                body = "%s — %s" % (body, amount_txt)
            try:
                nid = create_notification_fn(
                    conn, user_id, "bill_due", title, body,
                    "#/v2/zerotouch",
                    ref_token="bill:%s:%s" % (bill["id"], window),
                    ref_message_id=None)
            except Exception:
                nid = None
            if nid is None:
                continue
            try:
                conn.execute(
                    "INSERT OR IGNORE INTO zt_bill_notices "
                    "(user_id, bill_id, window) VALUES (?, ?, ?)",
                    (user_id, bill["id"], window))
                conn.commit()
            except Exception:
                try:
                    conn.rollback()
                except Exception:
                    pass
                continue
            fired.append({"id": bill["id"], "title": title,
                          "due_at": due, "notification_id": nid})
        return fired
    except Exception:
        return None


# ================================================================ FEATURE 5
# Auto expense log — monthly_expenses() / _expenses_summary() / routes.
# Aggregates one YYYY-MM month from three sources, all read-only
# except zt_expense_records (lazy receipt recording, see below):
#   1. zt_bills due in the month (amount not NULL) -> bills_total;
#   2. the v1 expenses table, rows created in the month -> expenses_total;
#   3. paid-receipt mails received in the month with a parseable
#      amount -> receipts_total (each recorded once in
#      zt_expense_records, INSERT OR IGNORE on UNIQUE(user,
#      source_message_id)).
# Aggregation rule (the whole feature in one paragraph): a bill counts
# only when its due_date falls in the month AND it has an amount; a v1
# expense counts only when its created_at falls in the month; a mail
# counts as a receipt only when its received_at falls in the month AND
# it carries a paid-receipt indicator (the same _PAID_RECEIPT_PHRASES
# list Feature 4 uses to exclude paid mail from zt_bills) AND a BDT
# amount can be parsed from its own words, with the category from
# _detect_provider ("payment" when no utility is named). Excluded,
# never guessed into a month: dateless bills (due_date NULL) and
# amount-NULL bills are counted user-wide in excluded_dateless_bills /
# excluded_amountless — a bill missing both is counted once, in
# excluded_amountless — and in-month receipt mails with no parseable
# amount are counted in excluded_amountless too; a dateless receipt
# mail (no received_at) is simply not in any month. Double-counting
# is prevented two ways: a mail already in zt_bills as a paid bill
# (source_message_id match) is never also counted as a receipt, and
# the UNIQUE(user, source_message_id) key + INSERT OR IGNORE make
# repeated reads record each receipt exactly once. If a bill is
# added later for a mail already recorded as a receipt, the stale
# receipt record is deleted on the next read (the bill is the
# count; the log must not keep the receipt amount on file).
# Receipt amount rule (Feature 5 fix, 2026-12-06): a receipt logs
# the amount PAID, not the amount still due — _extract_receipt_amount
# takes the number nearest a paid anchor ("paid", "payment of",
# "has been received", ...), never the global largest; bare years
# (1900-2100, no currency marker) are never money, in receipts and
# in bills alike (_clean_for_amount). Totals reconcile
# exactly: total = bills_total + expenses_total + receipts_total =
# sum of by_category totals (all money rounded to 2 decimals).
# The app NEVER pays anything; this is record-keeping from mail the
# user already received. No new scheduled kind: recording happens
# lazily inside monthly_expenses (the read path); scan_bills is
# untouched.
# ================================================================

_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _validate_month(month):
    """Return ``month`` when it is a real YYYY-MM, else raise
    ValueError (the routes turn this into a 400)."""
    if not isinstance(month, str) or not _MONTH_RE.match(month):
        raise ValueError("month must be YYYY-MM")
    return month


def _shift_month(month, delta):
    """'2026-12' shifted by ``delta`` months -> '2026-11' / '2027-01'.
    ``month`` must already be a valid YYYY-MM."""
    year = int(month[:4])
    mon = int(month[5:7])
    idx = (year * 12 + (mon - 1)) + delta
    return "%04d-%02d" % (idx // 12, idx % 12 + 1)


def _round_money(value):
    """Money to 2 decimals (paisa); None -> 0.0. Keeps the totals
    exactly reconcilable: every total in the returned shape is a
    rounded value, never raw float dust."""
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return 0.0


def _receipt_category(text):
    """Category for a receipt mail: _detect_provider's category
    (electricity / gas / internet) when a utility is named, else
    "payment". _extract_bill cannot be used here — it returns None
    for paid receipts by design (Feature 4) — so this calls the same
    _detect_provider _extract_bill uses internally."""
    _provider, category = _detect_provider(text)
    return category if category != "other" else "payment"


def _receipts_for_month(conn, user_id, month, paid_bill_ids):
    """Paid-receipt mails received in ``month`` for this user.

    Returns (receipts_total, receipt_count, amountless_count,
    by_category) where by_category is {category: [total, count]}.
    Each counted receipt is recorded (INSERT OR IGNORE) in
    zt_expense_records with its category and the mail's own subject
    as description; a mail already in zt_bills (``paid_bill_ids``)
    is skipped outright so it is never double-counted. A mail with a
    paid indicator but no parseable amount is counted in
    ``amountless_count`` and recorded nowhere. Mails with no paid
    indicator are not receipts at all and are counted nowhere.
    Returns zeros when the email_messages table does not exist."""
    total = 0.0
    count = 0
    amountless = 0
    by_cat = {}
    if not _table_exists(conn, "email_messages"):
        return total, count, amountless, by_cat
    try:
        rows = conn.execute(
            "SELECT id, sender, subject, snippet, body, received_at "
            "FROM email_messages WHERE user_id=? "
            "AND substr(received_at, 1, 7)=? "
            "ORDER BY received_at, id",
            (user_id, month)).fetchall()
    except Exception:
        return total, count, amountless, by_cat
    for row in rows:
        d = dict(row)
        text = "%s %s %s" % (d.get("subject") or "", d.get("body") or "",
                             d.get("sender") or "")
        if not _is_paid_receipt(text.lower()):
            continue
        if d.get("id") in paid_bill_ids:
            # The mail is now a bill, not a receipt: drop any receipt
            # record written for it earlier (Feature 5 fix, O1).
            # Totals already come from the bill; the record is a log,
            # and leaving it would keep a stale amount on file. If
            # the bill row is ever removed, the receipt is simply
            # re-recorded on the next read (INSERT OR IGNORE).
            try:
                conn.execute(
                    "DELETE FROM zt_expense_records WHERE user_id=? "
                    "AND source_message_id=?",
                    (user_id, d.get("id")))
            except Exception:
                pass
            continue
        amount = _extract_receipt_amount(text)
        if amount is None:
            amountless += 1
            continue
        category = _receipt_category(text)
        try:
            conn.execute(
                "INSERT OR IGNORE INTO zt_expense_records "
                "(user_id, source_message_id, amount, category, month, "
                " description) VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, d.get("id"), float(amount), category, month,
                 (d.get("subject") or "")[:200]))
        except Exception:
            pass
        total += float(amount)
        count += 1
        entry = by_cat.setdefault(category, [0.0, 0])
        entry[0] += float(amount)
        entry[1] += 1
    return total, count, amountless, by_cat


def monthly_expenses(conn, user, month):
    """Pure aggregation for one YYYY-MM month (plus the lazy,
    idempotent receipt recording described in the FEATURE 5 header).
    Raises ValueError on a bad month. Returns:
    {"month", "bills_total", "expenses_total", "receipts_total",
     "total", "bill_count", "expense_count", "receipt_count",
     "excluded_dateless_bills", "excluded_amountless",
     "by_category": [{"category", "total", "count"}]}.
    by_category merges all three sources by category (highest total
    first, then category name) and its totals sum to ``total``.
    Excluded counts are user-wide (see the header): a dateless bill
    can never be placed in any month and an amount-NULL bill can
    never be priced, so they are reported identically in every
    month's view; a bill missing both counts once, in
    excluded_amountless. In-month receipt mails with no parseable
    amount add to excluded_amountless as well."""
    _validate_month(month)
    user_id = _user_id(user)
    _ensure_tables(conn)
    by_cat = {}

    def _add(category, amount):
        entry = by_cat.setdefault(category, [0.0, 0])
        entry[0] += float(amount)
        entry[1] += 1

    # --- source 1: zt_bills due in this month ---
    bills_total = 0.0
    bill_count = 0
    excluded_dateless = 0
    excluded_amountless = 0
    try:
        bill_rows = conn.execute(
            "SELECT category, amount, due_date FROM zt_bills "
            "WHERE user_id=?",
            (user_id,)).fetchall()
    except Exception:
        bill_rows = []
    paid_bill_ids = set()
    try:
        for r in conn.execute(
                "SELECT source_message_id FROM zt_bills WHERE user_id=? "
                "AND source_message_id IS NOT NULL",
                (user_id,)).fetchall():
            paid_bill_ids.add(dict(r)["source_message_id"])
    except Exception:
        pass
    for row in bill_rows:
        b = dict(row)
        amount = b.get("amount")
        due = b.get("due_date")
        if amount is None:
            # Missing both, or amount-only: counted once, here.
            excluded_amountless += 1
        elif due is None:
            excluded_dateless += 1
        elif isinstance(due, str) and due[:7] == month:
            bills_total += float(amount)
            bill_count += 1
            _add(b.get("category") or "other", amount)
        # A dated, priced bill due in another month belongs to that
        # month, not this one.

    # --- source 2: v1 expenses created in this month ---
    expenses_total = 0.0
    expense_count = 0
    if _table_exists(conn, "expenses"):
        try:
            exp_rows = conn.execute(
                "SELECT category, amount FROM expenses WHERE user_id=? "
                "AND substr(created_at, 1, 7)=?",
                (user_id, month)).fetchall()
        except Exception:
            exp_rows = []
        for row in exp_rows:
            e = dict(row)
            try:
                amt = float(e.get("amount"))
            except (TypeError, ValueError):
                continue
            expenses_total += amt
            expense_count += 1
            _add(e.get("category") or "expense", amt)

    # --- source 3: paid-receipt mails received in this month ---
    receipts_total, receipt_count, receipt_amountless, receipt_cats = \
        _receipts_for_month(conn, user_id, month, paid_bill_ids)
    excluded_amountless += receipt_amountless
    for category, (cat_total, cat_count) in receipt_cats.items():
        entry = by_cat.setdefault(category, [0.0, 0])
        entry[0] += cat_total
        entry[1] += cat_count

    try:
        conn.commit()
    except Exception:
        pass

    bills_total = _round_money(bills_total)
    expenses_total = _round_money(expenses_total)
    receipts_total = _round_money(receipts_total)
    total = _round_money(bills_total + expenses_total + receipts_total)
    by_category = [{"category": cat,
                    "total": _round_money(vals[0]),
                    "count": vals[1]}
                   for cat, vals in sorted(
                       by_cat.items(),
                       key=lambda kv: (-kv[1][0], kv[0]))]
    return {"month": month,
            "bills_total": bills_total,
            "expenses_total": expenses_total,
            "receipts_total": receipts_total,
            "total": total,
            "bill_count": bill_count,
            "expense_count": expense_count,
            "receipt_count": receipt_count,
            "excluded_dateless_bills": excluded_dateless,
            "excluded_amountless": excluded_amountless,
            "by_category": by_category}


def _expenses_summary(conn, user, months_n):
    """Last ``months_n`` months ending in the current month (Dhaka),
    oldest first, each month in the monthly_expenses shape trimmed
    to the chart-ready fields, plus the grand total. ``months_n``
    must already be validated to 1..12."""
    current = zt_common.dhaka_today_str()[:7]
    months = []
    grand = 0.0
    for delta in range(months_n - 1, -1, -1):
        m = _shift_month(current, -delta)
        one = monthly_expenses(conn, user, m)
        months.append({"month": m,
                       "bills_total": one["bills_total"],
                       "expenses_total": one["expenses_total"],
                       "receipts_total": one["receipts_total"],
                       "total": one["total"],
                       "bill_count": one["bill_count"],
                       "expense_count": one["expense_count"],
                       "receipt_count": one["receipt_count"]})
        grand += one["total"]
    return {"months": months, "grand_total": _round_money(grand)}


# ---------------------------------------------------------------- jobs

def _ensure_one_job(conn, user_id, kind, hour_dhaka, minute_dhaka):
    """Idempotent: one pending scheduler job of ``kind`` at the given
    Dhaka wall-clock time (stored/compared in UTC). Returns the job
    id, or the existing job's id, or None on failure."""
    try:
        conn.execute(SCHEDULER_JOBS_DDL)
        row = conn.execute(
            "SELECT id FROM scheduler_jobs WHERE user_id=? AND kind=? "
            "AND status='pending' LIMIT 1",
            (user_id, kind)).fetchone()
        if row is not None:
            return dict(row)["id"]
        now_dhaka = datetime.now(DHAKA_TZ)
        target = now_dhaka.replace(hour=hour_dhaka, minute=minute_dhaka,
                                   second=0, microsecond=0)
        if target <= now_dhaka:
            target = target + timedelta(days=1)
        run_at_utc = target.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        job_id = schedule_job(conn, user_id, kind, {},
                              run_at_utc, repeat="daily")
        conn.commit()
        return job_id
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        return None


def ensure_zt_mail_jobs(conn, user):
    """Idempotent: schedule the daily 07:15 Dhaka mail-scan job
    (07:15 Dhaka = 01:15 UTC; run_at is stored/compared in UTC) if no
    pending job of that kind exists for this user. Returns the job id
    (or the existing job's id, or None on failure). Does NOT touch the
    daily module's ensure_zt_jobs or its jobs."""
    return _ensure_one_job(conn, _user_id(user), "zt_mail_scan", 7, 15)


def run_mail_scan(conn, user, payload):
    """Scheduled action: scan this user's mail for bills, write the
    one deduplicated notification per new bill. Returns counts
    (None = failure). Bill reminders do NOT go through here — they
    fire via POST /api/bills/check-due + the frontend poll.
    Feature 6 piggyback (2026-12-06): the same run also labels any
    still-unlabelled mail (scan_organize) — same kind, same name,
    same schedule, and the same {"scanned", "added"} return shape
    (Feature 4 tests assert it exactly). Labelling is best-effort:
    a labelling failure is swallowed so the bill scan never breaks.
    Feature 7 piggyback (2026-12-06): the same run also finds and
    notifies new opportunities (scan_opportunities) — same kind,
    same schedule, same return shape. Opportunity scanning is
    best-effort the same way: a failure is swallowed so the bill
    scan never breaks.
    """
    try:
        result = scan_bills(conn, user)
        try:
            scan_organize(conn, user)
        except Exception:
            pass
        try:
            scan_opportunities(conn, user)
        except Exception:
            pass
        return {"scanned": result["scanned"], "added": result["added"]}
    except Exception:
        return None


SCHEDULED_ACTIONS = {"zt_mail_scan": run_mail_scan}


# ---------------------------------------------------------------- routes

def get_bills(h, user, body, query, params):
    """GET /api/v2/zerotouch-mail/bills.
    Returns {"ok": True, "bills": [{id, provider, category, amount,
    due_date, status, source_message_id}]} — unpaid first by due_date
    (NULLs last), then paid. Also ensures the daily mail-scan job
    exists."""
    conn = db.get_conn()
    try:
        _ensure_tables(conn)
        bills = _list_bills(conn, user["id"])
        ensure_zt_mail_jobs(conn, user)
        return ok({"bills": bills})
    finally:
        conn.close()


def scan_bills_route(h, user, body, query, params):
    """POST /api/v2/zerotouch-mail/bills/scan.
    Scans this user's mail for bills (read + unread), stores any new
    ones, and returns {"ok": True, "scanned": n, "added": n,
    "bills": [...]} for the signed-in user. Also ensures the daily
    mail-scan job exists."""
    conn = db.get_conn()
    try:
        result = scan_bills(conn, user)
        bills = _list_bills(conn, user["id"])
        ensure_zt_mail_jobs(conn, user)
        return ok({"scanned": result["scanned"], "added": result["added"],
                   "bills": bills})
    finally:
        conn.close()


def mark_bill_paid(h, user, body, query, params):
    """POST /api/v2/zerotouch-mail/bills/{id}/paid with body {}.
    Marks ONLY the signed-in user's own bill paid (404 otherwise —
    unknown id or another user's id; 400 for a bad id). Returns
    {"ok": True, "id": id, "status": "paid"}. Record-keeping only:
    the app never pays anything — the user pays the provider
    themselves and this records that they did."""
    conn = db.get_conn()
    try:
        try:
            bid = clean_int((params or {}).get("id"), name="id", minimum=1)
        except ValueError as e:
            return err(str(e), 400)
        _ensure_tables(conn)
        cur = conn.execute(
            "UPDATE zt_bills SET status='paid' WHERE id=? AND user_id=?",
            (bid, user["id"]))
        conn.commit()
        if cur.rowcount == 0:
            return err("bill not found", 404)
        return ok({"id": bid, "status": "paid"})
    finally:
        conn.close()


# ---------------------------------------------------------------- FEATURE 5 routes

def get_expenses(h, user, body, query, params):
    """GET /api/v2/zerotouch-mail/expenses[?month=YYYY-MM].
    Returns {"ok": True, "expenses": {monthly_expenses shape}} for
    the signed-in user; month defaults to the current month (Dhaka).
    Invalid month -> 400. Read path is lazy: counted receipt mails
    are recorded in zt_expense_records by monthly_expenses."""
    conn = db.get_conn()
    try:
        q = query or {}
        raw = (q.get("month") or [None])[0] if q.get("month") else None
        month = raw or zt_common.dhaka_today_str()[:7]
        try:
            result = monthly_expenses(conn, user, month)
        except ValueError as e:
            return err(str(e), 400)
        return ok({"expenses": result})
    finally:
        conn.close()


def get_expenses_summary(h, user, body, query, params):
    """GET /api/v2/zerotouch-mail/expenses/summary[?months=N].
    Returns {"ok": True, "summary": {"months": [{month, bills_total,
    expenses_total, receipts_total, total, bill_count,
    expense_count, receipt_count}], "grand_total": float}} for the
    last N months ending in the current month (Dhaka), oldest first
    (chart-ready). N defaults to 6, valid 1..12; anything else -> 400.
    """
    conn = db.get_conn()
    try:
        q = query or {}
        raw = (q.get("months") or [None])[0] if q.get("months") else None
        try:
            months_n = clean_int(raw, name="months", minimum=1,
                                 maximum=12, default=6)
        except ValueError as e:
            return err(str(e), 400)
        summary = _expenses_summary(conn, user, months_n)
        return ok({"summary": summary})
    finally:
        conn.close()


# ================================================================ FEATURE 6
# Inbox auto-organize — classify_organize / scan_organize / routes.
#
# Every mail gets exactly ONE label (assignment / bill / interview /
# offer / general), stored in zt_mail_labels. Fully automatic, no
# approval needed; read/organize only — never sends, never deletes.
#
# PRECEDENCE (decided 2026-12-06, CORRECTED 2026-12-06 after an
# independent verifier found 6 defects — see the two rules below):
#   strong assignment > bill keywords > interview > offer >
#   named-provider / utility gates > BARE assignment signals >
#   general
# The first stage whose signals match wins. Rationale: school work
# with a deadline outranks money owed; a bill outranks a career mail;
# an interview (a dated event to attend) outranks an offer letter
# (an opportunity to consider); general is the honest fallback for
# anything ambiguous — an ambiguous mail is NEVER forced into a
# specific category.
# CORRECTED RULE 1 — bare assignment signals are WEAK: "deadline" /
# "ডেডলাইন" / "পরীক্ষা" on their own do NOT outrank an explicit
# bill, interview or offer signal, and do NOT fire at all next to a
# job-application context ("application", "apply for", "আবেদন",
# "চাকরি", ...). So "Your DESCO bill deadline is 15 Dec" is a bill
# (the "bill" word wins), "Application deadline 20 Dec" is general
# (a job-application deadline is neither school work nor an
# interview), and "নিয়োগ পরীক্ষা" is an interview (the "নিয়োগ"
# signal wins). A bare deadline DOES still mean assignment when
# nothing else matches — "Deadline extended to Monday" is an
# assignment — and a deadline next to a genuine assignment word
# ("Assignment deadline Friday") is an assignment via the strong
# signal. The old header text calling the DESCO-deadline outcome an
# "accepted deliberate consequence" was wrong: it was a defect, and
# this is the fix (builder test_organize.py group F updated, verifier
# F-group 14/14).
# CORRECTED RULE 2 — bare utility words are NOT bill signals on
# their own: "electricity" / "broadband" / "গ্যাস" / "gas" (and the
# other generic utility words) count as a bill ONLY with a payment
# anchor (a currency marker, "pay" / "due", or "পরিশোধ") — the same
# anchor the named-provider gate already required. So a gas-cylinder
# delivery, an electricity-maintenance notice and a broadband speed
# upgrade are general, while "Broadband charges for December,
# Tk 1,500" is a bill. Words that already say bill ("bill", "বিল",
# "invoice", "due date", ...) still fire on their own.
# CORRECTED RULE 3 — "বিল" is a WORD, not a substring (Feature 7
# fix, 2026-12-06): "বিল" inside "তহবিল" (fund) or "বিলম্ব"
# (delay) is not a bill signal — "শিক্ষা তহবিল" / "মেধা তহবিল" /
# "প্রাক্তনী তহবিল" are scholarship-fund names, and "সাক্ষাৎকার
# বিলম্বিত হয়েছে" is a delayed interview, not a bill. A plain
# substring match labelled all of them bill, which then blocked
# Feature 7's interview / job / scholarship detection. The signal
# is _BN_BILL_RE: "বিল" at a word start with an optional Bengali
# inflection suffix (বিলের / বিলটি / বিলটা / বিলগুলো / ...), never
# inside a longer word. Genuine bills are unaffected: "বিদ্যুৎ বিল",
# "গ্যাস বিল", "বিলের পরিমাণ", "বিল পরিশোধের শেষ তারিখ" still fire
# (the same regex is the Feature 4 bill-word gate in _BILL_WORDS).
# The named-provider bill gate (a DESCO/Titas/BTCL mail with a
# payment anchor but no bill word) is WEAKER than any keyword: it
# fires only when no keyword in any category matched, so an
# interview mail that merely mentions a bill stays an interview.
# The utility+anchor gate is equally weak, for the same reason.
#
# HOW THIS DIFFERS FROM Feature 1's classify_mail (mod_zerotouch_daily):
# classify_mail is the briefing triage and is NOT changed here —
# Feature 4's bill gate and the briefing depend on it. Two deliberate
# divergences, both tested:
#   - Feature 1 puts "job offer" / "offer letter" in interview and
#     bare "offer" / "discount" / "sale" / "promo" in offer (a promo
#     bucket). Feature 6 does the opposite: offer means offer
#     LETTERS only ("offer letter", "job offer", "scholarship
#     offer", "admission offer", ...); promos fall to general.
#   - Feature 1's interview bucket includes "চাকরি" (job). Feature 6
#     does not: a bare job mention is not an interview, and a job
#     offer belongs in offer.
# Bill labelling agrees with _extract_bill's provider gate where
# possible (a named provider needs a payment anchor; "DESCO outage
# notice" is general, not a bill) — but labelling is separate from
# bill extraction: a mail labelled bill need not have a parseable
# amount or due date, and a mail that IS a bill by _extract_bill is
# always labelled bill (its bill words are a subset of the signals
# below). Scholarship line: a scholarship mail is an offer ONLY when
# it offers one ("scholarship offer"); plain scholarship information
# ("applications open") is general.
#
# Sender addresses are used ONLY for the named-provider gate
# (billing@desco.org.bd is a provider signal), never for keyword
# matching — a sender called billal@example.com must never make a
# mail a bill.
#
# Scan semantics (see scan_organize): only unlabelled mails get
# labelled; already-labelled mails are skipped and never
# re-classified, even if the mail changed — there is no changed-hash
# check, so "updated" is always 0. "scanned" counts every mail row
# read for the user (labelled ones are examined and skipped).
# The GET route lists LABELLED mail only: a mail appears after a scan
# (on-demand POST .../organize/scan, or the daily zt_mail_scan job,
# which piggybacks labelling — see run_mail_scan). No new scheduled
# kind was needed for Feature 6.
# ================================================================

ORGANIZE_CATEGORIES = ["assignment", "bill", "interview", "offer",
                       "general"]

# --- keyword signals (BN+EN), in precedence order ---
# Each entry is a plain substring (matched on lowercased text) or a
# compiled regex (short words that must not match inside a longer
# word — "exam" must not fire on "example", "gas" must not fire on
# "gaspar"). Checked in the order listed: strong assignment, bill,
# interview, offer. The BARE assignment signals ("deadline" /
# "ডেডলাইন" / "পরীক্ষা") and the bare utility words are NOT in this
# list — they are weaker gates checked later in classify_organize
# (see _ORGANIZE_BARE_ASSIGNMENT and _ORGANIZE_UTILITY_WORDS).
# General is the fallback.
_ORGANIZE_KEYWORDS = [
    ("assignment", [
        # STRONG assignment signals only: an explicit piece of school
        # work. "deadline" / "ডেডলাইন" / "পরীক্ষা" are NOT here —
        # they are bare signals (corrected rule 1): on their own they
        # must not outrank a bill, interview or offer signal.
        "assignment", "homework", "coursework", "lab report",
        "submit by", "submission", "class test",
        "test paper", "অ্যাসাইনমেন্ট", "হোমওয়ার্ক", "জমা দিতে",
        "জমা দেওয়ার", "জমা দিন", "ক্লাস টেস্ট",
        re.compile(r"\bexams?\b", re.IGNORECASE),
        re.compile(r"\bexamination\b", re.IGNORECASE),
    ]),
    ("bill", [
        # _BILL_WORDS, plus the utility phrases that already SAY bill
        # ("গ্যাস বিল", "পানির বিল"). "বিল" is _BN_BILL_RE (corrected
        # rule 3): a plain substring would also fire on "তহবিল"
        # (fund) and "বিলম্ব" (delay). Bare "payment" is deliberately
        # NOT here: a paid receipt ("payment received") is not a
        # bill. Bare utility words ("electricity", "broadband",
        # "গ্যাস", "gas") are NOT here either — they need a payment
        # anchor (corrected rule 2, _ORGANIZE_UTILITY_WORDS).
        "bill", "invoice", "amount due", "payable", "payment due",
        "payment is due", "pay your bill", "please pay",
        "payment reminder", "due date", "due by", "due on",
        "last date", "শেষ তারিখ", _BN_BILL_RE, "ইনভয়েস", "পরিশোধ",
        "গ্যাস বিল", "পানির বিল",
    ]),
    ("interview", [
        "interview", "call letter", "shortlisted", "shortlist",
        "walk-in", "interview schedule", "interview invitation",
        "hiring", "recruitment", "ইন্টারভিউ", "সাক্ষাৎকার", "ভাইভা",
        "নিয়োগ", "কল লেটার",
    ]),
    ("offer", [
        # Offer LETTERS only (see the header): bare "offer" /
        # "discount" / "sale" / "promo" are NOT signals — a promo is
        # general. A scholarship mail is an offer only when it
        # offers one.
        "offer letter", "job offer", "scholarship offer",
        "admission offer", "offer of admission",
        "offer of employment", "employment offer",
        "pleased to offer", "delighted to offer",
        "offer you a place", "offered admission",
        "offered a scholarship", "offered a position",
        "offered a place", "অফার লেটার", "চাকরির অফার",
        "বৃত্তির অফার", "ভর্তির অফার", "অফার দেওয়া হয়েছে",
        "অফার পেয়েছেন",
    ]),
]

# BARE assignment signals (corrected rule 1): a lone "deadline" /
# "ডেডলাইন" / "পরীক্ষা" means assignment ONLY when no stronger
# signal matched AND no job-application context is present (see
# _ORGANIZE_APPLICATION_CONTEXT). Checked after the bill / interview
# / offer keywords and after the provider/utility gates, so an
# explicit bill, interview or offer signal always wins over them.
_ORGANIZE_BARE_ASSIGNMENT = ["deadline", "ডেডলাইন", "পরীক্ষা"]

# Job-application context: next to a bare assignment signal, these
# words mean the "deadline" / "পরীক্ষা" is about applying for a job,
# not school work — so the bare signal does not fire and the mail
# falls through to general (unless a stronger signal matched).
# "চাকরি" is in this guard, NOT in the interview keywords: a bare
# job mention is still not an interview (see the header), so a job
# exam with only "চাকরি" as context is general, while one with
# "নিয়োগ" is an interview via the interview keyword.
_ORGANIZE_APPLICATION_CONTEXT = [
    "application", "apply for", "applicant", "আবেদন", "চাকরি",
    "vacancy",
]

# Bare utility words (corrected rule 2): these count as a bill ONLY
# together with a payment anchor (a currency marker, "pay" / "due",
# or "পরিশোধ" — the same anchor the named-provider gate uses).
# Without an anchor a delivery / maintenance / upgrade notice is
# general.
_ORGANIZE_UTILITY_WORDS = [
    "electricity", "broadband", "বিদ্যুৎ", "ইন্টারনেট",
    "ব্রডব্যান্ড", "গ্যাস",
    re.compile(r"\bgas\b", re.IGNORECASE),
]

# Payment anchor for the named-provider bill gate: a currency marker,
# "pay" / "due", or "পরিশোধ" next to a named provider name.
_PROVIDER_BILL_ANCHOR_RE = re.compile(r"\bpay\b|\bdue\b", re.IGNORECASE)


def _organize_match(matchers, text, low):
    """True when any matcher hits: a regex searches the raw text, a
    plain string is a substring of the lowercased text."""
    for m in matchers:
        if hasattr(m, "search"):
            if m.search(text):
                return True
        elif m in low:
            return True
    return False


def _organize_has_payment_anchor(text):
    """Currency marker, "pay" / "due", or "পরিশোধ" — the same anchor
    the named-provider bill gate already required."""
    return bool(_CURRENCY_RE.search(text)
                or _PROVIDER_BILL_ANCHOR_RE.search(text)
                or "পরিশোধ" in text)


def classify_organize(subject, body, snippet="", sender=""):
    """Classify one mail into exactly one of assignment / bill /
    interview / offer / general. Deterministic, local BN+EN keyword
    + sender/subject rules (see the FEATURE 6 header for the staged
    precedence: strong assignment > bill keywords > interview >
    offer > provider/utility gates > bare assignment signals >
    general); never a remote call, never invented. Returns "general"
    for anything ambiguous — the honest fallback."""
    text = "%s %s %s" % (subject or "", body or "", snippet or "")
    low = text.lower()
    # 1. Strong keyword stages, in precedence order.
    for category, matchers in _ORGANIZE_KEYWORDS:
        if _organize_match(matchers, text, low):
            return category
    # 2. Gates, weaker than any keyword: a named provider with a
    # payment anchor, or a bare utility word with a payment anchor.
    # The sender counts for the provider gate only (billing@desco),
    # never for the keyword match above.
    provider, _cat = _detect_provider("%s %s" % (text, sender or ""))
    if provider not in ("Electricity", "Gas", "Internet", "Other"):
        if _organize_has_payment_anchor(text):
            return "bill"
    if (_organize_match(_ORGANIZE_UTILITY_WORDS, text, low)
            and _organize_has_payment_anchor(text)):
        return "bill"
    # 3. Bare assignment signals: only when nothing stronger matched
    # and no job-application context is present (corrected rule 1).
    if (_organize_match(_ORGANIZE_BARE_ASSIGNMENT, text, low)
            and not _organize_match(_ORGANIZE_APPLICATION_CONTEXT,
                                    text, low)):
        return "assignment"
    return "general"


def scan_organize(conn, user):
    """Label every still-unlabelled mail of this user in
    zt_mail_labels (INSERT OR IGNORE on UNIQUE(user,
    source_message_id)). Reads email_messages by plain SQL only
    (never imports email_connect). Already-labelled mails are
    examined and skipped, never re-classified — there is no
    changed-hash check, so "updated" is always 0. Returns
    {"scanned": n, "newly_labelled": n, "updated": 0} where scanned
    is every mail row read for the user (labelled ones included).
    Returns zeros when the email_messages table does not exist."""
    user_id = _user_id(user)
    _ensure_tables(conn)
    if not _table_exists(conn, "email_messages"):
        return {"scanned": 0, "newly_labelled": 0, "updated": 0}
    try:
        rows = conn.execute(
            "SELECT id, sender, subject, snippet, body FROM email_messages "
            "WHERE user_id=? ORDER BY received_at DESC, id DESC",
            (user_id,)).fetchall()
    except Exception:
        return {"scanned": 0, "newly_labelled": 0, "updated": 0}
    scanned = len(rows)
    newly = 0
    for row in rows:
        d = dict(row)
        category = classify_organize(d.get("subject"), d.get("body"),
                                     d.get("snippet") or "",
                                     d.get("sender") or "")
        try:
            cur = conn.execute(
                "INSERT OR IGNORE INTO zt_mail_labels "
                "(user_id, source_message_id, category) VALUES (?, ?, ?)",
                (user_id, d.get("id"), category))
            newly += cur.rowcount
        except Exception:
            continue
    try:
        conn.commit()
    except Exception:
        pass
    return {"scanned": scanned, "newly_labelled": newly, "updated": 0}


def _organize_page(conn, user_id, category, limit, offset):
    """(categories, total, mails) for the GET organize route.
    ``categories`` counts ALL of the user's labelled mails per
    category (all five keys, zeros included), computed from the same
    labels+mail join as the page so counts and mails can never
    disagree; ``total`` is the filtered count before limit/offset;
    ``mails`` are newest first. Returns zeros/empty when the tables
    do not exist yet."""
    counts = {c: 0 for c in ORGANIZE_CATEGORIES}
    if (not _table_exists(conn, "zt_mail_labels")
            or not _table_exists(conn, "email_messages")):
        return counts, 0, []
    join = ("FROM zt_mail_labels zl JOIN email_messages em "
            "ON em.id = zl.source_message_id WHERE zl.user_id=?")
    try:
        for row in conn.execute(
                "SELECT zl.category AS category, COUNT(*) AS c " + join +
                " GROUP BY zl.category",
                (user_id,)).fetchall():
            d = dict(row)
            if d.get("category") in counts:
                counts[d["category"]] = d["c"]
    except Exception:
        return counts, 0, []
    filtered = category != "all"
    params = [user_id]
    where = join
    if filtered:
        where += " AND zl.category=?"
        params.append(category)
    try:
        total = conn.execute(
            "SELECT COUNT(*) AS c " + where, params).fetchone()["c"]
    except Exception:
        return counts, 0, []
    try:
        rows = conn.execute(
            "SELECT em.id AS message_id, em.subject AS subject, "
            "em.sender AS sender, em.received_at AS received_at, "
            "em.snippet AS snippet, zl.category AS category " + where +
            " ORDER BY em.received_at DESC, em.id DESC "
            "LIMIT ? OFFSET ?",
            params + [limit, offset]).fetchall()
    except Exception:
        return counts, total, []
    mails = [{"message_id": d["message_id"],
              "subject": d.get("subject") or "",
              "sender": d.get("sender") or "",
              "received_at": d.get("received_at") or "",
              "category": d.get("category") or "general",
              "snippet": d.get("snippet") or ""}
             for d in (dict(r) for r in rows)]
    return counts, total, mails


def _q1(query, name):
    """First value of a query param (query values arrive as lists),
    or None."""
    q = query or {}
    vals = q.get(name)
    if not vals:
        return None
    return vals[0]


def _require_user(user):
    """(status, payload) 401 when no signed-in user, else None."""
    if not user or not isinstance(user, dict) or not user.get("id"):
        return err("unauthenticated", 401)
    return None


# ---------------------------------------------------------------- FEATURE 6 routes

def get_organize(h, user, body, query, params):
    """GET /api/v2/zerotouch-mail/organize?category=<assignment|bill|
    interview|offer|general|all>&limit=N&offset=M.
    Returns {"ok": True, "organize": {"categories": {all five counts},
    "total": <filtered count before limit/offset>, "mails": [{message_id,
    subject, sender, received_at, category, snippet}]}} — mails newest
    first; category=all (default) returns all labelled mails with
    their labels. Only LABELLED mail is listed: a mail appears after
    a scan (POST .../organize/scan, or the daily zt_mail_scan job).
    limit defaults to 50, max 200; invalid category / limit / offset
    -> 400; no signed-in user -> 401."""
    denied = _require_user(user)
    if denied is not None:
        return denied
    conn = db.get_conn()
    try:
        category = (_q1(query, "category") or "all").strip().lower()
        if category not in ORGANIZE_CATEGORIES + ["all"]:
            return err("category must be one of assignment, bill, "
                       "interview, offer, general, all", 400)
        try:
            limit = clean_int(_q1(query, "limit"), name="limit",
                              minimum=1, maximum=200, default=50)
            offset = clean_int(_q1(query, "offset"), name="offset",
                               minimum=0, default=0)
        except ValueError as e:
            return err(str(e), 400)
        _ensure_tables(conn)
        counts, total, mails = _organize_page(conn, user["id"], category,
                                              limit, offset)
        ensure_zt_mail_jobs(conn, user)
        return ok({"organize": {"categories": counts, "total": total,
                                "mails": mails}})
    finally:
        conn.close()


def scan_organize_route(h, user, body, query, params):
    """POST /api/v2/zerotouch-mail/organize/scan.
    Labels this user's still-unlabelled mail and returns {"ok": True,
    "scanned": n, "newly_labelled": n, "updated": 0} — updated is
    always 0: labels are written once and never re-classified (see
    scan_organize). No signed-in user -> 401."""
    denied = _require_user(user)
    if denied is not None:
        return denied
    conn = db.get_conn()
    try:
        result = scan_organize(conn, user)
        ensure_zt_mail_jobs(conn, user)
        return ok({"scanned": result["scanned"],
                   "newly_labelled": result["newly_labelled"],
                   "updated": result["updated"]})
    finally:
        conn.close()


# ================================================================ FEATURE 7
# Opportunity watcher — _classify_opportunity / scan_opportunities /
# routes. Interview calls, job offers/appointments and scholarship
# offers/invitations in one list (zt_opportunities), one notification
# each when first found (kind "zt_opportunity"). Fully automatic;
# read/organize/notify only — never sends, never deletes.
#
# OPPORTUNITY DEFINITION (decided 2026-12-06 — consistent with
# Feature 6, never contradicting it):
#   interview: a mail labelled "interview" by classify_organize AND
#     carrying an interview-CALL signal — a dated event the user is
#     asked to attend (interview / ইন্টারভিউ / সাক্ষাৎকার / ভাইভা /
#     call letter / shortlisted / interview schedule / walk-in /
#     written test / নিয়োগ পরীক্ষা / recruitment exam). The call
#     gate matters because Feature 6's interview bucket is broad:
#     it also holds bare recruitment notices ("We are hiring a
#     junior officer", "নিয়োগ বিজ্ঞপ্তি ২০২৬", "Recruitment notice
#     2026") — those are job CIRCULARS, not interview calls, and
#     Feature 7 must not promote them (see the job-circular line).
#     A negated interview ("No interview needed") is not a call.
#     Two Feature 6 gaps are patched here, not in the classifier:
#     Feature 6 knows Bengali ভাইভা but not English "viva", so an
#     English viva counts as an interview ONLY next to a job context
#     (job / position / post / company / চাকরি / নিয়োগ / ...) — a
#     bare "Viva exam on Monday" is school work (a university viva),
#     not a job interview, and stays out. And Feature 6 labels an
#     English "recruitment exam" mail assignment (its strong "exam"
#     signal fires before the interview keywords), so the explicit
#     "recruitment exam" phrase — or a "written test" next to a
#     job-role word (officer / engineer / position / ...) — is
#     re-checked here and counts as an interview call whatever
#     Feature 6 labelled the mail (CORRECTED 2026-12-06; the Bengali
#     "নিয়োগ পরীক্ষা" already worked, because পরীক্ষা is only a
#     bare signal in Feature 6 and "নিয়োগ" wins there). A school
#     written test with no job-role word stays out.
#   job: a mail that offers the user a job personally — a job offer
#     ("job offer" / "offer of employment" / "employment offer" /
#     "offered a position" / "চাকরির অফার" / ...), a selection for a
#     post ("selected for the post/position"), or an appointment /
#     joining ("appointment letter" / "joining letter" / "joining
#     date" / "নিয়োগপত্র" / "যোগদান"). A bare "offer letter" counts
#     only with a job-ROLE word tied to it part-aware (see
#     _job_bare_offer): the role word and the bare offer phrase must
#     share a sentence within ONE part (subject / body / snippet),
#     or the subject must name the offer while another part carries
#     the role word, or the subject must name the role while another
#     part carries the offer phrase — so an admission offer letter
#     that merely mentions jobs elsewhere stays out, and so does one
#     whose own body sentence pairs the offer letter with a generic
#     "jobs" / "jobs board" mention. The bare generic words "job",
#     "চাকরি" and "company" are deliberately NOT job-context words
#     for this check (see _JOB_CONTEXT): "our graduates get jobs at
#     top companies" is a generic mention, not an offer.
#     Appointment/joining phrases are checked on the text itself,
#     not only through the "offer" label — Feature 6 labels a plain
#     appointment letter "general", and it is still a concrete
#     opportunity. A mail Feature 6 labelled assignment or bill
#     never becomes a job opportunity (Feature 6 precedence is
#     respected).
#   scholarship: a mail about a scholarship that OFFERS one to the
#     user ("scholarship offer" / "offered a scholarship" / "you
#     have been awarded a scholarship" / "বৃত্তির অফার" / "বৃত্তি
#     পেয়েছেন") OR INVITES application — a scholarship word and an
#     invitation phrase in the SAME sentence ("scholarship
#     applications open" / "apply for a scholarship" / "call for
#     applications" / "বৃত্তির আবেদন" / "আবেদন করুন" / "apply now" /
#     "application deadline" / ...). The sentence scope is the
#     guard against a passing mention: "Admission applications open
#     for 2027. We also offer scholarships ..." is an admission
#     mail that merely mentions scholarships, not a scholarship
#     invitation. This half deliberately reaches past the Feature 6
#     label — Feature 6 puts plain scholarship information
#     ("Scholarship applications open for 2027") in general, and
#     Feature 7 counts a genuine invitation as an opportunity
#     anyway; an offer is an offer either way. It also reaches past
#     an assignment / bill label when the signal is EXPLICIT
#     (CORRECTED 2026-12-06): a scholarship mail saying "submit by
#     ..." is labelled assignment by Feature 6 and one whose only
#     deadline phrasing is "last date" / "আবেদনের শেষ তারিখ" is
#     labelled bill — both are genuine invitations, and the guard
#     must not silence them. A mail with only a passing scholarship
#     mention has no offer/invite signal, so reaching past the
#     label changes nothing for it.
#     The sentence scope is a PART-AWARE scope (CORRECTED
#     2026-12-06): the scholarship word and the invitation phrase
#     must share a sentence within ONE part (subject / body /
#     snippet), or the subject must name the scholarship while
#     another part invites applications ("MEXT Scholarship
#     applications open" / "Full-funded scholarship ... /
#     applications open" / "You are eligible for a scholarship /
#     submit your application"). The subject's last sentence never
#     merges with the body's first: "Admission applications open
#     for 2027" + "We also offer scholarships ..." is an admission
#     mail that merely mentions scholarships — the "applications
#     open" there belongs to admission. A blanket join with a
#     sentence terminator was NOT used: the builder's "offer letter
#     + job context in body" and the news-with-apply-path cases
#     rely on the subject naming the topic while another part
#     carries the operative phrase, so the boundary is enforced in
#     the invite check (_scholarship_invited), not in the shared
#     text join.
#   Exactly one type per mail. PRECEDENCE: interview > job >
#     scholarship (an interview call that also quotes a job offer is
#     an interview; a job offer that also offers a scholarship is a
#     job). A mail already recorded keeps its first type: the type
#     is written once at insert and never re-derived.
#
# THE JOB-CIRCULAR LINE (the rule the contract demands): a job
# circular INVITES application; an opportunity is a selection /
# offer / appointment directed at the user personally. So a bare
# circular is NEVER an opportunity, even with a deadline or an
# apply link: "Job circular: apply by 20 Dec", "Junior Engineer
# vacancy — apply online at example.com by 20 Dec", "We are hiring
# a junior officer", "নিয়োগ বিজ্ঞপ্তি ২০২৬" are all out. What
# counts on the job side is "you have been offered / selected /
# appointed / your joining date is ..." — language that says the
# user already has the job, not that anyone may apply for it.
# An admission offer ("Admission offer for BSc CSE") is likewise
# out: the contract defines only interview / job / scholarship,
# and an admission offer is none of the three.
#
# THE SCHOLARSHIP-NEWS LINE: a news article that merely MENTIONS
# scholarships is NOT an opportunity — "Government announces a new
# scholarship scheme", "10 students receive scholarships at a
# ceremony", "Scholarship exam results published". The guard: a
# news framing (announces / announced / ঘোষণা / recipients /
# results published / ceremony / reported / ...) with neither an
# apply path (apply now / apply by / apply online / আবেদন করুন /
# application form / ...) nor a user-directed offer ("you" /
# "আপনি") is a mention, not an opportunity. A news-style mail
# that DOES carry an apply path ("... applications open from
# January, apply online at ...") is an opportunity — the user can
# act on it, whoever sent it.
#
# CORRECTED 2026-12-06 (independent verifier found 7 failing
# cases; all fixed — the three items below were DEFECTS, not
# documented limits, and the old "KNOWN LIMITS" text saying so was
# wrong):
#   D1 — An English "recruitment exam" mail IS an interview call
#     (the module's own definition lists "recruitment exam" as a
#     call signal). Feature 6 labels it assignment, so Feature 7
#     re-checks the explicit phrase here, before the label — the
#     same kind of patch as English "viva". A "written test" next
#     to a job-role word counts too; a school written test does not.
#   D2 — A scholarship-application mail saying "submit by ..." IS
#     a scholarship invitation. Feature 6 labels it assignment
#     ("submit by" is a strong assignment signal), so Feature 7
#     re-checks the explicit scholarship offer/invite signal before
#     honouring the assignment guard.
#   D3 — A scholarship-application mail whose only deadline
#     phrasing is "last date" / "আবেদনের শেষ তারিখ" IS a
#     scholarship invitation. Feature 6 labels it bill, so Feature 7
#     re-checks the explicit scholarship signal before honouring
#     the bill guard, the same as D2.
#   D4 — "বিল" is a word, not a substring (Feature 6 corrected
#     rule 3, _BN_BILL_RE): "তহবিল" (fund) and "বিলম্ব" (delay)
#     never make a mail a bill — "ঢাকা বিশ্ববিদ্যালয় মেধা তহবিল"
#     / "আইডিএলসি শিক্ষা তহবিল" / "বুয়েট প্রাক্তনী তহবিল" are
#     scholarship funds, "সাক্ষাৎকার বিলম্বিত হয়েছে" is a delayed
#     interview, "Job offer from শিক্ষা তহবিল" is a job offer.
#     The same fix is in Feature 4's _BILL_WORDS, so a fund mail is
#     not extracted as a bill either. Genuine bills ("বিদ্যুৎ বিল",
#     "বিলের পরিমাণ", "বিল পরিশোধের শেষ তারিখ", "last date") are
#     unaffected and still stay out of opportunities.
#   D5 — The scholarship sentence guard is part-aware (see the
#     scholarship definition above): the subject's last sentence
#     never merges with the body's first, so an admission mail
#     merely mentioning scholarships is out — while a subject that
#     names the scholarship with applications invited in the body
#     is still in.
#
# CORRECTED 2026-12-06, round 2 (independent re-verifier found ONE
# remaining defect after D1–D5: the merged-text job false
# positive): an admission mail was recorded as a job opportunity
# because step 2 ran _same_sentence_has on the merged _opp_text —
# the subject's trailing punctuation is stripped before joining,
# so "Your offer letter is attached" + "Our graduates get jobs at
# top companies" became ONE sentence containing "offer letter"
# and "jobs". The fix mirrors D5 for the job half
# (_job_bare_offer): the role word and the bare offer phrase must
# share a sentence WITHIN one part, or come from the subject +
# another part in either direction — while the builder's "offer
# letter + job context in body" case ("Junior Engineer position
# at ABC Ltd") still works. Part-aware scoping alone does NOT fix
# it: Q3/Q4 pair the bare offer with generic "jobs" inside the
# body's OWN sentence, so the generic words "job" / "jobs",
# "চাকরি", "company" / "companies" and "নিয়োগ" also left the
# bare-offer context list (_JOB_CONTEXT is role words only now).
# A vacancy subject is a circular, so the reverse cross-part
# direction refuses it. Disclosed trade-off: a bare "Offer letter
# from ABC Company" naming no role now returns None.
#
# NOTIFICATIONS (exactly-once): scan_opportunities writes one
# notification per new opportunity through zt_common.notify_user
# (the scan_bills precedent — the shared notifications table, kind
# "zt_opportunity", link "#/v2/zerotouch", ref_token
# "opportunity:<message_id>") and sets zt_opportunities.notified_at
# ONLY when that write returns a real id. A failed write leaves
# notified_at NULL, so the next scan retries the notification
# (the row itself is already recorded, so newly_found stays 0 on
# the retry). No server.py route: like scan_bills, notification
# happens at scan time, and there is no due window, so there is no
# check-due half (unlike Features 2 and 4).
#
# SCAN SEMANTICS (see scan_opportunities): the scan first runs
# scan_organize (best-effort) so the Feature 6 label exists, then
# reads the stored label per mail (falling back to
# classify_organize for any mail the labelling missed). Only mails
# with a type are recorded. Returns {"scanned", "newly_found",
# "notified"}; a second scan of the same mails returns
# newly_found 0, notified 0. The GET route lists RECORDED
# opportunities only: a mail appears after a scan (on-demand POST
# .../opportunities/scan, or the daily zt_mail_scan job, which
# piggybacks the scan — see run_mail_scan). No new scheduled kind.
# ================================================================

OPP_TYPES = ["interview", "job", "scholarship"]

# Interview-CALL signals: a subset of Feature 6's interview
# keywords — the ones that mean "come to an event". Deliberately
# NOT here: "hiring", "recruitment" and bare "নিয়োগ" — those are
# recruitment notices / job circulars (see the header). "পরীক্ষা" /
# "exam" count only because the Feature 6 label is already
# "interview" (a school exam is labelled assignment, never
# interview — Feature 6 corrected rule 1).
_INTERVIEW_CALL_SIGNALS = [
    "interview", "ইন্টারভিউ", "সাক্ষাৎকার", "ভাইভা",
    "call letter", "কল লেটার", "shortlist", "interview schedule",
    "interview invitation", "walk-in", "written test",
    "নিয়োগ পরীক্ষা", "recruitment exam", "পরীক্ষা",
    re.compile(r"\bexam\b", re.IGNORECASE),
]
# A negated interview is not a call ("No interview needed — join
# directly" is a job offer, not an interview call).
_INTERVIEW_NEGATIONS = [
    "no interview", "without interview", "without an interview",
    "no interview needed", "interview not required",
    "interview is not required", "ইন্টারভিউ ছাড়াই",
    "ইন্টারভিউ লাগবে না",
]
# English "viva" (Feature 6 knows only Bengali ভাইভা) + the job
# context that makes it a job interview rather than a university
# viva exam. Short English words use word boundaries so "post"
# does not fire on "postponed".
_VIVA_RE = re.compile(r"\bviva\b", re.IGNORECASE)
_VIVA_JOB_CONTEXT = [
    re.compile(r"\bjob\b", re.IGNORECASE),
    re.compile(r"\bposition\b", re.IGNORECASE),
    re.compile(r"\bpost\b", re.IGNORECASE),
    re.compile(r"\bcompany\b", re.IGNORECASE),
    "recruit", "hiring", "interview", "চাকরি", "নিয়োগ", "পদ",
    "officer", "engineer", "employer",
    re.compile(r"\bhr\b", re.IGNORECASE),
]

# Job-offer phrases that stand on their own (unambiguous job
# language — checked on the text itself, not only through the
# "offer" label, so an appointment letter Feature 6 calls
# "general" still counts). "appointment as" is here too: a
# hospital appointment is an "appointment confirmation", not an
# "appointment as <role>" letter — the known residual risk is
# documented, not silently ignored.
_JOB_OFFER_PHRASES = [
    "job offer", "offer of employment", "employment offer",
    "offered a position", "offered you a position",
    "offer you a position", "offer you the position",
    "offered employment", "offer of appointment",
    "selected for the post", "selected for the position",
    "appointment letter", "appointment as",
    "joining letter", "joining date", "joining instructions",
    "report for duty", "চাকরির অফার", "নিয়োগপত্র", "যোগদান",
]
# A bare offer letter needs a job-ROLE word in the SAME sentence
# (see _job_bare_offer): "offer letter" + "Junior Engineer
# position" is a job offer, but "offer letter" + a bare generic
# "job" / "jobs" / "চাকরি" / "company" / "companies" is not — an
# admission mail's "Our graduates get jobs at top companies" and
# "see the jobs board" are generic mentions, not an offer, and
# they can sit in the SAME sentence as the bare offer phrase
# inside the body's own sentence ("Your offer letter is enclosed
# and our graduates get jobs at top companies"), so part-aware
# sentence scoping ALONE cannot fix them: the generic words had
# to leave this list (round-2 fix, 2026-12-06). "নিয়োগ" is out
# for the same reason (its Bengali mirror, "আমাদের গ্র্যাজুয়েটরা
# নিয়োগ পায়", is just as generic); the appointment-letter
# phrases ("নিয়োগপত্র", "যোগদান", "appointment letter") live in
# _JOB_OFFER_PHRASES and are unaffected. Deliberate trade-off,
# disclosed: a bare "Offer letter from ABC Company" that names
# no role at all now returns None — the role word is the required
# signal. "offer of admission" is deliberately NOT in this list.
_JOB_BARE_OFFER = ["offer letter", "pleased to offer",
                   "delighted to offer", "অফার লেটার"]
# ROLE words only (see the note above): the role / post being
# offered, or the joining act — never the bare generic "job",
# "চাকরি" or "company". "vacancy" stays in this list for the
# within-part check ("offer letter for the Junior Engineer
# vacancy"), but the reverse cross-part direction of
# _job_bare_offer refuses a subject that names a vacancy — a
# vacancy subject is a circular, and an "offer letter" mention in
# its body is about future selected candidates, not an offer to
# the user.
_JOB_CONTEXT = [
    "position", "engineer", "officer", "পদ",
    "joining", "appointment", "vacancy", "role",
    re.compile(r"\bpost\b", re.IGNORECASE),
]
# Circular markers: a subject carrying one of these is a job
# circular, never an offer subject — see _job_bare_offer.
_JOB_CIRCULAR_MARKERS = ["vacancy", "বিজ্ঞপ্তি"]

# Scholarship: the word, the offer phrases, the invitation
# phrases (same-sentence with the word), the news guard and the
# apply-path / user-direction escapes from that guard.
_SCHOLARSHIP_WORDS = ["scholarship", "বৃত্তি"]
_SCHOLARSHIP_OFFER = [
    "scholarship offer", "বৃত্তির অফার",
    "offered a scholarship", "offered you a scholarship",
    "you have been awarded a scholarship",
    "you are awarded a scholarship", "awarded you a scholarship",
    "বৃত্তি পেয়েছেন", "scholarship awarded to you",
]
_SCHOLARSHIP_INVITE = [
    "applications open", "application open", "apply for",
    "call for applications", "applications are invited",
    "scholarship application", "বৃত্তির আবেদন",
    "বৃত্তির জন্য আবেদন", "আবেদন করুন", "apply now", "apply by",
    "apply online", "application deadline", "আবেদনের শেষ তারিখ",
    "you can apply", "আবেদন করতে পারবেন",
    "submit your application", "application form",
]
_SCHOLARSHIP_NEWS = [
    "announces", "announced", "ঘোষণা", "recipients",
    "results published", "ceremony", "reported", "according to",
    "সংবাদ", "honoured", "honored",
    re.compile(r"\bnews\b", re.IGNORECASE),
]
_SCHOLARSHIP_APPLY_PATH = [
    "apply now", "apply by", "apply online", "আবেদন করুন",
    "you can apply", "আবেদন করতে পারবেন", "application form",
    "apply for",
]
_SCHOLARSHIP_YOU = [
    re.compile(r"\byou\b", re.IGNORECASE),
    re.compile(r"\byour\b", re.IGNORECASE),
    "আপনি", "তুমি", "আপনার", "তোমার",
]

_SENTENCE_SPLIT_RE = re.compile(r"[.!?।\n]+")


def _opp_text(subject, body, snippet=""):
    """Subject + body + snippet as one text for the opportunity
    checks. Trailing sentence punctuation is stripped from each
    part before joining, so a subject without a full stop does not
    accidentally split the sentence the body continues (the
    same-sentence checks below depend on that join)."""
    parts = []
    for p in (subject, body, snippet):
        if p:
            parts.append(str(p).strip().rstrip(".!?।").strip())
    return " ".join(parts)


def _same_sentence_has(text, words, phrases):
    """True when one sentence of ``text`` contains a word from
    ``words`` AND a phrase from ``phrases``. The sentence scope is
    what stops a passing mention in another sentence ("Admission
    applications open ... We also offer scholarships ...") from
    counting as an invitation for the first sentence's subject."""
    for sent in _SENTENCE_SPLIT_RE.split(text or ""):
        low = sent.lower()
        if (_organize_match(words, sent, low)
                and _organize_match(phrases, sent, low)):
            return True
    return False


def _has_interview_call(text, low):
    """True when ``text`` carries an interview-call signal and no
    negation ("No interview needed" is not a call). English "viva"
    counts only next to a job context (see the header)."""
    if _organize_match(_INTERVIEW_NEGATIONS, text, low):
        return False
    if _organize_match(_INTERVIEW_CALL_SIGNALS, text, low):
        return True
    return bool(_VIVA_RE.search(text or "")
                and _organize_match(_VIVA_JOB_CONTEXT, text, low))


# Recruitment-exam patch (D1 fix, 2026-12-06): Feature 6 labels an
# English "recruitment exam" mail assignment (its strong "exam"
# signal fires before the interview keywords), so the interview
# half never sees it — but this module's own definition lists
# "recruitment exam" as an interview-CALL signal. Re-check the
# explicit phrase here, before the Feature 6 label (the same kind
# of patch as English "viva"). A "written test" counts too, but
# only next to a job-role word — a school written test has none.
# Bare "post" is deliberately NOT in the job words: "Post your
# answers" (the verb) must never turn a school test into a call;
# "for the post" / "post of" cover the role sense.
_RECRUITMENT_EXAM_PHRASES = ["recruitment exam", "নিয়োগ পরীক্ষা"]
_WRITTEN_TEST_JOB_WORDS = [
    "officer", "engineer", "position", "job", "company", "recruit",
    "hiring", "employer", "vacancy", "lecturer", "manager",
    "assistant", "executive", "চাকরি", "নিয়োগ", "পদ",
    "for the post", "post of",
]


def _has_recruitment_exam_call(text, low):
    """True when ``text`` carries an explicit recruitment-exam call:
    the phrase "recruitment exam" / "নিয়োগ পরীক্ষা", or a "written
    test" next to a job-role word. Negated interviews are not calls
    (the _has_interview_call gate)."""
    if not _has_interview_call(text, low):
        return False
    if _organize_match(_RECRUITMENT_EXAM_PHRASES, text, low):
        return True
    return ("written test" in low
            and _organize_match(_WRITTEN_TEST_JOB_WORDS, text, low))


def _scholarship_news_only(text, low):
    """True when the mail frames scholarships as news (announces /
    recipients / results / ceremony ...) with neither an apply path
    nor a user-directed offer — a mention, not an opportunity."""
    if not _organize_match(_SCHOLARSHIP_NEWS, text, low):
        return False
    if _organize_match(_SCHOLARSHIP_APPLY_PATH, text, low):
        return False
    return not _organize_match(_SCHOLARSHIP_YOU, text, low)


def _scholarship_invited(subject, body, snippet=""):
    """True when the mail invites the user to apply for a
    scholarship — part-aware (D5 fix, 2026-12-06): either a
    scholarship word and an invitation phrase share one sentence
    WITHIN a single part (subject / body / snippet), or the subject
    names the scholarship and another part invites applications.
    The subject's last sentence never merges with the body's first,
    so "Admission applications open for 2027" + "We also offer
    scholarships ..." is NOT an invitation (the "applications open"
    there belongs to admission, and the body merely mentions
    scholarships), while "Full-funded scholarship ..." /
    "applications open" and "You are eligible for a scholarship" /
    "submit your application" still are — the subject names the
    topic and the body carries the invitation. A blanket join with
    a sentence terminator was NOT used: the builder's "offer letter
    + job context in body" and the news-with-apply-path cases rely
    on the subject naming the topic while another part carries the
    operative phrase, so the boundary is enforced here, in the
    invite check, not in the shared text join (_opp_text)."""
    for part in (subject, body, snippet):
        if part and _same_sentence_has(part, _SCHOLARSHIP_WORDS,
                                       _SCHOLARSHIP_INVITE):
            return True
    subj = subject or ""
    if _organize_match(_SCHOLARSHIP_WORDS, subj, subj.lower()):
        for part in (body, snippet):
            if part and _organize_match(_SCHOLARSHIP_INVITE, part,
                                       part.lower()):
                return True
    return False


def _job_bare_offer(subject, body, snippet=""):
    """True when a bare offer phrase ("offer letter" / "pleased to
    offer" / "delighted to offer" / "অফার লেটার") is tied to a job
    by a ROLE word — part-aware (round-2 fix, 2026-12-06), the same
    shape as _scholarship_invited: either the role word and the
    bare offer phrase share one sentence WITHIN a single part
    (subject / body / snippet), or the subject names the offer and
    another part carries the role word ("Your offer letter is
    attached" / "Junior Engineer position at ABC Ltd"), or the
    subject names the role and another part carries the offer
    phrase ("Junior Engineer position" / "Your offer letter is
    attached"). The subject's last sentence never merges with the
    body's first, so an admission mail's "offer letter" subject
    plus a "jobs" mention in the body is NOT a job offer — and
    neither is a body whose own sentence pairs the two ("Your
    offer letter is enclosed and our graduates get jobs at top
    companies"): the bare generic words "job" / "jobs", "চাকরি"
    and "company" / "companies" are not in _JOB_CONTEXT at all,
    so they can never be the tie (see the list's note). The
    reverse direction refuses a subject that names a vacancy: a
    vacancy subject is a circular, and an "offer letter" mention
    in its body ("Selected candidates will receive an offer
    letter") is about future selected candidates, not an offer to
    the user. Unambiguous offer phrases ("job offer", "appointment
    letter", "নিয়োগপত্র", ...) do NOT go through here — they are
    checked separately in _classify_opportunity step 2."""
    for part in (subject, body, snippet):
        if part and _same_sentence_has(part, _JOB_CONTEXT,
                                       _JOB_BARE_OFFER):
            return True
    subj = subject or ""
    subj_low = subj.lower()
    if _organize_match(_JOB_BARE_OFFER, subj, subj_low):
        for part in (body, snippet):
            if part and _organize_match(_JOB_CONTEXT, part,
                                       part.lower()):
                return True
    if _organize_match(_JOB_CONTEXT, subj, subj_low):
        if not any(m in subj_low for m in _JOB_CIRCULAR_MARKERS):
            for part in (body, snippet):
                if part and _organize_match(_JOB_BARE_OFFER, part,
                                           part.lower()):
                    return True
    return False


def _classify_opportunity(subject, body, snippet="", sender="",
                          label=None):
    """Classify one mail into exactly one of "interview" / "job" /
    "scholarship" / None. Precedence interview > job > scholarship.
    The Feature 6 label (classify_organize) is the input for the
    interview half and a guard for the job half (a mail Feature 6
    labelled assignment or bill never becomes a job opportunity);
    the scholarship half re-checks its explicit offer / invitation
    signal BEFORE honouring that guard (CORRECTED 2026-12-06 — a
    scholarship mail saying "submit by ..." is labelled assignment
    and one saying "last date" / "আবেদনের শেষ তারিখ" is labelled
    bill, but both are genuine invitations). Two Feature 6 gaps are
    patched inside this function, not in the classifier: English
    "viva" next to a job context, and an explicit recruitment-exam
    call ("recruitment exam" phrase, or a "written test" next to a
    job-role word). The job and scholarship halves also read the
    mail's own words, because Feature 6 deliberately labels plain
    appointment letters and plain scholarship invitations
    "general" — and those are still concrete opportunities (see the
    FEATURE 7 header for the full definition and both boundary
    lines). ``label`` is a test/scan seam: pass a pre-read Feature 6
    label to skip re-classifying (scan_opportunities does this);
    None computes it. Deterministic, local BN+EN keywords; never a
    remote call, never invented. Returns None for anything that is
    not a concrete opportunity — the honest fallback."""
    text = _opp_text(subject, body, snippet)
    low = text.lower()
    if label is None:
        label = classify_organize(subject, body, snippet, sender)
    # 0. Recruitment-exam patch (D1): an explicit recruitment-exam
    #    call counts as an interview whatever Feature 6 labelled the
    #    mail — Feature 6 calls an English "recruitment exam"
    #    assignment, but the definition lists it as a call signal.
    if _has_recruitment_exam_call(text, low):
        return "interview"
    # 1. interview: Feature 6 interview label + a call signal, or
    #    an English viva next to a job context (the Feature 6 gap:
    #    it knows Bengali ভাইভা, not English "viva").
    if label == "interview":
        if _has_interview_call(text, low):
            return "interview"
    elif _VIVA_RE.search(text) and _organize_match(
            _VIVA_JOB_CONTEXT, text, low):
        return "interview"
    # 2. job: a personal offer / selection / appointment. A mail
    #    Feature 6 labelled assignment or bill never becomes a job
    #    opportunity — Feature 6 precedence is respected.
    if label not in ("assignment", "bill"):
        if _organize_match(_JOB_OFFER_PHRASES, text, low):
            return "job"
        if _job_bare_offer(subject, body, snippet):
            return "job"
    # 3. scholarship: an offer to the user, or an invitation to
    #    apply (see _scholarship_invited for the part-aware sentence
    #    scope), unless it is only news about scholarships. The
    #    explicit signal is re-checked BEFORE the Feature 6
    #    assignment/bill guard (D2/D3): a scholarship invitation
    #    that Feature 6 labelled assignment ("submit by ...") or
    #    bill ("last date" / "আবেদনের শেষ তারিখ") is still a
    #    scholarship. A mail with only a passing mention has no
    #    offer/invite signal, so the guard's absence changes
    #    nothing for it.
    if _organize_match(_SCHOLARSHIP_WORDS, text, low):
        if _organize_match(_SCHOLARSHIP_OFFER, text, low):
            if not _scholarship_news_only(text, low):
                return "scholarship"
        elif _scholarship_invited(subject, body, snippet):
            if not _scholarship_news_only(text, low):
                return "scholarship"
    return None


_OPP_TITLE_PREFIX = {
    "interview": {"en": "Interview call", "bn": "ইন্টারভিউ"},
    "job": {"en": "Job offer", "bn": "চাকরির অফার"},
    "scholarship": {"en": "Scholarship", "bn": "বৃত্তি"},
}


def scan_opportunities(conn, user):
    """Scan this user's mail for opportunities and store any new
    ones in zt_opportunities, notifying once per new opportunity.
    Reads email_messages by plain SQL only (never imports
    email_connect). Runs scan_organize first (best-effort) so the
    Feature 6 label exists, then reads the stored label per mail,
    falling back to classify_organize for any mail the labelling
    missed. A mail already recorded keeps its first type (INSERT OR
    IGNORE + never re-derived). Notification: one
    zt_common.notify_user row per opportunity (kind
    "zt_opportunity", link "#/v2/zerotouch", ref_token
    "opportunity:<message_id>"); notified_at is set ONLY when the
    notification write returns a real id — a failed write leaves
    it NULL, so the next scan retries the notification without
    counting the mail as newly found again. Returns {"scanned": n,
    "newly_found": n, "notified": n} where scanned is the number of
    mail rows read for this user. Returns zeros when the
    email_messages table does not exist."""
    user_id = _user_id(user)
    lang = _lang(user)
    _ensure_tables(conn)
    if not _table_exists(conn, "email_messages"):
        return {"scanned": 0, "newly_found": 0, "notified": 0}
    try:
        scan_organize(conn, user)
    except Exception:
        pass
    try:
        label_rows = conn.execute(
            "SELECT source_message_id, category FROM zt_mail_labels "
            "WHERE user_id=?",
            (user_id,)).fetchall()
        labels = {dict(r)["source_message_id"]: dict(r)["category"]
                  for r in label_rows}
    except Exception:
        labels = {}
    try:
        rows = conn.execute(
            "SELECT id, sender, subject, snippet, body, received_at "
            "FROM email_messages WHERE user_id=? "
            "ORDER BY received_at DESC, id DESC",
            (user_id,)).fetchall()
    except Exception:
        return {"scanned": 0, "newly_found": 0, "notified": 0}
    scanned = len(rows)
    newly_found = 0
    notified = 0
    for row in rows:
        d = dict(row)
        mid = d.get("id")
        label = labels.get(mid)
        if label is None:
            label = classify_organize(d.get("subject"), d.get("body"),
                                      d.get("snippet") or "",
                                      d.get("sender") or "")
        opp_type = _classify_opportunity(d.get("subject"), d.get("body"),
                                         d.get("snippet") or "",
                                         d.get("sender") or "",
                                         label=label)
        if opp_type is None:
            continue
        title = ((d.get("subject") or "").strip()[:200]
                 or "(no subject)")
        try:
            cur = conn.execute(
                "INSERT OR IGNORE INTO zt_opportunities "
                "(user_id, source_message_id, opp_type, title) "
                "VALUES (?, ?, ?, ?)",
                (user_id, mid, opp_type, title))
            if cur.rowcount:
                newly_found += cur.rowcount
        except Exception:
            continue
        # Notify once: only when notified_at is still NULL.
        try:
            nrow = conn.execute(
                "SELECT notified_at FROM zt_opportunities WHERE user_id=? "
                "AND source_message_id=?",
                (user_id, mid)).fetchone()
        except Exception:
            continue
        if nrow is None or dict(nrow).get("notified_at"):
            continue
        prefix = _OPP_TITLE_PREFIX[opp_type][lang]
        ntitle = "%s: %s" % (prefix, title)
        sender = (d.get("sender") or "").strip()
        snippet = (d.get("snippet") or "").strip()
        if sender and snippet:
            nbody = "%s — %s" % (sender, snippet[:160])
        else:
            nbody = sender or snippet[:160] or title
        try:
            nid = zt_common.notify_user(
                conn, user_id, "zt_opportunity", ntitle, nbody,
                "#/v2/zerotouch",
                ref_token="opportunity:%s" % mid,
                ref_message_id=mid)
        except Exception:
            nid = None
        if nid is None:
            # Failed write: notified_at stays NULL, so the next scan
            # retries the notification instead of losing it.
            continue
        try:
            conn.execute(
                "UPDATE zt_opportunities SET notified_at="
                "datetime('now') WHERE user_id=? "
                "AND source_message_id=?",
                (user_id, mid))
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            continue
        notified += 1
    try:
        conn.commit()
    except Exception:
        pass
    return {"scanned": scanned, "newly_found": newly_found,
            "notified": notified}


def _opportunities_page(conn, user_id, opp_type, limit, offset):
    """(counts, total, items) for the GET opportunities route.
    ``counts`` counts ALL of the user's recorded opportunities per
    type (all three keys, zeros included), computed from the same
    opportunities+mail join as the page so counts and items can
    never disagree; ``total`` is the filtered count before
    limit/offset; ``items`` are newest first. Returns zeros/empty
    when the tables do not exist yet."""
    counts = {t: 0 for t in OPP_TYPES}
    if (not _table_exists(conn, "zt_opportunities")
            or not _table_exists(conn, "email_messages")):
        return counts, 0, []
    join = ("FROM zt_opportunities zo JOIN email_messages em "
            "ON em.id = zo.source_message_id WHERE zo.user_id=?")
    try:
        for row in conn.execute(
                "SELECT zo.opp_type AS opp_type, COUNT(*) AS c " + join +
                " GROUP BY zo.opp_type",
                (user_id,)).fetchall():
            d = dict(row)
            if d.get("opp_type") in counts:
                counts[d["opp_type"]] = d["c"]
    except Exception:
        return counts, 0, []
    filtered = opp_type != "all"
    params = [user_id]
    where = join
    if filtered:
        where += " AND zo.opp_type=?"
        params.append(opp_type)
    try:
        total = conn.execute(
            "SELECT COUNT(*) AS c " + where, params).fetchone()["c"]
    except Exception:
        return counts, 0, []
    try:
        rows = conn.execute(
            "SELECT em.id AS message_id, em.subject AS subject, "
            "em.sender AS sender, em.received_at AS received_at, "
            "em.snippet AS snippet, zo.opp_type AS opp_type " + where +
            " ORDER BY em.received_at DESC, em.id DESC "
            "LIMIT ? OFFSET ?",
            params + [limit, offset]).fetchall()
    except Exception:
        return counts, total, []
    items = [{"message_id": d["message_id"],
              "subject": d.get("subject") or "",
              "sender": d.get("sender") or "",
              "received_at": d.get("received_at") or "",
              "type": d.get("opp_type") or "",
              "snippet": d.get("snippet") or ""}
             for d in (dict(r) for r in rows)]
    return counts, total, items


# ---------------------------------------------------------------- FEATURE 7 routes

def get_opportunities(h, user, body, query, params):
    """GET /api/v2/zerotouch-mail/opportunities?type=<all|interview|
    scholarship|job>&limit=N&offset=M.
    Returns {"ok": True, "opportunities": {"counts": {interview,
    job, scholarship}, "total": <filtered count before limit/
    offset>, "items": [{message_id, subject, sender, received_at,
    type, snippet}]}} — items newest first; type=all (default)
    returns all recorded opportunities. Only RECORDED
    opportunities are listed: a mail appears after a scan (POST
    .../opportunities/scan, or the daily zt_mail_scan job).
    limit defaults to 50, max 200; invalid type / limit / offset
    -> 400; no signed-in user -> 401."""
    denied = _require_user(user)
    if denied is not None:
        return denied
    conn = db.get_conn()
    try:
        opp_type = (_q1(query, "type") or "all").strip().lower()
        if opp_type not in OPP_TYPES + ["all"]:
            return err("type must be one of interview, scholarship, "
                       "job, all", 400)
        try:
            limit = clean_int(_q1(query, "limit"), name="limit",
                              minimum=1, maximum=200, default=50)
            offset = clean_int(_q1(query, "offset"), name="offset",
                               minimum=0, default=0)
        except ValueError as e:
            return err(str(e), 400)
        _ensure_tables(conn)
        counts, total, items = _opportunities_page(conn, user["id"],
                                                   opp_type, limit,
                                                   offset)
        ensure_zt_mail_jobs(conn, user)
        return ok({"opportunities": {"counts": counts, "total": total,
                                     "items": items}})
    finally:
        conn.close()


def scan_opportunities_route(h, user, body, query, params):
    """POST /api/v2/zerotouch-mail/opportunities/scan.
    Scans this user's mail for opportunities, records any new
    ones, notifies once per new opportunity (kind
    "zt_opportunity"), and returns {"ok": True, "scanned": n,
    "newly_found": n, "notified": n} — a second scan of the same
    mails returns newly_found 0, notified 0. No signed-in user
    -> 401."""
    denied = _require_user(user)
    if denied is not None:
        return denied
    conn = db.get_conn()
    try:
        result = scan_opportunities(conn, user)
        ensure_zt_mail_jobs(conn, user)
        return ok({"scanned": result["scanned"],
                   "newly_found": result["newly_found"],
                   "notified": result["notified"]})
    finally:
        conn.close()
