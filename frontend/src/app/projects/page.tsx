"use client";

import { useState } from "react";
import { RefreshCw } from "lucide-react";
import { PageContent, PageHeader } from "@/components/layout/Shell";
import { ProjectsTable } from "@/components/projects/ProjectsTable";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/utils";
import { useProjects } from "@/hooks";
import type { ProjectStatus } from "@/types";

const TABS: { label: string; value: ProjectStatus | "all" }[] = [
  { label: "All",      value: "all" },
  { label: "Draft",    value: "draft" },
  { label: "Active",   value: "active" },
  { label: "Archived", value: "archived" },
];

export default function ProjectsPage() {
  const [tab, setTab] = useState<ProjectStatus | "all">("all");
  const { data, isLoading, error, mutate } = useProjects({
    status: tab === "all" ? undefined : tab,
    limit: 50,
  });

  return (
    <PageContent>
      <PageHeader
        title="Projects"
        description="All creator projects"
        action={
          <Button variant="ghost" size="sm" onClick={() => mutate()}>
            <RefreshCw className="size-3.5" aria-hidden="true" />
            Refresh
          </Button>
        }
      />

      <Card padding="sm">
        {/* Tabs */}
        <div className="flex items-center gap-1 px-5 pt-4 pb-3 border-b border-[var(--color-border)]">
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

        <ProjectsTable
          projects={data?.items ?? []}
          loading={isLoading}
          error={error}
          onRefresh={() => mutate()}
        />
      </Card>
    </PageContent>
  );
}
