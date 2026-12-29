import { useState } from "react";
import { Clipboard, Download, FileText, Sparkles } from "lucide-react";
import toast from "react-hot-toast";
import { generateDocumentation } from "../api/analysis";
import { getErrorMessage } from "../api/client";
import { ErrorState, EvidenceList, LoadingState, PageHeader, Panel, SourceList, StatusBadge } from "../components/ui";
import type { DocumentationPackage } from "../types/api";

function downloadJson(value: DocumentationPackage) {
  const blob = new Blob([JSON.stringify(value, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "projectpulse-documentation.json";
  anchor.click();
  URL.revokeObjectURL(url);
}

export function DocumentationPage() {
  const [data, setData] = useState<DocumentationPackage | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function generate() {
    setLoading(true);
    setError("");
    try {
      const response = await generateDocumentation();
      setData(response.documentation);
      if (response.documentation.status === "partial") toast("Documentation contains partial results.");
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setLoading(false);
    }
  }

  async function copy() {
    if (!data) return;
    try {
      await navigator.clipboard.writeText(JSON.stringify(data, null, 2));
      toast.success("Documentation copied.");
    } catch {
      toast.error("Clipboard access is unavailable in this browser.");
    }
  }

  return <>
    <PageHeader eyebrow="GENERATED PROJECT ARTIFACTS" title="Documentation" description="Generate source-grounded user stories, a risk register, and action items from the indexed project corpus." action={<button className="button button-primary" onClick={generate} disabled={loading}><Sparkles size={15} />{loading ? "Generating…" : "Generate documentation"}</button>} />
    {error && <ErrorState message={error} />}
    {loading && <LoadingState label="Generating documentation from project evidence" />}
    {data && <>
      <div className="report-status-banner"><div><span>Generation status</span><StatusBadge value={data.status} /></div><div className="report-actions"><button className="button button-secondary" onClick={copy}><Clipboard size={15} /> Copy JSON</button><button className="button button-secondary" onClick={() => downloadJson(data)}><Download size={15} /> Download</button></div></div>
      <div className="metric-grid compact-metrics">
        <div className="metric-card"><p className="metric-label">User stories</p><div className="metric-value">{data.user_stories.length}</div><p className="metric-note">Generated from evidence</p></div>
        <div className="metric-card"><p className="metric-label">Risk register</p><div className="metric-value">{data.risk_register.length}</div><p className="metric-note">Returned by risk agent</p></div>
        <div className="metric-card"><p className="metric-label">Action items</p><div className="metric-value">{data.action_items.length}</div><p className="metric-note">Returned by action agent</p></div>
        <div className="metric-card"><p className="metric-label">Evidence sources</p><div className="metric-value">{data.source_documents.length}</div><p className="metric-note">References in this response</p></div>
      </div>
      <div className="analysis-stack">
        <Panel title="User stories" subtitle="Stories include acceptance criteria and verifiable source quotes.">
          {data.user_stories.length ? <div className="story-grid">{data.user_stories.map((story) => <article className="story-card" key={story.story_id}>
            <div className="story-label">{story.story_id}</div><h3>{story.title}</h3>
            <p><b>As a</b> {story.as_a}, <b>I want</b> {story.i_want}, <b>so that</b> {story.so_that}.</p>
            <h4>Acceptance criteria</h4><ul className="bullet-list">{story.acceptance_criteria.map((criterion, index) => <li key={`${story.story_id}-${index}`}>{criterion}</li>)}</ul>
            <EvidenceList evidence={story.evidence} />
          </article>)}</div> : <p className="panel-empty-copy">No user stories were returned. The backend does not fabricate stories when supporting evidence is unavailable.</p>}
        </Panel>
        <Panel title="Risk register" subtitle="Severity and score are calculated by the backend.">
          {data.risk_register.length ? <div className="table-scroll"><table><thead><tr><th>ID</th><th>Risk</th><th>Category</th><th>Score</th><th>Severity</th><th>Mitigation</th><th>Evidence</th></tr></thead><tbody>{data.risk_register.map((risk) => <tr key={risk.risk_id}><td>{risk.risk_id}</td><td className="strong-cell">{risk.description}</td><td>{risk.category}</td><td>{risk.risk_score ?? "—"}</td><td><StatusBadge value={risk.severity} /></td><td>{risk.proposed_mitigation}</td><td><EvidenceList evidence={risk.evidence} /></td></tr>)}</tbody></table></div> : <p className="panel-empty-copy">No risks were returned.</p>}
        </Panel>
        <Panel title="Action items" subtitle="Owners and deadlines are included only when stated in the source.">
          {data.action_items.length ? <div className="table-scroll"><table><thead><tr><th>Action</th><th>Status</th><th>Owner</th><th>Deadline</th><th>Evidence</th></tr></thead><tbody>{data.action_items.map((item, index) => <tr key={`${item.description}-${index}`}><td className="strong-cell">{item.description}</td><td><StatusBadge value={item.status} /></td><td>{item.owner ?? "Not stated"}</td><td>{item.deadline ?? "Not stated"}</td><td><EvidenceList evidence={item.evidence} /></td></tr>)}</tbody></table></div> : <p className="panel-empty-copy">No action items were returned.</p>}
        </Panel>
        <Panel title="Missing information"><div className="compact-list">{data.missing_information.length ? data.missing_information.map((item, index) => <div className="compact-item" key={`${item.topic}-${index}`}><StatusBadge value={item.topic} /><p>{item.description}</p></div>) : <p className="panel-empty-copy">No missing-information notes were returned.</p>}</div></Panel>
        <Panel title="Source documents"><SourceList sources={data.source_documents} /></Panel>
      </div>
    </>}
    {!data && !loading && !error && <Panel title="Ready when you are" subtitle="Nothing is generated until you explicitly request it."><div className="documentation-empty"><div className="empty-icon"><FileText size={20} /></div><div><strong>Generate from your evidence</strong><p>The backend runs the existing scope, risk, and action agents. User stories are created only when the evidence supports them.</p></div><button className="button button-primary" onClick={generate}><Sparkles size={15} /> Generate now</button></div></Panel>}
  </>;
}
