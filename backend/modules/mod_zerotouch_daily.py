"""Zero-touch Daily — FEATURE 1: morning briefing (ENGINE ONLY).

Composes one daily briefing from real sources only — never invents
deadlines, mail, weather or news:

- Deadlines: v1 ``reminders`` (not done) + ``stu_exams`` (+ ``zt_deadlines``
  if a later feature has created it — its absence is tolerated).
- Urgent mail: unread rows in ``email_messages`` (read by plain SQL —
  ``email_connect`` is never imported), triaged by local BN+EN keyword
  lists into assignment / bill / interview / offer.
- Weather: Dhaka, live Open-Meteo via a lazy ``mod_weather`` import,
  falling back to ``zt_common.fetch_openmeteo_daily``. ``None`` when
  both fail — the UI says so honestly, never a faked forecast.
- News: RSS via ``zt_common.fetch_rss_items`` from the feeds verified
  live on 2026-12-06 (Prothom Alo + BBC Bangla; Daily Star's
  /feed, /rss.xml and /rss all returned 404, so it is NOT used).

Stdlib only, zero cost. Nothing here sends, pays, posts or deletes:
the only outward write is one deduplicated ``notifications`` row
(kind ``zt_briefing``) via ``zt_common.notify_user``.

Routes (the UI worker codes against these):
- GET  /api/v2/zerotouch-daily/briefing[?date=YYYY-MM-DD]
- POST /api/v2/zerotouch-daily/briefing/refresh
Scheduled action: ``zt_morning_briefing`` (daily 07:00 Dhaka).

FEATURE 2: deadline watcher (ENGINE ONLY).
- ``list_deadlines`` aggregates deadlines live from reminders (not
  done), stu_exams, the ``zt_deadlines`` mail cache and fin_bills
  (unpaid, if the table exists) into overdue / today / soon (+1..+7d)
  / later (>+7d) buckets. Reminders and exams are read live and never
  copied into ``zt_deadlines``; only mail-extracted deadlines are
  cached there.
- ``_extract_mail_deadlines`` scans ``email_messages`` (read AND
  unread — a deadline matters even after the mail was read), triages
  with the same ``classify_mail`` as Feature 1, and extracts a due
  date from the mail's own words (EN via ``_common.extract_due_date``
  plus Bengali month names / Bengali digits / আগামীকাল / পরশু).
  A mail with no parseable date adds nothing — a date is never
  guessed. ``INSERT OR IGNORE`` + the UNIQUE(user, source, ref_id,
  due_date) key make rescans idempotent.
- Deadline warnings (via POST /api/deadlines/check-due + the
  frontend poll, NOT a scheduled kind) warn once per deadline per
  window (due in exactly 3 days, exactly 1 day) via the shared
  due-checker mechanism: POST /api/deadlines/check-due calls
  which writes kind ``deadline_due`` rows via the server's
  _create_notification (injected as a callable — the module never
  imports server.py) and records the warning in
  ``zt_deadline_notices`` so it NEVER fires twice — even after the
  user reads (or the notification is deleted from) the
  notification feed. There is NO scheduled kind for this any more:
  the check endpoint + the frontend 30s poll IS the mechanism
  (reminders have no scheduled kind either; a scheduled kind
  would be a second due-checker). Overdue deadlines are NOT
  notified here: they show in the list, and at-due firing belongs
  to the shared due-checker (another coordinator owns that
  mechanism).

FEATURE 3: auto study plan (ENGINE ONLY).
- ``build_plan`` proposes a study plan built ONLY from the user's
  real deadlines (``list_deadlines``) — no topic, date or minute is
  ever invented. Per-deadline total study budgets are transparent
  defaults, NOT measured study times: exam 180 min, reminder 120,
  mail 120, bill 60. Each budget spreads evenly across the days
  from today to the due date (whole minutes, remainder on the last
  day); due-today takes its whole budget today; each overdue
  deadline gets ONE 60-minute "Catch up: ..." session today.
  A day is capped at the user's minutes_per_day setting (default
  120, stored in ``zt_study_settings``); overflow is pushed to the
  next day with room BEFORE that session's deadline, and only stays
  on the deadline day itself when no earlier day has room — the API
  returns per-day totals so the UI can show an overload honestly.
  Rebuilding preserves done=1 rows (matched by (plan_date,
  deadline_key), minutes kept) and past-date rows, deletes future
  undone rows and regenerates them.
- Scheduled action ``zt_study_replan`` (daily 07:10 Dhaka) rebuilds
  and notifies once (kind ``zt_study``) only when the rebuild
  changed the plan AND a new deadline_key appeared since the last
  stored plan. ``scan_deadlines`` also rebuilds the plan when a mail
  scan adds > 0 new deadlines — the "re-plans itself when a new
  assignment arrives" behaviour.

FEATURE 8: weather alerts (ENGINE ONLY).
- One evening-before notification when rain is coming tomorrow.
  RAIN RULE (single explicit rule — this is the whole decision):
  tomorrow's Open-Meteo daily precipitation_probability_max >= 50%
  OR precipitation_sum > 0.5 mm. The 50% bar means "at least as
  likely as not"; the 0.5 mm bar catches a low-probability but
  non-trivial fall (a drizzle the probability field under-rates),
  while <= 0.5 mm of trace rain is not worth an evening ping.
  Probability reported = precipitation_probability_max (int 0-100);
  expected_mm = precipitation_sum. If the API returns no
  probability field, probability is null and the sum rule alone
  decides; if it returns no sum field, the probability rule alone
  decides. If NEITHER field is readable for tomorrow, the check
  FAILS (never a "no rain" guess from missing data).
- LOCATION: exactly the briefing's location — Dhaka (23.81, 90.41).
  The briefing (``_get_weather``) uses these fixed Dhaka coordinates
  and reads no per-user location setting, so the alert uses the same
  fixed coordinates through the same shared fetcher
  (``zt_common.fetch_openmeteo_daily``). Never a different city, and
  no second weather fetcher exists in this module.
- FETCH: ``zt_common.fetch_openmeteo_daily(DHAKA_LAT, DHAKA_LON,
  days=2)``; tomorrow is located by its date string in
  daily["time"]. A fetch failure, a missing tomorrow row, or an
  unassessable daily dict is a FAILURE: GET returns 502 "weather
  unavailable" and POST /check returns the same; nothing is
  recorded and nothing is notified — a forecast is never invented.
- EXACTLY-ONCE: ``zt_weather_notices`` (UNIQUE(user_id, date)) is
  the durable guard — checked before notifying, inserted only after
  a successful notify, so a retry the same evening (or after the
  notification was read or deleted) never notifies twice. The
  notification itself is also written via ``zt_common.notify_user``
  with ref_token ``weather:<tomorrow>``, whose unread kind+ref
  dedup is the second layer. A failed notify writes no notice row,
  so the next run retries.
- LAST CHECK: ``zt_weather_checks`` (UNIQUE(user_id, date)) records
  every successful check (will_rain, probability, expected_mm,
  checked_at in Dhaka ISO time); GET reports the stored checked_at
  (null when no check has ever succeeded).
- Scheduled action ``zt_weather_evening`` (daily 20:00 Dhaka =
  14:00 UTC) runs the same check-and-notify as POST .../check.

Routes (the UI worker codes against these):
- GET  /api/v2/zerotouch-daily/weather-alert
- POST /api/v2/zerotouch-daily/weather-alert/check
Scheduled action: ``zt_weather_evening`` (daily 20:00 Dhaka).

FEATURE 9: news digest + birthday reminders (ENGINE ONLY).
- News digest: live RSS via the SAME shared fetcher the briefing
  uses (``zt_common.fetch_rss_items``) from the SAME two feeds —
  Prothom Alo (https://www.prothomalo.com/feed) + BBC Bangla
  (https://www.bbc.com/bengali/index.xml) — re-verified live
  2026-12-06 (Prothom Alo 37 items, newest 06 Dec 2026 03:45 UTC;
  BBC Bangla 13 items, newest 06 Dec 2026 03:55 UTC). Daily Star
  is NOT a source: /feed still returns 404 (re-checked 2026-12-06,
  twice), /rss is 404, and /rss.xml returns a truncated stream
  (IncompleteRead, twice) that never parses — so it is excluded,
  never silently swapped in. Items are deduped by link, newest
  first by pubDate (undated items after the dated ones), up to 10
  per feed / 20 total. The ``date`` query param only LABELS the
  digest (RSS has no archive — the items are always the latest
  live ones); an invalid date is a 400. When EVERY feed fails (or
  contributes nothing) the route returns 502 "news unavailable"
  and the scheduled run notifies nothing — a headline is never
  invented. When only some feeds fail, the working ones are
  returned and only those are listed in ``sources``.
  The digest is computed LIVE every time — there is NO
  ``zt_news_digest`` cache table. The scheduled run's exactly-once
  layer is the ``notify_user`` unread ref_token dedup
  (``news:<date>``), the same layer the morning briefing relies on,
  plus a direct pre-check for a still-unread ``zt_news`` row with
  that ref_token so a same-day re-run reports ``notified`` False
  instead of counting the dedup hit as a fresh notification. If
  the first notification was read or deleted, a same-day manual
  re-run notifies once more — the same limit the briefing has.
- Birthdays: stored in ``zt_birthdays`` (user_id, name, month, day,
  year NULL when unknown). Birthdays come ONLY from Shuvro's own
  input — the feature shows an honest empty state until he adds
  some, and NEVER invents one. Name is trimmed, non-empty, max 100
  chars; month 1-12; day must be valid for the month (Feb 29 is
  allowed — it is a real date); year, when given, must be
  1900-current year. Duplicates (same user, same name
  case-insensitive, same month+day) are a 400 "birthday already
  exists" — enforced in code with LOWER(name), because SQLite
  UNIQUE on TEXT is case-sensitive. ``next_date`` is the next
  occurrence of the month/day on or after today; a Feb 29 birthday
  is observed on 28 Feb in non-leap years, so it never vanishes
  for a whole year. ``upcoming`` = next birthday within 30 days
  (days_until 0..30), sorted by days_until; ``all`` = every
  birthday, sorted by name.
- Birthday reminders: the scheduled watch notifies for birthdays
  7 days away (window ``7d``), 1 day away (``1d``) and TODAY
  (window ``today``) — one notification each, kind ``zt_birthday``,
  ref_token ``birthday:<id>:<next_date>:<window>``. Exactly-once
  per (birthday, next_date, window): ``zt_birthday_notices``
  UNIQUE(user_id, birthday_id, next_date, window) is checked
  before notifying and inserted only after a successful notify; a
  failed notify writes no row, so the next run retries. The
  notification dedup in ``notify_user`` is the second layer.

Routes (the UI worker codes against these):
- GET    /api/v2/zerotouch-daily/news[?date=YYYY-MM-DD]
- GET    /api/v2/zerotouch-daily/birthdays
- POST   /api/v2/zerotouch-daily/birthdays
- DELETE /api/v2/zerotouch-daily/birthdays/{id}
Scheduled actions: ``zt_news_digest`` (daily 07:20 Dhaka =
01:20 UTC) and ``zt_birthday_watch`` (daily 07:25 Dhaka =
01:25 UTC).
"""
import json
import re
from datetime import date as _date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import db
from modules._common import (clean_date, clean_int, err, ok, schedule_job,
                             SCHEDULER_JOBS_DDL, extract_due_date)
from modules import zt_common

