"""Tests for meals, daily aggregation, weight trends, habits, calendar, and user isolation."""

from __future__ import annotations

import httpx
import pytest

from tests.conftest import register_and_headers


@pytest.mark.asyncio
async def test_full_day_tracking_and_user_isolation(client: httpx.AsyncClient) -> None:
    alice = await register_and_headers(client, email="alice@example.com", display_name="Alice")
    bob = await register_and_headers(client, email="bob@example.com", display_name="Bob")

    # Alice logs two weights to verify trend delta
    w1 = await client.post(
        "/api/v1/weight",
        headers=alice,
        json={"log_date": "2026-05-01", "weight_kg": 68.5},
    )
    assert w1.status_code == 200
    w2 = await client.post(
        "/api/v1/weight",
        headers=alice,
        json={"log_date": "2026-05-02", "weight_kg": 68.1},
    )
    assert w2.status_code == 200
    assert w2.json()["delta_prev_kg"] == -0.4

    # Alice toggles a habit
    h = await client.post(
        "/api/v1/habits/toggle",
        headers=alice,
        json={"log_date": "2026-05-02", "habit_key": "vitamin_d", "completed": True},
    )
    assert h.status_code == 200
    assert h.json()["completed"] is True

    # Alice logs a meal
    meal_resp = await client.post(
        "/api/v1/meals",
        headers=alice,
        json={
            "log_date": "2026-05-02",
            "logged_time": "08:30",
            "category": "breakfast",
            "title": "Berry Chia Oats",
            "items": [
                {
                    "name": "Rolled Oats",
                    "portion": "60g",
                    "nutrients": {
                        "calories": 230,
                        "protein_g": 8,
                        "carbs_g": 40,
                        "fat_g": 4,
                        "fiber_g": 6,
                        "iron_mg": 2.5,
                    },
                },
                {
                    "name": "Blueberries",
                    "portion": "100g",
                    "nutrients": {
                        "calories": 57,
                        "protein_g": 0.7,
                        "carbs_g": 14.5,
                        "fat_g": 0.3,
                        "fiber_g": 2.4,
                        "vitamin_c_mg": 9.7,
                    },
                },
            ],
            "daily_dozen": {"berries": 1.0, "whole_grains": 1.0},
        },
    )
    assert meal_resp.status_code == 201
    meal_id = meal_resp.json()["id"]
    assert meal_resp.json()["totals"]["calories"] == 287.0

    # Alice's day summary reflects meal, habits, weight, and Daily Dozen
    day = await client.get("/api/v1/days/2026-05-02", headers=alice)
    assert day.status_code == 200
    data = day.json()
    assert data["totals"]["calories"] == 287.0
    assert data["daily_dozen_score"] == 2.0
    assert data["weight"]["current_kg"] == 68.1
    assert any(item["habit"]["key"] == "vitamin_d" and item["completed"] for item in data["habits"])

    # Calendar month shows markers for Alice
    cal = await client.get("/api/v1/days/calendar/2026/5", headers=alice)
    assert cal.status_code == 200
    assert len(cal.json()["days"]) == 2

    # Bob sees ZERO of Alice's data and cannot delete Alice's meal
    bob_day = await client.get("/api/v1/days/2026-05-02", headers=bob)
    assert bob_day.status_code == 200
    assert bob_day.json()["totals"]["calories"] == 0.0
    assert bob_day.json()["meals"] == []
    assert bob_day.json()["weight"]["current_kg"] is None

    del_attempt = await client.delete(f"/api/v1/meals/{meal_id}", headers=bob)
    assert del_attempt.status_code == 404
