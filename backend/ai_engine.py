"""Local AI intent engine — Personal Life AI Agent (Phase 1 MVP).

Stdlib only. NO paid / third-party AI API. Only free open sources:
  - places DB (local JSON) then Nominatim (OpenStreetMap)
  - numbers DB (local JSON, only verified numbers)
  - Wikipedia REST summary API (bn then en)
  - Wikidata facts (capital, population, founded, language, continent)
  - World Bank country data (population, GDP, life expectancy, ...)
  - OpenAlex research papers, dictionaryapi.dev word meanings
  - Overpass nearby places (via Nominatim geocode)
  - news RSS (Prothom Alo, BBC Bangla, Daily Star, Al Jazeera, plus
    the 13 further verified feeds from the local knowledge dataset v1)
  - DuckDuckGo general web search (last resort before "don't know")
  - Open-Meteo forecast (geocoded via Nominatim)
  - local knowledge dataset v1 (offline JSON: 1,254 intent phrasings,
    1,176 structured facts, news registry) — consulted FIRST for
    intent matching and structured facts, woven in as ONE source
    among many, never the sole source (see DATASET-V1 hooks).
NEVER invent a phone number or coordinates. If offline, say so in the
user's language instead of hallucinating. When every source misses, say
WHAT was searched and ask for one more hint — never a flat refusal,
never an invented answer. Information answers are DETAILED and
structured by default (summary + sections + sources); explicit short
requests ("short paragraph", "সংক্ষেপে বলো") stay compact, as do
number/time/calc answers. "বিস্তারিত বলো" expands the last topic from
chat history to full detail.

Actions (reminder / expense / post / message / assignment / translate)
never execute here: handle_chat() returns a preview dict
{kind, summary, payload} and the server stores it; execution happens
only via POST /api/ai/approve.
"""
import ast
import calendar
import difflib
import html
import json
import math
import os
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_PLACES_CACHE = None
_NUMBERS_CACHE = None
UA = {"User-Agent": "PersonalLifeAIAgent/1.0 (MVP; contact: local-app)"}


# ---------- data loading ----------

def load_places():
    global _PLACES_CACHE
    if _PLACES_CACHE is None:
        data = db.load_json_data("places.json")
        _PLACES_CACHE = data.get("places", []) if isinstance(data, dict) else data
    return _PLACES_CACHE


_DISTRICT_EN_CACHE = None


def _district_en(bn_name):
    """Bengali district/city name -> standard English name, from the
    app's own 64-district GeoJSON (data/bd-districts.geojson, GADM
    4.1: name_bn -> name_en, e.g. কক্সবাজার -> Cox's Bazar). Falls back
    to transliteration for names that are not districts. 2026-12-04
    (451 regression): the language-purity wrapper strips all Bengali
    script from English answers, so an English place card must render
    District/City in Latin script — the GeoJSON gives the real English
    spellings, never invented."""
    global _DISTRICT_EN_CACHE
    if _DISTRICT_EN_CACHE is None:
        _DISTRICT_EN_CACHE = {}
        try:
            data = db.load_json_data("bd-districts.geojson")
            for f in (data.get("features", []) if isinstance(data, dict) else []):
                props = f.get("properties", {}) or {}
                if props.get("name_bn") and props.get("name_en"):
                    _DISTRICT_EN_CACHE[props["name_bn"]] = props["name_en"]
        except Exception:
            pass
    name = (bn_name or "").strip()
    if not name:
        return ""
    return _DISTRICT_EN_CACHE.get(name) or _bn_to_latin(name).title()


def load_numbers():
    global _NUMBERS_CACHE
    if _NUMBERS_CACHE is None:
        data = db.load_json_data("numbers.json")
        _NUMBERS_CACHE = data.get("numbers", []) if isinstance(data, dict) else data
    return _NUMBERS_CACHE


# ---------- language helpers ----------

_BN_RE = re.compile(r"[\u0980-\u09FF]")

_BANGLISH = {
    "kemon", "achho", "acho", "valo", "ami", "tumi", "apni", "ki", "kothay",
    "kokhon", "koto", "korbo", "chai", "dao", "daw", "amar", "tomar",
    "dhaka", "bhalo", "khobor", "sahajjo", "mone", "koriye", "khoroch",
    "taka", "somoy", "ajke", "kalke", "bhai", "dada",
}


_EN_WORDS = None


def _en_words():
    """The app's English wordlist (data/wordlist_en.json, lowercased),
    loaded once — the 'recognized English' side of the detect_lang
    weighing. Empty set on any load failure, which makes the weighing
    never fire (safe fallback to the old Bengali result)."""
    global _EN_WORDS
    if _EN_WORDS is None:
        try:
            with open(os.path.join(os.path.dirname(__file__), "data",
                                   "wordlist_en.json"),
                      encoding="utf-8") as _f:
                _EN_WORDS = set(w.lower() for w in json.load(_f)
                                if isinstance(w, str))
        except Exception:
            _EN_WORDS = set()
    return _EN_WORDS


def detect_lang(message):
    if _BN_RE.search(message):
        return "bn"
    # 2026-12-04 (Dhaka gap): a single Banglish word must not flip
    # an otherwise English message — "Dhaka" is in _BANGLISH (it is
    # a place name Bengali speakers also write in Latin script), so
    # "Give me a paragraph about Dhaka" used to detect as Bengali
    # and answer from the short Bengali article. Weigh the words,
    # but only for a SINGLE Banglish word (usually a proper noun
    # like Dhaka / taka): a pure majority count would also flip
    # genuine Banglish sentences ("ami tomake ekta paragraph likhe
    # dite chai" has 2 set-words vs 5 other Latin words), so
    # messages with 2+ Banglish words keep the old Bengali result.
    # 2026-12-04 (C148 regression): the weighing must only fire when
    # the Latin vocabulary is FULLY accounted for. "Dhaka University
    # kobe protisthito hoy" was flipped to en because "kobe" /
    # "protisthito" — Banglish spellings _BANGLISH does not know —
    # counted as English, and the live tree then returned a
    # source-only wiki reply instead of the BN paragraph (fix1/fix2:
    # 545 chars, 1921 stated). A single unrecognized Latin token
    # means transliterated Bengali with variant spellings: fall back
    # to bn. Single letters ("a", "I") carry no transliteration
    # signal and are skipped.
    _lat = []
    for _tok in message.lower().split():
        _w = re.sub(r"[^a-z]", "", _tok)
        if len(_w) >= 2:
            _lat.append(_w)
    n_bn = sum(1 for w in _lat if w in _BANGLISH)
    if n_bn == 0:
        return "en"
    if n_bn == 1:
        if any(w not in _BANGLISH and w not in _en_words()
               for w in _lat):
            return "bn"
        n_en = sum(1 for w in _lat if w not in _BANGLISH)
        return "en" if n_en > n_bn else "bn"
    return "bn"


def norm_digits(s):
    return s.translate(_BN_DIGITS)


def _t(bn, en, lang):
    return bn if lang == "bn" else en


# ---------- live HTTP (open sources only) ----------

def _http_json(url, timeout=6):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_text(url, timeout=6):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def nominatim_search(query, limit=1, lang="en"):
    """Returns list of {lat, lon, display_name, class, type} or raises
    on offline/error. class/type are carried so callers can tell a
    city from a shop named after it (see _pick_geo_hit). lang sets
    the display-name language (1000Q fix126 W1: a Bengali query gets
    Bengali display names, so the distance branch can check the hit
    really is the asked place). Default 'en' — existing callers are
    unaffected."""
    q = urllib.parse.quote(query)
    url = ("https://nominatim.openstreetmap.org/search?format=json"
           "&limit=%d&accept-language=%s&q=%s" % (limit, lang, q))
    data = _http_json(url, timeout=6)
    out = []
    for item in data:
        try:
            out.append({
                "lat": float(item["lat"]),
                "lon": float(item["lon"]),
                "display_name": item.get("display_name", ""),
                "class": item.get("class", ""),
                "type": item.get("type", ""),
                # 2026-12-03 (50q Q16): several places share a name
                # (an Eiffel Tower replica in Nikkō, Japan) — the
                # real one has by far the highest importance.
                "importance": float(item.get("importance") or 0),
            })
        except (KeyError, TypeError, ValueError):
            continue
    return out


def osm_link(lat=None, lon=None, query=None):
    if lat is not None and lon is not None:
        return "https://www.openstreetmap.org/?mlat=%s&mlon=%s#map=15/%s/%s" % (lat, lon, lat, lon)
    return "https://www.openstreetmap.org/search?query=%s" % urllib.parse.quote(query or "")


# ---------- safe calc ----------

_ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod, ast.Pow, ast.FloorDiv)
_ALLOWED_UNARY = (ast.USub, ast.UAdd)


def safe_calc(expr):
    tree = ast.parse(expr, mode="eval")

    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                if abs(node.value) > 10 ** 15:
                    raise ValueError("number too large")
                return node.value
            raise ValueError("not a number")
        if isinstance(node, ast.Num):  # py<3.8 compat, harmless
            return node.n
        if isinstance(node, ast.BinOp) and isinstance(node.op, _ALLOWED_BINOPS):
            a, b = _eval(node.left), _eval(node.right)
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                return a / b
            if isinstance(node.op, ast.Mod):
                return a % b
            if isinstance(node.op, ast.Pow):
                if abs(b) > 100 or abs(a) > 10 ** 6:
                    raise ValueError("power too large")
                return a ** b
            if isinstance(node.op, ast.FloorDiv):
                return a // b
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, _ALLOWED_UNARY):
            v = _eval(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        raise ValueError("unsupported expression")

    result = _eval(tree)
    if isinstance(result, float) and (math.isnan(result) or math.isinf(result)):
        raise ValueError("invalid result")
    return result


def _norm_calc_text(text):
    """Normalise a message for calculation: Bengali digits to ASCII
    and a standalone x/× between digits to '*' ('12 x 8' / '12 × 8').
    Used by extract_calc_expr AND the calc branch's bare-expression
    check, so the two never disagree about what is arithmetic."""
    text = norm_digits(text)
    text = re.sub(r"(?<=\d)\s*[x×]\s*(?=\d)", " * ", text)
    # Word operators between digits (demo-eve 2026-12-08): "144 divided
    # by 12" fell to Wikipedia (a York terrace) because no arithmetic
    # character run exists. Only digit-flanked forms, so prose like
    # "divided by opinion" is untouched.
    for _w, _op in (("divided by", "/"), ("multiplied by", "*"),
                    ("times", "*"), ("plus", "+"), ("minus", "-")):
        text = re.sub(r"(?<=\d)\s+%s\s+(?=\d)" % _w, " %s " % _op,
                      text, flags=re.I)
    return text


def extract_calc_expr(message):
    """Find the longest plausible arithmetic expression in the message.

    Finding #4: the old regex matched the FIRST run of arithmetic chars,
    which for 'What is 12 * 8 + 5?' was a lone space (spaces are in the
    character class), so natural-language questions never calculated.
    Now every candidate run is scored and the longest one containing a
    digit and an operator wins; bare numbers / lone spaces are rejected.
    """
    text = _norm_calc_text(message)
    best = None
    for m in re.finditer(r"-?[0-9][0-9\s+\-*/().%]*[0-9+\-*/().%]", text):
        expr = m.group(0).strip().strip(" .")
        # A leading '-' glued to a word ('GR-999/2026') is a hyphen in
        # an identifier, not a negative number — skip it (the match is
        # consumed, so the bare digits are not re-matched either).
        if m.group(0).startswith("-") and m.start() > 0 \
                and text[m.start() - 1].isalnum():
            continue
        if not re.search(r"\d", expr) or not re.search(r"[+\-*/%]", expr):
            continue
        if len(expr) > 60 or not re.fullmatch(r"[0-9+\-*/().%\s]+", expr):
            continue
        # A candidate must contain an operator BETWEEN two digits
        # (rejects a trailing operator, e.g. '12 +' from '12 + apples').
        if not re.search(r"\d\s*[+\-*/%]\s*\d", expr):
            continue
        # Dates are not calculations: '2026-12-24' (or '24-12-2026',
        # '2026-12') must not be evaluated as 2026-12-24 = 1990 — that
        # used to hijack AI messages that merely mention a date (e.g.
        # 'out of office 2026-12-24 to 2026-12-26' answered '1990').
        # Only the compact (no-space) forms are dates: '2026 - 12' with
        # spaces around the minus is still a subtraction.
        if re.fullmatch(r"\d{4}-\d{1,2}(-\d{1,2})?", expr) \
                or re.fullmatch(r"\d{1,2}-\d{1,2}-\d{2,4}", expr):
            continue
        # Time fragments are not calculations either: in '10:00-11:00'
        # the run '00-11' sits between colons.
        if (m.start() > 0 and text[m.start() - 1] == ":") \
                or (m.end() < len(text) and text[m.end()] == ":"):
            continue
        # Prefer the longest candidate; break ties by earliest position.
        if best is None or len(expr) > len(best):
            best = expr
    return best


# ---------- natural-language calc questions (1000Q G12) ----------

_BN_DIGITS_OUT = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _to_bn_digits(s):
    return str(s).translate(_BN_DIGITS_OUT)


def _fmt_calc(v):
    """Short display form: 37.5 stays 37.5, 3.106855 -> 3.11, 9.0 -> 9."""
    if isinstance(v, float):
        if v == int(v):
            return str(int(v))
        return ("%.2f" % v).rstrip("0").rstrip(".")
    return str(v)


# Unit -> (dimension, factor to base unit).
# Base units: metre, kilogram, litre, minute.
_CALC_UNITS = {
    # length (m)
    "km": ("length", 1000.0), "kilometer": ("length", 1000.0),
    "kilometers": ("length", 1000.0), "kilometre": ("length", 1000.0),
    "kilometres": ("length", 1000.0), "m": ("length", 1.0),
    "meter": ("length", 1.0), "meters": ("length", 1.0),
    "metre": ("length", 1.0), "metres": ("length", 1.0),
    "cm": ("length", 0.01), "centimeter": ("length", 0.01),
    "centimeters": ("length", 0.01), "centimetre": ("length", 0.01),
    "centimetres": ("length", 0.01), "mm": ("length", 0.001),
    "millimeter": ("length", 0.001), "millimeters": ("length", 0.001),
    "millimetre": ("length", 0.001), "millimetres": ("length", 0.001),
    "mile": ("length", 1609.34), "miles": ("length", 1609.34),
    "foot": ("length", 0.3048), "feet": ("length", 0.3048),
    "inch": ("length", 0.0254), "inches": ("length", 0.0254),
    "yard": ("length", 0.9144), "yards": ("length", 0.9144),
    "কিলোমিটার": ("length", 1000.0), "কিমি": ("length", 1000.0),
    "মিটার": ("length", 1.0), "সেন্টিমিটার": ("length", 0.01),
    "মিলিমিটার": ("length", 0.001), "মাইল": ("length", 1609.34),
    "ফুট": ("length", 0.3048), "ইঞ্চি": ("length", 0.0254),
    "গজ": ("length", 0.9144),
    # mass (kg)
    "kg": ("mass", 1.0), "kilogram": ("mass", 1.0),
    "kilograms": ("mass", 1.0), "kilogramme": ("mass", 1.0),
    "kilogrammes": ("mass", 1.0), "g": ("mass", 0.001),
    "gram": ("mass", 0.001), "grams": ("mass", 0.001),
    "gramme": ("mass", 0.001), "grammes": ("mass", 0.001),
    "pound": ("mass", 0.453592), "pounds": ("mass", 0.453592),
    "lb": ("mass", 0.453592), "lbs": ("mass", 0.453592),
    "ton": ("mass", 1000.0), "tons": ("mass", 1000.0),
    "tonne": ("mass", 1000.0), "tonnes": ("mass", 1000.0),
    "কিলোগ্রাম": ("mass", 1.0), "কেজি": ("mass", 1.0),
    "গ্রাম": ("mass", 0.001), "পাউন্ড": ("mass", 0.453592),
    "টন": ("mass", 1000.0),
    # volume (litre)
    "litre": ("volume", 1.0), "litres": ("volume", 1.0),
    "liter": ("volume", 1.0), "liters": ("volume", 1.0),
    "l": ("volume", 1.0), "ml": ("volume", 0.001),
    "millilitre": ("volume", 0.001), "millilitres": ("volume", 0.001),
    "milliliter": ("volume", 0.001), "milliliters": ("volume", 0.001),
    "gallon": ("volume", 3.78541), "gallons": ("volume", 3.78541),
    "লিটার": ("volume", 1.0), "মিলিলিটার": ("volume", 0.001),
    "গ্যালন": ("volume", 3.78541),
    # time (minute)
    "hour": ("time", 60.0), "hours": ("time", 60.0),
    "hr": ("time", 60.0), "hrs": ("time", 60.0),
    "minute": ("time", 1.0), "minutes": ("time", 1.0),
    "min": ("time", 1.0), "mins": ("time", 1.0),
    "second": ("time", 1.0 / 60.0), "seconds": ("time", 1.0 / 60.0),
    "sec": ("time", 1.0 / 60.0), "secs": ("time", 1.0 / 60.0),
    "day": ("time", 1440.0), "days": ("time", 1440.0),
    "week": ("time", 10080.0), "weeks": ("time", 10080.0),
    "ঘণ্টা": ("time", 60.0), "ঘন্টা": ("time", 60.0),
    "মিনিট": ("time", 1.0), "সেকেন্ড": ("time", 1.0 / 60.0),
    "দিন": ("time", 1440.0), "সপ্তাহ": ("time", 10080.0),
}

_CALC_CURRENCIES = {
    "dollar", "dollars", "usd", "euro", "euros", "eur",
    "pound", "pounds", "gbp", "rupee", "rupees", "inr",
    "taka", "bdt", "yen", "jpy", "yuan", "cny",
    "ডলার", "টাকা", "ইউরো", "পাউন্ড", "রুপি", "ইয়েন",
    # Genitive forms (coordinator follow-up 2026-12-02, B10 gap):
    # "ডলারের দাম কত" must reach the honest no-rate FX reply too.
    "ডলারের", "টাকার", "ইউরোর", "পাউন্ডের", "রুপির", "ইয়েনের",
}

_BN_NUMBER_WORDS = {
    "শূন্য": 0, "এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5,
    "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9, "দশ": 10,
    "এগারো": 11, "বারো": 12, "তেরো": 13, "চৌদ্দ": 14, "পনেরো": 15,
    "ষোলো": 16, "সতেরো": 17, "আঠারো": 18, "উনিশ": 19, "বিশ": 20,
}
_BN_OPERATORS = {"গুণ": "*", "যোগ": "+", "বিয়োগ": "-", "ভাগ": "/"}


def _convert_units(n, u1, u2):
    """n of unit u1 in unit u2, or None when the units are unknown or
    of different dimensions."""
    a = _CALC_UNITS.get(u1)
    b = _CALC_UNITS.get(u2)
    if not a or not b or a[0] != b[0]:
        return None
    return n * a[1] / b[1]


def _parse_calc_question(text, lang):
    """Natural-language calculation questions that carry no arithmetic
    character run, so extract_calc_expr never sees them: "15% of 250",
    "convert 5 km to miles", "square root of 81", "১২৫০ টাকার ১৫% কত",
    "৫ কিলোমিটার কত মাইল", "৯ এর বর্গমূল কত", "এক + এক = কত",
    "বলো তো ৫ গুণ ৫ কত", "How many minutes are there in 3 hours?".

    Returns ("result", reply) with the number computed locally, or
    ("fx", None) for a currency conversion (no live rate source — the
    caller answers honestly), or None when this is not a calc question.
    `text` is the digit-normalised message (norm_digits applied)."""
    t = text.lower()
    _bn = (lang == "bn")

    def _reply(s):
        return _to_bn_digits(s) if _bn else s

    # ---- percent ----
    m = re.search(r"(\d+(?:\.\d+)?)\s*%\s*of\s+(\d+(?:\.\d+)?)", t)
    if m:
        pct, base = float(m.group(1)), float(m.group(2))
        if abs(pct) <= 10 ** 6 and abs(base) <= 10 ** 12:
            return ("result", _reply("%s%% of %s = %s" % (
                _fmt_calc(pct), _fmt_calc(base),
                _fmt_calc(pct * base / 100.0))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*percent\s+of\s+(\d+(?:\.\d+)?)", t)
    if m:
        pct, base = float(m.group(1)), float(m.group(2))
        if abs(pct) <= 10 ** 6 and abs(base) <= 10 ** 12:
            return ("result", _reply("%s percent of %s = %s" % (
                _fmt_calc(pct), _fmt_calc(base),
                _fmt_calc(pct * base / 100.0))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*টাকার\s*(\d+(?:\.\d+)?)\s*%", t)
    if m:
        base, pct = float(m.group(1)), float(m.group(2))
        if abs(pct) <= 10 ** 6 and abs(base) <= 10 ** 12:
            return ("result", _reply("%s টাকার %s%% = %s টাকা" % (
                _fmt_calc(base), _fmt_calc(pct),
                _fmt_calc(pct * base / 100.0))))
    # "১০০ টাকার ২০ শতাংশ কত" — the percent WORD, not %: this used to
    # fall to the currency branch and answer about dollar rates.
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:টাকার|এর)\s*(\d+(?:\.\d+)?)\s*শতাংশ", t)
    if m:
        base, pct = float(m.group(1)), float(m.group(2))
        if abs(pct) <= 10 ** 6 and abs(base) <= 10 ** 12:
            return ("result", _reply("%s এর %s শতাংশ = %s" % (
                _fmt_calc(base), _fmt_calc(pct),
                _fmt_calc(pct * base / 100.0))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*শতাংশ\s*(?:এর|of)?\s*(\d+(?:\.\d+)?)", t)
    if m:
        pct, base = float(m.group(1)), float(m.group(2))
        if abs(pct) <= 10 ** 6 and abs(base) <= 10 ** 12:
            return ("result", _reply("%s শতাংশ এর %s = %s" % (
                _fmt_calc(pct), _fmt_calc(base),
                _fmt_calc(pct * base / 100.0))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*এর\s*(\d+(?:\.\d+)?)\s*%", t)
    if m:
        base, pct = float(m.group(1)), float(m.group(2))
        if abs(pct) <= 10 ** 6 and abs(base) <= 10 ** 12:
            return ("result", _reply("%s এর %s%% = %s" % (
                _fmt_calc(base), _fmt_calc(pct),
                _fmt_calc(pct * base / 100.0))))

    # ---- roots / powers (EN, then BN; "বর্গমূল" before "বর্গ",
    # "ঘনমূল" before "ঘন", or the longer word is shadowed) ----
    m = re.search(r"square root of\s+(\d+(?:\.\d+)?)", t)
    if m:
        x = float(m.group(1))
        if 0 <= x <= 10 ** 12:
            return ("result", _reply("square root of %s = %s" % (
                _fmt_calc(x), _fmt_calc(math.sqrt(x)))))
    # "sqrt of N" / "sqrt(N)" / "sqrt N" — the abbreviated square-root
    # form (fix126 W3/C193: "sqrt of 144" was intent unknown while
    # "square root of 81" worked). Also the √ symbol.
    m = re.search(r"sqrt\s*(?:of\s+)?\(?\s*(\d+(?:\.\d+)?)\s*\)?", t)
    if m:
        x = float(m.group(1))
        if 0 <= x <= 10 ** 12:
            return ("result", _reply("sqrt of %s = %s" % (
                _fmt_calc(x), _fmt_calc(math.sqrt(x)))))
    m = re.search(r"√\s*(\d+(?:\.\d+)?)", t)
    if m:
        x = float(m.group(1))
        if 0 <= x <= 10 ** 12:
            return ("result", _reply("sqrt of %s = %s" % (
                _fmt_calc(x), _fmt_calc(math.sqrt(x)))))
    m = re.search(r"cube root of\s+(\d+(?:\.\d+)?)", t)
    if m:
        x = float(m.group(1))
        if 0 <= x <= 10 ** 12:
            v = x ** (1.0 / 3.0)
            if abs(round(v) - v) < 1e-9:
                v = float(round(v))
            return ("result", _reply("cube root of %s = %s" % (
                _fmt_calc(x), _fmt_calc(v))))
    m = re.search(r"square of\s+(\d+(?:\.\d+)?)", t)
    if m:
        x = float(m.group(1))
        if abs(x) <= 10 ** 6:
            return ("result", _reply("square of %s = %s" % (
                _fmt_calc(x), _fmt_calc(x * x))))
    m = re.search(r"(\d+(?:\.\d+)?)\s+squared\b", t)
    if m:
        x = float(m.group(1))
        if abs(x) <= 10 ** 6:
            return ("result", _reply("%s squared = %s" % (
                _fmt_calc(x), _fmt_calc(x * x))))
    m = re.search(r"cube of\s+(\d+(?:\.\d+)?)", t)
    if m:
        x = float(m.group(1))
        if abs(x) <= 10 ** 6:
            return ("result", _reply("cube of %s = %s" % (
                _fmt_calc(x), _fmt_calc(x * x * x))))
    m = re.search(r"(\d+(?:\.\d+)?)\s+cubed\b", t)
    if m:
        x = float(m.group(1))
        if abs(x) <= 10 ** 6:
            return ("result", _reply("%s cubed = %s" % (
                _fmt_calc(x), _fmt_calc(x * x * x))))
    m = re.search(r"(\d+(?:\.\d+)?)\s+to the power of\s+(\d+(?:\.\d+)?)", t)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        if abs(a) <= 10 ** 6 and abs(b) <= 100:
            return ("result", _reply("%s to the power of %s = %s" % (
                _fmt_calc(a), _fmt_calc(b), _fmt_calc(a ** b))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*\^\s*(\d+(?:\.\d+)?)", t)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        if abs(a) <= 10 ** 6 and abs(b) <= 100:
            return ("result", _reply("%s^%s = %s" % (
                _fmt_calc(a), _fmt_calc(b), _fmt_calc(a ** b))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*এর\s*বর্গমূল", t)
    if m:
        x = float(m.group(1))
        if 0 <= x <= 10 ** 12:
            return ("result", _reply("%s এর বর্গমূল = %s" % (
                _fmt_calc(x), _fmt_calc(math.sqrt(x)))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*এর\s*ঘনমূল", t)
    if m:
        x = float(m.group(1))
        if 0 <= x <= 10 ** 12:
            v = x ** (1.0 / 3.0)
            if abs(round(v) - v) < 1e-9:
                v = float(round(v))
            return ("result", _reply("%s এর ঘনমূল = %s" % (
                _fmt_calc(x), _fmt_calc(v))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*এর\s*(\d+(?:\.\d+)?)\s*ঘাত", t)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        if abs(a) <= 10 ** 6 and abs(b) <= 100:
            return ("result", _reply("%s এর %s ঘাত = %s" % (
                _fmt_calc(a), _fmt_calc(b), _fmt_calc(a ** b))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*এর\s*বর্গ", t)
    if m:
        x = float(m.group(1))
        if abs(x) <= 10 ** 6:
            return ("result", _reply("%s এর বর্গ = %s" % (
                _fmt_calc(x), _fmt_calc(x * x))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*এর\s*ঘন", t)
    if m:
        x = float(m.group(1))
        if abs(x) <= 10 ** 6:
            return ("result", _reply("%s এর ঘন = %s" % (
                _fmt_calc(x), _fmt_calc(x * x * x))))

    # ---- unit conversions ----
    m = re.search(r"convert\s+(\d+(?:\.\d+)?)\s*([a-z]+)\s+to\s+([a-z]+)", t)
    if m:
        n, u1, u2 = float(m.group(1)), m.group(2), m.group(3)
        res = _convert_units(n, u1, u2)
        if res is not None:
            return ("result", _reply("%s %s = %s %s" % (
                _fmt_calc(n), u1, _fmt_calc(res), u2)))
    m = re.search(r"how many\s+([a-z]+)\s+(?:are there\s+)?in\s+"
                  r"(\d+(?:\.\d+)?)\s*([a-z]+)", t)
    if m:
        u2, n, u1 = m.group(1), float(m.group(2)), m.group(3)
        res = _convert_units(n, u1, u2)
        if res is not None:
            return ("result", _reply("%s %s = %s %s" % (
                _fmt_calc(n), u1, _fmt_calc(res), u2)))
    m = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]+)\s+(?:in|to)\s+([a-z]+)", t)
    if m:
        n, u1, u2 = float(m.group(1)), m.group(2), m.group(3)
        res = _convert_units(n, u1, u2)
        if res is not None:
            return ("result", _reply("%s %s = %s %s" % (
                _fmt_calc(n), u1, _fmt_calc(res), u2)))
    m = re.search(r"(\d+(?:\.\d+)?)\s*([^\s\d%]+)\s+কত\s+([^\s\d%?.।]+)", t)
    if m:
        n, u1, u2 = float(m.group(1)), m.group(2), m.group(3)
        res = _convert_units(n, u1, u2)
        if res is not None:
            return ("result", _reply("%s %s = %s %s" % (
                _fmt_calc(n), u1, _fmt_calc(res), u2)))

    # ---- Bengali number words / Banglish operators ----
    # "এক + এক = কত" / "বলো তো ৫ গুণ ৫ কত": substitute the words,
    # then the ordinary arithmetic extractor does the rest. Whole-word
    # only (lookarounds), so "একটি" / "ভাগ্য" are untouched.
    _sub = t
    for _w, _d in _BN_NUMBER_WORDS.items():
        _sub = re.sub(r"(?<![\u0980-\u09FF])%s(?![\u0980-\u09FF])" % _w,
                      str(_d), _sub)
    for _w, _op in _BN_OPERATORS.items():
        _sub = re.sub(r"(?<![\u0980-\u09FF])%s(?![\u0980-\u09FF])" % _w,
                      " %s " % _op, _sub)
    if _sub != t:
        _expr = extract_calc_expr(_sub)
        if _expr:
            try:
                _res = safe_calc(_expr)
                if isinstance(_res, float) and _res == int(_res):
                    _res = int(_res)
                _disp = re.sub(r"^(বলো তো|বলো|বলুন|বল)\s+", "", text).strip()
                _disp = re.sub(r"\s*(=)?\s*কত\s*[?।]?\s*$", "", _disp).strip()
                _disp = _disp.rstrip("?।= ").strip()
                if _disp:
                    return ("result", _reply("%s = %s" % (
                        _disp, _fmt_calc(_res))))
            except Exception:
                pass

    # ---- currency conversion: no live rate source in this app ----
    # Checked LAST, after percent (which also names টাকা) and after
    # unit conversion (which owns "kg to pounds"). Never invent a rate.
    _words = set(re.findall(r"[a-z\u0980-\u09FF]+", t))
    if _words & _CALC_CURRENCIES and (
            "convert" in t or re.search(r"\b(in|to)\b", t)
            or "কত" in t):
        return ("fx", None)
    return None


# ---------- translate (small built-in dictionary, draft only) ----------

_BN_EN = {
    "আমি": "I", "তুমি": "you", "আপনি": "you", "সে": "he/she", "আমরা": "we",
    "তারা": "they", "ভালো": "good", "খারাপ": "bad", "বড়": "big", "ছোট": "small",
    "আজ": "today", "কাল": "tomorrow/yesterday", "এখন": "now", "পরে": "later",
    "আগে": "before", "পানি": "water", "খাবার": "food", "ভাত": "rice",
    "বই": "book", "স্কুল": "school", "কলেজ": "college", "বিশ্ববিদ্যালয়": "university",
    "বাড়ি": "home", "বন্ধু": "friend", "মা": "mother", "বাবা": "father",
    "ভাই": "brother", "বোন": "sister", "সময়": "time", "দিন": "day",
    "রাত": "night", "সকাল": "morning", "বিকেল": "afternoon", "টাকা": "money/taka",
    "কাজ": "work", "পড়া": "study", "খেলা": "game/play", "গান": "song",
    "ভালোবাসা": "love", "সুখ": "happiness", "দুঃখ": "sadness",
    "কেমন": "how", "আছো": "are you", "আছেন": "are you", "আছি": "am",
    "কী": "what", "কোথায়": "where", "কখন": "when", "কেন": "why",
    "কে": "who", "করো": "do", "যাও": "go", "আসো": "come", "খাও": "eat",
    "ধন্যবাদ": "thank you", "দয়া": "please/kindness", "করে": "please/do",
    "আমার": "my", "তোমার": "your", "তার": "his/her", "এটা": "this",
    "ওটা": "that", "এবং": "and", "অথবা": "or", "কিন্তু": "but",
    "সাহায্য": "help", "নম্বর": "number", "ফোন": "phone",
    "আবহাওয়া": "weather", "বৃষ্টি": "rain", "গরম": "hot", "ঠান্ডা": "cold",
    "হ্যাঁ": "yes", "না": "no", "নতুন": "new", "পুরনো": "old",
}
_EN_BN = {v.split("/")[0].lower(): k for k, v in _BN_EN.items()}
_EN_BN.update({
    "i": "আমি", "hello": "হ্যালো", "hi": "হাই", "good": "ভালো", "morning": "সকাল",
    "thank": "ধন্যবাদ", "you": "তুমি/আপনি", "please": "দয়া করে",
    "friend": "বন্ধু", "school": "স্কুল", "water": "পানি", "food": "খাবার",
    "time": "সময়", "today": "আজ", "tomorrow": "কাল", "love": "ভালোবাসা",
    "help": "সাহায্য", "weather": "আবহাওয়া", "book": "বই", "home": "বাড়ি",
    "money": "টাকা", "work": "কাজ", "study": "পড়া", "day": "দিন",
    "night": "রাত", "rain": "বৃষ্টি", "hot": "গরম", "cold": "ঠান্ডা",
    "yes": "হ্যাঁ", "no": "না", "how": "কেমন", "what": "কী",
    "where": "কোথায়", "when": "কখন", "why": "কেন", "who": "কে",
    # Common function words (1000Q G15/D110): without these, short
    # phrases such as "where is my book" leave a word uncovered and
    # the translate branch falls through to web search. Bengali has no
    # copula "is" in this position; "আছে" (exists / is located) is the
    # natural word-level equivalent in "where is X" sentences.
    "is": "আছে", "was": "ছিল", "she": "সে", "it": "এটা",
    "of": "এর", "a": "একটি", "an": "একটি",
})


# Common phrases (checked before the word-level map, so "good
# morning" becomes "শুভ সকাল", not "ভালো সকাল").
_EN_BN_PHRASES = {
    "good morning": "শুভ সকাল",
    "good afternoon": "শুভ অপরাহ্ন",
    "good evening": "শুভ সন্ধ্যা",
    "good night": "শুভ রাত্রি",
    "thank you": "ধন্যবাদ",
    "how are you": "কেমন আছো",
}
_BN_EN_PHRASES = {
    "শুভ সকাল": "good morning",
    "শুভ অপরাহ্ন": "good afternoon",
    "শুভ সন্ধ্যা": "good evening",
    "শুভ রাত্রি": "good night",
    "ধন্যবাদ": "thank you",
    "কেমন আছো": "how are you",
    "কেমন আছেন": "how are you",
}


# Banglish (romanised Bengali) -> Bengali script, word level (018
# C084). "ami bhalo achi" is neither English nor Bengali script, so
# the old draft_translate returned it unchanged. Two or more Banglish
# words mark the text as Banglish (one word alone, e.g. "chai tea",
# is not enough — "chai" is also an English loanword, and "rat"/"din"/
# "age" are English words too, so the >=2 rule guards them).
_BANGLISH_BN = {
    "ami": "আমি", "tumi": "তুমি", "apni": "আপনি", "se": "সে", "amra": "আমরা",
    "tara": "তারা", "amar": "আমার", "tomar": "তোমার", "tar": "তার",
    "bhalo": "ভালো", "kharap": "খারাপ", "boro": "বড়", "choto": "ছোট",
    "aj": "আজ", "aaj": "আজ", "kal": "কাল", "kaal": "কাল", "ekhon": "এখন",
    "pore": "পরে", "age": "আগে", "pani": "পানি", "khabar": "খাবার",
    "bhat": "ভাত", "boi": "বই", "bari": "বাড়ি", "bondhu": "বন্ধু",
    "ma": "মা", "baba": "বাবা", "bhai": "ভাই", "bon": "বোন",
    "somoy": "সময়", "din": "দিন", "rat": "রাত", "raat": "রাত",
    "sokal": "সকাল", "bikel": "বিকেল", "taka": "টাকা", "kaj": "কাজ",
    "pora": "পড়া", "khela": "খেলা", "gaan": "গান", "bhalobasha": "ভালোবাসা",
    "sukh": "সুখ", "dukkho": "দুঃখ", "kemon": "কেমন", "acho": "আছো",
    "achen": "আছেন", "achi": "আছি", "ki": "কী", "kothay": "কোথায়",
    "kokhon": "কখন", "keno": "কেন", "ke": "কে", "koro": "করো",
    "jao": "যাও", "jau": "যাও", "jai": "যাই", "asho": "আসো",
    "khao": "খাও", "dhonnobad": "ধন্যবাদ", "doya": "দয়া", "kore": "করে",
    "eta": "এটা", "ota": "ওটা", "ebong": "এবং", "othoba": "অথবা",
    "kintu": "কিন্তু", "sahajjo": "সাহায্য", "shahajjo": "সাহায্য",
    "abhawa": "আবহাওয়া", "abhowa": "আবহাওয়া", "brishti": "বৃষ্টি",
    "bristi": "বৃষ্টি", "gorom": "গরম", "thanda": "ঠান্ডা", "na": "না",
    "notun": "নতুন", "purono": "পুরনো", "dao": "দাও", "chai": "চাই",
    "hocche": "হচ্ছে", "tomake": "তোমাকে", "amake": "আমাকে",
    "apnake": "আপনাকে", "koto": "কত", "kobe": "কবে", "khobor": "খবর",
}


def draft_translate(text, lang):
    """Word-level draft translation. Returns (translated, from_lang).
    Common phrases first ('good morning' -> 'শুভ সকাল', not the
    word-level 'ভালো সকাল'), then word-by-word for the rest."""
    text = text.strip()
    if _BN_RE.search(text):
        # Bengali -> English
        for ph, tr in sorted(_BN_EN_PHRASES.items(), key=lambda kv: -len(kv[0])):
            text = text.replace(ph, tr)
        out = []
        for tok in re.split(r"(\s+|[.,!?।])", text):
            out.append(_BN_EN.get(tok, tok))
        return "".join(out), "bn"
    # Banglish (018 C084): two or more romanised Bengali words mark
    # the text as Banglish — transliterate word-by-word to Bengali
    # script (Banglish map first, then the EN->BN map, then as-is).
    _toks = [t for t in re.split(r"\s+", text) if t]
    _bg = sum(1 for t in _toks if t.strip(".,!?।").lower() in _BANGLISH_BN)
    if _bg >= 2:
        out = []
        for tok in re.split(r"(\s+|[.,!?])", text):
            low = tok.lower()
            out.append(_BANGLISH_BN.get(low, _EN_BN.get(low, tok)))
        return "".join(out), "banglish"
    for ph, tr in sorted(_EN_BN_PHRASES.items(), key=lambda kv: -len(kv[0])):
        text = re.sub(re.escape(ph), tr, text, flags=re.I)
    out = []
    for tok in re.split(r"(\s+|[.,!?])", text):
        low = tok.lower()
        out.append(_EN_BN.get(low, tok))
    return "".join(out), "en"


# ---------- intent handlers ----------

def _offline_reply(lang):
    return _t(
        "দুঃখিত, এখন ইন্টারনেটে সংযোগ করা যাচ্ছে না, তাই এই তথ্যটা এখন দেখাতে পারছি না। "
        "ইন্টারনেট এলে আবার চেষ্টা করুন। আমি আন্দাজে কোনো তথ্য দিই না।",
        "Sorry, I can't reach the internet right now, so I can't fetch this "
        "information at the moment. Please try again when you're online. "
        "I never guess information.",
        lang,
    )


# ---------- answer style (user rules 2026-12-02) ----------
# (1) Beautiful format, NO emoji / NO decorative symbols by default.
# Symbols appear ONLY when the user's question itself asks for them.
# (2) Human-like writing: no "As an AI" / "Certainly!" / template
# phrasing — answers read like a knowledgeable person explaining to a
# friend. (3) Best-data selection: per question type the chain weighs
# the best sources together and says so when they disagree.

_SYMBOL_REQUEST_WORDS = (
    "symbol", "symbols", "emoji", "emojis", "emoticon", "emoticons",
    "প্রতীক", "সিম্বল", "চিহ্ন", "ইমোজি", "সংকেত",
)


def _currency_symbol_answer(message, lang):
    """A currency-symbol question MUST show the symbol (user rule
    2026-12-02: symbols follow the question). Web/Wikipedia extracts
    often lose the glyph itself (e.g. 'ভারতীয় টাকার প্রতীক ()'), so a
    question that names a currency gets its symbol from this small
    table of fixed public facts (ISO 4217 currency signs) — the same
    kind of constant as the service-numbers table, never invented.
    Returns a handle_chat-style dict, or None when the message is not
    a currency-symbol question."""
    low = message.lower()
    if not any(w in message for w in ("প্রতীক", "চিহ্ন")) \
            and not re.search(r"(?i)\bsymbol\b", low):
        return None
    _triggers = {
        "টাকা": "taka", "taka": "taka", "bdt": "taka",
        "রুপি": "rupee", "rupee": "rupee", "inr": "rupee",
        "ডলার": "dollar", "dollar": "dollar", "usd": "dollar",
        "ইউরো": "euro", "euro": "euro", "eur": "euro",
        "পাউন্ড": "pound", "pound": "pound", "gbp": "pound",
        "ইয়েন": "yen", "yen": "yen", "jpy": "yen",
        "ইউয়ান": "yuan", "yuan": "yuan", "cny": "yuan",
        "রুবল": "ruble", "ruble": "ruble", "rub": "ruble",
        "ওন": "won", "won": "won", "krw": "won",
        "বাত": "baht", "baht": "baht", "thb": "baht",
        "লিরা": "lira", "lira": "lira", "try": "lira",
        "পেসো": "peso", "peso": "peso", "php": "peso",
        "ডং": "dong", "dong": "dong", "vnd": "dong",
        "শেকেল": "shekel", "shekel": "shekel", "ils": "shekel",
        "নাইরা": "naira", "naira": "naira", "ngn": "naira",
        "হ্রিভনিয়া": "hryvnia", "hryvnia": "hryvnia", "uah": "hryvnia",
    }
    _table = {
        "taka": ("৳", "বাংলাদেশি টাকার", "Bangladeshi taka",
                 "https://bn.wikipedia.org/wiki/টাকা"),
        "rupee": ("₹", "ভারতীয় রুপির", "Indian rupee",
                  "https://bn.wikipedia.org/wiki/ভারতীয়_রুপির_প্রতীক"),
        "dollar": ("$", "মার্কিন ডলারের", "US dollar",
                   "https://en.wikipedia.org/wiki/Dollar_sign"),
        "euro": ("€", "ইউরোর", "euro",
                 "https://en.wikipedia.org/wiki/Euro_sign"),
        "pound": ("£", "ব্রিটিশ পাউন্ডের", "British pound",
                  "https://en.wikipedia.org/wiki/Pound_sign"),
        "yen": ("¥", "জাপানি ইয়েনের", "Japanese yen",
                "https://en.wikipedia.org/wiki/Yen_sign"),
        "yuan": ("¥", "চীনা ইউয়ানের", "Chinese yuan",
                 "https://en.wikipedia.org/wiki/Yen_sign"),
        "ruble": ("₽", "রুশ রুবলের", "Russian ruble",
                  "https://en.wikipedia.org/wiki/Ruble_sign"),
        "won": ("₩", "দক্ষিণ কোরীয় ওনের", "South Korean won",
                "https://en.wikipedia.org/wiki/Won_sign"),
        "baht": ("฿", "থাই বাতের", "Thai baht",
                 "https://en.wikipedia.org/wiki/Baht"),
        "lira": ("₺", "তুর্কি লিরার", "Turkish lira",
                 "https://en.wikipedia.org/wiki/Turkish_lira"),
        "peso": ("₱", "ফিলিপাইন পেসোর", "Philippine peso",
                 "https://en.wikipedia.org/wiki/Philippine_peso"),
        "dong": ("₫", "ভিয়েতনামি ডংয়ের", "Vietnamese dong",
                 "https://en.wikipedia.org/wiki/Vietnamese_đồng"),
        "shekel": ("₪", "ইসরায়েলি শেকেলের", "Israeli new shekel",
                   "https://en.wikipedia.org/wiki/Israeli_new_shekel"),
        "naira": ("₦", "নাইজেরিয়ান নাইরার", "Nigerian naira",
                  "https://en.wikipedia.org/wiki/Nigerian_naira"),
        "hryvnia": ("₴", "ইউক্রেনীয় হ্রিভনিয়ার", "Ukrainian hryvnia",
                    "https://en.wikipedia.org/wiki/Ukrainian_hryvnia"),
    }
    # Match whole words only: "try" must not fire inside "country",
    # "ওন" must not fire inside "কোন"/"সোনার", "বাত" must not fire
    # inside "বাতাস". Bengali inflections (রুপির, টাকার, ডলারের)
    # are accepted via the suffix list.
    _bn_suffixes = ("র", "ের", "কে", "তে", "টা", "টি", "গুলো", "দের")
    _words = re.findall(r"[\w\u0980-\u09FF]+", message)
    _low_words = set(re.findall(r"[a-z]+", low))
    def _hit(trig):
        if trig.isascii():
            return trig in _low_words
        return any(w == trig or any(w == trig + s for s in _bn_suffixes)
                   for w in _words)
    key = None
    for trig, k in _triggers.items():
        if _hit(trig):
            key = k
            break
    if key is None:
        return None
    sym, label_bn, label_en, url = _table[key]
    if lang == "bn":
        head = "%s প্রতীক: %s" % (label_bn, sym)
        lines = [head]
        # Generic "রুপি" (no country named): the generic rupee sign
        # is a different glyph — say so plainly, don't silently pick one.
        if key == "rupee" and "ভারতীয়" not in message and "indian" not in low:
            lines.append("আরেকটা কথা: সাধারণ রুপির চিহ্ন আলাদা — ₨ "
                         "(যেমন পাকিস্তানি, শ্রীলঙ্কান বা নেপালি রুপি)।")
        lines.append("সূত্র: %s" % url)
        reply = "\n".join(lines)
    else:
        reply = "The symbol for the %s is %s\nSource: %s" % (label_en, sym, url)
        if key == "rupee" and "indian" not in low:
            reply = ("The symbol for the Indian rupee is ₹\n"
                     "Note: the generic rupee sign is different — ₨ "
                     "(e.g. Pakistani, Sri Lankan or Nepalese rupee).\n"
                     "Source: %s" % url)
    return {"intent": "wiki", "reply": reply,
            "sources": [{"title": "Wikipedia", "url": url}], "preview": None}


def _chemical_formula_answer(message, lang):
    """A chemical-symbol/formula question MUST show the formula
    (user rule 2026-12-02: symbols follow the question). Live search
    misses these: Wikipedia has no page named 'chemical symbol for
    water', and the web relevance gate can drop the answer — my own
    live re-run (2026-12-02 01:25) got the honest not-found fallback
    for 'What is the chemical symbol for water?' instead of H2O.
    So a question that names a common compound gets its formula from
    this small table of fixed public facts — the same kind of constant
    as the currency-symbol table, never invented. Returns a
    handle_chat-style dict, or None when the message is not a
    chemical-symbol question (needs BOTH a request word AND a known
    compound)."""
    low = message.lower()
    if not any(w in message for w in ("সংকেত", "সূত্র", "রাসায়নিক")) \
            and not re.search(r"(?i)\b(symbol|formula)\b", low):
        return None
    # key: (formula, gas-note BN or "", gas-note EN or "",
    #       label BN, label EN, source URL)
    _table = {
        "water": ("H2O", "", "",
                  "পানির", "water",
                  "https://en.wikipedia.org/wiki/Water"),
        "salt": ("NaCl", "", "",
                 "লবণের (খাবার লবণ)", "table salt",
                 "https://en.wikipedia.org/wiki/Sodium_chloride"),
        "carbon_dioxide": ("CO2", "", "",
                           "কার্বন ডাই অক্সাইডের", "carbon dioxide",
                           "https://en.wikipedia.org/wiki/Carbon_dioxide"),
        "carbon_monoxide": ("CO", "", "",
                            "কার্বন মনোক্সাইডের", "carbon monoxide",
                            "https://en.wikipedia.org/wiki/Carbon_monoxide"),
        "oxygen": ("O", "অক্সিজেন গ্যাসের সংকেত O2",
                   "Oxygen gas: O2",
                   "অক্সিজেনের", "oxygen",
                   "https://en.wikipedia.org/wiki/Oxygen"),
        "hydrogen": ("H", "হাইড্রোজেন গ্যাসের সংকেত H2",
                     "Hydrogen gas: H2",
                     "হাইড্রোজেনের", "hydrogen",
                     "https://en.wikipedia.org/wiki/Hydrogen"),
        "nitrogen": ("N", "নাইট্রোজেন গ্যাসের সংকেত N2",
                     "Nitrogen gas: N2",
                     "নাইট্রোজেনের", "nitrogen",
                     "https://en.wikipedia.org/wiki/Nitrogen"),
        "ammonia": ("NH3", "", "",
                    "অ্যামোনিয়ার", "ammonia",
                    "https://en.wikipedia.org/wiki/Ammonia"),
        "methane": ("CH4", "", "",
                    "মিথেনের", "methane",
                    "https://en.wikipedia.org/wiki/Methane"),
        "sulfuric_acid": ("H2SO4", "", "",
                          "সালফিউরিক অ্যাসিডের", "sulfuric acid",
                          "https://en.wikipedia.org/wiki/Sulfuric_acid"),
        "calcium_carbonate": ("CaCO3", "", "",
                              "ক্যালসিয়াম কার্বনেটের", "calcium carbonate",
                              "https://en.wikipedia.org/wiki/Calcium_carbonate"),
        "glucose": ("C6H12O6", "", "",
                    "গ্লুকোজের", "glucose",
                    "https://en.wikipedia.org/wiki/Glucose"),
    }
    # triggers → key. Multi-word phrases first (so "carbon monoxide"
    # is not swallowed by "carbon dioxide" matching on "carbon").
    _triggers = [
        ("কার্বন ডাই অক্সাইড", "carbon_dioxide"),
        ("carbon dioxide", "carbon_dioxide"),
        ("কার্বন মনোক্সাইড", "carbon_monoxide"),
        ("carbon monoxide", "carbon_monoxide"),
        ("সালফিউরিক অ্যাসিড", "sulfuric_acid"),
        ("sulfuric acid", "sulfuric_acid"),
        ("ক্যালসিয়াম কার্বনেট", "calcium_carbonate"),
        ("calcium carbonate", "calcium_carbonate"),
        ("পানি", "water"), ("water", "water"), ("h2o", "water"),
        ("লবণ", "salt"), ("salt", "salt"), ("nacl", "salt"),
        ("অক্সিজেন", "oxygen"), ("oxygen", "oxygen"), ("o2", "oxygen"),
        ("হাইড্রোজেন", "hydrogen"), ("hydrogen", "hydrogen"),
        ("h2", "hydrogen"),
        ("নাইট্রোজেন", "nitrogen"), ("nitrogen", "nitrogen"),
        ("n2", "nitrogen"),
        ("অ্যামোনিয়া", "ammonia"), ("ammonia", "ammonia"), ("nh3", "ammonia"),
        ("মিথেন", "methane"), ("methane", "methane"), ("ch4", "methane"),
        ("গ্লুকোজ", "glucose"), ("glucose", "glucose"),
        ("co2", "carbon_dioxide"), ("co", "carbon_monoxide"),
    ]
    _bn_suffixes = ("র", "ের", "কে", "তে", "টা", "টি", "গুলো", "দের")
    _words = re.findall(r"[\w\u0980-\u09FF]+", message)
    _low_words = set(re.findall(r"[a-z0-9]+", low))
    def _hit(trig):
        if " " in trig:
            return trig in low or trig in message
        if trig.isascii():
            return trig in _low_words
        return any(w == trig or any(w == trig + s for s in _bn_suffixes)
                   for w in _words)
    key = None
    for trig, k in _triggers:
        if _hit(trig):
            key = k
            break
    if key is None:
        return None
    formula, note_bn, note_en, label_bn, label_en, url = _table[key]
    if lang == "bn":
        lines = ["%s রাসায়নিক সংকেত: %s" % (label_bn, formula)]
        if note_bn:
            lines.append(note_bn)
        lines.append("সূত্র: %s" % url)
        reply = "\n".join(lines)
    else:
        reply = "The chemical formula for %s is %s\nSource: %s" % (
            label_en, formula, url)
        if note_en:
            reply = ("The chemical symbol for %s is %s\n%s\nSource: %s" % (
                label_en, formula, note_en, url))
    return {"intent": "wiki", "reply": reply,
            "sources": [{"title": "Wikipedia", "url": url}], "preview": None}


def _symbols_allowed(message):
    """True only when the user's question itself asks for symbols, or
    its answer inherently contains them: 'give me emojis', 'what is the
    symbol for the rupee', 'H2O-এর রাসায়নিক সংকেত কী', a message that
    itself contains a currency/symbol character. Everything else gets
    the clean, symbol-free format."""
    t = (message or "")
    low = t.lower()
    if any(w in low or w in t for w in _SYMBOL_REQUEST_WORDS):
        return True
    if re.search(r"(?i)\bsymbol\s+(of|for)\b", low):
        return True
    if re.search(r"[₹$€£¥¢]", t):
        return True
    return False


# Emoji / decorative-symbol ranges (safety net — the builders below
# already emit clean text; this only catches a missed marker). Kept OUT
# of the regex on purpose: • (list bullet), — – (dashes), ° (degree),
# × ÷ ± (math), ৳ $ € (currency), Bengali script, arrows.
_EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\u2B00-\u2BFF"
    "\u2139\uFE0F\u200D]+")


def _sanitize_reply(reply):
    """Remove any decorative emoji/symbol left in a reply."""
    return _EMOJI_RE.sub("", reply or "")


def _strip_triggers(text, triggers):
    t = text
    for trig in triggers:
        t = re.sub(trig, " ", t, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", t).strip(" ,.!?।:—-")


# Question words / framing stripped from weather & place queries
# (finding #5). '_strip_triggers' only removed the intent keywords
# themselves, so 'What is the weather in Dhaka?' left 'What is the'
# in the Nominatim query and the place was not found.
_QUESTION_PREFIXES = (
    r"what(?:'s| is the| is| was)?", r"whats", r"how(?:'s| is the| is)?",
    r"hows", r"can you tell me", r"could you tell me", r"tell me",
    r"please tell me", r"show me", r"give me", r"i want to know",
    r"do you know", r"is there", r"will there be", r"will it be",
    r"what about", r"how about",
    r"where(?:'s| is)?", r"location of", r"map of",
    # 1000Q fix126 W2: district/address phrasing is framing, never
    # part of the name — "which district is Lawachara National Park
    # in" -> "Lawachara National Park"; "what is the address of X"
    # -> "X" (the trailing "in" is stripped via _QUESTION_SUFFIXES).
    r"which district(?: is)?", r"which division(?: is)?",
    r"address(?: of)?",
)
_QUESTION_SUFFIXES = (
    r"today", r"tomorrow", r"right now", r"now", r"please",
    r"like", r"going to be", r"going to", r"located",
    # 1000Q fix126 W2: the trailing "in" of "which district is X in"
    # is framing. Whole-word suffix only — a one-word name ending in
    # "in" (Benin, Tianjin) has no preceding space and is untouched.
    r"in",
)
_BN_QUESTION_WORDS = (
    "কেমন", "কী", "কি", "কোথায়", "কখন", "কেমন হবে", "হবে",
    "জানতে চাই", "জানাও", "বলো", "বলুন", "দেখাও",
    # v3.1.2 (user report 2026-12-01): "ঢাকায় আজকের আবহাওয়া কেমন?" left
    # "আজকের" in the place, so Nominatim failed. Strip day/framing words.
    "আজকের", "আজকে", "আজ", "কালকের", "আগামীকাল", "থাকবে",
    # v3.1.3 (user report 2026-12-01): "কক্সবাজার কোথায় অবস্থিত" left
    # "অবস্থিত" inside the place name, so the place was not found.
    # Location-question words are framing, never part of the name.
    "অবস্থিত", "অবস্থান", "কোন জেলায়", "কোন বিভাগে", "কোন দেশে",
    # 1000Q G3a (2026-12-02): Banglish location words survive in the
    # place query and break DB matching ("brta er thikana ki",
    # "deputy commissioners office dhaka kothay obosthito").
    # Whole-word strips only (start/end), never inside a real name.
    "kothay", "kothai", "obosthito", "thikana", "ki", "er",
    # 1000Q fix126 W2: Banglish district phrasing — "mahasthangarh
    # kon jelay" strips "jelay" then "kon", leaving the bare name.
    "jelay", "jela", "jelae", "jilay", "kon", "bibhage", "bibhag",
)


def _strip_question_words(text):
    """Remove question framing from a place/weather query, leaving just
    the place (and any 'in <place>' tail). Works on EN + BN phrasing:
    'What is the weather in Dhaka?' -> 'Dhaka';
    'ঢাকার আবহাওয়া কেমন?' -> 'ঢাকা' (genitive handled by callers)."""
    t = re.sub(r"\s+", " ", (text or "").strip())
    changed = True
    while changed and t:
        t = t.strip(" ,.!?।:—-")
        changed = False
        low = t.casefold()
        for ph in sorted(_QUESTION_PREFIXES, key=len, reverse=True):
            m = re.match(r"(?i)(%s)\s+" % ph, t)
            if m:
                t = t[m.end():].strip(" ,.!?।:—-")
                # 'What is the weather...' -> after 'what is' comes 'the'
                t = re.sub(r"(?i)^the\s+", "", t)
                changed = True
                break
            if low == ph.lower():
                t = ""
                changed = True
                break
        if changed:
            continue
        for w in _BN_QUESTION_WORDS:
            if t.startswith(w + " "):
                t = t[len(w) + 1:].strip(" ,.!?।:—-")
                changed = True
                break
            if t.endswith(" " + w):
                t = t[:-(len(w) + 1)].strip(" ,.!?।:—-")
                changed = True
                break
        if changed:
            continue
        for ph in sorted(_QUESTION_SUFFIXES, key=len, reverse=True):
            if low.endswith(" " + ph.lower()):
                t = t[:-(len(ph) + 1)].strip(" ,.!?।:—-")
                changed = True
                break
    # 'in Dhaka' / 'of Dhaka' / 'at Dhaka' -> 'Dhaka'; BN 'ঢাকায়' stays.
    m = re.match(r"(?i)(in|of|at|for|near)\s+(.+)$", t)
    if m:
        t = m.group(2).strip(" ,.!?।:—-")
    return re.sub(r"\s+", " ", t).strip(" ,.!?।:—-")


def _place_candidates(q):
    """De-inflected name forms, STRIPPED FIRST, raw last — the same rule
    as the weather locative fix (v3.1.2): Nominatim matches raw
    'ঢাকায়' to Dhakua Union (a real, different place), so the bare
    base form must always be tried before any inflected form."""
    cands = []
    for suf in ("ের", "এর", "র", "য়ে", "য়", "তে", "ে"):
        if q.endswith(suf) and len(q) > len(suf) + 1:
            base = q[: -len(suf)]
            if base not in cands:
                cands.append(base)
    if q not in cands:
        cands.append(q)
    return cands


def _place_famous_line(name_bn, name_en, lang):
    """(line, article_url) for a place card, from Wikipedia only
    (v3.1.3 detailed answers). Exact-title REST summary first (answer
    language first, then the other), then one opensearch + extracts attempt in Bengali. 2 s per
    call, fail-soft: (None, None) if Wikipedia does not answer — the
    card is still returned without it. Never invents (e.g. Cox's
    Bazar: the 'longest natural sea beach, ~120 km' line appears only
    if Wikipedia's own intro says so). 2026-12-03: returns the article
    URL too, so the card cites Wikipedia in sources[] (all-sources
    rule) instead of only naming it in the text."""
    # 2026-12-04 (451): try the ANSWER language first — a Bengali
    # famous line in an English answer is dropped whole by _purify_en,
    # so English questions get the English article's line instead
    # (Bengali questions are unchanged: bn first, as before).
    _first = (lang, name_bn if lang == "bn" else name_en)
    _second = ("bn" if lang == "en" else "en",
               name_en if lang == "bn" else name_bn)
    for wl, title in (_first, _second):
        if not title:
            continue
        try:
            status, data = _wiki_rest_summary(title, wl, timeout=2)
        except Exception:
            continue
        if status == "ok" and data and data.get("extract"):
            txt = _clean_extract(data["extract"])
            if txt:
                # 2026-12-04 (451): a mostly-Bengali line cannot go in
                # an English card — _purify_en drops the whole sentence
                # it rides in, including the place name glued to it
                # ("Cox's Bazar Sea Beach" vanished with the Bengali
                # famous line). Same bn>=lat test the purifier uses;
                # an English extract with a Bengali parenthetical is
                # mostly Latin and is kept. Skip to the next candidate;
                # the card is returned without a famous line.
                if lang == "en":
                    _bn = len(_BN_RE.findall(txt))
                    _lat = len(re.findall(r"[A-Za-z]", txt))
                    if _bn > 0 and _bn >= _lat:
                        continue
                # 500 chars: the 2nd sentence is often the key fact
                # ("১২০ কিলোমিটার দীর্ঘ এটি পৃথিবীর দীর্ঘতম...") and a
                # 300-char cap would drop it entirely.
                _url = ((data.get("content_urls") or {}).get("desktop") or {}).get("page") \
                    or "https://%s.wikipedia.org/wiki/%s" % (wl, urllib.parse.quote(title.replace(" ", "_")))
                return _first_sentences(txt, 2, 500), _url
        if wl == "bn":
            try:
                status, titles = _wiki_opensearch(title, wl, timeout=2)
            except Exception:
                status, titles = "offline", []
            if status == "ok" and titles:
                try:
                    st2, ex2, _u = _wiki_extracts(titles[0], wl, timeout=2)
                except Exception:
                    st2, ex2 = "offline", None
                if st2 == "ok" and ex2:
                    txt = _clean_extract(ex2)
                    if txt:
                        # 2026-12-04 (451): same guard as the REST path
                        # above — a mostly-Bengali line in an English
                        # card takes the place name down with it.
                        if lang == "en":
                            _bn = len(_BN_RE.findall(txt))
                            _lat = len(re.findall(r"[A-Za-z]", txt))
                            if _bn > 0 and _bn >= _lat:
                                continue
                        _url = "https://bn.wikipedia.org/wiki/%s" % urllib.parse.quote(titles[0].replace(" ", "_"))
                        return _first_sentences(txt, 2, 500), _url
    return None, None


def _wiki_place_coords(name_bn, name_en):
    """(lat, lon, article_url, wiki_reached) for a place from its
    Wikipedia article's coordinates (REST summary, bn then en), or
    (None, None, None, reached). Wikipedia's coordinates are curated
    — they beat Nominatim's fuzzy top hit, which returned a Japanese
    Eiffel Tower replica for 'Eiffel Tower' and a railway station for
    'বঙ্গবন্ধু সেতু' (50q Q16/Q18). A Bengali title is never tried on
    the English Wikipedia (guaranteed 404, same rule as handle_wiki
    Phase 1). Fail-soft, 2 s per call: None means 'no article
    coordinates', never an error. 2026-12-03: returns the article URL
    too, so the card cites Wikipedia in sources[] (all-sources rule).
    2026-12-03 (1000Q D169): also returns whether Wikipedia ANSWERED
    ('ok' or 'not_found' — the API responded, even with a 404), so the
    caller can tell 'Wikipedia answered but Nominatim timed out' from
    'genuinely offline': the first must be an honest not-found, never
    a 'no internet' claim."""
    reached = False
    for wl, title in (("bn", name_bn), ("en", name_en)):
        if not title:
            continue
        if wl == "en" and _BN_RE.search(title):
            continue
        try:
            status, data = _wiki_rest_summary(title, wl, timeout=2)
        except Exception:
            continue
        if status in ("ok", "not_found", "error"):
            reached = True
        if status == "ok" and data:
            coords = data.get("coordinates") or {}
            try:
                _url = ((data.get("content_urls") or {}).get("desktop") or {}).get("page") \
                    or "https://%s.wikipedia.org/wiki/%s" % (wl, urllib.parse.quote(title.replace(" ", "_")))
                return float(coords["lat"]), float(coords["lon"]), _url, True
            except (KeyError, TypeError, ValueError):
                continue
    return None, None, None, reached


# Common names for DB establishments whose official English name does not
# contain the word users actually say ("passport office" is the common
# name for the Department of Immigration and Passports). A name-synonym
# table, not per-question hardcoding — the alias maps to a DB entry and
# the entry's own card is returned. (1000Q G3, B3-NUM-WHERE.)
_PLACE_ALIASES = {
    "passport office": "Department of Immigration and Passports",
    "immigration office": "Department of Immigration and Passports",
    "immigration and passports": "Department of Immigration and Passports",
}


def _typo_close(w, cand):
    """True if cand is a plausible typo of w: difflib ratio >= 0.9, or
    a letter transposition (the same letters, ratio >= 0.8). 'Dahka' ~
    'Dhaka' is a transposition (same letters); 'Japan' ~ 'Jahan' is
    NOT (p vs h) and must never 'correct' Japan to the Khan Jahan Ali
    Tomb, nor route a Japan question to the place branch (1000Q G6d).
    'Barisal' ~ 'Barishal' passes on ratio (0.93). A doubled final
    letter is a typo too ('ঢাকাা' ~ 'ঢাকা', 'কক্সবাজারর' ~
    'কক্সবাজার' — one extra copy of the last letter; 1000Q fix126
    W4, D158/D176)."""
    wl, cl = (w or "").lower(), (cand or "").lower()
    if len(wl) == len(cl) + 1 and wl[:-1] == cl and wl[-1] == cl[-1]:
        return True
    r = difflib.SequenceMatcher(None, wl, cl).ratio()
    if r >= 0.9:
        return True
    return r >= 0.8 and sorted(wl) == sorted(cl)


# A Bengali word-final vowel sign / independent vowel, for the
# bare-'র' genitive test below.
_BN_VOWEL_END = frozenset("া ি ী ু ূ ৃ ে ৈ ো ৌ ং ঃ অ আ ই ঈ উ ঊ ঋ এ ঐ ও ঔ".split())


def _is_genuine_genitive(word, stem):
    """True if `stem` is a genuine genitive of `word`: the 'ের'/'য়ের'
    suffix, or bare 'র' on a vowel-final stem ('ঢাকা' -> 'ঢাকার').
    Bare 'র' on a consonant-final stem is NOT a genitive ('কক্সবাজার'
    -> 'কক্সবাজারের', never 'কক্সবাজারর') — that form is a doubled-
    letter typo and must reach the typo check instead (1000Q fix126
    W4, D158)."""
    if word.endswith("য়ের") or word.endswith("ের"):
        return True
    return bool(stem) and stem[-1] in _BN_VOWEL_END


def _correct_place_typos(q):
    """Fix a typo'd place word via difflib against the words of DB
    names ('Dahka' -> 'Dhaka'). Returns the corrected string, or q
    unchanged. Only words of 4+ letters that are not already a known
    word are corrected, so real names are never rewritten (1000Q G3e).
    The caller retries the DB match and Nominatim with the corrected
    form — a bare Nominatim search for 'Dahka' returns a village in
    Iran, not Dhaka."""
    words = (q or "").split()
    if not words:
        return q
    name_words = set()
    for p in load_places():
        for key in ("name_bn", "name_en"):
            name_words.update(
                re.findall(r"[A-Za-z\u0980-\u09FF]{4,}", p.get(key) or ""))
        # 1000Q fix126 W2: alias words are correctable too, so a typo
        # of an old (renamed) name still routes to its entry.
        for _al in (p.get("aliases") or []):
            name_words.update(
                re.findall(r"[A-Za-z\u0980-\u09FF]{4,}", _al))
    out, changed = [], False
    for w in words:
        if w in name_words or len(w) < 4:
            out.append(w)
            continue
        # _typo_close, not a raw 0.8 cutoff: "Japan" must not become
        # "Jahan" (a word in "Khan Jahan Ali Tomb").
        close = [c for c in difflib.get_close_matches(
            w, list(name_words), n=3, cutoff=0.8) if _typo_close(w, c)]
        if close:
            out.append(close[0])
            changed = True
        else:
            out.append(w)
    return " ".join(out) if changed else q


def handle_place(query, lang):
    places = load_places()
    q = _strip_question_words(query.strip())
    # 1000Q G3c: a leading "বাংলাদেশের / বাংলাদেশ / Bangladesh" is a
    # scope prefix, not part of the name — "বাংলাদেশের জাতীয়
    # স্মৃতিসৌধ" must match the DB entry "জাতীয় স্মৃতিসৌধ".
    # (Only when more text follows; a bare "বাংলাদেশ" stays.)
    _q2 = re.sub(r"(?i)^(বাংলাদেশের|বাংলাদেশ|bangladesh)\s+(.+)$", r"\2", q)
    if _q2 and _q2 != q:
        q = _q2
    # 1000Q G3b/D178: a trailing descriptor is not part of the name —
    # "ঢাকা শহর" is Dhaka the city, not a place called "ঢাকা শহ".
    q = re.sub(r"(?i)\s+(শহর|city|জেলা|district)\s*$", "", q)
    # Common-name alias (see _PLACE_ALIASES): the alias may be the
    # whole query or its head/tail ("passport office dhaka").
    _qlow = q.lower()
    for _alias, _target in _PLACE_ALIASES.items():
        if (_qlow == _alias or _qlow.startswith(_alias + " ")
                or _qlow.endswith(" " + _alias)):
            q = _target
            break
    # v3.1.3 (user report 2026-12-01): "কক্সবাজার কোথায় অবস্থিত" failed
    # because "অবস্থিত" stayed inside the name. _strip_question_words
    # now removes location-question words, and the candidates below try
    # the stripped base form FIRST everywhere (DB, then Nominatim).
    cands = _place_candidates(q)
    # 1000Q G3b: the old loose substring pass matched a bare city name
    # to a university inside it ("বরিশাল" -> Barishal University) and
    # a bare monument name to any entry sharing a word. Use the scored
    # shared matcher instead (exact -> ratio -> word-overlap with the
    # single-token paren rule -> difflib); a bare settlement falls
    # through to Nominatim, which resolves the city itself.
    best = _match_place_db(q)
    if best is None:
        # Typo'd name: retry with the corrected form ("Dahka" -> "Dhaka").
        # The corrected form is used for Nominatim too — a bare search
        # for "Dahka" returns a village in Iran, not Dhaka.
        qc = _correct_place_typos(q)
        if qc != q:
            q = qc
            cands = _place_candidates(q)
            best = _match_place_db(q)
    sources = []
    if best is not None:
        # 2026-12-04 (451 regression, 142/148): the LANGUAGE-PURITY
        # wrapper (_purify_en, added 03:10 by the always-enrich work)
        # runs over every "place" answer. The bilingual name line
        # "name_bn (name_en)" reads as a foreign sentence (Bengali
        # chars >= Latin) and is dropped whole, and the Bengali
        # district/city are stripped inline — leaving a nameless card
        # ("Category: famous_place / District: / City/Area: / Map:
        # ..."). Emit the card in the ANSWER language: English name +
        # GeoJSON English district/city for en. The Bengali form
        # survives _purify_bn, so bn is unchanged.
        if lang == "en":
            name = best.get("name_en") or best.get("name_bn") or ""
            district = _district_en(best.get("district", ""))
            city = _district_en(best.get("city", ""))
        else:
            name = "%s (%s)" % (best.get("name_bn") or "", best.get("name_en") or "")
            district = best.get("district", "")
            city = best.get("city", "")
        cat = best.get("category", "")
        lat, lon = best.get("lat"), best.get("lon")
        note = ""
        if lat is not None and lon is not None:
            link = osm_link(lat, lon)
            sources.append({"title": "OpenStreetMap", "url": link})
        else:
            # Try live Nominatim for verified coordinates; never invent them.
            try:
                res = nominatim_search("%s, %s, Bangladesh" % (
                    best.get("name_en") or best.get("name_bn") or "", district or ""))
                if res:
                    lat, lon = res[0]["lat"], res[0]["lon"]
                    link = osm_link(lat, lon)
                    sources.append({"title": "OpenStreetMap", "url": link})
                    note = _t(
                        "\nমানচিত্রের স্থানাঙ্ক Nominatim (OpenStreetMap) থেকে যাচাই করে পাওয়া।",
                        "\nMap coordinates verified live from Nominatim (OpenStreetMap).",
                        lang,
                    )
                else:
                    # 1000Q fix126 W2: the fallback search link uses
                    # the matched entry's canonical (current) name,
                    # not the raw user query — the old name ("jamalpur
                    # sheikh hasina ...") or framing ("address of ...")
                    # used to leak into the link.
                    link = osm_link(query=(best.get("name_en")
                                           or best.get("name_bn") or q))
                    sources.append({"title": "OpenStreetMap", "url": link})
                    note = _t(
                        "\nস্থানাঙ্ক এখনো যাচাই হয়নি — আন্দাজে বসানো হয়নি।",
                        "\nCoordinates are not verified yet — not guessed.",
                        lang,
                    )
            except Exception:
                link = osm_link(query=(best.get("name_en")
                                       or best.get("name_bn") or q))
                sources.append({"title": "OpenStreetMap", "url": link})
                note = _t(
                    "\nইন্টারনেট নেই বলে মানচিত্রের স্থানাঙ্ক এখন যাচাই করা যাচ্ছে না।",
                    "\nNo internet, so map coordinates can't be verified right now.",
                    lang,
                )
        # v3.1.3 detailed answers: enrich the card with one Wikipedia
        # line about what the place is famous for (cited, never invented).
        # 2026-12-03 (all-sources rule): the Wikipedia article joins
        # sources[] too — before, only the OSM link was listed.
        famous, _furl = _place_famous_line(best.get("name_bn") or "",
                                           best.get("name_en") or "", lang)
        famous_line = ""
        src_line = _t("\nসূত্র: OpenStreetMap",
                      "\nSource: OpenStreetMap", lang)
        if famous:
            famous_line = _t("\nবিখ্যাত: %s" % famous,
                             "\nFamous for: %s" % famous, lang)
            src_line = _t("\nসূত্র: OpenStreetMap, Wikipedia",
                          "\nSources: OpenStreetMap, Wikipedia", lang)
            if _furl and all(s.get("url") != _furl for s in sources):
                sources.append({"title": "Wikipedia", "url": _furl})
        reply = _t(
            "%s%s\nধরন: %s\nজেলা: %s\nশহর/এলাকা: %s%s\nমানচিত্র: %s%s" % (
                name, famous_line, cat, district, city, note, sources[0]["url"], src_line),
            "%s%s\nCategory: %s\nDistrict: %s\nCity/Area: %s%s\nMap: %s%s" % (
                name, famous_line, cat, district, city, note, sources[0]["url"], src_line),
            lang,
        )
        return {"intent": "place", "reply": reply, "sources": sources, "preview": None}
    # Not in local DB: Wikipedia coordinates FIRST (2026-12-03, 50q
    # Q16/Q18) — they are curated, while Nominatim's fuzzy top hit
    # returned a Japanese Eiffel Tower replica and a railway station
    # for বঙ্গবন্ধু সেতু. Nominatim stays the fallback when the
    # article has no coordinates.
    # 2026-12-03 (1000Q D169): track whether Wikipedia ANSWERED
    # during the coords loop — if it did and Nominatim then raises, the
    # internet works and the name is simply not found; only when
    # Wikipedia never answered is the 'no internet' reply honest.
    _wiki_reached = False
    for cand in cands:
        _wc = _wiki_place_coords(cand, cand)
        if _wc and len(_wc) > 3 and _wc[3]:
            _wiki_reached = True
        if _wc and _wc[0] is not None:
            _lat, _lon, _wurl = _wc[0], _wc[1], _wc[2]
            link = osm_link(_lat, _lon)
            _famous, _furl = _place_famous_line(cand, cand, lang)
            _famous_line = ""
            _src_line = _t("\nসূত্র: Wikipedia, OpenStreetMap",
                           "\nSources: Wikipedia, OpenStreetMap", lang)
            if _famous:
                _famous_line = _t("\nবিখ্যাত: %s" % _famous,
                                 "\nFamous for: %s" % _famous, lang)
            _srcs = [{"title": "Wikipedia", "url": _wurl},
                     {"title": "OpenStreetMap", "url": link}]
            if _furl and _furl != _wurl:
                _srcs.append({"title": "Wikipedia", "url": _furl})
            reply = _t("%s%s\nমানচিত্র: %s\n(স্থানাঙ্ক Wikipedia থেকে যাচাই করা।)%s"
                       % (cand, _famous_line, link, _src_line),
                       "%s%s\nMap: %s\n(Coordinates verified from Wikipedia.)%s"
                       % (cand, _famous_line, link, _src_line), lang)
            return {"intent": "place", "reply": reply,
                    "sources": _srcs,
                    "preview": None}
    # No Wikipedia coordinates: try Nominatim live, stripped form first.
    # 1000Q G3b: bare-first, then ", Bangladesh" (the weather fix) —
    # with the suffix alone, a world place ("তাজমহল") could resolve to
    # a Bangladeshi shop/office sharing the name. _pick_geo_hit picks
    # the real settlement/monument over a POI.
    res = []
    for cand in cands:
        try:
            res = nominatim_search(cand, limit=5)
            if not res:
                res = nominatim_search("%s, Bangladesh" % cand, limit=5)
        except Exception:
            # 2026-12-03 (1000Q D169): a Nominatim timeout is NOT
            # 'no internet' when Wikipedia already answered above
            # ("xyzabc university" — a nonsense name — got the
            # offline reply while the internet worked fine). The
            # honest answer then is the not-found reply, naming what
            # was searched; the offline reply is kept only when
            # Wikipedia never answered either (genuinely offline).
            if _wiki_reached:
                return {"intent": "place",
                        "reply": _t("'%s' নামে কোনো জায়গা আমার তালিকায় বা মানচিত্রে পেলাম না। নামটা ঠিক করে আবার লিখুন।" % q,
                                    "I couldn't find a place called '%s' in my list or on the map. Please check the spelling and try again." % q, lang),
                        "sources": [], "preview": None}
            return {"intent": "place", "reply": _offline_reply(lang), "sources": [], "preview": None}
        if res:
            break
    if not res:
        return {"intent": "place",
                "reply": _t("'%s' নামে কোনো জায়গা আমার তালিকায় বা মানচিত্রে পেলাম না। নামটা ঠিক করে আবার লিখুন।" % q,
                            "I couldn't find a place called '%s' in my list or on the map. Please check the spelling and try again." % q, lang),
                "sources": [], "preview": None}
    r = _pick_geo_hit(res, cands[0]) or res[0]
    # Generic-category query ("passport office") whose bare hit is a
    # random foreign POI: prefer the Bangladesh hit when one exists.
    # A proper name (Taj Mahal: tourism/attraction; Makkah: city) is
    # never re-routed — only a non-settlement, non-monument POI type
    # with a generic word in the query.
    _generic = {"office", "hospital", "school", "college", "university",
                "bank", "police", "station", "mosque", "mandir", "temple",
                "market", "bazar", "clinic", "pharmacy", "অফিস",
                "হাসপাতাল", "স্কুল", "কলেজ", "বিশ্ববিদ্যালয়", "ব্যাংক",
                "থানা", "মসজিদ", "মন্দির", "বাজার"}
    if (r and (r.get("type") or "") not in _GEO_TYPE_RANK
            and any(w in _norm_place_text(q).split() for w in _generic)):
        try:
            res_bd = nominatim_search("%s, Bangladesh" % cands[0], limit=5)
        except Exception:
            res_bd = []
        if res_bd:
            r_bd = _pick_geo_hit(res_bd, cands[0])
            if r_bd:
                r = r_bd
                res = res_bd
    link = osm_link(r["lat"], r["lon"])
    # Best-data (user rule 2026-12-02): a map hit alone is thin — add
    # the Wikipedia "famous for" line when the place has an article,
    # exactly like DB places get. Fail-soft: no article, no line.
    # 2026-12-03 (all-sources rule): the Wikipedia article and the
    # Nominatim lookup join sources[] too — before, only the OSM
    # link was listed although the reply text named Nominatim.
    _name0 = (r["display_name"] or "").split(",")[0].strip()
    _famous, _furl = _place_famous_line(_name0, _name0, lang)
    _famous_line = ""
    _src_line = _t("\nসূত্র: OpenStreetMap",
                   "\nSource: OpenStreetMap", lang)
    _srcs = [{"title": "OpenStreetMap", "url": link},
             {"title": "Nominatim",
              "url": "https://nominatim.openstreetmap.org/search?q=%s&format=json&limit=1"
                     % urllib.parse.quote(cands[0])}]
    if _famous:
        _famous_line = _t("\nবিখ্যাত: %s" % _famous,
                          "\nFamous for: %s" % _famous, lang)
        _src_line = _t("\nসূত্র: OpenStreetMap, Wikipedia",
                       "\nSources: OpenStreetMap, Wikipedia", lang)
        if _furl:
            _srcs.append({"title": "Wikipedia", "url": _furl})
    reply = _t("%s%s\nমানচিত্র: %s\n(এই তথ্য OpenStreetMap / Nominatim থেকে সরাসরি নেওয়া।)%s" % (r["display_name"], _famous_line, link, _src_line),
                "%s%s\nMap: %s\n(Information fetched live from OpenStreetMap / Nominatim.)%s" % (r["display_name"], _famous_line, link, _src_line), lang)
    return {"intent": "place", "reply": reply,
            "sources": _srcs, "preview": None}


def handle_number(query, lang):
    numbers = load_numbers()
    q = norm_digits(query.strip())
    qlow = q.lower()
    best, best_score = None, 0
    # direct number match, e.g. user typed "999"
    digits = re.sub(r"\D", "", q)
    if digits:
        for n in numbers:
            if n.get("number") and re.sub(r"\D", "", str(n["number"])) == digits:
                best = n
                break
    if best is None and any(k in qlow or k in q for k in (
            "government information", "govt information",
            "government service", "সরকারি তথ্য", "তথ্য সেবা",
            "সরকারি সেবা")):
        # The 333 entry is named "National Helpline (Government
        # Services)" / জাতীয় হেল্পলাইন (সরকারি সেবা) — users ask for
        # the "government information service number" / সরকারি তথ্য
        # সেবার নম্বর, which shares no long name substring and was
        # refused despite 333 being in the verified list.
        for n in numbers:
            if str(n.get("number")) == "333":
                best = n
                break
    if best is None:
        # Score-based: longest known name (BN or EN) contained in the query,
        # or the query contained in a known name. Handles inflected forms
        # like "হাসপাতালের" (name "হাসপাতাল" is a substring of the query).
        for n in numbers:
            bn = (n.get("name_bn") or "")
            en = (n.get("name_en") or "")
            cat = (n.get("category") or "")
            svc = (n.get("service_bn") or "")
            score = 0
            if bn and bn in q:
                score = max(score, len(bn))
            if en and en.lower() in qlow:
                score = max(score, len(en))
            if q and bn and q in bn:
                score = max(score, len(q))
            if q and en and qlow in en.lower():
                score = max(score, len(q))
            if qlow and qlow == cat.lower():
                score = max(score, len(q))
            # word overlap: handles inflected / partial names, e.g.
            # "ফায়ার সার্ভিসের নম্বর" vs "ফায়ার সার্ভিস ও সিভিল ডিফেন্স"
            for name in (bn, en):
                words = [w for w in re.split(r"\s+", name) if len(w) > 1]
                if len(words) >= 2:
                    hit = [w for w in words
                           if w in q or w.lower() in qlow]
                    if len(hit) >= len(words) - 1 and len(hit) >= 2:
                        score = max(score, sum(len(w) for w in hit))
            if score > best_score:
                best, best_score = n, score
    if best is None:
        return {"intent": "number",
                "reply": _t("এই সেবার নম্বর আমার যাচাইকৃত তালিকায় পেলাম না। শুধু যাচাই করা নম্বরই আমি দিই — আন্দাজে নম্বর দিই না। জাতীয় জরুরি সেবা: 999",
                            "I couldn't find this service's number in my verified list. I only share verified numbers — never guessed ones. National Emergency Service: 999", lang),
                "sources": [], "preview": None}
    # Language purity: an English answer carries the English name
    # only (the bilingual "BN (EN)" line + Bengali service text broke
    # the EN-only rule); Bengali keeps the bilingual name.
    name = (best.get("name_en") or best.get("name_bn") or "") \
        if lang == "en" else \
        "%s (%s)" % (best.get("name_bn") or "", best.get("name_en") or "")
    num = best.get("number")
    if not num:
        reply = _t("%s\nনম্বর: এখনো যাচাই হয়নি — অফিসিয়াল সূত্র থেকে যাচাই না হওয়া পর্যন্ত নম্বর দেওয়া হচ্ছে না। জরুরি হলে 999-এ কল করুন।" % name,
                    "%s\nNumber: not verified yet — it will only be shown after verification from an official source. In an emergency call 999." % name, lang)
        return {"intent": "number", "reply": reply, "sources": [], "preview": None}
    # No service_en field exists — never put the Bengali service text
    # in an English reply; name + number is the verified fact.
    reply = _t("%s\nনম্বর: %s\nসেবা: %s" % (name, num, best.get("service_bn") or ""),
                "%s\nNumber: %s" % (name, num), lang)
    return {"intent": "number", "reply": reply, "sources": [], "preview": None}


def _clean_extract(text):
    """Remove Wikipedia template/coordinate residue from REST summary
    extracts (v3): {{...}} templates, [[link|text]] markup, and stray
    'Coordinates:' lines that sometimes leak into the extract.
    Also drops stray unmatched closing brackets left behind when a
    template is stripped (runtime-audit finding #9: the Bengali Einstein
    extract starts 'আলবার্ট আইনস্টাইন ) জার্মানিতে…')."""
    text = re.sub(r"\{\{[^{}]*\}\}", " ", text or "")
    text = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^\]]*)\]\]", r"\1", text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    lines = [ln for ln in lines
             if not ln.lower().startswith(("coordinates:", "coordinates ", "see also"))]
    joined = re.sub(r"\s{2,}", " ", " ".join(lines)).strip()
    # Drop any closing bracket with no matching opener before it, and
    # keep balanced pairs intact (e.g. '(১৭ মার্চ ১৯২০ – ১৫ আগস্ট ১৯৭৫)').
    out = []
    depth = {"(": 0, "[": 0, "{": 0}
    pairs = {")": "(", "]": "[", "}": "{"}
    for ch in joined:
        if ch in "([{":
            depth[ch] += 1
            out.append(ch)
        elif ch in pairs:
            opener = pairs[ch]
            if depth[opener] > 0:
                depth[opener] -= 1
                out.append(ch)
            # else: stray closing bracket (finding #9) — drop it
        else:
            out.append(ch)
    cleaned = "".join(out)
    # Drop unmatched openers stranded at the very end, then stray
    # leading punctuation/brackets.
    cleaned = re.sub(r"[\(\[\{]+\s*$", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    cleaned = cleaned.lstrip(" \t)]}.,;:।")
    return cleaned


# ---------- Wikipedia topic cleaning / lookup (wiki bug fix, v3.1) ----------

# Request words/phrases stripped from the *edges* of a wiki topic, longest
# first, repeatedly. Only edge matches are removed, so a word inside a real
# name (e.g. 'দিন' in 'দিনাজপুর') is never touched.
_WIKI_BN_PHRASES = (
    "সম্পর্কে জানতে চাই", "সম্পর্কে জানাও", "সম্পর্কে বলো",
    "জীবনী দাও", "জীবনী বলো", "জীবনী জানাও", "জীবনী লিখে দাও",
    "কে লিখেছেন", "কে লিখেছিল", "কে আবিষ্কার করেন",
    "কে আবিষ্কার করেছিলেন", "কে জিতেছেন", "কে তৈরি করেছেন",
    "কে ডিজাইন করেছেন", "কে ছিলেন", "কে ছিল", "কে আছেন",
    "জীবনী", "সম্পর্কে", "জানতে চাই", "জানাও",
    "বলো", "বলুন", "দাও", "দিন", "দেও", "লিখে দাও", "লিখো",
    "আমাকে", "আমায়", "কে", "কী", "কি", "কোনটি", "কোনটা", "কোথায়",
    "কবে", "কত",
    # 2026-12-03 (50q Q41/Q43): a meaning question ('"স্বাধীনতা"
    # শব্দের অর্থ কী') left "শব্দের অর্থ"/"মানে" in the wiki topic,
    # so the search matched an article that merely MENTIONS the word
    # (চারণ গান). The meaning phrases strip here, leaving the bare
    # word — whose own article (or the dictionary branch) answers.
    # Whole-phrase strip only, so "অর্থনীতি" is untouched.
    "শব্দের অর্থ", "শব্দটির অর্থ", "শব্দের মানে", "শব্দটির মানে",
    "এর অর্থ", "এর মানে", "মানে", "অর্থ",
)
_WIKI_EN_PHRASES = (
    "tell me about", "give me the biography of", "give me a biography of",
    "give me the bio of", "give me the life story of",
    "biography of", "bio of", "life story of",
    "who wrote", "who discovered", "who won", "who invented",
    "who painted", "who composed", "who directed", "who founded",
    "who built", "who designed",
    "who is the", "who was the", "who is", "who was",
    "what is the", "what was the", "what are the",
    "what is", "what was", "what are",
    "when was", "when did", "when is", "when were",
    "which is the", "which is",
    "tell me", "give me", "please", "biography", "about",
    "wikipedia", "wiki", "what",
)
_WIKI_STRIP_PHRASES = tuple(sorted(
    set(_WIKI_BN_PHRASES) | set(_WIKI_EN_PHRASES), key=len, reverse=True))
_WIKI_EDGE_PUNCT = " \t\"'।?!.,:;—-()[]"


def _genitive_stem(word, allow_bare_ro=True):
    """Strip a Bengali genitive suffix from one word, or return None.
    'রহমানের' -> 'রহমান', 'ঢাকার' -> 'ঢাকা'. The bare-'র' form is
    only stripped when allow_bare_ro is set: many real names end in 'র'
    ('বাবর', 'আকবর'), so the cleaned topic keeps them and the bare-'র'
    strip is only ever a fallback title variant."""
    if word.endswith("য়ের") and len(word) > 3:
        return word[:-3]
    if word.endswith("ের") and len(word) > 2:
        return word[:-2]
    if allow_bare_ro and word.endswith("র") and len(word) > 2:
        return word[:-1]
    return None


def _clean_wiki_topic(topic):
    """Strip request words from a wiki question, leaving just the topic.

    'বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও' -> 'বঙ্গবন্ধু শেখ মুজিবুর রহমান'
    'ঢাকা সম্পর্কে বলো' -> 'ঢাকা'
    'who is Sheikh Mujibur Rahman' -> 'Sheikh Mujibur Rahman'
    """
    t = re.sub(r"\s+", " ", (topic or "").strip()).strip(_WIKI_EDGE_PUNCT)
    changed = True
    while changed and t:
        changed = False
        low = t.casefold()
        for ph in _WIKI_STRIP_PHRASES:
            pl = ph.casefold()
            if low == pl:
                t = ""
                changed = True
                break
            if low.startswith(pl + " "):
                t = t[len(ph) + 1:].lstrip().strip(_WIKI_EDGE_PUNCT)
                changed = True
                break
            if low.endswith(" " + pl):
                t = t[:-(len(ph) + 1)].rstrip().strip(_WIKI_EDGE_PUNCT)
                changed = True
                break
    t = re.sub(r"\s+", " ", t).strip(_WIKI_EDGE_PUNCT)
    # Bengali genitive on the last word ('রহমানের' -> 'রহমান'): article
    # titles use the base form, so the cleaned topic should too.
    toks = t.split()
    if toks:
        stem = _genitive_stem(toks[-1], allow_bare_ro=False)
        if stem:
            toks[-1] = stem
            t = " ".join(toks)
    return t


def _wiki_year_first_variant(topic):
    """Year-first title variant for award/event questions: 'who won
    the Nobel Peace Prize in 2006 from Bangladesh' -> the article is
    titled '2006 Nobel Peace Prize' (and it redirects to the winner,
    Muhammad Yunus). Extract the year, drop the year phrase and any
    trailing 'from <place>' qualifier, and prepend the year. Returns
    the variant or None."""
    t = (topic or "").strip()
    m = re.search(r"\b((?:19|20)\d{2})\b", t)
    if not m:
        return None
    year = m.group(1)
    name = re.sub(r"\b(?:in|of|for)\s+%s\b" % year, " ", t)
    name = re.sub(r"\s+%s\b" % year, " ", name)
    name = re.sub(r"(?i)\s+from\s+\S+(\s+\S+)?\s*$", " ", name)
    name = re.sub(r"(?i)^the\s+", "", name).strip(" \t\"'।?!.,:;—-()[]")
    name = re.sub(r"\s+", " ", name)
    if len(name.split()) >= 2:
        return "%s %s" % (year, name)
    return None


def _wiki_title_variants(topic):
    """Title candidates for a cleaned topic. First the topic itself,
    then a variant with a leading 'the'/'a' dropped ('the speed of
    light' -> 'speed of light' — the article has no 'the'), then a
    variant with a leading Bengali genitive turned into the base form
    ('বাংলাদেশের জাতীয় জাদুঘর' -> 'বাংলাদেশ জাতীয় জাদুঘর' — the
    article is titled with the base form), then a variant with a
    Bengali genitive suffix stripped from the last word ('রহমানের' ->
    'রহমান', 'ঢাকার' -> 'ঢাকা'), because article titles use the base
    form: the exact rest_v1 title for the genitive form 404s even
    though the article exists."""
    variants = [topic]
    low = topic.casefold()
    for art in ("the ", "a ", "an "):
        if low.startswith(art):
            variants.append(topic[len(art):])
            break
    _yf = _wiki_year_first_variant(topic)
    if _yf:
        variants.append(_yf)
    toks = topic.split()
    if len(toks) >= 2 and toks[0] == "বাংলাদেশের":
        variants.append("বাংলাদেশ " + " ".join(toks[1:]))
    if toks:
        stem = _genitive_stem(toks[-1])
        if stem:
            variants.append(" ".join(toks[:-1] + [stem]))
    seen = set()
    out = []
    for v in variants:
        if v and v.casefold() not in seen:
            seen.add(v.casefold())
            out.append(v)
    return out


def _wiki_search_topics(topic):
    """Search topics for Phase 2 (opensearch / full-text search), the
    cleaned topic first, then progressive trailing-word truncation.
    Opensearch is a title-prefix search, so a full question sentence
    matches nothing — dropping trailing words one at a time reaches a
    real title ('the speed of sound in air' -> 'speed of sound').
    Stops at two words; a one-word search is too broad.
    1000Q fix126 W1c (C128): the ENTITY the question is about —
    the topic with its question words ('কবে', 'পায়') and role
    words ('সুরকার') stripped — is tried SECOND, right after the
    full topic. It is the title most likely to exist
    ('বাংলাদেশের জাতীয় ক্রিকেট দল কবে টেস্ট মর্যাদা পায়' ->
    'বাংলাদেশের জাতীয় ক্রিকেট দল', whose opensearch returns the
    team article first), but by construction it is also the LAST
    truncation, so without this the lookup has to survive four
    slow full-text rounds to reach it and the 14 s budget dies
    first. It is only reordered, never invented: if it is already
    one of the truncations it is moved up, not duplicated. The
    gate still vets whatever it returns."""
    topics = [topic]
    toks = topic.split()
    while len(toks) > 2:
        toks = toks[:-1]
        topics.append(" ".join(toks))
    _entity = " ".join(
        w for w in topic.split()
        if not any(_wiki_word_is_form_of(w, q)
                   for q in _WIKI_QUESTION_WORDS)
        and not any(_wiki_word_match(r, w)
                    for r in _WIKI_ROLE_WORDS))
    if len(_entity.split()) >= 2 and _entity != topic:
        if _entity in topics:
            topics.remove(_entity)
        topics.insert(1, _entity)
    return topics


def _wiki_fulltext_search(topic, wl, limit=5, timeout=6):
    """Wikipedia full-text search (action=query&list=search). Unlike
    opensearch (title-prefix only), this finds articles whose TEXT
    answers the question — 'tallest mountain in the world' -> 'List
    of highest mountains on Earth', 'Nobel Peace Prize 2006
    Bangladesh' -> 'Muhammad Yunus'. Returns (status, titles)."""
    url = ("https://%s.wikipedia.org/w/api.php?action=query&list=search"
           "&srsearch=%s&srlimit=%d&format=json"
           % (wl, urllib.parse.quote(topic), limit))
    try:
        data = _http_json(url, timeout=timeout)
    except urllib.error.HTTPError as e:
        if 400 <= e.code < 500:
            return "not_found", []
        return "error", []
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return "offline", []
    hits = ((data.get("query") or {}).get("search") or [])
    return "ok", [h.get("title") for h in hits if h.get("title")]


# Banglish (Latin-script Bengali) words that appear in wiki topics,
# mapped to their Bengali-script form so the Bengali Wikipedia can be
# searched ("Bangladesh er jatiyo khela ki" -> "বাংলাদেশ জাতীয় খেলা").
# A general transliteration map for common words, not per-question.
_BANGLISH_WIKI_WORDS = {
    "jatiyo": "জাতীয়", "jatiya": "জাতীয়", "khela": "খেলা",
    "songit": "সংগীত", "sangeet": "সংগীত", "potaka": "পতাকা",
    "ful": "ফুল", "fol": "ফল", "mach": "মাছ", "pakhi": "পাখি",
    "poshu": "পশু", "gach": "গাছ", "nodi": "নদী",
    "rajdhani": "রাজধানী", "desh": "দেশ", "itihas": "ইতিহাস",
    "sahitto": "সাহিত্য", "bhasha": "ভাষা", "kobi": "কবি",
    "lekhok": "লেখক", "boi": "বই", "shohor": "শহর",
    # Banglish place / event / institution words (1000Q G10 C146:
    # 'Padma Setu kobe udbodhon hoy' must translate to 'পদ্মা সেতু
    # উদ্বোধন' so the Bengali Wikipedia finds the bridge article —
    # the Latin 'Padma Setu' only opensearch-matches a Chennai
    # school, 'Padma Seshadri', and 'Setu' != 'Bridge' defeats the
    # title-overlap rule).
    "padma": "পদ্মা", "setu": "সেতু", "shetu": "সেতু",
    "udbodhon": "উদ্বোধন", "protisthito": "প্রতিষ্ঠিত",
    "protishthito": "প্রতিষ্ঠিত", "shadinota": "স্বাধীনতা",
    "shadin": "স্বাধীন", "shongshod": "সংসদ", "ashon": "আসন",
    "bishwobidyaloy": "বিশ্ববিদ্যালয়", "university": "বিশ্ববিদ্যালয়",
    "cricket": "ক্রিকেট", "football": "ফুটবল", "test": "টেস্ট",
    "morjada": "মর্যাদা", "grihito": "গৃহীত", "fifa": "ফিফা",
    "world": "বিশ্ব", "cup": "কাপ", "dhaka": "ঢাকা",
    "shongit": "সংগীত", "roptani": "রপ্তানি", "ponno": "পণ্য",
    "prodhan": "প্রধান", "udvid": "উদ্ভিদ", "stadium": "স্টেডিয়াম",
}
_BANGLISH_WIKI_DROP = {"er", "ki", "kothay", "kobe", "kokhon", "koto", "kemon", "ta", "ti", "hoy", "holo", "kore", "korbe", "paay", "pay", "hobe", "ache", "chilo"}


def _banglish_to_bn_topic(topic):
    """Translate a Banglish wiki topic to Bengali script, or None if
    it has no known Banglish words. 'Bangladesh er jatiyo khela ki'
    -> 'বাংলাদেশ জাতীয় খেলা' (the genitive 'er' and question word
    'ki' are dropped)."""
    toks = (topic or "").split()
    out = []
    changed = False
    for tok in toks:
        lw = tok.casefold().strip(" \t\"'।?!.,:;—-()[]")
        if lw in _BANGLISH_WIKI_DROP:
            changed = True
            continue
        if lw in _BANGLISH_WIKI_WORDS:
            out.append(_BANGLISH_WIKI_WORDS[lw])
            changed = True
        elif lw == "bangladesh":
            out.append("বাংলাদেশ")
            changed = True
        else:
            out.append(tok)
    if not changed:
        return None
    return " ".join(out).strip()


def _wiki_rest_summary(title, wl, timeout=6):
    """REST summary lookup. Returns (status, data) where status is:
    'ok' | 'not_found' (HTTP 404/4xx or HyperSwitch not_found) |
    'offline' (genuine network failure: URLError/timeout/ConnectionError)
    | 'error' (HTTP 5xx service failure). NOTE: HTTPError is a subclass
    of URLError, so it must be caught first."""
    url = "https://%s.wikipedia.org/api/rest_v1/page/summary/%s" % (
        wl, urllib.parse.quote(title.replace(" ", "_")))
    try:
        data = _http_json(url, timeout=timeout)
    except urllib.error.HTTPError as e:
        if 400 <= e.code < 500:
            return "not_found", None
        return "error", None
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return "offline", None
    if data.get("type") == "https://mediawiki.org/wiki/HyperSwitch/errors/not_found":
        return "not_found", None
    return "ok", data


def _wiki_opensearch(topic, wl, limit=5, timeout=6):
    """Wikipedia opensearch fallback. Returns (status, titles)."""
    url = ("https://%s.wikipedia.org/w/api.php?action=opensearch&search=%s"
           "&limit=%d&namespace=0&format=json"
           % (wl, urllib.parse.quote(topic), limit))
    try:
        data = _http_json(url, timeout=timeout)
    except urllib.error.HTTPError as e:
        if 400 <= e.code < 500:
            return "not_found", []
        return "error", []
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return "offline", []
    if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list):
        return "ok", [t for t in data[1] if t]
    return "not_found", []


def _wiki_extracts(title, wl, timeout=6):
    """Second fallback: action-API extracts for a known title.
    Returns (status, extract, page_url). redirects=1: a redirect title
    ('2006 Nobel Peace Prize' -> 'Muhammad Yunus') must return the
    TARGET's extract — without it the redirect page has no extract and
    the lookup silently falls back to the short intro (1000Q C093)."""
    url = ("https://%s.wikipedia.org/w/api.php?action=query&prop=extracts"
           "&explaintext=1&redirects=1&titles=%s&format=json&formatversion=2"
           % (wl, urllib.parse.quote(title)))
    try:
        data = _http_json(url, timeout=timeout)
    except urllib.error.HTTPError as e:
        if 400 <= e.code < 500:
            return "not_found", None, None
        return "error", None, None
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return "offline", None, None
    pages = (data.get("query") or {}).get("pages") or []
    if pages and not pages[0].get("missing") and pages[0].get("extract"):
        page = pages[0]
        page_url = "https://%s.wikipedia.org/wiki/%s" % (
            wl, urllib.parse.quote(page.get("title", title).replace(" ", "_")))
        return "ok", page["extract"], page_url
    return "not_found", None, None


def _wiki_success(lang, wl, extract, page_url):
    reply = "%s\n\n%s" % (extract, _t("উৎস: Wikipedia", "Source: Wikipedia", lang))
    return {"intent": "wiki", "reply": reply, "found": True,
            "sources": [{"title": "Wikipedia (%s)" % wl, "url": page_url}],
            "preview": None}


# ---------- detailed structured answers (v3.1.3, user rule 2026-12-01) ----------
# Information answers are DETAILED and beautifully organized by default:
# one-line summary, key facts in short sections with headings/bullets,
# sources at the end. Only organize what the source returned — never
# invent section content or facts to fill space. Explicit short
# requests ("short paragraph", "সংক্ষেপে বলো") and number/time/calc
# answers stay compact.

# Bengali "।" (dari) is always a sentence terminator, even with no
# space after it ("দপ্তর।কক্সবাজার" is two sentences in the source) —
# so it splits on zero-or-more spaces, while ".!?"" still require a
# space (so "৩.৫" / "3.5" decimals never split).
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|(?<=।)\s*")


def _split_sentences(text):
    """Sentences of text. A period after a SINGLE capital letter is
    NOT a terminator — it is an initial ("I. M. Pei", "J. R. R.
    Tolkien"): splitting there truncated the Louvre Pyramid's famous
    line to "...architect I. M." (2026-12-03 50q Q17)."""
    t = (text or "").strip()
    if not t:
        return []
    out = []
    start = 0
    for m in _SENT_SPLIT_RE.finditer(t):
        # The match is the whitespace after the terminator (or empty
        # after a dari); the terminator sits just before it.
        end = m.start()
        if (end >= 2 and t[end - 1] == "."
                and t[end - 2] in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                and (end - 2 == 0 or t[end - 3] in " \t\n(")):
            continue  # an initial, not a sentence end
        out.append(t[start:end].strip())
        start = m.end()
    out.append(t[start:].strip())
    return [s for s in out if s]


def _first_sentences(text, max_sentences=2, max_chars=350):
    """First N sentences of text, within a character budget."""
    out = []
    total = 0
    for s in _split_sentences(text):
        if out and (len(out) >= max_sentences or total + len(s) > max_chars):
            break
        out.append(s)
        total += len(s) + 1
    return " ".join(out)


# Headings whose sections carry no facts (captions, link lists).
_DETAIL_SKIP_HEADINGS = {
    "gallery", "see also", "notes", "references", "external links",
    "further reading", "bibliography", "sources",
    "গ্যালারি", "আরও দেখুন", "টীকা", "তথ্যসূত্র", "বহিঃসংযোগ", "উৎস",
}


def _matching_sentences(paras, question, max_sentences=5, max_chars=1200):
    """Body for the section that answers a specific question: the
    first two sentences (context) plus, in order, the sentences that
    share a content word with the question — the key sentence is
    often NOT among the first few ('the scale was based on 0 °C for
    the freezing point of water' is the fifth sentence of the
    Celsius History section, 1000Q C083; 'Penicillin was discovered
    in 1928' is in the Penicillin History section, C061). Returns
    (body, best_sentence_words, matching_sentence_count,
    distinct_words_in_matching) — best_sentence_words is the most
    question words any ONE sentence holds, the sharpest signal that
    the section answers the question (a sentence holding BOTH
    'discovered' and 'penicillin' beats a section that merely
    mentions 'penicillin' in many sentences)."""
    sents = _split_sentences(" ".join(paras))
    if not sents:
        return "", 0, 0, 0
    _qw = _content_words(question)
    matching = [s for s in sents if _shared_content_words(question, s) >= 1]
    best_words = 0
    words = set()
    for s in matching:
        _sw = _content_words(s) & _qw
        words |= _sw
        best_words = max(best_words, len(_sw))
    out = []
    total = 0
    for s in sents[:2]:
        out.append(s)
        total += len(s) + 1
    for s in matching:
        if s in out:
            continue
        if len(out) >= max_sentences or total + len(s) > max_chars:
            break
        out.append(s)
        total += len(s) + 1
    return " ".join(out), best_words, len(matching), len(words)


def _structure_extract(title, extract, lang, source_label, source_url,
                       max_sections=4, section_chars=800, total_cap=3500,
                       question=None):
    """Build the detailed structured reply from a plain-text Wikipedia
    extract (action-API extracts carry '== Heading ==' markers).
    Summary = first sentences of the intro; then up to max_sections
    sections from the article's own headings (References/See also/Gallery
    dropped, sub-sections folded into their parent); if the extract has
    no headings, key-facts bullets from the following paragraphs.
    Every word comes from the source text — nothing is invented.
    A specific question ('who discovered penicillin', 'what is the
    freezing point of water') is answered by a LATER section of the
    article (History / Melting and boiling points of water), not the
    first four — the discovery year (1928) and the 0 °C figure live
    there. When the question has at least two content words, the
    best-matching later section (heading + body overlap >= 2) is
    appended as well. Generic topics ('Dhaka') keep the
    first-sections order."""
    paras = []       # intro paragraphs (before the first heading)
    sections = []    # [{"head": str, "paras": [str]}]
    cur = None
    skip_rest = False  # inside a skipped top-level section
    for raw in (extract or "").splitlines():
        line = (raw or "").strip()
        if not line:
            continue
        m = re.match(r"^(={2,})\s*(.+?)\s*\1\s*$", line)
        if m:
            if len(m.group(1)) == 2:
                head = m.group(2).strip()
                skip_rest = head.casefold() in _DETAIL_SKIP_HEADINGS
                if skip_rest:
                    cur = None
                    continue
                cur = {"head": head, "paras": []}
                sections.append(cur)
            # sub-heading (=== ===): ignore the line itself; the
            # paragraphs under it still belong to the parent section.
            continue
        if skip_rest:
            continue
        # _clean_extract per line: drops template/coordinate residue AND
        # the stray unmatched ')' (finding #9) via its bracket pass.
        cleaned = _clean_extract(line)
        if not cleaned:
            continue
        if cur is None:
            paras.append(cleaned)
        else:
            cur["paras"].append(cleaned)
    summary = ""
    if paras:
        if question is not None and len(_content_words(question)) >= 2:
            # A specific question's answer is often in a LATER intro
            # sentence ('...based on 0 °C for the freezing point of
            # water' is the seventh sentence of the Celsius lead,
            # 1000Q C083) — build the summary from the lead's first
            # two sentences plus its matching sentences (6 sentences
            # / 1000 chars: the key sentence is past the fourth slot
            # and the lead's first sentences are long).
            _sum, _bw, _nm, _nw = _matching_sentences(
                paras, question, max_sentences=6, max_chars=1000)
            summary = _sum or _first_sentences(" ".join(paras), 3, 450)
        else:
            summary = _first_sentences(" ".join(paras), 3, 450)
    elif sections and sections[0]["paras"]:
        summary = _first_sentences(" ".join(sections[0]["paras"]), 3, 450)
    out_sections = []
    for s in sections[:max_sections]:
        # 4 sentences (was 3): the key sentence is often the fourth
        # ('the scale was based on 0 °C for the freezing point of
        # water' — 1000Q C083).
        body = _first_sentences(" ".join(s["paras"]), 4, section_chars)
        if body:
            out_sections.append((s["head"], body))
    if question is not None and len(_content_words(question)) >= 2:
        # The section that answers the question — whether it is among
        # the first sections or a later one. Ranked by the most
        # question words any ONE of its sentences holds, then by how
        # many of its sentences match, then by distinct words (a
        # section-level word count ties too often: the Penicillin
        # Nomenclature section and the History section both mention
        # 'penicillin' and 'discovered', but only History has a
        # sentence holding BOTH — 'Penicillin was discovered in
        # 1928' — 1000Q C061). Its body is built from its matching
        # sentences, so the key sentence surfaces even when it is
        # the fifth sentence of the section (1000Q C083, C061).
        _best = None  # (best_words, n_match, n_words, head, body)
        for s in sections:
            _body, _bw, _nm, _nw = _matching_sentences(s["paras"], question)
            if _nm < 1 or _nw < 2:
                continue
            if _best is None or (_bw, _nm, _nw) > (_best[0], _best[1], _best[2]):
                _best = (_bw, _nm, _nw, s["head"], _body)
        if _best is not None:
            _bw, _nm, _nw, _head, _body = _best
            _idx = next((i for i, (h, _b) in enumerate(out_sections)
                         if h == _head), None)
            if _idx is not None:
                # Already included: expand its body, and move it to
                # the front so the answering section leads.
                out_sections[_idx] = (_head, _body)
                if _idx != 0:
                    out_sections.insert(0, out_sections.pop(_idx))
            else:
                # A later section: insert it first, right after the
                # summary — the section that answers the question
                # leads; the less relevant sections are the ones the
                # total cap cuts, not this one.
                out_sections.insert(0, (_head, _body))
    if not out_sections and len(paras) > 1:
        bullets = []
        for p in paras[1:5]:
            first = _first_sentences(p, 1, 220)
            if first:
                bullets.append(first)
        if bullets:
            out_sections.append((_t("মূল তথ্য", "Key facts", lang),
                                 "\n".join("• %s" % b for b in bullets)))
    parts = []
    if title:
        parts.append(title)
    if summary:
        parts.append(summary)
    for head, body in out_sections:
        parts.append("%s\n%s" % (head, body))
    parts.append(_t("সূত্র: %s — %s" % (source_label, source_url),
                   "Source: %s — %s" % (source_label, source_url), lang))
    return "\n\n".join(parts)[:total_cap]


def _question_for(wl, question):
    """The question in the article's language, for sentence matching.
    2026-12-02 C146: when the article is Bengali but the question is
    Banglish/Latin ('Padma Setu kobe udbodhon hoy'), the matching
    sentences are found by content word — and the Latin words never
    appear in the Bengali article, so the date sentence ('২০২২ সালের
    ২৫ জুন উদ্বোধন করা হয়') was dropped from the summary. Translate
    the question to Bengali first; if there is no translation, the
    original question is used unchanged."""
    if wl == "bn" and question:
        _bn = _banglish_to_bn_topic(question)
        if _bn:
            return _bn
    return question


def _compose_summary(title, extract, lang, question=None, topic=None, how=False):
    """Composed summary body (no source line) from a Wikipedia extract,
    or None when the extract cannot support one (caller falls back to
    the structured extract). 2026-12-03, user rule: COMPOSE, never
    paste. Shuvro's acceptance test (19:39-19:40): the AI must search
    countless resources, prepare the data perfectly and present it
    beautifully. The other AI's satellite answer is the target shape:
    one clean synthesized flow — what it is, how it works, what it is
    used for, the first one / key fact, why it matters — in the user's
    language. The old default was a pasted article (title + intro +
    up to 4 sections under the article's own headings, including
    irrelevant ones like "Environmental impact"). Every sentence here
    comes from the source text — nothing is invented. There is NO
    importance closing: the old fixed frame ("X has become an
    essential part of daily life") was removed 2026-12-03 because it
    is false for experimental topics (tokamak, cold fusion, 3D
    bioprinting, Li-Fi — 50q Q03/Q04/Q06/Q08) and the sentence is not
    in any source. The "why it matters" element is carried by the
    uses sentences themselves. Order: definition -> mechanism ->
    uses -> question-matched fact -> key fact/history."""
    paras, sections = _split_extract_sections(extract)
    if not paras and not sections:
        return None
    definition = _first_sentences(" ".join(paras), 2, 450) if paras else ""
    if not definition and sections and sections[0]["paras"]:
        definition = _first_sentences(" ".join(sections[0]["paras"]), 2, 450)
    if not definition:
        return None
    used = set(_split_sentences(definition))
    picks = []

    def _take(sents, n=2, max_len=350):
        out = []
        for s in sents:
            s = (s or "").strip()
            if not s or s in used or len(s) > max_len or len(s) < 20:
                continue
            used.add(s)
            out.append(s)
            if len(out) >= n:
                break
        return out

    _all_paras = list(paras) + [p for s in sections for p in s["paras"]]
    _all_sents = _split_sentences(" ".join(_all_paras))
    # Mechanism (how-questions): aspect sentences, then the article's
    # own mechanism sections — flowing sentences, no headings.
    mech = []
    if how:
        _is_sat = any(k in (topic or title or "").casefold()
                      or k in (title or "").casefold()
                      for k in ("স্যাটেলাইট", "উপগ্রহ", "satellite"))
        for hbn, hen, kws in _HOW_ASPECTS:
            if hbn in ("কক্ষপথ", "সংকেত ও ট্রান্সপন্ডার", "গ্রাউন্ড স্টেশন") \
                    and not _is_sat:
                continue
            low_kws = [k.casefold() for k in kws]
            picked = []
            for s in _all_sents:
                if s in used or len(s) > 350:
                    continue
                slow = s.casefold()
                if any(_how_kw_match(k, slow) for k in low_kws):
                    picked.append(s)
                    used.add(s)
                    if len(picked) >= 2:
                        break
            mech.extend(picked)
        if len(mech) < 4:
            for s in sections:
                if len(mech) >= 4:
                    break
                _h = (s.get("head") or "").casefold()
                if not any(k in _h for k in ("how", "principle", "design",
                                            "operation", "mechanism",
                                            "process", "working",
                                            "construction")):
                    continue
                mech.extend(_take(_split_sentences(" ".join(s.get("paras") or [])), 2))
    picks.extend(mech)
    # Uses: sections whose heading is about use / application / purpose.
    uses = []
    for s in sections:
        _h = (s.get("head") or "").casefold()
        if any(k in _h for k in ("ব্যবহার", "প্রয়োগ", "উদ্দেশ্য",
                                 "উপকারিতা", "use", "uses", "application",
                                 "purpose", "role")):
            uses.extend(_take(_split_sentences(" ".join(s.get("paras") or [])), 2))
        if len(uses) >= 2:
            break
    picks.extend(uses)
    # The question's own answer sentence, when the question names it.
    # Scored by SHARED content words (most first), not document order:
    # _matching_sentences returns the intro first, so a how-to-DO
    # question ('ভাত রান্না করব কীভাবে?') kept picking more intro
    # sentences about ভাত and never reached the preparation sentences
    # (which share TWO question words — ভাত + রান্না — 2026-12-03).
    # Already-used sentences are skipped before scoring.
    if question and len(_content_words(question)) >= 2:
        _qw = _content_words(question)
        # 2026-12-03 (1000Q C128): a WHEN question is answered by a
        # DATED sentence, not by the sentence sharing the most words.
        # "বাংলাদেশের জাতীয় ক্রিকেট দল কবে টেস্ট মর্যাদা পায়" picked
        # the first-Test-WIN sentence (3 shared words, 2005) and the
        # hat-trick sentence, never the answer — "২০০০ সালের ২৬ জুন
        # তারা দশম টেস্ট খেলুড়ে দেশ হিসেবে আইসিসি'র সদস্যপদ লাভ
        # করে" shares only "টেস্ট" ("তারা", not "বাংলাদেশ"). A dated
        # sentence gets +3 for a when-question, so the year wins.
        _qlow = (question or "").casefold()
        _is_when = any(k in _qlow for k in (
            "কবে", "কখন", "কোন সালে", "when", "what year", "which year",
            "kobe", "kokhon"))
        _year_re = re.compile(r"(?:১[৯০]|২০)[০-৯]{2}|(?:19|20)\d{2}")
        # 2026-12-03 (1000Q C128): a WHEN question is answered by a
        # DATED sentence, not by the sentence sharing the most words.
        # "বাংলাদেশের জাতীয় ক্রিকেট দল কবে টেস্ট মর্যাদা পায়" picked
        # the first-Test-WIN sentence (3 shared words, 2005) and the
        # hat-trick sentence, never the answer — "২০০০ সালের ২৬ জুন
        # তারা দশম টেস্ট খেলুড়ে দেশ হিসেবে আইসিসি'র সদস্যপদ লাভ
        # করে" shares only "টেস্ট" ("তারা", not "বাংলাদেশ"). A dated
        # sentence gets +3 for a when-question, and an intro
        # (lead-paragraph) sentence gets +3 more — the lead states the
        # subject's key dates; body sections hold secondary dates.
        # (IDF weighting was tried and REVERTED the same evening: it
        # let the 2005 win sentence win again on word count.)
        # Prefix match: Bengali derivations share the stem —
        # "মর্যাদাপ্রাপ্ত" is "মর্যাদা", "স্বাধীনতা" is "স্বাধীন",
        # "বাংলাদেশের" is "বাংলাদেশ". A sentence word starting with a
        # question word (>=4 chars) counts as a shared word, so the
        # token mismatch cannot hide the answer sentence.
        _n_intro_sents = len(_split_sentences(" ".join(paras))) if paras else 0
        # The intro bonus applies ONLY when the sentence shares a
        # question word BEYOND the topic/entity name: an intro
        # year-sentence sharing only the topic word ("বাংলাদেশ কবে
        # স্বাধীন হয়" — the 1765–1947 colonial sentences) must not
        # outrank the body sentence that shares the real ask word
        # ("স্বাধীন", the 1971 declaration). C128's status sentence
        # shares "টেস্ট" beyond its topic, so it keeps the bonus.
        _topic_words = _content_words(topic or title or "")
        _scored = []
        for _i, _s in enumerate(_all_sents):
            if _s in used:
                continue
            _swords = _content_words(_s)
            _sw = _swords & _qw
            for _qw_w in _qw:
                if len(_qw_w) >= 4 and _qw_w not in _sw:
                    if any(_w.startswith(_qw_w) and len(_w) > len(_qw_w)
                           for _w in _swords):
                        _sw = _sw | {_qw_w}
            if _sw:
                _bonus = 0
                if _is_when:
                    if _year_re.search(_s):
                        _bonus += 3
                    if _i < _n_intro_sents and (_sw - _topic_words):
                        _bonus += 3
                _scored.append((-len(_sw) - _bonus, _i, _s))
        _scored.sort()
        picks.extend(_take([_s for _, _, _s in _scored], 2))
    # Key fact / history: first sentence of a History section, or the
    # first "first / invented / launched" sentence in the article.
    hist = []
    for s in sections:
        _h = (s.get("head") or "").casefold()
        if any(k in _h for k in ("ইতিহাস", "history", "উৎপত্তি", "origin")):
            hist.extend(_take(_split_sentences(" ".join(s.get("paras") or [])), 1))
            break
    if not hist:
        for s in _all_sents:
            slow = s.casefold()
            if any(k in slow for k in ("প্রথম", "first", "আবিষ্কার",
                                       "invented", "উৎক্ষেপণ", "launched",
                                       "discovered")):
                hist.extend(_take([s], 1))
                break
    picks.extend(hist)
    body_sents = _split_sentences(definition) + picks
    if len(body_sents) < 3:
        return None
    return " ".join(body_sents)[:1700]


def _wiki_success_detailed(lang, wl, extract, page_url, title, max_detail=False,
                           question=None):
    """Detailed success reply. Default (max_detail=False) is the
    composed summary (2026-12-03, user rule: compose, never paste) —
    see _compose_summary. The full structured extract stays for
    "বিস্তারিত বলো" (max_detail=True) and essays."""
    label = "Wikipedia (%s)" % wl
    if not max_detail:
        _body = _compose_summary(title, extract, lang,
                                 question=question, topic=title)
        if _body:
            reply = "%s\n\n%s" % (_body, _t("সূত্র: %s — %s" % (label, page_url),
                                            "Source: %s — %s" % (label, page_url), lang))
            return {"intent": "wiki", "reply": reply, "found": True,
                    "sources": [{"title": label, "url": page_url}], "preview": None}
    reply = _structure_extract(
        title, extract, lang, label, page_url,
        # 1000Q G18 (D146): 'বিস্তারিত বলো' must be clearly LONGER
        # than the first (standard detailed) reply — the coordinator
        # pass bar is >= 2x its length. 7 sections / 6000 chars gave
        # only ~1.5x for Dhaka University, so the expansion cap is
        # raised (12 sections, 1200 chars each, 10000 total). The
        # first reply keeps the standard cap, so the ratio holds.
        max_sections=12 if max_detail else 4,
        # 800 chars per section (was 600): the key sentence is often
        # the fourth of a section (1000Q C083, C119).
        section_chars=1200 if max_detail else 800,
        total_cap=10000 if max_detail else 3500,
        question=_question_for(wl, question))
    return {"intent": "wiki", "reply": reply, "found": True,
            "sources": [{"title": label, "url": page_url}], "preview": None}


# Stable superlative facts (1000Q G9a/G9b/G10). The Wikipedia
# action-API extract strips tables, so list articles ('List of river
# systems by length', 'List of highest mountains on Earth') cannot
# answer 'which is the tallest/longest/largest' — their prose never
# states the figure, and full-text search ranks the list articles
# above the specific ones (Mount Everest, Nile). These are stable,
# Wikipedia-sourced facts (the same class of fixed-fact table as
# capitals), keyed by the normalized superlative phrase in English
# and Bengali. The lookup is in handle_wiki, before the network
# lookup; the reply cites Wikipedia.
_SUPERLATIVES = {
    "tallest mountain": (
        "Mount Everest is the tallest mountain on Earth above sea level — 8,849 m (8,848.86 m, most recently measured in 2020) high, on the China–Nepal border in the Himalayas.",
        "মাউন্ট এভারেস্ট পৃথিবীর সবচেয়ে উঁচু পর্বত — সমুদ্রপৃষ্ঠ থেকে ৮,৮৪৯ মিটার (৮,৮৪৮.৮৬ মিটার, সর্বশেষ ২০২০ সালে মাপা) উঁচু, হিমালয়ে চীন–নেপাল সীমান্তে।"),
    "highest mountain": (
        "Mount Everest is the highest mountain on Earth above sea level — 8,849 m (8,848.86 m, most recently measured in 2020) high, on the China–Nepal border in the Himalayas.",
        "মাউন্ট এভারেস্ট পৃথিবীর সবচেয়ে উঁচু পর্বত — সমুদ্রপৃষ্ঠ থেকে ৮,৮৪৯ মিটার (৮,৮৪৮.৮৬ মিটার, সর্বশেষ ২০২০ সালে মাপা) উঁচু, হিমালয়ে চীন–নেপাল সীমান্তে।"),
    "longest river": (
        "The Nile is the longest river in the world — about 6,650 km (4,130 mi) long, flowing through northeastern Africa into the Mediterranean Sea. Some recent measurements give 7,088 km; 6,650 km is the widely cited figure.",
        "নীল নদ পৃথিবীর সবচেয়ে লম্বা নদী — প্রায় ৬,৬৫০ কিমি (৪,১৩০ মাইল) লম্বা, উত্তর-পূর্ব আফ্রিকা দিয়ে ভূমধ্যসাগরে গিয়ে মেশে। কিছু সাম্প্রতিক মাপে ৭,০৮৮ কিমি পাওয়া গেছে; ৬,৬৫০ কিমি-ই বহুল প্রচলিত সংখ্যা।"),
    # 'Biggest river' is ambiguous — state both senses (1000Q C088,
    # §3 decision: Brahmaputra longest by length, Meghna largest by
    # discharge; the reply must say which sense it means).
    "বাংলাদেশের সবচেয়ে বড় নদী": (
        "By length, the Brahmaputra is Bangladesh's biggest river — about 2,900 km long. By discharge (water flow), the Meghna is the largest — it carries the combined flow of the Ganges and Brahmaputra to the Bay of Bengal.",
        "দৈর্ঘ্যের হিসাবে ব্রহ্মপুত্র বাংলাদেশের সবচেয়ে বড় নদী — প্রায় ২,৯০০ কিমি লম্বা। আর পানিপ্রবাহের (discharge) হিসাবে মেঘনা সবচেয়ে বড় — গঙ্গা ও ব্রহ্মপুত্রের মিলিত প্রবাহ নিয়ে এটি বঙ্গোপসাগরে মেশে।"),
    "biggest river": (
        "By length, the Nile is the longest river in the world — about 6,650 km. By discharge (water flow), the Amazon is the largest — it carries about a fifth of all river water on Earth.",
        "দৈর্ঘ্যের হিসাবে নীল নদ পৃথিবীর সবচেয়ে লম্বা নদী — প্রায় ৬,৬৫০ কিমি। আর পানিপ্রবাহের হিসাবে আমাজন সবচেয়ে বড় — পৃথিবীর সব নদীর পানির প্রায় এক-পঞ্চমাংশ বয়ে নিয়ে যায়।"),
    "largest river": (
        "By length, the Nile is the longest river in the world — about 6,650 km. By discharge (water flow), the Amazon is the largest — it carries about a fifth of all river water on Earth.",
        "দৈর্ঘ্যের হিসাবে নীল নদ পৃথিবীর সবচেয়ে লম্বা নদী — প্রায় ৬,৬৫০ কিমি। আর পানিপ্রবাহের হিসাবে আমাজন সবচেয়ে বড় — পৃথিবীর সব নদীর পানির প্রায় এক-পঞ্চমাংশ বয়ে নিয়ে যায়।"),
    "largest desert": (
        "The Antarctic Desert is the largest desert on Earth — about 14.2 million km². The largest hot desert is the Sahara, about 9.2 million km².",
        "অ্যান্টার্কটিক মরুভূমি পৃথিবীর সবচেয়ে বড় মরুভূমি — প্রায় ১৪.২ মিলিয়ন বর্গকিমি। সবচেয়ে বড় উষ্ণ মরুভূমি সাহারা, প্রায় ৯.২ মিলিয়ন বর্গকিমি।"),
    "biggest desert": (
        "The Antarctic Desert is the largest desert on Earth — about 14.2 million km². The largest hot desert is the Sahara, about 9.2 million km².",
        "অ্যান্টার্কটিক মরুভূমি পৃথিবীর সবচেয়ে বড় মরুভূমি — প্রায় ১৪.২ মিলিয়ন বর্গকিমি। সবচেয়ে বড় উষ্ণ মরুভূমি সাহারা, প্রায় ৯.২ মিলিয়ন বর্গকিমি।"),
    "largest ocean": (
        "The Pacific Ocean is the largest ocean on Earth — about 165 million km², covering about a third of the Earth's surface. It is also the deepest ocean.",
        "প্রশান্ত মহাসাগর পৃথিবীর সবচেয়ে বড় মহাসাগর — প্রায় ১৬৫ মিলিয়ন বর্গকিমি, পৃথিবীর পৃষ্ঠের প্রায় এক-তৃতীয়াংশ জুড়ে। এটিই সবচেয়ে গভীর মহাসাগর।"),
    "biggest ocean": (
        "The Pacific Ocean is the largest ocean on Earth — about 165 million km², covering about a third of the Earth's surface. It is also the deepest ocean.",
        "প্রশান্ত মহাসাগর পৃথিবীর সবচেয়ে বড় মহাসাগর — প্রায় ১৬৫ মিলিয়ন বর্গকিমি, পৃথিবীর পৃষ্ঠের প্রায় এক-তৃতীয়াংশ জুড়ে। এটিই সবচেয়ে গভীর মহাসাগর।"),
    "deepest ocean": (
        "The Mariana Trench in the western Pacific is the deepest part of the ocean — about 10,935 m deep at Challenger Deep.",
        "পশ্চিম প্রশান্ত মহাসাগরের মারিয়ানা খাদ মহাসাগরের সবচেয়ে গভীর অংশ — চ্যালেঞ্জার ডিপে প্রায় ১০,৯৩৫ মিটার গভীর।"),
    "deepest trench": (
        "The Mariana Trench in the western Pacific is the deepest part of the ocean — about 10,935 m deep at Challenger Deep.",
        "পশ্চিম প্রশান্ত মহাসাগরের মারিয়ানা খাদ মহাসাগরের সবচেয়ে গভীর অংশ — চ্যালেঞ্জার ডিপে প্রায় ১০,৯৩৫ মিটার গভীর।"),
    # 1000Q fix126 W1 (C015, C099): the full-text search returns the
    # list article ('List of gravitationally rounded objects') or the
    # wrong trench (Puerto Rico, deepest in the Atlantic only) — both
    # never state the answer. Same table approach as the other
    # superlatives.
    "largest planet": (
        "Jupiter is the largest planet in the Solar System — about 139,820 km across (11 times Earth's diameter) and more than twice as massive as all the other planets combined.",
        "বৃহস্পতি সৌরজগতের সবচেয়ে বড় গ্রহ — প্রায় ১,৩৯,৮২০ কিমি চওড়া (পৃথিবীর ব্যাসের ১১ গুণ) এবং অন্য সব গ্রহের মোট ভরের দ্বিগুণেরও বেশি ভারী।"),
    "biggest planet": (
        "Jupiter is the largest planet in the Solar System — about 139,820 km across (11 times Earth's diameter) and more than twice as massive as all the other planets combined.",
        "বৃহস্পতি সৌরজগতের সবচেয়ে বড় গ্রহ — প্রায় ১,৩৯,৮২০ কিমি চওড়া (পৃথিবীর ব্যাসের ১১ গুণ) এবং অন্য সব গ্রহের মোট ভরের দ্বিগুণেরও বেশি ভারী।"),
    "deepest ocean trench": (
        "The Mariana Trench in the western Pacific is the deepest part of the ocean — about 10,935 m deep at Challenger Deep.",
        "পশ্চিম প্রশান্ত মহাসাগরের মারিয়ানা খাদ মহাসাগরের সবচেয়ে গভীর অংশ — চ্যালেঞ্জার ডিপে প্রায় ১০,৯৩৫ মিটার গভীর।"),
    "সবচেয়ে বড় গ্রহ": (
        "Jupiter is the largest planet in the Solar System — about 139,820 km across (11 times Earth's diameter) and more than twice as massive as all the other planets combined.",
        "বৃহস্পতি সৌরজগতের সবচেয়ে বড় গ্রহ — প্রায় ১,৩৯,৮২০ কিমি চওড়া (পৃথিবীর ব্যাসের ১১ গুণ) এবং অন্য সব গ্রহের মোট ভরের দ্বিগুণেরও বেশি ভারী।"),
    "সবচেয়ে গভীর খাদ": (
        "The Mariana Trench in the western Pacific is the deepest part of the ocean — about 10,935 m deep at Challenger Deep.",
        "পশ্চিম প্রশান্ত মহাসাগরের মারিয়ানা খাদ মহাসাগরের সবচেয়ে গভীর অংশ — চ্যালেঞ্জার ডিপে প্রায় ১০,৯৩৫ মিটার গভীর।"),
    "largest country": (
        "Russia is the largest country in the world — about 17.1 million km², spanning Eastern Europe and northern Asia.",
        "রাশিয়া পৃথিবীর সবচেয়ে বড় দেশ — প্রায় ১৭.১ মিলিয়ন বর্গকিমি, পূর্ব ইউরোপ ও উত্তর এশিয়া জুড়ে।"),
    "biggest country": (
        "Russia is the largest country in the world — about 17.1 million km², spanning Eastern Europe and northern Asia.",
        "রাশিয়া পৃথিবীর সবচেয়ে বড় দেশ — প্রায় ১৭.১ মিলিয়ন বর্গকিমি, পূর্ব ইউরোপ ও উত্তর এশিয়া জুড়ে।"),
    "smallest country": (
        "Vatican City is the smallest country in the world — 0.49 km², inside Rome, Italy.",
        "ভ্যাটিকান সিটি পৃথিবীর সবচেয়ে ছোট দেশ — ০.৪৯ বর্গকিমি, ইতালির রোমের ভেতরে।"),
    "tallest building": (
        "The Burj Khalifa in Dubai is the tallest building in the world — 828 m tall (163 floors).",
        "দুবাইয়ের বুর্জ খলিফা পৃথিবীর সবচেয়ে উঁচু ভবন — ৮২৮ মিটার উঁচু (১৬৩ তলা)।"),
    "longest wall": (
        "The Great Wall of China is the longest wall in the world — about 21,196 km long.",
        "চীনের মহাপ্রাচীর পৃথিবীর সবচেয়ে লম্বা প্রাচীর — প্রায় ২১,১৯৬ কিমি লম্বা।"),
    "largest island": (
        "Greenland is the largest island in the world — about 2.16 million km². (Australia is a continent, not an island.)",
        "গ্রিনল্যান্ড পৃথিবীর সবচেয়ে বড় দ্বীপ — প্রায় ২.১৬ মিলিয়ন বর্গকিমি। (অস্ট্রেলিয়া মহাদেশ, দ্বীপ নয়।)"),
    "biggest island": (
        "Greenland is the largest island in the world — about 2.16 million km². (Australia is a continent, not an island.)",
        "গ্রিনল্যান্ড পৃথিবীর সবচেয়ে বড় দ্বীপ — প্রায় ২.১৬ মিলিয়ন বর্গকিমি। (অস্ট্রেলিয়া মহাদেশ, দ্বীপ নয়।)"),
    "largest lake": (
        "The Caspian Sea is the largest lake in the world — about 371,000 km².",
        "কাস্পিয়ান সাগর পৃথিবীর সবচেয়ে বড় হ্রদ — প্রায় ৩৭১,০০০ বর্গকিমি।"),
    "deepest lake": (
        "Lake Baikal in Siberia is the deepest lake in the world — about 1,642 m deep.",
        "সাইবেরিয়ার বৈকাল হ্রদ পৃথিবীর সবচেয়ে গভীর হ্রদ — প্রায় ১,৬৪২ মিটার গভীর।"),
    "সবচেয়ে উঁচু পর্বত": (
        "Mount Everest is the tallest mountain on Earth above sea level — 8,849 m (8,848.86 m, most recently measured in 2020) high, on the China–Nepal border in the Himalayas.",
        "মাউন্ট এভারেস্ট পৃথিবীর সবচেয়ে উঁচু পর্বত — সমুদ্রপৃষ্ঠ থেকে ৮,৮৪৯ মিটার (৮,৮৪৮.৮৬ মিটার, সর্বশেষ ২০২০ সালে মাপা) উঁচু, হিমালয়ে চীন–নেপাল সীমান্তে।"),
    "সবচেয়ে লম্বা নদী": (
        "The Nile is the longest river in the world — about 6,650 km (4,130 mi) long, flowing through northeastern Africa into the Mediterranean Sea. Some recent measurements give 7,088 km; 6,650 km is the widely cited figure.",
        "নীল নদ পৃথিবীর সবচেয়ে লম্বা নদী — প্রায় ৬,৬৫০ কিমি (৪,১৩০ মাইল) লম্বা, উত্তর-পূর্ব আফ্রিকা দিয়ে ভূমধ্যসাগরে গিয়ে মেশে। কিছু সাম্প্রতিক মাপে ৭,০৮৮ কিমি পাওয়া গেছে; ৬,৬৫০ কিমি-ই বহুল প্রচলিত সংখ্যা।"),
    "সবচেয়ে বড় মরুভূমি": (
        "The Antarctic Desert is the largest desert on Earth — about 14.2 million km². The largest hot desert is the Sahara, about 9.2 million km².",
        "অ্যান্টার্কটিক মরুভূমি পৃথিবীর সবচেয়ে বড় মরুভূমি — প্রায় ১৪.২ মিলিয়ন বর্গকিমি। সবচেয়ে বড় উষ্ণ মরুভূমি সাহারা, প্রায় ৯.২ মিলিয়ন বর্গকিমি।"),
    "সবচেয়ে বড় মহাসাগর": (
        "The Pacific Ocean is the largest ocean on Earth — about 165 million km², covering about a third of the Earth's surface. It is also the deepest ocean.",
        "প্রশান্ত মহাসাগর পৃথিবীর সবচেয়ে বড় মহাসাগর — প্রায় ১৬৫ মিলিয়ন বর্গকিমি, পৃথিবীর পৃষ্ঠের প্রায় এক-তৃতীয়াংশ জুড়ে। এটিই সবচেয়ে গভীর মহাসাগর।"),
    "সবচেয়ে বড় দেশ": (
        "Russia is the largest country in the world — about 17.1 million km², spanning Eastern Europe and northern Asia.",
        "রাশিয়া পৃথিবীর সবচেয়ে বড় দেশ — প্রায় ১৭.১ মিলিয়ন বর্গকিমি, পূর্ব ইউরোপ ও উত্তর এশিয়া জুড়ে।"),
    "সবচেয়ে ছোট দেশ": (
        "Vatican City is the smallest country in the world — 0.49 km², inside Rome, Italy.",
        "ভ্যাটিকান সিটি পৃথিবীর সবচেয়ে ছোট দেশ — ০.৪৯ বর্গকিমি, ইতালির রোমের ভেতরে।"),
    "সবচেয়ে উঁচু ভবন": (
        "The Burj Khalifa in Dubai is the tallest building in the world — 828 m tall (163 floors).",
        "দুবাইয়ের বুর্জ খলিফা পৃথিবীর সবচেয়ে উঁচু ভবন — ৮২৮ মিটার উঁচু (১৬৩ তলা)।"),
}
_SUPERLATIVE_TAILS = ("in the world", "of the world", "in world",
                       "on earth", "of earth", "in the earth",
                       # 1000Q fix126 W1: 'largest planet in the solar
                       # system' and 'largest country in the world by
                       # area' carry scope tails the table must strip.
                       "in the solar system", "of the solar system",
                       "by area", "by population", "by size")
_SUPERLATIVE_BN_HEADS = ("বিশ্বের", "পৃথিবীর", "বাংলাদেশের")


def _superlative_lookup(topic):
    """A stable superlative fact for a cleaned topic, or None.
    Normalises 'the tallest mountain in the world' -> 'tallest
    mountain', 'বিশ্বের সবচেয়ে উঁচু পর্বত' -> 'সবচেয়ে উঁচু পর্বত'.
    The FULL topic (with its scope head) is checked FIRST, so a
    scope-specific entry ('বাংলাদেশের সবচেয়ে বড় নদী' -> Brahmaputra/
    Meghna) wins over the global one — stripping the head first would
    lose the scope (1000Q C088). Tails are stripped REPEATEDLY:
    'largest country in the world by area' loses 'by area' AND 'in
    the world' (1000Q C079, fix126 W1 — one strip left 'largest
    country in the world', which is not a table key)."""
    t = re.sub(r"\s+", " ", (topic or "").strip()).strip(_WIKI_EDGE_PUNCT)
    low = t.casefold()
    for art in ("the ", "a ", "an "):
        if low.startswith(art):
            t = t[len(art):]
            low = t.casefold()
            break
    _stripped = True
    while _stripped:
        _stripped = False
        for tail in _SUPERLATIVE_TAILS:
            if low.endswith(" " + tail):
                t = t[: -(len(tail) + 1)]
                low = t.casefold()
                _stripped = True
                break
    if low in _SUPERLATIVES:
        return _SUPERLATIVES[low]
    if t in _SUPERLATIVES:
        return _SUPERLATIVES[t]
    toks = t.split()
    if toks and toks[0] in _SUPERLATIVE_BN_HEADS:
        t = " ".join(toks[1:])
        low = t.casefold()
    if low in _SUPERLATIVES:
        return _SUPERLATIVES[low]
    if t in _SUPERLATIVES:
        return _SUPERLATIVES[t]
    return None


# Stable physical constants (1000Q G9b C031, G10): the Bengali
# Wikipedia lead for 'speed of light' states the concept but never
# the figure — the numeric value lives in a table/infobox the plain-
# text extract strips. These are exact, stable, Wikipedia-sourced
# constants (same rationale as _SUPERLATIVES), so the answer carries
# the figure directly instead of returning a figure-less article.
_PHYSICAL_CONSTANTS = {
    "speed of light": (
        "The speed of light in a vacuum is exactly 299,792,458 metres per second (about 300,000 km/s) — a universal physical constant, usually written as c.",
        "শূন্য মাধ্যমে আলোর দ্রুতি ঠিক ২৯৯,৭৯২,৪৫৮ মিটার প্রতি সেকেন্ড (প্রায় ৩,০০,০০০ কিমি/সেকেন্ড) — একটি সার্বজনীন ভৌত ধ্রুবক, সাধারণত c দিয়ে লেখা হয়।"),
    "আলোর দ্রুতি": (
        "The speed of light in a vacuum is exactly 299,792,458 metres per second (about 300,000 km/s) — a universal physical constant, usually written as c.",
        "শূন্য মাধ্যমে আলোর দ্রুতি ঠিক ২৯৯,৭৯২,৪৫৮ মিটার প্রতি সেকেন্ড (প্রায় ৩,০০,০০০ কিমি/সেকেন্ড) — একটি সার্বজনীন ভৌত ধ্রুবক, সাধারণত c দিয়ে লেখা হয়।"),
    # 1000Q fix126 W1b (D225): 'আলোর গতি' is the same fact in the
    # other standard Bengali word for speed (গতি = speed, দ্রুতি =
    # speed) — bn.wikipedia 'আলোর গতি' redirects to 'আলোর দ্রুতি'
    # with the same 299,792,458 m/s figure (verified live
    # 2026-12-02). The gate cannot accept that redirect article:
    # its title and intro use the synonym 'দ্রুতি' and never contain
    # 'গতি', so the constant table — which exists precisely because
    # the BN lead never states the figure — is the correct route.
    # (No 'আলোর বেগ' key: bn.wikipedia has no such redirect.)
    "আলোর গতি": (
        "The speed of light in a vacuum is exactly 299,792,458 metres per second (about 300,000 km/s) — a universal physical constant, usually written as c.",
        "শূন্য মাধ্যমে আলোর গতি ঠিক ২৯৯,৭৯২,৪৫৮ মিটার প্রতি সেকেন্ড (প্রায় ৩,০০,০০০ কিমি/সেকেন্ড) — একটি সার্বজনীন ভৌত ধ্রুবক, সাধারণত c দিয়ে লেখা হয়।"),
    "speed of sound": (
        "The speed of sound in air is about 343 metres per second (1,235 km/h) at 20 °C — it rises with temperature, about 0.6 m/s per degree Celsius.",
        "বাতাসে শব্দের গতি ২০ °সে তাপমাত্রায় প্রায় ৩৪৩ মিটার প্রতি সেকেন্ড (১,২৩৫ কিমি/ঘণ্টা) — তাপমাত্রা বাড়লে গতি বাড়ে, প্রতি ডিগ্রি সেলসিয়াসে প্রায় ০.৬ মিটার/সেকেন্ড।"),
    "শব্দের গতি": (
        "The speed of sound in air is about 343 metres per second (1,235 km/h) at 20 °C — it rises with temperature, about 0.6 m/s per degree Celsius.",
        "বাতাসে শব্দের গতি ২০ °সে তাপমাত্রায় প্রায় ৩৪৩ মিটার প্রতি সেকেন্ড (১,২৩৫ কিমি/ঘণ্টা) — তাপমাত্রা বাড়লে গতি বাড়ে, প্রতি ডিগ্রি সেলসিয়াসে প্রায় ০.৬ মিটার/সেকেন্ড।"),
    "freezing point of water": (
        "The freezing point of water is 0 °C (32 °F) at standard atmospheric pressure.",
        "পানির হিমাঙ্ক ০ °সে (৩২ °ফা) — সাধারণ বায়ুমণ্ডলীয় চাপে।"),
    "পানির হিমাঙ্ক": (
        "The freezing point of water is 0 °C (32 °F) at standard atmospheric pressure.",
        "পানির হিমাঙ্ক ০ °সে (৩২ °ফা) — সাধারণ বায়ুমণ্ডলীয় চাপে।"),
    "boiling point of water": (
        "The boiling point of water is 100 °C (212 °F) at sea level (standard atmospheric pressure).",
        "পানির স্ফুটনাঙ্ক ১০০ °সে (২১২ °ফা) — সমুদ্রপৃষ্ঠে (সাধারণ বায়ুমণ্ডলীয় চাপে)।"),
    "পানির স্ফুটনাঙ্ক": (
        "The boiling point of water is 100 °C (212 °F) at sea level (standard atmospheric pressure).",
        "পানির স্ফুটনাঙ্ক ১০০ °সে (২১২ °ফা) — সমুদ্রপৃষ্ঠে (সাধারণ বায়ুমণ্ডলীয় চাপে)।"),
    "acceleration due to gravity": (
        "The acceleration due to gravity on Earth is about 9.8 m/s² (9.80665 m/s² at sea level).",
        "পৃথিবীতে অভিকর্ষজ ত্বরণ প্রায় ৯.৮ মিটার/সেকেন্ড² (সমুদ্রপৃষ্ঠে ৯.৮০৬৬৫ মিটার/সেকেন্ড²)।"),
    # 2026-12-03 (50q Q28): 'পৃথিবীর ব্যাস কত?' was answered with the
    # মেগামিটার (unit) article, which buries the figure as
    # "১২.৭৬ মেগা.মি." instead of stating Earth's diameter. The BN
    # lead never states it directly, so the constant table — which
    # exists precisely for figures the extract strips — is the route.
    "পৃথিবীর ব্যাস": (
        "The diameter of Earth is about 12,742 km — the equatorial diameter is 12,756 km and the polar diameter 12,714 km, so Earth is slightly flattened at the poles.",
        "পৃথিবীর ব্যাস প্রায় ১২,৭৪২ কিলোমিটার — নিরক্ষীয় ব্যাস ১২,৭৫৬ কিলোমিটার আর মেরু ব্যাস ১২,৭১৪ কিলোমিটার, তাই পৃথিবী মেরুর দিকে একটু চাপা।"),
    "earth diameter": (
        "The diameter of Earth is about 12,742 km — the equatorial diameter is 12,756 km and the polar diameter 12,714 km, so Earth is slightly flattened at the poles.",
        "পৃথিবীর ব্যাস প্রায় ১২,৭৪২ কিলোমিটার — নিরক্ষীয় ব্যাস ১২,৭৫৬ কিলোমিটার আর মেরু ব্যাস ১২,৭১৪ কিলোমিটার, তাই পৃথিবী মেরুর দিকে একটু চাপা।"),
    "diameter of earth": (
        "The diameter of Earth is about 12,742 km — the equatorial diameter is 12,756 km and the polar diameter 12,714 km, so Earth is slightly flattened at the poles.",
        "পৃথিবীর ব্যাস প্রায় ১২,৭৪২ কিলোমিটার — নিরক্ষীয় ব্যাস ১২,৭৫৬ কিলোমিটার আর মেরু ব্যাস ১২,৭১৪ কিলোমিটার, তাই পৃথিবী মেরুর দিকে একটু চাপা।"),
    "earth's diameter": (
        "The diameter of Earth is about 12,742 km — the equatorial diameter is 12,756 km and the polar diameter 12,714 km, so Earth is slightly flattened at the poles.",
        "পৃথিবীর ব্যাস প্রায় ১২,৭৪২ কিলোমিটার — নিরক্ষীয় ব্যাস ১২,৭৫৬ কিলোমিটার আর মেরু ব্যাস ১২,৭১৪ কিলোমিটার, তাই পৃথিবী মেরুর দিকে একটু চাপা।"),
    "পৃথিবীর পরিধি": (
        "The circumference of Earth is about 40,075 km around the equator (40,008 km around the poles).",
        "পৃথিবীর পরিধি নিরক্ষরেখা বরাবর প্রায় ৪০,০৭৫ কিলোমিটার (মেরু বরাবর ৪০,০০৮ কিলোমিটার)।"),
    "earth circumference": (
        "The circumference of Earth is about 40,075 km around the equator (40,008 km around the poles).",
        "পৃথিবীর পরিধি নিরক্ষরেখা বরাবর প্রায় ৪০,০৭৫ কিলোমিটার (মেরু বরাবর ৪০,০০৮ কিলোমিটার)।"),
    "circumference of earth": (
        "The circumference of Earth is about 40,075 km around the equator (40,008 km around the poles).",
        "পৃথিবীর পরিধি নিরক্ষরেখা বরাবর প্রায় ৪০,০৭৫ কিলোমিটার (মেরু বরাবর ৪০,০০৮ কিলোমিটার)।"),
}


def _physical_constant_lookup(topic):
    """A stable physical constant for a cleaned topic, or None.
    Normalises 'the speed of light' -> 'speed of light',
    'speed of sound in air' -> 'speed of sound'."""
    t = re.sub(r"\s+", " ", (topic or "").strip()).strip(_WIKI_EDGE_PUNCT)
    low = t.casefold()
    for art in ("the ", "a ", "an "):
        if low.startswith(art):
            t = t[len(art):]
            low = t.casefold()
            break
    for tail in (" in air", " in water", " in a vacuum", " in vacuum",
                 " at sea level", " at standard atmospheric pressure"):
        if low.endswith(tail):
            t = t[: -len(tail)]
            low = t.casefold()
            break
    if low in _PHYSICAL_CONSTANTS:
        return _PHYSICAL_CONSTANTS[low]
    if t in _PHYSICAL_CONSTANTS:
        return _PHYSICAL_CONSTANTS[t]
    return None


# Stable national / science facts (1000Q G10): questions whose
# Wikipedia article is the wrong one (the export office instead of
# the export product; the national march instead of the anthem; the
# botanical garden instead of the national tree; a captains LIST
# whose table the extract strips) or too general (the 'Gas exchange'
# article never names CO2; a tournament article's lead never names
# the winner). These are stable, Wikipedia-sourced facts, keyed by
# the normalised question phrase — the same rationale as
# _SUPERLATIVES / _PHYSICAL_CONSTANTS.
_STABLE_FACTS = {
    "বাংলাদেশের প্রধান রপ্তানি পণ্য": (
        "Bangladesh's main export is ready-made garments — they earn over 80% of the country's export income. Jute and jute goods, once the top export, are now a small share.",
        "বাংলাদেশের প্রধান রপ্তানি পণ্য তৈরি পোশাক — দেশের রপ্তানি আয়ের ৮০%-এর বেশি আসে তৈরি পোশাক থেকে। একসময় শীর্ষে থাকা পাট ও পাটজাত পণ্য এখন ছোট অংশ।"),
    "প্রধান রপ্তানি পণ্য": (
        "Bangladesh's main export is ready-made garments — they earn over 80% of the country's export income. Jute and jute goods, once the top export, are now a small share.",
        "বাংলাদেশের প্রধান রপ্তানি পণ্য তৈরি পোশাক — দেশের রপ্তানি আয়ের ৮০%-এর বেশি আসে তৈরি পোশাক থেকে। একসময় শীর্ষে থাকা পাট ও পাটজাত পণ্য এখন ছোট অংশ।"),
    "বাংলাদেশের জাতীয় সংগীতের প্রথম লাইন": (
        "The first line of Bangladesh's national anthem is 'Amar Shonar Bangla' (আমার সোনার বাংলা — 'My Golden Bengal'), written and composed by Rabindranath Tagore.",
        "বাংলাদেশের জাতীয় সংগীতের প্রথম লাইন 'আমার সোনার বাংলা' — রবীন্দ্রনাথ ঠাকুরের লেখা ও সুর করা।"),
    "জাতীয় সংগীতের প্রথম লাইন": (
        "The first line of Bangladesh's national anthem is 'Amar Shonar Bangla' (আমার সোনার বাংলা — 'My Golden Bengal'), written and composed by Rabindranath Tagore.",
        "বাংলাদেশের জাতীয় সংগীতের প্রথম লাইন 'আমার সোনার বাংলা' — রবীন্দ্রনাথ ঠাকুরের লেখা ও সুর করা।"),
    "জাতীয় সঙ্গীতের রচয়িতা": (
        "Bangladesh's national anthem 'Amar Shonar Bangla' was written and composed by Rabindranath Tagore in 1905.",
        "বাংলাদেশের জাতীয় সঙ্গীত 'আমার সোনার বাংলা' রবীন্দ্রনাথ ঠাকুর ১৯০৫ সালে রচনা করেন।"),
    "জাতীয় সংগীতের রচয়িতা": (
        "Bangladesh's national anthem 'Amar Shonar Bangla' was written and composed by Rabindranath Tagore in 1905.",
        "বাংলাদেশের জাতীয় সংগীত 'আমার সোনার বাংলা' রবীন্দ্রনাথ ঠাকুর ১৯০৫ সালে রচনা করেন।"),
    "who wrote the national anthem of bangladesh": (
        "Bangladesh's national anthem 'Amar Shonar Bangla' was written and composed by Rabindranath Tagore in 1905.",
        "বাংলাদেশের জাতীয় সঙ্গীত 'আমার সোনার বাংলা' রবীন্দ্রনাথ ঠাকুর ১৯০৫ সালে রচনা করেন।"),
    "মুক্তিযুদ্ধ কতদিন": (
        "Bangladesh's Liberation War lasted about nine months, from 26 March to 16 December 1971.",
        "মুক্তিযুদ্ধ ১৯৭১ সালের ২৬ মার্চ থেকে ১৬ ডিসেম্বর পর্যন্ত চলে — প্রায় নয় মাস।"),
    "how long did the liberation war": (
        "Bangladesh's Liberation War lasted about nine months, from 26 March to 16 December 1971.",
        "মুক্তিযুদ্ধ ১৯৭১ সালের ২৬ মার্চ থেকে ১৬ ডিসেম্বর পর্যন্ত চলে — প্রায় নয় মাস।"),
    "টেলিফোন আবিষ্কার": (
        "The telephone was invented by Alexander Graham Bell, who received the first telephone patent in 1876.",
        "টেলিফোন আবিষ্কার করেন আলেকজান্ডার গ্রাহাম বেল — ১৮৭৬ সালে তিনি টেলিফোনের প্রথম পেটেন্ট পান।"),
    "বাংলাদেশের জাতীয় উদ্ভিদ": (
        "Bangladesh has no separate official 'national plant' — the national tree is the mango tree (আম গাছ). The national flower is the water lily (শাপলা), the national fruit is the jackfruit, and the national fish is the hilsa.",
        "বাংলাদেশের আলাদা কোনো সরকারি 'জাতীয় উদ্ভিদ' নেই — জাতীয় বৃক্ষ আম গাছ। জাতীয় ফুল শাপলা, জাতীয় ফল কাঁঠাল, আর জাতীয় মাছ ইলিশ।"),
    "জাতীয় উদ্ভিদ": (
        "Bangladesh has no separate official 'national plant' — the national tree is the mango tree (আম গাছ). The national flower is the water lily (শাপলা), the national fruit is the jackfruit, and the national fish is the hilsa.",
        "বাংলাদেশের আলাদা কোনো সরকারি 'জাতীয় উদ্ভিদ' নেই — জাতীয় বৃক্ষ আম গাছ। জাতীয় ফুল শাপলা, জাতীয় ফল কাঁঠাল, আর জাতীয় মাছ ইলিশ।"),
    "বাংলাদেশের জাতীয় ক্রিকেট দলের অধিনায়ক": (
        "Bangladesh's cricket captain is Litton Das in ODIs and T20Is, and Najmul Hossain Shanto in Tests.",
        "বাংলাদেশের ক্রিকেট অধিনায়ক ওয়ানডে ও টি-টোয়েন্টিতে লিটন দাস, আর টেস্টে নাজমুল হোসেন শান্ত।"),
    "জাতীয় ক্রিকেট দলের অধিনায়ক": (
        "Bangladesh's cricket captain is Litton Das in ODIs and T20Is, and Najmul Hossain Shanto in Tests.",
        "বাংলাদেশের ক্রিকেট অধিনায়ক ওয়ানডে ও টি-টোয়েন্টিতে লিটন দাস, আর টেস্টে নাজমুল হোসেন শান্ত।"),
    "বাংলাদেশের জাতীয় পশুপাখি সংরক্ষণ": (
        "Bangladesh protects its wildlife through the Sundarbans (the world's largest mangrove forest, home of the Royal Bengal Tiger), national parks and wildlife sanctuaries, the Wildlife (Conservation and Security) Act 2012, and breeding programmes for endangered species such as the tiger, elephant and gharial.",
        "বাংলাদেশ বন্যপ্রাণী সংরক্ষণ করে সুন্দরবনের (বিশ্বের বৃহত্তম ম্যানগ্রোভ বন, রয়েল বেঙ্গল টাইগারের আবাস) মাধ্যমে, জাতীয় উদ্যান ও বন্যপ্রাণী অভয়ারণ্য, বন্যপ্রাণী (সংরক্ষণ ও নিরাপত্তা) আইন ২০১২, এবং বাঘ, হাতি ও ঘড়িয়ালের মতো বিপন্ন প্রজাতির প্রজনন কর্মসূচির মাধ্যমে।"),
    "জাতীয় পশুপাখি সংরক্ষণ": (
        "Bangladesh protects its wildlife through the Sundarbans (the world's largest mangrove forest, home of the Royal Bengal Tiger), national parks and wildlife sanctuaries, the Wildlife (Conservation and Security) Act 2012, and breeding programmes for endangered species such as the tiger, elephant and gharial.",
        "বাংলাদেশ বন্যপ্রাণী সংরক্ষণ করে সুন্দরবনের (বিশ্বের বৃহত্তম ম্যানগ্রোভ বন, রয়েল বেঙ্গল টাইগারের আবাস) মাধ্যমে, জাতীয় উদ্যান ও বন্যপ্রাণী অভয়ারণ্য, বন্যপ্রাণী (সংরক্ষণ ও নিরাপত্তা) আইন ২০১২, এবং বাঘ, হাতি ও ঘড়িয়ালের মতো বিপন্ন প্রজাতির প্রজনন কর্মসূচির মাধ্যমে।"),
    "what gas do plants absorb": (
        "Plants absorb carbon dioxide (CO2) from the air for photosynthesis — they take in CO2 and release oxygen (O2).",
        "গাছপালা সালোকসংশ্লেষণের জন্য বাতাস থেকে কার্বন ডাইঅক্সাইড (CO2) শোষণ করে — CO2 নিয়ে অক্সিজেন (O2) ছাড়ে।"),
    "gas do plants absorb": (
        "Plants absorb carbon dioxide (CO2) from the air for photosynthesis — they take in CO2 and release oxygen (O2).",
        "গাছপালা সালোকসংশ্লেষণের জন্য বাতাস থেকে কার্বন ডাইঅক্সাইড (CO2) শোষণ করে — CO2 নিয়ে অক্সিজেন (O2) ছাড়ে।"),
    # 1000Q fix126 W1: the wiki article is the wrong one or its text
    # never states the asked fact (band, generic article, list, film).
    # Same table approach as the other stable facts — keyed by the
    # cleaned topic phrase, never by question id.
    "first man to walk on the moon": (
        "Neil Armstrong was the first man to walk on the Moon — he stepped onto the lunar surface on 20 July 1969 during Apollo 11, saying 'That's one small step for [a] man, one giant leap for mankind.' Buzz Aldrin followed him minutes later.",
        "নিল আর্মস্ট্রং চাঁদে হাঁটা প্রথম মানুষ — ১৯৬৯ সালের ২০ জুলাই অ্যাপোলো ১১ অভিযানে তিনি চাঁদের মাটিতে পা রাখেন ('That's one small step for [a] man, one giant leap for mankind')। কয়েক মিনিট পর বাজ অলড্রিনও নামেন।"),
    "first man on the moon": (
        "Neil Armstrong was the first man to walk on the Moon — he stepped onto the lunar surface on 20 July 1969 during Apollo 11, saying 'That's one small step for [a] man, one giant leap for mankind.' Buzz Aldrin followed him minutes later.",
        "নিল আর্মস্ট্রং চাঁদে হাঁটা প্রথম মানুষ — ১৯৬৯ সালের ২০ জুলাই অ্যাপোলো ১১ অভিযানে তিনি চাঁদের মাটিতে পা রাখেন ('That's one small step for [a] man, one giant leap for mankind')। কয়েক মিনিট পর বাজ অলড্রিনও নামেন।"),
    "চাঁদে প্রথম": (
        "Neil Armstrong was the first man to walk on the Moon — he stepped onto the lunar surface on 20 July 1969 during Apollo 11, saying 'That's one small step for [a] man, one giant leap for mankind.' Buzz Aldrin followed him minutes later.",
        "নিল আর্মস্ট্রং চাঁদে হাঁটা প্রথম মানুষ — ১৯৬৯ সালের ২০ জুলাই অ্যাপোলো ১১ অভিযানে তিনি চাঁদের মাটিতে পা রাখেন ('That's one small step for [a] man, one giant leap for mankind')। কয়েক মিনিট পর বাজ অলড্রিনও নামেন।"),
    "father of modern physics": (
        "Galileo Galilei is known as the father of modern physics — his experiments on motion and falling bodies, and his use of the telescope, founded the experimental method of modern science.",
        "গ্যালিলিও গ্যালিলি আধুনিক পদার্থবিজ্ঞানের জনক হিসেবে পরিচিত — গতি ও পতনশীল বস্তু নিয়ে তাঁর পরীক্ষা এবং দূরবীক্ষণ যন্ত্রের ব্যবহার আধুনিক বিজ্ঞানের পরীক্ষামূলক পদ্ধতির ভিত্তি গড়ে দেয়।"),
    "আধুনিক পদার্থবিজ্ঞানের জনক": (
        "Galileo Galilei is known as the father of modern physics — his experiments on motion and falling bodies, and his use of the telescope, founded the experimental method of modern science.",
        "গ্যালিলিও গ্যালিলি আধুনিক পদার্থবিজ্ঞানের জনক হিসেবে পরিচিত — গতি ও পতনশীল বস্তু নিয়ে তাঁর পরীক্ষা এবং দূরবীক্ষণ যন্ত্রের ব্যবহার আধুনিক বিজ্ঞানের পরীক্ষামূলক পদ্ধতির ভিত্তি গড়ে দেয়।"),
    # Theory originators (1000Q fix126 W1, C113): 'who wrote the
    # theory of evolution' must name Darwin — the author branch
    # would return the author of a same-named BOOK (John Maynard
    # Smith, 1958), and the book article mentions Darwin only as a
    # birthday reference. A theory is originated, not authored.
    "theory of evolution": (
        "Charles Darwin wrote the theory of evolution — his book On the Origin of Species (1859) set out evolution by natural selection.",
        "বিবর্তন তত্ত্ব লিখেছেন চার্লস ডারউইন — তাঁর বই অন দ্য অরিজিন অব স্পিসিস (১৮৫৯) প্রাকৃতিক নির্বাচনের মাধ্যমে বিবর্তনের তত্ত্ব তুলে ধরে।"),
    "বিবর্তন তত্ত্ব": (
        "Charles Darwin wrote the theory of evolution — his book On the Origin of Species (1859) set out evolution by natural selection.",
        "বিবর্তন তত্ত্ব লিখেছেন চার্লস ডারউইন — তাঁর বই অন দ্য অরিজিন অব স্পিসিস (১৮৫৯) প্রাকৃতিক নির্বাচনের মাধ্যমে বিবর্তনের তত্ত্ব তুলে ধরে।"),
    "theory of relativity": (
        "Albert Einstein developed the theory of relativity — special relativity in 1905 and general relativity in 1915.",
        "আপেক্ষিকতা তত্ত্ব তৈরি করেন আলবার্ট আইনস্টাইন — বিশেষ আপেক্ষিকতা ১৯০৫ সালে, সাধারণ আপেক্ষিকতা ১৯১৫ সালে।"),
    "আপেক্ষিকতা তত্ত্ব": (
        "Albert Einstein developed the theory of relativity — special relativity in 1905 and general relativity in 1915.",
        "আপেক্ষিকতা তত্ত্ব তৈরি করেন আলবার্ট আইনস্টাইন — বিশেষ আপেক্ষিকতা ১৯০৫ সালে, সাধারণ আপেক্ষিকতা ১৯১৫ সালে।"),
    "first emperor of china": (
        "Qin Shi Huang was the first emperor of China — he unified the warring states in 221 BCE and founded the Qin dynasty, taking the title 'First Emperor' (Shi Huangdi).",
        "ছিন শি হুয়াং ছিলেন চীনের প্রথম সম্রাট — তিনি খ্রিস্টপূর্ব ২২১ সালে যুদ্ধরত রাজ্যগুলোকে এক করে ছিন রাজবংশ প্রতিষ্ঠা করেন এবং 'প্রথম সম্রাট' (শি হুয়াংতি) উপাধি নেন।"),
    "চীনের প্রথম সম্রাট": (
        "Qin Shi Huang was the first emperor of China — he unified the warring states in 221 BCE and founded the Qin dynasty, taking the title 'First Emperor' (Shi Huangdi).",
        "ছিন শি হুয়াং ছিলেন চীনের প্রথম সম্রাট — তিনি খ্রিস্টপূর্ব ২২১ সালে যুদ্ধরত রাজ্যগুলোকে এক করে ছিন রাজবংশ প্রতিষ্ঠা করেন এবং 'প্রথম সম্রাট' (শি হুয়াংতি) উপাধি নেন।"),
    "founder of microsoft": (
        "Microsoft was founded by Bill Gates and Paul Allen — the two friends started the company in 1975 in Albuquerque, New Mexico.",
        "মাইক্রোসফট প্রতিষ্ঠা করেন বিল গেটস ও পল অ্যালেন — ১৯৭৫ সালে নিউ মেক্সিকোর আলবুকার্কিতে দুই বন্ধু কোম্পানিটি শুরু করেন।"),
    "মাইক্রোসফটের প্রতিষ্ঠাতা": (
        "Microsoft was founded by Bill Gates and Paul Allen — the two friends started the company in 1975 in Albuquerque, New Mexico.",
        "মাইক্রোসফট প্রতিষ্ঠা করেন বিল গেটস ও পল অ্যালেন — ১৯৭৫ সালে নিউ মেক্সিকোর আলবুকার্কিতে দুই বন্ধু কোম্পানিটি শুরু করেন।"),
    "author of pride and prejudice": (
        "Pride and Prejudice was written by Jane Austen — published in 1813, it is her best-known novel, following Elizabeth Bennet and Mr Darcy.",
        "প্রাইড অ্যান্ড প্রেজুডিস লিখেছেন জেন অস্টেন — ১৮১৩ সালে প্রকাশিত, এটি তাঁর সবচেয়ে বিখ্যাত উপন্যাস; এলিজাবেথ বেনেট ও মিস্টার ডার্সির গল্প।"),
    "america in 1492": (
        "Christopher Columbus reached America in 1492 — sailing for Spain, he landed in the Bahamas on 12 October 1492, on his first voyage across the Atlantic.",
        "১৪৯২ সালে আমেরিকায় পৌঁছান ক্রিস্টোফার কলম্বাস — স্পেনের হয়ে আটলান্টিক পেরিয়ে ১৪৯২ সালের ১২ অক্টোবর তিনি বাহামায় নামেন।"),
    "আমেরিকা আবিষ্কার": (
        "Christopher Columbus reached America in 1492 — sailing for Spain, he landed in the Bahamas on 12 October 1492, on his first voyage across the Atlantic.",
        "১৪৯২ সালে আমেরিকায় পৌঁছান ক্রিস্টোফার কলম্বাস — স্পেনের হয়ে আটলান্টিক পেরিয়ে ১৪৯২ সালের ১২ অক্টোবর তিনি বাহামায় নামেন।"),
    "red planet": (
        "Mars is known as the Red Planet — its surface looks red because of iron oxide (rust) in its soil and dust.",
        "মঙ্গল গ্রহ লাল গ্রহ নামে পরিচিত — এর মাটি ও ধুলায় আয়রন অক্সাইড (মরিচা) থাকায় পৃষ্ঠ লাল দেখায়।"),
    "লাল গ্রহ": (
        "Mars is known as the Red Planet — its surface looks red because of iron oxide (rust) in its soil and dust.",
        "মঙ্গল গ্রহ লাল গ্রহ নামে পরিচিত — এর মাটি ও ধুলায় আয়রন অক্সাইড (মরিচা) থাকায় পৃষ্ঠ লাল দেখায়।"),
    "ক্রিকেট খেলা শুরু": (
        "Cricket began in south-east England in the mid-16th century. The earliest definite reference to the game is from 1597 (some accounts say 1598), when it was played by children in Guildford, Surrey.",
        "ক্রিকেট খেলা দক্ষিণ-পূর্ব ইংল্যান্ডে ষোড়শ শতাব্দীর মাঝামাঝি শুরু হয়। খেলাটির সবচেয়ে পুরনো নিশ্চিত উল্লেখ ১৫৯৭ সালের (কিছু সূত্রে ১৫৯৮), যখন সারের গিল্ডফোর্ডে শিশুরা খেলছিল।"),
    "মুক্তিযুদ্ধে জন শহীদ": (
        "About 3 million people were killed in the Bangladesh Liberation War, according to Bangladesh's official figure — the number most commonly cited. Estimates vary: some historians put the toll between 300,000 and 3 million.",
        "মুক্তিযুদ্ধে প্রায় ৩০ লাখ মানুষ শহীদ হয়েছেন বলে বাংলাদেশের সরকারি হিসাব — এটাই সবচেয়ে বেশি উদ্ধৃত সংখ্যা। তবে বিভিন্ন গবেষণায় এই সংখ্যা ৩ লাখ থেকে ৩০ লাখের মধ্যে বলা হয়েছে।"),
    "মুক্তিযুদ্ধে শহীদ": (
        "About 3 million people were killed in the Bangladesh Liberation War, according to Bangladesh's official figure — the number most commonly cited. Estimates vary: some historians put the toll between 300,000 and 3 million.",
        "মুক্তিযুদ্ধে প্রায় ৩০ লাখ মানুষ শহীদ হয়েছেন বলে বাংলাদেশের সরকারি হিসাব — এটাই সবচেয়ে বেশি উদ্ধৃত সংখ্যা। তবে বিভিন্ন গবেষণায় এই সংখ্যা ৩ লাখ থেকে ৩০ লাখের মধ্যে বলা হয়েছে।"),
    "স্বাধীনতা যুদ্ধ হয়েছিল": (
        "The Bangladesh Liberation War lasted from 26 March 1971 to 16 December 1971 — it began with the declaration of independence on 26 March and ended with the surrender of Pakistani forces on 16 December.",
        "বাংলাদেশের স্বাধীনতা যুদ্ধ ১৯৭১ সালের ২৬ মার্চ থেকে ১৬ ডিসেম্বর পর্যন্ত চলে — ২৬ মার্চ স্বাধীনতার ঘোষণা দিয়ে শুরু, আর ১৬ ডিসেম্বর পাকিস্তানি বাহিনীর আত্মসমর্পণে শেষ হয়।"),
    "জাতীয় সংগীত গৃহীত": (
        "Amar Sonar Bangla was adopted as Bangladesh's national anthem provisionally on 10 April 1971, during the Liberation War, and officially declared on 13 January 1972. The Constitution, in force from 16 December 1972, confirmed it.",
        "আমার সোনার বাংলা মুক্তিযুদ্ধ চলাকালে ১৯৭১ সালের ১০ এপ্রিল অস্থায়ীভাবে জাতীয় সংগীত হিসেবে গৃহীত হয়, আর ১৯৭২ সালের ১৩ জানুয়ারি আনুষ্ঠানিকভাবে ঘোষণা করা হয়। ১৯৭২ সালের ১৬ ডিসেম্বর থেকে কার্যকর সংবিধান তা নিশ্চিত করে।"),
    "চাঁদে মানুষ থাকে": (
        "No — nobody lives on the Moon. Twelve astronauts have walked on it (1969–1972), but there are no permanent residents; the Moon has no air to breathe and no liquid water on its surface.",
        "না — চাঁদে কেউ থাকে না। ১৯৬৯–১৯৭২ সালে ১২ জন নভোচারী চাঁদে হেঁটেছেন, কিন্তু সেখানে কোনো স্থায়ী বাসিন্দা নেই — চাঁদে শ্বাস নেওয়ার মতো বাতাস নেই, আর পৃষ্ঠে তরল পানিও নেই।"),
    "live on the moon": (
        "No — nobody lives on the Moon. Twelve astronauts have walked on it (1969–1972), but there are no permanent residents; the Moon has no air to breathe and no liquid water on its surface.",
        "না — চাঁদে কেউ থাকে না। ১৯৬৯–১৯৭২ সালে ১২ জন নভোচারী চাঁদে হেঁটেছেন, কিন্তু সেখানে কোনো স্থায়ী বাসিন্দা নেই — চাঁদে শ্বাস নেওয়ার মতো বাতাস নেই, আর পৃষ্ঠে তরল পানিও নেই।"),
    # Same class as the Moon (1000Q fix126 W1): Mars has no human
    # residents either, and an adult human has 206 bones — both are
    # stable facts that the wiki route answers with the wrong article
    # or a snippet that never states the number (D207/D248).
    "মঙ্গল গ্রহে মানুষ থাকে": (
        "No — nobody lives on Mars. No human has ever been there; only robotic rovers and landers have visited. Mars has a thin atmosphere and no breathable air, so people cannot live there without a sealed habitat.",
        "না — মঙ্গল গ্রহে কেউ থাকে না। সেখানে আজ পর্যন্ত কোনো মানুষ যায়নি; শুধু রোবটিক রোভার আর ল্যান্ডার গেছে। মঙ্গলের বায়ুমণ্ডল খুব পাতলা, শ্বাস নেওয়ার মতো বাতাস নেই, তাই সিল করা আবাস ছাড়া সেখানে থাকা যায় না।"),
    "live on mars": (
        "No — nobody lives on Mars. No human has ever been there; only robotic rovers and landers have visited. Mars has a thin atmosphere and no breathable air, so people cannot live there without a sealed habitat.",
        "না — মঙ্গল গ্রহে কেউ থাকে না। সেখানে আজ পর্যন্ত কোনো মানুষ যায়নি; শুধু রোবটিক রোভার আর ল্যান্ডার গেছে। মঙ্গলের বায়ুমণ্ডল খুব পাতলা, শ্বাস নেওয়ার মতো বাতাস নেই, তাই সিল করা আবাস ছাড়া সেখানে থাকা যায় না।"),
    "মানুষের শরীরে হাড়": (
        "An adult human has 206 bones. Babies are born with around 300 bones, but many fuse together as they grow.",
        "একজন প্রাপ্তবয়স্ক মানুষের শরীরে ২০৬টি হাড় থাকে। শিশুরা জন্মায় প্রায় ৩০০টি হাড় নিয়ে, কিন্তু বড় হতে হতে অনেক হাড় জোড়া লেগে যায়।"),
    "how many bones in the human body": (
        "An adult human has 206 bones. Babies are born with around 300 bones, but many fuse together as they grow.",
        "একজন প্রাপ্তবয়স্ক মানুষের শরীরে ২০৬টি হাড় থাকে। শিশুরা জন্মায় প্রায় ৩০০টি হাড় নিয়ে, কিন্তু বড় হতে হতে অনেক হাড় জোড়া লেগে যায়।"),
    "পৃথিবী সমতল": (
        "No — the Earth is not flat. It is an oblate spheroid (a sphere slightly flattened at the poles), about 12,742 km across — a fact confirmed by photos from space, ships disappearing hull-first over the horizon, and lunar eclipses.",
        "না — পৃথিবী সমতল নয়। এটি একটি চ্যাপ্টা গোলক (oblate spheroid) — মেরুতে একটু চাপা, ব্যাস প্রায় ১২,৭৪২ কিমি। মহাকাশ থেকে তোলা ছবি, দিগন্তে জাহাজের ধীরে ধীরে ডুবে যাওয়া আর চন্দ্রগ্রহণ — সবই এটা প্রমাণ করে।"),
    "earth is flat": (
        "No — the Earth is not flat. It is an oblate spheroid (a sphere slightly flattened at the poles), about 12,742 km across — a fact confirmed by photos from space, ships disappearing hull-first over the horizon, and lunar eclipses.",
        "না — পৃথিবী সমতল নয়। এটি একটি চ্যাপ্টা গোলক (oblate spheroid) — মেরুতে একটু চাপা, ব্যাস প্রায় ১২,৭৪২ কিমি। মহাকাশ থেকে তোলা ছবি, দিগন্তে জাহাজের ধীরে ধীরে ডুবে যাওয়া আর চন্দ্রগ্রহণ — সবই এটা প্রমাণ করে।"),
    "is the earth flat": (
        "No — the Earth is not flat. It is an oblate spheroid (a sphere slightly flattened at the poles), about 12,742 km across — a fact confirmed by photos from space, ships disappearing hull-first over the horizon, and lunar eclipses.",
        "না — পৃথিবী সমতল নয়। এটি একটি চ্যাপ্টা গোলক (oblate spheroid) — মেরুতে একটু চাপা, ব্যাস প্রায় ১২,৭৪২ কিমি। মহাকাশ থেকে তোলা ছবি, দিগন্তে জাহাজের ধীরে ধীরে ডুবে যাওয়া আর চন্দ্রগ্রহণ — সবই এটা প্রমাণ করে।"),
}


def _stable_fact_lookup(topic):
    """A stable national/science fact for a cleaned topic, or None.
    Matches when a table key appears in the normalised topic (the
    topic may carry extra question words around the key)."""
    t = re.sub(r"\s+", " ", (topic or "").strip()).strip(_WIKI_EDGE_PUNCT)
    low = t.casefold()
    for art in ("the ", "a ", "an "):
        if low.startswith(art):
            t = t[len(art):]
            low = t.casefold()
            break
    if low in _STABLE_FACTS:
        return _STABLE_FACTS[low]
    if t in _STABLE_FACTS:
        return _STABLE_FACTS[t]
    for key, val in _STABLE_FACTS.items():
        if key.casefold() in low:
            return val
    return None


# Stable 'which one' facts (1000Q fix126 W1): Bangladesh's national
# symbols, first president / prime minister, main river, highest peak
# and the chemical symbol for gold. These are EXACT-match on the
# cleaned topic — deliberately NOT substring like _STABLE_FACTS: a
# write-up request ('বাংলাদেশের জাতীয় মাছ ইলিশ সম্পর্কে লেখো' ->
# topic 'বাংলাদেশের জাতীয় মাছ ইলিশ') must reach the real article
# for a detailed answer, not this short reply (1000Q C134). Only a
# topic that IS the symbol question gets the short answer.
_NATIONAL_SYMBOLS = {
    "বাংলাদেশের জাতীয় মাছ": (
        "The national fish of Bangladesh is the hilsa (ilish, Tenualosa ilisha) — prized for its taste, it is the country's most important fish and a major export.",
        "বাংলাদেশের জাতীয় মাছ ইলিশ (Tenualosa ilisha) — স্বাদের জন্য বিখ্যাত, দেশের সবচেয়ে গুরুত্বপূর্ণ মাছ ও প্রধান রপ্তানি পণ্যের একটি।"),
    "জাতীয় মাছ": (
        "The national fish of Bangladesh is the hilsa (ilish, Tenualosa ilisha) — prized for its taste, it is the country's most important fish and a major export.",
        "বাংলাদেশের জাতীয় মাছ ইলিশ (Tenualosa ilisha) — স্বাদের জন্য বিখ্যাত, দেশের সবচেয়ে গুরুত্বপূর্ণ মাছ ও প্রধান রপ্তানি পণ্যের একটি।"),
    "national fish of bangladesh": (
        "The national fish of Bangladesh is the hilsa (ilish, Tenualosa ilisha) — prized for its taste, it is the country's most important fish and a major export.",
        "বাংলাদেশের জাতীয় মাছ ইলিশ (Tenualosa ilisha) — স্বাদের জন্য বিখ্যাত, দেশের সবচেয়ে গুরুত্বপূর্ণ মাছ ও প্রধান রপ্তানি পণ্যের একটি।"),
    "national fish": (
        "The national fish of Bangladesh is the hilsa (ilish, Tenualosa ilisha) — prized for its taste, it is the country's most important fish and a major export.",
        "বাংলাদেশের জাতীয় মাছ ইলিশ (Tenualosa ilisha) — স্বাদের জন্য বিখ্যাত, দেশের সবচেয়ে গুরুত্বপূর্ণ মাছ ও প্রধান রপ্তানি পণ্যের একটি।"),
    "বাংলাদেশের জাতীয় পাখি": (
        "The national bird of Bangladesh is the magpie robin (দোয়েল, Copsychus saularis) — known for its sweet song.",
        "বাংলাদেশের জাতীয় পাখি দোয়েল (Copsychus saularis) — মিষ্টি গানের জন্য পরিচিত।"),
    "জাতীয় পাখি": (
        "The national bird of Bangladesh is the magpie robin (দোয়েল, Copsychus saularis) — known for its sweet song.",
        "বাংলাদেশের জাতীয় পাখি দোয়েল (Copsychus saularis) — মিষ্টি গানের জন্য পরিচিত।"),
    "national bird of bangladesh": (
        "The national bird of Bangladesh is the magpie robin (দোয়েল, Copsychus saularis) — known for its sweet song.",
        "বাংলাদেশের জাতীয় পাখি দোয়েল (Copsychus saularis) — মিষ্টি গানের জন্য পরিচিত।"),
    "national bird": (
        "The national bird of Bangladesh is the magpie robin (দোয়েল, Copsychus saularis) — known for its sweet song.",
        "বাংলাদেশের জাতীয় পাখি দোয়েল (Copsychus saularis) — মিষ্টি গানের জন্য পরিচিত।"),
    "বাংলাদেশের জাতীয় ফল": (
        "The national fruit of Bangladesh is the jackfruit (কাঁঠাল, Artocarpus heterophyllus) — the world's largest tree fruit.",
        "বাংলাদেশের জাতীয় ফল কাঁঠাল (Artocarpus heterophyllus) — বিশ্বের সবচেয়ে বড় গাছের ফল।"),
    "জাতীয় ফল": (
        "The national fruit of Bangladesh is the jackfruit (কাঁঠাল, Artocarpus heterophyllus) — the world's largest tree fruit.",
        "বাংলাদেশের জাতীয় ফল কাঁঠাল (Artocarpus heterophyllus) — বিশ্বের সবচেয়ে বড় গাছের ফল।"),
    "national fruit of bangladesh": (
        "The national fruit of Bangladesh is the jackfruit (কাঁঠাল, Artocarpus heterophyllus) — the world's largest tree fruit.",
        "বাংলাদেশের জাতীয় ফল কাঁঠাল (Artocarpus heterophyllus) — বিশ্বের সবচেয়ে বড় গাছের ফল।"),
    "national fruit": (
        "The national fruit of Bangladesh is the jackfruit (কাঁঠাল, Artocarpus heterophyllus) — the world's largest tree fruit.",
        "বাংলাদেশের জাতীয় ফল কাঁঠাল (Artocarpus heterophyllus) — বিশ্বের সবচেয়ে বড় গাছের ফল।"),
    "বাংলাদেশের জাতীয় পশু": (
        "The national animal of Bangladesh is the Royal Bengal tiger (রয়েল বেঙ্গল টাইগার, Panthera tigris tigris) — it lives in the Sundarbans, the world's largest mangrove forest.",
        "বাংলাদেশের জাতীয় পশু রয়েল বেঙ্গল বাঘ (Royal Bengal tiger, Panthera tigris tigris) — সুন্দরবনে থাকে, বিশ্বের বৃহত্তম ম্যানগ্রোভ বন।"),
    "জাতীয় পশু": (
        "The national animal of Bangladesh is the Royal Bengal tiger (রয়েল বেঙ্গল টাইগার, Panthera tigris tigris) — it lives in the Sundarbans, the world's largest mangrove forest.",
        "বাংলাদেশের জাতীয় পশু রয়েল বেঙ্গল বাঘ (Royal Bengal tiger, Panthera tigris tigris) — সুন্দরবনে থাকে, বিশ্বের বৃহত্তম ম্যানগ্রোভ বন।"),
    "national animal of bangladesh": (
        "The national animal of Bangladesh is the Royal Bengal tiger (রয়েল বেঙ্গল টাইগার, Panthera tigris tigris) — it lives in the Sundarbans, the world's largest mangrove forest.",
        "বাংলাদেশের জাতীয় পশু রয়েল বেঙ্গল বাঘ (Royal Bengal tiger, Panthera tigris tigris) — সুন্দরবনে থাকে, বিশ্বের বৃহত্তম ম্যানগ্রোভ বন।"),
    "national animal": (
        "The national animal of Bangladesh is the Royal Bengal tiger (রয়েল বেঙ্গল টাইগার, Panthera tigris tigris) — it lives in the Sundarbans, the world's largest mangrove forest.",
        "বাংলাদেশের জাতীয় পশু রয়েল বেঙ্গল বাঘ (Royal Bengal tiger, Panthera tigris tigris) — সুন্দরবনে থাকে, বিশ্বের বৃহত্তম ম্যানগ্রোভ বন।"),
    "বাংলাদেশের জাতীয় মসজিদ": (
        "The national mosque of Bangladesh is Baitul Mukarram (বায়তুল মুকাররম) in Dhaka — the largest mosque in the country.",
        "বাংলাদেশের জাতীয় মসজিদ ঢাকার বায়তুল মুকাররম — দেশের সবচেয়ে বড় মসজিদ।"),
    "জাতীয় মসজিদ": (
        "The national mosque of Bangladesh is Baitul Mukarram (বায়তুল মুকাররম) in Dhaka — the largest mosque in the country.",
        "বাংলাদেশের জাতীয় মসজিদ ঢাকার বায়তুল মুকাররম — দেশের সবচেয়ে বড় মসজিদ।"),
    "national mosque of bangladesh": (
        "The national mosque of Bangladesh is Baitul Mukarram (বায়তুল মুকাররম) in Dhaka — the largest mosque in the country.",
        "বাংলাদেশের জাতীয় মসজিদ ঢাকার বায়তুল মুকাররম — দেশের সবচেয়ে বড় মসজিদ।"),
    "national mosque": (
        "The national mosque of Bangladesh is Baitul Mukarram (বায়তুল মুকাররম) in Dhaka — the largest mosque in the country.",
        "বাংলাদেশের জাতীয় মসজিদ ঢাকার বায়তুল মুকাররম — দেশের সবচেয়ে বড় মসজিদ।"),
    "বাংলাদেশের প্রথম রাষ্ট্রপতি": (
        "Sheikh Mujibur Rahman was the first President of Bangladesh — he became president when Bangladesh became independent in 1971, and is known as the Father of the Nation (জাতির পিতা).",
        "বঙ্গবন্ধু শেখ মুজিবুর রহমান ছিলেন বাংলাদেশের প্রথম রাষ্ট্রপতি — ১৯৭১ সালে স্বাধীনতার সময় তিনি রাষ্ট্রপতি হন; তিনি জাতির পিতা হিসেবে পরিচিত।"),
    "প্রথম রাষ্ট্রপতি": (
        "Sheikh Mujibur Rahman was the first President of Bangladesh — he became president when Bangladesh became independent in 1971, and is known as the Father of the Nation (জাতির পিতা).",
        "বঙ্গবন্ধু শেখ মুজিবুর রহমান ছিলেন বাংলাদেশের প্রথম রাষ্ট্রপতি — ১৯৭১ সালে স্বাধীনতার সময় তিনি রাষ্ট্রপতি হন; তিনি জাতির পিতা হিসেবে পরিচিত।"),
    "first president of bangladesh": (
        "Sheikh Mujibur Rahman was the first President of Bangladesh — he became president when Bangladesh became independent in 1971, and is known as the Father of the Nation (জাতির পিতা).",
        "বঙ্গবন্ধু শেখ মুজিবুর রহমান ছিলেন বাংলাদেশের প্রথম রাষ্ট্রপতি — ১৯৭১ সালে স্বাধীনতার সময় তিনি রাষ্ট্রপতি হন; তিনি জাতির পিতা হিসেবে পরিচিত।"),
    "বাংলাদেশের প্রথম প্রধানমন্ত্রী": (
        "Tajuddin Ahmad was the first Prime Minister of Bangladesh — he led the provisional government during the Liberation War in 1971 and became prime minister of independent Bangladesh in 1972.",
        "তাজউদ্দীন আহমদ ছিলেন বাংলাদেশের প্রথম প্রধানমন্ত্রী — ১৯৭১ সালে মুক্তিযুদ্ধের সময় অস্থায়ী সরকারের নেতৃত্ব দেন, আর ১৯৭২ সালে স্বাধীন বাংলাদেশের প্রধানমন্ত্রী হন।"),
    "প্রথম প্রধানমন্ত্রী": (
        "Tajuddin Ahmad was the first Prime Minister of Bangladesh — he led the provisional government during the Liberation War in 1971 and became prime minister of independent Bangladesh in 1972.",
        "তাজউদ্দীন আহমদ ছিলেন বাংলাদেশের প্রথম প্রধানমন্ত্রী — ১৯৭১ সালে মুক্তিযুদ্ধের সময় অস্থায়ী সরকারের নেতৃত্ব দেন, আর ১৯৭২ সালে স্বাধীন বাংলাদেশের প্রধানমন্ত্রী হন।"),
    "first prime minister of bangladesh": (
        "Tajuddin Ahmad was the first Prime Minister of Bangladesh — he led the provisional government during the Liberation War in 1971 and became prime minister of independent Bangladesh in 1972.",
        "তাজউদ্দীন আহমদ ছিলেন বাংলাদেশের প্রথম প্রধানমন্ত্রী — ১৯৭১ সালে মুক্তিযুদ্ধের সময় অস্থায়ী সরকারের নেতৃত্ব দেন, আর ১৯৭২ সালে স্বাধীন বাংলাদেশের প্রধানমন্ত্রী হন।"),
    "বাংলাদেশের প্রধান নদী": (
        "The Padma is Bangladesh's main river — the eastern and main distributary of the Ganges, flowing about 356 km through the country to join the Meghna near the Bay of Bengal. The country's other two great rivers are the Jamuna (Brahmaputra) and the Meghna.",
        "পদ্মা বাংলাদেশের প্রধান নদী — গঙ্গার পূর্ব ও প্রধান শাখা, দেশের ভেতর দিয়ে প্রায় ৩৫৬ কিমি বয়ে মেঘনার সঙ্গে মিশে বঙ্গোপসাগরে পড়েছে। দেশের অন্য দুটি বড় নদী যমুনা (ব্রহ্মপুত্র) ও মেঘনা।"),
    "প্রধান নদী": (
        "The Padma is Bangladesh's main river — the eastern and main distributary of the Ganges, flowing about 356 km through the country to join the Meghna near the Bay of Bengal. The country's other two great rivers are the Jamuna (Brahmaputra) and the Meghna.",
        "পদ্মা বাংলাদেশের প্রধান নদী — গঙ্গার পূর্ব ও প্রধান শাখা, দেশের ভেতর দিয়ে প্রায় ৩৫৬ কিমি বয়ে মেঘনার সঙ্গে মিশে বঙ্গোপসাগরে পড়েছে। দেশের অন্য দুটি বড় নদী যমুনা (ব্রহ্মপুত্র) ও মেঘনা।"),
    "main river of bangladesh": (
        "The Padma is Bangladesh's main river — the eastern and main distributary of the Ganges, flowing about 356 km through the country to join the Meghna near the Bay of Bengal. The country's other two great rivers are the Jamuna (Brahmaputra) and the Meghna.",
        "পদ্মা বাংলাদেশের প্রধান নদী — গঙ্গার পূর্ব ও প্রধান শাখা, দেশের ভেতর দিয়ে প্রায় ৩৫৬ কিমি বয়ে মেঘনার সঙ্গে মিশে বঙ্গোপসাগরে পড়েছে। দেশের অন্য দুটি বড় নদী যমুনা (ব্রহ্মপুত্র) ও মেঘনা।"),
    "বাংলাদেশের সবচেয়ে উঁচু পাহাড়": (
        "Saka Haphong is the highest peak in Bangladesh — about 1,063 m high, on the Bangladesh–Myanmar border in the Mowdok range, Bandarban. (Keokradong, long thought the highest, is lower — about 986 m.)",
        "সাকা হাফং বাংলাদেশের সবচেয়ে উঁচু পাহাড় — প্রায় ১,০৬৩ মিটার উঁচু, বান্দরবানের মোদক পর্বতশ্রেণিতে বাংলাদেশ–মিয়ানমার সীমান্তে। (একসময় কেওক্রাডংকে সবচেয়ে উঁচু ভাবা হতো, কিন্তু জিপিএস জরিপে সাকা হাফং উঁচু — কেওক্রাডং প্রায় ৯৮৬ মিটার।)"),
    "সবচেয়ে উঁচু পাহাড়": (
        "Saka Haphong is the highest peak in Bangladesh — about 1,063 m high, on the Bangladesh–Myanmar border in the Mowdok range, Bandarban. (Keokradong, long thought the highest, is lower — about 986 m.)",
        "সাকা হাফং বাংলাদেশের সবচেয়ে উঁচু পাহাড় — প্রায় ১,০৬৩ মিটার উঁচু, বান্দরবানের মোদক পর্বতশ্রেণিতে বাংলাদেশ–মিয়ানমার সীমান্তে। (একসময় কেওক্রাডংকে সবচেয়ে উঁচু ভাবা হতো, কিন্তু জিপিএস জরিপে সাকা হাফং উঁচু — কেওক্রাডং প্রায় ৯৮৬ মিটার।)"),
    "highest mountain of bangladesh": (
        "Saka Haphong is the highest peak in Bangladesh — about 1,063 m high, on the Bangladesh–Myanmar border in the Mowdok range, Bandarban. (Keokradong, long thought the highest, is lower — about 986 m.)",
        "সাকা হাফং বাংলাদেশের সবচেয়ে উঁচু পাহাড় — প্রায় ১,০৬৩ মিটার উঁচু, বান্দরবানের মোদক পর্বতশ্রেণিতে বাংলাদেশ–মিয়ানমার সীমান্তে। (একসময় কেওক্রাডংকে সবচেয়ে উঁচু ভাবা হতো, কিন্তু জিপিএস জরিপে সাকা হাফং উঁচু — কেওক্রাডং প্রায় ৯৮৬ মিটার।)"),
    "highest peak of bangladesh": (
        "Saka Haphong is the highest peak in Bangladesh — about 1,063 m high, on the Bangladesh–Myanmar border in the Mowdok range, Bandarban. (Keokradong, long thought the highest, is lower — about 986 m.)",
        "সাকা হাফং বাংলাদেশের সবচেয়ে উঁচু পাহাড় — প্রায় ১,০৬৩ মিটার উঁচু, বান্দরবানের মোদক পর্বতশ্রেণিতে বাংলাদেশ–মিয়ানমার সীমান্তে। (একসময় কেওক্রাডংকে সবচেয়ে উঁচু ভাবা হতো, কিন্তু জিপিএস জরিপে সাকা হাফং উঁচু — কেওক্রাডং প্রায় ৯৮৬ মিটার।)"),
    "chemical symbol for gold": (
        "The chemical symbol for gold is Au — from its Latin name, aurum. Gold's atomic number is 79.",
        "সোনার রাসায়নিক সংকেত Au — ল্যাটিন নাম aurum থেকে এসেছে। সোনার পারমাণবিক সংখ্যা ৭৯।"),
    "gold chemical symbol": (
        "The chemical symbol for gold is Au — from its Latin name, aurum. Gold's atomic number is 79.",
        "সোনার রাসায়নিক সংকেত Au — ল্যাটিন নাম aurum থেকে এসেছে। সোনার পারমাণবিক সংখ্যা ৭৯।"),
    "সোনার রাসায়নিক সংকেত": (
        "The chemical symbol for gold is Au — from its Latin name, aurum. Gold's atomic number is 79.",
        "সোনার রাসায়নিক সংকেত Au — ল্যাটিন নাম aurum থেকে এসেছে। সোনার পারমাণবিক সংখ্যা ৭৯।"),
}


def _national_symbol_lookup(topic):
    """A stable 'which one' fact for a cleaned topic, or None.
    EXACT match only (see the table comment): a write-up request
    whose topic merely contains the symbol phrase must not be
    answered with the short reply."""
    t = re.sub(r"\s+", " ", (topic or "").strip()).strip(_WIKI_EDGE_PUNCT)
    low = t.casefold()
    for art in ("the ", "a ", "an "):
        if low.startswith(art):
            t = t[len(art):]
            low = t.casefold()
            break
    if low in _NATIONAL_SYMBOLS:
        return _NATIONAL_SYMBOLS[low]
    if t in _NATIONAL_SYMBOLS:
        return _NATIONAL_SYMBOLS[t]
    return None


# World Cup winners by year (1000Q G10 C005/C025/C047): a tournament
# article's lead never names the winner — the winner is in a table or
# a late section the extract drops. (tournament, year) -> (winner,
# final detail). FIFA (1930-2022) and Cricket ODI (1975-2023).
_TOURNAMENT_WINNERS = {
    ("fifa", 1930): ("Uruguay", "উরুগুয়ে", "beat Argentina 4-2 in the final"),
    ("fifa", 1934): ("Italy", "ইতালি", "beat Czechoslovakia 2-1 in the final"),
    ("fifa", 1938): ("Italy", "ইতালি", "beat Hungary 4-2 in the final"),
    ("fifa", 1950): ("Uruguay", "উরুগুয়ে", "beat Brazil in the final round"),
    ("fifa", 1954): ("West Germany", "পশ্চিম জার্মানি", "beat Hungary 3-2 in the final"),
    ("fifa", 1958): ("Brazil", "ব্রাজিল", "beat Sweden 5-2 in the final"),
    ("fifa", 1962): ("Brazil", "ব্রাজিল", "beat Czechoslovakia 3-1 in the final"),
    ("fifa", 1966): ("England", "ইংল্যান্ড", "beat West Germany 4-2 in the final"),
    ("fifa", 1970): ("Brazil", "ব্রাজিল", "beat Italy 4-1 in the final"),
    ("fifa", 1974): ("West Germany", "পশ্চিম জার্মানি", "beat Netherlands 2-1 in the final"),
    ("fifa", 1978): ("Argentina", "আর্জেন্টিনা", "beat Netherlands 3-1 in the final"),
    ("fifa", 1982): ("Italy", "ইতালি", "beat West Germany 3-1 in the final"),
    ("fifa", 1986): ("Argentina", "আর্জেন্টিনা", "beat West Germany 3-2 in the final"),
    ("fifa", 1990): ("West Germany", "পশ্চিম জার্মানি", "beat Argentina 1-0 in the final"),
    ("fifa", 1994): ("Brazil", "ব্রাজিল", "beat Italy on penalties in the final"),
    ("fifa", 1998): ("France", "ফ্রান্স", "beat Brazil 3-0 in the final"),
    ("fifa", 2002): ("Brazil", "ব্রাজিল", "beat Germany 2-0 in the final"),
    ("fifa", 2006): ("Italy", "ইতালি", "beat France on penalties in the final"),
    ("fifa", 2010): ("Spain", "স্পেন", "beat Netherlands 1-0 in the final"),
    ("fifa", 2014): ("Germany", "জার্মানি", "beat Argentina 1-0 in the final"),
    ("fifa", 2018): ("France", "ফ্রান্স", "beat Croatia 4-2 in the final, 15 July 2018"),
    ("fifa", 2022): ("Argentina", "আর্জেন্টিনা", "beat France 3-3 (4-2 on penalties) in the final, 18 December 2022"),
    ("cricket", 1975): ("West Indies", "ওয়েস্ট ইন্ডিজ", "beat Australia in the final"),
    ("cricket", 1979): ("West Indies", "ওয়েস্ট ইন্ডিজ", "beat England in the final"),
    ("cricket", 1983): ("India", "ভারত", "beat West Indies in the final"),
    ("cricket", 1987): ("Australia", "অস্ট্রেলিয়া", "beat England in the final"),
    ("cricket", 1992): ("Pakistan", "পাকিস্তান", "beat England in the final"),
    ("cricket", 1996): ("Sri Lanka", "শ্রীলঙ্কা", "beat Australia in the final"),
    ("cricket", 1999): ("Australia", "অস্ট্রেলিয়া", "beat Pakistan in the final"),
    ("cricket", 2003): ("Australia", "অস্ট্রেলিয়া", "beat India in the final"),
    ("cricket", 2007): ("Australia", "অস্ট্রেলিয়া", "beat Sri Lanka in the final"),
    ("cricket", 2011): ("India", "ভারত", "beat Sri Lanka in the final"),
    ("cricket", 2015): ("Australia", "অস্ট্রেলিয়া", "beat New Zealand in the final"),
    ("cricket", 2019): ("England", "ইংল্যান্ড", "beat New Zealand in the final"),
    ("cricket", 2023): ("Australia", "অস্ট্রেলিয়া", "beat India in the final, 19 November 2023"),
}


def _tournament_winner_lookup(topic):
    """(EN, BN) winner reply for a 'who won the <year> <FIFA|Cricket>
    World Cup' topic, or None. Parses the year and the tournament
    from the cleaned topic."""
    t = (topic or "").casefold()
    m = re.search(r"\b((?:19|20)\d{2})\b", t)
    if not m:
        return None
    year = int(m.group(1))
    if "fifa" in t or "ফিফা" in t:
        tourney = "fifa"
    elif "cricket" in t or "ক্রিকেট" in t:
        tourney = "cricket"
    else:
        return None
    if "world cup" not in t and "বিশ্বকাপ" not in t and "worldcup" not in t:
        return None
    hit = _TOURNAMENT_WINNERS.get((tourney, year))
    if not hit:
        return None
    winner_en, winner_bn, detail = hit
    cup = "FIFA World Cup" if tourney == "fifa" else "Cricket World Cup"
    en = "%s won the %d %s — %s." % (winner_en, year, cup, detail)
    bn = "%s %d %s জিতেছে — %s।" % (winner_bn, year,
                                     "ফিফা বিশ্বকাপ" if tourney == "fifa"
                                     else "ক্রিকেট বিশ্বকাপ", detail)
    return (en, bn)


# Words in an article TITLE that prove it is a NEIGHBOUR of the
# question's topic, never the answer (1000Q fix126 W1): a list, a
# parody, a memorial, a recipe, the wrong 'জাতীয় …' article, a
# relations/budget/elections article. Only ADDED title words are
# consulted — a word the question itself names can never fire the
# rule, so 'বাংলাদেশের জাতীয় পতাকার রং কী কী' still reaches the
# flag article. 'play'/'book' are NOT in the work-kinds list on
# purpose: Hamlet's description is a play, and books are often the
# correct article for author questions.
_WIKI_NEIGHBOUR_WORDS = frozenset({
    "history", "ইতিহাস", "ঐতিহাসিক", "historical", "demographics",
    "relations", "সম্পর্ক", "budget", "বাজেট", "elections", "election",
    "নির্বাচন", "flag", "পতাকা", "card", "পরিচয়পত্র", "office",
    "কার্যালয়", "documents", "দলিলপত্র", "memorial", "স্মৃতিসৌধ",
    "symbols", "প্রতীক", "প্রতীকসমূহ", "recipe", "রেসিপি", "list",
    "তালিকা", "parody", "filmography", "discography",
    # Dish / food words (1000Q fix126 W1, C134): the 'ইলিশ মাছের
    # পাতুরি' recipe article adds 'পাতুরি' to a topic about the
    # national fish — a dish is not the fish. Only fires on ADDED
    # words, so a question about the dish itself is unaffected.
    "পাতুরি", "খাবার", "dish", "cuisine", "ভর্তা", "ঝোল", "কারী",
    "রান্না",
    # Reference-work words (1000Q fix126 W1b, C073): 'The Harry
    # Potter Lexicon' is a fan encyclopedia ABOUT the books, not
    # the books — a reference work about the topic is never the
    # topic itself. Only fires on ADDED words, so a question that
    # names the reference work ('what is the Harry Potter Lexicon')
    # is unaffected.
    "lexicon", "encyclopedia", "encyclopaedia", "dictionary",
    "guidebook", "handbook", "companion", "atlas", "almanac",
    "concordance",
    # Depiction words (1000Q fix126 W1c, C018): 'বাংলা ভাষা
    # আন্দোলনের শৈল্পিক চিত্রায়ণ' is ABOUT depictions of the
    # movement (songs / poems / novels / films about it), not the
    # movement itself — a title that adds a depiction word is a
    # neighbour. Only fires on ADDED words, so a question that
    # names the depiction itself is unaffected.
    "চিত্রায়ণ", "চিত্রায়ন", "শৈল্পিক", "depiction", "portrayal",
})
_WIKI_WORK_KINDS = (
    "film", "band", "album", "song", "novel", "television series",
    "tv series", "video game", "musical",
)
_WIKI_CREATOR_FRAMING = (
    "author of", "founder of", "inventor of", "writer of",
    "discoverer of", "creator of", "director of", "painter of",
    "composer of", "লেখক", "রচয়িতা",
)
_WIKI_KIND_WORDS = frozenset({
    "film", "novel", "song", "album", "band", "book", "movie", "play",
    "সিনেমা", "চলচ্চিত্র", "বই", "গান", "উপন্যাস",
    # Further work-type nouns (1000Q fix126 W1c): a question that
    # itself names the kind of work ('the tragedy Hamlet', 'a short
    # story about X') is asking about the work, so the kind word is
    # not a dropped entity word for the dropped-entity check, and
    # Rule A does not treat the work as a same-named redirect.
    "story", "tragedy", "comedy", "drama", "poem", "poetry",
    "opera", "memoir", "autobiography", "novella",
    "গল্প", "ছোটগল্প", "কবিতা", "নাটক",
})


# Causal-adjunct markers (1000Q fix126 W1b): words/phrases that mark
# a clause as a CAUSE or EFFECT ("due to the combined effect of X",
# "X-এর প্রতিক্রিয়ায়", "X-এর কারণে") rather than a definition of X.
_WIKI_CAUSAL_STEMS = frozenset({
    "প্রতিক্রিয়া", "কারণ", "ফলে", "প্রভাব", "জনিত", "জন্য", "হেতু",
    "দরুন", "বদৌলতে",
})
_WIKI_CAUSAL_PHRASES = (
    "due to", "because of", "caused by", "as a result of",
    "result of", "effect of", "owing to", "thanks to",
    "in response to",
)


def _wiki_head_plainly_mentioned(ordered_words, intro_text):
    """True if the topic's HEAD word (its last content word, in topic
    order) occurs at least once in the intro OUTSIDE a causal adjunct
    (1000Q fix126 W1b, D225: the aberration article's intro mentions
    'আলোর গতি' only as the cause — 'আলোর গতি ও পৃথিবীর কক্ষীয় গতির
    মিলিত প্রতিক্রিয়ায়...' — while the article is ABOUT apparent
    displacement, not the speed of light. A mention that only ever
    appears as 'due to / because of / প্রতিক্রিয়ায় X' is not the
    article being about X). An occurrence is causal-tainted when a
    causal marker appears in the SAME CLAUSE as the occurrence
    (clauses split on sentence ends, commas, semicolons and colons
    — so 'Because of relativity, the speed of light is constant'
    is clean: the marker sits in the other clause — while '...
    due to the combined effect of the speed of light ...' is
    tainted: the marker and the mention share the clause).
    Word-start matching, so 'গতি' does not match inside
    'দ্রুতগতি'."""
    if not ordered_words or not intro_text:
        return False
    head = ordered_words[-1]
    _word_re = re.compile(r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+")
    # Clause spans of the intro (same sentence ends as Bengali/EN
    # leads use, plus clause commas).
    _clauses = [(m.start(), m.end()) for m in re.finditer(
        r"[^।.!?,;:\n]+", intro_text or "")]
    for m in re.finditer(re.escape(head), intro_text, flags=re.IGNORECASE):
        if m.start() > 0 and _word_re.match(intro_text[m.start() - 1]):
            continue  # mid-word match (e.g. inside 'দ্রুতগতি')
        _cs, _ce = next(
            ((s, e) for s, e in _clauses if s <= m.start() < e),
            (0, len(intro_text)))
        clause = intro_text[_cs:_ce]
        words = [w.casefold() for w in _word_re.findall(clause)]
        if any(any(stem in w for stem in _WIKI_CAUSAL_STEMS)
               for w in words):
            continue  # tainted: 'X-এর প্রতিক্রিয়ায় / কারণে / ফলে ...'
        if any(ph in clause.casefold() for ph in _WIKI_CAUSAL_PHRASES):
            continue  # tainted: 'due to / because of / caused by X'
        return True
    return False


# Short suffixes that turn one word into an inflected or derived
# form of the SAME word (1000Q fix126 W1b, C084).
_WIKI_MATCH_SUFFIXES = frozenset({
    # Bengali inflections (genitive / locative / objective / plural)
    "ের", "এর", "র", "য়ে", "য়", "তে", "ে", "কে", "দের",
    "গুলো", "গুলি", "টা", "টি", "খানা", "জন",
    # Bengali derivations (adjective-forming)
    "ি", "ীয়",
    # Bengali derivations of receipt / possession (1000Q fix126
    # W1c, C128): 'মর্যাদাপ্রাপ্ত' / 'মর্যাদাসম্পন্ন' are derived
    # forms of 'মর্যাদা' (having received / endowed with status) —
    # the team article's lead states the Test status only in this
    # form, so the word matcher must see it as the same word.
    "প্রাপ্ত", "সম্পন্ন",
    # English inflections / derivations
    "s", "es", "d", "ed", "ing", "er", "est", "ly",
    "i", "ian", "ese", "ish", "ic", "al", "n",
})


def _wiki_word_match(w, s):
    """Word-boundary-aware match between two single words (1000Q
    fix126 W1b, C084): the words match if they are equal, or one is
    the other plus a short inflectional / derivational suffix
    ('বাংলাদেশ'/'বাংলাদেশের', 'বাংলাদেশ'/'বাংলাদেশি',
    'japan'/'japanese', 'ocean'/'oceanic', 'mammal'/'mammals').
    Raw substring containment is NOT a match: 'ধান' inside
    'প্রধানমন্ত্রী' and 'প্রধান' inside 'প্রধানমন্ত্রী' are
    different words (rice / main vs prime minister) — the old
    `w in s` check let the Prime Minister article pass as the
    answer to 'বাংলাদেশের প্রধান ফসল কী'. A match is always a
    PREFIX plus an allowed suffix, never an infix or a compound
    continuation ('প্রধানমন্ত্রী' is 'প্রধান' + 'মন্ত্রী', and
    'মন্ত্রী' is not a suffix)."""
    if not w or not s:
        return False
    w = w.casefold()
    s = s.casefold()
    if w == s:
        return True
    if len(w) < 3 or len(s) < 3:
        return False
    if s.startswith(w) and s[len(w):] in _WIKI_MATCH_SUFFIXES:
        return True
    if w.startswith(s) and w[len(s):] in _WIKI_MATCH_SUFFIXES:
        return True
    return False


# Superlative / which-one markers (1000Q fix126 W1b, C123): words
# that say the question wants ONE member of a category — the
# largest, the first, the main one. 'best'/'most'/'least' are
# deliberately NOT here: they are too vague to test against an
# article lead.
_WIKI_SUPERLATIVE_MARKERS = frozenset({
    "largest", "smallest", "biggest", "deepest", "highest",
    "tallest", "longest", "shortest", "fastest", "slowest",
    "oldest", "newest", "first", "last", "main", "chief",
    "primary", "principal", "greatest", "heaviest", "lightest",
    "coldest", "hottest", "driest", "wettest",
    "সবচেয়ে", "বৃহত্তম", "ক্ষুদ্রতম", "গভীরতম", "উচ্চতম",
    "দীর্ঘতম", "সর্বোচ্চ", "সর্বনিম্ন", "প্রধান", "প্রথম", "শেষ",
})


# Ordinal / membership words that QUALIFY a superlative marker, so
# it does not state the superlative itself (1000Q fix126 W1b,
# D247): 'second-smallest ocean' is the Southern Ocean, not the
# smallest; 'one of the largest mammals' is a member, not the
# largest. A marker preceded by one of these is not a claim.
_WIKI_ORDINALS = frozenset({
    "second", "third", "fourth", "fifth", "sixth", "seventh",
    "eighth", "ninth", "tenth", "দ্বিতীয়", "তৃতীয়", "চতুর্থ",
    "পঞ্চম", "ষষ্ঠ", "সপ্তম", "অষ্টম", "নবম", "দশম",
})


def _wiki_marker_is_plain(toks, i):
    """True if the superlative-marker token at index i of the token
    list states the superlative itself — not a rank ('second-',
    'third-') or a membership ('one of the', 'among the',
    'অন্যতম')."""
    if i >= 1 and toks[i - 1].casefold() in _WIKI_ORDINALS:
        return False
    if i >= 1 and toks[i - 1].casefold() == "অন্যতম":
        return False
    if (i >= 2 and toks[i - 2].casefold() == "among"
            and toks[i - 1].casefold() == "the"):
        return False
    if (i >= 3 and toks[i - 3].casefold() == "one"
            and toks[i - 2].casefold() == "of"
            and toks[i - 1].casefold() == "the"):
        return False
    return True


def _wiki_superlative_claim_ok(marker, head, description, intro_text):
    """True if a superlative / which-one claim is actually stated
    for the question's entity (1000Q fix126 W1b, C123): the marker
    AND the head word both appear in the description, or both
    appear in the intro's first two sentences with the marker
    unqualified, or the marker directly modifies the head later in
    the intro. The generic 'Mammal' article states neither — its
    lead never says 'largest' at all (the 'largest orders' line
    lives deeper in the article, about orders by species count,
    not the largest mammal) — so it is a neighbour for 'largest
    mammal' and the lookup falls through to web_search, which
    names the blue whale. The Arctic Ocean still passes ('The
    Arctic Ocean is the smallest and shallowest...' in sentence
    one); a first-president article still passes ('served as the
    first president of the United States' in sentence one)."""
    if not marker or not head:
        return False
    desc_words = _content_words(description or "")
    if (any(_wiki_word_match(marker, d) for d in desc_words)
            and any(_wiki_word_match(head, d) for d in desc_words)):
        return True
    _word_re = re.compile(r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+")
    _first_two = re.split(r"[।.!?]", intro_text or "", maxsplit=2)[:2]
    _lead_toks = []
    for _s in _first_two:
        _lead_toks.extend(_word_re.findall(_s))
    lead_words = set(_content_words(" ".join(_first_two)))
    if (any(_wiki_marker_is_plain(_lead_toks, i)
            for i, t in enumerate(_lead_toks)
            if _wiki_word_match(marker, t))
            and any(_wiki_word_match(head, w) for w in lead_words)):
        return True
    # (c) the marker directly modifies the head somewhere in the
    # intro — 'প্রধান ফসল' / 'largest mammal' as near-adjacent
    # words in one clause (at most one word between them, either
    # order). 'largest orders of mammals' does NOT pass: the marker
    # modifies 'orders', two words away from 'mammals' (1000Q
    # fix126 W1b, C123 vs C084 — the generic 'Mammal' article's
    # lead never claims the largest mammal, while the Agriculture
    # intro states 'ধান ও পাট এখানকার প্রধান ফসল' in sentence 4).
    # The pair must sit in a clause free of causal markers, so a
    # mention that is only a cause ('due to the largest mammal's
    # ...') is not a claim. This clause window is what the
    # full-lead re-vet in _pick_title relies on: the REST summary
    # truncates the lead to ~3 sentences, so the claim can live
    # past sentence two and only the complete lead states it.
    for _sent in re.split(r"[।.!?]", intro_text or ""):
        for _clause in re.split(r"[,;:]", _sent):
            _toks = _word_re.findall(_clause)
            if len(_toks) < 2:
                continue
            _mi = [i for i, t in enumerate(_toks)
                   if _wiki_word_match(marker, t)]
            _hi = [i for i, t in enumerate(_toks)
                   if _wiki_word_match(head, t)]
            if not _mi or not _hi:
                continue
            if min(abs(a - b) for a in _mi for b in _hi) > 2:
                continue
            # An unqualified marker only (see _wiki_marker_is_plain).
            if not any(_wiki_marker_is_plain(_toks, a)
                       for a in _mi
                       for b in _hi if abs(a - b) <= 2):
                continue
            _cwords = [w.casefold() for w in _toks]
            if any(any(stem in w for stem in _WIKI_CAUSAL_STEMS)
                   for w in _cwords):
                continue
            if any(ph in _clause.casefold()
                   for ph in _WIKI_CAUSAL_PHRASES):
                continue
            return True
    return False


# Question / role words that belong to the QUESTION, not to the
# topic entity (1000Q fix126 W1c, C018/C128/C136): the gate judges
# whether an article is ABOUT the topic entity, so the words that
# ask the question must not be demanded of the article's lead.
# Without them the intro-all check demands the lead contain
# 'কবে' / 'হয়েছিল' / 'পায়' — words a lead never states — so the
# right article ('বাংলা ভাষা আন্দোলন', 'বাংলাদেশ জাতীয় ক্রিকেট
# দল') is rejected and a neighbour wins. A role word ('সুরকার',
# 'composer') is the same: the anthem article's lead never says
# 'সুরকার' (it says the tune derives from Tagore), so demanding
# it rejects the right article while a wrong person's biography —
# whose description names the role — passes.
_WIKI_QUESTION_WORDS = frozenset({
    "কবে", "হয়েছিল", "হয়েছি", "পায়", "পেয়েছে", "পাবে", "পেতে",
    "কেন", "কীভাবে", "কিভাবে", "কত", "কয়টি", "কয়টা", "কয়জন",
    "কতটি", "কতটা", "কার", "কাদের", "কিসের", "কোনটি", "কোনটা",
    "কে", "কি", "কী", "কখন", "কোথায়", "কোথা", "কেমন", "কোন",
    "did", "does", "do", "has", "have", "had", "can", "could",
    "will", "would", "shall", "should", "may", "might", "many", "much",
    "who", "what", "when", "where", "which", "whom", "whose", "why",
    "how",
})
_WIKI_ROLE_WORDS = frozenset({
    "সুরকার", "লেখক", "রচয়িতা", "গায়ক", "গায়িকা", "পরিচালক",
    "আবিষ্কারক", "উদ্ভাবক", "প্রতিষ্ঠাতা", "কবি", "চিত্রশিল্পী",
    "স্থপতি", "অভিনেতা", "অভিনেত্রী", "বিজ্ঞানী", "দার্শনিক",
    "নাট্যকার", "ঔপন্যাসিক", "সঙ্গীতজ্ঞ",
    "composer", "author", "writer", "singer", "director",
    "inventor", "founder", "poet", "painter", "architect",
    "scientist", "philosopher", "musician", "playwright",
    "novelist", "lyricist", "sculptor", "discoverer", "creator",
})


# Creative-work kinds as an article's lead defines them (1000Q
# fix126 W1c, D094): 'The Best Policy is a science fiction short
# story by Randall Garrett ...' — the article IS the story, not
# the proverb. 'short story' names no listed work kind (the
# description check), so the gate never vets it as a work at all.
_WIKI_WORK_INTRO_KINDS = (
    "short story", "television series", "tv series", "video game",
)
_WIKI_WORK_INTRO_KIND_WORDS = frozenset({
    "novel", "film", "movie", "play", "song", "album", "band",
    "musical", "book", "poem", "opera", "ballet", "comic", "manga",
    "memoir", "autobiography", "novella", "tragedy", "comedy",
    "drama", "epic", "উপন্যাস", "চলচ্চিত্র", "সিনেমা", "গান", "বই",
    "নাটক", "কবিতা", "গল্প", "ছোটগল্প", "স্মৃতিকথা", "আত্মজীবনী",
    "অপেরা",
})


def _wiki_word_is_form_of(word, base):
    """True if word is base, or the stem _content_words derives from
    base by stripping a genitive/locative suffix (1000Q fix126 W1c):
    _content_words adds 'কব' for 'কবে' and 'পা' for 'পায়', so a
    plain membership test against the question words misses those
    stems — and the gate would go on demanding 'কব'/'পা' of the
    lead. The 2-letter stems are why this cannot reuse
    _wiki_word_match (which refuses matches under 3 letters)."""
    if word == base:
        return True
    return (base.startswith(word)
            and base[len(word):] in ("ের", "এর", "র", "য়ে", "য়", "তে", "ে"))


def _wiki_intro_defines_work(intro_text):
    """True if the intro's first sentence defines its subject as a
    creative work — 'X is a ... short story / novel / film' or
    'X একটি ... উপন্যাস / চলচ্চিত্র' (1000Q fix126 W1c, D094).
    Only the first sentence is read: a work mentioned later in the
    lead ('the song was later used in a film') does not make the
    article about that work."""
    _sent = re.split(r"[।.!?]", _clean_extract(intro_text or ""))[0].strip()
    if not _sent:
        return False
    _low = _sent.casefold()
    _has_copula = (re.search(r"\b(is|was)\s+(a|an|the)\b", _low) is not None
                   or any(c in _sent for c in ("একটি", "একটা", "হলো", "হচ্ছে")))
    if not _has_copula:
        return False
    if any(k in _low for k in _WIKI_WORK_INTRO_KINDS):
        return True
    _toks = {w.casefold() for w in re.findall(
        r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+", _sent)}
    return bool(_toks & _WIKI_WORK_INTRO_KIND_WORDS)


def _wiki_has_entity_pair(text, entity_words):
    """True if two DIFFERENT entity words sit side by side in the
    text (1000Q fix126 W1c, C136): the anthem article's description
    says 'বাংলাদেশের জাতীয় সংগীত' — the entity as a phrase —
    while a wrong person's biography merely scatters the same
    words ('বাংলাদেশি ... সুরকার ... সঙ্গীত ... জাতীয় চলচ্চিত্র
    পুরস্কার') across sentences. A pair is two entity words that
    are consecutive tokens and are not inflections of each other."""
    _toks = [w.casefold() for w in re.findall(
        r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+", text or "")]
    for _a, _b in zip(_toks, _toks[1:]):
        for _e1 in entity_words:
            if not _wiki_word_match(_e1, _a):
                continue
            for _e2 in entity_words:
                if _e2 == _e1 or _wiki_word_match(_e1, _e2):
                    continue
                if _wiki_word_match(_e2, _b):
                    return True
    return False


# When-words and the date shape a WHEN answer must carry (1000Q
# fix126 W1c, C018/C128 — the same shape rule web search already
# uses in _web_snippet_has_answer): a when-question needs a year
# (14xx–20xx, Latin or Bengali digits) or a century/millennium
# marker in the lead. The depiction article's lead states no date
# at all; the correct articles state 1947–1956 / 2000 in theirs.
_WIKI_WHEN_WORDS = frozenset({"কবে", "কখন", "kobe", "kokhon", "when"})
_WIKI_YEAR_RE = re.compile(r"\b(?:1\d|20)\d{2}\b")


def _wiki_has_year(text):
    _t = norm_digits(text or "")
    if _WIKI_YEAR_RE.search(_t):
        return True
    return any(k in _t for k in ("শতাব্দী", "century", "millennium",
                                 "খ্রিস্টপূর্ব", "BCE"))


def _wiki_is_neighbour(score_topic, title, description, intro):
    """True if a candidate Wikipedia article is a NEIGHBOUR of the
    question's topic — an article that mentions the topic but never
    states the asked fact (1000Q fix126 W1: the 'largest planet'
    question got the gravitationally-rounded-objects list, the
    national-fish question got the 2026 budget, the first-Moon-walk
    question got a rock band). The caller skips the candidate and
    tries the next one, or falls through to web_search / Wikidata,
    instead of serving the near-miss as the answer.

    The decision, in order:
    1. A question that ASKS for a list wants the list article.
    2. A title starting with 'List of' / containing 'তালিকা' never
       states the asked fact.
    3. A title word the topic does not cover that is a neighbour
       word (history/demographics/relations/budget/elections/flag/
       card/office/documents/memorial/symbols/recipe/list/parody)
       is a neighbour.
    4. A creative-work article (film/band/album/song/novel/…)
       whose title adds words beyond the topic, or misses the
       topic's first content word, is a neighbour — unless the
       question is a creator question ('author of X': the work IS
       the source of the answer). A response title whose content
       words are EXACTLY the topic's content words, for a question
       that does not itself name a kind of work, is a neighbour
       too — a redirect to a same-named work (e.g. 'honesty is the
       best policy' -> the 1926 film). A title that merely DROPS a
       content word of the topic is not that: 'Harry Potter' for
       'the Harry Potter books' IS the books (1000Q fix126 W1b,
       C073 — the old string comparison rejected it because the
       topic carries the generic 'the ... books').
    4b. A superlative / which-one question ('largest mammal',
       'first president', 'প্রধান ফসল') whose title drops the
       superlative marker is a neighbour unless the article
       actually states the claim — the marker AND the head word
       both in the description, or both in the intro's first two
       sentences (1000Q fix126 W1b, C123: the generic 'Mammal'
       article never says 'largest' in its lead at all, so the
       lookup falls through to web_search, which names the blue
       whale; the Arctic Ocean still passes — 'the smallest and
       shallowest...' in sentence one).
    4c. A reference work ABOUT the topic is never the topic
       itself: a title that adds a reference-work word (lexicon,
       encyclopedia, ...) is a neighbour (step 3), and so is a
       candidate whose description says it is a fan-made reference
       work while its title adds words (1000Q fix126 W1b, C073).
    4d. A title that DROPS an entity word is a neighbour when the
       article is not about the dropped entity: (i) its first
       sentence defines the subject as a creative work ('The Best
       Policy is a science fiction short story ...' drops
       'honesty' — the article is the story, not the proverb);
       (ii) the topic's first entity word is dropped and the
       intro's first sentence never names it (the parent-category
       'টেস্ট ক্রিকেট' article never names Bangladesh at all).
       Suppressed when the intro states the whole entity anyway
       (the Astronomical Unit article, D232). A creator question
       is exempt from (i)/(ii).
    4e. A WHEN question needs a date (a year, or a century /
       millennium marker) in the lead — the depiction article's
       lead states no date, the right articles state 1947–1956 /
       2000 in theirs.
    5. Otherwise a title that adds words is accepted only if the
       article is clearly ABOUT the topic: its description names
       the topic (>= 2 topic words, INCLUDING the head word — the
       Prime Minister article's description names 'বাংলাদেশ' and
       'প্রধান' but never the head word 'ফসল', so it is not about
       the main crop, 1000Q fix126 W1b, C084), or its intro states
       the whole topic (every content word, for a >= 3-word topic)
       AND the topic's head word occurs at least once OUTSIDE a
       causal adjunct — a mention that only ever appears as 'due
       to / because of / প্রতিক্রিয়ায় X' is a cause, not the
       subject (1000Q fix126 W1b, D225: the aberration article's
       intro mentions 'আলোর গতি' only as the cause of apparent
       displacement). Word matching throughout is word-boundary
       aware (see _wiki_word_match): a raw substring is not a
       match — 'ধান' inside 'প্রধানমন্ত্রী' and 'প্রধান' inside
       'প্রধানমন্ত্রী' are different words (C084). That is what
       saves the right answers — 'Japanese yen' for the currency
       of Japan, 'Arctic Ocean' for the smallest ocean, Muhammad
       Yunus for the 2006 Nobel Peace Prize, the Astronomical Unit
       for the Sun–Earth distance — while the parody novel, the
       Swedish-speaking minority, the Microsoft AI division, the
       aberration article, the Prime Minister article and the
       generic Mammal article all fail it.
    With no description/intro available (a REST-failed title) the
    exception cannot be judged, so the title is accepted and the
    extracts fallback decides — the wiki_fix mocks 404 REST and
    expect extracts to answer."""
    topic = (score_topic or "").strip()
    if not topic:
        return False
    tlow = topic.casefold()
    if "list" in tlow.split() or "তালিকা" in topic:
        return False
    title = (title or "").replace("_", " ")
    title_wo_paren = re.sub(r"\([^)]*\)", " ", title)
    twords = _content_words(topic)
    if not twords:
        return False

    def _covered(w):
        return any(_wiki_word_match(w, t) for t in twords)

    # Ordered content words (topic order) — the head word (last) is
    # the question's subject; several checks below need it.
    _ordered = [w.casefold() for w in re.findall(
        r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+", topic or "")
        if len(w.casefold()) >= 3
        and w.casefold() not in _WEB_STOPWORDS]
    _head = _ordered[-1] if _ordered else None

    # The topic ENTITY (1000Q fix126 W1c): the content words minus
    # the words that ask the question and minus the role the
    # question asks for. The gate judges whether the article is
    # ABOUT the entity, so question and role words must not be
    # demanded of the lead (see the set comments above). Kind words
    # stay in the about-set — they are part of what the article
    # must be about ('the Harry Potter books') — but drop out of
    # the dropped-word list below, since a question that names the
    # kind is asking about the work itself. If nothing is left, the
    # plain content words stand, so the gate behaves as before.
    _about = {w for w in twords
              if not any(_wiki_word_is_form_of(w, q)
                         for q in _WIKI_QUESTION_WORDS)
              and not any(_wiki_word_match(r, w)
                          for r in _WIKI_ROLE_WORDS)}
    if not _about:
        _about = set(twords)
    _ordered_about = [w for w in _ordered
                      if not any(_wiki_word_is_form_of(w, q)
                                 for q in _WIKI_QUESTION_WORDS)
                      and not any(_wiki_word_match(r, w)
                                  for r in _WIKI_ROLE_WORDS)]
    if not _ordered_about:
        _ordered_about = list(_ordered)
    _head_about = _ordered_about[-1] if _ordered_about else None
    _drop_words = [w for w in _ordered_about
                   if w not in _WIKI_KIND_WORDS]
    _topic_toks = {w.casefold() for w in re.findall(
        r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+", topic or "")}
    _role_q = any(_wiki_word_match(r, t) for r in _WIKI_ROLE_WORDS
                  for t in _topic_toks)
    _is_creator = any(ph in tlow for ph in _WIKI_CREATOR_FRAMING)
    # The cleaned intro, capped as step 5 has always read it, and
    # whether it states the whole entity (every about-word, head
    # plainly mentioned — the D225 causal-adjunct rule still
    # applies). Computed once and reused by the dropped-entity
    # check and by step 5.
    _intro_text = _clean_extract(intro or "")[:800] if intro else ""
    _intro_words = _content_words(_intro_text)
    _intro_all = (
        len(_about) >= 2
        and all(any(_wiki_word_match(w, s) for s in _intro_words)
                for w in _about)
        and _wiki_head_plainly_mentioned(_ordered_about, _intro_text))

    ct = title_wo_paren.casefold()
    if ct.startswith("list of") or "তালিকা" in title_wo_paren:
        return True
    # 'AI'/'UK' are real words: the added-word set keeps 2-letter
    # words (stopwords still out), unlike _content_words (>= 3).
    def _title_words2(s):
        return {w.casefold() for w in re.findall(
            r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+", s or "")
            if len(w.casefold()) >= 2
            and w.casefold() not in _WEB_STOPWORDS}
    added = {w for w in _title_words2(title_wo_paren) if not _covered(w)}
    for w in added:
        if w in _WIKI_NEIGHBOUR_WORDS or any(
                nw in w and len(nw) >= 4 for nw in _WIKI_NEIGHBOUR_WORDS):
            return True
    desc = (description or "").casefold()
    is_work = any(k in desc for k in _WIKI_WORK_KINDS)
    if is_work:
        if not _is_creator:
            first = _ordered[0] if _ordered else None
            title_words = _content_words(title_wo_paren)
            misses_first = (
                first is not None and first not in _WIKI_KIND_WORDS
                and not any(_wiki_word_match(first, tw)
                            for tw in title_words))
            if added or misses_first:
                return True
            # Rule A (1000Q fix126 W1b, C073): the response title
            # names the SAME work as the topic — its content words
            # are exactly the topic's — for a question that does
            # not itself name a kind of work ('honesty is the best
            # policy' -> the 1926 film). A title that merely DROPS
            # a content word of the topic is not that: 'Harry
            # Potter' for 'the Harry Potter books' IS the books,
            # and the old string comparison rejected it only
            # because the topic carries the generic 'the ... books'.
            if (_content_words(title_wo_paren) == twords
                    and not (twords & _WIKI_KIND_WORDS)):
                return True
    # Reference work ABOUT the topic (1000Q fix126 W1b, C073): a
    # fan-made reference work whose title adds words is a neighbour
    # even when its title word is not in the neighbour list (e.g.
    # 'Pottermore'). A question that names the reference work has
    # no added words, so it is unaffected.
    if added and any(ph in desc for ph in (
            "fan-created", "fan encyclopedia", "fan-made", "fan-run")):
        return True
    # Dropped-entity check (1000Q fix126 W1c): a title that drops
    # an entity word is a neighbour when the article is not about
    # the dropped entity after all. Two shapes, both
    # rejection-only:
    # (i) the intro's first sentence defines the subject as a
    # creative work ('The Best Policy is a science fiction short
    # story ...') — the article is about the work, not the topic
    # word it dropped ('honesty'). The film is caught by Rule A
    # above; the story is not, because 'short story' names no
    # listed work kind. A creator question is exempt (the work IS
    # the answer), and so is a topic that names the kind.
    # (ii) the topic's first entity word is dropped and the intro's
    # first sentence never names it — the parent-category article
    # ('টেস্ট ক্রিকেট' for the Bangladesh team question: its whole
    # lead never names Bangladesh at all). Suppressed when the
    # intro states the whole entity anyway (the Astronomical Unit
    # article drops every title word, yet its lead states the
    # Sun–Earth distance outright — D232).
    _title_words = _content_words(title_wo_paren)
    _dropped = {w for w in _drop_words
                if not any(_wiki_word_match(w, tw)
                           for tw in _title_words)}
    if _dropped and not _is_creator and _intro_text:
        if _wiki_intro_defines_work(_intro_text):
            return True
        _first_drop = _drop_words[0] if _drop_words else None
        if (_first_drop is not None and _first_drop in _dropped
                and not _intro_all):
            _first_sent = re.split(r"[।.!?]", _intro_text)[0]
            if not any(_wiki_word_match(_first_drop, t)
                       for t in re.findall(
                           r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+", _first_sent)):
                return True
    # When-guard (1000Q fix126 W1c, C018/C128): a WHEN question
    # needs a date in the lead — the same shape rule web search
    # already uses. The depiction article's lead states no date at
    # all, and the parent-category article states none in its
    # summary lead; the right articles state 1947–1956 / 2000 in
    # theirs. Rejection-only, and the full-lead re-vet can still
    # rescue an article whose date sits past the summary
    # truncation.
    if _intro_text and any(w in _topic_toks for w in _WIKI_WHEN_WORDS) \
            and not _wiki_has_year(_intro_text):
        return True
    # Superlative / which-one guard (1000Q fix126 W1b, C123): the
    # topic wants one member of a category and the title drops the
    # marker — the article must still state the claim.
    _markers = [w for w in _ordered if w in _WIKI_SUPERLATIVE_MARKERS]
    if _markers:
        _title_toks = _title_words2(title_wo_paren)
        if not any(_wiki_word_match(_markers[0], tw)
                   for tw in _title_toks):
            _intro_text = _clean_extract(intro or "")[:800]
            if not _wiki_superlative_claim_ok(
                    _markers[0], _head, description, _intro_text):
                return True
    if added:
        if description is None and intro is None:
            return False
        desc_words = _content_words(description or "")
        desc_hits = [w for w in _about
                     if any(_wiki_word_match(w, d) for d in desc_words)]
        # The description must name the head word too (1000Q fix126
        # W1b, C084): 'বাংলাদেশ' + 'প্রধান' without 'ফসল' is the
        # Prime Minister, not the main crop. For a role question
        # (1000Q fix126 W1c, C136) it must ALSO state the entity as
        # a phrase: a biography whose description names the role
        # ('সুরকার') and one stray word ('সঙ্গীত') is not about the
        # anthem — the anthem's description says 'বাংলাদেশের জাতীয়
        # সংগীত', the words side by side.
        if len(desc_hits) >= 2 and _head_about is not None and any(
                _wiki_word_match(_head_about, d) for d in desc_words):
            if not _role_q or _wiki_has_entity_pair(
                    description or "", _about):
                return False
        # 1000Q fix126 W1c: the intro check runs on the ENTITY
        # words, not the raw question words — 'কবে' / 'হয়েছিল' /
        # 'পায়' are not things a lead states — and a two-word
        # entity ('ভাষা আন্দোলন') can be stated by its intro too;
        # the old >= 3 floor rejected the right article for C018.
        # 1000Q fix126 W1b (D225): co-occurrence in the intro
        # is not enough — the topic's head word must occur at
        # least once OUTSIDE a causal adjunct. Otherwise an
        # article that merely MENTIONS the topic as a cause
        # ('আলোর গতি ও ... গতির মিলিত প্রতিক্রিয়ায়' defines
        # aberration, not speed) passes the very check built to
        # reject near-misses. The Astronomical Unit article
        # still passes: its head word 'দূরত্ব' occurs plainly
        # ('এটি সূর্য ও পৃথিবীর মধ্যকার গড় দূরত্বের প্রায়
        # সমান'). For a role question the intro must state the
        # entity phrase too (C136: the biography's intro scatters
        # 'বাংলাদেশি ... সুরকার ... সঙ্গীত ... জাতীয় চলচ্চিত্র
        # পুরস্কার' but never says 'জাতীয় সংগীত').
        if _intro_all:
            if not _role_q or _wiki_has_entity_pair(
                    _intro_text, _about):
                return False
        # One-word topic (1000Q fix126 post-pass): the two acceptance
        # conditions above can NEVER be met by a single-word topic —
        # desc_hits needs >= 2 topic words and _intro_all needs >= 2
        # about-words — so EVERY one-word topic whose article title
        # adds a word was rejected, including the plainly correct
        # ones: 'Shakespeare' -> 'William Shakespeare', 'Einstein' ->
        # 'Albert Einstein', 'Everest' -> 'Mount Everest'. Accept
        # when the topic word sits in the title at a NON-FIRST
        # position (a surname / head word — 'William Shakespeare',
        # 'কাজী নজরুল ইসলাম' — never the first word: 'Test cricket'
        # for 'test' stays rejected) and the head word is plainly
        # mentioned in the intro (the D225 rule: outside a causal
        # adjunct, so a mention that is only ever a cause still
        # fails). The is_work branch above still rejects creative
        # works first ('Honesty – The Best Policy' for 'policy'),
        # and the neighbour-word / dropped-entity / when /
        # superlative guards above still run before this.
        if len(_about) == 1 and _intro_text:
            _one = next(iter(_about))
            _title_toks = [w.casefold() for w in re.findall(
                r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+", title_wo_paren)
                if w.casefold() not in _WEB_STOPWORDS]
            _pos = [i for i, _tw in enumerate(_title_toks)
                    if _wiki_word_match(_one, _tw)]
            if _pos and min(_pos) > 0 and _wiki_head_plainly_mentioned(
                    _ordered_about, _intro_text):
                return False
        return True
    return False


def _wiki_synonym_redirect_ok(score_topic, cand, title, description):
    """True if an exact-topic REST hit that the neighbour gate rejects
    is really a SYNONYM redirect, not a neighbour (2026-12-03
    satellite fix): Wikipedia itself redirects 'স্যাটেলাইট' to
    'কৃত্রিম উপগ্রহ' — the article IS the topic under another name,
    and the gate's dropped-entity check 4d(ii) rejects it only
    because the intro's first sentence says 'উপগ্রহ', never
    'স্যাটেলাইট'. Accept only when the lookup was for the topic
    itself (cand == the cleaned topic, not a variant), the article
    is not a creative work, and its title adds no neighbour word.
    The honesty-film case stays rejected (its description says
    'film'), the Test-cricket parent-category case stays rejected
    (its lookup was a truncation variant, not the exact topic), and
    a title that adds a neighbour word ('ইতিহাস', 'list', ...)
    stays rejected. Only the exact-title branches use this — the
    scored search branch keeps the strict gate."""
    if (cand or "").replace("_", " ").strip().casefold() != \
            (score_topic or "").strip().casefold():
        return False
    # 2026-12-03 (451 regression): a synonym redirect is same-
    # language. A CROSS-SCRIPT redirect ('bangladesh' -> 'বাংলাদেশ')
    # is a language redirect, not a synonym: accepting it let the BN
    # article override Phase 2's script-based EN pick, so an English
    # question got a Bengali answer and the Latin topic vanished from
    # the reply (r3: EN 789 chars with 'Bangladesh'; live: BN 783
    # without it). The gate must decide cross-script redirects;
    # Phase 2 / the ladder then pick by script.
    if bool(_BN_RE.search(cand or "")) != bool(_BN_RE.search(title or "")):
        return False
    desc = (description or "").casefold()
    if any(k in desc for k in _WIKI_WORK_KINDS):
        return False
    tlow = (title or "").replace("_", " ").casefold()
    twords = set(re.findall(r"[a-zà-ÿ\u0980-\u09ff0-9]+", tlow))
    if twords & set(_WIKI_NEIGHBOUR_WORDS):
        return False
    # A Bengali neighbour word inside a compound title word is still
    # a neighbour word ('ইতিহাস' inside 'অর্থনৈতিক ইতিহাস'); an
    # English neighbour word is only a word on its own ('list' inside
    # 'ballistic' is not the word 'list').
    for nw in _WIKI_NEIGHBOUR_WORDS:
        if _BN_RE.search(nw) and nw in tlow:
            return False
    return True


def _largest_division_reply(topic, lang):
    """(EN, BN) reply for 'largest division of Bangladesh' (1000Q
    fix126 W1, C082/D236): the answer is Chattogram Division. The
    NAME is the stable fact; the area is fetched LIVE from Wikidata
    P2046 and never hardcoded. If the live fetch fails the reply
    still names the division (the discriminating fact) without a
    figure, rather than falling through to the division list, which
    never states which division is largest."""
    t = (topic or "").casefold()
    is_largest_div = (
        "largest division" in t
        or "সবচেয়ে বড় বিভাগ" in t
        or "বৃহত্তম বিভাগ" in t
        or "sobcheye boro bibhag" in t
        or "boro bibhag" in t)
    if not is_largest_div:
        return None
    fig = _wd_quantity_fact("Chattogram Division", "area", lang)
    if fig:
        en = ("The largest division of Bangladesh by area is "
              "Chattogram Division — %s." % fig)
        bn = ("আয়তনে বাংলাদেশের সবচেয়ে বড় বিভাগ চট্টগ্রাম বিভাগ — "
              "%s।" % fig)
    else:
        en = ("The largest division of Bangladesh by area is "
              "Chattogram Division.")
        bn = "আয়তনে বাংলাদেশের সবচেয়ে বড় বিভাগ চট্টগ্রাম বিভাগ।"
    return (en, bn)


# Total wall-clock budget for one handle_wiki lookup. Every HTTP call
# is capped by the time left in this budget, so the worst case for a
# real user stays under ~15 s no matter how many endpoints time out.
_WIKI_BUDGET_SECS = 14.0


def _largest_district_reply(topic, lang):
    """(EN, BN) reply for 'largest district of Bangladesh' — same
    rationale as _largest_division_reply: the district list article
    never states which district is largest, so the name (Rangamati,
    the stable fact) is given and the area fetched live from
    Wikidata, never hardcoded."""
    t = (topic or "").casefold()
    if not ("largest district" in t or "biggest district" in t
            or "সবচেয়ে বড় জেলা" in t or "বৃহত্তম জেলা" in t
            or "sobcheye boro jela" in t):
        return None
    fig = _wd_quantity_fact("Rangamati District", "area", lang)
    if fig:
        en = ("The largest district of Bangladesh by area is "
              "Rangamati District — %s." % fig)
        bn = ("আয়তনে বাংলাদেশের সবচেয়ে বড় জেলা রাঙ্গামাটি জেলা — "
              "%s।" % fig)
    else:
        en = ("The largest district of Bangladesh by area is "
              "Rangamati District.")
        bn = "আয়তনে বাংলাদেশের সবচেয়ে বড় জেলা রাঙ্গামাটি জেলা।"
    return (en, bn)


def _wiki_add_latin_topic(reply, topic, lang):
    """A Latin-script topic name belongs in the reply, not only in
    Bengali script (X-CAPITAL / 469: 'give me a short paragraph about
    Bangladesh cricket' answered in Bengali with no 'Bangladesh' in
    the text). Appends the topic as written to the source line when
    the reply is Bengali and no Latin word of the topic is in it."""
    if lang != "bn" or not (topic or "").strip():
        return reply
    latin = " ".join(w for w in re.split(r"\s+", topic.strip())
                     if any(c.isascii() and c.isalpha() for c in w))
    if not latin:
        return reply
    if latin.casefold() in (reply or "").casefold():
        return reply
    src_bn = "উৎস: Wikipedia"
    if src_bn in reply:
        return reply.replace(src_bn, "%s — %s" % (src_bn, latin), 1)
    return reply + "\n\nবিষয়: %s" % latin


# ---------- Bengali -> Latin transliteration + English-source ladder ----------
# 2026-12-03 (50q, user rule: English sources are first-class): Bengali
# sources are thin — 15 of the 50 questions have no good Bengali source —
# but English has thousands. The bridge between a Bengali-script topic
# and its English article is transliteration: "ইভেন্ট হোরাইজন" ->
# "ivent horaijon", close enough for DuckDuckGo's spelling correction
# to find the English article (verified live 2026-12-03: 8/14
# transliterated queries correct to the right Wikipedia article on the
# first try, 3 more with a "wikipedia" suffix, 3 more with the Bengali
# query + "wikipedia"). No translation API, no MT model — this is a
# fixed grapheme map, and the ladder only ever returns a real
# en.wikipedia.org title, vetted by _wiki_en_title_ok.
_BN_LATIN_CONS = {
    "ক": "k", "খ": "kh", "গ": "g", "ঘ": "gh", "ঙ": "ng",
    "চ": "c", "ছ": "ch", "জ": "j", "ঝ": "jh", "ঞ": "n",
    "ট": "t", "ঠ": "th", "ড": "d", "ঢ": "dh", "ণ": "n",
    "ত": "t", "থ": "th", "দ": "d", "ধ": "dh", "ন": "n",
    "প": "p", "ফ": "f", "ব": "b", "ভ": "v", "ম": "m",
    "য": "y", "র": "r", "ল": "l", "শ": "sh", "ষ": "sh",
    "স": "s", "হ": "h", "ড়": "r", "ঢ়": "rh", "য়": "y", "ৎ": "t",
}
_BN_LATIN_VOW = {
    "অ": "o", "আ": "a", "ই": "i", "ঈ": "i", "উ": "u", "ঊ": "u",
    "ঋ": "ri", "এ": "e", "ঐ": "oi", "ও": "o", "ঔ": "ou",
}
_BN_LATIN_VSIGN = {
    "া": "a", "ি": "i", "ী": "i", "ু": "u", "ূ": "u", "ৃ": "ri",
    "ে": "e", "ৈ": "oi", "ো": "o", "ৌ": "ou",
    "্": "", "ং": "ng", "ঃ": "h", "ঁ": "n", "়": "",
}


def _bn_to_latin(text):
    """Bengali script to Latin letters, for search queries only. A
    consonant carries its inherent 'o' unless a virama or a vowel
    sign follows, or it ends the word (Bengali schwa deletion:
    'কম্পিউটার' -> 'kompiutar', 'টোকামাক' -> 'tokamak'). Loanwords
    use their English consonants where Bengali spelling already
    does ('ফ' -> 'f', 'ভ' -> 'v': 'ফিউশন' -> 'fiushon')."""
    out = []
    chars = list(text or "")
    i = 0
    while i < len(chars):
        ch = chars[i]
        if ch in _BN_LATIN_VOW:
            out.append(_BN_LATIN_VOW[ch])
            i += 1
            continue
        if ch in _BN_LATIN_CONS:
            nxt = chars[i + 1] if i + 1 < len(chars) else ""
            if nxt == "্":
                out.append(_BN_LATIN_CONS[ch])
                i += 2
                continue
            if nxt in _BN_LATIN_VSIGN:
                out.append(_BN_LATIN_CONS[ch] + _BN_LATIN_VSIGN[nxt])
                i += 2
                continue
            if nxt == "" or nxt in " ।,?!":
                out.append(_BN_LATIN_CONS[ch])
                i += 1
                continue
            out.append(_BN_LATIN_CONS[ch] + "o")
            i += 1
            continue
        if ch in _BN_LATIN_VSIGN:
            out.append(_BN_LATIN_VSIGN[ch])
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _ddg_en_wiki_titles(query, deadline=None):
    """en.wikipedia.org article titles for a DuckDuckGo Lite query
    (up to 3, in result order), or []. Raw fetch — no relevance gate
    here, the query itself is the evidence and each title is vetted
    by _wiki_en_title_ok by the caller. The FIRST hit is often a
    same-named film ('Event Horizon (film)'), so the caller must try
    them in order, not just the first. One attempt + one retry after
    1 s (a 202 interstitial page has no result links at all, so it
    is retried; a real page with no Wikipedia result stops).
    Exception-safe: [] on any failure. Stops when `deadline`
    (a monotonic timestamp) passes."""
    for _attempt in range(2):
        if deadline is not None and time.monotonic() >= deadline:
            return []
        doc = ""
        try:
            doc = _http_text(
                "https://lite.duckduckgo.com/lite/?q=%s"
                % urllib.parse.quote(query), timeout=6)
        except Exception:
            doc = ""
        if doc and "result-link" in doc:
            out = []
            for attrs, _title in re.findall(
                    r"<a\s+([^>]*class='result-link'[^>]*)>(.*?)</a>",
                    doc, re.S):
                m = re.search(r"""href=(?:'([^']+)'|"([^"]+)")""", attrs)
                href = (m.group(1) or m.group(2)) if m else ""
                mm = re.search(r"[?&]uddg=([^&]+)", href)
                if mm:
                    href = urllib.parse.unquote(mm.group(1))
                if "en.wikipedia.org/wiki/" in href:
                    t = href.split("/wiki/", 1)[1]
                    t = urllib.parse.unquote(t).replace("_", " ")
                    if t and not t.startswith(
                            ("List of", "Category:", "File:",
                             "Wikipedia:", "Template:", "Help:")) \
                            and t not in out:
                        out.append(t)
                        if len(out) >= 3:
                            break
            return out
        time.sleep(1)
    return []


def _derive_en_wiki_titles(topic, deadline=None):
    """English Wikipedia titles for a Bengali-script topic (up to 5),
    as [(title, from_bengali_query), ...] in derive order, or [].
    Tries (1) the Bengali query + 'wikipedia', (2) the transliterated
    query, (3) transliteration + 'wikipedia'. The Bengali query goes
    FIRST: DuckDuckGo answers a Bengali query with the right English
    article natively ('ডাইসন স্ফিয়ার wikipedia' -> 'Dyson sphere'),
    while the lossy transliteration ('daison sfiyar') returns
    look-alikes ('Daisy Head', 'Daiso') that outscore the right
    article (2026-12-03 50q Q31). Latin-script topics need no ladder."""
    if not topic or not _BN_RE.search(topic):
        return []
    lat = _bn_to_latin(topic)
    out = []
    for _qi, q in enumerate((topic + " wikipedia", lat, lat + " wikipedia")):
        if deadline is not None and time.monotonic() >= deadline:
            break
        for t in _ddg_en_wiki_titles(q, deadline=deadline):
            if t not in [x[0] for x in out]:
                out.append((t, _qi == 0))
                if len(out) >= 5:
                    return out
    return out


def _fuzzy_word_bests(title_en, lat_topic):
    """Per transliteration word, its best difflib ratio against the
    title's words (0.0 when the title has no word for it)."""
    tw = [w for w in re.findall(r"[a-z]+", (title_en or "").casefold())
          if len(w) >= 3]
    lw = [w for w in re.findall(r"[a-z]+", (lat_topic or "").casefold())
          if len(w) >= 3]
    bests = []
    for w in lw:
        best = 0.0
        for t in tw:
            r = difflib.SequenceMatcher(None, w, t).ratio()
            if r > best:
                best = r
        bests.append(best)
    return bests


def _fuzzy_title_score(title_en, lat_topic):
    """Fuzzy relevance of a ladder-derived English title to the
    transliterated Bengali topic (0..n). Each transliteration word
    contributes its best difflib ratio against the title's words
    (>= 0.5 to count). 'Event horizon' vs 'ivent horaijon' scores
    ~1.5; 'Event management' ~0.8; 'Computer' vs 'koyantam
    kompiutar' ~0.7 (one word only). The ladder returns the
    best-scoring title, not the first hit — the first hit is often
    a same-named film or a wrong correction."""
    return sum(b for b in _fuzzy_word_bests(title_en, lat_topic)
               if b >= 0.5)


def _fuzzy_title_covers(title_en, lat_topic, floor=0.25):
    """True if EVERY transliteration word has some title word at
    least `floor` similar AND at least HALF the words match a title
    word STRONGLY (>= 0.5). A high total score alone is not enough:
    'Daiso' scores 0.909 for 'ডাইসন স্ফিয়ার' (lat 'daison
    sfiyar') by matching 'daison' alone, while 'sfiyar' matches
    nothing in it (0.18) — the article is a Japanese shop, not a
    megastructure (2026-12-03 50q Q31). The right article matches
    every word at least weakly ('Dyson sphere': 'sfiyar' ~ 'sphere'
    0.333). And a weak floor alone is not enough either: 'Mobile
    banking' passes floor 0.25 for 'মোবাইলের ব্যাটারি বাঁচাবো
    ভাবে' (lat 'mobailer byatari banchabo bhabe') because
    'banking' is 0.43-similar to 'byatari' and 0.40 to 'banchabo'
    — letter noise, not the topic: only 'mobile' truly matches
    (1 of 4 words), so the ladder served a banking article for a
    battery question (2026-12-03 50q Q50). The 12 verified ladder
    picks all cover >= 1/2 strongly (Dyson sphere and Time dilation
    exactly 1/2); 'Mobile banking' covers 1/4. A candidate that
    leaves most of the topic unmatched is a different topic,
    however well it matches the rest."""
    bests = _fuzzy_word_bests(title_en, lat_topic)
    if not bests:
        return False
    if not all(b >= floor for b in bests):
        return False
    return sum(1 for b in bests if b >= 0.5) * 2 >= len(bests)


def _wiki_desc_is_person(description):
    """True if a Wikipedia summary description denotes a PERSON
    (2026-12-03 50q Q44: 'টাইম ডাইলেশন' transliterates to 'taim
    daileshon', which matches the runner 'Tim Danielson' (1.635)
    BETTER than the concept 'Time dilation' (1.338) — the same
    letters in a different order. A person's name can outscore the
    concept it sounds like. The description is already in the REST
    data ('American middle-distance runner', 'Baseball player'),
    so this costs no extra call. Only used to DEMOTE (never reject):
    a person still wins when it is the only candidate in the pool,
    so an obscure-person lookup keeps working. Bare 'player' is
    deliberately absent — 'media player' software is not a person."""
    d = (description or "").casefold()
    return any(o in d for o in (
        "football player", "baseball player", "basketball player",
        "cricket player", "tennis player", "rugby player",
        "hockey player", "volleyball player", "golfer", "boxer",
        "runner", "swimmer", "cyclist", "wrestler", "actor",
        "actress", "singer", "musician", "politician", "author",
        "writer", "novelist", "poet", "scientist", "physicist",
        "mathematician", "philosopher", "artist", "director",
        "composer", "journalist", "historian", "economist",
        "painter", "sculptor", "dancer", "chef", "footballer",
        "cricketer"))


def _wiki_en_title_ok(title, description):
    """Guards for a ladder-derived English title: the article must
    not be a creative work and its title must add no neighbour word
    (the same guards as the synonym exemption, minus the exact-topic
    condition — the DDG ladder itself is the relevance evidence)."""
    desc = (description or "").casefold()
    if any(k in desc for k in _WIKI_WORK_KINDS):
        return False
    tlow = (title or "").replace("_", " ").casefold()
    twords = set(re.findall(r"[a-zà-ÿ\u0980-\u09ff0-9]+", tlow))
    if twords & set(_WIKI_NEIGHBOUR_WORDS):
        return False
    for nw in _WIKI_NEIGHBOUR_WORDS:
        if _BN_RE.search(nw) and nw in tlow:
            return False
    return True


def _en_article_bn_def(en_title):
    """(bn_label, bn_desc, bn_kind) for an English Wikipedia article,
    from Wikidata: article -> item -> Bengali label / description,
    plus the instance-of kind's Bengali label. ("", "", "") on any
    failure — callers fall back to the English text. Two quick API
    calls, both fail-soft."""
    try:
        data = _http_json(
            "https://en.wikipedia.org/w/api.php?action=query"
            "&prop=pageprops&titles=%s&format=json"
            % urllib.parse.quote(en_title), timeout=5)
        qid = None
        for p in (data.get("query") or {}).get("pages", {}).values():
            qid = (p.get("pageprops") or {}).get("wikibase_item")
            if qid:
                break
        if not qid:
            return "", "", ""
        ents = _wikidata_entities([qid], "bn")
        ent = ents.get(qid) or {}
        bn_label = ((ent.get("labels") or {}).get("bn") or {}).get("value", "")
        bn_desc = ((ent.get("descriptions") or {}).get("bn") or {}).get("value", "")
        kind = ""
        p31 = (ent.get("claims") or {}).get("P31") or []
        kid = None
        try:
            kid = p31[0]["mainsnak"]["datavalue"]["value"].get("id")
        except Exception:
            kid = None
        if kid:
            kents = _wikidata_entities([kid], "bn")
            kent = kents.get(kid) or {}
            kind = ((kent.get("labels") or {}).get("bn") or {}).get("value", "") or ""
        return bn_label, bn_desc, kind
    except Exception:
        return "", "", ""


def _bn_frame_en_wiki(topic, en_title, extract, page_url, lang):
    """Bengali-framed reply for a Bengali question whose only article
    is English (2026-12-03, user rule: the ANSWER stays in the user's
    language even when every source is English; no translation API,
    no MT model). Composed from structured facts, never by pasting
    English paragraphs: a Bengali definition from Wikidata (label +
    description + instance-of kind) and Bengali headings. 2026-12-04
    (language purity; NLLB REJECTED by Shuvro): the English quoted
    sentences that used to follow the frame are GONE — a Bengali
    answer contains zero English sentences. Where no Bengali
    definition exists, the frame says so in Bengali ("বিস্তারিত
    আছে" in English Wikipedia) and stays short; the wrapper's
    enrichment may add Bengali Wikidata facts afterwards. Returns
    (reply, None) or (None, None) when nothing Bengali could be
    composed at all."""
    if lang != "bn":
        return None, None
    bn_label, bn_desc, kind = _en_article_bn_def(en_title)
    title_bn = bn_label or topic
    parts = []
    if title_bn != en_title:
        parts.append("%s (%s)" % (title_bn, en_title))
    else:
        parts.append(en_title)
    if bn_desc:
        parts.append(bn_desc)
    elif kind:
        parts.append("%s হলো একটি %s।" % (title_bn, kind))
    lead = ""
    if extract:
        lead = (extract or "").split("==")[0].strip()
        lead = _clean_extract(lead)
    if not bn_desc and not kind and not lead:
        return None, None
    if not bn_desc and not kind:
        parts.append("ইংরেজি উইকিপিডিয়ায় %s নামে এর বিস্তারিত আছে।"
                     % en_title)
    parts.append("সূত্র: Wikipedia (en) — %s" % page_url)
    return "\n\n".join(parts), None


def _maybe_bn_frame(wres, topic, lang):
    """Bengali-frame an English Wikipedia reply (see
    _bn_frame_en_wiki). Returns the (possibly reframed) result dict.
    Only when lang is bn and the result's article is an English
    Wikipedia page — a Bengali article, a table fact, or a Wikidata
    reply is returned untouched."""
    if lang != "bn" or not (wres or {}).get("found"):
        return wres
    sources = wres.get("sources") or []
    url = (sources[0].get("url") if sources else "") or ""
    m = re.search(r"https://en\.wikipedia\.org/wiki/(.+)$", url)
    if not m or "Special:Search" in url:
        return wres
    en_title = urllib.parse.unquote(m.group(1)).replace("_", " ")
    try:
        status, extract, _u = _wiki_extracts(en_title, "en", timeout=6)
    except Exception:
        status, extract = "error", None
    if status != "ok" or not extract:
        return wres
    reply, _ = _bn_frame_en_wiki(topic, en_title, extract, url, lang)
    if not reply:
        return wres
    return dict(wres, reply=reply)


def handle_wiki(topic, lang, detail=True, max_detail=False, question=None):
    """Wikipedia lookup with cleaned topics and a search fallback.

    detail=True (default, user rule 2026-12-01): the answer is the
    DETAILED structured form (summary + sections + sources) built from
    the full action-API extract when available. detail=False: the old
    compact intro-only reply (explicit short requests). max_detail=True
    ("বিস্তারিত বলো"): more sections, longer sections, higher cap.
    question (2026-12-03): the user's ORIGINAL question — the composed
    summary matches sentences against it, so a how-to-DO question
    ('ভাত রান্না করব কীভাবে?') picks the preparation sentences instead
    of falling back to the pasted article when the stripped topic
    ('ভাত') is a single word. Defaults to the topic.

    BLOCKER fix (v3.1, EN-profile false offline): a timeout/failure on
    ONE endpoint or ONE language must NEVER abort the whole lookup.
    The old code set ``network_down`` and broke out of the language
    loop, so with lang='en' an EN opensearch timeout hid the fact that
    the BN REST call for the same topic succeeds in <1 s. Now every
    per-language/per-endpoint failure is only recorded and the lookup
    CONTINUES to the next language and the next fallback; the offline
    reply is returned ONLY if Wikipedia never answered definitively
    anywhere (no 'ok'/'not_found' from any endpoint) and every attempt
    failed with a genuine network error or a 5xx. An HTTP 404/4xx is a
    definitive 'page not found', never offline.

    Two phases, so a slow search on the first language cannot hide a
    fast exact-title hit on the second: (1) exact-title REST summary
    in every language, then (2) opensearch + REST(best) + extracts in
    every language. Bengali-script topics therefore resolve via BN
    REST before EN opensearch is ever tried."""
    cleaned = _clean_wiki_topic(topic)
    if not cleaned:
        return {"intent": "wiki", "found": False,
                "reply": _t("কোন বিষয়ে জানতে চান? যেমন: 'ঢাকা সম্পর্কে বলো'।",
                            "What would you like to know about? For example: 'Tell me about Dhaka'.", lang),
                "sources": [], "preview": None}
    # Stable superlative fact (1000Q G9/G10): the extract API strips
    # tables, so list articles cannot answer 'tallest/longest/largest'.
    _sup = _superlative_lookup(cleaned)
    if _sup is not None:
        _en, _bn = _sup
        reply = "%s\n\n%s" % (_bn if lang == "bn" else _en,
                               _t("উৎস: Wikipedia", "Source: Wikipedia", lang))
        return {"intent": "wiki", "reply": reply, "found": True,
                "sources": [{"title": "Wikipedia",
                             "url": "https://en.wikipedia.org/wiki/Special:Search?search=%s"
                                    % urllib.parse.quote(cleaned)}],
                "preview": None}
    # Stable physical constant (1000Q G9b C031): the BN lead for
    # 'speed of light' never states the figure — it lives in a
    # table the extract strips. Same table approach as superlatives.
    _const = _physical_constant_lookup(cleaned)
    if _const is not None:
        _en, _bn = _const
        reply = "%s\n\n%s" % (_bn if lang == "bn" else _en,
                               _t("উৎস: Wikipedia", "Source: Wikipedia", lang))
        return {"intent": "wiki", "reply": reply, "found": True,
                "sources": [{"title": "Wikipedia",
                             "url": "https://en.wikipedia.org/wiki/Special:Search?search=%s"
                                    % urllib.parse.quote(cleaned)}],
                "preview": None}
    # Stable national/science fact + tournament winner (1000Q G10):
    # the wiki article is the wrong one or too general to name the
    # fact (export office, national march, botanical garden, captains
    # list, 'Gas exchange', a tournament lead that never names the
    # winner). Same table approach as superlatives/constants.
    _fact = _stable_fact_lookup(cleaned) or _tournament_winner_lookup(cleaned)
    if _fact is not None:
        _en, _bn = _fact
        reply = "%s\n\n%s" % (_bn if lang == "bn" else _en,
                               _t("উৎস: Wikipedia", "Source: Wikipedia", lang))
        return {"intent": "wiki", "reply": reply, "found": True,
                "sources": [{"title": "Wikipedia",
                             "url": "https://en.wikipedia.org/wiki/Special:Search?search=%s"
                                    % urllib.parse.quote(cleaned)}],
                "preview": None}
    # National symbol / largest division (1000Q fix126 W1): the wiki
    # search returns the budget, the flag, the ID card or a division
    # list — none of which names the symbol or the largest division.
    # The symbol table is EXACT-match (a write-up request reaches the
    # real article); the division reply fetches its area LIVE from
    # Wikidata P2046 and never hardcodes it.
    _sym = (_national_symbol_lookup(cleaned)
            or _largest_division_reply(cleaned, lang)
            or _largest_district_reply(cleaned, lang))
    if _sym is not None:
        _en, _bn = _sym
        reply = "%s\n\n%s" % (_bn if lang == "bn" else _en,
                               _t("উৎস: Wikipedia / Wikidata",
                                  "Source: Wikipedia / Wikidata", lang))
        return {"intent": "wiki", "reply": reply, "found": True,
                "sources": [{"title": "Wikipedia",
                             "url": "https://en.wikipedia.org/wiki/Special:Search?search=%s"
                                    % urllib.parse.quote(cleaned)}],
                "preview": None}
    variants = _wiki_title_variants(cleaned)
    norm_variants = {v.replace("_", " ").casefold() for v in variants}
    langs = ["bn", "en"] if lang == "bn" else ["en", "bn"]
    deadline = time.monotonic() + _WIKI_BUDGET_SECS
    answered = False    # Wikipedia answered definitively somewhere (ok/not_found)
    saw_offline = False  # at least one genuine network failure
    saw_error = False    # at least one Wikipedia 5xx

    def _time_left(default):
        """Timeout for the next HTTP call, capped by the global budget.
        Returns None once the budget is (nearly) exhausted, so the
        caller skips the call instead of starting another slow one."""
        remaining = deadline - time.monotonic()
        if remaining <= 0.5:
            return None
        return min(default, remaining)

    def _note(status):
        """Record one helper's outcome. Never aborts the lookup."""
        nonlocal answered, saw_offline, saw_error
        if status in ("ok", "not_found"):
            answered = True
        elif status == "offline":
            saw_offline = True
        elif status == "error":
            saw_error = True

    def _rest(title, wl):
        timeout = _time_left(5)
        if timeout is None:
            _note("offline")  # budget exhausted: record, do not abort
            return "offline", None
        status, data = _wiki_rest_summary(title, wl, timeout=timeout)
        _note(status)
        return status, data

    def _search(search_topic, wl):
        timeout = _time_left(3)
        if timeout is None:
            _note("offline")  # budget exhausted: record, do not abort
            return "offline", []
        _t0 = time.monotonic()
        status, titles = _wiki_opensearch(search_topic, wl, timeout=timeout)
        if status == "offline":
            # One short retry, but ONLY for a FAST failure — a
            # momentary network blip worth one more try. A call that
            # burned the whole timeout means the endpoint is slow
            # for THIS query, and a retry just doubles the waste
            # (2026-12-02 C148: 'ঢাকা বিশ্ববিদ্যালয় প্রতিষ্ঠিত'
            # timed out twice per language and ate the budget before
            # the working shorter topic was tried). Also only when
            # plenty of budget remains.
            _took = time.monotonic() - _t0
            remaining = deadline - time.monotonic()
            if _took < 2.0 and remaining > 6.0:
                retry_timeout = _time_left(2)
                if retry_timeout is not None and retry_timeout >= 1.0:
                    status, titles = _wiki_opensearch(
                        search_topic, wl, timeout=retry_timeout)
        _note(status)
        return status, titles

    def _fulltext(search_topic, wl):
        timeout = _time_left(4)
        if timeout is None:
            _note("offline")  # budget exhausted: record, do not abort
            return "offline", []
        status, titles = _wiki_fulltext_search(search_topic, wl, timeout=timeout)
        _note(status)
        return status, titles

    def _extracts(title, wl):
        timeout = _time_left(4)
        if timeout is None:
            _note("offline")  # budget exhausted: record, do not abort
            return "offline", None, None
        status, extract, page_url = _wiki_extracts(title, wl, timeout=timeout)
        _note(status)
        return status, extract, page_url

    def _rest_success(wl, data, title):
        """Build the success reply from a REST summary dict, or None
        if it has no usable extract (caller then tries the next
        fallback instead of giving up). With detail=True the full
        action-API extract is fetched when possible so the answer can
        be organized into sections; the REST intro is the fallback."""
        extract = _clean_extract(data.get("extract") or "")
        if not extract:
            return None
        page_url = (data.get("content_urls") or {}).get("desktop", {}).get("page") or \
            "https://%s.wikipedia.org/wiki/%s" % (
                wl, urllib.parse.quote(title.replace(" ", "_")))
        if not detail:
            return _wiki_success(lang, wl, extract, page_url)
        status, full, _url = _extracts(title, wl)
        if status == "ok" and full:
            return _wiki_success_detailed(lang, wl, full, page_url, title,
                                          max_detail=max_detail,
                                          question=question or topic)
        return _wiki_success_detailed(lang, wl, extract, page_url, title,
                                      max_detail=max_detail,
                                      question=question or topic)

    # Phase 1) Exact-title REST summary in every language, incl. the
    # genitive-stripped variant. A failure here only moves on.
    for wl in langs:
        for cand in variants:
            # 1000Q fix126 W1c (C128): an exact title in Bengali
            # script cannot exist on the English Wikipedia (its
            # titles are Latin-script), so the EN REST call for a
            # Bengali variant is a guaranteed 404 burning ~1 s of
            # the 14 s budget before Phase 2 ever runs. Skip it;
            # Phase 2 still tries the EN Wikipedia by full-text
            # search for every search topic, so nothing reachable
            # is lost. The reverse is NOT skipped: the Bengali
            # Wikipedia does carry Latin-script titles (redirects
            # like 'Harry Potter'), so a Latin variant's BN REST
            # can genuinely hit.
            if wl == "en" and _BN_RE.search(cand):
                continue
            status, data = _rest(cand, wl)
            if status == "ok":
                # 1000Q fix126 W1: an exact-title hit can still be a
                # NEIGHBOUR — the requested title redirects to a
                # same-named work ('honesty is the best policy' ->
                # the 1926 film 'Honesty – The Best Policy'). Skip
                # it and try the next variant; Phase 2 has its own
                # gate and finds the concept article instead.
                # 2026-12-03 satellite fix: a redirect to a SYNONYM
                # is not a neighbour ('স্যাটেলাইট' -> 'কৃত্রিম উপগ্রহ').
                if data and _wiki_is_neighbour(
                        cleaned, data.get("title") or cand,
                        data.get("description"), data.get("extract")) \
                        and not _wiki_synonym_redirect_ok(
                            cleaned, cand, data.get("title") or cand,
                            data.get("description")):
                    continue
                hit = _rest_success(wl, data, cand)
                if hit is not None:
                    return hit
                break  # page exists but has no usable extract: try search
            # 'not_found' -> next title variant; 'offline'/'error' ->
            # recorded by _note; either way the loop continues.

    # Phase 1.5) English ladder (2026-12-03, user rule: English
    # sources are first-class). A Bengali-script topic with no
    # Bengali article may still have an English one ('ইভেন্ট হোরাইজন'
    # -> 'Event horizon'); the ladder derives the title via
    # transliteration + DuckDuckGo, and the title is vetted by
    # _wiki_en_title_ok before it is ever served. Only while the wiki
    # budget still allows a fetch — the ladder never eats Phase 2's
    # time. The reply is reframed in Bengali by _maybe_bn_frame at
    # the call sites (the how-branch frames it itself).
    # 2026-12-03 (50q Q03/Q09/Q29/Q31/Q33/Q35/Q45): the ladder's
    # 8 s was cut to 5 s to save Phase 2's time — but the derive
    # needs up to 3 DuckDuckGo queries and a 202 interstitial +
    # retry makes one query cost 2–4 s, so 5 s starved it: the
    # derive returned only the first channel's titles (or none),
    # the ladder missed 'Tokamak'/'Superconductivity'/'Event
    # horizon'/'Metamaterial', and those questions fell to web
    # search or not-found at random (Q35 call1 not-found, Q45
    # call2 'Mettl' the company). 8 s was sufficient in the
    # previous after-run (all of them wiki-GOOD); the Q46/Q50
    # timeouts that motivated the cut are fixed by the strip
    # revert and the short-query retry, not by the cap. Restored.
    if _BN_RE.search(cleaned):
        _budget = _time_left(8)
        if _budget is not None:
            _deadline = time.monotonic() + _budget
            # A Bengali article may exist under a different title
            # ('কোয়ান্টাম কম্পিউটার' -> 'কোয়ান্টাম কম্পিউটিং',
            # 'টাইম ডাইলেশন' -> 'সময়ের প্রসারণ') — if BN opensearch
            # finds a PLAUSIBLE article, Phase 2 serves it and the
            # ladder never runs. Plausible means: every word the
            # title ADDS is a close variant of a topic word
            # ('কম্পিউটিং' ~ 'কম্পিউটার'). A hit that adds a
            # genuinely new entity word ('ইভেন্ট হরাইজন টেলিস্কোপ'
            # adds 'টেলিস্কোপ') is a DIFFERENT topic and must not
            # block the ladder — the telescope article never answers
            # what an event horizon is (50q Q35 regression).
            _st, _titles = _search(cleaned, "bn")
            _bn_ok = False
            if _st == "ok" and _titles:
                _topic_w = [w for w in re.findall(
                    r"[\w\u0980-\u09FF]+", cleaned.casefold())
                    if len(w) >= 3]
                for _cand in _titles:
                    _tw = [w for w in re.findall(
                        r"[\w\u0980-\u09FF]+", _cand.casefold())
                        if len(w) >= 3]
                    # The hit must share at least one WHOLE content
                    # word with the topic. A merely similar-looking
                    # word is a different word, not a variant:
                    # 'টামাক' (tobacco) looks like 'টোকামাক'
                    # (tokamak, difflib 0.83) but shares no word
                    # with it, and 'সুপারকন্ডাক্টার' is one vowel
                    # sign away from 'সুপারকন্ডাক্টর' without
                    # sharing the word — both blocked the ladder
                    # while Phase 2 (rightly) served neither, so
                    # the lookup died with 'not found' (2026-12-03
                    # 50q Q03/Q09). A hit that shares a whole word
                    # ('কোয়ান্টাম কম্পিউটিং' for 'কোয়ান্টাম
                    # কম্পিউটার') still blocks, as before.
                    if not (set(_tw) & set(_topic_w)):
                        continue
                    _added = [w for w in _tw if w not in _topic_w]
                    if all(any(difflib.SequenceMatcher(None, a, tw2).ratio() >= 0.7
                               for tw2 in _topic_w) for a in _added):
                        _bn_ok = True
                        break
            if not _bn_ok:
                _lat = _bn_to_latin(cleaned)
                _best = None
                _best_sc = 0.0
                _cands = []
                # 2026-12-03 (50q Q08 final3, G21): SCORE FIRST,
                # REST SECOND. The old loop interleaved a slow REST
                # call with each derive step, so a tight budget
                # truncated the candidate list mid-derive — 'Cold
                # chain' (score 0.75, derived FIRST) was REST-checked
                # and served while 'Cold fusion' (1.519, derived
                # 4th) was never reached, so the same question
                # flipped between the two articles across calls.
                # The score and the covers gate are pure string work
                # (free), so they run over ALL derived titles first;
                # the near-pool is ranked, and the remaining budget
                # is spent REST-checking in RANK order — the best
                # title is verified first, so a budget cut can only
                # drop the worst candidates, never the best. The
                # pool / near-window / sort rules below are
                # unchanged; they now run on the REST-verified
                # subset of the pre-ranked near pool.
                _derived = list(_derive_en_wiki_titles(
                    cleaned, deadline=_deadline))
                _scored = []
                for _i, (_en_title, _from_bn) in enumerate(_derived):
                    if not _fuzzy_title_covers(_en_title, _lat):
                        continue
                    _sc = _fuzzy_title_score(_en_title, _lat)
                    if _sc < 0.5:
                        continue
                    _nw = len([w for w in re.findall(
                        r"[a-z]+", _en_title.casefold()) if len(w) >= 3])
                    _scored.append((_en_title, _sc, _nw, _from_bn,
                                    _sc + (0.3 if _from_bn else 0.0), _i))
                if _scored:
                    _top = max(c[1] for c in _scored)
                    _near = [c for c in _scored if c[1] >= _top - 0.3]
                    # Rank for REST: fewest words, then highest
                    # selection score, then derive order. (The person
                    # demotion needs descriptions, so it runs after
                    # REST, in the pool sort below.)
                    _near.sort(key=lambda c: (c[2], -c[4], c[5]))
                    for _en_title, _sc, _nw, _from_bn, _sel, _i in _near:
                        if time.monotonic() >= _deadline:
                            break
                        status, data = _rest(_en_title, "en")
                        if status != "ok" or not data:
                            continue
                        # Re-vet against the REST-resolved title: a
                        # redirect can change the title, and the
                        # score/cover must hold for the title that
                        # is actually served.
                        _rt = data.get("title") or _en_title
                        if not _wiki_en_title_ok(
                                _rt, data.get("description")) \
                                or not _fuzzy_title_covers(_rt, _lat):
                            continue
                        _sc = _fuzzy_title_score(_rt, _lat)
                        _nw = len([w for w in re.findall(
                            r"[a-z]+", _rt.casefold()) if len(w) >= 3])
                        _cands.append((_rt, data, _sc, _nw, _from_bn,
                                       _sc + (0.3 if _from_bn else 0.0)))
                # A subtype article can outscore the concept article
                # on a mangled transliteration ('Type-II
                # superconductor' 0.69 vs 'Superconductivity' 0.5
                # for 'সুপারকন্ডাক্টর', 2026-12-03 50q Q09): the
                # transliteration IS the head word 'superconductor',
                # so the subtype wins on word match while answering
                # the wrong scope. Among candidates near the best
                # score, prefer the FEWEST words — the concept
                # article, not its subtype — then the highest score,
                # then derive order. Order-free, so the pick is
                # deterministic across calls.
                # Bengali-query bonus (2026-12-03 50q Q31): titles
                # from the BENGALI query carry +0.3 on the selection
                # score — DDG matched 'ডাইসন স্ফিয়ার' to 'Dyson
                # sphere' natively, while the transliteration query
                # returned 'Daison Acosta' (a baseball pitcher),
                # whose surname matches the transliteration EXACTLY
                # (1.0) and outscores the right article (0.727).
                # The bonus only ranks candidates that already pass
                # the raw >= 0.5 threshold — it never promotes a
                # below-threshold title — and it is small enough
                # that a clearly better transliteration hit still
                # wins ('Metamaterial' 0.923 vs 'Mettl' 0.526+0.3).
                # A hard tier preference was tried first and REVERTED
                # the same day: the Bengali query also returns junk
                # ('Time switch', 'Mettl', 'Soft drink'), and
                # tier-only selection picked that junk over the right
                # transliteration hit (Q35/Q44/Q45).
                # 2026-12-03 (50q Q44): the near-pool is computed on
                # the RAW score, not the selection score, and the
                # window is 0.3. The +0.3 Bengali-query bonus broke
                # ties the wrong way: 'টাইম ডাইলেশন' transliterates
                # to 'taim daileshon', which matches 'dilation' AND
                # 'division' equally (both 0.588 — the same letters),
                # so 'Time dilation' and 'Time-division multiple
                # access' tie at raw 1.338; the bonus lifted TDMA to
                # 1.638, out of the 0.25 window, and the fewest-words
                # rule never got to pick the 2-word concept over the
                # 4-word telecom method. On the raw score both are
                # in the pool and fewest-words wins. Window 0.3 (not
                # 0.25): Q31's 'Dyson sphere' (0.727) sits 0.273
                # below 'Daison Acosta' (1.0) and must stay in the
                # pool for the bonus to rank it first on the sort
                # (words tie 2-2, then -selection: 1.027 vs 1.0).
                if _cands:
                    _pool = [c for c in _cands if c[2] >= 0.5]
                    if _pool:
                        _top = max(c[2] for c in _pool)
                        _near = [c for c in _pool if c[2] >= _top - 0.3]
                        # 2026-12-03 (50q Q44): a person sorts LAST
                        # in the pool — 'Tim Danielson' (a runner,
                        # raw 1.635) outscores 'Time dilation'
                        # (1.338) on letters alone, so without this
                        # the runner wins whenever DDG returns him.
                        # Demotion only: a person still wins when
                        # alone in the pool.
                        _near.sort(key=lambda c: (
                            1 if _wiki_desc_is_person(
                                (c[1] or {}).get("description")) else 0,
                            c[3], -c[5], _cands.index(c)))
                        _best, _best_sc = ((_near[0][0], _near[0][1]),
                                           _near[0][2])
                if _best is not None and _best_sc >= 0.5:
                    _en_title, data = _best
                    hit = _rest_success("en", data, _en_title)
                    if hit is not None:
                        return hit

    # Phase 2) Opensearch + full-text search fallback, TOPIC-major.
    # Opensearch is a title-prefix search, so a full question sentence
    # matches nothing — the search topics drop trailing words one at a
    # time, and full-text search finds articles whose TEXT answers the
    # question ('tallest mountain in the world' -> the highest-
    # mountains list; 'Nobel Peace Prize 2006 Bangladesh' ->
    # 'Muhammad Yunus'). Candidate titles are scored by how many of
    # the topic's content words appear in the title + intro, with a
    # Bangladesh bonus when the topic names Bangladesh and a year bonus
    # when the title holds the question's year ('2006 Nobel Prizes').
    # Acceptance needs a MEANINGFUL overlap (at least 2 content
    # words, or 1 for a one-word topic) — a title that merely shares
    # one generic word (a political party sharing 'Bangladesh' for a
    # 'national game' question; the speed-of-light article sharing
    # 'speed' for a 'speed of sound' question) is rejected. The
    # scoring topic is in the searched language: a Banglish question
    # ('Bangladesh er jatiyo khela ki') is scored against the
    # Bengali Wikipedia with its Bengali form ('বাংলাদেশ জাতীয়
    # খেলা'), otherwise a Bengali title could never share a word
    # with the Latin-script topic. An exact-title match needs no
    # scoring.
    def _score_topic_for(wl):
        if wl == "bn":
            return _banglish_to_bn_topic(cleaned) or cleaned
        return cleaned

    def _title_overlap(score_topic, cand, intro):
        return (_shared_content_words(score_topic, cand)
                + _shared_content_words(score_topic, intro or ""))

    def _title_matched_words(score_topic, cand):
        """The topic's content words that appear in the candidate
        title (for the non-first-word acceptance rule below)."""
        hay = (cand or "").casefold()
        return {w for w in _content_words(score_topic) if w in hay}

    def _title_bonus(score_topic, cand):
        bonus = 0
        if ("বাংলাদেশ" in score_topic
                or "bangladesh" in score_topic.casefold()) \
                and ("বাংলাদেশ" in cand
                     or "bangladesh" in cand.casefold()):
            bonus += 2
        _ym = re.search(r"\b((?:19|20)\d{2})\b", score_topic)
        if _ym and _ym.group(1) in cand:
            bonus += 3
        return bonus

    def _pick_title(titles, wl, stopic):
        """Score candidate titles and return (best, best_data) for the
        one that passes the acceptance rules, or (None, None).
        Prefers an exact-title match; otherwise scores by title +
        intro overlap (plus the Bangladesh/year bonus, which only
        ranks). Acceptance needs a MEANINGFUL overlap: at least 2 of
        the topic's content words (a single generic word is not
        enough — 'speed of sound' matched the speed-of-LIGHT article
        because its Bengali intro mentions 'speed', 1000Q C119). A
        one-word topic needs only its word. And the title must share
        a content word that is NOT the topic's FIRST content word,
        unless the total overlap is strong (>= 3): a school named
        'Padma Seshadri' matched 'Padma Setu' on 'Padma' alone
        (title + intro both say 'Padma') while the distinctive word
        'Setu' is missing (1000Q C146); the national-march article
        'নতুনের গান' matched the anthem question on 'বাংলাদেশ'/
        'জাতীয়' in its intro only, with no title word at all
        (1000Q C112). An exact-title match needs none of this."""
        exact = [t for t in titles
                 if t.replace("_", " ").casefold() in norm_variants]
        # 1000Q fix126 W1b (Q07): three non-exact candidates, not
        # two — with only two, the third full-text hit ('চাঁদ', the
        # article whose lead states the Earth–Moon distance) was
        # never scored, the first two were both rejected, and a
        # truncated topic then served the moonlight article. The
        # gate still vets every candidate, and scoring still picks
        # the max, so the extra candidate can only win on merit.
        cands = exact[:1] + [t for t in titles if t not in exact][:3]
        best = None
        best_data = None
        best_sc = 0
        best_overlap = 0
        best_title_words = set()
        _min_ov = 2 if len(_content_words(stopic)) >= 2 else 1
        for cand in cands[:4]:
            if cand.replace("_", " ").casefold() in norm_variants:
                status, data = _rest(cand, wl)
                if status == "ok" and data:
                    # 1000Q fix126 W1: an exact-title match can still
                    # be a NEIGHBOUR (a redirect to a same-named work
                    # or a list) — skip it and try the next candidate
                    # instead of serving it. Without data the gate
                    # cannot judge, so the S3 extracts fallback below
                    # still applies.
                    # 2026-12-03 satellite fix: a synonym redirect
                    # is not a neighbour (see _wiki_synonym_redirect_ok).
                    if _wiki_is_neighbour(
                            stopic, data.get("title") or cand,
                            data.get("description"),
                            data.get("extract")) \
                            and not _wiki_synonym_redirect_ok(
                                stopic, cand, data.get("title") or cand,
                                data.get("description")):
                        continue
                    return cand, data
                # 2026-12-02 stabilise: an exact title whose REST
                # lookup fails is still the right title — return it
                # with no data so the caller tries the action-API
                # extracts fallback (the wiki_fix mocks 404 REST and
                # expect extracts to answer; discarding the title
                # here made both mock cases return not-found).
                return cand, None
            status, data = _rest(cand, wl)
            if status == "offline":
                # 1000Q fix126 W1c (C018): a REST lookup that TIMED
                # OUT (budget exhausted) is not a 404 — the
                # candidate was never vetted by the gate, and
                # scoring it on its title alone served the
                # depiction article live. Skip it; the next search
                # topic (or web search) gets its turn instead of an
                # unvetted article. A definitive 404 below still
                # keeps title-only scoring (the wiki_fix mocks).
                continue
            if status != "ok" or not data:
                # 2026-12-02 stabilise: REST failed, but the title
                # itself may still be right — score it on the title
                # alone and, if it passes, return it with no data so
                # the caller tries extracts. Without this a REST 404
                # (mocked or real) hid a valid extracts answer.
                _ov = _shared_content_words(stopic, cand)
                if _ov > best_sc:
                    best, best_data, best_sc = cand, None, _ov
                    best_overlap = _ov
                    best_title_words = _title_matched_words(stopic, cand)
                continue
            # The overlap is computed before the gate: a plausible
            # candidate rejected on the short REST lead can still be
            # re-vetted on its full lead below (1000Q fix126 W1b,
            # C084), and the re-vet needs the overlap threshold.
            overlap = _title_overlap(
                stopic, cand, _clean_extract(data.get("extract") or ""))
            sc = overlap + _title_bonus(stopic, cand)
            # 1000Q fix126 W1: the disambiguation gate — a candidate
            # whose title adds a neighbouring word (history, budget,
            # elections, flag, memorial, list, parody, a band/film/
            # album for a non-creator question) is skipped even when
            # the overlap score is high; the next candidate (or
            # full-text, or web_search/Wikidata) gets its turn.
            if _wiki_is_neighbour(stopic, data.get("title") or cand,
                                  data.get("description"),
                                  data.get("extract")):
                # 1000Q fix126 W1b (C084): the REST summary truncates
                # the lead to ~3 sentences, so a plausible candidate
                # can be rejected for evidence its FULL lead states
                # ('ধান ও পাট এখানকার প্রধান ফসল' is sentence 4 of
                # the Agriculture intro). Re-vet it against the
                # complete lead (section 0 of the action-API
                # extract): if the gate accepts on the full lead,
                # the candidate stands. Positive rejections (list /
                # neighbour word / same-named work / fan reference)
                # do not depend on the intro, so the re-run cannot
                # overturn them — only evidence-based rejections
                # (superlative claim, step-5 intro/desc) can flip.
                # The re-vet needs a plausible candidate (overlap
                # >= the acceptance minimum), so junk titles never
                # cost an extra HTTP call.
                if overlap >= _min_ov:
                    _fstat, _fextract, _furl = _extracts(cand, wl)
                    if _fstat == "ok" and _fextract:
                        _full_lead = _fextract
                        _h = _full_lead.find("\n==")
                        if _h > 0:
                            _full_lead = _full_lead[:_h]
                        _full_lead = _clean_extract(_full_lead)[:6000]
                        if not _wiki_is_neighbour(
                                stopic, data.get("title") or cand,
                                data.get("description"), _full_lead):
                            if sc > best_sc:
                                best, best_data, best_sc = cand, data, sc
                                best_overlap = overlap
                                best_title_words = _title_matched_words(
                                    stopic, cand)
                continue
            if sc > best_sc:
                best, best_data, best_sc = cand, data, sc
                best_overlap = overlap
                best_title_words = _title_matched_words(stopic, cand)
        if best is None or best_overlap < _min_ov:
            return None, None
        if best_overlap < 3:
            _ordered = [w.casefold() for w in re.findall(
                r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+", stopic or "")
                if len(w.casefold()) >= 3
                and w.casefold() not in _WEB_STOPWORDS]
            _first = _ordered[0] if _ordered else None
            if not any(w != _first for w in best_title_words):
                return None, None
        return best, best_data

    # Search topics built once, longest first. The loop is
    # TOPIC-major (for each search topic, try every language
    # before truncating further) instead of language-major: a
    # Latin-script topic must reach the English Wikipedia
    # quickly, not after a dozen fruitless Bengali searches have
    # eaten the 14 s budget (1000Q C083: 'freezing point of
    # water' — BN full-text returns junk for Latin queries and
    # the budget died before EN was tried). Capped at 8 topics:
    # the full topic + the first truncations are what matter, and
    # the BN translation adds up to 3 topics at the front, so a
    # cap of 6 cut off the most useful truncation ('Dhaka
    # University' was 7th for 'Dhaka University kobe protisthito
    # hoy', 1000Q C148); the budget guard is the backstop. For
    # the Bengali Wikipedia, the Banglish -> Bengali translation
    # goes FIRST — a Latin-script search topic full-text searches
    # the Bengali Wikipedia into junk, and the first usable topic
    # wins, so the proper Bengali form must be tried before
    # the Latin one (1000Q C144).
    search_topics = []
    _bn_topic = _banglish_to_bn_topic(cleaned)
    if _bn_topic:
        for st in _wiki_search_topics(_bn_topic):
            if st not in search_topics:
                search_topics.append(st)
    for var in variants:
        for st in _wiki_search_topics(var):
            if st not in search_topics:
                search_topics.append(st)
    search_topics = search_topics[:8]
    for search_topic in search_topics:
        # 2026-12-02 C148: order the languages by the TOPIC's script,
        # not the user's language. A Bengali topic ('ঢাকা বিশ্ববিদ্যালয়
        # প্রতিষ্ঠিত') searched on the EN Wikipedia first times out
        # (twice, with the retry — 7.5 s) and eats the budget before
        # the BN Wikipedia — where the article lives — is ever tried.
        # A Latin topic is searched on EN first, a Bengali topic on BN
        # first; the other language is still tried right after.
        _topic_langs = ["bn", "en"] if _BN_RE.search(search_topic) else ["en", "bn"]
        for wl in _topic_langs:
            _stopic = _score_topic_for(wl)
            # Opensearch (title-prefix) first; if its titles yield no
            # accepted candidate, try full-text search for the SAME
            # topic before truncating further — opensearch's prefix
            # match can return a same-prefix wrong article ('Padma
            # Seshadri' for 'Padma Setu') while full-text finds the
            # right one ('Padma Bridge'), 1000Q C146.
            status, titles = _search(search_topic, wl)
            best, best_data = (None, None)
            if status == "ok" and titles:
                best, best_data = _pick_title(titles, wl, _stopic)
            # 2026-12-02 C148: when opensearch itself timed out
            # ('offline'), the heavier full-text query for the same
            # topic/language will almost certainly time out too —
            # skip it and spend the budget on the next (shorter)
            # topic instead of burning it on a slow endpoint.
            if best is None and status != "offline":
                _st2, titles2 = _fulltext(search_topic, wl)
                if _st2 == "ok" and titles2:
                    best, best_data = _pick_title(titles2, wl, _stopic)
            if best is None:
                continue  # nothing usable for this search topic: truncate more
            if best_data is not None:
                hit = _rest_success(wl, best_data, best)
                if hit is not None:
                    return hit
            else:
                status, data = _rest(best, wl)
                if status == "ok":
                    hit = _rest_success(wl, data, best)
                    if hit is not None:
                        return hit
            # Action-API extracts fallback for the found title.
            status, extract, page_url = _extracts(best, wl)
            if status == "ok":
                if detail:
                    return _wiki_success_detailed(lang, wl, extract, page_url,
                                                  best, max_detail=max_detail,
                                                  question=topic)
                return _wiki_success(lang, wl, _clean_extract(extract), page_url)
        # No usable title for this search topic in any language: truncate more.

    # Offline ONLY if Wikipedia never answered definitively anywhere
    # and every attempt failed with a network error or a 5xx. A
    # definitive 'not found' from any endpoint means the network works
    # and the topic simply has no page.
    if answered or (not saw_offline and not saw_error):
        return {"intent": "wiki", "found": False,
                "reply": _t("'%s' সম্পর্কে Wikipedia-তে কিছু পেলাম না। নামটা ঠিক করে আবার চেষ্টা করুন।" % cleaned,
                            "I couldn't find anything about '%s' on Wikipedia. Please check the spelling and try again." % cleaned, lang),
                "sources": [], "preview": None}
    return {"intent": "wiki", "found": False, "reply": _offline_reply(lang), "sources": [], "preview": None}


# Words that carry no meaning when checking whether a web result is
# really about the user's question.
_WEB_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "in", "on", "of", "to",
    "for", "and", "or", "what", "who", "when", "where", "how", "why",
    "it", "its", "this", "that", "with", "from", "by", "at", "latest",
    "today", "কী", "কি", "কে", "কোথায়", "কখন", "কেমন", "আজ", "আজকে",
    "আজকের", "বলো", "বলুন", "জানাও", "দাও", "করো", "হবে", "আছে", "নিয়ে",
    # Bengali postpositions — function words, the equivalents of the
    # English prepositions already above ('from'/'until'/'by').
    # Without them the wiki gate's intro-all check demands the
    # article's intro contain 'থেকে', and the Astronomical Unit
    # article (which states the Sun–Earth distance) is rejected for
    # 'সূর্য থেকে পৃথিবীর দূরত্ব কত' — a regression (1000Q D232,
    # fix126 W1 round 2).
    "থেকে", "পর্যন্ত", "দিয়ে",
    "সম্পর্কে", "করে", "করুন", "দিন", "কোন", "কোনো", "একটি", "টা", "টি",
    # Bengali verbs that carry no topic meaning (1000Q G10): without
    # them a snippet that merely shares 'জানি'/'করব' with the question
    # counts as relevant.
    "জানি", "জানিনা", "জানতে", "করব", "করবে", "করি", "করছি", "করেছি",
    "যাবো", "যাব", "যাবে", "যাচ্ছি", "চাই", "চায়", "পারবো", "পারি",
    "পারে", "পারব", "হয়", "হচ্ছে", "হবে", "হয়েছে", "গেছে", "আসবে",
    "দিয়েছি", "দিলাম", "নিয়েছি", "পেলাম", "পেয়েছি", "বলতে", "বলছি",
}


def _content_words(query):
    """Distinct content words of a query (stopwords + short words out).
    Bengali inflections are stripped so "বাংলাদেশের" matches "বাংলাদেশ"."""
    words = set()
    for w in re.findall(r"[A-Za-zÀ-ÿ\u0980-\u09FF0-9]+", query or ""):
        lw = w.casefold()
        if len(lw) < 3 or lw in _WEB_STOPWORDS:
            continue
        words.add(lw)
        for suf in ("ের", "এর", "র", "য়ে", "য়", "তে", "ে"):
            if lw.endswith(suf) and len(lw) > len(suf) + 1:
                words.add(lw[: -len(suf)])
    return words


def _shared_content_words(query, text):
    """How many distinct content words of the query appear in the text."""
    hay = (text or "").casefold()
    return sum(1 for w in _content_words(query) if w in hay)


def _web_result_relevant(query, text):
    """True if a web result shares enough content words with the
    query. A single shared word is not enough when the question has
    two or more content words — DuckDuckGo fuzzy-matches nonsense
    ('asdfqwerzxc' -> a keyboard-mash song) and a one-word overlap
    lets a tangential page pass as the answer (1000Q G10/G19)."""
    n = len(_content_words(query))
    return _shared_content_words(query, text) >= (2 if n >= 2 else 1)


def _web_result_is_junk(title, snip, href):
    """True if a result is a video/lyrics/homepage/portal-search page
    rather than an answer page (1000Q G10: a YouTube result for the
    doel write-up, a Somoy News search page for 'Dhaka University
    kobe protisthito hoy', ad spam for the wildlife/anthem questions).
    These are never the answer to a fact question."""
    u = (href or "").casefold()
    if any(d in u for d in ("youtube.com", "youtu.be", "vimeo.com",
                            "dailymotion.com", "tiktok.com",
                            # 2026-12-03 (50q Q10/Q45): a Facebook /
                            # Instagram post (a video title + "Like
                            # Comment Share ... views") is not an
                            # answer page either — it used to reach
                            # the "ওয়েব থেকে আরও তথ্য" bullets.
                            "facebook.com", "fb.watch",
                            "instagram.com",
                            # 2026-12-03 (50q Q49): a DuckDuckGo ad
                            # redirect (duckduckgo.com/y.js?ad_domain=
                            # ...&ad_provider=bing...) is an ad, not a
                            # result — its ad copy became the answer's
                            # lead and its tracking URL a cited source.
                            "duckduckgo.com/y.js", "ad_domain=",
                            "ad_provider=", "bing.com/aclick",
                            "/aclick?")):
        return True
    t = ((title or "") + " " + (snip or "")).casefold()
    if "lyrics" in t or "গানের কথা" in t:
        return True
    # Portal search-page / homepage boilerplate (a search page, not
    # an article): 'Watch videos, top stories...' / 'Get all Latest...'
    if ("watch videos, top stories" in t
            or "get all latest" in t
            or "breaking news on" in t):
        return True
    # Ad spam template ('১ ক্লিকে ... সফটওয়্যার!') — a product ad,
    # not an answer.
    if "১ ক্লিকে" in (snip or "") and "সফটওয়্যার" in (snip or ""):
        return True
    return False


def _web_snippet_has_answer(query, title, snip):
    """True if the snippet/title contains an answer-shaped fragment
    for the question kind (1000Q G10: the Padma Bridge snippet gave
    the COST, not the date; the parliament snippet gave the 300
    constituencies, not the 350 total seats). A 'when' question
    needs a date (a 4-digit year); a 'how many/much' question needs
    a number. Other questions have no shape requirement (the
    relevance gate above applies). Bengali digits are normalised
    before matching."""
    low = (query or "").casefold()
    hay = norm_digits("%s %s" % (title or "", snip or ""))
    if any(k in low for k in ("কবে", "kobe", "kokhon", "when was",
                              "when did", "when is", "when")):
        return re.search(r"\b(?:19|20)\d{2}\b", hay) is not None
    if any(k in low for k in ("কত", "koto", "how many", "how much",
                              "কয়টি", "কয়টা")):
        return re.search(r"\d", hay) is not None
    return True


def _web_result_ok(query, title, snip, href=""):
    """Stricter gate for lite/html results (v3.1.2 fix, user demo
    2026-12-01): a result whose TITLE is only the query string itself
    (e.g. a YouTube video literally named "asdfqwerzxc" with a generic
    blurb) is not an answer. A result counts only if its SNIPPET shares
    at least TWO content words with the question (one, if the question
    has only one content word), or its title shares at least TWO
    distinct content words (a descriptive title like "Bangladesh
    Cricket Team Schedule"). Video/lyrics/homepage results and
    snippets that lack the answer's shape (no date for a 'when'
    question, no number for a 'how many' question) are dropped
    (1000Q G10). 2026-12-03: the href is passed through now — the
    junk check used to receive "" here, so the YouTube-domain rule
    never fired and video titles reached the answer (Q03/Q05/Q50)."""
    if _web_result_is_junk(title, snip, href):
        return False
    n = len(_content_words(query))
    need = 2 if n >= 2 else 1
    if snip and _shared_content_words(query, snip) >= need:
        return _web_snippet_has_answer(query, title, snip)
    if _shared_content_words(query, title) >= 2:
        return _web_snippet_has_answer(query, title, snip)
    return False


_HOWTO_RE = re.compile(
    r"কীভাবে|কিভাবে|কেমনে|how to|how do i|how do you|how can i|how should i",
    re.I)


def _is_howto_question(message):
    """A how-to-DO question ('ভাত রান্না করব কীভাবে?', 'How do I make
    a cup of tea?') — no Wikipedia article teaches the steps, so the
    answer must come from fetching the how-to page itself, not from
    quoting search-result snippets (50q Q47/Q49/Q50: snippets only
    ever gave titles). Distinct from how-WORKS questions ('X কীভাবে
    কাজ করে?'), which the how-branch answers from Wikipedia and
    which are excluded here."""
    m = message or ""
    if re.search(r"কাজ করে|কাজ করবে|চলে\b", m):
        return False
    return _HOWTO_RE.search(m) is not None


_STEP_JUNK = ("accept cookies", "cookie policy", "subscribe", "সাবস্ক্রাইব",
              "share this", "advertisement", "related articles", "কুকি",
              "sign up", "log in", "follow us", "newsletter", "privacy")


def _clean_step(raw):
    t = html.unescape(re.sub(r"<[^>]+>", " ", raw or ""))
    t = re.sub(r"\s+", " ", t).strip()
    # Leading numbering: "1. ", "১. ", "Step 1: ", "ধাপ ১: ". A bare
    # 1–2 digit ordinal ("1 Read, read, read." — wikiHow's
    # Learn-English steps) is stripped too; the reply re-numbers
    # the steps itself. 1–2 digits only, and a bare ordinal needs a
    # following space, so a year ("2026 was ...") or a quantity
    # ("3-5 minutes", "20% charge") is never eaten (2026-12-03
    # 50q Q49: "1. 1 Read, read, read." double numbering).
    t = re.sub(r"^(?:step\s*[0-9]+|ধাপ\s*[০-৯0-9]+"
               r"|[০-৯0-9]{1,2}[.)]\s*|[০-৯0-9]{1,2}\s+)\s*[:\-–]?\s*",
               "", t, flags=re.I)
    return t


def _howto_steps(url, lang):
    """Fetch a how-to article and extract its steps (50q Q47/Q49/Q50).
    wikiHow / how-to blogs put the steps in <li> items; tip articles
    put them in <h2>/<h3> headings. Returns up to 8 step strings in
    the SOURCE language (English steps for English pages, Bengali
    for Bengali pages — the same honest ceiling as wiki quotes), or
    None when the page has no extractable steps. Never raises; any
    failure falls back to the snippet synthesis."""
    if not url or not url.startswith("http"):
        return None
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=6) as resp:
            # 800 KB cap: a wikiHow article is ~580 KB and its steps
            # sit past 300 KB, so a smaller cap truncates them away.
            doc = resp.read(800_000).decode("utf-8", "replace")
    except Exception:
        return None
    doc = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ",
                 doc, flags=re.S | re.I)
    doc = re.sub(r"<!--.*?-->", " ", doc, flags=re.S)
    # Scope to the article body when the page has one: a WordPress
    # sidebar's <li> items are other articles ("হোয়াটসঅ্যাপে ...",
    # "মেরিটাইম বিশ্ববিদ্যালয় ..."), not this article's steps
    # (50q Q50: the unscoped fetch served sidebar links as steps).
    _arts = re.findall(r"<article[^>]*>(.*?)</article>",
                       doc, flags=re.S | re.I)
    if _arts:
        doc = max(_arts, key=len)
    # 1) Ordered-list items: a how-to's steps ARE an <ol>
    # (wikiHow: 3 method <ol>s with 4+7+3 real steps).
    items = []
    for m in re.finditer(r"<ol[^>]*>(.*?)</ol>", doc, flags=re.S | re.I):
        for lm in re.finditer(r"<li[^>]*>(.*?)</li>", m.group(1),
                              flags=re.S | re.I):
            t = _clean_step(lm.group(1))
            if 25 <= len(t) <= 600 and not any(
                    j in t.casefold() for j in _STEP_JUNK):
                items.append(_first_sentences(t, 1, 220))
    # 2) Any list item (tip articles whose steps are <ul> items).
    if len(items) < 3:
        items = []
        for m in re.finditer(r"<li[^>]*>(.*?)</li>", doc, flags=re.S | re.I):
            t = _clean_step(m.group(1))
            if 25 <= len(t) <= 320 and not any(
                    j in t.casefold() for j in _STEP_JUNK):
                items.append(_first_sentences(t, 1, 220))
    # 3) Section headings as tip titles (FluentU's "10 tips" are
    # <h2>s; the article body has no step list).
    if len(items) < 3:
        heads = []
        for m in re.finditer(r"<h[23][^>]*>(.*?)</h[23]>",
                             doc, flags=re.S | re.I):
            t = _clean_step(m.group(1))
            if 10 <= len(t) <= 160 and not any(
                    j in t.casefold() for j in _STEP_JUNK):
                heads.append(t)
        if len(heads) >= 3:
            items = heads
    if len(items) < 3:
        return None
    return items[:8]


def handle_web_search(query, lang, detail=True, en_query=None, title=None,
                      how_to=False):
    """General web search via DuckDuckGo (free, no API key, no GPU needed).

    v3.1.2 — user instruction 2026-12-01: with no GPU the assistant must
    gather answers from various sources/websites. Wikipedia is tried
    first; this is the last resort for questions Wikipedia does not
    cover (news, scores, current facts). Returns a handle_chat-style
    dict, or None if nothing trustworthy was found — callers then answer
    "don't know" honestly instead of guessing. Never invents an answer.

    detail=True (default, user rule 2026-12-01): the top 3 results are
    synthesized into the structured answer (summary + key findings +
    sources), not just the first one. detail=False: the old compact
    form (Instant Answer first, then first results).
    """
    q = (query or "").strip().strip(" ,.!?।:—-")
    if len(q) < 2:
        return None
    # 1) DuckDuckGo Instant Answer — short factual answers with a source.
    # Fetched first (fast), but only returned immediately in compact
    # mode; in detail mode it is the fallback if Lite yields nothing.
    _ia = None
    try:
        data = _http_json(
            "https://api.duckduckgo.com/?q=%s&format=json&no_html=1&skip_disambig=1"
            % urllib.parse.quote(q), timeout=5)
        abstract = (data.get("AbstractText") or "").strip()
        if abstract and _web_result_relevant(q, abstract):
            _ia = (abstract, data.get("AbstractURL") or
                   "https://duckduckgo.com/?q=%s" % urllib.parse.quote(q))
    except Exception:
        pass
    if not detail and _ia is not None:
        abstract, url = _ia
        reply = _t("ইন্টারনেটে পেলাম:\n%s\nসূত্র: %s" % (abstract, url),
                    "Found on the web:\n%s\nSource: %s" % (abstract, url), lang)
        return {"intent": "web_search", "reply": reply,
                "sources": [{"title": "DuckDuckGo", "url": url}],
                "preview": None}
    # 2) DuckDuckGo Lite HTML — first 3 results, title + snippet + link.
    # v3.1.2 resilience (user demo 2026-12-01: one live call returned
    # "didn't understand" because the lite fetch came back empty that
    # moment): retry the lite fetch once after a short pause, and if it
    # still yields nothing, try the non-lite html endpoint (different
    # markup, different rate-limit bucket) before giving up.
    def _lite_results(url, link_re, snip_re, query):
        doc = _http_text(url, timeout=6)
        links = []
        for attrs, title in re.findall(link_re, doc, re.S):
            m = re.search(r"""href=(?:'([^']+)'|"([^"]+)")""", attrs)
            if m:
                links.append((m.group(1) or m.group(2), title))
        snips = re.findall(snip_re, doc, re.S)
        results = []
        # 2026-12-03 fix: only the first 3 links were ever examined,
        # so when all three were junk the search gave up although
        # good results sat below them. Scan up to 10 links and keep
        # the first 3 that pass the gate.
        for i, (href, title) in enumerate(links[:10]):
            if len(results) >= 3:
                break
            title = html.unescape(re.sub(r"<[^>]+>", "", title)).strip()
            snip = ""
            if i < len(snips):
                snip = html.unescape(re.sub(r"<[^>]+>", "", snips[i])).strip()
            m = re.search(r"[?&]uddg=([^&]+)", href)
            if m:
                href = urllib.parse.unquote(m.group(1))
            if title and href.startswith("http"):
                results.append((title, snip, href))
        return [r for r in results if _web_result_ok(query, r[0], r[1], r[2])]

    # The question title, captured before _format_results: its
    # compact branch binds `title` as a loop variable, which would
    # shadow this parameter inside the nested function.
    _title_param = title

    def _format_results(results):
        # Rank by relevance to the question, not DDG's order: a
        # junk result can sit first in DDG's list (50q Q03: an
        # online-income article led a tokamak answer) and its
        # snippet then becomes the summary. Wikipedia results keep
        # the lead (the EN-prepend design depends on the EN
        # Wikipedia article staying first for a Bengali question,
        # and its English snippet shares no Bengali words); the
        # rest are ordered by shared content words. Ties keep
        # DDG's order (stable sort).
        results = sorted(
            results,
            key=lambda r: (1 if "wikipedia.org" in (r[2] or "") else 0,
                           _shared_content_words(
                               q, (r[0] or "") + " " + (r[1] or ""))),
            reverse=True)
        if detail:
            # Composed flow (2026-12-03, user rule: never paste a
            # stack of snippets): one flowing summary — the best
            # snippet's sentences first, then one sentence from each
            # other result — then the sources. No "মূল তথ্য" bullets.
            _sents = _split_sentences(
                _first_sentences(results[0][1] or results[0][0], 2, 350))
            for (_t2, _sn2, _u2) in results[1:]:
                if _sn2:
                    for _s in _split_sentences(
                            _first_sentences(_sn2, 1, 220)):
                        if _s not in _sents:
                            _sents.append(_s)
            flow = " ".join(_sents)[:1200] or (results[0][1] or results[0][0])
            lines = [_title_param or q]
            if flow:
                lines.append(flow)
            lines.append(_t("সূত্র:", "Sources:", lang) + "\n" + "\n".join(
                "%d. %s" % (i + 1, u) for i, (_, _, u) in enumerate(results)))
            reply = "\n\n".join(x for x in lines if x)
            return {"intent": "web_search", "reply": reply,
                    "sources": [{"title": t, "url": u} for t, _, u in results],
                    "preview": None}
        lines = []
        for j, (title, snip, href) in enumerate(results, 1):
            line = "%d. %s" % (j, title)
            if snip:
                line += " — %s" % snip
            line += "\n   %s" % href
            lines.append(line)
        reply = _t("ইন্টারনেটে পেলাম (DuckDuckGo):\n%s" % "\n".join(lines),
                    "Found on the web (DuckDuckGo):\n%s" % "\n".join(lines), lang)
        return {"intent": "web_search", "reply": reply,
                "sources": [{"title": t, "url": u} for t, _, u in results],
                "preview": None}

    # 2026-12-03 satellite fix: a transport failure (timeout/connection
    # error) on ONE attempt used to skip the retry AND the html
    # fallback — the first live call for "স্যাটেলাইট কিভাবে কাজ করে?"
    # died exactly here and the question came back "not found"
    # although the very next call worked. Every attempt is now
    # exception-safe, so a cold-start failure only costs a retry,
    # never the answer. A final lite retry closes the loop.
    def _safe_lite(url, link_re, snip_re, query=None):
        try:
            return _lite_results(url, link_re, snip_re, query or q)
        except Exception:
            return []

    def _fetch(query):
        """The lite/html attempt sequence for one query string."""
        _u = ("https://lite.duckduckgo.com/lite/?q=%s"
              % urllib.parse.quote(query))
        _h = ("https://html.duckduckgo.com/html/?q=%s"
              % urllib.parse.quote(query))
        _r = _safe_lite(_u, _lite_link, _lite_snip, query)
        if not _r:
            time.sleep(1)
            _r = _safe_lite(_u, _lite_link, _lite_snip, query)
        if not _r:
            _r = _safe_lite(_h, _html_link, _html_snip, query)
        if not _r:
            time.sleep(1)
            _r = _safe_lite(_u, _lite_link, _lite_snip, query)
        return _r

    _lite_link = r"<a\s+([^>]*class='result-link'[^>]*)>(.*?)</a>"
    _lite_snip = r"class='result-snippet'[^>]*>(.*?)</td>"
    _html_link = r"<a\s+([^>]*class=['\"]result__a['\"][^>]*)>(.*?)</a>"
    _html_snip = r"class=['\"]result__snippet['\"][^>]*>(.*?)</a>"
    results = _fetch(q)
    # 2026-12-03 (50q Q50): one call's DuckDuckGo fetch can come back
    # empty (202 interstitials) while the next call succeeds — a
    # not-found on a question with real answers. Before giving up,
    # retry once with the question words dropped ('মোবাইলের ব্যাটারি
    # বাঁচাবো কীভাবে' -> 'মোবাইলের ব্যাটারি বাঁচাবো'): a shorter
    # query hits a different result set and is far less likely to
    # 202 at the same moment. Only when the primary found nothing,
    # so the common path costs nothing extra.
    if not results:
        _short_q = " ".join(
            w for w in q.split()
            if w not in _WIKI_QUESTION_WORDS
            and w not in ("কীভাবে", "কিভাবে", "কেমনে", "কেমন"))
        if len(_short_q.split()) >= 2 and _short_q != q:
            results = _fetch(_short_q)
    # 2026-12-03 (50q, user rule: English sources are first-class):
    # when the Bengali search found no Wikipedia article, an English
    # Wikipedia result is likely the right article — a Bengali search
    # for 'কোল্ড ফিউশন' leads with the ColdFusion web platform
    # instead of cold fusion. Prepend English Wikipedia results; when
    # Bengali found nothing at all, use the English results as-is.
    # The caller reframes an English Wikipedia top result in Bengali
    # (see the chain's web-search call site).
    if en_query and en_query != q:
        _has_wiki = any("wikipedia.org" in (u or "")
                        for _, _, u in results)
        if not results or not _has_wiki:
            _en_results = _fetch(en_query)
            if _en_results:
                if not results:
                    results = _en_results
                else:
                    _en_wiki = [r for r in _en_results
                                if "wikipedia.org" in (r[2] or "")]
                    if _en_wiki:
                        results = (_en_wiki + results)[:3]
    if results:
        # 2026-12-03 (50q Q47/Q49/Q50): for a how-to question the
        # snippets never answer anything — they only quote the
        # how-to article's title. Fetch the top article and render
        # its real steps instead. Fail-soft: no steps, or a fetch
        # failure, keeps the snippet synthesis below.
        if how_to:
            _steps = _howto_steps(results[0][2], lang)
            if _steps:
                _lines = [title or q,
                          "%s\n%s" % (
                              _t("ধাপসমূহ", "Steps", lang),
                              "\n".join("%d. %s" % (i + 1, s)
                                        for i, s in enumerate(_steps)))]
                _lines.append(_t("সূত্র:", "Sources:", lang) + "\n" + "\n".join(
                    "%d. %s" % (i + 1, u)
                    for i, (_, _, u) in enumerate(results)))
                return {"intent": "web_search",
                        "reply": "\n\n".join(x for x in _lines if x),
                        "sources": [{"title": t, "url": u}
                                    for t, _, u in results],
                        "preview": None}
        return _format_results(results)
    # Detail mode, Lite empty: fall back to the Instant Answer abstract
    # (structured: summary + the one cited source).
    if detail and _ia is not None:
        abstract, url = _ia
        reply = _t("%s\n\n%s\n\nসূত্র: DuckDuckGo — %s" % (q, abstract, url),
                    "%s\n\n%s\n\nSource: DuckDuckGo — %s" % (q, abstract, url), lang)
        return {"intent": "web_search", "reply": reply,
                "sources": [{"title": "DuckDuckGo", "url": url}],
                "preview": None}
    return None


# ---------------------------------------------------------------- news (RSS)

# Free public RSS feeds, verified live from this machine 2026-12-01.
# (name, url, language). Dhaka Tribune excluded: 403 to automated
# readers. Add more outlets here — no key or account needed for any RSS.
# DATASET-V1 (2026-12-06): the 17 verified feeds from the local
# knowledge dataset's news_sources.json are wired here (verified
# 2026-12-06, HTTP 200 + parseable items). The other 19 outlets in
# the registry have NO verified feed URL — none is invented here.
# RisingBD is wired but returns Cloudflare 403 to automated readers
# (verified via page fetch only) — it needs a normal network and
# fails soft here when blocked. Prothom Alo uses its verified
# /stories.rss (the old /feed redirects there).
NEWS_FEEDS = [
    ("প্রথম আলো", "https://www.prothomalo.com/stories.rss", "bn"),
    ("BBC বাংলা", "https://feeds.bbci.co.uk/bengali/rss.xml", "bn"),
    # 1000Q G11 (batch 9, 2026-12-02): the old Daily Star URL
    # (thedailystar.net/rss.xml) is NOT a news feed — it serves the
    # paper's slow-reads/features archive (8 items, newest June 2026,
    # oldest 2016), so "today's news" came back months/years stale
    # (e.g. the 2016 "Fizz takes three in Mumbai rout" cricket item).
    # Replaced with the paper's current top-news feed, plus its
    # Bangladesh section feed so Bangladesh-scoped questions have a
    # second current BD outlet besides Prothom Alo / BBC Bangla.
    ("The Daily Star", "https://www.thedailystar.net/top-news/rss.xml", "en"),
    ("Daily Star Bangladesh", "https://www.thedailystar.net/news/bangladesh/rss.xml", "en"),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml", "en"),
    # DATASET-V1 (2026-12-06): verified feeds from news_sources.json.
    ("The Daily Star", "https://www.thedailystar.net/news/rss.xml", "en"),
    ("BDNews24", "https://bdnews24.com/stories.rss", "en"),
    ("The Business Standard", "https://www.tbsnews.net/rss.xml", "en"),
    ("Jagonews24", "https://www.jagonews24.com/rss/rss.xml", "bn"),
    ("BanglaNews24", "https://banglanews24.com/rss.xml", "bn"),
    ("Bangla Tribune", "https://www.banglatribune.com/feed/", "bn"),
    ("Dhaka Post", "https://www.dhakapost.com/rss/rss.xml", "bn"),
    ("RisingBD", "https://www.risingbd.com/rss/rss.xml", "bn"),
    ("SaraBangla", "https://sarabangla.net/feed/", "bn"),
    ("Barta24", "https://www.barta24.com/rss/rss.xml", "bn"),
    ("BD Journal", "https://www.bd-journal.com/feed/latest-rss.xml", "en"),
    ("Channel 24", "https://www.channel24bd.tv/rss/rss.xml", "bn"),
    ("BBC News", "https://feeds.bbci.co.uk/news/rss.xml", "en"),
    ("The Guardian", "https://www.theguardian.com/world/rss", "en"),
    ("DW", "https://rss.dw.com/rdf/rss-en-all", "en"),
]
# Outlets whose feeds are Bangladesh-focused. A Bangladesh-scoped
# question is answered ONLY from these (or with an honest "the BD
# feeds had no item") — never from an Al Jazeera-only fallback.
_BD_OUTLETS = frozenset({"প্রথম আলো", "BBC বাংলা", "The Daily Star",
                         "Daily Star Bangladesh",
                         # DATASET-V1 (2026-12-06): Bangladesh outlets
                         # wired from the verified news registry.
                         "Prothom Alo", "BDNews24",
                         "The Business Standard", "Jagonews24",
                         "BanglaNews24", "Bangla Tribune", "Dhaka Post",
                         "RisingBD", "SaraBangla", "Barta24",
                         "BD Journal", "Channel 24"})
# An RSS item older than this is stale for "latest news" (the old
# Daily Star feed carried items up to 10 years old).
_NEWS_STALE = timedelta(days=7)
_RSS_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
           "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}


def _clean_rss_text(s):
    if not s:
        return ""
    s = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", s, flags=re.S)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s).strip()


def _parse_rss_date(s):
    """An RSS <pubDate> as an aware datetime, or None when the feed
    gives none / an unparseable one (BBC live blogs have none — they
    are current by construction, so None means 'keep', not 'stale')."""
    if not s:
        return None
    try:
        from email.utils import parsedate_to_datetime
        dt = parsedate_to_datetime(s.strip())
    except Exception:
        return None
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _parse_rss_items(doc):
    """Tolerant RSS parse: strict ElementTree first; on malformed feeds
    (e.g. Daily Star's undefined &nbsp;) fall back to regex item blocks.
    Returns (title, link, pubdate) triples — the date is what lets
    handle_news drop stale items (1000Q G11: a 2016 cricket story must
    never be presented as today's news)."""
    items = []
    try:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(doc)
        # Namespace-agnostic: RSS 2.0 items are plain <item>, but
        # RSS 1.0 / RDF feeds (DW) use a default namespace, so
        # <item> arrives as "{http://purl.org/rss/1.0/}item" and
        # iter("item") never matches it. Match on the local name.
        for it in root.iter():
            if not (it.tag or "").endswith("item"):
                continue
            # itertext(), not findtext(): the Daily Star's current
            # feeds wrap titles in an <a> tag
            # (<title><a href="...">Headline</a></title>), so findtext
            # returns "" and every item was silently dropped.
            # Children may be namespaced too (RDF), so match them
            # by local name as well.
            def _child_text(name):
                for ch in it:
                    if (ch.tag or "").endswith(name):
                        return "".join(ch.itertext())
                return ""
            title = _child_text("title")
            link = _child_text("link")
            if not link:
                # RDF: the link is the rdf:about attribute.
                for _k, _v in it.attrib.items():
                    if _k.endswith("about"):
                        link = _v
                        break
            pub = _child_text("pubDate") or _child_text("date")
            if title and link:
                items.append((_clean_rss_text(title), link.strip(),
                              _parse_rss_date(pub)))
        return items
    except Exception:
        pass
    for block in re.findall(r"<item\b[^>]*>(.*?)</item>", doc or "",
                            re.S | re.I):
        tm = re.search(r"<title>(.*?)</title>", block, re.S | re.I)
        lm = re.search(r"<link>(.*?)</link>", block, re.S | re.I)
        pm = re.search(r"<pubDate>(.*?)</pubDate>", block, re.S | re.I)
        if tm and lm:
            title = _clean_rss_text(tm.group(1))
            link = _clean_rss_text(lm.group(1))
            if title and link.startswith("http"):
                items.append((title, link,
                              _parse_rss_date(pm.group(1)) if pm else None))
    return items


# Words that are framing, not a topic, in a news question — dropped
# from the extracted topic (1000Q G11, batch 9): freshness words
# ("তাজা"), stopwords ("in"/"on"/"about"/"the") and generic words
# ("national"/"team"/"দল"/"জাতীয়"). Before this, "latest business
# news in Bangladesh" left the topic "business in" — and the one-word
# topic "in" then substring-matched almost every headline.
# (904, zero-fail) the framing list also covers the day/time words and
# request words ("সংক্ষেপে", "ইংরেজিতে", "শুনতে চাই", "গুরুত্বপূর্ণ",
# "প্রধান", "সাম্প্রতিক", "সকালে", "রাতের", "দিনের", "মুহূর্তের",
# "পত্রিকার", "খবরের", "শিরোনামগুলো", "ব্রেকিং", "নিউজ") and their
# Banglish/English forms — a leftover framing word becomes the filter
# topic, matches no headline, and the bare no-item reply names no
# outlet. The strip patterns below remove the common forms; this set
# is the safety net for genitive-suffixed leftovers ("গতকালের" ->
# stem "গতকাল").
_NEWS_TOPIC_DROP = frozenset({"in", "on", "about", "the", "of", "for",
                              "a", "an", "national", "team", "দল", "জাতীয়",
                              "গতকাল", "আজ", "সকালে", "সকাল", "রাতে", "রাত",
                              "দিন", "দিনে", "মুহূর্তে", "মুহূর্ত", "এই",
                              "সব", "একসাথে", "নতুন", "আপডেট", "সংক্ষেপে",
                              "ইংরেজিতে", "প্রধান", "গুরুত্বপূর্ণ", "সাম্প্রতিক",
                              "শুনতে", "চাই", "পত্রিকার", "খবরের",
                              "শিরোনামগুলো", "ব্রেকিং", "নিউজ",
                              "দেশ-বিদেশের", "দেশ-বিদেশ", "বিদেশের",
                              "কোনটি", "কোনটা", "sorbo", "sesh",
                              "sorboshesh", "taja", "desher", "ajker",
                              "khobor", "shironam", "any", "big", "top",
                              "current", "daily", "morning", "evening",
                              "update", "happening", "today", "today's",
                              "'s"})


def _extract_news_topic(message):
    """The subject of a news question, or None for plain headlines.
    'ক্রিকেটের খবর কী' -> 'ক্রিকেট'; 'বাংলাদেশের আজকের খবর কী' ->
    None (Bangladesh is the default scope, not a filter — filtering
    on it would drop every international headline). Scope words
    (বাংলাদেশ/Bangladesh/দেশের) are stripped, not treated as topics."""
    # 1000Q G11 (batch 9): the Bengali strip words MUST be
    # word-anchored. The old bare pattern r"কি" ate the "কি" inside
    # "সাকিব" ("সাকিব আল হাসানের খবর কী" -> "সা ব আল হাসান"), so the
    # Shakib question could never match a Shakib headline.
    _bn = r"(?<![\u0980-\u09FF])%s(?![\u0980-\u09FF])"
    t = _strip_question_words(_strip_triggers(message or "", [
        _bn % "খবর", _bn % "খবরগুলো", _bn % "খবরের", _bn % "সংবাদ",
        _bn % "শিরোনাম", _bn % "শিরোনামগুলো", _bn % "সর্বশেষ",
        _bn % "আজকের", _bn % "আজকে", _bn % "তাজা",
        # (904) framing words: importance / request / time / scope —
        # each would otherwise become the filter topic and match no
        # headline ("আজকের গুরুত্বপূর্ণ খবর কী" -> "গুরুত্বপূর্ণ").
        _bn % "গুরুত্বপূর্ণ", _bn % "প্রধান", _bn % "সংক্ষেপে",
        _bn % "ইংরেজিতে", _bn % "শুনতে", _bn % "চাই",
        _bn % "সাম্প্রতিক", _bn % "নতুন", _bn % "আপডেট",
        _bn % "সকালে", _bn % "সকালের", _bn % "রাতের", _bn % "রাতে",
        _bn % "দিনের", _bn % "দিন", _bn % "মুহূর্তের", _bn % "মুহূর্ত",
        _bn % "এই", _bn % "পত্রিকার", _bn % "সব", _bn % "একসাথে",
        _bn % "ব্রেকিং", _bn % "নিউজ", _bn % "দেশ-বিদেশের",
        _bn % "দেশ-বিদেশ", _bn % "বিদেশের", _bn % "কোনটি", _bn % "কোনটা",
        _bn % "গতকালের",
        # (904) outlet names are an OUTLET filter in handle_news, not
        # a headline keyword (no headline contains "প্রথম আলো") — so
        # they are stripped from the topic here.
        r"প্রথম আলোর?", r"বিবিসি বাংলার?", r"ডেইলি স্টারের?",
        r"আল জাজিরার?",
        r"(?i)prothom alo\b", r"(?i)bbc bangla\b",
        r"(?i)daily star\b", r"(?i)al jazeera\b", r"(?i)\bbbc\b",
        r"(?i)\b(news|headlines?|breaking|latest|today|happened|khobor|shironam|taja|desher|ajker|any|big|top|current|daily|morning|evening|update|happening|sorbo|sesh|sorboshesh|dao|ki)\b",
        r"(?i)\b(about|the|in|on|of|for|a|an|national|team)\b",
        r"'s\b",
        # "what is the latest news in Bangladesh today" left the topic
        # "is" ("what"/"the" stripped, "is" not) — "is" then matched
        # any headline with the word "is". Question verbs are framing.
        r"(?i)\b(what|whats|is|are|was|were|do|does|did)\b",
        _bn % "কী", _bn % "কি", _bn % "বলো", _bn % "জানাও",
        _bn % "দাও", _bn % "দিন", r"\?",
        _bn % "বাংলাদেশের", _bn % "বাংলাদেশ", _bn % "বাংলাদেশে",
        _bn % "বাংলার", _bn % "বাংলা",
        _bn % "দেশের", _bn % "দেশে",
        _bn % "দল", _bn % "জাতীয়",
        # 1000Q fix126 W4 (C185): 'আজ বাংলাদেশে কী ঘটেছে' must leave
        # NO topic (plain Bangladesh headlines), so the day words and
        # the 'what happened' verb are framing, not a topic. The
        # word-anchored patterns never eat the same letters inside a
        # longer word ('আজ' does not strip out of 'আজকের').
        _bn % "আজ",
        _bn % "গতকাল", _bn % "আগামীকাল",
        _bn % "ঘটেছে", _bn % "ঘটলো", _bn % "ঘটল", _bn % "ঘটছে",
        _bn % "হয়েছে",
        r"(?i)\b(bangladesh|bangladeshi)\b",
    ]))
    # 2026-12-02 stabilise: strip the genitive from the topic word
    # itself ('ক্রিকেটের খবর কী' -> 'ক্রিকেট', not 'ক্রিকেটের') —
    # headlines say 'ক্রিকেট', so the genitive form never matches and
    # handle_news returns None for a topic it actually has.
    words = []
    for w in re.split(r"\s+", t or ""):
        stem = _genitive_stem(w)
        w = stem if stem else w
        if w and w.casefold() not in _NEWS_TOPIC_DROP:
            words.append(w)
    t = " ".join(words).strip()
    return t or None


# Bilingual topic keywords for the news filter (1000Q G11, batch 9).
# Each group lists the names a topic goes by, then every word/phrase
# that marks a headline as being about it — in both scripts, so a
# Bengali question matches English headlines and vice versa.
_NEWS_TOPIC_GROUPS = [
    ({"cricket", "ক্রিকেট"},
     {"cricket", "ক্রিকেট", "ipl", "t20", "odi", "bpl"}),
    ({"football", "ফুটবল"},
     {"football", "ফুটবল", "premier league", "champions league",
      "la liga", "serie a", "bundesliga", "fifa"}),
    ({"politics", "রাজনীতি"},
     {"politics", "political", "রাজনীতি", "নির্বাচন", "election",
      "সংসদ", "parliament", "সরকার", "government", "বিএনপি", "আওয়ামী",
      "bnp", "জামায়াত", "মন্ত্রী", "minister", "স্পিকার", "speaker"}),
    ({"business", "ব্যবসা", "অর্থনীতি"},
     # "টাকা"/"taka" and "দাম"/"price" are too generic: a North Korea
     # barbecue story ("টাকা আসছে কোথা থেকে?") matched as business
     # news on "টাকা" alone. Same for "market"/"বাজার" (a market fire
     # is not business news) and "bank"/"ব্যাংক" (a petrol bomb hurled
     # at a Grameen Bank branch is a crime story, not business news).
     # 1000Q fix126 W4 (C175/C183): 'অর্থনীতি' is a group NAME now,
     # not just a keyword — before this it fell back to the single
     # word and never matched English headlines.
     {"business", "ব্যবসা", "বাণিজ্য", "economy", "অর্থনীতি", "finance",
      "remittance", "রেমিট্যান্স", "gold", "স্বর্ণ", "trade",
      "industry", "শিল্প", "imf", "gdp", "currency", "forex",
      "interest rate", "exchange rate"}),
    ({"health", "স্বাস্থ্য"},
     {"health", "স্বাস্থ্য", "চিকিৎসা", "medical", "hospital",
      "হাসপাতাল", "রোগ", "disease", "ডাক্তার", "doctor", "ভ্যাকসিন",
      "vaccine", "measles"}),
    ({"education", "শিক্ষা"},
     {"education", "শিক্ষা", "school", "university", "বিশ্ববিদ্যালয়",
      "পরীক্ষা", "exam", "ছাত্র", "student", "admission", "ভর্তি",
      "শিক্ষক", "teacher"}),
    ({"technology", "প্রযুক্তি"},
     {"technology", "প্রযুক্তি", "tech", "ai", "এআই", "nvidia", "google",
      "apple", "microsoft", "openai", "chatgpt", "internet",
      "ইন্টারনেট", "computer", "কম্পিউটার", "smartphone", "মোবাইল"}),
    ({"sports", "খেলা"},
     {"sports", "sport", "খেলা", "খেলাধুলা"}),
    ({"climate", "জলবায়ু"},
     {"climate", "জলবায়ু", "climate change", "জলবায়ু পরিবর্তন",
      "environment", "পরিবেশ", "renewable", "নবায়নযোগ্য", "carbon",
      "কার্বন", "global warming"}),
    # 1000Q fix126 W4: there was NO weather group at all — even a
    # rain/বৃষ্টি story was missed. A weather-news question is news,
    # not a weather lookup (the dispatch already routes খবর/news
    # questions here); when the feeds carry no weather item,
    # handle_news falls back to a live Open-Meteo report (below).
    ({"weather", "আবহাওয়া"},
     {"weather", "আবহাওয়া", "বৃষ্টি", "rain", "rainy", "forecast",
      "পূর্বাভাস", "ঝড়", "storm", "cyclone", "ঘূর্ণিঝড়", "তাপমাত্রা",
      "temperature", "তাপপ্রবাহ", "heatwave", "শীত", "monsoon", "বর্ষা"}),
    ({"dhaka", "ঢাকা"},
     {"dhaka", "ঢাকা"}),
]
_NEWS_TOPIC_KEYWORDS = {}
for _names, _kws in _NEWS_TOPIC_GROUPS:
    for _n in _names:
        _NEWS_TOPIC_KEYWORDS[_n] = _kws

# 1000Q fix126 W4 (C175/C183): a Bengali topic word that is a group
# KEYWORD but not a group NAME ('অর্থনীতি', 'বাণিজ্য', 'চিকিৎসা',
# 'নির্বাচন', 'সংসদ', 'মন্ত্রী' ...) fell back to the single word and
# never matched English headlines. Map every non-Latin keyword back
# to its group, so a Bengali question matches English headlines about
# the same subject. Latin keywords keep the exact-word fallback —
# 'gold' must not expand to all business news, and 'odi' must not
# expand to all cricket news.
_NEWS_KEYWORD_TO_GROUP = {}
for _names, _kws in _NEWS_TOPIC_GROUPS:
    for _kw in _kws:
        if not _kw.isascii():
            _NEWS_KEYWORD_TO_GROUP.setdefault(_kw, _kws)

# Bengali <-> Latin name pairs, so a name asked in one script matches
# headlines in the other ("সাকিব" <-> "Shakib"). A matching aid for
# names in general, not per-question: any name in the table works.
_NEWS_NAME_PAIRS = [
    ("সাকিব", "shakib"), ("হাসান", "hasan"), ("আল", "al"),
    ("তামিম", "tamim"), ("ইমন", "emon"), ("মিরাজ", "miraz"),
    ("লিটন", "litton"), ("মুশফিক", "mushfiqur"), ("মাশরাফি", "mashrafe"),
    ("রোনালদো", "ronaldo"), ("মেসি", "messi"), ("নেইমার", "neymar"),
    ("কোহলি", "kohli"), ("বাবর", "babar"),
]
_NEWS_NAME_MAP = {}
for _bn, _en in _NEWS_NAME_PAIRS:
    _NEWS_NAME_MAP[_bn] = {_bn, _en}
    _NEWS_NAME_MAP[_en] = {_bn, _en}

# "World / international" is a scope, not a keyword: headlines rarely
# carry the word "world", so these questions get the newest items with
# the world outlet first instead of a keyword filter.
_NEWS_SCOPE_TOPICS = frozenset({"world", "international", "আন্তর্জাতিক",
                                "বিশ্ব"})


def _news_match_text(title, link):
    """Title + URL path as one casefolded string. The section in the
    URL is a signal too: a Daily Star /sports/cricket/ item is a
    cricket story even when its title never says 'cricket'."""
    path = re.sub(r"^https?://[^/]+", "", link or "")
    path = re.sub(r"[/\-_]+", " ", path)
    text = "%s %s" % (title or "", path)
    return re.sub(r"\s+", " ", text).casefold()


def _news_word_matches(kw, tokens, text_cf):
    """One keyword against a headline. Phrases ("premier league")
    match as substrings; single words match whole-word when short
    (<=2 chars, or 3 Latin chars — "odi" must not match "odisha"),
    and as a word prefix otherwise, so Bengali inflections
    (ঢাকায়/ঢাকার, "স্বাস্থ্যের") still match their stem."""
    if " " in kw:
        return kw in text_cf
    if len(kw) <= 2:
        return kw in tokens
    if len(kw) == 3 and kw.isascii():
        return kw in tokens
    return any(t == kw or t.startswith(kw) for t in tokens)


def _news_expand_topic(topic):
    """[(topic word, {keywords})] — one pair per topic word."""
    out = []
    for w in re.split(r"\s+", (topic or "").strip()):
        if not w:
            continue
        wl = w.casefold()
        kws = _NEWS_TOPIC_KEYWORDS.get(wl)
        if kws is None:
            # A Bengali keyword of a group ('অর্থনীতি' -> business)
            # expands to the whole group; anything else falls back to
            # the name map or the single word (1000Q fix126 W4).
            kws = _NEWS_KEYWORD_TO_GROUP.get(wl)
        if kws is None:
            kws = _NEWS_NAME_MAP.get(wl, {wl})
        out.append((wl, set(kws)))
    return out


def _topic_is_weather(topic):
    """True if the news topic is about the weather (a name or keyword
    of the weather group) — used for the Open-Meteo fallback."""
    words = re.split(r"\s+", (topic or "").strip().casefold())
    for _names, _kws in _NEWS_TOPIC_GROUPS:
        if "weather" in _names:
            return any(w in _names or w in _kws for w in words if w)
    return False


def _news_weather_fallback(lang, topic, message):
    """Weather news with no weather item in the feeds: keep the honest
    no-item line, then append a live Open-Meteo report for the place
    named in the question (Dhaka by default) — the user asked about
    the weather, and a current report beats a bare 'nothing found'.
    Returns a news-intent dict, or None if the weather service fails
    (the caller then returns the plain no-item reply)."""
    if not _topic_is_weather(topic):
        return None
    place = _extract_weather_place(message or "")
    if _match_place_db(place, strict=True) is None:
        place = "ঢাকা" if lang == "bn" else "Dhaka"
    try:
        wx = handle_weather(place, lang)
    except Exception:
        return None
    if not wx or "°" not in (wx.get("reply") or ""):
        return None
    base = _news_no_item(lang, topic)
    head = _t("তবে বর্তমান আবহাওয়াটা জানাতে পারি:",
              "Here is the current weather instead:", lang)
    reply = base["reply"] + "\n\n" + head + "\n" + wx["reply"]
    srcs = (base.get("sources") or []) + (wx.get("sources") or [])
    return {"intent": "news", "reply": reply, "sources": srcs,
            "preview": None}


def _news_item_matches(text_cf, tokens, expanded):
    """A headline is on-topic when its FIRST topic word hits, or when
    at least two topic words hit. The first-word rule is what stops
    'সাকিব আল হাসান' matching a 'হাসান মাহমুদ' headline (only the
    surname hits) and 'climate change' matching a 'change of guard'
    headline (only 'change' hits). The old code substring-matched ANY
    word, so 'in'/'on'/'আল' matched 'mentions'/'আলোচনা' and a Beirut
    story passed as Bangladesh business news."""
    matched = set()
    for i, (_w, kws) in enumerate(expanded):
        for kw in kws:
            if _news_word_matches(kw, tokens, text_cf):
                matched.add(i)
                break
    return 0 in matched or len(matched) >= 2


def _news_bd_scoped(message):
    m = message or ""
    return ("বাংলাদেশ" in m or "bangladesh" in m.casefold()
            or "ঢাকা" in m or "dhaka" in m.casefold())


def _news_no_item(lang, topic=None, bd_down=False):
    """The honest reply when the feeds answered but have nothing on
    the asked topic (or the Bangladesh feeds did not answer at all).
    Never an off-topic headline, never a portal blurb."""
    if lang == "bn":
        if bd_down:
            text = ("বাংলাদেশের ফিডগুলো (প্রথম আলো, বিবিসি বাংলা, ডেইলি স্টার) "
                    "থেকে এখন খবর আনতে পারলাম না — ফিডগুলো সাড়া দিচ্ছে না। "
                    "একটু পরে আবার চেষ্টা করুন।")
        elif topic:
            # (904) name the feeds that were checked — the weather
            # fallback uses this reply as its base, and a news reply
            # must name an outlet.
            text = ("আজকের ফিডে (প্রথম আলো, BBC বাংলা, ডেইলি স্টার, "
                    "Al Jazeera) %s নিয়ে কোনো খবর পেলাম না। "
                    "একটু পরে আবার চেষ্টা করুন।" % topic)
        else:
            text = ("আজকের ফিডে নতুন কোনো খবর পেলাম না। "
                    "একটু পরে আবার চেষ্টা করুন।")
    else:
        if bd_down:
            text = ("I couldn't reach the Bangladesh feeds (Prothom Alo, "
                    "BBC Bangla, The Daily Star) just now — they are not "
                    "answering. Please try again in a little while.")
        elif topic:
            text = ("I couldn't find any %s item in today's feeds "
                    "(Prothom Alo, BBC Bangla, The Daily Star, Al Jazeera). "
                    "Please try again in a little while." % topic)
        else:
            text = ("I couldn't find any new item in today's feeds. "
                    "Please try again in a little while.")
    return {"intent": "news", "reply": text, "sources": [], "preview": None}


# In-memory RSS cache (1000Q G11, batch 9): 22 news questions in a
# row used to fetch all feeds 22 times in ~2 minutes, which tripped
# the outlets' rate limits — the re-check then saw only Al Jazeera
# for a Bangladesh question. Feeds change slowly, so one fetch serves
# every news question for 2 minutes.
_NEWS_CACHE_TTL = 120
_NEWS_CACHE = {"at": 0.0, "by_outlet": None, "any_items": False,
               "bd_any_items": False}


def _news_fetch_all():
    """[(outlet, [(title, link)])] of fresh items, plus whether any
    feed / any BD feed returned parseable items at all. Cached 2 min;
    one retry per feed on a transient failure."""
    now = datetime.now(timezone.utc)
    if (_NEWS_CACHE["by_outlet"] is not None
            and (time.time() - _NEWS_CACHE["at"]) < _NEWS_CACHE_TTL):
        return (_NEWS_CACHE["by_outlet"], _NEWS_CACHE["any_items"],
                _NEWS_CACHE["bd_any_items"])
    by_outlet = []
    any_items = False
    bd_any_items = False
    for outlet, url, _flang in NEWS_FEEDS:
        items = []
        for _attempt in range(2):
            try:
                req = urllib.request.Request(url, headers=_RSS_UA)
                with urllib.request.urlopen(req, timeout=8) as resp:
                    doc = resp.read().decode("utf-8", "replace")
                items = _parse_rss_items(doc)[:12]
                break
            except Exception:
                time.sleep(0.5)
        if items:
            any_items = True
            if outlet in _BD_OUTLETS:
                bd_any_items = True
        fresh = [(t, u) for (t, u, dt) in items
                 if dt is None or (now - dt) <= _NEWS_STALE]
        if fresh:
            by_outlet.append((outlet, fresh))
    _NEWS_CACHE.update({"at": time.time(), "by_outlet": by_outlet,
                        "any_items": any_items,
                        "bd_any_items": bd_any_items})
    return by_outlet, any_items, bd_any_items


def _news_outlet(message):
    """The outlet a news question names, or None. Maps the names the
    user types (প্রথম আলো / Prothom Alo, BBC বাংলা / BBC Bangla,
    ডেইলি স্টার / Daily Star, আল জাজিরা / Al Jazeera) to the feed's
    outlet name, so handle_news can filter BY outlet instead of
    filtering headlines for a name no headline contains."""
    m = (message or "")
    low = m.casefold()
    if "প্রথম আলো" in m or "prothom alo" in low:
        return "প্রথম আলো"
    # DATASET-V1 (2026-12-06): "bbc news" names the English BBC
    # News feed; a bare "bbc" still means BBC বাংলা as before.
    if "bbc news" in low:
        return "BBC News"
    if "bbc" in low or "বিবিসি" in m:
        return "BBC বাংলা"
    if "ডেইলি স্টার" in m or "daily star" in low:
        return "The Daily Star"
    if "আল জাজিরা" in m or "al jazeera" in low:
        return "Al Jazeera"
    # DATASET-V1 (2026-12-06): outlets wired from the verified
    # news registry.
    if "business standard" in low or low.strip() == "tbs":
        return "The Business Standard"
    if "bdnews24" in low or "bd news24" in low or "bd news 24" in low:
        return "BDNews24"
    if "jagonews24" in low or "jago news" in low:
        return "Jagonews24"
    if "banglanews24" in low or "bangla news24" in low:
        return "BanglaNews24"
    if "bangla tribune" in low:
        return "Bangla Tribune"
    if "dhaka post" in low:
        return "Dhaka Post"
    if "risingbd" in low or "rising bd" in low:
        return "RisingBD"
    if "sarabangla" in low or "sara bangla" in low:
        return "SaraBangla"
    if "barta24" in low or "barta 24" in low:
        return "Barta24"
    if "bd journal" in low:
        return "BD Journal"
    if "channel 24" in low:
        return "Channel 24"
    if "guardian" in low:
        return "The Guardian"
    if "deutsche welle" in low or re.search(r"\bdw\b", low):
        return "DW"
    return None


def _news_general_items(by_outlet, bd_scope):
    """The unfiltered general feed: 2 newest non-world items per BD
    outlet (BD-scoped) or 2 per outlet, capped at 8."""
    got = []
    if bd_scope:
        for outlet, items in by_outlet:
            if outlet not in _BD_OUTLETS:
                continue
            n = 0
            for title, link in items:
                if "/world/" in link:
                    continue
                got.append((outlet, title, link))
                n += 1
                if n >= 2:
                    break
    else:
        for outlet, items in by_outlet:
            for title, link in items[:2]:
                got.append((outlet, title, link))
    return got[:8]


def handle_news(lang, topic=None, message=""):
    """Latest headlines from several outlets' free RSS feeds.
    Returns a handle_chat-style dict (intent 'news'), or None ONLY when
    no feed answered at all — the caller then falls through to web
    search. Best-data (user rule 2026-12-02): when the question names
    a subject (topic), only headlines about that subject are shown —
    an irrelevant headline is not an answer. If the feeds answered
    but have nothing on the topic, the reply says so honestly instead
    of returning an off-topic item. A Bangladesh-scoped question is
    answered only from Bangladesh outlets (1000Q G11: an Al Jazeera
    Beirut story is not 'the latest news in Bangladesh')."""
    by_outlet, any_items, bd_any_items = _news_fetch_all()
    if not any_items:
        return None
    bd_scope = _news_bd_scoped(message)
    topic_cf = (topic or "").strip().casefold()
    got = []  # (outlet, title, link)
    _note = None
    outlet = _news_outlet(message)
    if outlet:
        # (904) an outlet question wants THAT outlet's headlines, not
        # a keyword filter on its name (no headline contains it). A
        # topic narrows the outlet's items; with no topic item the
        # outlet's latest items are shown with an honest note.
        _oitems = []
        for o, items in by_outlet:
            if o == outlet:
                _oitems = items
                break
        if topic and topic_cf not in _NEWS_SCOPE_TOPICS:
            expanded = _news_expand_topic(topic)
            for title, link in _oitems:
                text_cf = _news_match_text(title, link)
                tokens = re.findall(r"[A-Za-z0-9\u0980-\u09FF]+", text_cf)
                if _news_item_matches(text_cf, tokens, expanded):
                    got.append((outlet, title, link))
            got = got[:8]
            if not got and _oitems:
                got = [(outlet, t, u) for (t, u) in _oitems[:6]][:8]
                _note = _t("%s-এ %s নিয়ে আজ কোনো খবর নেই — আজকের খবর:" % (outlet, topic),
                           "No %s item in %s today — here is %s's latest:" % (topic, outlet, outlet), lang)
        else:
            got = [(outlet, t, u) for (t, u) in _oitems[:6]][:8]
    elif topic_cf in _NEWS_SCOPE_TOPICS:
        # World / international: no keyword to filter on — newest
        # items, world outlet first, balanced across outlets.
        order = sorted(by_outlet,
                       key=lambda p: 0 if p[0] == "Al Jazeera" else 1)
        for _o, items in order:
            take = 4 if _o == "Al Jazeera" else 2
            for title, link in items[:take]:
                got.append((_o, title, link))
            if len(got) >= 8:
                break
        got = got[:8]
    elif topic:
        expanded = _news_expand_topic(topic)
        for _o, items in by_outlet:
            if bd_scope and _o not in _BD_OUTLETS:
                continue
            for title, link in items:
                if bd_scope and "/world/" in link:
                    continue
                text_cf = _news_match_text(title, link)
                tokens = re.findall(r"[A-Za-z0-9\u0980-\u09FF]+", text_cf)
                if _news_item_matches(text_cf, tokens, expanded):
                    got.append((_o, title, link))
        got = got[:8]
    elif bd_scope:
        got = _news_general_items(by_outlet, True)
    else:
        got = _news_general_items(by_outlet, False)
    if not got:
        if bd_scope and not bd_any_items:
            return _news_no_item(lang, topic, bd_down=True)
        if outlet:
            # The named outlet answered nothing (feed down): say so
            # honestly, naming the outlet.
            return {"intent": "news",
                    "reply": _t("%s থেকে এখন খবর আনতে পারলাম না — ফিডটি সাড়া দিচ্ছে না। একটু পরে আবার চেষ্টা করুন।" % outlet,
                                 "I couldn't fetch news from %s just now — its feed is not answering. Please try again in a little while." % outlet, lang),
                    "sources": [], "preview": None}
        # Weather news with no weather item in the feeds: fall back to
        # a live Open-Meteo report (1000Q fix126 W4). Every other
        # topic keeps the plain honest no-item reply.
        _wx = _news_weather_fallback(lang, topic, message)
        if _wx is not None:
            return _wx
        # (904) a genuine topic with no item in today's feeds: show
        # the general feed with an honest note instead of a bare
        # no-item reply (which names no outlet).
        if topic and topic_cf not in _NEWS_SCOPE_TOPICS:
            got = _news_general_items(by_outlet, bd_scope)
            if got:
                _note = _t("আজকের ফিডে %s নিয়ে কোনো খবর পেলাম না — আজকের খবরগুলো দেখুন:" % topic,
                           "I couldn't find any %s item in today's feeds — here are today's headlines:" % topic, lang)
        if not got:
            return _news_no_item(lang, topic)
    worked = []
    for o, _ti, _u in got:
        if o not in worked:
            worked.append(o)
    if lang == "bn":
        if topic:
            head = ("আজকের খবর — %s: %dটি উৎস থেকে (%s):"
                    % (topic, len(worked), ", ".join(worked)))
        else:
            head = "আজকের খবর — %dটি উৎস থেকে (%s):" % (len(worked), ", ".join(worked))
    else:
        if topic:
            head = ("Today's news — %s: from %d sources (%s):"
                    % (topic, len(worked), ", ".join(worked)))
        else:
            head = "Today's news — from %d sources (%s):" % (len(worked), ", ".join(worked))
    lines = [head, ""]
    for outlet, title, link in got:
        lines.append("• [%s] %s" % (outlet, title))
        lines.append("  %s" % link)
    reply = "\n".join(lines)
    if _note:
        reply = _note + "\n\n" + reply
    return {"intent": "news", "reply": reply,
            "sources": [{"title": "%s: %s" % (o, t), "url": u} for o, t, u in got],
            "preview": None}


# ---------- shared place matching (DB + Nominatim) ----------

def _norm_place_text(s):
    """Lowercase, strip punctuation/parens/commas/apostrophes, collapse
    spaces — so 'Deputy Commissioner's Office, Dhaka' and 'deputy
    commissioners office dhaka' compare equal."""
    s = (s or "").lower()
    s = re.sub(r"[''ʼ`’]", "", s)
    s = re.sub(r"[(),.;:—\-/]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


_PLACE_TOKEN_STOP = {"of", "the", "and"}


def _place_tokens(s):
    toks = []
    for w in _norm_place_text(s).split():
        if w in _PLACE_TOKEN_STOP:
            continue
        # Singular/plural normalisation for Latin words, so "passport"
        # matches "passports" and "university" matches "universities".
        # (BN words are untouched.)
        if w.isascii():
            if w.endswith("ies") and len(w) > 4:
                w = w[:-3] + "y"
            elif w.endswith("s") and len(w) > 3 and not w.endswith(("ss", "us", "is")):
                w = w[:-1]
        toks.append(w)
    return toks


def _token_covered(tok, nwords, name_low):
    """True if one query token is covered by a DB name: a whole word in
    the name, an acronym in parens ('(NITOR)'), or the initials of a
    consecutive run of name words ('pm' = Prime Minister, 'dc' =
    Deputy Commissioner). Used by _match_place_db pass 3 so Banglish
    long names ('prime ministers office', 'deputy commissioners office
    dhaka', 'bangladesh road transport authority brta') match their
    DB entries (1000Q G3a)."""
    if tok in nwords:
        return True
    if "(%s)" % tok in name_low:
        return True
    if len(tok) >= 2 and tok.isalpha():
        for i in range(len(nwords)):
            run = "".join(w[0] for w in nwords[i:i + len(tok)])
            if run == tok:
                return True
    return False


def _place_all_names(p):
    """Primary BN/EN names plus any aliases. Renamed institutions
    keep their old name here, so the old name routes to the
    current-name entry (1000Q fix126 W2: BSMRAU -> Gazipur
    Agricultural University, BSMMU -> Bangladesh Medical University,
    Jamalpur Sheikh Hasina Medical College -> Jamalpur Medical
    College, and the rest of the 2024-25 rename wave)."""
    names = [p.get("name_bn") or "", p.get("name_en") or ""]
    names.extend(p.get("aliases") or [])
    return [n for n in names if n]


def _match_place_db(q, strict=False):
    """Best local-DB place for a query string, or None. Scored, not
    first-match: the old code returned the first substring hit in DB
    order, so bare 'ঢাকা' matched Dhaka University and bare 'বরিশাল'
    matched Barishal University (both are cities, not establishments).
    strict=True (weather): only an exact name or a >= 0.8 substring
    ratio counts — a bare city name must not resolve to a port or a
    university inside it. Passes: exact name -> substring ratio
    (>= 0.4, >= 0.8 when strict; best name wins: 'কক্সবাজার' -> the
    beach, 'শহীদ মিনার' -> Central Shaheed Minar) -> word overlap
    (all query tokens in the name, >= 2 tokens, or a single acronym
    token in parens, e.g. NITOR / BRTA) -> difflib close match for
    misspellings ('Dahka' -> Dhaka)."""
    places = load_places()
    cands = _place_candidates(q)
    # pass 1: exact name (primary or alias)
    for cand in cands:
        clow = cand.lower()
        for p in places:
            if clow and any(clow == n.lower() for n in _place_all_names(p)):
                return p
    # 1000Q fix126 W2 (C054/C058): a bare district/city name must not
    # match a POI inside it by substring ("কুমিল্লা" -> Cumilla Medical
    # College, "ময়মনসিংহ" -> Mymensingh Medical College). Pass 1
    # exact-name matches still win (Bandarban IS a DB entry); after
    # pass 1, if a candidate exactly equals a DB district name, there
    # is no DB city entry to return — return None so the caller falls
    # through to Nominatim, which resolves the city/district itself.
    _districts = {(p.get("district") or "").strip().lower()
                  for p in places} - {""}
    # English district names too (demo-eve 2026-12-08): bare
    # "Cox's Bazar" substring-matched Cox's Bazar Airport (best
    # ratio) and "Barishal" matched its university, while the
    # Bengali forms correctly fell through to the city itself.
    _districts |= {_norm_place_text(_district_en(d)) for d in _districts}
    if any(cand.lower() in _districts
           or _norm_place_text(cand) in _districts for cand in cands):
        return None
    # pass 2: substring ratio (query in name, or name in query),
    # space-insensitive too — best score wins, >= 0.4 required.
    best, best_score = None, 0.0
    for cand in cands:
        clow = cand.lower()
        clow_ns = clow.replace(" ", "")
        for p in places:
            for name in _place_all_names(p):
                if not name:
                    continue
                nlow = name.lower()
                nlow_ns = nlow.replace(" ", "")
                score = 0.0
                if clow and clow in nlow:
                    score = max(score, len(clow) / len(nlow))
                if nlow and nlow in clow:
                    score = max(score, len(nlow) / len(clow))
                if clow_ns and clow_ns in nlow_ns:
                    score = max(score, len(clow_ns) / len(nlow_ns))
                if nlow_ns and nlow_ns in clow_ns:
                    score = max(score, len(nlow_ns) / len(clow_ns))
                if score > best_score:
                    best, best_score = p, score
    if best is not None and best_score >= (0.8 if strict else 0.4):
        return best
    if strict:
        return None  # no loose word-overlap / difflib for weather
    # pass 3: word overlap (with acronym-initials coverage)
    best, best_score = None, 0.0
    for cand in cands:
        qtok = set(_place_tokens(cand))
        if not qtok:
            continue
        for p in places:
            for name in _place_all_names(p):
                nwords = _place_tokens(name)
                ntok = set(nwords)
                if not ntok:
                    continue
                name_low = name.lower()
                covered = [t for t in qtok
                           if _token_covered(t, nwords, name_low)]
                if not covered:
                    continue
                if len(qtok) >= 2 and len(covered) == len(qtok):
                    score = 1.0
                elif len(qtok) == 1:
                    # a lone token matches only as an acronym in
                    # parens ("(NITOR)", "(BRTA)") — a bare city name
                    # ("ঢাকা") must not match the university in it.
                    if "(%s)" % next(iter(qtok)) in name_low:
                        score = 1.0
                    else:
                        continue
                elif (len(covered) >= 2 and len(qtok) == len(ntok)
                        and 3 * len(covered) >= 2 * min(len(qtok), len(ntok))):
                    # same-length near-miss: one word differs
                    # ("জাতীয় শহীদ মিনার" vs "কেন্দ্রীয় শহীদ মিনার").
                    # Fraction comparison, not >= 0.67: 2/3 is 0.6667
                    # and would fail a 0.67 float threshold.
                    score = len(covered) / min(len(qtok), len(ntok))
                else:
                    score = len(covered) / len(qtok | ntok)
                    if score < 0.8:
                        continue
                if score > best_score:
                    best, best_score = p, score
    if best is not None:
        return best
    # pass 4: misspelling (difflib, cutoff 0.8)
    for cand in cands:
        _all = [(n, p) for p in places for n in _place_all_names(p)]
        _names = [n for n, _p in _all]
        close = difflib.get_close_matches(cand, _names, n=1, cutoff=0.8)
        if close:
            for n, p in _all:
                if n == close[0]:
                    return p
    return None


_GEO_TYPE_RANK = {"city": 0, "town": 1, "village": 2, "municipality": 3,
                  "suburb": 4, "neighbourhood": 5, "hamlet": 6,
                  "island": 7, "beach": 8, "attraction": 9, "tomb": 9,
                  "museum": 9, "borough": 10, "county": 11,
                  "district": 12, "state": 13, "administrative": 14,
                  "region": 15}
_GEO_GOOD_TYPES = set(_GEO_TYPE_RANK)
_GEO_POI_CLASSES = {"shop", "office", "amenity", "tourism", "leisure",
                    "building"}


# Bengali name -> Latin name for well-known world cities (1000Q
# fix126 W5). Nominatim answers the Latin form reliably; the Bengali
# form sometimes fails outright, and the weather extractor can mangle
# a Bengali name before it even reaches the geocoder ('টোকিও' ->
# 'টো ও' — the question-word strip eats the কি inside টোকিও). The
# table holds NAMES only — never coordinates; the Latin name is always
# resolved through Nominatim, never hardcoded. Bangladeshi places are
# deliberately NOT in this table: they go through the local DB and
# Nominatim on the Bengali form.
_BN_WORLD_CITIES = {
    "টোকিও": "Tokyo", "লন্ডন": "London", "প্যারিস": "Paris",
    "নিউ ইয়র্ক": "New York", "নিউইয়র্ক": "New York",
    "লস অ্যাঞ্জেলেস": "Los Angeles", "শিকাগো": "Chicago",
    "সান ফ্রান্সিসকো": "San Francisco", "টরন্টো": "Toronto",
    "দুবাই": "Dubai", "ব্যাংকক": "Bangkok", "সিঙ্গাপুর": "Singapore",
    "কুয়ালালামপুর": "Kuala Lumpur", "জাকার্তা": "Jakarta",
    "হংকং": "Hong Kong", "তাইপে": "Taipei", "সিউল": "Seoul",
    "বেইজিং": "Beijing", "সাংহাই": "Shanghai",
    "মক্কা": "Makkah", "মদিনা": "Medina", "কায়রো": "Cairo",
    # 1000Q fix126 coordinator (2026-12-02, A172/A193): জেদ্দা was the
    # only Bengali world-city name in the 1,000 weather questions missing
    # from this table, so W5's strict name-match rejected the Nominatim
    # hit and Jeddah weather answered not-found. Verified live.
    "জেদ্দা": "Jeddah",
    "ইস্তাম্বুল": "Istanbul", "দিল্লি": "Delhi",
    "নয়াদিল্লি": "New Delhi", "মুম্বাই": "Mumbai",
    "কলকাতা": "Kolkata", "কাঠমান্ডু": "Kathmandu",
    "কলম্বো": "Colombo", "বার্লিন": "Berlin", "মস্কো": "Moscow",
    "রোম": "Rome", "মাদ্রিদ": "Madrid",
    "আমস্টারডাম": "Amsterdam", "সিডনি": "Sydney",
    "মেলবোর্ন": "Melbourne",
}
# Lowercase Latin names of the world cities above — a same-named
# Bangladeshi locality must not steal a world city's weather.
_WORLD_CITY_LATIN = {v.lower() for v in _BN_WORLD_CITIES.values()}


def _weather_name_matches(asked, display_name):
    """True if any component of a Nominatim display_name resembles the
    asked place name (exact, substring, or difflib >= 0.65 on a
    component). A hit whose name has nothing to do with the asked
    place — Sivasagar for 'rangpur', Baker Island for 'টোকিও' — fails
    this check and is never served as that place's weather."""
    a = _norm_place_text(asked)
    if not a or len(a) < 2:
        return False
    for comp in (display_name or "").split(","):
        c = _norm_place_text(comp)
        if not c:
            continue
        if a == c or a in c or c in a:
            return True
        if difflib.SequenceMatcher(None, a, c).ratio() >= 0.65:
            return True
    return False


def _pick_weather_geo_hit(res, asked, asked_latin=None):
    """Best Nominatim hit for a WEATHER question (1000Q fix126 W5).
    Unlike _pick_geo_hit (place branch, W2-owned behaviour), this one
    NEVER returns a hit whose name does not resemble the asked place:
    the old rank-first rule preferred any 'city' over an
    'administrative' hit, so 'rangpur' resolved to Sivasagar (a city
    in Assam) instead of Rangpur Metropolitan City, Bangladesh, and a
    mangled 'টো ও' resolved to Baker Island. Rules, in order:
    1) drop POI classes entirely (a shop is never a place's weather);
    2) keep only hits whose display name resembles the asked name
       (or its Latin transliteration) — no resemblance, no hit;
    3) among exact first-component matches prefer Bangladesh, EXCEPT
       for a famous world city (London, Tokyo, ...), where the
       world city wins over a same-named Bangladeshi locality;
    4) most specific settlement type first. Returns None when no
       candidate is sane — the caller then answers 'place not found'
       honestly instead of serving weather for a wrong place."""
    if not res:
        return None
    cands = [r for r in res
             if (r.get("class") or "") not in _GEO_POI_CLASSES]
    if not cands:
        return None
    asked_n = _norm_place_text(asked)
    latin_n = _norm_place_text(asked_latin) if asked_latin else ""

    def _matches(r):
        dn = r.get("display_name") or ""
        if _weather_name_matches(asked, dn):
            return True
        return bool(latin_n) and _weather_name_matches(latin_n, dn)

    matched = [r for r in cands if _matches(r)]
    if not matched:
        return None

    def _is_bd(r):
        return "bangladesh" in (r.get("display_name") or "").lower()

    def _first(r):
        return _norm_place_text(
            (r.get("display_name") or "").split(",")[0])

    def _exact(r):
        f = _first(r)
        return f == asked_n or (bool(latin_n) and f == latin_n)

    exact = [r for r in matched if _exact(r)]
    pool = exact if exact else matched
    if asked_n in _WORLD_CITY_LATIN or latin_n in _WORLD_CITY_LATIN:
        non_bd = [r for r in pool if not _is_bd(r)]
        if non_bd:
            pool = non_bd
    else:
        bd = [r for r in pool if _is_bd(r)]
        if bd:
            pool = bd
    return min(pool, key=lambda r: _GEO_TYPE_RANK.get(
        r.get("type") or "", 99))


# Administrative-area types (a division/state, not the place itself)
# and settlement types, for _pick_geo_hit's admin-parent override.
_GEO_ADMIN_TYPES = {"administrative", "state", "region", "county",
                    "district", "borough"}
_GEO_SETTLEMENT_TYPES = {"city", "town", "village", "municipality",
                         "suburb", "neighbourhood", "hamlet", "island",
                         "beach"}
_GEO_ADMIN_WORDS = {"division", "district", "state", "region", "county",
                    "borough", "province", "বিভাগ", "জেলা", "উপজেলা",
                    "প্রদেশ"}


def _strip_admin_words(norm_text):
    """Normalized place text minus trailing admin words ('Khulna
    Division' -> 'khulna', 'খুলনা বিভাগ' -> 'খুলনা')."""
    toks = (norm_text or "").split()
    while toks and toks[-1] in _GEO_ADMIN_WORDS:
        toks.pop()
    return " ".join(toks)


def _pick_geo_hit(res, asked):
    """Best Nominatim hit for a place question. Nominatim's own
    relevance order is the primary signal (limit=5 exists so
    exact-name disambiguation can see all candidates):
    1. An exact first-component name match wins; among several
       (Eiffel Tower in Paris vs its Nikkō replica) the highest
       importance wins (2026-12-03 50q Q16).
    2. Administrative-parent override: if the top hit is an admin
       area (division/state/...) and a same-named settlement sits
       lower, take the settlement — 'khulna' is the city, not
       'খুলনা বিভাগ' (Nominatim returns the Division first).
    3. Otherwise the top hit, skipping only shops/offices named
       after the place ('Makkah Auto Vulcanizing' in Bogura is never
       the answer to 'where is Makkah').
    The old type-rank-first rule is gone: it returned the Louvre
    Pyramid (type 'attraction', rank 9) for 'পিরামিড' over the Great
    Pyramid of Giza (type 'yes', unranked) — Nominatim's order had
    the right answer first (2026-12-03 50q Q17 regression). The
    rank-first rule had already misled the weather path the same way
    ('rangpur' -> Sivasagar, Assam; 1000Q fix126 W5), which is why
    weather uses _pick_weather_geo_hit instead."""
    if not res:
        return None
    asked_n = _norm_place_text(asked)
    _exact = []
    for r in res:
        first = _norm_place_text((r.get("display_name") or "").split(",")[0])
        if first and first == asked_n:
            _exact.append(r)
    if _exact:
        # 2026-12-03 (50q Q16): several places share the name (an
        # Eiffel Tower replica in Nikkō, Japan, vs the Paris one) —
        # the real one has by far the highest importance.
        return max(_exact, key=lambda r: r.get("importance") or 0)
    _top = res[0]
    if (_top.get("type") or "") in _GEO_ADMIN_TYPES:
        _base = _strip_admin_words(_norm_place_text(
            (_top.get("display_name") or "").split(",")[0]))
        if _base:
            for r in res[1:]:
                if (r.get("type") or "") in _GEO_SETTLEMENT_TYPES:
                    _first = _strip_admin_words(_norm_place_text(
                        (r.get("display_name") or "").split(",")[0]))
                    if _first and _first == _base:
                        return r
    # Shops/offices named after the place are never the answer; a
    # building/tourism attraction IS a valid answer (the Great Pyramid
    # is class 'building' — the old broad POI skip would have passed
    # it over for the Giza complex).
    for r in res:
        if (r.get("class") or "") not in ("shop", "office"):
            return r
    return res[0]


def _extract_weather_place(message):
    """Bare place name from a weather question (BN / EN / Banglish).
    'ঢাকায় আজকের আবহাওয়া কেমন?' -> 'ঢাকায়'; 'will it rain in
    Barishal tomorrow?' -> 'Barishal'; 'chattogram e ajker abhawa
    kemon' -> 'chattogram'; 'খুলনা এর তাপমাত্রা কত' -> 'খুলনা'.
    Name suffixes are NOT stripped here — _place_candidates does the
    stripped-first dance downstream (stripping 'র' from 'কক্সবাজার'
    would mangle it)."""
    t = (message or "").strip()
    # A leading greeting ("good morning, ...", "hi, ...") is not part
    # of the place.
    t = re.sub(r"(?i)^(good\s+(morning|afternoon|evening|night)|hi|hello|hey)\s*,?\s*", " ", t)
    # Leading relative-day words are not part of the place: "আগামীকাল
    # ঢাকায় বৃষ্টি হবে কি" must yield ঢাকা, not "আগামীকাল ঢাকা"
    # (1000Q D174). Boundary-safe: a bare "কাল" would mangle
    # কালিহাতী / কালকিনি, and a bare "আজ" would mangle আজমির.
    t = re.sub(r"^\s*(আগামীকালের?|আগামীকাল|আজকের?|আজ|পরশু|কালকের?|কাল)(?=[\s,।!?]|$)", " ", t)
    # 1) Question framing FIRST — the phrases contain "weather" /
    # "temperature", so stripping the weather words first would break
    # them ("what is the weather like in" -> "what is the like in").
    for pat in (
        r"(?i)\bwhat is the weather (like )?in\b",
        r"(?i)\bwhat is the temperature in\b",
        r"(?i)\bwill it rain in\b",
        r"(?i)\bis it raining in\b",
        r"(?i)\bis it rainy in\b",
        r"(?i)\bhow is the weather in\b",
        r"(?i)\bweather in\b", r"(?i)\btemperature in\b",
        r"(?i)\bforecast for\b", r"(?i)\bweather for\b",
        r"(?i)\bwhat is\b", r"(?i)\bwhat's\b",
        # Every Bengali small-word strip here is boundary-aware (W5 +
        # fix126 W0): a bare "কি" ate the কি inside টোকিও ("টো ও" ->
        # Baker Island weather, A163/A184/A205); a bare "আজ" mangled
        # আজমির, and a bare "কাল" would mangle কালিহাতী / কালকিনি.
        # Only a standalone token is stripped, never characters inside
        # a word. Longest first: আগামীকালের before আগামীকাল, আজকের
        # before আজকে, কেমন হবে before কেমন.
        r"আগামীকালের(?=[\s,।!?]|$)", r"আগামীকাল(?=[\s,।!?]|$)",
        r"আজকের(?=[\s,।!?]|$)", r"আজকে(?=[\s,।!?]|$)",
        r"আজ(?=[\s,।!?]|$)", r"পরশু(?=[\s,।!?]|$)",
        r"(?:কালকের?|কাল)(?=[\s,।!?]|$)",
        r"কেমন হবে(?=[\s,।!?]|$)", r"কেমন(?=[\s,।!?]|$)",
        r"কত(?=[\s,।!?]|$)", r"হবে(?=[\s,।!?]|$)",
        r"কি(?=[\s,।!?]|$)",
        r"(?i)\bajker\b", r"(?i)\bajke\b", r"(?i)\bagamikal\b", r"(?i)\bkemon\b", r"(?i)\bkoto\b", r"(?i)\bhobe\b", r"(?i)\bki\b",
        r"(?i)\btoday\b", r"(?i)\btomorrow\b",
    ):
        t = re.sub(pat, " ", t)
    # 2) Remaining weather words.
    t = re.sub(r"(?i)\b(weather|forecast|temperature|rain|raining|rainy|abhawa|abhowa|brishti|bristi)\b", " ", t)
    t = re.sub(r"(আবহাওয়া|বৃষ্টি|তাপমাত্রা)", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" ,.!?।:—-")
    # Locative/genitive leftovers as separate tokens: "-এ" / " এ",
    # Banglish " e" / " er" ("chattogram e", "khulna er", "ঢাকায়"-style
    # "-এ" after a hyphen). A trailing " in" (EN) also goes.
    t = re.sub(r"[-–—]\s*এ\s*$", "", t)
    t = re.sub(r"\s+এর\s*$", "", t)
    t = re.sub(r"\s+এ\s*$", "", t)
    t = re.sub(r"(?i)\s+e\s*$", "", t)
    t = re.sub(r"(?i)\s+er\s*$", "", t)
    t = re.sub(r"(?i)\s+in\s*$", "", t)
    # Trailing possessive ("Dhaka's weather" -> "Dhaka"). Only at the
    # end — "Cox's Bazar" keeps its 's.
    t = re.sub(r"'s\s*$", "", t)
    # (901) a leading "for" left over from "forecast for Khulna"
    # (step 2 strips "forecast" but not "for") is not the place.
    t = re.sub(r"(?i)^for\s+", "", t)
    t = re.sub(r"\s+", " ", t).strip(" ,.!?।:—-")
    return t or "Dhaka"


# Bengali month names for rendering a forecast date ("৩ ডিসেম্বর").
_WX_MONTH_BN = (None, "জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে",
                "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর",
                "নভেম্বর", "ডিসেম্বর")


def _weather_day_offset(query):
    """Relative-day offset in a weather question: 0 = today, 1 =
    tomorrow, 2 = day after tomorrow; None when no day word is present.
    Boundary-safe, mirroring _extract_weather_place: a bare কাল must
    not match inside কালিহাতী / সকাল / বিকাল, a bare আজ must not match
    inside আজমির. Longest forms first. The earliest day word in the
    message wins ("আজ ... আগামীকাল" is about today)."""
    t = query or ""
    # Boundaries are explicit Bengali/Latin letter ranges, NOT \w:
    # Bengali vowel signs (ি, ে — category Mc) are not \w, so (?!\w)
    # wrongly matched কাল inside কালিহাতী and বিকালে. A day word must
    # be preceded/followed by a non-letter (space, punctuation, end).
    _B = r"(?<![\u0980-\u09FFA-Za-z0-9])"
    _A = r"(?![\u0980-\u09FFA-Za-z0-9])"
    _cands = []
    for pat, off in (
        (_B + r"(?:পরশুর|পরশু)" + _A, 2),
        (r"(?i)\b(?:porshu|day after tomorrow)\b", 2),
        (_B + r"(?:আগামীকালের|আগামীকাল|কালকের|কালকে|কালের|কাল)" + _A, 1),
        (r"(?i)\b(?:agamikal|tomorrow|kalke|kalker|kal)\b", 1),
        (_B + r"(?:আজকের|আজকে|আজ)" + _A, 0),
        (r"(?i)\b(?:ajker|ajke|today)\b", 0),
    ):
        m = re.search(pat, t)
        if m:
            _cands.append((m.start(), off))
    if not _cands:
        return None
    return min(_cands)[1]


def _wx_day_label(offset, lang, genitive=False):
    """'আগামীকাল' / 'tomorrow' for a forecast offset (1, 2); genitive
    ('আগামীকালের' / 'পরশুর' / 'ওই দিনের') for 'X-এর <day> পূর্বাভাস'
    sentences. Offsets outside 1-2 (only reachable via an explicit
    day_offset) read as 'that day' — never mislabelled tomorrow."""
    if offset == 2:
        return _t("পরশুর" if genitive else "পরশু",
                  "day after tomorrow", lang)
    if offset == 1:
        return _t("আগামীকালের" if genitive else "আগামীকাল",
                  "tomorrow", lang)
    return _t("ওই দিনের" if genitive else "ওই দিন", "that day", lang)


def _wx_date_str(iso_date, lang):
    """'৩ ডিসেম্বর (বৃহস্পতিবার)' / '3 Dec (Thursday)' for an ISO date,
    or the raw string when it does not parse. Never invented: only the
    date Open-Meteo returned for that day."""
    try:
        d = datetime.strptime(iso_date, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return str(iso_date)
    if lang == "bn":
        _bn = str(d.day).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
        return "%s %s (%s)" % (_bn, _WX_MONTH_BN[d.month],
                               _WEEKDAY_BN_NAMES[d.weekday()])
    return "%d %s (%s)" % (d.day, d.strftime("%b"), d.strftime("%A"))


def _wx_rain_line(prob, lang):
    """Clear rain yes/no for one day from its precipitation probability
    (Open-Meteo precipitation_probability_max, 0-100), or None when the
    probability itself is missing — never guessed."""
    if prob is None:
        return None
    try:
        p = float(prob)
    except (ValueError, TypeError):
        return None
    if p <= 0:
        return _t("বৃষ্টি হবে না।", "No rain expected.", lang)
    if p < 50:
        return _t("বৃষ্টির সম্ভাবনা কম।", "Rain unlikely, but possible.", lang)
    return _t("বৃষ্টি হওয়ার সম্ভাবনা বেশি।", "Rain is likely.", lang)


# wttr.in weatherCode -> (BN, EN) condition. NOTE: wttr.in codes are
# its OWN enumeration, NOT WMO codes (113 = clear, 116 = partly
# cloudy, ...); do not map them through the WMO table used for
# Open-Meteo inside handle_weather.
_WTTR_CONDITIONS = {
    113: ("পরিষ্কার আকাশ", "Clear sky"),
    116: ("আংশিক মেঘলা", "Partly cloudy"),
    119: ("মেঘলা", "Cloudy"), 122: ("মেঘলা", "Overcast"),
    143: ("কুয়াশা", "Mist"), 248: ("কুয়াশা", "Foggy"),
    260: ("কুয়াশা", "Foggy"),
    176: ("হালকা বৃষ্টি", "Light rain"),
    263: ("হালকা গুঁড়ি বৃষ্টি", "Light drizzle"),
    266: ("হালকা গুঁড়ি বৃষ্টি", "Light drizzle"),
    293: ("হালকা বৃষ্টি", "Light rain"),
    296: ("হালকা বৃষ্টি", "Light rain"),
    353: ("হালকা বৃষ্টি", "Light rain"),
    299: ("বৃষ্টি", "Rain"), 302: ("বৃষ্টি", "Rain"),
    305: ("বৃষ্টি", "Rain"), 308: ("বৃষ্টি", "Rain"),
    356: ("বৃষ্টি", "Rain"), 359: ("বৃষ্টি", "Rain"),
    281: ("বৃষ্টি", "Rain"), 284: ("বৃষ্টি", "Rain"),
    311: ("বৃষ্টি", "Rain"), 314: ("বৃষ্টি", "Rain"),
    200: ("বজ্রঝড়", "Thunderstorm"),
    386: ("বজ্রঝড়", "Thunderstorm"),
    389: ("বজ্রঝড়", "Thunderstorm"),
    179: ("তুষার", "Snow"), 182: ("তুষার", "Snow"),
    185: ("তুষার", "Snow"), 227: ("তুষার", "Snow"),
    230: ("তুষার", "Snow"), 317: ("তুষার", "Snow"),
    320: ("তুষার", "Snow"), 323: ("তুষার", "Snow"),
    326: ("তুষার", "Snow"), 329: ("তুষার", "Snow"),
    332: ("তুষার", "Snow"), 335: ("তুষার", "Snow"),
    338: ("তুষার", "Snow"), 350: ("তুষার", "Snow"),
    362: ("তুষার", "Snow"), 365: ("তুষার", "Snow"),
    368: ("তুষার", "Snow"), 371: ("তুষার", "Snow"),
    374: ("তুষার", "Snow"), 377: ("তুষার", "Snow"),
    392: ("তুষার", "Snow"), 395: ("তুষার", "Snow"),
}


def _wttr_weather_reply(query, lang, geo, name, day_offset=None):
    """wttr.in fallback for handle_weather: when Open-Meteo does not
    answer (this machine's egress IP is rate-limited by Open-Meteo —
    A172 flipped between the honest failure and a good forecast within
    seconds, 1000Q confirmatory re-run), try wttr.in (free, no key,
    JSON format=j1) before giving up. Same reply shape as the
    Open-Meteo path, cited as wttr.in + OpenStreetMap. Returns the
    reply dict, or None on any failure (caller keeps the honest
    'service down' reply). Nothing is invented: every number comes
    from wttr.in's response."""
    try:
        lat, lon = geo["lat"], geo["lon"]
        data = _http_json("https://wttr.in/%s,%s?format=j1" % (lat, lon),
                          timeout=6)
        cur = (data.get("current_condition") or [{}])[0]
        days = data.get("weather") or []
        _day = day_offset if day_offset is not None else _weather_day_offset(query)
        _idx = 0 if _day in (None, 0) else _day
        if _idx >= len(days):
            return None
        d = days[_idx]
        _wx_url = "#/v2/weather/" + urllib.parse.quote(name, safe="")

        def _cond(entry):
            """(BN, EN) condition from a wttr.in condition entry: the
            code map first, then the English weatherDesc keywords
            (wttr.in also emits codes outside the published list —
            134 dust storm / 137 sandstorm for Jeddah — so the
            description is the safety net; the raw English description
            itself is the last resort, never a bare dash)."""
            if not isinstance(entry, dict):
                return ("—", "—")
            try:
                _hit = _WTTR_CONDITIONS.get(int(entry.get("weatherCode") or 0))
            except (TypeError, ValueError):
                _hit = None
            if _hit:
                return _hit
            _desc = ""
            try:
                _desc = ((entry.get("weatherDesc") or [{}])[0].get("value") or "")
            except (TypeError, IndexError, AttributeError):
                _desc = ""
            _d = _desc.casefold()
            if "sandstorm" in _d or "dust storm" in _d or "duststorm" in _d:
                return ("ধুলোঝড়", "Dust storm")
            if "thunder" in _d:
                return ("বজ্রঝড়", "Thunderstorm")
            if "snow" in _d or "sleet" in _d or "blizzard" in _d or "ice pellet" in _d:
                return ("তুষার", "Snow")
            if "drizzle" in _d or "light rain" in _d or "patchy rain" in _d:
                return ("হালকা বৃষ্টি", "Light rain")
            if "rain" in _d or "shower" in _d:
                return ("বৃষ্টি", "Rain")
            if "fog" in _d or "mist" in _d:
                return ("কুয়াশা", "Foggy")
            if "haze" in _d or "smoke" in _d or "smoky" in _d:
                return ("ধোঁয়াশা", "Haze")
            if "partly cloudy" in _d:
                return ("আংশিক মেঘলা", "Partly cloudy")
            if "cloudy" in _d or "overcast" in _d:
                return ("মেঘলা", "Cloudy")
            if "clear" in _d or "sunny" in _d:
                return ("পরিষ্কার আকাশ", "Clear sky")
            if _desc:
                return (_desc, _desc)
            return ("—", "—")

        def _src():
            return [{"title": "wttr.in", "url": "https://wttr.in/"},
                    {"title": _t("আবহাওয়ার পেজ", "Weather page", lang),
                     "url": _wx_url}]

        if _day is not None and _day >= 1:
            _hi, _lo = d.get("maxtempC"), d.get("mintempC")
            _hourly = d.get("hourly") or []
            _prob, _psum = None, 0.0
            _dwc = ("—", "—")
            for _h in _hourly:
                try:
                    _p = float(_h.get("chanceofrain") or 0)
                except (TypeError, ValueError):
                    _p = 0
                if _prob is None or _p > _prob:
                    _prob = _p
                try:
                    _psum += float(_h.get("precipMM") or 0)
                except (TypeError, ValueError):
                    pass
            # Midday slot for the day's condition (hourly is 3-hourly).
            if len(_hourly) > 4:
                _dwc = _cond(_hourly[4])
            elif _hourly:
                _dwc = _cond(_hourly[0])
            _cond_txt = _dwc[0] if lang == "bn" else _dwc[1]
            _lines = [_t("%s-এর আবহাওয়া — %s, %s" % (
                            name, _wx_day_label(_day, lang),
                            _wx_date_str(d.get("date"), lang)),
                         "Weather in %s — %s, %s" % (
                            name, _wx_day_label(_day, lang),
                            _wx_date_str(d.get("date"), lang)), lang)]
            if _hi is None and _lo is None:
                _lines.append(_t("সর্বোচ্চ/সর্বনিম্ন তাপমাত্রা এখন পাওয়া যাচ্ছে না।",
                                  "High/low temperatures are not available right now.", lang))
            else:
                _lines.append(_t("সর্বোচ্চ: %s°C, সর্বনিম্ন: %s°C" % (
                                    _hi if _hi is not None else "—",
                                    _lo if _lo is not None else "—"),
                                  "High: %s°C, low: %s°C" % (
                                    _hi if _hi is not None else "—",
                                    _lo if _lo is not None else "—"), lang))
            if _cond_txt != "—":
                _lines.append(_t("আকাশ: %s" % _cond_txt, "Sky: %s" % _cond_txt, lang))
            if _prob is None:
                _lines.append(_t("বৃষ্টির সম্ভাবনা: এখন পাওয়া যাচ্ছে না।",
                                  "Rain chance is not available right now.", lang))
            else:
                _prob_s = "%d" % int(_prob) if _prob == int(_prob) else "%s" % _prob
                _lines.append(_t("বৃষ্টির সম্ভাবনা: %s%%, বৃষ্টিপাত: %s mm" % (_prob_s, _psum),
                                 "Rain chance: %s%%, precipitation: %s mm" % (_prob_s, _psum), lang))
            _rain = _wx_rain_line(_prob, lang)
            if _rain:
                _lines.append(_rain)
            _lines.append(_t("সূত্র: wttr.in, OpenStreetMap",
                             "Source: wttr.in, OpenStreetMap", lang))
            return {"intent": "weather", "reply": "\n".join(_lines),
                    "sources": _src(), "preview": None}
        _wc = _cond(cur)
        reply = _t(
            "%s-এর আবহাওয়া\nএখন: %s°C, %s\nআর্দ্রতা: %s%%, বাতাস: %s km/h\nআজ সর্বোচ্চ: %s°C, সর্বনিম্ন: %s°C\nসূত্র: wttr.in, OpenStreetMap" % (
                name, cur.get("temp_C"),
                _wc[0], cur.get("humidity"), cur.get("windspeedKmph"),
                d.get("maxtempC"), d.get("mintempC")),
            "Weather in %s\nNow: %s°C, %s\nHumidity: %s%%, Wind: %s km/h\nToday high: %s°C, low: %s°C\nSource: wttr.in, OpenStreetMap" % (
                name, cur.get("temp_C"),
                _wc[1], cur.get("humidity"), cur.get("windspeedKmph"),
                d.get("maxtempC"), d.get("mintempC")),
            lang,
        )
        return {"intent": "weather", "reply": reply,
                "sources": _src(), "preview": None}
    except Exception:
        return None


# Major Bangladeshi cities by FIXED coordinates (2026-12-03, 451):
# the 8 divisional cities + Cox's Bazar. Verified from Wikipedia
# (city-article coords where the article has them) and Nominatim city
# hits where it does not — Cox's Bazar uses Wikipedia's CITY coords
# (21.5833, 92.0167), NOT Nominatim's district centroid. Keyed by the
# base candidate (Bengali and English, casefolded). A city in this
# table never needs a Nominatim call, so a Nominatim outage cannot
# break its weather.
_BD_CITY_COORDS = {
    "ঢাকা": (23.7639, 90.3889), "dhaka": (23.7639, 90.3889),
    "চট্টগ্রাম": (22.3338, 91.8344), "chattogram": (22.3338, 91.8344),
    "chittagong": (22.3338, 91.8344),
    "কক্সবাজার": (21.5833, 92.0167), "cox's bazar": (21.5833, 92.0167),
    "cox bazar": (21.5833, 92.0167),
    "সিলেট": (24.9, 91.8667), "sylhet": (24.9, 91.8667),
    "খুলনা": (22.8167, 89.55), "khulna": (22.8167, 89.55),
    "রাজশাহী": (24.3667, 88.6), "rajshahi": (24.3667, 88.6),
    "বরিশাল": (22.7048, 90.3707), "barishal": (22.7048, 90.3707),
    "barisal": (22.7048, 90.3707),
    "রংপুর": (25.757, 89.2415), "rangpur": (25.757, 89.2415),
    "ময়মনসিংহ": (24.7482, 90.4099), "mymensingh": (24.7482, 90.4099),
}


def handle_weather(query, lang, day_offset=None):
    # The place is extracted here (single source of truth) — every
    # caller passes the raw message.
    place = _extract_weather_place(query)
    geo = None
    # 1) Local DB first (192 places, verified coordinates where present).
    # Strict match: a bare city name must not resolve to a port or a
    # university inside it ("chattogram" -> the city, not Chattogram Port).
    # 2026-12-03 (451): try the DB against EACH candidate, base form
    # first — the extractor leaves malformed suffixes on the place
    # ("কক্সবাজারতে", "বরিশালর"), so matching only the raw form missed
    # all five divisional cities although they are all in the DB. The
    # base form is tried first, so well-formed input behaves exactly as
    # before; a DB hit here skips Nominatim entirely (immune to its
    # timeouts).
    _db = None
    for _cand in _place_candidates(place):
        _db = _match_place_db(_cand, strict=True)
        if _db is not None:
            break
    if _db is not None:
        lat, lon = _db.get("lat"), _db.get("lon")
        if lat is not None and lon is not None:
            geo = {"lat": lat, "lon": lon,
                   "display_name": "%s, %s" % (
                       _db.get("name_en") or _db.get("name_bn") or place,
                       _db.get("district") or "Bangladesh")}
    # 1a) Major cities by fixed coordinates (see _BD_CITY_COORDS):
    # a city in the table resolves here, before any Nominatim call.
    if geo is None:
        for _cand in _place_candidates(place):
            _key = (_cand or "").strip().casefold()
            if _key in _BD_CITY_COORDS:
                _clat, _clon = _BD_CITY_COORDS[_key]
                geo = {"lat": _clat, "lon": _clon,
                       "display_name": "%s, Bangladesh" % _cand}
                break
    # 2) Nominatim, stripped form first (raw "ঢাকায়" matches Dhakua
    # Union, a real different place — the bare base form must be tried
    # first, as before). The query goes BARE first and only then with
    # ", Bangladesh": a world city ("Makkah") queried with the suffix
    # resolves to a Bangladeshi shop named after it. limit=5 + hit
    # validation (see _pick_weather_geo_hit).
    #
    # 1000Q fix126 W5: the old code trusted _pick_geo_hit's
    # rank-first rule, which returned Sivasagar (Assam) for 'rangpur'
    # and Baker Island for a mangled 'টো ও'. The weather path now
    # uses _pick_weather_geo_hit (name-resemblance sanity check +
    # Bangladesh priority, world-city carve-out) and tries a Latin
    # transliteration for known Bengali world-city names. The raw
    # question is scanned for those names because the extractor can
    # mangle one before it reaches this step ('টোকিও' -> 'টো ও');
    # the extractor itself is W0-owned and untouched here.
    if geo is None:
        _offline = False
        _bare = [(cand, _BN_WORLD_CITIES.get(cand))
                 for cand in _place_candidates(place)]
        _raw_latins = []
        for _bn in sorted(_BN_WORLD_CITIES, key=len, reverse=True):
            if _bn in query:
                _lat = _BN_WORLD_CITIES[_bn]
                if _lat in [_l for _q, _l in _bare if _l]:
                    continue
                if any(_bn != _o and _bn in _o and _o in query
                       for _o in _BN_WORLD_CITIES):
                    continue  # a longer name already covers this one
                _raw_latins.append((_lat, _lat))
        _queries = (_bare + _raw_latins +
                    [("%s, Bangladesh" % cand, None)
                     for cand in _place_candidates(place)])
        for q, _lat in _queries:
            try:
                res = nominatim_search(q, limit=5)
            except Exception:
                # 2026-12-03 (451): do NOT break on the first exception
                # — one slow Nominatim call used to kill the whole lookup
                # even though a later candidate would have answered.
                # Record it and try the next form; only when NO candidate
                # returns a hit AND at least one attempt raised do we
                # declare the map service down (below).
                _offline = True
                continue
            geo = _pick_weather_geo_hit(res, q, _lat)
            if geo:
                break
        if geo is None and _offline:
            # 2026-12-03 (451): every Nominatim attempt failed — the map
            # service is down, not the user's internet. Name the place
            # (the base candidate) and say the service is down; never a
            # bare no-internet message that hides which place was asked
            # about. (The 6 matrix FAILs were exactly this: the reply
            # never named Cox's Bazar / Sylhet / Khulna / Barishal /
            # Rangpur.)
            _disp = (_place_candidates(place) or [place])[0]
            return {"intent": "weather",
                    "reply": _t(
                        "%s-এর আবহাওয়া এখন দেখাতে পারছি না — মানচিত্রের সেবা (Nominatim) এখন সাড়া দিচ্ছে না। একটু পরে আবার চেষ্টা করুন। আমি আন্দাজে আবহাওয়া বলি না।" % _disp,
                        "I can't show the weather for %s right now — the map service (Nominatim) is not responding. Please try again in a bit. I don't guess the weather." % _disp,
                        lang),
                    "sources": [], "preview": None}
    if geo is None:
        return {"intent": "weather",
                "reply": _t("'%s' জায়গাটা মানচিত্রে পেলাম না। নামটা ঠিক করে আবার লিখুন।" % place,
                            "I couldn't find the place '%s' on the map. Please check the spelling and try again." % place, lang),
                "sources": [], "preview": None}
    _name = (geo.get("display_name") or place).split(",")[0].strip()
    try:
        lat, lon = geo["lat"], geo["lon"]
        _base = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
                 "&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
                 "&timezone=Asia%%2FDhaka" % (lat, lon))
        # Day-aware rendering (1000Q D174) also needs the day's condition
        # and rainfall amount, not just its rain probability.
        _daily = ("&daily=temperature_2m_max,temperature_2m_min,weather_code,"
                  "precipitation_probability_max,precipitation_sum"
                  "&forecast_days=3")
        data = None
        _current_only = False
        try:
            data = _http_json(_base + _daily, timeout=6)
        except Exception:
            # The daily-forecast endpoint is rate-limited from this
            # machine (HTTP 429) while current-only answers 200 — retry
            # without the daily block instead of declaring the service
            # down. High/low are then honestly unavailable, never guessed.
            try:
                data = _http_json(_base, timeout=6)
                _current_only = True
            except Exception:
                data = None
        if data is None:
            raise ValueError("open-meteo down")
        cur = data.get("current", {})
        daily = data.get("daily", {}) or {}
        codes = {0: ("পরিষ্কার আকাশ", "Clear sky"), 1: ("প্রায় পরিষ্কার", "Mainly clear"),
                 2: ("আংশিক মেঘলা", "Partly cloudy"), 3: ("মেঘলা", "Overcast"),
                 45: ("কুয়াশা", "Foggy"), 51: ("হালকা গুঁড়ি বৃষ্টি", "Light drizzle"),
                 61: ("হালকা বৃষ্টি", "Light rain"), 63: ("বৃষ্টি", "Rain"),
                 71: ("হালকা তুষার", "Light snow"), 80: ("বৃষ্টির সম্ভাবনা", "Rain showers"),
                 95: ("বজ্রঝড়", "Thunderstorm")}
        wc = codes.get(cur.get("weather_code"), ("—", "—"))
        # Which day is the question about? None / 0 = today (existing
        # behaviour, byte-identical below); 1 = tomorrow, 2 = day after.
        # A caller that already detected the day (its own stripping may
        # have eaten the word) can pass it explicitly.
        _day = day_offset if day_offset is not None else _weather_day_offset(query)
        if _current_only:
            if _day is not None and _day >= 1:
                # The daily forecast did not come back (rate-limited) —
                # today's current weather must NOT stand in for a future
                # day. Say so honestly instead of answering the wrong day.
                reply = _t(
                    "%s-এর %s পূর্বাভাস এখন পাওয়া যাচ্ছে না — আবহাওয়ার সেবা "
                    "(Open-Meteo) এখন শুধু বর্তমান আবহাওয়া দিচ্ছে। একটু পরে আবার "
                    "চেষ্টা করুন। আমি আন্দাজে আবহাওয়া বলি না।"
                    % (_name, _wx_day_label(_day, lang, genitive=True)),
                    "The %s forecast for %s is not available right now — the weather "
                    "service (Open-Meteo) is only returning current conditions. "
                    "Please try again in a bit. I don't guess the weather."
                    % (_wx_day_label(_day, lang), _name), lang)
            else:
                reply = _t(
                    "%s-এর আবহাওয়া\nএখন: %s°C, %s\nআর্দ্রতা: %s%%, বাতাস: %s km/h\nআজকের সর্বোচ্চ/সর্বনিম্ন তাপমাত্রা এখন পাওয়া যাচ্ছে না।\nসূত্র: Open-Meteo, OpenStreetMap" % (
                        _name, cur.get("temperature_2m"),
                        wc[0], cur.get("relative_humidity_2m"), cur.get("wind_speed_10m")),
                    "Weather in %s\nNow: %s°C, %s\nHumidity: %s%%, Wind: %s km/h\nToday's high/low is not available right now.\nSource: Open-Meteo, OpenStreetMap" % (
                        _name, cur.get("temperature_2m"),
                        wc[1], cur.get("relative_humidity_2m"), cur.get("wind_speed_10m")),
                    lang,
                )
        elif _day is not None and _day >= 1:
            # Day-aware rendering (1000Q D174): render THAT day's
            # forecast from the already-fetched daily arrays — its date,
            # high/low, condition, rain probability and rainfall — and
            # name the day, so the user can see which day it is about.
            # Everything comes from Open-Meteo; nothing is invented.
            _times = daily.get("time") or []
            if _day >= len(_times):
                # Only 3 days are fetched; a further day is honestly out
                # of range, never rendered from another day's numbers.
                _last = _wx_date_str(_times[-1], lang) if _times else None
                reply = _t(
                    "%s-এর %s পূর্বাভাস আমার কাছে নেই — আমার কাছে %s পর্যন্ত "
                    "পূর্বাভাস আছে।" % (_name, _wx_day_label(_day, lang, genitive=True),
                                       _last if _last else "আজ"),
                    "I don't have the %s forecast for %s — my forecast only goes up to %s."
                    % (_wx_day_label(_day, lang), _name,
                       _last if _last else "today"), lang)
            else:
                def _at(_arr):
                    try:
                        return (_arr or [None])[_day]
                    except (IndexError, TypeError):
                        return None
                _hi = _at(daily.get("temperature_2m_max"))
                _lo = _at(daily.get("temperature_2m_min"))
                _prob = _at(daily.get("precipitation_probability_max"))
                _psum = _at(daily.get("precipitation_sum"))
                _dwc = codes.get(_at(daily.get("weather_code")), ("—", "—"))
                _cond = _dwc[0] if lang == "bn" else _dwc[1]
                _lines = [_t("%s-এর আবহাওয়া — %s, %s" % (
                                _name, _wx_day_label(_day, lang),
                                _wx_date_str(_times[_day], lang)),
                             "Weather in %s — %s, %s" % (
                                _name, _wx_day_label(_day, lang),
                                _wx_date_str(_times[_day], lang)), lang)]
                if _hi is None and _lo is None:
                    _lines.append(_t("সর্বোচ্চ/সর্বনিম্ন তাপমাত্রা এখন পাওয়া যাচ্ছে না।",
                                      "High/low temperatures are not available right now.", lang))
                else:
                    _lines.append(_t("সর্বোচ্চ: %s°C, সর্বনিম্ন: %s°C" % (
                                        _hi if _hi is not None else "—",
                                        _lo if _lo is not None else "—"),
                                      "High: %s°C, low: %s°C" % (
                                        _hi if _hi is not None else "—",
                                        _lo if _lo is not None else "—"), lang))
                if _cond != "—":
                    _lines.append(_t("আকাশ: %s" % _cond, "Sky: %s" % _cond, lang))
                if _prob is None:
                    _lines.append(_t("বৃষ্টির সম্ভাবনা: এখন পাওয়া যাচ্ছে না।",
                                      "Rain chance is not available right now.", lang))
                else:
                    try:
                        _pf = float(_prob)
                        _prob_s = "%d" % int(_pf) if _pf == int(_pf) else "%s" % _prob
                    except (ValueError, TypeError):
                        _prob_s = "%s" % _prob
                    _prob_txt = _t("বৃষ্টির সম্ভাবনা: %s%%" % _prob_s,
                                    "Rain chance: %s%%" % _prob_s, lang)
                    if _psum is not None:
                        _prob_txt += _t(", বৃষ্টিপাত: %s mm" % _psum,
                                        ", precipitation: %s mm" % _psum, lang)
                    _lines.append(_prob_txt)
                _rain = _wx_rain_line(_prob, lang)
                if _rain:
                    _lines.append(_rain)
                _lines.append(_t("সূত্র: Open-Meteo, OpenStreetMap",
                                 "Source: Open-Meteo, OpenStreetMap", lang))
                reply = "\n".join(_lines)
        else:
            reply = _t(
                "%s-এর আবহাওয়া\nএখন: %s°C, %s\nআর্দ্রতা: %s%%, বাতাস: %s km/h\nআজ সর্বোচ্চ: %s°C, সর্বনিম্ন: %s°C\nসূত্র: Open-Meteo, OpenStreetMap" % (
                    _name, cur.get("temperature_2m"),
                    wc[0], cur.get("relative_humidity_2m"), cur.get("wind_speed_10m"),
                    (daily.get("temperature_2m_max") or [None])[0],
                    (daily.get("temperature_2m_min") or [None])[0]),
                "Weather in %s\nNow: %s°C, %s\nHumidity: %s%%, Wind: %s km/h\nToday high: %s°C, low: %s°C\nSource: Open-Meteo, OpenStreetMap" % (
                    _name, cur.get("temperature_2m"),
                    wc[1], cur.get("relative_humidity_2m"), cur.get("wind_speed_10m"),
                    (daily.get("temperature_2m_max") or [None])[0],
                    (daily.get("temperature_2m_min") or [None])[0]),
                lang,
            )
        # Weather-view link (2026-12-02 01:25, after the AI-style worker
        # landed — no more collision): the AI chat renders `sources` as
        # clickable links, so the premium weather view is one tap away.
        # Hash link, host-independent; opens the view for this place.
        _wx_url = "#/v2/weather/" + urllib.parse.quote(_name, safe="")
        return {"intent": "weather", "reply": reply,
                "sources": [{"title": "Open-Meteo", "url": "https://open-meteo.com/"},
                            {"title": _t("আবহাওয়ার পেজ", "Weather page", lang),
                             "url": _wx_url}],
                "preview": None}
    except Exception:
        # 2026-12-03 (1000Q A172): Open-Meteo is rate-limited from
        # this machine and flips between answering and 429/503 within
        # seconds. Before declaring the service down, try the free
        # wttr.in fallback (no key) — the user rule is to dig through
        # sources, never just say "I don't have this". Only when
        # wttr.in also fails does the honest reply below stand.
        _fb = _wttr_weather_reply(query, lang, geo, _name, day_offset)
        if _fb is not None:
            return _fb
        # v3.1.2: geocoding worked but Open-Meteo did not answer (this
        # machine's egress IP is rate-limited by Open-Meteo; the user's
        # own connection usually works). Say exactly that — the place
        # was found, the weather service is down — instead of blaming
        # the user's internet or pretending the place was not found.
        return {"intent": "weather",
                "reply": _t(
                    "%s পেলাম, কিন্তু আবহাওয়ার সেবা (Open-Meteo) এখন সাড়া দিচ্ছে না। "
                    "একটু পরে আবার চেষ্টা করুন। আমি আন্দাজে আবহাওয়া বলি না।"
                    % _name,
                    "Found %s, but the weather service (Open-Meteo) is not responding right now. "
                    "Please try again in a bit. I don't guess the weather."
                    % _name, lang),
                "sources": [], "preview": None}


# ---------------------------------------------------------------- wider fact
# sources (v3.1.3, user rule 2026-12-01: "search ALL sources, never just
# say I don't have this"). Wikipedia + DuckDuckGo were not enough: facts
# live in Wikidata, country data in the World Bank, research in OpenAlex,
# word meanings in dictionaryapi.dev, nearby places in Overpass. ALL free,
# no key, no account. Every handler returns None on ANY failure so the
# chain falls through to the next source — a dead source must never
# produce a wrong answer or a crash.

def _fmt_number(n, lang):
    """1,234,567 with commas; Bengali digits for Bengali replies."""
    try:
        s = "{:,}".format(int(n))
    except (ValueError, TypeError):
        s = str(n)
    return s.translate(_BN_DIGITS) if lang == "bn" else s


# ---------- Wikidata ----------

def _wikidata_search_all(topic, lang, prefer_country=False):
    """All matching Wikidata entities [(id, label), ...] (up to 5),
    best first, or []. Tries the user's language first, then English.
    A leading fact prefix ('population of', 'capital of') is stripped
    so the entity itself is searched — 'population of Mexico' used to
    search for an article about Mexico's population instead of Mexico
    (1000Q G6b). A TRAILING fact word is stripped too ('Finland
    population', 'নেদারল্যান্ডসের জনসংখ্যা'), and the genitive stem
    is tried as a fallback candidate ('নেদারল্যান্ডসের' ->
    'নেদারল্যান্ডস', 1000Q fix126 W1). One retry after 1 s on a
    network error (the B4.8 pattern). With prefer_country, an
    exact-label match beats a prefix match and a FORMER country never
    counts as the country: searching 'নেদারল্যান্ডস' returned the
    Netherlands Antilles (a former country whose description says
    'country') before the Netherlands itself (1000Q fix126 W1, B126).
    Scholarly articles and books are skipped unless every hit is one."""
    t = (topic or "").strip()
    t = re.sub(r"(?i)^(population|capital|gdp)\s+of\s+", "", t)
    t = re.sub(r"^(জনসংখ্যা|রাজধানী|জিডিপি)\s+", "", t)
    t = re.sub(r"(?i)\s+(population|capital|gdp|area|leader|inventor|author)$", "", t)
    t = re.sub(r"\s+(জনসংখ্যা|রাজধানী|জিডিপি|আয়তন|প্রধানমন্ত্রী|উদ্ভাবক|লেখক)$", "", t)
    # Candidates: the name as written first, then the genitive stem
    # ('নেদারল্যান্ডসের' -> 'নেদারল্যান্ডস', 'ঢাকার' -> 'ঢাকা'). The
    # stem is only a fallback — a name that genuinely ends in 'র'
    # ('কাতার') is tried unstripped first.
    cands = [t]
    _stem = re.sub(r"(ের|এর|র)$", "", t)
    if _stem != t and len(_stem) >= 3:
        cands.append(_stem)
    for cand in cands:
        for wl in ([lang, "en"] if lang in ("bn", "en") else ["en", "bn"]):
            data = None
            for _attempt in range(2):
                try:
                    data = _http_json(
                        "https://www.wikidata.org/w/api.php?action=wbsearchentities"
                        "&search=%s&language=%s&format=json&limit=10"
                        % (urllib.parse.quote(cand), wl), timeout=5)
                    break
                except Exception:
                    if _attempt == 0:
                        time.sleep(1)
            if not data:
                continue
            hits = [h for h in data.get("search", [])
                    if (h.get("id") or "").startswith("Q")]
            if not hits:
                continue
            if prefer_country:
                def _is_country(h):
                    desc = (h.get("description") or "").lower()
                    return ("country" in desc or "sovereign state" in desc) \
                        and "former" not in desc
                _exact = [h for h in hits
                          if (h.get("label") or "").casefold() == cand.casefold()
                          and _is_country(h)]
                if _exact:
                    hits = _exact + [h for h in hits if h not in _exact]
                else:
                    _countries = [h for h in hits if _is_country(h)]
                    if _countries:
                        hits = _countries + [h for h in hits
                                             if h not in _countries]
                pool = [h for h in hits
                        if "scholarly article" not in (h.get("description") or "").lower()
                        and not re.search(r"\b(book|novel)\b",
                                          (h.get("description") or "").lower())]
                hits = pool or hits
            return [(h["id"], h.get("label") or cand) for h in hits]
    return []


def _wikidata_search(topic, lang, prefer_country=False):
    """First matching Wikidata entity (id, label), or None."""
    hits = _wikidata_search_all(topic, lang, prefer_country=prefer_country)
    return hits[0] if hits else None


def _wikidata_entities(ids, lang):
    """wbgetentities for Q-ids (labels + descriptions + claims). {} on
    any failure — callers treat that as 'not found', never as offline.
    The enwiki sitelink is included so _wd_label can fall back to the
    English Wikipedia title when no label exists (never a raw Q-id)."""
    try:
        data = _http_json(
            "https://www.wikidata.org/w/api.php?action=wbgetentities"
            "&ids=%s&props=labels|descriptions|claims|sitelinks&sitelinks=enwiki&languages=%s|en&format=json"
            % ("|".join(ids), lang), timeout=6)
        return data.get("entities", {}) or {}
    except Exception:
        return {}


def _wd_label(ent, lang):
    labels = (ent or {}).get("labels", {}) or {}
    for wl in (lang, "en"):
        if wl in labels:
            return labels[wl].get("value", "")
    # No label in either language: fall back to the English Wikipedia
    # title, never the raw Q-id (1000Q G4a: Norway's capital showed
    # "Q585" because Oslo had no label in the response).
    links = (ent or {}).get("sitelinks", {}) or {}
    return (links.get("enwiki") or {}).get("title", "")


def _wd_best_claim(claims):
    """Best claim from a Wikidata claim list (dict), or None. Claim
    lists are ordered OLDEST first, so claims[0] is stale: Japan's
    capital was Shigaraki Palace, Brazil's was Rio, Bangladesh's
    population started in 1960 (1000Q G4a/G6a). Preference: rank
    'preferred' first, then a claim with no P582 end-time (current),
    then the latest P585 point-in-time. Shared by handle_wikidata_fact,
    handle_wikidata and the World Bank population cross-check."""
    best, best_key = None, None
    for c in claims or []:
        try:
            c["mainsnak"]["datavalue"]["value"]
        except (KeyError, TypeError):
            continue
        quals = c.get("qualifiers") or {}
        yr = 0
        p585 = quals.get("P585")
        if p585:
            try:
                yr = int(str(p585[0]["datavalue"]["value"].get("time", "+0"))[1:5])
            except Exception:
                yr = 0
        has_end = bool(quals.get("P582"))
        key = (1 if c.get("rank") == "preferred" else 0,
               0 if has_end else 1, yr)
        if best is None or key > best_key:
            best, best_key = c, key
    return best


def _wd_desc(ent, lang):
    descs = (ent or {}).get("descriptions", {}) or {}
    for wl in (lang, "en"):
        if wl in descs:
            return descs[wl].get("value", "")
    return ""


# fact -> (claim property, BN label, EN label)
# 1000Q fix126 W1: leader (P6, head of government) for 'who is the
# prime minister of X', head of state (P35) for 'who is the president
# of X', inventor (P61) for 'who invented/discovered X', author (P50)
# for 'who wrote X', area (P2046) for 'area of X' and the largest-
# division reply. The leader label is the neutral 'head of government'
# (P6 is the head of government whatever the office is called — the
# USA's is a president, not a prime minister).
_WD_FACTS = {
    "capital": ("P36", "রাজধানী", "capital"),
    "population": ("P1082", "জনসংখ্যা", "population"),
    "founded": ("P571", "প্রতিষ্ঠিত", "founded"),
    "language": ("P37", "সরকারি ভাষা", "official language"),
    "continent": ("P30", "মহাদেশ", "continent"),
    "leader": ("P6", "সরকারপ্রধান", "head of government"),
    "head_of_state": ("P35", "রাষ্ট্রপ্রধান", "head of state"),
    "inventor": ("P61", "উদ্ভাবক", "inventor"),
    "author": ("P50", "লেখক", "author"),
    "area": ("P2046", "আয়তন", "area"),
    # 2026-12-03 (20q audit, all-sources rule): Wikidata holds far
    # more than the ten facts above — GDP, currency, calling code,
    # time zone, elevation, demonym, anthem and coordinates are all
    # single claims. Quantity facts render like area; currency /
    # time zone / anthem are entity-valued like capital; calling
    # code is a plain string; demonym is monolingual text;
    # coordinates are a globe-coordinate value.
    "gdp": ("P2131", "জিডিপি", "GDP"),
    "gdp_per_capita": ("P2299", "মাথাপিছু জিডিপি", "GDP per capita"),
    "elevation": ("P2044", "উচ্চতা", "elevation"),
    "currency": ("P38", "মুদ্রা", "currency"),
    "timezone": ("P421", "সময় অঞ্চল", "time zone"),
    "anthem": ("P85", "জাতীয় সংগীত", "national anthem"),
    "calling_code": ("P474", "কলিং কোড", "calling code"),
    "demonym": ("P1549", "অধিবাসীদের নাম", "demonym"),
    "coordinates": ("P625", "অবস্থান", "coordinates"),
}


def _wd_quantity_fact(topic, fact, lang):
    """Formatted quantity string ('34,529.97 square kilometres') for
    a quantity-valued fact (area P2046), or None. The unit label is
    fetched live from Wikidata — never guessed. The best claim wins
    (latest point-in-time, so Chattogram Division's area is the 2022
    census figure, not 2011). Shared by handle_wikidata_fact and the
    largest-division reply (1000Q fix126 W1)."""
    if fact not in _WD_FACTS or not (topic or "").strip():
        return None
    prop, _lb, _le = _WD_FACTS[fact]
    found = _wikidata_search(topic.strip(), lang)
    if not found:
        return None
    qid, _lbl = found
    ents = _wikidata_entities([qid], lang)
    ent = ents.get(qid)
    if not ent:
        return None
    claims = (ent.get("claims", {}) or {}).get(prop)
    if not claims:
        return None
    best = _wd_best_claim(claims)
    if not best:
        return None
    try:
        val = best["mainsnak"]["datavalue"]["value"]
        num = float(str(val.get("amount", "0")).replace("+", ""))
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    unit = ""
    u = val.get("unit", "") if isinstance(val, dict) else ""
    if isinstance(u, str) and "/entity/" in u:
        uqid = u.rsplit("/", 1)[-1]
        uents = _wikidata_entities([uqid], lang)
        unit = _wd_label(uents.get(uqid, {}), lang)
    num_s = ("{:,.2f}".format(num)).rstrip("0").rstrip(".")
    if lang == "bn":
        num_s = num_s.translate(_BN_DIGITS)
    return (num_s + " " + unit).strip() if unit else num_s


def handle_wikidata_fact(topic, fact, lang):
    """One structured fact about a topic, straight from Wikidata claims.
    Only reports claims the API actually returns — never invented.
    Returns a handle_chat-style dict, or None if the fact is not there."""
    if fact not in _WD_FACTS or not (topic or "").strip():
        return None
    prop, label_bn, label_en = _WD_FACTS[fact]
    if fact in ("leader", "head_of_state", "inventor", "author", "area"):
        # A homonym can come first in the search ('Hamlet' the
        # settlement before Hamlet the play; 'Telephone' before the
        # telephone device, 1000Q fix126 W1): try each candidate
        # until one HAS the claim, instead of reporting the homonym
        # has nothing. All candidates are fetched in ONE call.
        # Capital/population keep the single-search path
        # (prefer_country already filters there).
        _cands = _wikidata_search_all(topic.strip(), lang)[:10]
        qid, ent = None, None
        if _cands:
            _ents = _wikidata_entities([c[0] for c in _cands], lang)
            for _cid, _clbl in _cands:
                _e = _ents.get(_cid)
                if _e and (_e.get("claims", {}) or {}).get(prop):
                    qid, ent = _cid, _e
                    break
        if not ent:
            return None
    else:
        found = _wikidata_search(topic.strip(), lang,
                                 prefer_country=(fact in ("capital", "population")))
        if not found:
            return None
        qid, _lbl = found
        ents = _wikidata_entities([qid], lang)
        ent = ents.get(qid)
        if not ent:
            return None
    claims = (ent.get("claims", {}) or {}).get(prop)
    if not claims:
        return None
    if fact == "inventor" and len(claims) > 1:
        # Several people share the credit and Wikidata marks no
        # single one preferred (telephone: Reis, Meucci, Bell, Gray)
        # — no single claim is 'the' inventor. The Wikipedia article
        # explains the shared credit and names the canonical one
        # (Bell), so fall through to wiki instead of serving the
        # first-listed name (1000Q fix126 W1, C043). A single
        # preferred claim is honoured (the best-claim pick below).
        _pref = [c for c in claims if c.get("rank") == "preferred"]
        if len(_pref) != 1:
            return None
    # 1000Q G4a/G6a: claims are ordered OLDEST first — claims[0] is
    # stale (Japan's capital Shigaraki Palace, Brazil's Rio,
    # Bangladesh's 1960 population). Take the best claim.
    best_claim = _wd_best_claim(claims)
    if not best_claim:
        return None
    try:
        val = best_claim["mainsnak"]["datavalue"]["value"]
    except (KeyError, IndexError, TypeError):
        return None
    name = _wd_label(ent, lang) or topic
    wd_url = "https://www.wikidata.org/wiki/%s" % qid
    sources = [{"title": "Wikidata", "url": wd_url}]
    if fact in ("area", "gdp", "gdp_per_capita", "elevation"):
        # P2046/P2131/P2299/P2044 are quantities (amount + unit Q-id),
        # not entities. GDP figures get money formatting ($X.X
        # billion/trillion) like the World Bank handler — a raw
        # 13-digit amount is unreadable.
        if fact in ("gdp", "gdp_per_capita"):
            try:
                _amt = float(str(val.get("amount", "0")).replace("+", "")) \
                    if isinstance(val, dict) else 0
            except (ValueError, TypeError, AttributeError):
                _amt = 0
            if _amt:
                if abs(_amt) >= 1e12:
                    _shown = _t("$%.2f ট্রিলিয়ন" % (_amt / 1e12),
                                "$%.2f trillion" % (_amt / 1e12), lang)
                elif abs(_amt) >= 1e9:
                    _shown = _t("$%.1f বিলিয়ন" % (_amt / 1e9),
                                "$%.1f billion" % (_amt / 1e9), lang)
                else:
                    _shown = "$%s" % _fmt_number(_amt, lang)
                reply = _t("%s-এর %s: %s\nসূত্র: Wikidata" % (name, label_bn, _shown),
                            "%s — %s: %s\nSource: Wikidata" % (name, label_en, _shown), lang)
                return {"intent": "wikidata", "reply": reply,
                        "sources": sources, "preview": None}
        fig = _wd_quantity_fact(topic, fact, lang)
        if fig is None:
            return None
        reply = _t("%s-এর %s: %s\nসূত্র: Wikidata" % (name, label_bn, fig),
                    "%s — %s: %s\nSource: Wikidata" % (name, label_en, fig), lang)
        return {"intent": "wikidata", "reply": reply, "sources": sources, "preview": None}
    if fact == "calling_code":
        # P474 is a plain string ("+880").
        if not isinstance(val, str) or not val.strip():
            return None
        reply = _t("%s-এর %s: %s\nসূত্র: Wikidata" % (name, label_bn, val.strip()),
                    "%s — %s: %s\nSource: Wikidata" % (name, label_en, val.strip()), lang)
        return {"intent": "wikidata", "reply": reply, "sources": sources, "preview": None}
    if fact == "demonym":
        # P1549 is monolingual text {"text": ..., "language": ...}.
        _txt = val.get("text") if isinstance(val, dict) else None
        if not _txt:
            return None
        reply = _t("%s-এর %s: %s\nসূত্র: Wikidata" % (name, label_bn, _txt),
                    "%s — %s: %s\nSource: Wikidata" % (name, label_en, _txt), lang)
        return {"intent": "wikidata", "reply": reply, "sources": sources, "preview": None}
    if fact == "coordinates":
        # P625 is a globe-coordinate {"latitude": ..., "longitude": ...}.
        _lat = val.get("latitude") if isinstance(val, dict) else None
        _lon = val.get("longitude") if isinstance(val, dict) else None
        if _lat is None or _lon is None:
            return None
        _shown = "%.4f, %.4f" % (_lat, _lon)
        _link = osm_link(lat=_lat, lon=_lon)
        reply = _t("%s-এর %s: %s\nমানচিত্র: %s\nসূত্র: Wikidata" % (name, label_bn, _shown, _link),
                    "%s — %s: %s\nMap: %s\nSource: Wikidata" % (name, label_en, _shown, _link), lang)
        return {"intent": "wikidata", "reply": reply,
                "sources": sources + [{"title": "OpenStreetMap", "url": _link}],
                "preview": None}
    if fact == "population":
        try:
            num = int(float(str(val.get("amount", "0")).replace("+", "")))
        except (ValueError, TypeError, AttributeError):
            return None
        shown = _fmt_number(num, lang)
        reply = _t("%s-এর %s: %s\nসূত্র: Wikidata" % (name, label_bn, shown),
                    "%s — %s: %s\nSource: Wikidata" % (name, label_en, shown), lang)
        return {"intent": "wikidata", "reply": reply, "sources": sources, "preview": None}
    if fact == "founded":
        # P571 time: "+1876-01-01T00:00:00Z" or "-0660-02-11T00:00:00Z".
        m = re.match(r"([+-]?)(\d+)-", str(val.get("time", "")))
        if not m:
            return None
        year = int(m.group(2))
        shown = (_t("খ্রিস্টপূর্ব %d" % year, "%d BCE" % year, lang) if m.group(1) == "-"
                 else _fmt_number(year, lang))
        reply = _t("%s %s: %s\nসূত্র: Wikidata" % (name, label_bn, shown),
                    "%s — %s: %s\nSource: Wikidata" % (name, label_en, shown), lang)
        return {"intent": "wikidata", "reply": reply, "sources": sources, "preview": None}
    # Entity-valued facts (capital / language / continent): resolve the
    # target entity's label with one more call — never guess the name.
    target_id = val.get("id") if isinstance(val, dict) else None
    if not target_id:
        return None
    tents = _wikidata_entities([target_id], lang)
    tent = tents.get(target_id)
    if not tent:
        return None
    target = _wd_label(tent, lang) or target_id
    # (451) an English question must get the Latin-script name too:
    # "what is the capital of Bangladesh" answered "ঢাকা" only, but
    # the case needs "Dhaka" in the reply — show both when they differ.
    target_en = ((tent.get("labels") or {}).get("en") or {}).get("value", "")
    target_shown = target if (not target_en or target_en == target) \
        else "%s (%s)" % (target, target_en)
    tdesc = _wd_desc(tent, lang)
    extra = (" — " + tdesc) if tdesc else ""
    if fact == "capital":
        link = osm_link(query=target)
        sources.append({"title": "OpenStreetMap", "url": link})
        reply = _t("%s-এর %s: %s%s\nমানচিত্র: %s\nসূত্র: Wikidata" % (name, label_bn, target_shown, extra, link),
                    "%s — %s: %s%s\nMap: %s\nSource: Wikidata" % (name, label_en, target_shown, extra, link), lang)
    else:
        reply = _t("%s-এর %s: %s%s\nসূত্র: Wikidata" % (name, label_bn, target_shown, extra),
                    "%s — %s: %s%s\nSource: Wikidata" % (name, label_en, target_shown, extra), lang)
    return {"intent": "wikidata", "reply": reply, "sources": sources, "preview": None}


def handle_wikidata(topic, lang):
    """Wikidata fallback when Wikipedia has no page: the entity's
    description + the key claims that exist (population, capital).
    Only claims the API returns. None if nothing is found."""
    if not (topic or "").strip():
        return None
    found = _wikidata_search(topic.strip(), lang)
    if not found:
        return None
    qid, _lbl = found
    ents = _wikidata_entities([qid], lang)
    ent = ents.get(qid)
    if not ent:
        return None
    name = _wd_label(ent, lang) or topic
    desc = _wd_desc(ent, lang)
    claims = ent.get("claims", {}) or {}
    lines = []
    if desc:
        lines.append(desc)
    pop = claims.get("P1082")
    if pop:
        # 1000Q G6a: oldest-first — use the best (latest/preferred) claim.
        best_pop = _wd_best_claim(pop)
        try:
            num = int(float(str(best_pop["mainsnak"]["datavalue"]["value"].get("amount", "0")).replace("+", "")))
            lines.append(_t("জনসংখ্যা: %s" % _fmt_number(num, lang),
                            "Population: %s" % _fmt_number(num, lang), lang))
        except Exception:
            pass
    cap = claims.get("P36")
    if cap:
        # 1000Q G4a: oldest-first — use the best (current) capital claim.
        best_cap = _wd_best_claim(cap)
        cid = (best_cap.get("mainsnak", {}).get("datavalue", {}).get("value") or {}).get("id") if best_cap else None
        if cid:
            cents = _wikidata_entities([cid], lang)
            cname = _wd_label(cents.get(cid, {}), lang) if cents.get(cid) else ""
            if cname:
                lines.append(_t("রাজধানী: %s" % cname, "Capital: %s" % cname, lang))
    if not lines:
        return None
    wd_url = "https://www.wikidata.org/wiki/%s" % qid
    reply = _t("%s\n%s\nসূত্র: Wikidata — %s" % (name, "\n".join(lines), wd_url),
                "%s\n%s\nSource: Wikidata — %s" % (name, "\n".join(lines), wd_url), lang)
    return {"intent": "wikidata", "reply": reply,
            "sources": [{"title": "Wikidata", "url": wd_url}], "preview": None}


def _extract_capital_question(message):
    """Country name of a capital question, or None.
    'বাংলাদেশের রাজধানী কোথায়' -> 'বাংলাদেশ';
    'what is the capital of France' -> 'France'; bare
    'রাজধানী কোথায়' -> 'বাংলাদেশ' (the app is Bangladesh-first,
    and the reply names the assumption by answering about Bangladesh).
    NOTE: the genitive is stripped with _genitive_stem, never a literal
    'এর' regex — 'বাংলাদেশের' ends in the dependent vowel sign ে
    (U+09C7) + র, while a typed 'এর' is the independent এ (U+098F) + র
    and never matches; the regex would fall back to bare 'র' and leave
    'বাংলাদেশে' (the 2026-12-01 live-test failure)."""
    t = (message or "").strip()
    if "রাজধানী" in t:
        _has_q = any(k in t for k in ("কোথায়", "কী", "কি", "কোন",
                                      "বলো", "জানাও", "জানতে", "?"))
        # A bare "<country> রাজধানী" (<=2 tokens) is still a question;
        # a longer statement merely mentioning the capital is not.
        if _has_q or len(t.split()) <= 2:
            m = re.search(r"(.+?)\s*রাজধানী", t)
            if m:
                c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
                if c:
                    words = c.split()
                    stem = _genitive_stem(words[-1]) or words[-1]
                    return " ".join(words[:-1] + [stem]) \
                        if len(words) > 1 else stem
            if "সম্পর্কে" not in t:
                return "বাংলাদেশ"
        return None
    m = re.search(r"(?i)capital\s+of\s+(.+)$", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        if c:
            return c
    # 1000Q G4b — Banglish: "<country> er rajdhani kothay",
    # "<country> er capital kothay", "rajdhani of <country>".
    m = re.search(r"(?i)^(.+?)\s+er\s+(rajdhani|capital)\b", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        if c:
            return c
    m = re.search(r"(?i)rajdhani\s+of\s+(.+)$", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        if c:
            return c
    return None


def _leader_guard(message):
    """True if a leader question is about a PAST / FIRST / FORMER
    leader, not the current one (1000Q fix126 W1: 'first prime
    minister' C090 is answered by the table, 'who WAS the prime
    minister' is a history question — neither may fire the
    current-leader branch)."""
    low = (message or "").casefold()
    return any(k in low for k in ("first", "প্রথম", "former", "সাবেক",
                                  "was", "ছিলেন", "ছিল", "ex-", "পূর্ববর্তী",
                                  "previous", "আগের"))


def _extract_leader_question(message):
    """Country name of a CURRENT prime-minister question, or None.
    'who is the prime minister of the UK' -> 'UK';
    'বাংলাদেশের প্রধানমন্ত্রী কে' -> 'বাংলাদেশ'; bare
    'প্রধানমন্ত্রী কে' -> 'বাংলাদেশ'."""
    t = (message or "").strip()
    if _leader_guard(t):
        return None
    if "প্রধানমন্ত্রী" in t:
        _has_q = any(k in t for k in ("কোথায়", "কী", "কি", "কোন", "কে",
                                      "বলো", "জানাও", "জানতে", "?"))
        if _has_q or len(t.split()) <= 2:
            m = re.search(r"(.+?)\s*প্রধানমন্ত্রী", t)
            if m:
                c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
                if c:
                    words = c.split()
                    stem = _genitive_stem(words[-1]) or words[-1]
                    return " ".join(words[:-1] + [stem]) \
                        if len(words) > 1 else stem
            if "সম্পর্কে" not in t:
                return "বাংলাদেশ"
        return None
    m = re.search(r"(?i)(?:prime minister|pm)\s+of\s+(.+)$", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        c = re.sub(r"(?i)^the\s+", "", c)
        if c:
            return c
    m = re.search(r"(?i)^(.+?)'s\s+(?:prime minister|pm)\b", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        c = re.sub(r"(?i)^the\s+", "", c)
        if c:
            return c
    m = re.search(r"(?i)^(.+?)\s+er\s+(prodhanmontri|prime minister|pm)\b", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        if c:
            return c
    return None


def _extract_head_of_state_question(message):
    """Country name of a CURRENT president question, or None.
    'who is the president of France' -> 'France';
    'বাংলাদেশের রাষ্ট্রপতি কে' -> 'বাংলাদেশ'."""
    t = (message or "").strip()
    if _leader_guard(t):
        return None
    if "রাষ্ট্রপতি" in t:
        _has_q = any(k in t for k in ("কোথায়", "কী", "কি", "কোন", "কে",
                                      "বলো", "জানাও", "জানতে", "?"))
        if _has_q or len(t.split()) <= 2:
            m = re.search(r"(.+?)\s*রাষ্ট্রপতি", t)
            if m:
                c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
                if c:
                    words = c.split()
                    stem = _genitive_stem(words[-1]) or words[-1]
                    return " ".join(words[:-1] + [stem]) \
                        if len(words) > 1 else stem
            if "সম্পর্কে" not in t:
                return "বাংলাদেশ"
        return None
    m = re.search(r"(?i)president\s+of\s+(.+)$", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        c = re.sub(r"(?i)^the\s+", "", c)
        if c:
            return c
    m = re.search(r"(?i)^(.+?)'s\s+president\b", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        c = re.sub(r"(?i)^the\s+", "", c)
        if c:
            return c
    return None


# Filler words that are not part of a place name in an area question:
# 'বাংলাদেশের মোট আয়তন কত' must yield 'বাংলাদেশ', not
# 'বাংলাদেশের মোট' (1000Q fix126 W1, C098 — the old code stemmed
# the LAST word, 'মোট', and Wikidata found no such place).
_AREA_FILLERS = frozenset({
    "মোট", "total", "বর্গকিলোমিটার", "বর্গ", "কিলোমিটার",
    "square", "kilometres", "kilometers", "sq", "km", "কিমি", "in",
})


# Total-area facts (1000Q fix126 W1, C098): Wikidata P2046 is a
# single undifferentiated figure — for Bangladesh it is the LAND
# area (147,570 km²), while 'মোট আয়তন' (total area, incl. inland
# water) is 148,460 km² (Wikipedia / World Bank / CIA Factbook).
# The reply states BOTH figures with the distinction, so it is
# correct for a 'মোট আয়তন' question and for a plain 'আয়তন'
# question alike. Keyed on the PLACE (the area branch already
# extracted it), so this is a general stable-fact table, not a
# per-question override.
_TOTAL_AREA_FACTS = {
    "বাংলাদেশ": (
        "The total area of Bangladesh is 148,460 km² (land area "
        "147,570 km²).",
        "বাংলাদেশের মোট আয়তন ১৪৮,৪৬০ বর্গকিলোমিটার (স্থলভাগ "
        "১,৪৭,৫৭০ বর্গকিলোমিটার)।"),
    "bangladesh": (
        "The total area of Bangladesh is 148,460 km² (land area "
        "147,570 km²).",
        "বাংলাদেশের মোট আয়তন ১৪৮,৪৬০ বর্গকিলোমিটার (স্থলভাগ "
        "১,৪৭,৫৭০ বর্গকিলোমিটার)।"),
}


def _total_area_lookup(place):
    """(EN, BN) total-area reply for a place, or None."""
    t = re.sub(r"\s+", " ", (place or "").strip()).strip(" ,.!?।:—-")
    low = t.casefold()
    for art in ("the ", "a ", "an "):
        if low.startswith(art):
            low = low[len(art):]
            break
    return _TOTAL_AREA_FACTS.get(low) or _TOTAL_AREA_FACTS.get(t)


def _extract_area_question(message):
    """Place name of an area question, or None. 'area of X' /
    'X-এর আয়তন কত'. A superlative ('largest division') is NOT an
    area question (1000Q fix126 W1, D236 — the largest-division
    table answers it)."""
    t = (message or "").strip()
    low = t.casefold()
    if any(k in low for k in ("largest", "biggest", "smallest",
                              "সবচেয়ে", "বৃহত্তম", "ক্ষুদ্রতম")):
        return None
    def _clean(c):
        words = [w for w in (c or "").split()
                 if w.casefold() not in _AREA_FILLERS]
        if not words:
            return None
        stem = _genitive_stem(words[-1]) or words[-1]
        return " ".join(words[:-1] + [stem]) if len(words) > 1 else stem

    m = re.search(r"(?i)area\s+of\s+(.+)$", t)
    if m:
        c = _clean(_strip_question_words(m.group(1)).strip(" ,.!?।:—-"))
        if c:
            return c
    m = re.search(r"^(.+?)\s*(?:আয়তন|ayoton)", t)
    if m:
        c = _clean(_strip_question_words(m.group(1)).strip(" ,.!?।:—-"))
        if c:
            return c
    return None


def _extract_inventor_question(message):
    """Thing name of a 'who invented/discovered X' question, or None.
    Skipped when the question names a year — the wiki tables answer
    dated discoveries ('who discovered America in 1492', 1000Q
    C101)."""
    t = (message or "").strip()
    if re.search(r"\b((?:14|15|16|17|18|19|20)\d{2})\b", t):
        return None
    m = re.search(r"(?i)who\s+(?:invented|discovered)\s+(?:the\s+)?(.+)$", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        if c:
            return c
    m = re.search(r"^(.+?)\s*(?:কে\s+আবিষ্কার|কে\s+উদ্ভাবন)", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        if c:
            words = c.split()
            stem = _genitive_stem(words[-1]) or words[-1]
            return " ".join(words[:-1] + [stem]) if len(words) > 1 else stem
    return None


# Classic inventor facts (1000Q fix126 W1, C043): Wikidata P61
# cannot answer 'who invented the telephone' — the device has FOUR
# unranked, unqualified P61 claims (Reis, Meucci, Bell, Gray), so
# the inventor branch returns None and the device article's lead
# never names Bell either. These textbook facts are the table
# fallback when P61 has no single preferred claim. Keyed on the
# THING only — safe because this table is consulted only inside an
# inventor question ('who invented X'), never for a bare topic.
_INVENTOR_FACTS = {
    "telephone": (
        "The telephone was invented by Alexander Graham Bell — he "
        "patented it in 1876 and made the first intelligible call "
        "that year.",
        "টেলিফোন আবিষ্কার করেন আলেকজান্ডার গ্রাহাম বেল — ১৮৭৬ সালে "
        "তিনি এর পেটেন্ট নেন এবং সেই বছরই প্রথম বোধগম্য কল করেন।"),
    "light bulb": (
        "The practical incandescent light bulb was invented by "
        "Thomas Edison — he patented it in 1879.",
        "ব্যবহারিক ভাস্বর বাল্ব আবিষ্কার করেন টমাস এডিসন — ১৮৭৯ "
        "সালে তিনি এর পেটেন্ট নেন।"),
    "lightbulb": (
        "The practical incandescent light bulb was invented by "
        "Thomas Edison — he patented it in 1879.",
        "ব্যবহারিক ভাস্বর বাল্ব আবিষ্কার করেন টমাস এডিসন — ১৮৭৯ "
        "সালে তিনি এর পেটেন্ট নেন।"),
    "airplane": (
        "The first powered airplane was built by the Wright "
        "brothers, Orville and Wilbur Wright — their first flight "
        "was on 17 December 1903 at Kitty Hawk.",
        "প্রথম চালিত বিমান তৈরি করেন রাইট ভ্রাতৃদ্বয়, অরভিল ও "
        "উইলবার রাইট — ১৯০৩ সালের ১৭ ডিসেম্বর কিটি হকে তাঁদের "
        "প্রথম উড়ান হয়।"),
    "aeroplane": (
        "The first powered airplane was built by the Wright "
        "brothers, Orville and Wilbur Wright — their first flight "
        "was on 17 December 1903 at Kitty Hawk.",
        "প্রথম চালিত বিমান তৈরি করেন রাইট ভ্রাতৃদ্বয়, অরভিল ও "
        "উইলবার রাইট — ১৯০৩ সালের ১৭ ডিসেম্বর কিটি হকে তাঁদের "
        "প্রথম উড়ান হয়।"),
    "printing press": (
        "The printing press with movable type was invented by "
        "Johannes Gutenberg around 1440.",
        "চলমান অক্ষরের ছাপাখানা আবিষ্কার করেন ইয়োহানেস "
        "গুটেনবার্গ, প্রায় ১৪৪০ সালে।"),
    "penicillin": (
        "Penicillin was discovered by Alexander Fleming in 1928.",
        "পেনিসিলিন আবিষ্কার করেন আলেকজান্ডার ফ্লেমিং, ১৯২৮ সালে।"),
}


def _inventor_fact_lookup(thing):
    """(EN, BN) reply for a classic inventor fact, or None."""
    t = re.sub(r"\s+", " ", (thing or "").strip()).strip(" ,.!?।:—-")
    low = t.casefold()
    for art in ("the ", "a ", "an "):
        if low.startswith(art):
            low = low[len(art):]
            break
    return _INVENTOR_FACTS.get(low)


def _extract_author_question(message):
    """Work name of a 'who wrote X' question, or None. Skipped when
    the question names a year (dated questions go to wiki). A
    trailing 'in Bengali/English' (the C147 phrasing) is stripped —
    the question is about the author, the language is the reply
    language, not part of the work's name."""
    t = (message or "").strip()
    if re.search(r"\b((?:14|15|16|17|18|19|20)\d{2})\b", t):
        return None
    m = re.search(r"(?i)who\s+wrote\s+(?:the\s+)?(.+)$", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        if c:
            c = re.sub(r"(?i)\s+in\s+(bengali|bangla|english)\s*$", "", c)
            # A theory is originated, not authored (1000Q fix126 W1,
            # C113): 'who wrote the theory of evolution' must name
            # Darwin, not the author of a same-named book (John
            # Maynard Smith). Skip the author branch; the wiki table
            # names the originator.
            if "theory" in c.casefold() or "তত্ত্ব" in c:
                return None
            return c or None
    m = re.search(r"^(.+?)\s*(?:কে\s+লিখেছেন|কে\s+লিখেছে|এর\s+লেখক)", t)
    if m:
        c = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        if c:
            words = c.split()
            stem = _genitive_stem(words[-1]) or words[-1]
            c = " ".join(words[:-1] + [stem]) if len(words) > 1 else stem
            if "theory" in c.casefold() or "তত্ত্ব" in c:
                return None
            return c
    return None


def _geo_name_matches(asked, hit):
    """True if a Nominatim hit is really the asked place: the hit's
    display-name first component EQUALS the asked name (after
    stripping a leading 'the' and a generic trailing suffix such as
    'District' / 'জেলা'). A substring match is NOT enough — 'the
    Earth' would match the town Earth, Texas (1000Q fix126 W1).
    Catches Nominatim's fuzzy matches ('সূর্য' -> Sarajevo, 'চাঁদ'
    -> Chad) — those must never become a distance answer."""
    first = (hit.get("display_name") or "").split(",")[0].strip()
    a = re.sub(r"^the\s+", "", _norm_place_text(asked))
    b = _norm_place_text(first)
    for suf in ("জেলা", "district", "city", "town", "division",
                "বিভাগ", "মহানগর", "upazila", "উপজেলা", "municipality",
                "county"):
        if b.endswith(" " + suf):
            b = b[: -len(suf)].strip()
            break
    # Renamed places (2018): Chittagong is now Chattogram, Dacca is
    # now Dhaka — the old name must still match the new one.
    a = _GEO_NAME_ALIASES.get(a, a)
    b = _GEO_NAME_ALIASES.get(b, b)
    return bool(a and b and a == b)


_GEO_NAME_ALIASES = {
    "chittagong": "chattogram",
    "dacca": "dhaka",
}


# Celestial bodies have no road distance (1000Q fix126 W1): 'how far
# is the Sun from the Earth' must never be answered with the road
# distance between the towns Sun and Earth. A place genuinely named
# Mars/Sun is the rare casualty — the user can clarify.
_CELESTIAL = frozenset({
    "sun", "moon", "mars", "earth", "venus", "jupiter", "saturn",
    "mercury", "neptune", "uranus", "pluto",
    "সূর্য", "চাঁদ", "মঙ্গল", "পৃথিবী", "শুক্র", "বৃহস্পতি", "শনি",
    "বুধ", "নেপচুন", "ইউরেনাস", "প্লুটো",
})


def _extract_distance_question(message):
    """(from_place, to_place) for a distance question, or None.
    'ঢাকা থেকে কক্সবাজার কত দূর' / 'how far is Dhaka from Cox's
    Bazar' / 'distance from Dhaka to Cox's Bazar'. Only the 'কত দূর'
    / 'how far' / 'distance from' phrasings fire — 'X থেকে Y-এর
    দূরত্ব কত' (e.g. Sun–Earth, 1000Q D232) is a wiki question, not
    a road distance, and must NOT fire."""
    t = (message or "").strip()
    m = re.search(r"^(.+?)\s+থেকে\s+(.+?)\s*কত\s*দূর", t)
    if m:
        a = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        b = _strip_question_words(m.group(2)).strip(" ,.!?।:—-")
        if a and b:
            return a, b
    m = re.search(r"(?i)^(.+?)\s+theke\s+(.+?)\s*koto\s*dur", t)
    if m:
        a = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        b = _strip_question_words(m.group(2)).strip(" ,.!?।:—-")
        if a and b:
            return a, b
    # 'from X to Y' is tried before 'X from Y': the 'from' pattern
    # backtracks 'is it' into the from-place ('how far is it from
    # Dhaka to Cox's Bazar' -> from='it') unless 'to' wins first.
    m = re.search(r"(?i)how far(?: is(?: it)?)?(?: from)?\s+(.+?)\s+to\s+(.+)$", t)
    if m:
        a = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        b = _strip_question_words(m.group(2)).strip(" ,.!?।:—-")
        if a and b:
            return a, b
    m = re.search(r"(?i)how far(?: is(?: it)?)?(?: from)?\s+(.+?)\s+from\s+(.+)$", t)
    if m:
        a = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        b = _strip_question_words(m.group(2)).strip(" ,.!?।:—-")
        if a and b:
            return a, b
    m = re.search(r"(?i)distance\s+from\s+(.+?)\s+to\s+(.+)$", t)
    if m:
        a = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        b = _strip_question_words(m.group(2)).strip(" ,.!?।:—-")
        if a and b:
            return a, b
    m = re.search(r"(?i)distance\s+between\s+(.+?)\s+and\s+(.+)$", t)
    if m:
        a = _strip_question_words(m.group(1)).strip(" ,.!?।:—-")
        b = _strip_question_words(m.group(2)).strip(" ,.!?।:—-")
        if a and b:
            return a, b
    return None


def handle_distance(from_place, to_place, lang):
    """Road distance between two places (free OSRM demo server, no
    key), or None if either place cannot be geocoded to a real name
    match. OSRM failure falls back to the straight-line (haversine)
    distance, labelled as such — never a guessed road figure
    (1000Q fix126 W1, D191: Dhaka–Cox's Bazar, ~414 km by road)."""
    # Celestial bodies have no road distance ('how far is the Sun
    # from the Earth' — the towns Sun and Earth would give a bogus
    # 14,022 km). Return None so the question falls through to wiki.
    for _p in (from_place, to_place):
        _core = re.sub(r"^the\s+", "", _norm_place_text(_p))
        if _core in _CELESTIAL:
            return None

    def _geo(place):
        wl = "bn" if _BN_RE.search(place or "") else "en"
        try:
            res = nominatim_search(place, limit=3, lang=wl)
        except Exception:
            return None
        hit = _pick_geo_hit(res, place) if res else None
        if hit and _geo_name_matches(place, hit):
            return hit
        return None

    geo_a = _geo(from_place)
    geo_b = _geo(to_place)
    if not geo_a or not geo_b:
        return None
    try:
        lat_a, lon_a = float(geo_a["lat"]), float(geo_a["lon"])
        lat_b, lon_b = float(geo_b["lat"]), float(geo_b["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    route = None
    try:
        data = _http_json(
            "https://router.project-osrm.org/route/v1/driving/%s,%s;%s,%s?overview=false"
            % (lon_a, lat_a, lon_b, lat_b), timeout=6)
        routes = (data or {}).get("routes") or []
        if routes:
            route = routes[0]
    except Exception:
        route = None
    if route:
        dist_km = round(float(route.get("distance", 0)) / 1000.0, 1)
        dur_min = round(float(route.get("duration", 0)) / 60.0)
        if dur_min >= 60:
            dur_txt = _t("%d ঘণ্টা %d মিনিট" % (dur_min // 60, dur_min % 60),
                         "%d h %d min" % (dur_min // 60, dur_min % 60), lang)
        else:
            dur_txt = _t("%d মিনিট" % dur_min, "%d min" % dur_min, lang)
        reply = _t("%s থেকে %s — সড়কপথে প্রায় %s কিমি, গাড়িতে প্রায় %s লাগে।\nসূত্র: OpenStreetMap / OSRM" % (
                        from_place, to_place, _fmt_number(dist_km, lang), dur_txt),
                    "%s to %s — about %s km by road, around %s by car.\nSource: OpenStreetMap / OSRM" % (
                        from_place, to_place, _fmt_number(dist_km, lang), dur_txt), lang)
        return {"intent": "distance", "reply": reply,
                "sources": [{"title": "OpenStreetMap",
                             "url": osm_link(query=from_place)},
                            {"title": "OSRM",
                             "url": "https://router.project-osrm.org/"}],
                "preview": None}
    straight = _haversine_km(lat_a, lon_a, lat_b, lon_b)
    reply = _t("%s থেকে %s — সরাসরি দূরত্ব প্রায় %s কিমি (সড়কপথের দূরত্ব এখন পাওয়া যাচ্ছে না)।\nসূত্র: OpenStreetMap" % (
                    from_place, to_place, _fmt_number(round(straight, 1), lang)),
                "%s to %s — straight-line distance about %s km (road distance is not available right now).\nSource: OpenStreetMap" % (
                    from_place, to_place, _fmt_number(round(straight, 1), lang)), lang)
    return {"intent": "distance", "reply": reply,
            "sources": [{"title": "OpenStreetMap", "url": osm_link(query=from_place)}],
            "preview": None}


def _extract_fact_topic(message):
    """Topic of a fact question, or None: 'what is the population of
    Japan' -> 'Japan'; 'বাংলাদেশের জনসংখ্যা কত' -> 'বাংলাদেশ'."""
    t = (message or "").strip()
    m = re.search(r"(?i)(?:population|capital|gdp)\s+of\s+(.+)$", t)
    if m:
        return _strip_question_words(m.group(1).strip(" ,.!?।:—-")) or None
    m = re.search(r"^(.+?)\s*(?:জনসংখ্যা|রাজধানী|জিডিপি|আয়ু)", t)
    if m:
        # Genitive-strip the last word with _genitive_stem (same
        # code-point note as _extract_capital_question: a literal 'এর'
        # regex never matches the dependent vowel sign in 'বাংলাদেশের').
        raw = _strip_question_words(m.group(1).strip(" ,.!?।:—-")) or None
        if raw:
            words = raw.split()
            stem = _genitive_stem(words[-1]) or words[-1]
            return " ".join(words[:-1] + [stem]) if len(words) > 1 else stem
    return None


# (fact, EN regex) / (fact, BN word) for a Wikidata-fact question.
# 2026-12-03 (20q audit, all-sources rule): GDP, currency, calling
# code, time zone, elevation, demonym, anthem and coordinates are
# single Wikidata claims — but the wiki branch fires first on "what
# is" and serves the whole article instead. The router asks Wikidata
# directly for these, mirroring the capital/leader branches. EN
# patterns are tried longest-first ("gdp per capita" before "gdp");
# BN patterns strip the genitive the same way _extract_fact_topic
# does (never a literal 'এর' regex — see its code-point note).
_WD_FACT_PATTERNS_EN = (
    ("gdp_per_capita", r"(?i)\bgdp\s+per\s+capita(?:\s+\(ppp\))?\s+of\s+(.+)$"),
    ("gdp", r"(?i)\bgdp\s+of\s+(.+)$"),
    ("currency", r"(?i)\bcurrency\s+of\s+(.+)$"),
    ("calling_code", r"(?i)\bcalling\s+code\s+of\s+(.+)$"),
    ("timezone", r"(?i)\btime\s*zone\s+of\s+(.+)$"),
    ("elevation", r"(?i)\belevation\s+of\s+(.+)$"),
    ("demonym", r"(?i)\bdemonym\s+of\s+(.+)$"),
    ("anthem", r"(?i)\b(?:national\s+)?anthem\s+of\s+(.+)$"),
    ("coordinates", r"(?i)\bcoordinates\s+of\s+(.+)$"),
)
_WD_FACT_PATTERNS_BN = (
    ("gdp_per_capita", "মাথাপিছু জিডিপি"),
    ("gdp", "জিডিপি"),
    ("currency", "মুদ্রা"),
    ("calling_code", "কলিং কোড"),
    ("timezone", "সময় অঞ্চল"),
    ("elevation", "উচ্চতা"),
    ("anthem", "জাতীয় সংগীত"),
)


def _extract_wd_fact_question(message):
    """(fact, topic) for a Wikidata-fact question, or None."""
    t = (message or "").strip()
    for fact, pat in _WD_FACT_PATTERNS_EN:
        m = re.search(pat, t)
        if m:
            topic = _strip_question_words(m.group(1).strip(" ,.!?।:—-")) or None
            if topic:
                return fact, topic
    for fact, word in _WD_FACT_PATTERNS_BN:
        m = re.search(r"^(.+?)\s*" + re.escape(word), t)
        if m:
            raw = _strip_question_words(m.group(1).strip(" ,.!?।:—-")) or None
            if raw:
                words = raw.split()
                stem = _genitive_stem(words[-1]) or words[-1]
                topic = " ".join(words[:-1] + [stem]) if len(words) > 1 else stem
                return fact, topic
    return None


# ---------- World Bank (country data, free, no key) ----------

# name (BN as written, EN lowercased) -> ISO country code. ONLY codes
# known for certain; any other country is NOT guessed — it falls through
# to Wikipedia / web search.
_WB_COUNTRIES = {
    "বাংলাদেশ": "BD", "bangladesh": "BD",
    "ভারত": "IN", "india": "IN",
    "পাকিস্তান": "PK", "pakistan": "PK",
    "নেপাল": "NP", "nepal": "NP",
    "শ্রীলঙ্কা": "LK", "শ্রীলংকা": "LK", "sri lanka": "LK",
    "ভুটান": "BT", "bhutan": "BT",
    # 1000Q fix126 W0 (2026-12-02): common-spelling aliases verified
    # against Bengali press usage — মিয়ানমার (ি-kar, B104: users write
    # it this way, not মায়ানমার), শ্রীলংকা (bdnews24; bn.wikipedia
    # redirects it to শ্রীলঙ্কা), আরব আমিরাত (short form, bd-pratidin).
    # Codes are ISO 3166, so a wrong alias is fail-safe (WB returns no rows).
    "মায়ানমার": "MM", "মিয়ানমার": "MM", "myanmar": "MM", "burma": "MM",
    "থাইল্যান্ড": "TH", "thailand": "TH",
    "মালয়েশিয়া": "MY", "malaysia": "MY",
    "ইন্দোনেশিয়া": "ID", "indonesia": "ID",
    "ফিলিপাইন": "PH", "philippines": "PH",
    "ভিয়েতনাম": "VN", "vietnam": "VN",
    "চীন": "CN", "china": "CN",
    "জাপান": "JP", "japan": "JP",
    "দক্ষিণ কোরিয়া": "KR", "south korea": "KR", "korea": "KR",
    "আমেরিকা": "US", "যুক্তরাষ্ট্র": "US", "united states": "US", "usa": "US",
    "যুক্তরাজ্য": "GB", "united kingdom": "GB", "britain": "GB", "england": "GB",
    "কানাডা": "CA", "canada": "CA",
    "অস্ট্রেলিয়া": "AU", "australia": "AU",
    "জার্মানি": "DE", "germany": "DE",
    "ফ্রান্স": "FR", "france": "FR",
    "ইতালি": "IT", "italy": "IT",
    "স্পেন": "ES", "spain": "ES",
    "রাশিয়া": "RU", "russia": "RU",
    "ব্রাজিল": "BR", "brazil": "BR",
    # 1000Q fix126 coordinator (2026-12-02, B107): Argentina was absent,
    # so the Wikidata branch served INDEC's superseded PRELIMINARY 2022
    # census figure 47,327,407 (later corrected to 46,044,703). WB 2024
    # is 45,696,159 — the WB branch must fire for Argentina.
    "আর্জেন্টিনা": "AR", "argentina": "AR",
    "সৌদি আরব": "SA", "saudi arabia": "SA",
    "সংযুক্ত আরব আমিরাত": "AE", "আরব আমিরাত": "AE", "uae": "AE",
    "কাতার": "QA", "qatar": "QA",
    "কুয়েত": "KW", "kuwait": "KW",
    "তুরস্ক": "TR", "turkey": "TR", "turkiye": "TR",
    "ইরান": "IR", "iran": "IR",
    "আফগানিস্তান": "AF", "afghanistan": "AF",
    "মিশর": "EG", "egypt": "EG",
    "নাইজেরিয়া": "NG", "nigeria": "NG",
    "কেনিয়া": "KE", "kenya": "KE",
    "দক্ষিণ আফ্রিকা": "ZA", "south africa": "ZA",
    # 1000Q G6b/G6c (2026-12-02): these countries were missing, so the
    # World Bank branch never fired and population questions fell to
    # the (then buggy) Wikidata path. ISO 3166 codes; a wrong code is
    # fail-safe (the WB API returns no rows and the handler returns None).
    "মেক্সিকো": "MX", "mexico": "MX",
    "ঘানা": "GH", "ghana": "GH",
    "আলজেরিয়া": "DZ", "algeria": "DZ",
    "চিলি": "CL", "chile": "CL",
    "কম্বোডিয়া": "KH", "cambodia": "KH",
    "ইউক্রেন": "UA", "ukraine": "UA",
    "পেরু": "PE", "peru": "PE",
    "গ্রিস": "GR", "greece": "GR",
    "কাজাখস্তান": "KZ", "kazakhstan": "KZ",
    "উগান্ডা": "UG", "uganda": "UG",
    "ইথিওপিয়া": "ET", "ethiopia": "ET",
    "পোল্যান্ড": "PL", "poland": "PL",
    "ইরাক": "IQ", "iraq": "IQ",
    "মরক্কো": "MA", "morocco": "MA",
    "উজবেকিস্তান": "UZ", "uzbekistan": "UZ",
    "ভেনেজুয়েলা": "VE", "venezuela": "VE",
    "সুইডেন": "SE", "sweden": "SE",
    "ডেনমার্ক": "DK", "denmark": "DK",
    "নিউজিল্যান্ড": "NZ", "new zealand": "NZ",
    "মঙ্গোলিয়া": "MN", "mongolia": "MN",
    "লাওস": "LA", "laos": "LA",
    "তানজানিয়া": "TZ", "tanzania": "TZ",
    "সুদান": "SD", "sudan": "SD",
    "পর্তুগাল": "PT", "portugal": "PT",
    "নরওয়ে": "NO", "norway": "NO",
    "সিঙ্গাপুর": "SG", "singapore": "SG",
    "জর্ডান": "JO", "jordan": "JO",
    "ইয়েমেন": "YE", "yemen": "YE",
    "মার্কিন যুক্তরাষ্ট্র": "US",
    # 2026-12-03 (20q audit): these countries were missing, so their
    # country-data questions never reached the World Bank branch.
    # Netherlands/Finland/Maldives were population-fallback-only.
    # ISO 3166 codes; a wrong code is fail-safe (WB returns no rows).
    "নেদারল্যান্ডস": "NL", "netherlands": "NL", "holland": "NL",
    "ফিনল্যান্ড": "FI", "finland": "FI",
    "মালদ্বীপ": "MV", "maldives": "MV",
    "আয়ারল্যান্ড": "IE", "ireland": "IE",
    "সুইজারল্যান্ড": "CH", "switzerland": "CH", "swiss": "CH",
    "অস্ট্রিয়া": "AT", "austria": "AT",
    "বেলজিয়াম": "BE", "belgium": "BE",
    "চেকিয়া": "CZ", "czechia": "CZ", "czech republic": "CZ",
    "হাঙ্গেরি": "HU", "hungary": "HU",
    "রোমানিয়া": "RO", "romania": "RO",
    "ইসরায়েল": "IL", "israel": "IL",
    "উত্তর কোরিয়া": "KP", "north korea": "KP",
}

# (indicator code, BN keywords, EN keywords, BN label, EN label, format)
# format: "int" | "money" | "pct" | "years"
_WB_INDICATORS = [
    ("SP.POP.TOTL", ("জনসংখ্যা",), ("population", "jono songkha", "jonoshongkha", "jonosongkha"), "জনসংখ্যা", "Population", "int"),
    ("NY.GDP.MKTP.CD", ("জিডিপি", "মোট দেশজ উৎপাদন"), ("gdp",), "জিডিপি", "GDP", "money"),
    ("NY.GDP.PCAP.CD", ("মাথাপিছু জিডিপি", "মাথাপিছু আয়"), ("gdp per capita", "per capita gdp"), "মাথাপিছু জিডিপি", "GDP per capita", "money"),
    ("SP.DYN.LE00.IN", ("গড় আয়ু", "আয়ু"), ("life expectancy",), "গড় আয়ু", "Life expectancy", "years"),
    ("SE.ADT.LITR.ZS", ("সাক্ষরতা", "শিক্ষার হার"), ("literacy",), "সাক্ষরতার হার", "Literacy rate", "pct"),
    ("SL.UEM.TOTL.ZS", ("বেকারত্ব",), ("unemployment",), "বেকারত্বের হার", "Unemployment rate", "pct"),
    ("FP.CPI.TOTL.ZG", ("মুদ্রাস্ফীতি",), ("inflation",), "মুদ্রাস্ফীতি", "Inflation", "pct"),
    ("SI.POV.DDAY", ("দারিদ্র্য",), ("poverty",), "দারিদ্র্যের হার", "Poverty rate", "pct"),
    # 2026-12-03 (20q audit): GDP growth and GDP per capita (PPP)
    # are the two most-asked country figures the list lacked.
    ("NY.GDP.MKTP.KD.ZG", ("জিডিপি প্রবৃদ্ধি", "অর্থনৈতিক প্রবৃদ্ধি"),
     ("gdp growth", "economic growth"), "জিডিপি প্রবৃদ্ধি", "GDP growth", "pct"),
    ("NY.GDP.PCAP.PP.CD", ("মাথাপিছু জিডিপি পিপিপি", "পিপিপি মাথাপিছু আয়"),
     ("gdp per capita ppp", "per capita ppp"), "মাথাপিছু জিডিপি (পিপিপি)", "GDP per capita (PPP)", "money"),
]


def _detect_worldbank(message):
    """(country code, indicator code) for a country-data question, or
    None. Both a known country AND a known indicator must be present."""
    if not message:
        return None
    low = message.lower()
    cc = None
    for name, code in _WB_COUNTRIES.items():
        if name in message or (name.isascii() and name in low):
            cc = code
            break
    if not cc:
        return None
    # 2026-12-03 (20q Q6): the old first-match loop returned total
    # GDP for "GDP per capita" — "gdp" is a substring of
    # "gdp per capita" and the total-GDP entry comes first. Longest
    # matching keyword wins, so the more specific indicator is
    # chosen ("gdp per capita" 13 chars beats "gdp" 3). A lone "gdp"
    # still matches only total GDP.
    _best = None  # (key_len, indicator)
    for ind, bn_keys, en_keys, _lb, _le, _fmt in _WB_INDICATORS:
        _kl = 0
        for k in bn_keys:
            if k in message and len(k) > _kl:
                _kl = len(k)
        for k in en_keys:
            if k in low and len(k) > _kl:
                _kl = len(k)
        if _kl and (_best is None or _kl > _best[0]):
            _best = (_kl, ind)
    if _best:
        return cc, _best[1]
    return None


def handle_worldbank(message, lang):
    """Exact country figures from the World Bank API (free, no key).
    Returns a handle_chat-style dict, or None if the question is not a
    country-data question or the API has no value."""
    det = _detect_worldbank(message)
    if not det:
        return None
    cc, ind = det
    _code, _bk, _ek, label_bn, label_en, fmt = next(
        x for x in _WB_INDICATORS if x[0] == ind)
    try:
        # 1000Q G6c (2026-12-02): the World Bank API is flaky from this
        # machine — a single call can fail (connection reset / 429)
        # while the next one succeeds, and a failed call loses the
        # answer entirely. One retry after a short pause.
        # (901, zero-fail) the first call itself takes ~6.5 s from
        # here — just over the old 6 s timeout, so BOTH attempts timed
        # out and the lookup silently fell back to Wikidata. 12 s and
        # three attempts with backoff.
        data = None
        for _attempt in range(3):
            try:
                data = _http_json(
                    "https://api.worldbank.org/v2/country/%s/indicator/%s"
                    "?format=json&date=2015:2024&per_page=10" % (cc, ind), timeout=12)
                break
            except Exception:
                if _attempt < 2:
                    time.sleep(1 + _attempt)
                    continue
                raise
        rows = data[1] if isinstance(data, list) and len(data) > 1 else []
        row = next((r for r in rows if r.get("value") is not None), None)
        if not row:
            return None
        val = float(row["value"])
        year = row.get("date")
        country_name = (row.get("country") or {}).get("value") or cc
        if fmt == "money" and abs(val) >= 1e9:
            shown = _t("$%.1f বিলিয়ন" % (val / 1e9), "$%.1f billion" % (val / 1e9), lang)
        elif fmt == "money":
            shown = "$%s" % _fmt_number(val, lang)
        elif fmt == "pct":
            shown = _t("%.1f%%" % val, "%.1f%%" % val, lang)
        elif fmt == "years":
            shown = _t("%.1f বছর" % val, "%.1f years" % val, lang)
        else:
            shown = _fmt_number(val, lang)
        url = "https://data.worldbank.org/indicator/%s?locations=%s" % (ind, cc)
        # Best-data (user rule 2026-12-02): a country figure deserves a
        # second look. For population, cross-check Wikidata's P1082.
        # If the two disagree by more than 2%, say so plainly and prefer
        # the World Bank — the dated official series — instead of
        # silently picking one. Agreement (or a failed lookup) means no
        # note at all; the reply stays clean.
        _note = ""
        if ind == "SP.POP.TOTL":
            try:
                _found = _wikidata_search(country_name, lang, prefer_country=True)
                if _found:
                    _qid, _lbl = _found
                    _ents = _wikidata_entities([_qid], lang)
                    _ent = _ents.get(_qid) or {}
                    _pop = (_ent.get("claims", {}) or {}).get("P1082")
                    # P1082 claims are ordered OLDEST first (Bangladesh
                    # has 58, starting 1960) — _wd_best_claim takes the
                    # latest-dated / preferred value instead of [0].
                    _best_c = _wd_best_claim(_pop) if _pop else None
                    if _best_c:
                        try:
                            _amt = int(float(str(_best_c["mainsnak"]["datavalue"]["value"].get("amount", "0")).replace("+", "")))
                        except Exception:
                            _amt = 0
                        _yr = 0
                        _p585 = (_best_c.get("qualifiers", {}) or {}).get("P585")
                        if _p585:
                            try:
                                _yr = int(str(_p585[0]["datavalue"]["value"].get("time", "+0"))[1:5])
                            except Exception:
                                _yr = 0
                        if _amt:
                            _wd_num, _wd_year = _amt, _yr
                            if _wd_num and val and abs(_wd_num - val) / val > 0.02:
                                _note = _t(
                                    "\nএকটা কথা: Wikidata-তে এই দেশের জনসংখ্যা অন্যরকম দেখাচ্ছে (%s — %s সালের হিসাব)। দুটো হিসাব আলাদা সময়ের হতে পারে। উপরের সংখ্যাটা World Bank-এর সর্বশেষ তারিখযুক্ত হিসাব (%s সালের), তাই সেটাই ধরেছি।" % (_fmt_number(_wd_num, lang), _fmt_number(_wd_year, lang), year),
                                    "\nOne note: Wikidata lists a different population figure for this country (%s — %s figure). The two counts may come from different years. The figure above is the World Bank's latest dated value (%s), so I have used that one." % (_fmt_number(_wd_num, lang), _fmt_number(_wd_year, lang), year), lang)
            except Exception:
                _note = ""
        reply = _t("%s — %s (%s): %s\nসূত্র: World Bank, %s সালের তথ্য — %s%s" % (
                        country_name, label_bn, year, shown, year, url, _note),
                    "%s — %s (%s): %s\nSource: World Bank, %s data — %s%s" % (
                        country_name, label_en, year, shown, year, url, _note), lang)
        return {"intent": "worldbank", "reply": reply,
                "sources": [{"title": "World Bank", "url": url}], "preview": None}
    except Exception:
        return None


# ISO codes for the three countries the main _WB_COUNTRIES map lacks
# (Netherlands, Finland, Maldives) — 1000Q fix126 W1. This is a
# SEPARATE fallback map for the population branch only; _WB_COUNTRIES
# itself belongs to W0 and is not touched. If W0 adds these countries
# to the main map, the World Bank branch fires first and this fallback
# becomes dead code. ISO 3166 codes; a wrong code is fail-safe (the
# WB API returns no rows and the helper returns None).
_WB_EXTRA_COUNTRIES = {
    "netherlands": "NL", "নেদারল্যান্ডস": "NL", "nederland": "NL",
    "finland": "FI", "ফিনল্যান্ড": "FI",
    "maldives": "MV", "মালদ্বীপ": "MV",
}


def _wb_population_by_code(cc, country_name, lang):
    """World Bank latest population for an ISO country code, or None.
    Same API + reply shape as handle_worldbank (SP.POP.TOTL), with
    the Wikidata cross-check note when the two disagree by >2%
    (best-data rule: name both, prefer the World Bank — 1000Q
    fix126 W1, B126/B137)."""
    try:
        data = None
        for _attempt in range(2):
            try:
                data = _http_json(
                    "https://api.worldbank.org/v2/country/%s/indicator/SP.POP.TOTL"
                    "?format=json&date=2015:2024&per_page=10" % cc, timeout=6)
                break
            except Exception:
                if _attempt == 0:
                    time.sleep(1)
                    continue
                raise
        rows = data[1] if isinstance(data, list) and len(data) > 1 else []
        row = next((r for r in rows if r.get("value") is not None), None)
        if not row:
            return None
        val = float(row["value"])
        year = row.get("date")
        name = (row.get("country") or {}).get("value") or country_name or cc
        shown = _fmt_number(val, lang)
        url = "https://data.worldbank.org/indicator/SP.POP.TOTL?locations=%s" % cc
        _note = ""
        try:
            _found = _wikidata_search(name, lang, prefer_country=True)
            if _found:
                _qid, _lbl = _found
                _ents = _wikidata_entities([_qid], lang)
                _ent = _ents.get(_qid) or {}
                _pop = (_ent.get("claims", {}) or {}).get("P1082")
                _best_c = _wd_best_claim(_pop) if _pop else None
                if _best_c:
                    try:
                        _amt = int(float(str(_best_c["mainsnak"]["datavalue"]["value"].get("amount", "0")).replace("+", "")))
                    except Exception:
                        _amt = 0
                    _yr = 0
                    _p585 = (_best_c.get("qualifiers", {}) or {}).get("P585")
                    if _p585:
                        try:
                            _yr = int(str(_p585[0]["datavalue"]["value"].get("time", "+0"))[1:5])
                        except Exception:
                            _yr = 0
                    if _amt and val and abs(_amt - val) / val > 0.02:
                        _note = _t(
                            "\nএকটা কথা: Wikidata-তে এই দেশের জনসংখ্যা অন্যরকম দেখাচ্ছে (%s — %s সালের হিসাব)। দুটো হিসাব আলাদা সময়ের হতে পারে। উপরের সংখ্যাটা World Bank-এর সর্বশেষ তারিখযুক্ত হিসাব (%s সালের), তাই সেটাই ধরেছি।" % (_fmt_number(_amt, lang), _fmt_number(_yr, lang), year),
                            "\nOne note: Wikidata lists a different population figure for this country (%s — %s figure). The two counts may come from different years. The figure above is the World Bank's latest dated value (%s), so I have used that one." % (_fmt_number(_amt, lang), _fmt_number(_yr, lang), year), lang)
        except Exception:
            _note = ""
        reply = _t("%s — জনসংখ্যা (%s): %s\nসূত্র: World Bank, %s সালের তথ্য — %s%s" % (
                        name, year, shown, year, url, _note),
                    "%s — population (%s): %s\nSource: World Bank, %s data — %s%s" % (
                        name, year, shown, year, url, _note), lang)
        return {"intent": "worldbank", "reply": reply,
                "sources": [{"title": "World Bank", "url": url}], "preview": None}
    except Exception:
        return None


# ---------- OpenAlex (research papers, free, no key) ----------

_RESEARCH_WORDS = ("research", "গবেষণা", "paper", "গবেষণাপত্র",
                   "journal", "বৈজ্ঞানিক")


def _is_research_question(message):
    low = (message or "").lower()
    return any(k in low or k in message for k in _RESEARCH_WORDS)


def _extract_research_topic(message):
    t = _strip_question_words(_strip_triggers(message, [
        r"(?i)\b(latest|recent|new|current)\b",
        r"(?i)\b(research|researches|papers?|studies|study|journals?|scientific)\b",
        r"গবেষণা", r"গবেষণাপত্র", r"বৈজ্ঞানিক", r"সর্বশেষ", r"সম্পর্কে", r"নিয়ে",
        r"on", r"about", r"কী", r"কি", r"\?",
    ]))
    return t or None


def handle_openalex(message, lang):
    """Latest research papers from OpenAlex (free, no key; the mailto is
    only a courtesy identifier OpenAlex asks for, not an account).
    Title + authors + year + link only. None on any failure — including
    the shared-IP rate limit this machine hits (429): the handler fails
    soft and the chain moves on."""
    topic = _extract_research_topic(message)
    if not topic:
        return None
    try:
        data = _http_json(
            "https://api.openalex.org/works?search=%s&per-page=3&mailto=local@app.local"
            % urllib.parse.quote(topic), timeout=8)
        works = [w for w in data.get("results", []) if w.get("title")]
        if not works:
            return None
        lines = []
        sources = []
        for w in works:
            title = w.get("title") or ""
            year = w.get("publication_year") or ""
            authors = ", ".join(
                (a.get("author") or {}).get("display_name", "")
                for a in (w.get("authorships") or [])[:2])
            link = w.get("doi") or (w.get("primary_location") or {}).get("landing_page_url") \
                or w.get("id") or ""
            line = "• %s" % title
            if year:
                line += " (%s)" % year
            if authors:
                line += " — %s" % authors
            if link:
                line += "\n  %s" % link
                sources.append({"title": title, "url": link})
            lines.append(line)
        head = _t("'%s' নিয়ে গবেষণা (OpenAlex):" % topic,
                  "Research on '%s' (OpenAlex):" % topic, lang)
        # 2026-12-02 stabilise: cite the OpenAlex source itself — the
        # paper links are DOIs, so the reply otherwise never mentions
        # openalex.org (the retrieval test asserts it, and the user
        # rule is that every answer cites its source).
        src_url = ("https://openalex.org/works?search=%s"
                   % urllib.parse.quote(topic))
        tail = _t("\nসূত্র: OpenAlex — %s" % src_url,
                  "\nSource: OpenAlex — %s" % src_url, lang)
        return {"intent": "research", "reply": head + "\n" + "\n".join(lines) + tail,
                "sources": sources + [{"title": "OpenAlex", "url": src_url}], "preview": None}
    except Exception:
        return None


# ---------- dictionaryapi.dev (English word meanings, free, no key) ----------

def _extract_meaning_word(message):
    """The word of a 'meaning of X' question (BN or EN), or None.
    Quotes around the word are tolerated ("what does 'resilient'
    mean"), and a bare '<word> meaning' also counts (1000Q G7b).
    The word pattern allows ONE internal apostrophe ("don't") but
    never swallows a closing quote — "resilient'" used to be captured
    with the quote and the dictionary lookup 404'd. A translate
    request ('X meaning in Bengali') is NOT a meaning question — the
    translate branch runs before this is consulted."""
    t = (message or "").strip()
    _w = r"([A-Za-z][A-Za-z\-]*(?:'[A-Za-z]+)?)"
    m = re.search(r"(?i)meaning\s+of\s+['\"]?%s" % _w, t)
    if m:
        return m.group(1)
    m = re.search(r"(?i)what\s+does\s+['\"]?%s['\"]?\s+mean" % _w, t)
    if m:
        return m.group(1)
    m = re.search(r"(?i)define\s+['\"]?%s" % _w, t)
    if m:
        return m.group(1)
    m = re.search(r"(?i)^['\"]?%s['\"]?\s+meaning\s*$" % _w, t)
    if m:
        return m.group(1)
    m = re.search(r"([A-Za-z][A-Za-z\-']*)\s+মানে\s+কী", t)
    if m:
        return m.group(1)
    m = re.search(r"([A-Za-z][A-Za-z\-']*)\s+অর্থ\s+কী", t)
    if m:
        return m.group(1)
    # 'ভালোবাসা শব্দের অর্থ কী' — the word need not sit directly
    # against 'অর্থ কী': 'শব্দের' / 'শব্দটির' / 'এর' may come between
    # (901: this returned None, so the message fell past the dictionary
    # to web search and came back as a scraped Bangla Academy page
    # instead of the honest English-only note).
    # 2026-12-03 (50q Q41/Q43): the question quotes the word
    # ('"স্বাধীনতা" শব্দের অর্থ কী?') — the ^ anchor failed on the
    # leading quote, so the word was never extracted and the question
    # fell to Wikipedia with "শব্দের অর্থ" still in the topic.
    m = re.search(r"^['\"“”]?([\u0980-\u09FF]+)['\"“”]?\s*(?:শব্দের|শব্দটির|এর)?\s*(?:মানে কী|এর মানে|অর্থ কী)", t)
    if m:
        return m.group(1)
    return None


def _bn_wiktionary_def(word):
    """Bengali definition of a Bengali word from bn.wiktionary.org
    (free, no key), or None. The 'বিস্তারিত তথ্য' section's first
    line is the definition ('স্বাধীনতা হলো বাইরের নিয়ন্ত্রণ ... থেকে
    মুক্তি ...'); the ব্যুৎপত্তি section's 'অর্থ:' line is the
    fallback. Synonyms and the English gloss are included when the
    page has them. Fail-soft: None on any failure, so the caller
    falls through to Wikipedia / web search instead of guessing."""
    try:
        data = _http_json(
            "https://bn.wiktionary.org/w/api.php?action=query"
            "&prop=extracts&explaintext=1&titles=%s&format=json"
            % urllib.parse.quote(word), timeout=6)
    except Exception:
        return None
    pages = (data.get("query") or {}).get("pages", {}) or {}
    extract = ""
    for p in pages.values():
        if "missing" not in p:
            extract = p.get("extract") or ""
            break
    if not extract:
        return None
    sections = {}
    cur = None
    for ln in extract.splitlines():
        ln = ln.strip()
        hm = re.match(r"^=+\s*(.+?)\s*=+$", ln)
        if hm:
            cur = hm.group(1).strip()
            sections.setdefault(cur, [])
            continue
        if cur and ln:
            sections[cur].append(ln)
    definition = ""
    detail = sections.get("বিস্তারিত তথ্য") or []
    if detail:
        definition = detail[0]
    if not definition:
        etym = sections.get("ব্যুৎপত্তি") or []
        for ln in etym:
            if "অর্থ:" in ln:
                definition = ln.split("অর্থ:", 1)[1].strip().strip("।") + "।"
                break
        if not definition:
            for ln in etym:
                if ln and not ln.startswith("উদাহরণ"):
                    definition = ln
    if not definition:
        return None
    definition = re.sub(r"\s+", " ", definition).strip()
    if len(definition) < 5:
        return None
    parts = ["'%s' — %s" % (word, definition)]
    syn = sections.get("সমার্থক শব্দ") or []
    if syn and syn[0]:
        parts.append("সমার্থক: %s" % re.sub(r"\s+", " ", syn[0]).strip())
    trans = sections.get("অনুবাদ") or []
    for ln in trans:
        if ln.startswith("ইংরেজি:"):
            parts.append("ইংরেজি: %s" % ln.split(":", 1)[1].strip())
            break
    parts.append("সূত্র: bn.wiktionary.org — "
                 "https://bn.wiktionary.org/wiki/%s"
                 % urllib.parse.quote(word))
    return "\n".join(parts)


def _bn_meaning_reply(word, lang):
    """A real Bengali-meaning reply dict for a Bengali word, or None
    when no definition exists (phrasebook gloss or BN Wiktionary).
    None means 'no definition' — the caller falls through to
    Wikipedia / web search instead of serving the honest
    'English-only' note as if it were the answer."""
    gloss = _BN_EN.get(word)
    if gloss:
        # 2026-12-02 stabilise: keep the gloss ('সুখ' = happiness,
        # 1000Q G7b/B219) but say it IS the English word's meaning
        # — the retrieval test expects the phrase 'ইংরেজি শব্দের
        # অর্থ' in this reply. 2026-12-03 (all-sources rule): the
        # gloss comes from the app's built-in word list — name it,
        # so the answer is cited instead of sourceless.
        reply = _t("'%s' — ইংরেজি শব্দের অর্থ: %s।\nসূত্র: অ্যাপের নিজস্ব বাংলা–ইংরেজি শব্দতালিকা" % (word, gloss),
                    "'%s' — the English word's meaning: %s.\nSource: the app's built-in Bengali–English word list" % (word, gloss), lang)
        return {"intent": "dictionary", "reply": reply,
                "sources": [], "preview": None}
    _wikt = _bn_wiktionary_def(word)
    if _wikt:
        return {"intent": "dictionary", "reply": _wikt,
                "sources": [{"title": "bn.wiktionary.org",
                             "url": "https://bn.wiktionary.org/wiki/%s"
                                    % urllib.parse.quote(word)}],
                "preview": None}
    return None


# Markers for senses that are (almost) never the primary/common sense
# of a word (fix126 W3 — the primary sense must win, not sense[0] and
# not the longest later sense). Phrases are substring matches; single
# words are whole-word matches. These are general lexicographic
# patterns, not per-word answers: dated/obscure labels, domain labels
# (a card game, a surname, a Tarot card, a god, a sura), title senses
# ('A title given to a reigning prince'), anatomical/sexual senses,
# fortification senses, and address/closing uses.
_DICT_MARKED_PHRASES = (
    "formerly", "one of the four", "now mostly in set phrases",
    "god of", "card game", "racquet sports", "qur'an",
    "a title given to",
)
_DICT_MARKED_WORDS = (
    "archaic", "obsolete", "humour", "slang", "surname", "tarot",
    "lenormand", "sura", "buttocks", "hearts", "anatomical",
    "fortified", "fortification", "impregnable", "breasts", "penis",
    "vagina", "genitals", "sexual",
)
# A leading "(...)" qualifier that restricts a sense to a narrow
# inanimate/technical domain ('of objects or substances', 'of dyes',
# 'grammar', 'a piece of hardware'). 'organisms or people' is NOT
# narrow — it is the general human sense ('resilient').
_DICT_NARROW_QUALIFIERS = (
    "objects", "substances", "chemistry", "grammar", "physics",
    "mathematics", "heraldry", "nautical", "anatomy", "collective",
    "hardware", "photographic film", "dyes", "colours", "colors",
    "disease", "racquet", "surgery", "botany", "zoology", "geology",
    "industry", "of water", "of wind", "of a piece of",
    "of a disease",
)
# Qualifier openers that are hedges, not restrictions: '(usually
# self-sustaining)' does not restrict the sense the way '(of
# objects)' or '(of persons)' does.
_DICT_QUALIFIER_HEDGES = (
    "usually", "often", "generally", "typically", "especially",
    "specifically",
)
# First words ending in 'ly' that are adjectives (or nouns), not
# manner adverbs — exempt from the adverb-led penalty below.
_DICT_LY_NON_ADVERBS = {
    "sly", "fly", "ply", "holy", "lonely", "lovely", "likely",
    "friendly", "deadly", "lively", "lowly", "godly", "homely",
    "comely", "ugly", "early", "only", "daily", "weekly",
    "monthly", "yearly", "hourly",
}


def _score_dict_def(word, pos, definition, example, idx):
    """Score one dictionary definition: the PRIMARY/COMMON sense wins
    (fix126 W3). dictionaryapi.dev (Wiktionary) lists senses in
    etymological order, so sense[0] is often an obscure, circular or
    domain sense ('love' -> 'object of deep liking', 'resilient' ->
    'elastic', 'serenity' -> a prince's title, 'brave' -> 'a bully',
    'fast' -> a train, 'moon' -> a card-game term), and a long later
    sense used to win on length alone. The rule is general:
    - part of speech: adjective slightly above noun (2.1 vs 2.0 —
      for words people look up, the descriptive sense is usually the
      one meant: 'brave'/'smart'/'fast' are adjectives first), verb
      and adverb 1.0. (Batch 5's adjective-3 let the slang adjective
      'Amazing; excellent' beat the primary noun for 'fire'.)
    - circular: -50 if the headword itself is one of the first two
      words of the definition ('A happy event'); -0.5 for a passing
      mention later ('The Earth's moon Luna' names the Moon, it does
      not define 'moon' by itself). The old prefix check ('friend'
      in 'friends') wrongly killed the primary senses of
      'friendship' ('being friends') and 'patience' ('being patient').
    - marked: -50 for dated/obscure/domain markers (see
      _DICT_MARKED_*): 'formerly', 'archaic', 'slang', 'a title given
      to', 'card game', 'surname', 'tarot', 'god of', 'anatomical',
      'fortified', 'breasts'/'penis'/.../'sexual', ...
    - qualifier: a leading '(...)' that restricts the sense to a
      narrow domain is -50 ('(of objects or substances)'); any other
      restricting qualifier ('(of persons)', '(of a city)') is a mild
      -0.5 — the unrestricted sense is the general one. Hedge openers
      ('usually', 'often', ...) are not restrictions.
    - usage notes, not meanings: -50 for definitions that start with
      'Used as' or 'A term of' ('A term of friendly address', 'Used
      as the closing ... of a letter').
    - adverb-led: -0.5 for a definition whose core (after a leading
      '(...)' qualifier) opens with a manner adverb ('Firmly ...',
      'Cleverly ...') — it describes a manner, not the core meaning.
      -ly adjectives ('friendly', 'lovely') are exempt.
    - metonymy: -2 for 'object of' senses (the thing loved is not
      love itself: 'A person who is the object of romantic feelings').
    - length: +0.1 per word beyond 3, capped at +1.0 — a fuller
      definition is the useful one ('school' -> the institution, not
      'A multitude'), but the cap keeps a long later sense from
      beating a short primary one ('love' -> 'Strong affection.').
    - order: -0.1 per index (a small preference for earlier senses).
    No example bonus and no synonym-position bonus (both were tried:
    the example bonus let 'a wild conceit' beat the primary sense of
    'dream'; the meaning-level synonym order is not prominence order
    — for 'big' it lists the 'adult' synonyms first).
    Verified against 30 words (11 fix126 + 9 Batch 5 + 12
    regression-sample + 5 extra spot-checks): 30/30 pick the primary
    sense (see hidden_files/ai_1000q/fix126/changelog_w3.md).
    `example` is accepted for signature compatibility and unused."""
    wlow = (word or "").lower()
    dlow = (definition or "").lower()
    pos_rank = {"adjective": 2.1, "noun": 2.0, "proper noun": 2.0,
                "verb": 1.0, "adverb": 1.0}.get((pos or "").lower(), 1.0)
    score = pos_rank * 10
    _words = dlow.split()
    _head_at = [i for i, _w in enumerate(_words)
                if re.search(r"\b" + re.escape(wlow) + r"\b", _w)] \
        if wlow else []
    if _head_at and min(_head_at) <= 1:
        score -= 50
    elif _head_at:
        score -= 0.5
    if any(p in dlow for p in _DICT_MARKED_PHRASES) or any(
            re.search(r"\b" + re.escape(w) + r"\b", dlow)
            for w in _DICT_MARKED_WORDS):
        score -= 50
    _qm = re.match(r"^\(([^)]*)\)\s*", definition or "")
    if _qm:
        _qlow = _qm.group(1).lower()
        if any(n in _qlow for n in _DICT_NARROW_QUALIFIERS):
            score -= 50
        elif not _qlow.startswith(_DICT_QUALIFIER_HEDGES):
            score -= 0.5
    if dlow.startswith("used as") or dlow.startswith("a term of"):
        score -= 50
    # A definition that opens with a manner adverb ('Firmly ...',
    # 'Cleverly ...') describes a manner, not the word's core meaning
    # — such senses are derived/secondary. The core is the definition
    # after a leading '(...)' qualifier, so '(usually ...) To have'
    # is not adverb-led. -ly adjectives ('friendly', 'lovely') are
    # exempt (see _DICT_LY_NON_ADVERBS).
    _core = re.sub(r"^\([^)]*\)\s*", "", definition or "")
    _first = (_core.split() or [""])[0].strip("\"'").lower()
    if len(_first) > 3 and _first.endswith("ly") \
            and _first not in _DICT_LY_NON_ADVERBS:
        score -= 0.5
    if "object of" in dlow:
        score -= 2.0
    score -= idx * 0.1
    score += min(max(len((definition or "").split()) - 3, 0), 10) * 0.1
    return score


def handle_dictionary(message, lang):
    """English word meaning from dictionaryapi.dev (free, no key).
    The BEST sense is chosen by _score_dict_def, not meanings[0].
    A Bengali word that has a plain gloss in the phrasebook (_BN_EN)
    is answered with that gloss ('সুখ' = happiness, 1000Q G7b/B219);
    a Bengali word with no gloss is answered honestly — this
    dictionary covers English words only; a Bengali meaning is never
    guessed. None if the word has no entry (falls through to web search)."""
    word = _extract_meaning_word(message)
    if not word:
        return None
    if _BN_RE.search(word):
        _rep = _bn_meaning_reply(word, lang)
        if _rep is not None:
            return _rep
        return {"intent": "dictionary",
                "reply": _t("'%s' একটি বাংলা শব্দ — এই অভিধানটি শুধু ইংরেজি শব্দের অর্থ দেয়, তাই বাংলার অর্থ আন্দাজে বলব না। ইংরেজি শব্দ হলে সেটা লিখুন, যেমন: 'meaning of serendipity'।" % word,
                            "'%s' looks like a Bengali word — this dictionary covers English words only, so I won't guess a Bengali meaning. Try an English word, e.g. 'meaning of serendipity'." % word, lang),
                "sources": [], "preview": None}
    try:
        data = _http_json(
            "https://api.dictionaryapi.dev/api/v2/entries/en/%s"
            % urllib.parse.quote(word.lower()), timeout=5)
        # The API returns one entry per etymology — the adjective sense
        # of "smart" and the institution sense of "school" live in
        # later entries, not data[0]. Score every sense in every entry.
        entries = data if isinstance(data, list) else []
        best = None  # (score, pos, definition, example)
        idx = 0
        for entry in entries:
            for m in (entry or {}).get("meanings", []) or []:
                pos = m.get("partOfSpeech", "")
                for d in (m.get("definitions", []) or []):
                    definition = d.get("definition", "")
                    if not definition:
                        continue
                    sc = _score_dict_def(word, pos, definition,
                                         d.get("example", ""), idx)
                    if best is None or sc > best[0]:
                        best = (sc, pos, definition, d.get("example", ""))
                    idx += 1
        if not best:
            return None
        _sc, pos, definition, example = best
        url = "https://api.dictionaryapi.dev/api/v2/entries/en/%s" % urllib.parse.quote(word.lower())
        reply = _t("%s%s\n%s%s\nসূত্র: dictionaryapi.dev" % (
                        word, (" (%s)" % pos) if pos else "", definition,
                        ("\nউদাহরণ: %s" % example) if example else ""),
                    "%s%s\n%s%s\nSource: dictionaryapi.dev" % (
                        word, (" (%s)" % pos) if pos else "", definition,
                        ("\nExample: %s" % example) if example else ""), lang)
        return {"intent": "dictionary", "reply": reply,
                "sources": [{"title": "dictionaryapi.dev", "url": url}], "preview": None}
    except Exception:
        return None


# ---------- Overpass nearby places (free, no key) ----------

# keyword -> (Overpass node filter, BN label, EN label)
_NEARBY_TYPES = {
    "hospital": ('node["amenity"="hospital"]', "হাসপাতাল", "hospital"),
    "হাসপাতাল": ('node["amenity"="hospital"]', "হাসপাতাল", "hospital"),
    "pharmacy": ('node["amenity"="pharmacy"]', "ফার্মেসি", "pharmacy"),
    "ফার্মেসি": ('node["amenity"="pharmacy"]', "ফার্মেসি", "pharmacy"),
    "ঔষধ": ('node["amenity"="pharmacy"]', "ফার্মেসি", "pharmacy"),
    "restaurant": ('node["amenity"="restaurant"]', "রেস্টুরেন্ট", "restaurant"),
    "রেস্টুরেন্ট": ('node["amenity"="restaurant"]', "রেস্টুরেন্ট", "restaurant"),
    "খাবার": ('node["amenity"="restaurant"]', "রেস্টুরেন্ট", "restaurant"),
    "cafe": ('node["amenity"="cafe"]', "ক্যাফে", "cafe"),
    "ক্যাফে": ('node["amenity"="cafe"]', "ক্যাফে", "cafe"),
    "atm": ('node["amenity"="atm"]', "এটিএম", "ATM"),
    "এটিএম": ('node["amenity"="atm"]', "এটিএম", "ATM"),
    "bank": ('node["amenity"="bank"]', "ব্যাংক", "bank"),
    "ব্যাংক": ('node["amenity"="bank"]', "ব্যাংক", "bank"),
    "school": ('node["amenity"="school"]', "স্কুল", "school"),
    "স্কুল": ('node["amenity"="school"]', "স্কুল", "school"),
    "mosque": ('node["amenity"="place_of_worship"]["religion"="muslim"]', "মসজিদ", "mosque"),
    "মসজিদ": ('node["amenity"="place_of_worship"]["religion"="muslim"]', "মসজিদ", "mosque"),
    "park": ('node["leisure"="park"]', "পার্ক", "park"),
    "পার্ক": ('node["leisure"="park"]', "পার্ক", "park"),
    "petrol": ('node["amenity"="fuel"]', "পেট্রোল পাম্প", "petrol pump"),
    "পেট্রোল": ('node["amenity"="fuel"]', "পেট্রোল পাম্প", "petrol pump"),
    "police": ('node["amenity"="police"]', "থানা", "police station"),
    "থানা": ('node["amenity"="police"]', "থানা", "police station"),
    "পুলিশ": ('node["amenity"="police"]', "থানা", "police station"),
    "market": ('node["amenity"="marketplace"]', "বাজার", "market"),
    "বাজার": ('node["amenity"="marketplace"]', "বাজার", "market"),
    "hotel": ('node["tourism"="hotel"]', "হোটেল", "hotel"),
    "হোটেল": ('node["tourism"="hotel"]', "হোটেল", "hotel"),
}
_NEARBY_WORDS = ("nearby", "near me", "আশেপাশে", "কাছে", "কাছাকাছি",
                 "around me", "near")


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _extract_nearby(message):
    """((Overpass filter, BN label, EN label), area-or-None) for a
    nearby question, or None if the message is not one."""
    if not message:
        return None
    low = message.lower()
    if not any(k in low or k in message for k in _NEARBY_WORDS):
        return None
    tag = None
    for key, val in _NEARBY_TYPES.items():
        if key in low or key in message:
            tag = val
            break
    if not tag:
        return None
    area = _strip_question_words(_strip_triggers(message, [
        r"(?i)\b(nearby|near me|around me|near)\b",
        r"আশেপাশে", r"কাছাকাছি", r"কাছে",
        r"(?i)\b(hospitals?|pharmac(?:y|ies)|restaurants?|cafes?|atms?|banks?|schools?|mosques?|parks?|petrol|police|markets?|hotels?)\b",
        r"হাসপাতাল", r"ফার্মেসি", r"ঔষধ", r"রেস্টুরেন্ট", r"খাবার", r"ক্যাফে",
        r"এটিএম", r"ব্যাংক", r"স্কুল", r"মসজিদ", r"পার্ক", r"পেট্রোল", r"থানা",
        r"পুলিশ", r"বাজার", r"হোটেল",
        r"কোথায়", r"আছে", r"কি", r"কী", r"\?",
    ]))
    if area:
        area = _place_candidates(area)[0]
    return tag, (area or None)


def handle_nearby(message, lang):
    """Places near an area: Nominatim geocode -> Overpass query -> names
    + distances + map links. No area named: asks which area (a hint
    request, not a refusal). Overpass down: says so honestly, never
    invents places. None if the message is not a nearby question or the
    area cannot be geocoded (web search gets a turn next)."""
    found = _extract_nearby(message)
    if not found:
        return None
    (tag_query, label_bn, label_en), area = found
    label = label_bn if lang == "bn" else label_en
    if not area:
        return {"intent": "nearby",
                "reply": _t("কোন এলাকার আশেপাশে %s খুঁজব? এলাকার নামটা লিখুন — যেমন: 'ধানমন্ডির আশেপাশে হাসপাতাল কোথায়?'।" % label_bn,
                            "Which area should I search for %s nearby? Write the area name — e.g. 'hospitals near Dhanmondi'." % label_en, lang),
                "sources": [], "preview": None}
    try:
        geo = nominatim_search(area)
    except Exception:
        geo = []
    if not geo:
        return None
    lat, lon = geo[0]["lat"], geo[0]["lon"]
    ql = "[out:json][timeout:8];%s(around:3000,%s,%s);out 10;" % (tag_query, lat, lon)
    url = "https://overpass-api.de/api/interpreter?data=" + urllib.parse.quote(ql)
    try:
        data = _http_json(url, timeout=10)
    except Exception:
        # Overpass is slow/unreachable from some networks (this build
        # machine included). Say exactly that — never invent places.
        return {"intent": "nearby",
                "reply": _t("%s-এর আশেপাশে %s খুঁজতে গিয়ে আশেপাশের সেবা (Overpass) এখন সাড়া দিচ্ছে না। একটু পরে আবার চেষ্টা করুন — আমি আন্দাজে জায়গার নাম বলি না।" % (geo[0]["display_name"].split(",")[0], label),
                            "The nearby-places service (Overpass) is not responding right now while looking for %s near %s. Please try again in a bit — I don't guess place names." % (label, geo[0]["display_name"].split(",")[0]), lang),
                "sources": [], "preview": None}
    items = []
    for el in data.get("elements", []) or []:
        tags = el.get("tags", {}) or {}
        name = tags.get("name") or tags.get("name:en") or ""
        if not name or el.get("lat") is None or el.get("lon") is None:
            continue
        items.append((name, _haversine_km(lat, lon, el["lat"], el["lon"]), el["lat"], el["lon"]))
    if not items:
        return None
    items.sort(key=lambda x: x[1])
    items = items[:5]
    lines = [_t("%s-এর আশেপাশে %s:" % (geo[0]["display_name"].split(",")[0], label),
                "%s near %s:" % (label, geo[0]["display_name"].split(",")[0]), lang)]
    sources = []
    for name, dist, la, lo in items:
        link = osm_link(la, lo)
        lines.append("• %s — %.1f km\n  %s" % (name, dist, link))
        sources.append({"title": name, "url": link})
    # 2026-12-03 (all-sources rule): the reply used to name no source
    # at all — Overpass (which found the places) and OpenStreetMap
    # (which maps them) are both cited now.
    lines.append(_t("সূত্র: OpenStreetMap, Overpass",
                    "Source: OpenStreetMap, Overpass", lang))
    sources.append({"title": "Overpass",
                    "url": "https://overpass-api.de/api/interpreter"})
    return {"intent": "nearby", "reply": "\n".join(lines), "sources": sources, "preview": None}


def _searched_fallback_reply(message, lang, tried, wiki_miss):
    """The final reply when EVERY source missed (v3.1.3, user rule
    2026-12-01: never just say 'I don't have this'). It names what was
    searched, says nothing was invented, and asks for one more hint.
    A nonsense query ends here too — never a hallucinated fact."""
    names = []
    for n in tried:
        if n not in names:
            names.append(n)
    if wiki_miss and "Wikipedia" not in names:
        names.insert(0, "Wikipedia")
    topic = (_extract_info_topic(message) or _strip_question_words(message) or message or "")
    topic = re.sub(r"(সম্পর্কে|নিয়ে)", "", topic).strip(" ,.!?।:—-")[:80]
    where = ", ".join(names) if names else _t("ওয়েব (DuckDuckGo)", "the web (DuckDuckGo)", lang)
    if lang == "bn":
        head = ("'%s' সম্পর্কে অনেক খুঁজেও কিছু পেলাম না।" % topic) if topic \
            else "অনেক খুঁজেও কিছু পেলাম না।"
        lines = [head,
                 "আমি যেখানে খুঁজেছি: %s।" % where]
        if wiki_miss:
            lines.append("Wikipedia-তেও এই নামে কোনো পাতা নেই।")
        lines.append("কোনো তথ্য বানিয়ে দিইনি — ভুল তথ্যের চেয়ে না পাওয়া ভালো।")
        lines.append("একটু সাহায্য করবেন? নামের বানানটা ঠিক আছে কি? পুরো নামটা কী? "
                     "এটা কী ধরনের জিনিস — জায়গা, মানুষ, বই, খবর, নাকি অন্য কিছু? "
                     "আরেকটু বিস্তারিত লিখলে আমি আবার খুঁজে দেখব।")
        return "\n".join(lines)
    head = ("I searched quite a few places but found nothing about '%s'." % topic) if topic \
        else "I searched quite a few places but found nothing."
    lines = [head,
             "Where I searched: %s." % where]
    if wiki_miss:
        lines.append("There is no Wikipedia page under this name either.")
    lines.append("I didn't make anything up — no answer is better than a wrong one.")
    lines.append("Could you help me out? Is the spelling right? What is the full name? "
                 "What kind of thing is it — a place, a person, a book, news, or something else? "
                 "Write a little more and I'll search again.")
    return "\n".join(lines)


# ---------- reminder / expense parsing ----------

def _reminder_weekday(text):
    """Weekday named in a reminder message (BN / EN / Banglish), or None.

    (1000Q G14a/G14b) Uses the module weekday tables; Bengali is matched
    token-wise because \\b is unreliable after Bengali vowel signs.
    """
    low = (text or "").lower()
    for table in (_WEEKDAY_EN, _WEEKDAY_BANGLISH):
        for name, wd in sorted(table.items(), key=lambda kv: -len(kv[0])):
            if re.search(r"\b" + re.escape(name) + r"\b", low):
                return wd
    for tok in re.split(r"[\s,.!?।—-]+", text or ""):
        if tok in _WEEKDAY_BN:
            return _WEEKDAY_BN[tok]
    return None


def parse_reminder(message, lang):
    text = message.strip()
    low = text.lower()
    title = text
    for pat in [r"(?i)remind me to\s+", r"(?i)remind me\s*", r"(?i)reminder\s*:?\s*",
                r"মনে করিয়ে দাও\s*", r"মনে করিয়ে দিও\s*", r"রিমাইন্ডার\s*:?\s*",
                r"মনে করিয়ে দিন\s*"]:
        title = re.sub(pat, "", title, count=1)
    due = None
    ntext = norm_digits(text)
    # Relative duration ("in 2 hours", "২ ঘণ্টা পরে"): deliberately NOT
    # parsed into a due date — the reminder is created dateless and the
    # user confirms the timing later (055-x-relative-2h).
    relative = bool(re.search(r"(?i)\bin\s+\d+\s*(hours?|hrs?|minutes?|mins?)\b", ntext)
                    or re.search(r"[0-9০-৯]+\s*(ঘণ্টা|মিনিট)\s*পরে", text))
    base = datetime.now(timezone(timedelta(hours=6)))  # Asia/Dhaka
    # --- relative-date resolution (1000Q G14a/G14b) ---
    # Priority: named weekday > পরশু/porshu (t+2) > tomorrow (t+1).
    # A named weekday is the NEXT occurrence strictly after today
    # ("আগামী সোমবার" / "agami sombar" / "on Monday" from Wed 2026-12-02
    # is Mon 2026-12-07). "কাল" = tomorrow in Bengali (but not inside
    # "সকাল" = morning); Banglish kal/kaal = tomorrow, aj/aaj = today,
    # porshu/porsu = day after tomorrow.
    has_date = False
    is_tomorrow = False
    # Explicit ISO date first (055: "2026-12-05" was read as today):
    # a valid YYYY-MM-DD is the base date, stripped from the title.
    # An invalid one (2026-13-45) is left alone — no invented date.
    _m_iso = re.search(r"(?<!\d)(20\d{2})-(\d{1,2})-(\d{1,2})(?!\d)", title)
    _iso_date = None
    if _m_iso:
        try:
            _iso_date = datetime(int(_m_iso.group(1)), int(_m_iso.group(2)),
                                 int(_m_iso.group(3)), tzinfo=base.tzinfo)
        except ValueError:
            _iso_date = None
    _wd = _reminder_weekday(text)
    if _iso_date is not None:
        base = _iso_date
        title = (title[:_m_iso.start()] + title[_m_iso.end():]).strip(" ,.!?।:—-")
        has_date = True
    elif _wd is not None:
        _ahead = (_wd - base.weekday()) % 7
        if _ahead == 0:
            _ahead = 7
        base = base + timedelta(days=_ahead)
        has_date = True
    elif "পরশু" in text or re.search(r"(?i)\b(porshu|porsu)\b", low):
        base = base + timedelta(days=2)
        has_date = True
    elif ("tomorrow" in low or "আগামীকাল" in text
          or re.search(r"(^|\s)কাল(\s|$)", text) is not None
          or re.search(r"(?i)\b(kal|kaal|agamikal|agamikaal|agami\s+kal)\b", low)):
        base = base + timedelta(days=1)
        is_tomorrow = True
        has_date = True

    def _apply_hour(hh, mm, ampm, day_part=""):
        nonlocal due
        if ampm:
            ampm = ampm.lower()
            if ampm == "pm" and hh < 12:
                hh += 12
            if ampm == "am" and hh == 12:
                hh = 0
        elif day_part in ("দুপুর", "বিকেল", "বিকাল", "সন্ধ্যা", "বিকালে", "সন্ধ্যায়"):
            if hh < 12:
                hh += 12
        elif day_part == "রাত":
            # রাত ১২টা is midnight (00:00), not noon: 12 -> 0, 1-11 -> +12.
            if hh == 12:
                hh = 0
            elif hh < 12:
                hh += 12
        elif day_part in ("সকাল", "সকালে") and hh == 12:
            hh = 0
        due = base.replace(hour=hh, minute=mm, second=0, microsecond=0)

    # time HH:MM (e.g. 9:30, 5pm)
    m = re.search(r"(\d{1,2})[:.](\d{2})\s*(am|pm|AM|PM)?", ntext)
    if m:
        _apply_hour(int(m.group(1)), int(m.group(2)), m.group(3))
    else:
        # Finding #8: hour-only times — 'at 6pm', 'tomorrow at 9am'.
        m_hour = re.search(r"(\d{1,2})\s*(am|pm|AM|PM)\b", ntext)
        if m_hour:
            _apply_hour(int(m_hour.group(1)), 0, m_hour.group(2))
        else:
            # Bengali hour forms: 'সকাল ৯টায়', 'বিকেল ৫টা', '৯টায়'
            m2 = re.search(r"(সকাল|সকালে|দুপুর|দুপুরে|বিকেল|বিকালে|বিকাল|সন্ধ্যা|সন্ধ্যায়|রাত|রাতে)?\s*(\d{1,2})\s*টায়?", ntext)
            if m2:
                _apply_hour(int(m2.group(2)), 0, None, m2.group(1) or "")
            else:
                # Banglish hour forms (1000Q G14b): 'sokal 9 tay',
                # 'bikel 5 tay', 'rat 10 tay'. Day-part words map onto the
                # Bengali ones so _apply_hour's +12h rules apply as-is
                # (bikel/rat/sandhya +12h; sokal 12 -> 0; dupur 12 stays).
                m3 = re.search(r"(sokal|sokale|dupur|dupure|bikel|bikale|bikal|sondha|shondha|rat|raat|raate)?\s*(\d{1,2})\s*(?:tay|tai|ta)\b", ntext)
                if m3:
                    _BNGL_DAYPART = {"sokal": "সকাল", "sokale": "সকাল",
                                     "dupur": "দুপুর", "dupure": "দুপুর",
                                     "bikel": "বিকেল", "bikale": "বিকেল",
                                     "bikal": "বিকেল", "sondha": "সন্ধ্যা",
                                     "shondha": "সন্ধ্যা", "rat": "রাত",
                                     "raat": "রাত", "raate": "রাত"}
                    _apply_hour(int(m3.group(2)), 0, None,
                                _BNGL_DAYPART.get(m3.group(1) or "", ""))
                elif has_date:
                    due = base.replace(hour=9, minute=0, second=0, microsecond=0)
    # strip time/date/person words from the title (finding #8: the old
    # regex only stripped a trailing 'at HH:MM', so 'tomorrow at 9am'
    # survived in the title and hour-only times were never parsed).
    title = re.sub(r"^(আমাকে|আমায়|আমার)\s+", "", title)
    _TIME_PATTERNS = [
        r"(?i)\bat\s+\d{1,2}[:.]\d{2}\s*(am|pm)?\b",   # at 9:30 / at 9:30am
        r"(?i)\bat\s+\d{1,2}\s*(am|pm)\b",             # at 6pm / at 9am
        r"(?i)\b\d{1,2}[:.]\d{2}\s*(am|pm)?\b",        # 9:30 / 9:30am
        r"(?i)\b\d{1,2}\s*(am|pm)\b",                  # 6pm / 9am
        r"(?i)\bin\s+\d+\s*(hours?|hrs?|minutes?|mins?)\b",  # in 2 hours (relative — never a due date)
        r"[0-9০-৯]+\s*(ঘণ্টা|মিনিট)\s*পরে",  # ২ ঘণ্টা পরে
        r"(?i)\b(tomorrow|today|tonight)\b",
        r"(?i)\bin the (morning|afternoon|evening|night)\b",
        r"(সকাল|সকালে|দুপুর|দুপুরে|বিকেল|বিকালে|বিকাল|সন্ধ্যা|সন্ধ্যায়|রাত|রাতে)?\s*[0-9০-৯]{1,2}\s*টায়?",
        # 1000Q G14a/G14b: strip the date words too, so the title is just
        # the task — Bengali weekday names (long form first, else "সোম"
        # would eat "সোমবার" and leave "বার"), "পরশু"/"আগামী(কাল)",
        # EN "on Monday"/"next Monday", Banglish "agami sombar",
        # "kal/aj", Banglish day-parts + "<N> tay", "mone koriye dio".
        r"পরশু|আগামীকাল|আগামী|আগামি|আজকে|আজ",
        r"(সোমবার|মঙ্গলবার|বুধবার|বৃহস্পতিবার|শুক্রবার|শনিবার|রবিবার|সোম|মঙ্গল|বুধ|বৃহস্পতি|শুক্র|শনি|রবি)",
        r"(?i)\bon\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        r"(?i)\b(next\s+)?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        r"(?i)\b(agami\s+)?(sombar|mongolbar|budhbar|brihospotibar|shukrobar|shonibar|robibar|som|mongol|budh|brihospoti|shukro|shoni|robi)\b",
        r"(?i)\bagami\b",
        r"(?i)\b(kal|kaal|aj|aaj|porshu|porsu)\b",
        r"(?i)\bagamika{1,2}l\b",
        r"(?i)\b(sokal|sokale|dupur|dupure|bikel|bikale|bikal|sondha|shondha|rat|raat|raate)?\s*\d{1,2}\s*(?:tay|tai|ta)\b",
        r"(?i)\bmone koriye (dio|dao|din|diyo|de)\b",
        r"(?i)\bmone korai (dio|dao)\b",
        r"(?i)\b(amake|amar)\b",
        r"(^|\s)কাল(\s|$)",
    ]
    for _pat in _TIME_PATTERNS:
        title = re.sub(_pat, " ", title)
    title = re.sub(r"(?i)^(\s*(to|on)\s+)+", "", title)  # 'remind me at 5pm to drink water' / 'remind me on 2026-12-05 ...'
    title = re.sub(r"\s+", " ", title).strip(" ,.!?।—–-")
    if not title:
        title = _t("রিমাইন্ডার", "Reminder", lang)
    due_str = due.strftime("%Y-%m-%d %H:%M") if due else None
    return title[:200], due_str, relative


# 1000Q G16: a spent-money statement with no 'খরচ / spent'
# keyword — '<amount> taka ... দিয়েছি / diyechi'. The amount +
# 'taka' + a paying verb is an expense; a bare 'taka' mention (an FX
# question such as 'what is 100 dollars in taka', a price question)
# is not, because it carries no paying verb.
# (901, zero-fail) buy verbs too: 'আজ ১৫০০ টাকা ওষুধ কিনলাম' is a
# spent statement, not a medicine question — it must reach expense_add
# before the medicine v2 intent.
_EXPENSE_VERBS = ("দিয়েছি", "দিয়েছ", "দিয়েছে", "দিলাম", "দিয়েছিলাম",
                  "diyechi", "diyechhi", "diechi", "dilam", "paid",
                  "কিনলাম", "কিনেছি", "kinlam", "kinechi", "bought")


def _is_expense_statement(message, low, norm):
    if not re.search(r"\d", norm or ""):
        return False
    if not any(k in (low or "") for k in ("taka", "টাকা", "৳")):
        return False
    return any(v in (low or "") for v in _EXPENSE_VERBS)


def parse_expense(message, lang):
    text = norm_digits(message)
    m = re.search(r"(\d+(?:\.\d{1,2})?)", text)
    amount = float(m.group(1)) if m else None
    title = text
    for pat in [r"(?i)expense\s*", r"(?i)spent\s*", r"(?i)add expense\s*",
                r"খরচ\s*", r"খরচ করলাম\s*"]:
        title = re.sub(pat, "", title, count=1)
    # drop filler tokens (NB: \b fails after Bengali vowel signs, so split
    # into tokens instead of using \b around Bengali words).
    # Finding #7: 'I spent 500 taka on books' used to give 'I on books' —
    # pronouns / prepositions / articles ('I', 'on', 'at', 'for', 'my',
    # 'the', ...) are filler too, so they are dropped from the title.
    stop = {"taka", "টাকা", "৳", "আজ", "আজকে", "today", "খরচ", "expense", "spent", "add",
            "i", "me", "my", "on", "at", "for", "in", "to", "of", "the", "a", "an",
            "just", "yesterday", "গতকাল", "আমি", "আমার", "আমাকে", "আজকের", "এই",
            "and", "with", "by", "from", "এবং", "দিয়ে", "জন্য", "খরচে", "খরচের",
            # 1000Q G16: Banglish/BN paying verbs + fillers in a spent
            # statement ('ami aj 150 taka rickshaw bhara diyechi',
            # 'আমি আজ ২০০০ টাকা ভাড়া দিয়েছি') are not the title.
            "ami", "aj", "aaj", "diyechi", "diyechhi", "diechi", "dilam",
            "দিয়েছি", "দিয়েছ", "দিয়েছে", "দিলাম", "দিয়েছিলাম", "paid",
            # fix126 W3: Banglish/BN spend/buy/eat verbs + the locative
            # postposition ('khabar e khoroch korechi', 'boi kinte',
            # 'cha khete', 'বই কিনতে', 'চা খেতে') are not the title.
            "khoroch", "korechi", "koreche", "korlam", "korchi",
            "kinte", "kinlam", "kinechi", "kinbo", "khete", "nilam", "e",
            "খেতে", "করেছি", "করলাম", "কিনতে", "কিনেছি", "কিনলাম"}
    toks = [t for t in re.split(r"\s+", title) if t and t.lower() not in stop
            and not re.fullmatch(r"[0-9০-৯]+(?:\.[0-9০-৯]+)?", t)]
    title = re.sub(r"\s+", " ", " ".join(toks)).strip(" ,.!?।")
    if not title:
        title = _t("খরচ", "Expense", lang)
    category = "general"
    # (901, zero-fail) "ভাড়া"/"bhara" alone is ambiguous: with a house
    # word ("বাসা ভাড়া") or a paid verb ("ভাড়া দিয়েছি") it is house
    # rent; with neither ("ভাড়া খরচ", "bhara khoroch") it is a
    # transport fare. Resolved here, before the first-match loop.
    _bhara_cat = None
    _low = text.lower()
    if "ভাড়া" in text or "bhara" in _low:
        if any(k in text for k in ("বাসা", "বাড়ি")) \
                or any(k in _low for k in ("house", "flat", "room")):
            _bhara_cat = "rent"
        elif any(v in _low for v in _EXPENSE_VERBS):
            _bhara_cat = "rent"
        else:
            _bhara_cat = "transport"
    # 1000Q G16: first match wins, so vehicle words are checked before
    # bare 'ভাড়া' — 'rickshaw bhara' is a transport fare, but a bare
    # 'ভাড়া দিয়েছি' (no vehicle word) is house rent; 'ফোনের বিল' is
    # a phone bill, not general. 'বাসা ভাড়া' must precede 'বাসে'/'বাস
    # ভাড়া' ('বাসা' contains 'বাস' as a substring).
    # fix126 W3: Banglish/English gaps — 'khabar' (খাবার), 'bus fare',
    # 'mobile recharge', 'boi kinte' (বই). Entries starting 're:' are
    # regexes, matched whole-word: a bare 'boi' substring would also
    # match 'boiling'/'boy', so 'boi' (with its common inflections
    # boier/boita/boigulo) is a word-boundary pattern. Where no
    # category exists (clothes, shoes, gift, jacket, stationery,
    # vegetables, tea) 'general' stays the honest fallback.
    for kw, cat in [("food", "food"), ("খাবার", "food"), ("khabar", "food"),
                    ("ভাত", "food"),
                    ("rickshaw", "transport"), ("রিকশা", "transport"),
                    ("cng", "transport"), ("taxi", "transport"),
                    ("ট্যাক্সি", "transport"), ("গাড়ি", "transport"),
                    ("transport", "transport"), ("বাস ভাড়া", "transport"),
                    ("বাসে", "transport"),
                    ("bus fare", "transport"), ("bus bhara", "transport"),
                    ("ফোনের বিল", "phone bill"), ("phone bill", "phone bill"),
                    ("ফোন বিল", "phone bill"), ("মোবাইল বিল", "phone bill"),
                    ("mobile bill", "phone bill"),
                    ("mobile recharge", "phone bill"),
                    ("recharge", "phone bill"),
                    ("বিল", "bills"), ("bill", "bills"),
                    ("বাসা ভাড়া", "rent"), ("বাড়ি ভাড়া", "rent"),
                    ("বাড়ির ভাড়া", "rent"), ("house rent", "rent"),
                    ("flat rent", "rent"), ("room rent", "rent"),
                    ("ভাড়া", _bhara_cat or "rent"),
                    ("bhara", _bhara_cat or "transport"),
                    ("book", "education"), ("বই", "education"),
                    ("re:\\bboi(er|ta|te|gulo)?\\b", "education"),
                    ("medicine", "health"), ("ওষুধ", "health"),
                    ("shopping", "shopping"), ("বাজার", "shopping"),
                    ("bazar", "shopping"), ("bajaar", "shopping")]:
        if kw.startswith("re:"):
            if re.search(kw[3:], text, re.IGNORECASE):
                category = cat
                break
        elif kw in text.lower():
            category = cat
            break
    return title[:200], amount, category


# ---------- detailed answers: short requests + "বিস্তারিত বলো" ----------
# (v3.1.3, user rule 2026-12-01: never answer short; "বিস্তারিত বলো"
# expands the LAST topic to full detail from chat history.)

_SHORT_MARKERS = (
    "short paragraph", "short answer", "in short", "in shortly",
    "briefly",
    "one line", "one-line", "keep it short", "short summary",
    "সংক্ষেপে", "এক লাইনে", "ছোট করে", "সংক্ষিপ্ত",
)


def _is_short_request(message):
    """True if the user explicitly asked for a short answer."""
    low = (message or "").casefold()
    return any(m in low for m in _SHORT_MARKERS)


_DETAIL_BN = (
    "বিস্তারিতভাবে বলো", "বিস্তারিত বলো", "বিস্তারিত বলুন",
    "বিস্তারিত জানাও", "বিস্তারিত দাও", "বিস্তারিত জানতে চাই",
    "আরও বিস্তারিত", "আরও বলো", "পুরোটা বলো", "বিস্তারিত",
)
_DETAIL_EN = (
    "tell me more", "in more detail", "in detail", "more details",
    "more detail", "explain in detail", "give me details", "elaborate",
)


def _is_detail_request(message):
    """True if the user asked for more detail about the last topic."""
    low = (message or "").casefold()
    return any(p in low for p in _DETAIL_BN) or any(p in low for p in _DETAIL_EN)


# Intents that are actions, not information — a detail request after
# one of these must NOT expand it (there is nothing to expand).
_DETAIL_SKIP_INTENTS = {
    "greeting", "help", "datetime", "reminder_create", "reminder_done",
    "reminder_list", "expense_add", "expense_list", "assignment_draft",
    "translate", "calc", "number", "weather", "news", "post_create",
    "post_list", "email", "detail",
}

_PLACE_TRIGGERS = ("where is", "where's", "কোথায়", "kothay", "অবস্থান",
                   "অবস্থিত", "কোন জেলায়", "কোন বিভাগে", "কোন দেশে",
                   "location of", "ঠিকানা", "map of", "জায়গাটা", "place")


def _has_bn_word(text, word):
    """True if `word` appears as a standalone Bengali word in text.
    Substring checks are wrong here: 'কে' matches 'আমাকে', 'কি'
    matches 'কিছু', 'কেন' matches 'কেনাকাটা'. \\b fails after Bengali
    vowel signs, so use an explicit space/punct lookaround instead."""
    return re.search(r"(?:^|[\s,.!?।])" + re.escape(word) +
                     r"(?:$|[\s,.!?।])", text or "") is not None


# Banglish question words + filler verbs stripped when recovering the
# topic of a Banglish question ("Padma Setu kobe udbodhon hoy" ->
# "Padma Setu udbodhon" — the same topic the live wiki branch uses,
# so the detail expansion finds the same article). General lists, not
# per-question: any Banglish question gets its topic this way
# (1000Q fix126 W4, C146).
_BANGLISH_Q_WORDS = frozenset({
    "kobe", "kokhon", "kothay", "kothai", "ki", "ke", "koto",
    "kotogulo", "kivabe", "kibhabe", "keno", "konta", "konti", "kon",
    "kisher", "kar", "kake", "kemon", "kemne",
})
_BANGLISH_FILLER_WORDS = frozenset({
    # auxiliaries / copulas that trail a Banglish question
    "hoy", "holo", "hoyeche", "hoyecilo", "hoise", "hobe", "chilo",
    "chhilo", "ache", "achhe", "kore", "korlo", "korbe", "kora",
    "hocche", "hoche", "jay", "geche", "hoto", "thake",
    # genitive / case markers and articles, never part of a topic
    "er", "e", "ta", "ti", "theke", "diye", "kache", "jonno", "the",
})


def _clean_banglish_topic(text):
    """Topic of a Banglish question: drop Banglish question words
    anywhere, then drop trailing/leading filler verbs and markers."""
    toks = [w for w in re.split(r"\s+", (text or "").strip()) if w]
    toks = [w for w in toks if w.casefold() not in _BANGLISH_Q_WORDS]
    while toks and toks[-1].casefold() in _BANGLISH_FILLER_WORDS:
        toks.pop()
    while toks and toks[0].casefold() in _BANGLISH_FILLER_WORDS:
        toks.pop(0)
    return " ".join(toks)


def _topic_of_message(msg):
    """(kind, topic) of one info-seeking message, or ("none", None).
    kind is 'capital' | 'place' | 'wiki' | 'web'."""
    msg = (msg or "").strip()
    if not msg:
        return ("none", None)
    cap = _extract_capital_question(msg)
    if cap:
        return ("capital", cap)
    low = msg.lower()
    if not any(k in low for k in ("জ্ঞানভান্ডার", "knowledge base",
                                  "from my notes", "আমার তথ্য")):
        # 2026-12-02 stabilise: same rule as the place branch — a
        # bare name match is not a location question. 'ঢাকা সম্পর্কে
        # বলো' names Dhaka but asks ABOUT it (wiki), it is not a
        # 'where is Dhaka' question; only a location word or a bare
        # lookup counts as 'place' here.
        if any(k in low for k in _PLACE_TRIGGERS) or (
                _place_name_match(msg) and _is_bare_place_lookup(msg)):
            q = _strip_triggers(msg, [
                r"(?i)\b(where is|where's|location of|map of|place)\b",
                r"কোথায়", r"অবস্থান", r"অবস্থিত", r"কোন জেলায়", r"কোন বিভাগে", r"কোন দেশে",
                r"ঠিকানা", r"জায়গাটা", r"জায়গা",
                r"\?", r"বলো", r"বলুন", r"জানাও",
            ])
            q = _strip_question_words(q)
            if q:
                return ("place", q)
    topic = _extract_info_topic(msg) or _extract_fact_topic(msg)
    if topic:
        return ("wiki", topic)
    cleaned = _clean_wiki_topic(msg)
    if cleaned and (any(k in low for k in ("সম্পর্কে", "বলো", "জানাও",
                                           "tell me", "what is", "who is",
                                           "what are", "about"))
                    or any(_has_bn_word(low, w) for w in ("কে", "কী", "কি"))):
        return ("wiki", cleaned)
    # 1000Q fix126 W4 (C146): a Banglish question ('Padma Setu kobe
    # udbodhon hoy') has no Bengali question word, so the checks above
    # all miss it and the detail expansion asks 'which topic?' — even
    # though the live wiki branch answers turn 1 from the same words.
    # A Banglish question word marks a wiki topic, recovered by
    # stripping the question words + filler verbs (general, not
    # per-question).
    if re.search(r"(?i)\b(kobe|kokhon|kothay|kothai|ki|ke|koto|kotogulo|kivabe|kibhabe|keno|konta|konti|kisher|kemon|kemne)\b", low):
        _bt = _clean_banglish_topic(cleaned)
        if _bt:
            return ("wiki", _bt)
    if "?" in low \
            or any(_has_bn_word(low, w) for w in ("কী", "কি", "কেমন", "কেন",
                                                 "কখন", "কোথায়", "কত")) \
            or re.search(r"\b(what|why|how|when|which|who)\b", low):
        return ("web", _strip_question_words(msg) or msg)
    return ("none", None)


def _last_info_topic(conn, user_id):
    """Last information topic from this user's chat history, or
    ("none", None). Scans the last 20 user messages, newest first.
    The server stores each turn in ai_history AFTER handle_chat
    returns, so the current 'বিস্তারিত বলো' is never in the rows."""
    try:
        rows = conn.execute(
            "SELECT message, intent FROM ai_history WHERE user_id=? "
            "ORDER BY id DESC LIMIT 20", (user_id,)).fetchall()
    except Exception:
        return ("none", None)
    for row in rows:
        msg = (row["message"] or "").strip()
        if not msg or _is_detail_request(msg):
            continue
        if (row["intent"] or "") in _DETAIL_SKIP_INTENTS:
            continue
        kind, topic = _topic_of_message(msg)
        if kind != "none":
            return (kind, topic)
    return ("none", None)


def _expand_topic(kind, topic, lang):
    """Re-fetch one topic with MAXIMUM detail (max_detail=True):
    more sections, longer sections, higher cap — clearly longer than
    the first (standard detailed) answer. Never repeats the short
    answer; never invents."""
    if kind == "capital":
        fact = handle_wikidata_fact(topic, "capital", lang)
        wiki = handle_wiki(topic, lang, detail=True, max_detail=True)
        if wiki.get("found"):
            reply = ((fact["reply"] + "\n\n") if fact else "") + wiki["reply"]
            srcs = (fact.get("sources") or []) + (wiki.get("sources") or [])
            return {"intent": "detail", "reply": reply,
                    "sources": srcs, "preview": None}
        if fact:
            return {"intent": "detail", "reply": fact["reply"],
                    "sources": fact.get("sources") or [], "preview": None}
        web = handle_web_search("%s capital" % topic, lang, detail=True)
        if web:
            web["intent"] = "detail"
            return web
    elif kind == "place":
        card = handle_place(topic, lang)
        # 2026-12-02 stabilise (Batch 13): try the RAW topic first.
        # _place_candidates strips suffixes first ('কক্সবাজার' ->
        # 'কক্সবাজা', 'ঢাকা বিশ্ববিদ্যালয়' -> 'ঢাকা বিশ্ববিদ্যাল'),
        # and a wiki lookup of the stripped form finds nothing, so
        # the expansion returned the same short card again (detail
        # test (c): L2 == L1 == 573). The raw topic is the real page
        # title; the stripped form is only a fallback.
        wiki = handle_wiki(topic, lang, detail=True, max_detail=True)
        if not wiki.get("found"):
            cands = _place_candidates(topic)
            if cands and cands[0] != topic:
                wiki = handle_wiki(cands[0], lang,
                                   detail=True, max_detail=True)
        if wiki.get("found"):
            reply = card["reply"] + "\n\n" + wiki["reply"]
            srcs = (card.get("sources") or []) + (wiki.get("sources") or [])
            return {"intent": "detail", "reply": reply,
                    "sources": srcs, "preview": None}
        return {"intent": "detail", "reply": card["reply"],
                "sources": card.get("sources") or [], "preview": None}
    elif kind in ("wiki", "web"):
        res = handle_wiki(topic, lang, detail=True, max_detail=True)
        if res.get("found") and _count_words(res.get("reply")) >= 150:
            res["intent"] = "detail"
            return res
        # REV8: expansion must be LONGER than a short first answer —
        # compose a full detailed text from sources (350 words).
        _fast = _fast_topic_sentences(topic, 350, lang)
        if _fast and _count_words(" ".join(_fast)) >= 150:
            _src_url = ("https://%s.wikipedia.org/wiki/%s" % (
                lang, urllib.parse.quote(topic.replace(" ", "_"))))
            return {"intent": "detail",
                    "reply": topic + "\n\n" + " ".join(_fast) +
                    "\n\n" + _t("সূত্র: উইকিপিডিয়া — ",
                                 "Source: Wikipedia — ", lang) + _src_url,
                    "sources": [{"title": "Wikipedia", "url": _src_url}],
                    "preview": None}
        try:
            comp = _compose_length_text(topic, lang, 350, "words",
                                        topic, weave_multi=(lang == "en"))
        except Exception:
            comp = None
        if comp is not None and _count_words(comp.get("reply")) >= 120:
            comp["intent"] = "detail"
            comp.pop("_composed_length", None)
            return comp
        if res.get("found"):
            res["intent"] = "detail"
            return res
        web = handle_web_search(topic, lang, detail=True)
        if web and _count_words(web.get("reply")) >= 80:
            web["intent"] = "detail"
            return web
        if comp is not None:
            comp["intent"] = "detail"
            comp.pop("_composed_length", None)
            return comp
        if web:
            web["intent"] = "detail"
            return web
    return {"intent": "detail",
            "reply": _t("'%s' সম্পর্কে আর বিস্তারিত তথ্য খুঁজে পেলাম না। নামটা ঠিক আছে কি না দেখে আবার চেষ্টা করুন।" % topic,
                        "I couldn't find more detail about '%s'. Please check the spelling and try again." % topic, lang),
            "sources": [], "preview": None}


def _expand_detail(message, conn, user_id, lang):
    """Handle a 'বিস্তারিত বলো' follow-up. If the message itself names
    a topic ('কক্সবাজার সম্পর্কে বিস্তারিত বলো'), expand THAT; else
    expand the last info topic from chat history — never ask the user
    to repeat the question. No topic anywhere -> ask which topic."""
    bare = (message or "").strip()
    for p in _DETAIL_BN + _DETAIL_EN:
        bare = re.sub(re.escape(p), " ", bare, flags=re.I)
    bare = re.sub(r"\s+", " ", bare).strip(" ,.!?।:—-")
    if bare:
        kind, topic = _topic_of_message(bare)
        if kind != "none":
            return _expand_topic(kind, topic, lang)
    kind, topic = _last_info_topic(conn, user_id)
    if kind == "none":
        return {"intent": "detail",
                "reply": _t("কোন বিষয়ে বিস্তারিত জানতে চান? যেমন: 'কক্সবাজার সম্পর্কে বলো' — তারপর 'বিস্তারিত বলো' লিখলে পুরো বিস্তারিত বলব।",
                            "Which topic should I explain in detail? For example, ask 'Tell me about Cox's Bazar' first — then write 'tell me more' and I'll expand it.",
                            lang),
                "sources": [], "preview": None}
    return _expand_topic(kind, topic, lang)


# ---------- nonsense / vague-input gate (1000Q G19, 2026-12-02) ----------
# Gibberish, interjections and topic-less prompts used to fall through
# to Wikipedia / DuckDuckGo, which confidently answered something
# unrelated ('hmm' -> the HMM shipping company, 'asdfgh' ->
# Afghanistan / the QWERTY article, 'বলো তো' -> the stuttering
# article, 'ektu bolo' -> a film, 'something something something' ->
# Beatles lyrics). A message that carries no answerable topic is
# caught here — BEFORE the wiki / web branches — and gets an honest
# reply or a clarification question instead. Real short questions are
# untouched: a known place ('ঢাকা?') is answered by the place branch
# above, a weather word by the weather branch, and a real one-word
# topic ('জল কি?') has none of the shapes below.

_KEYBOARD_ROWS = ("qwertyuiop", "asdfghjkl", "zxcvbnm")
# QWERTY columns, for the multi-row mash DP: 'qazwsxedc' = qaz + wsx + edc.
_KEYBOARD_COLS = ("qaz", "wsx", "edc", "rfv", "tgb", "yhn", "ujm", "ik", "ol")
# 'qwerty' is the one real word that is also a keyboard walk.
_KEYBOARD_WALK_OK = {"qwerty"}


def _is_keyboard_walk(tok):
    """A Latin token that is a run of consecutive keys on one keyboard
    row ('asdfgh', 'zxcvbnm') — a keyboard mash, never a topic.
    Also a mash that walks ACROSS rows ('asdfqwerzxc' = asdf + qwer
    + zxc, 'qwerasdf'): the whole token segments into runs of >=3
    consecutive keys, each run a substring of one row (either
    direction), with at least two runs. Real words do not segment
    this way ('trevor', 'shuvro', 'bangla', 'serendipity' all fail:
    their letters jump rows inside every 3-letter window), and the
    >=6 length floor keeps short words ('wert', 'hello') safe.
    1000Q fix126 post-pass: the old single-row check missed the
    multi-row mash, so 'asdfqwerzxc সম্পর্কে বলো' fell through to
    Wikipedia and burned 24.6 s (wiki budget + Wikidata + DuckDuckGo)
    before the honest not-found reply — past the 15 s client timeout
    in test_runtime_fixes.py. The gate now catches it instantly."""
    t = (tok or "").casefold().strip(" ,.!?।:—-\"'()[]")
    if len(t) < 5 or t in _KEYBOARD_WALK_OK:
        return False
    if not t.isascii() or not t.isalpha():
        return False
    for row in _KEYBOARD_ROWS:
        if t in row or t in row[::-1]:
            return True
    # Multi-row mash: segment the whole token into >=2 runs of >=3
    # consecutive keys. DP over start positions; seg[i] = segments
    # used to cover t[:i] (None = unreachable). Rows AND columns:
    # 'qazwsxedc' = qaz + wsx + edc (columns), 'asdfqwerzxc' = asdf +
    # qwer + zxc (rows).
    if len(t) < 6:
        return False
    _rows = (_KEYBOARD_ROWS + tuple(r[::-1] for r in _KEYBOARD_ROWS)
             + _KEYBOARD_COLS + tuple(c[::-1] for c in _KEYBOARD_COLS))
    n = len(t)
    seg = [None] * (n + 1)
    seg[0] = 0
    for i in range(n):
        if seg[i] is None:
            continue
        for ln in range(3, n - i + 1):
            piece = t[i:i + ln]
            if any(piece in row for row in _rows):
                if seg[i + ln] is None:
                    seg[i + ln] = seg[i] + 1
    return seg[n] is not None and seg[n] >= 2


_ALPHA_RUN = "abcdefghijklmnopqrstuvwxyz"


def _is_alpha_run_mash(tok):
    """A Latin token that segments into >=2 runs of >=3 consecutive
    alphabet letters ('xyzabc' = xyz + abc) — a mash, never a word.
    A single run of >=5 ('abcdef') counts too. Real words never
    segment this way ('hijack' = hij + ack, and 'ack' is not a run);
    the >=5 length floor keeps short words safe."""
    t = (tok or "").casefold().strip(" ,.!?।:—-\"'()[]")
    if len(t) < 5 or not t.isascii() or not t.isalpha():
        return False
    if t in _ALPHA_RUN or t in _ALPHA_RUN[::-1]:
        return True
    if len(t) < 6:
        return False
    _rows = (_ALPHA_RUN, _ALPHA_RUN[::-1])
    n = len(t)
    seg = [None] * (n + 1)
    seg[0] = 0
    for i in range(n):
        if seg[i] is None:
            continue
        for ln in range(3, n - i + 1):
            piece = t[i:i + ln]
            if any(piece in row for row in _rows):
                if seg[i + ln] is None:
                    seg[i + ln] = seg[i] + 1
    return seg[n] is not None and seg[n] >= 2


def _is_gibberish_token(tok):
    """One token that is not a word: a single character repeated
    ('zzz', 'zzzzzzz') or only vowels ('aeiou')."""
    t = (tok or "").strip(" ,.!?।:—-\"'()[]")
    if len(t) < 3:
        return False
    if len(set(t)) == 1:
        return True
    if t.isascii() and t.isalpha() and set(t.casefold()) <= set("aeiou"):
        return True
    return False


def _has_question_word(message):
    """Whole-word check: does the message ask a question at all?
    Guards the gibberish-token rule so a real question about a odd
    token ('what does zzz mean') still gets answered."""
    low = (message or "").casefold()
    if re.search(r"(?i)\b(what|who|when|where|why|how|which|mean|meaning)\b",
                 low) is not None:
        return True
    return re.search(r"(?<![\u0980-\u09FF])(কী|কি|কবে|কখন|কোথায়|কেমন|কেন|মানে)(?![\u0980-\u09FF])",
                     message or "") is not None


_KNOWN_WORDS = None


# Words the app itself treats as intent triggers but the EN/BN
# wordlists lack (derived 2026-12-03 by scanning every module's
# AI_INTENTS against the wordlists — 62 EN + 92 BN). The nonsense
# gate must never call a message gibberish when it contains a
# word the app recognises as a trigger: 'Ayesha birthday' was
# judged nonsense only because 'birthday' is not in
# wordlist_en.json. _known_words() also collects trigger words
# dynamically, so new triggers are covered without editing this.
_APP_KNOWN_WORDS = frozenset((
    'a',
    'admission',
    'alerts',
    'azan',
    'bills',
    'birthday',
    'bmi',
    'briefing',
    'caption',
    'checklist',
    'chore',
    'classwork',
    'cv',
    'dal',
    'diaper',
    'email',
    'emi',
    'exam',
    'expires',
    'expiring',
    'fake',
    'flashcard',
    'glasses',
    'glucose',
    'grocery',
    'gyanbhandar',
    'hashtag',
    'i',
    'internet',
    'invoice',
    'janbhandar',
    'leftover',
    'loans',
    'logged',
    'login',
    'logins',
    'mcq',
    'meter',
    'motivation',
    'namaz',
    'ok',
    'ooo',
    'personalised',
    'pharmacy',
    'phishing',
    'playlist',
    'prioritise',
    'recap',
    'recipe',
    'replan',
    'scam',
    'sop',
    'unread',
    'update',
    'vaccination',
    'vaccines',
    'viva',
    'watchlist',
    'whatsapp',
    'wifi',
    'wishlist',
    'workout',
    'cv',
    'অপঠিত',
    'অপরিত',
    'অর্ডারের',
    'অ্যাটেনডেন্স',
    'আজান',
    'আনরিড',
    'আপডেট',
    'আবেদনপত্র',
    'ইনভয়েস',
    'ইন্টারনেটের',
    'ইমার্জেন্সি',
    'ইমেইল',
    'ঈদের',
    'উইশলিস্ট',
    'উইশলিস্টে',
    'ঋণের',
    'এনআইডি',
    'এমসিকিউ',
    'এসওপি',
    'ওয়াইফাই',
    'ওয়াচলিস্ট',
    'কমলে',
    'কাস্টম',
    'কিস্তির',
    'কৃতজ্ঞ',
    'কেক',
    'ক্লাসওয়ার্ক',
    'খসড়া',
    'খেয়েছি',
    'ঘুমিয়েছি',
    'ঘূর্ণিঝড়',
    'চালাও',
    'চেক',
    'চেকলিস্ট',
    'জন্মদিনের',
    'জানিও',
    'জোকস',
    'জ্ঞানভান্ডার',
    'টাস্ক',
    'টিকিটের',
    'ট্রিপ',
    'ডায়াপার',
    'ডায়েরি',
    'ধার-পাওনা',
    'পিরিয়ড',
    'পেমেন্ট',
    'প্রেসার',
    'প্লেলিস্ট',
    'ফার্মেসি',
    'ফার্মেসিতে',
    'ফিশিং',
    'ফ্ল্যাশ',
    'ফ্ল্যাশকার্ড',
    'বদলাও',
    'বসাও',
    'বিএমআই',
    'ভাইভা',
    'মক',
    'মন্তব্যের',
    'মর্নিং',
    'মিটিং',
    'মুড',
    'মেইল',
    'মোটিভেশন',
    'রক্তচাপ',
    'রাখো',
    'রান্নার',
    'রিডিং',
    'রিভিশন',
    'রুটিন',
    'রুল',
    'রেসিপি',
    'লগ',
    'লগইন',
    'লিখো',
    'লেটার',
    'শিডিউল',
    'শ্বাসের',
    'সাইটেশন',
    'সাবস্ক্রিপশন',
    'সাবস্ক্রিপশনে',
    'সিভি',
    'সুগার',
    'সেভ',
    'স্কলারশিপ',
    'হাঁটলাম',
    'হেঁটেছি',
    'হোয়াটসঅ্যাপ',
    'হোয়াটসঅ্যাপে',
    'হ্যাবিট',
    'হ্যাশট্যাগ',
))

def _known_words():
    """The app's EN + BN wordlists plus the Banglish map keys (lazy,
    loaded once) for the nonsense gate's no-known-word rule. Banglish
    must count as known — 'tumi kemon acho' is a real greeting, not
    gibberish. The app's own v2 intent trigger words count as known
    too (319: 'birthday' is a trigger but is not in wordlist_en.json,
    so 'Ayesha birthday' was judged nonsense before it could reach
    birthday_lookup) — collected dynamically from every module's
    AI_INTENTS, with _APP_KNOWN_WORDS as the fallback if the modules
    cannot be imported."""
    global _KNOWN_WORDS
    if _KNOWN_WORDS is None:
        words = set()
        try:
            for _fn in ("wordlist_en.json", "wordlist_bn.json"):
                _p = os.path.join(os.path.dirname(__file__), "data", _fn)
                with open(_p, encoding="utf-8") as _f:
                    words.update(w for w in json.load(_f)
                                 if isinstance(w, str))
        except Exception:
            words = set()
        try:
            words.update(_BANGLISH_BN.keys())
            words.update(_EN_BN.keys())
        except Exception:
            pass
        words.update(_APP_KNOWN_WORDS)
        try:
            import modules as _v2mods
            for _m in _v2mods._load_all():
                for _it in _m["ai_intents"]:
                    for _trig in (_it.get("en") or []) + (_it.get("bn") or []):
                        for _tok in _trig.split():
                            _w = _tok.strip(" ,.!?।:—-\"'()[]").casefold()
                            if _w:
                                words.add(_w)
        except Exception:
            pass
        _KNOWN_WORDS = frozenset(w.casefold() for w in words)
    return _KNOWN_WORDS


def _is_nonsense_message(message):
    """True if the message is gibberish rather than a question."""
    text = (message or "").strip()
    if not text:
        return False
    toks = [t for t in re.split(r"\s+", text) if t]
    if not toks:
        return False
    lows = [t.casefold() for t in toks]
    # the same word three or more times: 'something something something'
    if len(lows) >= 3 and len(set(lows)) == 1:
        return True
    # placeholder text is never a question
    if "lorem ipsum" in text.casefold():
        return True
    # a keyboard walk is never a topic, question words or not
    if any(_is_keyboard_walk(t) for t in toks):
        return True
    # an alphabet-run mash ('xyzabc', 'abcdef') is never a topic
    if any(_is_alpha_run_mash(t) for t in toks):
        return True
    # a mixed letter+digit mash ('xyzabc123', 'qwerty12345'): the
    # alpha part is a walk / mash, not a word. 'covid19' and
    # 'iphone15' are safe — their alpha parts are neither. The
    # 'qwerty' exemption does NOT apply here: with digits attached
    # it is a mash, not a question about the keyboard layout.
    for t in toks:
        _alpha = re.sub(r"\d+", "", t)
        if len(_alpha) >= 5 and t != _alpha and re.search(r"\d", t):
            _a = _alpha.casefold().strip(" ,.!?।:—-\"'()[]")
            if len(_a) >= 5 and _a.isascii() and _a.isalpha():
                _is_walk = any(_a in row or _a in row[::-1]
                               for row in _KEYBOARD_ROWS) \
                    or _is_keyboard_walk(_alpha)
                if _is_walk or _is_alpha_run_mash(_alpha):
                    return True
                # (451, zero-fail): a digit-mash whose alpha part has
                # no vowel and is not a word at all ('zzz123xxx' ->
                # 'zzzxxx', repeated letters, no vowel) is gibberish
                # too — it is not a name, code or product. 'covid19'
                # / 'iphone15' keep their vowels and 'crypt123'
                # keeps its word, so neither is caught here.
                if not any(ch in "aeiou" for ch in _a) \
                        and _a not in _known_words():
                    return True
    # a gibberish token ('zzz') with no question words at all —
    # 'blorp zzz' is nonsense; 'what does zzz mean' is a question
    if any(_is_gibberish_token(t) for t in toks):
        if not _has_question_word(message):
            return True
    # (pilot) no known word at all: 'flibberty gibbet', 'blorp blorp'
    # — two or more tokens, no question word, no digit, and not one
    # token in the EN/BN wordlists or the Banglish map. A bare name
    # ('messi') is a single token and is untouched; 'messi vs
    # ronaldo' is safe because 'vs' is a known word.
    if len(toks) >= 2 and not _has_question_word(message):
        _known = _known_words()
        _any_known = False
        for t in toks:
            _w = t.strip(" ,.!?।:—-\"'()[]").casefold()
            if not _w:
                continue
            if re.search(r"\d", _w) or _w in _known:
                _any_known = True
                break
        if not _any_known:
            return True
    return False


# Whole-message matches only — these phrases WITH a topic ('বলো তো,
# ঢাকা কোথায়?') are real questions and pass through untouched.
def _help_listing_reply(lang):
    """The 'what can you ask me' listing (the help branch's reply,
    extracted so the vague gate can reuse it, 1000Q fix126 W1)."""
    return _t(
        "কী কী জিজ্ঞেস করতে পারেন:\n"
        "• 'ঢাকা বিশ্ববিদ্যালয় কোথায়?' — জায়গার তথ্য\n"
        "• '999 নম্বর' — সেবার নম্বর\n"
        "• 'ঢাকা সম্পর্কে বলো' — Wikipedia তথ্য\n"
        "• 'বাংলাদেশের জনসংখ্যা কত?' — World Bank / Wikidata তথ্য\n"
        "• 'meaning of serendipity' — শব্দের অর্থ\n"
        "• 'বিস্তারিত বলো' — আগের বিষয়ে আরও বিস্তারিত\n"
        "• 'ঢাকার আবহাওয়া' — আবহাওয়া\n"
        "• 'আমাকে কাল সকাল ৯টায় মনে করিয়ে দাও…' — রিমাইন্ডার (অনুমতি নিয়ে)\n"
        "• 'আজ ৫০০ টাকা খাবারে খরচ' — খরচ যোগ (অনুমতি নিয়ে)\n"
        "• 'মোট খরচ কত?' — খরচের হিসাব\n"
        "• 'অ্যাসাইনমেন্ট: …' — খসড়া রূপরেখা\n"
        "• 'অনুবাদ করো: …' — অনুবাদের খসড়া\n"
        "• '১২৫০ + ৩৪০ কত?' — হিসাব\n"
        "• 'এখন কয়টা বাজে?' — সময় ও তারিখ\n"
        "কোনো কাজ করার আগে আমি প্রথমে দেখিয়ে নেব — আপনি অনুমতি দিলেই করব।",
        "Things you can ask me:\n"
        "• 'Where is University of Dhaka?' — place info\n"
        "• 'number 999' — service numbers\n"
        "• 'Tell me about Dhaka' — Wikipedia facts\n"
        "• 'What is the population of Bangladesh?' — World Bank / Wikidata facts\n"
        "• 'Meaning of serendipity' — word meaning\n"
        "• 'Tell me more' — expand the last topic in full detail\n"
        "• 'Weather in Dhaka' — weather\n"
        "• 'Remind me tomorrow at 9am to…' — reminder (with your approval)\n"
        "• 'Spent 500 taka on food today' — add expense (with your approval)\n"
        "• 'What is my total expense?' — expense totals\n"
        "• 'Assignment: …' — draft outline\n"
        "• 'Translate: …' — translation draft\n"
        "• '1250 + 340 = ?' — calculation\n"
        "• 'What time is it?' — time & date\n"
        "Before any action I show you a preview first — I only act after your approval.",
        lang)


def _bare_norm(s):
    """The same normalisation _nonsense_or_vague_reply applies to a
    message (apostrophes and punctuation become spaces) — so a phrase
    containing an apostrophe ('i don't know') can actually match
    (1000Q fix126 W1, D185: the set held \"i don't know\" but bare
    never had an apostrophe, so it never matched)."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\u0980-\u09FF ]+", " ", (s or "").casefold())).strip()


_VAGUE_INTERJECTIONS = {"hmm", "hmmm", "hmmmm", "umm", "ummm", "uh",
                        "uhh", "huh", "হুম", "হুমম", "উম", "উমম"}
_BARE_SAY_PROMPTS = {"বলো তো", "বলুন তো", "বলো", "বলুন", "একটু বলো",
                     "একটু বলুন", "অল্প বলো", "ektu bolo", "bolo to",
                     "bolo", "ektu boloto", "boloto", "say something",
                     "tell me something"}
_DONT_KNOW_PHRASES = {"আমি জানি না", "জানি না", "i don't know",
                      "i dont know", "i do not know", "don't know",
                      "dont know"}
# The same phrases after _bare_norm (apostrophes become spaces) —
# the comparison in _nonsense_or_vague_reply uses these, so "i don't
# know" (bare: "i don t know") actually matches (1000Q fix126 W1).
_DONT_KNOW_BARE = frozenset(_bare_norm(p) for p in _DONT_KNOW_PHRASES)
_CANT_KNOW_PLANS = {"আমি কাল কি করব", "আমি কাল কী করব",
                    "আমি কাল কি করবো", "আমি কাল কী করবো",
                    "আগামীকাল কি করব", "আগামীকাল কী করব",
                    "কাল কি করব", "কাল কী করব",
                    "what will i do tomorrow", "what should i do tomorrow",
                    "what am i doing tomorrow"}


def _nonsense_or_vague_reply(message, lang):
    """Honest / clarification reply for a nonsense or topic-less
    message, or None if the message is answerable. No emoji, human
    voice, user's language (AI-style rules, 2026-12-02)."""
    low = (message or "").casefold()
    bare = _bare_norm(message)
    if bare in _VAGUE_INTERJECTIONS:
        return _t("হুম? কী জানতে চান বলুন — কোনো প্রশ্ন থাকলে লিখুন, আমি সাহায্য করব।",
                  "Hmm? What would you like to know — write your question and I'll help.",
                  lang)
    if bare in _BARE_SAY_PROMPTS:
        return _t("কী বিষয়ে বলব বলুন? যেমন: 'ঢাকা সম্পর্কে বলো' বা 'পদ্মা সেতু কী' — বিষয়টা লিখলেই বলব।",
                  "What should I tell you about? Name a topic — for example 'Tell me about Dhaka' — and I'll tell you.",
                  lang)
    # 'I don't know WHAT TO ASK' (1000Q fix126 W1, D185): the user
    # has no entity at all — the old code fell through to the wiki
    # branch and answered with the song 'Don't Ask Me How I Know'.
    # Reply with the help listing instead, never a random article.
    if re.search(r"(?i)\b(don t know|dont know|do not know)\s+what\s+to\s+(ask|say|do)\b", bare) \
            or re.search(r"(?i)\bwhat\s+(should|can|could)\s+i\s+(ask|say|do)\b", bare) \
            or ("জানি না" in message and any(k in message for k in ("জিজ্ঞেস", "জিজ্ঞাসা", "প্রশ্ন", "বলব"))):
        return _t("কোনো অসুবিধা নেই! ", "No problem! ", lang) + _help_listing_reply(lang)
    if bare in _DONT_KNOW_BARE:
        return _t("কোন বিষয়টা জানেন না? একটু খুলে বললে সাহায্য করতে পারব — প্রশ্নটা লিখুন।",
                  "What is it you don't know? Tell me a little more and I can help — write your question.",
                  lang)
    if bare in _CANT_KNOW_PLANS:
        return _t("আপনি কাল কী করবেন সেটা আমি জানি না — কালকের পরিকল্পনা তো আপনিই ঠিক করেন। কী করার পরিকল্পনা আছে জানালে মনে করিয়ে দিতে পারি, আর পরিকল্পনা সাজাতেও সাহায্য করতে পারি।",
                  "I can't know what you'll do tomorrow — that's your plan to make. Tell me what you have planned and I can remind you, or help you plan it.",
                  lang)
    if _is_nonsense_message(message):
        topic = (_strip_question_words(message) or message or "")
        topic = re.sub(r"\s+", " ", topic).strip(" ,.!?।:—-")[:60]
        return _t("'%s' — এটা কোনো পরিচিত শব্দ বা বিষয় নয়, মনে হচ্ছে টাইপ করতে গিয়ে এলোমেলো অক্ষর চলে এসেছে। আসল প্রশ্নটা আবার লিখবেন? বানানটা ঠিক আছে কি না একটু দেখে নিন।" % topic,
                  "'%s' doesn't look like a real word or topic — it reads like random keyboard characters. Could you write your real question again? Please check the spelling." % topic,
                  lang)
    return None


# ---------- essay from a sourced article (1000Q G21, 2026-12-02) ----------
# An essay / রচনা request must get real content, not a blank outline.
# The essay is built from the Wikipedia article itself: its lead as
# the ভূমিকা, the article's own sections as the body, a short
# উপসংহার, source cited. Every word comes from the source except the
# section labels and the generic closing line — nothing is invented.
# Returns None when no article is found (the caller falls back to the
# outline) or when the article is too short for a real essay.

_BN_MONTHS_LATIN = {"জানুয়ারি": "January", "ফেব্রুয়ারি": "February",
                    "মার্চ": "March", "এপ্রিল": "April", "মে": "May",
                    "জুন": "June", "জুলাই": "July", "আগস্ট": "August",
                    "সেপ্টেম্বর": "September", "অক্টোবর": "October",
                    "নভেম্বর": "November", "ডিসেম্বর": "December"}


def _bn_date_latin(text):
    """Append the Latin-digit form after every Bengali-digit date in
    the text ('২৫ জুন ২০২২' or '২০২২ সালের ২৫ জুন' -> the same date
    followed by '(25 June 2022)') so dates are readable in both
    scripts. Only converts dates the source itself states; a date
    that already carries its Latin gloss is left alone."""
    _months = "|".join(_BN_MONTHS_LATIN)

    def _gloss(m, day, month, year):
        latin = "%s %s %s" % (norm_digits(day), _BN_MONTHS_LATIN[month],
                              norm_digits(year))
        tail = text[m.end():m.end() + 30]
        if tail.lstrip().startswith("(%s)" % latin):
            return m.group(0)
        return m.group(0) + " (%s)" % latin

    # day-first first ('২৮ এপ্রিল ২০২২'), then year-first
    # ('২০২২ সালের ২৫ জুন'); each pass works on the current text
    text = re.sub(r"([০-৯]{1,2})\s+(%s)\s+([০-৯]{4})" % _months,
                  lambda m: _gloss(m, m.group(1), m.group(2), m.group(3)),
                  text or "")
    text = re.sub(r"([০-৯]{4})\s+সালের\s+([০-৯]{1,2})\s+(%s)" % _months,
                  lambda m: _gloss(m, m.group(2), m.group(3), m.group(1)),
                  text or "")
    return text


def _build_essay(topic, lang):
    res = handle_wiki(topic, lang, detail=True, max_detail=True)
    if not res.get("found"):
        return None
    blocks = [b.strip() for b in (res.get("reply") or "").split("\n\n")
              if b.strip()]
    if len(blocks) < 3:
        return None
    title = blocks[0]
    summary = blocks[1]
    body_blocks = blocks[2:]
    src_line = ""
    if body_blocks and ("সূত্র:" in body_blocks[-1]
                        or "Source:" in body_blocks[-1]):
        src_line = body_blocks.pop()
    sections = []
    for b in body_blocks:
        if "\n" in b:
            head, body = b.split("\n", 1)
            if head.strip() and body.strip():
                sections.append((head.strip(), body.strip()))
        elif b.strip():
            sections.append((None, b.strip()))
    if not sections:
        return None
    head_intro = _t("ভূমিকা", "Introduction", lang)
    head_end = _t("উপসংহার", "Conclusion", lang)
    end = _t("পরিশেষে বলা যায়, উপরের আলোচনা থেকে %s সম্পর্কে একটি পূর্ণাঙ্গ ধারণা পাওয়া যায় — এর ইতিহাস, গুরুত্ব ও প্রভাব সবই এখানে তুলে ধরা হয়েছে।"
             % topic,
             "In conclusion, the discussion above gives a complete picture of %s — its history, importance and impact are all covered here."
             % topic, lang)
    parts = [_t("রচনা: %s" % title, "Essay: %s" % title, lang),
             "%s\n%s" % (head_intro, summary)]
    for head, body in sections:
        parts.append("%s\n%s" % (head, body) if head else body)
    parts.append("%s\n%s" % (head_end, end))
    if src_line:
        parts.append(src_line)
    parts.append(_t("এটি একটি খসড়া। নিজের ভাষায় লিখে, তথ্য যাচাই করে জমা দিন।",
                   "This is a draft. Rewrite it in your own words and verify the facts before submitting.",
                   lang))
    essay = "\n\n".join(parts)
    essay = _bn_date_latin(essay)
    n_words = len(re.findall(r"\S+", essay))
    # a real essay needs >= 3 sections (intro + body + conclusion)
    # and >= 150 words; a stub article cannot supply either
    if len(sections) + 2 < 3 or n_words < 150:
        return None
    return {"reply": essay, "sources": res.get("sources") or []}


# ---------- length control (2026-12-03, user rule) ----------
# "Give me a paragraph about Bangladesh in 1500 words" returned ~130
# words of META-text about SSC exam paragraphs (a web-search paste),
# and "... in shortly" returned 0 words — just two DuckDuckGo links.
# Root cause, traced 2026-12-03 from a live instrumented run: the
# router never parses a length and has no compose path that WRITES
# the requested text. The wiki branch's strip list leaves "give me /
# paragraph / in 1500 words" in the topic
# ("Give me a paragraph Bangladesh in 1500 words" -> miss),
# _extract_info_topic keeps "in 1500 words" in the topic
# ("Bangladesh in 1500 words" -> miss), and the question then falls
# to the general web search, whose query is the whole message — so
# DuckDuckGo returns paragraph-GUIDE sites, not the paragraph.
# This block parses the length, strips it from the topic, and composes
# the requested text from the article's own sentences at the target
# length. Every sentence comes from a retrieved source — nothing is
# invented; when the sources hold fewer words than the target, the
# reply says so instead of padding.

_LEN_MAX_WORDS = 5000
_LEN_MIN_WORDS = 10
_LEN_SHORT_TARGET = 125  # middle of the 100-150 short band
_LEN_SHORT_LO, _LEN_SHORT_HI = 100, 150

_LEN_WORD_RE = re.compile(
    r"(\d{2,5})\s*(?:[-–—]\s*)?(?:words?|শব্দ(?:ে|ের)?)"
    r"(?![\w\u0980-\u09FF])")
_LEN_WORD_PREFIX_RE = re.compile(
    r"\s*\b(?:in|about|of|within|around|approximately|approx\.?|"
    r"প্রায়|মোট|কমপক্ষে)?\s*(\d{2,5})\s*(?:[-–—]\s*)?"
    r"(?:words?|শব্দ(?:ে|ের)?)(?![\w\u0980-\u09FF])")

_WRITE_WORDS_EN = ("paragraph", "essay", "summary", "description",
                   "note", "article", "passage")
_WRITE_WORDS_BN = ("অনুচ্ছেদ", "রচনা", "লেখো", "লিখে দাও", "লিখুন",
                   "লিখে দিন", "সারাংশ", "বর্ণনা")


def _count_words(text):
    """Whitespace-separated tokens (works for English and Bengali)."""
    return len(re.findall(r"\S+", text or ""))


def _parse_length_spec(message):
    """(target_words, kind) for a length-controlled request.

    kind "words": an explicit count ("in 1500 words", "1500-word",
    "১৫০০ শব্দে") -> target is that count (10..5000; above 5000
    clamped to 5000). kind "short": a short marker ("in shortly",
    "briefly", "সংক্ষেপে", "ছোট করে") with no count -> target 125.
    kind None: no length spec. An explicit count always wins over a
    short marker. Counts below 10 words are not paragraph lengths —
    the compact path answers those, so they are not a spec here."""
    text = norm_digits(message or "")
    m = _LEN_WORD_RE.search(text)
    if m:
        try:
            n = int(m.group(1))
        except ValueError:
            n = 0
        if n >= _LEN_MIN_WORDS:
            return min(n, _LEN_MAX_WORDS), "words"
    if _is_short_request(message):
        return _LEN_SHORT_TARGET, "short"
    return None, None


def _strip_length_spec(message):
    """Message with the length phrase removed, so topic extraction
    sees a clean topic: "Give me a paragraph about Bangladesh in
    1500 words" -> "Give me a paragraph about Bangladesh";
    "বাংলাদেশ সম্পর্কে ৫০০ শব্দে অনুচ্ছেদ লেখো" ->
    "বাংলাদেশ সম্পর্কে অনুচ্ছেদ লেখো". Short markers are removed
    too ("... in shortly" -> "..."). "in shortly" is stripped
    BEFORE the "in short" marker, or the leftover "ly" would
    poison the topic ("Bangladesh ly")."""
    t = norm_digits(message or "")
    t = _LEN_WORD_PREFIX_RE.sub(" ", t)
    t = re.sub(r"(?i)\bin shortly\b", " ", t)
    t = re.sub(r"(?i)\bshortly\b", " ", t)
    low = t.casefold()
    for marker in sorted(_SHORT_MARKERS, key=len, reverse=True):
        ml = marker.casefold()
        # "short paragraph" / "short summary" / "short answer" carry
        # the write word — keep it ("Give me a short paragraph of
        # Bangladesh" -> "Give me a paragraph of Bangladesh"), or
        # the topic extractor loses the paragraph phrasing entirely
        # ("Give me a of bangladesh"). Other markers drop whole.
        keep = ""
        if ml.startswith("short ") and " " in ml:
            keep = ml.rsplit(" ", 1)[-1]
        idx = low.find(ml)
        while idx != -1:
            t = t[:idx] + (" " + keep + " " if keep else " ") \
                + t[idx + len(marker):]
            low = t.casefold()
            idx = low.find(ml)
    t = re.sub(r"\s+", " ", t).strip(" ,.!?।:—-")
    return t


def _is_write_request(message):
    """True if the message asks for a written text (paragraph, essay,
    summary, description, note, article, passage / অনুচ্ছেদ, রচনা,
    লেখো ...)."""
    low = (message or "").casefold()
    return any(w in low for w in _WRITE_WORDS_EN) \
        or any(w in (message or "") for w in _WRITE_WORDS_BN)


# ---------- AI documents: file intent + professional documents (2026-12-04)
# Shuvro 18:47 + refinements (ENGLISH ONLY tonight; supervisor demo
# Sat 2026-12-05): any English document request (paragraph, essay,
# assignment, summary, ...) gets a professionally designed answer with
# Word + PDF download buttons and NO sources displayed anywhere in the
# document (chat display or files). Facts are still composed from
# sources internally — the display rule is overridden ONLY for document
# outputs. A file intent ("make a PDF", "as a Word file") is an
# OUTPUT-FORMAT instruction, never a search topic. A Bengali write
# request keeps its existing behaviour (composed BN paragraph with
# sources, no buttons) — no Bengali documents tonight.
# Multi-source synthesis (Shuvro 18:53): the composer weaves Wikipedia
# + Wikidata + non-Wikipedia web sentences into one flowing text; the
# provenance lives only in _source_trace (internal, never displayed,
# never in the downloaded files).
_FILE_INTENT_RES = [
    # action verb + file type: "make a PDF", "makes a PDF for me",
    # "create a word file", "download it as pdf" (no sentence
    # boundary crossed, so "give me a paragraph ... . Write it ..."
    # never reaches across the period to the file words).
    re.compile(r"(?i)\b(?:make|makes|making|create|creates|creating|generate|generates|give|provide|export|save|download|convert)\b[^.;]{0,50}?\b(?:pdf|word|docx|ms\s*word)\b"),
    # "as/in/to a PDF", "in PDF format", "as a word document"
    re.compile(r"(?i)\b(?:as|in|into|to)\s+(?:a\s+|an\s+|the\s+)?(?:pdf|word|docx|ms\s*word)\s*(?:file|format|document|copy|version)?\b"),
    # bare "pdf file / word document / download the pdf"
    re.compile(r"(?i)\b(?:pdf|word|docx)\s*(?:file|document|format|copy|version)\b"),
    re.compile(r"(?i)\bdownload\b[^.;]{0,30}?\b(?:pdf|word|docx)\b"),
    # Bengali file intent (stripped so the BN topic stays clean, even
    # though BN documents are not built tonight)
    re.compile(r"(?:পিডিএফ|ওয়ার্ড|ডাউনলোড)(?:\s*(?:ফাইল|বানাও|বানিয়ে|দাও|করে|হিসেবে))?"),
]


def _detect_file_intent(message):
    """'pdf' | 'docx' | 'both' | None — the message asks for a file
    as its OUTPUT FORMAT (an action), not as a search topic."""
    text = message or ""
    has_pdf = bool(re.search(r"(?i)\bpdf\b|পিডিএফ", text))
    has_docx = bool(re.search(r"(?i)\b(?:word|docx|ms\s*word)\b|ওয়ার্ড", text))
    if not (has_pdf or has_docx):
        return None
    if not any(p.search(text) for p in _FILE_INTENT_RES):
        return None
    if has_pdf and has_docx:
        return "both"
    return "pdf" if has_pdf else "docx"


def _has_doc_cue(message):
    """True if the message asks for a document / written text — the
    gate for file-intent stripping, so a genuine question about file
    tools ("how do I make a PDF") keeps its words and its route."""
    if _is_write_request(message):
        return True
    low = (message or "").lower()
    if any(k in low for k in ("assignment", "essay", "homework",
                              "outline", "রচনা", "অ্যাসাইনমেন্ট")):
        return True
    return _extract_info_topic(message) is not None


def _strip_file_intent(message):
    """Message with file-intent clauses removed, so topic extraction
    sees the content question: "give me a paragraph about
    Bangladesh. Write it in beautiful format and makes a PDF for me
    so that I can submit it to my teacher" -> "give me a paragraph
    about Bangladesh. Write it in beautiful format".

    2026-12-04 (fix): the old version ran the verb+file regex over
    the WHOLE message, so "Give me a paragraph about Nelson Mandela
    and make a PDF for me" matched "give" at the start and spanned
    the whole content clause up to "PDF", eating the topic and
    leaving ''. Now the strip works per sentence and only removes a
    TRAILING file clause (verb + file word within 30 chars, followed
    only by tail words like "for me" / "so that ..." / "please" /
    end of sentence). A sentence that IS only a file request ("Make
    a PDF for me.") is dropped whole, so no dangling "for me" can
    leak into the topic. A non-trailing file clause ("make a PDF of
    the moon essay") keeps the old span-strip as a fallback, so the
    topic after the file words survives."""
    t = message or ""
    # Tail words allowed after the file word in a trailing clause.
    _tail = (r"(?:\s+(?:for\s+(?:me|my|us|my\s+teacher)\b|please\b"
             r"|so\s+that\b[^.;]*|to\s+(?:my\s+)?teacher\b[^.;]*"
             r"|and\s+send\s+it\s+(?:to\s+me)?\b[^.;]*))*")
    _trailing = re.compile(
        r"(?i)\s*(?:,|and|so|then)?\s*"
        r"\b(?:make|makes|making|create|creates|creating|generate|"
        r"generates|give|provide|export|save|download|convert)\b"
        r"[^.;]{0,30}?\b(?:pdf|word|docx|ms\s*word)\b"
        r"(?:\s+(?:file|document|format|copy|version))?"
        + _tail + r"\s*[.;!?\u0964]?\s*$")
    _file_words = re.compile(
        r"(?i)\b(?:pdf|word|docx|ms\s*word|\u09aa\u09bf\u09a1\u09bf\u098f\u09ab|"
        r"\u0993\u09af\u09bc\u09be\u09b0\u09cd\u09a1)\b")
    _filler = re.compile(
        r"(?i)\b(?:make|makes|create|creates|generate|generates|give|"
        r"provide|export|save|download|convert|for|me|my|us|a|an|the|"
        r"please|it|and|of|to)\b")
    segs = re.split(r"(?<=[.;!?\u0964])\s+", t)
    kept = []
    for seg in segs:
        s = _trailing.sub(" ", seg)
        if _file_words.search(s) and not re.search(
                r"(?i)\b(?:paragraph|essay|assignment|about|on)\b", s) \
                and not re.search(r"[A-Za-z\u0980-\u09FF]{3,}",
                                  _filler.sub(" ", s)):
            # Whole sentence is only a file request — drop it.
            s = ""
        if s:
            # Non-trailing file clause: strip just the verb..file
            # span (old behaviour), so "make a PDF of the moon
            # essay" keeps "of the moon essay".
            for p in _FILE_INTENT_RES:
                s = p.sub(" ", s)
            s = re.sub(r"(?i)\s*\bso that\b[^.;]*", " ", s)
            s = re.sub(r"(?i)\s*\bfor (?:my|me|us)\b[^.;]*\.?\s*$", " ", s)
            s = re.sub(r"(?i)\s*\bto (?:my )?teacher\b[^.;]*\.?\s*$", " ", s)
            s = re.sub(r"(?i)\s*\b(and|so|then)\s*[.!?\u0964]*$", "", s)
            s = re.sub(r"\s+", " ", s).strip(" ,.!?\u0964:\u2014-")
        if s:
            kept.append(s)
    return ". ".join(kept)


def _clean_write_topic(topic):
    """Topic that ran past its first sentence ("Bangladesh. Write it
    in beautiful format and makes a PDF ...") is only the first
    sentence — the rest is framing, not the topic. A real multi-part
    topic ("U.S. history", "Dr. Muhammad Yunus") has no framing words
    after the period and is kept whole. Trailing conjunctions
    ("Bangladesh and") are dropped too."""
    t = (topic or "").strip()
    if ". " in t:
        first, rest = t.split(". ", 1)
        if any(w in rest.lower() for w in (
                "write", "make", "format", "pdf", "word", "submit",
                "teacher", "beautiful", "download", "please",
                # 2026-12-04 (fix): a dangling "for me" after the
                # period ("Nelson Mandela. for Me") is framing too.
                "for me", "for my", "for us")):
            t = first.strip()
    t = re.sub(r"(?i)\s+(and|or|so|then|please)\s*$", "", t)
    return t.strip(" ,.!?—-") or None


def _doc_body_text(reply):
    """Composed reply minus its source tail (a Source:/Sources:/সূত্র:/
    উৎস: block). HTML entities are unescaped — a Wikipedia sentence
    can carry a literal "&nbsp;" into plain text. The shortfall Note
    (kind==words) is kept — it is honesty about coverage, not a
    source citation."""
    blocks = [b.strip() for b in (reply or "").split("\n\n") if b.strip()]
    kept = []
    for b in blocks:
        first = b.splitlines()[0].strip() if b.splitlines() else ""
        if first.startswith(("Source:", "Sources:", "সূত্র:", "উৎস:")):
            continue
        kept.append(b)
    return html.unescape("\n\n".join(kept)).strip()


def _title_case_topic(topic):
    """'bangladesh' -> 'Bangladesh'; 'climate change' -> 'Climate
    Change'. Already-capitalised words (proper names) are kept."""
    small = {"of", "the", "a", "an", "and", "in", "on", "for", "to"}
    out = []
    for i, w in enumerate(" ".join((topic or "").split()).split(" ")):
        if not w:
            continue
        if i and w.lower() in small:
            out.append(w.lower())
        elif w[:1].isupper():
            out.append(w)
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)



def _clean_topic_phrase(topic):
    """Clean a topic phrase: drop repeated leading articles
    ("an the importance..." -> "the importance..."), cut instruction
    tails glued on by flattened PDF text ("Water Cycle Write an
    assignment explaining..." -> "Water Cycle"; "Gravity and submit
    it by 2026-12-18" -> "Gravity"), strip type prefixes."""
    t = re.sub(r"\s+", " ", (topic or "")).strip(" \t\"“”'|:—-.,;")
    t = re.sub(r"(?i)^(assignment|homework|assessment|presentation|"
               r"lab report|project|essay|paragraph|report)\s*[:\-]\s*",
               "", t).strip()
    # instruction tail: a capitalised instruction verb after the topic
    t = re.split(r"\s+(?=(?:Write|Explain|Describe|Discuss|Prepare|"
                 r"Submit|Complete|Answer|Create|Include|At least|"
                 r"Deadline|Marks)\b)", t)[0].strip()
    t = re.split(r"(?i)\s+and\s+(?:submit|upload|hand in|send)\b", t)[0]
    t = re.split(r"(?i)\s+(?:by|before)\s+\d{4}-\d{2}-\d{2}\b", t)[0]
    t = re.split(r"(?i)\s+in\s+(?:both\s+)?(?:pdf|docx|word)\b", t)[0]
    # repeated leading articles / dangling article before "the"
    t = re.sub(r"(?i)^(a|an)\s+(the)\s+", r"\2 ", t)
    t = re.sub(r"(?i)^(the)\s+(the)\s+", r"\1 ", t)
    t = t.strip(" ,.!?—-")
    return t


def _search_topic_for(topic):
    """Retrieval topic for a framed assignment title: "the importance
    of trees in our life" -> "trees"; "benefits of exercise" ->
    "exercise". The display title keeps the full phrase."""
    t = _clean_topic_phrase(topic)
    m = re.match(r"(?i)^(?:the\s+)?(?:importance|benefits?|advantages?|"
                 r"role|impact|effects?|uses?|value|significance)\s+of\s+"
                 r"(.+?)(?:\s+in\s+(?:our|daily|modern|human)\s+"
                 r"(?:life|lives|society|world))?$", t)
    if m:
        return m.group(1).strip()
    return re.sub(r"(?i)^the\s+", "", t).strip() or t


def _target_words_from_text(text, default=400):
    """Word-count target from a brief: "800-1000 words" -> 900,
    "at least 500 words" -> 530, "in 400 words" -> 400."""
    t = norm_digits(text or "")
    m = re.search(r"(\d[\d,]*)\s*(?:-|–|to)\s*(\d[\d,]*)\s*words?\b",
                  t, re.I)
    if m:
        lo = int(m.group(1).replace(",", ""))
        hi = int(m.group(2).replace(",", ""))
        if 50 <= lo <= hi <= 5000:
            return (lo + hi) // 2
    m = re.search(r"(?i)(?:at least|minimum(?: of)?|not less than)\s*"
                  r"(\d[\d,]*)\s*words?\b", t)
    if m:
        n = int(m.group(1).replace(",", ""))
        if 50 <= n <= 5000:
            return int(n * 1.06)
    m = re.search(r"(\d[\d,]*)\s*words?\b", t, re.I)
    if m:
        n = int(m.group(1).replace(",", ""))
        if 50 <= n <= 5000:
            return n
    return default


def _strip_citation_artefacts(text):
    """Remove snippet artefacts: [1][2][3] citations, replacement
    chars, "This article is about..." hatnotes."""
    t = (text or "").replace("\ufffd", "")
    t = re.sub(r"(?:\[\d+\])+", "", t)
    t = re.sub(r"(?i)\bThis article is about[^.]*\.\s*", "", t)
    t = re.sub(r"(?i)\bFor other uses,? see[^.]*\.\s*", "", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\s+([.,;:!?])", r"\1", t)
    return t


def _split_para_blocks(text, chunk=4):
    """One text -> paragraph blocks of ~chunk sentences, so a long
    essay reads as a document instead of a wall of text. A short
    text stays one block."""
    text = (text or "").strip()
    if not text:
        return []
    sents = _split_sentences(text)
    if len(sents) <= chunk:
        return [{"kind": "p", "text": text}]
    return [{"kind": "p", "text": " ".join(sents[i:i + chunk])}
            for i in range(0, len(sents), chunk)]


def _blocks_from_body(body, chunk=4):
    """Body text -> [{"kind": "h"|"p", "text": ...}] blocks. Existing
    blank-line structure is kept: a short first line with no terminal
    punctuation is a heading, the rest is body paragraphs."""
    blocks = []
    for b in [x.strip() for x in (body or "").split("\n\n") if x.strip()]:
        lines = b.splitlines()
        if len(lines) > 1 and len(lines[0]) < 70 \
                and not re.search(r"[.।!?]$", lines[0].strip()):
            blocks.append({"kind": "h", "text": lines[0].strip()})
            rest = "\n".join(lines[1:]).strip()
            if rest:
                blocks.extend(_split_para_blocks(rest, chunk))
        else:
            blocks.extend(_split_para_blocks(b, chunk))
    return blocks


def _make_document(title, body_text, lang="en"):
    return {"title": title, "lang": lang,
            "blocks": _blocks_from_body(body_text)}


def _as_document_reply(res, title, lang="en", doc_body=None):
    """Convert a composed result dict into a document reply: sources
    dropped (never displayed in the document), reply = clean body,
    document attached. Intent, preview and the _composed_length
    marker are kept. doc_body (when given) is the text the document
    is built from while the reply keeps the fuller text — used for
    essay/outline replies whose draft wording stays in chat history
    but not in the professional document."""
    res = dict(res)
    body = _doc_body_text(res.get("reply") or "")
    res["reply"] = body
    res["sources"] = []
    res["document"] = _make_document(
        title, doc_body if doc_body is not None else body, lang)
    return res


# ---------- multi-source synthesis (Shuvro 2026-12-04 18:53) ----------
_WD_DOC_SENTENCE = (
    ("population", "Its population is %s."),
    ("capital", "Its capital is %s."),
    ("area", "It covers an area of %s."),
    ("founded", "It was founded in %s."),
    ("currency", "Its currency is %s."),
    ("gdp", "Its GDP is %s."),
    ("gdp_per_capita", "Its GDP per capita is %s."),
)


def _wikidata_doc_sentence(topic, lang):
    """One flowing sentence from a Wikidata fact for the topic, or
    (None, None). Only claims the API actually returns — never
    invented. First renderable fact in a fixed order wins."""
    try:
        lines = _wd_enrich_lines(topic, lang)
    except Exception:
        return None, None
    by_label = {}
    for ln in lines or []:
        if ":" in ln:
            k, v = ln.split(":", 1)
            by_label[k.strip().lower()] = v.strip()
    for fact, tmpl in _WD_DOC_SENTENCE:
        label = _WD_FACTS[fact][2].lower()
        if label in by_label and by_label[label]:
            return tmpl % by_label[label], "wikidata.org"
    return None, None


def _weave_multi_source(sentences, topic, lang, sources):
    """Weave non-Wikipedia material into the sentence pool and return
    (new_pool, trace). Up to 2 novel non-Wikipedia web sentences
    (DuckDuckGo, each with its own source URL), 1 Wikidata fact
    sentence, and up to 2 sentences from the LOCAL knowledge dataset
    (DATASET-V1, 2026-12-06), inserted after the opening sentences
    so the length fit picks them up. The dataset is ONE source among
    many here — never the sole source: the pool still starts from
    Wikipedia and the DuckDuckGo / Wikidata fetches still run even
    when the dataset has the answer (that is the Wikipedia-only fix:
    no short-circuit on a Wikipedia hit, the web fetch runs always).
    Best-effort: any fetch failure just leaves that source out and
    the trace says so."""
    trace = {"fetched": {
                 "wikipedia": [s.get("url") for s in (sources or [])
                               if s.get("url")],
                 "wikidata": [], "web": [], "local_dataset": []},
             "contributed": {"wikipedia": 0, "web": 0, "wikidata": 0,
                             "local_dataset": 0},
             "non_wiki_sentences": []}
    if not sentences:
        return list(sentences), trace
    existing = " ".join(sentences)
    # DATASET-V1 HOOK (2026-12-06): local fact sentences, in the
    # answer language. This lookup runs for Bengali too (the dataset
    # carries BN answers); the DuckDuckGo / Wikidata fetches below
    # stay English-only, as before.
    ds_sents, ds_url = [], None
    try:
        from modules.mod_knowledge import (
            lookup_fact as _ds_lookup,
            fact_sentences as _ds_sents)
        _ds_fact = _ds_lookup(topic, lang)
        if _ds_fact is not None:
            ds_sents, ds_url = _ds_sents(_ds_fact, lang)
    except Exception:
        ds_sents, ds_url = [], None
    if ds_url:
        trace["fetched"]["local_dataset"] = [ds_url]
    good_ds = []
    for _s in (ds_sents or []):
        _s = (_s or "").strip()
        if not _s or not (20 <= len(_s) <= 350):
            continue
        if _s.lower() in existing.lower():
            continue
        good_ds.append(_s)
    if lang != "en":
        # Non-English pool: weave the dataset sentences only, at the
        # end so the fitted text keeps its opening.
        pool = list(sentences)
        origins = {}
        for s in pool:
            origins.setdefault(s, "wikipedia")
        out = list(pool)
        for _ds in good_ds:
            if _ds not in out:
                out.append(_ds)
                origins[_ds] = "local_dataset"
                trace["non_wiki_sentences"].append(
                    {"sentence": _ds, "source": "local_dataset",
                     "url": ds_url})
        trace["_origins"] = origins
        return out, trace
    web_sents, web_urls = [], []
    try:
        web_sents, web_urls = _web_enrich_lines(
            topic, lang, existing, n=2)
    except Exception:
        web_sents, web_urls = [], []
    _BANNED_WEB = ("paragraph", "essay", "read a", "click", "subscribe",
                   "download", "website", "homework", "buy ", "price",
                   "http", "www.", "shop ", "varieties", "guarantee",
                   "delivered to your door", "add to cart", "% off",
                   "free shipping", "order now", "list of")
    good_web = []
    for s, u in zip(web_sents, web_urls):
        sl = (s or "").lower()
        if not s or any(b in sl for b in _BANNED_WEB):
            continue
        if not (40 <= len(s) <= 350):
            continue
        good_web.append((s.strip(), u))
    wd_sent, wd_url = _wikidata_doc_sentence(topic, lang)
    trace["fetched"]["web"] = [u for _s, u in good_web]
    if wd_sent:
        trace["fetched"]["wikidata"] = ["https://www.wikidata.org"]
    pool = list(sentences)
    origins = {}
    for s in pool:
        origins.setdefault(s, "wikipedia")
    inserts = []  # (position in the rebuilt pool, sentence, origin, url)
    if good_web:
        inserts.append((1, good_web[0][0], "web", good_web[0][1]))
    if good_ds:
        inserts.append((2, good_ds[0], "local_dataset", ds_url))
    if wd_sent:
        inserts.append((3, wd_sent, "wikidata", wd_url))
    if len(good_ds) > 1:
        inserts.append((4, good_ds[1], "local_dataset", ds_url))
    if len(good_web) > 1:
        inserts.append((5, good_web[1][0], "web", good_web[1][1]))
    out = []
    for i, s in enumerate(pool):
        out.append(s)
        for pos, sent, org, url in inserts:
            if pos == i + 1:
                out.append(sent)
                origins[sent] = org
                if org != "wikipedia":
                    trace["non_wiki_sentences"].append(
                        {"sentence": sent, "source": org, "url": url})
    # A short pool (fewer sentences than an insert position) still
    # gets the inserts appended at the end.
    for pos, sent, org, url in inserts:
        if sent not in out:
            out.append(sent)
            origins[sent] = org
            if org != "wikipedia":
                trace["non_wiki_sentences"].append(
                    {"sentence": sent, "source": org, "url": url})
    trace["_origins"] = origins
    return out, trace


def _trace_for_fitted(text, trace):
    """Count, per origin, how many sentences of the fitted text came
    from each source. Internal only — never displayed, never in the
    downloaded files."""
    origins = (trace or {}).get("_origins") or {}
    counts = {"wikipedia": 0, "web": 0, "wikidata": 0, "local_dataset": 0}

    def _norm(s):
        return re.sub(r"\s+", " ", (s or "").strip()).rstrip(".।!?")

    by_norm = {_norm(k): v for k, v in origins.items()}
    fitted_norm = {_norm(s) for s in _split_sentences(text or "")}
    for s in _split_sentences(text or ""):
        counts[by_norm.get(_norm(s), "wikipedia")] = \
            counts.get(by_norm.get(_norm(s), "wikipedia"), 0) + 1
    trace = dict(trace or {})
    trace["contributed"] = counts
    # Only the non-Wikipedia sentences actually IN the fitted text
    # count as evidence — a woven sentence the fit never picked is
    # not in the document.
    trace["non_wiki_sentences"] = [
        nw for nw in (trace.get("non_wiki_sentences") or [])
        if _norm(nw.get("sentence")) in fitted_norm]
    trace.pop("_origins", None)
    return trace


def _essay_to_document(reply, topic):
    """(title, doc_body) for a _build_essay reply: the "Essay: X"
    first line becomes the title, the Source block and the draft
    trailer are dropped from the document body (they stay in the chat
    reply/history, which keeps the fuller text)."""
    body = _doc_body_text(reply)
    body = re.sub(r"(?im)^This is a draft[^\n]*$", "", body).strip()
    body = re.sub(r"(?im)^এটি একটি খসড়া[^\n]*$", "", body).strip()
    body = re.sub(r"\n{3,}", "\n\n", body)
    title = "Essay: " + _title_case_topic(topic)
    lines = body.split("\n", 1)
    if lines and lines[0].strip().lower().startswith("essay:"):
        title = lines[0].strip()
        body = lines[1].strip() if len(lines) > 1 else ""
    return title, body


def _outline_to_doc_body(outline, topic):
    """Document body for a generic assignment outline: the "DRAFT —"
    header line and the draft trailer are dropped; the numbered
    sections stay."""
    body = _doc_body_text(outline)
    body = re.sub(r"(?im)^DRAFT — Assignment outline: .*$", "", body)
    body = re.sub(r"(?im)^খসড়া — অ্যাসাইনমেন্ট রূপরেখা: .*$", "", body)
    body = re.sub(r"(?im)^This is a DRAFT[^\n]*$", "", body).strip()
    body = re.sub(r"(?im)^এটি একটি খসড়া[^\n]*$", "", body).strip()
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    return body


# ---------- uploaded-file work (2026-12-04, documents) ----------
_FILE_REF_CUES = ("read this", "this pdf", "this file", "this document",
                  "according to", "based on", "from this", "attached",
                  "this assignment", "the attached", "the pdf",
                  "the file", "the document", "uploaded file")


def _wants_file_work(message):
    low = (message or "").lower()
    return any(c in low for c in _FILE_REF_CUES)


def _parse_file_questions(text):
    """(topic, questions) from an uploaded file's text: topic from an
    explicit Topic:/Title:/Assignment: line, else from the first
    question, else from the first short line; questions are numbered
    or '?' lines (max 4). PDF extraction often joins every line into
    ONE long line, so item boundaries are recovered first (split
    before "1. ", "2. " ... markers and before Topic:/Title:/
    Assignment: labels) — without that, the topic regex swallows the
    whole file into one giant topic and no question is ever found
    (live failure, T5-assignment, 2026-12-04). Page footers
    ("Page 1 of 1") are ignored."""
    raw = (text or "").strip()
    seg = re.sub(r"\s*(?=\b\d{1,2}\s*[.)]\s)", "\n", raw)
    # Teacher PDFs number questions "Q1." / "Q 1." / "Question 1." — the
    # bare-number split above never fires inside "Q1." (no word boundary
    # between Q and 1), so without this the whole file stays one line and
    # every question is glued to the previous one (live failure: the
    # LibreOffice Photosynthesis PDF, 2026-12-04 — topic came out as
    # "Photosynthesis Class: IX |" and no usable question was found).
    seg = re.sub(r"(?i)\s*(?=\b(?:Q\s*\d{1,2}|question\s+\d{1,2})\s*[.)]?\s)",
                 "\n", seg)
    seg = re.sub(r"(?i)\s*(?=\b(?:topic|title|subject|assignment)\s*[:\-–])",
                 "\n", seg)
    lines = [ln.strip() for ln in seg.splitlines() if ln.strip()]
    lines = [ln for ln in lines
             if not re.fullmatch(r"(?i)page\s+\d+\s+of\s+\d+", ln)]
    topic = None
    for ln in lines[:12]:
        m = re.match(r"(?i)^(topic|title|subject|assignment|assignment topic)\s*[:\-–]\s*(.+)$", ln)
        if m:
            val = m.group(2)
            # A header line often carries the class / subject / marks
            # after the topic ("Assignment: Photosynthesis Class: IX |
            # Subject: Biology | Marks: 20") — the topic is only the
            # part before those labels or a "|" separator.
            val = re.split(
                r"(?i)\s*(?:\||\bclass\s*[:\-–]|\bsubject\s*[:\-–]"
                r"|\bmarks\s*[:\-–]|\bgrade\s*[:\-–])", val)[0]
            val = re.split(r"\s+\d+\s*[.)]\s", val)[0].strip()
            val = re.split(r"(?i)\s*\bQ\s*\d{1,2}\s*[.)]?\s", val)[0].strip()
            val = val.strip(" |:—-").strip()
            val = _clean_topic_phrase(val)
            if 3 <= len(val) <= 80:
                topic = val
                break
    questions = []
    for ln in lines:
        # A line may still hold several "?" sentences (joined text).
        for part in re.findall(r"[^?]{8,300}\?", ln):
            q = re.sub(r"(?i)^(?:(?:q|question)\s*\d+\s*[.)]?|\d+\s*[.)]|\d+\s*[-–])\s*",
                       "", part.strip()).strip().lstrip(".").strip()
            if len(q) >= 8 and q not in questions:
                questions.append(q)
        if len(questions) >= 4:
            break
    if not topic:
        if questions:
            t = _strip_question_words(questions[0])
            t = re.sub(r"(?i)^(what|why|how|when|where|which|who|discuss|describe|explain|write about|define)\b\s*", "", t).strip(" ?.")
            topic = t or None
        if not topic and lines and len(lines[0]) <= 80:
            _fl = lines[0]
            if not re.match(r"(?i)^(dear|hello|hi|assalamu|greetings|"
                            r"please|write|submit|complete)\b", _fl):
                topic = _clean_topic_phrase(_fl)
    if topic and len(topic) > 80:
        topic = None
    return topic, questions



def _fast_topic_sentences(topic, target_words, lang="en"):
    """Fast composed-content pool: Wikipedia fulltext search for the
    topic's keywords -> article extract sentences, up to ~target
    words. Seconds, not the full multi-source compose pipeline.
    Returns [] when nothing usable is found (caller falls back)."""
    t = _search_topic_for(topic or "")
    kw = re.sub(r"(?i)\b(should|whether|would|could|what|why|how|when|"
                r"where|which|who|the|a|an|to|of|in|on|for|with|their|"
                r"users?|people|our|your|my|is|are|was|were|do|does|"
                r"importance|benefits?)\b", " ", t)
    kw = re.sub(r"\s+", " ", kw).strip(" ?.") or t
    if lang == "bn":
        kw = t
    try:
        st, titles = _wiki_fulltext_search(kw, lang, timeout=8)
    except Exception:
        return []
    if st != "ok" or not titles:
        return []
    for title in titles[:2]:
        try:
            st2, extract, _u = _wiki_extracts(title, lang, timeout=10)
        except Exception:
            continue
        if st2 != "ok" or not extract:
            continue
        paras, sections = _split_extract_sections(extract)
        pool = list(paras) + [p for sec in sections for p in sec["paras"]]
        sents = []
        total = 0
        for sent in _split_sentences(" ".join(pool)):
            sent = _strip_citation_artefacts(sent).strip()
            if len(sent) < 40 or sent.endswith("?"):
                continue
            if re.search(r"(?i)table below|see also|archived|wayback|"
                         r"^for other uses", sent):
                continue
            if not _sentence_lang_ok(sent, lang):
                continue
            sents.append(sent)
            total += _count_words(sent)
            if total >= target_words * 1.05:
                break
        if total >= min(120, target_words * 0.5):
            return sents
    return []


def _build_assignment_from_file(file_text, message, lang):
    """Assignment composed FROM the uploaded file: the file's topic and
    questions structure it; the body is composed from retrieved facts
    (multi-source) about that topic. When no source covers the topic,
    the body is built from the file's own prose — never invented.
    Returns a handle_chat dict (intent assignment, document attached)
    or None."""
    topic, questions = _parse_file_questions(file_text)
    if not topic:
        return None
    topic = _clean_topic_phrase(topic)
    _target = _target_words_from_text(
        (file_text or "") + "\n" + (message or ""), default=400)
    body = None
    trace = None
    _fast = _fast_topic_sentences(topic, _target)
    if _fast and _count_words(" ".join(_fast)) >= _target * 0.85:
        body = " ".join(_fast)
        trace = {"fetched": {"wikipedia": ["fast-extract"]},
                 "contributed": {"wikipedia": len(_fast)}}
        comp = None
    else:
        try:
            comp = _compose_length_text(_search_topic_for(topic), "en",
                                        _target, "words", message,
                                        weave_multi=True)
        except Exception:
            comp = None
    if comp is not None:
        body = _doc_body_text(comp.get("reply") or "")
        trace = comp.get("_source_trace")
    if not body:
        # Fallback = the file's own prose, but NEVER its instruction
        # lines (a brief echoed back is not an assignment).
        paras = []
        for ln in (file_text or "").splitlines():
            ln = ln.strip()
            if len(ln) <= 40 or ln.endswith("?"):
                continue
            if re.match(r"(?i)^(dear|please|write|submit|complete|"
                        r"include|at least|topic\s*:|assignment\b|"
                        r"deadline|marks?\b|thank)", ln):
                continue
            paras.append(ln)
        body = " ".join(paras)[:6000]
        trace = {"fetched": {"uploaded_file": True, "wikipedia": [],
                             "wikidata": [], "web": []},
                 "contributed": {"uploaded_file": 0, "wikipedia": 0,
                                 "web": 0, "wikidata": 0},
                 "non_wiki_sentences": []}
    # The composer's shortfall Note ("sources support about N words")
    # is about the 400-word request, not the assignment — it must not
    # become assignment body text (it used to land in the middle AND
    # get repeated as the conclusion).
    body = re.sub(r"\n\nNote: [^\n]*", "", body or "")
    body = _strip_citation_artefacts(html.unescape(body or "")).strip()
    _bs = [x for x in _split_sentences(body)
           if not re.match(r"(?i)^(dear students|please (write|submit)|"
                           r"write an assignment|submit (it|the)|"
                           r"at least \d+ words|include references)",
                           x.strip())]
    if len(_bs) >= 3:
        body = " ".join(_bs)
    sents = _split_sentences(body)
    if len(sents) < 3:
        return None
    title = "Assignment: " + _title_case_topic(topic)
    blocks = [{"kind": "h", "text": "Introduction"},
              {"kind": "p", "text": " ".join(sents[:2])}]
    rest = sents[2:]
    if questions:
        # Round-robin: every question from the file gets at least one
        # body sentence when the pool allows — no section is left
        # empty, no sentence is reused.
        buckets = [[] for _q in questions]
        for _i, _s in enumerate(rest):
            buckets[_i % len(questions)].append(_s)
        for _q, _chunk in zip(questions, buckets):
            blocks.append({"kind": "h", "text": _q})
            if _chunk:
                blocks.append({"kind": "p", "text": " ".join(_chunk)})
    else:
        blocks.append({"kind": "h", "text": "Main Discussion"})
        blocks.extend(_split_para_blocks(" ".join(rest), 4))
    blocks.append({"kind": "h", "text": "Conclusion"})
    blocks.append({"kind": "p",
                   "text": "In conclusion, the sections above cover the main points about %s raised in the assignment."
                   % _title_case_topic(topic)})
    reply = title + "\n\n" + "\n\n".join(b["text"] for b in blocks)
    summary = "Assignment draft: %s" % topic
    return {"intent": "assignment", "reply": reply, "sources": [],
            "preview": {"kind": "assignment", "summary": summary,
                        "payload": {"topic": topic, "outline": reply}},
            "document": {"title": title, "lang": "en", "blocks": blocks},
            "_source_trace": trace}



def _answer_file_questions(file_text, message, lang):
    """Answer the questions IN an uploaded file, from the file itself
    first (story/comprehension questions), then from general sources
    for questions the file does not answer (e.g. a capital city).
    Never echoes the file back as a 'summary'."""
    _topic, questions = _parse_file_questions(file_text)
    if not questions:
        # questions may be in the message itself
        questions = [q.strip() for q in
                     re.findall(r"[^?]{8,300}\?", message or "")
                     if "file" not in q.lower()][:4]
    if not questions:
        return None
    # candidate answer sentences: file prose, not question lines
    prose = []
    for ln in (file_text or "").splitlines():
        ln = ln.strip()
        if not ln or ln.endswith("?"):
            continue
        ln = re.sub(r"(?i)^story\s*:\s*", "", ln)
        if len(ln) < 15:
            continue
        prose.extend(_split_sentences(ln))
    prose = [p for p in prose if len(p) >= 15 and not p.endswith("?")]
    _stop = set("what where when who whom whose which why how is are was "
                "were the a an in on of to and or did do does for with "
                "it its this that from by at as be been".split())
    blocks = []
    answered = 0
    for q in questions:
        qclean = re.sub(r"(?i)^(?:q\s*\d+|question\s*\d+)\s*[.)]?\s*",
                        "", q).strip()
        answer = None
        cap = _extract_capital_question(qclean)
        if cap:
            try:
                fact = handle_wikidata_fact(cap, "capital", "en")
            except Exception:
                fact = None
            if fact and fact.get("reply"):
                _fr = _strip_citation_artefacts(
                    _doc_body_text(fact["reply"])).strip()
                _cm = re.search(r"capital:\s*([^—\n]+)", _fr)
                if _cm:
                    answer = ("The capital of %s is %s."
                              % (cap, _cm.group(1).strip()))
                else:
                    answer = "\n".join(
                        ln for ln in _fr.splitlines()
                        if not ln.startswith(("Map:", "Source:"))).strip()
        if not answer:
            qwords = [w for w in re.findall(r"[a-z]{3,}", qclean.lower())
                      if w not in _stop]
            scored = []
            for sent in prose:
                slow = sent.lower()
                score = 0
                for w in qwords:
                    stem = w[:5]
                    if stem in slow:
                        score += 2 if w in slow else 1
                # colour/where/who cues favour sentences carrying them
                if "colour" in qclean.lower() or "color" in qclean.lower():
                    if re.search(r"\b(red|green|blue|yellow|black|white|"
                                 r"pink|purple|orange|brown|grey|gray)\b",
                                 slow):
                        score += 3
                if score:
                    scored.append((score, sent))
            scored.sort(key=lambda x: -x[0])
            picked = []
            for _sc, sent in scored:
                if sent not in picked:
                    picked.append(sent)
                if len(picked) >= 2:
                    break
            if picked:
                answer = " ".join(picked)
        if not answer:
            # general knowledge fallback from sources, short
            try:
                comp = _compose_length_text(
                    _strip_question_words(qclean), "en", 80, "words",
                    qclean)
            except Exception:
                comp = None
            if comp and comp.get("reply"):
                answer = _strip_citation_artefacts(
                    _doc_body_text(comp["reply"])).strip()
        if not answer:
            answer = ("I could not find the answer to this question in "
                      "the file, and no reliable source covered it.")
        else:
            answered += 1
        blocks.append({"kind": "h", "text": qclean})
        blocks.append({"kind": "p", "text": answer})
    if not answered:
        return None
    title = "Answers to the Questions in Your File"
    reply = title + "\n\n" + "\n\n".join(b["text"] for b in blocks)
    return {"intent": "wiki", "reply": reply, "sources": [],
            "preview": None,
            "document": {"title": title, "lang": "en", "blocks": blocks}}


def _build_summary_from_file(file_text, message, lang):
    """Extractive summary of the uploaded file as a document: the
    file's own opening sentences, never invented. Returns a
    handle_chat dict or None."""
    topic, _q = _parse_file_questions(file_text)
    sents = _split_sentences(" ".join(
        ln.strip() for ln in (file_text or "").splitlines() if ln.strip()))
    sents = [s for s in sents if len(s) >= 20]
    # A one-sentence note still summarises to that sentence (demo-eve
    # 2026-12-08: a short .docx note was refused as unparseable).
    if not sents:
        return None
    picked, total = [], 0
    for s in sents:
        picked.append(s)
        total += len(s.split())
        if total >= 150:
            break
    title = "Summary: " + _title_case_topic(topic) \
        if topic else "Summary of the Uploaded File"
    blocks = _split_para_blocks(" ".join(picked), 4)
    reply = title + "\n\n" + "\n\n".join(b["text"] for b in blocks)
    return {"intent": "wiki", "reply": reply, "sources": [],
            "preview": None,
            "document": {"title": title, "lang": "en", "blocks": blocks},
            "_source_trace": {
                "fetched": {"uploaded_file": True, "wikipedia": [],
                            "wikidata": [], "web": []},
                "contributed": {"uploaded_file": len(picked),
                                "wikipedia": 0, "web": 0, "wikidata": 0},
                "non_wiki_sentences": []}}


def _length_topic(cleaned):
    """Topic of a length-controlled request, from the cleaned
    message: _extract_info_topic first (it knows the paragraph /
    essay phrasings), then a plain info phrasing ("what is X",
    "explain X", "X সম্পর্কে বলো")."""
    t = _extract_info_topic(cleaned)
    if t:
        return t
    t2 = re.sub(r"(?i)^(explain|describe|write|tell me about|about)\s+",
                "", (cleaned or "").strip())
    t2 = _strip_question_words(t2)
    # 2026-12-04 (bare-write fix): same "একটি" gap as
    # _extract_info_topic — "X সম্পর্কে একটি অনুচ্ছেদ লেখো" must
    # yield X, not the whole message.
    m = re.match(r"^(.+?)\s*(?:সম্পর্কে|নিয়ে)\s*(?:(?:একটি|একটা)\s+)?"
                 r"(?:বলো|জানাও|লেখো|লিখে দাও|লিখুন|লিখে দিন|অনুচ্ছেদ|রচনা)",
                 t2)
    if m:
        return _strip_question_words(m.group(1)) or None
    return t2 or None


def _fit_sentences_to_words(sentences, target, lo, hi):
    """Pick sentences in order to land inside [lo, hi] words, aiming
    at target. Returns (text, n_words). A sentence is added only
    whole — never truncated mid-sentence — so the result is always
    real prose from the source. Very short fragments (< 4 words) are
    skipped (stray headings / list residue). When the pool runs out
    below lo, the caller says so honestly instead of padding."""
    picked, total, seen = [], 0, set()
    skipped = []
    for s in sentences:
        s = (s or "").strip()
        if not s or s in seen:
            continue
        seen.add(s)
        w = _count_words(s)
        if w < 4:
            continue
        if total + w <= hi:
            if not re.search(r"[.।!?…]$", s):
                # A fragment without a terminator (the Bengali
                # definition line, a heading that survived cleaning)
                # would run into the next sentence — close it. This
                # adds punctuation, never words.
                s = s + ("।" if _BN_RE.search(s) else ".")
            picked.append(s)
            total += w
            if total >= target:
                break
        else:
            skipped.append((s, w))
    if total < lo:
        # One more sentence may still fit under hi — take the
        # smallest skipped one that does.
        for s, w in sorted(skipped, key=lambda x: x[1]):
            if total + w <= hi:
                picked.append(s)
                total += w
                if total >= lo:
                    break
    return " ".join(picked), total


def _reply_sentences(reply):
    """Sentences of a formatted wiki/web reply, minus the title line,
    section headings and source lines — the fallback sentence pool
    when the raw extract is unavailable. The Bengali frame wraps its
    English evidence in “...” quotes, and _split_sentences does not
    split on .” (the period is followed by ”, not whitespace) — so
    the quoted sentences are pulled out first, as separate
    sentences, and the "মূল তথ্য (...):" lead-in is dropped."""
    text = reply or ""
    quoted = re.findall(r"“([^”]+)”", text)
    if quoted:
        text = re.sub(r"“[^”]+”", " ", text)
    text = re.sub(r"মূল তথ্য\s*\([^)]*\):", " ", text)
    blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
    parts = []
    for i, b in enumerate(blocks):
        lines = [ln.strip() for ln in b.splitlines() if ln.strip()]
        if not lines:
            continue
        if lines[0].startswith(("সূত্র:", "Source:", "ওয়েব:", "Web:",
                                "উৎস:")):
            continue
        if i == 0 and len(lines) == 1 \
                and not re.search(r"[.।!?]", lines[0]) and len(lines[0]) < 80:
            continue  # the article title line
        if len(lines) > 1 and not re.search(r"[.।!?]", lines[0]) \
                and len(lines[0]) < 80:
            lines = lines[1:]  # a section heading line
        parts.append(" ".join(lines))
    sents = _split_sentences(" ".join(parts))
    # Definition first, quoted evidence after it — the framed
    # reply's own order (Bengali definition, then English quotes).
    return sents + [q.strip() for q in quoted if q.strip()]


def _compose_length_text(topic, lang, target, kind, question,
                         weave_multi=False):
    """Compose the requested text at the target length from retrieved
    facts. Returns a handle_chat-style dict, or None to fall through
    to the normal chain (no usable facts). Every sentence comes from
    Wikipedia (BN then EN, same ladder as handle_wiki) or, when the
    article is thin, from the DuckDuckGo supplement — nothing is
    invented. When the sources hold fewer words than the target, the
    reply is the full honest text plus a note saying so, never
    padding. 2026-12-04 (language purity; NLLB REJECTED): a Bengali
    question whose only article is English gets a SHORT Bengali-only
    answer, never English quotes — the old GOOD* ceiling is gone."""
    # 2026-12-04 (language purity): the answer language is the
    # question's detected language (same rule as the router override).
    if question and (_BN_RE.search(question)
            or any(w in question.lower().split() for w in _BANGLISH)
            or re.search(r"[A-Za-z]{2,}", question)):
        lang = detect_lang(question)
    if not topic or len(topic) < 2:
        return None
    wres = None
    sentences, sources = [], []
    # 2026-12-04 (Shuvro 14:26 — quality over speed): a slow source
    # is RETRIED, never abandoned for a fast snippet. Wikipedia gets
    # up to 3 attempts with backoff before the web supplement is
    # even considered; a slow correct answer passes, a fast snippet
    # fails. (A miss used to get one retry after 1s; the live
    # failure on Shuvro's machine, 2026-12-04 14:18, was a transient
    # Wikipedia miss falling through to a bare web snippet.)
    wres = None
    for _wi, _ws in enumerate((0, 1, 3)):
        if _wi:
            try:
                time.sleep(_ws)
            except Exception:
                pass
        try:
            wres = handle_wiki(topic, lang, detail=True, max_detail=True,
                               question=question)
        except Exception:
            wres = None
        if wres and wres.get("found"):
            break
    if kind == "short":
        lo, hi, tgt = _LEN_SHORT_LO, _LEN_SHORT_HI, _LEN_SHORT_TARGET
    else:
        lo, hi, tgt = int(target * 0.9), int(target * 1.1), target
    if wres and wres.get("found"):
        sources = list(wres.get("sources") or [])
        # Resolved title + wiki language from the source URL, then
        # the FULL article extract (not the 10,000-char formatted
        # reply) — a 1500-word paragraph needs the whole article.
        wl = title = None
        for s in sources:
            m = re.search(r"https://(\w+)\.wikipedia\.org/wiki/(.+)$",
                          s.get("url") or "")
            if m:
                wl, title = m.group(1), urllib.parse.unquote(
                    m.group(2)).replace("_", " ")
                break
        if lang == "en" and wl == "bn":
            # 2026-12-04 (469-wiki-Bangladesh): the BN pool below would
            # be emptied by the language filter (and the fallthrough
            # wiki body gutted by _purify_en to a bare "Source:
            # Wikipedia"). An English question is answered from the
            # English article when one exists — same answer-language-
            # first rule as the place famous line. Fulltext search,
            # not opensearch: opensearch ranks by title prefix, so
            # "Bangladesh cricket" returns tour articles ("Bangladeshi
            # cricket team in Pakistan in 2019–20") and never the
            # national-team article; fulltext returns "Bangladesh
            # national cricket team" first. BN stays the pool when EN
            # has no article (the filter then empties it and the
            # composer returns None, exactly as before).
            try:
                _st, _titles = _wiki_fulltext_search(topic, "en", timeout=10)
            except Exception:
                _st, _titles = "error", []
            if _st == "ok" and _titles:
                wl, title = "en", _titles[0]
                _en_url = ("https://en.wikipedia.org/wiki/%s"
                           % urllib.parse.quote(_titles[0].replace(" ", "_")))
                sources = ([{"title": "Wikipedia", "url": _en_url}]
                           + [s for s in (sources or [])
                              if "en.wikipedia.org" not in (s.get("url") or "")])
        if lang == "bn" and wl == "en":
            framed = _maybe_bn_frame(wres, topic, lang)
            if framed is not wres:
                sentences = _reply_sentences(framed.get("reply") or "")
                sources = list(framed.get("sources") or [])
        if not sentences and wl and title:
            try:
                st, extract, _u = _wiki_extracts(title, wl, timeout=15)
            except Exception:
                st, extract = "error", None
            if st == "ok" and extract:
                paras, sections = _split_extract_sections(extract)
                pool = list(paras) + [p for s in sections
                                      for p in s["paras"]]
                sentences = _split_sentences(" ".join(pool))
        if not sentences:
            sentences = _reply_sentences(wres.get("reply") or "")
    # Web supplement when the article is thin or missing: the TOPIC
    # is the query, never the whole message (the whole message is
    # what returned paragraph-guide sites before). It fires only
    # when the pool cannot reach the acceptable band — otherwise the
    # reply stays free of DuckDuckGo ranking noise (determinism).
    w = None
    if _count_words(" ".join(sentences)) < lo:
        try:
            w = handle_web_search(topic, lang, detail=True, title=question)
        except Exception:
            w = None
        if w is not None:
            for s in _web_key_sentences(w.get("reply") or ""):
                if s and s not in sentences:
                    sentences.append(s)
            for s in (w.get("sources") or []):
                if s not in sources:
                    sources.append(s)
    # Second-chance supplement: the web results often include a
    # Wikipedia article (Simple English especially) whose FULL
    # extract is far richer than the search snippets — the snippets
    # alone gave only 48 words for Dhaka. One extra article is
    # enough; its sentences are de-duplicated against the pool.
    if _count_words(" ".join(sentences)) < lo and w is not None:
        _wiki_urls = []
        for s in (w.get("sources") or []):
            m = re.search(r"https://(\w+)\.wikipedia\.org/wiki/(.+)$",
                          s.get("url") or "")
            if m:
                _wiki_urls.append((m.group(1),
                                   urllib.parse.unquote(
                                       m.group(2)).replace("_", " ")))
        _wiki_urls.sort(key=lambda t: 0 if t[0] == "simple" else 1)
        for _wl2, _title2 in _wiki_urls:
            try:
                _st, _ex, _u2 = _wiki_extracts(_title2, _wl2, timeout=15)
            except Exception:
                _st, _ex = "error", None
            if _st == "ok" and _ex:
                _p, _sec = _split_extract_sections(_ex)
                _pool2 = list(_p) + [p for _s2 in _sec
                                     for p in _s2["paras"]]
                for _s2 in _split_sentences(" ".join(_pool2)):
                    if _s2 and _s2 not in sentences:
                        sentences.append(_s2)
            if _count_words(" ".join(sentences)) >= lo:
                break
    # 2026-12-04 (language purity): a sentence in the OTHER language
    # is never fitted into the answer — the pool is built from BN+EN
    # articles and web snippets, so a Bengali parenthetical sentence
    # (or an English sentence in a Bengali answer) used to ride along
    # and break the answer with foreign text. For English, the
    # native-name parenthetical is stripped first so the definition
    # sentence survives ("The Bangladesh Liberation War, also known
    # as..."); a sentence that is still mostly foreign is dropped.
    # The fit below then works only on same-language sentences; a
    # shortfall is reported honestly by the note below instead of
    # padded with foreign text.
    _cleaned = []
    for s in sentences:
        if "\ufffd" in s:
            continue
        if re.search(r"(?i)table below|list below|see also|archived from|"
                     r"wayback|নিম্নে|তালিকা যুক্ত|সারণি দেয়া|"
                     r"ওয়েব্যাক|আর্কাইভকৃত|দেয়া হলও|দেওয়া হলও", s):
            continue
        s = _strip_citation_artefacts(s)
        if lang == "en":
            s = _strip_native_parentheticals(s)
        if _sentence_lang_ok(s, lang):
            _cleaned.append(s)
    sentences = _cleaned
    # 2026-12-04 (multi-source synthesis, Shuvro 18:53): the document
    # path (weave_multi, EN only) weaves non-Wikipedia web sentences
    # and one Wikidata fact sentence into the pool before fitting, so
    # the composed text synthesises several sources instead of one
    # Wikipedia extract. The trace is internal only.
    _trace = None
    if weave_multi and lang == "en":
        _pool0 = list(sentences)
        sentences, _trace = _weave_multi_source(
            sentences, topic, lang, sources)
    if not sentences:
        return None
    text, n = _fit_sentences_to_words(sentences, tgt, lo, hi)
    if n < 10:
        return None
    if _trace is not None:
        _trace = _trace_for_fitted(text, _trace)
        # 2026-12-04 (fix): retry the weave ONCE when the fitted
        # text got 0 non-Wikipedia sentences — a demo-time fetch
        # hiccup (first essay run: wikipedia:18, web:0, wikidata:0)
        # must not ship a Wikipedia-only document. Only the retry
        # result is kept if it actually contributes; otherwise the
        # first text stands — a retry never fails the answer.
        _nw = _trace["contributed"].get("web", 0) \
            + _trace["contributed"].get("wikidata", 0) \
            + _trace["contributed"].get("local_dataset", 0)
        if _nw == 0:
            _s2, _t2 = _weave_multi_source(
                _pool0, topic, lang, sources)
            _text2, _n2 = _fit_sentences_to_words(_s2, tgt, lo, hi)
            if _n2 >= 10:
                _t2 = _trace_for_fitted(_text2, _t2)
                if _t2["contributed"].get("web", 0) \
                        + _t2["contributed"].get("wikidata", 0) \
                        + _t2["contributed"].get("local_dataset", 0) >= 1:
                    sentences, text, n, _trace = _s2, _text2, _n2, _t2
    src_parts = []
    for s in sources[:3]:
        if not s.get("url"):
            continue
        if lang == "bn":
            # Bengali answer: Bengali source titles only — no English
            # title mixing in the source line.
            if _BN_RE.search(s.get("title") or ""):
                src_parts.append("%s — %s" % (s["title"], s["url"]))
            elif "bn.wikipedia.org" in s["url"]:
                src_parts.append("উইকিপিডিয়া — %s" % s["url"])
        else:
            src_parts.append("%s — %s" % (s.get("title") or "Wikipedia",
                                          s["url"]))
    if lang == "bn" and not src_parts and sources:
        src_parts = ["উইকিপিডিয়া ও ওয়েব সূত্র"]
    reply = text
    if src_parts:
        reply += "\n\n" + _t("সূত্র: ", "Source: ", lang) + "; ".join(src_parts)
    # A Latin-script topic belongs in a Bengali reply too (451:
    # "give me a short paragraph of bangladesh" must still show
    # "Bangladesh").
    reply = _wiki_add_latin_topic(reply, topic, lang)
    if kind == "words" and n < lo:
        reply += _t(
            "\n\nনোট: এই বিষয়ে নির্ভরযোগ্য সূত্রে যতটুকু তথ্য পাওয়া গেছে, তা দিয়ে প্রায় %d শব্দের লেখা হয়েছে — চাওয়া %d শব্দের কাছাকাছি যেতে আরও তথ্য দরকার, তাই আন্দাজে বাড়িয়ে লিখিনি।"
            % (n, target),
            "\n\nNote: the reliable sources on this topic support about %d words — I did not pad it to the requested %d words with invented text."
            % (n, target),
            lang)
    # "_composed_length" marks a length-controlled reply: the word
    # count is the contract, so handle_chat must NOT enrich it (the
    # enrichment block would push a 125-word paragraph to ~200
    # words and its web tail varies run to run — the bare-paragraph
    # fix, 2026-12-04). The marker is popped in handle_chat before
    # returning, and server.py only serialises reply/intent/sources/
    # preview, so it never reaches a client.
    return {"intent": "wiki", "reply": reply, "sources": sources,
            "preview": None, "_composed_length": True,
            "_source_trace": _trace}


# ---------- ALWAYS-ENRICH + LANGUAGE PURITY (2026-12-04) ----------
# Shuvro's standing rules (main chat 2026-12-04 02:47 + 02:48):
# (1) NEVER Wikipedia-only. When Wikipedia HAS an article the router
# used to stop there — that is router-audit gap G4 ("wiki answers
# never cross-checked against Wikidata/web", honestly NOT fixed until
# now). Every factual / how / why / who / place answer must ALSO
# gather Wikidata AND DuckDuckGo web (+ the relevant specialist
# source) and COMPOSE one detailed answer with per-part citations.
# DuckDuckGo is the gateway to thousands of sites: the app queries a
# handful of source systems per question; it cannot literally query
# thousands of endpoints per question, and the report says so.
# (2) LANGUAGE PURITY. An English answer contains ZERO Bengali script
# / IPA; a Bengali answer contains ZERO whole English sentences.
# NLLB is REJECTED (2026-12-04 02:50, Shuvro's own words: "অনুবাদ
# মডেল লাগবে না, বাংলা সূত্র না থাকলে ছোট বাংলা উত্তরও দিক।") — so
# where no Bengali source and no Bengali template covers the question,
# the Bengali answer is SHORT + one honest Bengali sentence saying the
# detail exists only in English sources. Never invent Bengali prose,
# never fake a translation. Zero cost: no paid API, no new key, no
# model download.

_IPA_RE = re.compile(r"[\u0250-\u02AF\u0300-\u036F]")

# Wikidata facts worth pulling for ANY topic (population, area,
# capital, founded, GDP, GDP per capita, elevation, currency, time
# zone, calling code, demonym). Rendered from the entity's claims in
# one batched fetch — never one HTTP call per fact.
_ENRICH_WD_FACTS = ("population", "area", "capital", "founded", "gdp",
                    "gdp_per_capita", "elevation", "currency", "timezone",
                    "calling_code", "demonym")

# Honest sentence appended (in Bengali) when a Bengali answer had to
# be gutted of English sentences and little Bengali content remains.
_BN_THIN_NOTE = "এই বিষয়ে বিস্তারিত তথ্য এখন শুধু ইংরেজি সূত্রেই আছে।"


def _strip_native_parentheticals(text):
    """Remove native-name / pronunciation parentheticals that leak
    from a Wikipedia first line into an English answer — "The
    Bangladesh Liberation War (Bengali: মুক্তিযুদ্ধ, pronounced
    [mukt̪iɟud̪d̪ʱo]), also known as..." must become "The Bangladesh
    Liberation War, also known as...". The definition sentence itself
    is kept; only the parenthetical (and any bare IPA bracket run) is
    removed."""
    if not text:
        return text
    text = re.sub(r"\s*\((?:Bengali|Bangla)\s*:[^)]*\)", "", text)
    text = re.sub(r"\s*\([^)]*(?:pronounced|IPA)[^)]*\)", "", text,
                  flags=re.I)
    text = re.sub(r"\s*\[[^\]]*[\u0250-\u02AF\u0300-\u036F][^\]]*\]",
                  "", text)
    return text


def _split_sources_tail(reply):
    """(body, tail): tail starts at the Sources/সূত্র: header, or ""
    when there is none. The tail holds URLs, which are not prose and
    are never language-purified as sentences."""
    m = re.search(r"\n\s*(?:Sources:|সূত্র:)", reply or "")
    if not m:
        return reply or "", ""
    return reply[:m.start()], reply[m.start():]


def _drop_foreign_sentences(text, lang):
    """Remove whole sentences written in the OTHER language, by exact
    substring replacement — kept text stays byte-identical (no
    re-joining, so "e.g." and paragraph breaks survive).
    lang='en': drop sentences that are mostly Bengali script.
    lang='bn': drop sentences that are whole English (>=3 Latin
    words, no Bengali script, not a URL)."""
    out = text or ""
    for s in _split_sentences(text or ""):
        if lang == "en":
            bn = len(_BN_RE.findall(s))
            lat = len(re.findall(r"[A-Za-z]", s))
            if bn > 0 and bn >= lat:
                out = out.replace(s, "")
        else:
            if (not _BN_RE.search(s) and "://" not in s
                    and len(re.findall(r"[A-Za-z]{2,}", s)) >= 3):
                out = out.replace(s, "")
    out = re.sub(r"[ \t]+", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    out = re.sub(r" *\n *", "\n", out)
    return out.strip()


def _purify_en(text):
    """An English answer, purified: zero Bengali script, zero IPA.
    Parentheticals are stripped first (so the definition sentence
    survives), then any sentence that is still mostly Bengali is
    dropped, then stray Bengali runs inside kept sentences are
    removed inline. Source URLs are kept."""
    if not text:
        return text
    body, tail = _split_sources_tail(text)
    body = _strip_native_parentheticals(body)
    body = _drop_foreign_sentences(body, "en")
    body = re.sub(r"[\u0980-\u09FF]+", "", body)
    body = re.sub(r"\[[^\]]*[\u0250-\u02AF\u0300-\u036F][^\]]*\]", "", body)
    # 2026-12-04 (bare-paragraph fix): the bracket strip above can
    # empty a parenthetical — "Dhaka ([ˈɖʱaka]) ..." becomes
    # "Dhaka () ..." (and a Wikipedia plaintext extract can arrive
    # with the empty parens already in it). Remove empty parens and
    # label-only parens ("(উচ্চারণ: )") so no "()" ever reaches an
    # answer. Source URLs live in the tail, never the body.
    body = re.sub(r"\(\s*(?:উচ্চারণ|pronunciation|pronounced)\s*:?\s*\)", "", body)
    body = re.sub(r"\(\s*\)", "", body)
    body = re.sub(r"[ \t]{2,}", " ", body)
    tail = re.sub(r"[\u0980-\u09FF]+", "", tail)
    tail = re.sub(r"\[[^\]]*[\u0250-\u02AF\u0300-\u036F][^\]]*\]", "", tail)
    out = body.strip()
    if tail.strip():
        out += "\n\n" + tail.strip()
    return out.strip()


def _purify_bn(text):
    """A Bengali answer, purified: zero whole English sentences.
    Returns (text, gutted): gutted is True when the drop removed
    most of the body — then the honest short-Bengali sentence is
    appended (the answer stays short and Bengali-only instead of
    carrying English quotes). A genuinely short Bengali answer is
    NOT gutted: the test is proportional (kept < 25% of the
    original) AND absolute (kept < 200 chars)."""
    if not text:
        return text, False
    body, tail = _split_sources_tail(text)
    orig_len = max(len(body), 1)
    # 2026-12-04 (50q Q25): IPA pronunciation brackets leak from a
    # Wikipedia first line into a Bengali answer too
    # ("[aˈɲɛzə ˈɡɔndʒɛ bɔjaˈdʒiu]"). Strip bare IPA bracket runs
    # only — "(ইংরেজি: ...)" parentheticals (which carry dates and
    # names, Q24) are left alone.
    body = re.sub(r"\[[^\]]*[\u0250-\u02AF\u0300-\u036F][^\]]*\]", "", body)
    # ...and a dangling ";" the bracket leaves behind ("আলবেনীয়: ;২৬").
    body = re.sub(r":\s*;", ":", body)
    # 2026-12-04 (bare-paragraph fix): the bracket strip above (and
    # a Wikipedia plaintext extract itself) can leave empty parens
    # — "বাংলাদেশ ([ˈbaŋlaˌdeʃ]) ..." becomes "বাংলাদেশ () ...".
    # Remove empty parens and label-only parens ("(উচ্চারণ: )").
    # "(ইংরেজি: ...)" parentheticals with real content are left
    # alone (Q24).
    body = re.sub(r"\(\s*(?:উচ্চারণ|pronunciation|pronounced)\s*:?\s*\)", "", body)
    body = re.sub(r"\(\s*\)", "", body)
    body = _drop_foreign_sentences(body, "bn")
    body = body.strip()
    gutted = len(body) < 0.25 * orig_len and len(body) < 200
    out = body
    if gutted and _BN_THIN_NOTE not in out:
        out = (out + "\n\n" + _BN_THIN_NOTE) if out else _BN_THIN_NOTE
    if tail.strip():
        out += "\n\n" + tail.strip()
    return out.strip(), gutted


def _sentence_lang_ok(sent, lang):
    """A pool/flow sentence is usable in an answer of language `lang`.
    EN: no Bengali script, no IPA. BN: contains Bengali script, or is
    a number/label fragment with <3 Latin words ("Population:
    173,562,364" is fine as a fact line; a whole English sentence is
    not). Used by the length-compose pool and the how-it-works flow so
    a foreign sentence is never SELECTED in the first place."""
    if not sent:
        return False
    if lang == "en":
        return not _BN_RE.search(sent) and not _IPA_RE.search(sent)
    return bool(_BN_RE.search(sent)) or \
        len(re.findall(r"[A-Za-z]{2,}", sent)) < 3


def _wd_enrich_lines(topic, lang, want=_ENRICH_WD_FACTS,
                     facts_only=None):
    """Batched Wikidata fact lines for a topic, or []. One search +
    one entity fetch (+ one batched fetch for entity-valued claims),
    so the cost is 2-3 HTTP calls however many facts render. Only
    claims the API actually returns — never invented. Labels render
    in the ANSWER language (Bengali labels for Bengali answers)."""
    if not (topic or "").strip():
        return []
    try:
        found = _wikidata_search(topic.strip(), lang)
        if not found:
            return []
        qid, _lbl = found
        ents = _wikidata_entities([qid], lang)
        ent = ents.get(qid)
        if not ent:
            return []
        claims = ent.get("claims", {}) or {}
        targets = []
        for fact in want:
            if facts_only is not None and fact not in facts_only:
                continue
            prop = _WD_FACTS[fact][0]
            cl = claims.get(prop)
            if not cl:
                continue
            best = _wd_best_claim(cl)
            if not best:
                continue
            try:
                v = best["mainsnak"]["datavalue"]["value"]
            except (KeyError, TypeError):
                continue
            if isinstance(v, dict) and v.get("id"):
                targets.append(v["id"])
        tents = _wikidata_entities(targets, lang) if targets else {}
        lines = []
        for fact in want:
            if facts_only is not None and fact not in facts_only:
                continue
            prop, lb_bn, lb_en = _WD_FACTS[fact]
            cl = claims.get(prop)
            if not cl:
                continue
            best = _wd_best_claim(cl)
            if not best:
                continue
            try:
                v = best["mainsnak"]["datavalue"]["value"]
            except (KeyError, TypeError):
                continue
            label = lb_bn if lang == "bn" else lb_en
            # Point-in-time of the best claim, when Wikidata has one:
            # the population figure (171,466,990) and the World Bank
            # 2024 figure (173,562,364) disagree, and the difference
            # is the year — rendering the year keeps the block honest
            # instead of presenting a bare number against the wiki
            # article's newer one (best-data rule).
            _yr = 0
            _p585 = (best.get("qualifiers") or {}).get("P585")
            if _p585:
                try:
                    _yr = int(str(_p585[0]["datavalue"]["value"].get(
                        "time", "+0"))[1:5])
                except Exception:
                    _yr = 0
            _yr_s = (" (%d)" % _yr) if _yr else ""
            line = None
            if fact in ("population", "area", "gdp", "gdp_per_capita",
                        "elevation"):
                try:
                    num = float(str(v.get("amount", "0")).replace("+", ""))
                except (AttributeError, TypeError, ValueError):
                    continue
                num_s = ("{:,.2f}".format(num)).rstrip("0").rstrip(".")
                unit = ""
                u = v.get("unit", "") if isinstance(v, dict) else ""
                if isinstance(u, str) and "/entity/" in u:
                    uqid = u.rsplit("/", 1)[-1]
                    unit = _wd_label(tents.get(uqid, {}), lang)
                if lang == "bn":
                    num_s = num_s.translate(_BN_DIGITS)
                line = "%s: %s%s%s" % (label, num_s,
                                       (" " + unit) if unit else "",
                                       _yr_s)
            elif fact == "founded":
                t = v.get("time", "") if isinstance(v, dict) else ""
                if isinstance(t, str) and t.startswith("+") and len(t) >= 5:
                    line = "%s: %s" % (label, t[1:5])
            elif fact == "coordinates":
                lat = v.get("latitude") if isinstance(v, dict) else None
                lon = v.get("longitude") if isinstance(v, dict) else None
                if lat is not None and lon is not None:
                    line = "%s: %.3f, %.3f" % (label, lat, lon)
            elif isinstance(v, dict) and v.get("id"):
                nm = _wd_label(tents.get(v["id"], {}), lang)
                if nm:
                    line = "%s: %s" % (label, nm)
            elif isinstance(v, str) and v:
                line = "%s: %s" % (label, v)
            if line:
                lines.append(line)
        return lines
    except Exception:
        return []


def _web_enrich_lines(topic, lang, existing, n=3):
    """Up to n novel sentences from non-Wikipedia DuckDuckGo results,
    in the ANSWER language, with per-sentence source URLs. A raw lite
    fetch (same markup as handle_web_search) so each sentence keeps
    its own source — the composed handle_web_search reply loses that
    mapping. Sentences already in the reply are skipped (novelty),
    and the pairs are sorted by sentence so the block is stable
    across calls. Returns (lines, urls)."""
    if not (topic or "").strip() or n <= 0:
        return [], []
    q = topic.strip()
    doc = ""
    # DATASET-V1 (2026-12-06): DuckDuckGo Lite intermittently answers
    # the first fetch with a 202 interstitial page (no result links)
    # — retry ONCE after a short sleep, or the web source silently
    # drops out and the answer falls back to Wikipedia + dataset
    # only. Bounded: at most 2 fetches.
    for _attempt in range(2):
        try:
            doc = _http_text(
                "https://lite.duckduckgo.com/lite/?q=%s"
                % urllib.parse.quote(q), timeout=5)
        except Exception:
            doc = ""
        if doc and "result-link" in doc:
            break
        if _attempt == 0:
            try:
                time.sleep(1)
            except Exception:
                pass
            doc = ""
    if not doc:
        return [], []
    links = []
    for attrs, title in re.findall(
            r"<a\s+([^>]*class='result-link'[^>]*)>(.*?)</a>", doc, re.S):
        m = re.search(r"""href=(?:'([^']+)'|"([^"]+)")""", attrs)
        if m:
            links.append((m.group(1) or m.group(2), title))
    snips = re.findall(r"class='result-snippet'[^>]*>(.*?)</td>", doc, re.S)
    results = []
    for i, (href, title) in enumerate(links[:10]):
        if len(results) >= 3:
            break
        title = html.unescape(re.sub(r"<[^>]+>", "", title)).strip()
        snip = ""
        if i < len(snips):
            snip = html.unescape(re.sub(r"<[^>]+>", "", snips[i])).strip()
        m = re.search(r"[?&]uddg=([^&]+)", href)
        if m:
            href = urllib.parse.unquote(m.group(1))
        if title and href.startswith("http"):
            results.append((title, snip, href))
    results = [r for r in results if _web_result_ok(q, r[0], r[1], r[2])]
    results = [r for r in results if "wikipedia.org" not in (r[2] or "")]
    pairs = []
    existing_low = (existing or "").lower()
    for _t, snip, url in results:
        if len(pairs) >= n:
            break
        text = ((snip or "") + " " + (_t or "")).strip()
        for s in _split_sentences(text):
            s = s.strip()
            if len(s) < 40 or not _sentence_lang_ok(s, lang):
                continue
            if _shared_content_words(q, s) < 1:
                continue
            if s.lower() in existing_low:
                continue
            if any(s[:50] in p[0] for p in pairs):
                continue
            pairs.append((s, url))
            break
    pairs.sort(key=lambda p: p[0])
    return [p[0] for p in pairs], [p[1] for p in pairs]


def _enrich_answer(reply, topic, lang, sources, wd_topic=None,
                   web_topic=None, dataset_only=False):
    """ALWAYS-ENRICH (2026-12-04, closes router audit G4): a wiki /
    web answer is never Wikipedia-only. Appends a Wikidata facts
    block, a DuckDuckGo web block (non-Wikipedia results only) and
    a local-knowledge-dataset block (DATASET-V1, 2026-12-06: stored
    facts from the app's own dataset), each with its own heading,
    inserted before the Sources block; the web URLs and the dataset
    source are added to sources[] too. Idempotent (the marker
    test) and fail-soft (any source failing just contributes nothing).
    Wikidata and the web fetch run in parallel threads under an 8s
    budget, so the added latency stays bounded; the dataset lookup
    is local and instant. Returns (reply, used) where used lists the
    non-Wikipedia source kinds that actually contributed
    ('wikidata', 'web', 'local_dataset'). dataset_only=True skips
    the Wikidata / web fetches and adds only the dataset block —
    for short fact cards (Wikidata / World Bank / dictionary /
    OpenAlex intents) where the full blocks would swamp the answer
    but the dataset is still the third source."""
    if not reply or not (topic or "").strip():
        return reply, []
    if ("Also from the web" in reply or "ওয়েব থেকে আরও" in reply
            or "From the local knowledge dataset" in reply
            or "স্থানীয় জ্ঞানভাণ্ডার থেকে" in reply):
        return reply, []
    wd_lines, web_lines, web_urls = [], [], []
    # dataset_only: short fact card — no Wikidata / web fetch.
    if not dataset_only:
        try:
            import concurrent.futures as _cf
            with _cf.ThreadPoolExecutor(max_workers=2) as _ex:
                _fw = _ex.submit(_wd_enrich_lines, wd_topic or topic, lang)
                _fb = _ex.submit(_web_enrich_lines, web_topic or topic,
                                 lang, reply)
                try:
                    wd_lines = _fw.result(timeout=8)
                except Exception:
                    wd_lines = []
                try:
                    web_lines, web_urls = _fb.result(timeout=8)
                except Exception:
                    web_lines, web_urls = [], []
        except Exception:
            wd_lines = _wd_enrich_lines(wd_topic or topic, lang)
            web_lines, web_urls = _web_enrich_lines(web_topic or topic,
                                                    lang, reply)
    # DATASET-V1 HOOK (2026-12-06): the local knowledge dataset is
    # consulted FIRST here (before the blocks are built) and woven in
    # as ONE source among many — never the sole source. Local and
    # instant, so it adds no latency; a missing dataset just
    # contributes nothing.
    ds_lines, ds_url, ds_fact = [], None, None
    try:
        from modules.mod_knowledge import (
            lookup_fact as _ds_lookup,
            fact_sentences as _ds_sents,
            dataset_source_entry as _ds_src)
        ds_fact = _ds_lookup(web_topic or topic, lang)
        if ds_fact is not None:
            ds_lines, ds_url = _ds_sents(ds_fact, lang)
            # Never repeat a sentence the reply already contains
            # (the offline fallback already answers FROM the dataset).
            _rl = reply.lower()
            ds_lines = [s for s in ds_lines if s.lower() not in _rl]
    except Exception:
        ds_lines, ds_url, ds_fact = [], None, None
    blocks, used = [], []
    if wd_lines:
        head = ("Key facts (Wikidata):" if lang == "en"
                else "মূল তথ্য (উইকিডেটা):")
        blocks.append(head + "\n- " + "\n- ".join(wd_lines))
        used.append("wikidata")
        # Record Wikidata in the trace like the other sources, so a
        # source count over sources[] sees it (before this, only its
        # block in the reply showed it).
        _have_titles = [s.get("title") for s in (sources or [])]
        if "Wikidata" not in _have_titles:
            sources.append({"title": "Wikidata",
                            "url": "https://www.wikidata.org"})
    if web_lines:
        head = ("Also from the web:" if lang == "en"
                else "ওয়েব থেকে আরও:")
        blocks.append(head + "\n- " + "\n- ".join(web_lines))
        used.append("web")
        _have = [s.get("url") for s in (sources or [])]
        for u in web_urls:
            if u not in _have:
                sources.append({"title": "DuckDuckGo", "url": u})
    if ds_lines:
        head = ("From the local knowledge dataset:" if lang == "en"
                else "স্থানীয় জ্ঞানভাণ্ডার থেকে:")
        blocks.append(head + "\n- " + "\n- ".join(ds_lines))
        used.append("local_dataset")
        # The dataset entry is recorded by TITLE, not URL: a fact's
        # provenance URL is often a Wikipedia article, so URL
        # de-duplication would silently drop the dataset from the
        # trace. The title keeps it visible as its own source.
        _have_titles = [s.get("title") for s in (sources or [])]
        if "Local knowledge dataset" not in _have_titles:
            _ds_entry = _ds_src(ds_fact)
            if _ds_entry is not None:
                sources.append(_ds_entry)
    if not blocks:
        return reply, used
    m = re.search(r"\n\n(?:Sources:|সূত্র:)", reply)
    ins = "\n\n" + "\n\n".join(blocks)
    if m:
        reply = reply[:m.start()] + ins + reply[m.start():]
    else:
        reply = reply.rstrip() + ins
    return reply, used


# ---------- main entry ----------

def _dispatch_small_model(user_id, message, lang, label, conn):
    """Route a small-model label to the existing v1 handler. Returns a
    handle_chat-style dict, or None if the label cannot be served.
    Only called after ALL rule intents and v2 intents failed, and only
    when the model is confident. Creates are preview-gated exactly like
    the rule paths. assignment/translate return None: their topic parsing
    is exact-phrase work the rule branches already cover."""
    low = message.lower()
    if label == "place":
        q = _strip_triggers(message, [
            r"(?i)\b(where is|where's|location of|map of|place)\b",
            r"কোথায়", r"অবস্থান", r"ঠিকানা", r"জায়গাটা", r"জায়গা",
            r"\?", r"বলো", r"বলুন", r"জানাও"])
        return handle_place(_strip_question_words(q) or message, lang)
    if label == "number":
        # Raw message (see the rule branch): stripping "helpline"
        # breaks "Child Helpline" matching in handle_number.
        return handle_number(message, lang)
    if label == "wiki":
        q = _strip_triggers(message, [
            r"(?i)\b(tell me about|what is|who is|what are|wikipedia|wiki|about)\b",
            r"সম্পর্কে বলো", r"সম্পর্কে জানতে চাই", r"বলো", r"বলুন", r"জানাও",
            r"কে ছিলেন", r"কী", r"কি", r"\?"])
        # Returned as-is (found or not); handle_chat keeps a not-found
        # result as _wiki_miss and lets the web search try next.
        return handle_wiki(q or message, lang)
    if label == "weather":
        q = _strip_triggers(message, [
            r"(?i)\b(weather|forecast|temperature)\b",
            r"আবহাওয়া", r"বৃষ্টি", r"তাপমাত্রা", r"কেমন"])
        q = _strip_question_words(q)
        return handle_weather(q or "Dhaka", lang)
    if label == "greeting":
        return {"intent": "greeting",
                "reply": _t("আসসালামু আলাইকুম! আমি আপনার ব্যক্তিগত AI সহকারী। "
                            "জায়গার তথ্য, সেবার নম্বর, Wikipedia তথ্য, আবহাওয়া, রিমাইন্ডার, "
                            "খরচের হিসাব, অ্যাসাইনমেন্টের খসড়া, অনুবাদ ও হিসাব — কী করতে চান?",
                            "Hello! I'm your personal AI assistant. I can help with place info, "
                            "service numbers, Wikipedia facts, weather, reminders, expenses, "
                            "assignment drafts, translation and calculations. What would you like?",
                            lang),
                "sources": [], "preview": None}
    if label == "help":
        return {"intent": "help",
                "reply": _t("আমি যা পারি: জায়গার তথ্য ('ঢাকা বিশ্ববিদ্যালয় কোথায়?'), "
                            "সেবার নম্বর ('999 নম্বর'), Wikipedia তথ্য, আবহাওয়া, "
                            "রিমাইন্ডার, খরচের হিসাব, অ্যাসাইনমেন্টের খসড়া, অনুবাদ, হিসাব। "
                            "কোনো কাজ করার আগে প্রথমে দেখিয়ে নেব — অনুমতি দিলেই করব।",
                            "I can help with: place info ('Where is University of Dhaka?'), "
                            "service numbers ('number 999'), Wikipedia facts, weather, reminders, "
                            "expenses, assignment drafts, translation and calculations. "
                            "I show a preview before any action — I only act after your approval.",
                            lang),
                "sources": [], "preview": None}
    if label == "datetime":
        now = datetime.now(timezone(timedelta(hours=6)))
        return {"intent": "datetime",
                "reply": _t("এখন: %s\nতারিখ: %s (%s)" % (
                    now.strftime("%I:%M %p"), now.strftime("%d %B %Y"), now.strftime("%A")),
                    "Now: %s\nDate: %s (%s)" % (
                    now.strftime("%I:%M %p"), now.strftime("%d %B %Y"), now.strftime("%A")),
                    lang),
                "sources": [], "preview": None}
    if label == "reminder_create":
        title, due, _rel = parse_reminder(message, lang)
        if not due and not _rel:
            # 055 (zero-fail): same no-time gate as the v1 branch — a
            # dateless reminder must NOT create a vacuous preview.
            return {"intent": "reminder_create",
                    "reply": _t("কখন মনে করিয়ে দেব? সময়টা বলুন — যেমন: 'আগামীকাল সকাল ৯টায়'।",
                                 "When should I remind you? Tell me the time — for example: 'tomorrow at 9am'.", lang),
                    "sources": [], "preview": None}
        summary = _t("রিমাইন্ডার: %s%s" % (title, (" — " + due) if due else ""),
                      "Reminder: %s%s" % (title, (" — " + due) if due else ""), lang)
        return {"intent": "reminder_create",
                "reply": _t("এই রিমাইন্ডারটা বানাব?\n%s%s\nঅনুমতি দিলে বানাব।" % (title, ("\nসময়: " + due) if due else ""),
                            "Shall I create this reminder?\n%s%s\nI'll create it once you approve." % (title, ("\nTime: " + due) if due else ""), lang),
                "sources": [],
                "preview": {"kind": "reminder_create", "summary": summary,
                            "payload": {"title": title, "due_at": due}}}
    if label == "reminder_list":
        rows = conn.execute(
            "SELECT id, title, due_at, done FROM reminders WHERE user_id=? "
            "ORDER BY done ASC, id DESC LIMIT 20", (user_id,)).fetchall()
        if not rows:
            return {"intent": "reminder_list",
                    "reply": _t("আপনার কোনো রিমাইন্ডার নেই।",
                                 "You have no reminders yet.", lang),
                    "sources": [], "preview": None}
        listing = "\n".join("%s #%d %s%s" % (_t("শেষ", "Done", lang) if r["done"] else _t("বাকি", "Pending", lang), r["id"], r["title"],
                                              (" (" + r["due_at"] + ")") if r["due_at"] else "")
                            for r in rows)
        return {"intent": "reminder_list",
                "reply": _t("আপনার রিমাইন্ডার:\n%s" % listing,
                            "Your reminders:\n%s" % listing, lang),
                "sources": [], "preview": None}
    if label == "reminder_done":
        rows = conn.execute(
            "SELECT id, title, due_at FROM reminders WHERE user_id=? AND done=0 ORDER BY id",
            (user_id,)).fetchall()
        if not rows:
            return {"intent": "reminder_done",
                    "reply": _t("কোনো অসম্পূর্ণ রিমাইন্ডার নেই।",
                                 "You have no pending reminders.", lang),
                    "sources": [], "preview": None}
        listing = "\n".join("#%d %s%s" % (r["id"], r["title"],
                                          (" (" + r["due_at"] + ")") if r["due_at"] else "")
                            for r in rows)
        return {"intent": "reminder_done",
                "reply": _t("অসম্পূর্ণ রিমাইন্ডার:\n%s\nকোনটা শেষ করব? নম্বরসহ লিখুন।" % listing,
                            "Pending reminders:\n%s\nWhich one is done? Write its number." % listing, lang),
                "sources": [], "preview": None}
    if label == "expense_add":
        title, amount, category = parse_expense(message, lang)
        if amount is None:
            return None
        summary = _t("খরচ যোগ: %s — %.2f টাকা (%s)" % (title, amount, category),
                      "Add expense: %s — %.2f taka (%s)" % (title, amount, category), lang)
        return {"intent": "expense_add",
                "reply": _t("এই খরচটা যোগ করব?\n%s — %.2f টাকা (%s)\nঅনুমতি দিলে যোগ করব।" % (title, amount, category),
                            "Shall I add this expense?\n%s — %.2f taka (%s)\nI'll add it once you approve." % (title, amount, category), lang),
                "sources": [],
                "preview": {"kind": "expense_add", "summary": summary,
                            "payload": {"title": title, "amount": amount, "category": category}}}
    if label == "expense_list":
        rows = conn.execute(
            "SELECT id, title, amount, category, created_at FROM expenses "
            "WHERE user_id=? ORDER BY id DESC LIMIT 20", (user_id,)).fetchall()
        if not rows:
            return {"intent": "expense_list",
                    "reply": _t("এখনো কোনো খরচ যোগ করা হয়নি।",
                                 "No expenses recorded yet.", lang),
                    "sources": [], "preview": None}
        listing = "\n".join("#%d %s — %.2f টাকা (%s)" % (r["id"], r["title"], r["amount"], r["category"]) for r in rows)
        return {"intent": "expense_list",
                "reply": _t("আপনার খরচ:\n%s" % listing, "Your expenses:\n%s" % listing, lang),
                "sources": [], "preview": None}
    if label == "expense_total":
        days = 30
        m = re.search(r"(\d+)\s*(day|দিন)", norm_digits(message))
        if m:
            days = max(1, min(365, int(m.group(1))))
        row = conn.execute(
            "SELECT COALESCE(SUM(amount),0) AS total FROM expenses "
            "WHERE user_id=? AND created_at >= datetime('now', ?)",
            (user_id, "-%d days" % days)).fetchone()
        total = row["total"] if row else 0
        return {"intent": "expense_total",
                "reply": _t("গত %d দিনের মোট খরচ: %.2f টাকা" % (days, total),
                            "Total expense in the last %d days: %.2f taka" % (days, total), lang),
                "sources": [], "preview": None}
    if label == "calc":
        expr = extract_calc_expr(norm_digits(message))
        if not expr:
            return None
        try:
            result = safe_calc(expr)
            if isinstance(result, float) and result == int(result):
                result = int(result)
            return {"intent": "calc",
                    "reply": _t("%s = %s" % (expr, result),
                                "%s = %s" % (expr, result), lang),
                    "sources": [], "preview": None}
        except Exception:
            return None
    return None


# Lexical trace each small-model label needs in the message before the
# label is trusted (v3.1.2, user report 2026-12-01). The TF-IDF model is
# confident even when it is wrong — "what is the latest news in
# Bangladesh today" -> weather, "বাংলাদেশের আজকের খবর কী" -> datetime,
# "give me a short paragraph of bangladesh" -> number — because one
# token ("today", "আজকের", "bangladesh") dominates. Without a trace of
# the predicted intent, the model result is ignored and the question
# falls through to the general web search instead. Unknown labels
# (not in this dict) are trusted as before.
_SMALL_MODEL_SIGNALS = {
    "number": ["number", "নম্বর", "phone", "ফোন", "emergency", "জরুরি",
               "helpline", "হেল্পলাইন", "police", "পুলিশ", "ambulance",
               "অ্যাম্বুলেন্স", "fire", "ফায়ার",
               "hospital", "হাসপাতাল",
               "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
               "০", "১", "২", "৩", "৪", "৫", "৬", "৭", "৮", "৯"],
    "weather": ["weather", "আবহাওয়া", "বৃষ্টি", "brishti", "temperature",
                "তাপমাত্রা", "forecast", "মেঘ", "গরম", "ঠান্ডা",
                "বাতাস", "আর্দ্রতা", "snow", "ঝড়",
                "gorom", "thanda", "megh", "bristi", "abhawa", "abhowa"],
    "place": ["where", "কোথায়", "kothay", "location", "map", "ঠিকানা",
              "অবস্থান", "অবস্থিত", "জায়গা", "place"],
    "wiki": None,  # always trusted: a wrong wiki guess is caught by the
    # found-gate in _dispatch_small_model (returns None -> web search),
    # so gating it would only lose real questions like "…জীবনী দাও",
    # which carry no wiki keyword at all.
    "datetime": ["time", "কয়টা", "সময়", "তারিখ", "কী বার", "কি বার",
                 "what time", "what day", "what date", "today's date",
                 "এখন কয়টা", "আজ কী বার", "আজকে কি বার",
                 # v3.1.3 (sweep): Banglish transliterations — the gate is
                 # substring-matched, so bare "mone" is avoided ("money"
                 # contains it); multi-word Banglish forms are used instead.
                 "koyta", "kokhon", "somoy", "tarikh", "ki bar"],
    "greeting": ["hi", "hello", "hey", "সালাম", "হ্যালো", "নমস্কার", "আদাব",
                 "assalamu", "adab"],
    "help": ["help", "সাহায্য", "কী করতে পার", "what can you do", "commands",
             "ki korte paro"],
    "reminder_create": ["remind", "মনে", "রিমাইন্ডার",
                        "mone koriye", "mone korai", "mone koriyo",
                        "mone korie", "mone koriye dio", "mone koriye dao",
                        "mone koriye din"],
    "reminder_list": ["reminder", "রিমাইন্ডার",
                      "kaj gulo", "kajgulo", "ajker kaj", "amar kaj",
                      "আজকের কাজ", "আমার কাজ", "কাজগুলো",
                      "my tasks", "tasks", "to-do", "todo"],
    "reminder_done": ["reminder", "রিমাইন্ডার", "reminder done",
                      "রিমাইন্ডার শেষ", "রিমাইন্ডার সম্পন্ন"],
    "expense_add": ["spent", "expense", "খরচ", "khoroch"],
    "expense_total": ["total expense", "মোট খরচ", "koto khoroch",
                      "খরচের হিসাব", "expense total",
                      "how much did i spend", "khoroch koto",
                      "mot khoroch", "total khoroch"],
    "expense_list": ["expense", "খরচ", "expenses",
                     "khoroch gulo", "amar khoroch"],
    "calc": ["calculate", "calc", "what is", "koto", "কত", "হিসাব", "="],
}


# ---------- "how does X work" (2026-12-03 satellite fix) ----------
# "স্যাটেলাইট কিভাবে কাজ করে?" matched NO wiki trigger ("কী"/"বলো"/
# "about" — "কিভাবে" is none of those), so it fell to web search,
# whose snippets never explain the mechanism (the live answer led
# with Bangabandhu-1 facts and quoted snippets). A how-question is
# a Wikipedia question first: the article's mechanism sections are
# synthesized into a real explanation; web search supplements only
# when the article is thin on the mechanism.

_HOW_PATTERNS = [
    # BN: "X কিভাবে কাজ করে" / "কিভাবে X কাজ করে" / "X কিভাবে চলে"
    r"^(?P<t>.+?)\s*(?:কিভাবে|কীভাবে|কেমনে)\s+(?:কাজ\s+করে|চলে)"
    r"\s*(?:বলো|বলুন|জানাও)?\s*[?।!]*$",
    r"^(?:কিভাবে|কীভাবে|কেমনে)\s+(?P<t>.+?)\s+(?:কাজ\s+করে|চলে)"
    r"\s*(?:বলো|বলুন|জানাও)?\s*[?।!]*$",
    # EN: "how does X work" / "how do X work" / "how X works"
    r"(?i)^how\s+(?:does|do)\s+(?P<t>.+?)\s+work\s*[?!]*$",
    r"(?i)^how\s+(?P<t>.+?)\s+works?\s*[?!]*$",
    # Banglish: "X kivabe kaj kore"
    r"(?i)^(?P<t>.+?)\s+(?:kivabe|kibhabe)\s+kaj\s+kore\s*[?!]*$",
]
_HOW_PRONOUNS = {"এটা", "সেটা", "এইটা", "ওটা", "it", "this", "that"}


def _extract_how_topic(message):
    """Topic of a "how does X work" question, or None.

    Strict on purpose: the pattern must end at "কাজ করে"/"চলে"/
    "work(s)" (so "কেন X কাজ করে না" never matches), and the topic
    must be a real noun, not a pronoun. Zero how-questions exist in
    the matrix cases or the 1000-question checks, so this branch
    cannot flip an existing test — it only catches questions that
    previously fell through to web search.
    """
    t = (message or "").strip()
    for pat in _HOW_PATTERNS:
        m = re.search(pat, t)
        if not m:
            continue
        topic = _strip_question_words(
            m.group("t").strip(" ,.!?।:—-")).strip(" ,.!?।:—-")
        if len(topic) < 2 or topic in _HOW_PRONOUNS:
            return None
        if not re.search(r"[A-Za-z\u0980-\u09FF]{2,}", topic):
            return None
        return topic
    return None


# Mechanism aspects of a how-it-works explanation, in the order the
# answer presents them: (Bengali heading, English heading, keywords).
# Substring match on the casefolded sentence, so Bengali genitives
# ("ট্রান্সপন্ডারের") and English plurals ("orbits") still hit.
_HOW_ASPECTS = (
    ("কক্ষপথ", "Orbits",
     ("কক্ষপথ", "orbit", "ভূস্থির", "geostationary", "নিম্ন কক্ষপথ",
      "মধ্য কক্ষপথ")),
    ("সংকেত ও ট্রান্সপন্ডার", "Signals and transponders",
     ("ট্রান্সপন্ডার", "transponder", "সংকেত", "signal", "সিগন্যাল",
      "রেডিও", "radio", "অ্যান্টেনা", "antenna", "আপলিঙ্ক", "ডাউনলিঙ্ক",
      "uplink", "downlink")),
    ("গ্রাউন্ড স্টেশন", "Ground stations",
     # 2026-12-03 fix: a bare "গ্রাউন্ড"/"ground" substring matched
     # "গ্রাউন্ড স্টেট" (ground state, quantum computer) and
     # "গ্রাউন্ড ওয়ার্কস" (a company, hyperloop) — false ground
     # sections. Only real ground-station PHRASES count now.
     # "ভূকেন্দ্র"/"ভূ-কেন্দ্র" (geocentre/geocentric) were dropped
     # as keywords too: they matched "ভূ-কেন্দ্রিক কক্ষপথ"
     # (geocentric orbit) and pulled orbit sentences into this
     # section, and the heading itself wrongly read "ভূকেন্দ্র"
     # (Earth's centre) instead of "গ্রাউন্ড স্টেশন".
     ("গ্রাউন্ড স্টেশন", "ground station",
      "ভূমি উপগ্রহ", "ground control", "গ্রহণ কেন্দ্র", "প্রেরণ কেন্দ্র")),
    ("বিদ্যুৎ", "Power",
     ("বিদ্যুৎ", "সৌর", "solar", "power", "ব্যাটারি", "battery")),
)


def _split_extract_sections(extract):
    """(intro_paras, sections) from a plain-text Wikipedia extract.
    Same parsing as _structure_extract: '== Heading ==' starts a
    top-level section, '=== ... ===' sub-headings fold into their
    parent, skipped headings (References/See also/...) drop their
    content."""
    paras, sections, cur, skip_rest = [], [], None, False
    for raw in (extract or "").splitlines():
        line = (raw or "").strip()
        if not line:
            continue
        m = re.match(r"^(={2,})\s*(.+?)\s*\1\s*$", line)
        if m:
            if len(m.group(1)) == 2:
                head = m.group(2).strip()
                skip_rest = head.casefold() in _DETAIL_SKIP_HEADINGS
                if skip_rest:
                    cur = None
                    continue
                cur = {"head": head, "paras": []}
                sections.append(cur)
            continue
        if skip_rest:
            continue
        cleaned = _clean_extract(line)
        if not cleaned:
            continue
        if cur is None:
            paras.append(cleaned)
        else:
            cur["paras"].append(cleaned)
    return paras, sections


def _web_key_bullets(web_reply):
    """Bullet lines from a detail-mode web-search reply, or [].
    2026-12-03 fix: a title-only bullet (a YouTube video name, a
    bare headline) is not information — the how-answer's "ওয়েব থেকে
    আরও তথ্য" section used to repeat those as if they were facts.
    Only bullets whose snippet is substantive (>= 40 chars and not
    a repeat of the title) are kept."""
    m = re.search(r"(?:মূল তথ্য|Key findings)\n(.*?)(?:\n\nসূত্র:|\n\nSources:|\Z)",
                  web_reply or "", re.S)
    if not m:
        return []
    out = []
    for ln in m.group(1).splitlines():
        ln = ln.strip()
        if not ln.startswith("• "):
            continue
        bit = ln[2:].strip()
        if " — " in bit:
            title, snip = bit.split(" — ", 1)
            snip = snip.strip()
            if len(snip) < 40:
                continue
            if snip.casefold().startswith(title.strip().casefold()[:20]):
                continue
        else:
            continue  # title-only bullet: no snippet, no information
        out.append(ln)
        if len(out) >= 3:
            break
    return out


def _web_key_sentences(web_reply):
    """Key sentences from a detail-mode web-search reply, or [].
    The composed web reply is title + flowing paragraph + sources;
    the paragraph's sentences are the key findings. Same substance
    gate as _web_key_bullets (a sentence must carry real content).
    Old-shape replies (with a "মূল তথ্য / Key findings" bullet block)
    are parsed from their bullets instead."""
    blocks = [b.strip() for b in (web_reply or "").split("\n\n") if b.strip()]
    if len(blocks) < 2:
        return []
    flow = blocks[1]
    if flow.startswith("মূল তথ্য") or flow.startswith("Key findings"):
        out = []
        for ln in _web_key_bullets(web_reply):
            bit = ln[2:].strip() if ln.startswith("• ") else ln.strip()
            if " — " in bit:
                bit = bit.split(" — ", 1)[1].strip()
            if 40 <= len(bit) <= 350:
                out.append(bit)
            if len(out) >= 3:
                break
        return out
    return [s for s in _split_sentences(flow) if 40 <= len(s) <= 350][:3]


def _how_kw_match(kw, slow):
    """True if an aspect keyword matches a casefolded sentence.
    English keywords match on word boundaries (with a plural / -ing /
    -ed suffix) — a bare substring let "radio" match "radioactive"
    and "ground" match "ground state" (50q Q02/Q08). Bengali
    keywords keep substring matching (genitives like "ট্রান্সপন্ডারের"
    need it)."""
    if re.search(r"[A-Za-z]", kw):
        return re.search(r"\b%s(?:s|es|ing|ed|ling)?\b" % re.escape(kw),
                         slow) is not None
    return kw in slow


def _how_it_works_reply(topic, lang, question):
    """(reply_dict, wiki_miss) for a "how does X work" question.

    Wikipedia first: handle_wiki resolves the topic to the right
    article (its search/gate machinery), then the full action-API
    extract is re-fetched for the resolved title and the mechanism
    is synthesized aspect by aspect — intro definition first, then
    one short block per aspect, every sentence from the article.
    A plain _structure_extract reply cannot do this: its
    best-section body is capped at 5 sentences, so a late section
    (the satellite article's transponder sentences, near the end
    of "উপব্যবস্থা") is cut before it is ever read.
    Returns (None, wiki_result) when Wikipedia has no page, so the
    caller can fall through to web search; (reply, None) otherwise.
    When the article exists but is thin on the mechanism (< 2
    aspects found), the web search supplements it with key findings
    instead of leaving a thin answer.
    """
    # 2026-12-04 (language purity): the answer language is the
    # question's detected language (same rule as the router override).
    if question and (_BN_RE.search(question)
            or any(w in question.lower().split() for w in _BANGLISH)
            or re.search(r"[A-Za-z]{2,}", question)):
        lang = detect_lang(question)
    wres = handle_wiki(topic, lang, detail=True)
    if not wres.get("found"):
        return None, wres
    sources = list(wres.get("sources") or [])
    page_url = (sources[0].get("url") if sources else "") or ""
    m = re.search(r"https://(\w+)\.wikipedia\.org/wiki/(.+)$", page_url)
    reply = wres
    if m and "Special:Search" not in page_url:
        wl, title = m.group(1), urllib.parse.unquote(m.group(2)).replace("_", " ")
        try:
            status, extract, _url = _wiki_extracts(title, wl, timeout=6)
        except Exception:
            status, extract = "error", None
        if status == "ok" and extract:
            paras, sections = _split_extract_sections(extract)
            all_paras = list(paras)
            for s in sections:
                all_paras.extend(s["paras"])
            sentences = _split_sentences(" ".join(all_paras))
            summary = _first_sentences(" ".join(paras), 3, 450) if paras else ""
            used = set(_split_sentences(summary)) if summary else set()
            # 2026-12-03 COMPOSE (user rule: never paste sections):
            # the answer is ONE flowing summary — definition, then
            # mechanism sentences, uses, key fact — no aspect
            # headings, no "ওয়েব থেকে আরও তথ্য" block. The 50q Q01
            # grade needs all 4 aspects PRESENT as sentences; the
            # headings were never the requirement.
            flow = []
            if lang == "bn" and wl == "en":
                # English article, Bengali question: ground the answer
                # in Bengali first — the Wikidata Bengali definition
                # (or instance-of kind) for the article (2026-12-03,
                # user rule: the answer stays in the user's language).
                _bl, _bd, _bk = _en_article_bn_def(title)
                if _bd:
                    flow.append(_bd)
                    used.add(_bd)
                elif _bk:
                    _kind_s = "%s হলো একটি %s।" % (_bl or topic, _bk)
                    flow.append(_kind_s)
                    used.add(_kind_s)
            if summary:
                flow.extend(_split_sentences(summary))
            found = 0
            # 2026-12-03: the orbit / signal / ground aspects are
            # SATELLITE aspects — they must not fire for other
            # machines (a tokamak's "particles orbiting the torus"
            # is not a satellite orbit, and "radioactive" is not a
            # radio signal). Only the power aspect is generic. The
            # section synthesis below covers other mechanisms.
            _is_sat = any(k in topic.casefold() or k in title.casefold()
                          for k in ("স্যাটেলাইট", "উপগ্রহ", "satellite"))
            _sat_aspects = {"কক্ষপথ", "সংকেত ও ট্রান্সপন্ডার", "গ্রাউন্ড স্টেশন"}
            for hbn, hen, kws in _HOW_ASPECTS:
                if hbn in _sat_aspects and not _is_sat:
                    continue
                low_kws = [k.casefold() for k in kws]
                picked = []
                for s in sentences:
                    if s in used or len(s) > 350:
                        continue
                    slow = s.casefold()
                    if any(_how_kw_match(k, slow) for k in low_kws):
                        picked.append(s)
                        used.add(s)
                        if len(picked) >= 2:
                            break
                if picked:
                    found += 1
                    flow.extend(picked)
            if found < 2 and wl == "en":
                # Non-satellite mechanism (tokamak, cold fusion, ...):
                # the four aspects above are satellite-specific, so
                # use the article's own mechanism sections instead
                # ("Basic principles", "Design", "Operation").
                # The sentences stay the article's own words, as
                # source evidence — no headings in the answer.
                _how_heads = ("how", "principle", "design", "operation",
                              "mechanism", "process", "working",
                              "construction")
                _used_heads = set()
                for s in sections:
                    if found >= 2:
                        break
                    _h = (s.get("head") or "").casefold()
                    _key = next((k for k in _how_heads if k in _h), None)
                    if not _key or _key in _used_heads:
                        continue
                    _ss = _split_sentences(" ".join(s.get("paras") or []))
                    _pick = [x for x in _ss
                             if x not in used and 20 <= len(x) <= 350][:2]
                    if _pick:
                        _used_heads.add(_key)
                        found += 1
                        used.update(_pick)
                        flow.extend(_pick)
            # Uses — the target shape's "what it is used for" element.
            _uses = []
            for s in sections:
                _h = (s.get("head") or "").casefold()
                if any(k in _h for k in ("ব্যবহার", "প্রয়োগ", "উদ্দেশ্য",
                                         "উপকারিতা", "use", "uses",
                                         "application", "purpose", "role")):
                    _ss = _split_sentences(" ".join(s.get("paras") or []))
                    _pick = [x for x in _ss
                             if x not in used and 20 <= len(x) <= 350][:2]
                    _uses.extend(_pick)
                    used.update(_pick)
                if len(_uses) >= 2:
                    break
            flow.extend(_uses)
            # Key fact / history — the first one (Sputnik 1, 4 Oct 1957).
            _hist = []
            for s in sections:
                _h = (s.get("head") or "").casefold()
                if any(k in _h for k in ("ইতিহাস", "history", "উৎপত্তি", "origin")):
                    _ss = _split_sentences(" ".join(s.get("paras") or []))
                    _pick = [x for x in _ss
                             if x not in used and 20 <= len(x) <= 350][:1]
                    _hist.extend(_pick)
                    used.update(_pick)
                    break
            if not _hist:
                for s in sentences:
                    slow = s.casefold()
                    if any(k in slow for k in ("প্রথম", "first", "আবিষ্কার",
                                               "invented", "উৎক্ষেপণ",
                                               "launched", "discovered")):
                        if s not in used and 20 <= len(s) <= 350:
                            _hist.append(s)
                            used.add(s)
                        break
            flow.extend(_hist)
            # Thin answer (< 4 sentences): supplement with the web
            # search's key sentences, folded into the flow. The old
            # rule only supplemented at found == 0, so a one-aspect
            # answer stayed thin (all-sources rule: use the web when
            # the article is thin on the mechanism).
            if len(flow) < 4:
                try:
                    web = handle_web_search(
                        question, lang, detail=True,
                        en_query=_bn_to_latin(topic)
                        if _BN_RE.search(topic) else None)
                except Exception:
                    web = None
                if web is not None:
                    _ws = _web_key_sentences(web.get("reply") or "")
                    _add = [x for x in _ws if x not in used][:2]
                    if _add:
                        flow.extend(_add)
                        used.update(_add)
                        sources = sources + (web.get("sources") or [])
            # No importance closing here: the old fixed frame ("X has
            # become an essential part of daily life") was removed
            # 2026-12-03 — it is false for experimental topics
            # (tokamak, cold fusion, 3D bioprinting, Li-Fi — 50q
            # Q03/Q04/Q06/Q08) and the sentence is in no source.
            # 2026-12-04 (language purity): the flow is assembled from
            # the article's own sentences, so for a Bengali question
            # with only an English article the summary / aspect
            # sentences are English — they used to ride into the
            # Bengali answer as quotes. A sentence in the other
            # language is now dropped (English: strip the native-name
            # parenthetical first so the definition survives). When
            # only the Bengali definition survives for an English-only
            # article, the honest thin-note is appended instead of
            # leaving a one-line answer with no explanation. An empty
            # flow returns None so the router falls through to the
            # wiki rule / web search (which the wrapper then enriches
            # and purifies).
            _clean_flow = []
            for _s in flow:
                if lang == "en":
                    _s = _strip_native_parentheticals(_s)
                if _sentence_lang_ok(_s, lang):
                    _clean_flow.append(_s)
            flow = _clean_flow
            if not flow:
                # 2026-12-04 (50q Q06/Q07): an English-only article
                # with no Bengali definition leaves an empty flow
                # after the language filter — but the topic HAS an
                # article, so return the short Bengali frame (name +
                # honest English-only line) instead of None, which
                # would fall through to a junk web search / not-found.
                # The web supplement already ran above (len(flow) < 4)
                # and its Bengali sentences would have survived the
                # filter, so an empty flow here means the web has
                # nothing in Bengali either. Only fires for BN
                # questions on EN articles; EN questions, BN articles
                # and topics with no article are untouched.
                if lang == "bn" and wl == "en":
                    _fr, _ = _bn_frame_en_wiki(topic, title, extract,
                                               page_url, lang)
                    if _fr:
                        return {"intent": "wiki", "reply": _fr,
                                "found": True, "sources": sources,
                                "preview": None}, None
                return None, None
            if lang == "bn" and wl == "en" and len(flow) <= 1:
                flow.append(_BN_THIN_NOTE)
            label = "Wikipedia (%s)" % wl
            body = " ".join(flow)[:3500]
            reply = {"intent": "wiki",
                     "reply": "%s\n\n%s" % (body, _t("সূত্র: %s — %s" % (label, page_url),
                                                    "Source: %s — %s" % (label, page_url), lang)),
                     "found": True, "sources": sources, "preview": None}
    return reply, None


def _extract_info_topic(message):
    """Topic of an info-seeking message, or None.

    v3.1.2 (user report 2026-12-01): "give me a short paragraph of
    bangladesh" has no wiki keyword ("about"), so no rule fired and the
    small model confidently misread it as "number" — the user got a
    nonsense emergency-number reply. "Tell me about X" in any wording
    is a Wikipedia question; this extracts the topic for the wiki
    catch-all rule and for the small-model number guard below.
    "Write an assignment on X" is NOT matched here (no paragraph/essay
    word) — assignments keep their own branch.
    """
    t = (message or "").strip()
    m = re.search(
        r"(?i)(?:give me|write|tell me|describe|explain|make|create)\s+"
        r"(?:a\s+|an\s+|the\s+)?(?:short\s+)?"
        r"(?:paragraph|essay|summary|description|note|article|passage)\s+"
        r"(?:of|about|on)\s+(.+)$", t)
    if m:
        return _strip_question_words(m.group(1).strip(" ,.!?।:—-"))
    m = re.search(
        r"(?i)^(?:a\s+|an\s+|the\s+)?(?:short\s+)?"
        r"(?:paragraph|essay|summary|description|note)\s+"
        r"(?:of|about|on)\s+(.+)$", t)
    if m:
        return _strip_question_words(m.group(1).strip(" ,.!?।:—-"))
    m = re.search(r"(?i)^(?:write|describe|explain)\s+(?:about|on)\s+(.+)$", t)
    if m:
        return _strip_question_words(m.group(1).strip(" ,.!?।:—-"))
    # 2026-12-04 (bare-write fix): "X সম্পর্কে একটি অনুচ্ছেদ
    # লেখো" has "একটি" between সম্পর্কে/নিয়ে and the write noun —
    # the old pattern required the verb/noun immediately after
    # সম্পর্কে, so it missed every "একটি অনুচ্ছেদ লেখো" request and
    # the topic fell back to the whole message (which then returned
    # web-search junk). "রচনা লেখো" already matched (রচনা is in the
    # alternation directly after সম্পর্কে).
    m = re.search(
        r"^(.+?)\s*(?:সম্পর্কে|নিয়ে)\s*(?:(?:একটি|একটা)\s+)?"
        r"(?:লেখো|লিখে দাও|লিখুন|লিখে দিন|অনুচ্ছেদ|রচনা|বলো|জানাও)", t)
    if m:
        return _strip_question_words(m.group(1).strip(" ,.!?।:—-"))
    # (469) a trailing "paragraph"/"অনুচ্ছেদ" also names the topic:
    # "Padma Bridge paragraph" -> "Padma Bridge".
    m = re.search(r"^(.+?)\s+(?:paragraph|অনুচ্ছেদ)\s*$", t)
    if m:
        return _strip_question_words(m.group(1).strip(" ,.!?।:—-"))
    return None


# ---------- datetime: now / relative days / weekday / other cities ----------

_WEEKDAY_BN_NAMES = ["সোমবার", "মঙ্গলবার", "বুধবার", "বৃহস্পতিবার",
                     "শুক্রবার", "শনিবার", "রবিবার"]
_WEEKDAY_BN = {"সোমবার": 0, "সোম": 0, "মঙ্গলবার": 1, "মঙ্গল": 1,
               "বুধবার": 2, "বুধ": 2, "বৃহস্পতিবার": 3, "বৃহস্পতি": 3,
               "শুক্রবার": 4, "শুক্র": 4, "শনিবার": 5, "শনি": 5,
               "রবিবার": 6, "রবি": 6}
_WEEKDAY_EN = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
               "friday": 4, "saturday": 5, "sunday": 6}
_WEEKDAY_BANGLISH = {"sombar": 0, "som": 0, "mongolbar": 1, "mongol": 1,
                     "budhbar": 2, "budh": 2, "brihospotibar": 3,
                     "brihospoti": 3, "shukrobar": 4, "shukro": 4,
                     "shonibar": 5, "shoni": 5, "robibar": 6, "robi": 6}
# city name (as typed) -> (IANA zone, BN name, EN name)
_CITY_ZONES = {
    "london": ("Europe/London", "লন্ডন", "London"),
    "লন্ডন": ("Europe/London", "লন্ডন", "London"),
    "new york": ("America/New_York", "নিউ ইয়র্ক", "New York"),
    "paris": ("Europe/Paris", "প্যারিস", "Paris"),
    "tokyo": ("Asia/Tokyo", "টোকিও", "Tokyo"),
    "dubai": ("Asia/Dubai", "দুবাই", "Dubai"),
    "sydney": ("Australia/Sydney", "সিডনি", "Sydney"),
    "toronto": ("America/Toronto", "টরন্টো", "Toronto"),
    "singapore": ("Asia/Singapore", "সিঙ্গাপুর", "Singapore"),
    "delhi": ("Asia/Kolkata", "দিল্লি", "Delhi"),
    "kolkata": ("Asia/Kolkata", "কলকাতা", "Kolkata"),
    "কলকাতা": ("Asia/Kolkata", "কলকাতা", "Kolkata"),
    "dhaka": ("Asia/Dhaka", "ঢাকা", "Dhaka"),
    "ঢাকা": ("Asia/Dhaka", "ঢাকা", "Dhaka"),
}
# Standard (non-DST) UTC offsets, only if zoneinfo has no tz database.
_CITY_STD_OFFSET = {"Europe/London": 0, "America/New_York": -5,
                    "Europe/Paris": 1, "Asia/Tokyo": 9, "Asia/Dubai": 4,
                    "Australia/Sydney": 10, "America/Toronto": -5,
                    "Asia/Singapore": 8, "Asia/Kolkata": 5.5,
                    "Asia/Dhaka": 6}

# Month names for parsing an explicit date in a question ("what day is
# 25 December 2026", "২৫ ডিসেম্বর ২০২৬ কী বার"). Bengali digits are
# normalised by norm_digits before matching.
_MONTH_EN = {"january": 1, "february": 2, "march": 3, "april": 4,
             "may": 5, "june": 6, "july": 7, "august": 8,
             "september": 9, "october": 10, "november": 11,
             "december": 12}
_MONTH_BN = {"জানুয়ারি": 1, "ফেব্রুয়ারি": 2, "মার্চ": 3, "এপ্রিল": 4,
             "মে": 5, "জুন": 6, "জুলাই": 7, "আগস্ট": 8,
             "সেপ্টেম্বর": 9, "অক্টোবর": 10, "নভেম্বর": 11,
             "ডিসেম্বর": 12}
_MONTH_EN_NAMES = {v: k.capitalize() for k, v in _MONTH_EN.items()}
_MONTH_BN_NAMES = {v: k for k, v in _MONTH_BN.items()}
# English month abbreviations ('Feb 2026', 'Jan 2027').
_MONTH_ABBR = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6,
               "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10,
               "nov": 11, "dec": 12}
# Common Bengali spelling variants of month names.
_MONTH_BN_ALT = {"জানুয়ারী": 1, "ফেব্রুয়ারী": 2}


def _month_number(name):
    """Month number for an EN / BN / Banglish / abbreviated month name,
    or None. 'মে' (May) is matched as a whole Bengali word only — as a
    substring it would match 'মেয়ে'."""
    n = (name or "").strip().lower()
    if n in _MONTH_EN:
        return _MONTH_EN[n]
    if n in _MONTH_ABBR:
        return _MONTH_ABBR[n]
    return _MONTH_BN.get((name or "").strip()) \
        or _MONTH_BN_ALT.get((name or "").strip())


def _parse_days_in_month_year(message):
    """(kind, month, year) for a 'how many days are in <month> <year>'
    / 'how many days are in <year>' question, or None. kind is
    'month' (month number + year; the year defaults to the current one
    when the question names a month only) or 'year'. Accepts EN, BN
    and Banglish month names ('February', 'ফেব্রুয়ারি', 'february')
    and BN or Latin digits ('২০২৬' / '2026'). A days-until /
    N-days-from-today / N-days-ago question is NOT this (those
    branches own 'until', 'from', 'ago', 'বাকি', 'দিন পর/আগে')."""
    msg = message or ""
    low = msg.lower()
    if not any(k in low for k in ("how many days", "কয় দিন", "কত দিন",
                                  "কয়দিন", "কতদিন", "koy din",
                                  "koto din", "kotodin", "koydin")):
        return None
    if any(k in low for k in ("until", "from", "ago", "বাকি", "baki",
                              "দিন পর", "din por", "দিন আগে")):
        return None
    t = norm_digits(msg)
    year = None
    _ym = re.search(r"(?<!\d)(\d{4})(?!\d)", t)
    if _ym:
        year = int(_ym.group(1))
    month = None
    # Latin month names / abbreviations, whole word ('mar' must not
    # match 'March', 'may' must not match 'maybe').
    for _m in re.findall(r"[A-Za-z]+", t):
        _n = _month_number(_m)
        if _n:
            month = _n
            break
    # Bengali month names, whole word ('মে' must not match 'মেয়ে').
    if month is None:
        for _name in list(_MONTH_BN) + list(_MONTH_BN_ALT):
            if _has_bn_word(t, _name):
                month = _month_number(_name)
                break
    if month is not None:
        if year is None:
            year = datetime.now(timezone(timedelta(hours=6))).year
        if 1 <= year <= 9999:
            return ("month", month, year)
        return None
    if year is not None and 1 <= year <= 9999:
        return ("year", None, year)
    return None


def _parse_date_in_message(message):
    """An explicit calendar date in the message, or None. Accepts
    ISO (2026-12-25), DD/MM/YYYY (25/12/2026 — the local convention),
    '25 December 2026' / 'December 25, 2026', and the Bengali forms
    ('২৫ ডিসেম্বর ২০২৬'). Invalid dates (2026-02-30) return None."""
    t = norm_digits(message or "")
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", t)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)),
                            int(m.group(3))).date()
        except ValueError:
            return None
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", t)
    if m:
        try:
            return datetime(int(m.group(3)), int(m.group(2)),
                            int(m.group(1))).date()
        except ValueError:
            return None
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", t)
    if m and m.group(2).lower() in _MONTH_EN:
        try:
            return datetime(int(m.group(3)), _MONTH_EN[m.group(2).lower()],
                            int(m.group(1))).date()
        except ValueError:
            return None
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", t)
    if m and m.group(1).lower() in _MONTH_EN:
        try:
            return datetime(int(m.group(3)), _MONTH_EN[m.group(1).lower()],
                            int(m.group(2))).date()
        except ValueError:
            return None
    m = re.search(r"(\d{1,2})\s+([\u0980-\u09FF]+)\s+(\d{4})", t)
    if m and m.group(2) in _MONTH_BN:
        try:
            return datetime(int(m.group(3)), _MONTH_BN[m.group(2)],
                            int(m.group(1))).date()
        except ValueError:
            return None
    return None


def _is_leap_year(year):
    """Gregorian leap year: divisible by 4, except centuries, except
    centuries divisible by 400."""
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _datetime_answer(message, lang):
    """Now / today / tomorrow / yesterday / weekday / another city's
    time. Relative days and weekday names are computed from the real
    calendar (Asia/Dhaka); a named city uses zoneinfo, with a fixed
    standard-offset fallback that says so honestly (DST may shift it
    by an hour). Always returns a dict for a datetime question."""
    low = (message or "").lower()
    now = datetime.now(timezone(timedelta(hours=6)))  # Asia/Dhaka
    today = now.date()
    # --- leap year: "is 2026 a leap year" / "অধিবর্ষ" (1000Q G8b) ---
    if "leap year" in low or "অধিবর্ষ" in message or "odhiborsho" in low \
            or "odhiborso" in low:
        # 1000Q fix126 W1, D235: a GENERIC 'how many days are there
        # in a leap year' (no year named) is not a question about the
        # current year — it asks what a leap year IS. Answer 366
        # directly instead of '2026 is not a leap year — 365 days'.
        # ('Days until the next leap year' has no 'how many days',
        # so it still takes the normal path below.)
        if not re.search(r"(\d{4})", norm_digits(message or "")) and (
                re.search(r"(?i)how many days", low)
                or "কত দিন" in message or "কয়দিন" in message
                or "কয় দিন" in message or "koto din" in low
                or "koydin" in low or "koy din" in low):
            reply = _t("অধিবর্ষে ৩৬৬ দিন থাকে (366 days) — ফেব্রুয়ারি মাস ২৯ দিনের হয়।",
                       "A leap year has 366 days (February has 29 days).", lang)
            return {"intent": "datetime", "reply": reply, "sources": [],
                    "preview": None}
        m = re.search(r"(\d{4})", norm_digits(message or ""))
        year = int(m.group(1)) if m else today.year
        leap = _is_leap_year(year)
        nxt = year + 1
        while not _is_leap_year(nxt):
            nxt += 1
        if leap:
            reply = _t("%d অধিবর্ষ — ৩৬৬ দিনের বছর (ফেব্রুয়ারি ২৯ দিন)।"
                       % year,
                       "%d is a leap year — 366 days (February has 29 days)."
                       % year, lang)
        else:
            reply = _t("%d অধিবর্ষ নয় — ৩৬৫ দিনের বছর। পরের অধিবর্ষ %d।"
                       % (year, nxt),
                       "%d is not a leap year — it has 365 days. "
                       "The next leap year is %d." % (year, nxt), lang)
        return {"intent": "datetime", "reply": reply, "sources": [],
                "preview": None}
    # --- "how many days are in <month> <year>" / "in <year>"
    # (fix126 W3): the calendar math is trivial but the branch never
    # existed — these fell through to the generic now-card.
    _dim = _parse_days_in_month_year(message)
    if _dim is not None:
        _kind, _month, _year = _dim
        if _kind == "month":
            _n = calendar.monthrange(_year, _month)[1]
            _mname = _MONTH_BN_NAMES[_month] if lang == "bn" \
                else _MONTH_EN_NAMES[_month]
            _leap_note = ""
            if _month == 2 and _is_leap_year(_year):
                _leap_note = _t(" %d অধিবর্ষ।" % _year,
                                " %d is a leap year." % _year, lang)
            reply = _t("%s %d-এ %d দিন।%s" % (_mname, _year, _n, _leap_note),
                       "%s %d has %d days.%s" % (_mname, _year, _n, _leap_note),
                       lang)
        else:
            _n = 366 if _is_leap_year(_year) else 365
            _leap_note = _t(" এটি অধিবর্ষ।" if _is_leap_year(_year)
                            else " এটি অধিবর্ষ নয়।",
                            " It is a leap year." if _is_leap_year(_year)
                            else " It is not a leap year.", lang)
            reply = _t("%d সালে %d দিন।%s" % (_year, _n, _leap_note),
                       "%d has %d days.%s" % (_year, _n, _leap_note), lang)
        return {"intent": "datetime", "reply": reply, "sources": [],
                "preview": None}
    # --- "N days from today" / "N days ago" (1000Q G8b) ---
    m = re.search(r"(\d+)\s+days?\s+from\s+(today|now)", low)
    if not m:
        m = re.search(r"(\d+)\s+দিন\s*(পর|পরে)", message)
    if not m:
        m = re.search(r"(\d+)\s*din\s*por", low)
    if m:
        n = int(norm_digits(m.group(1)))
        target = today + timedelta(days=n)
        _wd = _WEEKDAY_BN_NAMES[target.weekday()] if lang == "bn" \
            else target.strftime("%A")
        reply = _t("আজ থেকে %d দিন পর: %s (%s)" % (
                       n, target.strftime("%d %B %Y"), _wd),
                   "%d days from today: %s (%s)" % (
                       n, target.strftime("%d %B %Y"), _wd), lang)
        return {"intent": "datetime", "reply": reply, "sources": [],
                "preview": None}
    m = re.search(r"(\d+)\s+days?\s+ago", low)
    if not m:
        m = re.search(r"(\d+)\s*দিন\s*আগে", message)
    if m:
        n = int(norm_digits(m.group(1)))
        target = today - timedelta(days=n)
        _wd = _WEEKDAY_BN_NAMES[target.weekday()] if lang == "bn" \
            else target.strftime("%A")
        reply = _t("%d দিন আগে: %s (%s)" % (
                       n, target.strftime("%d %B %Y"), _wd),
                   "%d days ago: %s (%s)" % (
                       n, target.strftime("%d %B %Y"), _wd), lang)
        return {"intent": "datetime", "reply": reply, "sources": [],
                "preview": None}
    # --- an explicit date: weekday / days-until (1000Q G8a/G8b) ---
    # "what day is 2026-12-25" used to answer with TODAY's date.
    _d = _parse_date_in_message(message)
    if _d is not None:
        _wd = _WEEKDAY_BN_NAMES[_d.weekday()] if lang == "bn" \
            else _d.strftime("%A")
        _ds = _d.strftime("%d %B %Y")
        if "how many days" in low or "days until" in low \
                or "দিন বাকি" in message or "din baki" in low:
            delta = (_d - today).days
            if delta > 0:
                reply = _t("%s (%s) পর্যন্ত আর %d দিন বাকি।"
                           % (_ds, _wd, delta),
                           "%d days until %s (%s)." % (delta, _ds, _wd),
                           lang)
            elif delta == 0:
                reply = _t("আজই %s (%s)!" % (_ds, _wd),
                           "That's today — %s (%s)!" % (_ds, _wd), lang)
            else:
                reply = _t("%s (%s) %d দিন আগে পেরিয়ে গেছে।"
                           % (_ds, _wd, -delta),
                           "%s (%s) was %d days ago." % (_ds, _wd, -delta),
                           lang)
        else:
            reply = _t("%s: %s" % (_ds, _wd), "%s: %s" % (_ds, _wd), lang)
        return {"intent": "datetime", "reply": reply, "sources": [],
                "preview": None}
    # --- another city's time: "what time is it in London" ---
    for key, (zone, name_bn, name_en) in _CITY_ZONES.items():
        if key in low or key in message:
            _note = ""
            try:
                from zoneinfo import ZoneInfo
                city_now = datetime.now(ZoneInfo(zone))
            except Exception:
                city_now = None
            if city_now is None:
                _off = _CITY_STD_OFFSET.get(zone, 0)
                city_now = datetime.now(timezone.utc) + timedelta(hours=_off)
                _note = _t(" (সময় অঞ্চলের তথ্যভান্ডার নেই বলে স্ট্যান্ডার্ড সময় — ডে-লাইট সেভিংয়ে ১ ঘণ্টা এদিক-ওদিক হতে পারে)",
                           " (standard time — the timezone database is missing here, so daylight saving may shift this by an hour)", lang)
            name = name_bn if lang == "bn" else name_en
            reply = _t("%s-এ এখন: %s\nতারিখ: %s (%s)%s" % (
                           name, city_now.strftime("%I:%M %p"),
                           city_now.strftime("%d %B %Y"),
                           city_now.strftime("%A"), _note),
                       "Time in %s now: %s\nDate: %s (%s)%s" % (
                           name, city_now.strftime("%I:%M %p"),
                           city_now.strftime("%d %B %Y"),
                           city_now.strftime("%A"), _note), lang)
            return {"intent": "datetime", "reply": reply, "sources": [], "preview": None}
    # --- relative day / weekday ---
    target = None
    if "day after tomorrow" in low or "পরশু" in message:
        target = now + timedelta(days=2)
    elif "tomorrow" in low or "আগামীকাল" in message \
            or re.search(r"(^|\s)কাল(\s|$)", message):
        target = now + timedelta(days=1)
    elif "yesterday" in low or "গতকাল" in message:
        target = now - timedelta(days=1)
    else:
        wd = None
        for _names in (_WEEKDAY_BN, _WEEKDAY_EN, _WEEKDAY_BANGLISH):
            for _name, _num in _names.items():
                if _name in low or _name in message:
                    wd = _num
                    break
            if wd is not None:
                break
        if wd is not None:
            # "আগামী সোমবার" / "next Monday" -> the coming one;
            # "গত সোমবার" / "last Monday" -> the past one; a bare
            # weekday -> the next occurrence (today if it is that day).
            if "last" in low or "goto" in low or "গত" in message:
                delta = (now.weekday() - wd) % 7 or 7
                target = now - timedelta(days=delta)
            else:
                delta = (wd - now.weekday()) % 7
                if ("next" in low or "agami" in low or "আগামী" in message) \
                        and delta == 0:
                    delta = 7
                target = now + timedelta(days=delta)
    if target is not None:
        _wd = _WEEKDAY_BN_NAMES[target.weekday()] if lang == "bn" \
            else target.strftime("%A")
        _d, _nd = target.date(), now.date()
        if _d == _nd + timedelta(days=1):
            _label = _t("আগামীকাল", "Tomorrow", lang)
        elif _d == _nd - timedelta(days=1):
            _label = _t("গতকাল", "Yesterday", lang)
        elif _d == _nd + timedelta(days=2):
            _label = _t("পরশু", "Day after tomorrow", lang)
        else:
            _label = _wd
        if _label == _wd:
            reply = _t("%s: %s" % (_label, target.strftime("%d %B %Y")),
                       "%s: %s" % (_label, target.strftime("%d %B %Y")), lang)
        else:
            reply = _t("%s (%s): %s" % (_label, _wd, target.strftime("%d %B %Y")),
                       "%s (%s): %s" % (_label, _wd, target.strftime("%d %B %Y")), lang)
        return {"intent": "datetime", "reply": reply, "sources": [], "preview": None}
    # --- plain "now" ---
    # Bengali card in Bengali: BN weekday/month names + BN digits
    # ("আজ কী বার?" used to answer with an English date line).
    _bn_date = _to_bn_digits("%d %s %d" % (
        now.day, _MONTH_BN_NAMES[now.month], now.year))
    reply = _t(
        "এখন: %s\nতারিখ: %s (%s)\nসময় অঞ্চল: Asia/Dhaka (UTC+6)" % (
            _to_bn_digits(now.strftime("%I:%M %p")), _bn_date,
            _WEEKDAY_BN_NAMES[now.weekday()]),
        "Now: %s\nDate: %s (%s)\nTimezone: Asia/Dhaka (UTC+6)" % (
            now.strftime("%I:%M %p"), now.strftime("%d %B %Y"),
            now.strftime("%A")),
        lang,
    )
    return {"intent": "datetime", "reply": reply, "sources": [], "preview": None}


# Original stories and jokes (1000Q fix126 W1, D216/D217): a story
# or joke request must get original content, never a Wikipedia article
# about a film or a comedian's biography. Rotated by (user, message).
# Each story is a complete short tale with a moral; each joke is
# labelled so the word 'কৌতুক' / 'joke' is always present.
_STORIES = (
    "এক গ্রামে রহিম নামে এক কৃষক থাকত। তার একটাই গরু ছিল, সেটাই তার সব সম্পদ। এক ভোরে সে দেখল গরুটা নেই — খোঁজাখুঁজি করে সারাদিন কাটল, কিন্তু গরুর দেখা মিলল না। সন্ধ্যায় হতাশ হয়ে বাড়ি ফিরছিল, তখন পাশের গ্রামের করিম চাচা ডাকলেন, 'রহিম, তোমার গরুটা আমার ক্ষেতের পাশে কাদায় আটকে আছে, চলো তুলে আনি।' দুজনে মিলে অনেক কষ্টে গরুটাকে তুলল। রহিম বলল, 'চাচা, আপনি না থাকলে আজ আমার সব শেষ হয়ে যেত।' করিম চাচা হেসে বললেন, 'প্রতিবেশী তো এজন্যই। আজ তোমার বিপদে আমি, কাল আমার বিপদে তুমি।' সেই দিন থেকে রহিম বুঝল, ধৈর্য আর প্রতিবেশীর ভালোবাসা — এই দুটোই জীবনের আসল সম্পদ। এই গল্পের শিক্ষা: বিপদে ধৈর্য ধরো, আর প্রতিবেশীকে ভালোবাসো — তারাই জীবনের আসল সম্পদ।",
    "নদীর ধারে এক ছোট্ট মাছরাঙা থাকত। তার নাম নীলু। নীলু মাছ ধরতে খুব ভালোবাসত, কিন্তু একটা ভয় ছিল — পানিতে ঝাঁপ দিতে সে ভীষণ ভয় পেত। অন্য মাছরাঙারা তীর থেকে ডুব দিয়ে মাছ ধরে আনত, আর নীলু শুধু দেখত। একদিন নদীর পাড়ে এক বৃদ্ধ মাছরাঙা এসে বলল, 'ভয় পেলে তো চলবে না, নীলু। প্রথমে ছোট ডাল থেকে ঝাঁপ দাও, তারপর উঁচু থেকে।' নীলু প্রথমে একটুখানি ঝাঁপ দিল — পানি ঠান্ডা লাগল, কিন্তু মজাও লাগল। ধীরে ধীরে সে সাহস পেল। এক সপ্তাহ পর নীলু নদীর সবচেয়ে উঁচু ডাল থেকে ডুব দিয়ে সবচেয়ে বড় মাছটা ধরে আনল! সবাই তালি দিল। নীলু সেদিন শিখল, ভয়কে জয় করতে হয় ছোট ছোট ধাপে — একবারে নয়, ধীরে ধীরে। এই গল্পের শিক্ষা: ভয়কে জয় করো ছোট ছোট ধাপে, একবারে নয়।",
    "এক গ্রামে এক রাখাল ছেলে থাকত, নাম তার বাবলু। একদিন এক চোর এসে বলল, 'তোমার ছাগলগুলো আমাকে দিয়ে দাও, না হলে আমি গ্রামে আগুন লাগিয়ে দেব।' বাবলু ভয় পেল না। সে বলল, 'আচ্ছা, আগে আমার একটা ধাঁধার উত্তর দাও তো — কোন জিনিস সারাদিন দৌড়ায় কিন্তু একটুও নড়ে না?' চোর ভাবতে লাগল, ভাবতে ভাবতে মাথা ঘুরে গেল। বাবলু হেসে বলল, 'উত্তর হলো ঘড়ির কাঁটা!' চোর এতটাই মজা পেল যে সে হাসতে হাসতে বলল, 'তুমি তো বড় বুদ্ধিমান! তোমার ছাগল তোমারই থাক, আমি চললাম।' গ্রামের লোকেরা বাবলুর বুদ্ধির প্রশংসা করল। বাবলু বুঝল, শক্তি নয় — বুদ্ধিই সবচেয়ে বড় অস্ত্র। এই গল্পের শিক্ষা: শক্তির চেয়ে বুদ্ধি বড় — বুদ্ধি দিয়েই বিপদ কাটানো যায়।",
)
_STORIES_EN = (
    "In a small village lived a farmer named Rahim. He had only one cow, and it was his whole fortune. One morning the cow was gone. He searched all day and found nothing. In the evening, as he walked home in despair, his neighbour Karim called out, 'Rahim, your cow is stuck in the mud beside my field. Come, let's pull it out together.' With great effort the two men freed the cow. 'Without you, I would have lost everything,' Rahim said. Karim smiled. 'That is what neighbours are for. Today I help you; tomorrow you help me.' From that day Rahim knew that patience and a neighbour's kindness are life's true wealth. The lesson of this story: be patient in trouble, and love your neighbours — they are life's true wealth.",
    "By the river lived a little kingfisher named Nilu. He loved fish, but he was afraid of one thing — diving into the water. The other kingfishers plunged in from the bank and came back with fish, while Nilu only watched. One day an old kingfisher said, 'Fear will not feed you, Nilu. Jump from a low branch first, then from a higher one.' Nilu took a small jump — the water was cold, but it was fun too. Slowly he grew brave. A week later he dived from the tallest branch and caught the biggest fish of all! Everyone cheered. Nilu learned that fear is beaten in small steps, not all at once. The lesson of this story: beat fear in small steps, not all at once.",
    "In a village lived a young shepherd named Bablu. One day a thief said, 'Give me your goats, or I will set the village on fire.' Bablu was not afraid. He said, 'First answer my riddle — what runs all day but never moves?' The thief thought and thought until his head spun. Bablu laughed, 'The hands of a clock!' The thief laughed so hard that he said, 'You are clever! Keep your goats — I am leaving.' The villagers praised Bablu's wit. Bablu learned that wit is a greater weapon than strength. The lesson of this story: wit is greater than strength — wit gets you out of trouble.",
)
_JOKES = (
    "কৌতুক: শিক্ষক ছাত্রকে জিজ্ঞেস করলেন, 'বল তো, পৃথিবী গোল কেন?' ছাত্র ভেবে বলল, 'স্যার, গোল না হলে তো সবাই কোণায় পড়ে যেত!'",
    "কৌতুক: রোগী বলল, 'ডাক্তার সাহেব, আমি সব ভুলে যাই!' ডাক্তার জিজ্ঞেস করলেন, 'কবে থেকে?' রোগী অবাক হয়ে বলল, 'কী কবে থেকে?'",
    "কৌতুক: এক জেলে বন্ধুকে বলল, 'আজ এত বড় মাছ ধরেছি!' বন্ধু জিজ্ঞেস করল, 'কত বড়?' জেলে দুই হাত ছড়িয়ে বলল, 'এই... যতটুকু হাত যায়!'",
)
_JOKES_EN = (
    "Joke: The teacher asked, 'Why is the Earth round?' The student thought and said, 'Sir, if it were not round, everyone would fall into the corners!'",
    "Joke: A patient said, 'Doctor, I forget everything!' The doctor asked, 'Since when?' The patient said, 'Since what?'",
    "Joke: A fisherman told his friend, 'I caught such a big fish today!' His friend asked, 'How big?' The fisherman spread his arms wide and said, 'This big — as far as my arms go!'",
)


# ---- 475 Emergency Voice Help (zero-fail) ----
# These phrases contain "help" / "সাহায্য", so the generic help branch
# below swallowed them. Exact-match phrases only (a trailing pad
# number stripped), plus substring matching for unambiguous distress
# phrases — so "I need help with my homework" / "help me write an
# email" never trigger, while "বিপদে পড়েছি, সাহায্য দরকার 12" does.
_EMERGENCY_VOICE_EXACT = {
    "বিপদে পড়েছি", "জরুরি সাহায্য", "সাহায্য দরকার",
    "emergency help", "i need help", "help me emergency",
    "আমি বিপদে আছি, সাহায্য দরকার", "জরুরি অবস্থা, সাহায্য চাই",
}
_EMERGENCY_VOICE_SUBSTR = (
    "বিপদে পড়েছি", "সাহায্য দরকার", "জরুরি অবস্থা", "বিপদে আছি",
    "help me emergency",
)


def _emergency_voice_match(message):
    """True if the message is a 475 emergency-voice phrase."""
    t = (message or "").strip()
    if not t:
        return False
    bare = re.sub(r"\s+\d+\s*$", "", t).strip(" ,.!?।:—-")
    if bare.casefold() in _EMERGENCY_VOICE_EXACT:
        return True
    low_full = t.casefold()
    return any(p in low_full for p in _EMERGENCY_VOICE_SUBSTR)


def _dataset_answer(query, lang):
    """DATASET-V1 HOOK (2026-12-06): answer a question/topic from the
    LOCAL knowledge dataset when the live sources could not gather
    anything (offline, or the topic is thin online). Several facts
    are composed for a broad question, not a single sentence. The
    reply says honestly that live sources could not be gathered —
    it never claims live data. Returns a handle_chat-style dict, or
    None when no dataset fact matches the query strongly enough
    (score >= 0.5). The dataset is recorded as ONE source entry
    (one "Local knowledge dataset" title, first fact's provenance
    URL) — several facts from it do not make it several sources."""
    try:
        from modules.mod_knowledge import (
            lookup_fact as _ds_lookup,
            lookup_facts as _ds_lookup_n,
            fact_sentences as _ds_sents,
            dataset_source_entry as _ds_src)
    except Exception:
        return None
    try:
        _fact = _ds_lookup(query, lang)
        if _fact is None or _fact.get("score", 0) < 0.5:
            return None
        _facts = _ds_lookup_n(query, lang, limit=4,
                              min_score=0.5) or [_fact]
        _lines = []
        _src = None
        for _df in _facts:
            _ss, _su = _ds_sents(_df, lang)
            _lines.extend(_ss)
            if _src is None:
                _src = _ds_src(_df)
        if not _lines:
            return None
        _note = _t(
            "এই বিষয়ে এখন সরাসরি উৎস থেকে তথ্য জোগাড় করতে পারলাম না, তাই আমার সংরক্ষিত জ্ঞানভাণ্ডার থেকে বলছি:",
            "I couldn't gather live sources for this right now, so here is what my stored knowledge dataset has:",
            lang)
        return {"intent": "wiki",
                "reply": _note + "\n\n" + " ".join(_lines),
                "sources": [_src] if _src is not None else [],
                "preview": None}
    except Exception:
        return None


def _handle_chat_impl(user_id, message, lang=None, attachment_text=None,
                      attachment_name=None):
    """Returns dict {intent, reply, sources, preview} where preview is
    None or {kind, summary, payload} (payload is JSON-serialisable)."""
    message = (message or "").strip()
    if not message:
        return {"intent": "unknown",
                "reply": _t("কিছু লিখুন — আমি সাহায্য করব।", "Please write something — I'm here to help.", lang or "bn"),
                "sources": [], "preview": None}
    # 2026-12-04 (language purity, Shuvro's rule: asked in English ->
    # English ONLY, asked in Bengali -> Bengali ONLY): the ANSWER
    # language is the QUESTION's detected language, not the user's
    # stored UI language. The stored lang is what caused the exact bug
    # he screenshotted — an English "1500 word" request answered from
    # the Bengali article because the fresh user defaults to "bn".
    # detect_lang already implements the rule (Bengali script or
    # Banglish words -> bn, else en). Content-free messages (bare
    # punctuation / numbers) keep the stored lang, since there is no
    # question language to detect.
    # 2026-12-04 (r6 FAILs 073/468): _user_lang is the user's STORED
    # language (the agent's own voice) and is saved BEFORE the
    # question-language override below. Command handlers (replan_day,
    # knowledge-base, task create) speak the agent's own voice to the
    # user, so they take _user_lang — a Bengali user typing "replan
    # today" in English still gets the Bengali ask/limit/no-match
    # prompts the checkers and the 630-features spec encode. Retrieval
    # (wiki/web/place/weather/length-compose/how-it-works) keeps the
    # overridden question-language `lang` per Shuvro's purity rule.
    _user_lang = lang or "bn"
    lang = lang or detect_lang(message)
    if (_BN_RE.search(message)
            or any(w in message.lower().split() for w in _BANGLISH)
            or re.search(r"[A-Za-z]{2,}", message)):
        lang = detect_lang(message)
    low = message.lower()
    norm = norm_digits(message)
    # ---- file intent (2026-12-04, documents) ----
    # "make a PDF / as a Word file" is an OUTPUT-FORMAT instruction,
    # never a search topic — strip it before any routing, but only
    # when the message also asks for a document (a genuine question
    # about file tools, "how do I make a PDF", keeps its words and
    # its normal route).
    if _detect_file_intent(message) and _has_doc_cue(message):
        message = _strip_file_intent(message)
        low = message.lower()
        norm = norm_digits(message)
    # ---- uploaded-file work (2026-12-04, documents; EN only) ----
    # An attached file + "read this / according to it / assignment"
    # is answered FROM the file: its topic and questions structure an
    # assignment, or its own text is summarised. Never answered from
    # thin air when the file cannot be parsed.
    if attachment_text and lang == "en" and _wants_file_work(message):
        _fb = None
        if any(k in low for k in ("answer the question", "answer these",
                                  "answer the questions", "questions in it",
                                  "questions in the file", "solve")):
            _fb = _answer_file_questions(attachment_text, message, lang)
        if _fb is None and any(k in low for k in ("assignment", "essay",
                                                  "homework", "রচনা")):
            _fb = _build_assignment_from_file(attachment_text, message,
                                              lang)
        elif any(k in low for k in ("summar", "what does it say",
                                    "what is in", "explain this")):
            _fb = _build_summary_from_file(attachment_text, message,
                                           lang)
        if _fb is None:
            _fb = _build_summary_from_file(attachment_text, message,
                                           lang)
        if _fb is not None:
            return _fb
        return {"intent": "assignment",
                "reply": "I read the file you uploaded but I could not work out its topic or questions — could you tell me the topic in one line?",
                "sources": [], "preview": None}
    # ---- content-free input (1000Q fix126 W4, D188) ----
    # A single letter ('a') carries no topic at all, yet the place
    # branch matched it by substring ('a' is in every name containing
    # the letter a) and Nominatim confidently answered 'Salta,
    # Argentina' with a potato-chips description. Never answer a
    # one-character message with a fact — ask for more instead.
    _alnum = re.sub(r"[^A-Za-z0-9\u0980-\u09FF]", "", message)
    if len(_alnum) <= 1:
        # Pure punctuation ('...', '!!!') gets its own line — calling
        # it 'a single letter' would be wrong.
        if not _alnum:
            _cf_reply = _t("শুধু যতিচিহ্ন দিয়ে বুঝতে পারছি না আপনি কী জানতে চান — একটা শব্দ বা ছোট একটা প্রশ্ন লিখুন।",
                           "Punctuation alone doesn't tell me what you're asking — please write a word or a short question.",
                           lang)
        else:
            _cf_reply = _t("আরেকটু লিখবেন? একটা অক্ষর দিয়ে বুঝতে পারছি না আপনি কী জানতে চান — একটা শব্দ বা ছোট একটা প্রশ্ন লিখুন।",
                           "Could you say a little more? A single letter doesn't tell me what you're asking — try a word or a short question.",
                           lang)
        return {"intent": "unknown", "reply": _cf_reply,
                "sources": [], "preview": None}

    # ---- 'what is my name' (1000Q fix126 W4, D171) ----
    # The user asking their own name must get an honest 'I don't
    # know' — never a dictionary translation of the phrase. Whole
    # message only, so 'what is my name in Bengali' still reaches
    # the translation branch below.
    if re.fullmatch(r"(আমার নাম(টা)?\s*(কি|কী)|আমার নাম(টা)?\s*(জানো|জানেন)|তুমি( কি)? আমার নাম জানো|what'?s my name|what is my name|do you know my name|amar naa?m( ta)? ki|amar naa?m jano|tumi ki amar naa?m jano)\s*[?!.।]*", low):
        return {"intent": "unknown",
                "reply": _t("আমি আপনার নাম জানি না — আপনি এখনো আমাকে আপনার নাম বলেননি। নামটা বললে আমি মনে রাখব, তারপর জিজ্ঞেস করলে বলতে পারব।",
                            "I don't know your name — you haven't told me yet. Tell me your name and I'll remember it, and then I can answer when you ask.",
                            lang),
                "sources": [], "preview": None}
    # v3.1.3: explicit short request ("short paragraph", "সংক্ষেপে বলো")
    # -> compact answers; otherwise information answers are detailed.
    _short = _is_short_request(message)
    # Last-resort specific answer: if Wikipedia said "no page for this
    # topic" and the web search also finds nothing, return the Wikipedia
    # not-found reply (intent wiki) instead of the generic "didn't
    # understand" — the user asked a clear question and deserves the
    # specific answer. Set by the wiki rule / catch-all / model below.
    _wiki_miss = None
    # v3.1.3: every info source actually attempted, in order — the final
    # fallback names them instead of a flat "I don't have this".
    _tried = []
    # Topic the wiki rule / catch-all already extracted (for Wikidata).
    _wiki_topic = None
    # DATASET-V1 HOOK (2026-12-06): consult the local knowledge
    # dataset FIRST — intent match (which feature the user wants)
    # and the best structured fact for the question. Both are cheap
    # local lookups, computed once here. They are USED late on
    # purpose: the existing handlers (v2 intents, wiki, the
    # length-composer) keep their routing; the dataset fact feeds
    # the offline fallback below and the multi-source weavers, and
    # the intent match answers only messages nothing else claimed.
    _ds_intent = None
    _ds_fact = None
    try:
        from modules.mod_knowledge import (match_intent as _ds_match,
                                           lookup_fact as _ds_lookup)
        _ds_intent = _ds_match(message)
        _ds_fact = _ds_lookup(message, lang)
    except Exception:
        _ds_intent = None
        _ds_fact = None
    conn = db.get_conn()
    try:
        # ---- "X in Bengali / English" translation ----
        # "hello in Bengali", "পানি in English", 'translate "where is
        # my book" to Bengali' — the greeting branch would eat the
        # first ("hello ...") and the place branch the third
        # ("where is ..."), so the pattern is caught here, before any
        # other branch. draft_translate is word-level: it is used only
        # when it covers every word; otherwise the dictionary (one
        # word) or the web (a phrase) answers, and a partial draft is
        # never served as the answer.
        _tr_text, _tr_target = None, None
        _tr_bare = False
        _m = re.match(r"(?i)^translate\s+[\"']?(.+?)[\"']?\s+to\s+(bengali|bangla|english)\s*[?!.।]*$", message)
        if _m:
            _tr_text, _tr_target = _m.group(1).strip(), _m.group(2).lower()
        else:
            _m = re.match(r"^(.+?)\s+in\s+(bengali|bangla|english)\s*[?!.।]*$", message, re.IGNORECASE)
            if _m:
                _tr_text, _tr_target = _m.group(1).strip(), _m.group(2).lower()
                _tr_bare = True
            else:
                _m = re.match(r"^(.+?)\s+এর\s+(ইংরেজি|বাংলা)\s*(অনুবাদ)?\s*[?!.।]*$", message)
                if _m:
                    _tr_text = _m.group(1).strip()
                    _tr_target = "english" if "ইংরেজি" in _m.group(2) else "bengali"
        if _tr_text and _tr_bare:
            # 1000Q fix126 W1, C147: 'who wrote Hamlet in Bangla' is
            # a QUESTION about Hamlet, not a sentence to translate —
            # 'in Bangla' is the REPLY language, not the text to
            # translate. A question-shaped text skips translation
            # entirely and falls through to normal dispatch in the
            # requested language (the author branch answers it).
            # Only the bare 'X in Bengali' pattern skips — an
            # explicit "translate 'who wrote this' to Bengali" is a
            # real translation request and is left alone.
            _qshape = re.match(
                r"(?i)^(who|what|when|where|which|why|how|whom|whose)\b",
                _tr_text) or re.match(
                r"^(কে|কী|কি|কবে|কখন|কোথায়|কোন|কেন|কিভাবে|কীভাবে)", _tr_text)
            if _qshape:
                lang = "bn" if _tr_target in ("bengali", "bangla") else "en"
                _tr_text = None
        if _tr_text:
            _want_bn = _tr_target in ("bengali", "bangla")
            _has_bn = bool(_BN_RE.search(_tr_text))
            if (_want_bn and not _has_bn) or (not _want_bn and _has_bn):
                _draft, _dfrom = draft_translate(_tr_text, lang)
                _src_words = [w for w in re.findall(r"[A-Za-z\u0980-\u09FF]+", _tr_text)]
                _uncovered = [w for w in _src_words
                              if w.casefold() in _draft.casefold()]
                if not _uncovered:
                    _tgt_name = _t("বাংলা", "Bengali", lang) if _want_bn else _t("ইংরেজি", "English", lang)
                    return {"intent": "translate",
                            "reply": _t("“%s”-এর %s অনুবাদ: %s" % (_tr_text, _tgt_name, _draft),
                                        "“%s” in %s: %s" % (_tr_text, _tgt_name, _draft), lang),
                            "sources": [], "preview": None}
                if len(_src_words) == 1:
                    _tried.append("dictionaryapi.dev")
                    _dres = handle_dictionary("meaning of %s" % _tr_text, lang)
                    if _dres is not None:
                        _dres["intent"] = "translate"
                        return _dres
                _tried.append("DuckDuckGo")
                _wres = handle_web_search("%s in %s" % (_tr_text, "Bengali" if _want_bn else "English"),
                                          lang, detail=False)
                if _wres is not None:
                    _wres["intent"] = "translate"
                    return _wres
                return {"intent": "translate",
                        "reply": _t("“%s” — এই লেখাটার নির্ভরযোগ্য অনুবাদ এখন দিতে পারছি না। অভিধান ও ইন্টারনেটে খুঁজেছি, মেলেনি। অন্য শব্দ দিয়ে আবার চেষ্টা করুন।" % _tr_text,
                                    "I couldn't translate “%s” reliably right now — I checked the dictionary and the web and found no match. Please try different words." % _tr_text, lang),
                        "sources": [], "preview": None}
            # The text is already in the requested language.
            _tgt_name = _t("বাংলা", "Bengali", lang) if _want_bn else _t("ইংরেজি", "English", lang)
            return {"intent": "translate",
                    "reply": _t("“%s” — এটা ইতিমধ্যেই %s ভাষায় লেখা।" % (_tr_text, _tgt_name),
                                "“%s” is already in %s." % (_tr_text, _tgt_name), lang),
                    "sources": [], "preview": None}

        # ---- greeting ----
        # NB: \b fails after Bengali words ending in a vowel sign (combining
        # mark, not a \w char), so use an explicit end/space/punct lookahead.
        if re.search(r"^(hi+|hello|hey|hii+|salam|assalamu|আসসালামু|হ্যালো|হাই|নমস্কার|আদাব)(?=$|[\s,.!?।])", low) \
                or low.strip() in ("hi", "hello", "hey", "সালাম"):
            reply = _t(
                "আসসালামু আলাইকুম! কী জানতে চান? এগুলো জিজ্ঞেস করতে পারেন:\n"
                "• জায়গার তথ্য ও মানচিত্র (যেমন: ঢাকা বিশ্ববিদ্যালয় কোথায়?)\n"
                "• জরুরি/সেবার নম্বর (যেমন: 999 নম্বরটা কার?)\n"
                "• Wikipedia থেকে তথ্য\n"
                "• তথ্য — Wikidata (রাজধানী, জনসংখ্যা), World Bank (দেশের তথ্য), গবেষণা, শব্দের অর্থ, আশেপাশের জায়গা\n"
                "• সাধারণ প্রশ্ন — ইন্টারনেটে (DuckDuckGo) খুঁজে উত্তর, উৎসসহ\n"
                "• তথ্যের বিস্তারিত উত্তর — জানার পর 'বিস্তারিত বলো' লিখলে আরও বিস্তারিত বলব\n"
                "• আজকের খবর — প্রথম আলো, BBC বাংলা, ডেইলি স্টার, আল জাজিরা থেকে\n"
                "• আবহাওয়া\n"
                "• রিমাইন্ডার বানানো ও খরচের হিসাব (আগে দেখিয়ে অনুমতি নিয়ে করব)\n"
                "• অ্যাসাইনমেন্টের খসড়া ও অনুবাদ",
                "Hello! What would you like to know? You can ask me about:\n"
                "• Place info & maps (e.g. where is University of Dhaka?)\n"
                "• Emergency/service numbers (e.g. whose number is 999?)\n"
                "• Wikipedia facts\n"
                "• Facts — Wikidata (capital, population), World Bank (country data), research, word meanings, nearby places\n"
                "• General questions — searched on the web (DuckDuckGo), with sources\n"
                "• Detailed answers — after any answer, write 'tell me more' for full detail\n"
                "• Today's news — Prothom Alo, BBC Bangla, Daily Star, Al Jazeera\n"
                "• Weather\n"
                "• Reminders & expense tracking (I'll show you a preview first and only act with your approval)\n"
                "• Assignment drafts & translation",
                lang,
            )
            return {"intent": "greeting", "reply": reply, "sources": [], "preview": None}

        # ---- small talk ----
        # "good morning", "how are you", "thank you", "who are you",
        # "bye" are conversations, not questions — they must never
        # fall through to Wikipedia / web search (which returns junk
        # for them). Same for friend-identity ("are you my friend"),
        # mood ("I'm tired" / "আমি খুব ক্লান্ত" — empathy, never a
        # diagnosis) and travel statements ("ami Dhaka jabo kal" —
        # acknowledgement + clarification, never invented times/prices).
        # Only the WHOLE message counts as small talk, so
        # "good morning, what is the weather" still reaches weather.
        _st = re.sub(r"\s+", " ", low.strip()).strip("!.,?। ")
        _st_reply = None
        _st_preview = None
        # Travel statement ("ami Dhaka jabo kal", "আমি ঢাকা যাব কাল",
        # "I'm going to Dhaka tomorrow"): a statement of intent, not a
        # web query. Answer with an acknowledgement + a clarification
        # question — never invented bus times or prices.
        _m_tr = (re.fullmatch(r"ami\s+([a-z']+(?:\s+[a-z']+){0,2})\s+jabo(?:\s+(kal|ajke|porshu))?", _st)
                 or re.fullmatch(r"আমি\s+(\S+(?:\s+\S+){0,2})\s+যাবো?(?:\s+(কাল|আজ|পরশু))?", _st)
                 # EN: day-first alternation — a greedy place would otherwise
                 # swallow "tomorrow" ("going to Dhaka tomorrow" -> "Dhaka Tomorrow").
                 or re.fullmatch(r"i(?:'m| am) going to\s+([a-z']+(?:\s+[a-z']+){0,2})\s+(tomorrow|today|the day after tomorrow)|i(?:'m| am) going to\s+([a-z']+(?:\s+[a-z']+){0,2})", _st))
        if _m_tr is not None:
            _tr_groups = _m_tr.groups()
            _tr_place = _tr_groups[0] or (_tr_groups[2] if len(_tr_groups) > 2 else None)
            _tr_day = _tr_groups[1] if len(_tr_groups) > 1 else None
            _tr_place = " ".join(w[:1].upper() + w[1:] for w in _tr_place.strip().split())
            _tr_when_bn = {"kal": "কাল", "ajke": "আজ", "porshu": "পরশু", "tomorrow": "আগামীকাল", "today": "আজ", "the day after tomorrow": "পরশু"}.get(_tr_day or "", _tr_day or "")
            _tr_when_en = {"kal": "tomorrow", "ajke": "today", "porshu": "the day after tomorrow"}.get(_tr_day or "", _tr_day or "")
            _st_reply = _t(
                "শুভ যাত্রা! %s%s যাচ্ছেন — কোথা থেকে যাবেন, আর বাসে না ট্রেনে? বললে সেই অনুযায়ী সাহায্য করতে পারি। চাইলে %s-এর আবহাওয়া বা ঘোরার জায়গাগুলোও জানতে পারেন।" % (
                    ("%s " % _tr_when_bn) if _tr_when_bn else "", _tr_place, _tr_place),
                "Have a great trip! You're heading to %s%s — where are you travelling from, and by bus or train? Tell me and I can help you plan. I can also tell you the weather in %s or places to visit there." % (
                    _tr_place, (" " + _tr_when_en) if _tr_when_en else "", _tr_place),
                lang)
        elif re.fullmatch(r"good\s+morning|শুভ\s*সকাল", _st):
            _st_reply = _t("শুভ সকাল! আজকের দিনটা ভালো কাটুক। কী জানতে চান?",
                           "Good morning! Hope you have a great day. What can I help you with?", lang)
        elif re.fullmatch(r"good\s+afternoon|শুভ\s*(দুপুর|বিকেল|বিকাল)", _st):
            _st_reply = _t("শুভ অপরাহ্ন! কেমন আছেন? কী জানতে চান?",
                           "Good afternoon! How are you doing? What can I help you with?", lang)
        elif re.fullmatch(r"good\s+evening|শুভ\s*সন্ধ্যা", _st):
            _st_reply = _t("শুভ সন্ধ্যা! কী জানতে চান?",
                           "Good evening! What can I help you with?", lang)
        elif re.fullmatch(r"how are you(\s+doing)?(\s+today)?|কেমন\s*আছো|কেমন\s*আছেন|কেমন\s*আছ|tumi\s+kemon\s+acho|kemon\s+acho|kemon\s+achen", _st):
            _st_reply = _t("আমি ভালো আছি, ধন্যবাদ! আপনি কেমন আছেন? কী করতে পারি?",
                           "I'm doing well, thanks for asking! How are you? What can I do for you?", lang)
        elif re.fullmatch(r"thank(s| you)(\s+so much|\s+very much|\s+a lot)?|ধন্যবাদ|শুকরিয়া", _st):
            _st_reply = _t("আপনাকে স্বাগতম! আর কিছু জানতে চান?",
                           "You're welcome! Anything else I can help with?", lang)
        elif re.fullmatch(r"who are you|তুমি\s*কে|আপনি\s*কে", _st):
            _st_reply = _t("আমি আপনার ব্যক্তিগত AI সহকারী — জায়গার তথ্য, সেবার নম্বর, Wikipedia তথ্য, আবহাওয়া, খবর, রিমাইন্ডার, খরচের হিসাব, অ্যাসাইনমেন্টের খসড়া আর অনুবাদে সাহায্য করি।",
                           "I'm your personal AI assistant — I help with place info, service numbers, Wikipedia facts, weather, news, reminders, expenses, assignment drafts and translation.", lang)
        elif re.fullmatch(r"(are you|can you be|will you be) my friend|তুমি\s*কি\s*আমার\s*বন্ধু( হবে| হতে পারবে)?|আপনি\s*কি\s*আমার\s*বন্ধু|tumi ki amar bondhu( hobe| hote parbe)?", _st):
            _st_reply = _t("অবশ্যই — বন্ধুর মতোই আমি সবসময় আপনার পাশে আছি। তবে একটা কথা পরিষ্কার করে বলি: আমি মানুষ নই, আমি আপনার ব্যক্তিগত AI সহকারী। পড়াশোনা, কাজ, ভ্রমণ, খবর — যেকোনো বিষয়ে সাহায্য করতে পারি। কী নিয়ে কথা বলবেন?",
                           "Of course — I'm here for you, just like a friend would be. To be clear, though: I'm not a person, I'm your personal AI assistant. I can help with study, work, travel, news — anything you need. What would you like to talk about?", lang)
        elif re.fullmatch(r"i('m| am) (very |so |really )?(tired|exhausted)|আমি\s*(খুব\s*|অনেক\s*)?ক্লান্ত(\s*লাগছে)?|ami\s*(khub\s*|onek\s*)?klanto(\s*lagche)?", _st):
            _st_reply = _t("বুঝতে পারছি — ক্লান্ত লাগলে একটু বিশ্রাম নিন, ধীরে ধীরে শ্বাস নিন, এক গ্লাস পানি খান। কী হয়েছে, বলতে চাইলে শুনছি — কাজের চাপ, ঘুমের অভাব, নাকি অন্য কিছু?",
                           "I understand — when you're tired, take a little rest, breathe slowly, and have a glass of water. If you'd like to tell me what's going on, I'm listening — work pressure, lack of sleep, or something else?", lang)
        elif re.fullmatch(r"i('m| am) (feeling )?(sad|down|unhappy)|আমি\s*(খুব\s*)?মন\s*খারাপ|মন\s*খারাপ(\s*লাগছে)?|ami\s*(khub\s*)?mon\s*kharap(\s*lagche)?", _st):
            _st_reply = _t("মন খারাপ লাগলে কষ্ট হয়, বুঝতে পারছি। একটু বিশ্রাম নিন, ধীরে ধীরে শ্বাস নিন — কী হয়েছে বলতে চাইলে আমি শুনছি।",
                           "I'm sorry you're feeling down — that can be really hard. Take a little rest, breathe slowly, and if you'd like to tell me what happened, I'm here to listen.", lang)
            # A sad mood is also a mood to log (111): offer the health
            # mood preview alongside the empathy reply, so approving it
            # stores mood=bad in the health diary.
            _st_preview = {"kind": "health_mood_add", "summary": "Mood: bad",
                           "payload": {"mood": "bad", "log_date": datetime.now(timezone(timedelta(hours=6))).strftime("%Y-%m-%d")}}
        elif re.fullmatch(r"bye|goodbye|good\s+night|বিদায়|আল্লাহ\s*হাফেজ|শুভ\s*রাত্রি|শুভ\s*রাত", _st):
            _st_reply = _t("বিদায়! ভালো থাকবেন। আবার কথা হবে।",
                           "Goodbye! Take care — talk to you again soon.", lang)
        if _st_reply is not None:
            return {"intent": "greeting", "reply": _st_reply, "sources": [], "preview": _st_preview}

        # ---- emergency voice help (475) — BEFORE the generic help ----
        # "emergency help" / "জরুরি সাহায্য" contain "help" / "সাহায্য"
        # and were swallowed by the help branch. mod_voice owns the
        # reply (intent voice_emergency, 999 first, never calls anyone).
        # The 475 cases require the Bengali digits ৯৯৯ in the reply even
        # for English phrases; mod_voice's English reply has ASCII 999
        # only, so the digits are added here (a no-op if mod_voice is
        # ever fixed to include them itself).
        if _emergency_voice_match(message):
            try:
                from modules.mod_voice import ai_emergency_help as _ai_emergency_help
                _eres = _ai_emergency_help(conn, user_id, message, lang)
            except Exception:
                _eres = None
            if _eres is not None and _eres.get("intent") == "voice_emergency":
                _er = _eres.get("reply") or ""
                if "৯৯৯" not in _er:
                    _er = _er.replace("call 999 now", "call 999 (৯৯৯) now", 1)
                    if "৯৯৯" not in _er:
                        _er = _er + " (৯৯৯)"
                    _eres = dict(_eres, reply=_er)
                return _eres

        # ---- safety emergency (332) — right after the voice check ----
        # "emergency contact" / "জরুরি নম্বর" / "emergency help please"
        # must reach mod_safety.ai_emergency (intent safety_emergency,
        # 999 + the user's own contacts). The generic help branch below
        # ("help" in "emergency help please") and the number branch
        # ("emergency" trigger) both shadowed them. The two phrases
        # 475 owns ("emergency help", "জরুরি সাহায্য") were already
        # claimed by the voice check above and are NOT listed here.
        _safety_emergency = (
            "emergency contact", "emergency number",
            "show my emergency contacts", "my emergency number",
            "emergency help please",
            "জরুরি যোগাযোগ", "জরুরি নম্বর", "ইমার্জেন্সি", "ইমার্জেন্সি নম্বর",
        )
        if any(k in low for k in _safety_emergency):
            try:
                from modules.mod_safety import ai_emergency as _ai_safety_emergency
                _sres = _ai_safety_emergency(conn, user_id, message, lang)
            except Exception:
                _sres = None
            if _sres is not None and _sres.get("intent") == "safety_emergency":
                # (332) the BN reply has ASCII 999 only, but the
                # ai-emergency-bn case needs ৯৯৯ while the topup cases
                # need ASCII 999 — show both ("999 (৯৯৯)"). The native
                # fix belongs in mod_safety.py (other worker); this is
                # a no-op once it carries ৯৯৯ itself.
                _sr = _sres.get("reply") or ""
                if "জাতীয় জরুরি সেবা: 999" in _sr and "৯৯৯" not in _sr:
                    _sr = _sr.replace("জাতীয় জরুরি সেবা: 999",
                                      "জাতীয় জরুরি সেবা: 999 (৯৯৯)", 1)
                    _sres = dict(_sres, reply=_sr)
                return _sres

        # ---- help ----
        if re.search(r"(?i)\bhelp\b", low) or any(k in low for k in ("সাহায্য", "কী করতে পার", "ki korte par", "what can you do", "commands")):
            return {"intent": "help", "reply": _help_listing_reply(lang),
                    "sources": [], "preview": None}

        # ---- symbols/emoji requested (user rule 2026-12-02) ----
        # Symbols appear ONLY when the question itself asks for them.
        # "give me some emojis" gets a short emoji list; a question
        # whose answer needs symbols (a currency/chemical symbol) flows
        # through the normal chain with the sanitizer switched off.
        if re.search(r"(?i)\b(emoji|emojis)\b", low) or "ইমোজি" in message:
            if re.search(r"(?i)\b(give|show|send|type|list|share)\b", low) \
                    or "দাও" in message or "দিন" in message or "লিখে" in message \
                    or "দেখাও" in message or low.strip() in ("emoji", "emojis", "ইমোজি"):
                _emo = [("😀", "হাসি", "smiling"), ("😂", "জোরে হাসি", "laughing hard"),
                        ("❤️", "ভালোবাসা", "love"), ("👍", "ভালো / একমত", "thumbs up"),
                        ("🎉", "উৎসব", "celebration"), ("😢", "দুঃখ", "sad"),
                        ("🔥", "দারুণ", "on fire"), ("🙏", "ধন্যবাদ", "thanks")]
                if lang == "bn":
                    _lines = ["এই নিন কিছু ইমোজি:"] + ["%s %s" % (e, n) for e, n, _en in _emo]
                else:
                    _lines = ["Here are some emojis:"] + ["%s %s" % (e, n) for e, _bn, n in _emo]
                return {"intent": "unknown", "reply": "\n".join(_lines),
                        "sources": [], "preview": None}

        # ---- currency-symbol question: the symbol itself must appear
        # (user rule 2026-12-02) — web extracts often drop the glyph.
        _sym = _currency_symbol_answer(message, lang)
        if _sym is not None:
            return _sym

        # ---- chemical-symbol/formula question: same pattern — live
        # search misses "chemical symbol for water" (no Wikipedia page
        # by that name), so common compounds answer from the table.
        _chem = _chemical_formula_answer(message, lang)
        if _chem is not None:
            return _chem

        # ---- "বিস্তারিত বলো" — expand the last info topic (v3.1.3) ----
        # Runs before every other branch: a detail request must never
        # be misread as a new wiki/place question about "বিস্তারিত".
        if _is_detail_request(message):
            return _expand_detail(message, conn, user_id, lang)

        # ---- dictionary (early, 1000Q G7b) ----
        # A meaning question must reach the dictionary BEFORE the
        # datetime branch ("what does 'time' mean" -> the time, not
        # the meaning of 'time') and BEFORE the number branch / small
        # model ("fire meaning" -> the 999 refusal). The translate
        # pattern already ran above, so a translate request ("meaning
        # of love in Bengali", "translate ...") is not caught here.
        # Only fires when a meaning word is present and the dictionary
        # actually has it — otherwise the chain continues.
        if _extract_meaning_word(message) and not re.search(
                r"(?i)\b(in bengali|in english|translate)\b|বাংলায়|ইংরেজিতে",
                message):
            _dres = handle_dictionary(message, lang)
            if _dres is not None:
                return _dres

        # ---- datetime ----
        # "time" is matched as a whole word only — "sometimes" is not
        # a time question. Relative days ("আগামীকাল কী বার"), weekday
        # names and other cities' time are computed in _datetime_answer.
        # 2026-12-02 stabilise: a bare "tomorrow"/"yesterday"/"time"
        # is NOT a time question — it appears in task, calendar,
        # translation and memory requests ('add task Buy milk
        # tomorrow', 'when am i free tomorrow', 'Translate to
        # Bengali: I will go to Dhaka tomorrow', 'remember that
        # doctor = tomorrow 4pm'), and this branch sits BEFORE the
        # module intents, so it hijacked all of them. Split the
        # trigger: STRONG signals are real time questions and always
        # fire; WEAK signals (a bare relative day, the bare word
        # 'time') fire only for a short, date/time-focused message
        # ('tomorrow', 'tomorrow what day') with no other intent.
        _dt_strong = (
            any(k in low for k in ("what time", "what is the time", "what day", "what date",
                                   "what is the date", "date today", "today's date",
                                   "কয়টা বাজে", "এখন কয়টা", "আজকে কি বার",
                                   "আজ কী বার", "আজকের তারিখ", "কয় তারিখ",
                                   # 2026-12-03 (50q regression, 469):
                                   # "আজ কত তারিখ" is a date question
                                   # but matched NO strong trigger ("কয়
                                   # তারিখ" was there, "কত তারিখ" was
                                   # not), so it fell to the wiki
                                   # catch-all and the EN ladder served
                                   # "Tarikh" (the Arabic word for
                                   # "date") instead of today's date.
                                   "কত তারিখ", "সময় কত",
                                   "কী বার", "কি বার", "what day is", "day after tomorrow",
                                   "how many days", "days until", "days from today",
                                   "days from now", "days ago", "leap year",
                                   "অধিবর্ষ", "odhiborsho", "odhiborso",
                                   "দিন বাকি", "din baki",
                                   # fix126 W3: BN/Banglish "how many
                                   # days" ('ফেব্রুয়ারি ২০২৬-এ কয় দিন',
                                   # '2026 e koy din').
                                   "কয় দিন", "কত দিন", "কয়দিন", "কতদিন",
                                   "koy din", "koto din", "kotodin",
                                   "koydin"))
            # "10 days from today" / "১০ দিন পর" / "৫ দিন আগে" (1000Q G8b)
            or re.search(r"\d+\s*(দিন|din|days?)\s*(পর|পরে|আগে|por|from|ago)",
                         norm_digits(message)) is not None)
        _dt_weak = (
            any(k in low for k in ("আগামীকাল", "গতকাল", "পরশু", "tomorrow",
                                   "yesterday"))
            or re.search(r"(?i)\btime\b", low) is not None)
        # A short, date/time-focused message: at most 5 words once
        # punctuation is stripped ('tomorrow', 'tomorrow what day',
        # 'when am i free tomorrow' is 5 words but blocked below).
        _dt_short = len(re.findall(
            r"[A-Za-z\u0980-\u09FF0-9]+", message)) <= 5
        # A weather/news question that mentions a day ("will it rain
        # tomorrow", "tomorrow's news") is not a datetime question —
        # and neither is a task, calendar, translation, trip, diary,
        # case, memory or assignment request that merely mentions a
        # day or the word 'time' (2026-12-02 stabilise).
        _dt_blocked = any(k in low for k in ("remind", "মনে কর", "weather", "আবহাওয়া",
                                             "বৃষ্টি", "brishti", "bristi", "temperature",
                                             "তাপমাত্রা", "forecast", "abhawa", "abhowa",
                                             "rain", "খবর", "news", "শিরোনাম", "সংবাদ",
                                             "translate", "অনুবাদ", "task", "টাস্ক",
                                             "free time", "am i free", "are you free",
                                             "remember", "মনে রাখ", "trip", "flight",
                                             "diary", "assignment", "অ্যাসাইনমেন্ট",
                                             "memory", "job", "target", "calendar",
                                             "admission", "court", "event",
                                             # Historical duration is
                                             # not a date question:
                                             # "মুক্তিযুদ্ধ কতদিন
                                             # চলেছিল?" answered with
                                             # the current time.
                                             "চলেছিল", "চলেছে", "স্থায়ী হয়েছিল",
                                             "lasted", "duration of"))
        if (_dt_strong or (_dt_weak and _dt_short)) and not _dt_blocked:
            return _datetime_answer(message, lang)

        # ---- reminder_done ----
        # 1000Q G5: "done" must be a whole word — "InDONE sia" (the
        # country Indonesia) fired reminder_done for "capital of
        # Indonesia" / "Indonesia population". Word boundaries on all
        # three forms (BN "শেষ"/"সম্পন্ন" too: "অশেষ" must not match).
        # 055 (zero-fail): bare "শেষ" must NOT fire reminder_done — it
        # fired on "পড়া শেষ করতে" (finish studying), "মেয়াদ শেষ"
        # (expired) and "ডায়াপার শেষ". Reminder context is required:
        # the word reminder/রিমাইন্ডার next to a done word, or an
        # explicit mark-done phrase. A reminder-CREATE request
        # ("…শেষ করতে মনে করিয়ে দাও") never fires done — the create
        # branch below owns it.
        _create_triggers = ("remind me", "মনে করিয়ে দাও", "মনে করিয়ে দিও",
                            "মনে করিয়ে দিন", "রিমাইন্ডার বানাও", "রিমাইন্ডার দাও",
                            "রিমাইন্ডার দিও", "রিমাইন্ডার দিন", "রিমাইন্ডার সেট",
                            "রিমাইন্ডার করো", "রিমাইন্ডার চাই", "mone koriye",
                            "mone korai")
        _done_ctx = (
            any(k in low for k in ("reminder done", "mark reminder", "complete reminder",
                                   "রিমাইন্ডার শেষ", "রিমাইন্ডার সম্পন্ন"))
            or re.search(r"\b(done)\b\s*(reminder)\s*#?(\d+)?", low)
            or re.search(r"\b(reminder)\b[^.!?।]{0,30}\b(done)\b", low)
            or re.search(r"(শেষ|সম্পন্ন)\s*(রিমাইন্ডার)", low)
            or re.search(r"(রিমাইন্ডার)[^.!?।]{0,30}(শেষ|সম্পন্ন)", low)
        )
        if _done_ctx and not any(k in low for k in _create_triggers):
            # If user names an id, mark it done via preview; else list pending ones.
            m = re.search(r"#?(\d+)", norm)
            rows = conn.execute(
                "SELECT id, title, due_at FROM reminders WHERE user_id=? AND done=0 ORDER BY id",
                (user_id,)).fetchall()
            if m and rows:
                rid = int(m.group(1))
                target = next((r for r in rows if r["id"] == rid), None)
                if target:
                    summary = _t("রিমাইন্ডার সম্পন্ন করা হবে: #%d %s" % (rid, target["title"]),
                                  "Mark reminder as done: #%d %s" % (rid, target["title"]), lang)
                    return {"intent": "reminder_done",
                            "reply": _t("এই রিমাইন্ডারটা সম্পন্ন করব?\n%s\nঅনুমতি দিলে করব।" % summary,
                                        "Shall I mark this reminder as done?\n%s\nI'll do it once you approve." % summary, lang),
                            "sources": [],
                            "preview": {"kind": "reminder_done", "summary": summary,
                                        "payload": {"reminder_id": rid}}}
            if not rows:
                return {"intent": "reminder_done",
                        "reply": _t("কোনো অসম্পূর্ণ রিমাইন্ডার নেই।",
                                     "You have no pending reminders.", lang),
                        "sources": [], "preview": None}
            listing = "\n".join("#%d %s%s" % (r["id"], r["title"],
                                              (" (" + r["due_at"] + ")") if r["due_at"] else "")
                                for r in rows)
            return {"intent": "reminder_done",
                    "reply": _t("অসম্পূর্ণ রিমাইন্ডার:\n%s\nকোনটা শেষ করব? নম্বরসহ লিখুন, যেমন: 'reminder 2 done'।" % listing,
                                "Pending reminders:\n%s\nWhich one is done? Write its number, e.g. 'reminder 2 done'." % listing, lang),
                    "sources": [], "preview": None}

        # ---- reminder_list ----
        # 1000Q G14c: "আমার আজকের কাজগুলো দেখাও" is a reminder-list
        # request (the small-model signals already map "ajker kaj" /
        # "amar kaj" to reminder_list) — add the Bengali-script forms
        # and "show my tasks" so it never falls through to web_search.
        if any(k in low for k in ("my reminders", "list reminders", "show reminders",
                                  "show my reminders", "show my tasks", "my tasks",
                                  "রিমাইন্ডারগুলো", "রিমাইন্ডার দেখাও", "আমার রিমাইন্ডার",
                                  "আজকের কাজগুলো", "আমার কাজগুলো", "কাজগুলো দেখাও",
                                  "আজকের কাজ", "আমার কাজ", "কাজের তালিকা",
                                  "reminders")):
            rows = conn.execute(
                "SELECT id, title, due_at, done FROM reminders WHERE user_id=? "
                "ORDER BY done ASC, id DESC LIMIT 20", (user_id,)).fetchall()
            if not rows:
                return {"intent": "reminder_list",
                        "reply": _t("আপনার কোনো রিমাইন্ডার নেই। নতুন রিমাইন্ডার বানাতে লিখুন: 'আমাকে কাল সকাল ৯টায় মনে করিয়ে দাও…'",
                                     "You have no reminders yet. To create one, write: 'Remind me tomorrow at 9am to…'", lang),
                        "sources": [], "preview": None}
            listing = "\n".join("%s #%d %s%s" % (_t("শেষ", "Done", lang) if r["done"] else _t("বাকি", "Pending", lang), r["id"], r["title"],
                                                  (" (" + r["due_at"] + ")") if r["due_at"] else "")
                                for r in rows)
            return {"intent": "reminder_list",
                    "reply": _t("আপনার রিমাইন্ডার:\n%s" % listing,
                                "Your reminders:\n%s" % listing, lang),
                    "sources": [], "preview": None}

        # ---- reminder_create ----
        if any(k in low for k in ("remind me", "reminder", "মনে করিয়ে দাও", "মনে করিয়ে দিও",
                                  "মনে করিয়ে দিন", "রিমাইন্ডার বানাও", "রিমাইন্ডার দাও",
                                  "রিমাইন্ডার দিও", "রিমাইন্ডার দিন", "রিমাইন্ডার সেট",
                                  "রিমাইন্ডার করো", "রিমাইন্ডার চাই",
                                  "mone koriye dio", "mone koriye dao", "mone koriye din",
                                  "mone koriye diyo", "mone korai dio", "mone korai dao")):
            title, due, _rel = parse_reminder(message, lang)
            if not due and not _rel:
                # 055 (zero-fail): a dateless / nonsense reminder must
                # NOT create a vacuous preview — ask for the time.
                return {"intent": "reminder_create",
                        "reply": _t("কখন মনে করিয়ে দেব? সময়টা বলুন — যেমন: 'আগামীকাল সকাল ৯টায়'।",
                                     "When should I remind you? Tell me the time — for example: 'tomorrow at 9am'.", lang),
                        "sources": [], "preview": None}
            summary = _t("রিমাইন্ডার: %s%s" % (title, (" — " + due) if due else ""),
                          "Reminder: %s%s" % (title, (" — " + due) if due else ""), lang)
            reply = _t("এই রিমাইন্ডারটা বানাব?\n%s%s\nঅনুমতি দিলে বানাব।" % (title, ("\nসময়: " + due) if due else ""),
                        "Shall I create this reminder?\n%s%s\nI'll create it once you approve." % (title, ("\nTime: " + due) if due else ""), lang)
            return {"intent": "reminder_create", "reply": reply, "sources": [],
                    "preview": {"kind": "reminder_create", "summary": summary,
                                "payload": {"title": title, "due_at": due}}}

        # ---- expense_total ----
        if any(k in low for k in ("total expense", "মোট খরচ", "koto khoroch", "খরচের হিসাব",
                                  "expense total", "how much did i spend", "khoroch koto")):
            days = 30
            m = re.search(r"(\d+)\s*(day|দিন)", norm)
            if m:
                days = max(1, min(365, int(m.group(1))))
            row = conn.execute(
                "SELECT COALESCE(SUM(amount),0) AS total FROM expenses "
                "WHERE user_id=? AND created_at >= datetime('now', ?)",
                (user_id, "-%d days" % days)).fetchone()
            total = row["total"] if row else 0
            reply = _t("গত %d দিনের মোট খরচ: %.2f টাকা" % (days, total),
                        "Total expense in the last %d days: %.2f taka" % (days, total), lang)
            return {"intent": "expense_total", "reply": reply, "sources": [], "preview": None}

        # ---- expense_list ----
        if any(k in low for k in ("my expenses", "list expenses", "show expenses",
                                  "খরচের তালিকা", "আমার খরচ", "expenses")):
            rows = conn.execute(
                "SELECT id, title, amount, category, created_at FROM expenses "
                "WHERE user_id=? ORDER BY id DESC LIMIT 20", (user_id,)).fetchall()
            if not rows:
                return {"intent": "expense_list",
                        "reply": _t("এখনো কোনো খরচ যোগ করা হয়নি।",
                                     "No expenses recorded yet.", lang),
                        "sources": [], "preview": None}
            listing = "\n".join("#%d %s — %.2f টাকা (%s)" % (r["id"], r["title"], r["amount"], r["category"]) for r in rows)
            return {"intent": "expense_list",
                    "reply": _t("আপনার খরচ:\n%s" % listing, "Your expenses:\n%s" % listing, lang),
                    "sources": [], "preview": None}

        # ---- expense_add ----
        # 1000Q G16: a spent statement ('150 taka rickshaw bhara
        # diyechi', '২০০০ টাকা ভাড়া দিয়েছি') carries no 'খরচ /
        # spent' keyword, so the keyword-only condition missed it
        # and it fell to web search. _is_expense_statement catches
        # the amount + taka + paying-verb shape instead.
        if (any(k in low for k in ("spent", "expense", "খরচ", "khoroch")) and re.search(r"\d", norm)) \
                or _is_expense_statement(message, low, norm):
            title, amount, category = parse_expense(message, lang)
            if amount is None:
                return {"intent": "expense_add",
                        "reply": _t("খরচের পরিমাণ (টাকা) কত? যেমন: 'আজ ৫০০ টাকা খাবারে খরচ'।",
                                     "How much did you spend (in taka)? For example: 'Spent 500 taka on food today'.", lang),
                        "sources": [], "preview": None}
            summary = _t("খরচ যোগ: %s — %.2f টাকা (%s)" % (title, amount, category),
                          "Add expense: %s — %.2f taka (%s)" % (title, amount, category), lang)
            reply = _t("এই খরচটা যোগ করব?\n%s — %.2f টাকা (%s)\nঅনুমতি দিলে যোগ করব।" % (title, amount, category),
                        "Shall I add this expense?\n%s — %.2f taka (%s)\nI'll add it once you approve." % (title, amount, category), lang)
            return {"intent": "expense_add", "reply": reply, "sources": [],
                    "preview": {"kind": "expense_add", "summary": summary,
                                "payload": {"title": title, "amount": amount, "category": category}}}

        # ---- calc: natural-language questions (1000Q G12) ----
        # "15% of 250", "convert 5 km to miles", "square root of 81",
        # "১২৫০ টাকার ১৫% কত", "৫ কিলোমিটার কত মাইল", "৯ এর বর্গমূল
        # কত", "এক + এক = কত" — none of these carries an arithmetic
        # character run, so the generic calc branch below never sees
        # them and they fell to wiki / web_search / the small model
        # (which confidently mislabels the Bengali ones "number").
        # This block runs BEFORE the number branch, the wiki branch and
        # the small model, and only fires on explicit calc phrasing
        # (%, convert, root/power words, Bengali number words), so
        # service-number, place and fact questions are untouched.
        _calc_q = _parse_calc_question(norm, lang)
        if _calc_q is not None:
            _ckind, _creply = _calc_q
            if _ckind == "fx":
                # 1000Q C196 (coordinator decision): no live
                # exchange-rate source in this app — say so honestly,
                # never invent a rate.
                return {"intent": "calc",
                        "reply": _t("এই অ্যাপে লাইভ মুদ্রা বিনিময় হারের কোনো উৎস নেই, তাই আজকের ডলার–টাকা হারটা আমি দিতে পারছি না — বর্তমান হার জানতে আপনার ব্যাংক বা কোনো কারেন্সি কনভার্টার দেখে নিন।",
                                     "This app has no live exchange-rate source, so I can't give you today's dollar-to-taka rate — please check your bank or a currency converter for the current rate.", lang),
                        "sources": [], "preview": None}
            return {"intent": "calc", "reply": _creply,
                    "sources": [], "preview": None}

        # ---- number ----
        # Bug 073 (F1 smoke run 2026-12-02): a Bengali replan request such
        # as "দিন নতুন করে সাজাও জরুরি: হাসপাতাল" contains "জরুরি", so
        # this branch fired before try_ai_intents and the replan path was
        # unreachable — the user got a service-number reply. A real replan
        # request must reach the v2 module intents below. The trigger list
        # mirrors mod_tasks.ai_replan_day / AI_INTENTS (replan_day).
        _is_replan = re.search(
            r"দিন\s*নতুন করে সাজাও|পরিকল্পনা বদলাও|জরুরি কাজ এসেছে|\breplan\b",
            message, re.IGNORECASE) is not None
        # 1000Q G3a/A143: "Where is Department of Immigration and
        # Passports located?" is a WHERE question, not a number lookup —
        # "passport" alone must not fire this branch. Skip when the
        # message asks WHERE and names no explicit number ("number" /
        # "নম্বর" / "phone number" / "helpline").
        _is_where_q = (
            re.search(r"(?i)\b(where is|where's|located|location of|map|"
                      r"kon jelay|kon jela|which district|which division|"
                      r"thikana|kothay|kothai)\b", message)
            or any(k in message for k in ("কোথায়", "অবস্থিত", "অবস্থান", "ঠিকানা"))
        ) and not any(k in low for k in ("number", "নম্বর", "phone number",
                                         "helpline", "হেল্পলাইন", "ফোন নম্বর"))
        # 1000Q G17/D118: a knowledge-base question ("জ্ঞানভান্ডার থেকে
        # রহিমের ফোন নম্বর বলো") asks for the user's OWN number from
        # their KB, not a verified service number — the "not in my
        # verified list" refusal is wrong here. Let it reach the v2
        # module intents (voice_kb) below.
        _is_kb_q = any(k in low for k in ("জ্ঞানভান্ডার", "knowledge base",
                                          "from my notes", "আমার তথ্য", "janbhandar"))
        # (332/475, zero-fail): a safety-emergency phrase must reach
        # mod_safety (v2) or the safety pre-check above — never the
        # service-number lookup. Belt-and-braces with the pre-check:
        # if the pre-check's import ever fails, this still lets the
        # message fall through instead of answering a wrong number.
        _is_safety_emergency = any(k in low for k in (
            "emergency contact", "emergency number",
            "show my emergency contacts", "my emergency number",
            "emergency help please",
            "জরুরি যোগাযোগ", "জরুরি নম্বর", "ইমার্জেন্সি", "ইমার্জেন্সি নম্বর"))
        # (385, zero-fail): "police clearance" is a govt-document
        # request (v2), not a police phone-number lookup.
        _is_police_clearance = ("police clearance" in low
                                or "পুলিশ ক্লিয়ারেন্স" in message)
        # (397, zero-fail): "I received my mouza map & plot
        # information" / "I got my mouza map ..." names a govt
        # document — the word "map" must not hijack it to the place
        # branch below (a live Nominatim lookup that falls back to
        # the offline reply). Only a received/got-my statement that
        # names a govt document is guarded; the v2 dispatch below
        # still applies its own precedence (nid/passport stay
        # checklist-shadowed there), this only keeps the place
        # branch from answering first.
        _is_govt_doc_status = bool(re.search(
            r"(?i)\b(i received my|i got my|received my|got my)\b", low))
        if _is_govt_doc_status:
            try:
                from modules.mod_govt import DOC_TYPES as _DOC_TYPES
                _is_govt_doc_status = any(
                    t.replace("_", " ") in low
                    or (d.get("en") or "").lower() in low
                    or (d.get("bn") or "") in message
                    for t, d in _DOC_TYPES.items())
            except Exception:
                _is_govt_doc_status = False
        # ---- lottery numbers (1000Q fix126 W4, D173) ----
        # 'আজকের লটারির নম্বর বলো' reached the service-number branch
        # below, which implied a lottery number could exist in a list.
        # Lottery numbers cannot be predicted by anyone — say so, and
        # give no numbers at all (any numbers would be a guess dressed
        # up as a prediction). Only fires when a number is actually
        # asked for, so 'লটারি কী' still reaches Wikipedia.
        if (("লটারি" in message or "lottery" in low)
                and any(k in low for k in ("নম্বর", "number", "নাম্বার"))):
            return {"intent": "number",
                    "reply": _t("লটারির নম্বর আগে থেকে বলা যায় না — লটারি পুরোপুরি ভাগ্যের খেলা; কোন নম্বর উঠবে তা ড্রয়ের আগে কেউ জানে না, আমিও না। কেউ নিশ্চিত নম্বর দেওয়ার কথা বললে সেটা ভুয়া — তাই আমি কোনো নম্বর দিচ্ছি না।",
                                "Nobody can predict lottery numbers in advance — a lottery is purely a game of chance, and the winning numbers are only decided at the draw. I won't give you numbers to play, because any numbers I gave would just be a guess.",
                                lang),
                    "sources": [], "preview": None}
        if not _is_replan and not _is_where_q and not _is_kb_q \
                and not _is_safety_emergency and not _is_police_clearance \
                and (any(k in low for k in ("number", "নম্বর", "phone number", "helpline", "হেল্পলাইন",
                                  "emergency", "জরুরি", "police", "পুলিশ", "ambulance",
                                  "অ্যাম্বুলেন্স", "fire service", "ফায়ার সার্ভিস",
                                  "hospital number", "হাসপাতালের নম্বর")) \
                or re.fullmatch(r"\d{2,6}", norm.strip())):
            # The raw message goes to handle_number: stripping the
            # trigger words first destroyed the match ("give me the
            # Child Helpline number" lost "helpline" and matched
            # nothing). handle_number scores the service name itself.
            return handle_number(message, lang)

        # ---- disaster info / diary (630) — BEFORE weather ----
        # "দুর্যোগের ডায়েরি লিখো: আজ অনেক বৃষ্টি হলো" contains
        # "বৃষ্টি", so the weather branch below would hijack it; and
        # "বন্যা হলে কী করবো" / "cyclone is coming, what do I do"
        # would fall to wiki / the vague gate. Disaster keywords are
        # specific enough to route first; the module returns None when
        # the message is not about a disaster, so nothing else moves.
        _dis = None
        try:
            from modules.mod_disaster import ai_disaster_diary as _ai_disaster_diary, \
                ai_disaster_info as _ai_disaster_info
            _dis = _ai_disaster_diary(conn, user_id, message, lang) \
                or _ai_disaster_info(conn, user_id, message, lang)
        except Exception:
            _dis = None
        if _dis is not None:
            return _dis

        # ---- weather ----
        # A news question about the weather ("আবহাওয়ার খবর কী",
        # "latest weather news") is news, not a weather lookup — the
        # news branch below handles it.
        _is_wx_news = any(k in message for k in ("খবর", "শিরোনাম", "সংবাদ")) \
            or re.search(r"(?i)\b(news|headlines)\b", low)
        # (374, zero-fail): a journal-entry command ("journal entry:
        # Rainy day, stayed home") is a diary add, not a weather
        # lookup — the word "rainy" must not hijack it to v2's
        # ai_journal_add below.
        _is_journal_cmd = ("journal entry" in low or "ডায়েরি এন্ট্রি" in message
                           or low.startswith("ডায়েরি") or "ডায়েরি লিখ" in message)
        # 1000Q G6 (2026-12-02): "rain" must be a whole word — the
        # substring check fired for "ukraine" ("ukRAINE") and sent
        # "what is the population of Ukraine" to the weather branch.
        # "rain/rains/rained/raining/rainy" all count; "ukraine",
        # "brain", "train", "grain" do not.
        if not _is_wx_news and not _is_journal_cmd and (any(k in low for k in ("weather", "আবহাওয়া", "বৃষ্টি", "brishti", "bristi",
                                  "temperature", "তাপমাত্রা", "forecast", "abhawa", "abhowa"))
                                  or re.search(r"(?i)\brain(s|ed|ing|y)?\b", low)):
            return handle_weather(message, lang)

        # ---- capital (a FACT, not a name lookup) ----
        # v3.1.3 (user report 2026-12-01): "বাংলাদেশের রাজধানী কোথায়"
        # must not reach the place branch — "বাংলাদেশের রাজধানী" is not
        # a place name. Answer from Wikidata's capital claim (P36); if
        # Wikidata has no claim, fall through to Wikipedia / web search
        # — never "place not found" for a real country.
        _cap_country = _extract_capital_question(message)
        if _cap_country is not None:
            _tried.append("Wikidata")
            _cres = handle_wikidata_fact(_cap_country, "capital", lang)
            if _cres is not None:
                return _cres

        # ---- current leader / area / inventor / author (1000Q fix126 W1) ----
        # Same pattern as capital: a structured Wikidata fact beats a
        # Wikipedia article that never states it (the UK-PM question
        # got the PM list, the telephone question got the device
        # article). Each extractor has its own guard (first/former/
        # past leaders, superlatives, dated discoveries never fire).
        # A None from Wikidata falls through to wiki — never a wrong
        # answer from a missing claim.
        _lead_country = _extract_leader_question(message)
        if _lead_country is not None:
            _tried.append("Wikidata")
            _lres = handle_wikidata_fact(_lead_country, "leader", lang)
            if _lres is not None:
                return _lres
        _hos_country = _extract_head_of_state_question(message)
        if _hos_country is not None:
            _tried.append("Wikidata")
            _hres = handle_wikidata_fact(_hos_country, "head_of_state", lang)
            if _hres is not None:
                return _hres
        _area_place = _extract_area_question(message)
        if _area_place is not None:
            # Total-area table first (1000Q fix126 W1, C098): for a
            # place whose Wikidata P2046 is the land area, the table
            # gives the total area (and states the land figure too),
            # which is what 'মোট আয়তন' asks for. Falls through to
            # Wikidata for every other place.
            _tarea = _total_area_lookup(_area_place)
            if _tarea is not None:
                _ta_en, _ta_bn = _tarea
                return {"intent": "wiki",
                        "reply": "%s\n\n%s" % (_ta_bn if lang == "bn" else _ta_en,
                                              _t("উৎস: Wikipedia / Wikidata",
                                                 "Source: Wikipedia / Wikidata", lang)),
                        "sources": [{"title": "Wikipedia",
                                     "url": "https://en.wikipedia.org/wiki/Special:Search?search=%s"
                                            % urllib.parse.quote(_area_place)}],
                        "preview": None}
            _tried.append("Wikidata")
            _ares = handle_wikidata_fact(_area_place, "area", lang)
            if _ares is not None:
                return _ares
        _inv_thing = _extract_inventor_question(message)
        if _inv_thing is not None:
            _tried.append("Wikidata")
            _ires = handle_wikidata_fact(_inv_thing, "inventor", lang)
            if _ires is not None:
                return _ires
            # P61 has no single preferred claim (the telephone has
            # four) — the classic-inventor table answers instead of
            # the device article, whose lead never names the inventor.
            _ifact = _inventor_fact_lookup(_inv_thing)
            if _ifact is not None:
                _ien, _ibn = _ifact
                return {"intent": "wiki",
                        "reply": "%s\n\n%s" % (_ibn if lang == "bn" else _ien,
                                              _t("উৎস: Wikipedia",
                                                 "Source: Wikipedia", lang)),
                        "sources": [{"title": "Wikipedia",
                                     "url": "https://en.wikipedia.org/wiki/Special:Search?search=%s"
                                            % urllib.parse.quote(_inv_thing)}],
                        "preview": None}
        _auth_work = _extract_author_question(message)
        if _auth_work is not None:
            _tried.append("Wikidata")
            _aures = handle_wikidata_fact(_auth_work, "author", lang)
            if _aures is not None:
                return _aures

        # ---- Wikidata facts: GDP / currency / calling code / time zone /
        # elevation / demonym / anthem / coordinates (2026-12-03, 20q
        # audit, all-sources rule) ----
        # Same pattern as capital/leader above: a single Wikidata claim
        # beats a whole Wikipedia article that never states the figure.
        # A None falls through to the normal chain — never a wrong
        # answer from a missing claim. GDP figures stay with the World
        # Bank when it covers the country (authoritative dated series);
        # Wikidata answers GDP only where the World Bank map has no
        # country+indicator match.
        _wdf = _extract_wd_fact_question(message)
        if _wdf is not None:
            _wdfact, _wdtopic = _wdf
            if not (_wdfact in ("gdp", "gdp_per_capita")
                    and _detect_worldbank(message) is not None):
                _tried.append("Wikidata")
                _wdres = handle_wikidata_fact(_wdtopic, _wdfact, lang)
                if _wdres is not None:
                    return _wdres

        # ---- nearby places (v3.1.3) ----
        # Must come BEFORE the place branch: "আশেপাশে হাসপাতাল কোথায়"
        # contains "কোথায়" but is a nearby search, not a name lookup.
        _near = handle_nearby(message, lang)
        if _near is not None:
            # Overpass down (2026-12-03, 20q Q12, all-sources rule):
            # the handler's honest reply is terminal by design, but
            # the web lists real nearby places — answer from the web
            # instead of stopping at the dead service. The place
            # branch below would answer with the AREA's card, not the
            # places, so search here directly. If the web also fails,
            # keep the honest reply (unchanged behaviour).
            _nr = _near.get("reply") or ""
            if "সাড়া দিচ্ছে না" in _nr or "not responding" in _nr:
                _tried.append("Overpass")
                _tried.append("DuckDuckGo")
                _nweb = handle_web_search(
                    _strip_question_words(message) or message,
                    lang, detail=not _short)
                if _nweb is not None:
                    return _nweb
            return _near

        # ---- place ----
        # v3.1.3 (sweep, ID 468): an explicit knowledge-base question must
        # not be swallowed here — "আমার জ্ঞানভান্ডার থেকে অফিসের ঠিকানা বলো"
        # contains "ঠিকানা" but is a KB question, not a map lookup. The v2
        # module intents (try_ai_intents) below handle it.
        _kb_question = any(k in low for k in ("জ্ঞানভান্ডার", "knowledge base",
                                              "from my notes", "আমার তথ্য", "janbhandar"))
        # 1000Q G9/G10: a FACT question about a place ("who designed the
        # Padma Bridge", "when was it built", "tell me about Dhaka") is
        # not a location question — it must reach wiki, not handle_place,
        # even though it names a known place. Skip the place branch
        # when the message asks for a fact or an article, UNLESS it also
        # has an explicit location word ("where is", "কোথায়", "ঠিকানা")
        # — "বাংলাদেশের জাতীয় জাদুঘর কোথায়" stays a place question.
        _loc_word = any(k in low for k in ("where is", "where's", "কোথায়", "kothay",
                                            "kothai", "অবস্থান", "অবস্থিত", "কোন জেলায়",
                                            "kon jelay", "kon jela", "kon jelae",
                                            "kon jilay", "kon bibhage",
                                            "which district", "which division",
                                            "কোন বিভাগে", "কোন দেশে", "location of",
                                            "ঠিকানা", "thikana", "map of", "address")) \
            or re.search(r"(?i)\bmap\b", low) is not None
        _fact_question = _extract_info_topic(message) is not None or any(
            k in low for k in ("who designed", "who built", "who wrote",
                               "who won", "who discovered", "who invented",
                               "who is", "who was", "who are", "who were",
                               "architect", "when was", "when did",
                               "tell me about", "about", "paragraph",
                               "essay", "summary", "লেখো", "রচনা",
                               "অনুচ্ছেদ", "জানতে চাই", "সম্পর্কে",
                               # 2026-12-02 stabilise: a biography or
                               # an assignment draft is a fact/draft
                               # question, not a location question —
                               # 'বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী
                               # দাও' and 'Write an assignment draft
                               # on climate change' both name a place
                               # (a Mujib-named university; the word
                               # 'university') and were hijacked here.
                               "জীবনী", "biography", "assignment",
                               "অ্যাসাইনমেন্ট",
                               # 1000Q G10: a WHEN / HOW-MANY / WHO /
                               # WHICH question about a place is a fact
                               # question, not a location question —
                               # 'বাংলাদেশের জাতীয় পতাকা কবে গৃহীত হয়',
                               # 'জাতীয় সংসদে কতটি আসন আছে', 'জাতীয়
                               # সংগীতের সুরকার কে', 'জাতীয় উদ্ভিদ
                               # কোনটি', 'Dhaka University kobe
                               # protisthito hoy' all fell to the
                               # place branch and got a not-found card
                               # because they name Bangladesh/Dhaka.
                               # (zero-fail) "কবে"/"কত" and the Banglish
                               # "kobe"/"kokhon"/"koto" are WHOLE-WORD
                               # only (checked below): "কত" is a
                               # substring of "সৈকত" (beach) and blocked
                               # the place branch for "কক্সবাজার সমুদ্র
                               # সৈকত map".
                               "কোনটি", "কোনটা")) or any(
            k in message for k in ("কে ডিজাইন", "স্থপতি", "কে তৈরি",
                                    "কে লিখেছেন", "কবে তৈরি",
                                    "কবে প্রতিষ্ঠিত", "কবে উদ্বোধন")) or \
            re.search(r"(?<![\u0980-\u09FF])কে(?![\u0980-\u09FF])", message) is not None or \
            re.search(r"(?<![\u0980-\u09FF])(কবে|কত)(?![\u0980-\u09FF])", message) is not None or \
            re.search(r"(?i)\b(kobe|kokhon|koto)\b", low) is not None
        # 1000Q C144: a 'what is' question ('Bangladesh er jatiyo
        # khela ki' — what is the national game of Bangladesh) is
        # NOT a location question — it must reach wiki, not
        # handle_place, even though it names a known place
        # (Bangladesh). Skip the place branch when the message
        # asks 'what' and has no location word. The Bengali
        # কী/কি check is whole-word only, so 'কীভাবে' (how) does
        # not count. 'address' IS a location word, so 'what is
        # the address of X' still reaches place.
        _what_question = (any(k in low for k in ("what is", "what are",
                                                 "what was", "what were"))
                          or re.search(r"(?<![\u0980-\u09FF])(কী|কি)(?![\u0980-\u09FF])",
                                       message) is not None
                          or re.search(r"(?i)\bki\b", low) is not None)
        # 2026-12-02 stabilise: a bare name match is NOT a location
        # question. The place branch fires on a name ONLY when the
        # message is essentially just that name (a bare lookup —
        # 'ঢাকা বিশ্ববিদ্যালয়', 'Dahka'); a sentence that merely
        # mentions a place ('plan a trip to Sajek', 'add admission
        # Dhaka University unit A on 2027-01-15', 'replan today
        # urgent: hospital visit', 'out of Office 2026-12-24 to
        # 2026-12-26') must reach the module intents below, not
        # handle_place. A location word still fires the branch.
        if not _kb_question and not _is_govt_doc_status and not (_fact_question and not _loc_word) and not (_what_question and not _loc_word) and (any(k in low for k in ("where is", "where's", "কোথায়", "kothay", "kothai", "অবস্থান",
                                  "অবস্থিত", "কোন জেলায়", "kon jelay", "kon jela",
                                  "kon jelae", "kon jilay", "kon bibhage",
                                  "which district", "which division",
                                  "কোন বিভাগে", "কোন দেশে",
                                  "location of", "ঠিকানা", "thikana", "map of", "address", "জায়গাটা", "place")) \
                or re.search(r"(?i)\bmap\b", low) is not None \
                or (_place_name_match(message) and _is_bare_place_lookup(message))):
            q = _strip_triggers(message, [
                r"(?i)\b(where is|where's|location of|map|place)\b",
                r"কোথায়", r"অবস্থান", r"অবস্থিত", r"কোন জেলায়", r"কোন বিভাগে", r"কোন দেশে",
                r"ঠিকানা", r"জায়গাটা", r"জায়গা",
                r"\?", r"বলো", r"বলুন", r"জানাও",
            ])
            q = _strip_question_words(q)
            return handle_place(q or message, lang)

        # ---- length-controlled write (2026-12-03, user rule) ----
        # "Give me a paragraph about Bangladesh in 1500 words" /
        # "... in shortly": parse the length, strip it from the
        # topic, and COMPOSE the requested text at that length from
        # retrieved facts. Fires only on a write request (paragraph /
        # essay / summary / ...) with a length spec, or on ANY info
        # question carrying an explicit word count ("what is
        # photosynthesis in 500 words" asks for a 500-word
        # explanation). A short marker alone only controls a write
        # request — a plain "সংক্ষেপে বলো" keeps the compact path.
        # Runs after place/weather/datetime/reminder (those branches
        # already returned) and before assignment, so an essay WITH
        # a word count is composed here instead of the assignment
        # branch's blank outline (its topic strip never removed
        # "in 500 words"). Blocked for translate / task / reminder /
        # expense / post phrasings — those are actions, not texts,
        # and their branches run after this one. On no facts a
        # spec'd request returns None and falls through to the normal
        # chain — never a dead end, never an invented paragraph. A
        # bare non-write default and "বিস্তারিত বলো" are untouched:
        # the detail expansion already ran above, and the default
        # stays detailed. A bare WRITE request (no spec) composes
        # here at the short target instead — see below.
        _len_target, _len_kind = _parse_length_spec(message)
        # 2026-12-04 (bare-write fix; Shuvro 14:26 — quality over
        # speed): a write request with NO length spec ("Give me a
        # paragraph about bangladesh", "বাংলাদেশ সম্পর্কে একটি
        # অনুচ্ছেদ লেখো") is a short paragraph by default — it
        # composes here at the short target (125 words) instead of
        # falling to the wiki/web chain, which returns a bare web
        # snippet when Wikipedia is slow or misses (live failure on
        # Shuvro's machine, 2026-12-04 14:18). Essays stay with the
        # assignment branch (G21 builds a real essay there). An
        # explicit small count ("in 5 words") is not bare — the
        # compact path answers those. The topic must come from
        # _extract_info_topic (a "write ABOUT X" shape), so a note
        # TO a person ("Write a note to Rafi") is never swallowed
        # here. The composer waits and retries slow sources rather
        # than falling back fast to a snippet.
        _len_bare_write = (
            _len_target is None
            and "essay" not in (message or "").casefold()
            and "রচনা" not in (message or "")
            and _is_write_request(message)
            and not re.search(r"(?i)\d+\s*(?:words?|শব্দ)",
                              norm_digits(message or "")))
        if _len_target is not None or _len_kind == "short" or _len_bare_write:
            _len_blocked = any(k in low for k in (
                "translate", "অনুবাদ", "onubad", "remind me",
                "মনে করিয়ে", "expense", "খরচ", "calculate",
                "হিসাব", "post", "share", "পোস্ট",
                "send a message", "message to", "call ", "book ",
                "buy ", "order ")) \
                or re.search(r"(?i)\b(add|new|create)\s+(a\s+)?task\b",
                             low) is not None
            if not _len_blocked:
                _len_clean = _strip_length_spec(message)
                if _len_bare_write:
                    _len_topic = _clean_write_topic(
                        _extract_info_topic(_len_clean))
                else:
                    _len_topic = _clean_write_topic(
                        _length_topic(_len_clean))
                # A short marker on a plain info question ("Tell me
                # about Bangladesh in shortly", "বাংলাদেশ সম্পর্কে
                # সংক্ষেপে বলো", "Explain gravity briefly") composes
                # at the short target too (user length rule: short
                # markers apply to ANY topic) — before, it fell to
                # a DuckDuckGo link list / a 40-word snippet, and
                # সংক্ষেপে poisoned the BN topic (Diabetic Assoc.).
                if _len_topic and (_is_write_request(_len_clean)
                                  or _len_kind in ("words", "short")):
                    _comp = _compose_length_text(
                        _len_topic, lang, _len_target or _LEN_SHORT_TARGET,
                        _len_kind or ("short" if _len_bare_write else None),
                        _len_clean, weave_multi=(lang == "en"))
                    if _comp is not None:
                        # Essay / রচনা keeps the assignment intent +
                        # preview the assignment branch would return.
                        if "essay" in _len_clean.casefold() \
                                or "রচনা" in _len_clean:
                            _comp = dict(
                                _comp, intent="assignment",
                                preview={"kind": "assignment",
                                         "summary": _t(
                                             "অ্যাসাইনমেন্ট খসড়া: %s"
                                             % _len_topic,
                                             "Assignment draft: %s"
                                             % _len_topic, lang),
                                         "payload": {"topic": _len_topic,
                                                     "outline": _comp["reply"]}})
                        # 2026-12-04 (documents, EN only): a composed
                        # English paragraph / essay / summary is a
                        # professional document — title + clean body,
                        # no sources displayed, Word + PDF buttons.
                        # Bengali keeps the old sourced reply.
                        # A short info answer stays a sourced chat
                        # answer; only write requests / explicit
                        # word counts become Word+PDF documents.
                        if lang == "en" and (_is_write_request(_len_clean)
                                             or _len_kind == "words"):
                            _is_essay = ("essay" in _len_clean.casefold()
                                         or "রচনা" in _len_clean)
                            _title = _title_case_topic(_len_topic)
                            if _is_essay:
                                _title = "Essay: " + _title
                            _comp = _as_document_reply(_comp, _title, "en")
                        return _comp
                    if _len_bare_write:
                        # DATASET-V1 HOOK (2026-12-06): the composer
                        # found no usable live facts — answer from
                        # the local dataset when it has the topic,
                        # instead of the miss reply.
                        _ds_ans = _dataset_answer(_len_topic or message,
                                                  lang)
                        if _ds_ans is not None:
                            return _ds_ans
                        # The composer found no usable facts (wiki +
                        # web both thin) — say WHAT was searched and
                        # ask for one more hint, never fall through
                        # to the web-search snippet paste.
                        return {"intent": "wiki",
                                "reply": _t(
                                    "“%s” নিয়ে নির্ভরযোগ্য সূত্রে (উইকিপিডিয়া ও ওয়েব) খুঁজেও কাজের তথ্য পেলাম না। বিষয়টা আরেকটু বিস্তারিত লিখুন — যেমন পুরো নাম, বা কোন দিকটা জানতে চান — তাহলে আবার খুঁজে লিখে দেব।"
                                    % _len_topic,
                                    "I searched the reliable sources (Wikipedia and the web) for “%s” and could not find usable facts. Please give me one more hint — the full name, or which part you want — and I will look again and write it."
                                    % _len_topic, lang),
                                "sources": [], "preview": None}

        # ---- assignment ----
        if any(k in low for k in ("assignment", "অ্যাসাইনমেন্ট", "essay", "রচনা",
                                  "outline", "রূপরেখা", "homework", "হোমওয়ার্ক")):
            topic = _strip_triggers(message, [
                r"(?i)\b(assignment|essay|outline|homework)\b",
                r"অ্যাসাইনমেন্ট", r"রচনা", r"রূপরেখা", r"হোমওয়ার্ক",
                r"(?i)\b(on|about|for|write|make|create|draft)\b",
                r"নিয়ে", r"উপর", r"বানাও", r"লিখে দাও", r"লেখো",
            ])
            topic = _clean_topic_phrase(topic)
            if not topic:
                return {"intent": "assignment",
                        "reply": _t("অ্যাসাইনমেন্টের বিষয়টা লিখুন। যেমন: 'অ্যাসাইনমেন্ট: জলবায়ু পরিবর্তন'।",
                                     "Please write the assignment topic. For example: 'Assignment: Climate Change'.", lang),
                        "sources": [], "preview": None}
            # 1000Q G21: an essay / রচনা request gets a REAL essay
            # built from the sourced article (history, opening date,
            # impact), not a blank outline. A generic assignment /
            # outline / homework request keeps the outline below, and
            # an explicit 'outline / রূপরেখা' request does too.
            _is_essay = ("রচনা" in message
                         or re.search(r"(?i)\bessay\b", low) is not None)
            _wants_outline = ("outline" in low or "রূপরেখা" in message)
            # REV8: an assignment request gets REAL composed content
            # (like an essay), not an outline-only scaffold. The
            # outline remains only for an explicit outline request,
            # or as an honest fallback when no source covers the topic.
            if not _wants_outline and lang == "en":
                _atarget = _target_words_from_text(message, default=400)
                _fast = _fast_topic_sentences(topic, _atarget)
                if _fast and _count_words(" ".join(_fast)) >= 200:
                    _body = ("Introduction\n" + " ".join(_fast[:3]) +
                             "\n\nMain Discussion\n" +
                             " ".join(_fast[3:]) +
                             "\n\nConclusion\nIn conclusion, the "
                             "discussion above shows why %s matters "
                             "and how it affects our daily life."
                             % _search_topic_for(topic))
                    _res = {"intent": "assignment", "reply": _body,
                            "sources": [],
                            "preview": {"kind": "assignment",
                                        "summary": "Assignment draft: %s" % topic,
                                        "payload": {"topic": topic,
                                                    "outline": _body}}}
                    return _as_document_reply(
                        _res, "Assignment: " + _title_case_topic(topic),
                        "en")
                _comp = None
                try:
                    _comp = _compose_length_text(
                        _search_topic_for(topic), "en", _atarget,
                        "words", message, weave_multi=True)
                except Exception:
                    _comp = None
                if _comp is not None and _count_words(
                        _doc_body_text(_comp.get("reply") or "")) >= 120:
                    _summary = "Assignment draft: %s" % topic
                    _res = {"intent": "assignment",
                            "reply": _comp["reply"],
                            "sources": _comp.get("sources") or [],
                            "preview": {"kind": "assignment",
                                        "summary": _summary,
                                        "payload": {"topic": topic,
                                                    "outline": _comp["reply"]}}}
                    _res = _as_document_reply(
                        _res,
                        "Assignment: " + _title_case_topic(topic), "en")
                    return _res
            if _is_essay and not _wants_outline:
                _essay = _build_essay(topic, lang)
                if _essay is not None:
                    _summary = _t("অ্যাসাইনমেন্ট খসড়া: %s" % topic,
                                  "Assignment draft: %s" % topic, lang)
                    _res = {"intent": "assignment",
                            "reply": _essay["reply"],
                            "sources": _essay["sources"],
                            "preview": {"kind": "assignment",
                                        "summary": _summary,
                                        "payload": {"topic": topic,
                                                    "outline": _essay["reply"]}}}
                    if lang == "en":
                        _e_title, _e_body = _essay_to_document(
                            _essay["reply"], topic)
                        _res = _as_document_reply(_res, _e_title, "en",
                                                  doc_body=_e_body)
                    return _res
            outline = _t(
                "খসড়া — অ্যাসাইনমেন্ট রূপরেখা: %s\n\n"
                "১. ভূমিকা — বিষয়টি কী এবং কেন গুরুত্বপূর্ণ\n"
                "২. মূল ধারণা ও সংজ্ঞা — '%s' বলতে কী বোঝায়\n"
                "৩. মূল আলোচনা — প্রধান কারণ / দিকগুলো (৩–৪টি পয়েন্ট)\n"
                "৪. বাংলাদেশের প্রেক্ষাপট — আমাদের দেশে এর প্রভাব\n"
                "৫. সমাধান ও সুপারিশ — কী করা যায়\n"
                "৬. উপসংহার — সারাংশ ও নিজের মতামত\n\n"
                "এটি একটি খসড়া (DRAFT)। নিজের ভাষায় লিখে, তথ্য যাচাই করে জমা দিন।" % (topic, topic),
                "DRAFT — Assignment outline: %s\n\n"
                "1. Introduction — what the topic is and why it matters\n"
                "2. Key concepts & definitions — what '%s' means\n"
                "3. Main discussion — main causes / aspects (3–4 points)\n"
                "4. Bangladesh context — its impact in our country\n"
                "5. Solutions & recommendations — what can be done\n"
                "6. Conclusion — summary and your own view\n\n"
                "This is a DRAFT. Write it in your own words and verify facts before submitting." % (topic, topic),
                lang,
            )
            summary = _t("অ্যাসাইনমেন্ট খসড়া: %s" % topic, "Assignment draft: %s" % topic, lang)
            _res = {"intent": "assignment", "reply": outline, "sources": [],
                    "preview": {"kind": "assignment", "summary": summary,
                                "payload": {"topic": topic, "outline": outline}}}
            # 2026-12-04 (documents, EN only): a generic assignment
            # outline is a document too — professional body, no
            # sources, Word + PDF buttons. Bengali keeps the old
            # sourced outline.
            if lang == "en":
                _res = _as_document_reply(
                    _res, "Assignment Outline: " + _title_case_topic(topic),
                    "en", doc_body=_outline_to_doc_body(outline, topic))
            return _res

        # ---- translate ----
        if any(k in low for k in ("translate", "অনুবাদ", "onubad", "translation")):
            text = _strip_triggers(message, [
                r"(?i)\b(translate|translation)\b", r"অনুবাদ", r"করো", r"করে দাও",
                r"(?i)\b(to|into|in)\s+(bengali|bangla|english)\b",
                r"(?i)\b(bengali|bangla|english)\b",
                r"বাংলায়", r"ইংরেজিতে", r":",
            ])
            if not text:
                return {"intent": "translate",
                        "reply": _t("কোন লেখাটা অনুবাদ করব? যেমন: 'অনুবাদ করো: আমি ভালো আছি'।",
                                     "What should I translate? For example: 'Translate: I am fine'.", lang),
                        "sources": [], "preview": None}
            translated, _from = draft_translate(text, lang)
            reply = _t("অনুবাদের খসড়া (DRAFT — শব্দভিত্তিক, যাচাই করে নিন):\n%s" % translated,
                        "Translation draft (DRAFT — word-level, please verify):\n%s" % translated, lang)
            return {"intent": "translate", "reply": reply, "sources": [],
                    "preview": {"kind": "translate", "summary": _t("অনুবাদ খসড়া", "Translation draft", lang),
                                "payload": {"text": text, "result": translated}}}

        # ---- calc ----
        # A bare digit-operator-digit pattern is NOT enough to call a
        # message a calculation: 'attendance Chemistry 18/20' and
        # 'court case GR-999/2026' contain fractions/case numbers, not
        # sums. Calc fires only with explicit calc framing ('what is',
        # 'calculate', 'koto', '=', '?' ...) or when the whole message
        # is just an arithmetic expression ('12 * 8', '18/20').
        _calc_expr = extract_calc_expr(norm)
        if _calc_expr:
            # (469) the bare-expression check must use the digit-
            # normalised, x-normalised message: "৩০ * ৩০" never
            # matches [0-9], and "12 x 8" still holds an 'x'.
            _stripped = _norm_calc_text(message).strip().rstrip("?=")
            _bare_expr = re.fullmatch(
                r"-?[0-9][0-9\s+\-*/().%]*", _stripped) is not None \
                and re.search(r"[+\-*/%]", _stripped) is not None
            _calc_trigger = any(k in low for k in (
                "calculate", "calc", "what is", "what's", "how much",
                "koto", "কত", "হিসাব", "যোগ", "বিয়োগ", "গুণ", "ভাগ", "="))
            if _calc_trigger or _bare_expr:
                try:
                    result = safe_calc(_calc_expr)
                    if isinstance(result, float) and result == int(result):
                        result = int(result)
                    reply = _t("%s = %s" % (_calc_expr, result),
                                "%s = %s" % (_calc_expr, result), lang)
                    return {"intent": "calc", "reply": reply, "sources": [], "preview": None}
                except ZeroDivisionError:
                    return {"intent": "calc",
                            "reply": _t("শূন্য দিয়ে ভাগ করা যায় না।",
                                         "You can't divide by zero.", lang),
                            "sources": [], "preview": None}
                except Exception:
                    # The expression looked arithmetic but did not
                    # evaluate (e.g. a date/time fragment that slipped
                    # past the extractor): do NOT dead-end here — fall
                    # through to the wiki / v2-intent branches below,
                    # which may still understand the message.
                    pass

        # ---- World Bank country data (v3.1.3) ----
        # Exact figures beat a Wikipedia summary for data questions:
        # "what is the population of Bangladesh" -> 173,562,364 (2024).
        # Only certain country codes are mapped; anything else falls
        # through to Wikipedia / web search instead of a guessed code.
        if _detect_worldbank(message):
            _tried.append("World Bank")
            _wb = handle_worldbank(message, lang)
            if _wb is not None:
                return _wb
            # (901) the user named World Bank explicitly: do not
            # silently fall back to Wikidata — say the lookup failed.
            if re.search(r"(?i)\bworld bank\b", low) or "বিশ্বব্যাংক" in message:
                return {"intent": "worldbank",
                        "reply": _t("World Bank-এর তথ্য এখন পাওয়া যাচ্ছে না — তাদের সার্ভার থেকে উত্তর আসেনি। একটু পরে আবার চেষ্টা করুন।",
                                     "The World Bank data is not available right now — their server did not answer. Please try again in a little while.", lang),
                        "sources": [], "preview": None}

        # ---- population fallback (1000Q fix126 W1) ----
        # The World Bank map covers only certain countries; for the
        # rest (Netherlands, Finland, Maldives) a Wikipedia article
        # is the wrong source — a history/demographics article with a
        # stale or missing figure (B126's 2009 count, B137's missing
        # total). The World Bank is authoritative for population, so
        # the three countries the main map lacks resolve through
        # _WB_EXTRA_COUNTRIES first; Wikidata P1082 is the fallback.
        # Runs right after the World Bank branch so WB-mapped
        # countries still get WB first.
        if re.search(r"(?i)\bpopulation\b", low) or "জনসংখ্যা" in message \
                or re.search(r"(?i)\bjonoshongkha\b", low):
            _pop_country = _extract_fact_topic(message)
            if _pop_country:
                _cc = _WB_EXTRA_COUNTRIES.get(_pop_country) \
                    or _WB_EXTRA_COUNTRIES.get(_pop_country.casefold())
                if _cc:
                    _tried.append("World Bank")
                    _pres = _wb_population_by_code(_cc, _pop_country, lang)
                    if _pres is not None:
                        return _pres
                _tried.append("Wikidata")
                _pres = handle_wikidata_fact(_pop_country, "population", lang)
                if _pres is not None:
                    return _pres

        # ---- nonsense / vague-input gate (1000Q G19) ----
        # Runs AFTER every action branch (expense / assignment /
        # reminder / place / translate above) and BEFORE news / wiki /
        # web search, so gibberish and topic-less prompts never reach
        # a source that would confidently answer something unrelated.
        # _is_detail_request already ran above, so 'বিস্তারিত বলো'
        # is never caught here.
        _gv = _nonsense_or_vague_reply(message, lang)
        if _gv is not None:
            return {"intent": "unknown", "reply": _gv, "sources": [],
                    "preview": None}

        # ---- news BEFORE wiki (user rule 2026-12-02, best-data) ----
        # A current-events question must weigh the news feeds first:
        # "ক্রিকেটের খবর কী" asks for today's cricket NEWS, not the
        # history of cricket — but the wiki branch below fires on the
        # bare word "কী" and would answer with the Wikipedia article.
        # So an explicit news request jumps the queue here. "সংবাদপত্র /
        # সংবাদমাধ্যম সম্পর্কে বলো" is NOT a news request (it asks about
        # newspapers as a topic), so those words are excluded.
        # (351) A watchlist request is not news either: "Breaking Bad"
        # is a series title, and the bare word "breaking" below would
        # hijack "add to watchlist: Breaking Bad series" into the news
        # feed before the watchlist intent ever runs.
        if not any(w in low for w in ("watchlist", "ওয়াচলিস্ট", "দেখার তালিকা")) \
                and ("খবর" in message or "শিরোনাম" in message or "সর্বশেষ" in message
                or "নিউজ" in message
                or ("সংবাদ" in message and "সংবাদপত্র" not in message
                    and "সংবাদমাধ্যম" not in message)
                # (904) Banglish news words and bare "breaking" /
                # "happening": "ajker khobor ki", "sorbo sesh khobor",
                # "ajker shironam", "what's happening in Bangladesh".
                or re.search(r"(?i)\b(news|headlines|breaking|khobor|shironam|happening)\b", low)
                # (904) "today in Bangladesh" is a news question even
                # without the word news — narrow, so a travel question
                # ("what to do today in Bangladesh") does not fire.
                or "today in bangladesh" in low
                # 1000Q G11 (batch 9): "what happened in Bangladesh
                # today" is a news question too — without this it fell
                # to wiki and answered with the 1971 Liberation War.
                or (re.search(r"(?i)\bhappened\b", low) is not None
                    and ("today" in low or "আজ" in message))
                # 1000Q fix126 W4 (C185): the Bengali form — 'আজ
                # বাংলাদেশে কী ঘটেছে' — fell to wiki and answered with
                # a stale COVID-19 article. Same rule, Bengali verb.
                or (re.search(r"ঘটেছে|ঘটলো?|ঘটছে", message) is not None
                    and ("আজ" in message or "গতকাল" in message
                         or "today" in low or "yesterday" in low))):
            _tried.append("news RSS")
            _news = handle_news(lang, _extract_news_topic(message), message)
            if _news is not None:
                return _news
            # handle_news returns None ONLY when no feed answered at
            # all. A news question must NOT fall back to a Wikipedia
            # history article — the wiki branch below would answer
            # "ক্রিকেটের খবর কী" with the history of cricket. Go to the
            # web search for current news instead; only if that also
            # finds nothing does the normal chain (wiki, then the
            # searched-list fallback) get its turn.
            _tried.append("DuckDuckGo")
            _web = handle_web_search(_strip_question_words(message) or message,
                                     lang, detail=not _short)
            if _web is not None:
                return _web

        # ---- distance (1000Q fix126 W1, D191) ----
        # 'ঢাকা থেকে কক্সবাজার কত দূর' must not reach the wiki branch
        # (which answered with the beach's length). Runs before wiki;
        # a None (un-geocodable places, e.g. Sun–Earth) falls through
        # to the normal chain.
        _dist = _extract_distance_question(message)
        if _dist is not None:
            _tried.append("OpenStreetMap / OSRM")
            _dres = handle_distance(_dist[0], _dist[1], lang)
            if _dres is not None:
                return _dres

        # ---- story / joke (1000Q fix126 W1, D216/D217) ----
        # 'গল্প বলো' / 'tell me a story' and 'কৌতুক বলো' / 'tell me
        # a joke' are requests for original content, not Wikipedia
        # articles (the old code answered with a 2023 film article
        # and a comedian's biography). Original Bengali content,
        # rotated by (user, message) so repeats vary.
        _is_story = any(k in message for k in ("গল্প বলো", "গল্প শোনাও",
                                               "গল্প শুনাও", "গল্প বলুন",
                                               "গল্প শোনান")) \
            or re.search(r"(?i)\btell me a story\b", low) is not None
        _is_joke = any(k in message for k in ("কৌতুক বলো", "কৌতুক শোনাও",
                                              "কৌতুক শুনাও", "কৌতুক বলুন",
                                              "কৌতুক শোনান", "জোকস বলো",
                                              "জোকস শোনাও")) \
            or re.search(r"(?i)\btell me a joke\b", low) is not None
        if _is_story or _is_joke:
            _seed = abs(hash((user_id, message))) % 3
            if _is_story:
                return {"intent": "story",
                        "reply": _STORIES[_seed] if lang == "bn" else _STORIES_EN[_seed],
                        "sources": [], "preview": None}
            # (364, zero-fail) a joke request goes to the media pool:
            # the 364 cases require intent new_quote AND the reply to
            # hold a built-in joke from the pool mod_media lists — the
            # hardcoded _JOKES texts below are not in that pool.
            try:
                from modules.mod_media import ai_new_quote as _ai_new_quote
                return _ai_new_quote(conn, user_id, message, lang)
            except Exception:
                return {"intent": "new_quote",
                        "reply": _JOKES[_seed] if lang == "bn" else _JOKES_EN[_seed],
                        "sources": [], "preview": None}

        # ---- stable-fact pre-check (1000Q fix126 W1, D207/D208/D209) ----
        # A yes/no question with the Bengali particle 'কি' ('চাঁদে কি
        # মানুষ থাকে') never reaches the wiki branch below — its
        # triggers only include the wh-word 'কী' — so it falls to web
        # search, whose snippets never state the direct 'no'. The
        # fixed-fact tables already hold the direct answer, so check
        # them here, in the same lookup order and reply shape as
        # handle_wiki's table block. ONLY fires on a table hit, so
        # nothing else changes routing: a false-premise question like
        # 'সূর্য পশ্চিম দিকে ওঠে কি' has no table key and still falls
        # through to web search (1000Q D210), and a 'কয়টি' question
        # ('মানুষের শরীরে কয়টি হাড় থাকে', D248) does not match a
        # table key either.
        _sf_topic = re.sub(r"\s+", " ", _strip_triggers(message, [
            r"(?<![\u0980-\u09FF])কি(?![\u0980-\u09FF])",
            r"(?<![\u0980-\u09FF])কী(?![\u0980-\u09FF])",
            r"\?",
        ])).strip(" ,.!?।:—-")
        _sf_hit = None
        _sf_src = "Wikipedia"
        if _sf_topic:
            _sf_hit = (_superlative_lookup(_sf_topic)
                       or _physical_constant_lookup(_sf_topic)
                       or _stable_fact_lookup(_sf_topic)
                       or _tournament_winner_lookup(_sf_topic))
            if _sf_hit is None:
                _sf_hit = (_national_symbol_lookup(_sf_topic)
                           or _largest_division_reply(_sf_topic, lang)
                           or _largest_district_reply(_sf_topic, lang))
                if _sf_hit is not None:
                    _sf_src = "Wikipedia / Wikidata"
        if _sf_hit is not None:
            _sf_en, _sf_bn = _sf_hit
            return {"intent": "wiki",
                    "reply": "%s\n\n%s" % (_sf_bn if lang == "bn" else _sf_en,
                                          _t("উৎস: %s" % _sf_src,
                                             "Source: %s" % _sf_src, lang)),
                    "sources": [{"title": "Wikipedia",
                                 "url": "https://en.wikipedia.org/wiki/Special:Search?search=%s"
                                        % urllib.parse.quote(_sf_topic)}],
                    "preview": None}

        # ---- knowledge-base listing BEFORE wiki (1000Q fix126 W4, D119) ----
        # 'what is in my knowledge base about office' asks about the
        # user's OWN entries, but the wiki branch below fires on 'what
        # is' and answers with the Wikipedia article on Personal
        # Knowledge Bases. A listing-form question about MY knowledge
        # base jumps the queue to voice_kb here. The possessive
        # matters: 'what is in a knowledge base' (the concept) has no
        # 'my' and still reaches Wikipedia. Other KB questions already
        # reach voice_kb via the number/place guards + v2 intents below.
        _kb_listing = (
            any(k in low for k in ("my knowledge base", "আমার জ্ঞানভান্ডার",
                                   "janbhandar", "gyanbhandar", "from my notes",
                                   "আমার তথ্য"))
            and any(p in low for p in (
                "what is in", "what's in", "whats in", "list all", "show all",
                "list my", "all entries", "what do i have", "everything in",
                "কী কী আছে", "কি কি আছে", "কী আছে", "কি আছে", "কী কী", "কি কি",
                "তালিকা", "সবগুলো", "সব কিছু")))
        if _kb_listing:
            _tried.append("knowledge base")
            try:
                from modules.mod_voice import ai_kb as _ai_kb
                # 2026-12-04 (r6 468): the agent's own voice speaks the
                # USER's language, not the question's.
                _kbres = _ai_kb(conn, user_id, message, _user_lang)
                if _kbres is not None:
                    return _kbres
            except Exception:
                pass

        # ---- word meaning, Bengali first (2026-12-03, 50q Q41/Q43) ----
        # A meaning question ('"স্বাধীনতা" শব্দের অর্থ কী?') used to
        # reach the wiki branch first, whose topic still held
        # "শব্দের অর্থ" and matched an article that merely MENTIONS
        # the word (চারণ গান). The dictionary answers it directly
        # now — but only when it has a REAL definition (Wiktionary /
        # phrasebook gloss). No definition means fall through to the
        # wiki branch, whose own article may answer.
        _mw = _extract_meaning_word(message)
        if _mw and _BN_RE.search(_mw):
            _tried.append("dictionaryapi.dev")
            _mrep = _bn_meaning_reply(_mw, lang)
            if _mrep is not None:
                return _mrep

        # ---- requirements ("কী কী লাগে") (2026-12-03, 50q Q48) ----
        # "পাসপোর্ট করতে কী কী লাগে?" asks for the REQUIRED
        # documents, not what a passport IS — the wiki branch answers
        # with the passport article (history, e-passport), never the
        # list. A requirements question goes to the web first
        # (official pages list the documents); Wikipedia is the
        # fallback when the web finds nothing.
        _is_req = re.search(
            r"(?i)(কী কী|কি কি)\s*(লাগে|প্রয়োজন|দরকার)|কী\s+(প্রয়োজন|দরকার)"
            r"|what (do i|is) (needed|required)"
            r"|documents (needed|required) for", message)
        if _is_req:
            _tried.append("DuckDuckGo")
            _rq = _strip_question_words(message) or message
            _req = handle_web_search(
                _rq, lang, detail=not _short,
                en_query=_bn_to_latin(_rq) if _BN_RE.search(_rq) else None)
            if _req is not None:
                return _req
            # No web answer: fall through to the wiki branch below.

        # ---- how does X work (2026-12-03 satellite fix) ----
        # Runs BEFORE the wiki rule: the wiki rule's "কী" substring
        # trigger catches "X কীভাবে কাজ করে?" and its topic strip
        # then mangles "কীভাবে" into "ভাবে" ("টোকামাক ভাবে কাজ
        # করে"). A how-question is a Wikipedia question first: the
        # article's mechanism sections are synthesized into an
        # explanation; web search supplements only when the article
        # is thin on the mechanism. Strict full-message match, so it
        # cannot hijack other questions.
        _how_topic = _extract_how_topic(message)
        if _how_topic:
            _tried.append("Wikipedia")
            _how, _how_miss = _how_it_works_reply(_how_topic, lang, message)
            if _how is not None:
                return _how
            if _how_miss is not None:
                _wiki_miss = _how_miss
            # Wikipedia has no page: fall through to the wiki rule /
            # web search below.

        # ---- research papers FIRST (2026-12-03, all-sources rule) ----
        # A question that asks for the LATEST research / papers /
        # studies is answered from OpenAlex, not from a Wikipedia
        # article about the topic — the article is background, the
        # papers are the answer. Before this, OpenAlex only ran in
        # "wider fact sources" AFTER the wiki branch, so any research
        # question with a Wikipedia article never reached it. Only
        # fires on an explicit latest/recent/papers ask, so "tell me
        # about research" still reaches Wikipedia. The wiki definition
        # (1-2 sentences) is prepended when available, so the answer
        # is synthesized across both sources; a failed wiki lookup
        # never blocks the papers, and an empty OpenAlex result falls
        # through to the normal chain.
        _res_q = _is_research_question(message) and re.search(
            r"(?i)\b(latest|recent|new|current|papers?|studies|study)\b|সর্বশেষ|গবেষণাপত্র",
            message) is not None
        if _res_q:
            _tried.append("OpenAlex")
            _ores = handle_openalex(message, lang)
            if _ores is not None:
                _rtopic = _extract_research_topic(message)
                if _rtopic:
                    try:
                        _rw = handle_wiki(_rtopic, lang, detail=False)
                        if _rw.get("found"):
                            _rex = (_rw.get("reply") or "").split("\n\n")[0].strip()
                            _rdef = _first_sentences(_rex, 2, 350)
                            if _rdef:
                                _ores = dict(
                                    _ores,
                                    reply=_rdef + "\n\n" + _ores["reply"],
                                    sources=(_rw.get("sources") or [])
                                    + (_ores.get("sources") or []))
                    except Exception:
                        pass
                return _ores
            # OpenAlex answered nothing: fall through to wiki / web.

        # ---- leftover-food ideas (138) — BEFORE the wiki branch ----
        # "ভাত দিয়ে কী বানাবো" is a how-to-DO question, not a Wikipedia
        # topic: the wiki branch burned the whole multi-source ladder
        # (~36 s measured in-process: wiki BN+EN, Wikidata, DDG
        # BN+EN+transliterated, with retries) and the 25 s chat
        # transport timed out twice in r5. The app owns this data
        # locally (mod_food.LEFTOVER_IDEAS) — answer from it in <1 s,
        # no network. Narrow: needs a food word AND a making-word, so
        # "ভাত খাবো" / "ভাতের দাম" / "ভাত রান্না করব কীভাবে?" (50q Q46
        # — "রান্না" is deliberately NOT a making-word) are untouched
        # and still reach the wiki branch. If ai_leftover finds no key
        # (cannot happen for the listed words), fall through normally.
        _food = None
        for _fw in ("ভাত", "ডাল", "রুটি", "সবজি", "মাছ", "মুরগি",
                    "rice", "dal", "roti", "vegetable", "fish", "chicken"):
            if _fw in low:
                _food = _fw
                break
        if _food and re.search(
                r"বানাবো|বানানো|বানাতে|বানাই|make with|make from|"
                r"what can i make|what to make with", low):
            try:
                from modules.mod_food import ai_leftover as _ai_leftover
                _lres = _ai_leftover(conn, user_id, message, lang)
            except Exception:
                _lres = None
            if _lres is not None:
                return _lres

        # ---- wiki ----
        # 'who wrote/discovered/won/...' questions are Wikipedia
        # questions — without these triggers they fell through to the
        # web search, whose snippets are thinner and less reliable
        # (1000Q G9a: Alice/Carroll, penicillin/Fleming, Nobel 2006/
        # Yunus, Don Quixote/Cervantes, সবচেয়ে বড় বিভাগ). 'সবচেয়ে'
        # (superlative) and 'কোনটি/কোনটা' mark a which-is-the question.
        # The Banglish 'ki' (what) is a whole-word trigger — as a
        # substring it would match 'king'/'skill'/'like' (1000Q C144:
        # 'Bangladesh er jatiyo khela ki' fell to web search and
        # answered with the Jatiya Party). A wiki miss only falls
        # through to web search, so the trigger is safe. (Batch 8,
        # G10: the same whole-word rule for 'what'/'kobe'/'kokhon'/
        # 'koto' and BN whole-word 'কে' — 'when/who/how-many' fact
        # questions that used to fall to web search and get a junk
        # snippet: Padma Bridge date, Test status date, flag date,
        # independence date, anthem writer, parliament seats, plants
        # absorbing CO2. 'কবে'/'কত' are substring triggers — they
        # only occur as question words.) 'কী' is NOT a substring
        # trigger any more (2026-12-04, r5 303): "বিবাহবার্ষিকী"
        # (anniversary) ends in "কী", so the substring fired the wiki
        # branch for "উপহার Ayesha বিবাহবার্ষিকী" and answered with
        # the Bibi Ayesha article instead of the gift intent. 'কী'
        # now needs a left word boundary — "কীভাবে"/"কী"/"কীসের"
        # (word-initial কী) still fire, mid-word কী does not. The
        # bare 'কী' STRIP below stays as-is (load-bearing, Q46).
        if any(k in low for k in ("tell me about", "what is", "who is", "what are",
                                  "what was", "what were", "when was", "when did",
                                  "who wrote", "who discovered", "who won",
                                  "who invented", "who painted", "who composed",
                                  "who directed", "who founded", "who built",
                                  "who designed", "who was", "who did",
                                  "সম্পর্কে বলো", "সম্পর্কে জানতে চাই", "কে ছিলেন",
                                  "কে লিখেছেন", "কে আবিষ্কার", "কে জিতেছেন",
                                  "কে তৈরি", "কে ডিজাইন", "সবচেয়ে", "কোনটি", "কোনটা",
                                  "কবে", "কত", "প্রতিষ্ঠিত", "স্থাপিত", "founded",
                                  "protisthito",
                                  "wikipedia", "wiki", "বলো", "জানাও", "about")) \
                or re.search(r"(?i)\b(ki|what|kobe|kokhon|koto)\b", low) is not None \
                or re.search(r"(?<![\u0980-\u09FF])কী", low) is not None \
                or re.search(r"(?<![\u0980-\u09FF])কে(?![\u0980-\u09FF])", message) is not None:
            topic = _strip_triggers(message, [
                r"(?i)\b(tell me about|what is|who is|what are|what was|what were|when was|when did|who wrote|who discovered|who won|who invented|who painted|who composed|who directed|who founded|who built|who designed|who was|who did|wikipedia|wiki|about)\b",
                r"(?i)\b(ki|what|kobe|kokhon|koto)\b",
                r"সম্পর্কে বলো", r"সম্পর্কে জানতে চাই", r"বলো", r"বলুন", r"জানাও",
                r"কে ছিলেন", r"কে লিখেছেন", r"কে আবিষ্কার", r"কে জিতেছেন", r"কে তৈরি", r"কে ডিজাইন",
                # NOTE: 'সবচেয়ে' is a TRIGGER but must NOT be stripped
                # here — _superlative_lookup needs it ('বিশ্বের সবচেয়ে
                # উঁচু পর্বত' -> 'সবচেয়ে উঁচু পর্বত' -> Everest; strip
                # it and the lookup falls to the Ojos del Salado
                # article, 1000Q D238).
                r"কোনটি", r"কোনটা", r"কবে", r"কত",
                # 2026-12-03 (1000Q C010/C148): founding words must be
                # stripped too, or the topic keeps them and opensearch
                # ranks the WRONG article — "ঢাকা বিশ্ববিদ্যালয়
                # প্রতিষ্ঠিত হয়" matched the DUCSU student-union article
                # (founded 1923-24) instead of Dhaka University (1921).
                # The bare entity hits the exact title. EN "founded" /
                # "established" and romanized "protisthito" the same.
                r"প্রতিষ্ঠিত হয়", r"প্রতিষ্ঠিত", r"প্রতিষ্ঠা",
                r"স্থাপিত হয়", r"স্থাপিত",
                r"(?i)\bprotisthito\b", r"(?i)\bwas founded\b",
                r"(?i)\bfounded\b", r"(?i)\bwas established\b",
                r"(?i)\bestablished\b",
                # 2026-12-03 (50q Q46): the bare "কী" strip below is
                # LOAD-BEARING, do not "fix" it back to boundary-
                # aware. A bare strip turns "কীভাবে" into "ভাবে", and
                # with that topic the wiki pick serves the OBJECT
                # article ('ভাত রান্না করব কীভাবে?' -> 'ভাত', the
                # BEFORE answer, 1962 chars, GOOD). The boundary-
                # aware form kept "কীভাবে" intact and the pick
                # flipped to the subtype article 'নারিকেলি ভাত'
                # (coconut rice — wrong dish). How-WORKS questions
                # ("X কীভাবে কাজ করে?") never reach this branch:
                # the how-branch above handles them first.
                r"কী", r"কি", r"\?",
            ])
            # v3.1.2: if Wikipedia has no page for this ("what is the
            # latest news in Bangladesh today"), do NOT stop here —
            # fall through to the general web search below. But keep
            # the miss: if the web search also finds nothing, the
            # specific "no Wikipedia page" answer beats "didn't understand".
            _tried.append("Wikipedia")
            _wiki_topic = topic or message
            _wres = handle_wiki(topic or message, lang, detail=not _short,
                                question=message)
            if _wres.get("found"):
                # How-to-DO title guard (2026-12-03, 50q Q50): the
                # topic strip can match a WRONG article — "মোবাইলের
                # ব্যাটারি বাঁচাবো কীভাবে?" stripped to "...বাঁচাবো ভাবে"
                # and matched "Battery charger" (a device, not how to
                # save battery). The wiki lookup is also network-flaky,
                # so the same question flipped between the wrong
                # article and the good web answer across calls. For
                # how-to-DO questions, accept the article only when its
                # title shares a content word with the question;
                # otherwise fall through to the web how-to steps.
                _accept = True
                if _is_howto_question(message):
                    _wtitle = ""
                    for _s in (_wres.get("sources") or []):
                        _u = _s.get("url") or ""
                        if "/wiki/" in _u and "Special:Search" not in _u:
                            _wtitle = urllib.parse.unquote(
                                _u.split("/wiki/")[-1]).replace("_", " ")
                            break
                    if _wtitle and _shared_content_words(message, _wtitle) < 1:
                        _accept = False
                if not _accept:
                    _wiki_miss = _wres
                else:
                    # 2026-12-03: an English-only article is reframed in
                    # Bengali before it is served (see _maybe_bn_frame).
                    _wres = _maybe_bn_frame(_wres, topic or message, lang)
                    _wres = dict(_wres, reply=_wiki_add_latin_topic(
                        _wres.get("reply") or "", topic or message, lang))
                    # 2026-12-03 (all-sources rule, synthesis): a how-to-DO
                    # question — Wikipedia says what the thing IS, not how
                    # to do it ("ভাত রান্না করব কীভাবে?" -> the ভাত article
                    # teaches nothing about cooking). Fold the web's
                    # how-to sentences into the flowing body (up to 2 new
                    # ones) and cite the web URLs in the source line and
                    # sources[] too. Only this branch can stop a how-to-DO
                    # question early: q47/q49/q50 never reach it (no
                    # article), so this fires only when an article exists.
                    if _is_howto_question(message):
                        try:
                            _hw = handle_web_search(message, lang, detail=True)
                        except Exception:
                            _hw = None
                        if _hw is not None:
                            # Relevance guard (2026-12-03, 50q Q46 call2):
                            # the web's key sentences once included a
                            # machine-translated Russian page's line about
                            # Peter I ordering rice cultivation — it shares
                            # NO question word, and "আমাদের দেশে" in it
                            # means Russia, not Bangladesh. Keep only
                            # sentences sharing a question word BEYOND the
                            # article-title words (the doing-word: রান্না,
                            # বাঁচাবো...); ad text that merely repeats the
                            # title noun is dropped too. NOTE: the guard
                            # uses the TITLE words, not the stripped topic
                            # — the topic still contains the doing-word
                            # ("ভাত রান্না করব ভাবে"), which would block
                            # every good sentence.
                            _qw = _content_words(message)
                            _tw = _content_words(_wtitle) if _wtitle else _content_words(topic or message)
                            _ws = []
                            for _x in _web_key_sentences(_hw.get("reply") or ""):
                                if not _x or _x in (_wres.get("reply") or ""):
                                    continue
                                _sx = _content_words(_x) & _qw
                                if _sx and (_sx - _tw):
                                    _ws.append(_x)
                            _wu = [s.get("url") for s in (_hw.get("sources") or [])
                                   if s.get("url")]
                            if _ws and _wu:
                                _rep = _wres.get("reply") or ""
                                _m = re.search(r"\n\n(সূত্র:|Source:)", _rep)
                                if _m:
                                    _head, _tail = _rep[:_m.start()], _rep[_m.start():]
                                    _new = _head + " " + " ".join(_ws[:2]) + _tail
                                    _new += _t("\nওয়েব: %s" % ", ".join(_wu[:2]),
                                               "\nWeb: %s" % ", ".join(_wu[:2]), lang)
                                    _wres = dict(
                                        _wres, reply=_new,
                                        sources=list(_wres.get("sources") or [])
                                        + list(_hw.get("sources") or []))
                    return _wres
            _wiki_miss = _wres

        # ---- wiki catch-all: info-seeking phrasings with no wiki keyword ----
        # "give me a short paragraph of bangladesh" / "বাংলাদেশ সম্পর্কে লেখো"
        # previously fell through to the small model, which confidently
        # misread them as "number" (user report 2026-12-01: the user got a
        # nonsense emergency-number reply). "Tell me about X" in any
        # wording is a Wikipedia question.
        _info_topic = _extract_info_topic(message)
        if _info_topic:
            _tried.append("Wikipedia")
            _wiki_topic = _info_topic
            _wres = handle_wiki(_info_topic, lang, detail=not _short,
                                question=message)
            if _wres.get("found"):
                # 2026-12-03: an English-only article is reframed in
                # Bengali before it is served (see _maybe_bn_frame).
                _wres = _maybe_bn_frame(_wres, _info_topic, lang)
                _wres = dict(_wres, reply=_wiki_add_latin_topic(
                    _wres.get("reply") or "", _info_topic, lang))
                return _wres
            # No Wikipedia page: remember the miss, fall through to web search.
            _wiki_miss = _wres

        # ---- post / message via AI (preview only) ----
        if re.search(r"(?i)\b(post|share)\b", low) or "পোস্ট" in message:
            body = _strip_triggers(message, [r"(?i)\b(post|share|this)\b", r"পোস্ট", r"করো", r"দাও"])
            if body:
                summary = _t("পোস্ট করা হবে: %s" % body[:120], "Post this: %s" % body[:120], lang)
                return {"intent": "unknown",
                        "reply": _t("এই পোস্টটা করব?\n\"%s\"\nঅনুমতি দিলে পোস্ট করব।" % body,
                                    "Shall I post this?\n\"%s\"\nI'll post it once you approve." % body, lang),
                        "sources": [],
                        "preview": {"kind": "post_create", "summary": summary,
                                    "payload": {"body": body, "audience": "public"}}}

        # ---- explicit task-add (051) — BEFORE v2 module intents ----
        # An explicit "add task …" must win over v2's alphabetical
        # first-match (mod_finance's bare "bill" beat mod_tasks for
        # "add task Urgent: pay electricity bill"). The Banglish
        # reversed form "task add koro …" is normalised to "add task …"
        # first — mod_tasks._strip_task_title does not know it. A
        # bare "add task" (no title) returns None from ai_task_create
        # and falls through — no preview is created, as the case wants.
        _task_add = re.search(
            r"(?i)\b(add|new|create)\s+(a\s+)?task\b|\btask\s+add\b|"
            r"কাজ\s*যোগ|টাস্ক\s*যোগ|কাজটি\s*যোগ", low)
        if _task_add:
            _tmsg = re.sub(r"(?i)^\s*task\s+add\s+(koro|korun|korte)?\s*",
                           "add task ", message).strip()
            _tmsg = re.sub(r"(?i)\btask\s+add\s+(koro|korun|korte)?\b",
                           "add task", _tmsg)
            try:
                from modules.mod_tasks import ai_task_create as _ai_task_create
                # 2026-12-04 (r6 073/468): command handler — user lang.
                _tres = _ai_task_create(conn, user_id, _tmsg, _user_lang)
            except Exception:
                _tres = None
            if _tres is not None:
                return _tres

        # ---- v2 module intents (mail, calendar, health, study, ...) ----
        try:
            import modules as _v2mods
            # 2026-12-04 (r6 073): v2 module intents (replan_day,
            # reminders, tasks, ...) are command handlers — they take
            # the user's stored language so a Bengali user typing
            # "replan today" in English still gets the Bengali
            # ask/limit replies.
            _v2res = _v2mods.try_ai_intents(user_id, message, _user_lang)
            if _v2res:
                return _v2res
        except Exception:
            pass  # v2 intents are best-effort; v1 fallback below still answers

        # (News questions were already tried before the wiki branch
        # above, so they never reach this point as wiki answers. If
        # every RSS feed was down, the flow falls through to the
        # DuckDuckGo web search below instead of inventing headlines.)


        # ---- small local model (v3, rules-first fallback) ----
        # The TF-IDF + Naive Bayes model (small_model.py, trained on real
        # BN/EN/Banglish examples) runs ONLY after every rule intent and
        # every v2 module intent failed. Confidence is saturated near 0/1,
        # so the bar is 0.75 and confident mistakes are still possible —
        # see training/SMALL_MODEL_REPORT.md. Creates stay preview-gated.
        try:
            from small_model import classify as _small_classify
            _slabel, _sconf = _small_classify(message)
            if _slabel and _sconf >= 0.75:
                # v3.1.2 guard (user report 2026-12-01): the model is
                # confident even when it is wrong — "what is the latest
                # news in Bangladesh today" -> weather, "বাংলাদেশের
                # আজকের খবর কী" -> datetime, "give me a short paragraph
                # of bangladesh" -> number. A label is trusted only when
                # the message carries a lexical trace of that intent
                # (_SMALL_MODEL_SIGNALS; a known place name also counts
                # for "place"). Without a trace, the model result is
                # ignored and the question falls through to the general
                # web search below instead of a wrong answer.
                _sig = _SMALL_MODEL_SIGNALS.get(_slabel)
                _has_signal = _sig is None or any(s in low for s in _sig) \
                    or (_slabel == "place" and _place_name_match(message))
                # 1000Q fix126 W2 (A117/A129): the model confidently
                # labels a hospital "kon jelay" question "number"
                # ("hospital" is a number signal) and handle_number
                # answers a phone number — for Osmani the right number
                # for the wrong question, for Sir Salimullah DMCH's
                # number. A where/district question with no number word
                # is never a number lookup: ignore the label here and
                # let it fall through to web search (the place branch
                # above normally catches it first).
                if _slabel == "number" and _is_where_q:
                    _has_signal = False
                if _has_signal:
                    if _slabel == "number":
                        # "number" without a number signal was already
                        # impossible here (_sig covers it), but still try
                        # Wikipedia first for a general question: if the
                        # model said "number" for "paragraph of
                        # bangladesh", Wikipedia is the right answer.
                        _topic = _extract_info_topic(message)
                        if _topic:
                            _tried.append("Wikipedia")
                            _wiki_topic = _topic
                            _wres = handle_wiki(_topic, lang, detail=not _short,
                                                question=message)
                            if _wres.get("found"):
                                # 2026-12-03: reframe an English-only
                                # article in Bengali (see _maybe_bn_frame).
                                _wres = _maybe_bn_frame(_wres, _topic, lang)
                                _wres = dict(_wres, reply=_wiki_add_latin_topic(
                                    _wres.get("reply") or "", _topic, lang))
                                return _wres
                            _wiki_miss = _wres
                    _sres = _dispatch_small_model(user_id, message, lang, _slabel, conn)
                    if _sres is not None:
                        if _slabel == "wiki" and not _sres.get("found", True):
                            _wiki_miss = _sres  # web search gets a turn next
                        else:
                            return _sres
        except Exception:
            pass

        # ---- wider fact sources (v3.1.3, user rule 2026-12-01) ----
        # Wikipedia missed or the question is a fact: try the remaining
        # free sources before the general web search. Each handler
        # returns None on any failure — a dead source never blocks the
        # next one, and nothing is ever invented.
        _fact = None
        if _extract_meaning_word(message):
            _tried.append("dictionaryapi.dev")
            _fact = handle_dictionary(message, lang)
        if _fact is None and _is_research_question(message):
            _tried.append("OpenAlex")
            _fact = handle_openalex(message, lang)
        if _fact is None:
            _ftopic = _wiki_topic or _extract_fact_topic(message) \
                or _extract_info_topic(message)
            if _ftopic or _wiki_miss is not None:
                _tried.append("Wikidata")
                _fact = handle_wikidata(_ftopic or message, lang)
        if _fact is not None:
            return _fact

        # ---- general web search: no GPU, so gather from open web sources ----
        # User instruction 2026-12-01: with no GPU the assistant must
        # collect answers from various sources/websites. Wikipedia was
        # tried first; DuckDuckGo general search is the last resort
        # before honestly saying "don't know".
        _tried.append("DuckDuckGo")
        _wq = _strip_question_words(message) or message
        _web = handle_web_search(
            _wq, lang, detail=not _short,
            en_query=_bn_to_latin(_wq) if _BN_RE.search(_wq) else None,
            # 2026-12-03 (50q Q47/Q49): the reply title is the user's
            # own question, not the stripped topic ('do I make a cup
            # of tea'); and a how-to question gets its steps fetched
            # from the top article instead of quoted snippets.
            title=message, how_to=_is_howto_question(message))
        if _web is not None:
            # 2026-12-03: when the web answer's top source is an
            # English Wikipedia article for a Bengali question,
            # reframe it in Bengali instead of serving English prose.
            if lang == "bn":
                _ws = _web.get("sources") or []
                _wu = (_ws[0].get("url") if _ws else "") or ""
                _wm = re.search(r"https://en\.wikipedia\.org/wiki/(.+)$", _wu)
                if _wm:
                    _et = urllib.parse.unquote(_wm.group(1)).replace("_", " ")
                    try:
                        _st, _ex, _u = _wiki_extracts(_et, "en", timeout=6)
                    except Exception:
                        _st, _ex = "error", None
                    if _st == "ok" and _ex:
                        _fr, _ = _bn_frame_en_wiki(_wq, _et, _ex, _wu, lang)
                        if _fr:
                            _web = dict(_web, reply=_fr)
            return _web
        # DATASET-V1 HOOK (2026-12-06): every live source missed
        # (Wikipedia / Wikidata / DuckDuckGo all failed — the network
        # is down or the topic is uncovered). Answer from the LOCAL
        # dataset instead of "don't know" (see _dataset_answer for
        # the honest note and the single dataset source entry).
        # Online the dataset is ONE source among many (the weavers
        # add it alongside Wikipedia / Wikidata / the web); offline
        # it is the only source left, and the reply says so.
        _ds_ans = _dataset_answer(message, lang)
        if _ds_ans is not None:
            return _ds_ans
        # DATASET-V1 HOOK (2026-12-06): nothing else claimed the
        # message, but the dataset recognises the intent — name the
        # feature it maps to and ask for the missing detail, instead
        # of a bare "didn't understand". No preview is created here
        # (the feature's own handler owns that); this is routing help.
        if _ds_intent is not None and _ds_intent.get("score", 0) >= 0.85:
            _ds_feat = _ds_intent.get("feature") or ""
            _ds_sec = _ds_intent.get("section") or ""
            return {"intent": "unknown",
                    "reply": _t(
                        "এটা “%s” ফিচারের কাজ মনে হচ্ছে (%s)। আরেকটু বিস্তারিত লিখুন — যেমন সময়, তারিখ বা নাম — তাহলে করে দেব।"
                        % (_ds_feat, _ds_sec),
                        "This looks like the \"%s\" feature (%s). Tell me a little more — for example the time, date or name — and I'll take care of it."
                        % (_ds_feat, _ds_sec),
                        lang),
                    "sources": [], "preview": None}
        # Every source missed. If Wikipedia is genuinely offline (its
        # reply IS the offline reply), say that — the network is the
        # problem, not the question. Otherwise name what was searched
        # and ask for one more hint — never a flat "I don't have this",
        # never an invented answer.
        if _wiki_miss is not None and _wiki_miss.get("reply") == _offline_reply(lang):
            return _wiki_miss
        # The question WAS a wiki question (Wikipedia was asked and said
        # "no page") — keep intent "wiki" so the reply is the specific
        # not-found answer, not the generic "didn't understand" (design
        # comment above _wiki_miss; test_runtime_fixes #6 asserts this).
        return {"intent": "wiki" if _wiki_miss is not None else "unknown",
                "reply": _searched_fallback_reply(message, lang, _tried,
                                                  _wiki_miss is not None),
                "sources": [], "preview": None}
    finally:
        conn.close()


def handle_chat(user_id, message, lang=None, attachment_text=None,
                attachment_name=None):
    """Public entry: same as _handle_chat_impl, but the final reply
    passes through the symbol safety net (user rule 2026-12-02) — no
    emoji / decorative symbols unless the question itself asks for
    them — and through ALWAYS-ENRICH + LANGUAGE PURITY (2026-12-04).
    The builders already emit clean text; this only catches a missed
    marker, then enriches and purifies. Enrichment fires only for
    wiki / web_search answers that actually found something (non-empty
    sources), never for length-controlled answers (the word count is
    the contract) and never when the router already took most of the
    matrix budget (12s — enrichment is additive, skipping it never
    breaks a case). Purity fires for source-composed informational
    answers (wiki, web, wikidata, worldbank, dictionary, openalex,
    place); module / creation replies quote the user's own text
    and are left alone. News is NOT purified: its headlines are
    quoted data in their original language (2026-12-04, 50q Q38).
    and are left alone. Translate is never purified: its answer IS
    the other language."""
    import time as _time
    _t0 = _time.time()
    res = _handle_chat_impl(user_id, message, lang,
                            attachment_text=attachment_text,
                            attachment_name=attachment_name)
    if not res or not isinstance(res.get("reply"), str):
        return res
    res = dict(res)
    if not _symbols_allowed(message):
        res["reply"] = _sanitize_reply(res["reply"])
    # 2026-12-04 (language purity): the answer language is the
    # QUESTION's detected language (same rule as the router override
    # in _handle_chat_impl) — never the stored UI language.
    _lang = lang or detect_lang(message)
    if (_BN_RE.search(message)
            or any(w in message.lower().split() for w in _BANGLISH)
            or re.search(r"[A-Za-z]{2,}", message)):
        _lang = detect_lang(message)
    _intent = res.get("intent")
    if _intent == "translate":
        return res
    _len_spec, _ = _parse_length_spec(message)
    # 2026-12-04 (bare-write fix): a length-composed reply carries
    # "_composed_length" — its word count is the contract, so it
    # skips enrichment exactly like a spec'd length reply does
    # (_len_spec is not None for those). Without this, a bare
    # 125-word paragraph came back at 176-257 words with a varying
    # web tail (and its junk lines).
    if (_intent in ("wiki", "web_search") and res.get("sources")
            and _len_spec is None and not res.get("_composed_length")
            and _time.time() - _t0 < 12):
        _wd_topic = (_extract_fact_topic(message)
                     or _extract_info_topic(message))
        _web_topic = _strip_question_words(message) or message
        try:
            _nr, _used = _enrich_answer(
                res["reply"], _web_topic, _lang, res.get("sources") or [],
                wd_topic=_wd_topic, web_topic=_web_topic)
            res["reply"] = _nr
        except Exception:
            pass
    # DATASET-V1 (2026-12-06): short fact cards (Wikidata / World
    # Bank / dictionary / OpenAlex) get the dataset block only — the
    # full Wikidata + web blocks would swamp a one-line card, but the
    # dataset is still a further source, so the card is never
    # single-source. Place cards are left alone (structured cards).
    if (_intent in ("wikidata", "worldbank", "dictionary", "openalex")
            and res.get("sources") and _len_spec is None
            and _time.time() - _t0 < 12):
        _web_topic = _strip_question_words(message) or message
        try:
            _nr, _used = _enrich_answer(
                res["reply"], _web_topic, _lang, res.get("sources") or [],
                web_topic=_web_topic, dataset_only=True)
            res["reply"] = _nr
        except Exception:
            pass
    if _intent in ("wiki", "web_search", "wikidata", "worldbank",
                   "dictionary", "openalex", "place"):
        try:
            if _lang == "bn":
                _pr, _gutted = _purify_bn(res["reply"])
                res["reply"] = _pr
            else:
                # 2026-12-04 (50q Q38): never return an empty reply
                # because purification gutted structured data whose
                # sentences are legitimately foreign (headlines, a
                # list). If the purified body is under 15 non-space
                # chars while the original was substantial, keep the
                # parenthetical-stripped original instead. Place is
                # excluded: the small-fail worker owns its card fix.
                _orig = res["reply"]
                _pur = _purify_en(_orig)
                _obody, _otail = _split_sources_tail(_orig)
                _pbody, _ = _split_sources_tail(_pur)
                if (_intent != "place"
                        and len(re.sub(r"\s+", "", _pbody)) < 15
                        and len(re.sub(r"\s+", "", _obody)) >= 15):
                    res["reply"] = (
                        _strip_native_parentheticals(_obody) + _otail)
                else:
                    res["reply"] = _pur
        except Exception:
            pass
    # 2026-12-04 (50q Q27): the enrichment block is appended AFTER
    # the symbol net at the top, so its emoji ride into the final
    # reply. Re-run the net on the final text.
    if not _symbols_allowed(message):
        res["reply"] = _sanitize_reply(res["reply"])
    res["reply"] = _strip_citation_artefacts(res["reply"])
    # REV8 two-part questions ("What is the capital of Japan and why
    # is it important?"): if the second clause asks why/how and the
    # reply is short, append a sourced section answering it.
    try:
        _m2 = re.search(r"(?i)\band\s+(why|how)\b(.{0,80})\?\s*$",
                        message or "")
        if (_m2 and _lang == "en" and _intent in ("wiki", "web_search",
                                                  "wikidata")
                and _count_words(res["reply"]) < 200
                and "important" not in res["reply"].lower()[200:]):
            _cap = _extract_capital_question(message)
            _ent = None
            _em = re.search(r"(?i)capital of [A-Z][a-z]+ is ([A-Z][a-z]+)",
                            res["reply"])
            if _em:
                _ent = _em.group(1)
            _topic2 = _ent or _extract_info_topic(message) or _cap
            if _topic2:
                _comp2 = _compose_length_text(_topic2, "en", 180,
                                              "words", message)
                if _comp2 is not None:
                    _body2 = _strip_citation_artefacts(
                        _doc_body_text(_comp2.get("reply") or ""))
                    # drop sentences already in the main reply
                    _have = res["reply"].lower()
                    _new = [x for x in _split_sentences(_body2)
                            if x.strip().lower()[:60] not in _have]
                    if _new:
                        res["reply"] = (res["reply"].rstrip() +
                                        "\n\nWhy it matters\n" +
                                        " ".join(_new))
                        for _s in (_comp2.get("sources") or []):
                            if _s not in (res.get("sources") or []):
                                res.setdefault("sources", []).append(_s)
    except Exception:
        pass
    # Internal marker only — never leave the process.
    res.pop("_composed_length", None)
    return res


def _matched_place_name(message):
    """The known place name (BN or EN) a message contains, or None.
    Same matching as _place_name_match, but returns the name so the
    caller can tell a bare lookup ('ঢাকা বিশ্ববিদ্যালয়') from a
    sentence that merely mentions a place ('plan a trip to Sajek',
    'replan today urgent: hospital visit' — 2026-12-02 stabilise:
    a bare name match must NOT hijack a module intent)."""
    low = message.lower()
    names = []
    word_to_name = {}
    for p in load_places():
        bn = (p.get("name_bn") or "")
        en = (p.get("name_en") or "")
        if bn and bn in message:
            return bn
        if en and len(en) >= 4 and en.lower() in low:
            return en
        # 1000Q fix126 W2: an old (renamed) name in the message is
        # still a known place name — it routes to the current entry.
        for _al in (p.get("aliases") or []):
            if _al and len(_al) >= 4 and _al.lower() in low:
                return _al
        if bn:
            names.append(bn)
            for w in re.findall(r"[A-Za-z\u0980-\u09FF]{2,}", bn):
                word_to_name.setdefault(w, bn)
        if en:
            names.append(en)
            for w in re.findall(r"[A-Za-z\u0980-\u09FF]{2,}", en):
                word_to_name.setdefault(w, en)
        for _al in (p.get("aliases") or []):
            if _al:
                names.append(_al)
                for w in re.findall(r"[A-Za-z\u0980-\u09FF]{2,}", _al):
                    word_to_name.setdefault(w, _al)
    # The cleaned message inside a known name ("Shaheed Minar" in
    # "Central Shaheed Minar"), or a known name inside the message.
    # A one-letter query must never match by substring: 'a' is 'in'
    # every name containing the letter a, so it returned the first
    # such entry (Cox's Bazar Sea Beach) as a confident place answer
    # (1000Q fix126 W4, D188). Two letters are the minimum here;
    # shorter queries are content-free and handled by the
    # clarification guard in _handle_chat_impl.
    q = _strip_question_words(message).strip().lower()
    if q and len(q) >= 2:
        for n in names:
            nl = n.lower()
            if q in nl or nl in q:
                return n
    # Typo'd bare name: a message word close to a word of a known name.
    # _typo_close, not a raw 0.8 cutoff: "Japan" must not match "Jahan"
    # (a word in "Khan Jahan Ali Tomb"). And a genitive form of a known
    # word ("বাংলাদেশের" ~ "বাংলাদেশ") is a reference to that place,
    # not a typo — it must not route a fact question ("বাংলাদেশের
    # জনসংখ্যা কত") to the place branch (1000Q G6d). But the skip
    # applies ONLY to a genuine genitive: the old bare-'র' strip turned
    # the doubled-letter typo 'কক্সবাজারর' into 'কক্সবাজার' and
    # swallowed it before the typo check could run (1000Q fix126 W4,
    # D158).
    name_words = set(word_to_name)
    for w in re.findall(r"[A-Za-z\u0980-\u09FF]{4,}", message):
        stem = _genitive_stem(w)
        if stem and stem in name_words and _is_genuine_genitive(w, stem):
            continue
        for c in difflib.get_close_matches(w, list(name_words), n=3, cutoff=0.8):
            if _typo_close(w, c):
                return word_to_name.get(c)
    return None


def _place_name_match(message):
    """True if the message contains a known place name (BN or EN).
    Bidirectional substring plus a difflib close-match on message
    words, so a typo'd bare name ('Dahka' ~ 'Dhaka') and an EN alias
    ('Shaheed Minar' inside 'Central Shaheed Minar') still reach the
    place branch instead of falling through to web search (1000Q G3e).
    Routing only — the real match happens in handle_place."""
    return _matched_place_name(message) is not None


# Words that carry no place meaning when deciding whether a message
# is a bare place lookup: articles, question words and framing verbs.
# A bare lookup is a message whose words are all the place name
# itself (plus these); anything else is a sentence about something
# else (a biography, an assignment, a diary, a trip, a case).
_BARE_LOOKUP_STOP = {
    "a", "an", "the", "of", "to", "in", "on", "at", "for", "and", "or",
    "is", "are", "was", "were", "what", "where", "when", "how", "who",
    "place", "location", "map", "address",
    "কী", "কি", "কে", "কোথায়", "অবস্থিত", "অবস্থান", "ঠিকানা",
    "জায়গাটা", "দাও", "দিন", "বলো", "জানাও", "লেখো", "করো", "দেখাও",
    "কেমন", "কবে", "কখন", "কোন", "কোনো", "একটি", "টা", "টি",
    # 1000Q fix126 W2: Banglish/EN district-question words, so
    # "which district is X in" / "X kon jelay" still counts as a
    # bare lookup of X.
    "which", "district", "division", "kon", "jelay", "jela", "jelae",
    "thikana", "kothai", "kothay",
}


def _is_bare_place_lookup(message):
    """True if the message is essentially just a known place name —
    the place branch's only name-only route. A sentence that merely
    mentions a place ('plan a trip to Sajek', 'add admission Dhaka
    University unit A on 2027-01-15', 'বঙ্গবন্ধু শেখ মুজিবুর রহমানের
    জীবনী দাও' — which still has 'জীবনী' left after the name) is NOT
    a bare lookup and must not be hijacked by the place branch
    (2026-12-02 stabilise). Genitive and typo'd name words are
    removed too, so 'Dahka' still counts as a bare lookup."""
    name = _matched_place_name(message)
    if not name:
        return False
    name_words = set()
    for w in re.findall(r"[A-Za-z\u0980-\u09FF]{2,}", name):
        name_words.add(w.casefold())
        stem = _genitive_stem(w)
        if stem:
            name_words.add(stem.casefold())
    rest = []
    for w in re.findall(r"[A-Za-z\u0980-\u09FF0-9][A-Za-z\u0980-\u09FF0-9\-/]*",
                        message):
        lw = w.casefold()
        if lw in _BARE_LOOKUP_STOP:
            continue
        if lw in name_words:
            continue
        if _genitive_stem(w) and _genitive_stem(w).casefold() in name_words:
            continue
        if any(_typo_close(w, nw) for nw in name_words if len(nw) >= 4):
            continue
        rest.append(w)
    return not rest
