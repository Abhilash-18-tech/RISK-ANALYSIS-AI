"""HTTP endpoints for document indexing and semantic retrieval."""

import logging

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from app.config import Settings
from app.database.vector_store import VectorStoreError
from app.ingestion.errors import DocumentIngestionError
from app.rag.embeddings import EmbeddingError
from app.services.rag_service import RagService

logger = logging.getLogger(__name__)


class UploadItemResult(BaseModel):
    filename: str
    status: str
    document_id: str | None = None
    chunks_indexed: int = 0
    error: str | None = None


class UploadResponse(BaseModel):
    results: list[UploadItemResult]


class RetrievedChunkResponse(BaseModel):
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


class SearchResponse(BaseModel):
    query: str
    results: list[RetrievedChunkResponse]


def create_router(service: RagService, settings: Settings) -> APIRouter:
    router = APIRouter()

    @router.post("/documents/upload", response_model=UploadResponse)
    async def upload_documents(files: list[UploadFile] = File(...)) -> UploadResponse:
        if not files:
            raise HTTPException(status_code=400, detail="At least one file is required.")

        results: list[UploadItemResult] = []
        for upload in files:
            filename = upload.filename or "unnamed"
            try:
                content = await upload.read(settings.max_upload_bytes + 1)
                if len(content) > settings.max_upload_bytes:
                    raise DocumentIngestionError(
                        f"File exceeds the {settings.max_upload_bytes}-byte upload limit."
                    )
                ingestion = await run_in_threadpool(service.ingest, filename, content)
                results.append(
                    UploadItemResult(
                        filename=ingestion.filename,
                        status="indexed",
                        document_id=ingestion.document_id,
                        chunks_indexed=ingestion.chunk_count,
                    )
                )
            except DocumentIngestionError as exc:
                results.append(UploadItemResult(filename=filename, status="failed", error=str(exc)))
            except (EmbeddingError, VectorStoreError) as exc:
                logger.exception("Document processing failed for %s", filename)
                results.append(
                    UploadItemResult(
                        filename=filename,
                        status="failed",
                        error=f"Document processing failed: {exc}",
                    )
                )
            finally:
                await upload.close()
        return UploadResponse(results=results)

    @router.get("/documents/search", response_model=SearchResponse)
    async def search_documents(
        query: str = Query(..., min_length=1, max_length=2000),
        top_k: int = Query(settings.default_top_k, ge=1, le=50),
        document_ids: list[str] | None = Query(default=None),
    ) -> SearchResponse:
        if not query.strip():
            raise HTTPException(status_code=422, detail="query must not be empty.")
        try:
            results = await run_in_threadpool(
                service.retrieve,
                query,
                top_k=top_k,
                document_ids=document_ids,
            )
        except (EmbeddingError, VectorStoreError) as exc:
            logger.exception("Document retrieval failed")
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return SearchResponse(
            query=query,
            results=[
                RetrievedChunkResponse(
                    chunk_id=item.chunk_id,
                    document_id=item.document_id,
                    filename=item.filename,
                    media_type=item.media_type,
                    size_bytes=item.size_bytes,
                    sha256=item.sha256,
                    uploaded_at=item.uploaded_at,
                    chunk_index=item.chunk_index,
                    start_char=item.start_char,
                    end_char=item.end_char,
                    text=item.text,
                    distance=item.distance,
                )
                for item in results
            ],
        )

    return router
