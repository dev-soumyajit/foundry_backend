"""
database/vector_store.py
─────────────────────────
ChromaDB vector store manager.

Manages three collections:
  • ideas       — embeddings of raw idea text (for similarity search)
  • analyses    — chunks of past analyses (for RAG-enhanced new analyses)
  • knowledge   — seeded market data, frameworks, benchmarks (RAG knowledge base)

Embedding model: all-MiniLM-L6-v2 via SentenceTransformer (free, runs locally).
384-dimensional vectors, cosine distance for similarity scoring.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from loguru import logger

from config.settings import get_settings

# Free, local embedding model — no API key needed
# all-MiniLM-L6-v2: 384 dims, fast, good quality for semantic search
_embedding_fn = SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2",
)


class VectorStore:
    """Singleton manager for ChromaDB client and collections."""

    client: chromadb.ClientAPI | None = None


    # Collection handles
    ideas_collection: Any = None
    analyses_collection: Any = None
    knowledge_collection: Any = None

    @classmethod
    def connect(cls) -> None:
        """
        Connect to the ChromaDB server (Docker container) over HTTP.
        Call once on app startup. Logs a warning and continues if ChromaDB is unavailable.
        """
        settings = get_settings()
        logger.info("Connecting to ChromaDB server at {}:{}", settings.CHROMA_HOST, settings.CHROMA_PORT)

        try:
            cls.client = chromadb.HttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT,
            )

            # Get or create the three collections (cosine distance for proper similarity scores 0-1)
            cls.ideas_collection = cls.client.get_or_create_collection(
                name="ideas",
                metadata={"hnsw:space": "cosine"},
                embedding_function=_embedding_fn,
            )

            cls.analyses_collection = cls.client.get_or_create_collection(
                name="analyses",
                metadata={"hnsw:space": "cosine"},
                embedding_function=_embedding_fn,
            )

            cls.knowledge_collection = cls.client.get_or_create_collection(
                name="knowledge",
                metadata={"hnsw:space": "cosine"},
                embedding_function=_embedding_fn,
            )

            logger.info(
                "ChromaDB ready — ideas: {}, analyses: {}, knowledge: {} documents",
                cls.ideas_collection.count(),
                cls.analyses_collection.count(),
                cls.knowledge_collection.count(),
            )
        except Exception as e:
            logger.error("Failed to connect to ChromaDB: {}. Vector features will be unavailable.", e)
            cls.client = None

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # IDEAS COLLECTION — similarity search
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    @classmethod
    def index_idea(cls, idea_id: str, idea_text: str, metadata: dict | None = None) -> None:
        """
        Embed and store an idea. Called when a new idea is submitted.
        Enables "find similar ideas" functionality.
        """
        cls.ideas_collection.upsert(
            ids=[idea_id],
            documents=[idea_text],
            metadatas=[metadata or {"idea_id": idea_id}],
        )
        logger.debug("Indexed idea {} in ChromaDB", idea_id)

    @classmethod
    def find_similar_ideas(
        cls,
        query_text: str,
        n_results: int = 5,
        exclude_id: str | None = None,
    ) -> List[Dict[str, Any]]:
        """
        Find ideas semantically similar to the query text.
        Optionally exclude the querying idea itself from results.
        """
        if cls.ideas_collection.count() == 0:
            return []

        results = cls.ideas_collection.query(
            query_texts=[query_text],
            n_results=n_results + (1 if exclude_id else 0),
        )

        if not results["ids"] or not results["ids"][0]:
            return []

        similar = []
        for i in range(len(results["ids"][0])):
            rid = results["ids"][0][i]
            if exclude_id and rid == exclude_id:
                continue

            similar.append({
                "idea_id": rid,
                "idea_text": results["documents"][0][i],
                "similarity_score": round(max(0.0, 1 - results["distances"][0][i]), 4),
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
            })

        return similar[:n_results]

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ANALYSES COLLECTION — RAG for new analyses
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    @classmethod
    def index_analysis(cls, idea_id: str, analysis: Dict[str, Any]) -> None:
        """
        Chunk and index a completed analysis.
        Each section (market, competitor, risk) becomes a separate document
        so retrieval is granular.
        """
        chunks_indexed = 0

        for section_name, section_data in analysis.items():
            if isinstance(section_data, dict) and "error" not in section_data:
                doc_id = f"{idea_id}_{section_name}"
                doc_text = json.dumps(section_data, indent=2, default=str)

                cls.analyses_collection.upsert(
                    ids=[doc_id],
                    documents=[doc_text],
                    metadatas=[{
                        "idea_id": idea_id,
                        "section": section_name,
                        "type": "analysis",
                    }],
                )
                chunks_indexed += 1

        logger.debug("Indexed {} analysis chunks for idea {}", chunks_indexed, idea_id)

    @classmethod
    def retrieve_relevant_analyses(
        cls,
        query_text: str,
        n_results: int = 5,
        section_filter: str | None = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve past analysis chunks relevant to the query.
        Used to enrich new analyses with insights from previous validations.
        Optionally filter by section type (market_analysis, competitor_analysis, etc).
        """
        if cls.analyses_collection.count() == 0:
            return []

        where_filter = {"section": section_filter} if section_filter else None

        results = cls.analyses_collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where_filter,
        )

        if not results["ids"] or not results["ids"][0]:
            return []

        retrieved = []
        for i in range(len(results["ids"][0])):
            retrieved.append({
                "chunk_id": results["ids"][0][i],
                "content": results["documents"][0][i],
                "relevance_score": round(max(0.0, 1 - results["distances"][0][i]), 4),
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
            })

        return retrieved

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # KNOWLEDGE COLLECTION — seeded reference data
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    @classmethod
    def add_knowledge(cls, doc_id: str, content: str, metadata: dict | None = None) -> None:
        """Add a single knowledge document to the reference collection."""
        cls.knowledge_collection.upsert(
            ids=[doc_id],
            documents=[content],
            metadatas=[metadata or {"type": "knowledge"}],
        )

    @classmethod
    def seed_knowledge_base(cls, documents: List[Dict[str, str]]) -> int:
        """
        Bulk-seed the knowledge base with reference documents.
        Each dict must have: id, content, and optionally metadata fields.
        Returns number of documents indexed.
        """
        if not documents:
            return 0

        ids = [d["id"] for d in documents]
        contents = [d["content"] for d in documents]
        metadatas = [d.get("metadata", {"type": "knowledge"}) for d in documents]

        cls.knowledge_collection.upsert(
            ids=ids,
            documents=contents,
            metadatas=metadatas,
        )

        logger.info("Seeded {} knowledge documents into ChromaDB", len(documents))
        return len(documents)

    @classmethod
    def retrieve_knowledge(
        cls,
        query_text: str,
        n_results: int = 5,
        category_filter: str | None = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant knowledge base entries for a query.
        Used to ground LLM analyses in factual frameworks.
        """
        if cls.knowledge_collection.count() == 0:
            return []

        where_filter = {"category": category_filter} if category_filter else None

        results = cls.knowledge_collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where_filter,
        )

        if not results["ids"] or not results["ids"][0]:
            return []

        retrieved = []
        for i in range(len(results["ids"][0])):
            retrieved.append({
                "doc_id": results["ids"][0][i],
                "content": results["documents"][0][i],
                "relevance_score": round(max(0.0, 1 - results["distances"][0][i]), 4),
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
            })

        return retrieved

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # SEMANTIC SEARCH — cross-collection
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    @classmethod
    def semantic_search(
        cls,
        query: str,
        collections: List[str] | None = None,
        n_results: int = 10,
    ) -> Dict[str, List[Dict]]:
        """
        Search across multiple collections simultaneously.
        Returns results grouped by collection name.
        """
        target_collections = collections or ["ideas", "analyses", "knowledge"]
        results = {}

        collection_map = {
            "ideas": cls.ideas_collection,
            "analyses": cls.analyses_collection,
            "knowledge": cls.knowledge_collection,
        }

        for coll_name in target_collections:
            coll = collection_map.get(coll_name)
            if coll is None or coll.count() == 0:
                results[coll_name] = []
                continue

            raw = coll.query(query_texts=[query], n_results=n_results)
            items = []
            for i in range(len(raw["ids"][0])):
                items.append({
                    "id": raw["ids"][0][i],
                    "content": raw["documents"][0][i][:500],  # truncate for API response
                    "score": round(max(0.0, 1 - raw["distances"][0][i]), 4),
                    "metadata": raw["metadatas"][0][i] if raw["metadatas"] else {},
                })
            results[coll_name] = items

        return results

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # STATS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    @classmethod
    def get_stats(cls) -> Dict[str, int]:
        """Return document counts for all collections."""
        return {
            "ideas": cls.ideas_collection.count() if cls.ideas_collection else 0,
            "analyses": cls.analyses_collection.count() if cls.analyses_collection else 0,
            "knowledge": cls.knowledge_collection.count() if cls.knowledge_collection else 0,
        }
