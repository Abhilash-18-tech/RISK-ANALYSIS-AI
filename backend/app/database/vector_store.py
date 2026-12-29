"""Persistent Chroma adapter for document chunk vectors and metadata."""

import logging
from typing import Protocol, Sequence

import chromadb

from app.schemas.documents import DocumentChunk, RetrievedChunk

logger = logging.getLogger(__name__)


class VectorStoreError(RuntimeError):
    """Raised when Chroma cannot index or retrieve vectors."""


class VectorStore(Protocol):
    def index(self, chunks: Sequence[DocumentChunk], embeddings: Sequence[Sequence[float]]) -> None: ...

    def search(
        self,
        embedding: Sequence[float],
        *,
        top_k: int,
        document_ids: Sequence[str] | None = None,
    ) -> list[RetrievedChunk]: ...


class ChromaVectorStore:
    def __init__(self, path: str, collection_name: str) -> None:
        try:
            self._client = chromadb.PersistentClient(path=path)
            self._collection = self._client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        except Exception as exc:
            logger.exception("Could not initialize Chroma at %s", path)
            raise VectorStoreError("Could not initialize the local vector store.") from exc

    def index(
        self,
        chunks: Sequence[DocumentChunk],
        embeddings: Sequence[Sequence[float]],
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("The number of chunks must match the number of embeddings.")
        if not chunks:
            return
        try:
            self._collection.upsert(
                ids=[chunk.chunk_id for chunk in chunks],
                embeddings=[list(vector) for vector in embeddings],
                documents=[chunk.text for chunk in chunks],
                metadatas=[
                    {
                        "document_id": chunk.document_id,
                        "filename": chunk.filename,
                        "media_type": chunk.media_type,
                        "size_bytes": chunk.size_bytes,
                        "sha256": chunk.sha256,
                        "uploaded_at": chunk.uploaded_at,
                        "chunk_index": chunk.chunk_index,
                        "start_char": chunk.start_char,
                        "end_char": chunk.end_char,
                    }
                    for chunk in chunks
                ],
            )
        except Exception as exc:
            logger.exception("Chroma indexing failed")
            raise VectorStoreError("Vector indexing failed.") from exc

    def search(
        self,
        embedding: Sequence[float],
        *,
        top_k: int,
        document_ids: Sequence[str] | None = None,
    ) -> list[RetrievedChunk]:
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")
        if document_ids is not None and not document_ids:
            return []
        where = {"document_id": {"$in": list(document_ids)}} if document_ids else None
        try:
            result = self._collection.query(
                query_embeddings=[list(embedding)],
                n_results=top_k,
                where=where,
                include=["documents", "metadatas", "distances"],
            )
            ids = result["ids"][0]
            texts = result["documents"][0]
            metadatas = result["metadatas"][0]
            distances = result["distances"][0]
            return [
                RetrievedChunk(
                    chunk_id=chunk_id,
                    document_id=metadata["document_id"],
                    filename=metadata["filename"],
                    media_type=metadata["media_type"],
                    size_bytes=int(metadata["size_bytes"]),
                    sha256=metadata["sha256"],
                    uploaded_at=metadata["uploaded_at"],
                    chunk_index=int(metadata["chunk_index"]),
                    start_char=int(metadata["start_char"]),
                    end_char=int(metadata["end_char"]),
                    text=text,
                    distance=float(distance),
                )
                for chunk_id, text, metadata, distance in zip(ids, texts, metadatas, distances)
            ]
        except Exception as exc:
            logger.exception("Chroma similarity search failed")
            raise VectorStoreError("Vector similarity search failed.") from exc
