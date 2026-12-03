"""Root v1 router assembling all feature routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import auth, days, habits, insights, meals, profile, weight

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth.router)
api_v1_router.include_router(profile.router)
api_v1_router.include_router(days.router)
api_v1_router.include_router(meals.router)
api_v1_router.include_router(weight.router)
api_v1_router.include_router(habits.router)
api_v1_router.include_router(insights.router)
