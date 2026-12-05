"""Nutrition tracking, aggregation, weight trends, and calendar services."""

from __future__ import annotations

import calendar
import datetime

from fastapi import HTTPException, status

from app.db.models import DailyInsightORM, MealORM, UserORM
from app.domain.enums import DAILY_DOZEN_TARGETS, DailyDozenKey, MealCategory
from app.domain.tracking import (
    CalendarDayMarker,
    CalendarMonthResponse,
    DailyDozenItem,
    DailyInsight,
    DaySummary,
    FoodItem,
    HabitStatusItem,
    MealCreate,
    MealResponse,
    MealUpdate,
    NutrientTotals,
    WeightPoint,
    WeightSummary,
    WeightUpsertRequest,
)
from app.repositories.tracking_repo import TrackingRepository
from app.repositories.user_repo import UserRepository


def meal_orm_to_response(meal: MealORM) -> MealResponse:
    """Convert a SQLAlchemy MealORM row into a validated Pydantic MealResponse."""
    items = [FoodItem.model_validate(i) for i in (meal.items_json or [])]
    totals = NutrientTotals.model_validate(meal.totals_json or {})
    return MealResponse(
        id=meal.id,
        log_date=meal.log_date,
        logged_time=meal.logged_time,
        category=MealCategory(meal.category),
        title=meal.title,
        notes=meal.notes,
        items=items,
        totals=totals,
        daily_dozen=dict(meal.daily_dozen_json or {}),
        ai_assumptions=meal.ai_assumptions,
        created_at=meal.created_at,
    )


def insight_orm_to_schema(row: DailyInsightORM | None) -> DailyInsight | None:
    if row is None:
        return None
    return DailyInsight(
        log_date=row.log_date,
        summary=row.summary,
        highlights=list(row.highlights_json or []),
        gaps=list(row.gaps_json or []),
        suggestions=list(row.suggestions_json or []),
        updated_at=row.updated_at,
    )


def compute_totals_from_items(items: list[FoodItem]) -> NutrientTotals:
    """Sum NutrientTotals across all food items in a meal."""
    total = NutrientTotals()
    for item in items:
        total = total.add(item.nutrients)
    return total


