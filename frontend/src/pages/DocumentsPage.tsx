import { useRef, useState, type ChangeEvent, type DragEvent, type FormEvent } from "react";
import { CheckCircle2, FileText, Search, Upload, UploadCloud, X } from "lucide-react";
import toast from "react-hot-toast";
import { searchDocuments, uploadDocuments } from "../api/documents";
import { getErrorMessage } from "../api/client";
import { useAppContext } from "../context/AppContext";
import type { RetrievedChunk } from "../types/api";
import { EmptyState, ErrorState, PageHeader, Panel, StatusBadge } from "../components/ui";

const MAX_FILE_BYTES = 20 * 1024 * 1024;
const ACCEPTED_EXTENSIONS = [".pdf", ".docx", ".csv", ".txt"];

function validateFiles(files: File[]): string | null {
  const unsupported = files.find((file) => !ACCEPTED_EXTENSIONS.some((extension) => file.name.toLowerCase().endsWith(extension)));
  if (unsupported) return `${unsupported.name} is not supported. Choose PDF, DOCX, CSV, or TXT files.`;
  const oversized = files.find((file) => file.size > MAX_FILE_BYTES);
  if (oversized) return `${oversized.name} exceeds the 20 MB default upload limit.`;
  if (!files.length) return "Choose at least one file.";
  return null;
}

export function DocumentsPage() {
  const { documents, addDocuments } = useAppContext();
  const fileInput = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [uploadError, setUploadError] = useState("");
  const [query, setQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState("");
  const [results, setResults] = useState<RetrievedChunk[] | null>(null);

  async function handleUpload(files: File[]) {
    const invalid = validateFiles(files);
    if (invalid) {
      setUploadError(invalid);
      toast.error(invalid);
      return;
    }
    setUploadError("");
    setUploading(true);
    setProgress(0);
    try {
      const response = await uploadDocuments(files, setProgress);
      addDocuments(response.results);
      const succeeded = response.results.filter((item) => item.status === "indexed").length;
      const failed = response.results.length - succeeded;
      if (succeeded) toast.success(`${succeeded} ${succeeded === 1 ? "document" : "documents"} indexed.`);
      if (failed) toast.error(`${failed} file${failed === 1 ? "" : "s"} could not be indexed.`);
      if (!succeeded && failed) setUploadError(response.results.map((item) => item.error).filter(Boolean).join(" "));
    } catch (error) {
      const message = getErrorMessage(error);
      setUploadError(message);
      toast.error(message);
    } finally {
      setUploading(false);
    }
  }

  function onInputChange(event: ChangeEvent<HTMLInputElement>) {
    if (event.target.files) void handleUpload(Array.from(event.target.files));
    event.target.value = "";
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    void handleUpload(Array.from(event.dataTransfer.files));
  }

  async function runSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!query.trim()) return;
    setSearching(true);
    setSearchError("");
    try {
      const response = await searchDocuments({ query: query.trim(), top_k: 8 });
      setResults(response.results);
    } catch (error) {
      setSearchError(getErrorMessage(error));
      setResults(null);
    } finally {
      setSearching(false);
    }
  }

  return (
    <>
      <PageHeader eyebrow="KNOWLEDGE BASE" title="Documents" description="Upload project artifacts, index their contents, and search the evidence behind every insight." />
      <div className="documents-layout">
        <div className="documents-main">
          <Panel title="Add documents" subtitle="Files are processed locally and indexed for semantic retrieval.">
            <div
              className={`dropzone ${dragging ? "drag-active" : ""} ${uploading ? "is-uploading" : ""}`}
              onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={onDrop}
            >
              <div className="drop-icon"><UploadCloud size={24} /></div>
              <h3>{uploading ? "Indexing your files…" : "Drop files to upload"}</h3>
              <p>or browse from your computer</p>
              <button className="button button-primary" onClick={() => fileInput.current?.click()} disabled={uploading}><Upload size={15} /> Browse files</button>
              <input ref={fileInput} type="file" accept=".pdf,.docx,.csv,.txt" multiple hidden onChange={onInputChange} />
              <div className="file-rules"><span>PDF</span><span>DOCX</span><span>CSV</span><span>TXT</span><i />Up to 20 MB per file</div>
              {uploading && <div className="upload-progress"><div style={{ width: `${progress}%` }} /><span>{progress}%</span></div>}
            </div>
            {uploadError && <div className="upload-feedback"><ErrorState message={uploadError} /><button className="icon-button" aria-label="Dismiss error" onClick={() => setUploadError("")}><X size={15} /></button></div>}
          </Panel>

          <Panel title="Search indexed evidence" subtitle="Search returns relevant document chunks with source metadata.">
            <form className="search-form" onSubmit={runSearch}>
              <Search size={17} />
              <input aria-label="Search indexed documents" placeholder="Ask a question or search project terms…" value={query} onChange={(event) => setQuery(event.target.value)} />
              <button className="button button-primary" type="submit" disabled={searching || !query.trim()}>{searching ? "Searching…" : "Search"}</button>
            </form>
            {searchError && <ErrorState message={searchError} />}
            {results && (results.length ? <div className="search-results">
              <div className="results-count">{results.length} relevant chunk{results.length === 1 ? "" : "s"} returned</div>
              {results.map((chunk) => (
                <article className="result-card" key={chunk.chunk_id}>
                  <div className="result-head"><div className="result-file"><FileText size={15} /><strong>{chunk.filename}</strong><span>Chunk {chunk.chunk_index + 1}</span></div><small>Distance {chunk.distance.toFixed(3)}</small></div>
                  <p>{chunk.text}</p>
                  <div className="result-meta"><span>ID {chunk.document_id}</span><span>{new Date(chunk.uploaded_at).toLocaleDateString()}</span></div>
                </article>
              ))}
            </div> : <EmptyState title="No matching evidence" description="Try a different query, or upload documents that contain the project information you need." />)}
          </Panel>
        </div>
        <aside className="documents-aside">
          <Panel title="Session uploads" subtitle="This API does not currently expose a persistent document-list endpoint.">
            {documents.length ? <div className="document-list">{documents.map((doc, index) => (
              <div className="document-row" key={`${doc.document_id ?? doc.filename}-${index}`}>
                <span className={`file-icon ${doc.status}`}><FileText size={16} /></span>
                <div className="document-info"><strong title={doc.filename}>{doc.filename}</strong><small>{doc.document_id ? `ID ${doc.document_id}` : doc.error ?? "Indexing failed"}</small>{doc.status === "indexed" && <small>{doc.chunks_indexed} chunk{doc.chunks_indexed === 1 ? "" : "s"} · {new Date(doc.uploadedAt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</small>}</div>
                <StatusBadge value={doc.status} />
              </div>
            ))}</div> : <EmptyState title="No uploads yet" description="Indexed documents from the current browser session will appear here." /> }
            <div className="catalog-note"><CheckCircle2 size={15} /><span>Indexed content remains in local Chroma. Original upload files are not retained by the backend.</span></div>
          </Panel>
          <Panel title="Supported formats" subtitle="Text extraction is provided by the existing ingestion pipeline.">
            <div className="format-grid">{["PDF", "DOCX", "CSV", "TXT"].map((format) => <div key={format}><span className="format-icon"><FileText size={16} /></span><strong>{format}</strong></div>)}</div>
            <p className="muted small-copy">Scanned PDFs require OCR, which is not included. Upload limit is configurable in the backend; the interface uses the documented 20 MB default.</p>
          </Panel>
        </aside>
      </div>
    </>
  );
}
