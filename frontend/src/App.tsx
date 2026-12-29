import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Toaster } from "react-hot-toast";
import { AppShell } from "./components/AppShell";
import { AppProvider } from "./context/AppContext";

const DashboardPage = lazy(() => import("./pages/DashboardPage").then((module) => ({ default: module.DashboardPage })));
const DocumentsPage = lazy(() => import("./pages/DocumentsPage").then((module) => ({ default: module.DocumentsPage })));
const IntelligencePage = lazy(() => import("./pages/IntelligencePage").then((module) => ({ default: module.IntelligencePage })));
const DocumentationPage = lazy(() => import("./pages/DocumentationPage").then((module) => ({ default: module.DocumentationPage })));
const HealthPage = lazy(() => import("./pages/HealthPage").then((module) => ({ default: module.HealthPage })));
const AssistantPage = lazy(() => import("./pages/AssistantPage").then((module) => ({ default: module.AssistantPage })));
const SettingsPage = lazy(() => import("./pages/SettingsPage").then((module) => ({ default: module.SettingsPage })));

export default function App() {
  return (
    <AppProvider>
      <Toaster position="bottom-right" toastOptions={{ duration: 3500 }} />
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<Suspense fallback={<div className="page-loading" role="status">Loading workspace…</div>}><DashboardPage /></Suspense>} />
            <Route path="documents" element={<Suspense fallback={<div className="page-loading" role="status">Loading documents…</div>}><DocumentsPage /></Suspense>} />
            <Route path="intelligence" element={<Suspense fallback={<div className="page-loading" role="status">Loading analysis…</div>}><IntelligencePage /></Suspense>} />
            <Route path="documentation" element={<Suspense fallback={<div className="page-loading" role="status">Loading documentation…</div>}><DocumentationPage /></Suspense>} />
            <Route path="health" element={<Suspense fallback={<div className="page-loading" role="status">Loading health…</div>}><HealthPage /></Suspense>} />
            <Route path="assistant" element={<Suspense fallback={<div className="page-loading" role="status">Loading assistant…</div>}><AssistantPage /></Suspense>} />
            <Route path="settings" element={<Suspense fallback={<div className="page-loading" role="status">Loading settings…</div>}><SettingsPage /></Suspense>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AppProvider>
  );
}
