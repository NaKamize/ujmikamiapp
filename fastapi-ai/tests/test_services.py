from unittest.mock import AsyncMock, MagicMock, patch

import langchain_ollama
import langchain_openai
import numpy as np
import pytest

from services import e5_model
from services.chroma_service import ChromaService, ChromaServiceError
from services.embedding_service import EmbeddingService, EmbeddingServiceError
from services.llm_service import LLMService, LLMServiceError


async def test_chroma_service_query_wraps_connection_errors():
    service = ChromaService()

    with patch("services.chroma_service.chromadb.AsyncHttpClient", side_effect=ConnectionError("refused")):
        with pytest.raises(ChromaServiceError):
            await service.query("some_collection", [0.1, 0.2])


async def test_chroma_service_query_returns_documents():
    service = ChromaService()

    fake_collection = AsyncMock()
    fake_collection.query.return_value = {"documents": [["a", "b"]]}
    fake_client = AsyncMock()
    fake_client.get_or_create_collection.return_value = fake_collection
    service._client = fake_client  # simulate an already-connected client

    result = await service.query("some_collection", [0.1, 0.2])

    assert result == ["a", "b"]


async def test_llm_service_invoke_wraps_errors():
    service = LLMService()
    service._llm = AsyncMock()
    service._llm.ainvoke.side_effect = ConnectionError("refused")

    with pytest.raises(LLMServiceError):
        await service.invoke("hello")


async def test_llm_service_invoke_returns_content():
    service = LLMService()
    fake_message = type("Msg", (), {"content": "hi there"})()
    service._llm = AsyncMock()
    service._llm.ainvoke.return_value = fake_message

    result = await service.invoke("hello")

    assert result == "hi there"


async def test_embedding_service_uses_e5_prefixes():
    service = EmbeddingService()
    with patch("services.embedding_service.encode", return_value=[1.0]) as encode:
        assert await service.embed_query("Kde pracuje?") == [1.0]
        encode.assert_called_once_with("query: Kde pracuje?")
        encode.reset_mock()
        assert await service.embed_documents(["First", "Second"]) == [[1.0], [1.0]]
        assert [call.args[0] for call in encode.call_args_list] == ["passage: First", "passage: Second"]


def test_e5_averages_token_vectors_and_normalizes():
    tokenizer = MagicMock()
    tokenizer.encode.return_value = MagicMock(ids=[5, 6], attention_mask=[1, 1], type_ids=[0, 0])
    session = MagicMock()
    session.run.return_value = [np.array([[[6.0, 0.0], [0.0, 8.0]]])]

    with patch.object(e5_model, "load_model", return_value=(tokenizer, session)):
        assert e5_model.encode("query: hello") == pytest.approx([0.6, 0.8])

    inputs = session.run.call_args.args[1]
    assert inputs["input_ids"].tolist() == [[5, 6]]
    assert inputs["attention_mask"].tolist() == [[1, 1]]
    assert inputs["token_type_ids"].tolist() == [[0, 0]]


async def test_embedding_service_wraps_errors():
    service = EmbeddingService()
    with patch("services.embedding_service.encode", side_effect=RuntimeError("model not loaded")):
        with pytest.raises(EmbeddingServiceError):
            await service.embed_query("hello")
        with pytest.raises(EmbeddingServiceError):
            await service.embed_documents(["hello"])


def test_llm_service_defaults_to_ollama():
    service = LLMService()

    assert isinstance(service._llm, langchain_ollama.ChatOllama)


def test_llm_service_uses_azure_openai_when_selected():
    service = LLMService(provider="azure_openai")

    assert isinstance(service._llm, langchain_openai.AzureChatOpenAI)


def test_llm_service_rejects_unknown_provider():
    with pytest.raises(ValueError):
        LLMService(provider="bedrock")


async def test_chroma_service_embedded_mode_uses_sync_client():
    service = ChromaService(mode="embedded")

    fake_collection = MagicMock()
    fake_collection.query.return_value = {"documents": [["chunk"]]}
    fake_client = MagicMock()
    fake_client.get_or_create_collection.return_value = fake_collection
    service._client = fake_client

    result = await service.query("some_collection", [0.1])

    assert result == ["chunk"]
