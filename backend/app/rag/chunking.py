"""Whitespace-aware fixed-window chunking with source character offsets."""

from app.schemas.documents import DocumentChunk, ExtractedDocument


def chunk_document(
    document: ExtractedDocument,
    *,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[DocumentChunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size.")

    text = document.text
    chunks: list[DocumentChunk] = []
    start = 0
    while start < len(text):
        hard_end = min(start + chunk_size, len(text))
        end = hard_end
        if hard_end < len(text):
            boundary = text.rfind(" ", start, hard_end)
            newline_boundary = text.rfind("\n", start, hard_end)
            boundary = max(boundary, newline_boundary)
            if boundary > start:
                end = boundary

        chunk_text = text[start:end].strip()
        if chunk_text:
            actual_start = start + len(text[start:end]) - len(text[start:end].lstrip())
            actual_end = actual_start + len(chunk_text)
            index = len(chunks)
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{document.metadata.document_id}:{index}",
                    document_id=document.metadata.document_id,
                    filename=document.metadata.filename,
                    media_type=document.metadata.media_type,
                    size_bytes=document.metadata.size_bytes,
                    sha256=document.metadata.sha256,
                    uploaded_at=document.metadata.uploaded_at,
                    chunk_index=index,
                    start_char=actual_start,
                    end_char=actual_end,
                    text=chunk_text,
                )
            )
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)

    return chunks
