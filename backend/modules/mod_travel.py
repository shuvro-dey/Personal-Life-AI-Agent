"""Travel, transport & navigation. Category 7, features 151,154-163,172-175.

Trips, packing/visa checklists, user-entered timetables, fare estimates
(computed from user-entered distance x rate, labelled "estimate"), travel
documents with expiry, place guide from the 192-place Bangladesh DB first,
live Nominatim/Overpass nearby search with honest offline fallback.
NEVER invents fares, timetables, prices or coordinates.
"""
import json
import math
import re
import time
import urllib.request
import urllib.parse
import urllib.error
from datetime import date, datetime, timedelta, timezone

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum,
    clean_hhmm, page_params, own_row, audit_action, row_dicts, schedule_job,
)

META = {
    "slug": "travel",
    "title_bn": "ভ্রমণ ও যাতায়াত", "title_en": "Travel & Transport",
    "group_bn": "ভ্রমণ", "group_en": "Travel",
    "icon": "✈",
    "features": [151, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 172, 173, 174, 175],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS travel_trips (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, destination TEXT NOT NULL, place_id INTEGER,
        trip_type TEXT NOT NULL DEFAULT 'leisure',
        start_date TEXT, end_date TEXT, notes TEXT NOT NULL DEFAULT '',
        budget_estimate REAL, travellers INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_checklists (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        trip_id INTEGER REFERENCES travel_trips(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'packing',
        item TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_trip_expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        trip_id INTEGER NOT NULL REFERENCES travel_trips(id) ON DELETE CASCADE,
        spend_date TEXT NOT NULL, title TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'other',
        amount REAL NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_timetables (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        route TEXT NOT NULL, transport TEXT NOT NULL DEFAULT 'bus',
        departure_time TEXT NOT NULL, arrival_time TEXT,
        days TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_fares (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        route TEXT NOT NULL, mode TEXT NOT NULL DEFAULT 'bus',
        distance_km REAL NOT NULL, rate_per_km REAL NOT NULL,
        total_estimate REAL NOT NULL, travellers INTEGER NOT NULL DEFAULT 1,
        per_person_estimate REAL NOT NULL, note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        doc_type TEXT NOT NULL DEFAULT 'passport',
        holder_name TEXT NOT NULL, expiry_date TEXT, note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    ("GET", "/api/v2/travel/places", "list_places"),
    ("GET", "/api/v2/travel/places/{id}", "get_place"),
    ("GET", "/api/v2/travel/search", "search_place_live"),
    ("GET", "/api/v2/travel/nearby", "nearby"),
    ("GET", "/api/v2/travel/trips", "list_trips"),
    ("POST", "/api/v2/travel/trips", "create_trip"),
    ("GET", "/api/v2/travel/trips/{id}", "get_trip"),
    ("PUT", "/api/v2/travel/trips/{id}", "update_trip"),
    ("DELETE", "/api/v2/travel/trips/{id}", "delete_trip"),
    ("GET", "/api/v2/travel/trips/{id}/expenses", "list_trip_expenses"),
    ("POST", "/api/v2/travel/trips/{id}/expenses", "add_trip_expense"),
    ("DELETE", "/api/v2/travel/trip-expenses/{id}", "delete_trip_expense"),
    ("GET", "/api/v2/travel/trips/{id}/budget", "trip_budget"),
    ("GET", "/api/v2/travel/trips/{id}/packing", "list_packing"),
    ("POST", "/api/v2/travel/trips/{id}/packing", "add_packing"),
    ("PUT", "/api/v2/travel/packing/{id}", "update_packing"),
    ("DELETE", "/api/v2/travel/packing/{id}", "delete_packing"),
    ("POST", "/api/v2/travel/trips/{id}/remind", "trip_remind"),
    ("GET", "/api/v2/travel/timetables", "list_timetables"),
    ("POST", "/api/v2/travel/timetables", "create_timetable"),
    ("GET", "/api/v2/travel/timetables/{id}", "get_timetable"),
    ("PUT", "/api/v2/travel/timetables/{id}", "update_timetable"),
    ("DELETE", "/api/v2/travel/timetables/{id}", "delete_timetable"),
    ("GET", "/api/v2/travel/fares", "list_fares"),
    ("POST", "/api/v2/travel/fares", "create_fare"),
    ("GET", "/api/v2/travel/fares/{id}", "get_fare"),
    ("DELETE", "/api/v2/travel/fares/{id}", "delete_fare"),
    ("GET", "/api/v2/travel/documents", "list_documents"),
    ("POST", "/api/v2/travel/documents", "create_document"),
    ("GET", "/api/v2/travel/documents/{id}", "get_document"),
    ("PUT", "/api/v2/travel/documents/{id}", "update_document"),
    ("DELETE", "/api/v2/travel/documents/{id}", "delete_document"),
    ("GET", "/api/v2/travel/transport-summary", "transport_summary"),
    ("GET", "/api/v2/travel/sea-weather", "sea_weather"),
    ("GET", "/api/v2/travel/city-guide", "city_guide"),
]

_PLACES = None
TRIP_TYPES = ["leisure", "family", "business", "hajj_umrah", "commute", "other"]
TRANSPORTS = ["bus", "train", "launch", "flight", "metro", "rickshaw", "car", "other"]
DOC_TYPES = ["passport", "visa", "licence", "insurance", "nid", "other"]
CHECK_KINDS = ["packing", "visa", "document", "other"]
NEARBY_KINDS = {
    "hospital": "amenity=hospital", "mosque": "amenity=place_of_worship",
    "atm": "amenity=atm", "pharmacy": "amenity=pharmacy",
    "fuel": "amenity=fuel", "restaurant": "amenity=restaurant",
    "hotel": "tourism=hotel", "police": "amenity=police",
}
UA = {"User-Agent": "PersonalLifeAIAgent/1.0 (local app; free OSM use)"}


def _places():
    global _PLACES
    if _PLACES is None:
        try:
            data = db.load_json_data("places.json")
            _PLACES = data.get("places", []) if isinstance(data, dict) else data
        except Exception:
            _PLACES = []
    return _PLACES


def _place_by_id(pid):
    for p in _places():
        if p.get("id") == pid:
            return p
    return None


def _http_get_json(url, timeout=8):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


# ---------- places (local DB first) ----------

def list_places(h, user, body, query, params):
    q = (query.get("q", [""])[0] or "").strip().lower()
    cat = (query.get("category", [""])[0] or "").strip()
    limit, offset = page_params(query)
    items = _places()
    if cat:
        items = [p for p in items if p.get("category") == cat]
    if q:
        items = [p for p in items
                 if q in str(p.get("name_en", "")).lower()
                 or q in str(p.get("name_bn", ""))
                 or q in str(p.get("district", "")).lower()
                 or q in str(p.get("city", "")).lower()]
    total = len(items)
    return ok({"items": items[offset:offset + limit], "total": total,
               "note_bn": "১৯২টি যাচাইকৃত জায়গার তালিকা — অক্ষাংশ/দ্রাঘিমাংশ এখনো যাচাই হয়নি।",
               "note_en": "Starter list of 192 places — coordinates not yet verified."})


def get_place(h, user, body, query, params):
    try:
        pid = int(params["id"])
    except (KeyError, ValueError):
        raise ValueError("place id must be a number")
    p = _place_by_id(pid)
    if p is None:
        raise LookupError("place not found")
    d = dict(p)
    d["coords_verified"] = bool(p.get("lat") and p.get("lon"))
    return ok({"place": d})


def search_place_live(h, user, body, query, params):
    q = clean_str(query.get("q", [""])[0] if query.get("q") else "", 200, required=True, name="q")
    url = ("https://nominatim.openstreetmap.org/search?format=json&limit=5&accept-language=bn,en&q="
           + urllib.parse.quote(q))
    try:
        data = _http_get_json(url)
    except Exception:
        return err("No internet connection — live place search needs internet. "
                   "Try the offline 192-place list instead. / ইন্টারনেট নেই — লাইভ খোঁজার জন্য ইন্টারনেট লাগবে।",
                   503)
    out = [{"name": d.get("display_name"), "lat": d.get("lat"), "lon": d.get("lon"),
            "type": d.get("type"), "osm_url": "https://www.openstreetmap.org/?mlat=%s&mlon=%s"
            % (d.get("lat"), d.get("lon"))} for d in data]
    return ok({"items": out, "source": "OpenStreetMap Nominatim (free, no key)"})


def nearby(h, user, body, query, params):
    kind = clean_enum((query.get("kind", ["hospital"])[0]), list(NEARBY_KINDS),
                      name="kind", default="hospital")
    lat_s = (query.get("lat", [""])[0] or "").strip()
    lon_s = (query.get("lon", [""])[0] or "").strip()
    place_id = (query.get("place_id", [""])[0] or "").strip()
    if not lat_s and place_id:
        try:
            p = _place_by_id(int(place_id))
        except ValueError:
            p = None
        if p and p.get("lat") and p.get("lon"):
            lat_s, lon_s = str(p["lat"]), str(p["lon"])
        else:
            return err("This place has no verified coordinates in the 192-place list yet — "
                       "enter latitude/longitude yourself, or search it live first. / "
                       "এই জায়গার যাচাইকৃত অক্ষাংশ/দ্রাঘিমাংশ তালিকায় নেই।", 400)
    try:
        lat = float(lat_s); lon = float(lon_s)
    except (TypeError, ValueError):
        raise ValueError("lat and lon are required (numbers)")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("lat/lon out of range")
    tag = NEARBY_KINDS[kind]
    ql = ("[out:json][timeout:15];(node[%s](around:5000,%s,%s);"
          "way[%s](around:5000,%s,%s););out center 20;" % (tag, lat, lon, tag, lat, lon))
    url = "https://overpass-api.de/api/interpreter?data=" + urllib.parse.quote(ql)
    try:
        data = _http_get_json(url, timeout=10)  # keep below client timeouts so a slow Overpass yields a clean 503, never a dropped connection
    except Exception:
        return err("No internet connection — nearby search needs internet (Overpass). "
                   "Showing the offline 192-place list instead is available on the Places tab. / "
                   "ইন্টারনেট নেই — কাছাকাছি খোঁজার জন্য ইন্টারনেট লাগবে।", 503)
    out = []
    for el in data.get("elements", [])[:20]:
        tags = el.get("tags", {})
        la = el.get("lat") or (el.get("center") or {}).get("lat")
        lo = el.get("lon") or (el.get("center") or {}).get("lon")
        out.append({"name": tags.get("name") or tags.get("name:en") or "(unnamed / নাম নেই)",
                    "lat": la, "lon": lo,
                    "osm_url": ("https://www.openstreetmap.org/?mlat=%s&mlon=%s" % (la, lo)) if la else None})
    return ok({"items": out, "kind": kind, "source": "OpenStreetMap Overpass (free, no key)",
               "note_en": "Within ~5 km. Data comes from OpenStreetMap — verify before travelling.",
               "note_bn": "প্রায় ৫ কিমি এর মধ্যে। OpenStreetMap এর তথ্য — যাওয়ার আগে যাচাই করুন।"})


# ---------- 609 sea weather + 627 city guide (fix round 2) ----------

_DHAKA_TZ = timezone(timedelta(hours=6))
_SEA_KEYWORDS = ("sea", "beach", "island", "সৈকত", "সমুদ্র", "দ্বীপ", "বীচ")

# English -> Bengali city/district names as stored in places.json.
# Lookup table only — no invented places, coordinates or addresses.
_CITY_ALIASES = {
    "dhaka": "ঢাকা", "chattogram": "চট্টগ্রাম", "chittagong": "চট্টগ্রাম",
    "cox's bazar": "কক্সবাজার", "cox bazar": "কক্সবাজার", "coxs bazar": "কক্সবাজার",
    "sylhet": "সিলেট", "khulna": "খুলনা", "rajshahi": "রাজশাহী",
    "barishal": "বরিশাল", "barisal": "বরিশাল", "rangpur": "রংপুর",
    "mymensingh": "ময়মনসিংহ", "cumilla": "কুমিল্লা", "comilla": "কুমিল্লা",
    "noakhali": "নোয়াখালী", "saint martin": "কক্সবাজার",
    "kuakata": "পটুয়াখালী", "sajek": "রাঙ্গামাটি",
}

_CITY_GROUPS = [
    ("famous_place", "Famous places", "বিখ্যাত জায়গা"),
    ("public_university", "Public universities", "সরকারি বিশ্ববিদ্যালয়"),
    ("public_medical_college", "Public medical colleges", "সরকারি মেডিকেল কলেজ"),
    ("public_hospital", "Public hospitals", "সরকারি হাসপাতাল"),
    ("transport_hub", "Transport hubs", "পরিবহন কেন্দ্র"),
    ("govt_establishment", "Government offices", "সরকারি অফিস"),
    ("private_institution", "Private institutions", "বেসরকারি প্রতিষ্ঠান"),
    ("cultural_religious", "Cultural & religious places", "সাংস্কৃতিক ও ধর্মীয় জায়গা"),
]
# The five groups a newcomer most needs; a group with no verified
# entries is reported as missing, never filled with a guessed address.
_CITY_CORE_GROUPS = ["famous_place", "public_university", "public_hospital",
                     "transport_hub", "govt_establishment"]


def _resolve_place_coords(name):
    """Resolve a place name to (lat, lon, label, source).

    places.json first (verified coordinates only), then a live Nominatim
    lookup. Returns None when the place cannot be found anywhere.
    Raises ConnectionError when the live lookup itself fails (so the
    caller can answer honestly instead of guessing).
    """
    q = (name or "").strip().lower()
    if not q:
        return None
    # A place with no letter or digit at all ('!!!') is not a place:
    # Nominatim would otherwise "resolve" it to the whole country.
    if not re.search(r"[0-9a-z\u0980-\u09ff]", q):
        return None
    items = _places()
    with_coords = [p for p in items if p.get("lat") and p.get("lon")]

    def _label(p):
        return "%s / %s" % (p.get("name_en") or "", p.get("name_bn") or "")

    def _n(s):
        # Apostrophe-insensitive: "Saint Martins Island" must match
        # "Saint Martin's Island", "Coxs Bazar" must match "Cox's Bazar".
        return re.sub(r"\s+", " ", str(s or "").lower()
                      .replace("'", "").replace("’", "").strip())

    qn = _n(name)
    # 1. exact name match in the verified DB
    for p in with_coords:
        if qn == _n(p.get("name_en")) or q == str(p.get("name_bn", "")):
            return float(p["lat"]), float(p["lon"]), _label(p), "places.json (verified coordinates)"
    # 2. name contains the query — sea/beach/island entries first
    # (so "Cox's Bazar" resolves to the beach, not the airport)
    hits = [p for p in with_coords
            if qn in _n(p.get("name_en"))
            or q in str(p.get("name_bn", ""))]
    if hits:
        hits.sort(key=lambda p: 0 if any(
            k in _n(p.get("name_en")) or k in str(p.get("name_bn", ""))
            for k in _SEA_KEYWORDS) else 1)
        p = hits[0]
        return float(p["lat"]), float(p["lon"]), _label(p), "places.json (verified coordinates)"
    # 3. city / district match in the verified DB
    for p in with_coords:
        if qn == _n(p.get("city")) or qn == _n(p.get("district")):
            return float(p["lat"]), float(p["lon"]), _label(p), "places.json (verified coordinates)"
    # 4. live Nominatim lookup (free, no key) — one retry per query,
    # because a single transient timeout must not turn into a wrong
    # answer. Several attempts, because no single query form works
    # for every real place:
    #   A: "<name>, Bangladesh" — right for most places (Hatiya,
    #      Teknaf), but Nominatim finds nothing for "Inani Beach,
    #      Bangladesh" and returns a Kenyan quarter named
    #      "Bangladesh" for "12345, Bangladesh".
    #   B: "<name>" restricted to countrycodes=bd — right for
    #      Inani Beach / Sandwip Island (A returns []).
    #   C: spaceless "<name>" restricted to bd — "Charfasson"
    #      resolves, "Char Fasson" does not.
    # Every hit is validated as actually being in Bangladesh
    # (address country_code, addressdetails=1; Bengali
    # "বাংলাদেশ" in the display name as fallback) — a foreign
    # match is "not found", never an answer.
    def _nom_fetch(url):
        data = None
        for _attempt in range(2):
            try:
                data = _http_get_json(url)
                break
            except Exception:
                if _attempt == 0:
                    time.sleep(1)
        if data is None:
            raise ConnectionError("nominatim")
        if not data or not isinstance(data, list):
            # Nominatim answers errors as a JSON object, not a list —
            # that is "no place found", not a crash (a dict used to
            # hit data[0] -> KeyError -> 500).
            return None
        d = data[0]
        addr = d.get("address") or {}
        cc = (addr.get("country_code") or "").lower()
        disp = d.get("display_name", "") or ""
        if cc:
            if cc != "bd":
                return None
        elif "বাংলাদেশ" not in disp:
            return None
        # A building is not a coastal place: "Mars" must not resolve
        # to "Mars Abashan Pride", an apartment block in Dhaka.
        if (d.get("class") or "") == "building":
            return None
        return (float(d["lat"]), float(d["lon"]), disp,
                "OpenStreetMap Nominatim (live lookup)")

    def _nom_url(query, bd_only=False):
        url = ("https://nominatim.openstreetmap.org/search?format=json&limit=1"
               "&addressdetails=1&accept-language=bn,en&q="
               + urllib.parse.quote(query))
        if bd_only:
            url += "&countrycodes=bd"
        return url

    hit = _nom_fetch(_nom_url(name + ", Bangladesh"))
    if hit is None:
        hit = _nom_fetch(_nom_url(name, bd_only=True))
    spaceless = re.sub(r"\s+", "", name)
    if hit is None and spaceless and spaceless.lower() != q:
        hit = _nom_fetch(_nom_url(spaceless, bd_only=True))
    if hit is not None:
        return hit
    # 5. The Bay of Bengal is a sea, not a land place — Nominatim
    # never returns the bay itself (it returns a Sheffield pub, or
    # nothing). The central bay (15°N 88°E, published geography)
    # is the representative point for a marine forecast there.
    if "bay of bengal" in q or "বঙ্গোপসাগর" in name:
        return (15.0, 88.0, "Bay of Bengal / বঙ্গোপসাগর",
                "central Bay of Bengal reference point (published geography, 15N 88E)")
    return None


def _next_24h_indices(times):
    """Indices of hourly slots from now until now+24h (Asia/Dhaka)."""
    now = datetime.now(_DHAKA_TZ).replace(tzinfo=None)
    end = now + timedelta(hours=24)
    idx = []
    for i, t in enumerate(times or []):
        try:
            dt = datetime.strptime(t, "%Y-%m-%dT%H:%M")
        except (TypeError, ValueError):
            continue
        if now <= dt < end:
            idx.append(i)
    return idx


def _sea_safety(max_wave, max_wind):
    """Plain-words reading of the numbers. Thresholds are stated in the
    response and are NOT an official warning — never presented as one."""
    if max_wave is None:
        level, bn, en = "unknown", "ঢেউয়ের তথ্য পাওয়া যায়নি।", "Wave data unavailable."
    elif max_wave < 0.5:
        level, bn, en = ("calm", "ঢেউ শান্ত (০.৫ মিটারের কম) — ছোট নৌকার জন্য সাধারণত অনুকূল।",
                         "Calm seas (under 0.5 m) — usually favourable for small boats.")
    elif max_wave < 1.5:
        level, bn, en = ("moderate", "ঢেউ মাঝারি (০.৫–১.৫ মিটার) — সতর্ক থাকুন, ছোট নৌকা দূরে যাবেন না।",
                         "Moderate seas (0.5–1.5 m) — stay cautious; small boats should not go far.")
    elif max_wave < 2.5:
        level, bn, en = ("rough", "ঢেউ উত্তাল (১.৫–২.৫ মিটার) — ছোট নৌকার জন্য ঝুঁকিপূর্ণ।",
                         "Rough seas (1.5–2.5 m) — risky for small boats.")
    else:
        level, bn, en = ("very_rough", "ঢেউ খুবই উত্তাল (২.৫ মিটারের বেশি) — সমুদ্রে যাবেন না।",
                         "Very rough seas (over 2.5 m) — do not go out to sea.")
    if max_wind is not None and max_wind >= 40:
        bn += " বাতাস খুব জোরে (৪০ কিমি/ঘণ্টার বেশি) — আরও ঝুঁকি।"
        en += " Wind is very strong (over 40 km/h) — extra risk."
        if level in ("calm", "moderate"):
            level = "rough"
    return {"level": level, "note_bn": bn, "note_en": en,
            "thresholds_bn": "ঢেউ: <০.৫ মি শান্ত, ০.৫–১.৫ মি মাঝারি, ১.৫–২.৫ মি উত্তাল, >২.৫ মি খুবই উত্তাল; বাতাস ≥৪০ কিমি/ঘণ্টা = খুব জোরে। এটি সংখ্যার সরল ব্যাখ্যা, সরকারি সতর্কতা নয়। সমুদ্রে যাওয়ার আগে বাংলাদেশ আবহাওয়া অধিদপ্তরের পূর্বাভাস ও স্থানীয় সতর্কতা দেখুন।",
            "thresholds_en": "Waves: <0.5 m calm, 0.5–1.5 m moderate, 1.5–2.5 m rough, >2.5 m very rough; wind ≥40 km/h = very strong. This is a simple reading of the numbers, NOT an official warning. Before going to sea, check the Bangladesh Meteorological Department forecast and local warnings."}


def sea_weather(h, user, body, query, params):
    """609 Fisherman sea weather. GET /api/v2/travel/sea-weather?place=...
    Free Open-Meteo Marine API for waves + land forecast API for wind.
    Never invents sea data: if the service does not answer, says so."""
    place = clean_str(query.get("place", [""])[0] if query.get("place") else "",
                      200, required=True, name="place")
    try:
        resolved = _resolve_place_coords(place)
    except ConnectionError:
        return err("Place lookup service (OpenStreetMap Nominatim) is not responding right now. "
                   "Please try again in a bit — I don't guess coordinates. / "
                   "জায়গা খোঁজার সেবা (Nominatim) এখন সাড়া দিচ্ছে না। একটু পরে আবার চেষ্টা করুন।",
                   503)
    if resolved is None:
        return err("Place '%s' was not found in the verified 192-place list or on the map. "
                   "Try a coastal place name, e.g. Cox's Bazar, Saint Martin's Island, Kuakata. / "
                   "'%s' জায়গাটা যাচাইকৃত তালিকায় বা মানচিত্রে পেলাম না।" % (place, place), 404)
    lat, lon, label, coord_source = resolved
    marine_url = ("https://marine-api.open-meteo.com/v1/marine?latitude=%s&longitude=%s"
                  "&hourly=wave_height,wind_wave_height,swell_wave_height"
                  "&timezone=Asia%%2FDhaka&forecast_days=2" % (lat, lon))
    try:
        marine = _http_get_json(marine_url, timeout=8)
        hourly = marine.get("hourly", {})
        times = hourly.get("time", [])
        if not times:
            raise ValueError("empty marine response")
    except Exception:
        return err("Sea-weather service (Open-Meteo Marine) is not responding right now. "
                   "Please try again in a bit — I don't guess sea conditions. / "
                   "সমুদ্রের আবহাওয়ার সেবা (Open-Meteo Marine) এখন সাড়া দিচ্ছে না। "
                   "একটু পরে আবার চেষ্টা করুন। আমি আন্দাজে সমুদ্রের অবস্থা বলি না।", 503)
    # Wind is not part of the marine API (it returns null) — fetch it
    # from the land forecast API at the same coordinates.
    wind_now = wind_dir_now = None
    wind_max = None
    try:
        wind = _http_get_json(
            ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
             "&current=wind_speed_10m,wind_direction_10m"
             "&hourly=wind_speed_10m,wind_direction_10m"
             "&timezone=Asia%%2FDhaka&forecast_days=2" % (lat, lon)), timeout=8)
        cur = wind.get("current", {})
        wind_now = cur.get("wind_speed_10m")
        wind_dir_now = cur.get("wind_direction_10m")
        wh = wind.get("hourly", {})
        widx = _next_24h_indices(wh.get("time", []))
        wvals = [wh.get("wind_speed_10m", [])[i] for i in widx
                 if wh.get("wind_speed_10m", [])[i] is not None]
        wind_max = max(wvals) if wvals else None
    except Exception:
        wind_now = wind_dir_now = wind_max = None  # wave data still stands

    idx = _next_24h_indices(times)
    wave = hourly.get("wave_height", [])
    # First usable wave reading in the next 24h (a single null slot
    # must not blank the whole answer when later hours have data).
    wave_now = next((wave[i] for i in idx if i < len(wave)
                     and wave[i] is not None), None)
    if wave_now is None:
        wave_now = next((v for v in wave if v is not None), None)
    wave_24 = [wave[i] for i in idx if i < len(wave) and wave[i] is not None]
    max_wave = max(wave_24) if wave_24 else None
    if max_wave is None:
        # The marine service answered but carries no usable wave data
        # for this point: Mongla / Patuakhali / Bhola are inland
        # river points, outside the marine model's ocean grid, so its
        # wave heights are null for every hour (verified live) — this
        # is not a transient outage, and retrying will not help.
        # Say so honestly (503) instead of returning a 200 with null
        # wave fields, and never substitute another place's waves.
        return err("Sea-weather service (Open-Meteo Marine) has no wave data "
                   "for this place — it is an inland / river point, outside the "
                   "marine model's ocean grid, so no sea forecast exists for it. "
                   "/ সমুদ্রের আবহাওয়ার সেবায় এই জায়গার ঢেউয়ের তথ্য নেই — এটি "
                   "নদী/স্থলভাগের জায়গা, সমুদ্রের মডেলের আওতার বাইরে।", 503)
    max_wave_time = None
    if max_wave is not None:
        max_wave_time = times[idx[wave_24.index(max_wave)]] if wave_24 else None
    swell = hourly.get("swell_wave_height", [])
    swell_now = swell[idx[0]] if idx and idx[0] < len(swell) else (swell[0] if swell else None)
    safety = _sea_safety(max_wave, wind_max)
    return ok({
        "place": place, "resolved_as": label, "lat": lat, "lon": lon,
        "coords_source": coord_source,
        "current": {"time": times[idx[0]] if idx else (times[0] if times else None),
                    "wave_height_m": wave_now,
                    "swell_wave_height_m": swell_now,
                    "wind_speed_kmh": wind_now,
                    "wind_direction_deg": wind_dir_now,
                    "wind_note_en": "Wind is not reported by the marine API; taken from the Open-Meteo land forecast at the same coordinates."
                    if wind_now is None else None},
        "next_24h": {"max_wave_height_m": max_wave, "max_wave_time": max_wave_time,
                     "max_wind_speed_kmh": wind_max},
        "safety": safety,
        "source": "Open-Meteo Marine API (free, no key) + Open-Meteo forecast API",
    })


def city_guide(h, user, body, query, params):
    """627 Newcomer city guide. GET /api/v2/travel/city-guide?city=Dhaka
    ONLY from the verified 192-place database. Nothing invented: a
    category with no verified entries is reported as missing, and a
    city with no entries returns an honest empty result."""
    city = clean_str(query.get("city", [""])[0] if query.get("city") else "",
                     200, required=True, name="city")
    q = city.strip().lower()
    q_bn = _CITY_ALIASES.get(q, city.strip())
    items = [p for p in _places()
             if str(p.get("city", "")) == q_bn or str(p.get("district", "")) == q_bn
             or str(p.get("city", "")).lower() == q
             or str(p.get("district", "")).lower() == q]
    groups = {}
    for cat, label_en, label_bn in _CITY_GROUPS:
        entries = [{
            "id": p.get("id"), "name_bn": p.get("name_bn"), "name_en": p.get("name_en"),
            "district": p.get("district"), "city": p.get("city"),
            "lat": p.get("lat"), "lon": p.get("lon"),
            "coords_verified": bool(p.get("lat") and p.get("lon")),
        } for p in items if p.get("category") == cat]
        groups[cat] = {"label_en": label_en, "label_bn": label_bn,
                       "count": len(entries), "places": entries}
    missing = [cat for cat in _CITY_CORE_GROUPS if groups[cat]["count"] == 0]
    return ok({
        "city": city, "matched_as": q_bn, "total": len(items), "groups": groups,
        "missing_categories": missing,
        "note_bn": ("এই গাইড শুধু যাচাইকৃত ১৯২টি জায়গার তালিকা থেকে তৈরি — কোনো ঠিকানা আন্দাজে লেখা হয়নি। "
                    "বাজার/থানার ঠিকানা এই তালিকায় নেই, তাই সেগুলো এখানে দেখানো হয় না। "
                    "কাছাকাছি কাজের খবর (লাইভ) এই গাইডে নেই।"),
        "note_en": ("This guide comes only from the verified 192-place list — no address is guessed. "
                    "Bazar / police-station (thana) addresses are not in that list, so they are not shown here. "
                    "Nearby job/work news is live discovery and is not included in this guide."),
        "empty_bn": "এই শহরের কোনো যাচাইকৃত জায়গা তালিকায় নেই।" if not items else None,
        "empty_en": "No verified places for this city in the 192-place list." if not items else None,
    })


# ---------- trips ----------

def _trip_payload(body, partial=False):
    d = {}
    if not partial or body.get("name") is not None:
        d["name"] = clean_str(body.get("name"), 200, required=not partial, name="name")
    if not partial or body.get("destination") is not None:
        d["destination"] = clean_str(body.get("destination"), 200, required=not partial, name="destination")
    if body.get("place_id") is not None and body.get("place_id") != "":
        pid = clean_int(body.get("place_id"), "place_id", minimum=1)
        if _place_by_id(pid) is None:
            raise ValueError("place_id is not in the places list")
        d["place_id"] = pid
    if not partial or body.get("trip_type") is not None:
        d["trip_type"] = clean_enum(body.get("trip_type"), TRIP_TYPES, name="trip_type", default="leisure")
    if body.get("start_date") not in (None, ""):
        d["start_date"] = clean_date(body.get("start_date"), "start_date")
    if body.get("end_date") not in (None, ""):
        d["end_date"] = clean_date(body.get("end_date"), "end_date")
    if d.get("start_date") and d.get("end_date") and d["end_date"] < d["start_date"]:
        raise ValueError("end_date must be on or after start_date")
    if body.get("notes") is not None:
        d["notes"] = clean_str(body.get("notes"), 2000, name="notes")
    if body.get("budget_estimate") not in (None, ""):
        d["budget_estimate"] = clean_float(body.get("budget_estimate"), "budget_estimate", minimum=0, maximum=100000000)
    if body.get("travellers") is not None:
        d["travellers"] = clean_int(body.get("travellers"), "travellers", minimum=1, maximum=100)
    return d


def _trip_with_packing(conn, trip):
    d = dict(trip)
    d["packing_total"] = conn.execute(
        "SELECT COUNT(*) FROM travel_checklists WHERE user_id=? AND trip_id=?",
        (trip["user_id"], trip["id"])).fetchone()[0]
    d["packing_done"] = conn.execute(
        "SELECT COUNT(*) FROM travel_checklists WHERE user_id=? AND trip_id=? AND done=1",
        (trip["user_id"], trip["id"])).fetchone()[0]
    d["budget_status"] = _trip_budget(conn, d)
    return d


TRIP_EXPENSE_CATS = ["food", "transport", "stay", "ticket", "shopping", "other"]


def _trip_budget(conn, trip):
    """ID 160: computed budget status from the trip's own daily-spend log.
    Alert fires when spend reaches 80% of the budget the user entered.
    No budget -> no alert, no percentage (never guessed)."""
    spent = conn.execute(
        "SELECT COALESCE(SUM(amount),0) FROM travel_trip_expenses "
        "WHERE user_id=? AND trip_id=?", (trip["user_id"], trip["id"])).fetchone()[0]
    spent = round(float(spent or 0), 2)
    budget = trip["budget_estimate"]
    out = {"budget": budget, "spent": spent, "remaining": None,
           "pct_spent": None, "alert_80": False,
           "alert_message_en": None, "alert_message_bn": None}
    if budget:
        out["remaining"] = round(budget - spent, 2)
        out["pct_spent"] = round(spent / budget * 100, 1) if budget > 0 else None
        if spent >= 0.8 * budget:
            out["alert_80"] = True
            out["alert_message_en"] = (
                "You have spent %.1f%% of this trip's budget (%.0f of %.0f). "
                "Only %.0f left." % (out["pct_spent"], spent, budget, out["remaining"]))
            out["alert_message_bn"] = (
                "এই ভ্রমণের বাজেটের %.1f%% খরচ হয়ে গেছে (%.0f টাকার মধ্যে %.0f টাকা)। "
                "বাকি আছে মাত্র %.0f টাকা।" % (out["pct_spent"], budget, spent, out["remaining"]))
    return out


def list_trip_expenses(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "travel_trips", tid, user["id"])
        rows = conn.execute(
            "SELECT * FROM travel_trip_expenses WHERE user_id=? AND trip_id=? "
            "ORDER BY spend_date ASC, id ASC", (user["id"], tid)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def add_trip_expense(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    title = clean_str(body.get("title"), 200, required=True, name="title")
    amount = clean_float(body.get("amount"), "amount", minimum=0, maximum=100000000)
    spend_date = body.get("spend_date")
    spend_date = clean_date(spend_date, "spend_date") if spend_date not in (None, "") \
        else date.today().isoformat()
    category = clean_enum(body.get("category"), TRIP_EXPENSE_CATS, name="category", default="other")
    note = clean_str(body.get("note"), 1000, name="note")
    conn = db.get_conn()
    try:
        trip = own_row(conn, "travel_trips", tid, user["id"])
        cur = conn.execute(
            "INSERT INTO travel_trip_expenses (user_id, trip_id, spend_date, title, category, amount, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], tid, spend_date, title, category, amount, note))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_trip_expenses WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"expense": dict(row), "budget_status": _trip_budget(conn, trip)}, status=201)
    finally:
        conn.close()


def delete_trip_expense(h, user, body, query, params):
    eid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "travel_trip_expenses", eid, user["id"])
        conn.execute("DELETE FROM travel_trip_expenses WHERE id=? AND user_id=?",
                     (eid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def trip_budget(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        trip = own_row(conn, "travel_trips", tid, user["id"])
        return ok({"trip_id": tid, "trip": trip["name"],
                   "budget_status": _trip_budget(conn, trip),
                   "note_en": "Computed from the trip's own daily-spend log only.",
                   "note_bn": "শুধু এই ভ্রমণের দৈনিক খরচের লগ থেকে হিসাব করা।"})
    finally:
        conn.close()


def list_trips(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM travel_trips WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": [_trip_with_packing(conn, r) for r in rows],
                   "note_en": "Budget figures are estimates you entered — not quoted prices.",
                   "note_bn": "বাজেটের অঙ্ক আপনার দেওয়া অনুমান — উদ্ধৃত মূল্য নয়।"})
    finally:
        conn.close()


def create_trip(h, user, body, query, params):
    d = _trip_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO travel_trips (user_id, name, destination, place_id, trip_type, start_date, end_date, notes, budget_estimate, travellers) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], d["name"], d["destination"], d.get("place_id"), d.get("trip_type", "leisure"),
             d.get("start_date"), d.get("end_date"), d.get("notes", ""),
             d.get("budget_estimate"), d.get("travellers", 1)))
        conn.execute("INSERT INTO audit_log (user_id, action, detail) VALUES (?, ?, ?)",
                     (user["id"], "travel_trip_create", d["name"][:200]))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_trips WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"trip": dict(row)}, status=201)
    finally:
        conn.close()


def get_trip(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "travel_trips", tid, user["id"])
        return ok({"trip": _trip_with_packing(conn, row)})
    finally:
        conn.close()


def update_trip(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    d = _trip_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "travel_trips", tid, user["id"])
        sets = ", ".join("%s=?" % k for k in d)
        conn.execute("UPDATE travel_trips SET %s WHERE id=? AND user_id=?" % sets,
                     tuple(d.values()) + (tid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_trips WHERE id=?", (tid,)).fetchone()
        return ok({"trip": dict(row)})
    finally:
        conn.close()


def delete_trip(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "travel_trips", tid, user["id"])
        conn.execute("DELETE FROM travel_checklists WHERE trip_id=? AND user_id=?", (tid, user["id"]))
        conn.execute("DELETE FROM travel_trip_expenses WHERE trip_id=? AND user_id=?", (tid, user["id"]))
        conn.execute("DELETE FROM travel_trips WHERE id=? AND user_id=?", (tid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def _valid_due_at(value):
    """YYYY-MM-DD, YYYY-MM-DD HH:MM or YYYY-MM-DD HH:MM:SS (same rule as
    the v1 reminder endpoint in server.py). None when invalid."""
    if not isinstance(value, str):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return _dt2.strptime(value.strip(), fmt)
        except ValueError:
            continue
    return None


def _malformed_due_at(value):
    """Heuristic for trip reminders: reject only values that look like a
    broken date — they contain a date separator (- or /) but no digit at
    all (any Unicode digit), e.g. "not-a-date". Natural-language due
    dates ("tomorrow 8am", "in 2 days", "আগামীকাল সকাল ৮টা") and full
    ISO timestamps are stored verbatim."""
    if not value:
        return False
    if ("-" in value or "/" in value) and not any(ch.isdigit() for ch in value):
        return True
    return False


def trip_remind(h, user, body, query, params):
    """Create a v1 reminder linked to a trip (departure / check-in alert, IDs 158-159)."""
    tid = clean_int(params["id"], "id", minimum=1)
    title = clean_str(body.get("title"), 200, required=True, name="title")
    due_at = clean_str(body.get("due_at"), 100, name="due_at")
    if due_at and _malformed_due_at(due_at):
        raise ValueError("due_at looks like a malformed date")
    conn = db.get_conn()
    try:
        trip = own_row(conn, "travel_trips", tid, user["id"])
        cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                           (user["id"], title, due_at or None))
        audit_action(conn, user["id"], "travel_trip_remind", trip["name"][:200])
        conn.commit()
        row = conn.execute("SELECT * FROM reminders WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"reminder": dict(row)}, status=201)
    finally:
        conn.close()


# ---------- packing / visa checklists ----------

def list_packing(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    kind = (query.get("kind", [""])[0] or "").strip()
    conn = db.get_conn()
    try:
        own_row(conn, "travel_trips", tid, user["id"])
        sql = "SELECT * FROM travel_checklists WHERE user_id=? AND trip_id=? "
        args = [user["id"], tid]
        if kind:
            sql += "AND kind=? "
            args.append(clean_enum(kind, CHECK_KINDS, name="kind"))
        rows = conn.execute(sql + "ORDER BY id ASC", args).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def add_packing(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    item = clean_str(body.get("item"), 200, required=True, name="item")
    kind = clean_enum(body.get("kind"), CHECK_KINDS, name="kind", default="packing")
    conn = db.get_conn()
    try:
        own_row(conn, "travel_trips", tid, user["id"])
        cur = conn.execute("INSERT INTO travel_checklists (user_id, trip_id, kind, item) VALUES (?, ?, ?, ?)",
                           (user["id"], tid, kind, item))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_checklists WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def update_packing(h, user, body, query, params):
    pid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "travel_checklists", pid, user["id"])
        updates = {}
        if body.get("done") is not None:
            updates["done"] = 1 if body.get("done") in (1, True, "1", "true") else 0
        if body.get("item") is not None:
            updates["item"] = clean_str(body.get("item"), 200, required=True, name="item")
        if body.get("kind") is not None:
            updates["kind"] = clean_enum(body.get("kind"), CHECK_KINDS, name="kind")
        if not updates:
            raise ValueError("nothing to update")
        sets = ", ".join("%s=?" % k for k in updates)
        conn.execute("UPDATE travel_checklists SET %s WHERE id=? AND user_id=?" % sets,
                     tuple(updates.values()) + (pid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_checklists WHERE id=?", (pid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_packing(h, user, body, query, params):
    pid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "travel_checklists", pid, user["id"])
        conn.execute("DELETE FROM travel_checklists WHERE id=? AND user_id=?", (pid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- timetables (user-entered only) ----------

_TIME_RE = re.compile(r"^\d{2}:\d{2}$")


def _timetable_payload(body, partial=False):
    d = {}
    if not partial or body.get("route") is not None:
        d["route"] = clean_str(body.get("route"), 200, required=not partial, name="route")
    if not partial or body.get("transport") is not None:
        d["transport"] = clean_enum(body.get("transport"), TRANSPORTS, name="transport", default="bus")
    if not partial or body.get("departure_time") is not None:
        d["departure_time"] = clean_hhmm(body.get("departure_time"),
                                         name="departure_time", required=not partial)
    if body.get("arrival_time") not in (None, ""):
        d["arrival_time"] = clean_hhmm(body.get("arrival_time"), name="arrival_time")
    if body.get("days") is not None:
        d["days"] = clean_str(body.get("days"), 100, name="days")
    if body.get("note") is not None:
        d["note"] = clean_str(body.get("note"), 1000, name="note")
    return d


def list_timetables(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM travel_timetables WHERE user_id=? ORDER BY departure_time LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows),
                   "book_official": TICKET_BOOK_LINKS,
                   "note_en": "Times are entered by you — this app has no live timetable feed and never invents one. Buy bus/train tickets on the official sites above.",
                   "note_bn": "সময়গুলো আপনার দেওয়া — এই অ্যাপে লাইভ সময়সূচি নেই। বাস/ট্রেনের টিকিট উপরের অফিসিয়াল সাইটে কিনুন।"})
    finally:
        conn.close()


def create_timetable(h, user, body, query, params):
    d = _timetable_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO travel_timetables (user_id, route, transport, departure_time, arrival_time, days, note) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], d["route"], d.get("transport", "bus"), d["departure_time"],
             d.get("arrival_time"), d.get("days", ""), d.get("note", "")))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_timetables WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"timetable": dict(row)}, status=201)
    finally:
        conn.close()


def get_timetable(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        return ok({"timetable": own_row(conn, "travel_timetables", tid, user["id"])})
    finally:
        conn.close()


def update_timetable(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    d = _timetable_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "travel_timetables", tid, user["id"])
        sets = ", ".join("%s=?" % k for k in d)
        conn.execute("UPDATE travel_timetables SET %s WHERE id=? AND user_id=?" % sets,
                     tuple(d.values()) + (tid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_timetables WHERE id=?", (tid,)).fetchone()
        return ok({"timetable": dict(row)})
    finally:
        conn.close()


def delete_timetable(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "travel_timetables", tid, user["id"])
        conn.execute("DELETE FROM travel_timetables WHERE id=? AND user_id=?", (tid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- fare estimator (user rates, computed, labelled estimate) ----------

def list_fares(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM travel_fares WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_en": "Estimates only — computed from YOUR distance and rate. Check the real fare before travelling.",
                   "note_bn": "শুধু অনুমান — আপনার দেওয়া দূরত্ব ও রেট থেকে হিসাব করা।"})
    finally:
        conn.close()


def create_fare(h, user, body, query, params):
    route = clean_str(body.get("route"), 200, required=True, name="route")
    mode = clean_enum(body.get("mode"), TRANSPORTS, name="mode", default="bus")
    dist = clean_float(body.get("distance_km"), "distance_km", minimum=0, maximum=100000)
    rate = clean_float(body.get("rate_per_km"), "rate_per_km", minimum=0, maximum=100000)
    travellers = clean_int(body.get("travellers"), "travellers", minimum=1, maximum=100, default=1)
    note = clean_str(body.get("note"), 1000, name="note")
    total = round(dist * rate, 2)
    per = round(total / travellers, 2)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO travel_fares (user_id, route, mode, distance_km, rate_per_km, total_estimate, travellers, per_person_estimate, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], route, mode, dist, rate, total, travellers, per, note))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_fares WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"fare": dict(row), "estimate": True}, status=201)
    finally:
        conn.close()


def get_fare(h, user, body, query, params):
    fid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        return ok({"fare": own_row(conn, "travel_fares", fid, user["id"])})
    finally:
        conn.close()


def delete_fare(h, user, body, query, params):
    fid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "travel_fares", fid, user["id"])
        conn.execute("DELETE FROM travel_fares WHERE id=? AND user_id=?", (fid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- travel documents ----------

def _doc_payload(body, partial=False):
    d = {}
    if not partial or body.get("doc_type") is not None:
        d["doc_type"] = clean_enum(body.get("doc_type"), DOC_TYPES, name="doc_type", default="passport")
    if not partial or body.get("holder_name") is not None:
        d["holder_name"] = clean_str(body.get("holder_name"), 200, required=not partial, name="holder_name")
    if body.get("expiry_date") not in (None, ""):
        d["expiry_date"] = clean_date(body.get("expiry_date"), "expiry_date")
    if body.get("note") is not None:
        d["note"] = clean_str(body.get("note"), 1000, name="note")
    return d


def _doc_with_days(row):
    d = dict(row)
    d["days_to_expiry"] = None
    if d.get("expiry_date"):
        try:
            d["days_to_expiry"] = (date.fromisoformat(d["expiry_date"]) - date.today()).days
        except ValueError:
            pass
    return d


def list_documents(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM travel_documents WHERE user_id=? ORDER BY expiry_date LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": [_doc_with_days(r) for r in rows]})
    finally:
        conn.close()


def create_document(h, user, body, query, params):
    d = _doc_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO travel_documents (user_id, doc_type, holder_name, expiry_date, note) VALUES (?, ?, ?, ?, ?)",
            (user["id"], d.get("doc_type", "passport"), d["holder_name"], d.get("expiry_date"), d.get("note", "")))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_documents WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"document": _doc_with_days(row)}, status=201)
    finally:
        conn.close()


def get_document(h, user, body, query, params):
    did = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        return ok({"document": _doc_with_days(own_row(conn, "travel_documents", did, user["id"]))})
    finally:
        conn.close()


def update_document(h, user, body, query, params):
    did = clean_int(params["id"], "id", minimum=1)
    d = _doc_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "travel_documents", did, user["id"])
        sets = ", ".join("%s=?" % k for k in d)
        conn.execute("UPDATE travel_documents SET %s WHERE id=? AND user_id=?" % sets,
                     tuple(d.values()) + (did, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_documents WHERE id=?", (did,)).fetchone()
        return ok({"document": _doc_with_days(row)})
    finally:
        conn.close()


def delete_document(h, user, body, query, params):
    did = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "travel_documents", did, user["id"])
        conn.execute("DELETE FROM travel_documents WHERE id=? AND user_id=?", (did, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- monthly transport expense (from real v1 expenses) ----------

def transport_summary(h, user, body, query, params):
    month = (query.get("month", [""])[0] or "").strip() or date.today().strftime("%Y-%m")
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", month):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        cats = ("transport", "travel", "fuel", "commute", "bus", "train", "rickshaw", "taxi")
        ph = ",".join("?" * len(cats))
        rows = conn.execute(
            "SELECT category, COUNT(*) n, COALESCE(SUM(amount),0) total FROM expenses "
            "WHERE user_id=? AND strftime('%%Y-%%m', created_at)=? AND category IN (%s) GROUP BY category" % ph,
            (user["id"], month) + cats).fetchall()
        total30 = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE user_id=? AND category IN (%s) "
            "AND created_at >= date('now','-30 days')" % ph,
            (user["id"],) + cats).fetchone()[0]
        return ok({"month": month, "by_category": row_dicts(rows),
                   "total_month": sum(r["total"] for r in rows),
                   "total_30d": total30,
                   "note_en": "From your own expense entries only — no fares are guessed.",
                   "note_bn": "শুধু আপনার নিজের খরচের এন্ট্রি থেকে।"})
    finally:
        conn.close()


# ---------- AI intents ----------

AI_INTENTS = [
    {"name": "travel_trip_create", "bn": ["ভ্রমণ পরিকল্পনা", "ট্রিপ পরিকল্পনা", "ভ্রমণের পরিকল্পনা"],
     "en": ["plan a trip", "plan my trip", "trip to"], "fn": "ai_trip_create"},
    {"name": "travel_document_add", "bn": ["পাসপোর্টের মেয়াদ", "পাসপোর্ট"],
     "en": ["passport expiry", "passport expires"], "fn": "ai_document_add"},
]


def _extract_destination(message):
    low = message.lower()
    m = re.search(r"(?:trip to|travel to|visit)\s+([a-z' ]+?)(?:\s+on|\s+in\s+\d|\s*$)", low)
    if m:
        return m.group(1).strip().title()
    m = re.search(r"(?:ভ্রমণ|ট্রিপ)\s+(?:করতে চাই\s+)?(.+?)(?:\s+যেতে|\s*$)", message)
    if m and m.group(1).strip():
        return m.group(1).strip()
    return None


def ai_trip_create(conn, user_id, message, lang):
    dest = _extract_destination(message)
    if not dest:
        return None
    bn = lang == "bn"
    name = "Trip to %s" % dest if not bn else "%s ভ্রমণ" % dest
    summary = ("Trip '%s' — destination %s. Approve to save it; add dates and budget on the Travel page."
               % (name, dest) if not bn else
               "ভ্রমণ '%s' — গন্তব্য %s। সংরক্ষণ করতে অনুমোদন করুন; তারিখ ও বাজেট ভ্রমণ পাতায় যোগ করুন।" % (name, dest))
    return {"intent": "travel_trip_create",
            "reply": summary, "sources": [],
            "preview": {"kind": "travel_trip_create", "summary": summary,
                        "payload": {"name": name, "destination": dest, "trip_type": "leisure"}}}


def ai_document_add(conn, user_id, message, lang):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    if not m:
        return None
    bn = lang == "bn"
    summary = ("Save a passport expiring %s? Approve to save it."
               % m.group(1) if not bn else
               "%s তারিখে মেয়াদ শেষ হওয়া পাসপোর্ট সংরক্ষণ করবো? অনুমোদন করলে সংরক্ষণ হবে।" % m.group(1))
    return {"intent": "travel_document_add",
            "reply": summary, "sources": [],
            "preview": {"kind": "travel_document_create", "summary": summary,
                        "payload": {"doc_type": "passport", "holder_name": "", "expiry_date": m.group(1)}}}


PREVIEW_EXECUTORS = {}


def execute_trip_create(conn, user, payload):
    name = clean_str(payload.get("name"), 200, required=True, name="name")
    dest = clean_str(payload.get("destination"), 200, required=True, name="destination")
    cur = conn.execute(
        "INSERT INTO travel_trips (user_id, name, destination, trip_type) VALUES (?, ?, ?, ?)",
        (user["id"], name, dest, clean_enum(payload.get("trip_type"), TRIP_TYPES,
                                             name="trip_type", default="leisure")))
    row = conn.execute("SELECT * FROM travel_trips WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"trip": dict(row)}


def execute_document_create(conn, user, payload):
    doc_type = clean_enum(payload.get("doc_type"), DOC_TYPES, name="doc_type", default="passport")
    holder = clean_str(payload.get("holder_name"), 200, name="holder_name")
    expiry = clean_date(payload.get("expiry_date"), "expiry_date")
    cur = conn.execute(
        "INSERT INTO travel_documents (user_id, doc_type, holder_name, expiry_date) VALUES (?, ?, ?, ?)",
        (user["id"], doc_type, holder, expiry))
    row = conn.execute("SELECT * FROM travel_documents WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"document": dict(row)}


PREVIEW_EXECUTORS = {
    "travel_trip_create": execute_trip_create,
    "travel_document_create": execute_document_create,
}

# ================= v3 additions =================
# Generic CRUD factory (same pattern as v2, compact): every new table is
# user-scoped, parameterised, ownership-checked via own_row. All prices /
# rates / times are user-entered unless a view says "estimate" / "computed".
from modules._common import schedule_job as _v3_schedule_job
from modules._common import SCHEDULER_JOBS_DDL as _V3_JOBS_DDL
import re as _re2
from datetime import datetime as _dt2, date as _date2, timedelta as _td2


def _v3_field(body, name, spec, partial=False):
    raw = body.get(name)
    req = spec.endswith("*")
    base = spec[:-1] if req else spec
    if raw is None:
        if req and not partial:
            raise ValueError("%s is required" % name)
        if base.startswith("enum:") and not partial:
            # Missing optional enum -> documented default, not None.
            return base[5:].split("|")[0], True
        return None, False
    if raw == "":
        if req and not partial:
            raise ValueError("%s is required" % name)
        if base in ("str", "text"):
            # Explicitly sent "" echoes as "", not None.
            return "", True
        if base.startswith("enum:"):
            # Empty optional enum -> documented default.
            return base[5:].split("|")[0], True
        return None, False
    if base == "str":
        return clean_str(raw, 200, name=name, required=req), True
    if base == "text":
        return clean_str(raw, 5000, name=name, required=req), True
    if base == "int":
        return clean_int(raw, name, minimum=-100000000, maximum=100000000), True
    if base == "posint":
        return clean_int(raw, name, minimum=0, maximum=100000000), True
    if base == "posint1":
        return clean_int(raw, name, minimum=1, maximum=100000000), True
    if base == "float":
        return clean_float(raw, name, minimum=-100000000, maximum=100000000), True
    if base == "posfloat":
        return clean_float(raw, name, minimum=0, maximum=100000000), True
    if base == "posfloat1":
        return clean_float(raw, name, minimum=1, maximum=100000000), True
    if base == "date":
        return clean_date(raw, name), True
    if base == "bool":
        return (1 if raw in (1, True, "1", "true") else 0), True
    if base.startswith("enum:"):
        opts = base[5:].split("|")
        return clean_enum(raw, opts, name=name, default=opts[0]), True
    raise ValueError("bad spec %s" % spec)


def _v3_payload(body, spec, partial=False):
    d = {}
    for name, sp in spec.items():
        v, present = _v3_field(body, name, sp, partial=partial)
        if present:
            d[name] = v
    return d


def _v3_list(table, view=None, parent=None, order="id DESC"):
    def fn(h, user, body, query, params):
        limit, offset = page_params(query)
        conn = db.get_conn()
        try:
            args = [user["id"]]
            sql = "SELECT * FROM %s WHERE user_id=?" % table
            if parent:
                ptable, pcol = parent
                prow = own_row(conn, ptable, clean_int(params["id"], "id", minimum=1), user["id"])
                sql += " AND %s=?" % pcol
                args.append(prow["id"])
            rows = conn.execute(sql + " ORDER BY %s LIMIT ? OFFSET ?" % order,
                                args + [limit, offset]).fetchall()
            items = [dict(r) for r in rows]
            if view:
                items = [view(conn, user["id"], it) for it in items]
            return ok({"items": items})
        finally:
            conn.close()
    return fn


def _v3_create(table, spec, key, parent=None, view=None):
    def fn(h, user, body, query, params):
        d = _v3_payload(body, spec)
        conn = db.get_conn()
        try:
            if parent:
                ptable, pcol = parent
                prow = own_row(conn, ptable, clean_int(params["id"], "id", minimum=1), user["id"])
                d[pcol] = prow["id"]
            cols = list(d.keys())
            cur = conn.execute(
                "INSERT INTO %s (user_id%s) VALUES (?%s)" % (
                    table, "".join(", " + c for c in cols),
                    "".join(", ?" for _ in cols)),
                (user["id"],) + tuple(d[c] for c in cols))
            conn.commit()
            row = conn.execute("SELECT * FROM %s WHERE id=?" % table, (cur.lastrowid,)).fetchone()
            out = dict(row)
            if view:
                out = view(conn, user["id"], out)
            return ok({key: out}, status=201)
        finally:
            conn.close()
    return fn


def _v3_get(table, key, view=None):
    def fn(h, user, body, query, params):
        rid = clean_int(params["id"], "id", minimum=1)
        conn = db.get_conn()
        try:
            row = own_row(conn, table, rid, user["id"])
            if view:
                row = view(conn, user["id"], row)
            return ok({key: row})
        finally:
            conn.close()
    return fn


def _v3_update(table, spec, key, view=None):
    def fn(h, user, body, query, params):
        rid = clean_int(params["id"], "id", minimum=1)
        d = _v3_payload(body, spec, partial=True)
        if not d:
            raise ValueError("nothing to update")
        conn = db.get_conn()
        try:
            own_row(conn, table, rid, user["id"])
            sets = ", ".join("%s=?" % k for k in d)
            conn.execute("UPDATE %s SET %s WHERE id=? AND user_id=?" % (table, sets),
                         tuple(d.values()) + (rid, user["id"]))
            conn.commit()
            row = conn.execute("SELECT * FROM %s WHERE id=?" % table, (rid,)).fetchone()
            if view:
                row = view(conn, user["id"], dict(row))
            return ok({key: dict(row)})
        finally:
            conn.close()
    return fn


def _v3_delete(table):
    def fn(h, user, body, query, params):
        rid = clean_int(params["id"], "id", minimum=1)
        conn = db.get_conn()
        try:
            own_row(conn, table, rid, user["id"])
            conn.execute("DELETE FROM %s WHERE id=? AND user_id=?" % table, (rid, user["id"]))
            conn.commit()
            return ok({"deleted": True})
        finally:
            conn.close()
    return fn


def _v3_days_left(dstr):
    if not dstr:
        return None
    try:
        return (_date2.fromisoformat(dstr) - _date2.today()).days
    except ValueError:
        return None


_RUNAT_RE = _re2.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")


def _v3_clean_run_at(body):
    s = clean_str(body.get("run_at"), 19, required=True, name="run_at")
    if not _RUNAT_RE.match(s):
        raise ValueError("run_at must be YYYY-MM-DD HH:MM:SS")
    _dt2.strptime(s, "%Y-%m-%d %H:%M:%S")
    return s


def _v3_schedule_for(h, user, body, kind, payload):
    run_at = _v3_clean_run_at(body)
    repeat = clean_enum(body.get("repeat"), ["once", "daily", "weekly"], name="repeat", default="once")
    conn = db.get_conn()
    try:
        jid = _v3_schedule_job(conn, user["id"], kind, payload, run_at, repeat)
        audit_action(conn, user["id"], "schedule_" + kind, str(jid))
        conn.commit()
        row = conn.execute("SELECT * FROM scheduler_jobs WHERE id=?", (jid,)).fetchone()
        return ok({"job": dict(row)}, status=201)
    finally:
        conn.close()


def _v3_list_jobs(prefix):
    def fn(h, user, body, query, params):
        conn = db.get_conn()
        try:
            conn.execute(_V3_JOBS_DDL)
            rows = conn.execute(
                "SELECT * FROM scheduler_jobs WHERE user_id=? AND kind LIKE ? ORDER BY run_at ASC",
                (user["id"], prefix + "%")).fetchall()
            return ok({"items": row_dicts(rows)})
        finally:
            conn.close()
    return fn


def _v3_reminder(conn, user, payload, title):
    uid = user["id"] if isinstance(user, dict) else user
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (uid, title, payload.get("due_at") or payload.get("run_at")))
    conn.commit()
    return {"reminder_created": True, "title": title}


TABLES += [
    """CREATE TABLE IF NOT EXISTS travel_flight_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        route TEXT,
        depart_date TEXT,
        return_date TEXT,
        travellers INTEGER,
        budget REAL,
        airline_pref TEXT,
        stops_pref TEXT,
        baggage_note TEXT,
        status TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_flight_options (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        draft_id INTEGER,
        airline TEXT,
        price REAL,
        departure_time TEXT,
        arrival_time TEXT,
        stops INTEGER,
        baggage TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_hotel_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        city TEXT,
        checkin TEXT,
        checkout TEXT,
        guests INTEGER,
        room_type TEXT,
        budget REAL,
        amenities TEXT,
        status TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_hotel_options (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        draft_id INTEGER,
        hotel TEXT,
        nightly_rate REAL,
        rating REAL,
        amenities TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_vehicles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT,
        vehicle_type TEXT,
        fuel_type TEXT,
        purchase_date TEXT,
        last_service_date TEXT,
        odometer_km REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_fuel_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        vehicle_id INTEGER,
        log_date TEXT,
        litres REAL,
        km_driven REAL,
        cost REAL,
        station TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        vehicle_id INTEGER,
        service_type TEXT,
        last_done TEXT,
        next_due TEXT,
        odometer_due_km REAL,
        cost REAL,
        centre TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_licences (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        holder_name TEXT,
        licence_class TEXT,
        expiry_date TEXT,
        renewal_fee_estimate REAL,
        checklist_note TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_insurance_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        destination TEXT,
        days INTEGER,
        travellers INTEGER,
        ages TEXT,
        coverage TEXT,
        premium_estimate REAL,
        insurer TEXT,
        status TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_currency_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        from_cur TEXT,
        to_cur TEXT,
        rate REAL,
        source TEXT,
        fee REAL,
        recorded_on TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_sim_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        country TEXT,
        provider TEXT,
        plan_type TEXT,
        data_gb REAL,
        validity_days INTEGER,
        price REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_offline_packs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        trip_id INTEGER NOT NULL,
        pack TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_price_watches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT,
        route_or_hotel TEXT,
        target_price REAL,
        current_price REAL,
        last_checked TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_group_trips (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT,
        trip_id INTEGER,
        proposed_dates TEXT,
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_group_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        group_id INTEGER,
        member_name TEXT,
        budget REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_group_votes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        group_id INTEGER,
        member_name TEXT,
        choice TEXT,
        vote TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS travel_group_costs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        group_id INTEGER,
        description TEXT,
        amount REAL,
        paid_by TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]


# ---------- v3 computed views ----------
def _hotel_option_view(conn, uid, d):
    d = dict(d)
    d["nights"] = None; d["total_estimate"] = None
    row = conn.execute("SELECT checkin, checkout FROM travel_hotel_drafts WHERE id=? AND user_id=?",
                       (d.get("draft_id"), uid)).fetchone()
    if row and row["checkin"] and row["checkout"]:
        try:
            n = (_date2.fromisoformat(row["checkout"]) - _date2.fromisoformat(row["checkin"])).days
            if n > 0 and d.get("nightly_rate") is not None:
                d["nights"] = n
                d["total_estimate"] = round(n * d["nightly_rate"], 2)
        except ValueError:
            pass
    return d


def _fuel_view(conn, uid, d):
    d = dict(d)
    if d.get("litres") and d.get("km_driven"):
        d["km_per_litre"] = round(d["km_driven"] / d["litres"], 2)
        d["cost_per_km"] = round(d["cost"] / d["km_driven"], 2) if d.get("cost") else None
    else:
        d["km_per_litre"] = None; d["cost_per_km"] = None
    return d


def _service_view(conn, uid, d):
    d = dict(d)
    d["days_to_due"] = _v3_days_left(d.get("next_due"))
    d["overdue"] = d["days_to_due"] is not None and d["days_to_due"] < 0
    return d


def _licence_view(conn, uid, d):
    d = dict(d)
    d["days_to_expiry"] = _v3_days_left(d.get("expiry_date"))
    d["renewal_checklist"] = [
        "BRTA renewal form + old licence / বিআরটিএ ফরম + পুরনো লাইসেন্স",
        "Medical certificate (if required) / মেডিকেল সার্টিফিকেট (প্রযোজ্য হলে)",
        "NID copy / এনআইডির কপি",
        "Renewal fee — amount is user-entered, never assumed / নবায়ন ফি — আপনার দেওয়া অঙ্কই ধরা হয়",
    ]
    return d


def _watch_view(conn, uid, d):
    d = dict(d)
    d["deal_alert"] = bool(d.get("target_price") is not None and d.get("current_price") is not None
                           and d["current_price"] <= d["target_price"])
    return d


# ---------- weather (Open-Meteo, free, no key) ----------
def travel_weather(h, user, body, query, params):
    lat_s = (query.get("lat", [""])[0] or "").strip()
    lon_s = (query.get("lon", [""])[0] or "").strip()
    try:
        lat = float(lat_s); lon = float(lon_s)
    except (TypeError, ValueError):
        raise ValueError("lat and lon are required (numbers)")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("lat/lon out of range")
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m&timezone=auto"
           % (lat, lon))
    try:
        data = _http_get_json(url)
    except Exception:
        return err("No internet connection — live weather needs internet (Open-Meteo). / ইন্টারনেট নেই।", 503)
    return ok({"current": data.get("current"), "source": "Open-Meteo (free, no key)",
               "note_en": "Current weather only — no forecast is invented.",
               "note_bn": "শুধু বর্তমান আবহাওয়া — কোনো পূর্বাভাস বানানো হয় না।"})


# ---------- currency converter (user-entered rates only) ----------
def currency_convert(h, user, body, query, params):
    frm = clean_str(query.get("from", [""])[0] if query.get("from") else "", 10, required=True, name="from")
    to = clean_str(query.get("to", [""])[0] if query.get("to") else "", 10, required=True, name="to")
    amount = clean_float(query.get("amount", ["1"])[0] if query.get("amount") else "1", "amount", minimum=0)
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM travel_currency_rates WHERE user_id=? AND from_cur=? COLLATE NOCASE AND to_cur=? COLLATE NOCASE "
            "ORDER BY COALESCE(recorded_on, date(created_at)) DESC, id DESC LIMIT 1",
            (user["id"], frm.upper(), to.upper())).fetchone()
        if row is None:
            return err("No rate for %s->%s saved yet — add your own rate first (bank / exchange / card). "
                       "Live rates are not fetched. / এই জোড়ার হার এখনো সংরক্ষিত নেই।" % (frm.upper(), to.upper()), 404)
        rate = row["rate"]; fee = row["fee"] or 0
        return ok({"from": frm.upper(), "to": to.upper(), "amount": amount, "rate": rate,
                   "rate_source": row["source"], "recorded_on": row["recorded_on"],
                   "converted": round(amount * rate, 2), "fee": fee,
                   "you_receive_estimate": round(amount * rate - fee, 2),
                   "note_en": "Rate is the one YOU entered — not a live market rate. Estimate only.",
                   "note_bn": "হার আপনার দেওয়া — লাইভ বাজারের হার নয়। শুধু অনুমান।"})
    finally:
        conn.close()


# ---------- price-watch check (user enters the new price) ----------
def check_price_watch(h, user, body, query, params):
    wid = clean_int(params["id"], "id", minimum=1)
    price = clean_float(body.get("current_price"), "current_price", minimum=0, maximum=100000000)
    conn = db.get_conn()
    try:
        row = own_row(conn, "travel_price_watches", wid, user["id"])
        conn.execute("UPDATE travel_price_watches SET current_price=?, last_checked=date('now') WHERE id=? AND user_id=?",
                     (price, wid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM travel_price_watches WHERE id=?", (wid,)).fetchone()
        return ok({"watch": _watch_view(conn, user["id"], dict(row)),
                   "note_en": "You entered this price — the app never fetches live fares.",
                   "note_bn": "এই দাম আপনি দিয়েছেন — অ্যাপ লাইভ ভাড়া আনে না।"})
    finally:
        conn.close()


# ---------- audit additions: 158 leave-by, 168 FX compare, 173 offline pack ----------

def _resolve_latlon(params, key):
    """lat/lon from `<key>_lat`+`<key>_lon` or `<key>_place_id` (verified coords only)."""
    pid = params.get(key + "_place_id")
    if pid not in (None, ""):
        p = _place_by_id(clean_int(pid, key + "_place_id", minimum=1))
        if not p or not p.get("lat") or not p.get("lon"):
            raise ValueError("%s_place_id has no verified coordinates — pass %s_lat/%s_lon instead" % (key, key, key))
        return float(p["lat"]), float(p["lon"]), p.get("name_en") or p.get("name_bn") or ""
    lat, lon = params.get(key + "_lat"), params.get(key + "_lon")
    if lat in (None, "") or lon in (None, ""):
        raise ValueError("%s_lat and %s_lon (or %s_place_id) are required" % (key, key, key))
    try:
        la, lo = float(lat), float(lon)
    except (TypeError, ValueError):
        raise ValueError("%s_lat/%s_lon must be numbers" % (key, key))
    if not (-90 <= la <= 90 and -180 <= lo <= 180):
        raise ValueError("%s_lat/%s_lon out of range" % (key, key))
    return la, lo, ""


def _osrm_route(from_lat, from_lon, to_lat, to_lon, steps=False):
    """Free OSRM demo server (no key). Returns {duration_min, distance_km, steps?} or None."""
    url = ("https://router.project-osrm.org/route/v1/driving/%s,%s;%s,%s?overview=false%s"
           % (from_lon, from_lat, to_lon, to_lat, "&steps=true" if steps else ""))
    try:
        data = _http_get_json(url, timeout=6)
    except Exception:
        return None
    routes = data.get("routes") or []
    if not routes:
        return None
    r = routes[0]
    out = {"duration_min": round(r.get("duration", 0) / 60.0, 1),
           "distance_km": round(r.get("distance", 0) / 1000.0, 2)}
    if steps:
        steps_out = []
        for leg in r.get("legs") or []:
            for s in leg.get("steps") or []:
                man = s.get("maneuver") or {}
                steps_out.append({
                    "instruction": ("%s %s" % (man.get("type", ""), man.get("modifier", ""))).strip(),
                    "road": s.get("name") or "",
                    "distance_km": round(s.get("distance", 0) / 1000.0, 2),
                    "duration_min": round(s.get("duration", 0) / 60.0, 1)})
        out["steps"] = steps_out
    return out


def _rain_probability(lat, lon, when_dt):
    """Open-Meteo hourly precipitation probability at the given hour (free, no key). None if unknown."""
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&hourly=precipitation_probability&forecast_days=3&timezone=auto" % (lat, lon))
    try:
        data = _http_get_json(url, timeout=6)
    except Exception:
        return None
    hourly = data.get("hourly") or {}
    times = hourly.get("time") or []
    probs = hourly.get("precipitation_probability") or []
    want = when_dt.strftime("%Y-%m-%dT%H:00")
    for t, p in zip(times, probs):
        if t == want:
            return p
    return None


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _leave_by_calc(params):
    """Shared by the 158 preview and schedule endpoints. params: flat dict of query+body."""
    event_s = clean_str(params.get("event_time"), 20, required=True, name="event_time")
    try:
        event_dt = datetime.strptime(event_s, "%Y-%m-%d %H:%M")
    except ValueError:
        raise ValueError("event_time must be 'YYYY-MM-DD HH:MM'")
    buffer_min = clean_int(params.get("buffer_min"), "buffer_min", minimum=0, maximum=240, default=30)
    from_lat, from_lon, from_name = _resolve_latlon(params, "from")
    to_lat, to_lon, to_name = _resolve_latlon(params, "to")
    route = _osrm_route(from_lat, from_lon, to_lat, to_lon)
    travel_min = travel_source = None
    if route is not None:
        travel_min = route["duration_min"]
        travel_source = "OSRM routing (free, no key)"
    else:
        fb = params.get("travel_minutes")
        if fb not in (None, ""):
            travel_min = clean_int(fb, "travel_minutes", minimum=0, maximum=600)
            travel_source = "your travel_minutes (OSRM unreachable)"
        else:
            raise ValueError("OSRM routing is unreachable right now — pass travel_minutes (your own estimate) instead")
    rain = _rain_probability(to_lat, to_lon, event_dt)
    rain_extra = 15 if (rain is not None and rain >= 50) else 0
    leave_by = event_dt - timedelta(minutes=travel_min + buffer_min + rain_extra)
    return {"event_time": event_dt.strftime("%Y-%m-%d %H:%M"),
            "from": {"lat": from_lat, "lon": from_lon, "place": from_name},
            "to": {"lat": to_lat, "lon": to_lon, "place": to_name},
            "travel_minutes": travel_min, "travel_source": travel_source,
            "distance_km": route["distance_km"] if route else None,
            "buffer_minutes": buffer_min,
            "rain_probability_pct": rain,
            "rain_extra_minutes": rain_extra,
            "leave_by": leave_by.strftime("%Y-%m-%d %H:%M"),
            "note_en": "No live traffic data — OSRM gives the usual driving time, not today's jam. Rain adds 15 min only when the forecast chance is 50% or more.",
            "note_bn": "লাইভ জ্যামের তথ্য নেই — OSRM সাধারণ যাতায়াতের সময় দেয়, আজকের জ্যাম নয়। বৃষ্টির সম্ভাবনা ৫০% বা বেশি হলে ১৫ মিনিট বাড়তি ধরা হয়।",
            "_leave_by_dt": leave_by}


def _flat_params(query, body):
    merged = {}
    for k, v in (query or {}).items():
        merged[k] = v[0] if isinstance(v, list) else v
    merged.update(body or {})
    return merged


def leave_by(h, user, body, query, params):
    """Feature 158 (preview): when to leave for an event, from OSRM
    driving time + Open-Meteo rain chance + your buffer. No live jam,
    no ride is called — the answer is a preview alert."""
    calc = _leave_by_calc(_flat_params(query, body))
    calc.pop("_leave_by_dt", None)
    return ok(calc)


def leave_by_schedule(h, user, body, query, params):
    """Feature 158 (approval): schedule the leave-by reminder. The
    reminder itself is the calendar's leave_now_reminder action."""
    merged = _flat_params(query, body)
    title = clean_str(merged.get("title"), 200, name="title") or "Leave for your event"
    calc = _leave_by_calc(merged)
    leave_dt = calc.pop("_leave_by_dt")
    run = leave_dt - timedelta(hours=6)  # Dhaka -> UTC
    if run <= datetime.utcnow():
        raise ValueError("leave time has already passed")
    repeat = clean_enum((merged.get("repeat") or "once"), ("once", "daily", "weekly"),
                      name="repeat", default="once")
    conn = db.get_conn()
    try:
        jid = schedule_job(conn, user["id"], "leave_now_reminder",
                           {"title": title, "leave_by": leave_dt.strftime("%H:%M")},
                           run.strftime("%Y-%m-%d %H:%M:%S"), repeat)
        conn.commit()
    finally:
        conn.close()
    calc["job_id"] = jid
    calc["run_at_utc"] = run.strftime("%Y-%m-%d %H:%M:%S")
    return ok(calc, status=201)


def currency_rates_compare(h, user, body, query, params):
    """Feature 168: compare YOUR saved rates for one pair across bank /
    exchange / card (latest per source), fees included, best highlighted.
    Rates are never fetched — only the ones you entered."""
    frm = clean_str((query.get("from") or [""])[0], 10, required=True, name="from").upper()
    to = clean_str((query.get("to") or [""])[0], 10, required=True, name="to").upper()
    amount = clean_float((query.get("amount") or ["1"])[0], "amount", minimum=0, default=1)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM travel_currency_rates WHERE user_id=? AND from_cur=? COLLATE NOCASE AND to_cur=? COLLATE NOCASE"
            " ORDER BY COALESCE(recorded_on, date(created_at)) DESC, id DESC",
            (user["id"], frm, to)).fetchall()
        if not rows:
            return err("No rate for %s->%s saved yet — add your own rates first (bank / exchange / card). "
                       "Live rates are not fetched." % (frm, to), 404)
        per_source = {}
        for r in rows:
            per_source.setdefault(r["source"] or "other", r)
        options = []
        for source, r in per_source.items():
            receive = round(amount * r["rate"] - (r["fee"] or 0), 2)
            options.append({"source": source, "rate": r["rate"], "fee": r["fee"] or 0,
                            "recorded_on": r["recorded_on"],
                            "converted": round(amount * r["rate"], 2),
                            "you_receive": receive})
        options.sort(key=lambda o: o["you_receive"], reverse=True)
        return ok({"from": frm, "to": to, "amount": amount, "options": options,
                   "best": options[0],
                   "note_en": "Rates are only the ones you entered — not live market rates. 'You receive' is the estimate after the fee you entered.",
                   "note_bn": "হার শুধু আপনার দেওয়া — লাইভ বাজারের হার নয়।"})
    finally:
        conn.close()


def build_offline_pack(h, user, body, query, params):
    """Feature 173: build a trip's offline pack and save it on this
    device — OSRM route steps, places within 30 km, the app's verified
    emergency numbers, your packing checklist, a weather snapshot.
    Nothing here needs internet once saved."""
    tid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        trip = own_row(conn, "travel_trips", tid, user["id"])
        checklists = conn.execute(
            "SELECT item, done FROM travel_checklists WHERE user_id=? AND trip_id=? ORDER BY id",
            (user["id"], tid)).fetchall()
    finally:
        conn.close()
    dest_lat = dest_lon = None
    dest_name = trip["destination"]
    if trip.get("place_id"):
        p = _place_by_id(trip["place_id"])
        if p and p.get("lat") and p.get("lon"):
            dest_lat, dest_lon = float(p["lat"]), float(p["lon"])
            dest_name = p.get("name_en") or dest_name
    origin = None
    if body.get("origin_lat") or body.get("origin_place_id"):
        o_lat, o_lon, o_name = _resolve_latlon(body, "origin")
        origin = {"lat": o_lat, "lon": o_lon, "place": o_name}
    route = None
    if origin and dest_lat is not None:
        route = _osrm_route(origin["lat"], origin["lon"], dest_lat, dest_lon, steps=True)
    nearby = []
    if dest_lat is not None:
        for p in _places():
            if not p.get("lat") or not p.get("lon"):
                continue
            d = _haversine_km(dest_lat, dest_lon, float(p["lat"]), float(p["lon"]))
            if d <= 30:
                nearby.append({"name": p.get("name_en") or p.get("name_bn"),
                               "category": p.get("category"), "distance_km": round(d, 1)})
        nearby.sort(key=lambda x: x["distance_km"])
        nearby = nearby[:10]
    numbers = []
    try:
        nums = db.load_json_data("numbers.json").get("numbers") or []
        numbers = [{"name": n.get("name_en") or n.get("name_bn"), "number": n.get("number"),
                    "category": n.get("category")} for n in nums if n.get("number")]
    except Exception:
        numbers = [{"name": "National Emergency Service", "number": "999", "category": "emergency"}]
    weather = None
    if dest_lat is not None:
        try:
            w = _http_get_json(
                "https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
                "&current=temperature_2m,weather_code,wind_speed_10m&timezone=auto"
                % (dest_lat, dest_lon), timeout=6)
            weather = w.get("current")
        except Exception:
            weather = None
    pack = {"trip": {"name": trip["name"], "destination": dest_name,
                     "start_date": trip.get("start_date"), "end_date": trip.get("end_date"),
                     "budget_estimate": trip.get("budget_estimate"),
                     "travellers": trip.get("travellers")},
            "origin": origin, "route": route,
            "nearby_places_km30": nearby,
            "emergency_numbers": numbers,
            "packing_checklist": [{"item": c["item"], "done": bool(c["done"])} for c in checklists],
            "weather_snapshot": weather,
            "saved_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S") + "Z",
            "note_en": "Saved on this device — open it without internet. Route steps are OSRM's usual route, not live traffic; numbers are the app's verified list.",
            "note_bn": "এই ডিভাইসে সংরক্ষিত — ইন্টারনেট ছাড়াই খুলতে পারবেন।"}
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO travel_offline_packs (user_id, trip_id, pack) VALUES (?, ?, ?)",
            (user["id"], tid, json.dumps(pack, ensure_ascii=False)))
        conn.commit()
        pack["pack_id"] = cur.lastrowid
    finally:
        conn.close()
    return ok({"pack": pack}, status=201)


def get_offline_pack(h, user, body, query, params):
    """Feature 173: fetch the latest saved offline pack for a trip."""
    tid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "travel_trips", tid, user["id"])
        row = conn.execute(
            "SELECT * FROM travel_offline_packs WHERE user_id=? AND trip_id=?"
            " ORDER BY id DESC LIMIT 1", (user["id"], tid)).fetchone()
        if row is None:
            return err("No offline pack saved for this trip yet.", 404)
        return ok({"pack": json.loads(row["pack"]), "pack_id": row["id"],
                   "saved_at": row["created_at"]})
    finally:
        conn.close()


# ---------- group-trip cost split ----------
def group_split(h, user, body, query, params):
    gid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "travel_group_trips", gid, user["id"])
        members = conn.execute("SELECT * FROM travel_group_members WHERE user_id=? AND group_id=?",
                               (user["id"], gid)).fetchall()
        costs = conn.execute("SELECT * FROM travel_group_costs WHERE user_id=? AND group_id=?",
                             (user["id"], gid)).fetchall()
        total = sum(c["amount"] or 0 for c in costs)
        n = len(members) or 1
        per = round(total / n, 2) if members else 0
        paid = {}
        for c in costs:
            paid[c["paid_by"] or ""] = paid.get(c["paid_by"] or "", 0) + (c["amount"] or 0)
        return ok({"group_id": gid, "total": round(total, 2), "members": len(members),
                   "per_person": per, "paid_by": paid,
                   "note_en": "Split is total ÷ members, from costs you entered.",
                   "note_bn": "ভাগ = মোট খরচ ÷ সদস্য, আপনার দেওয়া খরচ থেকে।"})
    finally:
        conn.close()


# ---------- fuel monthly summary (from your logs) ----------
def fuel_summary(h, user, body, query, params):
    month = (query.get("month", [""])[0] or "").strip() or _date2.today().strftime("%Y-%m")
    if not _re2.match(r"^\d{4}-(0[1-9]|1[0-2])$", month):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT vehicle_id, COUNT(*) n, COALESCE(SUM(litres),0) litres, COALESCE(SUM(km_driven),0) km, "
            "COALESCE(SUM(cost),0) cost FROM travel_fuel_logs WHERE user_id=? AND strftime('%Y-%m', COALESCE(log_date, date(created_at)))=? GROUP BY vehicle_id",
            (user["id"], month)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["km_per_litre"] = round(d["km"] / d["litres"], 2) if d["litres"] else None
            d["cost_per_km"] = round(d["cost"] / d["km"], 2) if d["km"] else None
            out.append(d)
        return ok({"month": month, "by_vehicle": out,
                   "note_en": "From fuel logs you entered only.",
                   "note_bn": "শুধু আপনার দেওয়া জ্বালানির লগ থেকে।"})
    finally:
        conn.close()


# ---------- scheduler endpoints ----------
def trip_schedule_reminder(h, user, body, query, params):
    tid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        trip = own_row(conn, "travel_trips", tid, user["id"])
    finally:
        conn.close()
    title = clean_str(body.get("title"), 200, name="title") or ("Trip: %s" % trip["name"])
    payload = {"trip_id": tid, "title": title, "due_at": body.get("run_at")}
    return _v3_schedule_for(h, user, body, "travel_trip_reminder", payload)


def price_watch_schedule(h, user, body, query, params):
    wid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        watch = own_row(conn, "travel_price_watches", wid, user["id"])
    finally:
        conn.close()
    payload = {"watch_id": wid, "title": "Check price: %s (target ৳%s)" % (watch["route_or_hotel"], watch["target_price"])}
    return _v3_schedule_for(h, user, body, "travel_price_check_reminder", payload)


def list_scheduled_jobs(h, user, body, query, params):
    """Travel scheduled jobs: kind travel_* plus the leave-by reminder job
    (kind leave_now_reminder, dispatched by the calendar scheduler)."""
    conn = db.get_conn()
    try:
        conn.execute(_V3_JOBS_DDL)
        rows = conn.execute(
            "SELECT * FROM scheduler_jobs WHERE user_id=? "
            "AND (kind LIKE 'travel_%' OR kind='leave_now_reminder') ORDER BY run_at ASC",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def _exec_trip_reminder(conn, user, payload):
    return _v3_reminder(conn, user, payload, payload.get("title") or "Trip reminder")


def _exec_price_check(conn, user, payload):
    return _v3_reminder(conn, user, payload,
                        payload.get("title") or "Price-check reminder (enter the new price yourself)")


SCHEDULED_ACTIONS = {
    "travel_trip_reminder": _exec_trip_reminder,
    "travel_price_check_reminder": _exec_price_check,
}

# ---------- v3 AI intents + previews ----------
AI_INTENTS += [
    {"name": "travel_flight_draft", "bn": ["ফ্লাইটের খসড়া", "ফ্লাইট খুঁজে", "বিমানের টিকিটের খসড়া"],
     "en": ["flight draft", "find a flight", "flight search"], "fn": "ai_flight_draft"},
    {"name": "travel_hotel_draft", "bn": ["হোটেলের খসড়া", "হোটেল খুঁজে"],
     "en": ["hotel draft", "find a hotel", "hotel search"], "fn": "ai_hotel_draft"},
    {"name": "travel_price_watch", "bn": ["দাম কমলে জানিও", "ভাড়া কমলে"],
     "en": ["watch this price", "price drop", "price drop alert", "alert me when the price drops"], "fn": "ai_price_watch"},
]


def ai_flight_draft(conn, user_id, message, lang):
    low = message.lower()
    if "flight draft" not in low and "ফ্লাইটের খসড়া" not in message and "find a flight" not in low:
        return None
    m = _re2.search(r"(?:to|টু)\s+([A-Za-z' ]+)", message)
    route = m.group(1).strip().title() if m else ""
    bn = lang == "bn"
    summary = ("Flight draft%s — no booking, no payment. Approve to save the draft; add real options yourself."
               % (" to %s" % route if route else "") if not bn else
               "ফ্লাইটের খসড়া%s — বুকিং বা পেমেন্ট নয়। অনুমোদন করলে খসড়া সংরক্ষণ হবে; আসল অপশন নিজে যোগ করুন।"
               % (" (%s)" % route if route else ""))
    return {"intent": "travel_flight_draft", "reply": summary, "sources": [],
            "preview": {"kind": "travel_flight_draft_create", "summary": summary,
                        "payload": {"route": route or "Dhaka — ?", "status": "draft"}}}


def ai_hotel_draft(conn, user_id, message, lang):
    low = message.lower()
    if "hotel draft" not in low and "হোটেলের খসড়া" not in message and "find a hotel" not in low:
        return None
    m = _re2.search(r"(?:in|at|এ)\s+([A-Za-z' ]+)", message)
    city = m.group(1).strip().title() if m else ""
    bn = lang == "bn"
    summary = ("Hotel draft%s — no booking, no payment. Approve to save it."
               % (" in %s" % city if city else "") if not bn else
               "হোটেলের খসড়া%s — বুকিং বা পেমেন্ট নয়। অনুমোদন করলে সংরক্ষণ হবে।"
               % (" (%s)" % city if city else ""))
    return {"intent": "travel_hotel_draft", "reply": summary, "sources": [],
            "preview": {"kind": "travel_hotel_draft_create", "summary": summary,
                        "payload": {"city": city or "Cox's Bazar", "status": "draft"}}}


def ai_price_watch(conn, user_id, message, lang):
    low = message.lower()
    if "price drop" not in low and "watch this price" not in low and "দাম কমলে" not in message:
        return None
    m = _re2.search(r"(\d+(?:\.\d+)?)\s*(?:৳|taka|tk|টাকা)", message)
    target = float(m.group(1)) if m else None
    bn = lang == "bn"
    summary = ("Watch a price and remind you to check it yourself%s. The app never fetches live fares."
               % (" (target ৳%s)" % target if target else "") if not bn else
               "দাম নজরে রেখে নিজে যাচাইয়ের রিমাইন্ডার দেবো%s। অ্যাপ লাইভ ভাড়া আনে না।"
               % (" (লক্ষ্য ৳%s)" % target if target else ""))
    return {"intent": "travel_price_watch", "reply": summary, "sources": [],
            "preview": {"kind": "travel_price_watch_create", "summary": summary,
                        "payload": {"kind": "flight", "route_or_hotel": "route?", "target_price": target}}}


def _exec_flight_draft(conn, user, payload):
    route = clean_str(payload.get("route"), 200, required=True, name="route")
    cur = conn.execute("INSERT INTO travel_flight_drafts (user_id, route, status) VALUES (?, ?, 'draft')",
                       (user["id"], route))
    row = conn.execute("SELECT * FROM travel_flight_drafts WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"flight_draft": dict(row)}


def _exec_hotel_draft(conn, user, payload):
    city = clean_str(payload.get("city"), 200, required=True, name="city")
    cur = conn.execute("INSERT INTO travel_hotel_drafts (user_id, city, status) VALUES (?, ?, 'draft')",
                       (user["id"], city))
    row = conn.execute("SELECT * FROM travel_hotel_drafts WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"hotel_draft": dict(row)}


def _exec_insurance_draft(conn, user, payload):
    dest = clean_str(payload.get("destination"), 200, required=True, name="destination")
    cur = conn.execute("INSERT INTO travel_insurance_drafts (user_id, destination, status) VALUES (?, ?, 'draft')",
                       (user["id"], dest))
    row = conn.execute("SELECT * FROM travel_insurance_drafts WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"insurance_draft": dict(row)}


def _exec_group_trip(conn, user, payload):
    name = clean_str(payload.get("name"), 200, required=True, name="name")
    cur = conn.execute("INSERT INTO travel_group_trips (user_id, name) VALUES (?, ?)", (user["id"], name))
    row = conn.execute("SELECT * FROM travel_group_trips WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"group_trip": dict(row)}


def _exec_price_watch(conn, user, payload):
    route = clean_str(payload.get("route_or_hotel"), 200, required=True, name="route_or_hotel")
    target = clean_float(payload.get("target_price"), "target_price", minimum=0, maximum=100000000) if payload.get("target_price") not in (None, "") else None
    if target is None:
        raise ValueError("target_price is required")
    cur = conn.execute("INSERT INTO travel_price_watches (user_id, kind, route_or_hotel, target_price) VALUES (?, ?, ?, ?)",
                       (user["id"], clean_enum(payload.get("kind"), ["flight", "hotel"], name="kind", default="flight"), route, target))
    row = conn.execute("SELECT * FROM travel_price_watches WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"price_watch": dict(row)}


PREVIEW_EXECUTORS.update({
    "travel_flight_draft_create": _exec_flight_draft,
    "travel_hotel_draft_create": _exec_hotel_draft,
    "travel_insurance_draft_create": _exec_insurance_draft,
    "travel_group_trip_create": _exec_group_trip,
    "travel_price_watch_create": _exec_price_watch,
})

# Honest handoffs for the live halves this app cannot do itself (features
# 152/153/157): no live inventory search or booking exists locally, so the
# list responses point the user to the official booking sites instead of
# ever faking a fare, seat or confirmation. URLs verified 2026-12-01
# (Biman/ShareTrip/GoZayaan/Shohoz/Bangladesh Railway e-ticket).
FLIGHT_BOOK_LINKS = [
    {"name_en": "Biman Bangladesh Airlines (official)", "name_bn": "বিমান বাংলাদেশ এয়ারলাইনস (অফিসিয়াল)",
     "url": "https://www.biman-airlines.com/"},
    {"name_en": "US-Bangla Airlines (official)", "name_bn": "ইউএস-বাংলা এয়ারলাইনস (অফিসিয়াল)",
     "url": "https://www.us-banglaairlines.com"},
    {"name_en": "ShareTrip (flights + hotels)", "name_bn": "শেয়ারট্রিপ (ফ্লাইট + হোটেল)",
     "url": "https://sharetrip.net/"},
    {"name_en": "GoZayaan (flights + hotels)", "name_bn": "গোজায়ান (ফ্লাইট + হোটেল)",
     "url": "https://gozayaan.com/"},
]
HOTEL_BOOK_LINKS = [
    {"name_en": "ShareTrip (hotels)", "name_bn": "শেয়ারট্রিপ (হোটেল)",
     "url": "https://sharetrip.net/"},
    {"name_en": "GoZayaan (hotels)", "name_bn": "গোজায়ান (হোটেল)",
     "url": "https://gozayaan.com/"},
    {"name_en": "Booking.com (hotels)", "name_bn": "বুকিং.কম (হোটেল)",
     "url": "https://www.booking.com/"},
]
TICKET_BOOK_LINKS = [
    {"name_en": "Shohoz (bus tickets)", "name_bn": "সহজ (বাসের টিকিট)",
     "url": "https://www.shohoz.com/"},
    {"name_en": "Bangladesh Railway e-ticket (official train tickets)", "name_bn": "বাংলাদেশ রেলওয়ে ই-টিকিট (অফিসিয়াল ট্রেনের টিকিট)",
     "url": "https://eticket.railway.gov.bd"},
]


def list_flight_draft(h, user, body, query, params):
    status, payload = _v3_list("travel_flight_drafts", view=None)(h, user, body, query, params)
    payload["book_official"] = FLIGHT_BOOK_LINKS
    payload["note_en"] = "Draft only — the app never searches live fares or books a ticket. Book on the airline's own site or an OTA above."
    payload["note_bn"] = "শুধু খসড়া — অ্যাপ লাইভ ভাড়া খোঁজে না বা টিকিট কাটে না। উপরের অফিসিয়াল সাইটে গিয়ে বুক করুন।"
    return status, payload

create_flight_draft = _v3_create("travel_flight_drafts", {'route': 'str*', 'depart_date': 'date', 'return_date': 'date', 'travellers': 'posint', 'budget': 'posfloat', 'airline_pref': 'str', 'stops_pref': 'enum:direct|one_stop|any', 'baggage_note': 'text', 'status': 'enum:draft|approved|booked_manually'}, "flight_draft", view=None)
get_flight_draft = _v3_get("travel_flight_drafts", "flight_draft", view=None)
update_flight_draft = _v3_update("travel_flight_drafts", {'route': 'str*', 'depart_date': 'date', 'return_date': 'date', 'travellers': 'posint', 'budget': 'posfloat', 'airline_pref': 'str', 'stops_pref': 'enum:direct|one_stop|any', 'baggage_note': 'text', 'status': 'enum:draft|approved|booked_manually'}, "flight_draft", view=None)
delete_flight_draft = _v3_delete("travel_flight_drafts")

list_flight_option = _v3_list("travel_flight_options", view=None, parent=('travel_flight_drafts', 'draft_id'))
create_flight_option = _v3_create("travel_flight_options", {'airline': 'str*', 'price': 'posfloat*', 'departure_time': 'str', 'arrival_time': 'str', 'stops': 'posint', 'baggage': 'str', 'note': 'text'}, "flight_option", parent=('travel_flight_drafts', 'draft_id'), view=None)
get_flight_option = _v3_get("travel_flight_options", "flight_option", view=None)
update_flight_option = _v3_update("travel_flight_options", {'airline': 'str*', 'price': 'posfloat*', 'departure_time': 'str', 'arrival_time': 'str', 'stops': 'posint', 'baggage': 'str', 'note': 'text'}, "flight_option", view=None)
delete_flight_option = _v3_delete("travel_flight_options")

def list_hotel_draft(h, user, body, query, params):
    status, payload = _v3_list("travel_hotel_drafts", view=None)(h, user, body, query, params)
    payload["book_official"] = HOTEL_BOOK_LINKS
    payload["note_en"] = "Draft only — the app never searches live rooms or books a hotel. Book on one of the sites above."
    payload["note_bn"] = "শুধু খসড়া — অ্যাপ লাইভ রুম খোঁজে না বা হোটেল বুক করে না। উপরের সাইটে গিয়ে বুক করুন।"
    return status, payload

create_hotel_draft = _v3_create("travel_hotel_drafts", {'city': 'str*', 'checkin': 'date', 'checkout': 'date', 'guests': 'posint', 'room_type': 'enum:standard|family|couple|dorm|other', 'budget': 'posfloat', 'amenities': 'text', 'status': 'enum:draft|approved|booked_manually'}, "hotel_draft", view=None)
get_hotel_draft = _v3_get("travel_hotel_drafts", "hotel_draft", view=None)
update_hotel_draft = _v3_update("travel_hotel_drafts", {'city': 'str*', 'checkin': 'date', 'checkout': 'date', 'guests': 'posint', 'room_type': 'enum:standard|family|couple|dorm|other', 'budget': 'posfloat', 'amenities': 'text', 'status': 'enum:draft|approved|booked_manually'}, "hotel_draft", view=None)
delete_hotel_draft = _v3_delete("travel_hotel_drafts")

list_hotel_option = _v3_list("travel_hotel_options", view=_hotel_option_view, parent=('travel_hotel_drafts', 'draft_id'))
create_hotel_option = _v3_create("travel_hotel_options", {'hotel': 'str*', 'nightly_rate': 'posfloat*', 'rating': 'float', 'amenities': 'text', 'note': 'text'}, "hotel_option", parent=('travel_hotel_drafts', 'draft_id'), view=_hotel_option_view)
get_hotel_option = _v3_get("travel_hotel_options", "hotel_option", view=_hotel_option_view)
update_hotel_option = _v3_update("travel_hotel_options", {'hotel': 'str*', 'nightly_rate': 'posfloat*', 'rating': 'float', 'amenities': 'text', 'note': 'text'}, "hotel_option", view=_hotel_option_view)
delete_hotel_option = _v3_delete("travel_hotel_options")

list_vehicle = _v3_list("travel_vehicles", view=None)
create_vehicle = _v3_create("travel_vehicles", {'name': 'str*', 'vehicle_type': 'enum:car|motorbike|bicycle|other', 'fuel_type': 'enum:petrol|octane|diesel|cng|electric|other', 'purchase_date': 'date', 'last_service_date': 'date', 'odometer_km': 'posfloat', 'note': 'text'}, "vehicle", view=None)
get_vehicle = _v3_get("travel_vehicles", "vehicle", view=None)
update_vehicle = _v3_update("travel_vehicles", {'name': 'str*', 'vehicle_type': 'enum:car|motorbike|bicycle|other', 'fuel_type': 'enum:petrol|octane|diesel|cng|electric|other', 'purchase_date': 'date', 'last_service_date': 'date', 'odometer_km': 'posfloat', 'note': 'text'}, "vehicle", view=None)
delete_vehicle = _v3_delete("travel_vehicles")

list_fuel_log = _v3_list("travel_fuel_logs", view=_fuel_view, parent=('travel_vehicles', 'vehicle_id'))
create_fuel_log = _v3_create("travel_fuel_logs", {'log_date': 'date*', 'litres': 'posfloat*', 'km_driven': 'posfloat*', 'cost': 'posfloat', 'station': 'str', 'note': 'text'}, "fuel_log", parent=('travel_vehicles', 'vehicle_id'), view=_fuel_view)
get_fuel_log = _v3_get("travel_fuel_logs", "fuel_log", view=_fuel_view)
update_fuel_log = _v3_update("travel_fuel_logs", {'log_date': 'date*', 'litres': 'posfloat*', 'km_driven': 'posfloat*', 'cost': 'posfloat', 'station': 'str', 'note': 'text'}, "fuel_log", view=_fuel_view)
delete_fuel_log = _v3_delete("travel_fuel_logs")

list_vehicle_service = _v3_list("travel_services", view=_service_view, parent=('travel_vehicles', 'vehicle_id'))
create_vehicle_service = _v3_create("travel_services", {'service_type': 'enum:engine_oil|brake|tyre|battery|fitness|tax_token|insurance|general', 'last_done': 'date', 'next_due': 'date', 'odometer_due_km': 'posfloat', 'cost': 'posfloat', 'centre': 'str', 'note': 'text'}, "vehicle_service", parent=('travel_vehicles', 'vehicle_id'), view=_service_view)
get_vehicle_service = _v3_get("travel_services", "vehicle_service", view=_service_view)
update_vehicle_service = _v3_update("travel_services", {'service_type': 'enum:engine_oil|brake|tyre|battery|fitness|tax_token|insurance|general', 'last_done': 'date', 'next_due': 'date', 'odometer_due_km': 'posfloat', 'cost': 'posfloat', 'centre': 'str', 'note': 'text'}, "vehicle_service", view=_service_view)
delete_vehicle_service = _v3_delete("travel_services")

list_licence = _v3_list("travel_licences", view=_licence_view)
create_licence = _v3_create("travel_licences", {'holder_name': 'str*', 'licence_class': 'str', 'expiry_date': 'date', 'renewal_fee_estimate': 'posfloat', 'checklist_note': 'text', 'note': 'text'}, "licence", view=_licence_view)
get_licence = _v3_get("travel_licences", "licence", view=_licence_view)
update_licence = _v3_update("travel_licences", {'holder_name': 'str*', 'licence_class': 'str', 'expiry_date': 'date', 'renewal_fee_estimate': 'posfloat', 'checklist_note': 'text', 'note': 'text'}, "licence", view=_licence_view)
delete_licence = _v3_delete("travel_licences")

list_insurance_draft = _v3_list("travel_insurance_drafts", view=None)
create_insurance_draft = _v3_create("travel_insurance_drafts", {'destination': 'str*', 'days': 'posint', 'travellers': 'posint', 'ages': 'str', 'coverage': 'text', 'premium_estimate': 'posfloat', 'insurer': 'str', 'status': 'enum:draft|approved|bought_manually', 'note': 'text'}, "insurance_draft", view=None)
get_insurance_draft = _v3_get("travel_insurance_drafts", "insurance_draft", view=None)
update_insurance_draft = _v3_update("travel_insurance_drafts", {'destination': 'str*', 'days': 'posint', 'travellers': 'posint', 'ages': 'str', 'coverage': 'text', 'premium_estimate': 'posfloat', 'insurer': 'str', 'status': 'enum:draft|approved|bought_manually', 'note': 'text'}, "insurance_draft", view=None)
delete_insurance_draft = _v3_delete("travel_insurance_drafts")

list_currency_rate = _v3_list("travel_currency_rates", view=None)
_CUR_SPEC = {'from_cur': 'str*', 'to_cur': 'str*', 'rate': 'posfloat*', 'source': 'enum:bank|exchange|card|other', 'fee': 'posfloat', 'recorded_on': 'date', 'note': 'text'}
_create_currency_rate = _v3_create("travel_currency_rates", _CUR_SPEC, "currency_rate", view=None)


def create_currency_rate(h, user, body, query, params):
    return _create_currency_rate(h, user, body, query, params)
get_currency_rate = _v3_get("travel_currency_rates", "currency_rate", view=None)
_update_currency_rate = _v3_update("travel_currency_rates", _CUR_SPEC, "currency_rate", view=None)


def update_currency_rate(h, user, body, query, params):
    return _update_currency_rate(h, user, body, query, params)
delete_currency_rate = _v3_delete("travel_currency_rates")

list_sim_plan = _v3_list("travel_sim_plans", view=None)
create_sim_plan = _v3_create("travel_sim_plans", {'country': 'str*', 'provider': 'str', 'plan_type': 'enum:roaming|local_sim|esim', 'data_gb': 'posfloat', 'validity_days': 'posint1', 'price': 'posfloat', 'note': 'text'}, "sim_plan", view=None)
get_sim_plan = _v3_get("travel_sim_plans", "sim_plan", view=None)
update_sim_plan = _v3_update("travel_sim_plans", {'country': 'str*', 'provider': 'str', 'plan_type': 'enum:roaming|local_sim|esim', 'data_gb': 'posfloat', 'validity_days': 'posint1', 'price': 'posfloat', 'note': 'text'}, "sim_plan", view=None)
delete_sim_plan = _v3_delete("travel_sim_plans")

list_price_watch = _v3_list("travel_price_watches", view=_watch_view)
create_price_watch = _v3_create("travel_price_watches", {'kind': 'enum:flight|hotel', 'route_or_hotel': 'str*', 'target_price': 'posfloat*', 'current_price': 'posfloat', 'last_checked': 'date', 'note': 'text'}, "price_watch", view=_watch_view)
get_price_watch = _v3_get("travel_price_watches", "price_watch", view=_watch_view)
update_price_watch = _v3_update("travel_price_watches", {'kind': 'enum:flight|hotel', 'route_or_hotel': 'str*', 'target_price': 'posfloat*', 'current_price': 'posfloat', 'last_checked': 'date', 'note': 'text'}, "price_watch", view=_watch_view)
delete_price_watch = _v3_delete("travel_price_watches")

list_group_trip = _v3_list("travel_group_trips", view=None)
create_group_trip = _v3_create("travel_group_trips", {'name': 'str*', 'trip_id': 'posint', 'proposed_dates': 'text', 'notes': 'text'}, "group_trip", view=None)
get_group_trip = _v3_get("travel_group_trips", "group_trip", view=None)
update_group_trip = _v3_update("travel_group_trips", {'name': 'str*', 'trip_id': 'posint', 'proposed_dates': 'text', 'notes': 'text'}, "group_trip", view=None)
delete_group_trip = _v3_delete("travel_group_trips")

list_group_member = _v3_list("travel_group_members", view=None, parent=('travel_group_trips', 'group_id'))
create_group_member = _v3_create("travel_group_members", {'member_name': 'str*', 'budget': 'posfloat', 'note': 'text'}, "group_member", parent=('travel_group_trips', 'group_id'), view=None)
get_group_member = _v3_get("travel_group_members", "group_member", view=None)
update_group_member = _v3_update("travel_group_members", {'member_name': 'str*', 'budget': 'posfloat', 'note': 'text'}, "group_member", view=None)
delete_group_member = _v3_delete("travel_group_members")

list_group_vote = _v3_list("travel_group_votes", view=None, parent=('travel_group_trips', 'group_id'))
create_group_vote = _v3_create("travel_group_votes", {'member_name': 'str*', 'choice': 'str*', 'vote': 'enum:yes|no|maybe', 'note': 'text'}, "group_vote", parent=('travel_group_trips', 'group_id'), view=None)
get_group_vote = _v3_get("travel_group_votes", "group_vote", view=None)
update_group_vote = _v3_update("travel_group_votes", {'member_name': 'str*', 'choice': 'str*', 'vote': 'enum:yes|no|maybe', 'note': 'text'}, "group_vote", view=None)
delete_group_vote = _v3_delete("travel_group_votes")

list_group_cost = _v3_list("travel_group_costs", view=None, parent=('travel_group_trips', 'group_id'))
create_group_cost = _v3_create("travel_group_costs", {'description': 'str*', 'amount': 'posfloat*', 'paid_by': 'str', 'note': 'text'}, "group_cost", parent=('travel_group_trips', 'group_id'), view=None)
get_group_cost = _v3_get("travel_group_costs", "group_cost", view=None)
update_group_cost = _v3_update("travel_group_costs", {'description': 'str*', 'amount': 'posfloat*', 'paid_by': 'str', 'note': 'text'}, "group_cost", view=None)
delete_group_cost = _v3_delete("travel_group_costs")


ROUTES += [
    ("GET", "/api/v2/travel/weather", "travel_weather"),
    ("GET", "/api/v2/travel/currency-convert", "currency_convert"),
    ("GET", "/api/v2/travel/currency-rates/compare", "currency_rates_compare"),
    ("GET", "/api/v2/travel/leave-by", "leave_by"),
    ("POST", "/api/v2/travel/leave-by/schedule", "leave_by_schedule"),
    ("POST", "/api/v2/travel/trips/{id}/offline-pack", "build_offline_pack"),
    ("GET", "/api/v2/travel/trips/{id}/offline-pack", "get_offline_pack"),
    ("POST", "/api/v2/travel/price-watches/{id}/check", "check_price_watch"),
    ("GET", "/api/v2/travel/group-trips/{id}/split", "group_split"),
    ("GET", "/api/v2/travel/fuel-summary", "fuel_summary"),
    ("POST", "/api/v2/travel/trips/{id}/schedule-reminder", "trip_schedule_reminder"),
    ("POST", "/api/v2/travel/price-watches/{id}/schedule-check", "price_watch_schedule"),
    ("GET", "/api/v2/travel/scheduled-jobs", "list_scheduled_jobs"),
    ("GET", "/api/v2/travel/flight-drafts", "list_flight_draft"),
    ("POST", "/api/v2/travel/flight-drafts", "create_flight_draft"),
    ("GET", "/api/v2/travel/flight-drafts/{id}", "get_flight_draft"),
    ("PUT", "/api/v2/travel/flight-drafts/{id}", "update_flight_draft"),
    ("DELETE", "/api/v2/travel/flight-drafts/{id}", "delete_flight_draft"),
    ("GET", "/api/v2/travel/flight-drafts/{id}/options", "list_flight_option"),
    ("POST", "/api/v2/travel/flight-drafts/{id}/options", "create_flight_option"),
    ("GET", "/api/v2/travel/flight-options/{id}", "get_flight_option"),
    ("PUT", "/api/v2/travel/flight-options/{id}", "update_flight_option"),
    ("DELETE", "/api/v2/travel/flight-options/{id}", "delete_flight_option"),
    ("GET", "/api/v2/travel/hotel-drafts", "list_hotel_draft"),
    ("POST", "/api/v2/travel/hotel-drafts", "create_hotel_draft"),
    ("GET", "/api/v2/travel/hotel-drafts/{id}", "get_hotel_draft"),
    ("PUT", "/api/v2/travel/hotel-drafts/{id}", "update_hotel_draft"),
    ("DELETE", "/api/v2/travel/hotel-drafts/{id}", "delete_hotel_draft"),
    ("GET", "/api/v2/travel/hotel-drafts/{id}/options", "list_hotel_option"),
    ("POST", "/api/v2/travel/hotel-drafts/{id}/options", "create_hotel_option"),
    ("GET", "/api/v2/travel/hotel-options/{id}", "get_hotel_option"),
    ("PUT", "/api/v2/travel/hotel-options/{id}", "update_hotel_option"),
    ("DELETE", "/api/v2/travel/hotel-options/{id}", "delete_hotel_option"),
    ("GET", "/api/v2/travel/vehicles", "list_vehicle"),
    ("POST", "/api/v2/travel/vehicles", "create_vehicle"),
    ("GET", "/api/v2/travel/vehicles/{id}", "get_vehicle"),
    ("PUT", "/api/v2/travel/vehicles/{id}", "update_vehicle"),
    ("DELETE", "/api/v2/travel/vehicles/{id}", "delete_vehicle"),
    ("GET", "/api/v2/travel/vehicles/{id}/fuel-logs", "list_fuel_log"),
    ("POST", "/api/v2/travel/vehicles/{id}/fuel-logs", "create_fuel_log"),
    ("GET", "/api/v2/travel/fuel-logs/{id}", "get_fuel_log"),
    ("PUT", "/api/v2/travel/fuel-logs/{id}", "update_fuel_log"),
    ("DELETE", "/api/v2/travel/fuel-logs/{id}", "delete_fuel_log"),
    ("GET", "/api/v2/travel/vehicles/{id}/services", "list_vehicle_service"),
    ("POST", "/api/v2/travel/vehicles/{id}/services", "create_vehicle_service"),
    ("GET", "/api/v2/travel/services/{id}", "get_vehicle_service"),
    ("PUT", "/api/v2/travel/services/{id}", "update_vehicle_service"),
    ("DELETE", "/api/v2/travel/services/{id}", "delete_vehicle_service"),
    ("GET", "/api/v2/travel/licences", "list_licence"),
    ("POST", "/api/v2/travel/licences", "create_licence"),
    ("GET", "/api/v2/travel/licences/{id}", "get_licence"),
    ("PUT", "/api/v2/travel/licences/{id}", "update_licence"),
    ("DELETE", "/api/v2/travel/licences/{id}", "delete_licence"),
    ("GET", "/api/v2/travel/insurance-drafts", "list_insurance_draft"),
    ("POST", "/api/v2/travel/insurance-drafts", "create_insurance_draft"),
    ("GET", "/api/v2/travel/insurance-drafts/{id}", "get_insurance_draft"),
    ("PUT", "/api/v2/travel/insurance-drafts/{id}", "update_insurance_draft"),
    ("DELETE", "/api/v2/travel/insurance-drafts/{id}", "delete_insurance_draft"),
    ("GET", "/api/v2/travel/currency-rates", "list_currency_rate"),
    ("POST", "/api/v2/travel/currency-rates", "create_currency_rate"),
    ("GET", "/api/v2/travel/currency-rates/{id}", "get_currency_rate"),
    ("PUT", "/api/v2/travel/currency-rates/{id}", "update_currency_rate"),
    ("DELETE", "/api/v2/travel/currency-rates/{id}", "delete_currency_rate"),
    ("GET", "/api/v2/travel/sim-plans", "list_sim_plan"),
    ("POST", "/api/v2/travel/sim-plans", "create_sim_plan"),
    ("GET", "/api/v2/travel/sim-plans/{id}", "get_sim_plan"),
    ("PUT", "/api/v2/travel/sim-plans/{id}", "update_sim_plan"),
    ("DELETE", "/api/v2/travel/sim-plans/{id}", "delete_sim_plan"),
    ("GET", "/api/v2/travel/price-watches", "list_price_watch"),
    ("POST", "/api/v2/travel/price-watches", "create_price_watch"),
    ("GET", "/api/v2/travel/price-watches/{id}", "get_price_watch"),
    ("PUT", "/api/v2/travel/price-watches/{id}", "update_price_watch"),
    ("DELETE", "/api/v2/travel/price-watches/{id}", "delete_price_watch"),
    ("GET", "/api/v2/travel/group-trips", "list_group_trip"),
    ("POST", "/api/v2/travel/group-trips", "create_group_trip"),
    ("GET", "/api/v2/travel/group-trips/{id}", "get_group_trip"),
    ("PUT", "/api/v2/travel/group-trips/{id}", "update_group_trip"),
    ("DELETE", "/api/v2/travel/group-trips/{id}", "delete_group_trip"),
    ("GET", "/api/v2/travel/group-trips/{id}/members", "list_group_member"),
    ("POST", "/api/v2/travel/group-trips/{id}/members", "create_group_member"),
    ("GET", "/api/v2/travel/group-members/{id}", "get_group_member"),
    ("PUT", "/api/v2/travel/group-members/{id}", "update_group_member"),
    ("DELETE", "/api/v2/travel/group-members/{id}", "delete_group_member"),
    ("GET", "/api/v2/travel/group-trips/{id}/votes", "list_group_vote"),
    ("POST", "/api/v2/travel/group-trips/{id}/votes", "create_group_vote"),
    ("GET", "/api/v2/travel/group-votes/{id}", "get_group_vote"),
    ("PUT", "/api/v2/travel/group-votes/{id}", "update_group_vote"),
    ("DELETE", "/api/v2/travel/group-votes/{id}", "delete_group_vote"),
    ("GET", "/api/v2/travel/group-trips/{id}/costs", "list_group_cost"),
    ("POST", "/api/v2/travel/group-trips/{id}/costs", "create_group_cost"),
    ("GET", "/api/v2/travel/group-costs/{id}", "get_group_cost"),
    ("PUT", "/api/v2/travel/group-costs/{id}", "update_group_cost"),
    ("DELETE", "/api/v2/travel/group-costs/{id}", "delete_group_cost"),
]

META["features"] = sorted(set(META.get("features", [])) | set([152, 153, 164, 165, 166, 167, 168, 169, 170, 171, 609, 627]))
