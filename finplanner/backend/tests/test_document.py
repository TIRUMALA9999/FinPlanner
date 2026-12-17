from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from app.repositories import document_repository
from app.services import document_service


# ---------- read_document_text ----------

def test_read_txt():
    assert document_service.read_document_text("notes.txt", b"hello") == "hello"


def test_read_markdown():
    assert document_service.read_document_text("notes.md", b"# Title") == "# Title"


def test_read_json_pretty_prints():
    result = document_service.read_document_text("data.json", b'{"a": 1}')
    assert '"a": 1' in result


def test_read_invalid_json_returns_400():
    with pytest.raises(HTTPException) as exc:
        document_service.read_document_text("data.json", b"not json")
    assert exc.value.status_code == 400


def test_read_csv_adds_headers_to_each_row():
    content = b"month,category,amount\nJanuary,food,500\n"
    result = document_service.read_document_text("expenses.csv", content)
    assert result == "month: January, category: food, amount: 500"


def test_read_html_extracts_text():
    content = b"<html><body><h1>Policy</h1><p>Meal limit 5000</p></body></html>"
    result = document_service.read_document_text("page.html", content)
    assert "Policy" in result
    assert "Meal limit 5000" in result


def test_unsupported_file_type_returns_400():
    with pytest.raises(HTTPException) as exc:
        document_service.read_document_text("archive.zip", b"data")
    assert exc.value.status_code == 400
    assert "Unsupported file type" in exc.value.detail


def test_read_image_uses_vision_model():
    response = MagicMock()
    response.json.return_value = {"message": {"content": "A chart showing sales"}}
    with patch.object(document_service.httpx, "post", return_value=response):
        result = document_service.read_document_text("chart.png", b"fake-image")
    assert result == "A chart showing sales"


def test_rows_to_text_empty():
    assert document_service._rows_to_text([]) == ""


def test_rows_to_text_skips_empty_cells():
    rows = [["month", "amount"], ["January", ""]]
    assert document_service._rows_to_text(rows) == "month: January"


# ---------- document_repository ----------

def test_ensure_index_creates_when_missing():
    with patch.object(document_repository, "client") as client:
        client.indices.exists.return_value = False
        document_repository.ensure_index()
    client.indices.create.assert_called_once()


def test_ensure_index_skips_when_present():
    with patch.object(document_repository, "client") as client:
        client.indices.exists.return_value = True
        document_repository.ensure_index()
    client.indices.create.assert_not_called()


def test_document_exists():
    with patch.object(document_repository, "client") as client:
        client.count.return_value = {"count": 3}
        assert document_repository.document_exists("abc") is True
        client.count.return_value = {"count": 0}
        assert document_repository.document_exists("xyz") is False


def test_delete_document_chunks_returns_deleted_count():
    with patch.object(document_repository, "client") as client:
        client.delete_by_query.return_value = {"deleted": 12}
        assert document_repository.delete_document_chunks("policy.pdf") == 12


def test_search_bm25_returns_hits_with_id_and_score():
    with patch.object(document_repository, "client") as client:
        client.search.return_value = {
            "hits": {"hits": [{"_id": "1", "_score": 2.5, "_source": {"text": "meal"}}]}
        }
        result = document_repository.search_bm25("meal")
    assert result == [{"id": "1", "score": 2.5, "text": "meal"}]


def test_search_knn_returns_hits():
    with patch.object(document_repository, "client") as client:
        client.search.return_value = {
            "hits": {"hits": [{"_id": "2", "_score": 0.9, "_source": {"text": "leave"}}]}
        }
        result = document_repository.search_knn([0.1, 0.2])
    assert result[0]["id"] == "2"


def test_list_documents_maps_buckets():
    with patch.object(document_repository, "client") as client:
        client.search.return_value = {
            "aggregations": {
                "documents": {
                    "buckets": [
                        {
                            "key": "policy.pdf",
                            "doc_count": 12,
                            "uploaded_by": {"buckets": [{"key": "teja@example.com"}]},
                            "latest": {"value_as_string": "2026-12-16T00:00:00Z"},
                        }
                    ]
                }
            }
        }
        result = document_repository.list_documents()
    assert result[0]["filename"] == "policy.pdf"
    assert result[0]["chunks"] == 12
    assert result[0]["uploaded_by"] == "teja@example.com"