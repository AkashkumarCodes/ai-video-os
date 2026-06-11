"use client";

import { useState } from "react";
import { RefreshCw } from "lucide-react";
import { PageContent, PageHeader } from "@/components/layout/Shell";
import { JobsTable } from "@/components/jobs/JobsTable";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/utils";
import { useJobs } from "@/hooks";
import { jobsApi } from "@/lib/api/jobs";
import type { JobStatus } from "@/types";

const TABS: { label: string; value: JobStatus | "all" }[] = [
  { label: "All",       value: "all" },
  { label: "Pending",   value: "pending" },
  { label: "Running",   value: "running" },
  { label: "Completed", value: "completed" },
  { label: "Failed",    value: "failed" },
];

export default function JobsPage() {
  const [tab, setTab] = useState<JobStatus | "all">("all");
  const { data, isLoading, error, mutate } = useJobs({
    status: tab === "all" ? undefined : tab,
    limit: 50,
  });

  async function handleRetry(jobId: string) {
    await jobsApi.retry(jobId);
    mutate();
  }

  return (
    <PageContent>
      <PageHeader
        title="Jobs"
        description="Job queue and execution history"
        action={
          <Button variant="ghost" size="sm" onClick={() => mutate()}>
            <RefreshCw className="size-3.5" aria-hidden="true" />
            Refresh
          </Button>
        }
      />

      <Card padding="sm">
        {/* Tabs */}
        <div className="flex items-center gap-1 px-5 pt-4 pb-3 border-b border-[var(--color-border)] flex-wrap">
          {TABS.map((t) => (
            <button
              key={t.value}
              onClick={() => setTab(t.value)}
              className={cn(
                "px-3 py-1.5 rounded-lg text-[13px] font-medium transition-colors duration-150",
                tab === t.value
                  ? "bg-[var(--color-bg-overlay)] text-[var(--color-text-primary)]"
                  : "text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-overlay)]"
              )}
            >
              {t.label}
            </button>
          ))}
          <div className="ml-auto text-xs text-[var(--color-text-muted)] font-mono">
            {!isLoading && data ? `${data.total} total` : ""}
          </div>
        </div>

        <JobsTable
          jobs={data?.items ?? []}
          loading={isLoading}
          error={error}
          onRetry={handleRetry}
          onRefresh={() => mutate()}
        />
      </Card>
    </PageContent>
  );
}
