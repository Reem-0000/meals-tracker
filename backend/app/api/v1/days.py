"""Daily summary and calendar month marker endpoints."""

from __future__ import annotations

import datetime

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_tracking_service
from app.db.models import UserORM
from app.domain.tracking import CalendarMonthResponse, DaySummary
from app.services.tracking_service import TrackingService

router = APIRouter(prefix="/days", tags=["days"])


@router.get("/calendar/{year}/{month}", response_model=CalendarMonthResponse)
async def get_calendar_month(
    year: int,
    month: int,
    current_user: UserORM = Depends(get_current_user),
    tracking_service: TrackingService = Depends(get_tracking_service),
) -> CalendarMonthResponse:
    return await tracking_service.get_calendar_month(current_user.id, year, month)


@router.get("/{log_date}", response_model=DaySummary)
async def get_day_summary(
    log_date: datetime.date,
    current_user: UserORM = Depends(get_current_user),
    tracking_service: TrackingService = Depends(get_tracking_service),
) -> DaySummary:
    return await tracking_service.get_day_summary(current_user, log_date)
