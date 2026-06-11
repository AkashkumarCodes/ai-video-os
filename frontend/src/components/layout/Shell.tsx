import { Sidebar } from "@/components/layout/Sidebar";

export function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen bg-[var(--color-bg-base)]">
      <Sidebar />
      <main className="flex-1 ml-[220px] min-w-0" id="main-content">
        {children}
      </main>
    </div>
  );
}

export function PageHeader({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex items-center justify-between gap-4 mb-8">
      <div>
        <h1 className="text-[22px] font-semibold text-[var(--color-text-primary)] tracking-tight leading-tight">
          {title}
        </h1>
        {description && (
          <p className="text-sm text-[var(--color-text-secondary)] mt-1">
            {description}
          </p>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function PageContent({ children }: { children: React.ReactNode }) {
  return (
    <div className="max-w-[1280px] mx-auto px-8 py-10">
      {children}
    </div>
  );
}
