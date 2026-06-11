"use client";

import useSWR from "swr";
import { systemApi } from "@/lib/api/system";
import { projectsApi } from "@/lib/api/projects";
import { jobsApi } from "@/lib/api/jobs";
import { channelsApi } from "@/lib/api/channels";
import { videosApi } from "@/lib/api/videos";
import type {
  HealthResponse,
  SystemInfoResponse,
  PaginatedResponse,
  Project,
  Job,
  Channel,
  ChannelDetail,
  ChannelVideo,
  VideoTranscriptResponse,
  VideoSceneListResponse,
  VideoEventListResponse,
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

export function useChannels(params?: {
  status?: string;
  limit?: number;
  offset?: number;
}) {
  const key = JSON.stringify(["channels", params ?? {}]);
  return useSWR<PaginatedResponse<Channel>>(
    key,
    () => channelsApi.list(params),
    { refreshInterval: 15_000, revalidateOnFocus: false }
  );
}

export function useChannel(id: string | null) {
  return useSWR<ChannelDetail>(
    id ? `channels/${id}` : null,
    () => channelsApi.get(id!),
    { refreshInterval: 10_000, revalidateOnFocus: false }
  );
}

export function useChannelVideos(id: string | null) {
  return useSWR<PaginatedResponse<ChannelVideo>>(
    id ? `channels/${id}/videos` : null,
    () => channelsApi.listVideos(id!, { limit: 50 }),
    { refreshInterval: 0, revalidateOnFocus: false }
  );
}

export function useVideoTranscript(videoId: string | null) {
  return useSWR<VideoTranscriptResponse>(
    videoId ? `videos/${videoId}/transcript` : null,
    () => videosApi.getTranscript(videoId!),
    { refreshInterval: 0, revalidateOnFocus: false }
  );
}

export function useVideoScenes(videoId: string | null) {
  return useSWR<VideoSceneListResponse>(
    videoId ? `videos/${videoId}/scenes` : null,
    () => videosApi.getScenes(videoId!),
    { refreshInterval: 0, revalidateOnFocus: false }
  );
}

export function useVideoEvents(videoId: string | null, eventType?: string) {
  const key = videoId
    ? JSON.stringify(["videos", videoId, "events", eventType ?? "all"])
    : null;
  return useSWR<VideoEventListResponse>(
    key,
    () => videosApi.getEvents(videoId!, { event_type: eventType }),
    { refreshInterval: 0, revalidateOnFocus: false }
  );
}
