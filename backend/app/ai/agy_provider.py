"""Antigravity (AGY) AI provider using the Python SDK with CLI fallback."""

from __future__ import annotations

import asyncio
import shutil
from pathlib import Path

from pydantic import ValidationError

from app.ai.base import AIProvider, AIProviderError
from app.ai.prompts import (
    build_insights_prompt,
    build_meal_analysis_prompt,
    extract_json_object,
)
from app.core.config import Settings
from app.domain.ai import InsightAnalysisResult, MealAnalysisResult
from app.domain.enums import MealCategory
from app.domain.profile import ProfileResponse
from app.domain.tracking import DaySummary, MealResponse


class AgyProvider(AIProvider):
    """Connects Meals Tracker to Antigravity (AGY) as its AI engine.

    Prefers the official `google-antigravity` Python SDK when installed, and
    automatically falls back to the local `agy` CLI binary.
    """

    name = "agy"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def _run_prompt(self, prompt: str) -> str:
        """Execute a prompt via Antigravity Python SDK or `agy` CLI."""
        sdk_output = await self._try_sdk(prompt)
        if sdk_output is not None:
            return sdk_output
        return await self._run_cli(prompt)

    async def _try_sdk(self, prompt: str) -> str | None:
        """Attempt execution via `google-antigravity` SDK if installed."""
        try:
            from google.antigravity import Agent, LocalAgentConfig  # type: ignore[import-not-found]
        except ImportError:
            return None

        try:
            config = LocalAgentConfig(
                system_instructions=(
                    "You are a precise nutrition analysis backend. "
                    "Always respond with valid JSON matching the requested schema."
                )
            )
            chunks: list[str] = []
            async with Agent(config) as agent:
                response = await agent.chat(prompt)
                async for token in response:
                    chunks.append(str(token))
            return "".join(chunks).strip()
        except Exception as exc:
            raise AIProviderError(f"Antigravity SDK error: {exc}") from exc

    async def _run_cli(self, prompt: str) -> str:
        """Run `agy -p <prompt>` asynchronously without blocking the event loop."""
        binary = shutil.which(self.settings.agy_binary) or self.settings.agy_binary
        cmd = [
            binary,
            "-p",
            prompt,
            "--effort",
            self.settings.agy_effort,
            "--dangerously-skip-permissions",
        ]
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout_b, stderr_b = await asyncio.wait_for(
                proc.communicate(),
                timeout=self.settings.agy_timeout_seconds,
            )
        except FileNotFoundError as exc:
            raise AIProviderError(
                f"Antigravity CLI '{self.settings.agy_binary}' was not found on PATH. "
                "Install `agy` or set AI_PROVIDER=mock for offline testing."
            ) from exc
        except TimeoutError as exc:
            raise AIProviderError("Timed out waiting for Antigravity (AGY) analysis.") from exc

        stdout = stdout_b.decode("utf-8", errors="replace").strip()
        stderr = stderr_b.decode("utf-8", errors="replace").strip()
        if proc.returncode != 0:
            raise AIProviderError(stderr or stdout or f"agy exited with code {proc.returncode}")
        return stdout

    async def analyze_meal(
        self,
        *,
        profile: ProfileResponse,
        category: MealCategory,
        text: str,
        photo_paths: list[Path],
        existing_meal: MealResponse | None = None,
    ) -> MealAnalysisResult:
        prompt = build_meal_analysis_prompt(
            profile=profile,
            category=category,
            text=text,
            photo_paths=photo_paths,
            existing_meal=existing_meal,
        )
        raw = await self._run_prompt(prompt)
        try:
            json_str = extract_json_object(raw)
            return MealAnalysisResult.model_validate_json(json_str)
        except (ValueError, ValidationError) as exc:
            raise AIProviderError(f"Invalid structured JSON from AGY: {exc}") from exc

    async def generate_daily_insights(
        self,
        *,
        profile: ProfileResponse,
        day_summary: DaySummary,
    ) -> InsightAnalysisResult:
        prompt = build_insights_prompt(profile=profile, day_summary=day_summary)
        raw = await self._run_prompt(prompt)
        try:
            json_str = extract_json_object(raw)
            return InsightAnalysisResult.model_validate_json(json_str)
        except (ValueError, ValidationError) as exc:
            raise AIProviderError(f"Invalid insights JSON from AGY: {exc}") from exc
