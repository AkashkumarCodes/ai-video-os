"use client";

import { RotateCcw, Cpu } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { TableSkeleton } from "@/components/ui/Loading";
import { ErrorState } from "@/components/ui/ErrorState";
import { shortId, relativeTime } from "@/lib/utils";
import type { Job, JobStatus } from "@/types";

interface JobsTableProps {
  jobs: Job[];
  loading?: boolean;
  error?: Error;
  onRetry?: (jobId: string) => void;
  onRefresh?: () => void;
  showProject?: boolean;
}

const stagger = {
  animate: { transition: { staggerChildren: 0.04 } },
};

const row = {
  initial: { opacity: 0, y: 4 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.18, ease: "easeOut" },
};

export function JobsTable({
  jobs,
  loading,
  error,
  onRetry,
  onRefresh,
  showProject = false,
}: JobsTableProps) {
  if (loading) return <TableSkeleton rows={5} cols={showProject ? 6 : 5} />;
  if (error)
    return <ErrorState message={error.message} onRetry={onRefresh} />;
  if (jobs.length === 0)
    return (
      <EmptyState
        icon={<Cpu className="size-10" />}
        title="No jobs yet"
        description="Jobs will appear here once you start queuing work."
      />
    );

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-[var(--color-border)] bg-[var(--color-bg-base)]">
            <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">
              ID
            </th>
            <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">
              Type
            </th>
            <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">
              Status
            </th>
            <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">
              Retries
            </th>
            <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">
              Updated
            </th>
            {onRetry && (
              <th className="px-4 py-3 text-right text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">
                Actions
              </th>
            )}
          </tr>
        </thead>
        <AnimatePresence initial={false}>
          <motion.tbody variants={stagger} animate="animate">
            {jobs.map((job) => (
              <motion.tr
                key={job.id}
                variants={row}
                className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-overlay)] transition-colors duration-100 group"
              >
                <td className="px-4 py-3">
                  <span className="font-mono text-xs text-[var(--color-text-muted)]">
                    {shortId(job.id)}
                  </span>
                </td>
                <td className="px-4 py-3 text-[var(--color-text-primary)] font-medium">
                  {job.type.replace(/_/g, " ")}
                </td>
                <td className="px-4 py-3">
                  <Badge
                    label={job.status}
                    variant="job"
                    status={job.status as JobStatus}
                  />
                </td>
                <td className="px-4 py-3 text-[var(--color-text-secondary)]">
                  {job.retry_count}/{job.max_retries}
                </td>
                <td className="px-4 py-3 text-xs text-[var(--color-text-muted)]">
                  {relativeTime(job.updated_at)}
                </td>
                {onRetry && (
                  <td className="px-4 py-3 text-right">
                    {job.status === "failed" && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => onRetry(job.id)}
                        className="opacity-0 group-hover:opacity-100 transition-opacity"
                        aria-label={`Retry job ${shortId(job.id)}`}
                      >
                        <RotateCcw className="size-3.5" aria-hidden="true" />
                        Retry
                      </Button>
                    )}
                  </td>
                )}
              </motion.tr>
            ))}
          </motion.tbody>
        </AnimatePresence>
      </table>
    </div>
  );
}
