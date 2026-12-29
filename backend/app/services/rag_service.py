"""Orchestration of document extraction, chunking, embedding, indexing, and search."""

from dataclasses import dataclass
from typing import Sequence

from app.config import Settings
from app.database.vector_store import VectorStore
from app.ingestion.loaders import DocumentIngestor
from app.rag.chunking import chunk_document
from app.rag.embeddings import EmbeddingProvider
from app.schemas.documents import RetrievedChunk


@dataclass(frozen=True)
class IngestionResult:
    document_id: str
    filename: str
    chunk_count: int


class RagService:
    def __init__(
        self,
        *,
        settings: Settings,
        ingestor: DocumentIngestor,
        embedder: EmbeddingProvider,
        vector_store: VectorStore,
    ) -> None:
        self.settings = settings
        self.ingestor = ingestor
        self.embedder = embedder
        self.vector_store = vector_store

    def ingest(self, filename: str, content: bytes) -> IngestionResult:
        document = self.ingestor.load(filename, content)
        chunks = chunk_document(
            document,
            chunk_size=self.settings.chunk_size,
            overlap=self.settings.chunk_overlap,
        )
        if not chunks:
            raise ValueError(f"No text chunks could be created for '{filename}'.")
        embeddings = self.embedder.embed_documents([chunk.text for chunk in chunks])
        self.vector_store.index(chunks, embeddings)
        return IngestionResult(
            document_id=document.metadata.document_id,
            filename=document.metadata.filename,
            chunk_count=len(chunks),
        )

    def retrieve(
        self,
        query: str,
        *,
        top_k: int,
        document_ids: Sequence[str] | None = None,
    ) -> list[RetrievedChunk]:
        normalized_query = query.strip()
        if not normalized_query:
            raise ValueError("query must not be empty.")
        query_embedding = self.embedder.embed_query(normalized_query)
        return self.vector_store.search(
            query_embedding,
            top_k=top_k,
            document_ids=document_ids,
        )
