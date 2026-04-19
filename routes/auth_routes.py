"""
routes/auth_routes.py
──────────────────────
Dedicated authentication endpoints: registration, login, OAuth,
email verification (OTP), token refresh, logout.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger

from models.user_model import (
    AuthResponse,
    GitHubAuthRequest,
    GoogleAuthRequest,
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    RegisterRequest,
    RegisterResponse,
    ResendOTPRequest,
    UserResponse,
    VerifyOTPRequest,
)
from services.auth_service import (
    github_auth,
    google_auth,
    login_user,
    logout,
    refresh_tokens,
    register_user,
    resend_otp,
    verify_otp,
)
from utils.auth import get_current_user_v2

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


# ── POST /register ─────────────────────────────────────────
@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new account",
    description=(
        "Create a new user account with email and password. "
        "A 6-digit OTP is sent to the email for verification. "
        "Use /verify-email to complete registration."
    ),
)
async def register(body: RegisterRequest):
    try:
        result = await register_user(
            email=body.email, name=body.name, password=body.password
        )
        return RegisterResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Registration failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {e}",
        )


# ── POST /verify-email ────────────────────────────────────
@router.post(
    "/verify-email",
    response_model=AuthResponse,
    summary="Verify email with OTP",
    description=(
        "Submit the 6-digit OTP received via email. "
        "On success, the email is marked as verified and access + refresh tokens are returned."
    ),
)
async def verify_email(body: VerifyOTPRequest):
    try:
        result = await verify_otp(email=body.email, otp=body.otp)
        return AuthResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Email verification failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Verification failed: {e}",
        )


# ── POST /resend-otp ──────────────────────────────────────
@router.post(
    "/resend-otp",
    status_code=status.HTTP_200_OK,
    summary="Resend verification OTP",
    description=(
        "Request a new OTP for email verification. "
        "Rate limited to 1 request per 60 seconds."
    ),
)
async def resend_otp_route(body: ResendOTPRequest):
    try:
        result = await resend_otp(email=body.email)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Resend OTP failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Resend failed: {e}",
        )


# ── POST /login ────────────────────────────────────────────
@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Login with email & password",
    description=(
        "Authenticate with email and password. Returns access + refresh token pair. "
        "If email is not verified, returns 403 and auto-sends a new OTP."
    ),
)
async def login(body: LoginRequest):
    try:
        result = await login_user(email=body.email, password=body.password)
        return AuthResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Login failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {e}",
        )


# ── POST /google ───────────────────────────────────────────
@router.post(
    "/google",
    response_model=AuthResponse,
    summary="Google OAuth login",
    description=(
        "Authenticate via Google. Frontend sends the id_token obtained from "
        "Google Sign-In SDK. Backend verifies it and returns JWT tokens. "
        "Email is auto-verified (no OTP needed)."
    ),
)
async def google_login(body: GoogleAuthRequest):
    try:
        result = await google_auth(id_token=body.id_token)
        return AuthResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Google auth failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Google authentication failed: {e}",
        )


# ── POST /github ───────────────────────────────────────────
@router.post(
    "/github",
    response_model=AuthResponse,
    summary="GitHub OAuth login",
    description=(
        "Authenticate via GitHub. Frontend sends the authorization code "
        "received from GitHub OAuth redirect. Backend exchanges it for "
        "an access token, fetches user info, and returns JWT tokens. "
        "Email is auto-verified (no OTP needed)."
    ),
)
async def github_login(body: GitHubAuthRequest):
    try:
        result = await github_auth(code=body.code)
        return AuthResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("GitHub auth failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"GitHub authentication failed: {e}",
        )


# ── POST /refresh ──────────────────────────────────────────
@router.post(
    "/refresh",
    response_model=AuthResponse,
    summary="Refresh access token",
    description=(
        "Exchange a valid refresh token for a new access + refresh token pair. "
        "The old refresh token is revoked (single-use rotation)."
    ),
)
async def refresh(body: RefreshTokenRequest):
    try:
        result = await refresh_tokens(refresh_token=body.refresh_token)
        return AuthResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Token refresh failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Token refresh failed: {e}",
        )


# ── POST /logout ───────────────────────────────────────────
@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout / revoke refresh token",
    description="Revoke the provided refresh token so it can no longer be used.",
)
async def logout_route(body: LogoutRequest):
    try:
        await logout(refresh_token=body.refresh_token)
        return {"success": True, "message": "Logged out successfully"}
    except Exception as e:
        logger.exception("Logout failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Logout failed: {e}",
        )


# ── GET /me ────────────────────────────────────────────────
@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
    description="Returns the authenticated user's profile. Requires a valid access token.",
)
async def get_me(user: dict = Depends(get_current_user_v2)):
    return UserResponse(
        id=user["_id"],
        email=user["email"],
        name=user["name"],
        avatar_url=user.get("avatar_url"),
        providers=[p["provider"] for p in user.get("providers", [])],
        is_email_verified=user.get("is_email_verified", False),
        created_at=user["created_at"],
    )
