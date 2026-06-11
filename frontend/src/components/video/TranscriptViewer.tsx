"use client";

import { motion } from "framer-motion";
import { FileText } from "lucide-react";
import { EmptyState } from "@/components/ui/EmptyState";
import { TableSkeleton } from "@/components/ui/Loading";
import { ErrorState } from "@/components/ui/ErrorState";
import type { VideoTranscriptSegment } from "@/types";

function fmtTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  const ms = Math.round((seconds % 1) * 10);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${ms}`;
}

interface TranscriptViewerProps {
  segments: VideoTranscriptSegment[];
  loading?: boolean;
  error?: Error;
  onRefresh?: () => void;
}

export function TranscriptViewer({
  segments,
  loading,
  error,
  onRefresh,
}: TranscriptViewerProps) {
  if (loading) return <TableSkeleton rows={8} cols={3} />;
  if (error) return <ErrorState message={error.message} onRetry={onRefresh} />;
  if (segments.length === 0)
    return (
      <EmptyState
        icon={<FileText className="size-8" />}
        title="No transcript yet"
        description="Trigger analysis on this video to generate a transcript."
      />
    );

  return (
    <div className="overflow-y-auto max-h-[560px] divide-y divide-[var(--color-border)]">
      {segments.map((seg, i) => (
        <motion.div
          key={seg.id}
          initial={{ opacity: 0, y: 3 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.15, delay: Math.min(i * 0.01, 0.3) }}
          className="px-4 py-2.5 hover:bg-[var(--color-bg-overlay)] transition-colors"
        >
          <div className="flex items-start gap-3">
            <span className="font-mono text-[11px] text-[var(--color-text-muted)] shrink-0 pt-0.5 w-14">
              {fmtTime(seg.start_time)}
            </span>
            <p className="text-sm text-[var(--color-text-secondary)] leading-relaxed flex-1">
              {seg.text}
            </p>
            {seg.confidence != null && (
              <span className="font-mono text-[11px] text-[var(--color-text-disabled)] shrink-0 pt-0.5">
                {(seg.confidence * 100).toFixed(0)}%
              </span>
            )}
          </div>
        </motion.div>
      ))}
    </div>
  );
}
