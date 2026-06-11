"use client";

import { use, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft, Youtube, RefreshCw, ExternalLink,
  Eye, ThumbsUp, MessageSquare, Clock, CheckCircle2,
  AlertCircle, XCircle, BarChart2, Bug, Film,
  TrendingUp, Layers,
} from "lucide-react";
import { PageContent, PageHeader } from "@/components/layout/Shell";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { TableSkeleton } from "@/components/ui/Loading";
import { ErrorState } from "@/components/ui/ErrorState";
import { EmptyState } from "@/components/ui/EmptyState";
import { useChannel, useChannelVideos } from "@/hooks";
import { relativeTime, cn } from "@/lib/utils";
import type {
  ChannelVideo, ChannelStatus, AnalysisStatus,
  ChannelAnalysis, CollectionReport,
} from "@/types";

/* ── Helpers ─────────────────────────────────────────────────── */

function fmtNumber(n: number | null | undefined): string {
  if (n == null) return "—";
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return String(n);
}

function fmtDuration(seconds: number | null | undefined): string {
  if (seconds == null) return "";
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  return `${m}:${String(s).padStart(2, "0")}`;
}

function avg(arr: number[]): number {
  if (!arr.length) return 0;
  return arr.reduce((a, b) => a + b, 0) / arr.length;
}

/* ── Status styles ───────────────────────────────────────────── */

const CHANNEL_STATUS_STYLES: Record<ChannelStatus, { dot: string; bg: string; text: string; border: string }> = {
  pending:   { dot: "bg-amber-400",   bg: "bg-amber-950/60",   text: "text-amber-300",   border: "border-amber-500/20"  },
  analyzing: { dot: "bg-blue-400",    bg: "bg-blue-950/60",    text: "text-blue-300",    border: "border-blue-500/20"   },
  analyzed:  { dot: "bg-emerald-400", bg: "bg-emerald-950/60", text: "text-emerald-300", border: "border-emerald-500/20" },
  error:     { dot: "bg-red-400",     bg: "bg-red-950/60",     text: "text-red-300",     border: "border-red-500/20"    },
};

const ANALYSIS_STATUS_STYLES: Record<AnalysisStatus, { dot: string; text: string }> = {
  pending:   { dot: "bg-amber-400",   text: "text-amber-300"   },
  completed: { dot: "bg-emerald-400", text: "text-emerald-300" },
  error:     { dot: "bg-red-400",     text: "text-red-300"     },
};

function StatusBadge({ status, type }: { status: string; type: "channel" | "analysis" }) {
  const styles =
    type === "channel"
      ? CHANNEL_STATUS_STYLES[status as ChannelStatus] ?? CHANNEL_STATUS_STYLES.pending
      : ANALYSIS_STATUS_STYLES[status as AnalysisStatus] ?? ANALYSIS_STATUS_STYLES.pending;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium border",
        (styles as any).bg ?? "",
        styles.text,
        (styles as any).border ?? "border-white/5"
      )}
    >
      <span className={cn("size-1.5 rounded-full shrink-0", styles.dot)} aria-hidden="true" />
      {status}
    </span>
  );
}

/* ── MetaItem ────────────────────────────────────────────────── */

function MetaItem({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-[10px] uppercase tracking-wide text-[var(--color-text-muted)]">{label}</span>
      <span className="text-sm font-medium text-[var(--color-text-primary)]">{value}</span>
    </div>
  );
}

/* ── Metric Card ─────────────────────────────────────────────── */

function MetricCard({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-xl bg-[var(--color-bg-subtle)] border border-[var(--color-border)] px-4 py-3.5 flex flex-col gap-1 shadow-card">
      <p className="text-[10px] uppercase tracking-widest text-[var(--color-text-muted)] font-medium">{label}</p>
      <p className="text-xl font-semibold font-mono text-[var(--color-text-primary)] leading-none">{value}</p>
      {sub && <p className="text-[11px] text-[var(--color-text-disabled)]">{sub}</p>}
    </div>
  );
}

/* ── StatCell ────────────────────────────────────────────────── */

