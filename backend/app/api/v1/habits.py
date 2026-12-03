"""1-click daily habit (supplements, water, sport) toggle endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_tracking_repo
from app.db.models import UserORM
from app.domain.tracking import HabitToggleRequest
from app.repositories.tracking_repo import TrackingRepository

router = APIRouter(prefix="/habits", tags=["habits"])


@router.post("/toggle")
async def toggle_habit(
    payload: HabitToggleRequest,
    current_user: UserORM = Depends(get_current_user),
    tracking_repo: TrackingRepository = Depends(get_tracking_repo),
) -> dict[str, object]:
    row = await tracking_repo.set_habit(
        user_id=current_user.id,
        log_date=payload.log_date,
        habit_key=payload.habit_key,
        completed=payload.completed,
    )
    return {
        "log_date": str(row.log_date),
        "habit_key": row.habit_key,
        "completed": row.completed,
        "completed_at": row.completed_at.isoformat() if row.completed else None,
    }
