"""Repository for meals, weight logs, habit logs, insights, and durable AI jobs."""

from __future__ import annotations

import datetime

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AnalysisJobORM, DailyInsightORM, HabitLogORM, MealORM, WeightLogORM


class TrackingRepository:
    """User-scoped persistence operations for all daily tracking entities."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # --- Meals ---

    async def list_meals_for_date(self, user_id: str, log_date: datetime.date) -> list[MealORM]:
        stmt = (
            select(MealORM)
            .where(and_(MealORM.user_id == user_id, MealORM.log_date == log_date))
            .order_by(MealORM.logged_time.asc(), MealORM.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_meals_in_range(
        self,
        user_id: str,
        start_date: datetime.date,
        end_date: datetime.date,
    ) -> list[MealORM]:
        stmt = (
            select(MealORM)
            .where(
                and_(
                    MealORM.user_id == user_id,
                    MealORM.log_date >= start_date,
                    MealORM.log_date <= end_date,
                )
            )
            .order_by(MealORM.log_date.asc(), MealORM.logged_time.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_meal(self, user_id: str, meal_id: str) -> MealORM | None:
        stmt = select(MealORM).where(and_(MealORM.id == meal_id, MealORM.user_id == user_id))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_meal(self, meal: MealORM) -> MealORM:
        self.session.add(meal)
        await self.session.commit()
        await self.session.refresh(meal)
        return meal

    async def save_meal(self, meal: MealORM) -> MealORM:
        await self.session.commit()
        await self.session.refresh(meal)
        return meal

    async def delete_meal(self, user_id: str, meal_id: str) -> bool:
        meal = await self.get_meal(user_id, meal_id)
        if meal is None:
            return False
        await self.session.delete(meal)
        await self.session.commit()
        return True

    # --- Weight ---

    async def upsert_weight(
        self,
        user_id: str,
        log_date: datetime.date,
        weight_kg: float,
        note: str = "",
    ) -> WeightLogORM:
        stmt = select(WeightLogORM).where(
            and_(WeightLogORM.user_id == user_id, WeightLogORM.log_date == log_date)
        )
        result = await self.session.execute(stmt)
        row = result.scalar_one_or_none()
        if row is None:
            row = WeightLogORM(
                user_id=user_id,
                log_date=log_date,
                weight_kg=round(weight_kg, 2),
                note=note.strip(),
            )
            self.session.add(row)
        else:
            row.weight_kg = round(weight_kg, 2)
            row.note = note.strip()
        await self.session.commit()
        await self.session.refresh(row)
        return row

    async def list_weights_up_to(
        self,
        user_id: str,
        end_date: datetime.date,
        limit: int = 30,
    ) -> list[WeightLogORM]:
        stmt = (
            select(WeightLogORM)
            .where(and_(WeightLogORM.user_id == user_id, WeightLogORM.log_date <= end_date))
            .order_by(WeightLogORM.log_date.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        rows = list(result.scalars().all())
        rows.reverse()
        return rows

    async def list_weights_in_range(
        self,
        user_id: str,
        start_date: datetime.date,
        end_date: datetime.date,
    ) -> list[WeightLogORM]:
        stmt = (
            select(WeightLogORM)
            .where(
                and_(
                    WeightLogORM.user_id == user_id,
                    WeightLogORM.log_date >= start_date,
                    WeightLogORM.log_date <= end_date,
                )
            )
            .order_by(WeightLogORM.log_date.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # --- Habits ---

    async def list_habits_for_date(
        self,
        user_id: str,
        log_date: datetime.date,
    ) -> list[HabitLogORM]:
        stmt = select(HabitLogORM).where(
            and_(HabitLogORM.user_id == user_id, HabitLogORM.log_date == log_date)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def set_habit(
        self,
        user_id: str,
        log_date: datetime.date,
        habit_key: str,
        completed: bool,
    ) -> HabitLogORM:
        stmt = select(HabitLogORM).where(
            and_(
                HabitLogORM.user_id == user_id,
                HabitLogORM.log_date == log_date,
                HabitLogORM.habit_key == habit_key,
            )
        )
        result = await self.session.execute(stmt)
        row = result.scalar_one_or_none()
        now = datetime.datetime.now(datetime.UTC)
        if row is None:
            row = HabitLogORM(
                user_id=user_id,
                log_date=log_date,
                habit_key=habit_key,
                completed=completed,
                completed_at=now,
            )
            self.session.add(row)
        else:
            row.completed = completed
            row.completed_at = now
        await self.session.commit()
        await self.session.refresh(row)
        return row

    # --- Insights ---

    async def get_insight(
        self,
        user_id: str,
        log_date: datetime.date,
    ) -> DailyInsightORM | None:
        stmt = select(DailyInsightORM).where(
            and_(DailyInsightORM.user_id == user_id, DailyInsightORM.log_date == log_date)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def upsert_insight(
        self,
        *,
        user_id: str,
        log_date: datetime.date,
        summary: str,
        highlights: list[str],
        gaps: list[str],
        suggestions: list[str],
    ) -> DailyInsightORM:
        row = await self.get_insight(user_id, log_date)
        if row is None:
            row = DailyInsightORM(
                user_id=user_id,
                log_date=log_date,
                summary=summary,
                highlights_json=highlights,
                gaps_json=gaps,
                suggestions_json=suggestions,
            )
            self.session.add(row)
        else:
            row.summary = summary
            row.highlights_json = highlights
            row.gaps_json = gaps
            row.suggestions_json = suggestions
            row.updated_at = datetime.datetime.now(datetime.UTC)
        await self.session.commit()
        await self.session.refresh(row)
        return row

    # --- Analysis Jobs ---

    async def create_job(
        self,
        *,
        job_id: str,
        user_id: str,
        log_date: datetime.date,
    ) -> AnalysisJobORM:
        job = AnalysisJobORM(
            id=job_id,
            user_id=user_id,
            log_date=log_date,
            status="queued",
        )
        self.session.add(job)
        await self.session.commit()
        await self.session.refresh(job)
        return job

    async def get_job(self, user_id: str, job_id: str) -> AnalysisJobORM | None:
        stmt = select(AnalysisJobORM).where(
            and_(AnalysisJobORM.id == job_id, AnalysisJobORM.user_id == user_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_job(
        self,
        job_id: str,
        *,
        status: str,
        reply: str = "",
        error: str = "",
        meal_id: str | None = None,
    ) -> None:
        job = await self.session.get(AnalysisJobORM, job_id)
        if job is None:
            return
        job.status = status
        job.reply = reply
        job.error = error
        job.meal_id = meal_id
        job.updated_at = datetime.datetime.now(datetime.UTC)
        await self.session.commit()
