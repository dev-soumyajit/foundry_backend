"""
database/mongo.py
─────────────────
Data-access layer for the 'ideas' collection.
Keeps all raw Mongo operations in one place so services stay clean.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from bson import ObjectId
from loguru import logger

from config.db import MongoDB


def _oid(id_str: str) -> ObjectId:
    """Convert string to ObjectId with validation."""
    try:
        return ObjectId(id_str)
    except Exception:
        raise ValueError(f"Invalid idea_id: {id_str}")


def _serialise(doc: dict) -> dict:
    """Convert ObjectId to string for JSON serialisation."""
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc


class IdeaRepository:
    """CRUD operations on the ideas collection."""

    @staticmethod
    def _col():
        return MongoDB.get_db()["ideas"]

    # ── CREATE ────────────────────────────────────────────
    @classmethod
    async def create(cls, idea_text: str, user_id: str = "anonymous") -> str:
        """Insert a new idea document; return its string id."""
        doc = {
            "idea": idea_text,
            "user_id": user_id,
            "questions": [],
            "answers": [],
            "analysis": {},
            "score": {},
            "pitch_path": "",
            "status": "submitted",
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
        result = await cls._col().insert_one(doc)
        logger.info("Idea created: {}", result.inserted_id)
        return str(result.inserted_id)

    # ── READ ──────────────────────────────────────────────
    @classmethod
    async def get_by_id(cls, idea_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a single idea by its id."""
        doc = await cls._col().find_one({"_id": _oid(idea_id)})
        return _serialise(doc) if doc else None

    @classmethod
    async def list_all(cls, user_id: str | None = None, limit: int = 50) -> List[Dict]:
        """List ideas, optionally filtered by user_id."""
        query = {"user_id": user_id} if user_id else {}
        cursor = cls._col().find(query).sort("created_at", -1).limit(limit)
        return [_serialise(doc) async for doc in cursor]

    # ── UPDATE HELPERS ────────────────────────────────────
    @classmethod
    async def _update(cls, idea_id: str, fields: Dict[str, Any]) -> bool:
        fields["updated_at"] = datetime.now(timezone.utc)
        result = await cls._col().update_one(
            {"_id": _oid(idea_id)},
            {"$set": fields},
        )
        return result.modified_count > 0

    @classmethod
    async def save_questions(cls, idea_id: str, questions: List[str]) -> bool:
        return await cls._update(idea_id, {"questions": questions, "status": "questions_generated"})

    @classmethod
    async def save_answers(cls, idea_id: str, answers: List[Dict]) -> bool:
        return await cls._update(idea_id, {"answers": answers, "status": "answers_submitted"})

    @classmethod
    async def save_analysis(cls, idea_id: str, analysis: Dict) -> bool:
        return await cls._update(idea_id, {"analysis": analysis, "status": "analyzed"})

    @classmethod
    async def save_score(cls, idea_id: str, score: Dict) -> bool:
        return await cls._update(idea_id, {"score": score, "status": "scored"})

    @classmethod
    async def save_pitch_path(cls, idea_id: str, path: str) -> bool:
        return await cls._update(idea_id, {"pitch_path": path, "status": "pitch_generated"})

    # ── DELETE ────────────────────────────────────────────
    @classmethod
    async def delete(cls, idea_id: str) -> bool:
        result = await cls._col().delete_one({"_id": _oid(idea_id)})
        return result.deleted_count > 0
