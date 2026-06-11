import { cn } from "@/lib/utils";

interface CardProps {
  children: React.ReactNode;
  className?: string;
  variant?: "default" | "muted" | "accent" | "danger" | "success";
  padding?: "sm" | "md" | "lg";
  hover?: boolean;
  raised?: boolean;
}

export function Card({
  children,
  className,
  variant = "default",
  padding = "md",
  hover = false,
  raised = false,
}: CardProps) {
  const variants = {
    default: "bg-[var(--color-bg-subtle)] border border-[var(--color-border)]",
    muted:   "bg-[var(--color-bg-base)] border border-[var(--color-border-muted)]",
    accent:  "bg-[var(--color-accent-muted)] border border-violet-500/30",
    danger:  "bg-[var(--color-danger-muted)] border border-red-500/30",
    success: "bg-[var(--color-success-muted)] border border-emerald-500/30",
  };

  const paddings = {
    sm: "p-4",
    md: "p-6",
    lg: "p-8",
  };

  return (
    <div
      className={cn(
        "rounded-xl",
        variants[variant],
        paddings[padding],
        raised ? "shadow-card-raised" : "shadow-card",
        hover && "transition-colors duration-150 hover:border-[var(--color-border-muted)] cursor-pointer",
        className
      )}
    >
      {children}
    </div>
  );
}

interface CardHeaderProps {
  title: string;
  description?: string;
  action?: React.ReactNode;
}

export function CardHeader({ title, description, action }: CardHeaderProps) {
  return (
    <div className="flex items-start justify-between gap-4 mb-5">
      <div>
        <h2 className="text-base font-semibold tracking-[-0.3px] text-[var(--color-text-primary)]">{title}</h2>
        {description && (
          <p className="text-sm text-[var(--color-text-secondary)] mt-0.5">{description}</p>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
