"use client";

import { FolderOpen } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { Badge } from "@/components/ui/Badge";
import { EmptyState } from "@/components/ui/EmptyState";
import { TableSkeleton } from "@/components/ui/Loading";
import { ErrorState } from "@/components/ui/ErrorState";
import { shortId, relativeTime } from "@/lib/utils";
import type { Project, ProjectStatus } from "@/types";

interface ProjectsTableProps {
  projects: Project[];
  loading?: boolean;
  error?: Error;
  onRefresh?: () => void;
}

const stagger = {
  animate: { transition: { staggerChildren: 0.04 } },
};

const row = {
  initial: { opacity: 0, y: 4 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.18, ease: "easeOut" },
};

export function ProjectsTable({
  projects,
  loading,
  error,
  onRefresh,
}: ProjectsTableProps) {
  if (loading) return <TableSkeleton rows={5} cols={4} />;
  if (error)
    return <ErrorState message={error.message} onRetry={onRefresh} />;
  if (projects.length === 0)
    return (
      <EmptyState
        icon={<FolderOpen className="size-10" />}
        title="No projects yet"
        description="Projects you create will appear here."
      />
    );

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-[var(--color-border)] bg-[var(--color-bg-base)]">
            <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">
              ID
            </th>
            <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">
              Name
            </th>
            <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">
              Status
            </th>
            <th className="px-4 py-3 text-left text-xs uppercase tracking-wide text-[var(--color-text-muted)] font-medium">
              Created
            </th>
          </tr>
        </thead>
        <AnimatePresence initial={false}>
          <motion.tbody variants={stagger} animate="animate">
            {projects.map((project) => (
              <motion.tr
                key={project.id}
                variants={row}
                className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-overlay)] transition-colors duration-100"
              >
                <td className="px-4 py-3">
                  <span className="font-mono text-xs text-[var(--color-text-muted)]">
                    {shortId(project.id)}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <span className="font-medium text-[var(--color-text-primary)]">
                    {project.name}
                  </span>
                  {project.description && (
                    <p className="text-xs text-[var(--color-text-muted)] mt-0.5 truncate max-w-xs">
                      {project.description}
                    </p>
                  )}
                </td>
                <td className="px-4 py-3">
                  <Badge
                    label={project.status}
                    variant="project"
                    status={project.status as ProjectStatus}
                  />
                </td>
                <td className="px-4 py-3 text-xs text-[var(--color-text-muted)]">
                  {relativeTime(project.created_at)}
                </td>
              </motion.tr>
            ))}
          </motion.tbody>
        </AnimatePresence>
      </table>
    </div>
  );
}
