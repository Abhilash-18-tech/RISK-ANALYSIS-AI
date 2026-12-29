import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type {
  AssistantResponse,
  ProjectHealthReport,
  ProjectIntelligenceReport,
  UploadItemResult,
} from "../types/api";

export interface UploadedDocument extends UploadItemResult {
  uploadedAt: string;
}

export interface ChatTurn {
  question: string;
  response: AssistantResponse;
}

interface AppContextValue {
  theme: "dark" | "light";
  setTheme: (theme: "dark" | "light") => void;
  documents: UploadedDocument[];
  addDocuments: (results: UploadItemResult[]) => void;
  projectReport: ProjectIntelligenceReport | null;
  setProjectReport: (report: ProjectIntelligenceReport | null) => void;
  healthReport: ProjectHealthReport | null;
  setHealthReport: (report: ProjectHealthReport | null) => void;
  chat: ChatTurn[];
  addChatTurn: (turn: ChatTurn) => void;
}

const AppContext = createContext<AppContextValue | null>(null);

function readSessionValue<T>(key: string, fallback: T): T {
  try {
    const stored = sessionStorage.getItem(key);
    return stored ? (JSON.parse(stored) as T) : fallback;
  } catch (error) {
    if (error instanceof SyntaxError) {
      sessionStorage.removeItem(key);
      return fallback;
    }
    return fallback;
  }
}

export function AppProvider({ children }: { children: ReactNode }) {
  const [theme, setThemeState] = useState<"dark" | "light">(() =>
    readSessionValue("projectpulse.theme", "dark"),
  );
  const [documents, setDocuments] = useState<UploadedDocument[]>(() =>
    readSessionValue("projectpulse.documents", []),
  );
  const [projectReport, setProjectReport] = useState<ProjectIntelligenceReport | null>(() =>
    readSessionValue("projectpulse.report", null),
  );
  const [healthReport, setHealthReport] = useState<ProjectHealthReport | null>(() =>
    readSessionValue("projectpulse.health", null),
  );
  const [chat, setChat] = useState<ChatTurn[]>(() => readSessionValue("projectpulse.chat", []));

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    sessionStorage.setItem("projectpulse.theme", JSON.stringify(theme));
  }, [theme]);

  useEffect(() => {
    sessionStorage.setItem("projectpulse.documents", JSON.stringify(documents));
  }, [documents]);

  useEffect(() => {
    sessionStorage.setItem("projectpulse.report", JSON.stringify(projectReport));
  }, [projectReport]);

  useEffect(() => {
    sessionStorage.setItem("projectpulse.health", JSON.stringify(healthReport));
  }, [healthReport]);

  useEffect(() => {
    sessionStorage.setItem("projectpulse.chat", JSON.stringify(chat));
  }, [chat]);

  const value = useMemo<AppContextValue>(
    () => ({
      theme,
      setTheme: setThemeState,
      documents,
      addDocuments: (results) =>
        setDocuments((current) => [
          ...results.map((result) => ({ ...result, uploadedAt: new Date().toISOString() })),
          ...current,
        ]),
      projectReport,
      setProjectReport,
      healthReport,
      setHealthReport,
      chat,
      addChatTurn: (turn) => setChat((current) => [...current, turn]),
    }),
    [theme, documents, projectReport, healthReport, chat],
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useAppContext(): AppContextValue {
  const context = useContext(AppContext);
  if (!context) throw new Error("useAppContext must be used within AppProvider.");
  return context;
}
