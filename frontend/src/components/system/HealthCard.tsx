"use client";

import { motion } from "framer-motion";
import { CheckCircle2, XCircle, AlertTriangle } from "lucide-react";
import { cn } from "@/lib/utils";
interface HealthCardProps {
  label: string;
  status: string;
  detail?: string;
  loading?: boolean;
}

function StatusIcon({ status }: { status: string }) {
  if (status === "ok")
    return <CheckCircle2 className="size-5 text-emerald-400" aria-hidden="true" />;
  if (status === "error")
    return <XCircle className="size-5 text-red-400" aria-hidden="true" />;
  return <AlertTriangle className="size-5 text-amber-400" aria-hidden="true" />;
}

const dotColors: Record<string, string> = {
  ok: "bg-emerald-400",
  error: "bg-red-400",
};

export function HealthCard({ label, status, detail, loading }: HealthCardProps) {
  if (loading) {
    return (
      <div className="p-5 rounded-xl bg-[var(--color-bg-subtle)] border border-[var(--color-border)]">
        <div className="skeleton h-4 w-20 rounded-md mb-3" />
        <div className="skeleton h-5 w-12 rounded-md" />
      </div>
    );
  }

  const isOk = status === "ok";
  const borderColor = isOk ? "border-[var(--color-border)]" : "border-red-500/30";
  const bgColor = isOk ? "bg-[var(--color-bg-subtle)]" : "bg-red-950/40";

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2, ease: "easeOut" }}
      className={cn(
        "p-5 rounded-xl border flex items-start gap-3",
        bgColor,
        borderColor
      )}
    >
      <StatusIcon status={status} />
      <div className="min-w-0">
        <div className="text-xs uppercase tracking-wide font-medium text-[var(--color-text-secondary)] mb-1">
          {label}
        </div>
        <div className="flex items-center gap-2">
          <span
            className={cn(
              "size-1.5 rounded-full shrink-0",
              dotColors[status] ?? "bg-amber-400",
              status === "ok" && ""
            )}
            aria-hidden="true"
          />
          <span className={cn(
            "text-sm font-medium capitalize",
            isOk ? "text-emerald-300" : "text-red-300"
          )}>
            {status}
          </span>
        </div>
        {detail && (
          <div className="text-xs text-[var(--color-text-muted)] mt-1 font-mono truncate">
            {detail}
          </div>
        )}
      </div>
    </motion.div>
  );
}
