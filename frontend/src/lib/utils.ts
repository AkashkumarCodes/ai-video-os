import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import type { JobStatus, ProjectStatus } from "@/types";

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

/* ── Relative time ─────────────────────────────────────────── */

export function relativeTime(isoString: string): string {
  const now = Date.now();
  const then = new Date(isoString).getTime();
  const diff = Math.floor((now - then) / 1000);

  if (diff < 5) return "just now";
  if (diff < 60) return `${diff}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  if (diff < 604800) return `${Math.floor(diff / 86400)}d ago`;

  return new Date(isoString).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

/* ── Short ID ──────────────────────────────────────────────── */

export function shortId(id: string): string {
  return id.slice(0, 8);
}

/* ── File size ─────────────────────────────────────────────── */

export function formatBytes(bytes: number | null | undefined): string {
  if (bytes == null) return "—";
  if (bytes === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${units[i]}`;
}

/* ── Status helpers ────────────────────────────────────────── */

export function jobStatusColor(status: JobStatus): {
  dot: string;
  bg: string;
  text: string;
  pulse: boolean;
} {
  switch (status) {
    case "pending":
      return { dot: "bg-amber-400", bg: "bg-amber-950", text: "text-amber-300", pulse: false };
    case "running":
      return { dot: "bg-blue-400", bg: "bg-blue-950", text: "text-blue-300", pulse: true };
    case "completed":
      return { dot: "bg-emerald-400", bg: "bg-emerald-950", text: "text-emerald-300", pulse: false };
    case "failed":
      return { dot: "bg-red-400", bg: "bg-red-950", text: "text-red-300", pulse: false };
    case "retrying":
      return { dot: "bg-violet-400", bg: "bg-violet-950", text: "text-violet-300", pulse: false };
  }
}

export function projectStatusColor(status: ProjectStatus): {
  dot: string;
  bg: string;
  text: string;
} {
  switch (status) {
    case "draft":
      return { dot: "bg-zinc-400", bg: "bg-zinc-900", text: "text-zinc-300" };
    case "active":
      return { dot: "bg-emerald-400", bg: "bg-emerald-950", text: "text-emerald-300" };
    case "archived":
      return { dot: "bg-zinc-500", bg: "bg-zinc-900", text: "text-zinc-500" };
  }
}

export function healthColor(status: string): {
  dot: string;
  bg: string;
  text: string;
} {
  switch (status) {
    case "ok":
      return { dot: "bg-emerald-400", bg: "bg-emerald-950", text: "text-emerald-300" };
    case "error":
      return { dot: "bg-red-400", bg: "bg-red-950", text: "text-red-300" };
    default:
      return { dot: "bg-amber-400", bg: "bg-amber-950", text: "text-amber-300" };
  }
}
