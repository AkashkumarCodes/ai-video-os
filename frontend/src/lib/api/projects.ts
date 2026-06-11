import type { PaginatedResponse, Project } from "@/types";
import { _request } from "./system";

export const projectsApi = {
  list: (params?: { status?: string; limit?: number; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set("status_filter", params.status);
    if (params?.limit !== undefined) q.set("limit", String(params.limit));
    if (params?.offset !== undefined) q.set("offset", String(params.offset));
    const qs = q.toString();
    return _request<PaginatedResponse<Project>>(`/v1/projects/${qs ? `?${qs}` : ""}`);
  },
  get: (id: string) => _request<Project>(`/v1/projects/${id}`),
  create: (body: { name: string; description?: string; status?: string }) =>
    _request<Project>("/v1/projects/", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  update: (
    id: string,
    body: Partial<{ name: string; description: string; status: string }>
  ) =>
    _request<Project>(`/v1/projects/${id}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  delete: (id: string) =>
    fetch(
      `${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/v1/projects/${id}`,
      { method: "DELETE" }
    ),
};
