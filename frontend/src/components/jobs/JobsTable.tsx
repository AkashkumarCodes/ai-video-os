"use client";

import { useState } from "react";
import { RotateCcw, Cpu, MoreHorizontal, Eye, XCircle, Trash2 } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { Badge } from "@/components/ui/Badge";
import { EmptyState } from "@/components/ui/EmptyState";
import { TableSkeleton } from "@/components/ui/Loading";
import { ErrorState } from "@/components/ui/ErrorState";
import { ConfirmModal } from "@/components/ui/ConfirmModal";
import { jobsApi } from "@/lib/api/jobs";
import { toast } from "@/components/ui/Toast";
import { shortId, relativeTime, cn } from "@/lib/utils";
import type { Job, JobStatus } from "@/types";

interface JobsTableProps {
  jobs: Job[];
  loading?: boolean;
  error?: Error;
  onRetry?: (jobId: string) => void;
  onRefresh?: () => void;
  showProject?: boolean;
}

const stagger = { animate: { transition: { staggerChildren: 0.04 } } };
const row = {
  initial: { opacity: 0, y: 4 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.18, ease: "easeOut" },
};

/* ── Row action menu ─────────────────────────────────────────── */

interface JobMenuProps {
  job: Job;
  onRefresh: () => void;
}

function JobMenu({ job, onRefresh }: JobMenuProps) {
  const [open, setOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [working, setWorking] = useState(false);

  const canCancel = job.status === "pending" || job.status === "running";
  const canRetry  = job.status === "failed";
  const canDelete = job.status !== "running";

  async function handleRetry() {
    setOpen(false);
    setWorking(true);
    try {
      await jobsApi.retry(job.id);
      toast("Job queued for retry", "success");
      onRefresh();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Retry failed", "error");
    } finally { setWorking(false); }
  }

  async function handleCancel() {
    setWorking(true);
    try {
      await jobsApi.cancel(job.id);
      toast("Job cancelled", "success");
      onRefresh();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Cancel failed", "error");
    } finally { setWorking(false); setConfirmCancel(false); }
  }

  async function handleDelete() {
    setWorking(true);
    try {
      await jobsApi.delete(job.id);
      toast("Job deleted", "success");
      onRefresh();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Delete failed", "error");
    } finally { setWorking(false); setConfirmDelete(false); }
  }

  return (
    <>
      <div className="relative">
        <button
          type="button"
          onClick={(e) => { e.stopPropagation(); setOpen((v) => !v); }}
          disabled={working}
          className={cn(
            "p-1.5 rounded-md transition-colors opacity-0 group-hover:opacity-100",
            "text-[var(--color-text-disabled)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-overlay)]",
            "disabled:opacity-30 disabled:cursor-not-allowed"
          )}
          aria-label="Job actions"
        >
          <MoreHorizontal className="size-4" />
        </button>

        {open && (
          <>
            <div className="fixed inset-0 z-10" onClick={() => setOpen(false)} aria-hidden="true" />
            <div className="absolute right-0 top-7 z-20 w-40 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-subtle)] shadow-2xl py-1">
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-overlay)] hover:text-[var(--color-text-primary)] transition-colors"
              >
                <Eye className="size-3.5" /> View
              </button>
              {canRetry && (
                <button
                  type="button"
                  onClick={handleRetry}
                  className="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-overlay)] hover:text-[var(--color-text-primary)] transition-colors"
                >
                  <RotateCcw className="size-3.5" /> Retry
                </button>
              )}
              {canCancel && (
                <button
                  type="button"
                  onClick={() => { setOpen(false); setConfirmCancel(true); }}
                  className="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-amber-400 hover:bg-amber-950/40 transition-colors"
                >
                  <XCircle className="size-3.5" /> Cancel
                </button>
              )}
              {canDelete && (
                <>
                  <div className="my-1 border-t border-[var(--color-border)]" />
                  <button
                    type="button"
                    onClick={() => { setOpen(false); setConfirmDelete(true); }}
                    className="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-red-400 hover:bg-red-950/40 transition-colors"
                  >
                    <Trash2 className="size-3.5" /> Delete
                  </button>
                </>
              )}
            </div>
          </>
        )}
      </div>

      <ConfirmModal
        open={confirmCancel}
        title="Cancel job?"
        description={`Cancel job ${shortId(job.id)} (${job.type.replace(/_/g, " ")})?`}
        confirmLabel="Cancel Job"
        danger
        loading={working}
        onConfirm={handleCancel}
        onCancel={() => setConfirmCancel(false)}
      />
      <ConfirmModal
        open={confirmDelete}
        title="Delete job?"
        description={`Permanently delete job ${shortId(job.id)} and all its logs?`}
        confirmLabel="Delete"
        danger
        loading={working}
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(false)}
      />
    </>
  );
}

