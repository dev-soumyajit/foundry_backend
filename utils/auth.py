"""
utils/auth.py
─────────────
Lightweight JWT authentication.
For production, integrate a proper user store + password hashing.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from loguru import logger

from config.settings import get_settings

security = HTTPBearer(auto_error=False)


def create_access_token(subject: str, extra_claims: dict | None = None) -> str:
    """Generate a signed JWT token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=settings.JWT_EXPIRATION_MINUTES),
        **(extra_claims or {}),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and verify a JWT; raises on failure."""
    settings = get_settings()
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired token: {e}",
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> str:
    """
    FastAPI dependency that extracts the user id from the Authorization header.
    If no token is provided, returns 'anonymous' (for demo/dev purposes).
    In production, make this mandatory.
    """
    if credentials is None:
        logger.debug("No auth token – proceeding as anonymous")
        return "anonymous"

    payload = decode_token(credentials.credentials)
    user_id: str = payload.get("sub", "anonymous")
    return user_id
