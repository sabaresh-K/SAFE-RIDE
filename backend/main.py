"""FastAPI application for SafeRide."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime
import json
import math
from pathlib import Path
import sys
from typing import Literal

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import get_db, init_db
from backend.ml.predict import load_model_artifact, predict_risk
from backend.models import Hotspot, ViolationRecord
from backend.schemas import (
    ActionCountItem,
    DashboardStatsResponse,
    HotspotOut,
    HourlyRiskPoint,
    JunctionRiskItem,
    PredictRiskRequest,
    PredictRiskResponse,
    RouteHotspotMatch,
    RouteRiskRequest,
    RouteRiskResponse,
    ViolationDetectionResponse,
)

FRONTEND_DIR = PROJECT_ROOT / "frontend"
OSRM_BASE_URL = "https://router.project-osrm.org/route/v1/driving"


def _effective_lighting(hour: int, default_lighting: str) -> str:
    """Resolve lighting condition at a given hour from hotspot baseline."""
    if 6 <= hour <= 17:
        return "day"
    if hour == 18:
        return "night_lit" if default_lighting == "night_lit" else "night_unlit"
    return default_lighting


def _build_mode_alert(mode: str, risk_level: str, lighting: str, road_type: str, near_junction: int, name: str = "") -> str:
    """Generate actionable mode-specific alert text in plain English."""
    prefix = f"{name}: " if name else ""
    if mode == "pedestrian":
        if lighting == "night_unlit":
            return f"{prefix}Unlit crossing ahead, wear reflective clothing and carry a phone light."
        if road_type == "highway":
            return f"{prefix}High-speed highway edge ahead; use marked pedestrian crossings only."
        if near_junction == 1 and risk_level == "High":
            return f"{prefix}High-conflict junction ahead; check turning two-wheelers before stepping off."
        return f"{prefix}Stay on the shoulder or footpath and watch for turning traffic."
    else:
        if lighting == "night_unlit":
            return f"{prefix}Wear a helmet, low visibility ahead on unlit stretch — switch to low beam near oncoming traffic."
        if road_type == "highway" and risk_level == "High":
            return f"{prefix}Wear a helmet, keep left lane and slow down before high-speed merge."
        if near_junction == 1 and risk_level in ("High", "Medium"):
            return f"{prefix}Wear a helmet, slow down approaching junction and watch for sudden crossings."
        return f"{prefix}Wear a fastened ISI helmet and maintain safe braking distance."


def _haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in meters between two WGS84 points."""
    r = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def _point_to_segment_distance_m(
    plat: float, plon: float, alat: float, alon: float, blat: float, blon: float
) -> float:
    """Approximate planar-projected distance in meters from point P to segment AB."""
    ref_lat = math.radians((alat + blat + plat) / 3.0)
    m_per_deg_lat = 111132.92
    m_per_deg_lon = 111412.84 * math.cos(ref_lat)

    px, py = (plon - alon) * m_per_deg_lon, (plat - alat) * m_per_deg_lat
    bx, by = (blon - alon) * m_per_deg_lon, (blat - alat) * m_per_deg_lat

    seg_len_sq = bx * bx + by * by
    if seg_len_sq <= 1e-9:
        return math.hypot(px, py)
    t = max(0.0, min(1.0, (px * bx + py * by) / seg_len_sq))
    proj_x, proj_y = t * bx, t * by
    return math.hypot(px - proj_x, py - proj_y)


def _min_distance_to_route_m(lat: float, lon: float, coords: list[list[float]]) -> float:
    """Minimum distance in meters from (lat, lon) to a polyline of [lat, lon] points."""
    if not coords:
        return float("inf")
    if len(coords) == 1:
        return _haversine_meters(lat, lon, coords[0][0], coords[0][1])
    best = float("inf")
    for idx in range(len(coords) - 1):
        d = _point_to_segment_distance_m(
            lat, lon, coords[idx][0], coords[idx][1], coords[idx + 1][0], coords[idx + 1][1]
        )
        if d < best:
            best = d
    return best


