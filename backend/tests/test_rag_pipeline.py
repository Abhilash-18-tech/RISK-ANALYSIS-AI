import hashlib
import math
from pathlib import Path
from typing import Sequence

import pytest

from app.config import Settings
from app.database.vector_store import ChromaVectorStore
from app.ingestion.loaders import DocumentIngestor
from app.rag.chunking import chunk_document
from app.rag.embeddings import SentenceTransformerEmbedder
from app.services.rag_service import RagService
from backend.tests.document_factory import write_pdf


class DeterministicTestEmbedder:
    """Offline deterministic vectors for retrieval integration tests only."""

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    @staticmethod
    def _embed(text: str) -> list[float]:
        vector = [0.0] * 64
        for token in text.lower().split():
            index = int.from_bytes(hashlib.sha256(token.encode()).digest()[:4], "big") % len(vector)
            vector[index] += 1.0
        magnitude = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / magnitude for value in vector]


def test_chunking_respects_window_overlap_and_source_offsets() -> None:
    document = DocumentIngestor().load("notes.txt", b"alpha beta gamma delta epsilon zeta")
    chunks = chunk_document(document, chunk_size=16, overlap=5)

    assert len(chunks) > 1
    assert all(len(chunk.text) <= 16 for chunk in chunks)
    assert all(chunk.start_char < chunk.end_char for chunk in chunks)
    assert chunks[0].document_id == document.metadata.document_id
    assert chunks[0].chunk_index == 0
    assert any(
        left.text.split()[-1] in right.text.split()
        for left, right in zip(chunks, chunks[1:])
    )


def test_sentence_transformer_adapter_generates_vectors(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeSentenceTransformer:
        def __init__(self, model_name: str) -> None:
            assert model_name == "test-model"

        def encode(self, texts, **kwargs):
            assert kwargs["normalize_embeddings"] is True
            return [[3.0, 4.0] for _ in texts]

    import sentence_transformers

    monkeypatch.setattr(sentence_transformers, "SentenceTransformer", FakeSentenceTransformer)
    embedder = SentenceTransformerEmbedder("test-model")
    vectors = embedder.embed_documents(["risk", "schedule"])

    assert vectors == [[3.0, 4.0], [3.0, 4.0]]
    assert embedder.embed_query("budget") == [3.0, 4.0]


def test_chroma_indexes_and_retrieves_across_multiple_documents(tmp_path: Path) -> None:
    settings = Settings(
        chroma_path=tmp_path / "chroma",
        chunk_size=200,
        chunk_overlap=20,
    )
    store = ChromaVectorStore(str(settings.chroma_path), "test_projects")
    service = RagService(
        settings=settings,
        ingestor=DocumentIngestor(),
        embedder=DeterministicTestEmbedder(),
        vector_store=store,
    )
    schedule = service.ingest(
        "schedule.txt",
        b"The schedule review found delivery delay risk and a blocked milestone.",
    )
    budget = service.ingest(
        "budget.txt",
        b"The finance review found an unexpected budget overrun.",
    )

    results = service.retrieve("schedule delivery delay", top_k=2)

    assert schedule.document_id != budget.document_id
    assert len(results) == 2
    assert results[0].filename == "schedule.txt"
    assert results[0].document_id == schedule.document_id
    assert results[0].text
    assert results[0].distance <= results[1].distance
    assert service.retrieve("budget overrun", top_k=2)[0].filename == "budget.txt"


def test_vector_store_rejects_mismatched_embedding_count(tmp_path: Path) -> None:
    store = ChromaVectorStore(str(tmp_path / "chroma"), "mismatch")
    document = DocumentIngestor().load("test.txt", b"test content")
    chunk = chunk_document(document)[0]
    with pytest.raises(ValueError, match="number of chunks"):
        store.index([chunk], [])


def test_pdf_fixture_generator_emits_readable_document(tmp_path: Path) -> None:
    path = tmp_path / "generated.pdf"
    write_pdf(path, "The project has delivery schedule risk.")
    extracted = DocumentIngestor().load(path.name, path.read_bytes())
    assert "delivery schedule risk" in extracted.text
