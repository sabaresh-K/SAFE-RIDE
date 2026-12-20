"""Risk inference and plain-English factor attribution for SafeRide."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

from backend.ml.train import FEATURE_COLUMNS, MODEL_PATH, train_and_save_model


@lru_cache(maxsize=1)
def load_model_artifact(model_path: str | None = None) -> dict:
    """Load trained joblib model artifact, training it first if missing."""
    path = Path(model_path) if model_path else MODEL_PATH
    if not path.exists():
        return train_and_save_model(path)
    return joblib.load(path)


def _rank_contributing_factors(
    artifact: dict,
    lat: float,
    lon: float,
    hour: int,
    day_of_week: int,
    road_type: str,
    lighting: str,
    weather: str,
    near_junction: int,
    mode: str,
) -> list[str]:
    """Combine trained model feature importances with current input values into top 3 plain-English factors."""
    names: list[str] = artifact["feature_names"]
    importances: np.ndarray = artifact["feature_importances"]
    imp_map = {name: float(val) for name, val in zip(names, importances)}

    # Build candidate factor explanations weighted by model feature importance & condition severity
    candidates: list[tuple[float, str]] = []

    lighting_imp = imp_map.get(f"lighting_{lighting}", 0.08) + imp_map.get("lighting_night_unlit", 0.10) * 0.4
    if lighting == "night_unlit":
        candidates.append((lighting_imp * 2.2, "Unlit roadway at night severely reduces visibility"))
    elif lighting == "night_lit":
        candidates.append((lighting_imp * 1.15, "Nighttime riding/walking under partial street lighting"))
    else:
        candidates.append((lighting_imp * 0.25, "Daylight visibility reduces collision severity"))

    weather_imp = imp_map.get(f"weather_{weather}", 0.06) + imp_map.get("weather_rain", 0.05) * 0.3
    if weather == "rain":
        candidates.append((weather_imp * 2.0, "Rainy weather increases braking distance and skid risk"))
    elif weather == "fog":
        candidates.append((weather_imp * 2.1, "Foggy conditions limit forward reaction time"))
    else:
        candidates.append((weather_imp * 0.2, "Clear weather provides dry traction"))

    road_imp = imp_map.get(f"road_type_{road_type}", 0.07) + imp_map.get("road_type_highway", 0.07) * 0.3
    if road_type == "highway":
        candidates.append((road_imp * 1.9, "High-speed highway traffic increases impact severity"))
    elif road_type == "rural":
        candidates.append((road_imp * 1.25, "Rural corridor with narrow shoulders and mixed traffic"))
    else:
        candidates.append((road_imp * 0.85, "Dense urban traffic conflict points"))

    junction_imp = imp_map.get("near_junction", 0.08)
    if near_junction == 1:
        candidates.append((junction_imp * 1.9, "Proximity to road junction creates cross-traffic conflicts"))
    else:
        candidates.append((junction_imp * 0.25, "Mid-block segment away from major junctions"))

    hour_imp = imp_map.get("hour", 0.07)
    if hour >= 23 or hour <= 4:
        candidates.append((hour_imp * 1.8, f"Late-night hour ({hour:02d}:00) correlates with speeding and fatigue"))
    elif 18 <= hour <= 22:
        candidates.append((hour_imp * 1.5, f"Evening peak hour ({hour:02d}:00) elevates congestion and glare"))
    elif 7 <= hour <= 10:
        candidates.append((hour_imp * 1.1, f"Morning commute hour ({hour:02d}:00) raises two-wheeler density"))
    else:
        candidates.append((hour_imp * 0.35, f"Off-peak hour ({hour:02d}:00) has steadier traffic flow"))

    user_imp = imp_map.get(f"user_type_{mode}", 0.06) + imp_map.get("user_type_pedestrian", 0.05) * 0.4
    if mode == "pedestrian" and road_type == "highway" and lighting != "day":
        candidates.append((user_imp * 2.5, "Pedestrian exposure on a highway corridor after dark"))
    elif mode == "pedestrian":
        candidates.append((user_imp * 1.35, "Unprotected pedestrian exposure near motorised lanes"))
    else:
        candidates.append((user_imp * 1.25, "Two-wheeler vulnerability to surface and visibility hazards"))

    day_imp = imp_map.get("day_of_week", 0.03)
    if day_of_week in (5, 6):
        candidates.append((day_imp * 1.2, "Weekend travel pattern increases discretionary night trips"))

    # Sort descending by weighted importance and pick unique top 3
    candidates.sort(key=lambda item: item[0], reverse=True)
    return [text for _, text in candidates[:3]]


def predict_risk(
    lat: float,
    lon: float,
    hour: int,
    day_of_week: int,
    road_type: str,
    lighting: str,
    weather: str,
    near_junction: int,
    mode: str,
) -> dict:
    """Predict 0-100 risk score, risk level, and top 3 plain-English contributing factors."""
    artifact = load_model_artifact()
    pipeline = artifact["pipeline"]
    classes: list[str] = artifact["classes"]

    normalized_mode = "pedestrian" if mode == "pedestrian" else "two_wheeler"

    row = pd.DataFrame(
        [{
            "latitude": float(lat),
            "longitude": float(lon),
            "hour": int(hour),
            "day_of_week": int(day_of_week),
            "near_junction": int(near_junction),
            "road_type": road_type,
            "lighting": lighting,
            "weather": weather,
            "user_type": normalized_mode,
        }],
        columns=FEATURE_COLUMNS,
    )

    probs_arr = pipeline.predict_proba(row)[0]
    prob_map = {cls_name: float(p) for cls_name, p in zip(classes, probs_arr)}

    p_low = prob_map.get("low", 0.0)
    p_med = prob_map.get("medium", 0.0)
    p_high = prob_map.get("high", 0.0)

    # Calibrated 0-100 continuous score derived directly from predicted class probabilities
    raw_score = p_low * 15.0 + p_med * 55.0 + p_high * 98.0
    risk_score = int(round(float(np.clip(raw_score, 0.0, 100.0))))

    if risk_score >= 68:
        risk_level = "High"
    elif risk_score >= 38:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    factors = _rank_contributing_factors(
        artifact=artifact,
        lat=lat,
        lon=lon,
        hour=hour,
        day_of_week=day_of_week,
        road_type=road_type,
        lighting=lighting,
        weather=weather,
        near_junction=near_junction,
        mode=normalized_mode,
    )

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "factors": factors,
        "probabilities": {
            "low": round(p_low, 4),
            "medium": round(p_med, 4),
            "high": round(p_high, 4),
        },
        "is_synthetic_model": bool(artifact.get("is_synthetic", True)),
    }
