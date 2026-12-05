"""Antigravity (AGY) AI provider using read-only Python SDK with sandboxed CLI fallback."""

from __future__ import annotations

import asyncio
import contextlib
import shutil
import tempfile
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

    Security hardening:
    - Prefers the official `google-antigravity` Python SDK in read-only mode (no write/shell tools).
    - CLI fallback never passes `--dangerously-skip-permissions` and runs with `cwd`
      scoped to an ephemeral empty/photo-only directory.
    - Guarantees child subprocess termination (`kill` + `wait`) on timeout or cancellation.
    """

    name = "agy"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _has_sdk(self) -> bool:
        """Return True when the optional `google-antigravity` Python SDK is importable."""
        try:
            import google.antigravity  # type: ignore[import-not-found]  # noqa: F401
            return True
        except ImportError:
            return False

    async def _run_prompt(self, prompt: str, work_dir: Path | None = None) -> str:
        """Execute a prompt via Antigravity Python SDK or sandboxed `agy` CLI."""
        sdk_output = await self._try_sdk(prompt)
        if sdk_output is not None:
            return sdk_output
        return await self._run_cli(prompt, work_dir=work_dir)

    async def _try_sdk(self, prompt: str) -> str | None:
        """Attempt execution via `google-antigravity` SDK in strict read-only mode."""
        try:
            from google.antigravity import Agent, LocalAgentConfig  # type: ignore[import-not-found]
        except ImportError:
            return None

        try:
            # LocalAgentConfig defaults to read-only mode (no shell/write capabilities).
            config = LocalAgentConfig(
                system_instructions=(
                    "You are a precise nutrition analysis backend. "
                    "Always respond with valid JSON matching the requested schema. "
                    "Never execute commands or modify files."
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

    async def _run_cli(self, prompt: str, work_dir: Path | None = None) -> str:
        """Run `agy -p <prompt>` asynchronously in an isolated working directory."""
        binary = shutil.which(self.settings.agy_binary) or self.settings.agy_binary
        cmd = [
            binary,
            "-p",
            prompt,
            "--effort",
            self.settings.agy_effort,
        ]

        ephemeral_dir: tempfile.TemporaryDirectory[str] | None = None
        if work_dir is None:
            ephemeral_dir = tempfile.TemporaryDirectory(prefix="meals_agy_sandbox_")
            cwd = ephemeral_dir.name
        else:
            cwd = str(work_dir)

        proc: asyncio.subprocess.Process | None = None
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                cwd=cwd,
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
        except (TimeoutError, asyncio.CancelledError) as exc:
            if proc is not None and proc.returncode is None:
                with contextlib.suppress(ProcessLookupError):
                    proc.kill()
                await proc.wait()
            if isinstance(exc, asyncio.CancelledError):
                raise
            raise AIProviderError("Timed out waiting for Antigravity (AGY) analysis.") from exc
        finally:
            if ephemeral_dir is not None:
                ephemeral_dir.cleanup()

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
        use_sdk = self._has_sdk()
        prompt = build_meal_analysis_prompt(
            profile=profile,
            category=category,
            text=text,
            photo_paths=photo_paths,
            existing_meal=existing_meal,
            use_relative_photo_paths=not use_sdk,
        )
        work_dir = photo_paths[0].parent if photo_paths else None
        raw = await (self._try_sdk(prompt) if use_sdk else self._run_cli(prompt, work_dir=work_dir))
        if raw is None:
            raw = await self._run_cli(prompt, work_dir=work_dir)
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