function StatCell({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-[var(--color-bg-overlay)] border border-[var(--color-border)] px-3 py-2.5">
      <p className="text-[11px] text-[var(--color-text-muted)] uppercase tracking-wide mb-1">{label}</p>
      <p className="text-base font-semibold font-mono text-[var(--color-text-primary)]">{value}</p>
    </div>
  );
}

/* ── Collection Report ───────────────────────────────────────── */

function CollectionReportCard({ report, contentType }: { report: CollectionReport; contentType: string | null }) {
  const successColor =
    report.success_rate >= 90 ? "text-emerald-400" :
    report.success_rate >= 60 ? "text-amber-400" :
    "text-red-400";

  const progressW = `${Math.round(report.success_rate)}%`;

  return (
    <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-subtle)] p-4 space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-xs font-semibold uppercase tracking-widest text-[var(--color-text-muted)]">
          Collection Report
        </p>
        <div className="flex items-center gap-2">
          {contentType && (
            <span className="px-2 py-0.5 rounded-full text-[10px] bg-[var(--color-bg-overlay)] border border-[var(--color-border)] text-[var(--color-text-muted)] uppercase tracking-wide">
              {contentType}
            </span>
          )}
          <span className={cn("text-sm font-bold font-mono", successColor)}>
            {report.success_rate}%
          </span>
        </div>
      </div>

      {/* Progress bar */}
      <div className="h-1.5 w-full bg-[var(--color-bg-overlay)] rounded-full overflow-hidden">
        <div
          className={cn(
            "h-full rounded-full transition-all",
            report.success_rate >= 90 ? "bg-emerald-500" :
            report.success_rate >= 60 ? "bg-amber-500" :
            "bg-red-500"
          )}
          style={{ width: progressW }}
          role="progressbar"
          aria-valuenow={report.success_rate}
          aria-valuemin={0}
          aria-valuemax={100}
        />
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-3 gap-2 text-center">
        {[
          { label: "Requested", value: report.requested },
          { label: "Found",     value: report.found     },
          { label: "Stored",    value: report.stored    },
          { label: "Failed",    value: report.failed    },
          { label: "Selection", value: report.video_selection },
        ].map((item) => (
          <div key={item.label} className="rounded-lg bg-[var(--color-bg-overlay)] border border-[var(--color-border)] px-2 py-2">
            <p className="text-[10px] uppercase tracking-wide text-[var(--color-text-muted)]">{item.label}</p>
            <p className="text-sm font-mono font-semibold text-[var(--color-text-primary)] mt-0.5">{item.value}</p>
          </div>
        ))}
      </div>

      {report.errors.length > 0 && (
        <details className="mt-1">
          <summary className="text-[11px] text-amber-400 cursor-pointer hover:text-amber-300 select-none">
            {report.errors.length} error{report.errors.length > 1 ? "s" : ""} during collection
          </summary>
          <ul className="mt-2 space-y-1 max-h-32 overflow-y-auto">
            {report.errors.slice(0, 20).map((e, i) => (
              <li key={i} className="text-[10px] text-red-400 font-mono bg-red-950/30 rounded px-2 py-1 break-all">
                {e}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

/* ── Integrity Badge ─────────────────────────────────────────── */

function IntegrityBadge({ ok, label }: { ok: boolean | null; label: string }) {
  if (ok === null) return null;
  return (
    <span
      title={label}
      className={cn(
        "inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 text-[10px] font-medium",
        ok
          ? "bg-emerald-950/50 text-emerald-400 border border-emerald-500/20"
          : "bg-red-950/50 text-red-400 border border-red-500/20"
      )}
    >
      {ok ? <CheckCircle2 className="size-2.5" /> : <XCircle className="size-2.5" />}
      {label}
    </span>
  );
}

function videoIntegrity(video: ChannelVideo) {
  return {
    title:       !!video.title && video.title !== "(untitled)",
    thumb:       !!video.thumbnail_url,
    views:       video.view_count != null,
    likes:       video.like_count != null,
    comments:    video.comment_count != null,
    duration:    video.duration_seconds != null,
    date:        !!video.published_at,
    description: !!video.description,
  };
}

/* ── Title Intelligence Card ─────────────────────────────────── */

function TitleIntelCard({ analysis }: { analysis: ChannelAnalysis }) {
  const raw = analysis.raw_result as Record<string, any> | null;
  const intel = raw?.title_intelligence as Record<string, any> | undefined;
  if (!intel) return null;

  const patterns = (intel.pattern_distribution as Record<string, number>) ?? {};
  const patternEntries = Object.entries(patterns).sort((a, b) => b[1] - a[1]);

  return (
    <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-subtle)] p-4 space-y-3">
      <p className="text-xs font-semibold uppercase tracking-widest text-[var(--color-text-muted)]">
        Title Intelligence
      </p>
      <div className="grid grid-cols-2 gap-2">
        <StatCell label="Avg Curiosity"   value={`${intel.avg_curiosity_score ?? "—"}/10`} />
        <StatCell label="With Numbers"    value={String(intel.videos_with_numbers ?? "—")} />
        <StatCell label="With Questions"  value={String(intel.videos_with_questions ?? "—")} />
        <StatCell label="Patterns Found"  value={String(patternEntries.length)} />
      </div>
      {patternEntries.length > 0 && (
        <div className="flex flex-wrap gap-1.5 pt-1">
          {patternEntries.map(([p, count]) => (
            <span
              key={p}
              className="px-2 py-0.5 rounded-md bg-[var(--color-bg-overlay)] text-xs text-[var(--color-text-secondary)] border border-[var(--color-border)] capitalize"
            >
              {p} <span className="text-[var(--color-text-disabled)] ml-0.5 font-mono text-[10px]">{count}</span>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

/* ── Analysis Tab ────────────────────────────────────────────── */

function AnalysisTab({ analysis }: { analysis: ChannelAnalysis }) {
  return (
    <div className="space-y-4 mt-4">
      {/* Status + summary */}
      <Card padding="sm">
        <div className="px-1 flex items-center justify-between mb-4">
          <h2 className="text-sm font-semibold text-[var(--color-text-primary)] uppercase tracking-wide">
            Latest Analysis
          </h2>
          <StatusBadge status={analysis.status} type="analysis" />
        </div>

        {analysis.status === "completed" && analysis.summary && (
          <p className="text-sm text-[var(--color-text-secondary)] mb-4 leading-relaxed">
            {analysis.summary}
          </p>
        )}

        {analysis.status === "error" && analysis.error_message && (
          <p className="text-sm text-red-400">{analysis.error_message}</p>
        )}

        {analysis.status === "pending" && (
          <p className="text-sm text-[var(--color-text-muted)]">Analysis is queued and will run shortly.</p>
        )}

        <p className="mt-4 text-xs text-[var(--color-text-disabled)]">
          {relativeTime(analysis.created_at)}
        </p>
      </Card>

      {/* Collection report */}
      {analysis.collection_report && (
        <CollectionReportCard
          report={analysis.collection_report}
          contentType={analysis.content_type ?? null}
        />
      )}

      {/* Title intelligence */}
      <TitleIntelCard analysis={analysis} />

      {/* Stats */}
      {analysis.status === "completed" && (
        <div className="grid grid-cols-3 gap-3">
          <StatCell label="Videos Stored"  value={String(analysis.total_videos_analyzed)} />
          <StatCell label="Avg Views"      value={fmtNumber(analysis.avg_view_count ?? undefined)} />
          <StatCell
            label="Post Freq."
            value={
              analysis.posting_frequency_days != null
                ? `${analysis.posting_frequency_days.toFixed(1)}d`
                : "—"
            }
          />
        </div>
      )}
    </div>
  );
}

/* ── Video Card ──────────────────────────────────────────────── */

function VideoCard({ channelId, video }: { channelId: string; video: ChannelVideo }) {
  const router = useRouter();
  const duration = fmtDuration(video.duration_seconds);
  const integrity = videoIntegrity(video);
  const missingCount = Object.values(integrity).filter((v) => !v).length;

  return (
    <button
      type="button"
      onClick={() => router.push(`/channels/${channelId}/videos/${video.id}`)}
      className="group flex flex-col rounded-xl bg-[var(--color-bg-subtle)] border border-[var(--color-border)] overflow-hidden shadow-card hover:border-[var(--color-border-muted)] transition-all duration-150 text-left w-full"
    >
      {/* Thumbnail */}
      <div className="relative w-full aspect-video bg-[var(--color-bg-overlay)]">
        {video.thumbnail_url ? (
          <img
            src={video.thumbnail_url}
            alt=""
            loading="lazy"
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center">
            <Youtube className="size-8 text-[var(--color-text-disabled)]" aria-hidden="true" />
          </div>
        )}
        {duration && (
          <span className="absolute bottom-1.5 right-1.5 px-1.5 py-0.5 rounded bg-black/80 text-[10px] font-mono text-white leading-none">
            {duration}
          </span>
        )}
        {/* Integrity warning dot */}
        {missingCount > 0 && (
          <span className="absolute top-1.5 right-1.5 size-2 rounded-full bg-amber-400" title={`${missingCount} field(s) missing`} />
        )}
      </div>

      {/* Info */}
      <div className="flex flex-col gap-2 p-3 flex-1">
        <p className="text-xs font-medium text-[var(--color-text-primary)] line-clamp-2 leading-snug">
          {video.title}
        </p>

        {video.published_at && (
          <p className="text-[11px] text-[var(--color-text-disabled)]">
            {relativeTime(video.published_at)}
          </p>
        )}

        <div className="flex items-center gap-3 mt-auto pt-1">
          <span className="flex items-center gap-1 text-[11px] text-[var(--color-text-muted)]">
            <Eye className="size-3" aria-hidden="true" />
            {fmtNumber(video.view_count)}
          </span>
          <span className="flex items-center gap-1 text-[11px] text-[var(--color-text-muted)]">
            <ThumbsUp className="size-3" aria-hidden="true" />
            {fmtNumber(video.like_count)}
          </span>
          <span className="flex items-center gap-1 text-[11px] text-[var(--color-text-muted)]">
            <MessageSquare className="size-3" aria-hidden="true" />
            {fmtNumber(video.comment_count)}
          </span>
        </div>
      </div>
    </button>
  );
}

/* ── Video Grid ──────────────────────────────────────────────── */

function VideoGrid({ channelId, videos }: { channelId: string; videos: ChannelVideo[] }) {
  if (videos.length === 0) {
    return (
      <EmptyState
        icon={<Youtube className="size-8" />}
        title="No videos collected"
        description="Videos will appear here once analysis completes."
      />
    );
  }

  return (
    <div className="grid grid-cols-3 gap-4 p-5">
      {videos.map((v) => (
        <VideoCard key={v.id} channelId={channelId} video={v} />
      ))}
    </div>
  );
}

/* ── Database Tab ────────────────────────────────────────────── */

function DatabaseTab({ channelId, videos }: { channelId: string; videos: ChannelVideo[] }) {
  if (videos.length === 0) {
    return (
      <EmptyState
        icon={<Youtube className="size-8" />}
        title="No videos collected"
        description="Videos will appear here once analysis completes."
      />
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-[var(--color-border)]">
            <th className="px-4 py-2.5 text-left text-[10px] uppercase tracking-wide text-[var(--color-text-muted)]">Title</th>
            <th className="px-4 py-2.5 text-left text-[10px] uppercase tracking-wide text-[var(--color-text-muted)]">Integrity</th>
            <th className="px-4 py-2.5 text-center text-[10px] uppercase tracking-wide text-[var(--color-text-muted)]">Transcript</th>
            <th className="px-4 py-2.5 text-center text-[10px] uppercase tracking-wide text-[var(--color-text-muted)]">Scenes</th>
            <th className="px-4 py-2.5 text-center text-[10px] uppercase tracking-wide text-[var(--color-text-muted)]">Events</th>
          </tr>
        </thead>
        <tbody>
          {videos.map((v) => {
            const meta = v.metadata as Record<string, unknown> | null;
            const hasTranscript = !!(meta?.transcript_segments && (meta.transcript_segments as number) > 0);
            const hasScenes     = !!(meta?.scenes && (meta.scenes as number) > 0);
            const hasEvents     = !!(meta?.events && (meta.events as number) > 0);
            const intg = videoIntegrity(v);
            const missingFields = Object.entries(intg).filter(([, ok]) => !ok).map(([k]) => k);

            return (
              <tr
                key={v.id}
                className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-overlay)] transition-colors"
              >
                <td className="px-4 py-3 max-w-[220px]">
                  <Link
                    href={`/channels/${channelId}/videos/${v.id}`}
                    className="text-sm text-[var(--color-text-primary)] hover:text-[var(--color-accent)] transition-colors truncate block"
                  >
                    {v.title}
                  </Link>
                </td>
                <td className="px-4 py-3">
                  <div className="flex flex-wrap gap-1">
                    {missingFields.length === 0 ? (
                      <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] bg-emerald-950/50 text-emerald-400 border border-emerald-500/20">
                        <CheckCircle2 className="size-2.5" /> Complete
                      </span>
                    ) : (
                      missingFields.map((f) => (
                        <span
                          key={f}
                          className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] bg-amber-950/50 text-amber-400 border border-amber-500/20"
                        >
                          <AlertCircle className="size-2.5" /> {f}
                        </span>
                      ))
                    )}
                  </div>
                </td>
                <td className="px-4 py-3 text-center">
                  {hasTranscript
                    ? <CheckCircle2 className="size-4 text-emerald-400 mx-auto" />
                    : <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] bg-[var(--color-bg-overlay)] text-[var(--color-text-disabled)] border border-[var(--color-border)]">—</span>
                  }
                </td>
                <td className="px-4 py-3 text-center">
                  {hasScenes
                    ? <CheckCircle2 className="size-4 text-emerald-400 mx-auto" />
                    : <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] bg-[var(--color-bg-overlay)] text-[var(--color-text-disabled)] border border-[var(--color-border)]">—</span>
                  }
                </td>
                <td className="px-4 py-3 text-center">
                  {hasEvents
                    ? <CheckCircle2 className="size-4 text-emerald-400 mx-auto" />
                    : <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] bg-[var(--color-bg-overlay)] text-[var(--color-text-disabled)] border border-[var(--color-border)]">—</span>
                  }
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

/* ── Debug Tab ───────────────────────────────────────────────── */

function DebugTab({ analysis, videos }: { analysis: ChannelAnalysis | null; videos: ChannelVideo[] }) {
  const report = analysis?.collection_report;
  const raw = analysis?.raw_result;

  const fieldsPresence = videos.map((v) => videoIntegrity(v));
  const fieldNames = ["title", "thumb", "views", "likes", "comments", "duration", "date", "description"] as const;
  const fieldCounts: Record<string, number> = {};
  for (const f of fieldNames) {
    fieldCounts[f] = fieldsPresence.filter((p) => p[f]).length;
  }

  return (
    <div className="space-y-4 mt-4 p-1">
      <h2 className="text-sm font-semibold text-[var(--color-text-primary)] uppercase tracking-wide flex items-center gap-2">
        <Bug className="size-4 text-[var(--color-text-muted)]" />
        Channel Debug Panel
      </h2>

      {/* Field coverage */}
      <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-subtle)] p-4">
        <p className="text-[10px] uppercase tracking-widest text-[var(--color-text-muted)] mb-3">
          Field Coverage ({videos.length} videos)
        </p>
        <div className="grid grid-cols-4 gap-2">
          {fieldNames.map((f) => {
            const count = fieldCounts[f] ?? 0;
            const pct = videos.length ? Math.round(count / videos.length * 100) : 0;
            return (
              <div key={f} className="rounded-lg bg-[var(--color-bg-overlay)] border border-[var(--color-border)] px-3 py-2">
                <p className="text-[10px] uppercase tracking-wide text-[var(--color-text-muted)] capitalize">{f}</p>
                <p className={cn(
                  "text-sm font-mono font-semibold mt-0.5",
                  pct === 100 ? "text-emerald-400" : pct >= 80 ? "text-amber-400" : "text-red-400"
                )}>
                  {pct}%
                </p>
                <p className="text-[10px] text-[var(--color-text-disabled)]">{count}/{videos.length}</p>
              </div>
            );
          })}
        </div>
      </div>

      {/* Collection config */}
      {report && (
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-subtle)] p-4">
          <p className="text-[10px] uppercase tracking-widest text-[var(--color-text-muted)] mb-3">Collection Config</p>
          <div className="grid grid-cols-2 gap-x-8 gap-y-1.5 font-mono text-xs">
            {([
              ["Content type", report.content_type],
              ["Video selection", report.video_selection],
              ["Requested", String(report.requested)],
              ["Found by yt-dlp", String(report.found)],
              ["Downloaded", String(report.downloaded)],
              ["Stored in DB", String(report.stored)],
              ["Failed", String(report.failed)],
              ["Success rate", `${report.success_rate}%`],
            ] as [string, string][]).map(([k, v]) => (
              <div key={k} className="flex justify-between">
                <span className="text-[var(--color-text-muted)]">{k}</span>
                <span className="text-[var(--color-text-primary)] font-medium">{v}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Raw yt-dlp channel meta */}
      {!!raw?.channel_meta && (
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-subtle)] p-4">
          <p className="text-[10px] uppercase tracking-widest text-[var(--color-text-muted)] mb-3">Channel Meta (yt-dlp)</p>
          <pre className="text-[10px] font-mono text-[var(--color-text-secondary)] overflow-x-auto max-h-40 whitespace-pre-wrap break-all">
            {JSON.stringify(raw.channel_meta, null, 2)}
          </pre>
        </div>
      )}

      {/* Errors */}
      {report && report.errors.length > 0 && (
        <div className="rounded-xl border border-red-500/20 bg-red-950/20 p-4">
          <p className="text-[10px] uppercase tracking-widest text-red-400 mb-3">
            Collection Errors ({report.errors.length})
          </p>
          <ul className="space-y-1 max-h-48 overflow-y-auto">
            {report.errors.map((e, i) => (
              <li key={i} className="text-[10px] text-red-300 font-mono bg-red-950/30 rounded px-2 py-1 break-all">
                {e}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

/* ── Tab types ───────────────────────────────────────────────── */

type Tab = "latest" | "popular" | "overview" | "analysis" | "database" | "debug";

const TABS: { id: Tab; label: string }[] = [
  { id: "overview",  label: "Overview"      },
  { id: "latest",    label: "Latest Videos" },
  { id: "popular",   label: "Popular"       },
  { id: "analysis",  label: "Analysis"      },
  { id: "database",  label: "Database"      },
  { id: "debug",     label: "Debug"         },
];

/* ── Page ────────────────────────────────────────────────────── */

export default function ChannelDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { data: channel, isLoading, error, mutate } = useChannel(id);
  const { data: videosData, isLoading: videosLoading } = useChannelVideos(id);
  const [activeTab, setActiveTab] = useState<Tab>("latest");

  if (isLoading) {
    return (
      <PageContent>
        <div className="mb-6">
          <div className="h-5 w-32 rounded bg-[var(--color-bg-overlay)] animate-pulse" />
        </div>
        <TableSkeleton rows={6} cols={5} />
      </PageContent>
    );
  }

  if (error) {
    return (
      <PageContent>
        <ErrorState message={error.message} onRetry={() => mutate()} />
      </PageContent>
    );
  }

  if (!channel) return null;

  const videos        = videosData?.items ?? [];
  const popularVideos = [...videos].sort((a, b) => (b.view_count ?? 0) - (a.view_count ?? 0));

  const viewCounts    = videos.map((v) => v.view_count ?? 0).filter(Boolean);
  const likeCounts    = videos.map((v) => v.like_count ?? 0).filter(Boolean);
  const commentCounts = videos.map((v) => v.comment_count ?? 0).filter(Boolean);
  const avgViews      = viewCounts.length    ? avg(viewCounts)    : null;
  const avgLikes      = likeCounts.length    ? avg(likeCounts)    : null;
  const avgComments   = commentCounts.length ? avg(commentCounts) : null;

  const analysis   = channel.latest_analysis;
  const uploadFreq = analysis?.posting_frequency_days;
  const report     = analysis?.collection_report;

  return (
    <PageContent>
      <Link
        href="/channels"
        className="inline-flex items-center gap-1.5 text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text-primary)] transition-colors mb-6"
      >
        <ArrowLeft className="size-3.5" aria-hidden="true" />
        All channels
      </Link>

      <PageHeader
        title={channel.name ?? channel.handle ?? "Channel"}
        description={channel.url}
        action={
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" onClick={() => mutate()}>
              <RefreshCw className="size-3.5" aria-hidden="true" />
              Refresh
            </Button>
            <a href={channel.url} target="_blank" rel="noopener noreferrer">
              <Button variant="secondary" size="sm">
                <ExternalLink className="size-3.5" aria-hidden="true" />
                Open channel
              </Button>
            </a>
          </div>
        }
      />

      {/* Channel meta card */}
      <Card padding="sm" className="mb-6">
        <div className="px-1 flex flex-wrap items-start gap-6">
          <div className="flex items-center gap-3">
            <div className="flex size-10 items-center justify-center rounded-xl bg-[var(--color-bg-overlay)] border border-[var(--color-border)] shrink-0">
              <Youtube className="size-5 text-red-400" aria-hidden="true" />
            </div>
            <div>
              <p className="font-semibold text-[var(--color-text-primary)]">
                {channel.name ?? channel.handle ?? "—"}
              </p>
              <p className="text-xs text-[var(--color-text-muted)]">{channel.handle ?? ""}</p>
            </div>
          </div>

          <div className="flex flex-wrap gap-4 ml-auto">
            <MetaItem label="Subscribers" value={fmtNumber(channel.subscriber_count)} />
            <MetaItem label="Videos"      value={fmtNumber(channel.video_count)}       />
            <MetaItem label="Platform"    value={channel.platform}                     />
            <MetaItem label="Added"       value={relativeTime(channel.created_at)}     />
            {analysis?.content_type && (
              <MetaItem label="Content Type" value={analysis.content_type} />
            )}
            <div className="flex flex-col gap-1">
              <span className="text-[10px] uppercase tracking-wide text-[var(--color-text-muted)]">Status</span>
              <StatusBadge status={channel.status} type="channel" />
            </div>
          </div>
        </div>

        {channel.description && (
          <p className="mt-4 text-sm text-[var(--color-text-secondary)] leading-relaxed px-1 border-t border-[var(--color-border)] pt-4">
            {channel.description}
          </p>
        )}
      </Card>

      {/* Collection report inline banner (if available) */}
      {report && (
        <div className="mb-4">
          <CollectionReportCard report={report} contentType={analysis?.content_type ?? null} />
        </div>
      )}

      {/* Top metrics row */}
      <div className="grid grid-cols-6 gap-3 mb-6">
        <MetricCard label="Subscribers"      value={fmtNumber(channel.subscriber_count)} />
        <MetricCard label="Collected"        value={videos.length ? String(videos.length) : "—"} sub={report ? `of ${report.requested} requested` : undefined} />
        <MetricCard label="Avg Views"        value={fmtNumber(avgViews)}    />
        <MetricCard label="Avg Likes"        value={fmtNumber(avgLikes)}    />
        <MetricCard label="Avg Comments"     value={fmtNumber(avgComments)} />
        <MetricCard
          label="Upload Freq."
          value={uploadFreq != null ? `${uploadFreq.toFixed(1)}d` : "—"}
          sub={uploadFreq != null ? "avg days between posts" : undefined}
        />
      </div>

      {/* Tabs */}
      <div className="border-b border-[var(--color-border)] mb-0">
        <nav className="flex gap-0" aria-label="Channel tabs">
          {TABS.map((tab) => {
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={cn(
                  "px-4 py-2.5 text-sm font-medium transition-colors relative",
                  active
                    ? "text-[var(--color-text-primary)]"
                    : "text-[var(--color-text-muted)] hover:text-[var(--color-text-secondary)]"
                )}
                aria-selected={active}
                role="tab"
              >
                {tab.label}
                {active && (
                  <span
                    className="absolute bottom-0 left-0 right-0 h-[2px] bg-[var(--color-accent)]"
                    aria-hidden="true"
                  />
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Tab panels */}
      <div role="tabpanel">

        {/* Overview */}
        {activeTab === "overview" && (
          <Card padding="sm" className="mt-4">
            <div className="px-1">
              {channel.description ? (
                <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed mb-6">
                  {channel.description}
                </p>
              ) : (
                <p className="text-sm text-[var(--color-text-muted)] mb-6">No channel description available.</p>
              )}
              <div className="grid grid-cols-3 gap-3">
                <StatCell label="Subscribers"     value={fmtNumber(channel.subscriber_count)} />
                <StatCell label="Videos Collected" value={videos.length ? String(videos.length) : "—"} />
                <StatCell label="Platform"        value={channel.platform} />
                <StatCell label="Avg Views"        value={fmtNumber(avgViews)}    />
                <StatCell label="Avg Likes"        value={fmtNumber(avgLikes)}    />
                <StatCell label="Avg Comments"     value={fmtNumber(avgComments)} />
              </div>
            </div>
          </Card>
        )}

        {/* Latest Videos */}
        {activeTab === "latest" && (
          <Card padding="sm" className="mt-4 !p-0">
            <div className="px-5 py-3 border-b border-[var(--color-border)] flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[var(--color-text-primary)]">Latest Videos</h2>
              <span className="text-xs text-[var(--color-text-muted)] font-mono">
                {videosLoading ? "loading…" : `${videos.length} collected`}
              </span>
            </div>
            {videosLoading ? (
              <div className="p-5"><TableSkeleton rows={3} cols={3} /></div>
            ) : (
              <VideoGrid channelId={channel.id} videos={videos} />
            )}
          </Card>
        )}

        {/* Popular Videos */}
        {activeTab === "popular" && (
          <Card padding="sm" className="mt-4 !p-0">
            <div className="px-5 py-3 border-b border-[var(--color-border)] flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[var(--color-text-primary)]">Popular Videos</h2>
              <span className="text-xs text-[var(--color-text-muted)] font-mono">
                {videosLoading ? "loading…" : `${popularVideos.length} collected`}
              </span>
            </div>
            {videosLoading ? (
              <div className="p-5"><TableSkeleton rows={3} cols={3} /></div>
            ) : (
              <VideoGrid channelId={channel.id} videos={popularVideos} />
            )}
          </Card>
        )}

        {/* Analysis */}
        {activeTab === "analysis" && (
          analysis ? (
            <AnalysisTab analysis={analysis} />
          ) : (
            <Card padding="sm" className="mt-4">
              <p className="text-sm text-[var(--color-text-muted)]">No analysis yet.</p>
            </Card>
          )
        )}

        {/* Database */}
        {activeTab === "database" && (
          <Card padding="sm" className="mt-4 !p-0">
            <div className="px-5 py-3 border-b border-[var(--color-border)] flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[var(--color-text-primary)]">Video Database</h2>
              <span className="text-xs text-[var(--color-text-muted)] font-mono">
                {videosLoading ? "loading…" : `${videos.length} videos`}
              </span>
            </div>
            {videosLoading ? (
              <div className="p-5"><TableSkeleton rows={5} cols={5} /></div>
            ) : (
              <DatabaseTab channelId={channel.id} videos={videos} />
            )}
          </Card>
        )}

        {/* Debug */}
        {activeTab === "debug" && (
          <Card padding="sm" className="mt-4">
            <DebugTab analysis={analysis ?? null} videos={videos} />
          </Card>
        )}
      </div>
    </PageContent>
  );
}
