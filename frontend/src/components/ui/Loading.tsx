import { cn } from "@/lib/utils";

/* ── Skeleton block ─────────────────────────────────────────── */

interface SkeletonProps {
  className?: string;
}

export function Skeleton({ className }: SkeletonProps) {
  return (
    <div
      className={cn("skeleton rounded-md", className)}
      aria-hidden="true"
    />
  );
}

/* ── Spinner ────────────────────────────────────────────────── */

interface SpinnerProps {
  size?: "sm" | "md" | "lg";
  className?: string;
}

export function Spinner({ size = "md", className }: SpinnerProps) {
  const sizes = { sm: "size-4", md: "size-5", lg: "size-6" };
  return (
    <span
      role="status"
      aria-label="Loading"
      className={cn(
        "inline-block rounded-full border-2 border-[var(--color-border-muted)] border-t-[var(--color-accent)] animate-spin",
        sizes[size],
        className
      )}
    />
  );
}

/* ── Table skeleton ─────────────────────────────────────────── */

export function TableSkeleton({ rows = 5, cols = 4 }: { rows?: number; cols?: number }) {
  return (
    <div className="space-y-0" aria-label="Loading table">
      {Array.from({ length: rows }).map((_, r) => (
        <div
          key={r}
          className="flex items-center gap-4 px-4 py-3 border-b border-[var(--color-border)]"
        >
          {Array.from({ length: cols }).map((_, c) => (
            <Skeleton
              key={c}
              className={cn(
                "h-4",
                c === 0 ? "w-20" : c === cols - 1 ? "w-16" : "flex-1"
              )}
            />
          ))}
        </div>
      ))}
    </div>
  );
}

/* ── Card skeleton ──────────────────────────────────────────── */

export function CardSkeleton() {
  return (
    <div className="p-6 rounded-xl bg-[var(--color-bg-subtle)] border border-[var(--color-border)] space-y-3">
      <Skeleton className="h-4 w-24" />
      <Skeleton className="h-8 w-16" />
      <Skeleton className="h-3 w-32" />
    </div>
  );
}