META = {
    "slug": "zerotouch-daily",
    "title_bn": "স্বয়ংক্রিয় দৈনিক",
    "title_en": "Zero-touch Daily",
    "group_bn": "অটোমেশন",
    "group_en": "Automation",
    "icon": "✦",
    "features": [],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS zt_briefings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        date TEXT NOT NULL,
        payload TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, date)
    )""",
    # FEATURE 2: cache of MAIL-extracted deadlines only. Reminders and
    # exams are read live by list_deadlines and never copied here.
    # source is 'mail'; ref_id is the email_messages row id.
    """CREATE TABLE IF NOT EXISTS zt_deadlines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        due_date TEXT NOT NULL,
        source TEXT NOT NULL,
        ref_id INTEGER,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, source, ref_id, due_date)
    )""",
    # FEATURE 2: one row per deadline per warning window. The UNIQUE
    # key is the permanent dedup: a warning never fires twice for the
    # same (deadline, window), even after the notification is read.
    """CREATE TABLE IF NOT EXISTS zt_deadline_notices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        deadline_key TEXT NOT NULL,
        window TEXT NOT NULL,
        notified_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, deadline_key, window)
    )""",
    # FEATURE 3: one study session per deadline per day. The UNIQUE
    # key is what a rebuild matches done rows by: (user, plan_date,
    # deadline_key). topic is always the deadline's own title (or
    # "Catch up: <title>" for overdue) — never invented. source is
    # the deadline source (exam / reminder / mail / bill).
    """CREATE TABLE IF NOT EXISTS zt_study_plan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        plan_date TEXT NOT NULL,
        topic TEXT NOT NULL,
        minutes INTEGER NOT NULL,
        deadline_key TEXT NOT NULL,
        source TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, plan_date, deadline_key)
    )""",
    # FEATURE 3: per-user daily study cap. One row per user, created
    # lazily with the 120-minute default when first read.
    """CREATE TABLE IF NOT EXISTS zt_study_settings (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        minutes_per_day INTEGER NOT NULL DEFAULT 120
    )""",
    # FEATURE 8: one row per user per forecast date for every
    # SUCCESSFUL weather check (will_rain 0/1, probability 0-100 or
    # NULL, expected_mm or NULL, checked_at Dhaka ISO time). The
    # UNIQUE key makes a re-check the same evening replace the row,
    # never duplicate it. GET reports the stored checked_at.
    """CREATE TABLE IF NOT EXISTS zt_weather_checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        date TEXT NOT NULL,
        will_rain INTEGER NOT NULL DEFAULT 0,
        probability INTEGER,
        expected_mm REAL,
        checked_at TEXT NOT NULL,
        UNIQUE(user_id, date)
    )""",
    # FEATURE 8: the durable exactly-once guard for weather
    # notifications — one row per (user, forecast date), written only
    # AFTER a successful notify. Survives the notification being
    # read or deleted (unlike the notify_user unread-ref dedup,
    # which is only the second layer).
    """CREATE TABLE IF NOT EXISTS zt_weather_notices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        date TEXT NOT NULL,
        notified_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, date)
    )""",
    # FEATURE 9: birthdays, entered ONLY by the user (Shuvro).
    # year is NULL when he does not give one. The UNIQUE key is
    # case-sensitive on TEXT in SQLite, so the case-insensitive
    # duplicate rule (same user, same name, same month+day) is
    # enforced in code (add_birthday, LOWER(name)) — the key is a
    # backstop, not the rule.
    """CREATE TABLE IF NOT EXISTS zt_birthdays (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        month INTEGER NOT NULL,
        day INTEGER NOT NULL,
        year INTEGER,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, name, month, day)
    )""",
    # FEATURE 9: the durable exactly-once guard for birthday
    # reminders — one row per (user, birthday, next_date, window),
    # written only AFTER a successful notify. A failed notify
    # writes no row, so the next run retries. There is NO
    # zt_news_digest table: the digest is computed live every time
    # (see the module docstring), so nothing is cached per date.
    """CREATE TABLE IF NOT EXISTS zt_birthday_notices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        birthday_id INTEGER NOT NULL,
        next_date TEXT NOT NULL,
        window TEXT NOT NULL,
        notified_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, birthday_id, next_date, window)
    )""",
]

ROUTES = [
    ("GET", "/api/v2/zerotouch-daily/briefing", "get_briefing"),
    ("POST", "/api/v2/zerotouch-daily/briefing/refresh", "refresh_briefing"),
    ("GET", "/api/v2/zerotouch-daily/deadlines", "get_deadlines"),
    ("POST", "/api/v2/zerotouch-daily/deadlines/scan", "scan_deadlines"),
    ("GET", "/api/v2/zerotouch-daily/plan", "get_plan"),
    ("POST", "/api/v2/zerotouch-daily/plan/rebuild", "rebuild_plan"),
    ("POST", "/api/v2/zerotouch-daily/plan/done", "mark_plan_done"),
    ("GET", "/api/v2/zerotouch-daily/weather-alert", "get_weather_alert"),
    ("POST", "/api/v2/zerotouch-daily/weather-alert/check",
     "check_weather_alert_route"),
    ("GET", "/api/v2/zerotouch-daily/news", "get_news_digest"),
    ("GET", "/api/v2/zerotouch-daily/birthdays", "get_birthdays"),
    ("POST", "/api/v2/zerotouch-daily/birthdays", "add_birthday_route"),
    ("DELETE", "/api/v2/zerotouch-daily/birthdays/{id}",
     "delete_birthday_route"),
]

SCHEDULED_ACTIONS = {"zt_morning_briefing": None,
                     "zt_study_replan": None,
                     "zt_weather_evening": None,
                     "zt_news_digest": None,
                     "zt_birthday_watch": None}  # filled below
# NOTE (2026-12-06 integration): zt_deadline_watch was REMOVED from
# the scheduled kinds — the deadline watcher now fires through POST
# /api/deadlines/check-due + the frontend poll (see
# check_deadline_warnings). ensure_zt_jobs deletes any leftover
# zt_deadline_watch job rows so no orphaned job fails as unknown kind.

__all__ = ["compose_briefing", "get_briefing", "refresh_briefing",
           "run_morning_briefing", "ensure_zt_jobs", "classify_mail",
           "store_briefing", "load_briefing",
           "list_deadlines", "get_deadlines", "scan_deadlines",
           "_extract_mail_deadlines", "check_deadline_warnings",
           "build_plan", "load_study_plan", "get_plan", "rebuild_plan",
           "mark_plan_done", "run_study_replan",
           "check_weather_alert", "run_weather_evening",
           "get_weather_alert", "check_weather_alert_route",
           "_assess_tomorrow_rain", "_tomorrow_str",
           "_fetch_news_digest", "list_birthdays", "add_birthday",
           "delete_birthday", "_next_birthday_date",
           "run_news_digest", "run_birthday_watch",
           "get_news_digest", "get_birthdays", "add_birthday_route",
           "delete_birthday_route"]

# ---------------------------------------------------------------- constants

DHAKA_TZ = timezone(timedelta(hours=6))
DHAKA_LAT, DHAKA_LON = 23.81, 90.41
SOON_DAYS = 7
MAX_URGENT_MAILS = 5
MAX_NEWS = 5

# RSS feeds verified live 2026-12-06 (see module docstring):
# Prothom Alo + BBC Bangla return items. Daily Star /feed, /rss.xml
# and /rss all 404 — NOT included, never silently swapped in.
NEWS_FEEDS = [
    "https://www.prothomalo.com/feed",
    "https://www.bbc.com/bengali/index.xml",
]

# Display names for the feeds above, in the same order. Daily Star
# is NOT here: re-checked live 2026-12-06 — /feed still 404, /rss
# 404, /rss.xml a truncated stream (IncompleteRead, twice).
NEWS_SOURCE_NAMES = {
    "https://www.prothomalo.com/feed": "Prothom Alo",
    "https://www.bbc.com/bengali/index.xml": "BBC Bangla",
}

# News digest cap: the shared fetcher returns at most 10 items per
# feed, so the digest holds at most 20 items, newest first.
MAX_NEWS_DIGEST = 20
_NEWS_DIGEST_LINK = "#/v2/zerotouch"
_BIRTHDAY_LINK = "#/v2/zerotouch"
# Birthday reminder windows: days_until -> window name. Only these
# three fire; a birthday 2, 3 or 8+ days away gets no notification.
_BIRTHDAY_WINDOWS = {0: "today", 1: "1d", 7: "7d"}

# --- local mail triage (BN+EN keywords; own lists, no email_connect) ---
# Order matters: "job offer" must land in interview, not offer, so
# interview is checked before offer; assignment before bill so an
# "assignment fee" mail is an assignment, not a bill.
_MAIL_KEYWORDS = [
    ("assignment", [
        "assignment", "homework", "coursework", "lab report", "submit by",
        "submission", "deadline", "অ্যাসাইনমেন্ট", "হোমওয়ার্ক", "জমা দিতে",
        "জমা দেওয়ার", "জমা দিন", "ডেডলাইন",
    ]),
    ("bill", [
        "bill", "invoice", "payment due", "payment is due", "amount due",
        "pay your bill", "payment reminder", "payment notice",
        "due date", "due tomorrow", "due by", "due on", "payable",
        "বিল", "ইনভয়েস", "বিদ্যুৎ বিল", "গ্যাস বিল", "পানির বিল",
        "পরিশোধ",
    ]),
    ("interview", [
        "interview", "job offer", "offer letter", "shortlisted", "hiring",
        "recruitment", "ইন্টারভিউ", "চাকরি", "নিয়োগ", "সাক্ষাৎকার",
    ]),
    ("offer", [
        "discount", "offer", "sale", "promo", "cashback", "limited time",
        "unsubscribe", "ছাড়", "অফার", "ক্যাশব্যাক",
    ]),
]
URGENT_CATEGORIES = {"assignment", "bill", "interview", "offer"}

# Minimal WMO code -> (group, label_bn, label_en) fallback, used only
# when mod_weather cannot be imported at all. The lazy import is
# preferred so labels stay identical to the Weather view.
_WMO_FALLBACK = {
    0: ("clear", "পরিষ্কার আকাশ", "Clear sky"),
    1: ("partly", "প্রায় পরিষ্কার", "Mainly clear"),
    2: ("partly", "আংশিক মেঘলা", "Partly cloudy"),
    3: ("cloudy", "মেঘলা", "Overcast"),
    45: ("fog", "কুয়াশা", "Foggy"),
    48: ("fog", "বরফ-কুয়াশা", "Depositing rime fog"),
    51: ("drizzle", "হালকা গুঁড়ি বৃষ্টি", "Light drizzle"),
    53: ("drizzle", "গুঁড়ি বৃষ্টি", "Moderate drizzle"),
    55: ("drizzle", "ঝিরঝিরে বৃষ্টি", "Dense drizzle"),
    61: ("rain", "হালকা বৃষ্টি", "Slight rain"),
    63: ("rain", "বৃষ্টি", "Moderate rain"),
    65: ("rain", "ভারী বৃষ্টি", "Heavy rain"),
    80: ("rain", "হালকা বৃষ্টির ঝাপটা", "Slight rain showers"),
    81: ("rain", "বৃষ্টির ঝাপটা", "Moderate rain showers"),
    82: ("rain", "প্রবল বৃষ্টির ঝাপটা", "Violent rain showers"),
    95: ("thunder", "বজ্রঝড়", "Thunderstorm"),
    96: ("thunder", "শিলাসহ বজ্রঝড়", "Thunderstorm with hail"),
    99: ("thunder", "শিলাসহ বজ্রঝড়", "Thunderstorm with hail"),
}


# ---------------------------------------------------------------- small utils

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


def _ensure_briefings_table(conn):
    try:
        conn.execute(TABLES[0])
    except Exception:
        pass


def _date_or_none(value):
    """First 10 chars of a due value as a date, or None if not a date."""
    if not value:
        return None
    s = str(value).strip()[:10]
    try:
        return _date.fromisoformat(s)
    except ValueError:
        return None


def _parse_pubdate(raw):
    try:
        dt = parsedate_to_datetime(raw or "")
    except Exception:
        return None
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


# ---------------------------------------------------------------- mail triage

def classify_mail(subject, body, snippet=""):
    """Local BN+EN keyword triage. Returns one of assignment / bill /
    interview / offer / general. Never guesses beyond the keywords."""
    text = ((subject or "") + " " + (body or "") + " " + (snippet or "")).lower()
    for category, keywords in _MAIL_KEYWORDS:
        if any(kw.lower() in text for kw in keywords):
            return category
    return "general"


def _urgent_mails(conn, user_id):
    """Unread mail in the four urgent categories, newest first, max 5.
    Reads email_messages by plain SQL only. Returns
    [{id, sender, subject, date, category}]."""
    if not _table_exists(conn, "email_messages"):
        return []
    try:
        rows = conn.execute(
            "SELECT id, sender, subject, snippet, body, received_at "
            "FROM email_messages WHERE user_id=? AND is_read=0 "
            "ORDER BY received_at DESC, id DESC",
            (user_id,)).fetchall()
    except Exception:
        return []
    out = []
    for row in rows:
        d = dict(row)
        category = classify_mail(d.get("subject"), d.get("body"), d.get("snippet"))
        if category not in URGENT_CATEGORIES:
            continue
        out.append({
            "id": d["id"],
            "sender": d.get("sender") or "",
            "subject": d.get("subject") or "(no subject)",
            "date": d.get("received_at") or "",
            "category": category,
        })
        if len(out) >= MAX_URGENT_MAILS:
            break
    return out


# ---------------------------------------------------------------- deadlines

def _deadlines(conn, user_id, day):
    """(today, soon) deadline lists for ``day`` (a date object).

    today: reminders not done with due date <= day (today + overdue),
    plus exams dated today. soon: reminders + exams with due/exam date
    in (day, day+7d]. zt_deadlines rows (if the table exists yet) are
    folded in the same way. Sorted by due date, then title.
    """
    today, soon = [], []
    soon_end = day + timedelta(days=SOON_DAYS)

    def _bucket(due, title, source):
        if due is None:
            return
        item = {"title": title, "due": due.isoformat(), "source": source}
        if due <= day:
            today.append(item)
        elif due <= soon_end:
            soon.append(item)

    # v1 reminders: due_at may be a date or "YYYY-MM-DD HH:MM:SS".
    try:
        rows = conn.execute(
            "SELECT title, due_at FROM reminders WHERE user_id=? AND done=0",
            (user_id,)).fetchall()
    except Exception:
        rows = []
    for row in rows:
        d = dict(row)
        _bucket(_date_or_none(d.get("due_at")), d.get("title") or "", "reminder")

    # Student exams.
    if _table_exists(conn, "stu_exams"):
        try:
            rows = conn.execute(
                "SELECT title, exam_date FROM stu_exams WHERE user_id=?",
                (user_id,)).fetchall()
        except Exception:
            rows = []
        for row in rows:
            d = dict(row)
            _bucket(_date_or_none(d.get("exam_date")), d.get("title") or "", "exam")

    # zt_deadlines (created by a later feature): tolerate absence and
    # tolerate any column naming — read whatever title/due columns
    # exist, skip the table entirely if it has none we understand.
    if _table_exists(conn, "zt_deadlines"):
        try:
            cols = [r[1] for r in conn.execute(
                "PRAGMA table_info(zt_deadlines)").fetchall()]
            title_col = next((c for c in ("title", "name", "label") if c in cols), None)
            due_col = next((c for c in ("due", "due_date", "due_at", "deadline")
                            if c in cols), None)
            done_col = "done" if "done" in cols else None
            if title_col and due_col:
                sql = ("SELECT %s AS t, %s AS d FROM zt_deadlines WHERE user_id=?"
                       % (title_col, due_col))
                if done_col:
                    sql += " AND %s=0" % done_col
                for row in conn.execute(sql, (user_id,)).fetchall():
                    d = dict(row)
                    _bucket(_date_or_none(d.get("d")), d.get("t") or "", "mail")
        except Exception:
            pass

    key = lambda item: (item["due"], item["title"].lower())
    today.sort(key=key)
    soon.sort(key=key)
    return today, soon


# ================================================================ FEATURE 2
# Deadline watcher — list_deadlines / _extract_mail_deadlines /
# check_deadline_warnings. Engine only: no voice helper, no frontend
# poller, no notification-feed UI. The only outward write is one
# deduplicated notifications row per (deadline, window) via the
# injected create_notification_fn (server.py _create_notification,
# kind "deadline_due"), plus the zt_deadline_notices dedup row.
# Firing is driven by POST /api/deadlines/check-due + the frontend
# 30s poll (the shared due-checker mechanism) — there is NO
# scheduled kind for this any more.
# ================================================================

# Bengali month names -> month number. Both common spellings of the
# -ari months are accepted (জানুয়ারি / জানুয়ারী, ফেব্রুয়ারি / ফেব্রুয়ারী).
_BN_MONTHS = {
    "জানুয়ারি": 1, "জানুয়ারী": 1, "ফেব্রুয়ারি": 2, "ফেব্রুয়ারী": 2,
    "মার্চ": 3, "এপ্রিল": 4, "মে": 5, "জুন": 6, "জুলাই": 7,
    "আগস্ট": 8, "সেপ্টেম্বর": 9, "অক্টোবর": 10, "নভেম্বর": 11,
    "ডিসেম্বর": 12,
}
_BN_MONTH_ALT = "|".join(sorted(_BN_MONTHS, key=len, reverse=True))

# Words that mark the sentence/span where a deadline date lives.
# Dates are looked for near these first, so a mail that mentions an
# old date ("posted 1 Dec") and a deadline ("due 15 Dec") yields the
# deadline date, not the first date in the mail.
_DEADLINE_WORDS_RE = re.compile(
    r"submit by|due date|due by|due on|\bdue\b|deadline|last date|pay by|"
    r"submission|ডেডলাইন|শেষ তারিখ|জমা দেওয়ার|জমা দিতে|জমার শেষ",
    re.IGNORECASE)


def _resolve_ref_date(ref_date):
    """Normalise a ref date (None / 'YYYY-MM-DD' / date) to a date.
    None means today in Dhaka. Raises ValueError on a bad string."""
    if ref_date is None:
        return _date.fromisoformat(zt_common.dhaka_today_str())
    if isinstance(ref_date, _date):
        return ref_date
    return _date.fromisoformat(clean_date(str(ref_date), required=True))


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
    Bengali digits are normalised first. Returns an ISO date or None
    — a missing/unparseable date is reported as missing, never
    guessed. ``ref`` is the reference date (a date object)."""
    if not text or not isinstance(text, str):
        return None
    norm = zt_common.bn_to_latin(text)
    if "আগামীকাল" in norm:
        return (ref + timedelta(days=1)).isoformat()
    if "পরশু" in norm:
        return (ref + timedelta(days=2)).isoformat()
    if re.search(r"আজ", norm):
        return ref.isoformat()
    # The (?!\d) guard (mirroring mod_zerotouch_mail._extract_bn_date)
    # stops a bare year being read as a day: without it "ডিসেম্বর
    # ২০২৬" matched day=20 and returned 2026-12-20, so a deadline
    # mail saying only "ডিসেম্বর ২০২৬" got a wrong 20 Dec deadline.
    # A month+year-only date is now None, never guessed.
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


