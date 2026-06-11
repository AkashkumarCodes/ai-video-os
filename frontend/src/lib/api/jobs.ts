import type { Job, JobWithLogs, PaginatedResponse } from "@/types";
import { _request } from "./system";

export const jobsApi = {
  list: (params?: {
    status?: string;
    project_id?: string;
    limit?: number;
    offset?: number;
  }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set("status", params.status);
    if (params?.project_id) q.set("project_id", params.project_id);
    if (params?.limit !== undefined) q.set("limit", String(params.limit));
    if (params?.offset !== undefined) q.set("offset", String(params.offset));
    const qs = q.toString();
    return _request<PaginatedResponse<Job>>(`/v1/jobs${qs ? `?${qs}` : "/"}`);
  },
  get:    (id: string) => _request<JobWithLogs>(`/v1/jobs/${id}`),
  create: (body: {
    type: string;
    project_id?: string;
    payload?: Record<string, unknown>;
    priority?: number;
    max_retries?: number;
  }) => _request<Job>("/v1/jobs/", { method: "POST", body: JSON.stringify(body) }),
  retry:  (id: string) => _request<Job>(`/v1/jobs/${id}/retry`,  { method: "POST" }),
  cancel: (id: string) => _request<Job>(`/v1/jobs/${id}/cancel`, { method: "POST" }),
  delete: (id: string) => _request<{ success: boolean; job_id: string }>(`/v1/jobs/${id}`, { method: "DELETE" }),
};