class TrackingService:
    """Business logic for daily dashboards, meals, weights, habits, and calendars."""

    def __init__(self, user_repo: UserRepository, tracking_repo: TrackingRepository) -> None:
        self.user_repo = user_repo
        self.tracking_repo = tracking_repo

    async def get_day_summary(self, user: UserORM, log_date: datetime.date) -> DaySummary:
        profile = await self.user_repo.get_profile(user)
        meal_rows = await self.tracking_repo.list_meals_for_date(user.id, log_date)
        habit_rows = await self.tracking_repo.list_habits_for_date(user.id, log_date)
        weight_summary = await self.get_weight_summary(user.id, log_date)
        insight_row = await self.tracking_repo.get_insight(user.id, log_date)

        meals = [meal_orm_to_response(m) for m in meal_rows]

        # Aggregate macro/micronutrients across all meals
        day_totals = NutrientTotals()
        dd_counts: dict[DailyDozenKey, float] = {k: 0.0 for k in DailyDozenKey}
        for meal in meals:
            day_totals = day_totals.add(meal.totals)
            for key_str, count in meal.daily_dozen.items():
                try:
                    dd_key = DailyDozenKey(key_str)
                    dd_counts[dd_key] = round(dd_counts[dd_key] + float(count), 2)
                except ValueError:
                    continue

        # Build Daily Dozen items & capped score
        dd_items: list[DailyDozenItem] = []
        dd_score = 0.0
        dd_max = 0
        for key, (label, target, icon) in DAILY_DOZEN_TARGETS.items():
            servings = dd_counts[key]
            dd_items.append(
                DailyDozenItem(
                    key=key,
                    label=label,
                    icon=icon,
                    servings=servings,
                    target=target,
                )
            )
            dd_score += min(servings, float(target))
            dd_max += target

        # Merge habit definitions with today's completion logs
        habit_map = {row.habit_key: row for row in habit_rows}
        habits: list[HabitStatusItem] = []
        for habit in profile.habits:
            log = habit_map.get(habit.key)
            habits.append(
                HabitStatusItem(
                    habit=habit,
                    completed=bool(log.completed) if log else False,
                    completed_at=log.completed_at if (log and log.completed) else None,
                )
            )

        return DaySummary(
            log_date=log_date,
            unit_system=profile.unit_system,
            targets=profile.targets,
            totals=day_totals,
            enable_daily_dozen=profile.enable_daily_dozen,
            daily_dozen=dd_items,
            daily_dozen_score=round(dd_score, 1),
            daily_dozen_max=dd_max,
            habits=habits,
            weight=weight_summary,
            meals=meals,
            insight=insight_orm_to_schema(insight_row),
        )

    async def get_weight_summary(self, user_id: str, as_of_date: datetime.date) -> WeightSummary:
        rows = await self.tracking_repo.list_weights_up_to(user_id, as_of_date, limit=30)
        if not rows:
            return WeightSummary()

        points = [
            WeightPoint(log_date=r.log_date, weight_kg=r.weight_kg, note=r.note) for r in rows
        ]
        latest = points[-1]
        delta_prev = (
            round(latest.weight_kg - points[-2].weight_kg, 2) if len(points) >= 2 else None
        )

        # Find point closest to 7 days prior
        seven_days_ago = as_of_date - datetime.timedelta(days=7)
        older = [p for p in points if p.log_date <= seven_days_ago]
        delta_7d = round(latest.weight_kg - older[-1].weight_kg, 2) if older else None

        return WeightSummary(
            current_kg=latest.weight_kg,
            delta_prev_kg=delta_prev,
            delta_7d_kg=delta_7d,
            recent_points=points[-14:],
        )

    async def upsert_weight(
        self,
        user_id: str,
        payload: WeightUpsertRequest,
    ) -> WeightSummary:
        await self.tracking_repo.upsert_weight(
            user_id=user_id,
            log_date=payload.log_date,
            weight_kg=payload.weight_kg,
            note=payload.note,
        )
        return await self.get_weight_summary(user_id, payload.log_date)

    async def create_meal(self, user_id: str, payload: MealCreate) -> MealResponse:
        totals = payload.totals or compute_totals_from_items(payload.items)
        meal = MealORM(
            user_id=user_id,
            log_date=payload.log_date,
            logged_time=payload.logged_time,
            category=payload.category.value,
            title=payload.title.strip(),
            notes=payload.notes.strip(),
            items_json=[i.model_dump() for i in payload.items],
            totals_json=totals.model_dump(),
            daily_dozen_json={k.value: v for k, v in payload.daily_dozen.items()},
        )
        saved = await self.tracking_repo.create_meal(meal)
        return meal_orm_to_response(saved)

    async def update_meal(
        self,
        user_id: str,
        meal_id: str,
        payload: MealUpdate,
    ) -> MealResponse:
        meal = await self.tracking_repo.get_meal(user_id, meal_id)
        if meal is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meal not found.")

        if payload.logged_time is not None:
            meal.logged_time = payload.logged_time
        if payload.category is not None:
            meal.category = payload.category.value
        if payload.title is not None:
            meal.title = payload.title.strip()
        if payload.notes is not None:
            meal.notes = payload.notes.strip()
        if payload.items is not None:
            meal.items_json = [i.model_dump() for i in payload.items]
            if payload.totals is None:
                meal.totals_json = compute_totals_from_items(payload.items).model_dump()
        if payload.totals is not None:
            meal.totals_json = payload.totals.model_dump()
        if payload.daily_dozen is not None:
            meal.daily_dozen_json = {k.value: v for k, v in payload.daily_dozen.items()}

        saved = await self.tracking_repo.save_meal(meal)
        return meal_orm_to_response(saved)

    async def delete_meal(self, user_id: str, meal_id: str) -> None:
        deleted = await self.tracking_repo.delete_meal(user_id, meal_id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meal not found.")

    async def get_calendar_month(
        self,
        user_id: str,
        year: int,
        month: int,
    ) -> CalendarMonthResponse:
        if month < 1 or month > 12 or year < 2000 or year > 2100:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid year or month.",
            )
        last_day = calendar.monthrange(year, month)[1]
        start_date = datetime.date(year, month, 1)
        end_date = datetime.date(year, month, last_day)

        meals = await self.tracking_repo.list_meals_in_range(user_id, start_date, end_date)
        weights = await self.tracking_repo.list_weights_in_range(user_id, start_date, end_date)

        cal_by_date: dict[datetime.date, float] = {}
        for m in meals:
            cal = float((m.totals_json or {}).get("calories", 0.0))
            cal_by_date[m.log_date] = round(cal_by_date.get(m.log_date, 0.0) + cal, 1)

        weight_dates = {w.log_date for w in weights}
        all_dates = sorted(set(cal_by_date.keys()) | weight_dates)

        markers = [
            CalendarDayMarker(
                log_date=d,
                has_meals=d in cal_by_date,
                has_weight=d in weight_dates,
                calories=cal_by_date.get(d, 0.0),
            )
            for d in all_dates
        ]
        return CalendarMonthResponse(year=year, month=month, days=markers)
