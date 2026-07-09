from __future__ import annotations

from functools import lru_cache

from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI

from app.core.config import get_settings


class LLMManager:
    """Factory for chat models (reference-style; extend with more providers later)."""

    @classmethod
    @lru_cache
    def get_llm(
        cls,
        *,
        model_name: str | None = None,
        temperature: float = 0.2,
    ) -> BaseChatModel:
        settings = get_settings()
        return ChatOpenAI(
            model=model_name or settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=temperature,
        )


@lru_cache
def get_chat_model() -> ChatOpenAI:
    """Return the default chat model (cached)."""
    return LLMManager.get_llm()
