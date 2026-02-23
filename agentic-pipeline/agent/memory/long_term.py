"""Long-term memory via QdrantDB: store and retrieve user preferences, facts, and summaries."""

import uuid
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

from agent.config import settings
from agent.logging_config import get_logger

logger = get_logger(__name__)

# Collection names
PREFERENCES_COLLECTION = "user_preferences"
FACTS_COLLECTION = "user_facts"
SUMMARIES_COLLECTION = "session_summaries"


class LongTermMemory:
    """QdrantDB-backed long-term memory with semantic search."""

    def __init__(self):
        self.client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
        self.encoder = SentenceTransformer(settings.embedding_model)
        self.dim = settings.embedding_dimension
        self._ensure_collections()

    def _ensure_collections(self) -> None:
        """Create collections if they don't exist."""
        for name in [PREFERENCES_COLLECTION, FACTS_COLLECTION, SUMMARIES_COLLECTION]:
            try:
                self.client.get_collection(name)
            except Exception:
                self.client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(size=self.dim, distance=Distance.COSINE),
                )
                logger.info("collection_created", name=name)

    def _embed(self, text: str) -> list[float]:
        return self.encoder.encode(text).tolist()

    async def store_preference(self, user_id: str, text: str) -> None:
        """Store a user preference."""
        vector = self._embed(text)
        point = PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={"user_id": user_id, "text": text, "type": "preference"},
        )
        self.client.upsert(collection_name=PREFERENCES_COLLECTION, points=[point])
        logger.info("preference_stored", user_id=user_id, text=text[:50])

    async def store_fact(self, user_id: str, text: str) -> None:
        """Store a user fact."""
        vector = self._embed(text)
        point = PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={"user_id": user_id, "text": text, "type": "fact"},
        )
        self.client.upsert(collection_name=FACTS_COLLECTION, points=[point])
        logger.info("fact_stored", user_id=user_id, text=text[:50])

    async def store_summary(self, session_id: str, text: str) -> None:
        """Store a conversation summary."""
        vector = self._embed(text)
        point = PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={"session_id": session_id, "text": text, "type": "summary"},
        )
        self.client.upsert(collection_name=SUMMARIES_COLLECTION, points=[point])
        logger.info("summary_stored", session_id=session_id)

    async def recall_preferences(self, user_id: str, query: str, limit: int = 5) -> list[dict]:
        """Semantic search over user preferences."""
        return self._search(PREFERENCES_COLLECTION, user_id, query, limit)

    async def recall_facts(self, user_id: str, query: str, limit: int = 5) -> list[dict]:
        """Semantic search over user facts."""
        return self._search(FACTS_COLLECTION, user_id, query, limit)

    def _search(self, collection: str, user_id: str, query: str, limit: int) -> list[dict]:
        """Run a semantic search filtered by user_id."""
        vector = self._embed(query)
        try:
            results = self.client.search(
                collection_name=collection,
                query_vector=vector,
                limit=limit,
                query_filter={
                    "must": [{"key": "user_id", "match": {"value": user_id}}],
                },
            )
            return [
                {"text": r.payload.get("text", ""), "score": r.score, "type": r.payload.get("type", "")}
                for r in results
            ]
        except Exception as e:
            logger.warning("memory_search_error", collection=collection, error=str(e))
            return []


_ltm_instance: LongTermMemory | None = None


def get_ltm() -> LongTermMemory:
    """Singleton access to long-term memory."""
    global _ltm_instance
    if _ltm_instance is None:
        _ltm_instance = LongTermMemory()
    return _ltm_instance