def _extract_date_from_text(text, ref):
    """Due date from a mail's own words. Tries, in order:
    1. EN then BN date in the span around a deadline keyword
       ('submit by 10 Dec', 'ডেডলাইন ১৫ ডিসেম্বর');
    2. EN date anywhere in the text (_common.extract_due_date);
    3. BN date anywhere in the text.
    Returns an ISO date or None. Never guesses."""
    if not text or not isinstance(text, str):
        return None
    for m in _DEADLINE_WORDS_RE.finditer(text):
        # The date usually FOLLOWS the keyword ("submit by 10 Dec",
        # "ডেডলাইন ১৫ ডিসেম্বর"), so the after-keyword span is tried
        # first; only then the span including text before it ("10 Dec
        # is the deadline"). Trying the before-span first mis-reads
        # mails like "Posted 1 Dec. Assignment due 15 Dec" as 1 Dec.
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


def _ensure_zt_deadline_tables(conn):
    """CREATE IF NOT EXISTS for the two Feature 2 tables (TABLES[1:])."""
    try:
        for stmt in TABLES[1:3]:
            conn.execute(stmt)
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass


def _deadline_key(item):
    """Stable key for one aggregated deadline item:
    '<source>:<ref or title>:<due>'. The ref (row id) is preferred so
    two deadlines with the same title stay distinct; the title is the
    fallback when a source has no id."""
    ref = item.get("ref")
    base = ref if ref is not None else (item.get("title") or "")
    return "%s:%s:%s" % (item.get("source"), base, item.get("due"))


def list_deadlines(conn, user, ref_date=None):
    """Pure aggregation: every deadline for this user, bucketed by due
    date relative to ``ref_date`` (default today Dhaka):

    overdue: due < today | today: due == today |
    soon: today+1 .. today+7 | later: due > today+7.

    Returns {"overdue": [...], "today": [...], "soon": [...],
    "later": [...]} where each item is {title, due (YYYY-MM-DD),
    source (reminder/exam/mail/bill), ref (source row id)}.
    Sources (read-only): reminders (done=0), stu_exams, the
    zt_deadlines mail cache, fin_bills (unpaid — paid bills are not
    deadlines; the table's absence is tolerated). Each bucket is
    sorted by due date, then title. A source row without a parseable
    date is skipped, never guessed. Dedup is by identity: the same
    (source, ref, due) triple appears once; distinct rows — even with
    the same title and due date — are kept as separate deadlines,
    because they are separate obligations from separate sources.
    This function never writes."""
    day = _resolve_ref_date(ref_date)
    user_id = _user_id(user)
    buckets = {"overdue": [], "today": [], "soon": [], "later": []}
    seen = set()
    soon_end = day + timedelta(days=SOON_DAYS)

    def _add(due, title, source, ref):
        if due is None:
            return
        item = {"title": title or "", "due": due.isoformat(),
                "source": source, "ref": ref}
        ident = (source, ref, item["due"])
        if ident in seen:
            return
        seen.add(ident)
        if due < day:
            buckets["overdue"].append(item)
        elif due == day:
            buckets["today"].append(item)
        elif due <= soon_end:
            buckets["soon"].append(item)
        else:
            buckets["later"].append(item)

    # Reminders (not done); due_at may be a date or a datetime string.
    try:
        rows = conn.execute(
            "SELECT id, title, due_at FROM reminders "
            "WHERE user_id=? AND done=0", (user_id,)).fetchall()
    except Exception:
        rows = []
    for row in rows:
        d = dict(row)
        _add(_date_or_none(d.get("due_at")), d.get("title"),
             "reminder", d.get("id"))

    # Student exams.
    if _table_exists(conn, "stu_exams"):
        try:
            rows = conn.execute(
                "SELECT id, title, exam_date FROM stu_exams WHERE user_id=?",
                (user_id,)).fetchall()
        except Exception:
            rows = []
        for row in rows:
            d = dict(row)
            _add(_date_or_none(d.get("exam_date")), d.get("title"),
                 "exam", d.get("id"))

    # zt_deadlines mail cache (tolerate absence / odd column names).
    if _table_exists(conn, "zt_deadlines"):
        try:
            cols = [r[1] for r in conn.execute(
                "PRAGMA table_info(zt_deadlines)").fetchall()]
            title_col = next((c for c in ("title", "name", "label")
                              if c in cols), None)
            due_col = next((c for c in ("due_date", "due", "due_at",
                                        "deadline") if c in cols), None)
            if title_col and due_col:
                extra = ""
                if "source" in cols:
                    extra += ", source AS src"
                if "ref_id" in cols:
                    extra += ", ref_id AS refid"
                sql = ("SELECT id, %s AS t, %s AS d%s FROM zt_deadlines "
                       "WHERE user_id=?" % (title_col, due_col, extra))
                for row in conn.execute(sql, (user_id,)).fetchall():
                    d = dict(row)
                    src = d.get("src") or "mail"
                    ref = d.get("refid")
                    if ref is None:
                        ref = d.get("id")
                    _add(_date_or_none(d.get("d")), d.get("t"),
                         src, ref)
        except Exception:
            pass

    # Unpaid bills, if the finance table exists at all.
    if _table_exists(conn, "fin_bills"):
        try:
            cols = [r[1] for r in conn.execute(
                "PRAGMA table_info(fin_bills)").fetchall()]
            if "due_date" in cols:
                sql = ("SELECT id, title, due_date FROM fin_bills "
                       "WHERE user_id=?")
                if "paid" in cols:
                    sql += " AND paid=0"
                for row in conn.execute(sql, (user_id,)).fetchall():
                    d = dict(row)
                    _add(_date_or_none(d.get("due_date")), d.get("title"),
                         "bill", d.get("id"))
        except Exception:
            pass

    # BLC deadlines (2026-12-08): synced from the user's BLC account
    # into blc_deadlines by blc_connect.poll_account. Rows with an
    # unparseable date (due_at NULL) are skipped by _add, never
    # guessed. check_deadline_warnings fires the 3d/1d warnings for
    # these automatically via _deadline_key — no second due-checker.
    if _table_exists(conn, "blc_deadlines"):
        try:
            for row in conn.execute(
                    "SELECT id, title, due_at FROM blc_deadlines "
                    "WHERE user_id=?", (user_id,)).fetchall():
                d = dict(row)
                _add(_date_or_none(d.get("due_at")), d.get("title"),
                     "blc", d.get("id"))
        except Exception:
            pass

    key = lambda item: (item["due"], item["title"].lower())
    for bucket in buckets.values():
        bucket.sort(key=key)
    return buckets


def _extract_mail_deadlines(conn, user, ref_date=None):
    """Scan this user's mail for deadlines and cache them in
    zt_deadlines. Reads email_messages by plain SQL only (never
    imports email_connect) — read AND unread rows, since a deadline
    matters even after the mail was read. Only mail triaged by
    classify_mail into assignment / bill / interview / offer is
    considered; general mail never becomes a deadline. The due date
    comes only from the mail's own words (_extract_date_from_text);
    a mail with no parseable date adds nothing. INSERT OR IGNORE +
    the UNIQUE(user, source, ref_id, due_date) key make rescans
    idempotent. Returns {"scanned": n, "added": n} where scanned is
    the number of mail rows read for this user."""
    day = _resolve_ref_date(ref_date)
    user_id = _user_id(user)
    _ensure_zt_deadline_tables(conn)
    if not _table_exists(conn, "email_messages"):
        return {"scanned": 0, "added": 0}
    try:
        rows = conn.execute(
            "SELECT id, subject, snippet, body FROM email_messages "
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
        if category not in URGENT_CATEGORIES:
            continue
        due = _extract_date_from_text(
            (subject + " " + body).strip(), day)
        if due is None:
            continue
        title = subject.strip() or "(no subject)"
        try:
            cur = conn.execute(
                "INSERT OR IGNORE INTO zt_deadlines "
                "(user_id, title, due_date, source, ref_id) "
                "VALUES (?, ?, ?, 'mail', ?)",
                (user_id, title, due, d.get("id")))
            if cur.rowcount:
                added += cur.rowcount
        except Exception:
            continue
    try:
        conn.commit()
    except Exception:
        pass
    return {"scanned": scanned, "added": added}


# ---------------------------------------------------------------- weather

def _condition_label(code, lang):
    """(group, label) for a WMO code, preferring mod_weather's own map."""
    wmo = None
    try:
        from modules import mod_weather
        wmo = getattr(mod_weather, "WMO", None)
    except Exception:
        wmo = None
    entry = None
    if isinstance(wmo, dict):
        entry = wmo.get(code)
    if entry is None:
        entry = _WMO_FALLBACK.get(code)
    if entry is None:
        return ("unknown", "আবহাওয়া" if lang == "bn" else "Weather")
    group, label_bn, label_en = entry
    return group, (label_bn if lang == "bn" else label_en)


def _get_weather(lang, weather_fn=None):
    """Dhaka weather as {temp, condition, code}, or None on any failure.
    ``weather_fn`` is a test seam: fn() -> dict-or-None, or raise.
    Live path: current conditions from Open-Meteo (via mod_weather's
    HTTP helper when importable, else zt_common.fetch_json); falls back
    to the daily forecast's first day (real values, day's max temp).
    """
    if weather_fn is not None:
        try:
            got = weather_fn()
        except Exception:
            return None
        if not isinstance(got, dict):
            return None
        code = got.get("code")
        if not isinstance(code, int):
            return None
        _group, label = _condition_label(code, lang)
        temp = got.get("temp")
        if not isinstance(temp, (int, float)):
            return None
        return {"temp": temp, "condition": label, "code": code}

    # Live: current temperature + weather code for Dhaka.
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&current=temperature_2m,weather_code&timezone=Asia%%2FDhaka"
           % (DHAKA_LAT, DHAKA_LON))
    data = None
    try:
        from modules import mod_weather
        http_get = getattr(mod_weather, "_http_get_json", None)
        if callable(http_get):
            data = http_get(url, timeout=8)
    except Exception:
        data = None
    if data is None:
        data = zt_common.fetch_json(url, timeout=8)
    if isinstance(data, dict):
        cur = data.get("current") or {}
        temp = cur.get("temperature_2m")
        code = cur.get("weather_code")
        if isinstance(temp, (int, float)) and isinstance(code, int):
            _group, label = _condition_label(code, lang)
            return {"temp": temp, "condition": label, "code": code}

    # Fallback: daily forecast (real values; temp = today's max).
    daily = zt_common.fetch_openmeteo_daily(DHAKA_LAT, DHAKA_LON, days=1)
    if isinstance(daily, dict):
        codes = daily.get("weathercode") or []
        temps = daily.get("temperature_2m_max") or []
        if codes and temps and isinstance(codes[0], int) \
                and isinstance(temps[0], (int, float)):
            _group, label = _condition_label(codes[0], lang)
            return {"temp": temps[0], "condition": label, "code": codes[0]}
    return None


# ---------------------------------------------------------------- news

