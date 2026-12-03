"""Pydantic schemas for AI meal analysis, corrections, and async job tracking."""

from __future__ import annotations

import datetime

from pydantic import BaseModel, Field

from .enums import DailyDozenKey, JobStatus, MealCategory
from .tracking import FoodItem, MealResponse, NutrientTotals


class PhotoAttachment(BaseModel):
    """Base64 data URL image uploaded from camera or gallery."""

    filename: str = Field(default="meal.jpg", max_length=120)
    data_url: str = Field(min_length=20)


class MealAnalysisRequest(BaseModel):
    """Request to analyze a meal (text + optional photos) or refine an existing meal."""

    log_date: datetime.date
    logged_time: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    category: MealCategory = MealCategory.LUNCH
    text: str = Field(default="", max_length=2000)
    photos: list[PhotoAttachment] = Field(default_factory=list, max_length=4)
    meal_id_to_fix: str | None = Field(
        default=None,
        description="If set, treats this request as an AI correction to an existing meal.",
    )


class MealAnalysisResult(BaseModel):
    """Strict structured JSON schema returned by the AI provider for a meal."""

    title: str = Field(min_length=1, max_length=160)
    category: MealCategory
    items: list[FoodItem] = Field(min_length=1)
    totals: NutrientTotals
    daily_dozen: dict[DailyDozenKey, float] = Field(default_factory=dict)
    assumptions: str = Field(default="", max_length=600)
    reply: str = Field(default="", max_length=800)


class InsightAnalysisResult(BaseModel):
    """Structured JSON schema returned by the AI provider for daily insights."""

    summary: str = Field(min_length=1, max_length=500)
    highlights: list[str] = Field(default_factory=list, max_length=5)
    gaps: list[str] = Field(default_factory=list, max_length=5)
    suggestions: list[str] = Field(default_factory=list, max_length=5)


class AnalysisJobResponse(BaseModel):
    """Status snapshot for an asynchronous AI meal analysis job."""

    job_id: str
    log_date: datetime.date
    status: JobStatus
    reply: str = ""
    error: str = ""
    meal: MealResponse | None = None
