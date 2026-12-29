import { describe, expect, it } from "vitest";
import { getErrorMessage } from "./client";

function responseError(status: number, detail?: unknown) {
  return Object.assign(new Error("Request failed"), {
    isAxiosError: true,
    response: { status, data: { detail } },
  });
}

describe("API error messages", () => {
  it("explains that indexed evidence is required for 404 responses", () => {
    expect(getErrorMessage(responseError(404))).toContain("Upload documents first");
  });

  it("surfaces quota exhaustion without exposing implementation details", () => {
    expect(getErrorMessage(responseError(502, "Gemini quota exhausted"))).toContain("quota or rate limit");
  });

  it("gives a clear message when the backend cannot be reached", () => {
    expect(getErrorMessage(Object.assign(new Error("offline"), { isAxiosError: true }))).toContain("Could not reach the backend");
  });

  it("reports timeouts distinctly instead of claiming the backend is offline", () => {
    expect(
      getErrorMessage(Object.assign(new Error("timeout of 180000ms exceeded"), { isAxiosError: true, code: "ECONNABORTED" })),
    ).toContain("timed out");
  });
});