def _get_news(news_fn=None):
    """Top 5 news items [{title, link}] across the working RSS feeds,
    newest first. [] when every feed fails — never invented headlines.
    ``news_fn`` is a test seam: fn(url) -> [items] or raise."""
    fetch = news_fn if news_fn is not None else zt_common.fetch_rss_items
    seen, scored = set(), []
    for url in NEWS_FEEDS:
        try:
            items = fetch(url)
        except Exception:
            items = []
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            title = (item.get("title") or "").strip()
            link = (item.get("link") or "").strip()
            if not title or link in seen and link:
                continue
            if title in seen:
                continue
            seen.add(link or title)
            seen.add(title)
            scored.append((item, _parse_pubdate(item.get("published") or "")))
    # Newest first by parsed pubDate; undated items keep feed order
    # after the dated ones (stable sort, dated first).
    dated = [s for s in scored if s[1] is not None]
    undated = [s for s in scored if s[1] is None]
    dated.sort(key=lambda s: s[1], reverse=True)
    ordered = [item for item, _dt in dated + undated]
    return [{"title": (it.get("title") or "").strip(),
             "link": (it.get("link") or "").strip()} for it in ordered[:MAX_NEWS]]


# ---------------------------------------------------------------- compose

def compose_briefing(conn, user, date_str, weather_fn=None, news_fn=None):
    """Pure logic: build the briefing dict for ``date_str`` (YYYY-MM-DD).

    Returns {date, deadlines_today, deadlines_soon, urgent_mails,
    weather, news}. Reads only — it never writes rows or notifications.
    ``weather_fn`` / ``news_fn`` are test seams (see _get_weather /
    _get_news); live callers leave them None.
    """
    day = _date.fromisoformat(clean_date(date_str, required=True))
    user_id = _user_id(user)
    lang = _lang(user)
    deadlines_today, deadlines_soon = _deadlines(conn, user_id, day)
    return {
        "date": day.isoformat(),
        "deadlines_today": deadlines_today,
        "deadlines_soon": deadlines_soon,
        "urgent_mails": _urgent_mails(conn, user_id),
        "weather": _get_weather(lang, weather_fn=weather_fn),
        "news": _get_news(news_fn=news_fn),
    }


# ---------------------------------------------------------------- storage

def store_briefing(conn, user_id, date_str, briefing):
    """INSERT OR REPLACE one zt_briefings row. Returns the briefing."""
    _ensure_briefings_table(conn)
    conn.execute(
        "INSERT OR REPLACE INTO zt_briefings (user_id, date, payload) "
        "VALUES (?, ?, ?)",
        (user_id, date_str, json.dumps(briefing, ensure_ascii=False)))
    conn.commit()
    return briefing


