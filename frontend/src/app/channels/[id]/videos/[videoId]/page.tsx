"use client";

import { useState, use } from "react";
import Link from "next/link";
import { ArrowLeft, RefreshCw, Play, FileText, Film, Zap } from "lucide-react";
import { motion } from "framer-motion";
import { PageContent, PageHeader } from "@/components/layout/Shell";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { ErrorState } from "@/components/ui/ErrorState";
import { TranscriptViewer } from "@/components/video/TranscriptViewer";
import { SceneTimeline } from "@/components/video/SceneTimeline";
import { EventTimeline } from "@/components/video/EventTimeline";
import { useVideoTranscript, useVideoScenes, useVideoEvents } from "@/hooks";
import { videosApi } from "@/lib/api/videos";
import { cn } from "@/lib/utils";
import type { VideoEventType } from "@/types";

type Tab = "transcript" | "scenes" | "events";

const TABS: { id: Tab; label: string; icon: React.ReactNode }[] = [
  { id: "transcript", label: "Transcript", icon: <FileText className="size-3.5" /> },
  { id: "scenes", label: "Scenes", icon: <Film className="size-3.5" /> },
  { id: "events", label: "Events", icon: <Zap className="size-3.5" /> },
];

function StatCard({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-lg bg-[var(--color-bg-overlay)] border border-[var(--color-border)] px-3 py-2.5">
      <p className="text-[11px] text-[var(--color-text-muted)] uppercase tracking-wide mb-1">{label}</p>
      <p className="text-lg font-semibold font-mono text-[var(--color-text-primary)]">{value}</p>
    </div>
  );
}

interface Props {
  params: Promise<{ id: string; videoId: string }>;
}

export default function VideoAnalysisPage({ params }: Props) {
  const { id: channelId, videoId } = use(params);
  const [activeTab, setActiveTab] = useState<Tab>("transcript");
  const [eventFilter, setEventFilter] = useState<VideoEventType | null>(null);
  const [analysing, setAnalysing] = useState(false);
  const [analyseError, setAnalyseError] = useState<string | null>(null);

  const transcript = useVideoTranscript(videoId);
  const scenes = useVideoScenes(videoId);
  const events = useVideoEvents(videoId);

  const totalDuration =
    scenes.data?.items.length
      ? Math.max(...scenes.data.items.map((s) => s.end_time))
      : undefined;

  async function handleAnalyse() {
    setAnalysing(true);
    setAnalyseError(null);
    try {
      await videosApi.triggerAnalysis(videoId);
    } catch (e: unknown) {
      setAnalyseError(e instanceof Error ? e.message : "Failed to trigger analysis");
    } finally {
      setAnalysing(false);
    }
  }

  function handleRefreshAll() {
    transcript.mutate();
    scenes.mutate();
    events.mutate();
  }

  const hasData =
    (transcript.data?.total ?? 0) > 0 ||
    (scenes.data?.total ?? 0) > 0 ||
    (events.data?.total ?? 0) > 0;

  if (transcript.error && !transcript.data) {
    return (
      <PageContent>
        <ErrorState message={transcript.error.message} onRetry={handleRefreshAll} />
      </PageContent>
    );
  }

  return (
    <PageContent>
      {/* Back nav */}
      <Link
        href={`/channels/${channelId}`}
        className="inline-flex items-center gap-1.5 text-sm text-[var(--color-text-muted)] hover:text-[var(--color-text-primary)] transition-colors mb-6"
      >
        <ArrowLeft className="size-3.5" aria-hidden="true" />
        Back to channel
      </Link>

      <PageHeader
        title="Video Analysis"
        description={`Video ID: ${videoId}`}
        action={
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" onClick={handleRefreshAll}>
              <RefreshCw className="size-3.5" aria-hidden="true" />
              Refresh
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={handleAnalyse}
              loading={analysing}
            >
              <Play className="size-3.5" aria-hidden="true" />
              {hasData ? "Re-analyse" : "Analyse"}
            </Button>
          </div>
        }
      />

      {analyseError && (
        <div className="mb-4 rounded-lg border border-red-500/30 bg-red-950/40 px-4 py-3 text-sm text-red-300">
          {analyseError}
        </div>
      )}

      {!hasData && !analysing && (
        <Card padding="sm" className="mb-6">
          <div className="px-1 py-4 text-center">
            <Zap className="size-8 mx-auto mb-3 text-[var(--color-text-muted)]" aria-hidden="true" />
            <p className="text-sm font-medium text-[var(--color-text-primary)] mb-1">
              No analysis yet
            </p>
            <p className="text-xs text-[var(--color-text-muted)]">
              Click &ldquo;Analyse&rdquo; to run transcription, scene detection, and event extraction.
            </p>
          </div>
        </Card>
      )}

      {/* Summary stats */}
      <div className="grid grid-cols-3 gap-3 mb-6">
        <StatCard label="Transcript segments" value={transcript.data?.total ?? "—"} />
        <StatCard label="Scenes detected" value={scenes.data?.total ?? "—"} />
        <StatCard label="Events detected" value={events.data?.total ?? "—"} />
      </div>

      {/* Tab panel */}
      <Card padding="sm" className="!p-0">
        {/* Tab bar */}
        <div className="flex border-b border-[var(--color-border)]">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                "inline-flex items-center gap-1.5 px-5 py-3 text-sm font-medium transition-colors border-b-2",
                activeTab === tab.id
                  ? "border-[var(--color-accent)] text-[var(--color-accent)]"
                  : "border-transparent text-[var(--color-text-muted)] hover:text-[var(--color-text-primary)]"
              )}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </div>

        {/* Tab content */}
        <motion.div
          key={activeTab}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.15 }}
          className="p-4"
        >
          {activeTab === "transcript" && (
            <TranscriptViewer
              segments={transcript.data?.segments ?? []}
              loading={transcript.isLoading}
              error={transcript.error}
              onRefresh={() => transcript.mutate()}
            />
          )}

          {activeTab === "scenes" && (
            <SceneTimeline
              scenes={scenes.data?.items ?? []}
              totalDuration={totalDuration}
              loading={scenes.isLoading}
              error={scenes.error}
              onRefresh={() => scenes.mutate()}
            />
          )}

          {activeTab === "events" && (
            <EventTimeline
              events={events.data?.items ?? []}
              loading={events.isLoading}
              error={events.error}
              onRefresh={() => events.mutate()}
              activeFilter={eventFilter}
              onFilterChange={setEventFilter}
            />
          )}
        </motion.div>
      </Card>
    </PageContent>
  );
}
