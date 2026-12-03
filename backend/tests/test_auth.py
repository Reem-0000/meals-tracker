"""Tests for registration, invite codes, login, and profile isolation."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from app.ai.mock_provider import MockAIProvider
from app.core.config import Settings
from app.main import create_app
from tests.conftest import register_and_headers


@pytest.mark.asyncio
async def test_register_login_and_me(client: httpx.AsyncClient) -> None:
    headers = await register_and_headers(client, email="reem@example.com", display_name="Reem")

    me_resp = await client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "reem@example.com"
    assert me_resp.json()["display_name"] == "Reem"

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "reem@example.com", "password": "supersecret123"},
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["access_token"]

    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "reem@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401


@pytest.mark.asyncio
async def test_invite_code_enforcement(tmp_path: Path) -> None:
    settings = Settings(
        app_env="test",
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'invite.db'}",
        jwt_secret="test-secret-key-for-invite-tests-32bytes!",
        ai_provider="mock",
        invite_code="FRIENDS2026",
    )
    app = create_app(settings=settings, ai_provider=MockAIProvider())
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            cfg = await ac.get("/api/v1/auth/config")
            assert cfg.json()["invite_required"] is True

            denied = await ac.post(
                "/api/v1/auth/register",
                json={
                    "email": "friend@example.com",
                    "password": "password123",
                    "display_name": "Friend",
                    "invite_code": "WRONG",
                },
            )
            assert denied.status_code == 403

            allowed = await ac.post(
                "/api/v1/auth/register",
                json={
                    "email": "friend@example.com",
                    "password": "password123",
                    "display_name": "Friend",
                    "invite_code": "FRIENDS2026",
                },
            )
            assert allowed.status_code == 201


@pytest.mark.asyncio
async def test_profile_update(client: httpx.AsyncClient) -> None:
    headers = await register_and_headers(client, email="sam@example.com", display_name="Sam")

    prof = await client.get("/api/v1/profile", headers=headers)
    assert prof.status_code == 200
    assert prof.json()["targets"]["calories"] == 2000.0

    updated = await client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "dietary_preferences": "High protein, vegetarian",
            "targets": {
                "calories": 1850,
                "protein_g": 130,
                "carbs_g": 190,
                "fat_g": 60,
                "fiber_g": 35,
                "iron_mg": 18,
                "calcium_mg": 1000,
                "vitamin_c_mg": 90,
                "vitamin_d_ug": 20,
                "vitamin_b12_ug": 4,
                "water_glasses": 8,
            },
            "saved_foods": [
                {
                    "name": "Morning Oat Bowl",
                    "serving": "1 bowl",
                    "calories": 380,
                    "protein_g": 18,
                    "carbs_g": 54,
                    "fat_g": 9,
                    "fiber_g": 10,
                }
            ],
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["targets"]["calories"] == 1850.0
    assert len(body["saved_foods"]) == 1
    assert body["saved_foods"][0]["name"] == "Morning Oat Bowl"
