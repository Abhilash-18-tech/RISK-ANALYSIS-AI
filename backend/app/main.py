"""FastAPI application entry point."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents.assistant_agent import ProjectAssistantAgent
from app.agents.blocker_agent import BlockerActionIdentificationAgent
from app.agents.context import ProjectEvidenceRetriever
from app.agents.documentation_agent import DocumentationGenerationAgent
from app.agents.gemini import GeminiStructuredGenerator
from app.agents.orchestrator import ProjectAnalysisOrchestrator
from app.agents.risk_agent import RiskDetectionForecastingAgent
from app.agents.scope_agent import ScopeDeliverableExtractionAgent
from app.api.analysis_routes import create_analysis_router
from app.api.routes import create_router
from app.config import Settings
from app.database.vector_store import ChromaVectorStore
from app.ingestion.loaders import DocumentIngestor
from app.rag.embeddings import SentenceTransformerEmbedder
from app.services.rag_service import RagService
from app.services.project_health_service import ProjectHealthService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


def create_app(
    service: RagService | None = None,
    settings: Settings | None = None,
    analysis_orchestrator: ProjectAnalysisOrchestrator | None = None,
    documentation_agent: DocumentationGenerationAgent | None = None,
    health_service: ProjectHealthService | None = None,
    assistant_agent: ProjectAssistantAgent | None = None,
) -> FastAPI:
    app_settings = settings or Settings.from_environment()
    rag_service = service or RagService(
        settings=app_settings,
        ingestor=DocumentIngestor(),
        embedder=SentenceTransformerEmbedder(app_settings.embedding_model),
        vector_store=ChromaVectorStore(
            str(app_settings.chroma_path),
            app_settings.collection_name,
        ),
    )
    evidence_retriever = ProjectEvidenceRetriever(
        rag_service,
        max_context_chars=app_settings.agent_context_max_chars,
    )
    def make_generator() -> GeminiStructuredGenerator:
        return GeminiStructuredGenerator(
            api_key=app_settings.gemini_api_key,
            model=app_settings.gemini_model,
            fallback_models=app_settings.gemini_fallback_models,
        )

    agent_orchestrator = analysis_orchestrator or ProjectAnalysisOrchestrator(
        retriever=evidence_retriever,
        scope_agent=ScopeDeliverableExtractionAgent(make_generator()),
        risk_agent=RiskDetectionForecastingAgent(make_generator()),
        blocker_agent=BlockerActionIdentificationAgent(make_generator()),
    )
    milestone3_generator = make_generator()
    documentation_service = documentation_agent or DocumentationGenerationAgent(
        milestone3_generator
    )
    health_calculator = health_service or ProjectHealthService()
    assistant_service = assistant_agent or ProjectAssistantAgent(
        milestone3_generator
    )
    application = FastAPI(
        title="AI Project Intelligence & Risk Advisor",
        description="Local document ingestion and retrieval-augmented search API.",
        version="0.1.0",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(app_settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    application.include_router(create_router(rag_service, app_settings), prefix="/api/v1")
    application.include_router(
        create_analysis_router(
            agent_orchestrator,
            documentation_agent=documentation_service,
            health_service=health_calculator,
            assistant_agent=assistant_service,
            assistant_retriever=evidence_retriever,
        ),
        prefix="/api/v1",
    )

    @application.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return application


app = create_app()
