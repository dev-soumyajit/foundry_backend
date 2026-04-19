"""
services/auth_service.py
────────────────────────
Core authentication business logic: registration, login, OAuth, token management.
"""

from __future__ import annotations

import hashlib
import random
import secrets
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import HTTPException, status
from jose import jwt
from loguru import logger
from passlib.context import CryptContext

from config.settings import get_settings
from database.user_repository import UserRepository

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Helpers ────────────────────────────────────────────

def _hash_password(password: str) -> str:
    return pwd_context.hash(password)


def _verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _build_user_response(user: dict) -> dict:
    return {
        "id": user["_id"],
        "email": user["email"],
        "name": user["name"],
        "avatar_url": user.get("avatar_url"),
        "providers": [p["provider"] for p in user.get("providers", [])],
        "is_email_verified": user.get("is_email_verified", False),
        "created_at": user["created_at"],
    }


async def _generate_tokens_and_store(user: dict) -> dict:
    """Create access + refresh JWT pair and persist refresh hash."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    user_id = user["_id"]

    # Access token (short-lived)
    access_payload = {
        "sub": user_id,
        "email": user["email"],
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.JWT_ACCESS_EXPIRATION_MINUTES),
    }
    access_token = jwt.encode(
        access_payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )

    # Refresh token (long-lived, opaque)
    refresh_token = secrets.token_urlsafe(48)
    refresh_hash = _sha256(refresh_token)
    expires_at = now + timedelta(days=settings.JWT_REFRESH_EXPIRATION_DAYS)

    await UserRepository.add_refresh_token(user_id, refresh_hash, expires_at)
    await UserRepository.remove_expired_refresh_tokens(user_id)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.JWT_ACCESS_EXPIRATION_MINUTES * 60,
        "user": _build_user_response(user),
    }


# ── OTP helpers ────────────────────────────────────

def _generate_otp() -> str:
    """Generate a 6-digit OTP."""
    return f"{random.randint(100000, 999999)}"


async def _generate_and_send_otp(user: dict) -> None:
    """Generate OTP, store hash in DB, send via email."""
    from services.email_service import send_otp_email

    settings = get_settings()
    otp = _generate_otp()
    otp_hash = _sha256(otp)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRATION_MINUTES)

    await UserRepository.set_email_otp(user["_id"], otp_hash, expires_at)
    await send_otp_email(to_email=user["email"], name=user["name"], otp=otp)
    logger.info("OTP sent to {} for user {}", user["email"], user["_id"])


# ── Registration ──────────────────────────────────

async def register_user(email: str, name: str, password: str) -> dict:
    """Create user (unverified) and send OTP email."""
    existing = await UserRepository.find_by_email(email)
    if existing:
        # If the existing user already verified, reject
        if existing.get("is_email_verified", False):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            )
        # If unverified, resend OTP (allow re-registration)
        await _generate_and_send_otp(existing)
        return {
            "success": True,
            "message": "Verification OTP sent to your email",
            "email": email,
            "requires_verification": True,
        }

    password_hash = _hash_password(password)
    user = await UserRepository.create(
        email=email, name=name, password_hash=password_hash, provider="local"
    )
    await _generate_and_send_otp(user)
    return {
        "success": True,
        "message": "Verification OTP sent to your email",
        "email": email,
        "requires_verification": True,
    }


# ── Verify OTP ───────────────────────────────────

async def verify_otp(email: str, otp: str) -> dict:
    """Verify the 6-digit OTP and return tokens on success."""
    settings = get_settings()
    user = await UserRepository.find_by_email(email)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email",
        )

    if user.get("is_email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already verified",
        )

    otp_data = user.get("email_otp")
    if not otp_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No OTP pending — please request a new one",
        )

    # Check attempts
    if otp_data.get("attempts", 0) >= settings.OTP_MAX_ATTEMPTS:
        await UserRepository.clear_otp(user["_id"])
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed attempts — please request a new OTP",
        )

    # Check expiry
    expires_at = otp_data["expires_at"]
    if hasattr(expires_at, "replace"):
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        await UserRepository.clear_otp(user["_id"])
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="OTP has expired — please request a new one",
        )

    # Verify OTP hash
    if _sha256(otp) != otp_data["otp_hash"]:
        attempts = await UserRepository.increment_otp_attempts(user["_id"])
        remaining = settings.OTP_MAX_ATTEMPTS - attempts
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid OTP — {remaining} attempt(s) remaining",
        )

    # ✅ OTP valid — verify email and return tokens
    await UserRepository.verify_email(user["_id"])
    user["is_email_verified"] = True
    logger.info("Email verified for user {}", user["_id"])
    return await _generate_tokens_and_store(user)


# ── Resend OTP ───────────────────────────────────

async def resend_otp(email: str) -> dict:
    """Generate and send a new OTP for an unverified user."""
    user = await UserRepository.find_by_email(email)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email",
        )

    if user.get("is_email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already verified",
        )

    # Rate limit: don't send more than 1 OTP per 60 seconds
    otp_data = user.get("email_otp")
    if otp_data and otp_data.get("created_at"):
        created = otp_data["created_at"]
        if hasattr(created, "replace"):
            created = created.replace(tzinfo=timezone.utc)
        cooldown = created + timedelta(seconds=60)
        if datetime.now(timezone.utc) < cooldown:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Please wait 60 seconds before requesting a new OTP",
            )

    await _generate_and_send_otp(user)
    return {
        "success": True,
        "message": "New verification OTP sent to your email",
        "email": email,
    }

# ── Login ───────────────────────────────────────

async def login_user(email: str, password: str) -> dict:
    user = await UserRepository.find_by_email(email)
    if not user or not user.get("password_hash"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not _verify_password(password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Enforce email verification for local users
    if not user.get("is_email_verified", False):
        # Auto-resend OTP
        await _generate_and_send_otp(user)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified. A new OTP has been sent to your email.",
        )

    return await _generate_tokens_and_store(user)


# ── Google OAuth ──────────────────────────────────────

async def google_auth(id_token: str) -> dict:
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Google OAuth is not configured",
        )

    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": id_token},
        )

    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token",
        )

    info = resp.json()

    if info.get("aud") != settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token audience mismatch",
        )

    if info.get("email_verified") != "true":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google email not verified",
        )

    email = info["email"]
    name = info.get("name", email.split("@")[0])
    avatar_url = info.get("picture")
    provider_id = info["sub"]

    return await _find_or_create_social_user(
        email=email,
        name=name,
        avatar_url=avatar_url,
        provider="google",
        provider_id=provider_id,
    )


# ── GitHub OAuth ──────────────────────────────────────

async def github_auth(code: str) -> dict:
    settings = get_settings()
    if not settings.GITHUB_CLIENT_ID or not settings.GITHUB_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="GitHub OAuth is not configured",
        )

    # Exchange code for access token
    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            "https://github.com/login/oauth/access_token",
            json={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": settings.GITHUB_REDIRECT_URI,
            },
            headers={"Accept": "application/json"},
        )

    if token_resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Failed to exchange GitHub code",
        )

    token_data = token_resp.json()
    gh_access_token = token_data.get("access_token")
    if not gh_access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=token_data.get("error_description", "GitHub token exchange failed"),
        )

    gh_headers = {
        "Authorization": f"Bearer {gh_access_token}",
        "Accept": "application/json",
    }

    # Fetch user profile + emails in parallel
    async with httpx.AsyncClient() as client:
        user_resp = await client.get("https://api.github.com/user", headers=gh_headers)
        emails_resp = await client.get("https://api.github.com/user/emails", headers=gh_headers)

    if user_resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Failed to fetch GitHub user profile",
        )

    gh_user = user_resp.json()
    provider_id = str(gh_user["id"])
    name = gh_user.get("name") or gh_user.get("login", "GitHub User")
    avatar_url = gh_user.get("avatar_url")

    # Find primary verified email
    email = None
    if emails_resp.status_code == 200:
        for entry in emails_resp.json():
            if entry.get("primary") and entry.get("verified"):
                email = entry["email"]
                break

    if not email:
        email = gh_user.get("email")

    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No verified email found on GitHub account",
        )

    return await _find_or_create_social_user(
        email=email,
        name=name,
        avatar_url=avatar_url,
        provider="github",
        provider_id=provider_id,
    )


# ── Shared social user logic ─────────────────────────

async def _find_or_create_social_user(
    email: str,
    name: str,
    avatar_url: str | None,
    provider: str,
    provider_id: str,
) -> dict:
    """Find existing user by email (account linking) or create new."""
    user = await UserRepository.find_by_email(email)

    if user:
        # Check if this provider is already linked
        existing_providers = [p["provider"] for p in user.get("providers", [])]
        if provider not in existing_providers:
            await UserRepository.add_provider(user["_id"], provider, provider_id)
            logger.info("Linked {} provider to user {}", provider, user["_id"])
            # Refetch to get updated providers
            user = await UserRepository.find_by_id(user["_id"])

        # Update avatar if not set
        if not user.get("avatar_url") and avatar_url:
            await UserRepository.update_profile(user["_id"], {"avatar_url": avatar_url})
            user["avatar_url"] = avatar_url
    else:
        user = await UserRepository.create(
            email=email,
            name=name,
            provider=provider,
            provider_id=provider_id,
            avatar_url=avatar_url,
        )

    # Social login users are auto-verified (email confirmed by provider)
    if not user.get("is_email_verified", False):
        await UserRepository.verify_email(user["_id"])
        user["is_email_verified"] = True

    return await _generate_tokens_and_store(user)


# ── Refresh tokens ────────────────────────────────────

async def refresh_tokens(refresh_token: str) -> dict:
    """Validate refresh token, rotate it, return new token pair."""
    token_hash = _sha256(refresh_token)

    # Find user with this refresh token hash
    from config.db import MongoDB
    db = MongoDB.get_db()
    user = await db["users"].find_one(
        {"refresh_tokens.token_hash": token_hash}
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user["_id"] = str(user["_id"])

    # Verify token hasn't expired
    token_entry = next(
        (t for t in user.get("refresh_tokens", []) if t["token_hash"] == token_hash),
        None,
    )
    if not token_entry or token_entry["expires_at"].replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        await UserRepository.remove_refresh_token(user["_id"], token_hash)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired",
        )

    # Rotate: remove old, generate new
    await UserRepository.remove_refresh_token(user["_id"], token_hash)
    return await _generate_tokens_and_store(user)


# ── Logout ────────────────────────────────────────────

async def logout(refresh_token: str) -> None:
    """Revoke a refresh token."""
    token_hash = _sha256(refresh_token)

    from config.db import MongoDB
    db = MongoDB.get_db()
    result = await db["users"].update_one(
        {"refresh_tokens.token_hash": token_hash},
        {"$pull": {"refresh_tokens": {"token_hash": token_hash}}},
    )

    if result.modified_count == 0:
        logger.debug("Refresh token not found during logout (already revoked?)")
