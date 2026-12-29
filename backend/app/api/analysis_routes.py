"""Project scope, risk, blocker, action, and combined analysis endpoints."""

import logging

from fastapi import APIRouter, HTTPException
from starlette.concurrency import run_in_threadpool

from app.agents.errors import (
    GeminiConfigurationError,
    NoProjectEvidenceError,
    ProjectAnalysisError,
)
from app.agents.assistant_agent import ProjectAssistantAgent
from app.agents.context import ProjectEvidenceRetriever
from app.agents.documentation_agent import DocumentationGenerationAgent
from app.agents.orchestrator import ProjectAnalysisOrchestrator
from app.agents.schemas import (
    ActionItemsResponse,
    AssistantQuestionRequest,
    AssistantResponse,
    BlockerAnalysisResponse,
    DocumentationDraft,
    DocumentationGenerationResponse,
    DocumentationPackage,
    ProjectHealthReport,
    ProjectAnalysisRequest,
    ProjectIntelligenceReport,
    RiskAnalysisResponse,
    ScopeAnalysisResponse,
)
from app.services.project_health_service import ProjectHealthService

logger = logging.getLogger(__name__)


def create_analysis_router(
    orchestrator: ProjectAnalysisOrchestrator,
    *,
    documentation_agent: DocumentationGenerationAgent | None = None,
    health_service: ProjectHealthService | None = None,
    assistant_agent: ProjectAssistantAgent | None = None,
    assistant_retriever: ProjectEvidenceRetriever | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/analysis", tags=["project analysis"])

    def translate_error(exc: ProjectAnalysisError) -> HTTPException:
        if isinstance(exc, NoProjectEvidenceError):
            return HTTPException(status_code=404, detail=str(exc))
        if isinstance(exc, GeminiConfigurationError):
            return HTTPException(status_code=503, detail=str(exc))
        return HTTPException(status_code=502, detail=str(exc))

    @router.post("/scope", response_model=ScopeAnalysisResponse)
    async def extract_scope(request: ProjectAnalysisRequest) -> ScopeAnalysisResponse:
        try:
            result, evidence = await run_in_threadpool(orchestrator.analyze_scope, request)
        except ProjectAnalysisError as exc:
            raise translate_error(exc) from exc
        return ScopeAnalysisResponse(
            analysis=result,
            source_documents=list(evidence.source_documents),
        )

    @router.post("/risks", response_model=RiskAnalysisResponse)
    async def analyze_risks(request: ProjectAnalysisRequest) -> RiskAnalysisResponse:
        try:
            result, evidence = await run_in_threadpool(orchestrator.analyze_risks, request)
        except ProjectAnalysisError as exc:
            raise translate_error(exc) from exc
        return RiskAnalysisResponse(
            analysis=result,
            source_documents=list(evidence.source_documents),
        )

    @router.post("/blockers", response_model=BlockerAnalysisResponse)
    async def identify_blockers(request: ProjectAnalysisRequest) -> BlockerAnalysisResponse:
        try:
            result, evidence = await run_in_threadpool(orchestrator.analyze_blockers, request)
        except ProjectAnalysisError as exc:
            raise translate_error(exc) from exc
        return BlockerAnalysisResponse(
            analysis=result,
            source_documents=list(evidence.source_documents),
        )

    @router.post("/actions", response_model=ActionItemsResponse)
    async def extract_action_items(request: ProjectAnalysisRequest) -> ActionItemsResponse:
        try:
            result, evidence = await run_in_threadpool(orchestrator.analyze_actions, request)
        except ProjectAnalysisError as exc:
            raise translate_error(exc) from exc
        return ActionItemsResponse(
            action_items=result.action_items,
            missing_information=result.missing_information,
            source_documents=list(evidence.source_documents),
        )

    @router.post("/project", response_model=ProjectIntelligenceReport)
    async def analyze_project(request: ProjectAnalysisRequest) -> ProjectIntelligenceReport:
        try:
            result = await run_in_threadpool(orchestrator.analyze_project, request)
        except ProjectAnalysisError as exc:
            raise translate_error(exc) from exc
        if result.status == "failed":
            raise HTTPException(
                status_code=502,
                detail={
                    "message": "All project-analysis agents failed; no combined analysis was returned.",
                    "report": result.model_dump(mode="json"),
                },
            )
        return result

    @router.post(
        "/documentation",
        response_model=DocumentationGenerationResponse,
    )
    async def generate_documentation(
        request: ProjectAnalysisRequest,
    ) -> DocumentationGenerationResponse:
        if documentation_agent is None:
            raise HTTPException(
                status_code=503,
                detail="Documentation generation is not configured.",
            )

        def build_documentation():
            report = orchestrator.analyze_project(request)
            if report.status == "failed":
                raise ProjectAnalysisError(
                    "No project analysis succeeded; documentation could not be generated."
                )

            draft = DocumentationDraft(user_stories=[], missing_information=[])
            if report.scope is not None:
                evidence = orchestrator.retrieve_evidence(
                    request,
                    ("scope",),
                )
                draft = documentation_agent.generate(report.scope, evidence)

            missing = list(draft.missing_information)
            for analysis in (report.scope, report.risks, report.blockers_and_actions):
                if analysis is not None and hasattr(analysis, "missing_information"):
                    missing.extend(analysis.missing_information)

            package = DocumentationPackage(
                status=report.status,
                user_stories=draft.user_stories,
                risk_register=list(report.risks.risks) if report.risks is not None else [],
                action_items=(
                    list(report.blockers_and_actions.action_items)
                    if report.blockers_and_actions is not None
                    else []
                ),
                missing_information=missing,
                source_documents=list(report.source_documents),
            )
            return package

        try:
            package = await run_in_threadpool(build_documentation)
        except ProjectAnalysisError as exc:
            raise translate_error(exc) from exc
        return DocumentationGenerationResponse(
            documentation=package,
            source_documents=package.source_documents,
        )

    @router.post(
        "/health",
        response_model=ProjectHealthReport,
    )
    async def calculate_project_health(
        request: ProjectAnalysisRequest,
    ) -> ProjectHealthReport:
        if health_service is None:
            raise HTTPException(
                status_code=503,
                detail="Project health scoring is not configured.",
            )

        try:
            report = await run_in_threadpool(
                orchestrator.analyze_project,
                request,
            )
        except ProjectAnalysisError as exc:
            raise translate_error(exc) from exc
        return await run_in_threadpool(health_service.calculate, report)

    @router.post(
        "/assistant",
        response_model=AssistantResponse,
    )
    async def ask_project_assistant(
        request: AssistantQuestionRequest,
    ) -> AssistantResponse:
        if assistant_agent is None or assistant_retriever is None:
            raise HTTPException(
                status_code=503,
                detail="Project assistant is not configured.",
            )

        question = request.question.strip()
        if not question:
            raise HTTPException(status_code=422, detail="question must not be empty.")

        def answer_question():
            evidence = assistant_retriever.retrieve(
                ("assistant",),
                top_k=request.top_k,
                document_ids=request.document_ids,
                extra_queries=(question,),
            )
            return assistant_agent.answer(question, evidence), evidence

        try:
            answer, evidence = await run_in_threadpool(answer_question)
        except ProjectAnalysisError as exc:
            raise translate_error(exc) from exc
        return AssistantResponse(
            answer=answer,
            source_documents=list(evidence.source_documents),
        )

    return router
