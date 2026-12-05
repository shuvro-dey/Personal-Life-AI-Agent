import copy
import json
import logging
import time
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from fastapi import HTTPException, status

from app.data.bangladesh_districts import DISTRICTS_DATA, DIVISION_MAP, DIVISIONS
from app.schemas.map import (
    DistrictAIResponse,
    DistrictSummary,
    DistrictWeatherResponse,
    DivisionInfo,
    MapOverviewResponse,
)
from app.services.ai_service import AIServiceError, _generate_with_fallback

logger = logging.getLogger("map_service")

GEOJSON_PATH = Path(__file__).resolve().parent.parent / "data" / "bangladesh_districts.geojson"
WEATHER_CACHE_TTL_SECONDS = 300  # 5 minutes live weather cache per district
_weather_cache: Dict[str, Tuple[float, DistrictWeatherResponse]] = {}

WMO_WEATHER_MAP: Dict[int, Tuple[str, str]] = {
    0: ("Clear sky", "পরিষ্কার আকাশ"),
    1: ("Mainly clear", "প্রায় পরিষ্কার"),
    2: ("Partly cloudy", "আংশিক মেঘলা"),
    3: ("Overcast", "মেঘাচ্ছন্ন"),
    45: ("Fog", "কুয়াশা"),
    48: ("Depositing rime fog", "ঘন কুয়াশা"),
    51: ("Light drizzle", "হালকা গুঁড়ি গুঁড়ি বৃষ্টি"),
    53: ("Moderate drizzle", "মাঝারি গুঁড়ি গুঁড়ি বৃষ্টি"),
    55: ("Dense drizzle", "ঘন গুঁড়ি গুঁড়ি বৃষ্টি"),
    61: ("Slight rain", "হালকা বৃষ্টি"),
    63: ("Moderate rain", "মাঝারি বৃষ্টি"),
    65: ("Heavy rain", "ভারী বৃষ্টি"),
    71: ("Slight snow", "হালকা তুষারপাত"),
    80: ("Slight rain showers", "হালকা ঝড়ো বৃষ্টি"),
    81: ("Moderate rain showers", "মাঝারি ঝড়ো বৃষ্টি"),
    82: ("Violent rain showers", "তীব্র ঝড়ো বৃষ্টি"),
    95: ("Thunderstorm", "বজ্রসহ বৃষ্টি"),
    96: ("Thunderstorm with hail", "শিলাবৃষ্টি ও বজ্রপাত"),
    99: ("Severe thunderstorm with hail", "তীব্র বজ্র ও শিলাবৃষ্টি"),
}


def _collect_ring_points(geometry: Dict[str, Any]) -> List[Tuple[float, float]]:
    """Collect (lon, lat) coordinate pairs from a Polygon or MultiPolygon geometry."""
    coords = geometry.get("coordinates") or []
    g_type = geometry.get("type")
    points: List[Tuple[float, float]] = []

    if g_type == "Polygon":
        if coords:
            points.extend((pt[0], pt[1]) for pt in coords[0] if len(pt) >= 2)
    elif g_type == "MultiPolygon":
        for poly in coords:
            if poly and poly[0]:
                points.extend((pt[0], pt[1]) for pt in poly[0] if len(pt) >= 2)

    return points


def _compute_centroid(geometry: Dict[str, Any]) -> Tuple[float, float]:
    """Compute approximate (lat, lon) bounding-center centroid for a GeoJSON geometry."""
    points = _collect_ring_points(geometry)
    if not points:
        return 23.6850, 90.3563
    lons = [p[0] for p in points]
    lats = [p[1] for p in points]
    center_lon = round((min(lons) + max(lons)) / 2, 4)
    center_lat = round((min(lats) + max(lats)) / 2, 4)
    return center_lat, center_lon


@lru_cache(maxsize=1)
def _load_enriched_data() -> Tuple[Dict[str, Any], Dict[str, DistrictSummary], List[DistrictSummary]]:
    """Load real Bangladesh 64-district GeoJSON and enrich it with division colors and metadata."""
    if not GEOJSON_PATH.exists():
        raise RuntimeError(f"GeoJSON boundary file missing at {GEOJSON_PATH}")

    raw_geo = json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
    by_geo_name = {item["geo_name"]: item for item in DISTRICTS_DATA}

    enriched_features = []
    districts_by_id: Dict[str, DistrictSummary] = {}
    districts_list: List[DistrictSummary] = []

    for feature in raw_geo.get("features", []):
        props = feature.get("properties") or {}
        geo_name = props.get("shapeName", "").strip()
        meta = by_geo_name.get(geo_name)
        if not meta:
            continue

        div_meta = DIVISION_MAP[meta["division_en"]]
        lat, lon = _compute_centroid(feature.get("geometry") or {})

        summary = DistrictSummary(
            id=meta["id"],
            geo_name=meta["geo_name"],
            name_en=meta["name_en"],
            name_bn=meta["name_bn"],
            aliases=meta.get("aliases", []),
            division_en=div_meta["name_en"],
            division_bn=div_meta["name_bn"],
            division_color=div_meta["color"],
            description=meta["description"],
            famous_places=meta["famous_places"],
            important_locations=meta["important_locations"],
            lat=lat,
            lon=lon,
        )
        districts_by_id[summary.id] = summary
        districts_list.append(summary)

        new_feature = {
            "type": "Feature",
            "id": summary.id,
            "geometry": feature["geometry"],
            "properties": {
                "id": summary.id,
                "geo_name": summary.geo_name,
                "name_en": summary.name_en,
                "name_bn": summary.name_bn,
                "division_en": summary.division_en,
                "division_bn": summary.division_bn,
                "division_color": summary.division_color,
                "famous_count": len(summary.famous_places),
                "lat": lat,
                "lon": lon,
            },
        }
        enriched_features.append(new_feature)

    districts_list.sort(key=lambda d: d.name_en)
    enriched_geojson = {"type": "FeatureCollection", "features": enriched_features}
    return enriched_geojson, districts_by_id, districts_list


