import { useEffect, useState } from "react";
import { CheckCircle2, ExternalLink, Moon, RefreshCw, Sun } from "lucide-react";
import { apiBaseUrl, apiClient } from "../api/client";
import { useAppContext } from "../context/AppContext";
import { ErrorState, PageHeader, Panel } from "../components/ui";

type ConnectionState = "checking" | "connected" | "unavailable";

export function SettingsPage() {
  const { theme, setTheme } = useAppContext();
  const [connection, setConnection] = useState<ConnectionState>("checking");
  const [error, setError] = useState("");

  async function checkBackend() {
    setConnection("checking");
    setError("");
    try {
      await apiClient.get("/health");
      setConnection("connected");
    } catch {
      setConnection("unavailable");
      setError("Backend health check failed. Confirm the API process, API URL, and CORS configuration.");
    }
  }

  useEffect(() => { void checkBackend(); }, []);

  return <>
    <PageHeader eyebrow="PREFERENCES" title="Settings" description="Manage local appearance and inspect the backend connection used by this workspace." />
    {error && <ErrorState message={error} />}
    <div className="settings-grid">
      <Panel title="Appearance" subtitle="Stored for this browser session.">
        <div className="setting-row"><div className="setting-icon">{theme === "dark" ? <Moon size={17} /> : <Sun size={17} />}</div><div className="setting-copy"><strong>Theme</strong><small>Choose the preferred dashboard appearance.</small></div><div className="theme-options"><button className={theme === "dark" ? "selected" : ""} onClick={() => setTheme("dark")}><Moon size={14} /> Dark</button><button className={theme === "light" ? "selected" : ""} onClick={() => setTheme("light")}><Sun size={14} /> Light</button></div></div>
      </Panel>
      <Panel title="Backend connection" subtitle="Configuration is read from the frontend environment at build time.">
        <div className="setting-row"><div className={`setting-icon connection-icon ${connection}`}><span className="connection-dot" /></div><div className="setting-copy"><strong>API health</strong><small>{connection === "connected" ? "GET /health returned successfully." : connection === "checking" ? "Checking the configured backend." : "Backend could not be reached."}</small></div><button className="button button-secondary" onClick={() => void checkBackend()} disabled={connection === "checking"}><RefreshCw size={14} /> Check</button></div>
        <div className="config-value"><span>Base URL</span><code>{apiBaseUrl}</code></div>
        <div className="config-value"><span>Health route</span><code>{apiBaseUrl}/health</code></div>
      </Panel>
      <Panel title="Application" subtitle="ProjectPulse AI frontend and existing API.">
        <div className="info-list">
          <div><span>Frontend</span><strong>ProjectPulse AI · 1.0.0</strong></div>
          <div><span>Backend API</span><strong>AI Project Intelligence & Risk Advisor · 0.1.0</strong></div>
          <div><span>Data storage</span><strong>Local ChromaDB</strong></div>
          <div><span>Authentication</span><strong>Not configured</strong></div>
        </div>
        <a className="docs-link" href={`${apiBaseUrl}/docs`} target="_blank" rel="noreferrer">Open FastAPI docs <ExternalLink size={14} /></a>
        <div className="catalog-note"><CheckCircle2 size={15} /><span>API credentials are not exposed in frontend settings. Gemini configuration remains backend-only.</span></div>
      </Panel>
    </div>
  </>;
}
