"""Premium Weather view — live animated conditions from real Open-Meteo data.

No numbered feature of its own: this is the presentation layer for the
weather the app already fetches (AI chat weather answers, 609 sea weather,
628 rain alert). It adds two read-only endpoints:

  GET /api/v2/weather/current?place=Dhaka
      current conditions + next-24h hourly temps/codes for one place
  GET /api/v2/weather/cities
      current temp + condition for four saved Bangladeshi cities

Free Open-Meteo (no key) + OpenStreetMap Nominatim only, same as the rest
of the app. Coordinates come from the verified places.json first, then a
live Nominatim lookup. NOTHING is ever invented: when Open-Meteo or
Nominatim does not answer, the endpoint returns an honest 503 and the
page shows "service not responding" — never a fake sunny scene.
"""
import json
import time as _time
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timedelta, timezone

import db
from modules._common import ok, err, clean_str

META = {
    "slug": "weather",
    "title_bn": "আবহাওয়া",
    "title_en": "Weather",
    "group_bn": "ভ্রমণ",
    "group_en": "Travel",
    "icon": "🌦",
    "features": [],
}

TABLES = []

ROUTES = [
    ("GET", "/api/v2/weather/current", "current"),
    ("GET", "/api/v2/weather/cities", "cities"),
]

UA = {"User-Agent": "PersonalLifeAIAgent/1.0 (local app; free OSM use)"}
_DHAKA_TZ = timezone(timedelta(hours=6))

# WMO weather codes -> (effect group, label_bn, label_en).
# Effect groups drive the animated scene on the frontend:
# clear / partly / cloudy / fog / drizzle / rain / snow / thunder.
WMO = {
    0: ("clear", "পরিষ্কার আকাশ", "Clear sky"),
    1: ("partly", "প্রায় পরিষ্কার", "Mainly clear"),
    2: ("partly", "আংশিক মেঘলা", "Partly cloudy"),
    3: ("cloudy", "মেঘলা", "Overcast"),
    45: ("fog", "কুয়াশা", "Foggy"),
    48: ("fog", "বরফ-কুয়াশা", "Depositing rime fog"),
    51: ("drizzle", "হালকা গুঁড়ি বৃষ্টি", "Light drizzle"),
    53: ("drizzle", "গুঁড়ি বৃষ্টি", "Moderate drizzle"),
    55: ("drizzle", "ঝিরঝিরে বৃষ্টি", "Dense drizzle"),
    56: ("drizzle", "বরফ-গুঁড়ি বৃষ্টি", "Light freezing drizzle"),
    57: ("drizzle", "বরফ-গুঁড়ি বৃষ্টি", "Dense freezing drizzle"),
    61: ("rain", "হালকা বৃষ্টি", "Slight rain"),
    63: ("rain", "বৃষ্টি", "Moderate rain"),
    65: ("rain", "ভারী বৃষ্টি", "Heavy rain"),
    66: ("rain", "বরফ-বৃষ্টি", "Light freezing rain"),
    67: ("rain", "বরফ-বৃষ্টি", "Heavy freezing rain"),
    71: ("snow", "হালকা তুষার", "Slight snow"),
    73: ("snow", "তুষারপাত", "Moderate snow"),
    75: ("snow", "ভারী তুষারপাত", "Heavy snow"),
    77: ("snow", "তুষারকণা", "Snow grains"),
    80: ("rain", "হালকা বৃষ্টির ঝাপটা", "Slight rain showers"),
    81: ("rain", "বৃষ্টির ঝাপটা", "Moderate rain showers"),
    82: ("rain", "প্রবল বৃষ্টির ঝাপটা", "Violent rain showers"),
    85: ("snow", "হালকা তুষার ঝাপটা", "Slight snow showers"),
    86: ("snow", "ভারী তুষার ঝাপটা", "Heavy snow showers"),
    95: ("thunder", "বজ্রঝড়", "Thunderstorm"),
    96: ("thunder", "শিলাসহ বজ্রঝড়", "Thunderstorm with slight hail"),
    99: ("thunder", "শিলাসহ বজ্রঝড়", "Thunderstorm with heavy hail"),
}

# Saved quick cities — all in the verified 192-place list, so their
# coordinates never need a live lookup. (name_en, name_bn)
SAVED_CITIES = [
    ("Dhaka", "ঢাকা"),
    ("Chattogram", "চট্টগ্রাম"),
    ("Cox's Bazar", "কক্সবাজার"),
    ("Sylhet", "সিলেট"),
]

