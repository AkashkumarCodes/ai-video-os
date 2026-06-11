"use client";

import { motion } from "framer-motion";
import {
  FolderOpen,
  Cpu,
  AlertCircle,
  Activity,
  RefreshCw,
  CheckCircle2,
  XCircle,
} from "lucide-react";
import { PageContent, PageHeader } from "@/components/layout/Shell";
import { JobsTable } from "@/components/jobs/JobsTable";
import { Card, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Skeleton } from "@/components/ui/Loading";
import { useHealth, useProjects, useJobs } from "@/hooks";
import { jobsApi } from "@/lib/api/jobs";
import type { JobStatus } from "@/types";

const stagger = {
  initial: {},
  animate: { transition: { staggerChildren: 0.06 } },
};

const fadeUp = {
  initial: { opacity: 0, y: 8 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.22, ease: "easeOut" },
};

function StatCard({
  icon,
  label,
  value,
  sub,
  loading,
  statusBadge,
  valueColor,
}: {
  icon: React.ReactNode;
  label: string;
  value: string | number;
  sub?: string;
  loading?: boolean;
  statusBadge?: { ok: boolean };
  valueColor?: string;
}) {
  return (
    <motion.div
      variants={fadeUp}
      className="bg-[var(--color-bg-subtle)] border border-[var(--color-border)] rounded-xl p-5 hover:border-[var(--color-border-muted)] transition-colors duration-150"
    >
      <div className="flex items-center justify-between mb-3">
        <span className="text-xs font-medium uppercase tracking-widest text-[var(--color-text-muted)]">
          {label}
        </span>
        <span className="text-[var(--color-text-muted)]">{icon}</span>
      </div>
      {loading ? (
        <Skeleton className="h-7 w-16 mb-1.5" />
      ) : statusBadge !== undefined ? (
        <div className="mb-1.5">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-sm font-medium border ${
              statusBadge.ok
                ? "bg-emerald-950/60 text-emerald-300 border-emerald-500/20"
                : "bg-red-950/60 text-red-300 border-red-500/20"
            }`}
          >
            <span
              className={`size-1.5 rounded-full shrink-0 ${statusBadge.ok ? "bg-emerald-400" : "bg-red-400"}`}
              aria-hidden="true"
            />
            {value}
          </span>
        </div>
      ) : (
        <div className={`text-[28px] font-semibold tabular-nums leading-none mb-1.5 ${valueColor ?? "text-[var(--color-text-primary)]"}`}>
          {value}
        </div>
      )}
      {sub && (
        <div className="text-xs text-[var(--color-text-muted)]">{sub}</div>
      )}
    </motion.div>
  );
}

function HealthRow({ label, status }: { label: string; status: string }) {
  const ok = status === "ok";
  return (
    <div className="flex items-center justify-between py-2.5 border-b border-[var(--color-border)] last:border-0">
      <span className="text-sm text-[var(--color-text-secondary)]">{label}</span>
      <div className="flex items-center gap-1.5">
        {ok ? (
          <CheckCircle2 className="size-3.5 text-emerald-400" aria-hidden="true" />
        ) : (
          <XCircle className="size-3.5 text-red-400" aria-hidden="true" />
        )}
        <span className={`text-xs font-medium ${ok ? "text-emerald-300" : "text-red-300"}`}>
          {ok ? "Operational" : "Error"}
        </span>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { data: health, isLoading: healthLoading, mutate: refreshHealth } = useHealth();
  const { data: projects, isLoading: projectsLoading } = useProjects({ limit: 100 });
  const {
    data: jobs,
    isLoading: jobsLoading,
    mutate: refreshJobs,
  } = useJobs({ limit: 10 });

  // health.checks has database/storage — NOT health.database directly
  const dbStatus = health?.checks?.database ?? "unknown";
  const storageStatus = health?.checks?.storage ?? "unknown";
  const apiStatus = health ? "ok" : "unknown";

  const totalProjects = projects?.total ?? 0;
  const totalJobs = jobs?.total ?? 0;
  const runningJobs = jobs?.items.filter((j) => j.status === "running").length ?? 0;
  const failedJobs = jobs?.items.filter((j) => j.status === "failed").length ?? 0;

  async function handleRetry(jobId: string) {
    await jobsApi.retry(jobId);
    refreshJobs();
  }

  return (
    <PageContent>
      <PageHeader
        title="Dashboard"
        description="Platform overview"
        action={
          <Button
            variant="ghost"
            size="sm"
            onClick={() => { refreshHealth(); refreshJobs(); }}
          >
            <RefreshCw className="size-3.5" aria-hidden="true" />
            Refresh
          </Button>
        }
      />

      {/* Stats row */}
      <motion.div
        variants={stagger}
        initial="initial"
        animate="animate"
        className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8"
      >
        <StatCard
          icon={<FolderOpen className="size-4" />}
          label="Projects"
          value={projectsLoading ? "—" : totalProjects}
          sub="total"
          loading={projectsLoading}
        />
        <StatCard
          icon={<Cpu className="size-4" />}
          label="Jobs"
          value={jobsLoading ? "—" : totalJobs}
          sub={`${runningJobs} running`}
          loading={jobsLoading}
        />
        <StatCard
          icon={<AlertCircle className="size-4" />}
          label="Failed"
          value={jobsLoading ? "—" : failedJobs}
          sub={failedJobs > 0 ? "need attention" : "all clear"}
          loading={jobsLoading}
          valueColor={failedJobs > 0 ? "text-red-400" : undefined}
        />
        <StatCard
          icon={<Activity className="size-4" />}
          label="System"
          value={healthLoading ? "—" : health?.status === "ok" ? "Healthy" : "Degraded"}
          sub={healthLoading ? "" : `v${health?.version ?? "0.1.0"}`}
          loading={healthLoading}
          statusBadge={healthLoading ? undefined : { ok: health?.status === "ok" }}
        />
      </motion.div>

      {/* Content grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent jobs — takes 2/3 */}
        <motion.div
          variants={fadeUp}
          initial="initial"
          animate="animate"
          className="lg:col-span-2"
        >
          <Card padding="sm">
            <div className="px-6 pt-5 pb-4">
              <CardHeader title="Recent Jobs" description="Last 10 across all projects" />
            </div>
            <JobsTable
              jobs={jobs?.items ?? []}
              loading={jobsLoading}
              onRetry={handleRetry}
              onRefresh={() => refreshJobs()}
            />
          </Card>
        </motion.div>

        {/* Right column */}
        <motion.div
          variants={fadeUp}
          initial="initial"
          animate="animate"
          className="space-y-4"
        >
          {/* System health */}
          <Card padding="md">
            <CardHeader title="System Health" />
            {healthLoading ? (
              <div className="space-y-3">
                {[1, 2, 3].map((i) => <Skeleton key={i} className="h-9" />)}
              </div>
            ) : (
              <div>
                <HealthRow label="Database" status={dbStatus} />
                <HealthRow label="Storage" status={storageStatus} />
                <HealthRow label="API" status={apiStatus} />
              </div>
            )}
          </Card>

          {/* Job status breakdown */}
          <Card padding="md" variant="muted">
            <div className="text-xs uppercase tracking-widest font-medium text-[var(--color-text-muted)] mb-3">
              Job Status
            </div>
            <div className="space-y-2">
              {(["pending", "running", "completed", "failed"] as JobStatus[]).map(
                (s) => {
                  const count =
                    jobs?.items.filter((j) => j.status === s).length ?? 0;
                  return (
                    <div key={s} className="flex items-center justify-between">
                      <Badge label={s} variant="job" status={s} />
                      <span className="font-mono text-sm text-[var(--color-text-muted)]">
                        {jobsLoading ? "—" : count}
                      </span>
                    </div>
                  );
                }
              )}
            </div>
          </Card>
        </motion.div>
      </div>
    </PageContent>
  );
}
