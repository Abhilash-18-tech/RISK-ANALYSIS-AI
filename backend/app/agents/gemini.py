"""Thread-local Google GenAI client for schema-constrained Gemini responses."""

import logging
import random
import threading
import time
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.agents.errors import (
    GeminiConfigurationError,
    GeminiGenerationError,
)

logger = logging.getLogger(__name__)
OutputModel = TypeVar("OutputModel", bound=BaseModel)
_MAX_GENERATION_ATTEMPTS = 3
_INITIAL_RETRY_DELAY_SECONDS = 0.5
_MAX_RETRY_DELAY_SECONDS = 4.0


class GeminiStructuredGenerator:
    def __init__(
        self,
        *,
        api_key: str | None,
        model: str,
        fallback_models: tuple[str, ...] = (),
        client_factory=None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._fallback_models = tuple(
            candidate for candidate in fallback_models if candidate and candidate != model
        )
        self._client_factory = client_factory
        self._thread_local = threading.local()

    def _log_google_exception(self, action: str, exc: Exception) -> None:
        status_code = getattr(exc, "status_code", None)
        api_code = getattr(exc, "code", None)
        logger.error(
            "Gemini %s failed: exception_class=%s http_status=%s api_code=%s",
            action,
            type(exc).__name__,
            status_code,
            api_code,
        )

    def _client(self):
        if not self._api_key:
            raise GeminiConfigurationError(
                "Gemini is not configured. Set GEMINI_API_KEY in the application environment."
            )
        client = getattr(self._thread_local, "client", None)
        if client is None:
            try:
                if self._client_factory is None:
                    from google import genai
                    from google.genai import types

                    # Disable hidden multi-attempt SDK retries so fallback/retry timing stays bounded.
                    client = genai.Client(
                        api_key=self._api_key,
                        http_options=types.HttpOptions(
                            timeout=25_000,
                            retry_options=types.HttpRetryOptions(attempts=0),
                        ),
                    )
                else:
                    client = self._client_factory(self._api_key)
            except Exception as exc:
                self._log_google_exception("client initialization", exc)
                raise GeminiGenerationError("Could not initialize the Gemini client.") from exc
            self._thread_local.client = client
        return client

    @staticmethod
    def _status_code(exc: Exception) -> str | None:
        status_code = getattr(exc, "status_code", None)
        if status_code is None:
            status_code = getattr(exc, "code", None)
        return str(status_code) if status_code is not None else None

    @classmethod
    def _is_fallback_eligible(cls, exc: Exception) -> bool:
        code = cls._status_code(exc)
        if code in {"404", "429", "503", "504"}:
            return True
        name = type(exc).__name__.lower()
        return "timeout" in name or "connection" in name

    def _create_interaction_for_model(
        self,
        model: str,
        prompt: str,
        response_model: type[OutputModel],
        *,
        max_attempts: int,
    ) -> Any:
        attempt = 0
        while True:
            try:
                return self._client().interactions.create(
                    model=model,
                    input=prompt,
                    response_format={
                        "type": "text",
                        "mime_type": "application/json",
                        "schema": response_model.model_json_schema(),
                    },
                )
            except Exception as exc:
                attempt += 1
                if self._status_code(exc) != "503" or attempt >= max_attempts:
                    raise

                delay_ceiling = min(
                    _MAX_RETRY_DELAY_SECONDS,
                    _INITIAL_RETRY_DELAY_SECONDS * (2 ** (attempt - 1)),
                )
                time.sleep(random.uniform(0.0, delay_ceiling))

    def _create_interaction(
        self,
        prompt: str,
        response_model: type[OutputModel],
    ) -> Any:
        models = (self._model, *self._fallback_models)
        for index, model in enumerate(models):
            has_fallback = index < len(models) - 1
            attempts = 1 if has_fallback else _MAX_GENERATION_ATTEMPTS
            try:
                return self._create_interaction_for_model(
                    model,
                    prompt,
                    response_model,
                    max_attempts=attempts,
                )
            except Exception as exc:
                if not has_fallback or not self._is_fallback_eligible(exc):
                    raise
                self._log_google_exception(f"model fallback from {model}", exc)

    def generate(self, prompt: str, response_model: type[OutputModel]) -> OutputModel:
        try:
            interaction = self._create_interaction(prompt, response_model)
            output_text = interaction.output_text
            if not output_text:
                raise GeminiGenerationError("Gemini returned an empty structured response.")
            return response_model.model_validate_json(output_text)
        except GeminiConfigurationError:
            raise
        except GeminiGenerationError:
            raise
        except ValidationError as exc:
            logger.warning("Gemini output failed Pydantic validation")
            raise GeminiGenerationError(
                "Gemini returned output that did not satisfy the required Pydantic schema."
            ) from exc
        except Exception as exc:
            self._log_google_exception("generation", exc)
            raise GeminiGenerationError(
                f"Gemini generation failed ({type(exc).__name__})."
            ) from exc

