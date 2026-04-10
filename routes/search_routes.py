"""
routes/search_routes.py
────────────────────────
Endpoints for ChromaDB-powered features:
  • Similar ideas discovery
  • Semantic search across all collections
  • Knowledge base management
  • Vector store stats
"""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from loguru import logger
from pydantic import BaseModel

from models.response_model import APIResponse
from models.idea_model import IdeaIdRequest
from services.vector_service import (
    find_similar_ideas,
    semantic_search,
    seed_knowledge,
    get_vector_stats,
)

router = APIRouter(prefix="/api/v1", tags=["Search & Vectors"])


# ── Request / Response models ────────────────────────────

class SearchRequest(BaseModel):
    query: str
    collections: Optional[List[str]] = None
    n_results: int = 10


class SimilarIdeasRequest(BaseModel):
    idea_id: str
    n_results: int = 5


# ── POST /similar-ideas ──────────────────────────────────
@router.post(
    "/similar-ideas",
    response_model=APIResponse,
    summary="Find similar validated ideas",
    description=(
        "Uses ChromaDB vector similarity to find previously validated ideas "
        "in the same problem space. Returns their scores and verdicts so you "
        "can see how similar ideas have been evaluated."
    ),
)
async def similar_ideas(body: SimilarIdeasRequest):
    try:
        results = await find_similar_ideas(body.idea_id, body.n_results)
        return APIResponse(data=results)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception("Similar ideas search failed")
        raise HTTPException(status_code=500, detail=f"Search failed: {e}")


# ── POST /search ─────────────────────────────────────────
@router.post(
    "/search",
    response_model=APIResponse,
    summary="Semantic search across all data",
    description=(
        "Search across ideas, past analyses, and knowledge base using semantic "
        "similarity. Results are grouped by collection."
    ),
)
async def search(body: SearchRequest):
    try:
        results = semantic_search(
            query=body.query,
            collections=body.collections,
            n_results=body.n_results,
        )
        return APIResponse(data=results)
    except Exception as e:
        logger.exception("Semantic search failed")
        raise HTTPException(status_code=500, detail=f"Search failed: {e}")


# ── GET /search ──────────────────────────────────────────
@router.get(
    "/search",
    response_model=APIResponse,
    summary="Quick semantic search (GET)",
    description="Convenience GET endpoint for semantic search.",
)
async def search_get(
    q: str = Query(..., min_length=2, description="Search query"),
    n: int = Query(default=5, ge=1, le=20, description="Number of results"),
):
    try:
        results = semantic_search(query=q, n_results=n)
        return APIResponse(data=results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {e}")


# ── POST /admin/seed-knowledge ───────────────────────────
@router.post(
    "/admin/seed-knowledge",
    response_model=APIResponse,
    summary="Seed the knowledge base",
    description=(
        "Loads startup frameworks, market benchmarks, and industry data into "
        "ChromaDB. Safe to call multiple times — uses upsert."
    ),
)
async def seed_knowledge_route():
    try:
        count = seed_knowledge()
        return APIResponse(
            message=f"Knowledge base seeded with {count} documents",
            data={"documents_indexed": count},
        )
    except Exception as e:
        logger.exception("Knowledge seeding failed")
        raise HTTPException(status_code=500, detail=f"Seeding failed: {e}")


# ── GET /vector-stats ────────────────────────────────────
@router.get(
    "/vector-stats",
    response_model=APIResponse,
    summary="ChromaDB collection statistics",
    description="Returns document counts for all ChromaDB collections.",
)
async def vector_stats():
    stats = get_vector_stats()
    return APIResponse(data=stats)
