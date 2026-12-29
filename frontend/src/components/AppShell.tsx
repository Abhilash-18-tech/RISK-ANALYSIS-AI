import { useEffect, useState } from "react";
import {
  Activity,
  Bot,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  FileText,
  Gauge,
  LayoutDashboard,
  Menu,
  Moon,
  Settings,
  ShieldAlert,
  Sun,
  WandSparkles,
  X,
} from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { apiClient } from "../api/client";
import { useAppContext } from "../context/AppContext";

const navigation = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/documents", label: "Documents", icon: FileText },
  { to: "/intelligence", label: "Project intelligence", icon: ShieldAlert },
  { to: "/documentation", label: "Documentation", icon: WandSparkles },
  { to: "/health", label: "Project health", icon: Gauge },
  { to: "/assistant", label: "AI assistant", icon: Bot },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function AppShell() {
  const { theme, setTheme, projectReport } = useAppContext();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [backendStatus, setBackendStatus] = useState<"checking" | "online" | "offline">("checking");
  const projectName = projectReport?.scope?.project_name?.statement ?? "Project workspace";

  useEffect(() => {
    let active = true;
    apiClient.get<{ status: string }>("/health")
      .then(() => active && setBackendStatus("online"))
      .catch(() => active && setBackendStatus("offline"));
    return () => { active = false; };
  }, []);

  const closeMobile = () => setMobileOpen(false);

  return (
    <div className={`app-shell ${collapsed ? "sidebar-collapsed" : ""}`}>
      {mobileOpen && <button className="mobile-backdrop" aria-label="Close navigation" onClick={closeMobile} />}
      <aside className={`sidebar ${mobileOpen ? "mobile-open" : ""}`}>
        <div className="brand-row">
          <div className="brand-mark"><Activity size={19} strokeWidth={2.5} /></div>
          {!collapsed && <span className="brand-name">ProjectPulse <b>AI</b></span>}
          <button className="icon-button mobile-close" aria-label="Close menu" onClick={closeMobile}><X size={17} /></button>
        </div>

        <div className="workspace-switcher">
          <div className="workspace-avatar">P</div>
          {!collapsed && <div className="workspace-copy"><strong>Project workspace</strong><span>{projectName}</span></div>}
          {!collapsed && <ChevronDown size={15} className="workspace-chevron" />}
        </div>

        <p className="nav-caption">{!collapsed ? "WORKSPACE" : " "}</p>
        <nav className="side-nav" aria-label="Main navigation">
          {navigation.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={closeMobile}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
              title={collapsed ? label : undefined}
            >
              <Icon size={18} strokeWidth={1.8} />
              {!collapsed && <span>{label}</span>}
              {to === "/intelligence" && projectReport?.status === "partial" && !collapsed && <i className="nav-indicator" />}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="connection-row" title={`Backend ${backendStatus}`}>
            <span className={`connection-dot ${backendStatus}`} />
            {!collapsed && <span>{backendStatus === "checking" ? "Checking API" : backendStatus === "online" ? "API connected" : "API unavailable"}</span>}
          </div>
          <button className="theme-toggle" onClick={() => setTheme(theme === "dark" ? "light" : "dark")} title={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}>
            {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
            {!collapsed && <span>{theme === "dark" ? "Light appearance" : "Dark appearance"}</span>}
          </button>
          <div className="profile-row">
            <div className="profile-avatar">PP</div>
            {!collapsed && <div className="profile-copy"><strong>Project team</strong><span>Local workspace</span></div>}
          </div>
        </div>
        <button className="collapse-button" aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"} onClick={() => setCollapsed(!collapsed)}>
          {collapsed ? <ChevronRight size={17} /> : <ChevronLeft size={17} />}
        </button>
      </aside>

      <main className="main-area">
        <div className="mobile-topbar">
          <button className="icon-button" aria-label="Open navigation" onClick={() => setMobileOpen(true)}><Menu size={20} /></button>
          <div className="brand-mark"><Activity size={17} /></div>
          <span className="brand-name">ProjectPulse <b>AI</b></span>
        </div>
        <div className="topbar">
          <div className="breadcrumbs"><span>Workspace</span><span className="breadcrumb-separator">/</span><strong>{projectName}</strong></div>
          <div className="topbar-right">
            <span className={`topbar-status ${backendStatus}`}><i />{backendStatus === "online" ? "Connected" : backendStatus === "checking" ? "Connecting" : "Offline"}</span>
            <span className="version-pill">Local · v1.0</span>
          </div>
        </div>
        <div className="page-content"><Outlet /></div>
      </main>
    </div>
  );
}
