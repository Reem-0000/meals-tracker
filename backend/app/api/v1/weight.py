"""Daily weight logging and trend endpoints."""

from __future__ import annotations

import datetime

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_user, get_tracking_service
from app.db.models import UserORM
from app.domain.tracking import WeightSummary, WeightUpsertRequest
from app.services.tracking_service import TrackingService

router = APIRouter(prefix="/weight", tags=["weight"])


@router.post("", response_model=WeightSummary)
async def upsert_weight(
    payload: WeightUpsertRequest,
    current_user: UserORM = Depends(get_current_user),
    tracking_service: TrackingService = Depends(get_tracking_service),
) -> WeightSummary:
    return await tracking_service.upsert_weight(current_user.id, payload)


@router.get("", response_model=WeightSummary)
async def get_weight_summary(
    as_of: datetime.date | None = Query(default=None),
    current_user: UserORM = Depends(get_current_user),
    tracking_service: TrackingService = Depends(get_tracking_service),
) -> WeightSummary:
    target_date = as_of or datetime.date.today()
    return await tracking_service.get_weight_summary(current_user.id, target_date)
