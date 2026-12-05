from typing import Optional
from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.map import (
    DistrictAIRequest,
    DistrictAIResponse,
    DistrictSummary,
    DistrictWeatherResponse,
    MapOverviewResponse,
)
from app.services.map_service import (
    ask_district_assistant,
    get_district_detail,
    get_district_weather,
    get_districts_geojson,
    get_map_overview,
)

router = APIRouter(prefix="/map", tags=["Bangladesh Interactive Map"])


@router.get("/overview", response_model=MapOverviewResponse)
def map_overview(current_user: User = Depends(get_current_user)):
    """Return Bangladesh map statistics, all 8 divisions, and all 64 districts."""
    return get_map_overview()


@router.get("/geojson")
def map_geojson(
    division: Optional[str] = Query(None, description="Optional division filter"),
    current_user: User = Depends(get_current_user),
):
    """Return real Bangladesh 64-district GeoJSON boundaries enriched with division colors."""
    return get_districts_geojson(division=division)


@router.get("/districts/{district_id}", response_model=DistrictSummary)
def map_district_detail(
    district_id: str,
    current_user: User = Depends(get_current_user),
):
    """Return detailed information for a selected district."""
    return get_district_detail(district_id)


@router.get("/districts/{district_id}/weather", response_model=DistrictWeatherResponse)
def map_district_weather(
    district_id: str,
    current_user: User = Depends(get_current_user),
):
    """Fetch live weather for the selected district from Open-Meteo."""
    return get_district_weather(district_id)


@router.post("/districts/{district_id}/ask", response_model=DistrictAIResponse)
def map_district_ai_ask(
    district_id: str,
    payload: DistrictAIRequest,
    current_user: User = Depends(get_current_user),
):
    """Ask the AI District Assistant about history, attractions, or what is famous in a district."""
    return ask_district_assistant(
        district_id=district_id,
        question=payload.question,
        language=payload.language or current_user.preferred_language or "en",
    )
