from typing import List, Optional
from pydantic import BaseModel, Field


class DivisionInfo(BaseModel):
    id: str
    name_en: str
    name_bn: str
    color: str
    district_count: int


class DistrictSummary(BaseModel):
    id: str
    geo_name: str
    name_en: str
    name_bn: str
    aliases: List[str] = []
    division_en: str
    division_bn: str
    division_color: str
    description: str
    famous_places: List[str]
    important_locations: List[str]
    lat: float
    lon: float


class MapOverviewResponse(BaseModel):
    total_districts: int
    total_divisions: int
    total_famous_places: int
    divisions: List[DivisionInfo]
    districts: List[DistrictSummary]


class DistrictWeatherResponse(BaseModel):
    district_id: str
    district_name_en: str
    district_name_bn: str
    available: bool
    temperature_c: Optional[float] = None
    feels_like_c: Optional[float] = None
    humidity_percent: Optional[int] = None
    wind_speed_kmh: Optional[float] = None
    weather_code: Optional[int] = None
    condition_en: Optional[str] = None
    condition_bn: Optional[str] = None
    observed_at: Optional[str] = None
    source: str = "Open-Meteo"
    error: Optional[str] = None


class DistrictAIRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=600)
    language: Optional[str] = Field(default="en")


class DistrictAIResponse(BaseModel):
    district_id: str
    district_name_en: str
    district_name_bn: str
    question: str
    answer: str
    source: str = "gemini"
