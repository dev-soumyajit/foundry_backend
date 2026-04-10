"""
routes/analysis_routes.py
──────────────────────────
Endpoints for analysis, scoring, pitch deck generation, and auth.
"""

from __future__ import annotations

import os

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from loguru import logger

from models.idea_model import (
    AnalysisResponse,
    IdeaIdRequest,
    PitchDeckResponse,
    ScoreResponse,
)
from models.response_model import APIResponse, TokenRequest, TokenResponse
from services.analysis_service import perform_analysis
from services.scoring_service import compute_score
from services.pitch_service import generate_pitch_deck
from utils.auth import create_access_token

router = APIRouter(prefix="/api/v1", tags=["Analysis"])


# ── POST /analyze ─────────────────────────────────────────
@router.post(
    "/analyze",
    response_model=APIResponse,
    summary="Perform deep AI analysis",
    description=(
        "Runs market analysis, competitor analysis, and risk analysis in parallel "
        "using LangChain chains. Requires answers to be submitted first."
    ),
)
async def analyze(body: IdeaIdRequest):
    try:
        analysis = await perform_analysis(body.idea_id)
        return APIResponse(data=analysis)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception("Analysis failed for idea_id={}", body.idea_id)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {e}")


# ── POST /score ───────────────────────────────────────────
@router.post(
    "/score",
    response_model=APIResponse,
    summary="Compute feasibility score",
    description="Generates a weighted feasibility score (0-100) with category breakdown.",
)
async def score(body: IdeaIdRequest):
    try:
        score_data = await compute_score(body.idea_id)
        return APIResponse(data=score_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Scoring failed for idea_id={}", body.idea_id)
        raise HTTPException(status_code=500, detail=f"Scoring failed: {e}")


# ── POST /generate-pitch ─────────────────────────────────
@router.post(
    "/generate-pitch",
    response_model=PitchDeckResponse,
    summary="Generate pitch deck",
    description="Creates a professional 10-slide PPTX pitch deck using AI-generated content.",
)
async def generate_pitch(body: IdeaIdRequest):
    try:
        path = await generate_pitch_deck(body.idea_id)
        return PitchDeckResponse(idea_id=body.idea_id, download_path=f"/api/v1/download-pitch/{body.idea_id}")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Pitch generation failed for idea_id={}", body.idea_id)
        raise HTTPException(status_code=500, detail=f"Pitch generation failed: {e}")


# ── GET /download-pitch/{idea_id} ────────────────────────
@router.get(
    "/download-pitch/{idea_id}",
    summary="Download pitch deck file",
    description="Returns the generated .pptx file for download.",
)
async def download_pitch(idea_id: str):
    from config.settings import get_settings
    settings = get_settings()
    filepath = os.path.join(settings.PITCH_DECK_DIR, f"pitch_deck_{idea_id}.pptx")

    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Pitch deck not found. Generate it first.")

    return FileResponse(
        path=filepath,
        filename=f"pitch_deck_{idea_id}.pptx",
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )


# ── POST /auth/token ─────────────────────────────────────
auth_router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@auth_router.post(
    "/token",
    response_model=TokenResponse,
    summary="Get JWT token",
    description=(
        "Simple JWT token generation for demo purposes. "
        "In production, integrate a proper user store with password hashing."
    ),
)
async def login(body: TokenRequest):
    # Demo auth – accept any username/password
    # In production: validate against a user database
    if not body.username or not body.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username and password required",
        )

    token = create_access_token(subject=body.username)

    from config.settings import get_settings
    settings = get_settings()
    return TokenResponse(
        access_token=token,
        expires_in=settings.JWT_EXPIRATION_MINUTES * 60,
    )
