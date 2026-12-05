"""Security, reliability, validation, and AGY subprocess edge-case tests."""

from __future__ import annotations

import asyncio
import base64
import datetime
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import jwt
import pytest
from pydantic import ValidationError
from sqlalchemy import text

from app.ai.agy_provider import AgyProvider
from app.ai.base import AIProviderError
from app.ai.mock_provider import MockAIProvider
from app.ai.prompts import build_meal_analysis_prompt
from app.core.config import Settings
from app.domain.enums import MealCategory
from app.domain.profile import ProfileResponse
from app.main import create_app
from tests.conftest import register_and_headers


def test_production_rejects_default_or_short_jwt_secret() -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(app_env="production", jwt_secret="dev-insecure-secret-change-in-production")

    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(app_env="production", jwt_secret="too-short-secret")

    ok = Settings(app_env="production", jwt_secret="x" * 48)
    assert ok.app_env == "production"


@pytest.mark.asyncio
async def test_expired_and_invalid_jwt_rejected(
    client: httpx.AsyncClient,
    test_settings: Settings,
) -> None:
    bad = await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert bad.status_code == 401

    expired_at = datetime.datetime.now(datetime.UTC) - datetime.timedelta(minutes=5)
    expired_payload = {
        "sub": "user123",
        "exp": int(expired_at.timestamp()),
    }
    expired_token = jwt.encode(
        expired_payload, test_settings.jwt_secret, algorithm=test_settings.jwt_algorithm
    )
    expired = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert expired.status_code == 401


