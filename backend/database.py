"""SQLite database configuration and hotspot seeding for SafeRide."""

from __future__ import annotations

from pathlib import Path
from typing import Generator
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from backend.models import Base, Hotspot

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "saferide.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 28 Tamil Nadu hotspots across Coimbatore, Pollachi, Tiruppur, and Salem
SEED_HOTSPOTS: list[dict] = [
    # Coimbatore (9)
    {"name": "Gandhipuram Omni Bus Stand", "city": "Coimbatore", "latitude": 11.0183, "longitude": 76.9685, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "install pedestrian crossing"},
    {"name": "Ukkadam Four-Road Junction", "city": "Coimbatore", "latitude": 10.9905, "longitude": 76.9616, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "install pedestrian crossing"},
    {"name": "Avinashi Rd - Hopes College", "city": "Coimbatore", "latitude": 11.0285, "longitude": 77.0246, "road_type": "highway", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "speed breaker"},
    {"name": "L&T Bypass - Neelambur", "city": "Coimbatore", "latitude": 11.0695, "longitude": 77.0894, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "add street lights"},
    {"name": "Singanallur Signal", "city": "Coimbatore", "latitude": 10.9996, "longitude": 77.0297, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "night patrol"},
    {"name": "Mettupalayam Rd - Thudiyalur", "city": "Coimbatore", "latitude": 11.0804, "longitude": 76.9412, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "add street lights"},
    {"name": "Lakshmi Mills Junction", "city": "Coimbatore", "latitude": 11.0121, "longitude": 76.9873, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "install pedestrian crossing"},
    {"name": "Eachanari Pollachi NH Curve", "city": "Coimbatore", "latitude": 10.9278, "longitude": 76.9802, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "reflective signage"},
    {"name": "Podanur Railway Gate Stretch", "city": "Coimbatore", "latitude": 10.9588, "longitude": 76.9882, "road_type": "rural", "near_junction": 0, "default_lighting": "night_unlit", "recommended_action": "add street lights"},
    # Pollachi (6)
    {"name": "Pollachi Central Bus Stand", "city": "Pollachi", "latitude": 10.6589, "longitude": 77.0087, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "install pedestrian crossing"},
    {"name": "Kinathukadavu NH83 Stretch", "city": "Pollachi", "latitude": 10.8235, "longitude": 77.0185, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "add street lights"},
    {"name": "Pollachi - Udumalpet Bypass", "city": "Pollachi", "latitude": 10.6425, "longitude": 77.0412, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "reflective signage"},
    {"name": "Mahalingapuram Roundana", "city": "Pollachi", "latitude": 10.6691, "longitude": 77.0178, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "speed breaker"},
    {"name": "Anaimalai Coconut Market Rd", "city": "Pollachi", "latitude": 10.6145, "longitude": 76.9688, "road_type": "rural", "near_junction": 0, "default_lighting": "night_unlit", "recommended_action": "reflective signage"},
    {"name": "Negamam Crossroads", "city": "Pollachi", "latitude": 10.7422, "longitude": 77.1105, "road_type": "rural", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "speed breaker"},
    # Tiruppur (6)
    {"name": "Avinashi NH544 Flyover Approach", "city": "Tiruppur", "latitude": 11.1924, "longitude": 77.2688, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "add street lights"},
    {"name": "Pushpa Theatre Junction", "city": "Tiruppur", "latitude": 11.1161, "longitude": 77.3396, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "install pedestrian crossing"},
    {"name": "Kangayam Rd Knitwear Hub", "city": "Tiruppur", "latitude": 11.0912, "longitude": 77.3672, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "night patrol"},
    {"name": "Palladam Rd Industrial Strip", "city": "Tiruppur", "latitude": 11.0558, "longitude": 77.3264, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "add street lights"},
    {"name": "Perumanallur NH544 Exit", "city": "Tiruppur", "latitude": 11.2131, "longitude": 77.3562, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "reflective signage"},
    {"name": "Dharapuram Rural Stretch", "city": "Tiruppur", "latitude": 11.0315, "longitude": 77.3910, "road_type": "rural", "near_junction": 0, "default_lighting": "night_unlit", "recommended_action": "speed breaker"},
    # Salem (7)
    {"name": "Five Roads Junction", "city": "Salem", "latitude": 11.6744, "longitude": 78.1338, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "install pedestrian crossing"},
    {"name": "Kondalampatti NH44 Bypass", "city": "Salem", "latitude": 11.6194, "longitude": 78.1376, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "add street lights"},
    {"name": "Omalur NH44 Interchange", "city": "Salem", "latitude": 11.7375, "longitude": 78.0552, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "reflective signage"},
    {"name": "Hasthampatti Roundana", "city": "Salem", "latitude": 11.6758, "longitude": 78.1642, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "night patrol"},
    {"name": "Ammapet Main Corridor", "city": "Salem", "latitude": 11.6531, "longitude": 78.1815, "road_type": "urban", "near_junction": 1, "default_lighting": "night_lit", "recommended_action": "speed breaker"},
    {"name": "Seelanaickenpatti Bypass", "city": "Salem", "latitude": 11.6228, "longitude": 78.1724, "road_type": "highway", "near_junction": 1, "default_lighting": "night_unlit", "recommended_action": "night patrol"},
    {"name": "Attur Rural Corridor", "city": "Salem", "latitude": 11.6352, "longitude": 78.2345, "road_type": "rural", "near_junction": 0, "default_lighting": "night_unlit", "recommended_action": "reflective signage"},
]


def init_db() -> None:
    """Create tables and seed Tamil Nadu hotspots if the table is empty."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = db.scalar(select(Hotspot.id).limit(1))
        if existing is None:
            db.add_all([Hotspot(**item) for item in SEED_HOTSPOTS])
            db.commit()


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
