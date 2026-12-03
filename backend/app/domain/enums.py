"""Shared enums across domain models and database layers."""

from __future__ import annotations

from enum import StrEnum


class MealCategory(StrEnum):
    """Supported meal and activity entry categories."""

    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    SNACK = "snack"
    DRINK = "drink"
    SPORT = "sport"


class HabitKind(StrEnum):
    """Types of quick-tap daily habits."""

    SUPPLEMENT = "supplement"
    WATER = "water"
    SPORT = "sport"
    CUSTOM = "custom"


class JobStatus(StrEnum):
    """Lifecycle status for async AI analysis jobs."""

    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    ERROR = "error"


class DailyDozenKey(StrEnum):
    """Dr. Greger's Daily Dozen categories."""

    BEANS = "beans"
    BERRIES = "berries"
    OTHER_FRUITS = "other_fruits"
    CRUCIFEROUS = "cruciferous"
    GREENS = "greens"
    OTHER_VEGETABLES = "other_vegetables"
    FLAXSEEDS = "flaxseeds"
    NUTS_SEEDS = "nuts_seeds"
    HERBS_SPICES = "herbs_spices"
    WHOLE_GRAINS = "whole_grains"
    BEVERAGES = "beverages"
    EXERCISE = "exercise"


DAILY_DOZEN_TARGETS: dict[DailyDozenKey, tuple[str, int, str]] = {
    DailyDozenKey.BEANS: ("Beans", 3, "🫘"),
    DailyDozenKey.BERRIES: ("Berries", 1, "🫐"),
    DailyDozenKey.OTHER_FRUITS: ("Other Fruits", 3, "🍎"),
    DailyDozenKey.CRUCIFEROUS: ("Cruciferous", 1, "🥦"),
    DailyDozenKey.GREENS: ("Greens", 2, "🥬"),
    DailyDozenKey.OTHER_VEGETABLES: ("Other Veg", 2, "🥕"),
    DailyDozenKey.FLAXSEEDS: ("Flaxseeds", 1, "🌾"),
    DailyDozenKey.NUTS_SEEDS: ("Nuts & Seeds", 1, "🥜"),
    DailyDozenKey.HERBS_SPICES: ("Herbs & Spices", 1, "🌿"),
    DailyDozenKey.WHOLE_GRAINS: ("Whole Grains", 3, "🍞"),
    DailyDozenKey.BEVERAGES: ("Beverages", 5, "💧"),
    DailyDozenKey.EXERCISE: ("Exercise", 1, "🏃"),
}
