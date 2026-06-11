"use client";

import { motion } from "framer-motion";
import { Zap } from "lucide-react";
import { EmptyState } from "@/components/ui/EmptyState";
import { TableSkeleton } from "@/components/ui/Loading";
import { ErrorState } from "@/components/ui/ErrorState";
import { cn } from "@/lib/utils";
import type { VideoEvent, VideoEventType } from "@/types";

function fmtTime(s: number): string {
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

const EVENT_STYLES: Record<VideoEventType, { dot: string; bg: string; text: string; border: string }> = {
  HOOK:           { dot: "bg-violet-400", bg: "bg-violet-950/60", text: "text-violet-300", border: "border-violet-500/20" },
  PAYOFF:         { dot: "bg-emerald-400", bg: "bg-emerald-950/60", text: "text-emerald-300", border: "border-emerald-500/20" },
  CUT:            { dot: "bg-slate-400", bg: "bg-slate-800/60", text: "text-slate-300", border: "border-slate-500/20" },
  CTA:            { dot: "bg-amber-400", bg: "bg-amber-950/60", text: "text-amber-300", border: "border-amber-500/20" },
  TRANSITION:     { dot: "bg-blue-400", bg: "bg-blue-950/60", text: "text-blue-300", border: "border-blue-500/20" },
  JOKE:           { dot: "bg-yellow-400", bg: "bg-yellow-950/60", text: "text-yellow-300", border: "border-yellow-500/20" },
  SURPRISE:       { dot: "bg-pink-400", bg: "bg-pink-950/60", text: "text-pink-300", border: "border-pink-500/20" },
  EMOTIONAL_PEAK: { dot: "bg-rose-400", bg: "bg-rose-950/60", text: "text-rose-300", border: "border-rose-500/20" },
};

const ALL_EVENT_TYPES: VideoEventType[] = [
  "HOOK", "PAYOFF", "CUT", "CTA", "TRANSITION", "JOKE", "SURPRISE", "EMOTIONAL_PEAK",
];

function EventBadge({ type }: { type: VideoEventType }) {
  const s = EVENT_STYLES[type] ?? EVENT_STYLES.CUT;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium border",
        s.bg, s.text, s.border
      )}
    >
      <span className={cn("size-1.5 rounded-full shrink-0", s.dot)} />
      {type}
    </span>
  );
}

interface EventTimelineProps {
  events: VideoEvent[];
  loading?: boolean;
  error?: Error;
  onRefresh?: () => void;
  activeFilter?: VideoEventType | null;
  onFilterChange?: (t: VideoEventType | null) => void;
}

export function EventTimeline({
  events,
  loading,
  error,
  onRefresh,
  activeFilter,
  onFilterChange,
}: EventTimelineProps) {
  if (loading) return <TableSkeleton rows={6} cols={3} />;
  if (error) return <ErrorState message={error.message} onRetry={onRefresh} />;

  const visible = activeFilter
    ? events.filter((e) => e.event_type === activeFilter)
    : events;

  return (
    <div className="space-y-3">
      {/* Filter chips */}
      <div className="flex flex-wrap gap-1.5">
        <button
          onClick={() => onFilterChange?.(null)}
          className={cn(
            "px-2.5 py-0.5 rounded-full text-[11px] font-medium border transition-colors",
            !activeFilter
              ? "bg-[var(--color-accent)] text-white border-transparent"
              : "bg-[var(--color-bg-overlay)] text-[var(--color-text-muted)] border-[var(--color-border)] hover:text-[var(--color-text-primary)]"
          )}
        >
          All ({events.length})
        </button>
        {ALL_EVENT_TYPES.filter((t) => events.some((e) => e.event_type === t)).map((t) => {
          const count = events.filter((e) => e.event_type === t).length;
          const s = EVENT_STYLES[t];
          return (
            <button
              key={t}
              onClick={() => onFilterChange?.(activeFilter === t ? null : t)}
              className={cn(
                "inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium border transition-colors",
                activeFilter === t ? `${s.bg} ${s.text} ${s.border}` : "bg-[var(--color-bg-overlay)] text-[var(--color-text-muted)] border-[var(--color-border)] hover:text-[var(--color-text-primary)]"
              )}
            >
              <span className={cn("size-1.5 rounded-full", s.dot)} />
              {t} ({count})
            </button>
          );
        })}
      </div>

      {visible.length === 0 ? (
        <EmptyState
          icon={<Zap className="size-8" />}
          title="No events"
          description={activeFilter ? `No ${activeFilter} events detected.` : "Trigger analysis to detect events."}
        />
      ) : (
        <div className="overflow-y-auto max-h-[480px] divide-y divide-[var(--color-border)]">
          {visible.map((ev, i) => (
            <motion.div
              key={ev.id}
              initial={{ opacity: 0, x: -3 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.12, delay: Math.min(i * 0.01, 0.25) }}
              className="flex items-start gap-3 px-3 py-2.5 hover:bg-[var(--color-bg-overlay)] transition-colors"
            >
              <span className="font-mono text-xs text-[var(--color-text-muted)] w-14 shrink-0 pt-0.5">
                {fmtTime(ev.timestamp)}
              </span>
              <div className="flex-1 min-w-0">
                <EventBadge type={ev.event_type as VideoEventType} />
                {ev.metadata && Object.keys(ev.metadata).length > 0 && (
                  <p className="text-[11px] text-[var(--color-text-muted)] mt-1 truncate">
                    {(ev.metadata as any).text ?? (ev.metadata as any).keyword_count != null
                      ? `${(ev.metadata as any).keyword_count} keywords`
                      : JSON.stringify(ev.metadata).slice(0, 80)}
                  </p>
                )}
              </div>
              {ev.confidence != null && (
                <span className="font-mono text-[11px] text-[var(--color-text-disabled)] shrink-0 pt-0.5">
                  {Math.round(ev.confidence * 100)}%
                </span>
              )}
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
}
