"""Tests for async AI meal analysis, corrections, daily insights, and AGY prompt/JSON parsing."""

from __future__ import annotations

import asyncio
import base64
import io

import httpx
import pytest
from PIL import Image

from app.ai.prompts import extract_json_object
from app.domain.ai import MealAnalysisResult
from tests.conftest import register_and_headers


def _make_sample_jpeg_data_url() -> str:
    img = Image.new("RGB", (64, 64), color=(120, 180, 90))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


@pytest.mark.asyncio
async def test_async_meal_analysis_photo_and_correction(client: httpx.AsyncClient) -> None:
    headers = await register_and_headers(client, email="aiuser@example.com", display_name="AI User")

    # Submit meal with text + photo
    enqueue = await client.post(
        "/api/v1/meals/analyze",
        headers=headers,
        json={
            "log_date": "2026-05-03",
            "category": "lunch",
            "text": "Quinoa lentil salad with roasted veggies",
            "photos": [{"filename": "lunch.jpg", "data_url": _make_sample_jpeg_data_url()}],
        },
    )
    assert enqueue.status_code == 202
    job_id = enqueue.json()["job_id"]

    # Poll until job finishes
    job_data = None
    for _ in range(25):
        poll = await client.get(f"/api/v1/meals/jobs/{job_id}", headers=headers)
        assert poll.status_code == 200
        job_data = poll.json()
        if job_data["status"] in ("done", "error"):
            break
        await asyncio.sleep(0.05)

    assert job_data is not None
    assert job_data["status"] == "done", job_data
    created_meal_id = job_data["meal"]["id"]
    assert job_data["meal"]["totals"]["calories"] == 420.0

    # Submit AI correction for that meal
    fix = await client.post(
        "/api/v1/meals/analyze",
        headers=headers,
        json={
            "log_date": "2026-05-03",
            "category": "lunch",
            "text": "Actually added half an avocado",
            "meal_id_to_fix": created_meal_id,
        },
    )
    assert fix.status_code == 202
    fix_job_id = fix.json()["job_id"]

    fix_data = None
    for _ in range(25):
        poll = await client.get(f"/api/v1/meals/jobs/{fix_job_id}", headers=headers)
        fix_data = poll.json()
        if fix_data["status"] in ("done", "error"):
            break
        await asyncio.sleep(0.05)

    assert fix_data is not None
    assert fix_data["status"] == "done"
    assert fix_data["meal"]["id"] == created_meal_id
    assert fix_data["meal"]["totals"]["calories"] == 460.0

    # Generate daily insights
    insight = await client.post("/api/v1/insights/2026-05-03/generate", headers=headers)
    assert insight.status_code == 200
    assert "460 kcal" in insight.json()["summary"]


def test_extract_json_object_from_fenced_agy_output() -> None:
    fenced = """Here is the structured analysis:
```json
{
  "title": "Avocado Toast",
  "category": "breakfast",
  "items": [
    {
      "name": "Sourdough Toast",
      "portion": "2 slices",
      "nutrients": {"calories": 240, "protein_g": 8, "carbs_g": 46, "fat_g": 2, "fiber_g": 4}
    }
  ],
  "totals": {"calories": 240, "protein_g": 8, "carbs_g": 46, "fat_g": 2, "fiber_g": 4},
  "daily_dozen": {"whole_grains": 2},
  "assumptions": "Assumed medium slices.",
  "reply": "Logged Avocado Toast."
}
```
"""
    extracted = extract_json_object(fenced)
    parsed = MealAnalysisResult.model_validate_json(extracted)
    assert parsed.title == "Avocado Toast"
    assert parsed.totals.calories == 240.0
