import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.schemas.chat import ChatIn
from app.services import chat_service, rag_service


# ---------- rerank ----------

def test_rerank_empty_chunks():
    assert rag_service.rerank("q", []) == []


def test_rerank_orders_by_score():
    chunks = [{"text": "a"}, {"text": "b"}, {"text": "c"}]
    fake = MagicMock()
    fake.predict.return_value = [0.1, 0.9, 0.5]
    with patch.object(rag_service, "get_reranker", return_value=fake):
        result = rag_service.rerank("q", chunks, top_k=2)
    assert [c["text"] for c in result] == ["b", "c"]


def test_rerank_falls_back_when_model_unavailable():
    chunks = [{"text": "a"}, {"text": "b"}]
    with patch.object(rag_service, "get_reranker", side_effect=Exception("no model")):
        result = rag_service.rerank("q", chunks, top_k=1)
    assert result == [{"text": "a"}]


# ---------- index_document ----------

def test_index_document_skips_same_content():
    with patch.object(rag_service.document_repository, "ensure_index"), \
         patch.object(rag_service.document_repository, "document_exists", return_value=True):
        result = rag_service.index_document("policy.pdf", "hello", "teja@example.com")
    assert result == 0


def test_index_document_chunks_embeds_and_indexes():
    fake_embeddings = MagicMock()
    fake_embeddings.embed_documents.return_value = [[0.1, 0.2]]
    with patch.object(rag_service.document_repository, "ensure_index"), \
         patch.object(rag_service.document_repository, "document_exists", return_value=False), \
         patch.object(rag_service.document_repository, "delete_document_chunks"), \
         patch.object(rag_service.document_repository, "index_chunks", return_value=1) as index_chunks, \
         patch.object(rag_service, "get_embeddings", return_value=fake_embeddings):
        result = rag_service.index_document("policy.pdf", "hello world", "teja@example.com")
    assert result == 1
    chunk = index_chunks.call_args.args[0][0]
    assert chunk["filename"] == "policy.pdf"
    assert chunk["text"] == "hello world"


# ---------- hybrid_search + prompt ----------

def test_hybrid_search_fuses_bm25_and_knn():
    hit_a = {"id": "1", "text": "meal limit", "filename": "policy.pdf", "chunk_index": 0}
    hit_b = {"id": "2", "text": "leave days", "filename": "hr.pdf", "chunk_index": 1}
    fake_embeddings = MagicMock()
    fake_embeddings.embed_query.return_value = [0.1, 0.2]
    with patch.object(rag_service, "get_embeddings", return_value=fake_embeddings), \
         patch.object(rag_service.document_repository, "search_bm25", return_value=[hit_a, hit_b]), \
         patch.object(rag_service.document_repository, "search_knn", return_value=[hit_a]), \
         patch.object(rag_service, "rerank", side_effect=lambda q, pool, top_k: pool):
        result = rag_service.hybrid_search("meal limit?")
    assert result[0]["id"] == "1"  # in both lists -> highest RRF score
    assert result[0]["rrf_score"] > result[1]["rrf_score"]


def test_build_rag_prompt_includes_context_and_question():
    hits = [{"filename": "policy.pdf", "chunk_index": 3, "text": "Meals above 5000 need approval."}]
    with patch.object(rag_service, "hybrid_search", return_value=hits):
        prompt = rag_service.build_rag_prompt("meal limit?")
    assert "Meals above 5000 need approval." in prompt
    assert "meal limit?" in prompt


# ---------- chat_service ----------

def test_generate_reply_success():
    fake_llm = MagicMock()
    fake_llm.ainvoke = AsyncMock(return_value=MagicMock(content="Hello"))
    with patch.object(chat_service.circuit_breaker, "is_open", return_value=False), \
         patch.object(chat_service, "get_llm", return_value=fake_llm):
        result = asyncio.run(chat_service.generate_reply(ChatIn(prompt="hi")))
    assert result.response == "Hello"


def test_generate_reply_circuit_open_returns_503():
    with patch.object(chat_service.circuit_breaker, "is_open", return_value=True):
        with pytest.raises(HTTPException) as exc:
            asyncio.run(chat_service.generate_reply(ChatIn(prompt="hi")))
    assert exc.value.status_code == 503


def test_generate_reply_ollama_down_returns_503():
    fake_llm = MagicMock()
    fake_llm.ainvoke = AsyncMock(side_effect=Exception("down"))
    with patch.object(chat_service.circuit_breaker, "is_open", return_value=False), \
         patch.object(chat_service, "get_llm", return_value=fake_llm), \
         patch.object(chat_service.asyncio, "sleep", new=AsyncMock()):
        with pytest.raises(HTTPException) as exc:
            asyncio.run(chat_service.generate_reply(ChatIn(prompt="hi")))
    assert exc.value.status_code == 503


async def collect_stream(data):
    return [line async for line in chat_service.stream_reply(data)]


def test_stream_reply_streams_chunks_then_done():
    async def fake_astream(prompt):
        yield MagicMock(content="Hel")
        yield MagicMock(content="lo")

    fake_llm = MagicMock()
    fake_llm.astream = fake_astream
    with patch.object(chat_service.circuit_breaker, "is_open", return_value=False), \
         patch.object(chat_service, "get_llm", return_value=fake_llm):
        lines = asyncio.run(collect_stream(ChatIn(prompt="hi")))
    parsed = [json.loads(line) for line in lines]
    assert parsed[0]["response"] == "Hel"
    assert parsed[-1]["done"] is True


def test_stream_reply_circuit_open_yields_error():
    with patch.object(chat_service.circuit_breaker, "is_open", return_value=True):
        lines = asyncio.run(collect_stream(ChatIn(prompt="hi")))
    parsed = json.loads(lines[0])
    assert "error" in parsed