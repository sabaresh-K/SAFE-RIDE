"""Synthetic road-safety dataset generator for Tamil Nadu corridors.

Generates ~5,000 synthetic accident-risk records around Coimbatore, Pollachi,
Tiruppur, and Salem if data/accidents.csv does not already exist.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "data" / "accidents.csv"

# Real Tamil Nadu corridor anchors across the 4 target cities
CORRIDOR_ANCHORS: list[dict] = [
    # Coimbatore
    {"city": "Coimbatore", "name": "Gandhipuram", "lat": 11.0183, "lon": 76.9685, "road_type": "urban", "junction_p": 0.85},
    {"city": "Coimbatore", "name": "Ukkadam", "lat": 10.9905, "lon": 76.9616, "road_type": "urban", "junction_p": 0.82},
    {"city": "Coimbatore", "name": "Avinashi Rd - Hopes", "lat": 11.0285, "lon": 77.0246, "road_type": "highway", "junction_p": 0.72},
    {"city": "Coimbatore", "name": "L&T Bypass - Neelambur", "lat": 11.0695, "lon": 77.0894, "road_type": "highway", "junction_p": 0.65},
    {"city": "Coimbatore", "name": "Singanallur", "lat": 10.9996, "lon": 77.0297, "road_type": "urban", "junction_p": 0.78},
    {"city": "Coimbatore", "name": "Mettupalayam Rd - Thudiyalur", "lat": 11.0804, "lon": 76.9412, "road_type": "highway", "junction_p": 0.68},
    {"city": "Coimbatore", "name": "Podanur - Pollachi Rd", "lat": 10.9588, "lon": 76.9882, "road_type": "rural", "junction_p": 0.50},
    # Pollachi
    {"city": "Pollachi", "name": "Pollachi Bus Stand", "lat": 10.6589, "lon": 77.0087, "road_type": "urban", "junction_p": 0.82},
    {"city": "Pollachi", "name": "Kinathukadavu NH", "lat": 10.8235, "lon": 77.0185, "road_type": "highway", "junction_p": 0.55},
    {"city": "Pollachi", "name": "Udumalpet Rd", "lat": 10.6425, "lon": 77.0412, "road_type": "rural", "junction_p": 0.45},
    {"city": "Pollachi", "name": "Mahalingapuram", "lat": 10.6691, "lon": 77.0178, "road_type": "urban", "junction_p": 0.70},
    {"city": "Pollachi", "name": "Anaimalai Rd", "lat": 10.6145, "lon": 76.9688, "road_type": "rural", "junction_p": 0.40},
    # Tiruppur
    {"city": "Tiruppur", "name": "Avinashi NH544", "lat": 11.1924, "lon": 77.2688, "road_type": "highway", "junction_p": 0.68},
    {"city": "Tiruppur", "name": "Pushpa Junction", "lat": 11.1161, "lon": 77.3396, "road_type": "urban", "junction_p": 0.88},
    {"city": "Tiruppur", "name": "Kangayam Rd", "lat": 11.0912, "lon": 77.3672, "road_type": "urban", "junction_p": 0.72},
    {"city": "Tiruppur", "name": "Palladam Rd", "lat": 11.0558, "lon": 77.3264, "road_type": "highway", "junction_p": 0.60},
    {"city": "Tiruppur", "name": "Perumanallur Bypass", "lat": 11.2131, "lon": 77.3562, "road_type": "highway", "junction_p": 0.64},
    {"city": "Tiruppur", "name": "Dharapuram Rural Stretch", "lat": 11.0315, "lon": 77.3910, "road_type": "rural", "junction_p": 0.42},
    # Salem
    {"city": "Salem", "name": "Five Roads Junction", "lat": 11.6744, "lon": 78.1338, "road_type": "urban", "junction_p": 0.90},
    {"city": "Salem", "name": "Kondalampatti Bypass", "lat": 11.6194, "lon": 78.1376, "road_type": "highway", "junction_p": 0.75},
    {"city": "Salem", "name": "Omalur NH44", "lat": 11.7375, "lon": 78.0552, "road_type": "highway", "junction_p": 0.62},
    {"city": "Salem", "name": "Hasthampatti", "lat": 11.6758, "lon": 78.1642, "road_type": "urban", "junction_p": 0.76},
    {"city": "Salem", "name": "Ammapet", "lat": 11.6531, "lon": 78.1815, "road_type": "urban", "junction_p": 0.70},
    {"city": "Salem", "name": "Attur Rural Corridor", "lat": 11.6352, "lon": 78.2345, "road_type": "rural", "junction_p": 0.38},
]


def _sample_lighting(hour: int, road_type: str, rng: np.random.Generator) -> str:
    """Choose lighting condition realistically from hour and road type."""
    if 7 <= hour <= 17:
        return "day" if rng.random() > 0.03 else "night_lit"
    if hour in (6, 18):
        return str(rng.choice(["day", "night_lit", "night_unlit"], p=[0.45, 0.35, 0.20]))
    if road_type == "urban":
        return str(rng.choice(["night_lit", "night_unlit"], p=[0.74, 0.26]))
    if road_type == "highway":
        return str(rng.choice(["night_lit", "night_unlit"], p=[0.42, 0.58]))
    return str(rng.choice(["night_lit", "night_unlit"], p=[0.28, 0.72]))


def generate_synthetic_accidents(n_rows: int = 5000, seed: int = 42) -> pd.DataFrame:
    """Generate synthetic Tamil Nadu road-safety records with realistic stochastic noise."""
    rng = np.random.default_rng(seed)

    # Weighted hour distribution: peaks around morning commute and evening/night
    hour_probs = np.array([
        0.025, 0.020, 0.018, 0.018, 0.022, 0.030,
        0.042, 0.055, 0.068, 0.062, 0.048, 0.042,
        0.040, 0.040, 0.042, 0.045, 0.052, 0.065,
        0.078, 0.082, 0.072, 0.056, 0.042, 0.036,
    ])
    hour_probs = hour_probs / hour_probs.sum()

    anchor_indices = rng.integers(0, len(CORRIDOR_ANCHORS), size=n_rows)
    hours = rng.choice(np.arange(24), size=n_rows, p=hour_probs)
    days = rng.integers(0, 7, size=n_rows)
    user_types = rng.choice(["two_wheeler", "pedestrian"], size=n_rows, p=[0.69, 0.31])

    records: list[dict] = []
    for i in range(n_rows):
        anchor = CORRIDOR_ANCHORS[int(anchor_indices[i])]
        hour = int(hours[i])
        day_of_week = int(days[i])
        user_type = str(user_types[i])

        # Slight jitter around the corridor anchor
        lat = round(float(anchor["lat"] + rng.normal(0.0, 0.014)), 6)
        lon = round(float(anchor["lon"] + rng.normal(0.0, 0.014)), 6)

        # Occasional road_type variation around urban/highway transitions
        road_type = anchor["road_type"]
        if rng.random() < 0.12:
            road_type = str(rng.choice(["urban", "rural", "highway"]))

        lighting = _sample_lighting(hour, road_type, rng)

        # Weather: higher fog early morning, occasional monsoon rain
        if 4 <= hour <= 7 and rng.random() < 0.18:
            weather = "fog"
        else:
            weather = str(rng.choice(["clear", "rain", "fog"], p=[0.74, 0.19, 0.07]))

        near_junction = int(rng.random() < anchor["junction_p"])

        # Latent severity risk score (continuous, then noisy thresholding)
        risk = 0.0

        # Nighttime & visibility effects
        if lighting == "night_unlit":
            risk += 2.25
        elif lighting == "night_lit":
            risk += 0.95

        # Road type
        if road_type == "highway":
            risk += 1.25
        elif road_type == "rural":
            risk += 0.55
        else:
            risk += 0.35

        # Weather
        if weather == "rain":
            risk += 1.35
        elif weather == "fog":
            risk += 1.55

        # Junction exposure
        if near_junction == 1:
            risk += 1.10

        # Time-of-day peaks (evening peak 18-22 or late night 23-4)
        if 18 <= hour <= 22:
            risk += 0.75
        elif hour >= 23 or hour <= 4:
            risk += 1.05
        elif 8 <= hour <= 10:
            risk += 0.40

        # Weekend factor
        if day_of_week in (5, 6):
            risk += 0.30

        # Critical domain interactions
        if road_type == "highway" and lighting == "night_unlit":
            risk += 1.45
        if user_type == "pedestrian" and road_type == "highway" and lighting != "day":
            risk += 1.65
        if user_type == "two_wheeler" and weather in ("rain", "fog") and near_junction == 1:
            risk += 0.85

        # Add Gaussian noise so classes are realistically non-separable
        noisy_risk = risk + float(rng.normal(0.0, 0.95))

        if noisy_risk >= 4.45:
            severity = "high"
        elif noisy_risk >= 2.35:
            severity = "medium"
        else:
            severity = "low"

        records.append({
            "latitude": lat,
            "longitude": lon,
            "hour": hour,
            "day_of_week": day_of_week,
            "road_type": road_type,
            "lighting": lighting,
            "weather": weather,
            "near_junction": near_junction,
            "user_type": user_type,
            "severity": severity,
        })

    return pd.DataFrame(records)


def load_or_generate_data(csv_path: Path | None = None, n_rows: int = 5000) -> tuple[pd.DataFrame, bool]:
    """Load data/accidents.csv if present, otherwise generate and persist synthetic data.

    Returns (dataframe, generated_newly).
    """
    target_path = csv_path or DATA_PATH
    if target_path.exists():
        df = pd.read_csv(target_path)
        return df, False

    target_path.parent.mkdir(parents=True, exist_ok=True)
    df = generate_synthetic_accidents(n_rows=n_rows)
    df.to_csv(target_path, index=False)
    return df, True


if __name__ == "__main__":
    dataframe, created = load_or_generate_data()
    action = "Generated synthetic" if created else "Loaded existing"
    print(f"{action} dataset at {DATA_PATH} with {len(dataframe)} rows.")
    print(dataframe["severity"].value_counts().to_string())
