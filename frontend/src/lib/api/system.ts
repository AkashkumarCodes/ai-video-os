import type { HealthResponse, RootResponse, SystemInfoResponse } from "@/types";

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

export const systemApi = {
  root: () => request<RootResponse>("/"),
  health: () => request<HealthResponse>("/health"),
  info: () => request<SystemInfoResponse>("/v1/system/info"),
};

export { request as _request };
