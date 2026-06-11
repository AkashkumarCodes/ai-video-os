import { cn, jobStatusColor, projectStatusColor } from "@/lib/utils";
import type { JobStatus, ProjectStatus } from "@/types";

interface BadgeProps {
  label: string;
  variant?: "job" | "project" | "health" | "neutral";
  status?: string;
  size?: "sm" | "md";
  className?: string;
}

export function Badge({
  label,
  variant = "neutral",
  status,
  size = "sm",
  className,
}: BadgeProps) {
  let dot = "bg-zinc-500";
  let bg = "bg-zinc-900/60";
  let text = "text-zinc-400";
  let pulse = false;

  if (variant === "job" && status) {
    const c = jobStatusColor(status as JobStatus);
    dot = c.dot; bg = c.bg; text = c.text; pulse = c.pulse;
  } else if (variant === "project" && status) {
    const c = projectStatusColor(status as ProjectStatus);
    dot = c.dot; bg = c.bg; text = c.text;
  } else if (variant === "health" && status) {
    if (status === "ok") { dot = "bg-emerald-400"; bg = "bg-emerald-950/60"; text = "text-emerald-300"; }
    else if (status === "error") { dot = "bg-red-400"; bg = "bg-red-950/60"; text = "text-red-300"; }
    else { dot = "bg-amber-400"; bg = "bg-amber-950/60"; text = "text-amber-300"; }
  }

  const sizeClass = size === "sm" ? "px-2 py-0.5 text-xs" : "px-2.5 py-1 text-sm";

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full font-medium border",
        sizeClass,
        bg,
        text,
        variant === "health" && status === "ok" ? "border-emerald-500/20" :
        variant === "health" && status === "error" ? "border-red-500/20" :
        variant === "job" && status === "running" ? "border-blue-500/20" :
        variant === "job" && status === "completed" ? "border-emerald-500/20" :
        variant === "job" && status === "failed" ? "border-red-500/20" :
        "border-white/5",
        className
      )}
    >
      <span
        className={cn("size-1.5 rounded-full shrink-0", dot, pulse && "status-pulse")}
        aria-hidden="true"
      />
      {label}
    </span>
  );
}