# English -> Bengali names as stored in places.json (lookup only).
_CITY_ALIASES = {
    "dhaka": "ঢাকা", "chattogram": "চট্টগ্রাম", "chittagong": "চট্টগ্রাম",
    "cox's bazar": "কক্সবাজার", "cox bazar": "কক্সবাজার",
    "coxs bazar": "কক্সবাজার", "sylhet": "সিলেট", "khulna": "খুলনা",
    "rajshahi": "রাজশাহী", "barishal": "বরিশাল", "barisal": "বরিশাল",
    "rangpur": "রংপুর", "mymensingh": "ময়মনসিংহ",
    "cumilla": "কুমিল্লা", "comilla": "কুমিল্লা",
}
# Bengali -> English (first spelling wins), for city-level labels.
_CITY_ALIASES_REV = {}
for _en, _bn in _CITY_ALIASES.items():
    _CITY_ALIASES_REV.setdefault(_bn, _en.title())

_PLACES = None


def _places():
    global _PLACES
    if _PLACES is None:
        try:
            data = db.load_json_data("places.json")
            _PLACES = data.get("places", []) if isinstance(data, dict) else data
        except Exception:
            _PLACES = []
    return _PLACES


def _http_get_json(url, timeout=8):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _resolve_place(name):
    """places.json first (verified coordinates), then live Nominatim.

    Returns (lat, lon, label, source) or None. Raises ConnectionError
    when the live lookup itself fails, so the caller can answer
    honestly instead of guessing.
    """
    q = (name or "").strip()
    if not q:
        return None
    ql = q.lower()
    bn = _CITY_ALIASES.get(ql, q)
    items = _places()
    with_coords = [p for p in items if p.get("lat") and p.get("lon")]

    def _label(p):
        return "%s / %s" % (p.get("name_en") or "", p.get("name_bn") or "")

    for p in with_coords:
        if ql == str(p.get("name_en", "")).lower() or bn == str(p.get("name_bn", "")):
            return float(p["lat"]), float(p["lon"]), _label(p), "places.json (verified coordinates)"
    # 2. city / district match BEFORE generic contains: the query names a
    # city, not an institution. places.json has no entry literally named
    # "Dhaka" — without this step "Dhaka" resolved to "University of
    # Dhaka". Coordinates come from a verified entry in that city
    # (Open-Meteo is gridded, so a few km inside one city is the same
    # weather), but the label is the city itself.
    for p in with_coords:
        if bn == str(p.get("city", "")) or bn == str(p.get("district", "")):
            en_label = _CITY_ALIASES_REV.get(bn, q.title())
            return float(p["lat"]), float(p["lon"]), "%s / %s" % (en_label, bn), "places.json (verified coordinates)"
    hits = [p for p in with_coords
            if ql in str(p.get("name_en", "")).lower()
            or bn in str(p.get("name_bn", ""))]
    if hits:
        p = hits[0]
        return float(p["lat"]), float(p["lon"]), _label(p), "places.json (verified coordinates)"
    url = ("https://nominatim.openstreetmap.org/search?format=json&limit=1"
           "&accept-language=bn,en&q=" + urllib.parse.quote(name + ", Bangladesh"))
    data = None
    for _attempt in range(2):
        try:
            data = _http_get_json(url)
            break
        except Exception:
            if _attempt == 0:
                _time.sleep(1)
    if data is None:
        raise ConnectionError("nominatim")
    if not data:
        return None
    item = data[0]
    return (float(item["lat"]), float(item["lon"]),
            item.get("display_name", name), "Nominatim (OpenStreetMap)")


def _fetch_forecast(lat, lon):
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&current=temperature_2m,relative_humidity_2m,apparent_temperature,"
           "weather_code,wind_speed_10m,wind_direction_10m,precipitation,is_day,uv_index"
           "&hourly=temperature_2m,weather_code,precipitation_probability,precipitation"
           "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
           "&timezone=Asia%%2FDhaka&forecast_days=2" % (lat, lon))
    return _http_get_json(url, timeout=8)


def _condition(code):
    group, bn, en = WMO.get(code, ("partly", "আবহাওয়া", "Weather"))
    return {"code": code, "group": group, "label_bn": bn, "label_en": en}


def _next_24h(hourly):
    """Hourly rows for the next 24 hours from now (Asia/Dhaka)."""
    times = hourly.get("time", [])
    temps = hourly.get("temperature_2m", [])
    codes = hourly.get("weather_code", [])
    probs = hourly.get("precipitation_probability", [])
    amounts = hourly.get("precipitation", [])
    now = datetime.now(_DHAKA_TZ).replace(tzinfo=None)
    end = now + timedelta(hours=24)
    rows = []
    for i, t in enumerate(times):
        try:
            dt = datetime.strptime(t, "%Y-%m-%dT%H:%M")
        except (TypeError, ValueError):
            continue
        if not (now <= dt < end):
            continue
        rows.append({
            "time": t,
            "hour": dt.strftime("%H:00"),
            "temperature_c": temps[i] if i < len(temps) else None,
            "weather_code": codes[i] if i < len(codes) else None,
            "precipitation_probability_pct": probs[i] if i < len(probs) else None,
            "precipitation_mm": amounts[i] if i < len(amounts) else None,
        })
    return rows