def _score_hotspot(spot: Hotspot, hour: int, mode: str, weather: str, day_of_week: int) -> dict:
    """Score a Hotspot ORM record with the trained ML model."""
    lighting = _effective_lighting(hour, spot.default_lighting)
    pred = predict_risk(
        lat=spot.latitude,
        lon=spot.longitude,
        hour=hour,
        day_of_week=day_of_week,
        road_type=spot.road_type,
        lighting=lighting,
        weather=weather,
        near_junction=spot.near_junction,
        mode=mode,
    )
    alert_msg = _build_mode_alert(
        mode=mode,
        risk_level=pred["risk_level"],
        lighting=lighting,
        road_type=spot.road_type,
        near_junction=spot.near_junction,
        name=spot.name,
    )
    return {
        "lighting": lighting,
        "risk_score": pred["risk_score"],
        "risk_level": pred["risk_level"],
        "factors": pred["factors"],
        "alert_message": alert_msg,
    }


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite tables, seed hotspots, and warm ML model on startup."""
    init_db()
    load_model_artifact()
    yield


app = FastAPI(
    title="SafeRide Tamil Nadu Road Safety API",
    version="1.0.0",
    description="ML risk prediction, OSRM route analysis, YOLOv8n violation detection, and authority dashboard API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request, exc: Exception):
    """Return structured JSON errors instead of raw tracebacks."""
    if isinstance(exc, HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    return JSONResponse(status_code=500, content={"detail": f"Internal server error: {str(exc)}"})


@app.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict:
    """Service health and model/database readiness check."""
    hotspot_count = db.scalar(select(func.count(Hotspot.id))) or 0
    artifact = load_model_artifact()
    return {
        "status": "ok",
        "hotspots_loaded": int(hotspot_count),
        "model_accuracy": round(float(artifact.get("accuracy", 0.0)), 4),
        "is_synthetic_data": True,
    }


@app.post("/predict-risk", response_model=PredictRiskResponse)
def predict_risk_endpoint(payload: PredictRiskRequest) -> PredictRiskResponse:
    """Predict two-wheeler or pedestrian risk score, level, and top 3 contributing factors."""
    result = predict_risk(
        lat=payload.lat,
        lon=payload.lon,
        hour=payload.hour,
        day_of_week=payload.day_of_week,
        road_type=payload.road_type,
        lighting=payload.lighting,
        weather=payload.weather,
        near_junction=payload.near_junction,
        mode=payload.mode,
    )
    alert_msg = _build_mode_alert(
        mode=payload.mode,
        risk_level=result["risk_level"],
        lighting=payload.lighting,
        road_type=payload.road_type,
        near_junction=payload.near_junction,
    )
    return PredictRiskResponse(
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        factors=result["factors"],
        probabilities=result["probabilities"],
        alert_message=alert_msg,
        is_synthetic_model=result["is_synthetic_model"],
    )


@app.get("/hotspots", response_model=list[HotspotOut])
def get_hotspots(
    hour: int = Query(default=20, ge=0, le=23),
    mode: Literal["two_wheeler", "pedestrian"] = Query(default="two_wheeler"),
    weather: Literal["clear", "rain", "fog"] = Query(default="clear"),
    day_of_week: int = Query(default=4, ge=0, le=6),
    db: Session = Depends(get_db),
) -> list[HotspotOut]:
    """Return 28 Tamil Nadu hotspots scored dynamically by the trained ML model."""
    spots = db.scalars(select(Hotspot).order_by(Hotspot.id)).all()
    results: list[HotspotOut] = []
    for spot in spots:
        scored = _score_hotspot(spot, hour=hour, mode=mode, weather=weather, day_of_week=day_of_week)
        results.append(
            HotspotOut(
                id=spot.id,
                name=spot.name,
                city=spot.city,
                latitude=spot.latitude,
                longitude=spot.longitude,
                road_type=spot.road_type,
                near_junction=spot.near_junction,
                default_lighting=spot.default_lighting,
                risk_score=scored["risk_score"],
                risk_level=scored["risk_level"],
                recommended_action=spot.recommended_action,
                factors=scored["factors"],
                alert_message=scored["alert_message"],
            )
        )
    return results


@app.post("/route-risk", response_model=RouteRiskResponse)
async def route_risk(payload: RouteRiskRequest, db: Session = Depends(get_db)) -> RouteRiskResponse:
    """Fetch route from OSRM (with straight-line fallback) and find hotspots within ~300 m."""
    start, end = payload.start, payload.end
    coordinates: list[list[float]] = []
    routing_source: Literal["osrm", "straight_line_fallback"] = "straight_line_fallback"
    distance_km = 0.0
    duration_min = 0.0

    osrm_url = (
        f"{OSRM_BASE_URL}/{start.lon},{start.lat};{end.lon},{end.lat}"
        "?overview=full&geometries=geojson"
    )
    try:
        async with httpx.AsyncClient(timeout=4.5) as client:
            resp = await client.get(osrm_url)
            if resp.status_code == 200:
                data = resp.json()
                routes = data.get("routes") or []
                if routes:
                    route0 = routes[0]
                    raw_coords = route0["geometry"]["coordinates"]  # [lon, lat]
                    coordinates = [[float(c[1]), float(c[0])] for c in raw_coords]
                    distance_km = round(float(route0.get("distance", 0.0)) / 1000.0, 2)
                    duration_min = round(float(route0.get("duration", 0.0)) / 60.0, 1)
                    routing_source = "osrm"
    except Exception:
        routing_source = "straight_line_fallback"

    if not coordinates:
        # Interpolate 25 points along straight line so ride simulation is smooth even offline
        steps = 25
        coordinates = [
            [
                round(start.lat + (end.lat - start.lat) * (i / steps), 6),
                round(start.lon + (end.lon - start.lon) * (i / steps), 6),
            ]
            for i in range(steps + 1)
        ]
        dist_m = _haversine_meters(start.lat, start.lon, end.lat, end.lon)
        distance_km = round(dist_m / 1000.0, 2)
        speed_kmh = 35.0 if payload.mode == "two_wheeler" else 4.8
        duration_min = round((distance_km / speed_kmh) * 60.0, 1)

    day_of_week = datetime.now().weekday()
    spots = db.scalars(select(Hotspot)).all()

    matched_spots: list[RouteHotspotMatch] = []
    for spot in spots:
        dist_m = _min_distance_to_route_m(spot.latitude, spot.longitude, coordinates)
        if dist_m <= 350.0:  # ~300 m corridor buffer (350 m allows slight OSRM node snapping)
            scored = _score_hotspot(
                spot,
                hour=payload.hour,
                mode=payload.mode,
                weather=payload.weather,
                day_of_week=day_of_week,
            )
            matched_spots.append(
                RouteHotspotMatch(
                    id=spot.id,
                    name=spot.name,
                    city=spot.city,
                    latitude=spot.latitude,
                    longitude=spot.longitude,
                    road_type=spot.road_type,
                    risk_score=scored["risk_score"],
                    risk_level=scored["risk_level"],
                    distance_m=round(dist_m, 1),
                    recommended_action=spot.recommended_action,
                    alert_message=scored["alert_message"],
                )
            )

    matched_spots.sort(key=lambda item: item.risk_score, reverse=True)

    # Calculate overall trip safety score (0-100, higher is safer)
    # Sample route midpoint risk too so long highway routes without seeded spots still reflect hour/weather
    mid_pt = coordinates[len(coordinates) // 2]
    mid_lighting = "day" if 7 <= payload.hour <= 17 else "night_lit"
    baseline_pred = predict_risk(
        lat=mid_pt[0],
        lon=mid_pt[1],
        hour=payload.hour,
        day_of_week=day_of_week,
        road_type="urban" if distance_km < 6 else "highway",
        lighting=mid_lighting,
        weather=payload.weather,
        near_junction=1 if matched_spots else 0,
        mode=payload.mode,
    )

    if matched_spots:
        high_count = sum(1 for s in matched_spots if s.risk_level == "High")
        med_count = sum(1 for s in matched_spots if s.risk_level == "Medium")
        avg_spot_risk = sum(s.risk_score for s in matched_spots) / len(matched_spots)
        penalty = avg_spot_risk * 0.62 + high_count * 6.0 + med_count * 2.5
        safety_score = int(max(10, min(95, round(100.0 - penalty))))
    else:
        safety_score = int(max(20, min(96, round(100.0 - baseline_pred["risk_score"] * 0.65))))

    if safety_score >= 70:
        trip_risk_level = "Low"
    elif safety_score >= 45:
        trip_risk_level = "Medium"
    else:
        trip_risk_level = "High"

    if payload.mode == "pedestrian":
        tips = [
            "Wear bright or reflective gear if walking after 6:00 PM along unlit stretches.",
            "Cross only at signalized junctions and wait for two-wheelers to clear left-turn lanes.",
            "Face oncoming traffic when footpath width narrows near highway shoulders.",
        ]
    else:
        tips = [
            "Fasten a certified full-face helmet and check brake/headlight response before departure.",
            "Slow down 150 m ahead of flagged junctions to avoid sudden cross-traffic merges.",
            "Keep at least 2 seconds following distance on highway corridors, especially in rain or fog.",
        ]

    return RouteRiskResponse(
        coordinates=coordinates,
        routing_source=routing_source,
        distance_km=distance_km,
        duration_min=duration_min,
        safety_score=safety_score,
        risk_level=trip_risk_level,
        high_risk_spots=matched_spots,
        tips=tips,
        is_synthetic_model=True,
    )


@app.post("/detect-violations", response_model=ViolationDetectionResponse)
async def detect_violations_endpoint(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ViolationDetectionResponse:
    """Run YOLOv8n violation detection on uploaded image or short video and store summary in SQLite."""
    from backend.cv.detect import analyze_uploaded_media

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    result = analyze_uploaded_media(
        file_bytes=contents,
        filename=file.filename or "upload.jpg",
        content_type=file.content_type or "",
    )

    record = ViolationRecord(
        media_type=result["media_type"],
        filename=result["filename"],
        frames_analyzed=result["frames_analyzed"],
        motorcycle_count=result["motorcycle_count"],
        person_count=result["person_count"],
        triple_riding_count=result["triple_riding_count"],
        no_helmet_count=result["no_helmet_count"],
        helmet_mode=result["helmet_mode"],
        summary_json=json.dumps(result["detections"]),
    )
    db.add(record)
    db.commit()

    return ViolationDetectionResponse(**result)


@app.get("/dashboard-stats", response_model=DashboardStatsResponse)
def dashboard_stats(db: Session = Depends(get_db)) -> DashboardStatsResponse:
    """Aggregate hotspot risk rankings, 24-hour risk profile, and stored violation counts."""
    spots = db.scalars(select(Hotspot)).all()
    evening_scored: list[tuple[Hotspot, dict]] = []
    for spot in spots:
        scored = _score_hotspot(spot, hour=20, mode="two_wheeler", weather="clear", day_of_week=4)
        evening_scored.append((spot, scored))

    high_risk_count = sum(1 for _, s in evening_scored if s["risk_level"] == "High")
    medium_risk_count = sum(1 for _, s in evening_scored if s["risk_level"] == "Medium")
    low_risk_count = sum(1 for _, s in evening_scored if s["risk_level"] == "Low")

    evening_scored.sort(key=lambda item: item[1]["risk_score"], reverse=True)
    top_junctions = [
        JunctionRiskItem(
            rank=idx + 1,
            id=spot.id,
            name=spot.name,
            city=spot.city,
            road_type=spot.road_type,
            risk_score=scored["risk_score"],
            risk_level=scored["risk_level"],
            recommended_action=spot.recommended_action,
        )
        for idx, (spot, scored) in enumerate(evening_scored[:10])
    ]

    # Compute 24 hourly network risk scores across representative hotspots
    sample_spots = spots[:12] if len(spots) >= 12 else spots
    hourly_risk: list[HourlyRiskPoint] = []
    for hr in range(24):
        if sample_spots:
            scores = [
                _score_hotspot(sp, hour=hr, mode="two_wheeler", weather="clear", day_of_week=4)["risk_score"]
                for sp in sample_spots
            ]
            avg_score = int(round(sum(scores) / len(scores)))
        else:
            avg_score = 30
        level: Literal["Low", "Medium", "High"] = (
            "High" if avg_score >= 68 else ("Medium" if avg_score >= 38 else "Low")
        )
        hourly_risk.append(
            HourlyRiskPoint(
                hour=hr,
                label=f"{hr:02d}:00",
                risk_score=avg_score,
                risk_level=level,
            )
        )

    peak_point = max(hourly_risk, key=lambda p: p.risk_score)

    # Aggregate SQLite violation counts
    triple_total = int(db.scalar(select(func.coalesce(func.sum(ViolationRecord.triple_riding_count), 0))) or 0)
    helmet_total = int(db.scalar(select(func.coalesce(func.sum(ViolationRecord.no_helmet_count), 0))) or 0)
    violations_detected = triple_total + helmet_total

    action_counts: dict[str, int] = {}
    for spot in spots:
        action_counts[spot.recommended_action] = action_counts.get(spot.recommended_action, 0) + 1

    recommended_actions = [
        ActionCountItem(action=k, count=v)
        for k, v in sorted(action_counts.items(), key=lambda kv: kv[1], reverse=True)
    ]

    return DashboardStatsResponse(
        total_hotspots=len(spots),
        high_risk_count=high_risk_count,
        medium_risk_count=medium_risk_count,
        low_risk_count=low_risk_count,
        violations_detected=violations_detected,
        triple_riding_total=triple_total,
        no_helmet_total=helmet_total,
        peak_risk_hour=peak_point.hour,
        top_junctions=top_junctions,
        hourly_risk=hourly_risk,
        recommended_actions=recommended_actions,
        is_synthetic_model=True,
    )


@app.get("/")
def serve_index():
    """Serve frontend index.html at root."""
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "SafeRide API is running. Frontend assets will be served from / once built."}


# Mount static frontend assets when present
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
