import asyncio
import logging

from services.e5_model import encode

logger = logging.getLogger(__name__)


class EmbeddingServiceError(Exception):
    """Raised when embedding generation fails."""


class EmbeddingService:

    async def embed_query(self, text: str) -> list[float]:
        try:
            return await asyncio.to_thread(encode, "query: " + text)
        except Exception as exc:
            logger.exception("Failed to embed query text")
            raise EmbeddingServiceError("Failed to embed query text") from exc

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        try:
            return [await asyncio.to_thread(encode, "passage: " + text) for text in texts]
        except Exception as exc:
            logger.exception("Failed to embed %d document chunk(s)", len(texts))
            raise EmbeddingServiceError("Failed to embed document chunks") from exc


embedding_service = EmbeddingService()