def get_map_overview() -> MapOverviewResponse:
    """Return all 64 districts, 8 divisions, and total famous places statistics."""
    _, _, districts = _load_enriched_data()
    div_counts: Dict[str, int] = {}
    for d in districts:
        div_counts[d.division_en] = div_counts.get(d.division_en, 0) + 1

    divisions_out = [
        DivisionInfo(
            id=div["id"],
            name_en=div["name_en"],
            name_bn=div["name_bn"],
            color=div["color"],
            district_count=div_counts.get(div["name_en"], 0),
        )
        for div in DIVISIONS
    ]
    total_famous = sum(len(d.famous_places) for d in districts)

    return MapOverviewResponse(
        total_districts=len(districts),
        total_divisions=len(divisions_out),
        total_famous_places=total_famous,
        divisions=divisions_out,
        districts=districts,
    )


def get_districts_geojson(division: Optional[str] = None) -> Dict[str, Any]:
    """Return GeoJSON FeatureCollection for all 64 districts (or filtered by division)."""
    geojson, _, _ = _load_enriched_data()
    if not division or division.lower() == "all":
        return geojson

    target = division.strip().lower()
    filtered = [
        copy.deepcopy(f)
        for f in geojson["features"]
        if f["properties"]["division_en"].lower() == target
    ]
    return {"type": "FeatureCollection", "features": filtered}


def get_district_detail(district_id: str) -> DistrictSummary:
    """Return full information for a specific district by slug ID."""
    _, by_id, _ = _load_enriched_data()
    key = (district_id or "").strip().lower()
    district = by_id.get(key)
    if not district:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"District '{district_id}' not found.",
        )
    return district


def get_district_weather(district_id: str) -> DistrictWeatherResponse:
    """Fetch live weather for the district centroid from Open-Meteo (never returns fake weather)."""
    district = get_district_detail(district_id)

    now_ts = time.time()
    cached = _weather_cache.get(district.id)
    if cached and (now_ts - cached[0]) < WEATHER_CACHE_TTL_SECONDS:
        return cached[1]

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": district.lat,
        "longitude": district.lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
        "timezone": "Asia/Dhaka",
    }

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        payload = resp.json()
        current = payload.get("current") or {}

        temp_c = current.get("temperature_2m")
        feels_c = current.get("apparent_temperature")
        humidity = current.get("relative_humidity_2m")
        wind = current.get("wind_speed_10m")
        w_code = current.get("weather_code")
        observed_at = current.get("time")

        cond_en, cond_bn = WMO_WEATHER_MAP.get(
            int(w_code) if w_code is not None else -1,
            ("Clear to partly cloudy", "আংশিক মেঘলা"),
        )

        weather_res = DistrictWeatherResponse(
            district_id=district.id,
            district_name_en=district.name_en,
            district_name_bn=district.name_bn,
            available=temp_c is not None,
            temperature_c=float(temp_c) if temp_c is not None else None,
            feels_like_c=float(feels_c) if feels_c is not None else None,
            humidity_percent=int(humidity) if humidity is not None else None,
            wind_speed_kmh=float(wind) if wind is not None else None,
            weather_code=int(w_code) if w_code is not None else None,
            condition_en=cond_en,
            condition_bn=cond_bn,
            observed_at=observed_at,
            source="Open-Meteo",
        )
        _weather_cache[district.id] = (now_ts, weather_res)
        return weather_res
    except Exception as exc:
        logger.warning(f"Live weather lookup failed for {district.name_en}: {type(exc).__name__}")
        return DistrictWeatherResponse(
            district_id=district.id,
            district_name_en=district.name_en,
            district_name_bn=district.name_bn,
            available=False,
            source="Open-Meteo",
            error="Live weather data is temporarily unavailable. Please verify internet connectivity.",
        )


def ask_district_assistant(district_id: str, question: str, language: str = "en") -> DistrictAIResponse:
    """Answer user questions about a specific Bangladesh district using the existing Gemini AI service."""
    district = get_district_detail(district_id)
    cleaned_q = (question or "").strip()
    if not cleaned_q:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Question cannot be empty.")

    lang_hint = (
        "Respond in natural, clear Bengali (বাংলা)."
        if language == "bn" or any("\u0980" <= ch <= "\u09ff" for ch in cleaned_q)
        else "Respond in clear, concise English."
    )

    prompt = (
        "You are a knowledgeable Bangladesh travel, geography, and heritage assistant.\n"
        f"Selected District: {district.name_en} ({district.name_bn}), {district.division_en} Division ({district.division_bn} বিভাগ).\n"
        f"District Overview: {district.description}\n"
        f"Famous Tourist Places: {', '.join(district.famous_places)}\n"
        f"Important Locations: {', '.join(district.important_locations)}\n\n"
        f"User Question: {cleaned_q}\n\n"
        f"Instructions: {lang_hint} Give an accurate, well-structured answer in 3-6 sentences "
        "focused specifically on this district. Do not use emojis."
    )

    try:
        answer = _generate_with_fallback(prompt)
        return DistrictAIResponse(
            district_id=district.id,
            district_name_en=district.name_en,
            district_name_bn=district.name_bn,
            question=cleaned_q,
            answer=answer,
            source="gemini",
        )
    except AIServiceError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)
