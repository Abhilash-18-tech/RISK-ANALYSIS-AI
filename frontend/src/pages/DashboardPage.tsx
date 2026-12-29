import { useState } from "react";
import { ArrowDownRight, ArrowRight, ArrowUpRight, CircleHelp, FileStack, Gauge, ShieldAlert, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { analyzeProject } from "../api/analysis";
import { getErrorMessage } from "../api/client";
import { useAppContext } from "../context/AppContext";
import { ErrorState, LoadingState, PageHeader, Panel, SourceList, StatusBadge } from "../components/ui";

const riskColors: Record<string, string> = {
  high: "#f07178",
  medium: "#e9b86c",
  low: "#55c7a6",
  unknown: "#89909f",
};

function MetricCard({
  label,
  value,
  note,
  icon: Icon,
  tone,
}: {
  label: string;
  value: string | number;
  note: string;
  icon: typeof Gauge;
  tone: string;
}) {
  return (
    <article className="metric-card">
      <div className={`metric-icon ${tone}`}><Icon size={18} /></div>
      <p className="metric-label">{label}</p>
      <div className="metric-value">{value}</div>
      <p className="metric-note">{note}</p>
    </article>
  );
}

export function DashboardPage() {
  const { documents, projectReport, setProjectReport, healthReport } = useAppContext();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const risks = projectReport?.risks?.risks ?? [];
  const blockers = projectReport?.blockers_and_actions?.blockers ?? [];
  const actions = projectReport?.blockers_and_actions?.action_items ?? [];
  const activeBlockers = blockers.filter((item) => item.status !== "completed");
  const pendingActions = actions.filter((item) => !["completed"].includes(item.status));
  const riskDistribution = ["high", "medium", "low", "unknown"]
    .map((severity) => ({
      name: severity,
      value: risks.filter((risk) => risk.severity === severity).length,
    }))
    .filter((entry) => entry.value > 0);

  async function refreshAnalysis() {
    setError("");
    setLoading(true);
    try {
      setProjectReport(await analyzeProject());
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="PROJECT OVERVIEW"
        title="Project pulse"
        description="A grounded view of the latest intelligence available from your project documents."
        action={<button className="button button-primary" onClick={refreshAnalysis} disabled={loading}><Sparkles size={16} />{loading ? "Analyzing…" : "Run project analysis"}</button>}
      />
      {error && <ErrorState message={error} />}
      <section className="welcome-banner">
        <div className="welcome-copy">
          <div className="welcome-kicker"><span className="live-dot" /> PROJECT INTELLIGENCE</div>
          <h2>Make the next decision with <span>better context.</span></h2>
          <p>ProjectPulse turns your uploaded documents into cited scope, delivery risks, blockers, and action items.</p>
          <Link className="text-link" to="/documents">Add project documents <ArrowRight size={15} /></Link>
        </div>
        <div className="welcome-art" aria-hidden="true">
          <div className="pulse-ring ring-one" /><div className="pulse-ring ring-two" />
          <div className="pulse-core"><Sparkles size={25} /></div>
          <span className="art-chip chip-one">Evidence grounded</span>
          <span className="art-chip chip-two">Local RAG</span>
        </div>
      </section>

      <div className="section-title-row">
        <div><h2>At a glance</h2><p>Only values returned by the backend are shown.</p></div>
        <span className="quiet-label">{projectReport ? `Analysis ${projectReport.status}` : "No analysis yet"}</span>
      </div>
      <div className="metric-grid">
        <MetricCard label="Overall health" value={healthReport ? `${healthReport.overall_score}` : "—"} note={healthReport ? healthReport.overall_status.replaceAll("_", " ") : "Run health analysis to calculate"} icon={Gauge} tone="violet" />
        <MetricCard label="Scope clarity" value={healthReport ? `${healthReport.scope_clarity.score}` : "—"} note={healthReport?.scope_clarity.status.replaceAll("_", " ") ?? "No health report available"} icon={CircleHelp} tone="blue" />
        <MetricCard label="Timeline risk" value={healthReport ? `${healthReport.timeline_risk.score}` : "—"} note={healthReport?.timeline_risk.status.replaceAll("_", " ") ?? "No health report available"} icon={ArrowUpRight} tone="amber" />
        <MetricCard label="Open blockers" value={projectReport?.blockers_and_actions ? activeBlockers.length : "—"} note={projectReport?.blockers_and_actions ? `${pendingActions.length} unfinished actions` : "Run project analysis to identify"} icon={ShieldAlert} tone="rose" />
      </div>

      <div className="dashboard-grid">
        <Panel title="Risk distribution" subtitle="Severity assigned by the backend from probability and impact." className="chart-panel">
          {projectReport?.risks ? risks.length ? (
            <div className="chart-layout">
              <div className="chart-wrap">
                <ResponsiveContainer width="100%" height={206}>
                  <PieChart>
                    <Pie data={riskDistribution} dataKey="value" nameKey="name" innerRadius={58} outerRadius={82} paddingAngle={4} stroke="none">
                      {riskDistribution.map((item) => <Cell key={item.name} fill={riskColors[item.name]} />)}
                    </Pie>
                    <Tooltip contentStyle={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 10, color: "var(--text)" }} />
                  </PieChart>
                </ResponsiveContainer>
                <div className="chart-center"><strong>{risks.length}</strong><span>risks</span></div>
              </div>
              <div className="chart-legend">
                {riskDistribution.map((item) => <div key={item.name}><i style={{ backgroundColor: riskColors[item.name] }} /><span>{item.name}</span><b>{item.value}</b></div>)}
              </div>
            </div>
          ) : <p className="panel-empty-copy">The latest analysis returned no risks.</p> : <div className="chart-empty"><div className="empty-chart-icon"><ShieldAlert size={20} /></div><p>Risk insights will appear after a project analysis.</p><button className="button button-quiet" onClick={refreshAnalysis} disabled={loading}>{loading ? "Analyzing…" : "Analyze project"} <ArrowRight size={15} /></button></div>}
        </Panel>

        <Panel title="Latest analysis" subtitle="Most recent combined agent run." action={projectReport && <StatusBadge value={projectReport.status} />}>
          {projectReport ? (
            <>
              <div className="agent-list">
                {Object.entries(projectReport.agents).map(([name, agent]) => (
                  <div className="agent-row" key={name}>
                    <span className={`agent-icon ${agent.status}`}><Sparkles size={15} /></span>
                    <div className="agent-copy"><strong>{name.replaceAll("_", " ")}</strong>{agent.error && <small>{agent.error}</small>}</div>
                    <StatusBadge value={agent.status} />
                  </div>
                ))}
              </div>
              <div className="source-summary"><span>{projectReport.source_documents.length} source chunk references</span><Link to="/intelligence">View results <ArrowRight size={14} /></Link></div>
            </>
          ) : <div className="mini-empty"><Sparkles size={18} /><p>No project analysis has been run in this session.</p><button className="text-link" onClick={refreshAnalysis}>Run analysis <ArrowRight size={14} /></button></div>}
        </Panel>

        <Panel title="Documents in this session" subtitle="Uploads are tracked for this browser session; the API does not expose a document catalog." action={<Link className="panel-action" to="/documents">Manage <ArrowRight size={14} /></Link>}>
          {documents.length ? <div className="document-mini-list">{documents.slice(0, 4).map((doc, index) => (
            <div className="document-mini-row" key={`${doc.document_id ?? doc.filename}-${index}`}>
              <span className={`file-icon ${doc.status}`}><FileStack size={16} /></span>
              <div><strong>{doc.filename}</strong><small>{doc.status === "indexed" ? `${doc.chunks_indexed} chunks indexed` : doc.error}</small></div>
              <StatusBadge value={doc.status} />
            </div>
          ))}</div> : <div className="mini-empty"><FileStack size={18} /><p>No upload records in this session.</p><Link className="text-link" to="/documents">Upload documents <ArrowRight size={14} /></Link></div>}
        </Panel>

        <Panel title="Action items" subtitle="Open items identified from indexed project evidence." action={<Link className="panel-action" to="/intelligence">See all <ArrowRight size={14} /></Link>}>
          {projectReport?.blockers_and_actions ? pendingActions.length ? <div className="task-list">{pendingActions.slice(0, 4).map((item, index) => (
            <div className="task-row" key={`${item.description}-${index}`}><span className="task-check" /><div><strong>{item.description}</strong><small>{item.owner ?? "Owner not stated"}{item.deadline ? ` · ${item.deadline}` : ""}</small></div><StatusBadge value={item.status} /></div>
          ))}</div> : <p className="panel-empty-copy">No pending actions were returned.</p> : <div className="mini-empty"><ArrowDownRight size={18} /><p>Run project analysis to surface documented actions.</p><Link className="text-link" to="/intelligence">Open intelligence <ArrowRight size={14} /></Link></div>}
        </Panel>
      </div>

      {projectReport?.source_documents.length ? <Panel title="Evidence sources" subtitle="References returned with the latest combined analysis."><SourceList sources={projectReport.source_documents} /></Panel> : null}
      <div className="dashboard-footnote"><CircleHelp size={14} /><span>Health scores are heuristic measures from the backend, not calibrated predictions.</span></div>
      {loading && <LoadingState label="Running the scope, risk, and blocker agents" />}
    </>
  );
}
