import { apiClient } from "./client";
import type {
  ActionsResponse,
  AnalysisRequest,
  AssistantRequest,
  AssistantResponse,
  BlockersResponse,
  DocumentationResponse,
  ProjectHealthReport,
  ProjectIntelligenceReport,
  RiskResponse,
  ScopeResponse,
} from "../types/api";

export async function analyzeScope(request: AnalysisRequest = {}): Promise<ScopeResponse> {
  return (await apiClient.post<ScopeResponse>("/api/v1/analysis/scope", request)).data;
}

export async function analyzeRisks(request: AnalysisRequest = {}): Promise<RiskResponse> {
  return (await apiClient.post<RiskResponse>("/api/v1/analysis/risks", request)).data;
}

export async function analyzeBlockers(request: AnalysisRequest = {}): Promise<BlockersResponse> {
  return (await apiClient.post<BlockersResponse>("/api/v1/analysis/blockers", request)).data;
}

export async function analyzeActions(request: AnalysisRequest = {}): Promise<ActionsResponse> {
  return (await apiClient.post<ActionsResponse>("/api/v1/analysis/actions", request)).data;
}

export async function analyzeProject(request: AnalysisRequest = {}): Promise<ProjectIntelligenceReport> {
  return (await apiClient.post<ProjectIntelligenceReport>("/api/v1/analysis/project", request)).data;
}

export async function generateDocumentation(
  request: AnalysisRequest = {},
): Promise<DocumentationResponse> {
  return (await apiClient.post<DocumentationResponse>("/api/v1/analysis/documentation", request)).data;
}

export async function getProjectHealth(request: AnalysisRequest = {}): Promise<ProjectHealthReport> {
  return (await apiClient.post<ProjectHealthReport>("/api/v1/analysis/health", request)).data;
}

export async function askAssistant(request: AssistantRequest): Promise<AssistantResponse> {
  return (await apiClient.post<AssistantResponse>("/api/v1/analysis/assistant", request)).data;
}
