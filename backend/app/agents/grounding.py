"""Reject unsupported citations and link quote IDs to retrieved Chroma chunks."""

import re
from collections.abc import Iterator

from pydantic import BaseModel

from app.agents.errors import EvidenceValidationError
from app.agents.schemas import (
    ActionItem,
    BlockerFinding,
    Deliverable,
    Deadline,
    EvidenceQuote,
    Milestone,
    TeamResponsibility,
)
from app.agents.context import ProjectEvidence


def _normalize_quote(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _evidence_quotes(value: object) -> Iterator[EvidenceQuote]:
    if isinstance(value, EvidenceQuote):
        yield value
    elif isinstance(value, BaseModel):
        for field_name in type(value).model_fields:
            yield from _evidence_quotes(getattr(value, field_name))
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _evidence_quotes(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _evidence_quotes(item)


def _validate_source_fields(value: object) -> None:
    if isinstance(value, (ActionItem, BlockerFinding, TeamResponsibility)):
        evidence_text = " ".join(
            _normalize_quote(citation.quote) for citation in value.evidence
        )
        for field_name in ("owner", "deadline"):
            field_value = getattr(value, field_name, None)
            if field_value and _normalize_quote(field_value) not in evidence_text:
                raise EvidenceValidationError(
                    f"Agent returned {field_name} '{field_value}' not present in its cited evidence."
                )
        status = getattr(value, "status", None)
        if status is not None and status.value != "unknown":
            status_terms = {
                "blocked": ("blocked", "blocking"),
                "open": (
                    "open",
                    "unresolved",
                    "not started",
                    "not decided",
                    "awaiting",
                    "pending",
                    "required",
                    "will ",
                    "must ",
                    "need to",
                    "needs ",
                    "to be ",
                    "follow up",
                    "follow-up",
                ),
                "pending": (
                    "pending",
                    "not started",
                    "not decided",
                    "unresolved",
                    "awaiting",
                    "required",
                    "will ",
                    "must ",
                    "need to",
                    "needs ",
                    "to be ",
                ),
                "in_progress": ("in progress", "ongoing"),
                "completed": ("completed", "complete", "done", "finished", "delivered"),
            }
            if not any(term in evidence_text.lower() for term in status_terms[status.value]):
                raise EvidenceValidationError(
                    f"Agent returned status '{status.value}' not supported by its cited evidence."
                )
    elif isinstance(value, Deadline):
        evidence_text = " ".join(_normalize_quote(citation.quote) for citation in value.evidence)
        if _normalize_quote(value.date) not in evidence_text:
            raise EvidenceValidationError(
                f"Agent returned deadline '{value.date}' not present in its cited evidence."
            )
    elif isinstance(value, Milestone) and value.target_date:
        evidence_text = " ".join(_normalize_quote(citation.quote) for citation in value.evidence)
        if _normalize_quote(value.target_date) not in evidence_text:
            raise EvidenceValidationError(
                f"Agent returned milestone date '{value.target_date}' not present in its cited evidence."
            )

    if isinstance(value, Deliverable) and value.status:
        evidence_text = " ".join(_normalize_quote(citation.quote) for citation in value.evidence)
        if _normalize_quote(value.status).lower() not in evidence_text.lower():
            raise EvidenceValidationError(
                f"Agent returned deliverable status '{value.status}' not present in its cited evidence."
            )

    if isinstance(value, BaseModel):
        for field_name in type(value).model_fields:
            _validate_source_fields(getattr(value, field_name))
    elif isinstance(value, (list, tuple)):
        for item in value:
            _validate_source_fields(item)
    elif isinstance(value, dict):
        for item in value.values():
            _validate_source_fields(item)


def validate_grounding(result: BaseModel, evidence: ProjectEvidence) -> None:
    chunks_by_id = {chunk.chunk_id: chunk for chunk in evidence.chunks}
    for citation in _evidence_quotes(result):
        source = chunks_by_id.get(citation.source_id)
        if source is None:
            raise EvidenceValidationError(
                f"Agent cited unknown source_id '{citation.source_id}'."
            )
        quote = _normalize_quote(citation.quote)
        source_text = _normalize_quote(source.text)
        if not quote or quote not in source_text:
            raise EvidenceValidationError(
                f"Agent quote does not exactly match retrieved source '{citation.source_id}'."
            )
    _validate_source_fields(result)
