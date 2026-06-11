"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Youtube, MoreHorizontal, Eye, RefreshCw, Trash2, PlayCircle } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { EmptyState } from "@/components/ui/EmptyState";
import { TableSkeleton } from "@/components/ui/Loading";
import { ErrorState } from "@/components/ui/ErrorState";
import { ConfirmModal } from "@/components/ui/ConfirmModal";
import { channelsApi } from "@/lib/api/channels";
import { toast } from "@/components/ui/Toast";
import { shortId, relativeTime, cn } from "@/lib/utils";
import type { Channel, ChannelStatus } from "@/types";

interface ChannelsTableProps {
  channels: Channel[];
  loading?: boolean;
  error?: Error;
  onRefresh?: () => void;
}

const stagger = { animate: { transition: { staggerChildren: 0.04 } } };
const row = {
  initial: { opacity: 0, y: 4 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.18, ease: "easeOut" },
};

function channelStatusColor(status: ChannelStatus) {
  switch (status) {
    case "pending":   return { dot: "bg-amber-400",   bg: "bg-amber-950/60",   text: "text-amber-300",   border: "border-amber-500/20"  };
    case "analyzing": return { dot: "bg-blue-400",    bg: "bg-blue-950/60",    text: "text-blue-300",    border: "border-blue-500/20"   };
    case "analyzed":  return { dot: "bg-emerald-400", bg: "bg-emerald-950/60", text: "text-emerald-300", border: "border-emerald-500/20" };
    case "error":     return { dot: "bg-red-400",     bg: "bg-red-950/60",     text: "text-red-300",     border: "border-red-500/20"    };
  }
}

/* ── Row action menu ─────────────────────────────────────────── */

interface ChannelMenuProps {
  channel: Channel;
  onDeleted: () => void;
  onReanalyzed: () => void;
}

function ChannelMenu({ channel, onDeleted, onReanalyzed }: ChannelMenuProps) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [reanalyzing, setReanalyzing] = useState(false);

  async function handleDelete() {
    setDeleting(true);
    try {
      const res = await channelsApi.delete(channel.id);
      const d = res.deleted;
      toast(
        `Deleted: ${d.videos_deleted} videos, ${d.transcripts_deleted} transcripts, ${d.scenes_deleted} scenes, ${d.events_deleted} events, ${d.analyses_deleted} analyses, ${d.files_deleted} files`,
        "success"
      );
      onDeleted();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Delete failed", "error");
    } finally {
      setDeleting(false);
      setConfirmDelete(false);
    }
  }

  async function handleReanalyze() {
    setOpen(false);
    setReanalyzing(true);
    try {
      await channelsApi.reanalyze(channel.id);
      toast(`Re-analysis queued for ${channel.name ?? channel.handle ?? shortId(channel.id)}`, "success");
      onReanalyzed();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Reanalyze failed", "error");
    } finally {
      setReanalyzing(false);
    }
  }

  return (
    <>
      <div className="relative">
        <button
          type="button"
          onClick={(e) => { e.stopPropagation(); setOpen((v) => !v); }}
          disabled={reanalyzing}
          className={cn(
            "p-1.5 rounded-md transition-colors opacity-0 group-hover:opacity-100",
            "text-[var(--color-text-disabled)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-overlay)]",
            "disabled:opacity-30 disabled:cursor-not-allowed"
          )}
          aria-label="Channel actions"
          aria-expanded={open}
        >
          <MoreHorizontal className="size-4" />
        </button>

        {open && (
          <>
            <div className="fixed inset-0 z-10" onClick={() => setOpen(false)} aria-hidden="true" />
            <div className="absolute right-0 top-7 z-20 w-44 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-subtle)] shadow-2xl py-1 overflow-hidden">
              <button
                type="button"
                onClick={() => { setOpen(false); router.push(`/channels/${channel.id}`); }}
                className="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-overlay)] hover:text-[var(--color-text-primary)] transition-colors"
              >
                <Eye className="size-3.5" /> View
              </button>
              <button
                type="button"
                onClick={handleReanalyze}
                className="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-overlay)] hover:text-[var(--color-text-primary)] transition-colors"
              >
                <PlayCircle className="size-3.5" /> Analyze Again
              </button>
              <button
                type="button"
                onClick={() => { setOpen(false); router.push(`/channels/${channel.id}`); }}
                className="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-overlay)] hover:text-[var(--color-text-primary)] transition-colors"
              >
                <RefreshCw className="size-3.5" /> Rebuild Analysis
              </button>
              <div className="my-1 border-t border-[var(--color-border)]" />
              <button
                type="button"
                onClick={() => { setOpen(false); setConfirmDelete(true); }}
                className="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-red-400 hover:bg-red-950/40 transition-colors"
              >
                <Trash2 className="size-3.5" /> Delete
              </button>
            </div>
          </>
        )}
      </div>

      <ConfirmModal
        open={confirmDelete}
        title="Delete channel?"
        description={`This will permanently delete "${channel.name ?? channel.handle ?? shortId(channel.id)}" and all its videos, transcripts, scenes, events, and analysis records. This cannot be undone.`}
        confirmLabel="Delete"
        danger
        loading={deleting}
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(false)}
      />
    </>
  );
}

/* ── Bulk actions bar ────────────────────────────────────────── */

