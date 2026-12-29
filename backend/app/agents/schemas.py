"""Pydantic contracts for Gemini agent output and API responses."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidenceQuote(StrictModel):
    source_id: str = Field(description="Exact source_id shown in the retrieved context.")
    quote: str = Field(
        min_length=1,
        description="A verbatim supporting excerpt copied from that source.",
    )


class SourceReference(StrictModel):
    source_id: str
    document_id: str
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    uploaded_at: str
    chunk_index: int
    start_char: int
    end_char: int


class ProjectAnalysisRequest(StrictModel):
    top_k: int = Field(default=5, ge=1, le=20)
    document_ids: list[str] | None = Field(default=None, max_length=100)


class SourcedStatement(StrictModel):
    statement: str = Field(min_length=1)
    evidence: list[EvidenceQuote] = Field(min_length=1)


class Deliverable(StrictModel):
    name: str = Field(min_length=1)
    description: str | None
    status: str | None = Field(
        description="Only a status stated in retrieved evidence; otherwise null."
    )
    evidence: list[EvidenceQuote] = Field(min_length=1)


class Milestone(StrictModel):
    name: str = Field(min_length=1)
    target_date: str | None = Field(
        description="Date exactly as stated in the source, or null if absent."
    )
    status: str | None
    evidence: list[EvidenceQuote] = Field(min_length=1)


class Deadline(StrictModel):
    item: str = Field(min_length=1)
    date: str = Field(min_length=1, description="Date or deadline phrase from the source.")
    evidence: list[EvidenceQuote] = Field(min_length=1)


class TeamResponsibility(StrictModel):
    role_or_team: str = Field(min_length=1)
    responsibility: str = Field(min_length=1)
    owner: str | None = Field(
        description="Person explicitly named in the evidence, otherwise null."
    )
    evidence: list[EvidenceQuote] = Field(min_length=1)


class InformationTopic(StrEnum):
    PROJECT_NAME = "project_name"
    GOALS = "goals"
    OBJECTIVES = "objectives"
    DELIVERABLES = "deliverables"
    MILESTONES = "milestones"
    TIMELINES = "timelines"
    DEADLINES = "deadlines"
    RESPONSIBILITIES = "responsibilities"
    DEPENDENCIES = "dependencies"
    OWNERS = "owners"
    OTHER = "other"


class MissingInformation(StrictModel):
    topic: InformationTopic
    description: str = Field(
        min_length=1,
        description="A gap in retrieved excerpts; do not claim the information is absent from the whole project."
    )


class InformationConflict(StrictModel):
    subject: str = Field(min_length=1)
    description: str = Field(min_length=1)
    evidence: list[EvidenceQuote] = Field(min_length=2)


class ScopeExtraction(StrictModel):
    project_name: SourcedStatement | None
    goals: list[SourcedStatement]
    objectives: list[SourcedStatement]
    deliverables: list[Deliverable]
    milestones: list[Milestone]
    deadlines: list[Deadline]
    responsibilities: list[TeamResponsibility]
    missing_information: list[MissingInformation]
    conflicts: list[InformationConflict]


class ProbabilityBand(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class ImpactBand(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class RiskBasis(StrEnum):
    DOCUMENTED_FACT = "documented_fact"
    AI_INFERRED = "ai_inferred"
    FORECAST = "forecast"


class RiskCategory(StrEnum):
    SCHEDULE = "schedule"
    DEPENDENCY = "dependency"
    DELIVERY = "delivery"
    RESOURCE = "resource"
    BUDGET = "budget"
    SCOPE = "scope"
    QUALITY = "quality"
    OTHER = "other"


class RiskSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class RiskFindingDraft(StrictModel):
    category: RiskCategory
    basis: RiskBasis = Field(
        description="documented_fact if explicitly stated, ai_inferred if reasoned from evidence, forecast if a future estimate."
    )
    description: str = Field(min_length=1)
    probability: ProbabilityBand
    impact: ImpactBand
    explanation: str = Field(min_length=1)
    proposed_mitigation: str = Field(
        min_length=1,
        description="A recommendation, not an existing approved action or assigned owner."
    )
    delivery_implications: str = Field(
        min_length=1,
        description="Describe conditional potential outcomes; never state an uncertain future as certain."
    )
    evidence: list[EvidenceQuote] = Field(min_length=1)


class RiskAnalysisDraft(StrictModel):
    risks: list[RiskFindingDraft]
    missing_information: list[MissingInformation]


class RiskFinding(RiskFindingDraft):
    risk_id: str
    risk_score: int | None
    severity: RiskSeverity
    future_event_is_certain: Literal[False] = False


class RiskAnalysis(StrictModel):
    risks: list[RiskFinding]
    missing_information: list[MissingInformation]
    scoring_method: str
    forecast_notice: str


class WorkItemStatus(StrEnum):
    BLOCKED = "blocked"
    OPEN = "open"
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    UNKNOWN = "unknown"


class BlockerKind(StrEnum):
    BLOCKER = "blocker"
    UNRESOLVED_ISSUE = "unresolved_issue"
    PENDING_DECISION = "pending_decision"


class BlockerFinding(StrictModel):
    kind: BlockerKind
    description: str = Field(min_length=1)
    status: WorkItemStatus
    owner: str | None = Field(
        description="Only a responsible person explicitly named in the evidence; otherwise null."
    )
    deadline: str | None = Field(
        description="Deadline exactly as stated in the evidence; otherwise null."
    )
    evidence: list[EvidenceQuote] = Field(min_length=1)


class ActionItem(StrictModel):
    description: str = Field(min_length=1)
    status: WorkItemStatus
    owner: str | None = Field(
        description="Only a responsible person explicitly named in the evidence; otherwise null."
    )
    deadline: str | None = Field(
        description="Deadline exactly as stated in the evidence; otherwise null."
    )
    evidence: list[EvidenceQuote] = Field(min_length=1)


class BlockerAndActionAnalysis(StrictModel):
    blockers: list[BlockerFinding]
    action_items: list[ActionItem]
    missing_information: list[MissingInformation]


class AgentRunStatus(StrictModel):
    status: Literal["succeeded", "failed"]
    error: str | None


class ScopeAnalysisResponse(StrictModel):
    analysis: ScopeExtraction
    source_documents: list[SourceReference]


class RiskAnalysisResponse(StrictModel):
    analysis: RiskAnalysis
    source_documents: list[SourceReference]


class BlockerAnalysisResponse(StrictModel):
    analysis: BlockerAndActionAnalysis
    source_documents: list[SourceReference]


class ActionItemsResponse(StrictModel):
    action_items: list[ActionItem]
    missing_information: list[MissingInformation]
    source_documents: list[SourceReference]


class ProjectIntelligenceReport(StrictModel):
    status: Literal["complete", "partial", "failed"]
    source_documents: list[SourceReference]
    scope: ScopeExtraction | None
    risks: RiskAnalysis | None
    blockers_and_actions: BlockerAndActionAnalysis | None
    agents: dict[str, AgentRunStatus]


class UserStory(StrictModel):
    story_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    as_a: str = Field(min_length=1)
    i_want: str = Field(min_length=1)
    so_that: str = Field(min_length=1)
    acceptance_criteria: list[str] = Field(min_length=1)
    evidence: list[EvidenceQuote] = Field(min_length=1)


class DocumentationDraft(StrictModel):
    user_stories: list[UserStory]
    missing_information: list[MissingInformation]


class DocumentationPackage(StrictModel):
    status: Literal["complete", "partial", "failed"]
    user_stories: list[UserStory]
    risk_register: list[RiskFinding]
    action_items: list[ActionItem]
    missing_information: list[MissingInformation]
    source_documents: list[SourceReference]


class DocumentationGenerationResponse(StrictModel):
    documentation: DocumentationPackage
    source_documents: list[SourceReference]


class HealthStatus(StrEnum):
    HEALTHY = "healthy"
    AT_RISK = "at_risk"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class HealthDimension(StrictModel):
    name: str = Field(min_length=1)
    score: int = Field(ge=0, le=100)
    status: HealthStatus
    summary: str = Field(min_length=1)
    contributing_factors: list[str]


class ProjectHealthReport(StrictModel):
    overall_score: int = Field(ge=0, le=100)
    overall_status: HealthStatus
    scope_clarity: HealthDimension
    timeline_risk: HealthDimension
    blocker_health: HealthDimension
    methodology: str = Field(min_length=1)
    source_documents: list[SourceReference]


class AssistantConfidence(StrEnum):
    EVIDENCE_GROUNDED = "evidence_grounded"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class AssistantQuestionRequest(StrictModel):
    question: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_ids: list[str] | None = Field(default=None, max_length=100)


class AssistantAnswer(StrictModel):
    answer: str = Field(min_length=1)
    evidence: list[EvidenceQuote]
    limitations: list[str]
    confidence: AssistantConfidence


class AssistantResponse(StrictModel):
    answer: AssistantAnswer
    source_documents: list[SourceReference]
