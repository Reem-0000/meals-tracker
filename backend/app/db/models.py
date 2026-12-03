"""SQLAlchemy 2.0 async ORM models for multi-user nutrition tracking."""

from __future__ import annotations

import datetime
import uuid
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _uuid() -> str:
    return uuid.uuid4().hex


def _utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


class UserORM(Base):
    """Registered user account."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    profile: Mapped[UserProfileORM | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class UserProfileORM(Base):
    """Per-user nutrition targets, custom habits, and saved foods."""

    __tablename__ = "user_profiles"

    user_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    dietary_preferences: Mapped[str] = mapped_column(Text, default="", nullable=False)
    goal_summary: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    enable_daily_dozen: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    unit_system: Mapped[str] = mapped_column(String(16), default="metric", nullable=False)
    targets_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    habits_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    saved_foods_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[UserORM] = relationship(back_populates="profile")


class MealORM(Base):
    """Individual logged meal or activity entry."""

    __tablename__ = "meals"
    __table_args__ = (Index("ix_meals_user_date", "user_id", "log_date"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    log_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    logged_time: Mapped[str] = mapped_column(String(5), default="12:00", nullable=False)
    category: Mapped[str] = mapped_column(String(24), default="lunch", nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    items_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    totals_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    daily_dozen_json: Mapped[dict[str, float]] = mapped_column(JSON, default=dict, nullable=False)
    ai_assumptions: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class WeightLogORM(Base):
    """Daily body weight measurement (one per user per date)."""

    __tablename__ = "weight_logs"
    __table_args__ = (
        UniqueConstraint("user_id", "log_date", name="uq_weight_user_date"),
        Index("ix_weight_user_date", "user_id", "log_date"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    log_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    note: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class HabitLogORM(Base):
    """Daily 1-click habit completion (one row per user, date, habit_key)."""

    __tablename__ = "habit_logs"
    __table_args__ = (
        UniqueConstraint("user_id", "log_date", "habit_key", name="uq_habit_user_date_key"),
        Index("ix_habit_user_date", "user_id", "log_date"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    log_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    habit_key: Mapped[str] = mapped_column(String(40), nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    completed_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class DailyInsightORM(Base):
    """Cached AI-generated daily nutrition insights."""

    __tablename__ = "daily_insights"
    __table_args__ = (UniqueConstraint("user_id", "log_date", name="uq_insight_user_date"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    log_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    highlights_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    gaps_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    suggestions_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class AnalysisJobORM(Base):
    """Durable record of an asynchronous AI meal analysis job."""

    __tablename__ = "analysis_jobs"
    __table_args__ = (Index("ix_analysis_jobs_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    log_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="queued", nullable=False)
    reply: Mapped[str] = mapped_column(Text, default="", nullable=False)
    error: Mapped[str] = mapped_column(Text, default="", nullable=False)
    meal_id: Mapped[str | None] = mapped_column(
        String(32), ForeignKey("meals.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
