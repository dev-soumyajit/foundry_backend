"""
services/idea_service.py
─────────────────────────
Business logic for idea submission and retrieval.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from loguru import logger

from database.mongo import IdeaRepository


async def create_idea(idea_text: str, user_id: str = "anonymous") -> str:
    """
    Validate and persist a new startup idea.
    Returns the generated idea_id.
    """
    idea_text = idea_text.strip()
    if len(idea_text) < 10:
        raise ValueError("Idea description is too short – provide at least 10 characters.")

    logger.info("Creating idea for user={}", user_id)
    idea_id = await IdeaRepository.create(idea_text, user_id)
    return idea_id


async def get_idea(idea_id: str) -> Optional[Dict[str, Any]]:
    """Fetch a single idea by id, or None."""
    return await IdeaRepository.get_by_id(idea_id)


async def get_idea_or_404(idea_id: str) -> Dict[str, Any]:
    """Fetch idea or raise ValueError if not found."""
    idea = await IdeaRepository.get_by_id(idea_id)
    if not idea:
        raise ValueError(f"Idea not found: {idea_id}")
    return idea


async def list_ideas(user_id: str | None = None) -> List[Dict]:
    """Return recent ideas, optionally filtered by user."""
    return await IdeaRepository.list_all(user_id)