def load_briefing(conn, user_id, date_str):
    """Stored briefing dict for (user, date), or None."""
    if not _table_exists(conn, "zt_briefings"):
        return None
    try:
        row = conn.execute(
            "SELECT payload FROM zt_briefings WHERE user_id=? AND date=?",
            (user_id, date_str)).fetchone()
    except Exception:
        return None
    if row is None:
        return None
    try:
        data = json.loads(dict(row)["payload"] or "{}")
    except (ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


# ---------------------------------------------------------------- notification

def _briefing_notification(conn, user, briefing):
    """One deduplicated 'briefing ready' notification (ref_token
    briefing:<date>). Returns the notification id or None."""
    lang = _lang(user)
    date_str = briefing.get("date") or zt_common.dhaka_today_str()
    n_dead = len(briefing.get("deadlines_today") or [])
    n_mail = len(briefing.get("urgent_mails") or [])
    if lang == "bn":
        title = "আপনার সকালের ব্রিফিং তৈরি"
        body = ("%s-এর ব্রিফিং তৈরি: আজ %dটি ডেডলাইন, %dটি জরুরি মেইল।"
                % (date_str, n_dead, n_mail))
    else:
        title = "Your morning briefing is ready"
        body = ("Briefing for %s is ready: %d deadline(s) today, "
                "%d urgent mail(s)." % (date_str, n_dead, n_mail))
    try:
        return zt_common.notify_user(
            conn, _user_id(user), "zt_briefing", title, body,
            "#/v2/zerotouch", ref_token="briefing:%s" % date_str)
    except Exception:
        return None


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


def ensure_zt_jobs(conn, user):
    """Idempotent: schedule the daily 07:00 Dhaka briefing job, the
    daily 07:10 Dhaka study-replan job, the daily 07:20 Dhaka news
    digest job, the daily 07:25 Dhaka birthday-watch job AND the
    daily 20:00 Dhaka weather-alert job if no pending job of that
    kind exists for this user. 07:00 Dhaka = 01:00 UTC, 07:10 Dhaka
    = 01:10 UTC, 07:20 Dhaka = 01:20 UTC, 07:25 Dhaka = 01:25 UTC,
    20:00 Dhaka = 14:00 UTC; run_at is stored/compared in UTC.
    Also CANCELS any zt_deadline_watch job rows left over from before
    the 2026-12-06 integration (that scheduled kind was removed — the
    deadline watcher now fires through POST /api/deadlines/check-due
    + the frontend poll; an orphaned row would later fail as
    "unknown kind"). Returns the briefing job id (or the existing
    briefing job's id, or None on failure) — the Feature 1 return
    contract is kept."""
    user_id = _user_id(user)
    briefing_id = _ensure_one_job(conn, user_id, "zt_morning_briefing", 7, 0)
    _ensure_one_job(conn, user_id, "zt_study_replan", 7, 10)
    _ensure_one_job(conn, user_id, "zt_news_digest", 7, 20)
    _ensure_one_job(conn, user_id, "zt_birthday_watch", 7, 25)
    _ensure_one_job(conn, user_id, "zt_weather_evening", 20, 0)
    try:
        conn.execute(
            "DELETE FROM scheduler_jobs WHERE user_id=? "
            "AND kind='zt_deadline_watch'", (user_id,))
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
    return briefing_id


# ---------------------------------------------------------------- scheduled

def run_morning_briefing(conn, user, payload):
    """Scheduled action: compose + store today's briefing, write the
    one deduplicated notification. Returns counts (None = failure)."""
    try:
        date_str = zt_common.dhaka_today_str()
        briefing = compose_briefing(conn, user, date_str)
        store_briefing(conn, _user_id(user), date_str, briefing)
        _briefing_notification(conn, user, briefing)
        return {"briefing_date": date_str,
                "deadlines": len(briefing["deadlines_today"]),
                "urgent_mails": len(briefing["urgent_mails"]),
                "news": len(briefing["news"])}
    except Exception:
        return None


# --- deadline warning text (shared by check_deadline_warnings) ---
# The notification TITLE is the deadline's own title (never a
# "Deadline in 3 days: ..." prefix — the voice speaks
# "Reminder: <title>" and must read naturally). The window lives in
# the BODY: window text + formatted due date + source, in the user's
# language. EN example: "Due in 3 days — 9 Dec 2026 (reminder)".
_EN_MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_BN_MONTH_FULL = {1: "জানুয়ারি", 2: "ফেব্রুয়ারি", 3: "মার্চ",
                  4: "এপ্রিল", 5: "মে", 6: "জুন", 7: "জুলাই",
                  8: "আগস্ট", 9: "সেপ্টেম্বর", 10: "অক্টোবর",
                  11: "নভেম্বর", 12: "ডিসেম্বর"}
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_BN_SOURCE_LABELS = {"reminder": "রিমাইন্ডার", "exam": "পরীক্ষা",
                     "mail": "মেইল", "bill": "বিল", "blc": "BLC"}


def _format_due_date(iso_date, lang):
    """'2026-12-09' -> '9 Dec 2026' (EN) / '৯ ডিসেম্বর ২০২৬' (BN).
    The date comes from list_deadlines, never invented here."""
    d = _date.fromisoformat(iso_date)
    if lang == "bn":
        return "%s %s %s" % (str(d.day).translate(_BN_DIGITS),
                             _BN_MONTH_FULL[d.month],
                             str(d.year).translate(_BN_DIGITS))
    return "%d %s %d" % (d.day, _EN_MONTH_ABBR[d.month - 1], d.year)


def check_deadline_warnings(conn, user, create_notification_fn,
                            ref_date=None):
    """Shared due-checker entry point for the deadline watcher
    (2026-12-06 integration — REPLACES the removed scheduled action
    run_deadline_watch; there is no scheduled kind any more).

    Warn once per deadline per window — due in exactly 3 days
    ("3d") and exactly 1 day ("1d"). For each such deadline, if no
    zt_deadline_notices row exists for (user, deadline_key, window),
    write ONE notification via ``create_notification_fn`` — the
    caller injects its writer (server.py passes its bound
    _create_notification; the module never imports server.py) with
    kind "deadline_due", title = the deadline's OWN title, body =
    window + due date + source, link "#/v2/zerotouch", ref_token
    "deadline:<key>:<window>" — and then insert the notices row.

    Overdue deadlines are NOT notified here: they show in the list,
    and at-due firing belongs to the shared due-checker. Deadlines
    due in 2 or 4+ days are not notified either — only the 3-day and
    1-day windows fire.

    ``ref_date`` is a test seam (None = today Dhaka). Returns the
    fired list [{id (source row id), title, due_at (YYYY-MM-DD),
    notification_id, source}] — the same shape as
    POST /api/reminders/check-due — or None on failure. A notice row
    is inserted only when the notification write actually returned
    a real id, so a failed write is retried on the next run instead
    of being silently lost."""
    try:
        day = _resolve_ref_date(ref_date)
        user_id = _user_id(user)
        lang = _lang(user)
        _ensure_zt_deadline_tables(conn)
        deadlines = list_deadlines(conn, user, day)
        targets = {"3d": (day + timedelta(days=3)).isoformat(),
                   "1d": (day + timedelta(days=1)).isoformat()}
        fired = []
        for bucket in deadlines.values():
            for item in bucket:
                window = None
                for w, due in targets.items():
                    if item["due"] == due:
                        window = w
                        break
                if window is None:
                    continue
                key = _deadline_key(item)
                try:
                    row = conn.execute(
                        "SELECT 1 FROM zt_deadline_notices WHERE user_id=? "
                        "AND deadline_key=? AND window=?",
                        (user_id, key, window)).fetchone()
                except Exception:
                    row = None
                if row is not None:
                    continue
                title = item["title"]
                source = item.get("source") or ""
                due_fmt = _format_due_date(item["due"], lang)
                if lang == "bn":
                    src_label = _BN_SOURCE_LABELS.get(source, source)
                    window_text = ("৩ দিন পর" if window == "3d"
                                   else "আগামীকাল")
                else:
                    src_label = source
                    window_text = ("Due in 3 days" if window == "3d"
                                   else "Due tomorrow")
                body = "%s — %s (%s)" % (window_text, due_fmt, src_label)
                try:
                    nid = create_notification_fn(
                        conn, user_id, "deadline_due", title, body,
                        "#/v2/zerotouch",
                        ref_token="deadline:%s:%s" % (key, window),
                        ref_message_id=None)
                except Exception:
                    nid = None
                if nid is None:
                    continue
                try:
                    conn.execute(
                        "INSERT OR IGNORE INTO zt_deadline_notices "
                        "(user_id, deadline_key, window) VALUES (?, ?, ?)",
                        (user_id, key, window))
                    conn.commit()
                except Exception:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                    continue
                fired.append({"id": item.get("ref"), "title": title,
                              "due_at": item["due"], "notification_id": nid,
                              "source": source})
        return fired
    except Exception:
        return None


SCHEDULED_ACTIONS = {"zt_morning_briefing": run_morning_briefing}
# NOTE: "zt_study_replan" is added to SCHEDULED_ACTIONS at the end
# of this file, after run_study_replan is defined (FEATURE 3).


# ---------------------------------------------------------------- routes

def get_briefing(h, user, body, query, params):
    """GET /api/v2/zerotouch-daily/briefing[?date=YYYY-MM-DD].
    Stored briefing for that date if present, else compose + store +
    return it. Also ensures the daily 07:00 job exists."""
    conn = db.get_conn()
    try:
        raw_date = (query.get("date") or [None])[0] if query.get("date") else None
        try:
            date_str = clean_date(raw_date) if raw_date else zt_common.dhaka_today_str()
        except ValueError as e:
            return err(str(e), 400)
        briefing = load_briefing(conn, user["id"], date_str)
        if briefing is None:
            briefing = compose_briefing(conn, user, date_str)
            store_briefing(conn, user["id"], date_str, briefing)
        ensure_zt_jobs(conn, user)
        return ok({"briefing": briefing})
    finally:
        conn.close()


def refresh_briefing(h, user, body, query, params):
    """POST /api/v2/zerotouch-daily/briefing/refresh.
    Recompose today, store (replace), write the one notification."""
    conn = db.get_conn()
    try:
        date_str = zt_common.dhaka_today_str()
        briefing = compose_briefing(conn, user, date_str)
        store_briefing(conn, user["id"], date_str, briefing)
        _briefing_notification(conn, user, briefing)
        ensure_zt_jobs(conn, user)
        return ok({"briefing": briefing})
    finally:
        conn.close()


# ---------------------------------------------------------------- FEATURE 2 routes

def get_deadlines(h, user, body, query, params):
    """GET /api/v2/zerotouch-daily/deadlines[?date=YYYY-MM-DD].
    Returns {"ok": True, "deadlines": {overdue, today, soon, later}}
    for that date (default today Dhaka). Also ensures the daily
    briefing + study-replan jobs exist (and cancels any leftover
    zt_deadline_watch job rows)."""
    conn = db.get_conn()
    try:
        raw_date = (query.get("date") or [None])[0] if query.get("date") else None
        try:
            date_str = clean_date(raw_date) if raw_date else zt_common.dhaka_today_str()
        except ValueError as e:
            return err(str(e), 400)
        _ensure_zt_deadline_tables(conn)
        deadlines = list_deadlines(conn, user, date_str)
        ensure_zt_jobs(conn, user)
        return ok({"deadlines": deadlines})
    finally:
        conn.close()


def scan_deadlines(h, user, body, query, params):
    """POST /api/v2/zerotouch-daily/deadlines/scan.
    Scans this user's mail for deadlines (read + unread), caches any
    newly found ones, and returns {"ok": True, "scanned": n,
    "added": n, "deadlines": {...}} for today Dhaka. Also ensures the
    daily briefing + study-replan jobs exist. FEATURE 3: when the
    scan adds > 0 new deadlines, the study plan is rebuilt from the
    new deadline set (same build_plan as the replan job) — the plan
    re-plans itself when a new assignment arrives. A plan failure
    never breaks the scan response."""
    conn = db.get_conn()
    try:
        date_str = zt_common.dhaka_today_str()
        result = _extract_mail_deadlines(conn, user, date_str)
        if result.get("added", 0) > 0:
            try:
                build_plan(conn, user, date_str)
            except Exception:
                pass
        deadlines = list_deadlines(conn, user, date_str)
        ensure_zt_jobs(conn, user)
        return ok({"scanned": result["scanned"], "added": result["added"],
                   "deadlines": deadlines})
    finally:
        conn.close()


# ================================================================ FEATURE 3
# Auto study plan — build_plan / load_study_plan / _rebuild_study_plan /
# run_study_replan + get_plan / rebuild_plan / mark_plan_done routes.
# Engine only: no voice helper, no frontend poller, no notification-
# feed UI. The only outward write is one deduplicated notifications
# row (kind "zt_study") from run_study_replan, via
# zt_common.notify_user.
#
# ALLOCATION RULE (deterministic heuristic — a proposal built from
# real deadlines, NOT measured study time; the budgets below are
# transparent defaults, not a claim about how long studying takes):
#   per-deadline total study budget by source:
#       exam 180 min | reminder 120 min | mail 120 min | bill 60 min
#   each budget spreads evenly across the days from today to the due
#   date inclusive (whole minutes; any remainder lands on the last
#   day). Due-today takes its whole budget today. Each overdue
#   deadline gets exactly ONE 60-minute "Catch up: <title>" session
#   today — it is never spread, because its due date already passed.
#   A day is capped at the user's minutes_per_day setting (default
#   120). If a day overflows, the excess is pushed to the next day
#   with room BEFORE that session's deadline; if no day before the
#   deadline has room, the excess stays on the deadline day itself
#   and the API returns the overloaded per-day total honestly.
#   Topics are always the deadline's own title — never invented.
# ================================================================

# Per-deadline total study budget in minutes, by deadline source.
# Transparent defaults, NOT measured study times.
_STUDY_BUDGETS = {"exam": 180, "reminder": 120, "mail": 120, "bill": 60}
_DEFAULT_MINUTES_PER_DAY = 120
_CATCH_UP_MINUTES = 60
_PLAN_HORIZON_DAYS = 14  # GET /plan rebuilds when no stored session
#   exists inside the coming 14 days.


def _ensure_study_tables(conn):
    """CREATE IF NOT EXISTS for the two Feature 3 tables (TABLES[3:])."""
    try:
        for stmt in TABLES[3:5]:
            conn.execute(stmt)
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass


def _get_minutes_per_day(conn, user_id):
    """This user's daily study cap. The settings row is created lazily
    with the 120-minute default on first read. A missing, non-numeric
    or out-of-range (1..1440) stored value falls back to 120 — never
    a crash, never a zero/negative cap."""
    _ensure_study_tables(conn)
    try:
        row = conn.execute(
            "SELECT minutes_per_day FROM zt_study_settings WHERE user_id=?",
            (user_id,)).fetchone()
    except Exception:
        return _DEFAULT_MINUTES_PER_DAY
    if row is None:
        try:
            conn.execute(
                "INSERT OR IGNORE INTO zt_study_settings "
                "(user_id, minutes_per_day) VALUES (?, ?)",
                (user_id, _DEFAULT_MINUTES_PER_DAY))
            conn.commit()
        except Exception:
            pass
        return _DEFAULT_MINUTES_PER_DAY
    try:
        val = int(dict(row)["minutes_per_day"])
    except (TypeError, ValueError, KeyError):
        return _DEFAULT_MINUTES_PER_DAY
    if val < 1 or val > 1440:
        return _DEFAULT_MINUTES_PER_DAY
    return val


def load_study_plan(conn, user_id, ref_date=None):
    """Stored plan for (user, ref_date onwards) as
    {"days": [{"date", "sessions": [{id, topic, minutes,
    deadline_key, source, done}], "total_minutes": n}],
    "generated_for": "YYYY-MM-DD"}. Days with no sessions are not
    listed; past-date rows are never returned (they are left in the
    DB untouched by rebuilds). Read-only."""
    day = _resolve_ref_date(ref_date)
    if not _table_exists(conn, "zt_study_plan"):
        return {"days": [], "generated_for": day.isoformat()}
    try:
        rows = conn.execute(
            "SELECT id, plan_date, topic, minutes, deadline_key, source, "
            "done FROM zt_study_plan WHERE user_id=? AND plan_date>=? "
            "ORDER BY plan_date, id",
            (user_id, day.isoformat())).fetchall()
    except Exception:
        return {"days": [], "generated_for": day.isoformat()}
    by_date = {}
    for row in rows:
        d = dict(row)
        day_entry = by_date.setdefault(d["plan_date"], [])
        day_entry.append({
            "id": d["id"],
            "topic": d.get("topic") or "",
            "minutes": d.get("minutes") or 0,
            "deadline_key": d.get("deadline_key") or "",
            "source": d.get("source") or "",
            "done": 1 if d.get("done") else 0,
        })
    days = []
    for date_str in sorted(by_date):
        sessions = by_date[date_str]
        days.append({
            "date": date_str,
            "sessions": sessions,
            "total_minutes": sum(s["minutes"] for s in sessions),
        })
    return {"days": days, "generated_for": day.isoformat()}


def _plan_content(plan):
    """Comparable snapshot of a plan dict WITHOUT row ids (ids change
    when undone rows are deleted + reinserted on rebuild): the sorted
    set of (date, topic, minutes, deadline_key, source, done)."""
    out = set()
    for day_entry in (plan or {}).get("days") or []:
        for s in day_entry.get("sessions") or []:
            out.add((day_entry["date"], s.get("topic"), s.get("minutes"),
                     s.get("deadline_key"), s.get("source"),
                     1 if s.get("done") else 0))
    return out


def _plan_keys(plan):
    """Set of deadline_keys covered by a plan dict."""
    out = set()
    for day_entry in (plan or {}).get("days") or []:
        for s in day_entry.get("sessions") or []:
            if s.get("deadline_key"):
                out.add(s["deadline_key"])
    return out


def _raw_plan_sessions(deadlines, day, frozen):
    """Raw (un-capped) sessions for one deadline set.

    ``deadlines`` is the list_deadlines dict; ``day`` is the ref date
    (a date object); ``frozen`` is the set of (plan_date,
    deadline_key) pairs belonging to done rows, which are never
    regenerated. Returns a list of {date, due, topic, minutes,
    deadline_key, source} with date/due as date objects. Zero-minute
    sessions (budget smaller than the day count, e.g. a 60-minute
    bill spread over 100 days) are skipped — only the remainder on
    the last day is kept."""
    raw = []
    for bucket in ("overdue", "today", "soon", "later"):
        for item in deadlines.get(bucket) or []:
            due = _date_or_none(item.get("due"))
            if due is None:
                continue
            title = item.get("title") or ""
            key = _deadline_key(item)
            source = item.get("source") or ""
            if due < day:
                # Overdue: ONE catch-up session today, never spread.
                if (day.isoformat(), key) not in frozen:
                    raw.append({
                        "date": day, "due": due,
                        "topic": "Catch up: %s" % title,
                        "minutes": _CATCH_UP_MINUTES,
                        "deadline_key": key, "source": source,
                    })
                continue
            budget = _STUDY_BUDGETS.get(source, 120)
            n_days = (due - day).days + 1
            base, rem = divmod(budget, n_days)
            for i in range(n_days):
                minutes = base + (rem if i == n_days - 1 else 0)
                if minutes <= 0:
                    continue
                d = day + timedelta(days=i)
                if (d.isoformat(), key) in frozen:
                    continue
                raw.append({
                    "date": d, "due": due, "topic": title,
                    "minutes": minutes, "deadline_key": key,
                    "source": source,
                })
    # Chronological, earliest deadline first within a day, then topic:
    # the earliest deadline gets first claim on a day's capped room.
    raw.sort(key=lambda s: (s["date"], s["due"], s["topic"].lower(),
                            s["deadline_key"]))
    return raw


def _place_with_cap(raw, cap, day_totals, frozen):
    """Place raw sessions under the per-day cap.

    ``day_totals`` maps date -> minutes already booked that day
    (seeded with preserved done rows); ``frozen`` is the set of
    (date, deadline_key) pairs belonging to done rows, which are
    never added to. Returns {(date, deadline_key): {"topic",
    "minutes", "source"}} for the NEW sessions only. Overflow is
    pushed to the next day with room BEFORE the session's deadline;
    leftover that fits nowhere before the deadline stays on the
    deadline day itself (overdue catch-ups have no day before their
    deadline, so they stay today)."""
    placed = {}

    def _add(d, key, topic, source, minutes):
        slot = placed.get((d, key))
        if slot is None:
            placed[(d, key)] = {"topic": topic, "minutes": minutes,
                                "source": source}
        else:
            slot["minutes"] += minutes
        day_totals[d] = day_totals.get(d, 0) + minutes

    for s in raw:
        key = s["deadline_key"]
        d, due = s["date"], s["due"]
        remaining = s["minutes"]
        # Primary day.
        room = cap - day_totals.get(d, 0)
        take = max(0, min(remaining, room))
        if take > 0 and (d, key) not in frozen:
            _add(d, key, s["topic"], s["source"], take)
            remaining -= take
        # Push the excess forward, one day at a time, up to the due
        # date. A day holding a done session for THIS deadline is
        # skipped: merging into it would change its frozen minutes.
        nxt = d + timedelta(days=1)
        while remaining > 0 and nxt <= due:
            if (nxt, key) not in frozen:
                room = cap - day_totals.get(nxt, 0)
                take = max(0, min(remaining, room))
                if take > 0:
                    _add(nxt, key, s["topic"], s["source"], take)
                    remaining -= take
            nxt += timedelta(days=1)
        # Leftover: no day before the deadline had room. It stays on
        # the deadline day itself (for an overdue catch-up, whose due
        # date already passed, that is today).
        if remaining > 0:
            target = due if due >= d else d
            if (target, key) in frozen:
                target = d
            _add(target, key, s["topic"], s["source"], remaining)
    return placed


def build_plan(conn, user, ref_date=None):
    """(Re)build this user's study plan from their CURRENT real
    deadlines (``list_deadlines``) and store it in zt_study_plan.

    Done=1 rows with plan_date >= today are preserved exactly
    (matched by (plan_date, deadline_key); flag and minutes kept)
    and count towards their day's cap. Past-date rows are left
    untouched. Future undone rows are deleted and regenerated.
    Returns the fresh plan dict (see load_study_plan)."""
    day = _resolve_ref_date(ref_date)
    user_id = _user_id(user)
    _ensure_study_tables(conn)
    cap = _get_minutes_per_day(conn, user_id)
    today_str = day.isoformat()

    # Preserve done rows first: they are never deleted, and their
    # minutes occupy their day's capped room.
    done_rows = []
    try:
        done_rows = conn.execute(
            "SELECT plan_date, deadline_key, minutes FROM zt_study_plan "
            "WHERE user_id=? AND plan_date>=? AND done=1",
            (user_id, today_str)).fetchall()
    except Exception:
        done_rows = []
    frozen = set()
    day_totals = {}
    for row in done_rows:
        d = dict(row)
        frozen.add((d["plan_date"], d.get("deadline_key") or ""))
        day_totals[_date.fromisoformat(d["plan_date"])] = \
            day_totals.get(_date.fromisoformat(d["plan_date"]), 0) + \
            (d.get("minutes") or 0)

    # Future undone rows are regenerated from scratch.
    try:
        conn.execute(
            "DELETE FROM zt_study_plan WHERE user_id=? AND plan_date>=? "
            "AND done=0", (user_id, today_str))
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass

    deadlines = list_deadlines(conn, user, day)
    raw = _raw_plan_sessions(deadlines, day, frozen)
    placed = _place_with_cap(raw, cap, day_totals, frozen)
    for (d, key), s in sorted(placed.items()):
        try:
            conn.execute(
                "INSERT INTO zt_study_plan "
                "(user_id, plan_date, topic, minutes, deadline_key, source, done) "
                "VALUES (?, ?, ?, ?, ?, ?, 0)",
                (user_id, d.isoformat(), s["topic"], s["minutes"], key,
                 s["source"]))
        except Exception:
            continue
    try:
        conn.commit()
    except Exception:
        pass
    return load_study_plan(conn, user_id, day)


def _rebuild_study_plan(conn, user, ref_date=None):
    """Shared internal rebuild: snapshot the stored plan, rebuild it,
    snapshot again. Returns (plan, changed, new_deadlines) where
    changed compares the day/session set (ids ignored) and
    new_deadlines counts deadline_keys in the new plan that were not
    in the stored one. build_plan / _rebuild_study_plan is the ONE
    rebuild path — the routes, the scheduled replan and the mail-scan
    trigger all go through it."""
    day = _resolve_ref_date(ref_date)
    user_id = _user_id(user)
    old_plan = load_study_plan(conn, user_id, day)
    old_content = _plan_content(old_plan)
    old_keys = _plan_keys(old_plan)
    plan = build_plan(conn, user, day)
    new_content = _plan_content(plan)
    new_keys = _plan_keys(plan)
    return plan, old_content != new_content, len(new_keys - old_keys)


def run_study_replan(conn, user, payload, ref_date=None):
    """Scheduled action (daily 07:10 Dhaka): rebuild the plan from
    current deadlines. If the rebuild changed the plan AND at least
    one new deadline appeared since the last stored plan, write ONE
    notification via zt_common.notify_user (kind "zt_study",
    ref_token "study-plan:<date>" — the ref_token dedup means a
    re-run the same day never writes a second one). A first-ever
    build (no stored plan rows at all) does NOT notify: nothing was
    "new since the last plan" because there was no last plan.
    ``ref_date`` is a test seam (None = today Dhaka); a "date" key
    in ``payload`` is honoured the same way. Returns {"changed":
    bool, "new_deadlines": n, "days": n}, or None on failure."""
    try:
        if ref_date is None and isinstance(payload, dict):
            ref_date = payload.get("date")
        day = _resolve_ref_date(ref_date)
        user_id = _user_id(user)
        lang = _lang(user)
        _ensure_study_tables(conn)
        try:
            had_prior = conn.execute(
                "SELECT 1 FROM zt_study_plan WHERE user_id=? LIMIT 1",
                (user_id,)).fetchone() is not None
        except Exception:
            had_prior = False
        plan, changed, new_deadlines = _rebuild_study_plan(conn, user, day)
        if changed and new_deadlines > 0 and had_prior:
            if lang == "bn":
                ntitle = ("নতুন অ্যাসাইনমেন্টের জন্য আপনার পড়ার "
                          "পরিকল্পনা আপডেট হয়েছে")
                body = ("একটি নতুন অ্যাসাইনমেন্ট এসেছে, তাই আপনার "
                        "পড়ার পরিকল্পনা আপডেট করা হয়েছে।")
            else:
                ntitle = "Your study plan was updated for a new assignment"
                body = ("A new assignment arrived, so your study plan "
                        "was updated.")
            try:
                zt_common.notify_user(
                    conn, user_id, "zt_study", ntitle, body,
                    "#/v2/zerotouch",
                    ref_token="study-plan:%s" % day.isoformat())
            except Exception:
                pass
        return {"changed": changed, "new_deadlines": new_deadlines,
                "days": len(plan.get("days") or [])}
    except Exception:
        return None


# ---------------------------------------------------------------- FEATURE 3 routes

def get_plan(h, user, body, query, params):
    """GET /api/v2/zerotouch-daily/plan[?date=YYYY-MM-DD].
    Returns {"ok": True, "plan": {...}}. If no stored session exists
    for the coming 14 days, the plan is built first; otherwise the
    stored plan is returned as-is (rebuild via POST .../plan/rebuild
    to refresh it). Also ensures the daily study jobs exist."""
    conn = db.get_conn()
    try:
        raw_date = (query.get("date") or [None])[0] if query.get("date") else None
        try:
            date_str = clean_date(raw_date) if raw_date else zt_common.dhaka_today_str()
        except ValueError as e:
            return err(str(e), 400)
        _ensure_study_tables(conn)
        day = _date.fromisoformat(date_str)
        horizon = day + timedelta(days=_PLAN_HORIZON_DAYS - 1)
        row = None
        try:
            row = conn.execute(
                "SELECT 1 FROM zt_study_plan WHERE user_id=? AND "
                "plan_date>=? AND plan_date<=? LIMIT 1",
                (user["id"], date_str, horizon.isoformat())).fetchone()
        except Exception:
            row = None
        if row is None:
            plan = build_plan(conn, user, date_str)
        else:
            plan = load_study_plan(conn, user["id"], date_str)
        ensure_zt_jobs(conn, user)
        return ok({"plan": plan})
    finally:
        conn.close()


def rebuild_plan(h, user, body, query, params):
    """POST /api/v2/zerotouch-daily/plan/rebuild.
    Rebuilds from current deadlines and returns {"ok": True, "plan":
    {...}, "changed": bool} where changed is True when the day /
    session set differs from the stored plan. Also ensures the daily
    study jobs exist."""
    conn = db.get_conn()
    try:
        date_str = zt_common.dhaka_today_str()
        _ensure_study_tables(conn)
        plan, changed, _new = _rebuild_study_plan(conn, user, date_str)
        ensure_zt_jobs(conn, user)
        return ok({"plan": plan, "changed": changed})
    finally:
        conn.close()


def mark_plan_done(h, user, body, query, params):
    """POST /api/v2/zerotouch-daily/plan/done with body {id,
    done: true/false}. Marks ONLY the signed-in user's own session
    row (404 otherwise — unknown id or another user's id). Returns
    {"ok": True, "id": id, "done": bool}. Marking done is an ordinary
    in-app interaction, not a send / pay / post / delete."""
    conn = db.get_conn()
    try:
        body = body or {}
        try:
            sid = clean_int(body.get("id"), name="id", minimum=1)
        except ValueError as e:
            return err(str(e), 400)
        done_val = body.get("done", True)
        if not isinstance(done_val, bool):
            return err("done must be true or false", 400)
        _ensure_study_tables(conn)
        cur = conn.execute(
            "UPDATE zt_study_plan SET done=? WHERE id=? AND user_id=?",
            (1 if done_val else 0, sid, user["id"]))
        conn.commit()
        if cur.rowcount == 0:
            return err("study session not found", 404)
        return ok({"id": sid, "done": done_val})
    finally:
        conn.close()


# ================================================================ FEATURE 8
# Weather alerts — check_weather_alert / run_weather_evening +
# get_weather_alert / check_weather_alert_route. Engine only: no
# voice helper, no frontend poller, no notification-feed UI. The
# only outward write is one deduplicated notifications row (kind
# "zt_weather") via zt_common.notify_user, plus the zt_weather_checks
# / zt_weather_notices bookkeeping rows.
#
# RAIN RULE (the single explicit rule — see the module docstring):
#   will_rain = precipitation_probability_max >= 50%
#               OR precipitation_sum > 0.5 mm
# Probability reported = precipitation_probability_max (int 0-100,
# null when the API returns no probability field); expected_mm =
# precipitation_sum (float, null when the API returns no sum field).
# One field alone decides when the other is missing; when NEITHER
# field is readable for tomorrow the check FAILS (None) — a missing
# field is never read as "no rain".
# LOCATION: Dhaka (DHAKA_LAT, DHAKA_LON) — exactly the briefing's
# location, via the same shared fetcher (zt_common.fetch_openmeteo_
# daily, days=2); tomorrow is located by date string in daily["time"].
# EXACTLY-ONCE: zt_weather_notices UNIQUE(user_id, date), checked
# before notifying and written only after a successful notify, with
# the notify_user unread kind+ref_token dedup ("weather:<date>") as
# the second layer.
# ================================================================

# Rain-rule thresholds (documented in the module docstring).
_RAIN_PROB_MIN = 50    # probability >= 50% means rain is coming
_RAIN_MM_MIN = 0.5     # expected fall > 0.5 mm means rain is coming
_WEATHER_ALERT_LINK = "#/v2/zerotouch"


def _tomorrow_str(ref_date=None):
    """(today, tomorrow) as YYYY-MM-DD strings in Asia/Dhaka.
    ``ref_date`` is a test seam (None / 'YYYY-MM-DD' / date):
    None means today Dhaka; otherwise tomorrow is ref_date + 1 day.
    Pure date arithmetic — month/year boundaries and leap days fall
    out of timedelta, never hand-rolled."""
    today = _resolve_ref_date(ref_date)
    return today.isoformat(), (today + timedelta(days=1)).isoformat()


def _assess_tomorrow_rain(daily, tomorrow):
    """Pure rain-rule decision for ``tomorrow`` (YYYY-MM-DD) from one
    Open-Meteo ``daily`` dict. Returns {"will_rain": bool,
    "probability": int 0-100 or None, "expected_mm": float or None},
    or None when tomorrow's row cannot be assessed: daily is not a
    dict, the time list is missing, tomorrow is not in it, or
    NEITHER the probability nor the sum field has a readable number
    at tomorrow's index. A non-numeric / boolean / null field value
    counts as missing for that field; the other field alone then
    decides. Probability is rounded to the nearest whole percent and
    clamped to 0..100 (the API returns ints; the clamp only guards a
    malformed response)."""
    if not isinstance(daily, dict):
        return None
    times = daily.get("time")
    if not isinstance(times, list) or tomorrow not in times:
        return None
    idx = times.index(tomorrow)

    def _at(field):
        vals = daily.get(field)
        if not isinstance(vals, list) or idx >= len(vals):
            return None
        v = vals[idx]
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return None
        return v

    prob_raw = _at("precipitation_probability_max")
    mm_raw = _at("precipitation_sum")
    if prob_raw is None and mm_raw is None:
        return None
    prob = None
    if prob_raw is not None:
        prob = max(0, min(100, int(round(prob_raw))))
    mm = None
    if mm_raw is not None:
        mm = float(mm_raw)
    will_rain = ((prob is not None and prob >= _RAIN_PROB_MIN)
                 or (mm is not None and mm > _RAIN_MM_MIN))
    return {"will_rain": will_rain, "probability": prob,
            "expected_mm": mm}


def _fetch_tomorrow_daily(fetch_fn=None):
    """The daily forecast dict for the Dhaka alert, or None on any
    failure. ``fetch_fn`` is a test seam: fn() -> daily dict-or-None
    (or raise — treated as a failure, never a crash). Live path: the
    SAME shared fetcher the briefing's fallback uses,
    zt_common.fetch_openmeteo_daily(DHAKA_LAT, DHAKA_LON, days=2) —
    two days so tomorrow's row is present. No other Open-Meteo URL
    exists in this module."""
    if fetch_fn is not None:
        try:
            got = fetch_fn()
        except Exception:
            return None
        return got if isinstance(got, dict) else None
    return zt_common.fetch_openmeteo_daily(DHAKA_LAT, DHAKA_LON, days=2)


def _weather_summary(assessment, lang):
    """One-line summary in the user's language. EN examples:
    "Rain expected tomorrow (70% chance, ~4 mm)" /
    "No rain expected tomorrow". BN uses Bengali digits and মিমি."""
    if not assessment.get("will_rain"):
        return ("আগামীকাল বৃষ্টির সম্ভাবনা নেই" if lang == "bn"
                else "No rain expected tomorrow")
    prob = assessment.get("probability")
    mm = assessment.get("expected_mm")
    if lang == "bn":
        parts = []
        if prob is not None:
            parts.append("%s%% সম্ভাবনা" % str(prob).translate(_BN_DIGITS))
        if mm is not None:
            parts.append("~%s মিমি" % str(_fmt_mm(mm)).translate(_BN_DIGITS))
        detail = (" (%s)" % ", ".join(parts)) if parts else ""
        return "আগামীকাল বৃষ্টি হতে পারে%s" % detail
    parts = []
    if prob is not None:
        parts.append("%d%% chance" % prob)
    if mm is not None:
        parts.append("~%s mm" % _fmt_mm(mm))
    detail = (" (%s)" % ", ".join(parts)) if parts else ""
    return "Rain expected tomorrow%s" % detail


def _fmt_mm(mm):
    """Millimetres without a trailing '.0': 4.0 -> '4', 4.5 -> '4.5'."""
    s = ("%g" % float(mm))
    return s


def _weather_notification_text(assessment, tomorrow, lang):
    """(title, body) for the rain notification, naming tomorrow's
    date + probability + expected mm in the user's language. The
    date is formatted the same way as the deadline warnings
    (_format_due_date). A missing field is simply left out — the
    other one is always present when will_rain is True, because at
    least one rule must have fired."""
    due_fmt = _format_due_date(tomorrow, lang)
    prob = assessment.get("probability")
    mm = assessment.get("expected_mm")
    if lang == "bn":
        title = "আগামীকাল বৃষ্টি হতে পারে — %s" % due_fmt
        parts = []
        if prob is not None:
            parts.append("%s%% সম্ভাবনা" % str(prob).translate(_BN_DIGITS))
        if mm is not None:
            parts.append("~%s মিমি" % str(_fmt_mm(mm)).translate(_BN_DIGITS))
        body = "আগামীকাল (%s) বৃষ্টি হতে পারে: %s।" % (
            due_fmt, ", ".join(parts))
        return title, body
    title = "Rain expected tomorrow — %s" % due_fmt
    parts = []
    if prob is not None:
        parts.append("%d%% chance" % prob)
    if mm is not None:
        parts.append("~%s mm" % _fmt_mm(mm))
    body = "Rain is expected tomorrow (%s): %s." % (
        due_fmt, ", ".join(parts))
    return title, body


def _ensure_weather_tables(conn):
    """CREATE IF NOT EXISTS for the two Feature 8 tables (TABLES[5:])."""
    try:
        for stmt in TABLES[5:7]:
            conn.execute(stmt)
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass


def _record_weather_check(conn, user_id, tomorrow, assessment):
    """INSERT OR REPLACE one zt_weather_checks row for (user,
    tomorrow). Returns the checked_at timestamp (Dhaka ISO) that
    was stored, or None on failure. A failed record never breaks
    the check itself."""
    checked_at = zt_common.dhaka_now().isoformat()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO zt_weather_checks "
            "(user_id, date, will_rain, probability, expected_mm, checked_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, tomorrow, 1 if assessment.get("will_rain") else 0,
             assessment.get("probability"), assessment.get("expected_mm"),
             checked_at))
        conn.commit()
        return checked_at
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        return None


