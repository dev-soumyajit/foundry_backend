"""
services/question_service.py
──────────────────────────────
Uses LangChain to generate dynamic validation questions for a startup idea.
"""

from __future__ import annotations

import json
from typing import List

from langchain_core.output_parsers import StrOutputParser
from loguru import logger

from database.mongo import IdeaRepository
from services.idea_service import get_idea_or_404
from utils.llm import get_llm
from utils.prompts import QUESTION_GENERATION_PROMPT


def _parse_questions(raw: str) -> List[str]:
    """Robustly extract questions list from LLM response."""
    # Strip markdown fences if present
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
    if cleaned.endswith("```"):
        cleaned = cleaned.rsplit("```", 1)[0]
    cleaned = cleaned.strip()

    data = json.loads(cleaned)

    if isinstance(data, dict) and "questions" in data:
        return data["questions"]
    if isinstance(data, list):
        return data

    raise ValueError("Unexpected LLM response structure")


async def generate_questions(idea_id: str) -> List[str]:
    """
    Generate validation questions for a given idea using the LLM.
    Saves questions to the database and returns them.
    """
    idea_doc = await get_idea_or_404(idea_id)
    idea_text = idea_doc["idea"]

    logger.info("Generating questions for idea_id={}", idea_id)

    # Build LangChain chain
    chain = QUESTION_GENERATION_PROMPT | get_llm() | StrOutputParser()

    # Invoke the chain
    raw_response = await chain.ainvoke({"idea": idea_text})
    logger.debug("LLM raw response length: {} chars", len(raw_response))

    # Parse
    questions = _parse_questions(raw_response)
    logger.info("Generated {} questions for idea_id={}", len(questions), idea_id)

    # Persist
    await IdeaRepository.save_questions(idea_id, questions)

    return questions
