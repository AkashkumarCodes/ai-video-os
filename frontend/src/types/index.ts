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

/* ── Channel Intelligence ───────────────────────────────────── */

export type ChannelStatus = "pending" | "analyzing" | "analyzed" | "error";
export type AnalysisStatus = "pending" | "completed" | "error";

export interface CollectionReport {
  requested: number;
  content_type: string;
  video_selection: string;
  found: number;
  downloaded: number;
  stored: number;
  failed: number;
  success_rate: number;
  errors: string[];
}

export interface TitleIntelligence {
  avg_curiosity_score: number;
  pattern_distribution: Record<string, number>;
  videos_with_numbers: number;
  videos_with_questions: number;
}

export interface ChannelAnalysis {
  id: string;
  channel_id: string;
  job_id: string | null;
  status: AnalysisStatus;
  summary: string | null;
  top_topics: string[] | null;
  content_patterns: Record<string, unknown> | null;
  posting_frequency_days: number | null;
  avg_view_count: number | null;
  total_videos_analyzed: number;
  error_message: string | null;
  raw_result: Record<string, unknown> | null;
  content_type: string | null;
  collection_report: CollectionReport | null;
  created_at: string;
  updated_at: string;
}

export interface Channel {
  id: string;
  url: string;
  platform: string;
  name: string | null;
  handle: string | null;
  description: string | null;
  status: ChannelStatus;
  subscriber_count: number | null;
  video_count: number | null;
  metadata: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface ChannelDetail extends Channel {
  latest_analysis: ChannelAnalysis | null;
}

export interface ChannelVideo {
  id: string;
  channel_id: string;
  platform_video_id: string;
  title: string;
  url: string;
  description: string | null;
  duration_seconds: number | null;
  view_count: number | null;
  like_count: number | null;
  comment_count: number | null;
  published_at: string | null;
  thumbnail_url: string | null;
  metadata: Record<string, unknown> | null;
  created_at: string;
}

/* ── Video Intelligence ─────────────────────────────────────── */

export type VideoEventType =
  | "HOOK" | "PAYOFF" | "CUT" | "CTA"
  | "TRANSITION" | "JOKE" | "SURPRISE" | "EMOTIONAL_PEAK";

export interface VideoTranscriptSegment {
  id: string;
  video_id: string;
  start_time: number;
  end_time: number;
  text: string;
  confidence: number | null;
  speaker: string | null;
  created_at: string;
}

export interface VideoTranscriptResponse {
  segments: VideoTranscriptSegment[];
  total: number;
}

export interface VideoScene {
  id: string;
  video_id: string;
  scene_index: number;
  start_time: number;
  end_time: number;
  scene_type: string | null;
  metadata: Record<string, unknown> | null;
  created_at: string;
}

export interface VideoSceneListResponse {
  items: VideoScene[];
  total: number;
}

export interface VideoEvent {
  id: string;
  video_id: string;
  timestamp: number;
  event_type: VideoEventType;
  confidence: number | null;
  metadata: Record<string, unknown> | null;
  created_at: string;
}

export interface VideoEventListResponse {
  items: VideoEvent[];
  total: number;
}

export interface VideoAnalysisSummary {
  video_id: string;
  transcript_segments: number;
  scenes: number;
  events: number;
  job_id: string;
}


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
