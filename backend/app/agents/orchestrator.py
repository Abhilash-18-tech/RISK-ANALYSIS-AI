
"""
Project Analysis Orchestrator

Responsibilities:
1. Retrieve shared project evidence from the RAG pipeline.
2. Execute Scope, Risk, and Blocker/Action agents sequentially.
3. Handle individual agent failures without stopping other agents.
4. Return complete, partial, or failed project analysis reports.

Sequential execution reduces simultaneous Gemini requests and
makes temporary API failures easier to isolate.
"""

import logging
from typing import Callable

from pydantic import BaseModel

from app.agents.blocker_agent import BlockerActionIdentificationAgent
from app.agents.context import ProjectEvidence, ProjectEvidenceRetriever
from app.agents.errors import ProjectAnalysisError
from app.agents.risk_agent import RiskDetectionForecastingAgent
from app.agents.schemas import (
    AgentRunStatus,
    BlockerAndActionAnalysis,
    ProjectAnalysisRequest,
    ProjectIntelligenceReport,
    RiskAnalysis,
    ScopeExtraction,
)
from app.agents.scope_agent import ScopeDeliverableExtractionAgent


# Configure module logger
logger = logging.getLogger(__name__)


# Analysis categories used by the evidence retriever
_ANALYSES = ("scope", "risks", "blockers", "actions")


