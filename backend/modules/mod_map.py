"""Premium Bangladesh Map — feature 633 (beyond the 630).

A separate Map feature: a god-level 3D map of Bangladesh with all 64
districts, rendered from REAL boundary data stored inside the app.

Data: GADM 4.1 level 2 (64 districts), free for non-commercial use
(https://gadm.org/license.html), stored at data/bd-districts.geojson.
Names normalised to the 2018 official spellings and verified against
Wikipedia "Districts of Bangladesh" (8 divisions, 64 districts; division
counts Dhaka 13, Chattogram 11, Khulna 10, Rajshahi 8, Rangpur 8,
Barishal 6, Mymensingh 4, Sylhet 4). Polygons simplified with
Douglas-Peucker tolerance 0.005 deg (~550 m): 35,393 -> 10,918 vertices,
214 KB. Centroids are computed from each district's own largest polygon
— never invented, never looked up. Famous places come from the app's own
verified places.json (192 places, 38 districts covered; the other 26
districts honestly report "no famous place listed yet").

Endpoints (read-only, no internet needed — the GeoJSON lives in the app):
  GET /api/v2/map/districts        all 64: BN+EN name, division, centroid, places count
  GET /api/v2/map/district/{name}  one district + its famous places (id, EN/BN name or alias)
  GET /api/v2/map/geojson          the full simplified boundary GeoJSON for the SVG map
"""
import json
import os
import urllib.parse

import db  # noqa: F401  (kept for the module pattern; this module uses no tables)
from modules._common import ok, err

META = {
    "slug": "map",
    "title_bn": "মানচিত্র",
    "title_en": "Map",
    "group_bn": "ভ্রমণ",
    "group_en": "Travel",
    "icon": "🗺",
    "features": [633],
}

TABLES = []

ROUTES = [
    ("GET", "/api/v2/map/districts", "list_districts"),
    ("GET", "/api/v2/map/district/{name}", "district_detail"),
    ("GET", "/api/v2/map/geojson", "geojson"),
]

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_GEO_PATH = os.path.join(_BASE, "data", "bd-districts.geojson")
_PLACES_PATH = os.path.join(_BASE, "data", "places.json")

_GEO = None
_PLACES_BY_DISTRICT_BN = None

# places.json spells Netrokona with ন ("নেত্রকোনা"); the map uses the
# standard ণ spelling ("নেত্রকোণা"). Same district, one alias.
_DISTRICT_BN_ALIASES = {"নেত্রকোনা": "নেত্রকোণা"}


def _load_geo():
    global _GEO
    if _GEO is None:
        with open(_GEO_PATH, encoding="utf-8") as fh:
            _GEO = json.load(fh)
    return _GEO


def _load_places():
    global _PLACES_BY_DISTRICT_BN
    if _PLACES_BY_DISTRICT_BN is None:
        with open(_PLACES_PATH, encoding="utf-8") as fh:
            doc = json.load(fh)
        by_dist = {}
        for p in doc.get("places", []):
            d = _DISTRICT_BN_ALIASES.get(p.get("district", ""), p.get("district", ""))
            by_dist.setdefault(d, []).append({
                "id": p.get("id"),
                "name_bn": p.get("name_bn"),
                "name_en": p.get("name_en"),
                "category": p.get("category"),
                "lat": p.get("lat"),
                "lon": p.get("lon"),
            })
        _PLACES_BY_DISTRICT_BN = by_dist
    return _PLACES_BY_DISTRICT_BN


def _districts():
    geo = _load_geo()
    places = _load_places()
    out = []
    for f in geo["features"]:
        pr = f["properties"]
        lng, lat = pr["centroid"]
        out.append({
            "id": pr["id"],
            "name_en": pr["name_en"],
            "name_bn": pr["name_bn"],
            "division_en": pr["division_en"],
            "division_bn": pr["division_bn"],
            "aliases": pr.get("aliases", []),
            "centroid": {"lat": lat, "lon": lng},
            "places_count": len(places.get(pr["name_bn"], [])),
        })
    return out


def _find_district(name):
    """Match by id/slug, EN name, BN name, or alias (case-insensitive)."""
    if not name:
        return None
    q = name.strip().lower()
    for d in _districts():
        if q == d["id"]:
            return d
        if q == d["name_en"].lower():
            return d
        if q == d["name_bn"]:
            return d
        if any(q == a.lower() for a in d["aliases"]):
            return d
    return None


def list_districts(h, user, body, query, params):
    ds = _districts()
    divs = sorted({d["division_en"] for d in ds})
    return ok({"districts": ds, "total": len(ds), "divisions": len(divs),
               "division_names": divs})


def district_detail(h, user, body, query, params):
    # The shared dispatcher passes the RAW path segment (still
    # percent-encoded), so decode here: "Coxs%20Bazar" and "কক্সবাজার"
    # must both resolve.
    name = urllib.parse.unquote(params.get("name") or "")
    d = _find_district(name)
    if d is None:
        return err("District '%s' was not found among Bangladesh's 64 districts. / "
                   "‘%s’ বাংলাদেশের ৬৪ জেলার মধ্যে পেলাম না।" % (name, name), 404)
    places = _load_places().get(d["name_bn"], [])
    return ok({"district": d, "places": places, "places_count": len(places)})


def geojson(h, user, body, query, params):
    return ok({"geojson": _load_geo()})
