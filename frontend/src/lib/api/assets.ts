import type { Asset, PaginatedResponse } from "@/types";
import { _request } from "./system";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const assetsApi = {
  list: (params?: {
    project_id?: string;
    asset_type?: string;
    limit?: number;
    offset?: number;
  }) => {
    const q = new URLSearchParams();
    if (params?.project_id) q.set("project_id", params.project_id);
    if (params?.asset_type) q.set("asset_type", params.asset_type);
    if (params?.limit !== undefined) q.set("limit", String(params.limit));
    if (params?.offset !== undefined) q.set("offset", String(params.offset));
    const qs = q.toString();
    return _request<PaginatedResponse<Asset>>(`/v1/assets/${qs ? `?${qs}` : ""}`);
  },
  get: (id: string) => _request<Asset>(`/v1/assets/${id}`),
  upload: (
    file: File,
    opts: { project_id?: string; asset_type?: string }
  ) => {
    const form = new FormData();
    form.append("file", file);
    if (opts.project_id) form.append("project_id", opts.project_id);
    form.append("asset_type", opts.asset_type ?? "video");
    return fetch(`${BASE}/v1/assets/upload`, {
      method: "POST",
      body: form,
    }).then(async (res) => {
      if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
      return res.json() as Promise<Asset>;
    });
  },
  delete: (id: string) =>
    fetch(`${BASE}/v1/assets/${id}`, { method: "DELETE" }),
};
