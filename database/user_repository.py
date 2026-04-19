"""
database/user_repository.py
───────────────────────────
Data-access layer for the 'users' collection.
Follows the same pattern as IdeaRepository in database/mongo.py.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from bson import ObjectId
from loguru import logger

from config.db import MongoDB


def _oid(id_str: str) -> ObjectId:
    try:
        return ObjectId(id_str)
    except Exception:
        raise ValueError(f"Invalid user_id: {id_str}")


def _serialise(doc: dict) -> dict:
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc


class UserRepository:
    """CRUD operations on the users collection."""

    @staticmethod
    def _col():
        return MongoDB.get_db()["users"]

    # ── FIND ──────────────────────────────────────────────

    @classmethod
    async def find_by_email(cls, email: str) -> Optional[Dict[str, Any]]:
        doc = await cls._col().find_one({"email": email.lower()})
        return _serialise(doc) if doc else None

    @classmethod
    async def find_by_id(cls, user_id: str) -> Optional[Dict[str, Any]]:
        doc = await cls._col().find_one({"_id": _oid(user_id)})
        return _serialise(doc) if doc else None

    @classmethod
    async def find_by_provider(
        cls, provider: str, provider_id: str
    ) -> Optional[Dict[str, Any]]:
        doc = await cls._col().find_one(
            {"providers": {"$elemMatch": {"provider": provider, "provider_id": provider_id}}}
        )
        return _serialise(doc) if doc else None

    # ── CREATE ────────────────────────────────────────────

    @classmethod
    async def create(
        cls,
        email: str,
        name: str,
        password_hash: Optional[str] = None,
        provider: str = "local",
        provider_id: Optional[str] = None,
        avatar_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        doc = {
            "email": email.lower(),
            "name": name,
            "password_hash": password_hash,
            "providers": [{"provider": provider, "provider_id": provider_id}],
            "avatar_url": avatar_url,
            "is_active": True,
            "is_email_verified": False,
            "email_otp": None,
            "refresh_tokens": [],
            "created_at": now,
            "updated_at": now,
        }
        result = await cls._col().insert_one(doc)
        doc["_id"] = str(result.inserted_id)
        logger.info("User created: {} ({})", email, doc["_id"])
        return doc

    # ── UPDATE ────────────────────────────────────────────

    @classmethod
    async def add_provider(
        cls, user_id: str, provider: str, provider_id: str
    ) -> bool:
        result = await cls._col().update_one(
            {"_id": _oid(user_id)},
            {
                "$push": {"providers": {"provider": provider, "provider_id": provider_id}},
                "$set": {"updated_at": datetime.now(timezone.utc)},
            },
        )
        return result.modified_count > 0

    @classmethod
    async def set_password(cls, user_id: str, password_hash: str) -> bool:
        result = await cls._col().update_one(
            {"_id": _oid(user_id)},
            {"$set": {"password_hash": password_hash, "updated_at": datetime.now(timezone.utc)}},
        )
        return result.modified_count > 0

    @classmethod
    async def update_profile(cls, user_id: str, fields: Dict[str, Any]) -> bool:
        fields["updated_at"] = datetime.now(timezone.utc)
        result = await cls._col().update_one(
            {"_id": _oid(user_id)},
            {"$set": fields},
        )
        return result.modified_count > 0

    # ── REFRESH TOKENS ────────────────────────────────────

    @classmethod
    async def add_refresh_token(
        cls, user_id: str, token_hash: str, expires_at: datetime
    ) -> bool:
        result = await cls._col().update_one(
            {"_id": _oid(user_id)},
            {
                "$push": {
                    "refresh_tokens": {
                        "token_hash": token_hash,
                        "expires_at": expires_at,
                        "created_at": datetime.now(timezone.utc),
                    }
                }
            },
        )
        return result.modified_count > 0

    @classmethod
    async def remove_refresh_token(cls, user_id: str, token_hash: str) -> bool:
        result = await cls._col().update_one(
            {"_id": _oid(user_id)},
            {"$pull": {"refresh_tokens": {"token_hash": token_hash}}},
        )
        return result.modified_count > 0

    @classmethod
    async def remove_expired_refresh_tokens(cls, user_id: str) -> None:
        now = datetime.now(timezone.utc)
        await cls._col().update_one(
            {"_id": _oid(user_id)},
            {"$pull": {"refresh_tokens": {"expires_at": {"$lt": now}}}},
        )

    # ── EMAIL VERIFICATION (OTP) ──────────────────────────

    @classmethod
    async def set_email_otp(
        cls, user_id: str, otp_hash: str, expires_at: datetime
    ) -> bool:
        """Store a hashed OTP with expiry and reset attempt counter."""
        result = await cls._col().update_one(
            {"_id": _oid(user_id)},
            {
                "$set": {
                    "email_otp": {
                        "otp_hash": otp_hash,
                        "expires_at": expires_at,
                        "attempts": 0,
                        "created_at": datetime.now(timezone.utc),
                    },
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )
        return result.modified_count > 0

    @classmethod
    async def increment_otp_attempts(cls, user_id: str) -> int:
        """Increment OTP attempt counter and return new count."""
        result = await cls._col().find_one_and_update(
            {"_id": _oid(user_id)},
            {"$inc": {"email_otp.attempts": 1}},
            return_document=True,
        )
        if result and result.get("email_otp"):
            return result["email_otp"].get("attempts", 0)
        return 0

    @classmethod
    async def verify_email(cls, user_id: str) -> bool:
        """Mark email as verified and clear the OTP."""
        result = await cls._col().update_one(
            {"_id": _oid(user_id)},
            {
                "$set": {
                    "is_email_verified": True,
                    "email_otp": None,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )
        return result.modified_count > 0

    @classmethod
    async def clear_otp(cls, user_id: str) -> bool:
        """Clear OTP data without verifying email."""
        result = await cls._col().update_one(
            {"_id": _oid(user_id)},
            {
                "$set": {
                    "email_otp": None,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )
        return result.modified_count > 0
