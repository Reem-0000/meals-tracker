"""Pytest fixtures for isolated async API testing."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
import pytest_asyncio

from app.ai.mock_provider import MockAIProvider
from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "test_meals.db"
    return Settings(
        app_env="test",
        database_url=f"sqlite+aiosqlite:///{db_file}",
        jwt_secret="test-secret-key-for-meals-tracker-32bytes!",
        ai_provider="mock",
        invite_code="",
    )


@pytest_asyncio.fixture
async def client(test_settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    app = create_app(settings=test_settings, ai_provider=MockAIProvider())
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


async def register_and_headers(
    client: httpx.AsyncClient,
    email: str = "alex@example.com",
    password: str = "supersecret123",
    display_name: str = "Alex",
    invite_code: str | None = None,
) -> dict[str, str]:
    payload: dict[str, object] = {
        "email": email,
        "password": password,
        "display_name": display_name,
    }
    if invite_code is not None:
        payload["invite_code"] = invite_code
    resp = await client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
