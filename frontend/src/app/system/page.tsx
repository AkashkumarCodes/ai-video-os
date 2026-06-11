"use client";

import { motion } from "framer-motion";
import {
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Server,
  Database,
  HardDrive,
  Cpu,
  Layers,
  RefreshCw,
} from "lucide-react";
import { PageContent, PageHeader } from "@/components/layout/Shell";
import { Card, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Skeleton } from "@/components/ui/Loading";
import { ErrorState } from "@/components/ui/ErrorState";
import { useSystemInfo } from "@/hooks";

const fadeUp = {
  initial: { opacity: 0, y: 6 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.2, ease: "easeOut" },
};

function StatusIcon({ s }: { s: string }) {
  if (s === "ok" || s === "idle")
    return <CheckCircle2 className="size-5 text-emerald-400 shrink-0" />;
  if (s === "error")
    return <XCircle className="size-5 text-red-400 shrink-0" />;
  return <AlertTriangle className="size-5 text-amber-400 shrink-0" />;
}

function ComponentCard({
  label,
  status,
  detail,
  loading,
}: {
  label: string;
  status: string;
  detail?: string;
  loading?: boolean;
}) {
  const ok = status === "ok" || status === "idle";
  return (
    <motion.div
      variants={fadeUp}
      className={`flex items-center gap-3 p-4 rounded-xl border ${
        ok
          ? "bg-[var(--color-bg-subtle)] border-[var(--color-border)]"
          : "bg-red-950/30 border-red-500/20"
      }`}
    >
      {loading ? (
        <Skeleton className="size-5 rounded-full" />
      ) : (
        <StatusIcon s={status} />
      )}
      <div className="min-w-0">
        <div className="text-xs uppercase tracking-widest font-medium text-[var(--color-text-muted)] mb-0.5">
          {label}
        </div>
        {loading ? (
          <Skeleton className="h-4 w-16" />
        ) : (
          <div
            className={`text-sm font-medium capitalize ${
              ok ? "text-emerald-300" : "text-red-300"
            }`}
          >
            {status}
          </div>
        )}
        {detail && !loading && (
          <div className="text-xs text-[var(--color-text-muted)] font-mono mt-0.5">
            {detail}
          </div>
        )}
      </div>
    </motion.div>
  );
}

function InfoRow({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value?: string | number;
}) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-[var(--color-border)] last:border-0">
      <div className="flex items-center gap-2.5 text-[var(--color-text-secondary)]">
        {icon}
        <span className="text-sm">{label}</span>
      </div>
      <span className="font-mono text-sm text-[var(--color-text-primary)]">
        {value ?? "—"}
      </span>
    </div>
  );
}

export default function SystemPage() {
  const { data, isLoading, error, mutate } = useSystemInfo();

  return (
    <PageContent>
      <PageHeader
        title="System"
        description="Platform health and runtime configuration"
        action={
          <Button variant="ghost" size="sm" onClick={() => mutate()}>
            <RefreshCw className="size-3.5" aria-hidden="true" />
            Refresh
          </Button>
        }
      />

      {error ? (
        <ErrorState
          title="Could not reach backend"
          message={error.message}
          onRetry={() => mutate()}
        />
      ) : (
        <div className="space-y-6">
          {/* Component status */}
          <div>
            <p className="text-xs uppercase tracking-widest font-medium text-[var(--color-text-muted)] mb-3">
              Components
            </p>
            <motion.div
              initial="initial"
              animate="animate"
              variants={{ animate: { transition: { staggerChildren: 0.07 } } }}
              className="grid grid-cols-1 sm:grid-cols-3 gap-3"
            >
              <ComponentCard
                label="Database"
                status={data?.database ?? "unknown"}
                loading={isLoading}
              />
              <ComponentCard
                label="Storage"
                status={data?.storage ?? "unknown"}
                loading={isLoading}
              />
              <ComponentCard
                label="Queue"
                status={data?.queue === "idle" ? "ok" : (data?.queue ?? "unknown")}
                detail={data?.queue === "idle" ? "idle — no jobs" : undefined}
                loading={isLoading}
              />
            </motion.div>
          </div>

          {/* Info table */}
          <Card>
            <CardHeader title="Platform Info" />
            {isLoading ? (
              <div className="space-y-3">
                {[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-10" />)}
              </div>
            ) : (
              <motion.div
                initial="initial"
                animate="animate"
                variants={{ animate: { transition: { staggerChildren: 0.06 } } }}
              >
                <InfoRow
                  icon={<Layers className="size-4" />}
                  label="Version"
                  value={data?.version}
                />
                <InfoRow
                  icon={<Server className="size-4" />}
                  label="Environment"
                  value="development"
                />
                <InfoRow
                  icon={<Database className="size-4" />}
                  label="Database"
                  value="SQLite (aiosqlite)"
                />
                <InfoRow
                  icon={<HardDrive className="size-4" />}
                  label="Storage"
                  value="Local filesystem"
                />
                <InfoRow
                  icon={<Cpu className="size-4" />}
                  label="Queue"
                  value="asyncio in-process"
                />
              </motion.div>
            )}
          </Card>
        </div>
      )}
    </PageContent>
  );
}
