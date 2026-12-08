"""Flood / cyclone disaster help. Category 22, feature 630.

Preparedness checklist (user progress saved), emergency numbers read
ONLY from app/data/numbers.json (verified national short codes 999,
333, 16263, 109, 1098 — nothing invented), user-entered shelter notes
(shelter locations are never invented), the user's own emergency
contacts, and a disaster diary. All core data lives in the local DB,
so the page works offline.
"""
import json
import os
import time
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timedelta, timezone

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_date, clean_enum,
    page_params, own_row, audit_action, row_dicts,
)

META = {
    "slug": "disaster",
    "title_bn": "দুর্যোগ সহায়তা",
    "title_en": "Disaster Help",
    "group_bn": "সকল শ্রেণির মানুষ",
    "group_en": "All People",
    "icon": "🌀",
    "features": [628, 630],
}

# Only these verified national short codes are ever shown. 29
# institution numbers in numbers.json are blank on purpose and are
# never filled in here.
VERIFIED_NUMBERS = {"999", "333", "16263", "109", "1098"}

TABLES = [
    """CREATE TABLE IF NOT EXISTS disaster_checklist (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item_key TEXT NOT NULL,
        label_bn TEXT NOT NULL,
        label_en TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'bag',
        done INTEGER NOT NULL DEFAULT 0,
        custom INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS disaster_contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        relation TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS disaster_shelters (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        location_notes TEXT NOT NULL DEFAULT '',
        capacity TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS disaster_diary (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        body TEXT NOT NULL DEFAULT '',
        diary_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    ("GET", "/api/v2/disaster/summary", "summary"),
    ("GET", "/api/v2/disaster/numbers", "list_numbers"),
    ("GET", "/api/v2/disaster/checklist", "list_checklist"),
    ("POST", "/api/v2/disaster/checklist", "create_checklist_item"),
    ("PUT", "/api/v2/disaster/checklist/{id}", "update_checklist_item"),
    ("POST", "/api/v2/disaster/checklist/{id}/toggle", "toggle_checklist_item"),
    ("DELETE", "/api/v2/disaster/checklist/{id}", "delete_checklist_item"),
    ("GET", "/api/v2/disaster/contacts", "list_contacts"),
    ("POST", "/api/v2/disaster/contacts", "create_contact"),
    ("DELETE", "/api/v2/disaster/contacts/{id}", "delete_contact"),
    ("GET", "/api/v2/disaster/shelters", "list_shelters"),
    ("POST", "/api/v2/disaster/shelters", "create_shelter"),
    ("DELETE", "/api/v2/disaster/shelters/{id}", "delete_shelter"),
    ("GET", "/api/v2/disaster/diary", "list_diary"),
    ("POST", "/api/v2/disaster/diary", "create_diary"),
    ("GET", "/api/v2/disaster/diary/{id}", "get_diary"),
    ("PUT", "/api/v2/disaster/diary/{id}", "update_diary"),
    ("DELETE", "/api/v2/disaster/diary/{id}", "delete_diary"),
    ("GET", "/api/v2/disaster/rain-alert", "rain_alert"),
]

NUMBERS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "data", "numbers.json")

# Default preparedness checklist — generic items, no invented data.
DEFAULT_ITEMS = [
    ("papers", "জাতীয় পরিচয়পত্র ও জরুরি কাগজপত্র প্লাস্টিকের ব্যাগে রাখা",
     "ID card and important papers in a plastic bag", "bag"),
    ("medicine", "নিয়মিত ওষুধ ও প্রাথমিক চিকিৎসার বাক্স",
     "Regular medicine and first-aid box", "bag"),
    ("water", "খাবার পানি (পরিবারের সবার জন্য)",
     "Drinking water for the whole family", "bag"),
    ("food", "শুকনো খাবার — চিড়া, গুড়, বিস্কুট",
     "Dry food — chira, molasses, biscuits", "bag"),
    ("torch", "টর্চ ও অতিরিক্ত ব্যাটারি",
     "Torch and spare batteries", "bag"),
    ("cash", "কিছু নগদ টাকা", "Some cash", "bag"),
    ("charger", "মোবাইল চার্জার / পাওয়ার ব্যাংক",
     "Mobile charger / power bank", "bag"),
    ("clothes", "শুকনো কাপড় ও কম্বল",
     "Dry clothes and a blanket", "bag"),
    ("gas", "গ্যাস ও বিদ্যুৎ বন্ধ করার ব্যবস্থা জানা",
     "Know how to turn off gas and electricity", "home"),
    ("valuables", "মূল্যবান জিনিস উঁচু জায়গায় তোলা",
     "Move valuables to a high place", "home"),
    ("livestock", "গবাদি পশু নিরাপদ উঁচু জায়গায় রাখা",
     "Move livestock to safe high ground", "home"),
    ("plan", "পরিবারের যোগাযোগের পরিকল্পনা ঠিক করা",
     "Agree a family contact plan", "family"),
    ("meeting", "পরিবারের মিলনস্থল ঠিক করা",
     "Agree a family meeting point", "family"),
    ("children", "শিশুদের খাবার ও ওষুধ আলাদা করে রাখা",
     "Keep children's food and medicine separate", "family"),
]


def _today():
    from datetime import date
    return date.today().isoformat()


def _seed_checklist(conn, user_id):
    n = conn.execute("SELECT COUNT(*) c FROM disaster_checklist"
                     " WHERE user_id=?", (user_id,)).fetchone()["c"]
    if n:
        return
    for key, bn, en, cat in DEFAULT_ITEMS:
        conn.execute(
            "INSERT INTO disaster_checklist (user_id, item_key, label_bn,"
            " label_en, category, done, custom) VALUES (?, ?, ?, ?, ?, 0, 0)",
            (user_id, key, bn, en, cat))
    conn.commit()


def _verified_numbers():
    try:
        with open(NUMBERS_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    seen = set()
    out = []
    for e in data.get("numbers", []):
        num = (e.get("number") or "").strip()
        if num not in VERIFIED_NUMBERS:
            continue
        key = (num, e.get("name_en"))
        if key in seen:
            continue
        seen.add(key)
        out.append({"name_bn": e.get("name_bn"), "name_en": e.get("name_en"),
                    "number": num, "category": e.get("category"),
                    "service_bn": e.get("service_bn"),
                    "source": e.get("source")})
    return out


# ---------------- rain alert (628, fix round 2) ----------------

_DHAKA_TZ = timezone(timedelta(hours=6))
_UA = {"User-Agent": "PersonalLifeAIAgent/1.0 (local app; free OSM use)"}


def _http_get_json(url, timeout=8):
    req = urllib.request.Request(url, headers=_UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _resolve_coords(name):
    """places.json first (verified coordinates only), then live
    Nominatim. None = not found; ConnectionError = lookup service down."""
    q = (name or "").strip().lower()
    if not q:
        return None
    # A name with no letters/digits at all (e.g. "!!!") has no place in
    # it: Nominatim drops the punctuation and matches the ", Bangladesh"
    # suffix, returning the country centroid (24.47, 90.29) — a guessed
    # centroid, never a real place. Honestly not found instead.
    if not any(ch.isalnum() for ch in q):
        return None
    try:
        data = db.load_json_data("places.json")
        items = data.get("places", []) if isinstance(data, dict) else data
    except Exception:
        items = []
    with_coords = [p for p in items if p.get("lat") and p.get("lon")]

    def _label(p):
        return "%s / %s" % (p.get("name_en") or "", p.get("name_bn") or "")

    for p in with_coords:
        if q == str(p.get("name_en", "")).lower() or q == str(p.get("name_bn", "")):
            return float(p["lat"]), float(p["lon"]), _label(p), "places.json (verified coordinates)"
    hits = [p for p in with_coords
            if q in str(p.get("name_en", "")).lower()
            or q in str(p.get("name_bn", ""))]
    if hits:
        p = hits[0]
        return float(p["lat"]), float(p["lon"]), _label(p), "places.json (verified coordinates)"
    for p in with_coords:
        if q == str(p.get("city", "")).lower() or q == str(p.get("district", "")).lower():
            return float(p["lat"]), float(p["lon"]), _label(p), "places.json (verified coordinates)"
    url = ("https://nominatim.openstreetmap.org/search?format=json&limit=1"
           "&accept-language=bn,en&q=" + urllib.parse.quote(name + ", Bangladesh"))
    found = None
    for _attempt in range(2):  # one retry: a single transient timeout
        try:                    # must not turn into a wrong answer
            found = _http_get_json(url)
            break
        except Exception:
            if _attempt == 0:
                time.sleep(1)
    if found is None:
        raise ConnectionError("nominatim")
    if not found:
        return None
    d = found[0]
    return float(d["lat"]), float(d["lon"]), d.get("display_name", name), \
        "OpenStreetMap Nominatim (live lookup)"


def rain_alert(h, user, body, query, params):
    """628 Street-hawker rain alert. GET /api/v2/disaster/rain-alert?place=...
    Free Open-Meteo forecast (hourly precipitation probability + amount)
    for the next 24 hours. Never invents rain data: if the service does
    not answer, says so. Eviction alerts have no live feed and stay out."""
    place = clean_str(query.get("place", [""])[0] if query.get("place") else ""
                      or query.get("area", [""])[0] if query.get("area") else "",
                      200, required=True, name="place")
    try:
        resolved = _resolve_coords(place)
    except ConnectionError:
        return err("Place lookup service (OpenStreetMap Nominatim) is not responding right now. "
                   "Please try again in a bit — I don't guess coordinates. / "
                   "জায়গা খোঁজার সেবা (Nominatim) এখন সাড়া দিচ্ছে না। একটু পরে আবার চেষ্টা করুন।",
                   503)
    if resolved is None:
        return err("Place '%s' was not found in the verified 192-place list or on the map. / "
                   "'%s' জায়গাটা যাচাইকৃত তালিকায় বা মানচিত্রে পেলাম না।" % (place, place), 404)
    lat, lon, label, coord_source = resolved
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&hourly=precipitation_probability,precipitation,weather_code"
           "&timezone=Asia%%2FDhaka&forecast_days=2" % (lat, lon))
    try:
        data = _http_get_json(url, timeout=8)
        hourly = data.get("hourly", {})
        times = hourly.get("time", [])
        if not times:
            raise ValueError("empty forecast response")
    except Exception:
        return err("Weather service (Open-Meteo) is not responding right now. "
                   "Please try again in a bit — I don't guess the rain. / "
                   "আবহাওয়ার সেবা (Open-Meteo) এখন সাড়া দিচ্ছে না। "
                   "একটু পরে আবার চেষ্টা করুন। আমি আন্দাজে বৃষ্টির কথা বলি না।", 503)
    now = datetime.now(_DHAKA_TZ).replace(tzinfo=None)
    end = now + timedelta(hours=24)
    probs = hourly.get("precipitation_probability", [])
    amounts = hourly.get("precipitation", [])
    codes = hourly.get("weather_code", [])
    hours = []
    first_rain = None
    max_prob = 0
    for i, t in enumerate(times):
        try:
            dt = datetime.strptime(t, "%Y-%m-%dT%H:%M")
        except (TypeError, ValueError):
            continue
        if not (now <= dt < end):
            continue
        prob = probs[i] if i < len(probs) else None
        mm = amounts[i] if i < len(amounts) else None
        is_rain = (prob is not None and prob >= 50) or (mm is not None and mm > 0.2)
        if prob is not None and prob > max_prob:
            max_prob = prob
        if is_rain and first_rain is None:
            first_rain = t
        hours.append({"time": t, "precipitation_probability_pct": prob,
                      "precipitation_mm": mm,
                      "weather_code": codes[i] if i < len(codes) else None,
                      "rain_expected": bool(is_rain)})
    rain_expected = first_rain is not None
    return ok({
        "place": place, "resolved_as": label, "lat": lat, "lon": lon,
        "coords_source": coord_source,
        "rain_expected_next_24h": rain_expected,
        "first_rain_hour": first_rain,
        "max_precipitation_probability_pct": max_prob,
        "hours": hours,
        "message_bn": ("আগামী ২৪ ঘণ্টায় বৃষ্টির সম্ভাবনা আছে — প্রথম বৃষ্টি %s-এর দিকে (সম্ভাবনা সর্বোচ্চ %s%%)। "
                       "বৃষ্টির আগে মাল গুছিয়ে নিন।" % (first_rain, max_prob)) if rain_expected else
                      "আগামী ২৪ ঘণ্টায় বৃষ্টির সম্ভাবনা কম (সর্বোচ্চ সম্ভাবনা %s%%)।" % max_prob,
        "message_en": ("Rain is expected in the next 24 hours — first rain around %s "
                       "(highest chance %s%%). Pack up your goods before it starts." % (first_rain, max_prob))
                      if rain_expected else
                      "Rain is unlikely in the next 24 hours (highest chance %s%%)." % max_prob,
        "rule_en": "Rain expected = an hour with precipitation probability >= 50% or over 0.2 mm of rain.",
        "rule_bn": "বৃষ্টি ধরা হয় যখন কোনো ঘণ্টায় বৃষ্টির সম্ভাবনা ৫০% বা বেশি, অথবা ০.২ মিমি-র বেশি বৃষ্টি।",
        "note_en": "Eviction alerts have no live feed and are not included here.",
        "note_bn": "উচ্ছেদের সতর্কতার কোনো লাইভ তথ্য নেই, তাই তা এখানে নেই।",
        "source": "Open-Meteo forecast API (free, no key)",
    })


# ---------------- summary / numbers ----------------

def summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _seed_checklist(conn, user["id"])
        tot = conn.execute("SELECT COUNT(*) c FROM disaster_checklist"
                           " WHERE user_id=?", (user["id"],)).fetchone()["c"]
        done = conn.execute("SELECT COUNT(*) c FROM disaster_checklist"
                            " WHERE user_id=? AND done=1",
                            (user["id"],)).fetchone()["c"]
        contacts = conn.execute("SELECT COUNT(*) c FROM disaster_contacts"
                                " WHERE user_id=?", (user["id"],)).fetchone()["c"]
        shelters = conn.execute("SELECT COUNT(*) c FROM disaster_shelters"
                                " WHERE user_id=?", (user["id"],)).fetchone()["c"]
        diary = conn.execute("SELECT COUNT(*) c FROM disaster_diary"
                             " WHERE user_id=?", (user["id"],)).fetchone()["c"]
        return ok({"checklist_total": tot, "checklist_done": done,
                   "checklist_pct": round(100 * done / tot) if tot else 0,
                   "contacts": contacts, "shelters": shelters,
                   "diary_entries": diary,
                   "verified_numbers": len(_verified_numbers()),
                   "offline_note_bn": "এই পাতার সব তথ্য আপনার ফোনেই থাকে — ইন্টারনেট ছাড়াই কাজ করে।",
                   "offline_note_en": "Everything on this page lives on your phone — it works without internet."})
    finally:
        conn.close()


def list_numbers(h, user, body, query, params):
    return ok({"items": _verified_numbers(),
               "note_bn": "শুধু যাচাই করা জাতীয় নম্বর দেখানো হয়েছে। অন্য কোনো নম্বর এখানে বসানো হয়নি।",
               "note_en": "Only verified national numbers are shown. No other number has been added here."})


# ---------------- checklist ----------------

def list_checklist(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _seed_checklist(conn, user["id"])
        rows = conn.execute(
            "SELECT * FROM disaster_checklist WHERE user_id=? ORDER BY"
            " category, id", (user["id"],)).fetchall()
        tot = len(rows)
        done = sum(1 for r in rows if r["done"])
        return ok({"items": row_dicts(rows), "total": tot, "done": done,
                   "pct": round(100 * done / tot) if tot else 0})
    finally:
        conn.close()


def create_checklist_item(h, user, body, query, params):
    label_bn = clean_str(body.get("label_bn"), 200, name="label_bn")
    label_en = clean_str(body.get("label_en"), 200, name="label_en")
    label = label_bn or label_en
    if not label:
        raise ValueError("label is required")
    category = clean_enum(body.get("category"),
                          ["bag", "home", "family", "other"],
                          name="category", default="other")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO disaster_checklist (user_id, item_key, label_bn,"
            " label_en, category, done, custom) VALUES (?, ?, ?, ?, ?, 0, 1)",
            (user["id"], "custom", label_bn or label_en,
             label_en or label_bn, category))
        conn.commit()
        row = conn.execute("SELECT * FROM disaster_checklist WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def update_checklist_item(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    done = body.get("done")
    if done is None:
        raise ValueError("done is required")
    done = 1 if done in (True, 1, "1", "true") else 0
    conn = db.get_conn()
    try:
        own_row(conn, "disaster_checklist", rid, user["id"])
        conn.execute("UPDATE disaster_checklist SET done=? WHERE id=?"
                     " AND user_id=?", (done, rid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM disaster_checklist WHERE id=?",
                           (rid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def toggle_checklist_item(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        row = own_row(conn, "disaster_checklist", rid, user["id"])
        new = 0 if row["done"] else 1
        conn.execute("UPDATE disaster_checklist SET done=? WHERE id=?"
                     " AND user_id=?", (new, rid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM disaster_checklist WHERE id=?",
                           (rid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_checklist_item(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        row = own_row(conn, "disaster_checklist", rid, user["id"])
        if not row["custom"]:
            raise ValueError("default checklist items cannot be deleted;"
                             " uncheck them instead")
        conn.execute("DELETE FROM disaster_checklist WHERE id=? AND user_id=?",
                     (rid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- emergency contacts (user-entered) ----------------

def list_contacts(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM disaster_contacts WHERE user_id=? ORDER BY id DESC"
            " LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_contact(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    relation = clean_str(body.get("relation"), 100, name="relation")
    phone = clean_str(body.get("phone"), 30, required=True, name="phone")
    if not any(c.isdigit() for c in phone) or len(phone) < 6:
        raise ValueError("phone must contain a real phone number")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO disaster_contacts (user_id, name, relation, phone)"
            " VALUES (?, ?, ?, ?)", (user["id"], name, relation, phone))
        conn.commit()
        row = conn.execute("SELECT * FROM disaster_contacts WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def delete_contact(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "disaster_contacts", rid, user["id"])
        conn.execute("DELETE FROM disaster_contacts WHERE id=? AND user_id=?",
                     (rid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- shelters (user-entered, never invented) ----------------

def list_shelters(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM disaster_shelters WHERE user_id=? ORDER BY id DESC"
            " LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_shelter(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    loc = clean_str(body.get("location_notes"), 500, name="location_notes")
    cap = clean_str(body.get("capacity"), 100, name="capacity")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO disaster_shelters (user_id, name, location_notes,"
            " capacity) VALUES (?, ?, ?, ?)",
            (user["id"], name, loc, cap))
        conn.commit()
        row = conn.execute("SELECT * FROM disaster_shelters WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def delete_shelter(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "disaster_shelters", rid, user["id"])
        conn.execute("DELETE FROM disaster_shelters WHERE id=? AND user_id=?",
                     (rid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- diary ----------------

def list_diary(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM disaster_diary WHERE user_id=? ORDER BY"
            " COALESCE(diary_date, created_at) DESC, id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_diary(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    body_txt = clean_str(body.get("body"), 5000, name="body")
    ddate = clean_date(body.get("diary_date"), "diary_date") or _today()
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO disaster_diary (user_id, title, body, diary_date)"
            " VALUES (?, ?, ?, ?)", (user["id"], title, body_txt, ddate))
        conn.commit()
        row = conn.execute("SELECT * FROM disaster_diary WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def get_diary(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        return ok({"item": own_row(conn, "disaster_diary", rid, user["id"])})
    finally:
        conn.close()


def update_diary(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    fields = {}
    if body.get("title") is not None:
        fields["title"] = clean_str(body.get("title"), 200, required=True,
                                    name="title")
    if body.get("body") is not None:
        fields["body"] = clean_str(body.get("body"), 5000, name="body")
    if body.get("diary_date") not in (None, ""):
        fields["diary_date"] = clean_date(body.get("diary_date"),
                                          "diary_date")
    if not fields:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "disaster_diary", rid, user["id"])
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE disaster_diary SET %s WHERE id=? AND user_id=?"
                     % sets, list(fields.values()) + [rid, user["id"]])
        conn.commit()
        row = conn.execute("SELECT * FROM disaster_diary WHERE id=?",
                           (rid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_diary(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "disaster_diary", rid, user["id"])
        conn.execute("DELETE FROM disaster_diary WHERE id=? AND user_id=?",
                     (rid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- AI intents ----------------

def ai_disaster_info(conn, user_id, message, lang):
    low = message.lower()
    if not any(k in low for k in ("flood", "cyclone", "বন্যা", "ঘূর্ণিঝড়",
                                  "দুর্যোগ")):
        return None
    nums = _verified_numbers()
    lines = []
    for n in nums:
        lines.append("%s: %s" % (n["name_en"], n["number"]))
    if lang == "bn":
        reply = ("দুর্যোগের সময় জরুরি নম্বর: ৯৯৯ (জাতীয় জরুরি সেবা), ৩৩৩"
                 " (সরকারি হেল্পলাইন), ১৬২৬৩ (স্বাস্থ্য), ১০৯ (নারী ও শিশু),"
                 " ১০৯৮ (শিশু)। আশ্রয়কেন্দ্রের ঠিকানা নিজে লিখে রাখুন —"
                 " অ্যাপ কোনো ঠিকানা বানিয়ে দেয় না।")
    else:
        reply = ("Emergency numbers: 999 (National Emergency), 333 (Govt"
                 " Helpline), 16263 (Health), 109 (Women & Children),"
                 " 1098 (Child Helpline). Write down your own shelter"
                 " addresses — the app never invents one.")
    return {"intent": "disaster_info", "reply": reply,
            "sources": [], "preview": None}


def ai_disaster_diary(conn, user_id, message, lang):
    if "disaster diary" not in message.lower() \
            and "দুর্যোগের ডায়েরি" not in message:
        return None
    summary = ("প্রিভিউ: দুর্যোগের ডায়েরিতে একটি লেখা যোগ হবে। অনুমোদন"
               " দিলে তবেই লেখা হবে।" if lang == "bn" else
               "Preview: a note will be added to your disaster diary —"
               " only after you approve.")
    return {"intent": "disaster_diary_add", "reply": summary, "sources": [],
            "preview": {"kind": "disaster_diary_create", "summary": summary,
                        "payload": {"title": message.strip()[:200],
                                    "body": "", "diary_date": _today()}}}


AI_INTENTS = [
    {"name": "disaster_info",
     "bn": ["বন্যা", "ঘূর্ণিঝড়", "দুর্যোগ"],
     "en": ["flood", "cyclone", "disaster"],
     "fn": "ai_disaster_info"},
    {"name": "disaster_diary_add",
     "bn": ["দুর্যোগের ডায়েরি"], "en": ["disaster diary"],
     "fn": "ai_disaster_diary"},
]


def execute_disaster_diary_create(conn, user, payload):
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    body_txt = clean_str(payload.get("body"), 5000, name="body")
    ddate = clean_date(payload.get("diary_date"), "diary_date") or _today()
    cur = conn.execute(
        "INSERT INTO disaster_diary (user_id, title, body, diary_date)"
        " VALUES (?, ?, ?, ?)", (user["id"], title, body_txt, ddate))
    audit_action(conn, user["id"], "disaster_diary_create", title)
    conn.commit()
    row = conn.execute("SELECT * FROM disaster_diary WHERE id=?",
                       (cur.lastrowid,)).fetchone()
    return {"diary": dict(row)}


PREVIEW_EXECUTORS = {
    "disaster_diary_create": execute_disaster_diary_create,
}
