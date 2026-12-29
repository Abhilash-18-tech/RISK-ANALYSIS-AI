import axios from "axios";

export const apiBaseUrl = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export const apiClient = axios.create({
  baseURL: apiBaseUrl,
  timeout: 180_000,
});

export function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return error instanceof Error ? error.message : "An unexpected error occurred.";
  }

  if (!error.response) {
    if (error.code === "ECONNABORTED" || /timeout/i.test(error.message)) {
      return "The request timed out while waiting for the backend analysis. Please retry or run a focused tab instead.";
    }
    return "Could not reach the backend. Check that the API is running and the URL is correct.";
  }

  const status = error.response.status;
  const detail = (error.response.data as { detail?: unknown } | undefined)?.detail;
  const detailText =
    typeof detail === "string"
      ? detail
      : detail && typeof detail === "object"
        ? JSON.stringify(detail)
        : "";

  if (status === 404) return "No matching indexed project evidence was found. Upload documents first.";
  if (status === 422) return detailText || "The request was not valid. Check the provided fields.";
  if (status === 429 || /quota|rate.?limit/i.test(detailText)) {
    return "The AI service quota or rate limit was reached. Try again later.";
  }
  if (status === 503) return detailText || "The backend service is unavailable or not fully configured.";
  if (status === 502) return detailText || "The AI analysis could not be completed. Review the backend response and retry.";
  if (status >= 500) return detailText || `The backend returned an error (${status}).`;

  return detailText || `The request failed (${status}).`;
}