def _load_weather_check(conn, user_id, date_str):
    """Stored check row for (user, date) as a dict, or None."""
    if not _table_exists(conn, "zt_weather_checks"):
        return None
    try:
        row = conn.execute(
            "SELECT date, will_rain, probability, expected_mm, checked_at "
            "FROM zt_weather_checks WHERE user_id=? AND date=?",
            (user_id, date_str)).fetchone()
    except Exception:
        return None
    if row is None:
        return None
    d = dict(row)
    return {"date": d.get("date"), "will_rain": bool(d.get("will_rain")),
            "probability": d.get("probability"),
            "expected_mm": d.get("expected_mm"),
            "checked_at": d.get("checked_at")}


def _already_notified(conn, user_id, tomorrow):
    """True when a zt_weather_notices row already exists for
    (user, tomorrow) — the durable exactly-once guard."""
    if not _table_exists(conn, "zt_weather_notices"):
        return False
    try:
        row = conn.execute(
            "SELECT 1 FROM zt_weather_notices WHERE user_id=? AND date=?",
            (user_id, tomorrow)).fetchone()
    except Exception:
        return False
    return row is not None


def _assess_and_record(conn, user, ref_date=None, fetch_fn=None):
    """Shared live step for GET and POST /check: fetch tomorrow's
    forecast, assess it, record the check. Returns (tomorrow,
    assessment, checked_at) — assessment is the
    _assess_tomorrow_rain dict — or None on ANY failure (fetch
    failed / tomorrow unassessable). Nothing is recorded on
    failure: a failed check leaves no checked_at behind."""
    _today, tomorrow = _tomorrow_str(ref_date)
    _ensure_weather_tables(conn)
    daily = _fetch_tomorrow_daily(fetch_fn)
    assessment = _assess_tomorrow_rain(daily, tomorrow) if daily else None
    if assessment is None:
        return None
    checked_at = _record_weather_check(conn, _user_id(user), tomorrow,
                                       assessment)
    return tomorrow, assessment, checked_at


