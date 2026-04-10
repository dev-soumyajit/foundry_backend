"""
models/idea_model.py
────────────────────
Pydantic schemas for idea-related requests and MongoDB document shapes.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ━━━━━━━━━━━━━━━━━━━━━━━━ REQUEST SCHEMAS ━━━━━━━━━━━━━━━━━━━━━━━━


class IdeaCreateRequest(BaseModel):
    """POST /idea – body"""
    idea: str = Field(..., min_length=10, max_length=5000, description="The startup idea description")

    model_config = {"json_schema_extra": {"examples": [{"idea": "An AI-powered platform that matches freelancers with micro-projects based on their skill gaps to help them upskill while earning."}]}}


class IdeaIdRequest(BaseModel):
    """Generic body carrying only an idea_id"""
    idea_id: str = Field(..., description="MongoDB ObjectId as string")


class AnswerItem(BaseModel):
    """A single question-answer pair"""
    question: str
    answer: str


class SubmitAnswersRequest(BaseModel):
    """POST /submit-answers – body"""
    idea_id: str
    answers: List[AnswerItem] = Field(..., min_length=1)


# ━━━━━━━━━━━━━━━━━━━━━━━ RESPONSE SCHEMAS ━━━━━━━━━━━━━━━━━━━━━━━


class IdeaCreateResponse(BaseModel):
    idea_id: str
    message: str = "Idea submitted successfully"


class QuestionsResponse(BaseModel):
    idea_id: str
    questions: List[str]


class AnalysisResponse(BaseModel):
    idea_id: str
    market_analysis: Dict[str, Any]
    competitor_analysis: Dict[str, Any]
    risk_analysis: Dict[str, Any]


class ScoreResponse(BaseModel):
    idea_id: str
    feasibility_score: float = Field(..., ge=0, le=100)
    breakdown: Dict[str, Any]


class PitchDeckResponse(BaseModel):
    idea_id: str
    download_path: str
    message: str = "Pitch deck generated successfully"


class IdeaFullResponse(BaseModel):
    """Complete idea document returned by GET /idea/{id}"""
    _id: str
    idea: str
    questions: List[str] = []
    answers: List[Dict[str, str]] = []
    analysis: Dict[str, Any] = {}
    score: Dict[str, Any] = {}
    pitch_path: str = ""
    status: str = "submitted"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
