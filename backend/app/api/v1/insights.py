"""AI daily insights endpoints."""

from __future__ import annotations

import datetime

from fastapi import APIRouter, Depends

from app.api.deps import get_analysis_service, get_current_user, get_tracking_repo
from app.db.models import UserORM
from app.domain.tracking import DailyInsight
from app.repositories.tracking_repo import TrackingRepository
from app.services.analysis_service import AnalysisService
from app.services.tracking_service import insight_orm_to_schema

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("/{log_date}", response_model=DailyInsight | None)
async def get_daily_insight(
    log_date: datetime.date,
    current_user: UserORM = Depends(get_current_user),
    tracking_repo: TrackingRepository = Depends(get_tracking_repo),
) -> DailyInsight | None:
    row = await tracking_repo.get_insight(current_user.id, log_date)
    return insight_orm_to_schema(row)


@router.post("/{log_date}/generate", response_model=DailyInsight)
async def generate_daily_insight(
    log_date: datetime.date,
    current_user: UserORM = Depends(get_current_user),
    analysis_service: AnalysisService = Depends(get_analysis_service),
) -> DailyInsight:
    return await analysis_service.generate_daily_insights(current_user.id, log_date)
