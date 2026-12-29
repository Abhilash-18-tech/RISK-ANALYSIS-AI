import { useState } from "react";
import { ArrowRight, Play, RotateCw, ShieldAlert, Sparkles } from "lucide-react";
import toast from "react-hot-toast";
import {
  analyzeActions,
  analyzeBlockers,
  analyzeProject,
  analyzeRisks,
  analyzeScope,
} from "../api/analysis";
import { getErrorMessage } from "../api/client";
import { useAppContext } from "../context/AppContext";
import type {
  ActionsResponse,
  BlockersResponse,
  ProjectIntelligenceReport,
  RiskResponse,
  ScopeResponse,
} from "../types/api";
import { EmptyState, ErrorState, EvidenceList, LoadingState, PageHeader, Panel, SourceList, StatusBadge } from "../components/ui";

type AnalysisAction = "scope" | "risks" | "blockers" | "actions" | "project";

function FactList({ title, values }: { title: string; values: { statement: string; evidence: { source_id: string; quote: string }[] }[] }) {
  return (
    <div className="fact-group">
      <h3>{title} <span>{values.length}</span></h3>
      {values.length ? values.map((value, index) => <div className="fact-item" key={`${value.statement}-${index}`}><p>{value.statement}</p><EvidenceList evidence={value.evidence} /></div>) : <p className="muted small-copy">No {title.toLowerCase()} returned.</p>}
    </div>
  );
}

function ScopeContent({ analysis }: { analysis: ScopeResponse["analysis"] }) {
  return (
    <div className="analysis-stack">
      {analysis.project_name && <div className="project-name-card"><span>PROJECT NAME</span><strong>{analysis.project_name.statement}</strong><EvidenceList evidence={analysis.project_name.evidence} /></div>}
      <div className="two-column-data">
        <FactList title="Goals" values={analysis.goals} />
        <FactList title="Objectives" values={analysis.objectives} />
      </div>
      <Panel title="Deliverables" subtitle="Status values are included only when present in the evidence.">
        {analysis.deliverables.length ? <div className="table-scroll"><table><thead><tr><th>Deliverable</th><th>Description</th><th>Status</th><th>Evidence</th></tr></thead><tbody>
          {analysis.deliverables.map((item, index) => <tr key={`${item.name}-${index}`}><td className="strong-cell">{item.name}</td><td>{item.description ?? "Not stated"}</td><td>{item.status ? <StatusBadge value={item.status} /> : "Not stated"}</td><td><EvidenceList evidence={item.evidence} /></td></tr>)}
        </tbody></table></div> : <p className="panel-empty-copy">No deliverables were returned.</p>}
      </Panel>
      <div className="two-column-data">
        <Panel title="Milestones" subtitle="Target dates are source-derived.">{analysis.milestones.length ? <div className="compact-list">{analysis.milestones.map((item, index) => <div className="compact-item" key={`${item.name}-${index}`}><div><strong>{item.name}</strong><small>{item.target_date ?? "Target date not stated"}{item.status ? ` · ${item.status}` : ""}</small></div><EvidenceList evidence={item.evidence} /></div>)}</div> : <p className="panel-empty-copy">No milestones were returned.</p>}</Panel>
        <Panel title="Responsibilities" subtitle="Owners are shown only if explicitly named.">{analysis.responsibilities.length ? <div className="compact-list">{analysis.responsibilities.map((item, index) => <div className="compact-item" key={`${item.role_or_team}-${index}`}><div><strong>{item.role_or_team}</strong><small>{item.responsibility} · {item.owner ?? "Owner not stated"}</small></div><EvidenceList evidence={item.evidence} /></div>)}</div> : <p className="panel-empty-copy">No responsibilities were returned.</p>}</Panel>
      </div>
      <Panel title="Deadlines"><div className="compact-list">{analysis.deadlines.length ? analysis.deadlines.map((item, index) => <div className="compact-item" key={`${item.item}-${index}`}><div><strong>{item.item}</strong><small>{item.date}</small></div><EvidenceList evidence={item.evidence} /></div>) : <p className="panel-empty-copy">No deadlines were returned.</p>}</div></Panel>
      <div className="two-column-data">
        <Panel title="Missing information" subtitle="Gaps apply to retrieved evidence, not necessarily the full project.">{analysis.missing_information.length ? <ul className="bullet-list">{analysis.missing_information.map((item, index) => <li key={`${item.topic}-${index}`}><StatusBadge value={item.topic} />{item.description}</li>)}</ul> : <p className="panel-empty-copy">No gaps were returned.</p>}</Panel>
        <Panel title="Conflicts" subtitle="Conflicting source statements need review.">{analysis.conflicts.length ? <div className="compact-list">{analysis.conflicts.map((item, index) => <div className="fact-item" key={`${item.subject}-${index}`}><strong>{item.subject}</strong><p>{item.description}</p><EvidenceList evidence={item.evidence} /></div>)}</div> : <p className="panel-empty-copy">No conflicts were returned.</p>}</Panel>
      </div>
    </div>
  );
}

