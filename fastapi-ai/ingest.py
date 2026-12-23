import argparse
import asyncio
import json
import logging
import uuid
from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config.logging import configure_logging
from config.settings import settings
from services.chroma_service import chroma_service
from services.e5_model import MODEL_ID
from services.embedding_service import embedding_service

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent / "data"

CATEGORY_OVERRIDES = {
    "cv.md": "both",
}


def load_documents():
    loader = DirectoryLoader(str(DATA_DIR), glob="**/*.md", loader_cls=TextLoader)
    return sorted(loader.load(), key=lambda document: document.metadata["source"])


def infer_document_category(document):
    text = document.page_content.lower()
    source = Path(document.metadata.get("source", "")).name

    if source == "cv.md":
        if "experience" in text or "ixperta" in text or "honeywell" in text or "anthology" in text:
            return "career"
        if "education" in text or "university" in text or "master" in text or "bachelor" in text:
            return "academic"
        if "project" in text or "selected computer vision projects" in text:
            return "project"
        return "both"

    if any(keyword in text for keyword in ["thesis", "university", "research", "publication", "academic"]):
        return "academic"
    if any(keyword in text for keyword in ["experience", "job", "company", "works at", "worked at", "role"]):
        return "career"
    return "project"


def split_documents(documents):
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks = splitter.split_documents(documents)
    for chunk in chunks:
        filename = Path(chunk.metadata.get("source", "")).name
        chunk.metadata["category"] = CATEGORY_OVERRIDES.get(filename, infer_document_category(chunk))
    return chunks


async def precompute_embeddings() -> None:
    """Save document vectors during the Docker build without contacting Chroma."""
    path = settings.embeddings_file
    if path is None:
        raise ValueError("Set EMBEDDINGS_FILE before running --precompute")

    chunks = split_documents(load_documents())
    texts = [chunk.page_content for chunk in chunks]
    vectors = await embedding_service.embed_documents(texts)
    data = {"model": MODEL_ID, "texts": texts, "vectors": vectors}
    path.write_text(json.dumps(data), encoding="utf-8")
    logger.info("Saved %d document vectors to %s", len(vectors), path)


async def get_document_vectors(texts: list[str]) -> list[list[float]]:
    path = settings.embeddings_file
    if path is not None and path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        # Local development can mount newer Markdown files over the built image.
        if data["model"] == MODEL_ID and data["texts"] == texts:
            logger.info("Using precomputed document vectors from %s", path)
            return data["vectors"]

    logger.info("No matching precomputed vectors. Embedding %d chunks", len(texts))
    return await embedding_service.embed_documents(texts)


async def run_ingest() -> None:
    """Seed Chroma with the current documents and their matching vectors."""
    chunks = split_documents(load_documents())
    texts = [chunk.page_content for chunk in chunks]
    vectors = await get_document_vectors(texts)

    await chroma_service.reseed_collection(
        collection_name=settings.chroma_collection_name,
        ids=[str(uuid.uuid4()) for _ in chunks],
        documents=texts,
        embeddings=vectors,
        metadatas=[chunk.metadata for chunk in chunks],
    )
    logger.info("Seeded %d chunk(s) into Chroma collection '%s'", len(chunks), settings.chroma_collection_name)


if __name__ == "__main__":
    configure_logging()
    parser = argparse.ArgumentParser()
    parser.add_argument("--precompute", action="store_true", help="Save document embeddings instead of seeding Chroma")
    args = parser.parse_args()
    if args.precompute:
        asyncio.run(precompute_embeddings())
    else:
        asyncio.run(run_ingest())