def current(h, user, body, query, params):
    """GET /api/v2/weather/current?place=Dhaka — live conditions + 24h curve."""
    place = (query.get("place", [""])[0] if query.get("place") else "") or "Dhaka"
    place = clean_str(place, 200, name="place")
    try:
        resolved = _resolve_place(place)
    except ConnectionError:
        return err("Place lookup service (OpenStreetMap Nominatim) is not responding right now. "
                   "Please try again in a bit — I don't guess coordinates. / "
                   "জায়গা খোঁজার সেবা (Nominatim) এখন সাড়া দিচ্ছে না। একটু পরে আবার চেষ্টা করুন।",
                   503)
    if resolved is None:
        return err("Place '%s' was not found on the map. Try a city or district name. / "
                   "'%s' জায়গাটা মানচিত্রে পেলাম না। শহর বা জেলার নাম লিখে দেখুন।" % (place, place),
                   404)
    lat, lon, label, coord_source = resolved
    try:
        data = _fetch_forecast(lat, lon)
        cur = data.get("current", {})
        if cur.get("temperature_2m") is None:
            raise ValueError("empty forecast response")
    except Exception:
        return err("Weather service (Open-Meteo) is not responding right now. "
                   "Please try again in a bit — I don't guess the weather. / "
                   "আবহাওয়ার সেবা (Open-Meteo) এখন সাড়া দিচ্ছে না। "
                   "একটু পরে আবার চেষ্টা করুন। আমি আন্দাজে আবহাওয়া বলি না।", 503)
    daily = data.get("daily", {})
    hours = _next_24h(data.get("hourly", {}))
    code = cur.get("weather_code")
    cond = _condition(code if isinstance(code, int) else -1)
    return ok({
        "place": place, "resolved_as": label, "lat": lat, "lon": lon,
        "coords_source": coord_source,
        "current": {
            "time": cur.get("time"),
            "temperature_c": cur.get("temperature_2m"),
            "feels_like_c": cur.get("apparent_temperature"),
            "humidity_pct": cur.get("relative_humidity_2m"),
            "wind_speed_kmh": cur.get("wind_speed_10m"),
            "wind_direction_deg": cur.get("wind_direction_10m"),
            "precipitation_mm": cur.get("precipitation"),
            "uv_index": cur.get("uv_index"),
            "is_day": cur.get("is_day"),
            "condition": cond,
        },
        "today": {
            "max_c": (daily.get("temperature_2m_max") or [None])[0],
            "min_c": (daily.get("temperature_2m_min") or [None])[0],
            "precipitation_probability_max_pct":
                (daily.get("precipitation_probability_max") or [None])[0],
        },
        "next_24h": hours,
        "source": "Open-Meteo (free, no key) + OpenStreetMap Nominatim",
    })


def cities(h, user, body, query, params):
    """GET /api/v2/weather/cities — current temp + condition for saved cities.

    Coordinates come from places.json, so no Nominatim call is needed.
    A city whose live fetch fails is reported as unavailable, never
    filled with a guessed temperature.
    """
    out = []
    for name_en, name_bn in SAVED_CITIES:
        entry = {"name_en": name_en, "name_bn": name_bn, "available": False,
                 "temperature_c": None, "condition": None}
        try:
            resolved = _resolve_place(name_en)
            if resolved is None:
                out.append(entry)
                continue
            lat, lon, _label, coord_source = resolved
            data = _http_get_json(
                ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
                 "&current=temperature_2m,weather_code,is_day"
                 "&timezone=Asia%%2FDhaka" % (lat, lon)), timeout=6)
            cur = data.get("current", {})
            if cur.get("temperature_2m") is None:
                raise ValueError("empty")
            entry.update({
                "available": True,
                "temperature_c": cur.get("temperature_2m"),
                "is_day": cur.get("is_day"),
                "condition": _condition(cur.get("weather_code") if isinstance(cur.get("weather_code"), int) else -1),
                "coords_source": coord_source,
            })
        except Exception:
            pass  # entry stays unavailable — honest, never guessed
        out.append(entry)
    return ok({"cities": out,
               "source": "Open-Meteo (free, no key) + places.json (verified coordinates)"})
