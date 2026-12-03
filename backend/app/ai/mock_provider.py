"""Deterministic offline Mock AI provider for testing and local UI development."""

from __future__ import annotations

from pathlib import Path

from app.ai.base import AIProvider
from app.domain.ai import InsightAnalysisResult, MealAnalysisResult
from app.domain.enums import DailyDozenKey, MealCategory
from app.domain.profile import ProfileResponse
from app.domain.tracking import DaySummary, FoodItem, MealResponse, NutrientTotals


class MockAIProvider(AIProvider):
    """Returns realistic, deterministic nutrition estimates without external AI calls."""

    name = "mock"

    async def analyze_meal(
        self,
        *,
        profile: ProfileResponse,
        category: MealCategory,
        text: str,
        photo_paths: list[Path],
        existing_meal: MealResponse | None = None,
    ) -> MealAnalysisResult:
        label = text.strip()[:60] if text.strip() else f"Photo {category.value.title()}"
        if existing_meal is not None:
            title = f"{existing_meal.title} (Updated)"
            calories = max(50.0, existing_meal.totals.calories + 40.0)
        else:
            title = label.capitalize()
            calories = 420.0 if category != MealCategory.SNACK else 180.0

        nutrients = NutrientTotals(
            calories=calories,
            protein_g=round(calories * 0.06, 1),
            carbs_g=round(calories * 0.11, 1),
            fat_g=round(calories * 0.032, 1),
            fiber_g=8.5,
            iron_mg=3.6,
            calcium_mg=180.0,
            vitamin_c_mg=28.0,
            vitamin_d_ug=1.5,
            vitamin_b12_ug=0.8,
        )
        item = FoodItem(
            name=title,
            portion="1 standard serving" + (f" ({len(photo_paths)} photo)" if photo_paths else ""),
            nutrients=nutrients,
        )
        return MealAnalysisResult(
            title=title,
            category=category,
            items=[item],
            totals=nutrients,
            daily_dozen={
                DailyDozenKey.GREENS: 1.0,
                DailyDozenKey.WHOLE_GRAINS: 1.0,
            },
            assumptions=(
                "Estimated using offline MockAIProvider (set AI_PROVIDER=agy for live AI)."
            ),
            reply=f"Logged {title} (~{int(calories)} kcal, {nutrients.protein_g}g protein).",
        )

    async def generate_daily_insights(
        self,
        *,
        profile: ProfileResponse,
        day_summary: DaySummary,
    ) -> InsightAnalysisResult:
        remaining_cal = max(0, int(day_summary.targets.calories - day_summary.totals.calories))
        remaining_pro = max(
            0, round(day_summary.targets.protein_g - day_summary.totals.protein_g, 1)
        )
        protein_val = day_summary.totals.protein_g
        protein_tgt = day_summary.targets.protein_g
        return InsightAnalysisResult(
            summary=(
                f"You've logged {int(day_summary.totals.calories)} kcal across "
                f"{len(day_summary.meals)} meal(s) today, with {remaining_cal} kcal remaining."
            ),
            highlights=[
                f"Protein logged: {protein_val}g / {protein_tgt}g",
                f"Fiber logged: {day_summary.totals.fiber_g}g / {day_summary.targets.fiber_g}g",
            ],
            gaps=[
                f"About {remaining_pro}g protein remaining to hit your daily target.",
            ]
            if remaining_pro > 10
            else ["Protein target is right on track!"],
            suggestions=[
                "Pair iron-rich plant foods with vitamin C (citrus or peppers) for absorption.",
                "Add a serving of berries or leafy greens to boost your Daily Dozen score.",
            ],
        )
