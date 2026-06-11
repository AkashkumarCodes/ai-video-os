"use client";

import { useState } from "react";
import { useSWRConfig } from "swr";
import { Plus, Loader2 } from "lucide-react";
import { channelsApi } from "@/lib/api/channels";
import { cn } from "@/lib/utils";

type VideoSelection = "latest" | "popular" | "hybrid";
type ContentType = "videos" | "shorts" | "lives" | "all";

interface DepthOption {
  label: string;
  description: string;
  max_videos: number;
}

interface SelectionOption {
  label: string;
  description: string;
  value: VideoSelection;
}

interface ContentTypeOption {
  label: string;
  description: string;
  value: ContentType;
}

const DEPTH_OPTIONS: DepthOption[] = [
  { label: "Quick",            description: "10 videos",   max_videos: 10  },
  { label: "Deep",             description: "25 videos",   max_videos: 25  },
  { label: "Creator Research", description: "50 videos",   max_videos: 50  },
  { label: "Full Analysis",    description: "100 videos",  max_videos: 100 },
];

const SELECTION_OPTIONS: SelectionOption[] = [
  { label: "Latest Videos",             description: "Most recently published",           value: "latest"  },
  { label: "Most Viewed",               description: "Sorted by view count",              value: "popular" },
  { label: "Hybrid (Latest + Popular)", description: "Mix of recent and top performers",  value: "hybrid"  },
];

const CONTENT_TYPE_OPTIONS: ContentTypeOption[] = [
  { label: "Long Videos",   description: "Regular uploads tab",       value: "videos" },
  { label: "Shorts",        description: "YouTube Shorts tab",        value: "shorts" },
  { label: "Live Streams",  description: "Past streams tab",          value: "lives"  },
  { label: "All Content",   description: "Everything on the channel", value: "all"    },
];

interface SubmitChannelFormProps {
  onSuccess?: () => void;
}

function isChannelUrl(urlString: string): boolean {
  try {
    const url = new URL(urlString);
    const host = url.hostname.toLowerCase();

    if (!host.includes("youtube.com") && !host.includes("youtu.be")) return false;

    // Reject video URLs
    if (url.searchParams.has("v")) return false; // watch?v=...
    if (host === "youtu.be" || host === "www.youtu.be") return false; // youtu.be/... is always video

    // Accept channel patterns: /@handle, /c/handle, /channel/ID
    const path = url.pathname.toLowerCase();
    if (path.startsWith("/@") || path.startsWith("/c/") || path.startsWith("/channel/")) return true;

    return false;
  } catch {
    return false;
  }
}

