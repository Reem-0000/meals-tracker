"""Factory for creating the configured AIProvider."""

from __future__ import annotations

from app.ai.agy_provider import AgyProvider
from app.ai.base import AIProvider
from app.ai.mock_provider import MockAIProvider
from app.core.config import Settings


def create_ai_provider(settings: Settings) -> AIProvider:
    """Instantiate the configured AI provider."""
    if settings.ai_provider == "mock":
        return MockAIProvider()
    return AgyProvider(settings)
