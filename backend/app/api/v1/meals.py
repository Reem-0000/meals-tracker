"""Meal CRUD and async AI meal/photo/correction analysis endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_analysis_service, get_current_user, get_tracking_service
from app.db.models import UserORM
from app.domain.ai import AnalysisJobResponse, MealAnalysisRequest
from app.domain.tracking import MealCreate, MealResponse, MealUpdate
from app.services.analysis_service import AnalysisService
from app.services.tracking_service import TrackingService

router = APIRouter(prefix="/meals", tags=["meals"])


@router.post("", response_model=MealResponse, status_code=status.HTTP_201_CREATED)
async def create_meal(
    payload: MealCreate,
    current_user: UserORM = Depends(get_current_user),
    tracking_service: TrackingService = Depends(get_tracking_service),
) -> MealResponse:
    return await tracking_service.create_meal(current_user.id, payload)


@router.put("/{meal_id}", response_model=MealResponse)
async def update_meal(
    meal_id: str,
    payload: MealUpdate,
    current_user: UserORM = Depends(get_current_user),
    tracking_service: TrackingService = Depends(get_tracking_service),
) -> MealResponse:
    return await tracking_service.update_meal(current_user.id, meal_id, payload)


@router.delete("/{meal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_meal(
    meal_id: str,
    current_user: UserORM = Depends(get_current_user),
    tracking_service: TrackingService = Depends(get_tracking_service),
) -> Response:
    await tracking_service.delete_meal(current_user.id, meal_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/analyze", response_model=AnalysisJobResponse, status_code=status.HTTP_202_ACCEPTED)
async def analyze_meal(
    payload: MealAnalysisRequest,
    current_user: UserORM = Depends(get_current_user),
    analysis_service: AnalysisService = Depends(get_analysis_service),
) -> AnalysisJobResponse:
    return await analysis_service.enqueue_meal_analysis(current_user.id, payload)


@router.get("/jobs/{job_id}", response_model=AnalysisJobResponse)
async def get_analysis_job(
    job_id: str,
    current_user: UserORM = Depends(get_current_user),
    analysis_service: AnalysisService = Depends(get_analysis_service),
) -> AnalysisJobResponse:
    return await analysis_service.get_job(current_user.id, job_id)
