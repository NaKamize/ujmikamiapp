from unittest.mock import AsyncMock

import pytest

import ingest


@pytest.fixture
def portfolio(tmp_path, monkeypatch):
    (tmp_path / "project.md").write_text("Example project", encoding="utf-8")
    (tmp_path / "cv.md").write_text("Work experience", encoding="utf-8")
    monkeypatch.setattr(ingest, "DATA_DIR", tmp_path)
    monkeypatch.setattr(ingest.settings, "embeddings_file", tmp_path / "vectors.json")
    monkeypatch.setattr(ingest, "chroma_service", AsyncMock())
    monkeypatch.setattr(ingest, "embedding_service", AsyncMock())
    ingest.embedding_service.embed_documents.return_value = [[0.1], [0.2]]
    return tmp_path


async def test_build_once_and_reuse_vectors_on_startup(portfolio):
    await ingest.precompute_embeddings()
    ingest.chroma_service.reseed_collection.assert_not_awaited()

    await ingest.run_ingest()
    await ingest.run_ingest()

    texts = ["Work experience", "Example project"]
    ingest.embedding_service.embed_documents.assert_awaited_once_with(texts)
    seed = ingest.chroma_service.reseed_collection
    assert seed.await_count == 2
    assert seed.call_args.kwargs["documents"] == texts
    assert seed.call_args.kwargs["embeddings"] == [[0.1], [0.2]]
    assert [item["category"] for item in seed.call_args.kwargs["metadatas"]] == ["both", "project"]


async def test_changed_text_is_embedded_again(portfolio):
    await ingest.precompute_embeddings()
    (portfolio / "cv.md").write_text("Updated CV", encoding="utf-8")
    ingest.embedding_service.embed_documents.return_value = [[0.3], [0.4]]

    await ingest.run_ingest()

    ingest.embedding_service.embed_documents.assert_awaited_with(["Updated CV", "Example project"])
    assert ingest.chroma_service.reseed_collection.call_args.kwargs["embeddings"] == [[0.3], [0.4]]


async def test_changed_model_invalidates_vectors(portfolio, monkeypatch):
    await ingest.precompute_embeddings()
    monkeypatch.setattr(ingest.settings, "embedding_model", "other-model")
    await ingest.run_ingest()
    assert ingest.embedding_service.embed_documents.await_count == 2


async def test_local_startup_without_precomputed_file(portfolio):
    await ingest.run_ingest()
    ingest.embedding_service.embed_documents.assert_awaited_once_with(["Work experience", "Example project"])