/* ── Bulk actions bar ────────────────────────────────────────── */

interface JobBulkBarProps {
  selected: Set<string>;
  jobs: Job[];
  onClear: () => void;
  onRefresh: () => void;
}

function JobBulkBar({ selected, jobs, onClear, onRefresh }: JobBulkBarProps) {
  const [working, setWorking] = useState(false);
  const [confirmBulkDelete, setConfirmBulkDelete] = useState(false);

  if (selected.size === 0) return null;

  const selectedJobs = jobs.filter((j) => selected.has(j.id));
  const failedSelected = selectedJobs.filter((j) => j.status === "failed");
  const completedSelected = selectedJobs.filter((j) => j.status === "completed");
  const deletableSelected = selectedJobs.filter((j) => j.status !== "running");

  async function handleRetryFailed() {
    setWorking(true);
    let ok = 0; let fail = 0;
    for (const j of failedSelected) {
      try { await jobsApi.retry(j.id); ok++; }
      catch { fail++; }
    }
    setWorking(false);
    toast(`Retried ${ok} job${ok !== 1 ? "s" : ""}${fail ? `, ${fail} failed` : ""}`, fail ? "error" : "success");
    onClear(); onRefresh();
  }

  async function handleBulkDelete() {
    setWorking(true);
    let ok = 0; let fail = 0;
    for (const j of deletableSelected) {
      try { await jobsApi.delete(j.id); ok++; }
      catch { fail++; }
    }
    setWorking(false);
    setConfirmBulkDelete(false);
    toast(`Deleted ${ok} job${ok !== 1 ? "s" : ""}${fail ? `, ${fail} failed` : ""}`, fail ? "error" : "success");
    onClear(); onRefresh();
  }

  return (
    <>
      <div className="flex items-center gap-2 px-4 py-2.5 border-b border-[var(--color-border)] bg-[var(--color-bg-overlay)]">
        <span className="text-xs text-[var(--color-text-muted)] font-mono mr-1">
          {selected.size} selected
        </span>
        {failedSelected.length > 0 && (
          <button
            type="button"
            onClick={handleRetryFailed}
            disabled={working}
            className="h-7 px-2.5 rounded-md text-xs font-medium border border-[var(--color-border)] bg-[var(--color-bg-subtle)] text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] disabled:opacity-40 transition-colors"
          >
            Retry Failed ({failedSelected.length})
          </button>
        )}
        {completedSelected.length > 0 && (
          <button
            type="button"
            onClick={() => setConfirmBulkDelete(true)}
            disabled={working}
            className="h-7 px-2.5 rounded-md text-xs font-medium border border-red-500/30 bg-red-950/40 text-red-400 hover:bg-red-950/60 disabled:opacity-40 transition-colors"
          >
            Delete Completed ({completedSelected.length})
          </button>
        )}
        {deletableSelected.length > 0 && completedSelected.length === 0 && (
          <button
            type="button"
            onClick={() => setConfirmBulkDelete(true)}
            disabled={working}
            className="h-7 px-2.5 rounded-md text-xs font-medium border border-red-500/30 bg-red-950/40 text-red-400 hover:bg-red-950/60 disabled:opacity-40 transition-colors"
          >
            Delete Selected ({deletableSelected.length})
          </button>
        )}
        <button type="button" onClick={onClear} className="ml-auto text-xs text-[var(--color-text-disabled)] hover:text-[var(--color-text-muted)] transition-colors">
          Clear
        </button>
      </div>

      <ConfirmModal
        open={confirmBulkDelete}
        title={`Delete ${deletableSelected.length} job${deletableSelected.length !== 1 ? "s" : ""}?`}
        description="Selected jobs and their logs will be permanently deleted."
        confirmLabel="Delete All"
        danger
        loading={working}
        onConfirm={handleBulkDelete}
        onCancel={() => setConfirmBulkDelete(false)}
      />
    </>
  );
}

