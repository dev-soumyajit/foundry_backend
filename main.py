"""
main.py
───────
Application entry point for Foundry — AI-powered startup idea validation.

Initialises FastAPI, registers routes, middleware, and lifecycle events.

Run with:
    uvicorn main:app --reload --port 8000
"""

from __future__ import annotations

import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from config.db import MongoDB
from config.settings import get_settings
from database.vector_store import VectorStore
from models.response_model import HealthCheckResponse
from routes.idea_routes import router as idea_router
from routes.analysis_routes import router as analysis_router
from routes.auth_routes import router as auth_router
from routes.search_routes import router as search_router


# ── Logging ───────────────────────────────────────────────
def _configure_logging():
    settings = get_settings()
    logger.remove()
    logger.add(
        sys.stdout,
        level=settings.LOG_LEVEL,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        ),
        colorize=True,
    )
    logger.add(
        "logs/app.log",
        rotation="10 MB",
        retention="7 days",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
    )


_configure_logging()


# ── Lifespan ──────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    logger.info("🚀 Starting Foundry backend")
    await MongoDB.connect()
    VectorStore.connect()
    logger.info("ChromaDB vector store initialised")
    yield
    logger.info("🛑 Shutting down")
    await MongoDB.disconnect()


# ── App factory ───────────────────────────────────────────
settings = get_settings()

app = FastAPI(
    title="Foundry",
    description=(
        "Where raw ideas become fundable startups. "
        "Foundry validates startup ideas using AI — generating targeted questions, "
        "performing market / competitor / risk analysis with RAG-enhanced intelligence, "
        "computing feasibility scores, and creating investor pitch decks."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


# ── CORS ──────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global exception handler ─────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on {} {}", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": "Internal server error",
            "detail": str(exc) if not settings.is_production else None,
        },
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"success": False, "error": str(exc)},
    )


# ── Routes ────────────────────────────────────────────────
app.include_router(idea_router)
app.include_router(analysis_router)
app.include_router(auth_router)
app.include_router(search_router)


# ── Health check ──────────────────────────────────────────
@app.get(
    "/health",
    response_model=HealthCheckResponse,
    tags=["System"],
    summary="Health check",
)
async def health():
    """Returns service health status."""
    vector_stats = VectorStore.get_stats() if VectorStore.client else {}
    return HealthCheckResponse(
        environment=settings.APP_ENV,
        database="connected" if MongoDB.db is not None else "disconnected",
    )


@app.get("/", tags=["System"], summary="Root")
async def root():
    return {
        "service": "Foundry",
        "tagline": "Where raw ideas become fundable startups",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


# ── Direct execution ─────────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.APP_PORT,
        reload=not settings.is_production,
        log_level=settings.LOG_LEVEL.lower(),
    )
