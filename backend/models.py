"""SQLAlchemy 2.x ORM models for SafeRide."""

from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for SafeRide ORM models."""


class Hotspot(Base):
    """Curated Tamil Nadu road-safety hotspot / junction."""

    __tablename__ = "hotspots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    city: Mapped[str] = mapped_column(String(60), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    road_type: Mapped[str] = mapped_column(String(20), nullable=False)  # urban / rural / highway
    near_junction: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    default_lighting: Mapped[str] = mapped_column(String(20), nullable=False, default="night_lit")
    recommended_action: Mapped[str] = mapped_column(String(80), nullable=False)


class ViolationRecord(Base):
    """Persisted traffic violation summary from uploaded footage."""

    __tablename__ = "violation_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    media_type: Mapped[str] = mapped_column(String(16), nullable=False)  # image | video
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    frames_analyzed: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    motorcycle_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    person_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    triple_riding_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    no_helmet_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    helmet_mode: Mapped[str] = mapped_column(String(32), nullable=False, default="demo_estimate")
    summary_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
