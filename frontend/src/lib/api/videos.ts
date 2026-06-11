import type {
  VideoTranscriptResponse,
  VideoSceneListResponse,
  VideoEventListResponse,
  VideoAnalysisSummary,
} from "@/types";
import { _request } from "./system";

export const videosApi = {
  triggerAnalysis: (videoId: string): Promise<VideoAnalysisSummary> =>
    _request(`/v1/videos/${videoId}/analyse`, { method: "POST" }),

  getTranscript: (
    videoId: string,
    params?: { limit?: number; offset?: number }
  ): Promise<VideoTranscriptResponse> => {
    const q = new URLSearchParams();
    if (params?.limit != null) q.set("limit", String(params.limit));
    if (params?.offset != null) q.set("offset", String(params.offset));
    const qs = q.toString();
    return _request(`/v1/videos/${videoId}/transcript${qs ? `?${qs}` : ""}`);
  },

  getScenes: (
    videoId: string,
    params?: { limit?: number; offset?: number }
  ): Promise<VideoSceneListResponse> => {
    const q = new URLSearchParams();
    if (params?.limit != null) q.set("limit", String(params.limit));
    if (params?.offset != null) q.set("offset", String(params.offset));
    const qs = q.toString();
    return _request(`/v1/videos/${videoId}/scenes${qs ? `?${qs}` : ""}`);
  },

  getEvents: (
    videoId: string,
    params?: { event_type?: string; limit?: number; offset?: number }
  ): Promise<VideoEventListResponse> => {
    const q = new URLSearchParams();
    if (params?.event_type) q.set("event_type", params.event_type);
    if (params?.limit != null) q.set("limit", String(params.limit));
    if (params?.offset != null) q.set("offset", String(params.offset));
    const qs = q.toString();
    return _request(`/v1/videos/${videoId}/events${qs ? `?${qs}` : ""}`);
  },
};
