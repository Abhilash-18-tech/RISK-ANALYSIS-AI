import hashlib
import math
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.database.vector_store import ChromaVectorStore
from app.ingestion.loaders import DocumentIngestor
from app.main import create_app
from app.services.rag_service import RagService


class TestEmbedder:
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)

    @staticmethod
    def _vector(text: str) -> list[float]:
        vector = [0.0] * 32
        for word in text.lower().split():
            index = int.from_bytes(hashlib.sha256(word.encode()).digest()[:4], "big") % 32
            vector[index] += 1
        length = math.sqrt(sum(value * value for value in vector)) or 1
        return [value / length for value in vector]


def test_upload_multiple_documents_and_search_returns_source_metadata(tmp_path: Path) -> None:
    settings = Settings(chroma_path=tmp_path / "chroma", chunk_size=200, chunk_overlap=20)
    service = RagService(
        settings=settings,
        ingestor=DocumentIngestor(),
        embedder=TestEmbedder(),
        vector_store=ChromaVectorStore(str(settings.chroma_path), "api_test"),
    )
    client = TestClient(create_app(service=service, settings=settings))

    upload_response = client.post(
        "/api/v1/documents/upload",
        files=[
            ("files", ("schedule.txt", b"delivery schedule milestone delay", "text/plain")),
            ("files", ("budget.csv", b"area,issue\nbudget,cost overrun", "text/csv")),
            ("files", ("bad.pdf", b"not a pdf", "application/pdf")),
        ],
    )

    assert upload_response.status_code == 200
    uploaded = upload_response.json()["results"]
    assert [item["status"] for item in uploaded] == ["indexed", "indexed", "failed"]
    assert uploaded[0]["document_id"]
    assert uploaded[0]["chunks_indexed"] == 1

    search_response = client.get(
        "/api/v1/documents/search",
        params={"query": "delivery schedule delay", "top_k": 2},
    )
    assert search_response.status_code == 200
    result = search_response.json()["results"][0]
    assert result["filename"] == "schedule.txt"
    assert result["document_id"] == uploaded[0]["document_id"]
    assert result["size_bytes"] == len(b"delivery schedule milestone delay")
    assert len(result["sha256"]) == 64
    assert result["chunk_index"] == 0
    assert "delivery schedule" in result["text"]


def test_upload_rejects_files_over_configured_limit(tmp_path: Path) -> None:
    settings = Settings(
        chroma_path=tmp_path / "chroma",
        max_upload_bytes=8,
        chunk_size=100,
        chunk_overlap=10,
    )
    service = RagService(
        settings=settings,
        ingestor=DocumentIngestor(),
        embedder=TestEmbedder(),
        vector_store=ChromaVectorStore(str(settings.chroma_path), "size_limit"),
    )
    client = TestClient(create_app(service=service, settings=settings))
    response = client.post(
        "/api/v1/documents/upload",
        files=[("files", ("large.txt", b"more than eight bytes", "text/plain"))],
    )
    assert response.status_code == 200
    assert response.json()["results"][0]["status"] == "failed"
    assert "upload limit" in response.json()["results"][0]["error"]


def test_search_rejects_whitespace_query(tmp_path: Path) -> None:
    settings = Settings(chroma_path=tmp_path / "chroma")
    service = RagService(
        settings=settings,
        ingestor=DocumentIngestor(),
        embedder=TestEmbedder(),
        vector_store=ChromaVectorStore(str(settings.chroma_path), "empty_query"),
    )
    client = TestClient(create_app(service=service, settings=settings))
    response = client.get("/api/v1/documents/search", params={"query": "   "})
    assert response.status_code == 422


def test_cors_allows_configured_frontend_origin(tmp_path: Path) -> None:
    settings = Settings(chroma_path=tmp_path / "chroma")
    service = RagService(
        settings=settings,
        ingestor=DocumentIngestor(),
        embedder=TestEmbedder(),
        vector_store=ChromaVectorStore(str(settings.chroma_path), "cors_test"),
    )
    client = TestClient(create_app(service=service, settings=settings))

    response = client.options(
        "/api/v1/documents/upload",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
