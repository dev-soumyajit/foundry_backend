"""
utils/llm.py
────────────
Abstracted LLM factory.
Supports OpenAI-compatible and Groq providers via LangChain.
Swap providers by changing LLM_PROVIDER in .env – zero code changes.
"""

from __future__ import annotations

from functools import lru_cache

from langchain_openai import ChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel
from loguru import logger

from config.settings import get_settings


@lru_cache()
def get_llm() -> BaseChatModel:
    """
    Factory that returns the configured LLM instance.
    Cached so every import shares the same connection.
    """
    settings = get_settings()
    provider = settings.LLM_PROVIDER.lower()

    if provider == "groq":
        logger.info("Initialising Groq LLM – model: {}", settings.GROQ_MODEL)
        return ChatOpenAI(
            model=settings.GROQ_MODEL,
            api_key=settings.GROQ_API_KEY,
            base_url="https://api.groq.com/openai/v1",
            temperature=0.4,
            max_tokens=4096,
        )

    elif provider == "openai":
        logger.info("Initialising OpenAI LLM – model: {}", settings.OPENAI_MODEL)
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.4,
            max_tokens=4096,
        )

    else:
        raise ValueError(
            f"Unsupported LLM_PROVIDER '{provider}'. Use 'openai' or 'groq'."
        )


@lru_cache()
def get_creative_llm() -> BaseChatModel:
    """Higher-temperature variant for creative tasks (pitch deck copy)."""
    settings = get_settings()
    provider = settings.LLM_PROVIDER.lower()

    base_url = (
        "https://api.groq.com/openai/v1" if provider == "groq" else None
    )
    api_key = settings.GROQ_API_KEY if provider == "groq" else settings.OPENAI_API_KEY
    model = settings.GROQ_MODEL if provider == "groq" else settings.OPENAI_MODEL

    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url=base_url,
        temperature=0.7,
        max_tokens=4096,
    )
