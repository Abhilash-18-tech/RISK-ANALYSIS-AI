export interface SourceReference {
  source_id: string;
  document_id: string;
  filename: string;
  media_type: string;
  size_bytes: number;
  sha256: string;
  uploaded_at: string;
  chunk_index: number;
  start_char: number;
  end_char: number;
}

export interface EvidenceQuote {
  source_id: string;
  quote: string;
}

export interface UploadItemResult {
  filename: string;
  status: "indexed" | "failed";
  document_id: string | null;
  chunks_indexed: number;
  error: string | null;
}

export interface UploadResponse {
  results: UploadItemResult[];
}

export interface RetrievedChunk {
  chunk_id: string;
  document_id: string;
  filename: string;
  media_type: string;
  size_bytes: number;
  sha256: string;
  uploaded_at: string;
  chunk_index: number;
  start_char: number;
  end_char: number;
  text: string;
  distance: number;
}

export interface SearchResponse {
  query: string;
  results: RetrievedChunk[];
}

export interface SourcedStatement {
  statement: string;
  evidence: EvidenceQuote[];
}

export interface Deliverable {
  name: string;
  description: string | null;
  status: string | null;
  evidence: EvidenceQuote[];
}

export interface Milestone {
  name: string;
  target_date: string | null;
  status: string | null;
  evidence: EvidenceQuote[];
}

export interface Deadline {
  item: string;
  date: string;
  evidence: EvidenceQuote[];
}

export interface TeamResponsibility {
  role_or_team: string;
  responsibility: string;
  owner: string | null;
  evidence: EvidenceQuote[];
}

export interface MissingInformation {
  topic: string;
  description: string;
}

export interface InformationConflict {
  subject: string;
  description: string;
  evidence: EvidenceQuote[];
}

export interface ScopeAnalysis {
  project_name: SourcedStatement | null;
  goals: SourcedStatement[];
  objectives: SourcedStatement[];
  deliverables: Deliverable[];
  milestones: Milestone[];
  deadlines: Deadline[];
  responsibilities: TeamResponsibility[];
  missing_information: MissingInformation[];
  conflicts: InformationConflict[];
}

export interface RiskFinding {
  risk_id: string;
  category: string;
  basis: string;
  description: string;
  probability: string;
  impact: string;
  explanation: string;
  proposed_mitigation: string;
  delivery_implications: string;
  evidence: EvidenceQuote[];
  risk_score: number | null;
  severity: string;
  future_event_is_certain: false;
}

export interface RiskAnalysis {
  risks: RiskFinding[];
  missing_information: MissingInformation[];
  scoring_method: string;
  forecast_notice: string;
}

export interface WorkItem {
  description: string;
  status: string;
  owner: string | null;
  deadline: string | null;
  evidence: EvidenceQuote[];
}

export interface BlockerFinding extends WorkItem {
  kind: string;
}

export interface BlockerAndActionAnalysis {
  blockers: BlockerFinding[];
  action_items: WorkItem[];
  missing_information: MissingInformation[];
}

export interface AgentRunStatus {
  status: "succeeded" | "failed";
  error: string | null;
}

export interface ProjectIntelligenceReport {
  status: "complete" | "partial" | "failed";
  source_documents: SourceReference[];
  scope: ScopeAnalysis | null;
  risks: RiskAnalysis | null;
  blockers_and_actions: BlockerAndActionAnalysis | null;
  agents: Record<string, AgentRunStatus>;
}

export interface ScopeResponse {
  analysis: ScopeAnalysis;
  source_documents: SourceReference[];
}

export interface RiskResponse {
  analysis: RiskAnalysis;
  source_documents: SourceReference[];
}

export interface BlockersResponse {
  analysis: BlockerAndActionAnalysis;
  source_documents: SourceReference[];
}

export interface ActionsResponse {
  action_items: WorkItem[];
  missing_information: MissingInformation[];
  source_documents: SourceReference[];
}

export interface UserStory {
  story_id: string;
  title: string;
  as_a: string;
  i_want: string;
  so_that: string;
  acceptance_criteria: string[];
  evidence: EvidenceQuote[];
}

export interface DocumentationPackage {
  status: "complete" | "partial" | "failed";
  user_stories: UserStory[];
  risk_register: RiskFinding[];
  action_items: WorkItem[];
  missing_information: MissingInformation[];
  source_documents: SourceReference[];
}

export interface DocumentationResponse {
  documentation: DocumentationPackage;
  source_documents: SourceReference[];
}

export interface HealthDimension {
  name: string;
  score: number;
  status: "healthy" | "at_risk" | "critical" | "unknown";
  summary: string;
  contributing_factors: string[];
}

export interface ProjectHealthReport {
  overall_score: number;
  overall_status: "healthy" | "at_risk" | "critical" | "unknown";
  scope_clarity: HealthDimension;
  timeline_risk: HealthDimension;
  blocker_health: HealthDimension;
  methodology: string;
  source_documents: SourceReference[];
}

export interface AssistantAnswer {
  answer: string;
  evidence: EvidenceQuote[];
  limitations: string[];
  confidence: "evidence_grounded" | "insufficient_evidence";
}

export interface AssistantResponse {
  answer: AssistantAnswer;
  source_documents: SourceReference[];
}

export interface SearchRequest {
  query: string;
  top_k?: number;
  document_ids?: string[];
}

export interface AnalysisRequest {
  top_k?: number;
  document_ids?: string[];
}

export interface AssistantRequest extends AnalysisRequest {
  question: string;
}
