"""Async AI meal analysis job runner and daily insights orchestrator."""

from __future__ import annotations

import asyncio
import base64
import datetime
import io
import shutil
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, status
from PIL import Image, ImageOps

from app.ai.base import AIProvider, AIProviderError
from app.core.database import DatabaseManager
from app.db.models import MealORM
from app.domain.ai import AnalysisJobResponse, MealAnalysisRequest, PhotoAttachment
from app.domain.enums import JobStatus
from app.domain.tracking import DailyInsight, MealResponse
from app.repositories.tracking_repo import TrackingRepository
from app.repositories.user_repo import UserRepository
from app.services.tracking_service import (
    TrackingService,
    insight_orm_to_schema,
    meal_orm_to_response,
)


def _save_temp_photos(tmp_dir: Path, photos: list[PhotoAttachment]) -> list[Path]:
    """Decode, EXIF-orient, resize, and save meal photos into an ephemeral temp folder."""
    saved: list[Path] = []
    for idx, attachment in enumerate(photos, start=1):
        data_url = attachment.data_url
        if "," not in data_url:
            continue
        header, b64_data = data_url.split(",", 1)
        raw = base64.b64decode(b64_data)

        try:
            img = Image.open(io.BytesIO(raw))
            img = ImageOps.exif_transpose(img)
            img = img.convert("RGB")
            img.thumbnail((1280, 1280))
            out_path = tmp_dir / f"meal_{idx}.jpg"
            img.save(out_path, format="JPEG", quality=82, optimize=True)
            saved.append(out_path)
            continue
        except Exception:
            ext = ".png" if "png" in header else ".webp" if "webp" in header else ".jpg"
            out_path = tmp_dir / f"meal_{idx}{ext}"
            out_path.write_bytes(raw)
            saved.append(out_path)
    return saved


@dataclass
class _JobState:
    job_id: str
    user_id: str
    log_date: datetime.date
    status: JobStatus = JobStatus.QUEUED
    reply: str = ""
    error: str = ""
    meal: MealResponse | None = None


class AnalysisService:
    """Coordinates async AI meal analysis jobs and daily insights generation."""

    def __init__(self, db_manager: DatabaseManager, ai_provider: AIProvider) -> None:
        self.db_manager = db_manager
        self.ai_provider = ai_provider
        self._jobs: dict[str, _JobState] = {}
        self._tasks: set[asyncio.Task[None]] = set()

    def get_job(self, user_id: str, job_id: str) -> AnalysisJobResponse:
        job = self._jobs.get(job_id)
        if job is None or job.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
        return AnalysisJobResponse(
            job_id=job.job_id,
            log_date=job.log_date,
            status=job.status,
            reply=job.reply,
            error=job.error,
            meal=job.meal,
        )

    def enqueue_meal_analysis(
        self,
        user_id: str,
        payload: MealAnalysisRequest,
    ) -> AnalysisJobResponse:
        if not payload.text.strip() and not payload.photos:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Provide a meal description or at least one photo.",
            )

        job_id = uuid.uuid4().hex[:12]
        state = _JobState(job_id=job_id, user_id=user_id, log_date=payload.log_date)
        self._jobs[job_id] = state

        task = asyncio.create_task(self._execute_meal_job(state, payload))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

        return AnalysisJobResponse(
            job_id=job_id,
            log_date=payload.log_date,
            status=state.status,
        )

    async def _execute_meal_job(
        self,
        state: _JobState,
        payload: MealAnalysisRequest,
    ) -> None:
        state.status = JobStatus.RUNNING
        tmp_dir = Path(tempfile.mkdtemp(prefix="meals_photo_"))
        try:
            photo_paths = _save_temp_photos(tmp_dir, payload.photos)

            async with self.db_manager.session_factory() as session:
                user_repo = UserRepository(session)
                tracking_repo = TrackingRepository(session)
                user = await user_repo.get_by_id(state.user_id)
                if user is None:
                    raise AIProviderError("User account not found.")

                profile = await user_repo.get_profile(user)
                existing_orm: MealORM | None = None
                existing_response: MealResponse | None = None
                if payload.meal_id_to_fix:
                    existing_orm = await tracking_repo.get_meal(
                        state.user_id, payload.meal_id_to_fix
                    )
                    if existing_orm is None:
                        raise AIProviderError("Target meal to fix was not found.")
                    existing_response = meal_orm_to_response(existing_orm)

                result = await self.ai_provider.analyze_meal(
                    profile=profile,
                    category=payload.category,
                    text=payload.text,
                    photo_paths=photo_paths,
                    existing_meal=existing_response,
                )

                now_hhmm = payload.logged_time or datetime.datetime.now().strftime("%H:%M")
                if existing_orm is not None:
                    existing_orm.title = result.title
                    existing_orm.category = result.category.value
                    existing_orm.items_json = [i.model_dump() for i in result.items]
                    existing_orm.totals_json = result.totals.model_dump()
                    existing_orm.daily_dozen_json = {
                        k.value: v for k, v in result.daily_dozen.items()
                    }
                    existing_orm.ai_assumptions = result.assumptions
                    saved = await tracking_repo.save_meal(existing_orm)
                else:
                    meal_orm = MealORM(
                        user_id=state.user_id,
                        log_date=payload.log_date,
                        logged_time=now_hhmm,
                        category=result.category.value,
                        title=result.title,
                        notes=payload.text.strip()[:500],
                        items_json=[i.model_dump() for i in result.items],
                        totals_json=result.totals.model_dump(),
                        daily_dozen_json={k.value: v for k, v in result.daily_dozen.items()},
                        ai_assumptions=result.assumptions,
                    )
                    saved = await tracking_repo.create_meal(meal_orm)

                state.meal = meal_orm_to_response(saved)
                state.reply = result.reply or f"Logged {result.title}."
                state.status = JobStatus.DONE
        except Exception as exc:
            state.status = JobStatus.ERROR
            state.error = str(exc)
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    async def generate_daily_insights(
        self,
        user_id: str,
        log_date: datetime.date,
    ) -> DailyInsight:
        async with self.db_manager.session_factory() as session:
            user_repo = UserRepository(session)
            tracking_repo = TrackingRepository(session)
            user = await user_repo.get_by_id(user_id)
            if user is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

            profile = await user_repo.get_profile(user)
            tracking_service = TrackingService(user_repo, tracking_repo)
            summary = await tracking_service.get_day_summary(user, log_date)

            try:
                ai_result = await self.ai_provider.generate_daily_insights(
                    profile=profile,
                    day_summary=summary,
                )
            except AIProviderError as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=str(exc),
                ) from exc

            saved = await tracking_repo.upsert_insight(
                user_id=user_id,
                log_date=log_date,
                summary=ai_result.summary,
                highlights=ai_result.highlights,
                gaps=ai_result.gaps,
                suggestions=ai_result.suggestions,
            )
            result = insight_orm_to_schema(saved)
            assert result is not None
            return result