export function SubmitChannelForm({ onSuccess }: SubmitChannelFormProps) {
  const [url, setUrl]                       = useState("");
  const [maxVideos, setMaxVideos]           = useState(10);
  const [videoSelection, setVideoSelection] = useState<VideoSelection>("latest");
  const [contentType, setContentType]       = useState<ContentType>("videos");
  const [loading, setLoading]               = useState(false);
  const [error, setError]                   = useState<string | null>(null);
  const { mutate } = useSWRConfig();

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = url.trim();
    if (!trimmed) return;

    if (!isChannelUrl(trimmed)) {
      setError("Please enter a channel URL (e.g., https://www.youtube.com/@channelname), not a video URL");
      return;
    }

    setLoading(true);
    setError(null);
    try {
      await channelsApi.submit({
        url: trimmed,
        max_videos: maxVideos,
        video_selection: videoSelection,
        content_type: contentType,
      });
      setUrl("");
      await mutate((key) => typeof key === "string" && key.includes("channels"), undefined, { revalidate: true });
      onSuccess?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submission failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="px-5 py-4 space-y-4">
      {/* URL input */}
      <div>
        <input
          type="url"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://www.youtube.com/@channelname"
          disabled={loading}
          required
          aria-label="Channel URL"
          className={cn(
            "w-full h-9 px-3 rounded-[6px] text-sm bg-[var(--color-bg-overlay)] border",
            "text-[var(--color-text-primary)] placeholder:text-[var(--color-text-disabled)]",
            "focus:outline-none focus:ring-1 focus:ring-[var(--color-accent)] transition-colors",
            error
              ? "border-red-500/40 focus:ring-red-500"
              : "border-[var(--color-border)]"
          )}
        />
      </div>

      {/* Content Type */}
      <fieldset>
        <legend className="text-[10px] uppercase tracking-widest text-[var(--color-text-muted)] mb-2 font-medium">
          Content Type
        </legend>
        <div className="grid grid-cols-2 gap-2">
          {CONTENT_TYPE_OPTIONS.map((opt) => {
            const active = contentType === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                onClick={() => setContentType(opt.value)}
                disabled={loading}
                className={cn(
                  "flex flex-col items-start px-3 py-2.5 rounded-lg border text-left transition-all duration-100",
                  "bg-[var(--color-bg-overlay)] disabled:opacity-40 disabled:cursor-not-allowed",
                  active
                    ? "border-[var(--color-accent)] bg-[var(--color-accent-muted)]"
                    : "border-[var(--color-border)] hover:border-[var(--color-border-muted)]"
                )}
                aria-pressed={active}
              >
                <span className={cn("text-xs font-medium", active ? "text-[var(--color-accent)]" : "text-[var(--color-text-primary)]")}>
                  {opt.label}
                </span>
                <span className="text-[11px] text-[var(--color-text-muted)] mt-0.5">
                  {opt.description}
                </span>
              </button>
            );
          })}
        </div>
      </fieldset>

      {/* Analysis Depth */}
      <fieldset>
        <legend className="text-[10px] uppercase tracking-widest text-[var(--color-text-muted)] mb-2 font-medium">
          Analysis Depth
        </legend>
        <div className="grid grid-cols-2 gap-2">
          {DEPTH_OPTIONS.map((opt) => {
            const active = maxVideos === opt.max_videos;
            return (
              <button
                key={opt.max_videos}
                type="button"
                onClick={() => setMaxVideos(opt.max_videos)}
                disabled={loading}
                className={cn(
                  "flex flex-col items-start px-3 py-2.5 rounded-lg border text-left transition-all duration-100",
                  "bg-[var(--color-bg-overlay)] disabled:opacity-40 disabled:cursor-not-allowed",
                  active
                    ? "border-[var(--color-accent)] bg-[var(--color-accent-muted)]"
                    : "border-[var(--color-border)] hover:border-[var(--color-border-muted)]"
                )}
                aria-pressed={active}
              >
                <span className={cn("text-xs font-medium", active ? "text-[var(--color-accent)]" : "text-[var(--color-text-primary)]")}>
                  {opt.label}
                </span>
                <span className="text-[11px] text-[var(--color-text-muted)] mt-0.5">
                  {opt.description}
                </span>
              </button>
            );
          })}
        </div>
      </fieldset>

      {/* Video Selection */}
      <fieldset>
        <legend className="text-[10px] uppercase tracking-widest text-[var(--color-text-muted)] mb-2 font-medium">
          Video Selection
        </legend>
        <div className="space-y-1.5">
          {SELECTION_OPTIONS.map((opt) => {
            const active = videoSelection === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                onClick={() => setVideoSelection(opt.value)}
                disabled={loading}
                className={cn(
                  "w-full flex items-start gap-3 px-3 py-2.5 rounded-lg border text-left transition-all duration-100",
                  "bg-[var(--color-bg-overlay)] disabled:opacity-40 disabled:cursor-not-allowed",
                  active
                    ? "border-[var(--color-accent)] bg-[var(--color-accent-muted)]"
                    : "border-[var(--color-border)] hover:border-[var(--color-border-muted)]"
                )}
                aria-pressed={active}
              >
                <span className={cn(
                  "mt-0.5 size-3.5 rounded-full border-2 shrink-0 flex items-center justify-center transition-colors",
                  active ? "border-[var(--color-accent)]" : "border-[var(--color-border-muted)]"
                )}>
                  {active && <span className="size-1.5 rounded-full bg-[var(--color-accent)]" />}
                </span>
                <div className="min-w-0">
                  <span className={cn("text-xs font-medium block", active ? "text-[var(--color-accent)]" : "text-[var(--color-text-primary)]")}>
                    {opt.label}
                  </span>
                  <span className="text-[11px] text-[var(--color-text-muted)]">
                    {opt.description}
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      </fieldset>

      {error && (
        <p className="text-xs text-red-400" role="alert">
          {error}
        </p>
      )}

      <button
        type="submit"
        disabled={loading || !url.trim()}
        className={cn(
          "w-full h-9 px-3 rounded-[6px] text-sm font-medium flex items-center justify-center gap-1.5 transition-all duration-150",
          "bg-[var(--color-accent)] text-white",
          "hover:opacity-90 disabled:opacity-40 disabled:cursor-not-allowed"
        )}
      >
        {loading ? (
          <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />
        ) : (
          <Plus className="size-3.5" aria-hidden="true" />
        )}
        {loading ? "Starting analysis…" : "Start Analysis"}
      </button>
    </form>
  );
}
