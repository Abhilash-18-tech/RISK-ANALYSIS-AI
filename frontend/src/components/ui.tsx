import type { ReactNode } from "react";
import { AlertCircle, CheckCircle2, LoaderCircle, Sparkles } from "lucide-react";

export function PageHeader({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <header className="page-header">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p className="page-description">{description}</p>
      </div>
      {action && <div className="page-header-action">{action}</div>}
    </header>
  );
}

export function Panel({
  title,
  subtitle,
  action,
  children,
  className = "",
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      <div className="panel-heading">
        <div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="empty-state">
      <span className="empty-icon"><Sparkles size={18} /></span>
      <h3>{title}</h3>
      <p>{description}</p>
      {action}
    </div>
  );
}

export function LoadingState({ label = "Loading project data" }: { label?: string }) {
  return (
    <div className="inline-state" role="status">
      <LoaderCircle className="spin" size={17} /> {label}…
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="notice notice-error" role="alert">
      <AlertCircle size={17} />
      <span>{message}</span>
    </div>
  );
}

export function SuccessNotice({ message }: { message: string }) {
  return (
    <div className="notice notice-success" role="status">
      <CheckCircle2 size={17} />
      <span>{message}</span>
    </div>
  );
}

export function StatusBadge({ value }: { value: string }) {
  const normalized = value.toLowerCase().replace(/[\s-]+/g, "_");
  return <span className={`status-badge status-${normalized}`}>{value.replaceAll("_", " ")}</span>;
}

export function EvidenceList({ evidence }: { evidence: { source_id: string; quote: string }[] }) {
  if (!evidence.length) return <span className="muted">No evidence returned.</span>;
  return (
    <details className="evidence">
      <summary>View {evidence.length} source quote{evidence.length === 1 ? "" : "s"}</summary>
      <div className="evidence-list">
        {evidence.map((item, index) => (
          <blockquote key={`${item.source_id}-${index}`}>
            <p>“{item.quote}”</p>
            <small>Source {item.source_id}</small>
          </blockquote>
        ))}
      </div>
    </details>
  );
}

export function SourceList({
  sources,
}: {
  sources: { source_id: string; filename: string; document_id: string; chunk_index: number }[];
}) {
  if (!sources.length) return <p className="muted">No source documents were returned.</p>;
  return (
    <ul className="source-list">
      {sources.map((source) => (
        <li key={source.source_id}>
          <span className="source-dot" />
          <span>{source.filename}</span>
          <small>Chunk {source.chunk_index + 1}</small>
        </li>
      ))}
    </ul>
  );
}
