"""Offline RAG and Gemini fakes for deterministic agent and API tests."""

import hashlib
import json
import math
from threading import Barrier
from typing import Sequence

from pydantic import BaseModel

from app.agents.errors import GeminiGenerationError
from app.agents.schemas import (
    AssistantAnswer,
    AssistantConfidence,
    BlockerAndActionAnalysis,
    BlockerKind,
    DocumentationDraft,
    EvidenceQuote,
    InformationTopic,
    ImpactBand,
    ProbabilityBand,
    RiskAnalysisDraft,
    RiskBasis,
    RiskCategory,
    ScopeExtraction,
    UserStory,
    WorkItemStatus,
)
from app.schemas.documents import DocumentChunk, RetrievedChunk


class FixtureEmbedder:
    """Simple deterministic vectors; the production model is never used in tests."""

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)

    @staticmethod
    def _vector(text: str) -> list[float]:
        vector = [0.0] * 256
        for token in text.lower().split():
            index = int.from_bytes(hashlib.sha256(token.encode()).digest()[:4], "big") % len(vector)
            vector[index] += 1.0
        magnitude = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / magnitude for value in vector]


class InMemoryVectorStore:
    """VectorStore-compatible test double that retains indexed chunk metadata."""

    def __init__(self) -> None:
        self._records: dict[str, tuple[DocumentChunk, list[float]]] = {}

    def index(
        self,
        chunks: Sequence[DocumentChunk],
        embeddings: Sequence[Sequence[float]],
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("The number of chunks must match the number of embeddings.")
        for chunk, embedding in zip(chunks, embeddings):
            self._records[chunk.chunk_id] = (chunk, list(embedding))

    def search(
        self,
        embedding: Sequence[float],
        *,
        top_k: int,
        document_ids: Sequence[str] | None = None,
    ) -> list[RetrievedChunk]:
        candidates = [
            (chunk, stored_embedding)
            for chunk, stored_embedding in self._records.values()
            if document_ids is None or chunk.document_id in document_ids
        ]
        ranked = sorted(
            candidates,
            key=lambda item: (
                1.0 - sum(left * right for left, right in zip(embedding, item[1])),
                item[0].chunk_id,
            ),
        )[:top_k]
        return [
            RetrievedChunk(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                filename=chunk.filename,
                media_type=chunk.media_type,
                size_bytes=chunk.size_bytes,
                sha256=chunk.sha256,
                uploaded_at=chunk.uploaded_at,
                chunk_index=chunk.chunk_index,
                start_char=chunk.start_char,
                end_char=chunk.end_char,
                text=chunk.text,
                distance=1.0 - sum(left * right for left, right in zip(embedding, stored)),
            )
            for chunk, stored in ranked
        ]


class FixtureStructuredGenerator:
    """Return realistic, source-quoted outputs without making external Gemini calls."""

    def __init__(self, *, barrier: Barrier | None = None, fail_model: str | None = None) -> None:
        self.barrier = barrier
        self.fail_model = fail_model
        self.calls: list[str] = []

    def generate(self, prompt: str, response_model: type[BaseModel]) -> BaseModel:
        payload = json.loads(prompt)
        sources = payload["sources"]
        self.calls.append(response_model.__name__)
        if self.barrier is not None:
            self.barrier.wait(timeout=3)
        if response_model.__name__ == self.fail_model:
            raise GeminiGenerationError("Gemini generation failed (fixture error).")
        if response_model is ScopeExtraction:
            return self._scope(response_model, sources)
        if response_model is RiskAnalysisDraft:
            return self._risks(response_model, sources)
        if response_model is BlockerAndActionAnalysis:
            return self._blockers(response_model, sources)
        if response_model.__name__ == "DocumentationDraft":
            return self._documentation(response_model, sources)
        if response_model.__name__ == "AssistantAnswer":
            return self._assistant(response_model, sources, payload)
        raise AssertionError(f"Unexpected agent response model: {response_model.__name__}")

    @staticmethod
    def _source(sources: list[dict[str, object]], phrase: str) -> dict[str, object]:
        for source in sources:
            if phrase.lower() in str(source["text"]).lower():
                return source
        raise AssertionError(f"Required fixture text was not retrieved: {phrase}")

    @classmethod
    def _quote(cls, sources: list[dict[str, object]], phrase: str) -> EvidenceQuote:
        source = cls._source(sources, phrase)
        line = next(
            line for line in str(source["text"]).splitlines() if phrase.lower() in line.lower()
        )
        return EvidenceQuote(source_id=str(source["source_id"]), quote=line)

    @classmethod
    def _scope(cls, model: type[BaseModel], sources: list[dict[str, object]]) -> BaseModel:
        proposal = cls._quote(sources, "Project Proposal: Atlas Customer Reporting Platform")
        goal = cls._quote(sources, "Goal: Deliver a customer reporting platform")
        objective = cls._quote(sources, "Objectives: Provide searchable customer reports")
        deliverable = cls._quote(sources, "Deliverables: A reporting API")
        prototype = cls._quote(sources, "prototype review is planned for 2027-01-20")
        proposal_release = cls._quote(sources, "proposal targets release on 2027-01-31")
        srs_release = cls._quote(sources, "expected production launch date")
        responsibility = cls._quote(sources, "The project manager coordinates delivery.")
        return model.model_validate(
            {
                "project_name": {
                    "statement": "Atlas Customer Reporting Platform",
                    "evidence": [proposal.model_dump()],
                },
                "goals": [
                    {
                        "statement": (
                            "Deliver timely customer activity summaries for account teams."
                        ),
                        "evidence": [goal.model_dump()],
                    }
                ],
                "objectives": [
                    {
                        "statement": "Provide searchable customer reports.",
                        "evidence": [objective.model_dump()],
                    }
                ],
                "deliverables": [
                    {
                        "name": "Reporting API",
                        "description": "A reporting API",
                        "status": None,
                        "evidence": [deliverable.model_dump()],
                    }
                ],
                "milestones": [
                    {
                        "name": "Prototype review",
                        "target_date": "2027-01-20",
                        "status": None,
                        "evidence": [prototype.model_dump()],
                    }
                ],
                "deadlines": [
                    {
                        "item": "Proposal target release",
                        "date": "2027-01-31",
                        "evidence": [proposal_release.model_dump()],
                    }
                ],
                "responsibilities": [
                    {
                        "role_or_team": "Project manager",
                        "responsibility": "Coordinates delivery.",
                        "owner": None,
                        "evidence": [responsibility.model_dump()],
                    }
                ],
                "missing_information": [
                    {
                        "topic": InformationTopic.OWNERS.value,
                        "description": "Named owner for customer data integration not found in retrieved excerpts.",
                    }
                ],
                "conflicts": [
                    {
                        "subject": "Production release date",
                        "description": (
                            "The proposal and SRS give different target release dates."
                        ),
                        "evidence": [
                            proposal_release.model_dump(),
                            srs_release.model_dump(),
                        ],
                    }
                ],
            }
        )

    @classmethod
    def _risks(cls, model: type[BaseModel], sources: list[dict[str, object]]) -> BaseModel:
        overdue = cls._quote(sources, "six days overdue")
        credentials = cls._quote(sources, "Vendor Sandbox credentials have not been received")
        forecast = cls._quote(
            sources,
            "planned release may be delayed if the access dependency remains unresolved",
        )
        return model.model_validate(
            {
                "risks": [
                    {
                        "category": RiskCategory.SCHEDULE.value,
                        "basis": RiskBasis.DOCUMENTED_FACT.value,
                        "description": "The data migration is overdue.",
                        "probability": ProbabilityBand.HIGH.value,
                        "impact": ImpactBand.HIGH.value,
                        "explanation": "The progress report says the task is six days overdue.",
                        "proposed_mitigation": "Review the migration plan and agree a recovery action.",
                        "delivery_implications": "The release could be delayed if migration remains incomplete.",
                        "evidence": [overdue.model_dump()],
                    },
                    {
                        "category": RiskCategory.DEPENDENCY.value,
                        "basis": RiskBasis.AI_INFERRED.value,
                        "description": "Missing vendor credentials may block API integration.",
                        "probability": ProbabilityBand.UNKNOWN.value,
                        "impact": ImpactBand.MEDIUM.value,
                        "explanation": "The report links the missing credentials to API integration.",
                        "proposed_mitigation": "Confirm credential provisioning with the vendor.",
                        "delivery_implications": "API integration may remain blocked until access is provided.",
                        "evidence": [credentials.model_dump()],
                    },
                    {
                        "category": RiskCategory.SCHEDULE.value,
                        "basis": RiskBasis.FORECAST.value,
                        "description": "The release may be delayed if the access dependency remains unresolved.",
                        "probability": ProbabilityBand.MEDIUM.value,
                        "impact": ImpactBand.HIGH.value,
                        "explanation": "The progress report explicitly describes a possible release delay.",
                        "proposed_mitigation": "Escalate the access dependency and track a recovery plan.",
                        "delivery_implications": "A release delay is possible if access remains unavailable.",
                        "evidence": [forecast.model_dump()],
                    },
                ],
                "missing_information": [
                    {
                        "topic": InformationTopic.DEPENDENCIES.value,
                        "description": "A recovery date for the missing vendor credentials was not found in retrieved excerpts.",
                    }
                ],
            }
        )

    @classmethod
    def _blockers(cls, model: type[BaseModel], sources: list[dict[str, object]]) -> BaseModel:
        approval = cls._quote(sources, "Security approval remains unresolved")
        decision = cls._quote(sources, "not decided whether customer identifiers")
        unassigned = cls._quote(sources, "T-02 | API integration")
        migration = cls._quote(sources, "T-03 | Data migration")
        return model.model_validate(
            {
                "blockers": [
                    {
                        "kind": BlockerKind.BLOCKER.value,
                        "description": "Security approval is blocking deployment.",
                        "status": WorkItemStatus.BLOCKED.value,
                        "owner": None,
                        "deadline": None,
                        "evidence": [approval.model_dump()],
                    },
                    {
                        "kind": BlockerKind.PENDING_DECISION.value,
                        "description": "The team has not decided the customer-identifier redaction rule.",
                        "status": WorkItemStatus.PENDING.value,
                        "owner": None,
                        "deadline": None,
                        "evidence": [decision.model_dump()],
                    },
                ],
                "action_items": [
                    {
                        "description": "Complete API integration.",
                        "status": WorkItemStatus.PENDING.value,
                        "owner": None,
                        "deadline": "2027-01-25",
                        "evidence": [unassigned.model_dump()],
                    },
                    {
                        "description": "Complete data migration.",
                        "status": WorkItemStatus.IN_PROGRESS.value,
                        "owner": "Lee",
                        "deadline": "2027-01-10",
                        "evidence": [migration.model_dump()],
                    },
                ],
                "missing_information": [
                    {
                        "topic": InformationTopic.OWNERS.value,
                        "description": "No owner for API integration was found in retrieved excerpts.",
                    }
                ],
            }
        )

    @classmethod
    def _documentation(
        cls,
        model: type[BaseModel],
        sources: list[dict[str, object]],
    ) -> BaseModel:
        deliverable = cls._quote(sources, "Deliverables: A reporting API")
        objective = cls._quote(sources, "Objectives: Provide searchable customer reports")
        return model.model_validate(
            {
                "user_stories": [
                    {
                        "story_id": "US-001",
                        "title": "Searchable customer reporting",
                        "as_a": "Account team member",
                        "i_want": "A reporting API that provides searchable customer reports",
                        "so_that": "I can find customer activity summaries quickly",
                        "acceptance_criteria": [
                            "The reporting API supports searchable customer reports."
                        ],
                        "evidence": [
                            deliverable.model_dump(),
                            objective.model_dump(),
                        ],
                    }
                ],
                "missing_information": [],
            }
        )

    @classmethod
    def _assistant(
        cls,
        model: type[BaseModel],
        sources: list[dict[str, object]],
        payload: dict[str, object],
    ) -> BaseModel:
        question = str(payload.get("user_request", "")).lower()
        if "risk" in question:
            citation = cls._quote(sources, "six days overdue")
            answer = (
                "The retrieved progress report indicates schedule risk because "
                "the data migration is six days overdue."
            )
            limitations = ["The excerpts do not establish a guaranteed release outcome."]
        else:
            citation = cls._quote(sources, "prototype review is planned for 2027-01-20")
            answer = (
                "The project has a prototype review planned for 2027-01-20, "
                "but blockers and unresolved issues may affect delivery."
            )
            limitations = ["On-track status is conditional on the unresolved blockers."]
        return model.model_validate(
            {
                "answer": answer,
                "evidence": [citation.model_dump()],
                "limitations": limitations,
                "confidence": AssistantConfidence.EVIDENCE_GROUNDED.value,
            }
        )


class FakeGenAIClient:
    def __init__(self, api_key: str, output: BaseModel) -> None:
        self.api_key = api_key
        self.output = output
        self.interactions = self
        self.request: dict[str, object] | None = None

    def create(self, **kwargs):
        self.request = kwargs
        return type("Interaction", (), {"output_text": self.output.model_dump_json()})()
