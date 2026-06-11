"use client";

import { useState } from "react";
import { RefreshCw } from "lucide-react";
import { PageContent, PageHeader } from "@/components/layout/Shell";
import { ChannelsTable } from "@/components/channels/ChannelsTable";
import { SubmitChannelForm } from "@/components/channels/SubmitChannelForm";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/utils";
import { useChannels } from "@/hooks";
import type { ChannelStatus } from "@/types";

const TABS: { label: string; value: ChannelStatus | "all" }[] = [
  { label: "All",       value: "all" },
  { label: "Pending",   value: "pending" },
  { label: "Analyzing", value: "analyzing" },
  { label: "Analyzed",  value: "analyzed" },
  { label: "Error",     value: "error" },
];

export default function ChannelsPage() {
  const [tab, setTab] = useState<ChannelStatus | "all">("all");
  const { data, isLoading, error, mutate } = useChannels({
    status: tab === "all" ? undefined : tab,
    limit: 50,
  });

  return (
    <PageContent>
      <PageHeader
        title="Channel Intelligence"
        description="Submit YouTube channels for analysis"
        action={
          <Button variant="ghost" size="sm" onClick={() => mutate()}>
            <RefreshCw className="size-3.5" aria-hidden="true" />
            Refresh
          </Button>
        }
      />

      <Card padding="sm" className="!p-0">
        {/* Submit form */}
        <div className="border-b border-[var(--color-border)]">
          <SubmitChannelForm onSuccess={() => mutate()} />
        </div>

        {/* Status tabs */}
        <div className="flex items-center gap-1 px-5 pt-3 pb-3 border-b border-[var(--color-border)]">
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

        <ChannelsTable
          channels={data?.items ?? []}
          loading={isLoading}
          error={error}
          onRefresh={() => mutate()}
        />
      </Card>
    </PageContent>
  );
}
