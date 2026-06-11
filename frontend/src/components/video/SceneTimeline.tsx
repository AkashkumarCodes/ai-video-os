"use client";

import { motion } from "framer-motion";
import { Film } from "lucide-react";
import { EmptyState } from "@/components/ui/EmptyState";
import { TableSkeleton } from "@/components/ui/Loading";
import { ErrorState } from "@/components/ui/ErrorState";
import type { VideoScene } from "@/types";

function fmtTime(s: number): string {
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

interface SceneTimelineProps {
  scenes: VideoScene[];
  totalDuration?: number;
  loading?: boolean;
  error?: Error;
  onRefresh?: () => void;
}

export function SceneTimeline({
  scenes,
  totalDuration,
  loading,
  error,
  onRefresh,
}: SceneTimelineProps) {
  if (loading) return <TableSkeleton rows={5} cols={4} />;
  if (error) return <ErrorState message={error.message} onRetry={onRefresh} />;
  if (scenes.length === 0)
    return (
      <EmptyState
        icon={<Film className="size-8" />}
        title="No scenes detected"
        description="Trigger analysis on this video to detect scene cuts."
      />
    );

  const maxEnd = totalDuration ?? Math.max(...scenes.map((s) => s.end_time));

  return (
    <div className="space-y-3">
      {/* Visual timeline bar */}
      <div className="relative h-3 rounded-full bg-[var(--color-bg-overlay)] overflow-hidden">
        {scenes.map((scene, i) => {
          const left = (scene.start_time / maxEnd) * 100;
          const width = ((scene.end_time - scene.start_time) / maxEnd) * 100;
          const hue = (i * 47) % 360;
          return (
            <div
              key={scene.id}
              className="absolute top-0 h-full opacity-70"
              style={{
                left: `${left}%`,
                width: `${Math.max(width, 0.3)}%`,
                background: `hsl(${hue} 60% 50%)`,
              }}
              title={`Scene ${scene.scene_index + 1}: ${fmtTime(scene.start_time)} – ${fmtTime(scene.end_time)}`}
            />
          );
        })}
      </div>

      {/* Scene rows */}
      <div className="overflow-y-auto max-h-[400px] divide-y divide-[var(--color-border)]">
        {scenes.map((scene, i) => {
          const duration = scene.end_time - scene.start_time;
          return (
            <motion.div
              key={scene.id}
              initial={{ opacity: 0, x: -4 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.15, delay: Math.min(i * 0.015, 0.3) }}
              className="flex items-center gap-4 px-3 py-2 hover:bg-[var(--color-bg-overlay)] transition-colors"
            >
              <span className="font-mono text-xs text-[var(--color-text-muted)] w-6 text-right shrink-0">
                {scene.scene_index + 1}
              </span>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs text-[var(--color-text-secondary)]">
                    {fmtTime(scene.start_time)}
                  </span>
                  <span className="text-[10px] text-[var(--color-text-disabled)]">→</span>
                  <span className="font-mono text-xs text-[var(--color-text-secondary)]">
                    {fmtTime(scene.end_time)}
                  </span>
                </div>
                {scene.scene_type && (
                  <p className="text-[11px] text-[var(--color-text-muted)] mt-0.5">
                    {scene.scene_type}
                  </p>
                )}
              </div>
              <span className="font-mono text-xs text-[var(--color-text-muted)] shrink-0">
                {duration.toFixed(1)}s
              </span>
            </motion.div>
          );
        })}
      </div>

      <p className="text-xs text-[var(--color-text-disabled)] text-right">
        {scenes.length} scenes · {fmtTime(maxEnd)} total
      </p>
    </div>
  );
}
