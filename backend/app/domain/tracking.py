"""Core tracking schemas: meals, nutrients, weight, habits, calendar, and insights."""

from __future__ import annotations

import datetime

from pydantic import BaseModel, ConfigDict, Field

from .enums import DailyDozenKey, MealCategory
from .profile import CustomHabit, NutritionTargets


class NutrientTotals(BaseModel):
    """Macro and key micronutrient values for an item, meal, or full day."""

    calories: float = Field(default=0.0, ge=0)
    protein_g: float = Field(default=0.0, ge=0)
    carbs_g: float = Field(default=0.0, ge=0)
    fat_g: float = Field(default=0.0, ge=0)
    fiber_g: float = Field(default=0.0, ge=0)
    iron_mg: float = Field(default=0.0, ge=0)
    calcium_mg: float = Field(default=0.0, ge=0)
    vitamin_c_mg: float = Field(default=0.0, ge=0)
    vitamin_d_ug: float = Field(default=0.0, ge=0)
    vitamin_b12_ug: float = Field(default=0.0, ge=0)

    def add(self, other: NutrientTotals) -> NutrientTotals:
        """Return the element-wise sum of two NutrientTotals."""
        return NutrientTotals(
            calories=round(self.calories + other.calories, 1),
            protein_g=round(self.protein_g + other.protein_g, 1),
            carbs_g=round(self.carbs_g + other.carbs_g, 1),
            fat_g=round(self.fat_g + other.fat_g, 1),
            fiber_g=round(self.fiber_g + other.fiber_g, 1),
            iron_mg=round(self.iron_mg + other.iron_mg, 2),
            calcium_mg=round(self.calcium_mg + other.calcium_mg, 1),
            vitamin_c_mg=round(self.vitamin_c_mg + other.vitamin_c_mg, 1),
            vitamin_d_ug=round(self.vitamin_d_ug + other.vitamin_d_ug, 2),
            vitamin_b12_ug=round(self.vitamin_b12_ug + other.vitamin_b12_ug, 2),
        )


class FoodItem(BaseModel):
    """Individual food item inside a meal."""

    name: str = Field(min_length=1, max_length=140)
    portion: str = Field(default="1 serving", max_length=80)
    nutrients: NutrientTotals = Field(default_factory=NutrientTotals)


class MealCreate(BaseModel):
    """Manual creation payload for a meal entry."""

    log_date: datetime.date
    logged_time: str = Field(default="12:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    category: MealCategory = MealCategory.LUNCH
    title: str = Field(min_length=1, max_length=160)
    notes: str = Field(default="", max_length=500)
    items: list[FoodItem] = Field(default_factory=list)
    totals: NutrientTotals | None = None
    daily_dozen: dict[DailyDozenKey, float] = Field(default_factory=dict)


class MealUpdate(BaseModel):
    """Update payload for an existing meal."""

    logged_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    category: MealCategory | None = None
    title: str | None = Field(default=None, min_length=1, max_length=160)
    notes: str | None = Field(default=None, max_length=500)
    items: list[FoodItem] | None = None
    totals: NutrientTotals | None = None
    daily_dozen: dict[DailyDozenKey, float] | None = None


class MealResponse(BaseModel):
    """Persisted meal returned to the client."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    log_date: datetime.date
    logged_time: str
    category: MealCategory
    title: str
    notes: str
    items: list[FoodItem]
    totals: NutrientTotals
    daily_dozen: dict[str, float]
    ai_assumptions: str = ""
    created_at: datetime.datetime


class WeightUpsertRequest(BaseModel):
    """Create or update a daily weight measurement."""

    log_date: datetime.date
    weight_kg: float = Field(ge=20.0, le=350.0)
    note: str = Field(default="", max_length=200)


class WeightPoint(BaseModel):
    """Single date/weight datapoint for trend sparklines."""

    log_date: datetime.date
    weight_kg: float
    note: str = ""


class WeightSummary(BaseModel):
    """Daily weight snapshot plus recent trend statistics."""

    current_kg: float | None = None
    delta_prev_kg: float | None = None
    delta_7d_kg: float | None = None
    recent_points: list[WeightPoint] = Field(default_factory=list)


class HabitToggleRequest(BaseModel):
    """Toggle a 1-click habit for a specific date."""

    log_date: datetime.date
    habit_key: str = Field(min_length=1, max_length=40)
    completed: bool


class HabitStatusItem(BaseModel):
    """Combined habit definition and completion state for a day."""

    habit: CustomHabit
    completed: bool
    completed_at: datetime.datetime | None = None


class DailyDozenItem(BaseModel):
    """Progress on a single Daily Dozen category."""

    key: DailyDozenKey
    label: str
    icon: str
    servings: float
    target: int


class DailyInsight(BaseModel):
    """AI-generated daily nutrition insights and next-meal suggestions."""

    log_date: datetime.date
    summary: str = ""
    highlights: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    updated_at: datetime.datetime | None = None


class DaySummary(BaseModel):
    """Complete dashboard payload for a single day (Today tab)."""

    log_date: datetime.date
    unit_system: str = "metric"
    targets: NutritionTargets
    totals: NutrientTotals
    enable_daily_dozen: bool
    daily_dozen: list[DailyDozenItem]
    daily_dozen_score: float
    daily_dozen_max: int
    habits: list[HabitStatusItem]
    weight: WeightSummary
    meals: list[MealResponse]
    insight: DailyInsight | None = None


class CalendarDayMarker(BaseModel):
    """Compact calendar indicator for a single day."""

    log_date: datetime.date
    has_meals: bool
    has_weight: bool
    calories: float = 0.0


class CalendarMonthResponse(BaseModel):
    """Month-level markers for the calendar date picker."""

    year: int
    month: int
    days: list[CalendarDayMarker]
