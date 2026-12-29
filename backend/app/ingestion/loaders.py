"""Loaders for PDF, DOCX, CSV, and plain-text documents."""

import csv
import hashlib
import io
import logging
import re
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from docx import Document
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.ingestion.errors import (
    DocumentExtractionError,
    EmptyDocumentError,
    UnsupportedDocumentTypeError,
)
from app.schemas.documents import DocumentMetadata, ExtractedDocument

logger = logging.getLogger(__name__)

_MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".csv": "text/csv",
    ".txt": "text/plain",
}


def normalize_text(text: str) -> str:
    """Normalize line endings and horizontal whitespace without flattening structure."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    lines = [re.sub(r"[ \t\f\v]+", " ", line).rstrip() for line in text.split("\n")]
    normalized = "\n".join(lines)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


class DocumentLoader(Protocol):
    def extract(self, content: bytes) -> str: ...


class PdfLoader:
    def extract(self, content: bytes) -> str:
        try:
            reader = PdfReader(io.BytesIO(content), strict=True)
            pages = [page.extract_text() or "" for page in reader.pages]
        except (PdfReadError, OSError, EOFError, ValueError) as exc:
            logger.info("Unable to parse uploaded PDF: %s", exc)
            raise DocumentExtractionError("The PDF is corrupted or cannot be read.") from exc
        return "\n\n".join(page for page in pages if page.strip())


class DocxLoader:
    def extract(self, content: bytes) -> str:
        try:
            document = Document(io.BytesIO(content))
            parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
            for table in document.tables:
                for row in table.rows:
                    parts.append(" | ".join(cell.text for cell in row.cells))
        except (zipfile.BadZipFile, KeyError, OSError, ValueError) as exc:
            logger.info("Unable to parse uploaded DOCX: %s", exc)
            raise DocumentExtractionError("The DOCX is corrupted or cannot be read.") from exc
        return "\n".join(parts)


class CsvLoader:
    def extract(self, content: bytes) -> str:
        try:
            decoded = content.decode("utf-8-sig")
            rows = csv.reader(io.StringIO(decoded, newline=""))
            return "\n".join(" | ".join(row) for row in rows)
        except (UnicodeDecodeError, csv.Error) as exc:
            logger.info("Unable to parse uploaded CSV: %s", exc)
            raise DocumentExtractionError("The CSV is malformed or is not UTF-8 encoded.") from exc


class TxtLoader:
    def extract(self, content: bytes) -> str:
        try:
            return content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            logger.info("Unable to decode uploaded TXT: %s", exc)
            raise DocumentExtractionError("The TXT file is not UTF-8 encoded.") from exc


class DocumentIngestor:
    """Select a format loader and attach source-level metadata."""

    def __init__(self) -> None:
        self._loaders: dict[str, DocumentLoader] = {
            ".pdf": PdfLoader(),
            ".docx": DocxLoader(),
            ".csv": CsvLoader(),
            ".txt": TxtLoader(),
        }

    def load(
        self,
        filename: str,
        content: bytes,
        *,
        document_id: str | None = None,
        uploaded_at: str | None = None,
    ) -> ExtractedDocument:
        suffix = Path(filename).suffix.lower()
        loader = self._loaders.get(suffix)
        if loader is None:
            raise UnsupportedDocumentTypeError(
                f"Unsupported file type '{suffix or '(none)'}'. Supported types: PDF, DOCX, CSV, TXT."
            )
        if not content:
            raise EmptyDocumentError("The uploaded file is empty.")

        text = normalize_text(loader.extract(content))
        if not text:
            raise EmptyDocumentError("No readable text was found in the uploaded file.")

        metadata = DocumentMetadata(
            document_id=document_id or str(uuid.uuid4()),
            filename=Path(filename).name,
            media_type=_MEDIA_TYPES[suffix],
            size_bytes=len(content),
            sha256=hashlib.sha256(content).hexdigest(),
            uploaded_at=uploaded_at or datetime.now(timezone.utc).isoformat(),
        )
        return ExtractedDocument(metadata=metadata, text=text)
