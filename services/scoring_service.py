"""
services/scoring_service.py
──────────────────────────────
Computes a weighted feasibility score for a validated startup idea.
"""

from __future__ import annotations

import json
from typing import Any, Dict

from langchain_core.output_parsers import StrOutputParser
from loguru import logger

from database.mongo import IdeaRepository
from services.idea_service import get_idea_or_404
from utils.llm import get_llm
from utils.prompts import SCORING_PROMPT


def _parse_score(raw: str) -> Dict[str, Any]:
    """Parse scoring JSON from LLM response."""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
    if cleaned.endswith("```"):
        cleaned = cleaned.rsplit("```", 1)[0]
    return json.loads(cleaned.strip())


async def compute_score(idea_id: str) -> Dict[str, Any]:
    """
    Generate a feasibility score based on the idea and its analysis.
    Requires that analysis has already been performed.
    """
    idea_doc = await get_idea_or_404(idea_id)
    idea_text = idea_doc["idea"]
    analysis = idea_doc.get("analysis", {})

    if not analysis:
        raise ValueError(
            "Analysis must be performed before scoring. Call POST /analyze first."
        )

    logger.info("Computing feasibility score for idea_id={}", idea_id)

    analysis_context = json.dumps(analysis, indent=2, default=str)

    chain = SCORING_PROMPT | get_llm() | StrOutputParser()
    raw = await chain.ainvoke({
        "idea": idea_text,
        "analysis_context": analysis_context,
    })

    score_data = _parse_score(raw)

    # Ensure feasibility_score is a number
    if "feasibility_score" in score_data:
        score_data["feasibility_score"] = float(score_data["feasibility_score"])

    # Persist
    await IdeaRepository.save_score(idea_id, score_data)
    logger.info(
        "Score computed for idea_id={}: {}",
        idea_id,
        score_data.get("feasibility_score"),
    )

    return score_data