def check_weather_alert(conn, user, ref_date=None, fetch_fn=None):
    """Check-and-notify core, shared by POST .../check and the
    scheduled evening run. ``ref_date`` / ``fetch_fn`` are test
    seams (None = today Dhaka / live Open-Meteo).

    Returns {"date", "will_rain", "probability", "expected_mm",
    "summary", "checked_at", "notified"} — or None when the fetch
    or the assessment failed (fetch failure / tomorrow missing /
    neither precipitation field readable). On failure nothing is
    recorded and nothing is notified. When rain is coming, ONE
    notification is written (kind "zt_weather", link
    "#/v2/zerotouch", ref_token "weather:<tomorrow>") unless a
    zt_weather_notices row already exists for (user, tomorrow);
    the notice row is written only after a successful notify, so a
    failed notify is retried on the next run instead of being
    silently lost. When no rain is coming, notified is False and no
    notification or notice row is written."""
    try:
        got = _assess_and_record(conn, user, ref_date, fetch_fn)
        if got is None:
            return None
        tomorrow, assessment, checked_at = got
        lang = _lang(user)
        user_id = _user_id(user)
        result = {
            "date": tomorrow,
            "will_rain": assessment["will_rain"],
            "probability": assessment["probability"],
            "expected_mm": assessment["expected_mm"],
            "summary": _weather_summary(assessment, lang),
            "checked_at": checked_at,
            "notified": False,
        }
        if not assessment["will_rain"]:
            return result
        if _already_notified(conn, user_id, tomorrow):
            return result
        title, body = _weather_notification_text(assessment, tomorrow,
                                                 lang)
        try:
            nid = zt_common.notify_user(
                conn, user_id, "zt_weather", title, body,
                _WEATHER_ALERT_LINK,
                ref_token="weather:%s" % tomorrow)
        except Exception:
            nid = None
        if nid is None:
            return result
        try:
            conn.execute(
                "INSERT OR IGNORE INTO zt_weather_notices "
                "(user_id, date) VALUES (?, ?)",
                (user_id, tomorrow))
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
        result["notified"] = True
        return result
    except Exception:
        return None


def run_weather_evening(conn, user, payload, ref_date=None,
                        fetch_fn=None):
    """Scheduled action (daily 20:00 Dhaka): the same
    check-and-notify as POST .../check. ``ref_date`` is honoured
    from the payload's "date" key as well (mirrors
    run_study_replan). Returns {"date", "will_rain", "notified"},
    or None on fetch/assessment failure. The exactly-once guard is
    the same zt_weather_notices row, so a re-run the same evening
    never notifies twice."""
    try:
        if ref_date is None and isinstance(payload, dict):
            ref_date = payload.get("date")
        result = check_weather_alert(conn, user, ref_date=ref_date,
                                     fetch_fn=fetch_fn)
        if result is None:
            return None
        return {"date": result["date"],
                "will_rain": result["will_rain"],
                "notified": result["notified"]}
    except Exception:
        return None


# ---------------------------------------------------------------- FEATURE 8 routes

def _require_user(user):
    """(status, payload) 401 when no signed-in user, else None.
    Mirrors mod_zerotouch_mail._require_user; the server also
    enforces auth before dispatch, this is the handler-level guard
    the Feature 7 tests drive directly."""
    if not user or not isinstance(user, dict) or not user.get("id"):
        return err("unauthenticated", 401)
    return None


def get_weather_alert(h, user, body, query, params):
    """GET /api/v2/zerotouch-daily/weather-alert.
    Live Open-Meteo check for tomorrow (Dhaka): returns {"ok": True,
    "weather_alert": {"date", "will_rain", "probability",
    "expected_mm", "summary", "checked_at"}}. Read-only — it never
    notifies. The check is recorded in zt_weather_checks, so
    checked_at is the timestamp of this check. On ANY fetch or
    assessment failure returns 502 {"ok": False, "error": "weather
    unavailable"} and records nothing — a forecast is never
    invented. Also ensures the daily jobs exist."""
    denied = _require_user(user)
    if denied:
        return denied
    conn = db.get_conn()
    try:
        got = _assess_and_record(conn, user)
        if got is None:
            return err("weather unavailable", 502)
        tomorrow, assessment, checked_at = got
        ensure_zt_jobs(conn, user)
        return ok({"weather_alert": {
            "date": tomorrow,
            "will_rain": assessment["will_rain"],
            "probability": assessment["probability"],
            "expected_mm": assessment["expected_mm"],
            "summary": _weather_summary(assessment, _lang(user)),
            "checked_at": checked_at,
        }})
    finally:
        conn.close()


def check_weather_alert_route(h, user, body, query, params):
    """POST /api/v2/zerotouch-daily/weather-alert/check.
    Runs the check and, when rain is coming tomorrow, creates ONE
    notification (kind "zt_weather"). Returns {"ok": True,
    "will_rain": bool, "notified": bool}. A retry the same evening
    returns notified False with no second notification. On ANY fetch
    or assessment failure returns 502 {"ok": False, "error":
    "weather unavailable"}. Also ensures the daily jobs exist."""
    denied = _require_user(user)
    if denied:
        return denied
    conn = db.get_conn()
    try:
        result = check_weather_alert(conn, user)
        if result is None:
            return err("weather unavailable", 502)
        ensure_zt_jobs(conn, user)
        return ok({"will_rain": result["will_rain"],
                   "notified": result["notified"]})
    finally:
        conn.close()


# ================================================================ FEATURE 9
# News digest + birthday reminders — _fetch_news_digest /
# run_news_digest + list_birthdays / add_birthday / delete_birthday
# / run_birthday_watch + get_news_digest / get_birthdays /
# add_birthday_route / delete_birthday_route. Engine only: no voice
# helper, no frontend poller, no notification-feed UI. The only
# outward writes are deduplicated notifications rows (kind
# "zt_news" / "zt_birthday") via zt_common.notify_user, plus the
# zt_birthday_notices exactly-once rows.
#
# NEWS: live RSS via the SAME shared fetcher the briefing uses
# (zt_common.fetch_rss_items) from the SAME two verified feeds
# (NEWS_FEEDS). Deduped by link (first occurrence wins), newest
# first by parsed pubDate, undated items after the dated ones, up
# to 10 per feed / 20 total. A feed counts as a listed source only
# when it contributed at least one item — a feed that fails (or
# returns nothing usable) is simply absent from ``sources``. When
# NO feed contributes anything the fetch returns None: the route
# answers 502 "news unavailable" and the scheduled run notifies
# nothing — a headline is never invented. The digest is computed
# LIVE on every call; there is no zt_news_digest cache table. The
# ``date`` the route takes only labels the digest (RSS has no
# archive — the items are always the latest live ones).
#
# BIRTHDAYS: stored only from the user's own input — the feature
# shows an honest empty state until Shuvro adds birthdays, and
# NEVER invents one. Validation (see _validate_birthday_fields):
# name trimmed, non-empty, max 100 chars; month 1-12; day valid
# for the month (Feb 29 allowed — a real date); year optional,
# 1900-current year when given. Duplicates (same user, same name
# case-insensitive, same month+day) are a 400 "birthday already
# exists", enforced in code with LOWER(name) because SQLite UNIQUE
# on TEXT is case-sensitive. next_date is the next occurrence of
# the month/day on or after today; a Feb 29 birthday is observed
# on 28 Feb in non-leap years so it never vanishes for a year.
# Reminders fire for days_until 0 ("today"), 1 ("1d") and 7
# ("7d") only. Exactly-once per (birthday, next_date, window):
# zt_birthday_notices UNIQUE(user_id, birthday_id, next_date,
# window) is checked before notifying and inserted only after a
# successful notify; a failed notify writes no row, so the next
# run retries. notify_user's unread ref_token dedup is the second
# layer.
# ================================================================

def _fetch_news_digest(news_fn=None, date_str=None):
    """Live news digest for ``date_str`` (YYYY-MM-DD, default today
    Dhaka). Returns {"date", "items": [{title, link, source,
    published_at}], "sources": [feed display names that contributed
    at least one item]}, or None when no feed contributed anything
    (all feeds failed, or every item was unusable). ``news_fn`` is
    a test seam: fn(url) -> [items] or raise; the live path is
    zt_common.fetch_rss_items — the SAME fetcher the briefing uses,
    never a second RSS fetcher. ``published_at`` is the parsed
    pubDate as ISO when it parses, else the raw pubDate string,
    else "". The date only labels the digest: RSS has no archive,
    so the items are always the latest live ones."""
    fetch = news_fn if news_fn is not None else zt_common.fetch_rss_items
    date_str = date_str or zt_common.dhaka_today_str()
    seen, scored, sources = set(), [], []
    for url in NEWS_FEEDS:
        try:
            got = fetch(url)
        except Exception:
            got = []
        if not isinstance(got, list):
            continue
        contributed = False
        for item in got:
            if not isinstance(item, dict):
                continue
            title = (item.get("title") or "").strip()
            link = (item.get("link") or "").strip()
            if not title:
                continue
            key = link if link else title
            if key in seen:
                continue
            seen.add(key)
            contributed = True
            dt = _parse_pubdate(item.get("published") or "")
            published_at = dt.isoformat() if dt is not None \
                else (item.get("published") or "").strip()
            scored.append({
                "title": title, "link": link,
                "source": NEWS_SOURCE_NAMES.get(url, url),
                "published_at": published_at, "_dt": dt})
        if contributed:
            sources.append(NEWS_SOURCE_NAMES.get(url, url))
    if not scored:
        return None
    dated = [it for it in scored if it["_dt"] is not None]
    undated = [it for it in scored if it["_dt"] is None]
    dated.sort(key=lambda it: it["_dt"], reverse=True)
    ordered = dated + undated
    items = [{k: it[k] for k in ("title", "link", "source",
                                 "published_at")}
             for it in ordered[:MAX_NEWS_DIGEST]]
    return {"date": date_str, "items": items, "sources": sources}


def _ensure_birthday_tables(conn):
    """CREATE IF NOT EXISTS for the two Feature 9 tables (TABLES[7:])."""
    try:
        for stmt in TABLES[7:9]:
            conn.execute(stmt)
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass


def _validate_birthday_fields(name, month, day, year=None):
    """Clean (name, month, day, year) or raise ValueError with a
    clear message. Name: text, trimmed, non-empty, max 100 chars.
    Month: 1-12. Day: 1-31 AND a real day of that month — checked
    against leap year 2024, so Feb 29 passes (it is a real date)
    while Feb 30 and Apr 31 fail. Year: optional (None, or "" which
    means "not given"); when given it must be 1900-current year
    (Dhaka)."""
    if not isinstance(name, str):
        raise ValueError("name must be text")
    name = name.strip()
    if not name:
        raise ValueError("name is required")
    if len(name) > 100:
        raise ValueError("name is too long (max 100 characters)")
    month = clean_int(month, name="month", minimum=1, maximum=12)
    day = clean_int(day, name="day", minimum=1, maximum=31)
    try:
        _date(2024, month, day)
    except ValueError:
        raise ValueError("day is not valid for that month")
    if year is None or year == "":
        year = None
    else:
        current_year = zt_common.dhaka_now().year
        year = clean_int(year, name="year", minimum=1900,
                         maximum=current_year)
    return name, month, day, year


def add_birthday(conn, user, name, month, day, year=None):
    """Insert one birthday for this user. Raises ValueError on
    invalid fields, or on a duplicate — same user, same name
    case-insensitive, same month+day — with the message "birthday
    already exists". The check uses LOWER(name) in SQL because the
    table's UNIQUE(user_id, name, month, day) is case-sensitive on
    TEXT. Returns {"id", "name", "month", "day", "year"}."""
    user_id = _user_id(user)
    name, month, day, year = _validate_birthday_fields(
        name, month, day, year)
    _ensure_birthday_tables(conn)
    row = conn.execute(
        "SELECT 1 FROM zt_birthdays WHERE user_id=? "
        "AND LOWER(name)=LOWER(?) AND month=? AND day=?",
        (user_id, name, month, day)).fetchone()
    if row is not None:
        raise ValueError("birthday already exists")
    cur = conn.execute(
        "INSERT INTO zt_birthdays (user_id, name, month, day, year) "
        "VALUES (?, ?, ?, ?, ?)",
        (user_id, name, month, day, year))
    conn.commit()
    return {"id": cur.lastrowid, "name": name, "month": month,
            "day": day, "year": year}


