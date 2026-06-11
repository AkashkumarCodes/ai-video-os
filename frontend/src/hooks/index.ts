"use client";

import useSWR from "swr";
import { systemApi } from "@/lib/api/system";
import { projectsApi } from "@/lib/api/projects";
import { jobsApi } from "@/lib/api/jobs";
import type {
  HealthResponse,
  SystemInfoResponse,
  PaginatedResponse,
  Project,
  Job,
} from "@/types";

export function useHealth() {
  return useSWR<HealthResponse>("health", systemApi.health, {
    refreshInterval: 30_000,
    revalidateOnFocus: false,
  });
}

export function useSystemInfo() {
  return useSWR<SystemInfoResponse>("system/info", systemApi.info, {
    refreshInterval: 30_000,
    revalidateOnFocus: false,
  });
}

export function useProjects(params?: {
  status?: string;
  limit?: number;
  offset?: number;
}) {
  const key = JSON.stringify(["projects", params ?? {}]);
  return useSWR<PaginatedResponse<Project>>(key, () =>
    projectsApi.list(params)
  );
}

export function useJobs(params?: {
  status?: string;
  project_id?: string;
  limit?: number;
  offset?: number;
}) {
  const key = JSON.stringify(["jobs", params ?? {}]);
  return useSWR<PaginatedResponse<Job>>(key, () => jobsApi.list(params), {
    refreshInterval: 10_000,
    revalidateOnFocus: false,
  });
}
