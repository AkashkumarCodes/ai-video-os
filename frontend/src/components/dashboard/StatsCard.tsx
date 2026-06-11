"use client";

import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

interface StatsCardProps {
  icon: React.ReactNode;
  label: string;
  value: string | number;
  sub?: string;
  loading?: boolean;
  className?: string;
}

const staggerItem = {
  initial: { opacity: 0, y: 6 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.2, ease: "easeOut" },
};

export function StatsCard({
  icon,
  label,
  value,
  sub,
  loading = false,
  className,
}: StatsCardProps) {
  if (loading) {
    return (
      <div className={cn(
        "p-6 rounded-xl bg-[var(--color-bg-subtle)] border border-[var(--color-border)] space-y-3",
        className
      )}>
        <div className="skeleton h-4 w-24 rounded-md" />
        <div className="skeleton h-8 w-16 rounded-md" />
        <div className="skeleton h-3 w-32 rounded-md" />
      </div>
    );
  }

  return (
    <motion.div
      variants={staggerItem}
      className={cn(
        "p-6 rounded-xl bg-[var(--color-bg-subtle)] border border-[var(--color-border)] transition-colors duration-150 hover:border-[var(--color-border-muted)]",
        className
      )}
    >
      <div className="flex items-center gap-2 text-[var(--color-text-secondary)] mb-3">
        {icon}
        <span className="text-xs uppercase tracking-wide font-medium">{label}</span>
      </div>
      <div className="text-2xl font-semibold text-[var(--color-text-primary)] tabular-nums">
        {value}
      </div>
      {sub && (
        <div className="text-xs text-[var(--color-text-muted)] mt-1">{sub}</div>
      )}
    </motion.div>
  );
}