def delete_birthday(conn, user, birthday_id):
    """Delete one of this user's OWN birthdays. Returns True, or
    False when the id is unknown, not a number, or belongs to
    another user — all three are a 404 at the route, so no
    ownership information leaks. The row is removed; its
    zt_birthday_notices rows (if any) are left in place — they are
    keyed by birthday_id and can never fire again, because the
    watch only notifies birthdays that still exist."""
    try:
        bid = clean_int(birthday_id, name="id", minimum=1)
    except ValueError:
        return False
    _ensure_birthday_tables(conn)
    cur = conn.execute(
        "DELETE FROM zt_birthdays WHERE id=? AND user_id=?",
        (bid, _user_id(user)))
    conn.commit()
    return cur.rowcount > 0


def _next_birthday_date(month, day, ref):
    """Next occurrence of (month, day) on or after ``ref`` (a date
    object). Pure date arithmetic — month/year boundaries fall out
    of the year loop, never hand-rolled. A Feb 29 birthday is
    observed on 28 Feb in non-leap years, so it never vanishes for
    a whole year: e.g. from 2027-02-27 the next leap-day birthday
    is 2027-02-28, and from 2027-03-01 it is 2028-02-29."""
    year = ref.year
    while True:
        try:
            cand = _date(year, month, day)
        except ValueError:
            cand = _date(year, 2, 28)
        if cand >= ref:
            return cand
        year += 1


def list_birthdays(conn, user, ref_date=None):
    """{"upcoming": [...], "all": [...]} for this user, relative to
    ``ref_date`` (default today Dhaka). ``upcoming`` = birthdays
    whose next occurrence is within 30 days (days_until 0..30),
    each {"id", "name", "month", "day", "year", "next_date",
    "days_until"}, sorted by days_until then name. ``all`` = every
    birthday as {"id", "name", "month", "day", "year"}, sorted by
    name (case-insensitive). Empty when none were added — an honest
    empty state, never an invented birthday. Read-only."""
    day = _resolve_ref_date(ref_date)
    user_id = _user_id(user)
    if not _table_exists(conn, "zt_birthdays"):
        return {"upcoming": [], "all": []}
    try:
        rows = conn.execute(
            "SELECT id, name, month, day, year FROM zt_birthdays "
            "WHERE user_id=?", (user_id,)).fetchall()
    except Exception:
        return {"upcoming": [], "all": []}
    all_items, upcoming = [], []
    for row in rows:
        d = dict(row)
        item = {"id": d["id"], "name": d.get("name") or "",
                "month": d["month"], "day": d["day"],
                "year": d.get("year")}
        all_items.append(item)
        nxt = _next_birthday_date(d["month"], d["day"], day)
        days_until = (nxt - day).days
        if days_until <= 30:
            upcoming.append({"id": d["id"], "name": d.get("name") or "",
                             "month": d["month"], "day": d["day"],
                             "year": d.get("year"),
                             "next_date": nxt.isoformat(),
                             "days_until": days_until})
    all_items.sort(key=lambda it: (it["name"].lower(), it["name"]))
    upcoming.sort(key=lambda it: (it["days_until"],
                                  it["name"].lower(), it["name"]))
    return {"upcoming": upcoming, "all": all_items}


def _birthday_notification_text(name, next_date_str, days_until, lang):
    """(title, body) for a birthday reminder, naming the person +
    the date + the days until it, in the user's language. The date
    is formatted the same way as the deadline warnings
    (_format_due_date)."""
    due_fmt = _format_due_date(next_date_str, lang)
    if lang == "bn":
        days_bn = str(days_until).translate(_BN_DIGITS)
        if days_until == 0:
            return ("%s-এর জন্মদিন আজ" % name,
                    "আজ %s-এর জন্মদিন (%s)।" % (name, due_fmt))
        if days_until == 1:
            return ("%s-এর জন্মদিন আগামীকাল" % name,
                    "আগামীকাল %s-এর জন্মদিন (%s)।" % (name, due_fmt))
        return ("%s-এর জন্মদিন %s দিন পর" % (name, days_bn),
                "%s-এর জন্মদিন %s — %s দিন পর।"
                % (name, due_fmt, days_bn))
    if days_until == 0:
        return ("%s's birthday is today" % name,
                "%s's birthday is today (%s)." % (name, due_fmt))
    if days_until == 1:
        return ("%s's birthday is tomorrow" % name,
                "%s's birthday is tomorrow (%s)." % (name, due_fmt))
    return ("%s's birthday is in %d days" % (name, days_until),
            "%s's birthday is on %s — %d days away."
            % (name, due_fmt, days_until))


def run_birthday_watch(conn, user, payload, ref_date=None):
    """Scheduled action (daily 07:25 Dhaka): for each of this user's
    birthdays that is 7 days away ("7d"), 1 day away ("1d") or
    TODAY ("today"), write ONE notification (kind "zt_birthday",
    link "#/v2/zerotouch", ref_token
    "birthday:<id>:<next_date>:<window>"). Exactly-once per
    (birthday, next_date, window): the zt_birthday_notices row is
    checked before notifying and inserted only after a successful
    notify, so a failed notify writes no row and the next run
    retries; a re-run after the notification was read or deleted
    still notifies nothing, because the notice row survives.
    ``ref_date`` is a test seam (None = today Dhaka); a "date" key
    in ``payload`` is honoured the same way. Returns {"date":
    today, "notified": n} (n = notifications created this run),
    or None on failure. No birthdays -> {"date": ..., "notified":
    0}, never an invented reminder."""
    try:
        if ref_date is None and isinstance(payload, dict):
            ref_date = payload.get("date")
        day = _resolve_ref_date(ref_date)
        user_id = _user_id(user)
        lang = _lang(user)
        _ensure_birthday_tables(conn)
        data = list_birthdays(conn, user, day)
        notified = 0
        for item in data["all"]:
            nxt = _next_birthday_date(item["month"], item["day"], day)
            days_until = (nxt - day).days
            window = _BIRTHDAY_WINDOWS.get(days_until)
            if window is None:
                continue
            next_str = nxt.isoformat()
            row = conn.execute(
                "SELECT 1 FROM zt_birthday_notices WHERE user_id=? "
                "AND birthday_id=? AND next_date=? AND window=?",
                (user_id, item["id"], next_str, window)).fetchone()
            if row is not None:
                continue
            title, body = _birthday_notification_text(
                item["name"], next_str, days_until, lang)
            try:
                nid = zt_common.notify_user(
                    conn, user_id, "zt_birthday", title, body,
                    _BIRTHDAY_LINK,
                    ref_token="birthday:%s:%s:%s"
                    % (item["id"], next_str, window))
            except Exception:
                nid = None
            if nid is None:
                continue
            try:
                conn.execute(
                    "INSERT OR IGNORE INTO zt_birthday_notices "
                    "(user_id, birthday_id, next_date, window) "
                    "VALUES (?, ?, ?, ?)",
                    (user_id, item["id"], next_str, window))
                conn.commit()
            except Exception:
                try:
                    conn.rollback()
                except Exception:
                    pass
                continue
            notified += 1
        return {"date": day.isoformat(), "notified": notified}
    except Exception:
        return None


def _news_digest_notification_text(digest, lang):
    """(title, body) for the news digest notification, naming the
    date + the story count + the top headline, in the user's
    language. The date is formatted the same way as the deadline
    warnings (_format_due_date)."""
    date_str = digest["date"]
    due_fmt = _format_due_date(date_str, lang)
    count = len(digest["items"])
    top = digest["items"][0]["title"]
    if lang == "bn":
        title = "%s-এর খবরের সারাংশ" % due_fmt
        body = ("%s-এর %sটি খবর। প্রধান খবর: %s।"
                % (due_fmt, str(count).translate(_BN_DIGITS), top))
        return title, body
    title = "Your news digest for %s" % due_fmt
    body = ("%d stories for %s. Top story: %s."
            % (count, due_fmt, top))
    return title, body


def run_news_digest(conn, user, payload, ref_date=None, news_fn=None):
    """Scheduled action (daily 07:20 Dhaka): fetch today's digest
    and write ONE notification (kind "zt_news", link
    "#/v2/zerotouch", ref_token "news:<date>") naming the date +
    the story count + the top headline. If ALL feeds fail, returns
    None: no notification, nothing recorded. The exactly-once
    layer is the notify_user unread ref_token dedup — the same
    layer the morning briefing relies on (the digest is computed
    live, so there is no cache row to guard with). ``ref_date`` /
    ``news_fn`` are test seams (None = today Dhaka / live RSS); a
    "date" key in ``payload`` is honoured the same way. Returns
    {"date", "count", "notified"}, or None when the digest could
    not be fetched. ``notified`` is False on a re-run the same day
    while the first notification is still unread (checked
    directly before notifying, because notify_user returns the
    existing row id on a dedup hit and cannot tell a re-notify
    from a fresh one). If the first notification was read or
    deleted, a same-day re-run notifies once more — the same
    limit the morning briefing has; the scheduler only runs this
    once a day, so that path needs a manual re-run."""
    try:
        if ref_date is None and isinstance(payload, dict):
            ref_date = payload.get("date")
        date_str = _resolve_ref_date(ref_date).isoformat()
        user_id = _user_id(user)
        lang = _lang(user)
        digest = _fetch_news_digest(news_fn=news_fn, date_str=date_str)
        if digest is None:
            return None
        ref_token = "news:%s" % date_str
        try:
            already = conn.execute(
                "SELECT 1 FROM notifications WHERE user_id=? "
                "AND kind='zt_news' AND ref_token=? AND is_read=0",
                (user_id, ref_token)).fetchone()
        except Exception:
            already = None
        if already is not None:
            return {"date": date_str, "count": len(digest["items"]),
                    "notified": False}
        title, body = _news_digest_notification_text(digest, lang)
        try:
            nid = zt_common.notify_user(
                conn, user_id, "zt_news", title, body,
                _NEWS_DIGEST_LINK,
                ref_token=ref_token)
        except Exception:
            nid = None
        return {"date": date_str, "count": len(digest["items"]),
                "notified": nid is not None}
    except Exception:
        return None


# ---------------------------------------------------------------- FEATURE 9 routes

def get_news_digest(h, user, body, query, params):
    """GET /api/v2/zerotouch-daily/news[?date=YYYY-MM-DD].
    Returns {"ok": True, "news": {"date", "items": [{title, link,
    source, published_at}], "sources": [...]}} from the live RSS
    feeds. The date only labels the digest (RSS has no archive);
    it defaults to today Dhaka and an invalid date is a 400. When
    every feed fails returns 502 {"ok": False, "error": "news
    unavailable"} — a headline is never invented. Also ensures the
    daily jobs exist."""
    denied = _require_user(user)
    if denied:
        return denied
    conn = db.get_conn()
    try:
        raw_date = (query.get("date") or [None])[0] if query.get("date") else None
        try:
            date_str = clean_date(raw_date) if raw_date else zt_common.dhaka_today_str()
        except ValueError as e:
            return err(str(e), 400)
        digest = _fetch_news_digest(date_str=date_str)
        if digest is None:
            return err("news unavailable", 502)
        ensure_zt_jobs(conn, user)
        return ok({"news": digest})
    finally:
        conn.close()


def get_birthdays(h, user, body, query, params):
    """GET /api/v2/zerotouch-daily/birthdays.
    Returns {"ok": True, "birthdays": {"upcoming": [...], "all":
    [...]}} for the signed-in user. Empty (upcoming [], all []) when
    no birthday was added — an honest empty state, never invented.
    Also ensures the daily jobs exist."""
    denied = _require_user(user)
    if denied:
        return denied
    conn = db.get_conn()
    try:
        _ensure_birthday_tables(conn)
        ensure_zt_jobs(conn, user)
        return ok({"birthdays": list_birthdays(conn, user)})
    finally:
        conn.close()


def add_birthday_route(h, user, body, query, params):
    """POST /api/v2/zerotouch-daily/birthdays with body {name, month,
    day, year?}. Returns {"ok": True, "birthday": {"id", "name",
    "month", "day", "year"}}. Invalid fields or a duplicate (same
    user, same name case-insensitive, same month+day) are a 400
    with a clear error. Also ensures the daily jobs exist."""
    denied = _require_user(user)
    if denied:
        return denied
    conn = db.get_conn()
    try:
        body = body or {}
        try:
            birthday = add_birthday(conn, user, body.get("name"),
                                    body.get("month"), body.get("day"),
                                    body.get("year"))
        except ValueError as e:
            return err(str(e), 400)
        ensure_zt_jobs(conn, user)
        return ok({"birthday": birthday})
    finally:
        conn.close()


def delete_birthday_route(h, user, body, query, params):
    """DELETE /api/v2/zerotouch-daily/birthdays/{id}. Deletes ONLY
    the signed-in user's own birthday (404 otherwise — unknown id,
    non-numeric id, or another user's id). Returns {"ok": True,
    "deleted": True}."""
    denied = _require_user(user)
    if denied:
        return denied
    conn = db.get_conn()
    try:
        bid = (params or {}).get("id")
        if not delete_birthday(conn, user, bid):
            return err("birthday not found", 404)
        return ok({"deleted": True})
    finally:
        conn.close()


# FEATURE 3 scheduled action, registered here because run_study_replan
# is defined above (the earlier SCHEDULED_ACTIONS assignment predates
# it). The loader reads the final module-level value.
SCHEDULED_ACTIONS = {"zt_morning_briefing": run_morning_briefing,
                     "zt_study_replan": run_study_replan,
                     "zt_weather_evening": run_weather_evening,
                     "zt_news_digest": run_news_digest,
                     "zt_birthday_watch": run_birthday_watch}
# NOTE (2026-12-06 integration): zt_deadline_watch REMOVED — the
# deadline watcher fires via POST /api/deadlines/check-due, not a
# scheduled kind.
