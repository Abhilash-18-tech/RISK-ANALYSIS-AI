"""Typed document and retrieval records used across the pipeline."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentMetadata:
    document_id: str
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    uploaded_at: str


@dataclass(frozen=True)
class ExtractedDocument:
    metadata: DocumentMetadata
    text: str


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    document_id: str
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    uploaded_at: str
    chunk_index: int
    start_char: int
    end_char: int
    text: str


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    document_id: str
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    uploaded_at: str
    chunk_index: int
    start_char: int
    end_char: int
    text: str
    distance: float