/* ── Table ───────────────────────────────────────────────────── */

export function JobsTable({ jobs, loading, error, onRetry, onRefresh, showProject = false }: JobsTableProps) {
  const [selected, setSelected] = useState<Set<string>>(new Set());

  function toggleRow(id: string) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }

  function toggleAll() {
    setSelected((prev) =>
      prev.size === jobs.length ? new Set() : new Set(jobs.map((j) => j.id))
    );
  }

  if (loading) return <TableSkeleton rows={5} cols={showProject ? 6 : 5} />;
  if (error) return <ErrorState message={error.message} onRetry={onRefresh} />;
  if (jobs.length === 0)
    return (
      <EmptyState
        icon={<Cpu className="size-10" />}
        title="No jobs yet"
        description="Jobs will appear here once you start queuing work."
      />
    );

  const allSelected = selected.size === jobs.length && jobs.length > 0;

  return (
    <>
      <JobBulkBar
        selected={selected}
        jobs={jobs}
        onClear={() => setSelected(new Set())}
        onRefresh={() => onRefresh?.()}
      />
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[var(--color-border)] bg-[var(--color-bg-base)]">
              <th className="px-4 py-3 w-8">
                <input
                  type="checkbox"
                  checked={allSelected}
                  onChange={toggleAll}
                  className="rounded border-[var(--color-border)] accent-[var(--color-accent)]"
                  aria-label="Select all"
                />
              </th>
              <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">ID</th>
              <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">Type</th>
              <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">Status</th>
              <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">Retries</th>
              <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">Updated</th>
              <th className="px-4 py-3 text-right text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium"></th>
            </tr>
          </thead>
          <AnimatePresence initial={false}>
            <motion.tbody variants={stagger} animate="animate">
              {jobs.map((job) => {
                const isSelected = selected.has(job.id);
                return (
                  <motion.tr
                    key={job.id}
                    variants={row}
                    className={cn(
                      "border-b border-[var(--color-border)] hover:bg-[var(--color-bg-overlay)] transition-colors duration-100 group",
                      isSelected && "bg-[var(--color-bg-overlay)]"
                    )}
                  >
                    <td className="px-4 py-3 w-8">
                      <input
                        type="checkbox"
                        checked={isSelected}
                        onChange={() => toggleRow(job.id)}
                        className="rounded border-[var(--color-border)] accent-[var(--color-accent)]"
                        aria-label={`Select job ${shortId(job.id)}`}
                      />
                    </td>
                    <td className="px-4 py-3">
                      <span className="font-mono text-xs text-[var(--color-text-muted)]">
                        {shortId(job.id)}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-[var(--color-text-primary)] font-medium">
                      {job.type.replace(/_/g, " ")}
                    </td>
                    <td className="px-4 py-3">
                      <Badge label={job.status} variant="job" status={job.status as JobStatus} />
                    </td>
                    <td className="px-4 py-3 text-[var(--color-text-secondary)]">
                      {job.retry_count}/{job.max_retries}
                    </td>
                    <td className="px-4 py-3 text-xs text-[var(--color-text-muted)]">
                      {relativeTime(job.updated_at)}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <JobMenu job={job} onRefresh={() => onRefresh?.()} />
                    </td>
                  </motion.tr>
                );
              })}
            </motion.tbody>
          </AnimatePresence>
        </table>
      </div>
    </>
  );
}
