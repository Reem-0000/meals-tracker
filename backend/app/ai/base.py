"""Abstract interface for nutrition AI providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from app.domain.ai import InsightAnalysisResult, MealAnalysisResult
from app.domain.enums import MealCategory
from app.domain.profile import ProfileResponse
from app.domain.tracking import DaySummary, MealResponse


class AIProviderError(RuntimeError):
    """Raised when an AI provider fails to analyze a meal or generate insights."""


class AIProvider(ABC):
    """Contract implemented by AGY, Mock, and any future cloud AI providers."""

    name: str = "base"

    @abstractmethod
    async def analyze_meal(
        self,
        *,
        profile: ProfileResponse,
        category: MealCategory,
        text: str,
        photo_paths: list[Path],
        existing_meal: MealResponse | None = None,
    ) -> MealAnalysisResult:
        """Analyze a meal description/photos (or correct an existing meal) into structured JSON."""

    @abstractmethod
    async def generate_daily_insights(
        self,
        *,
        profile: ProfileResponse,
        day_summary: DaySummary,
    ) -> InsightAnalysisResult:
        """Generate personalized daily insights, nutrient gaps, and next-meal suggestions."""
