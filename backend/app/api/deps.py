"""FastAPI dependency injection providers."""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import DatabaseManager
from app.core.security import decode_access_token
from app.db.models import UserORM
from app.repositories.tracking_repo import TrackingRepository
from app.repositories.user_repo import UserRepository
from app.services.analysis_service import AnalysisService
from app.services.auth_service import AuthService
from app.services.tracking_service import TrackingService

_bearer_scheme = HTTPBearer(auto_error=False)


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db_manager(request: Request) -> DatabaseManager:
    return request.app.state.db_manager


def get_analysis_service(request: Request) -> AnalysisService:
    return request.app.state.analysis_service


async def get_db_session(
    db_manager: DatabaseManager = Depends(get_db_manager),
) -> AsyncIterator[AsyncSession]:
    async for session in db_manager.get_session():
        yield session


def get_user_repo(session: AsyncSession = Depends(get_db_session)) -> UserRepository:
    return UserRepository(session)


def get_tracking_repo(session: AsyncSession = Depends(get_db_session)) -> TrackingRepository:
    return TrackingRepository(session)


def get_auth_service(
    user_repo: UserRepository = Depends(get_user_repo),
    settings: Settings = Depends(get_app_settings),
) -> AuthService:
    return AuthService(user_repo, settings)


def get_tracking_service(
    user_repo: UserRepository = Depends(get_user_repo),
    tracking_repo: TrackingRepository = Depends(get_tracking_repo),
) -> TrackingService:
    return TrackingService(user_repo, tracking_repo)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    user_repo: UserRepository = Depends(get_user_repo),
    settings: Settings = Depends(get_app_settings),
) -> UserORM:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = decode_access_token(credentials.credentials, settings)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await user_repo.get_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account no longer exists.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
