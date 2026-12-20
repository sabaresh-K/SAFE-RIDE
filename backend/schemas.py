"""Pydantic v2 request and response schemas for SafeRide API."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


RoadType = Literal["urban", "rural", "highway"]
LightingType = Literal["day", "night_lit", "night_unlit"]
WeatherType = Literal["clear", "rain", "fog"]
UserMode = Literal["two_wheeler", "pedestrian"]
RiskLevel = Literal["Low", "Medium", "High"]


class PredictRiskRequest(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0, description="Latitude")
    lon: float = Field(..., ge=-180.0, le=180.0, description="Longitude")
    hour: int = Field(..., ge=0, le=23, description="Hour of day (0-23)")
    day_of_week: int = Field(..., ge=0, le=6, description="Day of week (0=Mon..6=Sun)")
    road_type: RoadType
    lighting: LightingType
    weather: WeatherType
    near_junction: int = Field(..., ge=0, le=1, description="1 if near junction, else 0")
    mode: UserMode


class PredictRiskResponse(BaseModel):
    risk_score: int
    risk_level: RiskLevel
    factors: list[str]
    probabilities: dict[str, float]
    alert_message: str
    is_synthetic_model: bool = True


class HotspotOut(BaseModel):
    id: int
    name: str
    city: str
    latitude: float
    longitude: float
    road_type: RoadType
    near_junction: int
    default_lighting: LightingType
    risk_score: int
    risk_level: RiskLevel
    recommended_action: str
    factors: list[str]
    alert_message: str


class LatLon(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)


class RouteRiskRequest(BaseModel):
    start: LatLon
    end: LatLon
    mode: UserMode = "two_wheeler"
    hour: int = Field(20, ge=0, le=23)
    weather: WeatherType = "clear"


class RouteHotspotMatch(BaseModel):
    id: int
    name: str
    city: str
    latitude: float
    longitude: float
    road_type: RoadType
    risk_score: int
    risk_level: RiskLevel
    distance_m: float
    recommended_action: str
    alert_message: str


class RouteRiskResponse(BaseModel):
    coordinates: list[list[float]]  # [[lat, lon], ...]
    routing_source: Literal["osrm", "straight_line_fallback"]
    distance_km: float
    duration_min: float
    safety_score: int
    risk_level: RiskLevel
    high_risk_spots: list[RouteHotspotMatch]
    tips: list[str]
    is_synthetic_model: bool = True


class FrameViolationDetail(BaseModel):
    frame_index: int
    timestamp_sec: float
    motorcycles: int
    persons: int
    triple_riding_events: int
    no_helmet_events: int
    violation_types: list[str]


class AnnotatedFrameOut(BaseModel):
    frame_index: int
    timestamp_sec: float
    image_base64: str
    violation_types: list[str]


class ViolationDetectionResponse(BaseModel):
    media_type: Literal["image", "video"]
    filename: str
    frames_analyzed: int
    motorcycle_count: int
    person_count: int
    triple_riding_count: int
    no_helmet_count: int
    helmet_mode: Literal["custom_model", "demo_estimate"]
    helmet_disclaimer: str
    detections: list[FrameViolationDetail]
    annotated_frames: list[AnnotatedFrameOut]


class HourlyRiskPoint(BaseModel):
    hour: int
    label: str
    risk_score: int
    risk_level: RiskLevel


class JunctionRiskItem(BaseModel):
    rank: int
    id: int
    name: str
    city: str
    road_type: RoadType
    risk_score: int
    risk_level: RiskLevel
    recommended_action: str


class ActionCountItem(BaseModel):
    action: str
    count: int


class DashboardStatsResponse(BaseModel):
    total_hotspots: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    violations_detected: int
    triple_riding_total: int
    no_helmet_total: int
    peak_risk_hour: int
    top_junctions: list[JunctionRiskItem]
    hourly_risk: list[HourlyRiskPoint]
    recommended_actions: list[ActionCountItem]
    is_synthetic_model: bool = True
