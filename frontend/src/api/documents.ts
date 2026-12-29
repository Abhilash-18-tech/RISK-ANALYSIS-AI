import { apiClient } from "./client";
import type { SearchRequest, SearchResponse, UploadResponse } from "../types/api";

export async function uploadDocuments(
  files: File[],
  onProgress?: (percentage: number) => void,
): Promise<UploadResponse> {
  const form = new FormData();
  files.forEach((file) => form.append("files", file));
  const response = await apiClient.post<UploadResponse>("/api/v1/documents/upload", form, {
    onUploadProgress: (event) => {
      if (event.total) onProgress?.(Math.round((event.loaded / event.total) * 100));
    },
  });
  return response.data;
}

export async function searchDocuments(request: SearchRequest): Promise<SearchResponse> {
  const response = await apiClient.get<SearchResponse>("/api/v1/documents/search", {
    params: request,
    paramsSerializer: {
      serialize: (params) =>
        Object.entries(params)
          .flatMap(([key, value]) =>
            Array.isArray(value)
              ? value.map((item) => `${encodeURIComponent(key)}=${encodeURIComponent(item)}`)
              : [`${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`],
          )
          .join("&"),
    },
  });
  return response.data;
}
