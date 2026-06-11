"use client";

import { motion } from "framer-motion";
import { XCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/utils";

interface ErrorStateProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
  className?: string;
}

export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
  className,
}: ErrorStateProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: "easeOut" }}
      className={cn(
        "flex flex-col items-center justify-center text-center min-h-[240px] px-6 py-12",
        className
      )}
    >
      <XCircle
        className="size-10 text-[var(--color-danger)] mb-4"
        aria-hidden="true"
      />
      <h3 className="text-base font-medium text-[var(--color-text-primary)] mb-1">
        {title}
      </h3>
      {message && (
        <p className="text-sm text-[var(--color-text-secondary)] max-w-xs font-mono">
          {message}
        </p>
      )}
      {onRetry && (
        <Button
          variant="ghost"
          size="sm"
          onClick={onRetry}
          className="mt-5"
        >
          <RefreshCw className="size-3.5" aria-hidden="true" />
          Try again
        </Button>
      )}
    </motion.div>
  );
}