@pytest.mark.asyncio
async def test_meal_put_update_and_invalid_time_validation(client: httpx.AsyncClient) -> None:
    headers = await register_and_headers(client, email="edit@example.com", display_name="Editor")

    bad_time = await client.post(
        "/api/v1/meals",
        headers=headers,
        json={
            "log_date": "2026-05-04",
            "logged_time": "99:99",
            "category": "lunch",
            "title": "Invalid Time Meal",
        },
    )
    assert bad_time.status_code == 422

    created = await client.post(
        "/api/v1/meals",
        headers=headers,
        json={
            "log_date": "2026-05-04",
            "logged_time": "12:30",
            "category": "lunch",
            "title": "Chickpea Bowl",
            "items": [
                {
                    "name": "Chickpeas",
                    "portion": "150g",
                    "nutrients": {"calories": 240, "protein_g": 12, "carbs_g": 40, "fat_g": 4},
                }
            ],
        },
    )
    assert created.status_code == 201
    meal_id = created.json()["id"]

    updated = await client.put(
        f"/api/v1/meals/{meal_id}",
        headers=headers,
        json={
            "title": "Spicy Chickpea Bowl",
            "logged_time": "13:15",
            "items": [
                {
                    "name": "Chickpeas",
                    "portion": "200g",
                    "nutrients": {"calories": 320, "protein_g": 16, "carbs_g": 52, "fat_g": 5},
                }
            ],
        },
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Spicy Chickpea Bowl"
    assert updated.json()["logged_time"] == "13:15"
    assert updated.json()["totals"]["calories"] == 320.0


@pytest.mark.asyncio
async def test_malformed_photo_rejected_cleanly(client: httpx.AsyncClient) -> None:
    headers = await register_and_headers(client, email="photo@example.com", display_name="Photo")

    # Non-image data URL rejected at schema level (422)
    bad_prefix = await client.post(
        "/api/v1/meals/analyze",
        headers=headers,
        json={
            "log_date": "2026-05-05",
            "category": "lunch",
            "text": "Lunch",
            "photos": [{"filename": "evil.txt", "data_url": "data:text/plain;base64,aGVsbG8="}],
        },
    )
    assert bad_prefix.status_code == 422

    # Valid image prefix but corrupt bytes fails job cleanly instead of writing arbitrary bytes
    corrupt_b64 = base64.b64encode(b"this is definitely not a valid image").decode("ascii")
    enqueued = await client.post(
        "/api/v1/meals/analyze",
        headers=headers,
        json={
            "log_date": "2026-05-05",
            "category": "lunch",
            "text": "Corrupt photo test",
            "photos": [
                {"filename": "bad.jpg", "data_url": f"data:image/jpeg;base64,{corrupt_b64}"}
            ],
        },
    )
    assert enqueued.status_code == 202
    job_id = enqueued.json()["job_id"]

    job_data = None
    for _ in range(25):
        poll = await client.get(f"/api/v1/meals/jobs/{job_id}", headers=headers)
        job_data = poll.json()
        if job_data["status"] in ("done", "error"):
            break
        await asyncio.sleep(0.05)

    assert job_data is not None
    assert job_data["status"] == "error"
    assert "not a valid supported image" in job_data["error"]


@pytest.mark.asyncio
async def test_agy_provider_kills_subprocess_on_timeout_and_handles_exit_error() -> None:
    settings = Settings(app_env="test", agy_timeout_seconds=1, agy_binary="agy")
    provider = AgyProvider(settings)

    class FakeHangingProcess:
        def __init__(self) -> None:
            self.returncode: int | None = None
            self.killed = False
            self.waited = False

        async def communicate(self) -> tuple[bytes, bytes]:
            await asyncio.sleep(5)
            return b"", b""

        def kill(self) -> None:
            self.killed = True
            self.returncode = -9

        async def wait(self) -> int:
            self.waited = True
            return -9

    fake_proc = FakeHangingProcess()
    with (
        patch.object(provider, "_try_sdk", new=AsyncMock(return_value=None)),
        patch("asyncio.create_subprocess_exec", new=AsyncMock(return_value=fake_proc)),
        pytest.raises(AIProviderError, match="Timed out"),
    ):
        await provider.analyze_meal(
            profile=ProfileResponse(display_name="Test"),
            category=MealCategory.LUNCH,
            text="Salad",
            photo_paths=[],
        )

    assert fake_proc.killed is True
    assert fake_proc.waited is True

    class FakeFailingProcess:
        returncode = 1

        async def communicate(self) -> tuple[bytes, bytes]:
            return b"", b"agy failed"

    with (
        patch.object(provider, "_try_sdk", new=AsyncMock(return_value=None)),
        patch("asyncio.create_subprocess_exec", new=AsyncMock(return_value=FakeFailingProcess())),
        pytest.raises(AIProviderError, match="agy failed"),
    ):
        await provider.analyze_meal(
            profile=ProfileResponse(display_name="Test"),
            category=MealCategory.LUNCH,
            text="Salad",
            photo_paths=[],
        )


@pytest.mark.asyncio
async def test_auth_rate_limit_and_api_404_and_sqlite_pragmas(tmp_path: Path) -> None:
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    (dist_dir / "index.html").write_text("<html>ok</html>", encoding="utf-8")

    # Sibling directory with shared prefix to verify prefix-bypass protection
    sibling_dir = tmp_path / "dist_private"
    sibling_dir.mkdir()
    (sibling_dir / "secret.txt").write_text("TOP_SECRET", encoding="utf-8")

    settings = Settings(
        app_env="development",
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'sec.db'}",
        jwt_secret="s" * 40,
        ai_provider="mock",
        auth_rate_limit_max_requests=2,
        auth_rate_limit_window_seconds=60,
        frontend_dist_dir=dist_dir,
    )
    app = create_app(settings=settings, ai_provider=MockAIProvider())
    async with app.router.lifespan_context(app):
        # Verify SQLite PRAGMAs (foreign_keys=ON, journal_mode=wal)
        async with app.state.db_manager.session_factory() as session:
            fk = (await session.execute(text("PRAGMA foreign_keys"))).scalar()
            jm = (await session.execute(text("PRAGMA journal_mode"))).scalar()
            assert fk == 1
            assert str(jm).lower() == "wal"

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            # Unmatched /api/* returns 404 JSON, never index.html
            missing_api = await ac.get("/api/v1/does-not-exist")
            assert missing_api.status_code == 404

            # Path traversal to sibling dist_private is blocked (never leaks secret)
            traversal = await ac.get("/../dist_private/secret.txt")
            assert "TOP_SECRET" not in traversal.text

            # Rate limiting triggers 429 on 3rd auth request even if X-Forwarded-For is spoofed
            for idx in range(2):
                r = await ac.post(
                    "/api/v1/auth/login",
                    headers={"X-Forwarded-For": f"10.0.0.{idx + 1}"},
                    json={"email": "nobody@example.com", "password": "wrongpassword"},
                )
                assert r.status_code == 401
            r3 = await ac.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "10.0.0.99"},
                json={"email": "nobody@example.com", "password": "wrongpassword"},
            )
            assert r3.status_code == 429
            assert "Retry-After" in r3.headers


def test_meal_prompt_uses_absolute_paths_for_sdk_and_relative_for_cli(tmp_path: Path) -> None:
    photo = tmp_path / "meal_1.jpg"
    photo.write_bytes(b"fake")
    profile = ProfileResponse(display_name="Test")

    sdk_prompt = build_meal_analysis_prompt(
        profile=profile,
        category=MealCategory.LUNCH,
        text="Salad",
        photo_paths=[photo],
        use_relative_photo_paths=False,
    )
    assert str(photo.resolve()) in sdk_prompt

    cli_prompt = build_meal_analysis_prompt(
        profile=profile,
        category=MealCategory.LUNCH,
        text="Salad",
        photo_paths=[photo],
        use_relative_photo_paths=True,
    )
    assert "meal_1.jpg" in cli_prompt
    assert str(photo.resolve()) not in cli_prompt
