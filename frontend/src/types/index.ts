/* ── Domain types matching the backend API exactly ─────────── */

export type ProjectStatus = "draft" | "active" | "archived";
export type JobStatus = "pending" | "running" | "completed" | "failed" | "retrying";
export type AssetType =
  | "video" | "audio" | "image" | "json" | "transcript"
  | "channel" | "creator_profile" | "analysis_result"
  | "edit_blueprint" | "render_output";

export interface Project {
  id: string;
  name: string;
  description: string | null;
  status: ProjectStatus;
  metadata: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface Asset {
  id: string;
  project_id: string | null;
  name: string;
  type: AssetType;
  path: string;
  size_bytes: number | null;
  mime_type: string | null;
  metadata: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface JobLog {
  id: string;
  job_id: string;
  level: "info" | "warning" | "error";
  message: string;
  data: Record<string, unknown> | null;
  created_at: string;
}

export interface Job {
  id: string;
  project_id: string | null;
  type: string;
  status: JobStatus;
  priority: number;
  payload: Record<string, unknown> | null;
  result: Record<string, unknown> | null;
  error: string | null;
  retry_count: number;
  max_retries: number;
  created_at: string;
  updated_at: string;
}

export interface JobWithLogs extends Job {
  logs: JobLog[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
}

/* ── Health / system — matches backend schemas exactly ──────── */

export interface RootResponse {
  status: string;
  version: string;
}

export interface HealthCheck {
  database: string;
  storage: string;
}

/* Backend: { status, version, timestamp, checks: { database, storage } } */
export interface HealthResponse {
  status: string;
  version: string;
  timestamp: string;
  checks: HealthCheck;
}

/* Backend: { version, database, storage, queue } — queue is "ok"|"idle"|"error" */
export interface SystemInfoResponse {
  version: string;
  database: string;
  storage: string;
  queue: string;
}
