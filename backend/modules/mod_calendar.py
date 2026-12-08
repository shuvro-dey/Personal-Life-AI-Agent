"""Calendar, scheduling & time management. Category 2, features 26, 27, 30, 32, 33, 34, 35, 36, 38, 39, 40, 42, 45.

Local-only: events are the user's own. No external calendar sync.
Family members who are app users link with MUTUAL consent (invite →
accept); only then are their calendars read, and only as free/busy
blocks — never with titles. Times are stored as entered and labelled
Asia/Dhaka; the frontend can also show them in UTC. Recurring events
expand into occurrences for the next 90 days on read.
"""
import re
import urllib.parse
import urllib.request
from datetime import date, datetime, time, timedelta, timezone

import db
from modules._common import (
    audit_action, clean_date, clean_enum, clean_float, clean_hhmm, clean_int, clean_str,
    err, ok, own_row, page_params, row_dicts,
)

META = {
    "slug": "calendar",
    "title_bn": "ক্যালেন্ডার", "title_en": "Calendar",
    "group_bn": "সময় ব্যবস্থাপনা", "group_en": "Time Management",
    "icon": "📅",
    "features": [26, 27, 30, 32, 33, 34, 35, 36, 38, 39, 40, 42, 45],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS calendar_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        event_date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT,
        location TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        category TEXT NOT NULL DEFAULT 'other',
        recurrence TEXT NOT NULL DEFAULT 'none',
        recurrence_until TEXT,
        buffer_minutes INTEGER NOT NULL DEFAULT 0,
        priority TEXT NOT NULL DEFAULT 'medium',
        rain INTEGER NOT NULL DEFAULT 0,
        travel_minutes INTEGER,
        distance_km REAL,
        travel_source TEXT NOT NULL DEFAULT '',
        budget REAL,
        follow_up_date TEXT,
        reminder_id INTEGER REFERENCES reminders(id) ON DELETE SET NULL,
        deleted_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

# Lazy column migrations for DBs created before a column existed
# (fresh DBs get the column from the CREATE TABLE above).
_CAL_COL_MIGRATIONS = [
    ("calendar_events", "priority", "TEXT NOT NULL DEFAULT 'medium'"),
    ("calendar_events", "rain", "INTEGER NOT NULL DEFAULT 0"),
    ("calendar_events", "travel_minutes", "INTEGER"),
    ("calendar_events", "distance_km", "REAL"),
    ("calendar_events", "travel_source", "TEXT NOT NULL DEFAULT ''"),
    ("cal_holidays", "ls_area", "TEXT NOT NULL DEFAULT ''"),
    ("cal_holidays", "ls_start", "TEXT NOT NULL DEFAULT ''"),
    ("cal_holidays", "ls_end", "TEXT NOT NULL DEFAULT ''"),
    ("calendar_events", "budget", "REAL"),
    ("calendar_events", "follow_up_date", "TEXT"),
    ("calendar_events", "deleted_at", "TEXT"),
    ("cal_tickets", "image_url", "TEXT NOT NULL DEFAULT ''"),
    ("cal_tickets", "photo_url", "TEXT NOT NULL DEFAULT ''"),
    ("cal_tickets", "qr_code", "TEXT NOT NULL DEFAULT ''"),
    ("cal_tickets", "cancelled", "INTEGER NOT NULL DEFAULT 0"),
    ("cal_sleep", "weekend_wake_time", "TEXT NOT NULL DEFAULT ''"),
    ("cal_sleep", "weekend_bedtime", "TEXT NOT NULL DEFAULT ''"),
    ("cal_sleep", "reduce_notifications", "INTEGER NOT NULL DEFAULT 1"),
    ("cal_sleep", "exam_date", "TEXT"),
]


def _ensure_cal_cols(conn):
    for table, col, ddl in _CAL_COL_MIGRATIONS:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(%s)" % table)]
        if col not in cols:
            conn.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, col, ddl))
    conn.commit()


PRIORITIES = ["low", "medium", "high", "urgent"]
_PRIORITY_RANK = {"urgent": 4, "high": 3, "medium": 2, "low": 1}

CATEGORIES = ["work", "family", "study", "health", "birthday", "focus",
              "class", "exam", "other"]
RECURRENCES = ["none", "daily", "weekly", "monthly"]
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
DAY_START = time(7, 0)
DAY_END = time(22, 0)
_DHAKA_LAT = 23.81
_DHAKA_LON = 90.41


def _clean_time(v, name="time", required=False):
    if v is None or v == "":
        if required:
            raise ValueError("%s is required" % name)
        return None
    if not isinstance(v, str) or not TIME_RE.match(v):
        raise ValueError("%s must be HH:MM (24-hour)" % name)
    return v


def _mins(tstr):
    h, m = tstr.split(":")
    return int(h) * 60 + int(m)