function RiskTable({ risks }: { risks: RiskResponse["analysis"]["risks"] }) {
  if (!risks.length) return <p className="panel-empty-copy">No risks were returned by the analysis.</p>;
  return <div className="risk-cards">{risks.map((risk) => <article className="risk-card" key={risk.risk_id}>
    <div className="risk-card-heading"><div><span className="risk-id">{risk.risk_id}</span><StatusBadge value={risk.severity} /></div><span className="risk-score">{risk.risk_score ?? "—"}<small>score</small></span></div>
    <h3>{risk.description}</h3>
    <p>{risk.explanation}</p>
    <div className="risk-facts"><span>{risk.category}</span><span>Probability: {risk.probability}</span><span>Impact: {risk.impact}</span><span>{risk.basis.replaceAll("_", " ")}</span></div>
    <div className="risk-remedy"><strong>Proposed mitigation</strong><p>{risk.proposed_mitigation}</p></div>
    <p className="risk-implication">{risk.delivery_implications}</p>
    <EvidenceList evidence={risk.evidence} />
  </article>)}</div>;
}

function WorkItems({ blockers, actions }: { blockers: BlockersResponse["analysis"]["blockers"]; actions: BlockersResponse["analysis"]["action_items"] }) {
  return <div className="analysis-stack">
    <Panel title="Blockers and decisions" subtitle="Items, owners, and dates are taken from evidence.">
      {blockers.length ? <div className="table-scroll"><table><thead><tr><th>Type</th><th>Description</th><th>Status</th><th>Owner</th><th>Deadline</th><th>Evidence</th></tr></thead><tbody>
        {blockers.map((item, index) => <tr key={`${item.kind}-${index}`}><td><StatusBadge value={item.kind} /></td><td className="strong-cell">{item.description}</td><td><StatusBadge value={item.status} /></td><td>{item.owner ?? "Not stated"}</td><td>{item.deadline ?? "Not stated"}</td><td><EvidenceList evidence={item.evidence} /></td></tr>)}
      </tbody></table></div> : <p className="panel-empty-copy">No blockers, unresolved issues, or pending decisions were returned.</p>}
    </Panel>
    <Panel title="Action items" subtitle="Open work identified in the project evidence.">
      {actions.length ? <div className="compact-list">{actions.map((item, index) => <div className="compact-item" key={`${item.description}-${index}`}><div><strong>{item.description}</strong><small>{item.owner ?? "Owner not stated"} · {item.deadline ?? "Deadline not stated"}</small></div><StatusBadge value={item.status} /><EvidenceList evidence={item.evidence} /></div>)}</div> : <p className="panel-empty-copy">No action items were returned.</p>}
    </Panel>
  </div>;
}

function CombinedReport({ report }: { report: ProjectIntelligenceReport }) {
  return <div className="analysis-stack">
    <div className="report-status-banner"><div><span>Combined analysis status</span><StatusBadge value={report.status} /></div><p>Successful agent outputs remain available even if another agent failed.</p></div>
    <Panel title="Agent execution" subtitle="Status and failures returned by the backend orchestrator.">
      <div className="agent-grid">{Object.entries(report.agents).map(([name, agent]) => <div className="agent-status-card" key={name}><div><Sparkles size={16} /><strong>{name.replaceAll("_", " ")}</strong></div><StatusBadge value={agent.status} />{agent.error && <p>{agent.error}</p>}</div>)}</div>
    </Panel>
    {report.scope && <Panel title="Scope summary"><ScopeContent analysis={report.scope} /></Panel>}
    {report.risks && <Panel title="Risk analysis"><RiskTable risks={report.risks.risks} /></Panel>}
    {report.blockers_and_actions && <Panel title="Blockers and actions"><WorkItems blockers={report.blockers_and_actions.blockers} actions={report.blockers_and_actions.action_items} /></Panel>}
    <Panel title="Source documents"><SourceList sources={report.source_documents} /></Panel>
  </div>;
}

