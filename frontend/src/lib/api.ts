import type {
  HealthResponse,
  Job,
  JobWithLogs,
  PaginatedResponse,
  Project,
  SystemInfoResponse,
} from "@/types";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(`${res.status} ${text}`);
  }
  return res.json() as Promise<T>;
}

/* ── Health ────────────────────────────────────────────────── */

export const healthApi = {
  get: () => request<HealthResponse>("/health"),
  systemInfo: () => request<SystemInfoResponse>("/v1/system/info"),
};

/* ── Projects ──────────────────────────────────────────────── */

export const projectsApi = {
  list: (params?: { status?: string; limit?: number; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set("status_filter", params.status);
    if (params?.limit !== undefined) q.set("limit", String(params.limit));
    if (params?.offset !== undefined) q.set("offset", String(params.offset));
    const qs = q.toString();
    return request<PaginatedResponse<Project>>(`/v1/projects/${qs ? `?${qs}` : ""}`);
  },
  get: (id: string) => request<Project>(`/v1/projects/${id}`),
  create: (body: { name: string; description?: string; status?: string }) =>
    request<Project>("/v1/projects/", { method: "POST", body: JSON.stringify(body) }),
  update: (id: string, body: Partial<{ name: string; description: string; status: string }>) =>
    request<Project>(`/v1/projects/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  delete: (id: string) =>
    fetch(`${BASE}/v1/projects/${id}`, { method: "DELETE" }),
};

/* ── Jobs ──────────────────────────────────────────────────── */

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
    return request<PaginatedResponse<Job>>(`/v1/jobs/${qs ? `?${qs}` : ""}`);
  },
  get: (id: string) => request<JobWithLogs>(`/v1/jobs/${id}`),
  create: (body: {
    type: string;
    project_id?: string;
    payload?: Record<string, unknown>;
    priority?: number;
    max_retries?: number;
  }) => request<Job>("/v1/jobs/", { method: "POST", body: JSON.stringify(body) }),
  retry: (id: string) =>
    request<Job>(`/v1/jobs/${id}/retry`, { method: "POST" }),
};
