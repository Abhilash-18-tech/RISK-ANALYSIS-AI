"""Lazy adapter for local sentence-transformers embedding generation."""

import logging
from typing import Protocol, Sequence

import numpy as np

logger = logging.getLogger(__name__)


class EmbeddingProvider(Protocol):
    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class EmbeddingError(RuntimeError):
    """Raised when the configured embedding model cannot produce vectors."""


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model = None

    def _get_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self.model_name)
            except Exception as exc:
                logger.exception("Could not load embedding model %s", self.model_name)
                raise EmbeddingError(
                    f"Could not load embedding model '{self.model_name}'. "
                    "Check the model name, Python environment, and network access."
                ) from exc
        return self._model

    def _encode(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            vectors = self._get_model().encode(
                list(texts),
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
            result = np.asarray(vectors, dtype=np.float32)
            if result.ndim != 2 or result.shape[0] != len(texts):
                raise ValueError("The embedding model returned an invalid vector shape.")
            if not np.isfinite(result).all():
                raise ValueError("The embedding model returned non-finite vector values.")
            return result.tolist()
        except EmbeddingError:
            raise
        except Exception as exc:
            logger.exception("Embedding generation failed")
            raise EmbeddingError("Embedding generation failed.") from exc

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return self._encode(texts)

    def embed_query(self, text: str) -> list[float]:
        vectors = self._encode([text])
        if not vectors:
            raise EmbeddingError("Cannot create an embedding for an empty query.")
        return vectors[0]