interface BulkBarProps {
  selected: Set<string>;
  channels: Channel[];
  onClear: () => void;
  onRefresh: () => void;
}

function BulkBar({ selected, channels, onClear, onRefresh }: BulkBarProps) {
  const [confirmBulkDelete, setConfirmBulkDelete] = useState(false);
  const [working, setWorking] = useState(false);

  if (selected.size === 0) return null;

  async function handleBulkDelete() {
    setWorking(true);
    let ok = 0;
    let fail = 0;
    for (const id of selected) {
      try { await channelsApi.delete(id); ok++; }
      catch { fail++; }
    }
    setWorking(false);
    setConfirmBulkDelete(false);
    toast(`Deleted ${ok} channel${ok !== 1 ? "s" : ""}${fail ? `, ${fail} failed` : ""}`, fail ? "error" : "success");
    onClear();
    onRefresh();
  }

  async function handleBulkReanalyze() {
    setWorking(true);
    let ok = 0;
    let fail = 0;
    for (const id of selected) {
      try { await channelsApi.reanalyze(id); ok++; }
      catch { fail++; }
    }
    setWorking(false);
    toast(`Queued ${ok} re-analysis job${ok !== 1 ? "s" : ""}${fail ? `, ${fail} failed` : ""}`, fail ? "error" : "success");
    onClear();
    onRefresh();
  }

  return (
    <>
      <div className="flex items-center gap-2 px-4 py-2.5 border-b border-[var(--color-border)] bg-[var(--color-bg-overlay)]">
        <span className="text-xs text-[var(--color-text-muted)] font-mono mr-1">
          {selected.size} selected
        </span>
        <button
          type="button"
          onClick={handleBulkReanalyze}
          disabled={working}
          className="h-7 px-2.5 rounded-md text-xs font-medium border border-[var(--color-border)] bg-[var(--color-bg-subtle)] text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] disabled:opacity-40 transition-colors"
        >
          Reanalyze Selected
        </button>
        <button
          type="button"
          onClick={() => setConfirmBulkDelete(true)}
          disabled={working}
          className="h-7 px-2.5 rounded-md text-xs font-medium border border-red-500/30 bg-red-950/40 text-red-400 hover:bg-red-950/60 disabled:opacity-40 transition-colors"
        >
          Delete Selected
        </button>
        <button type="button" onClick={onClear} className="ml-auto text-xs text-[var(--color-text-disabled)] hover:text-[var(--color-text-muted)] transition-colors">
          Clear
        </button>
      </div>

      <ConfirmModal
        open={confirmBulkDelete}
        title={`Delete ${selected.size} channel${selected.size !== 1 ? "s" : ""}?`}
        description="All selected channels and all their data (videos, transcripts, scenes, events, analyses) will be permanently deleted. This cannot be undone."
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

export function ChannelsTable({ channels, loading, error, onRefresh }: ChannelsTableProps) {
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
      prev.size === channels.length ? new Set() : new Set(channels.map((c) => c.id))
    );
  }

  if (loading) return <TableSkeleton rows={5} cols={5} />;
  if (error) return <ErrorState message={error.message} onRetry={onRefresh} />;
  if (channels.length === 0)
    return (
      <EmptyState
        icon={<Youtube className="size-10" />}
        title="No channels submitted"
        description="Submit a YouTube channel URL to start analyzing."
      />
    );

  const allSelected = selected.size === channels.length && channels.length > 0;

  return (
    <>
      <BulkBar
        selected={selected}
        channels={channels}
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
              {["ID", "Channel", "Platform", "Status", "Submitted", ""].map((h) => (
                <th
                  key={h}
                  className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <AnimatePresence initial={false}>
            <motion.tbody variants={stagger} animate="animate">
              {channels.map((ch) => {
                const c = channelStatusColor(ch.status as ChannelStatus);
                const isSelected = selected.has(ch.id);
                return (
                  <motion.tr
                    key={ch.id}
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
                        onChange={() => toggleRow(ch.id)}
                        className="rounded border-[var(--color-border)] accent-[var(--color-accent)]"
                        aria-label={`Select ${ch.name ?? ch.handle ?? ch.id}`}
                      />
                    </td>
                    <td className="px-4 py-3">
                      <span className="font-mono text-xs text-[var(--color-text-muted)]">
                        {shortId(ch.id)}
                      </span>
                    </td>
                    <td className="px-4 py-3 max-w-xs">
                      <Link
                        href={`/channels/${ch.id}`}
                        className="font-medium text-[var(--color-text-primary)] hover:text-[var(--color-accent)] transition-colors block truncate"
                      >
                        {ch.name ?? ch.handle ?? "—"}
                      </Link>
                      <span className="text-xs text-[var(--color-text-muted)] truncate block">
                        {ch.url}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-xs text-[var(--color-text-secondary)] capitalize">
                        {ch.platform}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium border ${c.bg} ${c.text} ${c.border}`}>
                        <span className={`size-1.5 rounded-full shrink-0 ${c.dot}`} aria-hidden="true" />
                        {ch.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-[var(--color-text-muted)]">
                      {relativeTime(ch.created_at)}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <ChannelMenu
                        channel={ch}
                        onDeleted={() => onRefresh?.()}
                        onReanalyzed={() => onRefresh?.()}
                      />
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
