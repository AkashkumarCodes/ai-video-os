import type { Channel, ChannelDetail, ChannelVideo, PaginatedResponse } from "@/types";
import { _request } from "./system";

export const channelsApi = {
  list: (params?: { status?: string; limit?: number; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set("status", params.status);
    if (params?.limit !== undefined) q.set("limit", String(params.limit));
    if (params?.offset !== undefined) q.set("offset", String(params.offset));
    const qs = q.toString();
    return _request<PaginatedResponse<Channel>>(`/v1/channels/${qs ? `?${qs}` : ""}`);
  },
  get:        (id: string) => _request<ChannelDetail>(`/v1/channels/${id}`),
  listVideos: (id: string, params?: { limit?: number; offset?: number }) => {
    const q = new URLSearchParams();
    if (params?.limit !== undefined) q.set("limit", String(params.limit));
    if (params?.offset !== undefined) q.set("offset", String(params.offset));
    const qs = q.toString();
    return _request<PaginatedResponse<ChannelVideo>>(`/v1/channels/${id}/videos${qs ? `?${qs}` : ""}`);
  },
  submit: (body: { url: string; platform?: string; max_videos?: number; video_selection?: string; content_type?: string }) =>
    _request<ChannelDetail>("/v1/channels/", { method: "POST", body: JSON.stringify(body) }),
  delete: (id: string) =>
    _request<{ success: boolean; deleted: Record<string, number> }>(`/v1/channels/${id}`, { method: "DELETE" }),
  reanalyze: (id: string) =>
    _request<ChannelDetail>(`/v1/channels/${id}/reanalyze`, { method: "POST" }),
};

