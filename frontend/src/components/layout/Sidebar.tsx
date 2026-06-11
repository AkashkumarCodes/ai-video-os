"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, FolderOpen, Cpu, Activity, Youtube } from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/",         label: "Dashboard", icon: LayoutDashboard },
  { href: "/channels", label: "Channels",  icon: Youtube },
  { href: "/projects", label: "Projects",  icon: FolderOpen },
  { href: "/jobs",     label: "Jobs",      icon: Cpu },
  { href: "/system",   label: "System",    icon: Activity },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside
      className="sticky top-0 h-screen shrink-0 flex flex-col w-[240px] bg-[var(--color-bg-subtle)] border-r border-[var(--color-border)] overflow-y-auto"
      style={{ zIndex: 30 }}
    >
      {/* Brand */}
      <div className="flex h-[56px] items-center gap-2.5 px-4 border-b border-[var(--color-border)] shrink-0">
        <div className="flex size-6 items-center justify-center rounded-md bg-[var(--color-accent)] shrink-0">
          <Cpu className="size-3.5 text-white" aria-hidden="true" />
        </div>
        <span className="text-[13px] font-semibold text-[var(--color-text-primary)] tracking-tight">
          AI Video OS
        </span>
      </div>

      {/* Nav group */}
      <nav className="flex-1 overflow-y-auto py-3 px-2" aria-label="Main navigation">
        <p className="px-3 mb-1.5 text-[10px] font-medium uppercase tracking-widest text-[var(--color-text-disabled)]">
          Platform
        </p>
        <ul role="list" className="space-y-0.5">
          {NAV.map(({ href, label, icon: Icon }) => {
            const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
            return (
              <li key={href}>
                <Link
                  href={href}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "relative flex items-center gap-2.5 px-3 py-2 rounded-[6px] text-[13px] transition-all duration-150",
                    active
                      ? "bg-[var(--color-bg-overlay)] text-[var(--color-text-primary)] font-medium"
                      : "text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-overlay)]"
                  )}
                >
                  {active && (
                    <span
                      className="absolute left-0 top-1/2 -translate-y-1/2 w-0.5 h-4 rounded-full bg-[var(--color-accent)]"
                      aria-hidden="true"
                    />
                  )}
                  <Icon
                    aria-hidden="true"
                    className={cn("size-[15px] shrink-0", active ? "text-[var(--color-accent)]" : "")}
                    strokeWidth={active ? 2 : 1.75}
                  />
                  {label}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Footer */}
      <div className="shrink-0 px-4 py-3 border-t border-[var(--color-border)]">
        <span className="font-mono text-[10px] text-[var(--color-text-disabled)]">v0.1.0</span>
      </div>
    </aside>
  );
}