class ProjectAnalysisOrchestrator:
    """
    Coordinates all project intelligence agents.

    Agents:
    - Scope and Deliverable Extraction Agent
    - Risk Detection and Forecasting Agent
    - Blocker and Action Identification Agent

    All agents use the same retrieved project evidence.
    """

    def __init__(
        self,
        *,
        retriever: ProjectEvidenceRetriever,
        scope_agent: ScopeDeliverableExtractionAgent,
        risk_agent: RiskDetectionForecastingAgent,
        blocker_agent: BlockerActionIdentificationAgent,
    ) -> None:
        """
        Initialize the orchestrator with the required dependencies.
        """

        self._retriever = retriever
        self._scope_agent = scope_agent
        self._risk_agent = risk_agent
        self._blocker_agent = blocker_agent

    # ---------------------------------------------------------
    # EVIDENCE RETRIEVAL
    # ---------------------------------------------------------

    def retrieve_evidence(
        self,
        request: ProjectAnalysisRequest,
        analyses: tuple[str, ...],
    ) -> ProjectEvidence:
        """
        Retrieve relevant evidence from the RAG pipeline.

        Args:
            request: Project analysis request.
            analyses: Analysis categories to retrieve evidence for.

        Returns:
            ProjectEvidence containing relevant document chunks.
        """

        return self._retriever.retrieve(
            analyses,
            top_k=request.top_k,
            document_ids=request.document_ids,
        )

    # ---------------------------------------------------------
    # INDIVIDUAL AGENT EXECUTION
    # ---------------------------------------------------------

    def analyze_scope(
        self,
        request: ProjectAnalysisRequest,
    ) -> tuple[ScopeExtraction, ProjectEvidence]:
        """
        Execute the Scope and Deliverable Extraction Agent.
        """

        evidence = self.retrieve_evidence(
            request,
            ("scope",),
        )

        result = self._scope_agent.analyze(evidence)

        return result, evidence

    def analyze_risks(
        self,
        request: ProjectAnalysisRequest,
    ) -> tuple[RiskAnalysis, ProjectEvidence]:
        """
        Execute the Risk Detection and Forecasting Agent.
        """

        evidence = self.retrieve_evidence(
            request,
            ("risks",),
        )

        result = self._risk_agent.analyze(evidence)

        return result, evidence

    def analyze_blockers(
        self,
        request: ProjectAnalysisRequest,
    ) -> tuple[BlockerAndActionAnalysis, ProjectEvidence]:
        """
        Execute the Blocker and Action Identification Agent.
        """

        evidence = self.retrieve_evidence(
            request,
            ("blockers", "actions"),
        )

        result = self._blocker_agent.analyze(evidence)

        return result, evidence

    def analyze_actions(
        self,
        request: ProjectAnalysisRequest,
    ) -> tuple[BlockerAndActionAnalysis, ProjectEvidence]:
        """
        Execute action identification through the shared
        Blocker and Action Identification Agent.
        """

        return self.analyze_blockers(request)

    # ---------------------------------------------------------
    # COMBINED PROJECT ANALYSIS
    # ---------------------------------------------------------

    def analyze_project(
        self,
        request: ProjectAnalysisRequest,
    ) -> ProjectIntelligenceReport:
        """
        Execute all project intelligence agents sequentially.

        The method:
        1. Retrieves shared evidence once.
        2. Executes Scope, Risk, and Blocker agents one by one.
        3. Records individual agent success/failure.
        4. Preserves successful results if another agent fails.
        5. Returns a complete, partial, or failed report.
        """

        logger.info("Starting combined project analysis.")

        # Step 1: Retrieve shared evidence once.
        evidence = self.retrieve_evidence(
            request,
            _ANALYSES,
        )

        logger.info(
            "Retrieved project evidence. Source documents: %d",
            len(evidence.source_documents),
        )

        # Step 2: Define the agents.
        agent_calls: dict[str, Callable[[], BaseModel]] = {
            "scope": lambda: self._scope_agent.analyze(evidence),
            "risks": lambda: self._risk_agent.analyze(evidence),
            "blockers": lambda: self._blocker_agent.analyze(evidence),
        }

        # Store successful results.
        results: dict[str, BaseModel | None] = {
            name: None
            for name in agent_calls
        }

        # Store individual execution statuses.
        statuses: dict[str, AgentRunStatus] = {}

        # Step 3: Execute agents sequentially.
        for name, invoke in agent_calls.items():

            logger.info("Starting %s agent.", name)

            try:
                # Execute the current agent.
                result = invoke()

                # Store its result.
                results[name] = result

                # Mark successful execution.
                statuses[name] = AgentRunStatus(
                    status="succeeded",
                    error=None,
                )

                logger.info(
                    "%s agent completed successfully.",
                    name,
                )

            except ProjectAnalysisError as exc:

                # Handle expected project analysis errors.
                logger.warning(
                    "%s agent failed: %s",
                    name,
                    exc,
                )

                statuses[name] = AgentRunStatus(
                    status="failed",
                    error=str(exc),
                )

            except Exception:

                # Handle unexpected application errors.
                logger.exception(
                    "%s agent failed unexpectedly.",
                    name,
                )

                statuses[name] = AgentRunStatus(
                    status="failed",
                    error=(
                        "Unexpected agent failure. "
                        "No analysis was returned."
                    ),
                )

        # Step 4: Calculate the number of successful agents.
        success_count = sum(
            result is not None
            for result in results.values()
        )

        total_agents = len(agent_calls)

        # Step 5: Determine overall report status.
        if success_count == total_agents:
            report_status = "complete"

        elif success_count > 0:
            report_status = "partial"

        else:
            report_status = "failed"

        logger.info(
            "Project analysis finished. Status: %s. "
            "Successful agents: %d/%d.",
            report_status,
            success_count,
            total_agents,
        )

        # Step 6: Construct the final report.
        return ProjectIntelligenceReport(
            status=report_status,

            # Preserve document source information.
            source_documents=list(
                evidence.source_documents
            ),

            # Scope extraction result.
            scope=(
                ScopeExtraction.model_validate(
                    results["scope"]
                )
                if results["scope"] is not None
                else None
            ),

            # Risk analysis result.
            risks=(
                RiskAnalysis.model_validate(
                    results["risks"]
                )
                if results["risks"] is not None
                else None
            ),

            # Blocker and action analysis result.
            blockers_and_actions=(
                BlockerAndActionAnalysis.model_validate(
                    results["blockers"]
                )
                if results["blockers"] is not None
                else None
            ),

            # Individual agent execution statuses.
            agents=statuses,
        )
