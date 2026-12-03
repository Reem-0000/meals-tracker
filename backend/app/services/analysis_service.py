"""Durable async AI meal analysis job runner and daily insights orchestrator."""

from __future__ import annotations

import asyncio
import base64
import binascii
import datetime
import io
import shutil
import tempfile
import uuid
from pathlib import Path

from fastapi import HTTPException, status
from PIL import Image, ImageOps, UnidentifiedImageError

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
    compute_totals_from_items,
    insight_orm_to_schema,
    meal_orm_to_response,
)

MAX_DECODED_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB raw image limit


def _save_temp_photos(tmp_dir: Path, photos: list[PhotoAttachment]) -> list[Path]:
    """Decode, validate, EXIF-orient, resize, and save meal photos into an ephemeral temp folder.

    Runs in a worker thread via `asyncio.to_thread` to avoid blocking the event loop.
    Strictly rejects corrupt or non-image payloads instead of writing raw bytes.
    """
    saved: list[Path] = []
    for idx, attachment in enumerate(photos, start=1):
        data_url = attachment.data_url
        if "," not in data_url:
            raise ValueError(f"Photo '{attachment.filename}' is missing base64 data.")
        _, b64_data = data_url.split(",", 1)
        try:
            raw = base64.b64decode(b64_data, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError(f"Photo '{attachment.filename}' contains invalid base64.") from exc

        if len(raw) > MAX_DECODED_IMAGE_BYTES:
            raise ValueError(f"Photo '{attachment.filename}' exceeds the 5 MB limit.")

        try:
            with Image.open(io.BytesIO(raw)) as img:
                img.verify()
            with Image.open(io.BytesIO(raw)) as img:
                oriented = ImageOps.exif_transpose(img)
                rgb = oriented.convert("RGB")
                rgb.thumbnail((1280, 1280))
                out_path = tmp_dir / f"meal_{idx}.jpg"
                rgb.save(out_path, format="JPEG", quality=82, optimize=True)
                saved.append(out_path)
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise ValueError(
                f"Photo '{attachment.filename}' is not a valid supported image."
            ) from exc
    return saved


class AnalysisService:
    """Coordinates durable async AI meal analysis jobs and daily insights generation."""

    def __init__(self, db_manager: DatabaseManager, ai_provider: AIProvider) -> None:
        self.db_manager = db_manager
        self.ai_provider = ai_provider
        self._tasks: set[asyncio.Task[None]] = set()

    async def shutdown(self) -> None:
        """Cancel and await any in-flight background tasks cleanly during app shutdown."""
        if not self._tasks:
            return
        pending = list(self._tasks)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        self._tasks.clear()

    async def get_job(self, user_id: str, job_id: str) -> AnalysisJobResponse:
        async with self.db_manager.session_factory() as session:
            tracking_repo = TrackingRepository(session)
            job = await tracking_repo.get_job(user_id, job_id)
            if job is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Job not found."
                )

            meal_response: MealResponse | None = None
            if job.meal_id:
                meal_orm = await tracking_repo.get_meal(user_id, job.meal_id)
                if meal_orm is not None:
                    meal_response = meal_orm_to_response(meal_orm)

            return AnalysisJobResponse(
                job_id=job.id,
                log_date=job.log_date,
                status=JobStatus(job.status),
                reply=job.reply,
                error=job.error,
                meal=meal_response,
            )

    async def enqueue_meal_analysis(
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
        async with self.db_manager.session_factory() as session:
            tracking_repo = TrackingRepository(session)
            await tracking_repo.create_job(
                job_id=job_id,
                user_id=user_id,
                log_date=payload.log_date,
            )

        task = asyncio.create_task(self._execute_meal_job(job_id, user_id, payload))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

        return AnalysisJobResponse(
            job_id=job_id,
            log_date=payload.log_date,
            status=JobStatus.QUEUED,
        )

    async def _execute_meal_job(
        self,
        job_id: str,
        user_id: str,
        payload: MealAnalysisRequest,
    ) -> None:
        tmp_dir = Path(tempfile.mkdtemp(prefix="meals_photo_"))
        try:
            async with self.db_manager.session_factory() as session:
                await TrackingRepository(session).update_job(job_id, status=JobStatus.RUNNING.value)

            photo_paths = await asyncio.to_thread(_save_temp_photos, tmp_dir, payload.photos)

            async with self.db_manager.session_factory() as session:
                user_repo = UserRepository(session)
                tracking_repo = TrackingRepository(session)
                user = await user_repo.get_by_id(user_id)
                if user is None:
                    raise AIProviderError("User account not found.")

                profile = await user_repo.get_profile(user)
                existing_orm: MealORM | None = None
                existing_response: MealResponse | None = None
                if payload.meal_id_to_fix:
                    existing_orm = await tracking_repo.get_meal(user_id, payload.meal_id_to_fix)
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

                # Reconcile meal totals directly from items so item sums and totals never drift
                reconciled_totals = compute_totals_from_items(result.items)
                logged_time = payload.logged_time or datetime.datetime.now(
                    datetime.UTC
                ).strftime("%H:%M")

                if existing_orm is not None:
                    existing_orm.title = result.title
                    existing_orm.category = result.category.value
                    existing_orm.items_json = [i.model_dump() for i in result.items]
                    existing_orm.totals_json = reconciled_totals.model_dump()
                    existing_orm.daily_dozen_json = {
                        k.value: v for k, v in result.daily_dozen.items()
                    }
                    existing_orm.ai_assumptions = result.assumptions
                    saved = await tracking_repo.save_meal(existing_orm)
                else:
                    meal_orm = MealORM(
                        user_id=user_id,
                        log_date=payload.log_date,
                        logged_time=logged_time,
                        category=result.category.value,
                        title=result.title,
                        notes=payload.text.strip()[:500],
                        items_json=[i.model_dump() for i in result.items],
                        totals_json=reconciled_totals.model_dump(),
                        daily_dozen_json={k.value: v for k, v in result.daily_dozen.items()},
                        ai_assumptions=result.assumptions,
                    )
                    saved = await tracking_repo.create_meal(meal_orm)

                await tracking_repo.update_job(
                    job_id,
                    status=JobStatus.DONE.value,
                    reply=result.reply or f"Logged {result.title}.",
                    meal_id=saved.id,
                )
        except asyncio.CancelledError:
            try:
                async with self.db_manager.session_factory() as session:
                    await TrackingRepository(session).update_job(
                        job_id,
                        status=JobStatus.ERROR.value,
                        error="Analysis cancelled because the server restarted.",
                    )
            except Exception:
                pass
            raise
        except Exception as exc:
            async with self.db_manager.session_factory() as session:
                await TrackingRepository(session).update_job(
                    job_id,
                    status=JobStatus.ERROR.value,
                    error=str(exc),
                )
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
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
                )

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
