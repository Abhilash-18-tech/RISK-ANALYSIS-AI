import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import App from "./App";

const mockPost = vi.fn().mockResolvedValue({
  data: {
    answer: {
      answer: "Lee owns Data migration.",
      evidence: [{ source_id: "doc:0", quote: "T-03,Data migration,Lee,2027-01-10,in progress" }],
      limitations: [],
      confidence: "evidence_grounded",
    },
    source_documents: [
      {
        source_id: "doc:0",
        document_id: "doc",
        filename: "project_task_list.csv",
        media_type: "text/csv",
        size_bytes: 100,
        sha256: "abc",
        uploaded_at: "2026-12-23T00:00:00Z",
        chunk_index: 0,
        start_char: 0,
        end_char: 50,
      },
    ],
  },
});

vi.mock("./api/client", () => ({
  apiBaseUrl: "http://127.0.0.1:8000",
  apiClient: {
    get: vi.fn().mockResolvedValue({ data: { status: "ok" } }),
    post: (...args: unknown[]) => mockPost(...args),
  },
  getErrorMessage: (error: unknown) => String(error),
}));

describe("ProjectPulse app shell", () => {
  beforeEach(() => {
    sessionStorage.clear();
    window.history.replaceState({}, "", "/");
    mockPost.mockClear();
  });

  it("navigates to document upload and search", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: /Documents/ }));
    await waitFor(() => expect(screen.getByRole("heading", { name: "Documents" })).toBeTruthy());
    expect(screen.getByLabelText("Search indexed documents")).toBeTruthy();
    expect(screen.getByText("Drop files to upload")).toBeTruthy();
  });

  it("renders the AI assistant tab and handles questions", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: /AI assistant/ }));
    await waitFor(() => expect(screen.getByRole("heading", { name: "AI assistant" })).toBeTruthy());
    expect(screen.getByText("Ask your project anything.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Are we on track\?/ }));
    await waitFor(() => expect(screen.getByText("Lee owns Data migration.")).toBeTruthy());
    expect(mockPost).toHaveBeenCalledWith("/api/v1/analysis/assistant", {
      question: "Are we on track?",
      top_k: 10,
    });
  });
});
