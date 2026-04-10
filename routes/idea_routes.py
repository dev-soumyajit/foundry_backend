"""
routes/idea_routes.py
──────────────────────
Endpoints for idea lifecycle: submit, retrieve, list, answer questions.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger

from models.idea_model import (
    AnswerItem,
    IdeaCreateRequest,
    IdeaCreateResponse,
    IdeaFullResponse,
    IdeaIdRequest,
    QuestionsResponse,
    SubmitAnswersRequest,
)
from models.response_model import APIResponse
from services.idea_service import create_idea, get_idea, get_idea_or_404, list_ideas
from services.question_service import generate_questions
from services.vector_service import index_idea
from database.mongo import IdeaRepository
from utils.auth import get_current_user

router = APIRouter(prefix="/api/v1", tags=["Ideas"])


# ── POST /idea ────────────────────────────────────────────
@router.post(
    "/idea",
    response_model=IdeaCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new startup idea",
    description="Accepts a startup idea description, stores it in MongoDB, and returns an idea_id.",
)
async def submit_idea(
    body: IdeaCreateRequest,
    user_id: str = Depends(get_current_user),
):
    try:
        idea_id = await create_idea(body.idea, user_id)
        # Index in ChromaDB for similarity search
        index_idea(idea_id, body.idea, user_id)
        return IdeaCreateResponse(idea_id=idea_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── GET /idea/{idea_id} ──────────────────────────────────
@router.get(
    "/idea/{idea_id}",
    response_model=APIResponse,
    summary="Get idea details",
    description="Retrieve the full idea document including analysis, score, and pitch path.",
)
async def get_idea_detail(idea_id: str):
    idea = await get_idea(idea_id)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    return APIResponse(data=idea)


# ── GET /ideas ────────────────────────────────────────────
@router.get(
    "/ideas",
    response_model=APIResponse,
    summary="List all ideas",
)
async def list_all_ideas(user_id: str = Depends(get_current_user)):
    ideas = await list_ideas(user_id if user_id != "anonymous" else None)
    return APIResponse(data=ideas)


# ── POST /generate-questions ─────────────────────────────
@router.post(
    "/generate-questions",
    response_model=QuestionsResponse,
    summary="Generate validation questions",
    description="Uses AI to generate targeted validation questions for the given idea.",
)
async def generate_questions_route(body: IdeaIdRequest):
    try:
        questions = await generate_questions(body.idea_id)
        return QuestionsResponse(idea_id=body.idea_id, questions=questions)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception("Question generation failed")
        raise HTTPException(status_code=500, detail=f"Question generation failed: {e}")


# ── POST /submit-answers ─────────────────────────────────
@router.post(
    "/submit-answers",
    response_model=APIResponse,
    summary="Submit answers to validation questions",
)
async def submit_answers(body: SubmitAnswersRequest):
    try:
        await get_idea_or_404(body.idea_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Idea not found")

    answers_dicts = [a.model_dump() for a in body.answers]
    saved = await IdeaRepository.save_answers(body.idea_id, answers_dicts)

    if not saved:
        raise HTTPException(status_code=500, detail="Failed to save answers")

    return APIResponse(message="Answers submitted successfully", data={"count": len(answers_dicts)})
