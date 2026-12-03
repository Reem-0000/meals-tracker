"""Per-user nutrition targets, custom habits, and saved foods schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field

from .enums import HabitKind


class NutritionTargets(BaseModel):
    """Daily calorie, macro, and key micronutrient goals for a user."""

    calories: float = Field(default=2000.0, ge=800, le=6000)
    protein_g: float = Field(default=120.0, ge=20, le=400)
    carbs_g: float = Field(default=220.0, ge=20, le=700)
    fat_g: float = Field(default=65.0, ge=15, le=250)
    fiber_g: float = Field(default=30.0, ge=5, le=120)
    iron_mg: float = Field(default=18.0, ge=1, le=100)
    calcium_mg: float = Field(default=1000.0, ge=100, le=3000)
    vitamin_c_mg: float = Field(default=90.0, ge=10, le=2000)
    vitamin_d_ug: float = Field(default=15.0, ge=1, le=200)
    vitamin_b12_ug: float = Field(default=2.4, ge=0.5, le=100)
    water_glasses: int = Field(default=8, ge=1, le=20)


class CustomHabit(BaseModel):
    """User-defined 1-click supplement, water, or daily habit."""

    key: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9_-]+$")
    label: str = Field(min_length=1, max_length=60)
    icon: str = Field(default="💊", max_length=8)
    kind: HabitKind = HabitKind.SUPPLEMENT


class SavedFood(BaseModel):
    """User-saved brand, meal, or recipe that AI uses for consistent accuracy."""

    name: str = Field(min_length=1, max_length=100)
    serving: str = Field(default="1 serving", max_length=60)
    calories: float = Field(ge=0, le=5000)
    protein_g: float = Field(default=0.0, ge=0, le=500)
    carbs_g: float = Field(default=0.0, ge=0, le=500)
    fat_g: float = Field(default=0.0, ge=0, le=500)
    fiber_g: float = Field(default=0.0, ge=0, le=200)
    notes: str = Field(default="", max_length=300)


def default_habits() -> list[CustomHabit]:
    """Sensible default 1-click habits for new accounts."""
    return [
        CustomHabit(key="water_morning", label="Morning Water", icon="💧", kind=HabitKind.WATER),
        CustomHabit(key="vitamin_d", label="Vitamin D", icon="☀️", kind=HabitKind.SUPPLEMENT),
        CustomHabit(key="omega_3", label="Omega-3", icon="🐟", kind=HabitKind.SUPPLEMENT),
        CustomHabit(key="movement", label="30m Movement", icon="🏃", kind=HabitKind.SPORT),
    ]


class ProfileResponse(BaseModel):
    """Complete nutrition profile for the authenticated user."""

    display_name: str
    dietary_preferences: str = ""
    goal_summary: str = ""
    enable_daily_dozen: bool = True
    unit_system: str = "metric"
    targets: NutritionTargets = Field(default_factory=NutritionTargets)
    habits: list[CustomHabit] = Field(default_factory=default_habits)
    saved_foods: list[SavedFood] = Field(default_factory=list)


class ProfileUpdate(BaseModel):
    """Partial or full update to a user's nutrition profile."""

    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    dietary_preferences: str | None = Field(default=None, max_length=500)
    goal_summary: str | None = Field(default=None, max_length=300)
    enable_daily_dozen: bool | None = None
    unit_system: str | None = Field(default=None, pattern=r"^(metric|imperial)$")
    targets: NutritionTargets | None = None
    habits: list[CustomHabit] | None = None
    saved_foods: list[SavedFood] | None = None
