"""Environment-backed settings for the local RAG service."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chroma_path: Path = PROJECT_ROOT / ".data" / "chroma"
    collection_name: str = "project_documents"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-4-hydrogen"
    gemini_fallback_models: tuple[str, ...] = ()
    chunk_size: int = 1000
    chunk_overlap: int = 150
    max_upload_bytes: int = 20 * 1024 * 1024
    default_top_k: int = 5
    agent_context_max_chars: int = 30000
    cors_origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")

    @classmethod
    def from_environment(cls) -> "Settings":
        chunk_size = int(os.getenv("RAG_CHUNK_SIZE", "1000"))
        chunk_overlap = int(os.getenv("RAG_CHUNK_OVERLAP", "150"))
        max_upload_bytes = int(os.getenv("RAG_MAX_UPLOAD_BYTES", str(20 * 1024 * 1024)))
        default_top_k = int(os.getenv("RAG_DEFAULT_TOP_K", "5"))
        agent_context_max_chars = int(os.getenv("AGENT_CONTEXT_MAX_CHARS", "30000"))
        cors_origins = tuple(
            origin.strip()
            for origin in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            ).split(",")
            if origin.strip()
        )
        if chunk_size <= 0:
            raise ValueError("RAG_CHUNK_SIZE must be greater than zero.")
        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("RAG_CHUNK_OVERLAP must be non-negative and smaller than chunk size.")
        if max_upload_bytes <= 0:
            raise ValueError("RAG_MAX_UPLOAD_BYTES must be greater than zero.")
        if default_top_k <= 0:
            raise ValueError("RAG_DEFAULT_TOP_K must be greater than zero.")
        if agent_context_max_chars <= 0:
            raise ValueError("AGENT_CONTEXT_MAX_CHARS must be greater than zero.")

        gemini_fallback_models = tuple(
            model.strip()
            for model in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",")
            if model.strip()
        )
        return cls(
            embedding_model=os.getenv(
                "RAG_EMBEDDING_MODEL",
                "sentence-transformers/all-MiniLM-L6-v2",
            ),
            chroma_path=Path(
                os.getenv("RAG_CHROMA_PATH", str(PROJECT_ROOT / ".data" / "chroma"))
            ),
            collection_name=os.getenv("RAG_COLLECTION_NAME", "project_documents"),
            gemini_api_key=os.getenv("GEMINI_API_KEY"),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-4-hydrogen"),
            gemini_fallback_models=gemini_fallback_models,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            max_upload_bytes=max_upload_bytes,
            default_top_k=default_top_k,
            agent_context_max_chars=agent_context_max_chars,
            cors_origins=cors_origins,
        )
