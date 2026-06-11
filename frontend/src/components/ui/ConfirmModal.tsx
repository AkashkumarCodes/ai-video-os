"use client";

import { useEffect, useRef } from "react";
import { AlertTriangle, X } from "lucide-react";
import { cn } from "@/lib/utils";

interface ConfirmModalProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  danger?: boolean;
  loading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmModal({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  danger = false,
  loading = false,
  onConfirm,
  onCancel,
}: ConfirmModalProps) {
  const cancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (open) cancelRef.current?.focus();
  }, [open]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape" && open && !loading) onCancel();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, loading, onCancel]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-[9998] flex items-center justify-center"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-modal-title"
    >
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={() => !loading && onCancel()}
        aria-hidden="true"
      />

      {/* Panel */}
      <div className="relative z-10 w-full max-w-sm mx-4 rounded-2xl border border-[var(--color-border)] bg-[var(--color-bg-subtle)] shadow-2xl p-5">
        {/* Header */}
        <div className="flex items-start gap-3 mb-3">
          {danger && (
            <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-red-950/60 border border-red-500/20 mt-0.5">
              <AlertTriangle className="size-4 text-red-400" />
            </div>
          )}
          <div className="flex-1">
            <h2
              id="confirm-modal-title"
              className="text-sm font-semibold text-[var(--color-text-primary)]"
            >
              {title}
            </h2>
            <p className="text-xs text-[var(--color-text-secondary)] mt-1 leading-relaxed">
              {description}
            </p>
          </div>
          <button
            type="button"
            onClick={() => !loading && onCancel()}
            disabled={loading}
            className="shrink-0 text-[var(--color-text-disabled)] hover:text-[var(--color-text-muted)] transition-colors"
            aria-label="Close"
          >
            <X className="size-4" />
          </button>
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-2 mt-4">
          <button
            ref={cancelRef}
            type="button"
            onClick={onCancel}
            disabled={loading}
            className={cn(
              "h-8 px-3.5 rounded-[6px] text-sm font-medium transition-colors",
              "border border-[var(--color-border)] bg-[var(--color-bg-overlay)]",
              "text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)]",
              "disabled:opacity-40 disabled:cursor-not-allowed"
            )}
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={loading}
            className={cn(
              "h-8 px-3.5 rounded-[6px] text-sm font-medium transition-colors",
              "disabled:opacity-40 disabled:cursor-not-allowed",
              danger
                ? "bg-red-600 text-white hover:bg-red-500"
                : "bg-[var(--color-accent)] text-white hover:opacity-90"
            )}
          >
            {loading ? "Working…" : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
