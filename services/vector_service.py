"""
services/vector_service.py
────────────────────────────
Business logic for all ChromaDB-powered features:
  1. Index ideas on submission → enables similarity search
  2. Find similar ideas → shows what's already been validated in the same space
  3. RAG context retrieval → enriches analysis with past insights + knowledge base
  4. Index completed analyses → builds the retrieval corpus over time
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

from loguru import logger

from database.vector_store import VectorStore
from database.knowledge_seed import get_seed_documents
from services.idea_service import get_idea_or_404


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 1. INDEX ON SUBMISSION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def index_idea(idea_id: str, idea_text: str, user_id: str = "anonymous") -> None:
    """
    Embed and index a newly submitted idea.
    Called automatically after idea creation.
    """
    try:
        VectorStore.index_idea(
            idea_id=idea_id,
            idea_text=idea_text,
            metadata={"idea_id": idea_id, "user_id": user_id},
        )
    except Exception as e:
        # Vector indexing should never block the main flow
        logger.warning("Failed to index idea {} in ChromaDB: {}", idea_id, e)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 2. SIMILAR IDEAS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


async def find_similar_ideas(idea_id: str, n_results: int = 5) -> Dict[str, Any]:
    """
    Find ideas that have been previously validated in a similar space.
    Returns similar ideas with their analysis status and scores.
    """
    idea_doc = await get_idea_or_404(idea_id)
    idea_text = idea_doc["idea"]

    similar = VectorStore.find_similar_ideas(
        query_text=idea_text,
        n_results=n_results,
        exclude_id=idea_id,
    )

    # Enrich with data from MongoDB (scores, status)
    from database.mongo import IdeaRepository

    enriched = []
    for item in similar:
        peer_doc = await IdeaRepository.get_by_id(item["idea_id"])
        if peer_doc:
            enriched.append({
                "idea_id": item["idea_id"],
                "idea_text": item["idea_text"][:200] + "..." if len(item["idea_text"]) > 200 else item["idea_text"],
                "similarity_score": item["similarity_score"],
                "status": peer_doc.get("status", "unknown"),
                "feasibility_score": peer_doc.get("score", {}).get("feasibility_score"),
                "verdict": peer_doc.get("score", {}).get("verdict"),
            })
        else:
            enriched.append(item)

    return {
        "idea_id": idea_id,
        "query_idea": idea_text[:200],
        "similar_ideas": enriched,
        "total_ideas_in_index": VectorStore.ideas_collection.count(),
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 3. RAG CONTEXT BUILDING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def build_rag_context(idea_text: str, section: str | None = None) -> str:
    """
    Build enriched context for analysis by retrieving:
    - Relevant past analyses from the analyses collection
    - Relevant frameworks/benchmarks from the knowledge collection

    Returns a formatted string to inject into the LLM prompt.
    """
    context_parts = []

    # Retrieve relevant past analyses
    past_analyses = VectorStore.retrieve_relevant_analyses(
        query_text=idea_text,
        n_results=3,
        section_filter=section,
    )

    if past_analyses:
        context_parts.append("=== Insights from similar past analyses ===")
        for i, chunk in enumerate(past_analyses, 1):
            # Truncate to keep context manageable
            content = chunk["content"][:800]
            context_parts.append(
                f"[Past analysis {i} (relevance: {chunk['relevance_score']:.0%})]:\n{content}"
            )

    # Retrieve relevant knowledge base entries
    knowledge = VectorStore.retrieve_knowledge(
        query_text=idea_text,
        n_results=3,
    )

    if knowledge:
        context_parts.append("\n=== Relevant frameworks and market data ===")
        for i, entry in enumerate(knowledge, 1):
            content = entry["content"][:800]
            context_parts.append(
                f"[Reference {i} — {entry['metadata'].get('topic', 'general')}]:\n{content}"
            )

    if not context_parts:
        return ""

    rag_context = "\n\n".join(context_parts)
    logger.debug("Built RAG context: {} chars from {} past + {} knowledge chunks",
                 len(rag_context), len(past_analyses), len(knowledge))

    return rag_context


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 4. INDEX COMPLETED ANALYSIS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def index_analysis(idea_id: str, analysis: Dict[str, Any]) -> None:
    """
    Index a completed analysis into ChromaDB.
    Called after analysis is saved to MongoDB.
    Enables RAG retrieval for future analyses.
    """
    try:
        VectorStore.index_analysis(idea_id, analysis)
    except Exception as e:
        logger.warning("Failed to index analysis for idea {}: {}", idea_id, e)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 5. SEMANTIC SEARCH
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def semantic_search(query: str, collections: List[str] | None = None, n_results: int = 10) -> Dict:
    """
    Search across all ChromaDB collections.
    Returns results grouped by collection.
    """
    return VectorStore.semantic_search(
        query=query,
        collections=collections,
        n_results=n_results,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 6. KNOWLEDGE BASE MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def seed_knowledge() -> int:
    """Load seed documents into the knowledge collection."""
    docs = get_seed_documents()
    return VectorStore.seed_knowledge_base(docs)


def get_vector_stats() -> Dict[str, int]:
    """Return document counts across all collections."""
    return VectorStore.get_stats()
