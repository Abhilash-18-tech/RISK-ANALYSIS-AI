import { useState, type CSSProperties } from "react";
import { Activity, RefreshCw, ShieldCheck } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getProjectHealth } from "../api/analysis";
import { getErrorMessage } from "../api/client";
import { useAppContext } from "../context/AppContext";
import { ErrorState, LoadingState, PageHeader, Panel, SourceList, StatusBadge } from "../components/ui";
import type { HealthDimension, ProjectHealthReport } from "../types/api";

function HealthDimensionCard({ dimension }: { dimension: HealthDimension }) {
  return <article className="dimension-card">
    <div className="dimension-heading"><div><span className="dimension-dot" /><h3>{dimension.name}</h3></div><StatusBadge value={dimension.status} /></div>
    <div className="dimension-score">{dimension.score}<span>/ 100</span></div>
    <div className="score-track"><span style={{ width: `${dimension.score}%` }} /></div>
    <p>{dimension.summary}</p>
    <h4>Contributing factors</h4>
    {dimension.contributing_factors.length ? <ul className="bullet-list">{dimension.contributing_factors.map((factor, index) => <li key={`${factor}-${index}`}>{factor}</li>)}</ul> : <p className="muted small-copy">No factors returned.</p>}
  </article>;
}

function HealthContent({ report }: { report: ProjectHealthReport }) {
  const dimensions = [report.scope_clarity, report.timeline_risk, report.blocker_health];
  const chartData = dimensions.map((dimension) => ({ name: dimension.name, score: dimension.score }));
  return <>
    <div className="health-overview">
      <div className="health-score-card">
        <div className={`health-gauge status-${report.overall_status}`} style={{ "--score": `${report.overall_score}%` } as CSSProperties}>
          <div className="health-gauge-inner"><span>OVERALL</span><strong>{report.overall_status === "unknown" ? "—" : report.overall_score}</strong><small>{report.overall_status.replaceAll("_", " ")}</small></div>
        </div>
        <div className="health-score-copy"><span className="eyebrow">BACKEND-CALCULATED</span><h2>Project health</h2><p>This score comes from the existing deterministic backend methodology. The frontend does not recalculate it.</p></div>
      </div>
      <Panel title="Dimension comparison" subtitle="Backend scores, on a 0–100 scale." className="health-chart-panel">
        <div className="health-chart">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={chartData} layout="vertical" margin={{ left: 10, right: 12 }}>
              <CartesianGrid stroke="var(--border)" horizontal={false} />
              <XAxis type="number" domain={[0, 100]} tick={{ fill: "var(--muted)", fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey="name" width={112} tick={{ fill: "var(--muted)", fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip cursor={{ fill: "var(--hover)" }} contentStyle={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 10, color: "var(--text)" }} />
              <Bar dataKey="score" fill="#9b8cff" radius={[0, 6, 6, 0]} barSize={14} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Panel>
    </div>
    <div className="dimension-grid">{dimensions.map((dimension) => <HealthDimensionCard key={dimension.name} dimension={dimension} />)}</div>
    <Panel title="Scoring methodology" subtitle="Transparent heuristic measure; not a calibrated prediction.">
      <div className="methodology-card"><ShieldCheck size={18} /><p>{report.methodology}</p></div>
    </Panel>
    <Panel title="Source documents" subtitle="Documents used for this health result."><SourceList sources={report.source_documents} /></Panel>
  </>;
}

export function HealthPage() {
  const { healthReport, setHealthReport } = useAppContext();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      setHealthReport(await getProjectHealth());
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setLoading(false);
    }
  }

  return <>
    <PageHeader eyebrow="PROJECT HEALTH" title="Health & delivery" description="Review the API's deterministic scope, timeline, and blocker measures with their contributing factors." action={<button className="button button-primary" onClick={refresh} disabled={loading}><RefreshCw size={15} />{loading ? "Calculating…" : "Run health analysis"}</button>} />
    <div className="heuristic-notice"><Activity size={17} /><span>Health dimensions are heuristics based on retrieved evidence. They are not calibrated forecasts.</span></div>
    {error && <ErrorState message={error} />}
    {loading && <LoadingState label="Running the backend health analysis" />}
    {healthReport && !loading && <HealthContent report={healthReport} />}
    {!healthReport && !loading && !error && <Panel title="No health report yet"><div className="empty-panel-action"><p>Run a health analysis to retrieve the current backend scores. This request runs the project agents and requires indexed evidence and Gemini configuration.</p><button className="button button-primary" onClick={refresh}><RefreshCw size={15} /> Calculate health</button></div></Panel>}
  </>;
}
