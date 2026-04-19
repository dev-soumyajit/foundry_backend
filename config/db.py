"""
config/db.py
────────────
Async MongoDB connection manager using Motor.
Provides a single reusable database handle for the application lifetime.
"""

from __future__ import annotations

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from loguru import logger

from config.settings import get_settings


class MongoDB:
    """Manages the lifecycle of the async MongoDB connection."""

    client: AsyncIOMotorClient | None = None
    db: AsyncIOMotorDatabase | None = None

    @classmethod
    async def connect(cls) -> None:
        """Open connection pool and verify connectivity."""
        settings = get_settings()
        logger.info("Connecting to MongoDB at {}", settings.MONGO_URI)

        cls.client = AsyncIOMotorClient(
            settings.MONGO_URI,
            maxPoolSize=50,
            minPoolSize=10,
            serverSelectionTimeoutMS=5000,
        )
        cls.db = cls.client[settings.MONGO_DB_NAME]

        # Ping to fail-fast on bad credentials / unreachable host
        await cls.client.admin.command("ping")
        logger.info("MongoDB connected – database: {}", settings.MONGO_DB_NAME)

        # Ensure indexes
        await cls._ensure_indexes()

    @classmethod
    async def disconnect(cls) -> None:
        """Gracefully close the connection pool."""
        if cls.client:
            cls.client.close()
            logger.info("MongoDB connection closed")

    @classmethod
    async def _ensure_indexes(cls) -> None:
        """Create indexes for performance-critical queries."""
        ideas = cls.db["ideas"]
        await ideas.create_index("created_at")
        await ideas.create_index("user_id")

        users = cls.db["users"]
        await users.create_index("email", unique=True)
        await users.create_index(
            [("providers.provider", 1), ("providers.provider_id", 1)],
            sparse=True,
        )
        logger.debug("MongoDB indexes ensured")

    @classmethod
    def get_db(cls) -> AsyncIOMotorDatabase:
        """Return the active database handle (call after connect)."""
        if cls.db is None:
            raise RuntimeError("Database not initialised – call MongoDB.connect() first")
        return cls.db