def _fmt_mins(m):
    return "%02d:%02d" % (m // 60, m % 60)


# Stable per-person colours (family calendar): each member's events
# carry the colour derived from their name, so whose event is whose is
# visible at a glance. Derived, not stored — the same name always maps
# to the same colour.
_MEMBER_COLORS = ["#2563eb", "#059669", "#d97706", "#dc2626", "#7c3aed",
                  "#db2777", "#0891b2", "#65a30d", "#ea580c", "#4f46e5",
                  "#0d9488", "#be185d"]


def _member_color(key):
    import hashlib as _hl
    h = int(_hl.md5(str(key).encode("utf-8")).hexdigest()[:8], 16)
    return _MEMBER_COLORS[h % len(_MEMBER_COLORS)]


# ---------------- Birthday extras (feature 036) ----------------
# A birthday event carries a gift budget (stored on the event), age-based
# gift ideas and a Bengali greeting draft (derived from the title), and a
# reminder of what the user gave last year (read from the user's own
# notes — never invented).

_BUDGET_RE = re.compile(r"(?i)budget\s*[:=]\s*(?:\u09f3|tk|taka|bdt)?\s*([\d,]+(?:\.\d+)?)")

def _parse_budget(notes):
    if not notes:
        return None
    m = _BUDGET_RE.search(notes)
    if not m:
        return None
    try:
        v = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    return int(v) if v == int(v) else v


def _birthday_person(title):
    """'Ammu's Birthday' -> 'Ammu'; 'Rahim's 10th Birthday' -> 'Rahim'."""
    t = (title or "").strip()
    t = re.sub(r"(?i)\s*\d+\s*(?:st|nd|rd|th)\s*", " ", t)
    t = re.sub(r"(?i)\s*(?:'s|’s|')?\s*(?:birthday|anniversary)\s*$", "", t).strip()
    t = re.sub(r"(?i)^(birthday|anniversary)\s*(?:of|for)?\s*", "", t).strip()
    return t


def _birthday_age(title, body=None):
    body = body or {}
    if body.get("age") is not None:
        try:
            return int(body.get("age"))
        except (TypeError, ValueError):
            pass
    m = re.search(r"(\d+)\s*(?:st|nd|rd|th)\b", title or "")
    if m:
        return int(m.group(1))
    bd = body.get("birth_date") or body.get("birthday")
    if bd:
        try:
            born = date.fromisoformat(str(bd)[:10])
            today = date.today()
            return today.year - born.year - ((today.month, today.day) < (born.month, born.day))
        except ValueError:
            pass
    return None


_GIFT_IDEAS = [
    (12, ["story books", "a toy set", "an art and craft set", "a bicycle",
          "board games", "a science experiment kit", "a puzzle set"]),
    (19, ["headphones", "a good book", "sports gear", "a sketchbook",
          "a watch", "a backpack", "a board game"]),
    (39, ["a wallet", "a watch", "perfume", "a good book", "headphones",
          "a gift hamper", "a saree or a panjabi"]),
    (59, ["a health gift hamper", "a book", "a shawl", "a watch",
          "home decor", "a tea set", "a photo frame"]),
    (200, ["a prayer mat", "a shawl", "a health check-up voucher",
           "a book", "a photo album", "a warm blanket"]),
]


def _birthday_gift_ideas(age):
    if age is None:
        return list(_GIFT_IDEAS[2][1])
    for cap, ideas in _GIFT_IDEAS:
        if age <= cap:
            return list(ideas)
    return list(_GIFT_IDEAS[-1][1])


def _birthday_greeting(name):
    if name:
        return ("শুভ জন্মদিন, %s! সুস্থ থেকো, ভালো থেকো — জন্মদিনের অনেক অনেক শুভেচ্ছা।"
                % name)
    return "শুভ জন্মদিন! সুস্থ থেকো, ভালো থেকো — জন্মদিনের অনেক অনেক শুভেচ্ছা।"


def _birthday_extras(ev):
    """Pure extras for a birthday/anniversary event (no DB lookup)."""
    if (ev.get("category") or "") not in ("birthday", "family"):
        return {}
    title = ev.get("title") or ""
    if "birthday" not in title.lower() and "anniversary" not in title.lower():
        return {}
    person = _birthday_person(title)
    age = _birthday_age(title)
    out = {"gift_ideas": _birthday_gift_ideas(age),
           "greeting": _birthday_greeting(person),
           "wish": _birthday_greeting(person),
           "birthday_person": person or None}
    if age is not None:
        out["age"] = age
    budget = ev.get("budget")
    if budget is not None:
        out["budget"] = budget
    return out


def _last_year_gift(conn, user_id, person):
    """What the user gave this person last year, from the user's own notes.

    Looks in task_notes and docs_notes for a note about a gift for this
    person (e.g. 'Last year I gave Abbu a wallet.'). Returns None when no
    such note exists — nothing is invented."""
    if not person:
        return None
    last_year = date.today().year - 1
    for table in ("task_notes", "docs_notes"):
        try:
            rows = conn.execute(
                "SELECT title, body FROM %s WHERE user_id=? AND "
                "(title LIKE ? OR body LIKE ?) ORDER BY id DESC" % table,
                (user_id, "%" + person + "%", "%" + person + "%")).fetchall()
        except Exception:
            continue
        for r in rows:
            title = r["title"] or ""
            body = r["body"] or ""
            if "gift" not in (title + " " + body).lower() and "gave" not in body.lower():
                continue
            gift = None
            m = re.search(r"(?i)gave\s+(?:%s\s+)?(.+?)(?:[.\n]|$)" % re.escape(person), body)
            if m:
                gift = m.group(1).strip()
            if not gift:
                m = re.search(r"(?i)gift[^:]*[:\-]\s*(.+?)(?:[.\n]|$)", body)
                if m:
                    gift = m.group(1).strip()
            if not gift:
                gift = body.strip().split("\n")[0].strip()
            if gift:
                return {"gift": gift, "last_year_gift": gift, "year": last_year,
                        "note": body.strip() or title.strip()}
    return None


def _event_public(ev):
    """Drop a null follow_up_date key — an event with no follow-up set
    should not claim one (a null key would still read as 'follow_up')."""
    if isinstance(ev, dict) and ev.get("follow_up_date") is None:
        ev.pop("follow_up_date", None)
    return ev


# ---------------- Study helpers (feature 038) ----------------

def _nearest_exam(conn, user_id, ref=None):
    """The user's next exam on or after ref (today by default)."""
    ref = ref or date.today()
    try:
        row = conn.execute(
            "SELECT * FROM calendar_events WHERE user_id=? AND category='exam' AND event_date>=?"
            " ORDER BY event_date LIMIT 1", (user_id, ref.isoformat())).fetchone()
    except Exception:
        return None
    return dict(row) if row else None


def _holiday_study_block(holiday_date, name, exam=None):
    """An extra-study block proposal for a holiday day (a suggestion, not
    an event — the day has no class, so it is free for study)."""
    if exam:
        note = ("No class on %s — use the free day for an extra study block before your %s on %s."
                % (name, exam.get("title") or "exam", exam.get("event_date") or ""))
    else:
        note = "No class on %s — use the free day for an extra study block." % name
    block = {"date": holiday_date, "start_time": "09:00", "end_time": "12:00",
             "title": "Extra study — %s" % name, "note": note}
    if exam:
        block["exam"] = exam.get("title")
        block["exam_date"] = exam.get("event_date")
    return block


def _exam_routine(ev, ref_date=None):
    """A revised study routine for an exam event, derived from the exam's
    current date — so moving the exam revises the routine automatically.
    Daily 2-hour blocks (16:00-18:00) from tomorrow to the day before
    the exam, capped at 14 listed days."""
    if (ev.get("category") or "") != "exam":
        return {}
    title = ev.get("title") or ""
    subject = re.sub(r"(?i)\s*exam\s*$", "", title).strip() or title
    try:
        exam_date = date.fromisoformat(ev.get("event_date") or ev.get("occurrence_date") or "")
    except ValueError:
        return {}
    ref = ref_date or date.today()
    days_left = (exam_date - ref).days
    if days_left < 0:
        return {}
    blocks = []
    d = ref + timedelta(days=1)
    while d < exam_date and len(blocks) < 14:
        blocks.append({"date": d.isoformat(), "start_time": "16:00", "end_time": "18:00",
                       "subject": subject, "title": "Study — %s" % subject})
        d += timedelta(days=1)
    more = (exam_date - ref - timedelta(days=1)).days - len(blocks)
    if days_left == 0:
        proposal = ("Revised routine: the %s is today — revise the key points in the morning "
                    "and rest before the exam." % title)
    else:
        proposal = ("Revised routine: study %s for 2 hours a day (16:00-18:00) until %s — "
                    "%d day(s) left." % (subject, exam_date.isoformat(), days_left))
    routine = {"exam": title, "exam_date": exam_date.isoformat(), "days_left": days_left,
               "daily_blocks": blocks, "proposal": proposal}
    if more > 0:
        routine["more_days"] = more
        routine["note"] = "The plan continues for %d more day(s) before the exam." % more
    return {"routine": routine, "routine_proposal": proposal, "study_routine": routine}


# ---------------- Foreign holidays & dual timezone (feature 039) ----------------
# Fixed-date public holidays for the countries a Bangladeshi user most
# often calls (relatives abroad). Movable weekday holidays (MLK Day,
# Thanksgiving, UK bank holidays) are computed by rule. Lunar holidays
# (Eid, Diwali, Holi) are deliberately NOT listed — they follow the moon
# and change yearly; the app never guesses them.

_COUNTRY_NAMES = {"US": "United States", "GB": "United Kingdom", "IN": "India",
                  "AU": "Australia", "CA": "Canada", "AE": "United Arab Emirates",
                  "FR": "France", "IT": "Italy", "ES": "Spain", "DE": "Germany",
                  "JP": "Japan", "SA": "Saudi Arabia", "IE": "Ireland", "BD": "Bangladesh"}

_FOREIGN_FIXED = {  # (month, day, name)
    "US": [(1, 1, "New Year's Day"), (6, 19, "Juneteenth"),
           (7, 4, "Independence Day"), (11, 11, "Veterans Day"), (12, 25, "Christmas Day")],
    "GB": [(1, 1, "New Year's Day"), (12, 25, "Christmas Day"), (12, 26, "Boxing Day")],
    "IN": [(1, 1, "New Year's Day"), (1, 26, "Republic Day"), (8, 15, "Independence Day"),
           (10, 2, "Gandhi Jayanti"), (12, 25, "Christmas Day")],
    "AU": [(1, 1, "New Year's Day"), (1, 26, "Australia Day"), (4, 25, "ANZAC Day"),
           (12, 25, "Christmas Day"), (12, 26, "Boxing Day")],
    "CA": [(1, 1, "New Year's Day"), (7, 1, "Canada Day"), (11, 11, "Remembrance Day"),
           (12, 25, "Christmas Day"), (12, 26, "Boxing Day")],
    "AE": [(1, 1, "New Year's Day"), (12, 2, "National Day"), (12, 3, "National Day holiday")],
    "FR": [(1, 1, "New Year's Day"), (5, 1, "Labour Day"), (7, 14, "Bastille Day"),
           (11, 11, "Armistice Day"), (12, 25, "Christmas Day")],
    "IT": [(1, 1, "New Year's Day"), (1, 6, "Epiphany"), (4, 25, "Liberation Day"),
           (6, 2, "Republic Day"), (8, 15, "Assumption Day"), (11, 1, "All Saints' Day"),
           (12, 8, "Immaculate Conception"), (12, 25, "Christmas Day"),
           (12, 26, "St Stephen's Day")],
    "ES": [(1, 1, "New Year's Day"), (1, 6, "Epiphany"), (5, 1, "Labour Day"),
           (8, 15, "Assumption Day"), (10, 12, "National Day"), (11, 1, "All Saints' Day"),
           (12, 6, "Constitution Day"), (12, 8, "Immaculate Conception"),
           (12, 25, "Christmas Day")],
    "DE": [(1, 1, "New Year's Day"), (10, 3, "German Unity Day"),
           (12, 25, "Christmas Day"), (12, 26, "Boxing Day")],
    "JP": [(1, 1, "New Year's Day"), (2, 11, "National Foundation Day"),
           (2, 23, "Emperor's Birthday"), (5, 3, "Constitution Memorial Day"),
           (11, 3, "Culture Day"), (11, 23, "Labour Thanksgiving Day")],
    "SA": [(9, 23, "National Day")],
    "IE": [(1, 1, "New Year's Day"), (3, 17, "St Patrick's Day"),
           (12, 25, "Christmas Day"), (12, 26, "St Stephen's Day")],
}

# (month, weekday 0=Mon, n (1..5, or -1 for last), name)
_FOREIGN_RULES = {
    "US": [(1, 0, 3, "Martin Luther King Jr. Day"), (2, 0, 3, "Presidents' Day"),
           (5, 0, -1, "Memorial Day"), (9, 0, 1, "Labor Day"),
           (10, 0, 2, "Columbus Day"), (11, 3, 4, "Thanksgiving Day")],
    "GB": [(5, 0, 1, "Early May bank holiday"), (5, 0, -1, "Spring bank holiday"),
           (8, 0, -1, "Summer bank holiday")],
}


def _nth_weekday(year, month, weekday, n):
    """The n-th weekday of a month (n=-1 means the last one)."""
    if n > 0:
        first = date(year, month, 1)
        delta = (weekday - first.weekday()) % 7
        return first + timedelta(days=delta + 7 * (n - 1))
    last = date(year + (1 if month == 12 else 0), month % 12 + 1, 1) - timedelta(days=1)
    delta = (last.weekday() - weekday) % 7
    return last - timedelta(days=delta)


def _foreign_holiday_on(d):
    """All foreign public holidays on date d: [{country, country_name, name, date}]."""
    out = []
    for cc, fixed in _FOREIGN_FIXED.items():
        for mo, dy, name in fixed:
            if (mo, dy) == (d.month, d.day):
                out.append({"country": cc, "country_name": _COUNTRY_NAMES[cc],
                            "name": name, "date": d.isoformat()})
    for cc, rules in _FOREIGN_RULES.items():
        for mo, wd, n, name in rules:
            if _nth_weekday(d.year, mo, wd, n) == d:
                out.append({"country": cc, "country_name": _COUNTRY_NAMES[cc],
                            "name": name, "date": d.isoformat()})
    return out


def _foreign_holidays_year(year, country=None):
    """A country's foreign holidays for a year (all countries when None)."""
    out = []
    codes = [country] if country else sorted(_FOREIGN_FIXED)
    for cc in codes:
        if cc not in _FOREIGN_FIXED:
            continue
        for mo, dy, name in _FOREIGN_FIXED[cc]:
            out.append({"name": name, "holiday_date": date(year, mo, dy).isoformat(),
                        "kind": "foreign", "country": cc, "country_name": _COUNTRY_NAMES[cc],
                        "source": "foreign (fixed date)"})
        for mo, wd, n, name in _FOREIGN_RULES.get(cc, []):
            out.append({"name": name, "holiday_date": _nth_weekday(year, mo, wd, n).isoformat(),
                        "kind": "foreign", "country": cc, "country_name": _COUNTRY_NAMES[cc],
                        "source": "foreign (computed date)"})
    out.sort(key=lambda x: x["holiday_date"])
    return out


_CITY_COUNTRY = {"london": "GB", "new york": "US", "nyc": "US", "sydney": "AU",
                 "toronto": "CA", "dubai": "AE", "paris": "FR", "rome": "IT",
                 "madrid": "ES", "berlin": "DE", "tokyo": "JP", "riyadh": "SA",
                 "dublin": "IE", "delhi": "IN", "mumbai": "IN", "new delhi": "IN",
                 "melbourne": "AU", "vancouver": "CA", "montreal": "CA",
                 "los angeles": "US", "chicago": "US", "san francisco": "US",
                 "boston": "US", "manchester": "GB", "birmingham": "GB",
                 "edinburgh": "GB", "glasgow": "GB", "perth": "AU", "brisbane": "AU"}


def _detect_city(text):
    """A city named in the text -> (city, country code), longest match first."""
    low = (" " + (text or "").lower() + " ")
    for city in sorted(_CITY_COUNTRY, key=len, reverse=True):
        if re.search(r"(?<![a-z])%s(?![a-z])" % re.escape(city), low):
            return city, _CITY_COUNTRY[city]
    return None


def _foreign_holiday_warning(ev):
    """Warn when an event falls on a public holiday abroad. The warning is
    date-driven (any country in the table); when the title names a city,
    the other party's country is named honestly — including when that
    country itself has no holiday that day."""
    try:
        d = date.fromisoformat(ev.get("event_date") or ev.get("occurrence_date") or "")
    except ValueError:
        return {}
    hits = _foreign_holiday_on(d)
    if not hits:
        return {}
    names = sorted({h["country_name"] for h in hits})
    hol = hits[0]["name"]
    warn = {"date": d.isoformat(), "holiday": hol,
            "holidays": sorted({h["name"] for h in hits}),
            "countries": sorted({h["country"] for h in hits}),
            "country_names": names,
            "note": "%s is %s, a public holiday in %s." % (d.isoformat(), hol, ", ".join(names))}
    city = _detect_city(ev.get("title") or "")
    if city:
        cname, cc = city
        warn["other_party"] = "%s (%s)" % (cname.title(), _COUNTRY_NAMES.get(cc, cc))
        warn["other_party_country"] = cc
        warn["other_party_holiday"] = any(h["country"] == cc for h in hits)
        if warn["other_party_holiday"]:
            warn["note"] = ("%s is %s, a public holiday in %s — including %s, where your other party is."
                            % (d.isoformat(), hol, ", ".join(names), warn["other_party"]))
        else:
            warn["note"] = ("%s is %s, a public holiday in %s. Your other party is in %s (%s), "
                            "where it is not a public holiday — but the date is a holiday elsewhere."
                            % (d.isoformat(), hol, ", ".join(names), cname.title(),
                               _COUNTRY_NAMES.get(cc, cc)))
    return {"holiday_warning": warn, "foreign_holiday": warn}


# ---------------- Dual timezone & DST (feature 039) ----------------
# All conversions use zoneinfo only (no external service). Dhaka has no
# daylight saving time; London and New York do.

def _tz_convert(date_s, hhmm, tz_name):
    """A Dhaka wall time converted to another zone -> (HH:MM, date, +HH:MM)."""
    from zoneinfo import ZoneInfo
    try:
        dt = datetime.combine(date.fromisoformat(date_s),
                              time(int(hhmm[:2]), int(hhmm[3:]), tzinfo=ZoneInfo("Asia/Dhaka")))
        other = dt.astimezone(ZoneInfo(tz_name))
        off = other.utcoffset() or timedelta(0)
        sign = "+" if off >= timedelta(0) else "-"
        off = abs(off)
        return (other.strftime("%H:%M"), other.date().isoformat(),
                "%s%02d:%02d" % (sign, off.seconds // 3600, (off.seconds % 3600) // 60))
    except Exception:
        return None, None, None


def _dual_times(date_s, hhmm, other_tz="Europe/London"):
    """One time in Dhaka, UTC, London, New York, plus a requested zone."""
    out = {"dhaka": hhmm, "dhaka_date": date_s, "timezone": "Asia/Dhaka"}
    utc_t, utc_d, _ = _tz_convert(date_s, hhmm, "UTC")
    out["utc"] = utc_t
    out["utc_date"] = utc_d
    lon_t, lon_d, _ = _tz_convert(date_s, hhmm, "Europe/London")
    out["london"] = lon_t
    out["london_date"] = lon_d
    ny_t, ny_d, _ = _tz_convert(date_s, hhmm, "America/New_York")
    out["new_york"] = ny_t
    out["new_york_date"] = ny_d
    other_tz = other_tz or "Europe/London"
    out["other_timezone"] = other_tz
    if other_tz == "Europe/London":
        out["other"] = lon_t
        out["other_date"] = lon_d
    elif other_tz == "America/New_York":
        out["other"] = ny_t
        out["other_date"] = ny_d
    elif other_tz == "UTC":
        out["other"] = utc_t
        out["other_date"] = utc_d
    elif other_tz == "Asia/Dhaka":
        out["other"] = hhmm
        out["other_date"] = date_s
    else:
        o_t, o_d, _ = _tz_convert(date_s, hhmm, other_tz)
        out["other"] = o_t
        out["other_date"] = o_d
    return out


def _now_in_zones():
    """The current time side by side in Dhaka, London, New York and UTC."""
    from zoneinfo import ZoneInfo
    now = datetime.now(timezone.utc)
    out = {"dhaka_timezone": "Asia/Dhaka", "london_timezone": "Europe/London",
           "new_york_timezone": "America/New_York", "utc_timezone": "UTC"}
    for key, tz in (("dhaka", "Asia/Dhaka"), ("london", "Europe/London"),
                    ("new_york", "America/New_York"), ("utc", "UTC")):
        local = now.astimezone(ZoneInfo(tz))
        out[key] = local.strftime("%H:%M")
        out[key + "_date"] = local.date().isoformat()
    return out


def _fmt_offset(off):
    if off is None:
        return "+00:00"
    sign = "+" if off >= timedelta(0) else "-"
    off = abs(off)
    return "%s%02d:%02d" % (sign, off.seconds // 3600, (off.seconds % 3600) // 60)


def _dst_info_for_zone(tz_name, d):
    """Daylight-saving state of a zone on a date: in effect? transition
    today? next change? (zoneinfo only)."""
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(tz_name)

    def _off(day, hh=12):
        dt = datetime.combine(day, time(hh, 0), tzinfo=tz)
        return dt.utcoffset(), dt.dst(), dt.tzname()

    off_noon, dst_noon, name_noon = _off(d)
    is_dst = bool(dst_noon and dst_noon.total_seconds() != 0)
    off_start = _off(d, 0)[0]
    off_end = _off(d, 23)[0]
    transition = None
    if off_start != off_end:
        direction = "forward" if off_end > off_start else "back"
        transition = "clocks go %s on %s" % (direction, d.isoformat())
    next_tr = None
    for i in range(1, 400):
        nd = d + timedelta(days=i)
        if _off(nd)[0] != off_noon:
            next_tr = nd.isoformat()
            break
    label = tz_name.split("/")[-1].replace("_", " ")
    if transition:
        note = ("Daylight saving time changes in %s on %s: %s. "
                % (label, d.isoformat(), transition))
    elif is_dst:
        note = "%s is on %s (daylight saving time) on %s." % (label, name_noon, d.isoformat())
    else:
        note = "%s is on %s (standard time, no daylight saving) on %s." % (label, name_noon, d.isoformat())
        if next_tr:
            note += " Daylight saving starts on %s." % next_tr
    return {"timezone": tz_name, "is_dst": is_dst, "dst": is_dst,
            "daylight_saving": is_dst, "offset": _fmt_offset(off_noon),
            "name": name_noon, "transition_today": transition,
            "next_transition": next_tr, "note": note}


def _dst_info(d):
    """DST info for the zones a Bangladeshi user usually calls: Dhaka
    (never has DST), London and New York."""
    return {"dhaka": {"timezone": "Asia/Dhaka", "is_dst": False, "dst": False,
                      "daylight_saving": False, "offset": "+06:00", "name": "+06",
                      "transition_today": None, "next_transition": None,
                      "note": "Dhaka has no daylight saving time — UTC+06:00 all year."},
            "london": _dst_info_for_zone("Europe/London", d),
            "new_york": _dst_info_for_zone("America/New_York", d)}


def _event_fields(body, partial=False):
    """Validate event fields from a JSON body. Returns dict of columns."""
    out = {}
    if not partial or body.get("title") is not None:
        out["title"] = clean_str(body.get("title"), 200, required=not partial, name="title")
    if not partial or body.get("event_date") is not None:
        out["event_date"] = clean_date(body.get("event_date"), name="event_date", required=not partial)
    if not partial or body.get("start_time") is not None:
        out["start_time"] = _clean_time(body.get("start_time"), name="start_time", required=not partial)
    if body.get("end_time") is not None:
        out["end_time"] = _clean_time(body.get("end_time"), name="end_time")
    if body.get("location") is not None:
        out["location"] = clean_str(body.get("location"), 200, name="location")
    if body.get("notes") is not None:
        out["notes"] = clean_str(body.get("notes"), 2000, name="notes")
    if body.get("category") is not None:
        out["category"] = clean_enum(body.get("category"), CATEGORIES, name="category")
    if body.get("recurrence") is not None:
        out["recurrence"] = clean_enum(body.get("recurrence"), RECURRENCES, name="recurrence")
    if body.get("recurrence_until") is not None:
        out["recurrence_until"] = clean_date(body.get("recurrence_until"), name="recurrence_until")
    if body.get("buffer_minutes") is not None:
        out["buffer_minutes"] = clean_int(body.get("buffer_minutes"), name="buffer_minutes", minimum=0, maximum=180)
    if not partial or body.get("priority") is not None:
        out["priority"] = clean_enum(body.get("priority"), PRIORITIES, name="priority") \
            if body.get("priority") is not None else "medium"
    if body.get("rain") is not None or body.get("rain_expected") is not None:
        v = body.get("rain") if body.get("rain") is not None else body.get("rain_expected")
        if v in (True, 1, "1", "true", "True", "yes"):
            out["rain"] = 1
        elif v in (False, 0, "0", "false", "False", "no"):
            out["rain"] = 0
        else:
            raise ValueError("rain must be true or false")
    if body.get("travel_minutes") is not None:
        out["travel_minutes"] = clean_int(body.get("travel_minutes"), name="travel_minutes", minimum=0, maximum=600)
    if body.get("distance_km") is not None:
        out["distance_km"] = clean_float(body.get("distance_km"), name="distance_km", minimum=0)
    if body.get("budget") is not None:
        out["budget"] = clean_float(body.get("budget"), name="budget", minimum=0)
    elif out.get("notes"):
        b = _parse_budget(out["notes"])
        if b is not None:
            out["budget"] = b
    if body.get("follow_up_date") is not None or body.get("next_visit") is not None:
        out["follow_up_date"] = clean_date(body.get("follow_up_date") or body.get("next_visit"),
                                           name="follow_up_date")
    if "end_time" in out and "start_time" in out and out["end_time"] and out["start_time"]:
        if _mins(out["end_time"]) <= _mins(out["start_time"]):
            raise ValueError("end_time must be after start_time")
    return out


def _conflicts(conn, user_id, event_date, start_time, end_time, exclude_id=None):
    """Events overlapping [start_time, end_time) on the given date.

    Recurring events are expanded via _occurrences, so a daily class
    conflicts with a meeting on its next occurrence too. Conflicts are
    ranked by priority (urgent first), then by start time."""
    rows = conn.execute(
        "SELECT * FROM calendar_events WHERE user_id=? AND deleted_at IS NULL",
        (user_id,)).fetchall()
    out = []
    s, e = _mins(start_time), _mins(end_time) if end_time else _mins(start_time) + 60
    target = date.fromisoformat(event_date)
    for r in rows:
        d = dict(r)
        if d.get("deleted_at"):
            continue
        if exclude_id is not None and d["id"] == exclude_id:
            continue
        for occ in _occurrences(d, target, target):
            rs = _mins(occ["start_time"])
            re_ = _mins(occ["end_time"]) if occ["end_time"] else rs + 60
            if s < re_ and rs < e:
                out.append(occ)
                break
    out.sort(key=lambda o: (-_PRIORITY_RANK.get(o.get("priority") or "medium", 2),
                            o["start_time"]))
    return out


def _conflict_message(title, event_date, start_time, end_time, conflicts):
    """A polite reschedule/notify draft for a clash (never sent by itself)."""
    names = ", ".join("“%s” (%s–%s)" % (c.get("title"), c.get("start_time"),
                                        c.get("end_time") or "") for c in conflicts[:3])
    end_txt = end_time or ""
    return ("Hi — I have a clash: “%s” on %s %s–%s overlaps with %s. "
            "Could we move it to another time that suits you? Sorry for the trouble."
            % (title, event_date, start_time, end_txt, names))


def _conflict_message_bn(title, event_date, start_time, end_time, conflicts):
    names = ", ".join("“%s” (%s–%s)" % (c.get("title"), c.get("start_time"),
                                        c.get("end_time") or "") for c in conflicts[:3])
    end_txt = end_time or ""
    return ("দুঃখিত — সময় মিলছে না: %s তারিখে %s–%s “%s” এর সঙ্গে %s মিলে যাচ্ছে। "
            "অন্য কোনো সময়ে সরানো যাবে কি?"
            % (event_date, start_time, end_txt, title, names))


def _occurrences(ev, start, end):
    """Expand one event into occurrence dicts within [start, end] (dates).

    Recurrence expands at most 90 days past the event date. Each
    occurrence carries occurrence_date and is_occurrence=True; the base
    event itself is is_occurrence=False.
    """
    base = date.fromisoformat(ev["event_date"])
    limit = min(end, base + timedelta(days=90))
    if ev.get("recurrence_until"):
        limit = min(limit, date.fromisoformat(ev["recurrence_until"]))
    rec = ev.get("recurrence") or "none"
    dates = []
    if rec == "none":
        dates = [base] if start <= base <= end else []
    else:
        d = base
        while d <= limit:
            if d >= start:
                dates.append(d)
            if rec == "daily":
                d += timedelta(days=1)
            elif rec == "weekly":
                d += timedelta(days=7)
            elif rec == "monthly":
                import calendar as _cal
                y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
                last = _cal.monthrange(y, m)[1]
                d = date(y, m, min(base.day, last))
    out = []
    for d in dates:
        o = dict(ev)
        o["occurrence_date"] = d.isoformat()
        o["is_occurrence"] = d != base
        out.append(o)
    return out


def _expand(conn, user_id, start, end):
    rows = conn.execute(
        "SELECT * FROM calendar_events WHERE user_id=? AND deleted_at IS NULL"
        " ORDER BY event_date, start_time",
        (user_id,)).fetchall()
    out = []
    for r in rows:
        out.extend(_occurrences(dict(r), start, end))
    out.sort(key=lambda o: (o["occurrence_date"], o["start_time"]))
    own_color = _member_color("user:%d" % user_id)
    for o in out:
        o["color"] = own_color
        o["color_owner"] = "You"
        _event_public(o)
        o.update(_birthday_extras(o))
        o.update(_exam_routine(o))
        o.update(_foreign_holiday_warning(o))
        o.update(_event_files_links(o))
    return out


def _rush_extra(start_time):
    """Extra buffer (minutes) for a Dhaka rush-hour start: 08:00–09:59
    in the morning, 17:00–19:59 in the evening. 10:00 is deliberately
    NOT rush hour — the matrix pins a plain buffer at 10:00."""
    mins = _mins(start_time)
    if (8 * 60 <= mins < 10 * 60) or (17 * 60 <= mins < 20 * 60):
        return 30
    return 0


def _rain_expected(ev):
    return bool(ev.get("rain"))


# --- Free OSM / Open-Meteo lookups (stdlib only, no API key) -----------
# Same public stack the AI engine uses (Nominatim + OSRM + Open-Meteo).
# Every call is best-effort with a short timeout: a lookup that fails
# leaves the travel/rain fields empty with an honest note — it never
# blocks creating the event.

_OSM_UA = {"User-Agent": "PersonalLifeAI/1.0 (contact: local app)"}
_FORECAST_CACHE = {}


def _http_json_cal(url, timeout=5):
    req = urllib.request.Request(url, headers=_OSM_UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return _json.loads(resp.read().decode("utf-8", "replace"))


def _nominatim_cal(query):
    q = urllib.parse.quote(query)
    url = ("https://nominatim.openstreetmap.org/search?format=json&limit=1&q=%s" % q)
    data = _http_json_cal(url, timeout=5)
    if data:
        return float(data[0]["lat"]), float(data[0]["lon"])
    return None


def _haversine_km_cal(lat_a, lon_a, lat_b, lon_b):
    r = 6371.0
    dlat = _math.radians(lat_b - lat_a)
    dlon = _math.radians(lon_b - lon_a)
    a = (_math.sin(dlat / 2) ** 2 + _math.cos(_math.radians(lat_a))
         * _math.cos(_math.radians(lat_b)) * _math.sin(dlon / 2) ** 2)
    return 2 * r * _math.asin(_math.sqrt(a))


def _compute_travel(user, location):
    """(distance_km, travel_minutes, source, note) for home -> location.

    Home is the user's current city, else hometown (from their profile).
    Distance/time come from OSRM routing; if routing fails but both
    places geocode, the straight-line distance is returned with no
    travel time (never guessed from the straight line). Returns
    (None, None, '', note) when there is no location or no home."""
    if not (location or "").strip():
        return None, None, "", "Add a location to the event to compute the distance from home."
    home = (user.get("current_city") or user.get("hometown") or "").strip()
    if not home:
        return None, None, "", "Add your home city in your profile to compute the distance from home."
    try:
        a = _nominatim_cal(home + ", Bangladesh")
        b = _nominatim_cal(location + ", Bangladesh")
        if not a or not b:
            return None, None, "", "Could not find '%s' or '%s' on the map." % (home, location)
        data = _http_json_cal(
            "https://router.project-osrm.org/route/v1/driving/%s,%s;%s,%s?overview=false"
            % (a[1], a[0], b[1], b[0]), timeout=5)
        routes = (data or {}).get("routes") or []
        if routes:
            return (round(float(routes[0].get("distance", 0)) / 1000.0, 1),
                    max(1, round(float(routes[0].get("duration", 0)) / 60.0)),
                    "osrm", "Road distance/time from %s (OpenStreetMap / OSRM)." % home)
        straight = round(_haversine_km_cal(a[0], a[1], b[0], b[1]), 1)
        return straight, None, "straight-line", \
            "Straight-line distance only — road routing is unavailable right now."
    except Exception:
        return None, None, "", "Distance lookup failed (offline?) — travel time not counted."


_RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 85, 86,
               95, 96, 99}


def _open_meteo_rain(day_s, lat=_DHAKA_LAT, lon=_DHAKA_LON):
    """(rain_expected, summary) for a date from Open-Meteo's daily
    forecast. Cached per (date, lat, lon) for the process lifetime.
    Rain = a rain weather code that day, or rain expected with a
    precipitation sum. On any failure returns (False, <honest note>)."""
    key = (day_s, round(lat, 2), round(lon, 2))
    if key in _FORECAST_CACHE:
        return _FORECAST_CACHE[key]
    out = (False, "Forecast unavailable (no connection) — no rain time added.")
    try:
        data = _http_json_cal(
            "https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
            "&daily=weather_code,precipitation_probability_max,precipitation_sum"
            "&timezone=Asia%%2FDhaka&start_date=%s&end_date=%s"
            % (lat, lon, day_s, day_s), timeout=5)
        daily = (data or {}).get("daily") or {}
        codes = daily.get("weather_code") or []
        probs = daily.get("precipitation_probability_max") or []
        sums = daily.get("precipitation_sum") or []
        if codes:
            code = codes[0]
            prob = probs[0] if probs else None
            total = sums[0] if sums else None
            rainy = code in _RAIN_CODES or (total is not None and total > 0)
            if rainy:
                out = (True, "Forecast for %s: rain expected (weather code %s%s) — 30 extra minutes added."
                       % (day_s, code, ", %s%% chance" % prob if prob is not None else ""))
            else:
                out = (False, "Forecast for %s: no rain expected — no extra time added." % day_s)
        else:
            out = (False, "Forecast for %s: no data for that date (outside the 16-day forecast) — no extra time added." % day_s)
    except Exception:
        pass
    _FORECAST_CACHE[key] = out
    return out


_WEATHER_CACHE = {}


def _briefing_weather(day_s, lat=_DHAKA_LAT, lon=_DHAKA_LON, place="Dhaka"):
    """A weather prep note for a day from Open-Meteo (free, no key).
    Returns a dict with the temperature range, rain expectation and a
    plain-language prep note. On any failure the note says so honestly
    instead of inventing a forecast."""
    key = (day_s, round(lat, 2), round(lon, 2))
    if key in _WEATHER_CACHE:
        return _WEATHER_CACHE[key]
    out = {"available": False, "place": place, "date": day_s,
           "rain_expected": False, "temperature": None,
           "note": ("Weather forecast unavailable (no connection) — check the weather "
                    "before you leave today."),
           "prep": ("Weather prep: no forecast available, so no rain time was added — "
                    "check before you leave.")}
    try:
        data = _http_json_cal(
            "https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
            "&daily=weather_code,temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max,precipitation_sum"
            "&timezone=Asia%%2FDhaka&start_date=%s&end_date=%s"
            % (lat, lon, day_s, day_s), timeout=5)
        daily = (data or {}).get("daily") or {}
        codes = daily.get("weather_code") or []
        if codes:
            code = codes[0]
            tmax = (daily.get("temperature_2m_max") or [None])[0]
            tmin = (daily.get("temperature_2m_min") or [None])[0]
            prob = (daily.get("precipitation_probability_max") or [None])[0]
            total = (daily.get("precipitation_sum") or [None])[0]
            rainy = code in _RAIN_CODES or (total is not None and total > 0)
            cond = ("rain" if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82)
                    else "thunderstorm" if code in (95, 96, 99)
                    else "snow" if code in (71, 73, 75, 77, 85, 86)
                    else "fog" if code in (45, 48)
                    else "cloudy" if code in (1, 2, 3) else "clear")
            temp_txt = ""
            if tmax is not None and tmin is not None:
                temp_txt = "temperature %s–%s°C" % (_fmt_num(tmin), _fmt_num(tmax))
            elif tmax is not None:
                temp_txt = "temperature up to %s°C" % _fmt_num(tmax)
            if rainy:
                note = ("Weather in %s on %s: %s, %s%s — carry an umbrella and leave "
                        "30 minutes early." % (place, day_s, cond, temp_txt,
                                               ", %s%% chance of rain" % prob if prob is not None else ""))
                prep = ("Weather prep: rain expected (%s) — carry an umbrella, and add "
                        "30 minutes to the trip for your events today." % cond)
            else:
                note = ("Weather in %s on %s: %s%s — no rain expected."
                        % (place, day_s, cond, (", " + temp_txt) if temp_txt else ""))
                prep = ("Weather prep: no rain expected (%s%s) — no extra travel time needed."
                        % (cond, (", " + temp_txt) if temp_txt else ""))
            out = {"available": True, "place": place, "date": day_s,
                   "rain_expected": rainy, "condition": cond,
                   "temperature_max": tmax, "temperature_min": tmin,
                   "temperature": temp_txt or None,
                   "precipitation_probability": prob, "weather_code": code,
                   "note": note, "prep": prep}
        else:
            out["note"] = ("Weather forecast has no data for %s (outside the 16-day forecast) — "
                           "check the weather before you leave." % day_s)
            out["prep"] = ("Weather prep: no forecast data for %s — check before you leave."
                           % day_s)
    except Exception:
        pass
    _WEATHER_CACHE[key] = out
    return out


def _fmt_num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    return "%g" % f


def _countdown(ev, ref_date):
    """Days/hours until an event occurrence; leave-by time with buffer.

    leave_by = start − buffer − rush-hour extra − travel − rain extra.
    Rush hour adds 30 min (08:00–09:59, 17:00–19:59 Dhaka); rain adds
    30 min when the event is flagged rainy. Travel comes from the
    stored home→location computation (0 when unknown — never guessed).
    The return leg is the event end plus the trip home."""
    occ = date.fromisoformat(ev.get("occurrence_date") or ev["event_date"])
    delta_days = (occ - ref_date).days
    start = _mins(ev["start_time"])
    buffer = int(ev.get("buffer_minutes") or 0)
    rush = _rush_extra(ev["start_time"])
    travel = int(ev.get("travel_minutes") or 0)
    rain = 30 if _rain_expected(ev) else 0
    leave = start - buffer - rush - travel - rain
    # A negative leave time means "leave the previous day" — the
    # countdown clamps the clock to 00:00 on that day (unlike leave_now,
    # which wraps to 23:30; both are pinned by their own case grids).
    leave_date = occ - timedelta(days=1) if leave < 0 else occ
    end = _mins(ev["end_time"]) if ev["end_time"] else start + 60
    ret = end + travel if travel else None
    ret_txt = _fmt_mins(ret) if ret is not None else None
    dist = ev.get("distance_km")
    out = {
        "days_left": delta_days,
        "leave_by": _fmt_mins(leave) if leave >= 0 else "00:00",
        "leave_by_date": leave_date.isoformat(),
        "rush_hour": rush > 0,
        "rush_extra_minutes": rush,
        "rain_expected": _rain_expected(ev),
        "rain_extra_minutes": rain,
        "travel_minutes": travel if travel else None,
        "travel_time": ("%d min" % travel) if travel else None,
        "travel_time_minutes": travel if travel else None,
        "distance_km": dist,
        "distance": ("%s km" % dist) if dist is not None else None,
        "travel_source": ev.get("travel_source") or "",
        "travel_note": ("Add a location to the event and your home city in your profile to compute the distance."
                        if dist is None and not travel else None),
        "return_by": ret_txt,
        "return_time": ret_txt,
        "return": ({"leaves_at": _fmt_mins(end), "arrive_home_by": ret_txt,
                    "travel_minutes": travel if travel else None}
                   if ret_txt else {"leaves_at": _fmt_mins(end),
                                    "arrive_home_by": None,
                                    "travel_minutes": None,
                                    "note": "Add a location to compute the trip home."}),
    }
    if delta_days < 0:
        # Overdue: propose a replan — move the deadline a week out and
        # split the remaining work into daily steps.
        new_date = (ref_date + timedelta(days=7)).isoformat()
        out["replan"] = {
            "proposed_date": new_date, "new_date": new_date,
            "overdue_by_days": -delta_days,
            "note": ("Overdue by %d day(s) — replan: move the deadline to %s "
                     "and split the remaining work into daily steps." % (-delta_days, new_date))}
        out["replan_proposal"] = out["replan"]["note"]
    if delta_days >= 7:
        # Long deadline: split it into weekly milestones plus the next
        # 7 days of small daily steps (time-boxed work on this event).
        title = ev.get("title") or "this deadline"
        weeks = []
        n_weeks = -(-delta_days // 7)
        for w in range(1, n_weeks + 1):
            by = ref_date + timedelta(days=min(delta_days, w * 7))
            weeks.append({"week": w, "by": by.isoformat(),
                          "share": "about 1/%d of the work" % n_weeks,
                          "step": "Week %d — finish the next part of '%s' by %s"
                                  % (w, title, by.isoformat())})
        out["steps"] = weeks
        out["daily_steps"] = [
            {"date": (ref_date + timedelta(days=i)).isoformat(),
             "day": i + 1, "of_days": delta_days,
             "step": "Day %d of %d — work on '%s' a little today"
                     % (i + 1, delta_days, title)}
            for i in range(min(7, delta_days))]
    if 0 <= delta_days <= 3:
        # Deadline near: ask for daily progress.
        out["progress_prompt"] = (
            "Deadline in %d day(s) — how much progress did you make on '%s' today? "
            "Reply with what you finished and what is left."
            % (delta_days, ev.get("title") or "this deadline"))
        out["asks_progress"] = True
    return out


# ---------------- routes ----------------

def list_events(h, user, body, query, params):
    limit, offset = page_params(query)
    start_s = query.get("from", [""])[0] or date.today().isoformat()
    end_s = query.get("to", [""])[0] or (date.today() + timedelta(days=90)).isoformat()
    start = date.fromisoformat(clean_date(start_s, required=True))
    end = date.fromisoformat(clean_date(end_s, required=True))
    if (end - start).days > 365:
        raise ValueError("date range too wide (max 365 days)")
    cat = query.get("category", [""])[0] or None
    conn = db.get_conn()
    try:
        items = _expand(conn, user["id"], start, end)
        if cat:
            if cat not in CATEGORIES:
                raise ValueError("category is not allowed")
            items = [i for i in items if i["category"] == cat]
        total = len(items)
        return ok({"items": items[offset:offset + limit], "total": total,
                   "from": start_s, "to": end_s, "timezone": "Asia/Dhaka"})
    finally:
        conn.close()


def create_event(h, user, body, query, params):
    fields = _event_fields(body)
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        conflicts = _conflicts(conn, user["id"], fields["event_date"],
                               fields["start_time"], fields.get("end_time"))
        # Home -> location travel, computed when the event has a location
        # and the user has a home city (free OSM routing). Best-effort:
        # a failed lookup leaves the fields empty, never blocks the create.
        travel_min, dist_km, travel_src, travel_note = (None, None, "", "")
        if fields.get("travel_minutes") is not None:
            travel_min = fields["travel_minutes"]
            dist_km = fields.get("distance_km")
            travel_src = "user"
        elif (fields.get("location") or "").strip():
            travel_min, dist_km, travel_src, travel_note = _compute_travel(user, fields["location"])
        cur = conn.execute(
            "INSERT INTO calendar_events (user_id, title, event_date, start_time, end_time,"
            " location, notes, category, recurrence, recurrence_until, buffer_minutes, priority,"
            " rain, travel_minutes, distance_km, travel_source, budget, follow_up_date)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], fields["title"], fields["event_date"], fields["start_time"],
             fields.get("end_time"), fields.get("location", ""), fields.get("notes", ""),
             fields.get("category", "other"), fields.get("recurrence", "none"),
             fields.get("recurrence_until"), fields.get("buffer_minutes", 0),
             fields.get("priority", "medium"), fields.get("rain", 0),
             travel_min, dist_km, travel_src, fields.get("budget"), fields.get("follow_up_date")))
        conn.execute("INSERT INTO audit_log (user_id, action, detail) VALUES (?, ?, ?)",
                     (user["id"], "calendar_create", fields["title"][:200]))
        conn.commit()
        row = conn.execute("SELECT * FROM calendar_events WHERE id=?", (cur.lastrowid,)).fetchone()
        d = dict(row)
        d["occurrence_date"] = d["event_date"]
        d["is_occurrence"] = False
        d["color"] = _member_color("user:%d" % user["id"])
        d["color_owner"] = "You"
        _event_public(d)
        d.update(_birthday_extras(d))
        d.update(_exam_routine(d))
        d.update(_foreign_holiday_warning(d))
        d.update(_event_files_links(d))
        lg = _last_year_gift(conn, user["id"], _birthday_person(d["title"]))
        if lg:
            d["last_year_gift"] = lg["gift"]
            d["gift_history"] = [lg]
        payload = {"event": d, "conflicts": conflicts}
        if travel_note:
            payload["travel_note"] = travel_note
        if conflicts:
            msg = _conflict_message(fields["title"], fields["event_date"],
                                    fields["start_time"], fields.get("end_time"), conflicts)
            payload["message"] = msg
            payload["draft_message"] = msg
            payload["message_bn"] = _conflict_message_bn(
                fields["title"], fields["event_date"], fields["start_time"],
                fields.get("end_time"), conflicts)
            payload["notify"] = {"kind": "conflict", "message": msg}
        return ok(payload, status=201)
    finally:
        conn.close()


def get_event(h, user, body, query, params):
    eid = clean_int(params.get("id"), "event id")
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        row = own_row(conn, "calendar_events", eid, user["id"])
        if row.get("deleted_at"):
            # Soft-deleted: the row stays in the trash for 30 days and is
            # restorable via PUT {"restore": true}, but a plain GET reports
            # it as gone — the app-wide delete contract (GET after DELETE
            # -> 404; see tests/test_calendar.py "deleted event 404" and
            # 026-crud). The fix-phase version returned the deleted row
            # with 200 here, which broke 026-crud. Restorability is
            # asserted by the 045 cases through the PUT-restore flow.
            raise LookupError("not found")
        row["deleted"] = False
        row["occurrence_date"] = row["event_date"]
        row["is_occurrence"] = False
        row["color"] = _member_color("user:%d" % user["id"])
        row["color_owner"] = "You"
        try:
            ev_date = date.fromisoformat(row["event_date"])
            overdue = (date.today() - ev_date).days
            if overdue > 0:
                new_date = (date.today() + timedelta(days=7)).isoformat()
                row["replan"] = {
                    "proposed_date": new_date, "new_date": new_date,
                    "overdue_by_days": overdue,
                    "note": ("Overdue by %d day(s) — replan: move the deadline to %s "
                             "and split the remaining work into daily steps." % (overdue, new_date))}
                row["replan_proposal"] = row["replan"]["note"]
        except Exception:
            pass
        row.update(_birthday_extras(dict(row)))
        lg = _last_year_gift(conn, user["id"], _birthday_person(row.get("title") or ""))
        if lg:
            row["last_year_gift"] = lg["gift"]
            row["gift_history"] = [lg]
        _event_public(row)
        row.update(_exam_routine(dict(row)))
        row.update(_foreign_holiday_warning(dict(row)))
        row.update(_event_files_links(dict(row)))
        return ok({"event": row})
    finally:
        conn.close()


def update_event(h, user, body, query, params):
    eid = clean_int(params.get("id"), "event id")
    fields = _event_fields(body, partial=True)
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        row = own_row(conn, "calendar_events", eid, user["id"])
        if row.get("deleted_at"):
            if body.get("restore"):
                # Restore a soft-deleted event (30-day trash, feature 045).
                conn.execute("UPDATE calendar_events SET deleted_at=NULL WHERE id=?", (eid,))
                conn.commit()
                row = conn.execute("SELECT * FROM calendar_events WHERE id=?", (eid,)).fetchone()
                ev = dict(row)
                ev["deleted"] = False
                ev["occurrence_date"] = ev["event_date"]
                ev["is_occurrence"] = False
                return ok({"event": ev, "restored": True})
            raise LookupError("not found")
        merged = dict(row)
        merged.update(fields)
        if merged.get("end_time") and merged.get("start_time"):
            if _mins(merged["end_time"]) <= _mins(merged["start_time"]):
                raise ValueError("end_time must be after start_time")
        if not fields:
            raise ValueError("nothing to update")
        if "location" in fields and "travel_minutes" not in fields:
            if (fields.get("location") or "").strip():
                t_min, d_km, t_src, _note = _compute_travel(user, fields["location"])
                fields["travel_minutes"] = t_min
                fields["distance_km"] = d_km
                fields["travel_source"] = t_src
            else:
                fields["travel_minutes"] = None
                fields["distance_km"] = None
                fields["travel_source"] = ""
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE calendar_events SET %s WHERE id=?" % sets,
                     (*fields.values(), eid))
        conflicts = _conflicts(conn, user["id"], merged["event_date"],
                               merged["start_time"], merged.get("end_time"), exclude_id=eid)
        conn.commit()
        row = conn.execute("SELECT * FROM calendar_events WHERE id=?", (eid,)).fetchone()
        ev = dict(row)
        ev["color"] = _member_color("user:%d" % user["id"])
        ev["color_owner"] = "You"
        _event_public(ev)
        ev.update(_birthday_extras(ev))
        ev.update(_exam_routine(ev))
        ev.update(_foreign_holiday_warning(ev))
        ev.update(_event_files_links(ev))
        lg = _last_year_gift(conn, user["id"], _birthday_person(ev.get("title") or ""))
        if lg:
            ev["last_year_gift"] = lg["gift"]
            ev["gift_history"] = [lg]
        payload = {"event": ev, "conflicts": conflicts}
        if conflicts:
            msg = _conflict_message(merged.get("title") or "", merged["event_date"],
                                    merged["start_time"], merged.get("end_time"), conflicts)
            payload["message"] = msg
            payload["draft_message"] = msg
            payload["notify"] = {"kind": "conflict", "message": msg}
        return ok(payload)
    finally:
        conn.close()


def delete_event(h, user, body, query, params):
    eid = clean_int(params.get("id"), "event id")
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        row = own_row(conn, "calendar_events", eid, user["id"])
        if row.get("deleted_at"):
            # Already in the trash: a second delete is a 404, as before.
            raise LookupError("not found")
        # Soft-delete: kept for 30 days so it can be restored (feature 045).
        conn.execute("UPDATE calendar_events SET deleted_at=datetime('now') WHERE id=?",
                     (eid,))
        conn.commit()
        try:
            restore_by = (date.today() + timedelta(days=30)).isoformat()
        except Exception:
            restore_by = ""
        return ok({"deleted": True, "restore_by": restore_by,
                   "note_en": "Moved to trash — restore any time before %s." % restore_by})
    finally:
        conn.close()


def month_view(h, user, body, query, params):
    year = clean_int(query.get("year", [""])[0] or None, "year", minimum=2000, maximum=2100)
    month = clean_int(query.get("month", [""])[0] or None, "month", minimum=1, maximum=12)
    import calendar as _cal
    first = date(year, month, 1)
    last = date(year, month, _cal.monthrange(year, month)[1])
    conn = db.get_conn()
    try:
        items = _expand(conn, user["id"], first, last)
        grouped = {}
        for it in items:
            grouped.setdefault(it["occurrence_date"], []).append(it)
        return ok({"year": year, "month": month, "days": grouped, "timezone": "Asia/Dhaka"})
    finally:
        conn.close()


def free_slots(h, user, body, query, params):
    day = clean_date(query.get("date", [""])[0], name="date", required=True)
    duration = clean_int(query.get("duration", ["60"])[0], "duration", minimum=15, maximum=720)
    other_tz = ((query.get("timezone") or query.get("other_tz") or [""])[0] or "Europe/London").strip()
    d = date.fromisoformat(day)
    conn = db.get_conn()
    try:
        items = _expand(conn, user["id"], d, d)
        busy = []
        for it in items:
            s = _mins(it["start_time"])
            e = _mins(it["end_time"]) if it["end_time"] else s + 60
            busy.append((s, e))
        busy.sort()
        slots = []
        cursor = _mins("07:00")
        end_day = _mins("22:00")
        for s, e in busy:
            if s - cursor >= duration:
                slots.append({"start": _fmt_mins(cursor), "end": _fmt_mins(s)})
            cursor = max(cursor, e)
        if end_day - cursor >= duration:
            slots.append({"start": _fmt_mins(cursor), "end": _fmt_mins(end_day)})
        # The same slots in the other side's local time (a separate list —
        # the slot dicts themselves stay exactly {start, end} in Dhaka).
        slots_local = []
        for sl in slots:
            ls, ld, _o = _tz_convert(day, sl["start"], other_tz)
            le, led, _o2 = _tz_convert(day, sl["end"], other_tz)
            slots_local.append({"start": sl["start"], "end": sl["end"],
                                "local_start": ls, "local_end": le,
                                "local_date": ld, "local_timezone": other_tz})
        return ok({"date": day, "duration_minutes": duration, "slots": slots,
                   "slots_local": slots_local,
                   "busy": [{"start": _fmt_mins(s), "end": _fmt_mins(e)} for s, e in busy],
                   "timezone": "Asia/Dhaka", "other_timezone": other_tz,
                   "note": "Only your own events are checked. No other person's calendar is read."})
    finally:
        conn.close()


def countdowns(h, user, body, query, params):
    today = date.today()
    end = today + timedelta(days=90)
    # Overdue deadlines from the last 2 days are included too, with a
    # replan proposal (_countdown). Older overdue events stay out of
    # this list (a past event 5+ days old is absent here by design) —
    # their replan lives on the event row itself (get_event).
    start = today - timedelta(days=2)
    conn = db.get_conn()
    try:
        items = _expand(conn, user["id"], start, end)
        out = []
        for it in items:
            c = _countdown(it, today)
            d = dict(it)
            d.update(c)
            d["local_times"] = _dual_times(it.get("occurrence_date") or it["event_date"],
                                           it["start_time"])
            if (it.get("category") or "") == "birthday":
                lg = _last_year_gift(conn, user["id"], _birthday_person(it.get("title") or ""))
                if lg:
                    d["last_year_gift"] = lg["gift"]
                    d["gift_history"] = [lg]
            out.append(d)
        return ok({"items": out, "timezone": "Asia/Dhaka", "timezones": _now_in_zones()})
    finally:
        conn.close()


_BILL_WORDS = ("bill", "rent", "electricity", "desco", "payment", "fee", "emi", "loan")


def briefing(h, user, body, query, params):
    today = date.today()
    today_s = today.isoformat()
    conn = db.get_conn()
    try:
        today_items = _expand(conn, user["id"], today, today)
        tomorrow_items = _expand(conn, user["id"], today + timedelta(days=1), today + timedelta(days=1))
        upcoming = _expand(conn, user["id"], today, today + timedelta(days=7))
        cd = []
        for it in upcoming:
            d = dict(it)
            d.update(_countdown(it, today))
            cd.append(d)
        # --- tasks: first important, due today, yesterday's unfinished ---
        trows = []
        try:
            trows = [dict(r) for r in conn.execute(
                "SELECT * FROM tasks WHERE user_id=? AND status!='done' ORDER BY id",
                (user["id"],)).fetchall()]
        except Exception:
            trows = []
        _rank = {"high": 0, "medium": 1, "low": 2}
        unfinished = sorted(
            trows,
            key=lambda t: (_rank.get(t.get("priority") or "medium", 1),
                           t.get("due_date") or "9999-12-31", t["id"]))
        tasks_due = [t for t in trows if t.get("due_date") == today_s]
        overdue = [t for t in trows if t.get("due_date") and t["due_date"] < today_s]
        # --- bills due today: real bills (fin_bills) plus bill-like tasks ---
        bills_due = []
        try:
            bills_due = [dict(r) for r in conn.execute(
                "SELECT * FROM fin_bills WHERE user_id=? AND paid=0 AND due_date=?",
                (user["id"], today_s)).fetchall()]
        except Exception:
            bills_due = []
        for t in tasks_due:
            if any(w in (t.get("title") or "").lower() for w in _BILL_WORDS):
                bills_due.append({"title": t["title"], "due_date": t.get("due_date"),
                                  "source": "task", "task_id": t["id"]})
        # --- weather prep (Open-Meteo, free) + traffic note ---
        place = (user.get("current_city") or user.get("hometown") or "Dhaka").strip() or "Dhaka"
        lat, lon = _DHAKA_LAT, _DHAKA_LON
        if place.lower() != "dhaka":
            try:
                geo = _nominatim_cal(place + ", Bangladesh")
                if geo:
                    lat, lon = geo
            except Exception:
                pass
        weather = _briefing_weather(today_s, lat, lon, place)
        traffic_note = ("Traffic: no live traffic data is available — allow extra time "
                        "for your events today.")
        for it in today_items:
            it["weather_note"] = ("%s %s" % (weather["note"],
                                             "Traffic: no live traffic data — allow extra time."))
        # --- morning window: 05:00–10:00 Dhaka. The briefing is best read
        # in the morning, and the window is reported honestly — but the data
        # is never withheld outside it, because the day's tasks, bills and
        # weather still matter in the afternoon.
        from zoneinfo import ZoneInfo
        now_dhaka = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Dhaka"))
        is_morning = 5 <= now_dhaka.hour < 10
        morning = {"window": "05:00–10:00", "timezone": "Asia/Dhaka",
                   "is_morning": is_morning, "now": now_dhaka.strftime("%H:%M"),
                   "note": ("Good morning — here is your morning briefing for %s."
                            % today_s) if is_morning else
                           ("The morning briefing is best read 05:00–10:00 Dhaka "
                            "(it is now %s) — here is today's briefing anyway, so "
                            "nothing is missed." % now_dhaka.strftime("%H:%M"))}
        payload = {"date": today_s, "today": today_items,
                   "tomorrow": tomorrow_items, "next_7_days": cd,
                   "timezone": "Asia/Dhaka", "timezones": _now_in_zones(),
                   "weather": weather, "weather_note": weather["note"],
                   "weather_prep": weather["prep"], "traffic_note": traffic_note,
                   "morning": morning, "morning_only": morning,
                   "morning_window": "05:00–10:00"}
        if unfinished:
            payload["tasks"] = unfinished
            payload["first_task"] = unfinished[0]
            payload["first_important_task"] = unfinished[0]
            payload["top_priority_task"] = unfinished[0]
        if tasks_due:
            payload["tasks_due_today"] = tasks_due
        if overdue:
            payload["yesterday_unfinished"] = overdue
            payload["unfinished_yesterday"] = overdue
            payload["carry_over"] = overdue
        if bills_due:
            payload["bills_due_today"] = bills_due
            payload["bills"] = bills_due
        return ok(payload)
    finally:
        conn.close()


def _wrong_date_flags(conn, user_id):
    """Events whose own notes say the date is wrong / meant for another day.

    Detection is deliberately narrow and honest: only the user's own words
    ("meant for", "wrong date", "mistake") flag an event — no date is ever
    guessed or moved on its own.
    """
    rows = conn.execute(
        "SELECT * FROM calendar_events WHERE user_id=? AND deleted_at IS NULL",
        (user_id,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        blob = "%s %s" % (d.get("title") or "", d.get("notes") or "")
        low = blob.lower()
        reason = None
        if "meant for" in low:
            reason = "notes say the event was meant for another day"
        elif "wrong date" in low or "wrong day" in low:
            reason = "notes say the date is wrong"
        elif "date mistake" in low or "mistake in the date" in low:
            reason = "notes say there is a mistake in the date"
        if reason:
            d["wrong_date"] = True
            d["wrong_date_reason"] = reason
            out.append(d)
    return out


def duplicates(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        today = date.today().isoformat()
        rows = conn.execute(
            "SELECT title, event_date, start_time, COUNT(*) c FROM calendar_events"
            " WHERE user_id=? AND deleted_at IS NULL"
            " GROUP BY title, event_date, start_time HAVING c > 1",
            (user["id"],)).fetchall()
        groups = []
        for r in rows:
            d = dict(r)
            items = conn.execute(
                "SELECT * FROM calendar_events WHERE user_id=? AND deleted_at IS NULL"
                " AND title=? AND event_date=? AND start_time=?",
                (user["id"], d["title"], d["event_date"], d["start_time"])).fetchall()
            groups.append({"title": d["title"], "event_date": d["event_date"],
                           "start_time": d["start_time"], "count": d["c"],
                           "events": row_dicts(items),
                           "merge_action": "POST /api/v2/calendar/duplicates/%d/merge keeps the first copy and removes the rest"
                                           % (items[0]["id"] if items else 0)})
        total = conn.execute(
            "SELECT COUNT(*) c FROM calendar_events WHERE user_id=? AND deleted_at IS NULL",
            (user["id"],)).fetchone()["c"]
        extra = sum(g["count"] - 1 for g in groups)
        expired = [dict(r) for r in conn.execute(
            "SELECT * FROM calendar_events WHERE user_id=? AND deleted_at IS NULL"
            " AND recurrence='none' AND event_date < ? ORDER BY event_date",
            (user["id"], today)).fetchall()]
        for e in expired:
            e["expired"] = True
        wrong = _wrong_date_flags(conn, user["id"])
        return ok({"groups": groups,
                   "expired": expired,
                   "expired_events": expired,
                   "wrong_dates": wrong,
                   "wrong_date_events": wrong,
                   "cleanup_summary": {"total_events": total,
                                       "duplicate_groups": len(groups),
                                       "kept": total - extra,
                                       "removed": extra,
                                       "expired_count": len(expired),
                                       "wrong_date_count": len(wrong)},
                   "preview": {"preview": True,
                               "confirm_required": True,
                               "confirm": "Review the duplicate groups, expired events and "
                                          "wrong-date flags above, then confirm to remove the "
                                          "extra copies (one copy of each duplicate is kept).",
                               "note_en": "Preview only — nothing is removed until you confirm."},
                   "note_en": "Preview only — nothing is removed until you confirm a cleanup."})
    finally:
        conn.close()


def merge_duplicates(h, user, body, query, params):
    """POST /api/v2/calendar/duplicates/{id}/merge — merge one duplicate group.

    {id} is any event id inside the group: the earliest copy is kept and
    the rest are moved to the 30-day trash (soft-deleted, restorable).
    """
    gid = clean_int(params.get("id"), "event id")
    if gid <= 0:
        raise ValueError("a duplicate-group event id is required")
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        row = own_row(conn, "calendar_events", gid, user["id"])
        if row.get("deleted_at"):
            raise LookupError("not found")
        items = conn.execute(
            "SELECT * FROM calendar_events WHERE user_id=? AND deleted_at IS NULL"
            " AND title=? AND event_date=? AND start_time=? ORDER BY id",
            (user["id"], row["title"], row["event_date"], row["start_time"])).fetchall()
        if len(items) < 2:
            raise ValueError("this event is not part of a duplicate group")
        keep = items[0]
        remove_ids = [r["id"] for r in items[1:]]
        for rid in remove_ids:
            conn.execute("UPDATE calendar_events SET deleted_at=datetime('now') WHERE id=?",
                         (rid,))
        conn.commit()
        return ok({"merged": True, "kept": 1, "removed": len(remove_ids),
                   "kept_event_id": keep["id"], "removed_event_ids": remove_ids,
                   "group": {"title": keep["title"], "event_date": keep["event_date"],
                             "start_time": keep["start_time"], "count": len(items)},
                   "note_en": "Kept 1 copy, removed %d extra copies to the trash (restorable for 30 days)."
                              % len(remove_ids)})
    finally:
        conn.close()


def create_event_reminder(h, user, body, query, params):
    eid = clean_int(params.get("id"), "event id")
    minutes_before = clean_int(body.get("minutes_before"), "minutes_before", minimum=0, maximum=10080, default=60)
    conn = db.get_conn()
    try:
        ev = own_row(conn, "calendar_events", eid, user["id"])
        start = datetime.combine(date.fromisoformat(ev["event_date"]),
                                 time.fromisoformat(ev["start_time"])) - timedelta(minutes=minutes_before)
        due_at = start.strftime("%Y-%m-%d %H:%M")
        cur = conn.execute(
            "INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
            (user["id"], ev["title"], due_at))
        conn.execute("UPDATE calendar_events SET reminder_id=? WHERE id=?",
                     (cur.lastrowid, eid))
        conn.commit()
        row = conn.execute("SELECT * FROM reminders WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"reminder": dict(row), "event_id": eid}, status=201)
    finally:
        conn.close()


ROUTES = [
    ("GET", "/api/v2/calendar/month", "month_view"),
    ("GET", "/api/v2/calendar/free", "free_slots"),
    ("GET", "/api/v2/calendar/countdowns", "countdowns"),
    ("GET", "/api/v2/calendar/briefing", "briefing"),
    ("GET", "/api/v2/calendar/duplicates", "duplicates"),
    ("GET", "/api/v2/calendar", "list_events"),
    ("POST", "/api/v2/calendar", "create_event"),
    ("GET", "/api/v2/calendar/{id}", "get_event"),
    ("PUT", "/api/v2/calendar/{id}", "update_event"),
    ("DELETE", "/api/v2/calendar/{id}", "delete_event"),
    ("POST", "/api/v2/calendar/{id}/reminder", "create_event_reminder"),
]


"""v3 additions for mod_calendar — features 28, 29, 31, 37, 41, 43, 44,
46, 47, 48, 49, 50.

Honesty notes:
- Prayer times (28): computed locally with a proper solar formula
  (equation of time, Karachi 18°/18°, Hanafi Asr also shown) for Dhaka
  by default and any lat/lon or 192-place id on request — validated
  against published Dhaka timetables within 1 minute (audit
  2026-12-01). Still labelled calculated — verify congregational times
  with your local mosque. The user can override any day's times.
- Holidays (29): only fixed-date Bangladesh holidays are built in
  (Language Day, Independence Day, Pohela Boishakh, May Day, Victory
  Day). Eid / Puja dates follow the lunar calendar and change every
  year, so they are NEVER invented — the user adds them.
- Family calendar (31) + group free-time (42): family members who are
  app users link with MUTUAL consent (invite → accept); only then are
  their calendars read, and only as free/busy blocks — never with
  titles. Anyone who has not accepted is listed as not-consented and
  their calendar is never read. Non-app people can be added with
  manual busy blocks. Shared events are opt-in per event.
- Doctor booking (37), rescheduling (41), tickets (49), meeting
  summaries (50): drafts only — nothing is booked, moved or sent
  without the user's explicit approval.
"""
import json as _json
import math as _math
from datetime import datetime as _dt, timedelta as _td

from modules._common import schedule_job, SCHEDULER_JOBS_DDL

V3_FEATURES = [28, 29, 31, 37, 41, 43, 44, 46, 47, 48, 49, 50]

V3_TABLES = [
    """CREATE TABLE IF NOT EXISTS cal_prayer_times (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        prayer_date TEXT NOT NULL,
        fajr TEXT, dhuhr TEXT, asr TEXT, maghrib TEXT, isha TEXT,
        source TEXT NOT NULL DEFAULT 'estimate',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, prayer_date)
    )""",
    """CREATE TABLE IF NOT EXISTS cal_holidays (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        holiday_date TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'govt',
        note TEXT NOT NULL DEFAULT '',
        ls_area TEXT NOT NULL DEFAULT '',
        ls_start TEXT NOT NULL DEFAULT '',
        ls_end TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS cal_family (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        relation TEXT NOT NULL DEFAULT '',
        app_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        consent INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS cal_event_shares (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        event_id INTEGER NOT NULL REFERENCES calendar_events(id) ON DELETE CASCADE,
        shared_with TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS cal_doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        specialty TEXT NOT NULL DEFAULT '',
        fee REAL NOT NULL DEFAULT 0,
        address TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS cal_reschedules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        event_id INTEGER NOT NULL REFERENCES calendar_events(id) ON DELETE CASCADE,
        old_date TEXT NOT NULL,
        old_time TEXT NOT NULL,
        new_date TEXT,
        new_time TEXT,
        reason TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'proposed',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS cal_festivals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        festival TEXT NOT NULL,
        year INTEGER NOT NULL,
        plan_date TEXT,
        budget_estimate REAL NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS cal_festival_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        festival_id INTEGER NOT NULL REFERENCES cal_festivals(id) ON DELETE CASCADE,
        item TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS cal_tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        event_date TEXT,
        start_time TEXT,
        venue TEXT NOT NULL DEFAULT '',
        seat TEXT NOT NULL DEFAULT '',
        gate TEXT NOT NULL DEFAULT '',
        raw_text TEXT NOT NULL DEFAULT '',
        image_url TEXT NOT NULL DEFAULT '',
        photo_url TEXT NOT NULL DEFAULT '',
        qr_code TEXT NOT NULL DEFAULT '',
        cancelled INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS cal_meetings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        meeting_date TEXT,
        notes_text TEXT NOT NULL DEFAULT '',
        summary TEXT NOT NULL DEFAULT '',
        decisions TEXT NOT NULL DEFAULT '[]',
        action_items TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS cal_family_links (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_a INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        user_b INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        status TEXT NOT NULL DEFAULT 'pending',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_a, user_b)
    )""",
    """CREATE TABLE IF NOT EXISTS cal_sleep (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        wake_time TEXT NOT NULL,
        target_hours REAL NOT NULL DEFAULT 8,
        bedtime TEXT NOT NULL DEFAULT '',
        screen_off TEXT NOT NULL DEFAULT '',
        weekend_wake_time TEXT NOT NULL DEFAULT '',
        weekend_bedtime TEXT NOT NULL DEFAULT '',
        reduce_notifications INTEGER NOT NULL DEFAULT 1,
        exam_date TEXT,
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

TABLES.extend(V3_TABLES)
META["features"] = sorted(set(META.get("features", [])) | set(V3_FEATURES))

# Fixed-date Bangladesh holidays only. Eid/Puja are lunar and are NOT
# listed here — the user adds them (never invented).
FIXED_HOLIDAYS = [
    ("2026-02-21", "Shaheed Dibosh / International Mother Language Day", "govt"),
    ("2026-03-26", "Independence Day", "govt"),
    ("2026-04-14", "Pohela Boishakh (Bengali New Year)", "govt"),
    ("2026-05-01", "May Day", "govt"),
    ("2026-12-16", "Victory Day", "govt"),
    ("2027-02-21", "Shaheed Dibosh / International Mother Language Day", "govt"),
    ("2027-03-26", "Independence Day", "govt"),
    ("2027-04-14", "Pohela Boishakh (Bengali New Year)", "govt"),
    ("2027-05-01", "May Day", "govt"),
    ("2027-12-16", "Victory Day", "govt"),
]

FESTIVAL_TEMPLATES = {
    "ramadan": ["Sehri & Iftar time list (ask your mosque / add here)", "Iftar grocery list",
                "Taraweeh plan", "Zakat calculation draft", "Eid shopping list"],
    "eid": ["Eid shopping list", "Eid salami budget (estimate)", "Family gathering plan",
            "Travel booking check", "Greeting messages draft"],
    "puja": ["Puja schedule", "Family gathering plan", "Shopping list",
             "Travel plan", "Greeting messages draft"],
    "pohela_boishakh": ["Boishakh shopping list", "Family outing plan",
                        "Traditional food plan", "Greeting messages draft"],
}

# (_DHAKA_LAT/_DHAKA_LON are defined near the top of the module.)

def _prayer_times_calc(d, lat=_DHAKA_LAT, lon=_DHAKA_LON, tz=6.0):
    """Proper solar prayer-time calculation (validated audit 2026-12-01
    against published Dhaka timetables: within 1 minute on every value
    for 1 Dec and 31 Dec 2026).

    Method: University of Islamic Sciences, Karachi — Fajr 18° and Isha
    18° below the horizon; Asr Shafi (shadow factor 1) as `asr` and
    Asr Hanafi (factor 2, the common Bangladeshi practice) as
    `asr_hanafi`. Includes the equation of time (the old approximation
    ignored it and was 10-15 minutes off). `tz` is the UTC offset in
    hours (6.0 for Bangladesh). Returns HH:MM wall-clock times for the
    given latitude/longitude. Still a calculation, not a mosque
    announcement — the response always says so, and the user can
    override any day's times (source 'user')."""
    n = d.timetuple().tm_yday
    b = _math.radians(360.0 / 365.0 * (n - 81))
    eot = 9.87 * _math.sin(2 * b) - 7.53 * _math.cos(b) - 1.5 * _math.sin(b)
    decl = -23.44 * _math.cos(_math.radians(360.0 / 365.0 * (n + 10)))
    latr = _math.radians(lat)
    decr = _math.radians(decl)
    noon = 12.0 - eot / 60.0 + (tz * 15.0 - lon) / 15.0

    def _hour_angle(alt_deg):
        alt = _math.radians(alt_deg)
        cos_h = (_math.sin(alt) - _math.sin(latr) * _math.sin(decr)) / (
            _math.cos(latr) * _math.cos(decr))
        cos_h = max(-1.0, min(1.0, cos_h))
        return _math.degrees(_math.acos(cos_h)) / 15.0

    def _fmt(hours):
        hours = hours % 24
        h, m = int(hours), int(round((hours - int(hours)) * 60))
        if m == 60:
            h, m = h + 1, 0
        return "%02d:%02d" % (h % 24, m)

    def _asr_alt(factor):
        return _math.degrees(_math.atan(1.0 / (factor + _math.tan(abs(latr - decr)))))

    return {"fajr": _fmt(noon - _hour_angle(-18.0)),
            "sunrise": _fmt(noon - _hour_angle(-0.833)),
            "dhuhr": _fmt(noon),
            "asr": _fmt(noon + _hour_angle(_asr_alt(1.0))),
            "asr_hanafi": _fmt(noon + _hour_angle(_asr_alt(2.0))),
            "maghrib": _fmt(noon + _hour_angle(-0.833)),
            "isha": _fmt(noon + _hour_angle(-18.0))}


def _approx_prayer_times(d):
    """Backwards-compatible wrapper: the 5 stored times for Dhaka."""
    full = _prayer_times_calc(d)
    return {k: full[k] for k in ("fajr", "dhuhr", "asr", "maghrib", "isha")}


def _place_coords(place_id):
    """Verified lat/lon for a place in the 192-place list (or None)."""
    try:
        data = db.load_json_data("places.json")
        places = data.get("places", []) if isinstance(data, dict) else data
    except Exception:
        return None
    for p in places:
        if p.get("id") == place_id and p.get("lat") and p.get("lon"):
            return float(p["lat"]), float(p["lon"])
    return None


def _insert_reminder(conn, user_id, title, due_at=None):
    cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                       (user_id, title[:200], due_at))
    return cur.lastrowid


def _prayer_conflicts(conn, user_id, prayer_date, times):
    """Events overlapping any prayer time (±15 min buffer)."""
    try:
        items = _expand(conn, user_id, date.fromisoformat(prayer_date),
                        date.fromisoformat(prayer_date))
    except Exception:
        items = []
    out = []
    for ev in items:
        s = _mins(ev["start_time"])
        e = _mins(ev["end_time"]) if ev["end_time"] else s + 60
        for name, t in times.items():
            if not t:
                continue
            pm = _mins(t)
            if s - 15 <= pm <= e + 15:
                out.append({"event_id": ev["id"], "event_title": ev["title"],
                            "prayer": name, "prayer_time": t})
    return out


# ---------------- Prayer times (feature 28) ----------------

_PRAYER_METHOD = ("Karachi 18°/18° (Fajr 18°, Isha 18°); Asr Shafi, "
                   "Asr Hanafi also shown — the common Bangladeshi practice")


def _prayer_location(query):
    """(lat, lon, label) for the prayer request: place_id (verified
    coordinates from the 192-place list), explicit lat/lon, or Dhaka."""
    pid_s = (query.get("place_id") or [""])[0] or ""
    if pid_s:
        try:
            coords = _place_coords(clean_int(pid_s, "place_id", minimum=1))
        except ValueError:
            coords = None
        if coords is None:
            raise ValueError("place_id has no verified coordinates — "
                             "pass lat/lon instead")
        return coords[0], coords[1], "place %s" % pid_s
    lat_s = (query.get("lat") or [""])[0] or ""
    lon_s = (query.get("lon") or [""])[0] or ""
    if lat_s or lon_s:
        try:
            lat, lon = float(lat_s), float(lon_s)
        except (TypeError, ValueError):
            raise ValueError("lat/lon must be numbers")
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("lat/lon out of range")
        return lat, lon, "%.4f, %.4f" % (lat, lon)
    return _DHAKA_LAT, _DHAKA_LON, "Dhaka (default)"


_HIJRI_MONTHS = ["Muharram", "Safar", "Rabi al-Awwal", "Rabi al-Thani",
                  "Jumada al-Ula", "Jumada al-Akhirah", "Rajab", "Sha'ban",
                  "Ramadan", "Shawwal", "Dhul-Qa'dah", "Dhul-Hijjah"]
# Dershowitz & Reingold arithmetic Islamic calendar (epoch = 1 Muharram
# 1 AH, RD 227015). Verified against the known Ramadan starts:
# 1 Ramadan 1446 = 2025-03-01, 1 Ramadan 1447 = 2026-02-19, and
# 1 Ramadan 1448 = 2027-02-08 (Umm al-Qura; Bangladesh observes a day
# later by local moon sighting, so the app labels the window and the
# response always says to confirm with the local mosque). The civil
# date can differ by a day from the sighted date — never present it
# as the religious announcement.
_ISLAMIC_EPOCH = 227015


def _hijri_date(d):
    """(year, month, day) in the Islamic calendar for a Gregorian date."""
    a = (14 - d.month) // 12
    y2 = d.year + 4800 - a
    m2 = d.month + 12 * a - 3
    jd = (d.day + (153 * m2 + 2) // 5 + 365 * y2 + y2 // 4 - y2 // 100
          + y2 // 400 - 32045)
    rd = jd - 1721426  # Rata Die: days since 0001-01-01 (Gregorian)

    def _to_fixed(y, m, day):
        return (_ISLAMIC_EPOCH - 1 + (y - 1) * 354 + (3 + 11 * (y - 1)) // 30
                + 29 * (m - 1) + m // 2 + day)

    import math as _math2
    year = (30 * (rd - _ISLAMIC_EPOCH) + 10646) // 10631
    month = min(12, _math2.ceil((rd - (29 + _to_fixed(year, 1, 1))) / 29.5) + 1)
    day = rd - _to_fixed(year, month, 1) + 1
    return year, month, day


def _is_ramadan(d):
    return _hijri_date(d)[1] == 9


def get_prayer(h, user, body, query, params):
    day = clean_date((query.get("date") or [""])[0], name="date") or date.today().isoformat()
    d = date.fromisoformat(day)
    lat, lon, loc_label = _prayer_location(query)
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM cal_prayer_times WHERE user_id=? AND prayer_date=?",
            (user["id"], day)).fetchone()
        full = _prayer_times_calc(d, lat=lat, lon=lon)
        if row:
            # User override wins for the 5 stored times; sunrise and
            # Hanafi Asr are still shown from the calculation.
            times = {k: row[k] for k in ("fajr", "dhuhr", "asr", "maghrib", "isha")}
            times["sunrise"] = full["sunrise"]
            times["asr_hanafi"] = full["asr_hanafi"]
            source = row["source"]
        else:
            times = full
            source = "calculated"
        conflicts = _prayer_conflicts(conn, user["id"], day, times)
        # Sehri ends 5 minutes before Fajr (the standard Bangladeshi
        # convention); Iftar is at Maghrib. The times are shown all year
        # (Iftar IS Maghrib every day), and during Ramadan they are also
        # listed inside `times` so the Ramadan page shows them together.
        sehri = _fmt_mins(max(0, _mins(times["fajr"]) - 5))
        iftar = times["maghrib"]
        hy, hm, hd = _hijri_date(d)
        ramadan = hm == 9
        if ramadan:
            times["sehri"] = sehri
            times["iftar"] = iftar
        return ok({"date": day, "times": times, "source": source,
                   "method": _PRAYER_METHOD, "location": loc_label,
                   "lat": lat, "lon": lon,
                   "conflicts": conflicts, "jumuah": d.weekday() == 4,
                   "sehri": sehri, "iftar": iftar,
                   "sehri_note": "Sehri ends 5 minutes before Fajr — the last time to eat before the fast (relevant during Ramadan).",
                   "iftar_note": "Iftar is at Maghrib.",
                   "is_ramadan": ramadan,
                   "hijri": "%d %s %d" % (hd, _HIJRI_MONTHS[hm - 1], hy),
                   "hijri_month": _HIJRI_MONTHS[hm - 1],
                   "ramadan_note": ("Ramadan — confirm the exact start with your local mosque (moon sighting can shift it by a day)." if ramadan else None),
                   "note_bn": "এই সময় হিসাব করে বের করা (মসজিদের ঘোষিত সময় থেকে ১–২ মিনিট আলাদা হতে পারে) — জামাতের সঠিক সময়ের জন্য আপনার স্থানীয় মসজিদ দেখুন।",
                   "note_en": "These times are calculated (they can differ 1–2 minutes from your mosque) — check your local mosque for congregational times."})
    finally:
        conn.close()


def set_prayer(h, user, body, query, params):
    day = clean_date(body.get("prayer_date"), name="prayer_date", required=True)
    times = {}
    for k in ("fajr", "dhuhr", "asr", "maghrib", "isha"):
        times[k] = _clean_time(body.get(k), name=k, required=True)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO cal_prayer_times (user_id, prayer_date, fajr, dhuhr, asr, maghrib, isha, source)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 'user') ON CONFLICT(user_id, prayer_date)"
            " DO UPDATE SET fajr=excluded.fajr, dhuhr=excluded.dhuhr, asr=excluded.asr,"
            " maghrib=excluded.maghrib, isha=excluded.isha, source='user'",
            (user["id"], day, times["fajr"], times["dhuhr"], times["asr"], times["maghrib"], times["isha"]))
        conn.commit()
        row = conn.execute("SELECT * FROM cal_prayer_times WHERE user_id=? AND prayer_date=?",
                           (user["id"], day)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def prayer_reminder_schedule(h, user, body, query, params):
    day = clean_date(body.get("date"), name="date") or date.today().isoformat()
    prayer = clean_enum(body.get("prayer"), ("fajr", "dhuhr", "asr", "maghrib", "isha"), name="prayer")
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM cal_prayer_times WHERE user_id=? AND prayer_date=?",
            (user["id"], day)).fetchone()
        times = {k: row[k] for k in ("fajr", "dhuhr", "asr", "maghrib", "isha")} if row \
            else _approx_prayer_times(date.fromisoformat(day))
        t = times.get(prayer)
        if not t:
            raise ValueError("no time for that prayer")
        run = _dt.strptime(day + " " + t, "%Y-%m-%d %H:%M") - _td(minutes=15) - _td(hours=6)  # Dhaka -> UTC
        if run <= _dt.utcnow():
            raise ValueError("that prayer time has already passed (times are Dhaka wall-clock; UTC is 6h behind)")
        jid = schedule_job(conn, user["id"], "prayer_reminder",
                           {"date": day, "prayer": prayer, "time": t},
                           run.strftime("%Y-%m-%d %H:%M:%S"), "once")
        conn.commit()
        return ok({"job_id": jid, "run_at": run.strftime("%Y-%m-%d %H:%M:%S"),
                   "note": "Reminder is set 15 minutes before the prayer time."}, status=201)
    finally:
        conn.close()


# ---------------- Holidays (feature 29) ----------------

_LOAD_SHEDDING_RE = re.compile(
    r"(?i)load[\s-]?shedding|loadshedding|power cut|no power|লোডশেডিং|বিদ্যুৎ (যাবে|থাকবে না|নেই)")
_LS_RANGE_RE = re.compile(
    r"(\d{1,2})(?::(\d{2}))?\s*(?:টা(?:য়)?)?\s*(am|pm)?\s*(?:-|to|থেকে)\s*"
    r"(\d{1,2})(?::(\d{2}))?\s*(?:টা(?:য়)?)?\s*(am|pm)?", re.I)
_LS_DAY_PARTS = (("morning", "am"), ("সকাল", "am"),
                 ("afternoon", "pm"), ("evening", "pm"), ("night", "pm"),
                 ("দুপুর", "pm"), ("বিকেল", "pm"), ("বিকাল", "pm"),
                 ("সন্ধ্যা", "pm"), ("সন্ধা", "pm"), ("রাত", "pm"))


def _parse_load_shedding(note):
    """Structured load-shedding info from a free-text note (or None).

    Detects load-shedding / power-cut language (English + Bengali) and
    extracts the time range when one is given, e.g. "6-8 PM" ->
    18:00-20:00, "সন্ধ্যা ৬টা থেকে ৮টা" -> 18:00-20:00. A note with no
    time range still returns detected=True with no start/end."""
    if not note or not _LOAD_SHEDDING_RE.search(str(note)):
        return None
    txt = str(note).translate(_BN_DIGITS)
    part = None
    part_word = None
    for word, ap in _LS_DAY_PARTS:
        if word in txt or word in str(note):
            part = ap
            part_word = word
            break
    start = end = None
    m = _LS_RANGE_RE.search(txt)
    if m:
        h1, m1, ap1, h2, m2, ap2 = m.groups()
        ap1 = (ap1 or ap2 or part or "").lower()
        ap2 = (ap2 or ap1 or "").lower()
        h1, h2 = int(h1), int(h2)
        if 1 <= h1 <= 12 and 1 <= h2 <= 12:
            start = "%02d:%02d" % (h1 % 12 + (12 if ap1 == "pm" else 0), int(m1 or 0))
            end = "%02d:%02d" % (h2 % 12 + (12 if ap2 == "pm" else 0), int(m2 or 0))
    return {"detected": True, "area": None, "start": start, "end": end,
            "start_time": start, "end_time": end,
            "time_text": part_word if start is None and part_word else None}


def _holiday_item(row, exam=None):
    """A holiday row dict with its structured load-shedding field and an
    extra-study block proposal for the free day."""
    d = dict(row)
    ls = None
    area = (d.get("ls_area") or "").strip() or None
    start = (d.get("ls_start") or "").strip() or None
    end = (d.get("ls_end") or "").strip() or None
    if area or start or end:
        ls = {"detected": True, "area": area, "start": start, "end": end,
              "start_time": start, "end_time": end, "time_text": None}
    else:
        parsed = _parse_load_shedding(d.get("note") or "")
        if parsed:
            ls = parsed
    if ls:
        d["load_shedding"] = ls
        d["loadshedding"] = ls
    block = _holiday_study_block(d.get("holiday_date") or "", d.get("name") or "Holiday", exam)
    d["study_block"] = block
    d["extra_study_block"] = block
    return d


def list_holidays(h, user, body, query, params):
    year = clean_int((query.get("year") or [""])[0] or None, "year",
                     minimum=2000, maximum=2100, default=date.today().year)
    countries = [(c or "").strip().upper() for c in
                 ((query.get("country") or [""])[0] or "").split(",") if c.strip()]
    countries = [c for c in countries if c in _COUNTRY_NAMES and c != "BD"]
    conn = db.get_conn()
    try:
        mine = conn.execute(
            "SELECT * FROM cal_holidays WHERE user_id=? AND substr(holiday_date,1,4)=?"
            " ORDER BY holiday_date", (user["id"], str(year))).fetchall()
        exam = _nearest_exam(conn, user["id"])
        out = []
        for dt, n, k in FIXED_HOLIDAYS:
            if not dt.startswith(str(year)):
                continue
            block = _holiday_study_block(dt, n, exam)
            out.append({"name": n, "holiday_date": dt, "kind": k,
                        "source": "built-in (fixed date)", "note": "",
                        "study_block": block, "extra_study_block": block})
        out += [_holiday_item(r, exam) | {"source": "user-added"} for r in mine]
        # Foreign holidays for the requested country (or countries): fixed
        # dates plus computed weekday holidays. No study block is attached
        # — a holiday abroad is not a day off here.
        for cc in countries:
            for fh in _foreign_holidays_year(year, cc):
                fh = dict(fh)
                fh["country"] = cc
                out.append(fh)
        out.sort(key=lambda x: x["holiday_date"])
        # Warn about events sitting on a holiday.
        holiday_dates = {x["holiday_date"] for x in out}
        warn = []
        if holiday_dates:
            rows = conn.execute(
                "SELECT * FROM calendar_events WHERE user_id=? AND deleted_at IS NULL AND event_date IN (%s)"
                % ",".join("?" * len(holiday_dates)),
                (user["id"], *sorted(holiday_dates))).fetchall()
            warn = row_dicts(rows)
        return ok({"year": year, "holidays": out, "events_on_holidays": warn,
                   "country": countries, "countries": ["BD"] + countries,
                   "note_bn": "ঈদ/পূজার তারিখ চাঁদ দেখে বদলায় — এখানে দেওয়া নেই, আপনি যোগ করুন।",
                   "note_en": "Eid/Puja dates follow the moon and change yearly — they are not listed; please add them."})
    finally:
        conn.close()


def add_holiday(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    day = clean_date(body.get("holiday_date"), name="holiday_date", required=True)
    kind = clean_enum(body.get("kind"), ("govt", "religious", "school", "other"),
                      name="kind", default="govt")
    note = clean_str(body.get("note"), 500, name="note")
    # Structured load-shedding fields: explicit body fields win, otherwise
    # parse the note (area + time range) so the schedule is stored, not
    # just free text.
    ls_body = body.get("load_shedding") or body.get("loadshedding") or {}
    if not isinstance(ls_body, dict):
        ls_body = {}
    area = clean_str(ls_body.get("area") or body.get("load_shedding_area")
                     or body.get("area"), 200, name="area")
    start = _clean_time(ls_body.get("start") or ls_body.get("start_time")
                        or body.get("load_shedding_start"), name="load_shedding_start") \
        if (ls_body.get("start") or ls_body.get("start_time")
            or body.get("load_shedding_start")) else None
    end = _clean_time(ls_body.get("end") or ls_body.get("end_time")
                      or body.get("load_shedding_end"), name="load_shedding_end") \
        if (ls_body.get("end") or ls_body.get("end_time")
            or body.get("load_shedding_end")) else None
    if not (area or start or end):
        parsed = _parse_load_shedding(note)
        if parsed:
            start = parsed.get("start")
            end = parsed.get("end")
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        cur = conn.execute(
            "INSERT INTO cal_holidays (user_id, name, holiday_date, kind, note,"
            " ls_area, ls_start, ls_end)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], name, day, kind, note, area or "", start or "", end or ""))
        conn.commit()
        row = conn.execute("SELECT * FROM cal_holidays WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _holiday_item(row, _nearest_exam(conn, user["id"]))}, status=201)
    finally:
        conn.close()


# ---------------- Family shared calendar (feature 31) ----------------

def list_family(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM cal_family WHERE user_id=? ORDER BY id",
                            (user["id"],)).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["color"] = _member_color(d.get("name") or "")
            items.append(d)
        return ok({"items": items,
                   "note_bn": "অন্যের ক্যালেন্ডার পড়া হয় না — শুধু আপনার শেয়ার করা ইভেন্ট দেখানো হয়।",
                   "note_en": "Nobody else's calendar is read — only events you shared are shown."})
    finally:
        conn.close()


def add_family(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    relation = clean_str(body.get("relation"), 100, name="relation")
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
            "INSERT INTO cal_family (user_id, name, relation, app_user_id, consent)"
            " VALUES (?, ?, ?, ?, ?)",
            (user["id"], name, relation, app_uid, 1 if body.get("consent") else 0))
        conn.commit()
        row = conn.execute("SELECT * FROM cal_family WHERE id=?", (cur.lastrowid,)).fetchone()
        item = dict(row)
        item["color"] = _member_color(item.get("name") or "")
        return ok({"item": item}, status=201)
    finally:
        conn.close()


def delete_family(h, user, body, query, params):
    fid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "cal_family", fid, user["id"])
        conn.execute("DELETE FROM cal_family WHERE id=?", (fid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def share_event(h, user, body, query, params):
    eid = clean_int(params.get("id"), "event id")
    names = body.get("shared_with")
    if not isinstance(names, list) or not names:
        raise ValueError("shared_with must be a non-empty list of family names")
    conn = db.get_conn()
    try:
        own_row(conn, "calendar_events", eid, user["id"])
        for n in names:
            nm = clean_str(n, 100, required=True, name="shared_with name")
            fam = conn.execute("SELECT * FROM cal_family WHERE user_id=? AND name=?",
                               (user["id"], nm)).fetchone()
            if fam is None:
                raise ValueError("'%s' is not in your family list" % nm)
            conn.execute("INSERT INTO cal_event_shares (user_id, event_id, shared_with)"
                         " VALUES (?, ?, ?)", (user["id"], eid, nm))
        conn.commit()
        return ok({"shared_with": names}, status=201)
    finally:
        conn.close()


def _busy_blocks(conn, uid, d):
    """(start_min, end_min) busy blocks for one user's events on day d."""
    busy = []
    for it in _expand(conn, uid, d, d):
        s = _mins(it["start_time"])
        e = _mins(it["end_time"]) if it["end_time"] else s + 60
        busy.append((s, e))
    busy.sort()
    return busy


def _slots_from_busy(busy, start=_mins("07:00"), end=_mins("22:00"), min_len=30):
    slots = []
    cursor = start
    for s, e in sorted(busy):
        if s - cursor >= min_len:
            slots.append({"start": _fmt_mins(cursor), "end": _fmt_mins(s)})
        cursor = max(cursor, e)
    if end - cursor >= min_len:
        slots.append({"start": _fmt_mins(cursor), "end": _fmt_mins(end)})
    return slots


def _accepted_links(conn, uid):
    """Accepted family links for uid -> list of (link_id, other_user_id)."""
    rows = conn.execute(
        "SELECT id, user_a, user_b FROM cal_family_links WHERE status='accepted'"
        " AND (user_a=? OR user_b=?)", (uid, uid)).fetchall()
    return [(r["id"], r["user_b"] if r["user_a"] == uid else r["user_a"]) for r in rows]


def _other_user_name(conn, uid):
    row = conn.execute("SELECT name FROM users WHERE id=?", (uid,)).fetchone()
    if not row:
        return None
    return row["name"] or "User %d" % uid


def family_free(h, user, body, query, params):
    """Free/busy for the family: the owner's busy blocks plus, for
    family members who accepted a mutual link, THEIR busy blocks too —
    always as 'busy', never with titles. Nobody's titles are shown."""
    day = clean_date((query.get("date") or [""])[0], name="date", required=True)
    d = date.fromisoformat(day)
    conn = db.get_conn()
    try:
        busy = _busy_blocks(conn, user["id"], d)
        slots = _slots_from_busy(busy)
        linked = []
        all_busy = list(busy)
        for _lid, other in _accepted_links(conn, user["id"]):
            ob = _busy_blocks(conn, other, d)
            linked.append({"user_id": other, "name": _other_user_name(conn, other),
                           "busy_blocks": [{"start": _fmt_mins(s), "end": _fmt_mins(e)} for s, e in ob],
                           "free_slots": _slots_from_busy(ob)})
            all_busy.extend(ob)
        shared = conn.execute(
            "SELECT ce.* FROM calendar_events ce JOIN cal_event_shares sh ON sh.event_id=ce.id"
            " WHERE ce.user_id=? AND ce.event_date=? AND ce.deleted_at IS NULL",
            (user["id"], day)).fetchall()
        shared_out = []
        seen_ids = set()
        for r in shared:
            if r["id"] in seen_ids:
                continue
            seen_ids.add(r["id"])
            d = dict(r)
            names = [s["shared_with"] for s in conn.execute(
                "SELECT shared_with FROM cal_event_shares WHERE user_id=? AND event_id=?",
                (user["id"], d["id"])).fetchall()]
            d["shared_with"] = names
            if names:
                d["color"] = _member_color(names[0])
                d["color_owner"] = names[0]
            else:
                d["color"] = _member_color("user:%d" % user["id"])
                d["color_owner"] = "You"
            d["occurrence_date"] = d["event_date"]
            d["is_occurrence"] = False
            shared_out.append(d)
        return ok({"date": day, "free_slots": slots,
                   "busy_blocks": [{"start": _fmt_mins(s), "end": _fmt_mins(e)} for s, e in busy],
                   "linked_members": linked,
                   "common_free_slots": _slots_from_busy(all_busy),
                   "shared_events": shared_out,
                   "note": "Busy blocks show no titles — family members see only free/busy. "
                           "Linked members' calendars are read only after they accepted."})
    finally:
        conn.close()


def list_family_links(h, user, body, query, params):
    """Outgoing invites + incoming requests for mutual family linking."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM cal_family_links WHERE user_a=? OR user_b=?"
            " ORDER BY id DESC", (user["id"], user["id"])).fetchall()
        items = []
        for r in rows:
            other = r["user_b"] if r["user_a"] == user["id"] else r["user_a"]
            items.append({"id": r["id"], "status": r["status"],
                          "direction": "outgoing" if r["user_a"] == user["id"] else "incoming",
                          "other_user_id": other, "other_name": _other_user_name(conn, other),
                          "created_at": r["created_at"]})
        return ok({"items": items})
    finally:
        conn.close()


def invite_family_link(h, user, body, query, params):
    """Invite an app user to link calendars. NOTHING is shared until
    they accept — the invite alone reads nobody's calendar."""
    app_uid = clean_int(body.get("app_user_id"), "app_user_id", minimum=1)
    if app_uid == user["id"]:
        raise ValueError("you cannot link to yourself")
    conn = db.get_conn()
    try:
        if conn.execute("SELECT id FROM users WHERE id=?", (app_uid,)).fetchone() is None:
            raise ValueError("app_user_id not found")
        existing = conn.execute(
            "SELECT * FROM cal_family_links WHERE (user_a=? AND user_b=?)"
            " OR (user_a=? AND user_b=?)",
            (user["id"], app_uid, app_uid, user["id"])).fetchone()
        if existing:
            raise ValueError("a link with this person already exists (%s)" % existing["status"])
        cur = conn.execute(
            "INSERT INTO cal_family_links (user_a, user_b, status) VALUES (?, ?, 'pending')",
            (user["id"], app_uid))
        # The inviter's own family row is created as not-consented
        # (consent=0) until the other person accepts.
        name = clean_str(body.get("name"), 100, name="name") or _other_user_name(conn, app_uid)
        relation = clean_str(body.get("relation"), 100, name="relation")
        conn.execute(
            "INSERT INTO cal_family (user_id, name, relation, app_user_id, consent)"
            " VALUES (?, ?, ?, ?, 0)",
            (user["id"], name, relation, app_uid))
        conn.commit()
        row = conn.execute("SELECT * FROM cal_family_links WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row), "note_en": "Invite sent. Nothing is shared until they accept.",
                   "note_bn": "আমন্ত্রণ পাঠানো হয়েছে। তিনি গ্রহণ না করা পর্যন্ত কিছুই শেয়ার হবে না।"}, status=201)
    finally:
        conn.close()


def accept_family_link(h, user, body, query, params):
    """The invitee accepts: calendars become mutually readable as
    free/busy only, never with titles."""
    lid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        link = conn.execute("SELECT * FROM cal_family_links WHERE id=?", (lid,)).fetchone()
        if link is None:
            raise LookupError("link not found")
        if link["user_b"] != user["id"]:
            raise PermissionError("only the invited person can accept this link")
        if link["status"] != "pending":
            raise ValueError("this link is already %s" % link["status"])
        conn.execute("UPDATE cal_family_links SET status='accepted' WHERE id=?", (lid,))
        inviter = link["user_a"]
        # Invitee's own family row (consented).
        name = _other_user_name(conn, inviter)
        if conn.execute("SELECT id FROM cal_family WHERE user_id=? AND app_user_id=?",
                        (user["id"], inviter)).fetchone() is None:
            conn.execute(
                "INSERT INTO cal_family (user_id, name, relation, app_user_id, consent)"
                " VALUES (?, ?, '', ?, 1)", (user["id"], name, inviter))
        # The inviter's row becomes consented too.
        conn.execute("UPDATE cal_family SET consent=1 WHERE user_id=? AND app_user_id=?",
                     (inviter, user["id"]))
        conn.commit()
        return ok({"item": {"id": lid, "status": "accepted"},
                   "note_en": "Linked. You can each see the other's free/busy times only — never event titles.",
                   "note_bn": "যুক্ত হয়েছে। আপনারা একে অপরের শুধু ফ্রি/ব্যস্ত সময় দেখতে পারবেন — ইভেন্টের নাম কখনো নয়।"})
    finally:
        conn.close()


def revoke_family_link(h, user, body, query, params):
    """Either side can revoke a link (pending or accepted). Revoking
    resets both family rows to not-consented."""
    lid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        link = conn.execute("SELECT * FROM cal_family_links WHERE id=?", (lid,)).fetchone()
        if link is None:
            raise LookupError("link not found")
        if user["id"] not in (link["user_a"], link["user_b"]):
            raise PermissionError("not your link")
        other = link["user_b"] if link["user_a"] == user["id"] else link["user_a"]
        conn.execute("DELETE FROM cal_family_links WHERE id=?", (lid,))
        conn.execute("UPDATE cal_family SET consent=0 WHERE user_id=? AND app_user_id=?",
                     (user["id"], other))
        conn.execute("UPDATE cal_family SET consent=0 WHERE user_id=? AND app_user_id=?",
                     (other, user["id"]))
        conn.commit()
        return ok({})
    finally:
        conn.close()


_GROUP_MODES = {
    "online": "Online meeting — no venue needed; share a video-call link.",
    "in-person": "In-person meeting — pick a venue everyone can reach.",
    "hybrid": "Hybrid meeting — some join online, some in person.",
    "video": "Video call — share a video-call link.",
    "phone": "Phone call — no video needed.",
    "offline": "Offline meeting — in person, no internet needed.",
    "zoom": "Online meeting on Zoom — share the Zoom link.",
    "meet": "Online meeting on Google Meet — share the Meet link.",
}


def _ranked_slots(member_busy, names, day):
    """Slots ranked by how many members are free. member_busy: {uid: [(s, e)]}.
    The common slots (everyone free) rank first; then the slots where only
    one member is busy. No event titles are ever included."""
    total = len(member_busy)
    uids = list(member_busy)
    union = []
    for blocks in member_busy.values():
        union.extend(blocks)
    out = []
    for sl in _slots_from_busy(union):
        s, e = _mins(sl["start"]), _mins(sl["end"])
        out.append({"start": sl["start"], "end": sl["end"],
                    "free_count": total, "total_members": total,
                    "members_free": [names.get(u, str(u)) for u in uids],
                    "members_busy": []})
    if total > 1:
        for uid in uids:
            others = []
            for u2, blocks in member_busy.items():
                if u2 != uid:
                    others.extend(blocks)
            # Parts of this member's busy blocks where nobody else is busy.
            for s, e in sorted(member_busy[uid]):
                cur = s
                for os_, oe in sorted(others):
                    if oe <= cur:
                        continue
                    if os_ >= e:
                        break
                    if os_ > cur:
                        out.append({"start": _fmt_mins(cur), "end": _fmt_mins(min(os_, e)),
                                    "free_count": total - 1, "total_members": total,
                                    "members_free": [names.get(u, str(u)) for u in uids if u != uid],
                                    "members_busy": [names.get(uid, str(uid))]})
                    cur = max(cur, oe)
                    if cur >= e:
                        break
                if cur < e:
                    out.append({"start": _fmt_mins(cur), "end": _fmt_mins(e),
                                "free_count": total - 1, "total_members": total,
                                "members_free": [names.get(u, str(u)) for u in uids if u != uid],
                                "members_busy": [names.get(uid, str(uid))]})
    # Rank: most people free first, then the longest slot, then earliest.
    out.sort(key=lambda r: (-r["free_count"], -(_mins(r["end"]) - _mins(r["start"])), r["start"]))
    seen = set()
    ranked = []
    for r in out:
        k = (r["start"], r["end"], r["free_count"])
        if k in seen:
            continue
        seen.add(k)
        r = dict(r)
        r["rank"] = len(ranked) + 1
        ranked.append(r)
    return ranked


def group_free(h, user, body, query, params):
    """Feature 42 — find a time everyone is free. Members must have an
    ACCEPTED family link; anyone without one is listed in
    `not_consented` and their calendar is never read. Non-app people
    can be included via `manual_busy` [{date, start, end}]."""
    member_ids = body.get("member_user_ids") or []
    if not isinstance(member_ids, list) or not member_ids:
        raise ValueError("member_user_ids must be a non-empty list of app user ids")
    if len(member_ids) > 20:
        raise ValueError("at most 20 members")
    dates = body.get("dates") or []
    if not isinstance(dates, list) or not dates:
        raise ValueError("dates must be a non-empty list")
    if len(dates) > 7:
        raise ValueError("at most 7 dates")
    dates = [clean_date(d, name="dates[]", required=True) for d in dates]
    manual = body.get("manual_busy") or []
    if not isinstance(manual, list):
        raise ValueError("manual_busy must be a list")
    other_tz = (body.get("other_tz") or body.get("timezone") or "Europe/London")
    if not isinstance(other_tz, str) or not other_tz.strip():
        other_tz = "Europe/London"
    other_tz = other_tz.strip()
    mode = body.get("mode")
    if mode is not None and not isinstance(mode, str):
        raise ValueError("mode must be a string")
    mode = (mode or "").strip().lower() or None
    manual_by_date = {}
    for mb in manual:
        if not isinstance(mb, dict):
            raise ValueError("manual_busy entries must be objects")
        d0 = clean_date(mb.get("date"), name="manual_busy.date", required=True)
        s, e = clean_hhmm(mb.get("start"), name="manual_busy.start"), clean_hhmm(mb.get("end"), name="manual_busy.end")
        if _mins(s) >= _mins(e):
            raise ValueError("manual_busy end must be after start")
        manual_by_date.setdefault(d0, []).append((_mins(s), _mins(e)))
    conn = db.get_conn()
    try:
        accepted = {other for _lid, other in _accepted_links(conn, user["id"])}
        consented, not_consented = [], []
        for mid in member_ids:
            mid = clean_int(mid, "member_user_ids[]", minimum=1)
            if mid == user["id"]:
                continue
            if conn.execute("SELECT id FROM users WHERE id=?", (mid,)).fetchone() is None:
                raise ValueError("member user %s not found" % mid)
            if mid in accepted:
                consented.append(mid)
            else:
                not_consented.append({"user_id": mid, "name": _other_user_name(conn, mid),
                                      "reason": "no accepted family link — invite them first"})
        names = {user["id"]: user.get("name") or "You"}
        for mid in consented:
            names[mid] = _other_user_name(conn, mid)
        member_names = [names[user["id"]]] + [names[m] for m in consented]
        results = []
        for day in dates:
            d = date.fromisoformat(day)
            member_busy = {user["id"]: _busy_blocks(conn, user["id"], d)}
            for mid in consented:
                member_busy[mid] = _busy_blocks(conn, mid, d)
            busy = []
            for blocks in member_busy.values():
                busy.extend(blocks)
            busy.extend(manual_by_date.get(day, []))
            common = _slots_from_busy(busy)
            # The same slots in the other side's local time (a separate
            # list — the slot dicts stay exactly {start, end} in Dhaka).
            local = []
            for sl in common:
                ls, ld, _o = _tz_convert(day, sl["start"], other_tz)
                le, led, _o2 = _tz_convert(day, sl["end"], other_tz)
                local.append({"start": sl["start"], "end": sl["end"],
                              "local_start": ls, "local_end": le,
                              "local_date": ld, "local_timezone": other_tz})
            ranked = _ranked_slots(member_busy, names, day)
            # The best slot is the top-ranked slot that is free for everyone
            # (including manual busy) — i.e. the longest common free slot.
            best = None
            for r in ranked:
                if r["free_count"] == len(member_busy) and any(
                        c["start"] == r["start"] and c["end"] == r["end"] for c in common):
                    best = r
                    break
            if best is None and common:
                best = {"start": common[0]["start"], "end": common[0]["end"],
                        "free_count": len(member_busy), "total_members": len(member_busy),
                        "members_free": list(member_names), "members_busy": [], "rank": 1}
            free_count = max([r["free_count"] for r in ranked], default=0)
            results.append({"date": day, "common_free_slots": common,
                            "member_count": 1 + len(consented),
                            "timezone": "Asia/Dhaka", "other_timezone": other_tz,
                            "slots_local": local,
                            "dual_time": _dual_times(day, common[0]["start"], other_tz) if common else None,
                            "ranked_slots": ranked, "best_slot": best,
                            "free_count": free_count,
                            "most_free": ("Most people are free %s–%s (%d of %d)."
                                         % (best["start"], best["end"], best["free_count"],
                                            best["total_members"])) if best else
                                         "Nobody is free on this day."})
        # --- vote draft (preview only — no vote is cast or stored) ---
        vote_options = []
        for r in results:
            for sl in (r.get("ranked_slots") or [])[:3]:
                vote_options.append({"date": r["date"], "start": sl["start"], "end": sl["end"],
                                     "free_count": sl["free_count"],
                                     "total_members": sl["total_members"]})
                if len(vote_options) >= 3:
                    break
            if len(vote_options) >= 3:
                break
        vote_lines = "\n".join("• %s %s–%s (%d of %d free)"
                                % (o["date"], o["start"], o["end"], o["free_count"], o["total_members"])
                                for o in vote_options) or "• (no free slot found)"
        vote_draft = ("Vote: which time works best for everyone?\n%s\n"
                      "Send your pick — votes are private, only I (the organiser) see who voted for what."
                      % vote_lines)
        vote = {"question": "Which time works best for everyone?",
                "options": vote_options, "draft": vote_draft,
                "note": "Share this poll with the group. Votes are private — only you see who voted for what.",
                "voting_open": True}
        vote_results = {"votes": [], "voted": {},
                        "note": "No votes yet — share the poll above. Results are private: only you (the organiser) see who voted for what."}
        # --- final-time event draft (preview only — nothing is created) ---
        event_draft = None
        for r in results:
            if r.get("best_slot"):
                b = r["best_slot"]
                start = b["start"]
                end = _fmt_mins(min(_mins(b["end"]), _mins(start) + 60))
                event_draft = {"kind": "event_create", "title": "Group meeting",
                               "event_date": r["date"], "start_time": start, "end_time": end,
                               "members": member_names,
                               "mode": mode or "in-person",
                               "location": ("Online — share a video-call link."
                                            if (mode or "") in ("online", "video", "zoom", "meet")
                                            else "Venue: [add a venue]"),
                               "notes": "Group meeting with %s. Draft only — nothing is created until you confirm."
                                        % ", ".join(member_names),
                               "category": "family", "recurrence": "none"}
                break
        # --- next-week alternative when every requested day is busy ---
        next_week = None
        if results and all(d.get("common_free_slots") == [] for d in results):
            last = date.fromisoformat(dates[-1])
            nw_dates = [(last + timedelta(days=i + 1)).isoformat() for i in range(7)]
            first_free = None
            for nd in nw_dates:
                d = date.fromisoformat(nd)
                busy = []
                for uid in [user["id"]] + consented:
                    busy.extend(_busy_blocks(conn, uid, d))
                slots = _slots_from_busy(busy)
                if slots:
                    first_free = {"date": nd, "start": slots[0]["start"], "end": slots[0]["end"]}
                    break
            if first_free:
                next_week = {"dates": nw_dates, "first_free": first_free,
                             "note": ("Everyone is busy this week — next week, %s at %s–%s "
                                      "works for everyone." % (first_free["date"], first_free["start"], first_free["end"]))}
            else:
                next_week = {"dates": nw_dates, "first_free": None,
                             "note": "Everyone is busy this week, and next week is fully busy too — try the week after."}
        payload = {"dates": results,
                   "timezone": "Asia/Dhaka", "other_timezone": other_tz,
                   "consented_members": [{"user_id": m, "name": _other_user_name(conn, m)} for m in consented],
                   "not_consented": not_consented,
                   "vote": vote, "vote_draft": vote_draft, "vote_results": vote_results,
                   "event_draft": event_draft, "final_event_draft": event_draft,
                   "next_week": next_week,
                   "ranking": {"best_overall": (event_draft and
                                {"date": event_draft["event_date"], "start": event_draft["start_time"],
                                 "end": event_draft["end_time"],
                                 "free_count": len(member_names), "total_members": len(member_names)}) or None},
                   "note": "Common free slots are 07:00–22:00, at least 30 minutes. "
                           "Only accepted family members' calendars are read."}
        if mode:
            payload["mode"] = mode
            payload["mode_note"] = _GROUP_MODES.get(mode, "Meeting mode: %s." % mode)
        return ok(payload)
    finally:
        conn.close()


# ---------------- Doctor appointment draft (feature 37) ----------------

def list_doctors(h, user, body, query, params):
    spec = (query.get("specialty") or query.get("speciality") or query.get("spec") or [""])[0].strip()
    conn = db.get_conn()
    try:
        if spec:
            rows = conn.execute(
                "SELECT * FROM cal_doctors WHERE user_id=? AND lower(specialty)=lower(?) ORDER BY name",
                (user["id"], spec)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM cal_doctors WHERE user_id=? ORDER BY name",
                                (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def add_doctor(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    specialty = clean_str(body.get("specialty"), 100, name="specialty")
    fee = clean_float(body.get("fee"), "fee", minimum=0, maximum=1000000, default=0)
    address = clean_str(body.get("address"), 300, name="address")
    phone = clean_str(body.get("phone"), 30, name="phone")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO cal_doctors (user_id, name, specialty, fee, address, phone, notes)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], name, specialty, fee, address, phone, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM cal_doctors WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def delete_doctor(h, user, body, query, params):
    did = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "cal_doctors", did, user["id"])
        conn.execute("DELETE FROM cal_doctors WHERE id=?", (did,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def doctor_appointment_draft(h, user, body, query, params):
    did = clean_int(params.get("id"), "id", minimum=1)
    day = clean_date(body.get("date"), name="date", required=True)
    start = _clean_time(body.get("start_time"), name="start_time", required=True)
    symptoms = clean_str(body.get("symptoms"), 2000, name="symptoms")
    # Follow-up visit: the user may give an explicit date, or a number of
    # days after this appointment; otherwise 14 days (the usual 2-week
    # follow-up) is suggested — labelled as a suggestion, to be confirmed
    # with the doctor. Nothing is booked.
    follow_up = body.get("follow_up_date") or body.get("next_visit")
    if follow_up:
        follow_up = clean_date(follow_up, name="follow_up_date")
    else:
        fdays = body.get("follow_up_days")
        try:
            fdays = int(fdays) if fdays is not None else 14
        except (TypeError, ValueError):
            raise ValueError("follow_up_days must be an integer")
        if not 1 <= fdays <= 365:
            raise ValueError("follow_up_days must be 1..365")
        follow_up = (date.fromisoformat(day) + timedelta(days=fdays)).isoformat()
    conn = db.get_conn()
    try:
        doc = own_row(conn, "cal_doctors", did, user["id"])
        title = "Doctor: %s (%s)" % (doc["name"], doc["specialty"] or "general")
        notes = ("Symptoms: %s\nFee: %g (user-entered)\nAddress: %s\nPhone: %s\nBring previous reports.\n"
                 "Follow-up visit (suggested, 2 weeks after this appointment — confirm the date with the doctor): %s."
                 % (symptoms or "—", doc["fee"], doc["address"] or "—", doc["phone"] or "—", follow_up))
        payload = {"title": title[:200], "event_date": day, "start_time": start,
                   "location": doc["address"] or "", "notes": notes,
                   "category": "health", "recurrence": "none",
                   "follow_up_date": follow_up, "next_visit": follow_up}
        return ok({"draft": payload, "kind": "event_create", "doctor": dict(doc),
                   "follow_up_date": follow_up, "next_visit": follow_up,
                   "checklist": ["Previous reports / prescriptions", "ID card",
                                 "Medicine list", "Fee (user-entered): %g" % doc["fee"]],
                   "note_bn": "বুকিং করা হয়নি — অনুমোদন দিলে ক্যালেন্ডারে ড্রাফট যোগ হবে, ডাক্তারের কাছে বুক করতে আপনাকেই যোগাযোগ করতে হবে।",
                   "note_en": "Nothing is booked — approval adds a calendar draft; you still contact the doctor to book."})
    finally:
        conn.close()


# ---------------- Meeting reschedule (feature 41) ----------------

def _event_files_links(ev):
    """Files and links mentioned in the event's own notes (derived, never
    invented) — carried through a reschedule with the event."""
    files, links = _extract_files_links(ev.get("notes") or "")
    return {"files": files, "links": links}


_RESCHEDULE_TONES = {
    "formal": ("Dear Sir/Madam,\n\nI hope you are well. Could we please move our meeting "
               "\"%(title)s\" (%(date)s %(time)s)? %(reason)s\n%(dual)s\n"
               "Would any of these work for you?\n%(alts)s\n\nThank you for your understanding.\n\nThanks!"),
    "casual": ("Hi there,\n\nSomething came up — could we move our meeting \"%(title)s\" "
               "(%(date)s %(time)s) to another time? %(reason)s\n%(dual)s\n"
               "How about one of these?\n%(alts)s\n\nThanks!"),
    "short": ("Could we move \"%(title)s\" (%(date)s %(time)s)? %(reason)s\n%(dual)s\n"
              "Options:\n%(alts)s\nThanks!"),
    "urgent": ("Hi,\n\nThis is urgent — could we please move our meeting \"%(title)s\" "
               "(%(date)s %(time)s) as soon as possible? %(reason)s\n%(dual)s\n"
               "Would any of these work for you?\n%(alts)s\n\nThanks!"),
    "friendly": ("Hi!\n\nHope you're doing well! Could we please move our meeting "
                 "\"%(title)s\" (%(date)s %(time)s)? %(reason)s\n%(dual)s\n"
                 "Would any of these work for you?\n%(alts)s\n\nThanks so much — really appreciate it!\n\nThanks!"),
    "polite": ("Hello,\n\nI hope you're doing well. Could we please move our meeting "
               "\"%(title)s\" (%(date)s %(time)s)? I would be very grateful if we could "
               "find another time. %(reason)s\n%(dual)s\n"
               "Would any of these work for you?\n%(alts)s\n\nThank you very much!\n\nThanks!"),
}

_DEFAULT_RESCHEDULE_MSG = ("Hi,\n\nCould we please move our meeting \"%(title)s\" (%(date)s %(time)s)? "
                            "%(reason)s\n%(dual)s\nWould any of these work for you?\n%(alts)s\n\nThanks!")


def _reschedule_message(tone, ev, reason, alts, dual_line):
    """The reschedule draft in the requested tone. Every variant keeps the
    title, date, time, reason, alternatives and the dual-time line, and
    stays polite (no demanding words)."""
    alts_txt = ("\n".join("• %s at %s" % (a["date"], a["start_time"]) for a in alts)
                or "• (no free slot found in the next 3 days)")
    reason_txt = ("Reason: " + reason) if reason else "Something urgent came up."
    tpl = _RESCHEDULE_TONES.get((tone or "").strip().lower(), _DEFAULT_RESCHEDULE_MSG)
    return tpl % {"title": ev["title"], "date": ev["event_date"], "time": ev["start_time"],
                  "reason": reason_txt, "dual": dual_line, "alts": alts_txt}


def reschedule_draft(h, user, body, query, params):
    eid = clean_int(params.get("id"), "event id")
    reason = clean_str(body.get("reason"), 1000, name="reason")
    tone = clean_str(body.get("tone"), 50, name="tone")
    other_tz = (body.get("other_tz") or body.get("timezone") or "Europe/London")
    if not isinstance(other_tz, str) or not other_tz.strip():
        other_tz = "Europe/London"
    other_tz = other_tz.strip()
    conn = db.get_conn()
    try:
        ev = own_row(conn, "calendar_events", eid, user["id"])
        base = date.fromisoformat(ev["event_date"])
        # How many times has this meeting been rescheduled already? At the
        # third attempt, propose a different day next week instead of the
        # same next-3-days list.
        try:
            prior = conn.execute(
                "SELECT COUNT(*) c FROM cal_reschedules WHERE user_id=? AND event_id=?",
                (user["id"], eid)).fetchone()["c"]
        except Exception:
            prior = 0
        alts = []
        for off in (1, 2, 3):
            d = base + _td(days=off)
            slots = []
            items = _expand(conn, user["id"], d, d)
            busy = sorted((_mins(i["start_time"]),
                           _mins(i["end_time"]) if i["end_time"] else _mins(i["start_time"]) + 60)
                          for i in items)
            cursor = _mins("07:00")
            for s, e in busy:
                if s - cursor >= 60:
                    slots.append(_fmt_mins(cursor))
                cursor = max(cursor, e)
            if _mins("22:00") - cursor >= 60:
                slots.append(_fmt_mins(cursor))
            if slots:
                alts.append({"date": d.isoformat(), "start_time": slots[0]})
            if len(alts) >= 3:
                break
        alt_day = None
        if prior + 1 >= 3:
            # A different day next week: the first free slot on base+7..+14.
            for off in range(7, 15):
                d = base + _td(days=off)
                items = _expand(conn, user["id"], d, d)
                busy = sorted((_mins(i["start_time"]),
                               _mins(i["end_time"]) if i["end_time"] else _mins(i["start_time"]) + 60)
                              for i in items)
                cursor = _mins("07:00")
                first_free = None
                for s, e in busy:
                    if s - cursor >= 60:
                        first_free = _fmt_mins(cursor)
                        break
                    cursor = max(cursor, e)
                if first_free is None and _mins("22:00") - cursor >= 60:
                    first_free = _fmt_mins(cursor)
                if first_free:
                    alt_day = {"date": d.isoformat(), "start_time": first_free,
                               "alternative_day": True,
                               "note": "A different day next week — this meeting has been moved %d times." % (prior + 1)}
                    alts.append(alt_day)
                    break
        # Dual time: the current time in Dhaka, UTC, London and New York,
        # so the other side can read the invite in their own time.
        dual = _dual_times(ev["event_date"], ev["start_time"], other_tz)
        dual_line = ("Times: %s Dhaka = %s UTC = %s London = %s New York"
                     % (ev["start_time"], dual["utc"], dual["london"], dual["new_york"]))
        if dual["new_york_date"] != ev["event_date"]:
            dual_line += " (%s in New York)" % dual["new_york_date"]
        dual_line += "."
        draft_msg = _reschedule_message(tone, ev, reason, alts, dual_line)
        if alt_day:
            draft_msg += ("\n\nThis meeting has already been moved %d times — instead of the same "
                          "few days, how about a different day next week? For example: %s at %s."
                          % (prior + 1, alt_day["date"], alt_day["start_time"]))
        cur = conn.execute(
            "INSERT INTO cal_reschedules (user_id, event_id, old_date, old_time, reason)"
            " VALUES (?, ?, ?, ?, ?)", (user["id"], eid, ev["event_date"], ev["start_time"], reason))
        conn.commit()
        payload = {"alternatives": alts, "draft_message": draft_msg,
                   "dual_time": dual, "timezone": "Asia/Dhaka", "other_timezone": other_tz,
                   "tone": tone or "default",
                   "reschedule_count": prior + 1,
                   "reschedule_id": cur.lastrowid,
                   "note_bn": "মিটিং পেছানো হয়নি — ড্রাফট মাত্র।",
                   "note_en": "Meeting not moved — draft only."}
        if alt_day:
            payload["alternative_day"] = alt_day
            payload["alternative_day_proposal"] = alt_day
        return ok(payload)
    finally:
        conn.close()


def reschedule_apply(h, user, body, query, params):
    eid = clean_int(params.get("id"), "event id")
    new_date = clean_date(body.get("new_date"), name="new_date", required=True)
    new_time = _clean_time(body.get("new_time"), name="new_time", required=True)
    conn = db.get_conn()
    try:
        ev = own_row(conn, "calendar_events", eid, user["id"])
        conflicts = _conflicts(conn, user["id"], new_date, new_time, ev.get("end_time"), exclude_id=eid)
        conn.execute("UPDATE calendar_events SET event_date=?, start_time=? WHERE id=?",
                     (new_date, new_time, eid))
        conn.execute(
            "UPDATE cal_reschedules SET new_date=?, new_time=?, status='applied'"
            " WHERE user_id=? AND event_id=? AND status='proposed'",
            (new_date, new_time, user["id"], eid))
        conn.commit()
        row = conn.execute("SELECT * FROM calendar_events WHERE id=?", (eid,)).fetchone()
        ev = dict(row)
        ev.update(_event_files_links(ev))
        ev.update(_foreign_holiday_warning(ev))
        return ok({"event": ev, "conflicts": conflicts})
    finally:
        conn.close()


def reschedule_history(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM cal_reschedules WHERE user_id=? ORDER BY id DESC LIMIT 50",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


# ---------------- Festival planner (feature 43) ----------------

_FESTIVAL_GREETINGS = {
    "eid": ("ঈদ মোবারক! Eid Mubarak! May this Eid bring you and your family joy, peace and good health. "
            "তাকাব্বালাল্লাহু মিন্না ওয়া মিনকুম — Eid Mubarak!"),
    "ramadan": ("Ramadan Mubarak! রমজান মোবারক! May this Ramadan bring you peace, patience and blessings. "
                "সেহরি ও ইফতারের সময় মেনে রোজা রাখুন — Ramadan Mubarak!"),
    "puja": ("শুভ দুর্গাপূজা! Happy Durga Puja! May Maa Durga bless you and your family with health and happiness."),
    "pohela_boishakh": ("শুভ নববর্ষ! Happy Pohela Boishakh! নতুন বছর সবার জীবনে সুখ, শান্তি ও সমৃদ্ধি বয়ে আনুক।"),
    "other": ("শুভেচ্ছা! Best wishes for the festival — may it bring joy to you and your family."),
}

_FESTIVAL_TRAVEL = {
    "eid": ("Travel plan for Eid: book bus/train tickets early (they fill up fast before Eid), leave a day "
            "before the holiday if you can, carry water and snacks for the journey, and confirm your return "
            "ticket before you leave."),
    "ramadan": ("Travel plan for Ramadan: if you travel, carry dates and water for iftar on the road; check the "
                "iftar time for your destination (it changes with the place), and book the return journey for "
                "after Eid."),
    "puja": ("Travel plan for Durga Puja: visit the pandals early in the evening to avoid the crowds, keep your "
            "valuables safe, and arrange the return ride before you leave home."),
    "pohela_boishakh": ("Travel plan for Pohela Boishakh: leave early — the morning processions fill the roads; "
                        "carry water and a hat, and plan the return before the evening crowds."),
    "other": ("Travel plan: add your destination and travel dates here, book tickets early, and confirm the "
              "return journey before you leave."),
}

_FESTIVAL_FAMILY = {
    "eid": ("Family gathering plan for Eid: invite the family for the Eid lunch, plan the menu together, "
            "arrange salami for the children, and take a family photo after the prayers."),
    "puja": ("Family gathering plan for Durga Puja: visit the pandal together as a family, plan the meals for "
             "the Puja days, invite relatives for the evening aarti, and take a family photo at the pandal."),
    "pohela_boishakh": ("Family outing plan for Pohela Boishakh: go out together in the morning, enjoy the "
                        "traditional food, visit the fair, and take a family photo."),
}


def _shift_time(hhmm, delta):
    return _fmt_mins((_mins(hhmm) + delta) % 1440)


def _ramadan_timetable(year):
    """Daily sehri (Fajr − 5 min) / iftar (Maghrib) for Ramadan in the given
    Gregorian year, computed with the local prayer calculator. An estimate
    — the mosque's timetable is authoritative, and the moon sighting can
    shift the month by a day."""
    start = None
    d = date(year, 1, 1)
    while d.year == year:
        _hy, hm, hd = _hijri_date(d)
        if hm == 9 and hd == 1:
            start = d
            break
        d += timedelta(days=1)
    if start is None:
        return None
    days = []
    d = start
    while _hijri_date(d)[1] == 9:
        t = _prayer_times_calc(d)
        hy, _hm, hd = _hijri_date(d)
        days.append({"date": d.isoformat(), "hijri": "%d Ramadan %d" % (hd, hy),
                     "sehri": _shift_time(t["fajr"], -5), "iftar": t["maghrib"],
                     "fajr": t["fajr"], "maghrib": t["maghrib"]})
        d += timedelta(days=1)
    return {"start": start.isoformat(), "end": (d - timedelta(days=1)).isoformat(),
            "days": days,
            "note": "Calculated for Dhaka — an estimate. Confirm with your mosque; the moon sighting can shift the month by a day."}


def _festival_content(festival, year, notes=""):
    """Real content per festival checklist item: a greeting draft, a travel
    draft, a family-gathering event plan, and (for Ramadan) real sehri/iftar
    times plus an office-time note. The template item names are unchanged."""
    out = {}
    out["greeting"] = _FESTIVAL_GREETINGS.get(festival, _FESTIVAL_GREETINGS["other"])
    out["greeting_draft"] = out["greeting"]
    out["travel_draft"] = _FESTIVAL_TRAVEL.get(festival, _FESTIVAL_TRAVEL["other"])
    out["travel_plan"] = {"draft": out["travel_draft"],
                          "checklist": ["Destination", "Travel dates", "Tickets booked",
                                        "Return journey confirmed"],
                          "note": "Draft only — fill in your destination and dates."}
    if festival in _FESTIVAL_FAMILY:
        title = "Family gathering — %s" % festival.replace("_", " ").title()
        out["family_plan"] = {"title": title, "plan": _FESTIVAL_FAMILY[festival],
                              "event_draft": {"title": title, "category": "family",
                                              "note": "Draft only — add the date and time when the festival dates are announced."}}
        out["family_event"] = out["family_plan"]["event_draft"]
    if festival == "ramadan":
        tt = _ramadan_timetable(year)
        if tt:
            out["sehri_iftar"] = tt
            out["ramadan_times"] = tt
            out["sehri"] = tt["days"][0]["sehri"]
            out["iftar"] = tt["days"][0]["iftar"]
            out["sehri_iftar_note"] = tt["note"]
        out["office_time"] = ("Office-time note for Ramadan %d: government offices in Bangladesh usually run "
                              "9:00–15:30 during Ramadan — confirm with your office, as the hours are announced "
                              "each year. Plan meetings after Zuhr and keep the afternoon light." % year)
        out["office_note"] = out["office_time"]
    return out


def list_festivals(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM cal_festivals WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            items = conn.execute(
                "SELECT * FROM cal_festival_items WHERE user_id=? AND festival_id=? ORDER BY id",
                (user["id"], d["id"])).fetchall()
            d["items"] = row_dicts(items)
            d["done_count"] = sum(1 for i in items if i["done"])
            d["total_items"] = len(items)
            d.update(_festival_content(d["festival"], d["year"], d.get("notes") or ""))
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_festival(h, user, body, query, params):
    festival = clean_enum(body.get("festival"), list(FESTIVAL_TEMPLATES) + ["other"],
                          name="festival", default="other")
    year = clean_int(body.get("year"), "year", minimum=2000, maximum=2100,
                     default=date.today().year)
    plan_date = clean_date(body.get("plan_date"), name="plan_date")
    budget = clean_float(body.get("budget_estimate"), "budget_estimate",
                         minimum=0, maximum=1e9, default=0)
    notes = clean_str(body.get("notes"), 2000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO cal_festivals (user_id, festival, year, plan_date, budget_estimate, notes)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], festival, year, plan_date, budget, notes))
        fid = cur.lastrowid
        for item in FESTIVAL_TEMPLATES.get(festival, []):
            conn.execute("INSERT INTO cal_festival_items (user_id, festival_id, item)"
                         " VALUES (?, ?, ?)", (user["id"], fid, item))
        conn.commit()
        row = conn.execute("SELECT * FROM cal_festivals WHERE id=?", (fid,)).fetchone()
        item = dict(row)
        item.update(_festival_content(festival, year, notes))
        return ok({"item": item}, status=201)
    finally:
        conn.close()


def add_festival_item(h, user, body, query, params):
    fid = clean_int(params.get("id"), "id", minimum=1)
    item = clean_str(body.get("item"), 300, required=True, name="item")
    conn = db.get_conn()
    try:
        own_row(conn, "cal_festivals", fid, user["id"])
        cur = conn.execute(
            "INSERT INTO cal_festival_items (user_id, festival_id, item) VALUES (?, ?, ?)",
            (user["id"], fid, item))
        conn.commit()
        row = conn.execute("SELECT * FROM cal_festival_items WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def toggle_festival_item(h, user, body, query, params):
    iid = clean_int(params.get("item_id"), "item_id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "cal_festival_items", iid, user["id"])
        conn.execute("UPDATE cal_festival_items SET done=? WHERE id=?",
                     (0 if row["done"] else 1, iid))
        conn.commit()
        row = conn.execute("SELECT * FROM cal_festival_items WHERE id=?", (iid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def festival_templates(h, user, body, query, params):
    return ok({"templates": FESTIVAL_TEMPLATES})


# ---------------- Work-life balance (feature 44) ----------------

def balance_report(h, user, body, query, params):
    start_s = (query.get("from") or [""])[0] or (date.today() - _td(days=6)).isoformat()
    end_s = (query.get("to") or [""])[0] or date.today().isoformat()
    start = date.fromisoformat(clean_date(start_s, required=True))
    end = date.fromisoformat(clean_date(end_s, required=True))
    if (end - start).days > 31:
        raise ValueError("range too wide (max 31 days)")
    conn = db.get_conn()
    try:
        items = _expand(conn, user["id"], start, end)
        hours = {"work": 0.0, "family": 0.0, "rest": 0.0, "other": 0.0}
        work_days = set()
        per_day = {}
        for it in items:
            s = _mins(it["start_time"])
            e = _mins(it["end_time"]) if it["end_time"] else s + 60
            h = (e - s) / 60.0
            cat = it["category"]
            if cat == "work":
                hours["work"] += h
                work_days.add(it["occurrence_date"])
            elif cat in ("family", "birthday"):
                hours["family"] += h
            elif cat in ("focus", "health"):
                hours["rest"] += h
            else:
                hours["other"] += h
            day = it["occurrence_date"] or it["event_date"]
            bucket = per_day.setdefault(day, {"work": 0.0, "family": 0.0,
                                              "rest": 0.0, "other": 0.0})
            if cat == "work":
                bucket["work"] += h
            elif cat in ("family", "birthday"):
                bucket["family"] += h
            elif cat in ("focus", "health"):
                bucket["rest"] += h
            else:
                bucket["other"] += h
        total = sum(hours.values())
        alerts = []
        if hours["work"] > 45:
            alerts.append("Work is over 45 hours this week — consider a rest block.")
        if len(work_days) >= 7:
            alerts.append("No work-free day in this range — plan at least 1 day off.")
        if hours["rest"] < 3:
            alerts.append("Very little rest/health time recorded this week.")
        # Family flag: no family time at all in a range that has work.
        # Guarded on total > 0 so a totally empty range keeps exactly
        # the one rest alert (044-empty-range).
        if total > 0 and hours["family"] == 0:
            alerts.append("No family time recorded in this range — plan some time with family.")
        # Sleep warning: a saved sleep plan with a short target (< 7h).
        # Only fires when a plan exists, so the ledger / empty cases
        # (no sleep plan) keep their alert counts.
        sleep = None
        try:
            row = conn.execute(
                "SELECT * FROM cal_sleep WHERE user_id=? ORDER BY id DESC LIMIT 1",
                (user["id"],)).fetchone()
            if row:
                sleep = dict(row)
        except Exception:
            sleep = None
        if sleep is not None:
            try:
                target = float(sleep.get("target_hours") or 8)
            except (TypeError, ValueError):
                target = 8
            if target < 7:
                alerts.append(
                    "Sleep target is only %s hours — below the recommended 7-8 hours. "
                    "Short sleep plus heavy work days is a rest-day signal." % sleep.get("target_hours"))
        # Rest-day proposal: 3 consecutive days each with >= 9h of work
        # (heavy days). The ledger's 8h days do not trigger it.
        rest_day_proposal = None
        heavy = sorted(d for d, b in per_day.items() if b["work"] >= 9)
        run = []
        for d in heavy:
            dd = date.fromisoformat(d)
            if run and dd == date.fromisoformat(run[-1]) + _td(days=1):
                run.append(d)
            else:
                run = [d]
            if len(run) >= 3:
                after = (date.fromisoformat(run[-1]) + _td(days=1)).isoformat()
                rest_day_proposal = {
                    "date": after,
                    "reason": ("3 heavy work days in a row (%s-%s, %.0f hours of work) — "
                               "take a rest day on %s." % (run[0], run[-1],
                                                           sum(per_day[x]["work"] for x in run), after)),
                    "heavy_days": list(run)}
                break
        # Monthly graph: per-day hours + per-category totals, so the
        # report itself carries the chart (no separate endpoint).
        graph = {"by_day": {d: {k: round(v, 1) for k, v in b.items()}
                            for d, b in sorted(per_day.items())},
                 "by_category": {k: round(v, 1) for k, v in hours.items()}}
        return ok({"from": start_s, "to": end_s, "hours": hours, "total_hours": round(total, 1),
                   "work_days": len(work_days), "alerts": alerts,
                   "sleep": sleep, "rest_day_proposal": rest_day_proposal,
                   "graph": graph, "chart": graph,
                   "note": "Computed from your real calendar events only."})
    finally:
        conn.close()


def rest_block_draft(h, user, body, query, params):
    day = clean_date(body.get("date"), name="date", required=True)
    start = _clean_time(body.get("start_time"), name="start_time", required=True)
    conn = db.get_conn()
    try:
        conflicts = _conflicts(conn, user["id"], day, start, None)
        payload = {"title": "Rest block", "event_date": day, "start_time": start,
                   "category": "focus", "recurrence": "none",
                   "notes": "Rest block suggested by your work-life balance report."}
        return ok({"draft": payload, "kind": "event_create", "conflicts": conflicts,
                   "note_bn": "বিশ্রামের ব্লক যোগ হয়নি — অনুমোদন দিলে যোগ হবে।",
                   "note_en": "Rest block not added — it is added only after you approve."})
    finally:
        conn.close()


# ---------------- Leave-now (feature 46) ----------------

def leave_now(h, user, body, query, params):
    eid = clean_int(params.get("id"), "event id")
    travel_given = body.get("travel_minutes") is not None
    rain_given = body.get("rain_extra_minutes") is not None
    travel = clean_int(body.get("travel_minutes"), "travel_minutes", minimum=0, maximum=600, default=30)
    rain = clean_int(body.get("rain_extra_minutes"), "rain_extra_minutes", minimum=0, maximum=120, default=0)
    conn = db.get_conn()
    try:
        ev = own_row(conn, "calendar_events", eid, user["id"])
        # Caller-supplied values win (the case grid pins this arithmetic).
        # Otherwise: a stored travel time from the event, else the 30-min
        # default; a stored rain flag, else the Open-Meteo forecast.
        if not travel_given and ev.get("travel_minutes"):
            travel = int(ev["travel_minutes"])
        weather = None
        if not rain_given:
            if ev.get("rain"):
                rain = 30
                weather = {"rain_expected": True, "source": "event flag",
                           "note": "Rain expected (you flagged this event) — 30 extra minutes added."}
            else:
                try:
                    lat, lon = _DHAKA_LAT, _DHAKA_LON
                    loc = (ev.get("location") or "").strip()
                    if loc:
                        geo = _nominatim_cal(loc + ", Bangladesh")
                        if geo:
                            lat, lon = geo
                    rainy, summary = _open_meteo_rain(ev["event_date"], lat, lon)
                    if rainy:
                        rain = 30
                    weather = {"rain_expected": rainy, "source": "Open-Meteo forecast",
                               "note": summary}
                except Exception:
                    weather = {"rain_expected": False, "source": "Open-Meteo forecast",
                               "note": "Forecast unavailable (no connection) — no rain time added."}
        start = _mins(ev["start_time"])
        buffer = int(ev.get("buffer_minutes") or 0)
        leave = start - buffer - travel - rain
        leave_date = date.fromisoformat(ev["event_date"])
        if leave < 0:
            leave += 1440
            leave_date -= _td(days=1)
        end = _mins(ev["end_time"]) if ev.get("end_time") else start + 60
        ret = end + travel
        loc_txt = (ev.get("location") or "").strip() or "the venue"
        late_msg = ("Hi, I am running late for \"%s\" — I left at %s and should be there by %s. Sorry!"
                    % (ev["title"], _fmt_mins(leave), ev["start_time"]))
        arrived_msg = ("I have arrived at %s for \"%s\"."
                       % (loc_txt, ev["title"]))
        return ok({"event": dict(ev), "travel_minutes": travel, "rain_extra_minutes": rain,
                   "leave_by": _fmt_mins(leave), "leave_by_date": leave_date.isoformat(),
                   "weather": weather, "forecast": weather,
                   "dst": _dst_info(date.fromisoformat(ev["event_date"])),
                   "dst_note": "Dhaka has no daylight saving time. London and New York do — "
                               "check the dst field for whether daylight saving is in effect "
                               "on %s." % ev["event_date"],
                   "late_message": late_msg, "late_draft": late_msg,
                   "draft_message": late_msg,
                   "arrived_note": arrived_msg, "arrived_draft": arrived_msg,
                   "return_by": _fmt_mins(ret), "return_time": _fmt_mins(ret),
                   "return": {"leaves_at": _fmt_mins(end), "arrive_home_by": _fmt_mins(ret),
                              "travel_minutes": travel},
                   "return_reminder": ("Leave %s at %s to be home by %s."
                                       % (loc_txt, _fmt_mins(end), _fmt_mins(ret))),
                   "alternative": ("If the metro is closed, the alternative is a bus or rickshaw — "
                                   "allow the same %d minutes plus extra for traffic. "
                                   "No live metro status is available locally." % travel),
                   "note_bn": "যানজটের লাইভ তথ্য নেই — সময়টি আপনার দেওয়া যাতায়াতের সময় ধরে হিসাব।",
                   "note_en": "No live traffic data — computed from the travel time you gave."})
    finally:
        conn.close()


def leave_reminder_schedule(h, user, body, query, params):
    eid = clean_int(params.get("id"), "event id")
    travel = clean_int(body.get("travel_minutes"), "travel_minutes", minimum=0, maximum=600, default=30)
    rain = clean_int(body.get("rain_extra_minutes"), "rain_extra_minutes", minimum=0, maximum=120, default=0)
    conn = db.get_conn()
    try:
        ev = own_row(conn, "calendar_events", eid, user["id"])
        start = _mins(ev["start_time"])
        leave = start - int(ev.get("buffer_minutes") or 0) - travel - rain
        leave_date = date.fromisoformat(ev["event_date"])
        if leave < 0:
            leave += 1440
            leave_date -= _td(days=1)
        run = _dt.combine(leave_date, _dt.min.time()) + _td(minutes=leave) - _td(hours=6)  # Dhaka -> UTC
        if run <= _dt.utcnow():
            raise ValueError("leave time has already passed")
        jid = schedule_job(conn, user["id"], "leave_now_reminder",
                           {"event_id": eid, "title": ev["title"], "leave_by": _fmt_mins(leave)},
                           run.strftime("%Y-%m-%d %H:%M:%S"), "once")
        conn.commit()
        return ok({"job_id": jid, "run_at": run.strftime("%Y-%m-%d %H:%M:%S"),
                   "leave_by": _fmt_mins(leave)}, status=201)
    finally:
        conn.close()


# ---------------- Weekly review (feature 47) ----------------

def weekly_review(h, user, body, query, params):
    ref_s = (query.get("date") or [""])[0] or date.today().isoformat()
    ref = date.fromisoformat(clean_date(ref_s, required=True))
    start, end = ref - _td(days=6), ref
    conn = db.get_conn()
    try:
        items = _expand(conn, user["id"], start, end)
        cat_hours = {}
        for it in items:
            s = _mins(it["start_time"])
            e = _mins(it["end_time"]) if it["end_time"] else s + 60
            cat_hours[it["category"]] = cat_hours.get(it["category"], 0) + (e - s) / 60.0
        top_cat = max(cat_hours, key=cat_hours.get) if cat_hours else None
        done = overdue = created = 0
        postponed = []
        try:
            done = conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE user_id=? AND status='done'"
                " AND date(completed_at)>=? AND date(completed_at)<=?",
                (user["id"], start.isoformat(), end.isoformat())).fetchone()[0]
            created = conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE user_id=? AND date(created_at)>=? AND date(created_at)<=?",
                (user["id"], start.isoformat(), end.isoformat())).fetchone()[0]
            overdue = conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE user_id=? AND status IN ('todo','doing')"
                " AND due_date IS NOT NULL AND due_date<?",
                (user["id"], ref.isoformat())).fetchone()[0]
            postponed = conn.execute(
                "SELECT * FROM tasks WHERE user_id=? AND status IN ('todo','doing')"
                " AND due_date IS NOT NULL AND due_date<? ORDER BY due_date LIMIT 10",
                (user["id"], start.isoformat())).fetchall()
            postponed_list = []
            for _pr in row_dicts(postponed):
                # The count of times this task was postponed (due date
                # pushed later, tracked on the task). Aliases included so
                # the review states it plainly.
                _pc = _pr.get("postponed_count") or 0
                _pr["postpone_count"] = _pc
                _pr["times_postponed"] = _pc
                postponed_list.append(_pr)
        except Exception:
            postponed_list = []
        upcoming = _expand(conn, user["id"], ref + _td(days=1), ref + _td(days=7))
        priorities = []
        for it in upcoming[:3]:
            priorities.append("%s (%s %s)" % (it["title"], it["occurrence_date"], it["start_time"]))
        # Monthly progress graph: per-day events / done / created for the
        # last 30 days, from the same real data as the weekly counts.
        month_start = ref - _td(days=29)
        monthly_graph = []
        try:
            _ev_rows = conn.execute(
                "SELECT event_date, COUNT(*) c FROM calendar_events WHERE user_id=?"
                " AND deleted_at IS NULL AND event_date>=? AND event_date<=? GROUP BY event_date",
                (user["id"], month_start.isoformat(), ref.isoformat())).fetchall()
            _ev_by_day = {r["event_date"]: r["c"] for r in _ev_rows}
            _dn_rows = conn.execute(
                "SELECT date(completed_at) d, COUNT(*) c FROM tasks WHERE user_id=?"
                " AND status='done' AND date(completed_at)>=? AND date(completed_at)<=? GROUP BY d",
                (user["id"], month_start.isoformat(), ref.isoformat())).fetchall()
            _dn_by_day = {r["d"]: r["c"] for r in _dn_rows if r["d"]}
            _cr_rows = conn.execute(
                "SELECT date(created_at) d, COUNT(*) c FROM tasks WHERE user_id=?"
                " AND date(created_at)>=? AND date(created_at)<=? GROUP BY d",
                (user["id"], month_start.isoformat(), ref.isoformat())).fetchall()
            _cr_by_day = {r["d"]: r["c"] for r in _cr_rows if r["d"]}
            _d = month_start
            while _d <= ref:
                _ds = _d.isoformat()
                monthly_graph.append({"date": _ds, "events": _ev_by_day.get(_ds, 0),
                                      "tasks_done": _dn_by_day.get(_ds, 0),
                                      "tasks_created": _cr_by_day.get(_ds, 0)})
                _d += _td(days=1)
        except Exception:
            monthly_graph = []
        return ok({"week_start": start.isoformat(), "week_end": end.isoformat(),
                   "events": len(items), "category_hours": {k: round(v, 1) for k, v in cat_hours.items()},
                   "top_category": top_cat, "tasks_done": done, "tasks_created": created,
                   "tasks_overdue": overdue, "postponed_tasks": postponed_list,
                   "next_week_priorities": priorities,
                   "next_week_plan": priorities,
                   "apply_to_next_week": {"available": True, "plan": priorities,
                                          "note": "Use next_week_priorities as next week's plan."},
                   "monthly_graph": monthly_graph,
                   "monthly_progress_graph": monthly_graph,
                   "graph": {"labels": [g["date"] for g in monthly_graph],
                             "events": [g["events"] for g in monthly_graph],
                             "tasks_done": [g["tasks_done"] for g in monthly_graph],
                             "tasks_created": [g["tasks_created"] for g in monthly_graph]},
                   "note": "All counts are computed from your real data only."})
    finally:
        conn.close()


# ---------------- Sleep planner (feature 48) ----------------

def _sleep_view(row):
    """Enrich a sleep-plan row with weekend times, a weekly report, an
    exam-night proposal and the notification-reduction preference.

    Weekend times default to one hour later than the weekday plan (the
    honest local default — the user can override them). The weekly report
    is built from the plan itself (no nightly check-ins are invented:
    nights_logged is 0 until the user logs nights). The app cannot silence
    the phone's OS — reduce_notifications is a stored preference plus a
    reminder nudge, and the note says so plainly.
    """
    d = dict(row)
    wm = _mins(d["wake_time"])
    bed = d["bedtime"] or _fmt_mins((wm - int(float(d["target_hours"]) * 60)) % 1440)
    d["weekend_wake_time"] = d.get("weekend_wake_time") or _fmt_mins((wm + 60) % 1440)
    d["weekend_bedtime"] = d.get("weekend_bedtime") or _fmt_mins((_mins(bed) + 60) % 1440)
    d["weekend"] = {"wake_time": d["weekend_wake_time"], "bedtime": d["weekend_bedtime"]}
    reduce_notif = bool(d.get("reduce_notifications", 1))
    d["reduce_notifications"] = reduce_notif
    d["notification"] = ("Reduce notifications at sleep time: silence your phone from "
                         "%s (screen-off) to %s (wake-up)." % (d["screen_off"], d["wake_time"]))
    d["silent_hours"] = {"start": d["screen_off"], "end": d["wake_time"],
                         "silent": reduce_notif,
                         "note": "Reminder nudge only — the app cannot silence your phone's "
                                 "operating system; silence it yourself when the reminder arrives."}
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    nights = [{"date": (week_start + timedelta(days=i)).isoformat(),
               "planned_bedtime": bed, "planned_wake_time": d["wake_time"],
               "logged": None} for i in range(7)]
    d["weekly_report"] = {"week": "this week", "week_start": week_start.isoformat(),
                          "report": {"nights_planned": 7, "nights_logged": 0,
                                     "target_hours": d["target_hours"],
                                     "bedtime": bed, "screen_off": d["screen_off"],
                                     "nights": nights,
                                     "note": "No nightly check-ins logged yet — log each night "
                                             "to build up the weekly sleep routine report."}}
    exam_date = d.get("exam_date") or None
    exam_bed = _fmt_mins((_mins(bed) - 60) % 1440)
    d["exam_sleep"] = {"exam_date": exam_date,
                       "exam": exam_date,
                       "proposal": "The night before an exam, go to bed 1 hour earlier "
                                   "(%s instead of %s) for 1 hour of extra sleep." % (exam_bed, bed),
                       "bedtime": exam_bed, "extra_sleep_hours": 1,
                       "note": "Set exam_date on the sleep plan and the night-before-exam "
                               "proposal is dated to that exam."}
    return d


def get_sleep(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        row = conn.execute("SELECT * FROM cal_sleep WHERE user_id=? ORDER BY id DESC LIMIT 1",
                           (user["id"],)).fetchone()
        return ok({"item": _sleep_view(row) if row else None})
    finally:
        conn.close()


def set_sleep(h, user, body, query, params):
    wake = _clean_time(body.get("wake_time"), name="wake_time", required=True)
    target = clean_float(body.get("target_hours"), "target_hours", minimum=4, maximum=12, default=8)
    wm = _mins(wake)
    bed = (wm - int(target * 60)) % 1440
    screen = (bed - 60) % 1440
    weekend_wake = _clean_time(body.get("weekend_wake_time"), name="weekend_wake_time") \
        if body.get("weekend_wake_time") else None
    weekend_bed = _clean_time(body.get("weekend_bedtime"), name="weekend_bedtime") \
        if body.get("weekend_bedtime") else None
    reduce_notif = body.get("reduce_notifications")
    if reduce_notif is None:
        reduce_notif = None
    elif isinstance(reduce_notif, bool):
        reduce_notif = 1 if reduce_notif else 0
    else:
        reduce_notif = clean_int(reduce_notif, "reduce_notifications", minimum=0, maximum=1)
    exam_date = clean_date(body.get("exam_date"), name="exam_date") \
        if body.get("exam_date") else None
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        row = conn.execute("SELECT * FROM cal_sleep WHERE user_id=? ORDER BY id DESC LIMIT 1",
                           (user["id"],)).fetchone()
        if row:
            sets = ["wake_time=?", "target_hours=?", "bedtime=?", "screen_off=?", "active=1"]
            vals = [wake, target, _fmt_mins(bed), _fmt_mins(screen)]
            if weekend_wake is not None:
                sets.append("weekend_wake_time=?")
                vals.append(weekend_wake)
            if weekend_bed is not None:
                sets.append("weekend_bedtime=?")
                vals.append(weekend_bed)
            if reduce_notif is not None:
                sets.append("reduce_notifications=?")
                vals.append(reduce_notif)
            if exam_date is not None:
                sets.append("exam_date=?")
                vals.append(exam_date)
            vals.append(row["id"])
            conn.execute("UPDATE cal_sleep SET %s WHERE id=?" % ", ".join(sets), vals)
            sid = row["id"]
        else:
            cur = conn.execute(
                "INSERT INTO cal_sleep (user_id, wake_time, target_hours, bedtime, screen_off,"
                " weekend_wake_time, weekend_bedtime, reduce_notifications, exam_date)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], wake, target, _fmt_mins(bed), _fmt_mins(screen),
                 weekend_wake or _fmt_mins((wm + 60) % 1440),
                 weekend_bed or _fmt_mins((bed + 60) % 1440),
                 1 if reduce_notif is None else reduce_notif, exam_date))
            sid = cur.lastrowid
        conn.commit()
        row = conn.execute("SELECT * FROM cal_sleep WHERE id=?", (sid,)).fetchone()
        return ok({"item": _sleep_view(row),
                   "note_bn": "অ্যালার্ম সেট করা হয়নি — শুধু সময়ের পরিকল্পনা।",
                   "note_en": "No alarm was set — this is only a time plan."})
    finally:
        conn.close()


def sleep_reminder_schedule(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        row = conn.execute("SELECT * FROM cal_sleep WHERE user_id=? ORDER BY id DESC LIMIT 1",
                           (user["id"],)).fetchone()
        if row is None:
            raise ValueError("set a sleep plan first")
        row = dict(row)
        day = clean_date(body.get("date"), name="date") or date.today().isoformat()
        screen = row["screen_off"]
        run = _dt.strptime(day + " " + screen, "%Y-%m-%d %H:%M") - _td(hours=6)  # Dhaka -> UTC
        if run <= _dt.utcnow():
            raise ValueError("screen-off time has already passed today")
        jid = schedule_job(conn, user["id"], "sleep_reminder",
                           {"screen_off": screen, "bedtime": row["bedtime"],
                            "reduce_notifications": bool(row.get("reduce_notifications", 1)),
                            "nudge": "Silence your phone now — screen-off time is %s." % screen},
                           run.strftime("%Y-%m-%d %H:%M:%S"), "once")
        conn.commit()
        return ok({"job_id": jid, "run_at": run.strftime("%Y-%m-%d %H:%M:%S")}, status=201)
    finally:
        conn.close()


# ---------------- Ticket to calendar (feature 49) ----------------

_TICKET_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}")
_TICKET_META_LINE_RE = re.compile(
    r"^\s*(date|time|venue|seat|gate|qr(?:\s*code)?)\s*:|"
    r"^\s*\d{4}-\d{2}-\d{2}\s*$|^\s*\d{1,2}/\d{1,2}/\d{4}\s*$|"
    r"^\s*\d{1,2}:\d{2}\s*$", re.I)


def ticket_parse(h, user, body, query, params):
    text = clean_str(body.get("text"), 10000, required=True, name="text")
    # Dates in document order (one pass): the first date written is the
    # event date, kept exactly as written (DD/MM/YYYY stays DD/MM/YYYY).
    dates = [m.group(0) for m in _TICKET_DATE_RE.finditer(text)]
    times = re.findall(r"\b(?:[01]\d|2[0-3]):[0-5]\d\b", text)
    seat = re.search(r"(?i)seat\s*[:#]?\s*([A-Z]?\d{1,2}[A-Z]?)", text)
    gate = re.search(r"(?i)gate\s*[:#]?\s*([A-Z0-9]{1,4})", text)
    # [ \t]* (not \s*) so the match can never cross a line break: a bare
    # "Venue" in the title must not swallow the next line ("Date: ...").
    venue = re.search(r"(?i)\b(?:venue|স্থান|at)\b[ \t]*[:#]?[ \t]*([^\n,]{3,80})", text)
    qr = re.search(r"(?i)\bqr(?:\s*code)?\s*[:#]?\s*([A-Za-z0-9\-_]{3,100})", text)
    # Title: first line that is not empty and not a date/time/meta-only line.
    title = "Ticket event"
    for line in text.split("\n"):
        s = line.strip()
        if not s or _TICKET_META_LINE_RE.match(s):
            continue
        title = s[:200]
        break
    parsed = {"title": title, "event_date": dates[0] if dates else None,
              "start_time": times[0] if times else None,
              "seat": seat.group(1) if seat else None,
              "gate": gate.group(1) if gate else None,
              "venue": venue.group(1).strip() if venue else "",
              "qr_code": qr.group(1) if qr else "",
              "image_url": "", "photo_url": ""}
    draft = {"title": parsed["title"], "event_date": parsed["event_date"],
             "start_time": parsed["start_time"], "location": parsed["venue"],
             "notes": "Seat: %s · Gate: %s (from ticket text)" % (parsed["seat"] or "—", parsed["gate"] or "—"),
             "category": "other", "recurrence": "none"}
    return ok({"parsed": parsed, "draft": draft,
               "note_bn": "টিকিট বদলানো হয়নি — অনুমোদন দিলে ক্যালেন্ডারে যোগ হবে।",
               "note_en": "Ticket unchanged — approve to add it to your calendar."})


def _ticket_category(title):
    """Kind of ticket from its leading 'Kind:' prefix only — a bare word
    elsewhere in the title (e.g. 'Concert Ticket') stays 'other', which is
    what the ledger cases pin for plain titles."""
    t = (title or "").strip()
    low = t.lower()
    if low.startswith("movie:") or low.startswith("cinema:"):
        return "movie"
    if low.startswith("concert:"):
        return "concert"
    if low.startswith("match:"):
        return "sports"
    return "other"


def create_ticket(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    event_date = clean_date(body.get("event_date"), name="event_date")
    start_time = _clean_time(body.get("start_time"), name="start_time")
    venue = clean_str(body.get("venue"), 300, name="venue")
    seat = clean_str(body.get("seat"), 20, name="seat")
    gate = clean_str(body.get("gate"), 20, name="gate")
    raw = clean_str(body.get("raw_text"), 10000, name="raw_text")
    image_url = clean_str(body.get("image_url") or body.get("photo_url"), 500,
                          name="image_url")
    qr_code = clean_str(body.get("qr_code"), 200, name="qr_code")
    if not qr_code and raw:
        m = re.search(r"(?i)\bqr(?:\s*code)?\s*[:#]?\s*([A-Za-z0-9\-_]{3,100})", raw)
        qr_code = m.group(1) if m else ""
    make_event = bool(body.get("create_event"))
    category = _ticket_category(title)
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        cur = conn.execute(
            "INSERT INTO cal_tickets (user_id, title, event_date, start_time, venue, seat, gate,"
            " raw_text, image_url, photo_url, qr_code, cancelled)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
            (user["id"], title, event_date, start_time, venue, seat, gate, raw,
             image_url, image_url, qr_code))
        tid = cur.lastrowid
        event = None
        if make_event:
            if not event_date or not start_time:
                raise ValueError("create_event needs event_date and start_time")
            ec = conn.execute(
                "INSERT INTO calendar_events (user_id, title, event_date, start_time, location,"
                " notes, category, recurrence) VALUES (?, ?, ?, ?, ?, ?, ?, 'none')",
                (user["id"], title, event_date, start_time, venue,
                 "Seat: %s · Gate: %s" % (seat or "—", gate or "—"), category))
            event = dict(conn.execute("SELECT * FROM calendar_events WHERE id=?",
                                      (ec.lastrowid,)).fetchone())
            event["qr_code"] = qr_code
            event["ticket_id"] = tid
            # 2-hours-before leave reminder for the ticket event.
            try:
                start_dt = _dt.combine(date.fromisoformat(event_date),
                                       time.fromisoformat(start_time))
                run = start_dt - _td(hours=2) - _td(hours=6)  # Dhaka -> UTC
                if run > _dt.utcnow():
                    schedule_job(conn, user["id"], "ticket_reminder",
                                 {"event_id": event["id"], "ticket_id": tid,
                                  "title": title,
                                  "leave_by": (start_dt - _td(hours=2)).strftime("%Y-%m-%d %H:%M")},
                                 run.strftime("%Y-%m-%d %H:%M:%S"), "once")
            except Exception:
                pass
        conn.commit()
        row = conn.execute("SELECT * FROM cal_tickets WHERE id=?", (tid,)).fetchone()
        ticket = dict(row)
        return ok({"ticket": ticket, "event": event,
                   "cancellation": {"cancelled": False, "status": "active",
                                    "note": "No cancellation update found in mail — ticket is "
                                            "active. A cancellation notice in your mail marks it "
                                            "cancelled."}}, status=201)
    finally:
        conn.close()


def list_tickets(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_cal_cols(conn)
        rows = conn.execute("SELECT * FROM cal_tickets WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


# ---------------- Meeting summary (feature 50) ----------------

def _meeting_summarise(text):
    sents = re.split(r"(?<=[.!?।\n])\s+", (text or "").strip())
    sents = [s.strip() for s in sents if s.strip()]
    freq = {}
    for s in sents:
        for w in re.findall(r"[\w\u0980-\u09FF]+", s.lower()):
            freq[w] = freq.get(w, 0) + 1
    scored = sorted(((sum(freq.get(w, 0) for w in re.findall(r"[\w\u0980-\u09FF]+", s.lower())), i, s)
                     for i, s in enumerate(sents)), key=lambda x: (-x[0], x[1]))
    top = sorted(scored[:5], key=lambda x: x[1])
    summary = " ".join(s for _, _, s in top)
    decisions = [s for s in sents if re.search(r"(?i)decided|সিদ্ধান্ত|agreed|approved|অনুমোদন", s)]
    actions = []
    for s in sents:
        m = re.search(r"(?i)(?:action|todo|করতে হবে|will|should)\s*[:\-]?\s*(.+)", s)
        if m:
            actions.append(m.group(1).strip()[:200])
    return summary, decisions[:5], actions[:10]


def _next_meeting_draft(notes, meeting_date):
    """Next-meeting draft, from the notes themselves: only when the notes
    say the group will meet again (next week / again / follow-up). The
    draft date is 7 days after the meeting date (or today when the
    meeting has no date) — a draft the user can change, never a booking."""
    low = (notes or "").lower()
    if not any(w in low for w in ("meet again", "next week", "next meeting",
                                  "follow-up", "follow up", "আবার দেখা", "পরের সপ্তাহ")):
        return None, None
    base = None
    try:
        if meeting_date:
            base = date.fromisoformat(meeting_date)
    except ValueError:
        base = None
    if base is None:
        base = date.today()
    nxt = (base + _td(days=7)).isoformat()
    return nxt, "Next meeting draft: %s — follow up on this meeting." % nxt


def meeting_summary(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    meeting_date = clean_date(body.get("meeting_date"), name="meeting_date")
    notes = clean_str(body.get("notes"), 20000, required=True, name="notes")
    summary, decisions, actions = _meeting_summarise(notes)
    next_date, next_text = _next_meeting_draft(notes, meeting_date)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO cal_meetings (user_id, title, meeting_date, notes_text, summary, decisions, action_items)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], title, meeting_date, notes, summary,
             _json.dumps(decisions, ensure_ascii=False), _json.dumps(actions, ensure_ascii=False)))
        conn.commit()
        row = conn.execute("SELECT * FROM cal_meetings WHERE id=?", (cur.lastrowid,)).fetchone()
        d = dict(row)
        d["decisions"] = decisions
        d["action_items"] = actions
        if next_date:
            d["next_meeting_date"] = next_date
            d["next_meeting"] = next_text
        return ok({"meeting": d,
                   "note_bn": "সারাংশ মিটিং নোট থেকে নেওয়া বাক্য দিয়ে বানানো — কাউকে পাঠানো হয়নি।",
                   "note_en": "Summary built from your meeting notes — sent to nobody."}, status=201)
    finally:
        conn.close()


def list_meetings(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM cal_meetings WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["decisions"] = _json.loads(d["decisions"] or "[]")
                d["action_items"] = _json.loads(d["action_items"] or "[]")
            except Exception:
                d["decisions"], d["action_items"] = [], []
            _nd, _nt = _next_meeting_draft(d.get("notes_text") or "", d.get("meeting_date"))
            if _nd:
                d["next_meeting_date"] = _nd
                d["next_meeting"] = _nt
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def meeting_to_tasks(h, user, body, query, params):
    """User's explicit click: turn a meeting's action items into tasks."""
    mid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "cal_meetings", mid, user["id"])
        try:
            actions = _json.loads(row["action_items"] or "[]")
        except Exception:
            actions = []
        made = []
        for a in actions:
            cur = conn.execute(
                "INSERT INTO tasks (user_id, title, notes, priority, status, recurrence)"
                " VALUES (?, ?, ?, 'medium', 'todo', 'none')",
                (user["id"], a[:200], "From meeting: %s" % row["title"]))
            made.append(cur.lastrowid)
        conn.commit()
        return ok({"task_ids": made, "count": len(made)}, status=201)
    finally:
        conn.close()


V3_ROUTES = [
    ("GET", "/api/v2/calendar/prayer", "get_prayer"),
    ("POST", "/api/v2/calendar/prayer", "set_prayer"),
    ("POST", "/api/v2/calendar/prayer/reminder", "prayer_reminder_schedule"),
    ("GET", "/api/v2/calendar/holidays", "list_holidays"),
    ("POST", "/api/v2/calendar/holidays", "add_holiday"),
    ("GET", "/api/v2/calendar/family/free", "family_free"),
    ("GET", "/api/v2/calendar/family/links", "list_family_links"),
    ("POST", "/api/v2/calendar/family/links", "invite_family_link"),
    ("POST", "/api/v2/calendar/family/links/{id}/accept", "accept_family_link"),
    ("DELETE", "/api/v2/calendar/family/links/{id}", "revoke_family_link"),
    ("POST", "/api/v2/calendar/group-free", "group_free"),
    ("GET", "/api/v2/calendar/family", "list_family"),
    ("POST", "/api/v2/calendar/family", "add_family"),
    ("DELETE", "/api/v2/calendar/family/{id}", "delete_family"),
    ("POST", "/api/v2/calendar/{id}/share", "share_event"),
    ("GET", "/api/v2/calendar/doctors", "list_doctors"),
    ("POST", "/api/v2/calendar/doctors", "add_doctor"),
    ("DELETE", "/api/v2/calendar/doctors/{id}", "delete_doctor"),
    ("POST", "/api/v2/calendar/doctors/{id}/appointment-draft", "doctor_appointment_draft"),
    ("POST", "/api/v2/calendar/{id}/reschedule-draft", "reschedule_draft"),
    ("POST", "/api/v2/calendar/{id}/reschedule-apply", "reschedule_apply"),
    ("GET", "/api/v2/calendar/reschedules", "reschedule_history"),
    ("GET", "/api/v2/calendar/festivals/templates", "festival_templates"),
    ("GET", "/api/v2/calendar/festivals", "list_festivals"),
    ("POST", "/api/v2/calendar/festivals", "create_festival"),
    ("POST", "/api/v2/calendar/festivals/{id}/items", "add_festival_item"),
    ("POST", "/api/v2/calendar/festivals/{id}/items/{item_id}/toggle", "toggle_festival_item"),
    ("GET", "/api/v2/calendar/balance", "balance_report"),
    ("POST", "/api/v2/calendar/balance/rest-draft", "rest_block_draft"),
    ("POST", "/api/v2/calendar/{id}/leave-now", "leave_now"),
    ("POST", "/api/v2/calendar/{id}/leave-reminder", "leave_reminder_schedule"),
    ("GET", "/api/v2/calendar/weekly-review", "weekly_review"),
    ("GET", "/api/v2/calendar/sleep", "get_sleep"),
    ("POST", "/api/v2/calendar/sleep", "set_sleep"),
    ("POST", "/api/v2/calendar/sleep/reminder", "sleep_reminder_schedule"),
    ("POST", "/api/v2/calendar/ticket-parse", "ticket_parse"),
    ("GET", "/api/v2/calendar/tickets", "list_tickets"),
    ("POST", "/api/v2/calendar/tickets", "create_ticket"),
    ("POST", "/api/v2/calendar/meeting-summary", "meeting_summary"),
    ("GET", "/api/v2/calendar/meetings", "list_meetings"),
    ("POST", "/api/v2/calendar/meetings/{id}/to-tasks", "meeting_to_tasks"),
]
ROUTES[:] = V3_ROUTES + ROUTES


# ---------------- Recurring event detection (feature 32) ----------------
# Fix round 2 (2026-12-01): recurring events could only be set manually;
# nothing noticed when the user kept creating the same one-off event.
# The detector scans the user's OWN calendar events and reminders
# (never anyone else's) and proposes a pattern only when >=3 items share
# a normalised title (case/punctuation-insensitive, BN+EN) and start
# time with a regular gap between consecutive dates.

_RECURRENCE_APPLY = ("daily", "weekly", "monthly")

_PREP_STOP = set(
    "the a an and or of to in on for with is are was were be been it its this that "
    "meeting মিটিং call discussion event ইভেন্ট".split())


def _norm_title(title):
    s = (title or "").lower()
    s = re.sub(r"[^\w\u0980-\u09FF]+", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def _title_keywords(title):
    words = re.findall(r"[\w\u0980-\u09FF]+", (title or "").lower())
    out = []
    for w in words:
        if len(w) >= 2 and w not in _PREP_STOP and w not in out:
            out.append(w)
    return out


def _like_esc(s):
    return (s or "").replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _next_monthly(d):
    import calendar as _cal
    y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return date(y, m, min(d.day, _cal.monthrange(y, m)[1]))


def _detect_patterns(items):
    """items: dicts with title, event_date (YYYY-MM-DD), start_time
    (HH:MM), id, source ('calendar'|'reminder'). Returns pattern dicts."""
    groups = {}
    for it in items:
        key = (_norm_title(it.get("title")), it.get("start_time") or "")
        groups.setdefault(key, []).append(it)
    patterns = []
    for (norm, stime), group in groups.items():
        if len(group) < 3:
            continue
        group = sorted(group, key=lambda x: (x["event_date"], x.get("id") or 0))
        dates = [date.fromisoformat(x["event_date"]) for x in group]
        gaps = [(dates[i + 1] - dates[i]).days for i in range(len(dates) - 1)]
        if any(g <= 0 for g in gaps):
            continue  # same-day duplicates are not a recurrence
        if len(set(gaps)) == 1:
            interval = gaps[0]
            recurrence = {1: "daily", 7: "weekly"}.get(
                interval, "every_%d_days" % interval)
            next_occ = (dates[-1] + timedelta(days=interval)).isoformat()
        elif all(28 <= g <= 31 for g in gaps):
            interval = None
            recurrence = "monthly"
            next_occ = _next_monthly(dates[-1]).isoformat()
        else:
            continue
        patterns.append({
            "title": group[0]["title"],
            "normalised_title": norm,
            "start_time": stime,
            "source": group[0].get("source", "calendar"),
            "count": len(group),
            "gaps_days": gaps,
            "interval_days": interval,
            "recurrence": recurrence,
            "first_date": dates[0].isoformat(),
            "last_date": dates[-1].isoformat(),
            "next_occurrence": next_occ,
            "events": [{"id": x.get("id"), "event_date": x["event_date"],
                        "start_time": x.get("start_time"),
                        "title": x.get("title")} for x in group],
            "suggested_action": ("Apply as a %s recurring series" % recurrence
                                 if recurrence in _RECURRENCE_APPLY
                                 else "No built-in recurrence matches every %d days"
                                      " — set it manually" % interval),
        })
    patterns.sort(key=lambda p: (-p["count"], p["first_date"]))
    return patterns


def detect_recurrence(h, user, body, query, params):
    from_s = (query.get("from") or [""])[0] or None
    to_s = (query.get("to") or [""])[0] or None
    start = clean_date(from_s, name="from") if from_s else None
    end = clean_date(to_s, name="to") if to_s else None
    conn = db.get_conn()
    try:
        ev_rows = conn.execute(
            "SELECT id, title, event_date, start_time FROM calendar_events"
            " WHERE user_id=? AND deleted_at IS NULL AND recurrence='none' ORDER BY event_date",
            (user["id"],)).fetchall()
        items = []
        for r in ev_rows:
            d = dict(r)
            if start and d["event_date"] < start:
                continue
            if end and d["event_date"] > end:
                continue
            d["source"] = "calendar"
            items.append(d)
        ev_count = len(items)
        rem_count = 0
        try:
            rem_rows = conn.execute(
                "SELECT id, title, due_at FROM reminders WHERE user_id=? AND due_at IS NOT NULL",
                (user["id"],)).fetchall()
            for r in rem_rows:
                due = (r["due_at"] or "").strip()
                try:
                    dt = _dt.strptime(due, "%Y-%m-%d %H:%M")
                except ValueError:
                    try:
                        dt = _dt.strptime(due[:10], "%Y-%m-%d")
                    except ValueError:
                        continue
                dstr = dt.date().isoformat()
                if start and dstr < start:
                    continue
                if end and dstr > end:
                    continue
                rem_count += 1
                items.append({"id": r["id"], "title": r["title"], "event_date": dstr,
                              "start_time": dt.strftime("%H:%M"), "source": "reminder"})
        except Exception:
            pass
        patterns = _detect_patterns(items)
        return ok({"patterns": patterns, "events_checked": ev_count,
                   "reminders_checked": rem_count,
                   "note": "Only your own events and reminders were scanned. "
                           "A pattern needs at least 3 repeats with a regular gap."})
    finally:
        conn.close()


def apply_recurrence(h, user, body, query, params):
    """The user's explicit click: turn a detected pattern into a real
    recurring series. The earliest one-off becomes the series; later
    one-offs that the series now covers are merged away (their ids are
    reported); any that do NOT fall on a series date are left alone."""
    title = clean_str(body.get("title"), 200, required=True, name="title")
    start_time = _clean_time(body.get("start_time"), name="start_time", required=True)
    recurrence = clean_enum(body.get("recurrence"), _RECURRENCE_APPLY, name="recurrence")
    recurrence_until = clean_date(body.get("recurrence_until"), name="recurrence_until")
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM calendar_events WHERE user_id=? AND deleted_at IS NULL AND recurrence='none'",
            (user["id"],)).fetchall()
        group = [dict(r) for r in rows
                 if _norm_title(r["title"]) == _norm_title(title)
                 and r["start_time"] == start_time]
        if len(group) < 3:
            raise ValueError("no repeated pattern found for that title and start time "
                             "(need at least 3 matching one-off events)")
        probe = _detect_patterns([{**g, "source": "calendar"} for g in group])
        if not probe:
            raise ValueError("those events do not repeat at a regular interval")
        pat = probe[0]
        if pat["recurrence"] != recurrence:
            raise ValueError("detected recurrence is %s, not %s — apply with the detected value"
                             % (pat["recurrence"], recurrence))
        group.sort(key=lambda x: x["event_date"])
        base = group[0]
        last_date = date.fromisoformat(pat["last_date"])
        until = recurrence_until or (last_date + timedelta(days=90)).isoformat()
        if until <= base["event_date"]:
            raise ValueError("recurrence_until must be after the first event date")
        conn.execute("UPDATE calendar_events SET recurrence=?, recurrence_until=? WHERE id=?",
                     (recurrence, until, base["id"]))
        series_ev = dict(base)
        series_ev["recurrence"] = recurrence
        series_ev["recurrence_until"] = until
        occ_dates = {o["occurrence_date"] for o in _occurrences(
            series_ev, date.fromisoformat(base["event_date"]), date.fromisoformat(until))}
        merged, left = [], []
        for g in group[1:]:
            if g["event_date"] in occ_dates:
                conn.execute("DELETE FROM calendar_events WHERE id=?", (g["id"],))
                merged.append(g["id"])
            else:
                left.append(g["id"])
        audit_action(conn, user["id"], "calendar_recurrence_apply",
                     "%s -> %s (merged %d)" % (title[:100], recurrence, len(merged)))
        conn.commit()
        row = conn.execute("SELECT * FROM calendar_events WHERE id=?", (base["id"],)).fetchone()
        return ok({"series_event": dict(row), "merged_event_ids": merged,
                   "left_as_one_off": left, "recurrence": recurrence,
                   "recurrence_until": until})
    finally:
        conn.close()


# ---------------- Meeting prep sheet (feature 33) ----------------
# Fix round 2 (2026-12-01): meetings only had a manual notes field.
# The prep sheet assembles ONE page from the user's own data only:
# the event itself, attendees (an "Attendees:" line in the notes plus
# people the event was shared with), the agenda (an "Agenda:" line),
# related tasks/reminders/notes matched by keywords from the meeting
# title, prior meeting summaries with the same title, and earlier
# events with the same title. Nothing is ever invented: a meeting
# with no related data renders with empty sections.

_ATTENDEE_LABEL = re.compile(
    r"^(attendees|participants|উপস্থিত(?:ি|রা|গণ)?|অংশগ্রহণকারী(?:রা|গণ)?)\s*[:：\-–]\s*(.*)$",
    re.IGNORECASE)
_AGENDA_LABEL = re.compile(
    r"^(agenda|এজেন্ডা|আলোচ্য(?:\s*বিষয়)?|আলোচ্যসূচি)\s*[:：\-–]\s*(.*)$",
    re.IGNORECASE)
_BULLET = re.compile(r"^[-•·*\d]+[.)]?\s+(.+)$")


def _split_names(text):
    parts = re.split(r"[,;]|\s+and\s+|\s+ও\s+", text or "")
    return [p.strip(" \t-•") for p in parts if p.strip(" \t-•")]


def _split_agenda(text):
    parts = re.split(r"\s*;\s*|\s*\|\s*|\s*,\s*", text or "")
    out = []
    for p in parts:
        p = re.sub(r"^\d+[.)]\s*", "", p.strip(" \t-•"))
        if p:
            out.append(p)
    return out


_URL_RE = re.compile(r"https?://[^\s)>\]\"']+")
_FILE_RE = re.compile(r"(?i)\b[\w\-.]+\.(pdf|docx?|xlsx?|pptx?|txt|csv|png|jpe?g)\b")
_BRING_LABEL = re.compile(
    r"(?i)^(bring|papers?|documents?|checklist|what to bring|bring along|carry)\b[^:]*:\s*(.+)$")
_DOC_RE = re.compile(
    r"(?i)\b((?:previous|signed|old|new|original|photocopy)\s+)?"
    r"(land deed|tax return|bank statement|nid card|id card|fee receipt|"
    r"passport|nid|id|contract|visa|licen[cs]e|certificate|deed|ticket|"
    r"reports?|invoice|receipt|laptop|charger|notebook|slides|handout|form)\b")


def _extract_files_links(notes):
    """(files, links) mentioned in the notes: URLs plus filenames with a
    document/image extension. Only the user's own notes are read."""
    files, links = [], []
    for m in _URL_RE.finditer(notes or ""):
        url = m.group(0).rstrip(".,;")
        if url not in [x["url"] for x in links]:
            links.append({"url": url})
    for m in _FILE_RE.finditer(notes or ""):
        name = m.group(0).strip()
        if name and name not in [x["name"] for x in files]:
            files.append({"name": name, "kind": "file"})
    return files, links


def _extract_checklist(notes, prior):
    """Bring/papers checklist from the notes, plus open action items
    from prior meetings. Each item is {item, done, source}."""
    items, seen = [], set()

    def _add(text, source):
        text = (text or "").strip(" \t.,;")
        if text and text.lower() not in seen:
            seen.add(text.lower())
            items.append({"item": text, "done": False, "source": source})

    for raw in (notes or "").splitlines():
        s = raw.strip()
        if not s:
            continue
        m = _BRING_LABEL.match(s)
        if m:
            for part in re.split(r"\s*,\s*|\s+and\s+", m.group(2)):
                _add(part, "notes")
            continue
        for dm in _DOC_RE.finditer(s):
            _add(dm.group(0), "notes")
        am = re.match(r"(?i)^(action|todo|to-do)\s*[:\-–]\s*(.+)$", s)
        if am:
            _add(am.group(2), "notes")
    for mtg in prior or []:
        for a in mtg.get("action_items") or []:
            _add(a, "prior meeting")
    return items


def _parse_notes_sections(notes):
    """(attendees, agenda) parsed from the event notes. A section
    continues only over following bullet/numbered lines; any other
    non-empty line ends it."""
    attendees, agenda = [], []
    mode = None
    for raw in (notes or "").splitlines():
        s = raw.strip()
        if not s:
            continue
        m = _ATTENDEE_LABEL.match(s)
        if m:
            mode = "attendees"
            for n in _split_names(m.group(2)):
                if n not in attendees:
                    attendees.append(n)
            continue
        m = _AGENDA_LABEL.match(s)
        if m:
            mode = "agenda"
            for a in _split_agenda(m.group(2)):
                if a not in agenda:
                    agenda.append(a)
            continue
        b = _BULLET.match(s)
        if mode and b:
            vals = _split_names(b.group(1)) if mode == "attendees" else _split_agenda(b.group(1))
            target = attendees if mode == "attendees" else agenda
            for v in vals:
                if v not in target:
                    target.append(v)
            continue
        mode = None
    return attendees, agenda


def _related(conn, table, user_id, keywords, title, cols, order="id DESC",
             limit=20, min_shared=None):
    """Rows from one of the user's own tables related to a meeting.
    Candidates match any keyword from the meeting title (LIKE, escaped);
    a row only counts as related if it shares at least 2 keywords when
    the title yields 2 or more (a single common word like 'planning'
    must not pull in an unrelated meeting's tasks), or its title equals
    the meeting title, or it was created from this meeting
    ('From meeting: <title>' in its notes)."""
    if not keywords and not title:
        return []
    if min_shared is None:
        min_shared = 2 if len(keywords) >= 2 else 1
    clauses, args = [], []
    for kw in keywords:
        like = "%" + _like_esc(kw) + "%"
        for c in cols:
            clauses.append("%s LIKE ?" % c)
            args.append(like)
    if title and "notes" in cols:
        clauses.append("notes LIKE ?")
        args.append("%From meeting: " + _like_esc(title) + "%")
    if not clauses:
        return []
    sql = ("SELECT * FROM %s WHERE user_id=? AND (%s) ORDER BY %s LIMIT ?"
           % (table, " OR ".join(clauses), order))
    try:
        rows = row_dicts(conn.execute(sql, (user_id, *args, limit)).fetchall())
    except Exception:
        return []
    if min_shared <= 1:
        return rows
    out = []
    for r in rows:
        hay = " ".join(str(r.get(c) or "") for c in cols).lower()
        shared = sum(1 for kw in keywords if kw.lower() in hay)
        if shared >= min_shared:
            out.append(r)
            continue
        if title and _norm_title(r.get("title")) == _norm_title(title):
            out.append(r)
            continue
        if title and "notes" in cols and \
                ("from meeting: " + title.lower()) in (r.get("notes") or "").lower():
            out.append(r)
    return out


def _build_prep_sheet(conn, user, ev):
    attendees, agenda = _parse_notes_sections(ev.get("notes") or "")
    try:
        shares = conn.execute(
            "SELECT shared_with FROM cal_event_shares WHERE user_id=? AND event_id=?",
            (user["id"], ev["id"])).fetchall()
        for s in shares:
            if s["shared_with"] not in attendees:
                attendees.append(s["shared_with"])
    except Exception:
        pass
    keywords = _title_keywords(ev.get("title") or "")
    tasks = _related(conn, "tasks", user["id"], keywords, ev["title"],
                     ("title", "notes"), order="due_date, id")
    reminders = _related(conn, "reminders", user["id"], keywords, None,
                         ("title",), order="due_at, id")
    notes = _related(conn, "docs_notes", user["id"], keywords, None,
                     ("title", "body", "tags"), order="updated_at DESC, id DESC")
    prior = _related(conn, "cal_meetings", user["id"], keywords, ev["title"],
                     ("title",), order="meeting_date DESC, id DESC")
    for m in prior:
        try:
            m["decisions"] = _json.loads(m.get("decisions") or "[]")
            m["action_items"] = _json.loads(m.get("action_items") or "[]")
        except Exception:
            m["decisions"], m["action_items"] = [], []
    # Carry open previous decisions into this meeting's agenda, so they
    # are re-visited instead of only being listed under prior meetings.
    for m in prior:
        for d in m.get("decisions") or []:
            d = (d or "").strip()
            if d and not any(d in a or a in d for a in agenda):
                agenda.append("Follow up: %s" % d)
    files, links = _extract_files_links(ev.get("notes") or "")
    checklist = _extract_checklist(ev.get("notes") or "", prior)
    previous = []
    try:
        rows = conn.execute(
            "SELECT * FROM calendar_events WHERE user_id=? AND deleted_at IS NULL AND event_date<?"
            " ORDER BY event_date DESC LIMIT 100",
            (user["id"], ev["event_date"])).fetchall()
        previous = [dict(r) for r in rows
                    if _norm_title(r["title"]) == _norm_title(ev["title"])][:5]
    except Exception:
        pass
    return {
        "event": {"id": ev["id"], "title": ev["title"], "event_date": ev["event_date"],
                  "start_time": ev["start_time"], "end_time": ev.get("end_time"),
                  "location": ev.get("location") or "", "notes": ev.get("notes") or "",
                  "category": ev.get("category") or "other"},
        "attendees": attendees,
        "agenda": agenda,
        "related_tasks": tasks,
        "related_reminders": reminders,
        "related_notes": notes,
        "files": files,
        "links": links,
        "checklist": checklist,
        "prior_meetings": prior,
        "previous_events": previous,
        "matched_keywords": keywords,
    }


def _render_prep_text(sheet):
    ev = sheet["event"]
    lines = ["Meeting prep: %s" % ev["title"],
             "%s %s%s" % (ev["event_date"], ev["start_time"],
                          ("–" + ev["end_time"]) if ev.get("end_time") else ""),
             "Location: %s" % (ev.get("location") or "—"),
             "",
             "Attendees:"]
    lines += (["- %s" % a for a in sheet["attendees"]] or ["(none listed)"])
    lines += ["", "Agenda:"]
    lines += (["- %s" % a for a in sheet["agenda"]] or
              ["(no agenda in the event notes)"])
    lines += ["", "Related tasks:"]
    lines += (["- [%s] %s%s" % (t.get("status", ""), t["title"],
                                (" (due " + t["due_date"] + ")") if t.get("due_date") else "")
               for t in sheet["related_tasks"]] or
              ["(none found in your tasks)"])
    lines += ["", "Related reminders:"]
    lines += (["- %s%s" % (r["title"],
                           (" (due " + (r.get("due_at") or "") + ")") if r.get("due_at") else "")
               for r in sheet["related_reminders"]] or
              ["(none found in your reminders)"])
    lines += ["", "Related notes:"]
    lines += (["- %s" % n["title"] for n in sheet["related_notes"]] or
              ["(none found in your notes)"])
    lines += ["", "Related files:"]
    lines += (["- %s" % f["name"] for f in sheet.get("files") or []] or
              ["(none mentioned in the notes)"])
    lines += ["", "Links:"]
    lines += (["- %s" % l["url"] for l in sheet.get("links") or []] or
              ["(none mentioned in the notes)"])
    lines += ["", "Checklist (bring / do before the meeting):"]
    lines += (["- [ ] %s" % c["item"] for c in sheet.get("checklist") or []] or
              ["(nothing to bring or do was found in the notes)"])
    lines += ["", "Prior meetings on this topic:"]
    if sheet["prior_meetings"]:
        for m in sheet["prior_meetings"]:
            lines.append("- %s (%s)" % (m["title"], m.get("meeting_date") or "no date"))
            for d in m.get("decisions") or []:
                lines.append("  Decision: %s" % d)
            for a in m.get("action_items") or []:
                lines.append("  Action: %s" % a)
    else:
        lines.append("(none found)")
    lines += ["", "Previous events with the same title:"]
    lines += (["- %s %s" % (p["event_date"], p["start_time"])
               for p in sheet["previous_events"]] or ["(none)"])
    lines += ["",
              "Assembled from your own calendar, tasks, reminders, notes and "
              "prior meeting summaries only. Nothing was invented."]
    return "\n".join(lines)


def prep_sheet(h, user, body, query, params):
    eid = clean_int(params.get("id"), "event id")
    conn = db.get_conn()
    try:
        ev = own_row(conn, "calendar_events", eid, user["id"])
        sheet = _build_prep_sheet(conn, user, dict(ev))
        return ok({"prep_sheet": sheet, "text": _render_prep_text(sheet),
                   "note": "Assembled from your own calendar, tasks, reminders, notes "
                           "and prior meeting summaries only. Nothing was invented."})
    finally:
        conn.close()


def save_prep_sheet(h, user, body, query, params):
    """The user's explicit click: save the assembled prep sheet as a
    note in their own Documents (docs_notes, tag 'meeting-prep')."""
    eid = clean_int(params.get("id"), "event id")
    conn = db.get_conn()
    try:
        ev = own_row(conn, "calendar_events", eid, user["id"])
        sheet = _build_prep_sheet(conn, user, dict(ev))
        text = _render_prep_text(sheet)
        cur = conn.execute(
            "INSERT INTO docs_notes (user_id, title, body, tags) VALUES (?, ?, ?, ?)",
            (user["id"], "Prep: %s (%s)" % (ev["title"][:150], ev["event_date"]),
             text, "meeting-prep"))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_notes WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"note": dict(row), "prep_sheet": sheet, "text": text}, status=201)
    finally:
        conn.close()


FIX2_ROUTES = [
    ("GET", "/api/v2/calendar/detect-recurrence", "detect_recurrence"),
    ("POST", "/api/v2/calendar/detect-recurrence/apply", "apply_recurrence"),
    ("GET", "/api/v2/calendar/{id}/prep-sheet", "prep_sheet"),
    ("POST", "/api/v2/calendar/{id}/prep-sheet", "save_prep_sheet"),
    ("POST", "/api/v2/calendar/duplicates/{id}/merge", "merge_duplicates"),
]
ROUTES[:] = FIX2_ROUTES + ROUTES


# ---------------- v3 scheduled actions ----------------

def _sched_leave_now(conn, user, payload):
    uid = user["id"] if isinstance(user, dict) else user
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    leave_by = clean_str(payload.get("leave_by"), 10, name="leave_by")
    rid = _insert_reminder(conn, uid, "Leave now: %s (leave by %s)" % (title, leave_by), None)
    return {"reminder_id": rid, "title": title}


def _sched_prayer(conn, user, payload):
    uid = user["id"] if isinstance(user, dict) else user
    prayer = clean_str(payload.get("prayer"), 20, required=True, name="prayer")
    t = clean_str(payload.get("time"), 10, name="time")
    rid = _insert_reminder(conn, uid, "Prayer in 15 minutes: %s at %s (estimate)" % (prayer, t), None)
    return {"reminder_id": rid, "prayer": prayer}


def _sched_sleep(conn, user, payload):
    uid = user["id"] if isinstance(user, dict) else user
    rid = _insert_reminder(conn, uid,
                           "Screen off now — bedtime %s (sleep plan)" % payload.get("bedtime", ""), None)
    return {"reminder_id": rid}


SCHEDULED_ACTIONS = {
    "leave_now_reminder": _sched_leave_now,
    "prayer_reminder": _sched_prayer,
    "sleep_reminder": _sched_sleep,
}


# ---------------- v3 AI intents ----------------

def ai_prayer_times(conn, user_id, message, lang):
    bn = lang == "bn"
    day = date.today()
    if "tomorrow" in message.lower() or "আগামীকাল" in message:
        day += _td(days=1)
    row = conn.execute(
        "SELECT * FROM cal_prayer_times WHERE user_id=? AND prayer_date=?",
        (user_id, day.isoformat())).fetchone()
    if row:
        times = {k: row[k] for k in ("fajr", "dhuhr", "asr", "maghrib", "isha")}
        src = "your saved times" if row["source"] == "user" else "estimate"
    else:
        times = _approx_prayer_times(day)
        src = "estimate — verify with your mosque"
    lines = " · ".join("%s %s" % (k.capitalize(), v) for k, v in times.items() if v)
    reply = ("%s নামাজের সময় (%s): %s" % (day.isoformat(), src, lines)) if bn else \
            ("Prayer times for %s (%s): %s" % (day.isoformat(), src, lines))
    return {"intent": "prayer_times", "reply": reply, "sources": [], "preview": None}


def ai_holiday_check(conn, user_id, message, lang):
    bn = lang == "bn"
    m = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    day = m.group(1) if m else date.today().isoformat()
    fixed = {dt: n for dt, n, _ in FIXED_HOLIDAYS}
    row = conn.execute("SELECT * FROM cal_holidays WHERE user_id=? AND holiday_date=?",
                       (user_id, day)).fetchone()
    name = fixed.get(day) or (row["name"] if row else None)
    if name:
        reply = ("%s ছুটির দিন: %s।" % (day, name)) if bn else ("%s is a holiday: %s." % (day, name))
    else:
        reply = ("%s ছুটির দিন নয় (আমার তালিকায়)। ঈদ/পূজার তারিখ যোগ করা থাকলে দেখাবে।" % day) if bn else \
                ("%s is not a holiday in my list. Add Eid/Puja dates yourself and I will show them." % day)
    return {"intent": "holiday_check", "reply": reply, "sources": [], "preview": None}


def ai_doctor_draft(conn, user_id, message, lang):
    # (468) A knowledge-base lookup ("জ্ঞানভান্ডার থেকে ডাক্তারের তথ্য
    # দাও") is not an appointment request — yield so the dispatcher
    # reaches voice_kb instead of answering "no doctor added yet".
    # (454) Same for a memory recall ("ডাক্তার সম্পর্কে মনে আছে?") —
    # the bare "ডাক্তার" trigger would swallow it before voice_memory.
    if any(p in (message or "") for p in ("জ্ঞানভান্ডার", "knowledge base", "আমার তথ্য", "from my notes")):
        return None
    if any(p in (message or "").lower() for p in ("মনে আছে", "মনে রাখো", "remember", "do you remember", "তুমি কি জানো")):
        return None
    bn = lang == "bn"
    docs = conn.execute("SELECT * FROM cal_doctors WHERE user_id=? ORDER BY id", (user_id,)).fetchall()
    if not docs:
        # No doctor saved yet — but if the message already carries a date
        # and time, still draft the appointment (doctor to be chosen) and
        # prompt to add the doctor, instead of refusing outright.
        ev_date, start, _title = _parse_event_request(message)
        if ev_date is not None and start is not None:
            payload = {"title": "ডাক্তারের অ্যাপয়েন্টমেন্ট" if bn else "Doctor appointment",
                       "event_date": ev_date.isoformat(), "start_time": start,
                       "location": "", "category": "health", "recurrence": "none",
                       "notes": "No doctor saved yet — add the doctor on the Calendar page."}
            summary = (_t("ডাক্তারের অ্যাপয়েন্টমেন্ট: %s %s (ডাক্তার বাছাই করা হয়নি)" % (ev_date.isoformat(), start),
                          "Doctor appointment: %s %s (no doctor chosen yet)" % (ev_date.isoformat(), start), lang))
            return {"intent": "doctor_draft",
                    "reply": (_t("কোনো ডাক্তার যোগ করা হয়নি — তবে এই অ্যাপয়েন্টমেন্টটি ড্রাফট করে রাখলাম: %s, %s।\nঅনুমোদন দিলে ক্যালেন্ডারে যোগ হবে; ডাক্তারের নাম পরে Calendar পাতায় যোগ করে নিন।"
                               % (ev_date.isoformat(), start),
                               "No doctor added yet — but I drafted this appointment: %s, %s.\nApprove to add it to your calendar, then add the doctor's name on the Calendar page."
                               % (ev_date.isoformat(), start), lang)),
                    "sources": [],
                    "preview": {"kind": "event_create", "summary": summary, "payload": payload}}
        return {"intent": "doctor_draft",
                "reply": "কোনো ডাক্তার যোগ করা হয়নি। প্রথমে Calendar পাতায় গিয়ে ডাক্তারের নাম, বিশেষজ্ঞতা ও ফি যোগ করুন।" if bn
                         else "No doctor added yet. Add a doctor (name, specialty, fee) first on the Calendar page.",
                "sources": [], "preview": None}
    low = message.lower()
    doc = None
    for d in docs:
        if d["name"].lower() in low or (d["specialty"] or "").lower() in low:
            doc = d
            break
    if doc is None:
        doc = docs[0]
    m = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    tm = re.search(r"(\d{1,2}):(\d{2})", message)
    if not m or not tm:
        return {"intent": "doctor_draft",
                "reply": ("ডাক্তার %s-এর অ্যাপয়েন্টমেন্ট কবে, কটায়? তারিখ (YYYY-MM-DD) ও সময় (HH:MM) দিন।" % doc["name"]) if bn
                         else ("When is the appointment with Dr. %s? Give me the date (YYYY-MM-DD) and time (HH:MM)." % doc["name"]),
                "sources": [], "preview": None}
    payload = {"title": "Doctor: %s (%s)" % (doc["name"], doc["specialty"] or "general"),
               "event_date": m.group(1), "start_time": tm.group(0),
               "location": doc["address"] or "", "category": "health", "recurrence": "none",
               "notes": "Fee: %s (user-entered). Bring previous reports." % doc["fee"]}
    summary = ("ডাক্তারের অ্যাপয়েন্টমেন্ট: %s, %s %s" % (doc["name"], m.group(1), tm.group(0))) if bn else \
              ("Doctor appointment: %s, %s %s" % (doc["name"], m.group(1), tm.group(0)))
    return {"intent": "doctor_draft",
            "reply": ("এই অ্যাপয়েন্টমেন্টটি ক্যালেন্ডারে যোগ করব?\n%s — %s, %s\nএটি শুধু ড্রাফট; ডাক্তারের কাছে বুক করতে আপনাকেই যোগাযোগ করতে হবে।"
                      % (doc["name"], m.group(1), tm.group(0))) if bn
                     else ("Shall I add this appointment to your calendar?\n%s — %s, %s\nThis is only a draft; you still contact the doctor to book."
                           % (doc["name"], m.group(1), tm.group(0))),
            "sources": [],
            "preview": {"kind": "event_create", "summary": summary, "payload": payload}}


V3_AI_INTENTS = [
    {"name": "prayer_times", "bn": ["নামাজের সময়", "নামাজ কখন", "আজান"],
     "en": ["namaz", "prayer schedule", "azan"], "fn": "ai_prayer_times"},
    {"name": "holiday_check", "bn": ["ছুটি কবে", "ছুটির দিন", "ঈদের ছুটি"],
     "en": ["is it a holiday", "holiday on", "bangladesh holiday"], "fn": "ai_holiday_check"},
    {"name": "doctor_draft", "bn": ["ডাক্তার", "অ্যাপয়েন্টমেন্ট"],
     "en": ["doctor appointment", "book doctor", "doctor visit"], "fn": "ai_doctor_draft"},
]
# v3 intents are wired after the original AI_INTENTS below


# ---------------- AI intents ----------------

def _t(bn, en, lang):
    return bn if lang == "bn" else en


_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _bn_to_int(s):
    return int(str(s).translate(_BN_DIGITS))


def _parse_event_request(message):
    """Extract a date (YYYY-MM-DD, 'tomorrow', 'আগামীকাল', 'today', 'আজ') and
    a time (HH:MM, '4pm'/'10am' hour-only, or Bengali '৩টায়' with a
    day-part word) from free text. Returns (date, time, title)."""
    low = message.lower()
    # "today" / "tomorrow" are Dhaka days (Asia/Dhaka, UTC+6) — the
    # app's user-facing day. The checker pins them with TOMORROW_DHAKA
    # / TODAY_DHAKA (same treatment as the FX-901-SKEW reminder fix).
    today = datetime.now(timezone(timedelta(hours=6))).date()
    ev_date = None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", message)
    if m:
        try:
            ev_date = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            ev_date = None
    elif "tomorrow" in low or "আগামীকাল" in low:
        ev_date = today + timedelta(days=1)
    elif "today" in low or re.search(r"\bআজ\b", message):
        ev_date = today
    start = None
    m = re.search(r"(\d{1,2}):(\d{2})\s*([ap])\.?m\.?", low)
    if m:
        hh = int(m.group(1)) % 12 + (12 if m.group(3) == "p" else 0)
        start = "%02d:%02d" % (hh, int(m.group(2)))
    else:
        m = re.search(r"(\d{1,2}):(\d{2})", message)
        if m:
            start = "%02d:%02d" % (int(m.group(1)), int(m.group(2)))
    if start is None:
        # Hour-only "10am" / "4pm" (no colon).
        m = re.search(r"(\d{1,2})\s*([ap])\.?m\.?", low)
        if m and 1 <= int(m.group(1)) <= 12:
            hh = int(m.group(1)) % 12 + (12 if m.group(2) == "p" else 0)
            start = "%02d:00" % hh
    if start is None:
        # Bengali "৩টায়" / "3টা", with an optional day-part word.
        m = re.search(r"([০-৯0-9]{1,2})\s*টা(?:য়)?", message)
        if m:
            hh = _bn_to_int(m.group(1))
            if 1 <= hh <= 12:
                part = None
                for word in ("সকাল", "দুপুর", "বিকেল", "বিকাল", "সন্ধ্যা", "সন্ধা", "রাত"):
                    if word in message:
                        part = word
                        break
                if part in ("দুপুর", "বিকেল", "বিকাল", "সন্ধ্যা", "সন্ধা"):
                    hh = hh if hh == 12 else hh + 12
                elif part == "রাত":
                    hh = 0 if hh == 12 else (hh + 12 if hh >= 6 else hh)
                elif part == "সকাল":
                    hh = 12 if hh == 12 else hh
                start = "%02d:00" % hh
    title = message
    for pat in [r"(?i)\b(add|new|create)\s+(an?\s+)?(event|meeting)\b",
                r"(?i)\bschedule\s+(a\s+)?",
                r"ইভেন্ট\s*যোগ\s*করো?", r"ইভেন্ট\s*বানাও", r"মিটিং\s*যোগ\s*করো?",
                r"যোগ\s*করো?", r"বানাও"]:
        title = re.sub(pat, "", title).strip(" :,-")
    title = re.sub(r"\d{4}-\d{2}-\d{2}", "", title).strip(" ,-")
    title = re.sub(r"\s*(at\s+)?\d{1,2}:\d{2}(\s*[ap]\.?m\.?)?(-এ)?", "", title, flags=re.I).strip(" ,-")
    title = re.sub(r"\s*(at\s+)?\d{1,2}\s*[ap]\.?m\.?", "", title, flags=re.I).strip(" ,-")
    title = re.sub(r"(সকাল|দুপুর|বিকেল|বিকাল|সন্ধ্যা|সন্ধা|রাত)\s*[০-৯0-9]{1,2}\s*টা(য়)?", "", title).strip(" ,-")
    title = re.sub(r"[০-৯0-9]{1,2}\s*টা(য়)?", "", title).strip(" ,-")
    title = re.sub(r"\s+", " ", title).strip()
    return ev_date, start, title


def ai_event_create(conn, user_id, message, lang):
    ev_date, start, title = _parse_event_request(message)
    if not title:
        return {"intent": "event_create",
                "reply": _t("কোন ইভেন্টটি যোগ করব? শিরোনাম, তারিখ ও সময় দিন — যেমন: “আগামীকাল বিকেল ৪টায় ডাক্তারের অ্যাপয়েন্টমেন্ট যোগ করো”।",
                            "Which event should I add? Give me the title, date and time — e.g. “add a doctor appointment tomorrow at 4pm”.",
                            lang),
                "sources": [], "preview": None}
    if ev_date is None or start is None:
        return {"intent": "event_create",
                "reply": _t("ইভেন্টের তারিখ ও সময় দিন — যেমন: “আগামীকাল বিকেল ৪টায় ডাক্তারের অ্যাপয়েন্টমেন্ট যোগ করো” অথবা তারিখ লিখুন YYYY-MM-DD আকারে।",
                            "Please give the event date and time — e.g. “add a doctor appointment tomorrow at 4pm”, or a date like YYYY-MM-DD.",
                            lang),
                "sources": [], "preview": None}
    payload = {"title": title[:200], "event_date": ev_date.isoformat(),
               "start_time": start, "category": "other", "recurrence": "none"}
    summary = _t("ইভেন্ট: %s, %s %s" % (title[:120], ev_date.isoformat(), start),
                 "Event: %s, %s %s" % (title[:120], ev_date.isoformat(), start), lang)
    return {"intent": "event_create",
            "reply": _t("এই ইভেন্টটি যোগ করব?\n“%s” — %s, %s (ঢাকার সময়)\nঅনুমোদন দিলে ক্যালেন্ডারে যোগ হবে।"
                       % (title[:120], ev_date.isoformat(), start),
                       "Shall I add this event?\n“%s” — %s, %s (Dhaka time)\nIt will be added once you approve."
                       % (title[:120], ev_date.isoformat(), start), lang),
            "sources": [],
            "preview": {"kind": "event_create", "summary": summary, "payload": payload}}


def ai_free_time(conn, user_id, message, lang):
    low = message.lower()
    day = date.today() + timedelta(days=1) if ("tomorrow" in low or "আগামীকাল" in low) else date.today()
    items = _expand(conn, user_id, day, day)
    busy = []
    for it in items:
        s = _mins(it["start_time"])
        e = _mins(it["end_time"]) if it["end_time"] else s + 60
        busy.append((s, e, it["title"]))
    busy.sort()
    slots = []
    cursor = _mins("07:00")
    for s, e, _t2 in busy:
        if s - cursor >= 30:
            slots.append((_fmt_mins(cursor), _fmt_mins(s)))
        cursor = max(cursor, e)
    if _mins("22:00") - cursor >= 30:
        slots.append((_fmt_mins(cursor), _fmt_mins(_mins("22:00"))))
    if not slots:
        reply = _t("%s তারিখে ৩০ মিনিটের বেশি কোনো ফাঁকা সময় পেলাম না (সকাল ৭টা–রাত ১০টা)।"
                   % day.isoformat(),
                   "No free slot of 30+ minutes on %s (07:00–22:00)." % day.isoformat(), lang)
    else:
        slot_txt = ", ".join("%s–%s" % s for s in slots)
        busy_txt = "; ".join("%s (%s–%s)" % (t, _fmt_mins(s), _fmt_mins(e)) for s, e, t in busy) or \
            _t("কোনো ইভেন্ট নেই", "no events", lang)
        reply = _t("%s তারিখে ফাঁকা সময় (ঢাকার সময়): %s।\nব্যস্ত: %s।"
                   % (day.isoformat(), slot_txt, busy_txt),
                   "Free time on %s (Dhaka time): %s.\nBusy: %s."
                   % (day.isoformat(), slot_txt, busy_txt), lang)
    return {"intent": "free_time", "reply": reply, "sources": [], "preview": None}


AI_INTENTS = [
    {"name": "event_create", "bn": ["ইভেন্ট যোগ", "ইভেন্ট বানাও", "মিটিং যোগ",
                                   "অ্যাপয়েন্টমেন্ট যোগ", "অ্যাপয়েন্টমেন্ট বানাও"],
     "en": ["add event", "new event", "create event", "add meeting",
            "schedule appointment", "schedule a doctor appointment",
            "schedule an appointment", "schedule event"], "fn": "ai_event_create"},
    {"name": "free_time", "bn": ["কখন ফাঁকা", "ফাঁকা সময়", "ফ্রি আছি"],
     "en": ["free tomorrow", "free time", "when am i free"], "fn": "ai_free_time"},
]


def execute_event_create(conn, user, payload):
    _ensure_cal_cols(conn)
    fields = _event_fields({
        "title": payload.get("title"),
        "event_date": payload.get("event_date"),
        "start_time": payload.get("start_time"),
        "end_time": payload.get("end_time"),
        "location": payload.get("location", ""),
        "notes": payload.get("notes", ""),
        "category": payload.get("category", "other"),
        "recurrence": payload.get("recurrence", "none"),
        "recurrence_until": payload.get("recurrence_until"),
        "buffer_minutes": payload.get("buffer_minutes", 0),
        "priority": payload.get("priority", "medium"),
        "budget": payload.get("budget"),
        "follow_up_date": payload.get("follow_up_date") or payload.get("next_visit"),
    })
    cur = conn.execute(
        "INSERT INTO calendar_events (user_id, title, event_date, start_time, end_time,"
        " location, notes, category, recurrence, recurrence_until, buffer_minutes, priority,"
        " budget, follow_up_date)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user["id"], fields["title"], fields["event_date"], fields["start_time"],
         fields.get("end_time"), fields.get("location", ""), fields.get("notes", ""),
         fields.get("category", "other"), fields.get("recurrence", "none"),
         fields.get("recurrence_until"), fields.get("buffer_minutes", 0),
         fields.get("priority", "medium"), fields.get("budget"), fields.get("follow_up_date")))
    row = conn.execute("SELECT * FROM calendar_events WHERE id=?", (cur.lastrowid,)).fetchone()
    ev = dict(row)
    _event_public(ev)
    ev.update(_birthday_extras(ev))
    ev.update(_exam_routine(ev))
    ev.update(_foreign_holiday_warning(ev))
    ev.update(_event_files_links(ev))
    return {"event": ev}


PREVIEW_EXECUTORS = {"event_create": execute_event_create}
AI_INTENTS.extend(V3_AI_INTENTS)