export function IntelligencePage() {
  const { projectReport, setProjectReport } = useAppContext();
  const [scope, setScope] = useState<ScopeResponse | null>(null);
  const [risks, setRisks] = useState<RiskResponse | null>(null);
  const [blockers, setBlockers] = useState<BlockersResponse | null>(null);
  const [actions, setActions] = useState<ActionsResponse | null>(null);
  const [active, setActive] = useState<AnalysisAction>("project");
  const [loading, setLoading] = useState<AnalysisAction | null>(null);
  const [error, setError] = useState("");

  async function run(type: AnalysisAction) {
    setActive(type);
    setLoading(type);
    setError("");
    try {
      if (type === "scope") setScope(await analyzeScope());
      else if (type === "risks") setRisks(await analyzeRisks());
      else if (type === "blockers") setBlockers(await analyzeBlockers());
      else if (type === "actions") setActions(await analyzeActions());
      else {
        const report = await analyzeProject();
        setProjectReport(report);
        if (report.status === "failed") toast.error("All analysis agents failed; review the reported details.");
      }
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setLoading(null);
    }
  }

  const selectedData = active === "scope" ? scope : active === "risks" ? risks : active === "blockers" ? blockers : active === "actions" ? actions : projectReport;

  return <>
    <PageHeader eyebrow="EVIDENCE-BASED ANALYSIS" title="Project intelligence" description="Run focused agents or a combined analysis to extract project facts, risks, blockers, and next actions." action={<button className="button button-secondary" onClick={() => run(active)} disabled={loading !== null}><RotateCw size={15} /> Refresh view</button>} />
    <div className="analysis-toolbar" role="tablist" aria-label="Analysis types">
      {([
        ["project", "Combined analysis"],
        ["scope", "Scope"],
        ["risks", "Risks"],
        ["blockers", "Blockers"],
        ["actions", "Actions"],
      ] as const).map(([value, label]) => <button key={value} role="tab" aria-selected={active === value} className={active === value ? "active" : ""} disabled={loading !== null} onClick={() => run(value)}><span>{label}</span>{value === "project" && projectReport && <StatusBadge value={projectReport.status} />}</button>)}
      <span className="toolbar-spacer" />
      <button className="button button-primary" onClick={() => run("project")} disabled={loading !== null}><Play size={14} /> Run combined</button>
    </div>
    {error && <ErrorState message={error} />}
    {loading && <LoadingState label={`Running ${loading === "project" ? "combined analysis" : `${loading} analysis`}`} />}
    {!loading && selectedData ? (
      active === "project" && projectReport ? <CombinedReport report={projectReport} />
        : active === "scope" && scope ? <ScopeContent analysis={scope.analysis} />
        : active === "risks" && risks ? <div className="analysis-stack"><Panel title="Risk register" subtitle={risks.analysis.scoring_method}><RiskTable risks={risks.analysis.risks} /><p className="muted small-copy">{risks.analysis.forecast_notice}</p></Panel><Panel title="Missing information">{risks.analysis.missing_information.length ? <ul className="bullet-list">{risks.analysis.missing_information.map((item, index) => <li key={`${item.topic}-${index}`}><StatusBadge value={item.topic} />{item.description}</li>)}</ul> : <p className="panel-empty-copy">No gaps were returned.</p>}</Panel>{<Panel title="Source documents"><SourceList sources={risks.source_documents} /></Panel>}</div>
        : active === "blockers" && blockers ? <WorkItems blockers={blockers.analysis.blockers} actions={blockers.analysis.action_items} />
        : active === "actions" && actions ? <div className="analysis-stack"><Panel title="Action items">{actions.action_items.length ? <div className="compact-list">{actions.action_items.map((item, index) => <div className="compact-item" key={`${item.description}-${index}`}><div><strong>{item.description}</strong><small>{item.owner ?? "Owner not stated"} · {item.deadline ?? "Deadline not stated"}</small></div><StatusBadge value={item.status} /><EvidenceList evidence={item.evidence} /></div>)}</div> : <p className="panel-empty-copy">No actions were returned.</p>}</Panel><Panel title="Source documents"><SourceList sources={actions.source_documents} /></Panel></div>
        : <EmptyState title="No analysis to show" description="Run an analysis to view evidence-grounded results here." action={<button className="button button-primary" onClick={() => run(active)}><Sparkles size={15} /> Run {active === "project" ? "combined analysis" : active}</button>} />
    ) : !loading && <EmptyState title="Project evidence is required" description="Upload supported documents first. Analysis endpoints return 404 when no relevant indexed evidence is available." action={<a className="button button-primary" href="/documents"><ShieldAlert size={15} /> Go to documents <ArrowRight size={14} /></a>} />}
  </>;
}
