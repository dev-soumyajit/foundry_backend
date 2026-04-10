"""
services/analysis_service.py
──────────────────────────────
Performs deep AI analysis using parallel LangChain chains:
  • Market analysis   (RAG-enhanced with knowledge base + past analyses)
  • Competitor analysis (RAG-enhanced with competitive frameworks)
  • Risk analysis      (RAG-enhanced with risk patterns + PMF signals)

Results are stored in MongoDB AND indexed in ChromaDB for future retrieval.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Dict

from langchain_core.output_parsers import StrOutputParser
from loguru import logger

from database.mongo import IdeaRepository
from services.idea_service import get_idea_or_404
from services.vector_service import build_rag_context, index_analysis
from utils.llm import get_llm
from utils.rag_prompts import (
    RAG_COMPETITOR_ANALYSIS_PROMPT,
    RAG_MARKET_ANALYSIS_PROMPT,
    RAG_RISK_ANALYSIS_PROMPT,
)


def _parse_json(raw: str) -> Dict[str, Any]:
    """Clean and parse LLM JSON output."""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
    if cleaned.endswith("```"):
        cleaned = cleaned.rsplit("```", 1)[0]
    return json.loads(cleaned.strip())


def _build_qa_context(idea_doc: Dict) -> str:
    """Format Q&A pairs as readable context for the LLM."""
    qa_lines = []
    questions = idea_doc.get("questions", [])
    answers = idea_doc.get("answers", [])

    if answers and isinstance(answers[0], dict):
        for ans in answers:
            qa_lines.append(f"Q: {ans.get('question', 'N/A')}\nA: {ans.get('answer', 'N/A')}")
    else:
        for i, q in enumerate(questions):
            a = answers[i] if i < len(answers) else "No answer provided"
            qa_lines.append(f"Q: {q}\nA: {a}")

    return "\n\n".join(qa_lines) if qa_lines else "No Q&A data available."


async def _run_rag_chain(
    prompt_template,
    idea_text: str,
    qa_context: str,
    rag_context: str,
) -> Dict:
    """Run a RAG-enhanced LangChain chain and parse the result."""
    chain = prompt_template | get_llm() | StrOutputParser()
    raw = await chain.ainvoke({
        "idea": idea_text,
        "qa_context": qa_context,
        "rag_context": rag_context if rag_context else "No reference data available.",
    })
    return _parse_json(raw)


async def perform_analysis(idea_id: str) -> Dict[str, Any]:
    """
    Run market, competitor, and risk analyses in parallel.
    Each chain is enriched with RAG context from ChromaDB:
      - Past analyses of similar ideas
      - Knowledge base frameworks and benchmarks
    Results are stored in MongoDB and indexed back into ChromaDB.
    """
    idea_doc = await get_idea_or_404(idea_id)
    idea_text = idea_doc["idea"]
    qa_context = _build_qa_context(idea_doc)

    logger.info("Starting RAG-enhanced parallel analysis for idea_id={}", idea_id)

    # Build section-specific RAG context from ChromaDB
    market_rag = build_rag_context(idea_text, section="market_analysis")
    competitor_rag = build_rag_context(idea_text, section="competitor_analysis")
    risk_rag = build_rag_context(idea_text, section="risk_analysis")

    logger.debug(
        "RAG context sizes — market: {} chars, competitor: {} chars, risk: {} chars",
        len(market_rag), len(competitor_rag), len(risk_rag),
    )

    # Run all three analyses concurrently with RAG context
    market_task = _run_rag_chain(RAG_MARKET_ANALYSIS_PROMPT, idea_text, qa_context, market_rag)
    competitor_task = _run_rag_chain(RAG_COMPETITOR_ANALYSIS_PROMPT, idea_text, qa_context, competitor_rag)
    risk_task = _run_rag_chain(RAG_RISK_ANALYSIS_PROMPT, idea_text, qa_context, risk_rag)

    market, competitor, risk = await asyncio.gather(
        market_task, competitor_task, risk_task,
        return_exceptions=True,
    )

    def _safe(result, label: str):
        if isinstance(result, Exception):
            logger.error("{} analysis failed: {}", label, result)
            return {"error": str(result)}
        return result

    analysis = {
        "market_analysis": _safe(market, "Market"),
        "competitor_analysis": _safe(competitor, "Competitor"),
        "risk_analysis": _safe(risk, "Risk"),
    }

    # Persist to MongoDB
    await IdeaRepository.save_analysis(idea_id, analysis)

    # Index analysis chunks into ChromaDB for future RAG retrieval
    index_analysis(idea_id, analysis)

    logger.info("RAG-enhanced analysis complete for idea_id={}", idea_id)

    return analysis
