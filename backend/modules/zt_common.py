"""Shared helpers for the zero-touch auto features (features 1-9).

NOT a v2 module (no mod_ prefix on purpose, so the module loader does
not try to register it): plain helpers imported by mod_zerotouch_mail
and mod_zerotouch_daily.

Rules: stdlib only, zero cost, never invent data. Every fetch helper
returns None / [] on failure instead of raising, so a dead network
never takes a scheduled run down. Notifications are deduplicated:
the same kind + ref for the same user is written once while unread.
"""
import json
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

DHAKA_TZ = timezone(timedelta(hours=6))
UA = {"User-Agent": "PersonalLifeAIAgent/1.0 (local app; zero-touch auto features)"}

# WMO weather codes that mean rain (drizzle / rain / thunder).
RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def dhaka_now(dt=None):
    """Current time in Asia/Dhaka (aware)."""
    base = dt or datetime.now(timezone.utc)
    if base.tzinfo is None:
        base = base.replace(tzinfo=timezone.utc)
    return base.astimezone(DHAKA_TZ)


def dhaka_today_str(dt=None):
    return dhaka_now(dt).strftime("%Y-%m-%d")


def bn_to_latin(text):
    """Convert Bengali digits to Latin digits; leaves the rest alone."""
    if not isinstance(text, str):
        return text
    return text.translate(_BN_DIGITS)


def notify_user(conn, user_id, kind, title, body, link,
                ref_token=None, ref_message_id=None):
    """Insert one notification row. Deduplicates: if an UNREAD row with
    the same kind + ref_token (or same kind + title, when no ref) already
    exists for this user, returns its id without inserting. Returns the
    row id, or None if the insert failed (caller must not crash on it).
    Mirrors the INSERT shape in modules/mod_teacher_assignment.py.
    """
    try:
        if ref_token:
            row = conn.execute(
                "SELECT id FROM notifications WHERE user_id=? AND kind=? "
                "AND ref_token=? AND is_read=0",
                (user_id, kind, ref_token)).fetchone()
        else:
            row = conn.execute(
                "SELECT id FROM notifications WHERE user_id=? AND kind=? "
                "AND title=? AND is_read=0",
                (user_id, kind, title)).fetchone()
        if row:
            return row["id"] if isinstance(row, dict) else row[0]
        cur = conn.execute(
            "INSERT INTO notifications (user_id, kind, title, body, link, "
            "ref_token, ref_message_id, is_read) VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
            (user_id, kind, title, body, link, ref_token, ref_message_id))
        conn.commit()
        return cur.lastrowid
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        return None


def fetch_json(url, timeout=8):
    """GET JSON over plain HTTPS. Returns the parsed object, or None on
    any failure (network, non-200, bad JSON). Never raises."""
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            return json.loads(resp.read().decode("utf-8", "replace"))
    except Exception:
        return None


def fetch_rss_items(url, timeout=10, limit=10):
    """Fetch an RSS/Atom feed. Returns a list of {title, link,
    published} (newest first as the feed orders them). Returns [] on
    any failure. Never raises, never invents items."""
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return []
            raw = resp.read()
        root = ET.fromstring(raw)
    except Exception:
        return []
    items = []
    for el in root.iter("item"):
        title = (el.findtext("title") or "").strip()
        link = (el.findtext("link") or "").strip()
        pub = (el.findtext("pubDate") or "").strip()
        if title:
            items.append({"title": title, "link": link, "published": pub})
        if len(items) >= limit:
            break
    if not items:
        for el in root.iter("{http://www.w3.org/2005/Atom}entry"):
            title = (el.findtext("{http://www.w3.org/2005/Atom}title") or "").strip()
            link_el = el.find("{http://www.w3.org/2005/Atom}link")
            link = (link_el.get("href") if link_el is not None else "") or ""
            pub = (el.findtext("{http://www.w3.org/2005/Atom}updated") or "").strip()
            if title:
                items.append({"title": title, "link": link, "published": pub})
            if len(items) >= limit:
                break
    return items


def fetch_openmeteo_daily(lat, lon, days=3, timeout=8):
    """Open-Meteo daily forecast (no key). Returns the 'daily' dict
    (time[], weathercode[], precipitation_probability_max[],
    precipitation_sum[], temperature_2m_max[], temperature_2m_min[])
    or None on any failure. Never raises. precipitation_sum is
    included for Feature 8 (weather alerts): the rain rule needs
    both the probability and the expected millimetres."""
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&daily=weathercode,precipitation_probability_max,precipitation_sum,"
           "temperature_2m_max,temperature_2m_min&timezone=Asia%%2FDhaka&forecast_days=%d"
           % (lat, lon, days))
    data = fetch_json(url, timeout=timeout)
    if not isinstance(data, dict):
        return None
    daily = data.get("daily")
    return daily if isinstance(daily, dict) else None


_AMOUNT_RE = re.compile(
    r"(?:tk\.?|bdt|taka|টাকা|৳)?\s*([০-৯0-9][০-৯0-9,]*\.?[০-৯0-9]*)\s*(?:tk\.?|bdt|taka|টাকা|৳)?",
    re.IGNORECASE)


def parse_amount_bdt(text):
    """Extract a BDT amount from free text (Latin or Bengali digits,
    commas, optional Tk/BDT/টাকা marker). Returns a float, or None when
    no plausible amount is present. Ignores years (1900-2100 alone are
    not amounts) and phone-like long digit runs."""
    if not isinstance(text, str) or not text.strip():
        return None
    norm = bn_to_latin(text)
    best = None
    for m in _AMOUNT_RE.finditer(norm):
        raw = m.group(1).replace(",", "")
        try:
            val = float(raw)
        except ValueError:
            continue
        if val <= 0 or val > 10000000:
            continue
        if 1900 <= val <= 2100 and not re.search(
                r"(tk|bdt|taka|টাকা|৳|amount|total|bill|due|pay)",
                norm, re.IGNORECASE):
            continue
        if best is None or val > best:
            best = val
    return best
