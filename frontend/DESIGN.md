# AI Video OS — Design System

> Every page in this platform must follow this document.
> When adding new pages (Channel Intelligence, Creator DNA, Gameplay, Blueprint, Render Queue),
> pull from the tokens and patterns here — do not introduce new primitives.

---

## Philosophy

**Dark-first. Minimal. High signal-to-noise.**

The UI should feel like a premium developer tool, not an admin dashboard.
Target references: Vercel, Linear, Cursor, Raycast.

Principles:
- Remove anything that doesn't carry information
- Use whitespace to create hierarchy, not decorative elements
- Every interactive element has a clear affordance
- Errors, empty states, and loading states are first-class citizens
- The interface recedes; the content leads

---

## Color System

All colors are defined as CSS custom properties in `globals.css` and referenced via Tailwind.

### Base Palette (Dark-first)

```
Background layers (darkest → lightest):
  --color-bg-base      #0a0a0b   Page background
  --color-bg-subtle    #111113   Card / panel background
  --color-bg-muted     #18181b   Elevated surface (dropdowns, modals)
  --color-bg-overlay   #1f1f23   Hover states, highlighted rows

Border colors:
  --color-border       #27272a   Default border (zinc-800)
  --color-border-muted #3f3f46   Subtle separator (zinc-700)

Text colors:
  --color-text-primary   #fafafa   Headings, primary labels
  --color-text-secondary #a1a1aa   Body, descriptions (zinc-400)
  --color-text-muted     #71717a   Timestamps, metadata (zinc-500)
  --color-text-disabled  #52525b   Disabled states (zinc-600)
```

### Accent Palette

```
Brand (violet):
  --color-accent         #8b5cf6   Primary CTA, active nav (violet-500)
  --color-accent-hover   #7c3aed   Hover state (violet-600)
  --color-accent-muted   #1e1b4b   Tinted background (indigo-950 approx)
  --color-accent-text    #c4b5fd   Text on dark tinted bg (violet-300)

Success (emerald):
  --color-success        #10b981   (emerald-500)
  --color-success-muted  #064e3b   (emerald-900)
  --color-success-text   #6ee7b7   (emerald-300)

Warning (amber):
  --color-warning        #f59e0b   (amber-500)
  --color-warning-muted  #451a03   (amber-950)
  --color-warning-text   #fcd34d   (amber-300)

Destructive (red):
  --color-danger         #ef4444   (red-500)
  --color-danger-muted   #450a0a   (red-950)
  --color-danger-text    #fca5a5   (red-300)

Neutral (info):
  --color-info           #3b82f6   (blue-500)
  --color-info-muted     #172554   (blue-950)
  --color-info-text      #93c5fd   (blue-300)
```

### Status → Color mapping

| Status    | Dot color         | Badge bg           | Badge text          |
|-----------|-------------------|--------------------|---------------------|
| pending   | amber-400         | amber-950          | amber-300           |
| running   | blue-400 (pulse)  | blue-950           | blue-300            |
| completed | emerald-400       | emerald-950        | emerald-300         |
| failed    | red-400           | red-950            | red-300             |
| retrying  | violet-400        | violet-950         | violet-300          |
| draft     | zinc-400          | zinc-900           | zinc-300            |
| active    | emerald-400       | emerald-950        | emerald-300         |
| archived  | zinc-500          | zinc-900           | zinc-500            |
| ok / up   | emerald-400       | emerald-950        | emerald-300         |
| error     | red-400           | red-950            | red-300             |

---

## Typography

Font stack: `var(--font-geist-sans)` (primary), `var(--font-geist-mono)` (monospace)

Fallback: `-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`

### Scale

| Token       | Size   | Weight | Line-height | Usage                        |
|-------------|--------|--------|-------------|------------------------------|
| display     | 2rem   | 600    | 1.2         | Hero / page title            |
| heading-1   | 1.5rem | 600    | 1.3         | Section headings             |
| heading-2   | 1.25rem| 500    | 1.4         | Card titles, sub-sections    |
| heading-3   | 1rem   | 500    | 1.5         | Group labels                 |
| body        | 0.875rem| 400   | 1.6         | Default body text            |
| small       | 0.8125rem| 400  | 1.5         | Secondary info, timestamps   |
| caption     | 0.75rem | 400   | 1.5         | Table captions, help text    |
| mono        | 0.8125rem| 400  | 1.6         | IDs, code, paths             |

### Rules
- Use `text-primary` for all interactive labels and headings
- Use `text-secondary` for descriptions and supporting text
- Use `text-muted` for timestamps, metadata, IDs
- Never use pure white (`#ffffff`) — use `--color-text-primary` (`#fafafa`)
- Monospace for: UUIDs, file paths, version strings, job IDs

---

## Spacing Scale

Follow Tailwind's default 4px base unit. The canonical spacings used in this product:

| Token  | px   | Usage                              |
|--------|------|------------------------------------|
| 1      | 4px  | Icon padding, tight inline gaps    |
| 2      | 8px  | Compact element spacing            |
| 3      | 12px | Default inline gap                 |
| 4      | 16px | Component internal padding         |
| 5      | 20px | Card padding (mobile)              |
| 6      | 24px | Card padding (desktop), section gap|
| 8      | 32px | Between major sections             |
| 10     | 40px | Page top padding                   |
| 12     | 48px | Large section breaks               |
| 16     | 64px | Full-page vertical rhythm          |

**Layout constants:**
- Sidebar width: 240px (collapsed: 64px — future)
- Content max-width: 1280px
- Page horizontal padding: px-6 (mobile), px-8 (desktop)
- Top header height: 56px

---

## Borders & Radius

```
Border width:    1px always (never 2px for structural borders)
Border color:    --color-border (default), --color-border-muted (subtle)

Radius scale:
  sm:   4px   inline elements, small badges
  md:   8px   buttons, inputs, small cards
  lg:   12px  cards, panels
  xl:   16px  modals, large surfaces
  full: 9999px pill badges, avatars
```

---

## Shadows & Elevation

Dark interfaces use border + subtle glow, not drop shadows.

```
Level 0 (flat):     border only
Level 1 (raised):   border + box-shadow: 0 1px 3px rgba(0,0,0,0.4)
Level 2 (floating): border + box-shadow: 0 4px 16px rgba(0,0,0,0.5), 0 1px 3px rgba(0,0,0,0.3)
Level 3 (modal):    border + box-shadow: 0 8px 32px rgba(0,0,0,0.6), 0 2px 8px rgba(0,0,0,0.4)
```

---

## Cards

Cards are the primary content container. All cards share these traits:

```
Background:   --color-bg-subtle (#111113)
Border:       1px solid --color-border
Border-radius: 12px (lg)
Padding:      24px (p-6) desktop, 20px (p-5) mobile
```

### Card variants

| Variant  | Border           | Background        | Use case                    |
|----------|------------------|-------------------|-----------------------------|
| default  | border           | bg-subtle         | Standard content card       |
| muted    | border-muted     | bg-base           | Secondary info panels       |
| accent   | violet-500/30    | accent-muted      | Highlighted / CTA cards     |
| danger   | red-500/30       | danger-muted      | Error surfaces              |
| success  | emerald-500/30   | success-muted     | Positive status surfaces    |

### Stat card anatomy

```
┌─────────────────────────────┐
│  Icon (24px)   Label        │  ← text-secondary, small
│                             │
│  Value (heading-1)          │  ← text-primary
│  Sub-label (caption)        │  ← text-muted
└─────────────────────────────┘
```

---

## Tables

All data tables share these traits:

```
Header row:   bg-base, text-muted, caption size, uppercase tracking-wide
Body rows:    bg-subtle on hover → bg-overlay
Row height:   52px min
Border:       bottom border between rows, color: border
Padding:      px-4 py-3 per cell
```

### Column patterns

- **ID column**: monospace, text-muted, max 8 chars truncated
- **Name/Title**: text-primary, medium weight
- **Status**: always a `<Badge>` component
- **Date/Time**: relative time ("2 min ago"), text-muted, small
- **Actions**: right-aligned, icon buttons only, visible on hover

### Empty state (inside table)

Centered, full-width cell spanning all columns:
```
Icon (48px, text-muted)
Heading (heading-3)
Description (body, text-secondary)
Optional CTA button
```

---

## Badges

Badges communicate status and category. Always use the `<Badge>` component.

```
Size:         Default — px-2.5 py-0.5, text-xs, rounded-full
              Large   — px-3 py-1, text-sm, rounded-full

Anatomy:      Optional dot (4px circle) + label text
Dot pulse:    Only for "running" status (CSS animation)
```

See Status → Color mapping table above for per-status colors.

---

## Buttons

```
Primary:   bg-accent, text-white, hover:bg-accent-hover
Secondary: bg-bg-muted, text-primary, border, hover:bg-overlay
Ghost:     transparent, text-secondary, hover:text-primary hover:bg-overlay
Danger:    bg-danger-muted, text-danger-text, border border-red-500/30
Disabled:  opacity-40, cursor-not-allowed, no hover effect

Sizes:
  sm:  h-8,  px-3, text-sm
  md:  h-9,  px-4, text-sm  (default)
  lg:  h-10, px-5, text-base

Border-radius: md (8px)
Transition: colors 150ms ease
```

---

## Animations

Using Framer Motion. Rules:

- **Subtle only** — motion should inform, not entertain
- **Duration cap** — no animation longer than 300ms for UI feedback; 500ms for page transitions
- **Easing** — `ease-out` for entrances, `ease-in` for exits

### Standard motion tokens

```ts
// Page / section entrance
fadeUp: {
  initial: { opacity: 0, y: 8 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.25, ease: 'easeOut' }
}

// List stagger
stagger: {
  animate: { transition: { staggerChildren: 0.04 } }
}

// Item within stagger
staggerItem: {
  initial: { opacity: 0, y: 6 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.2, ease: 'easeOut' }
}

// Hover lift (cards, rows)
hoverLift: {
  whileHover: { y: -1, transition: { duration: 0.15 } }
}
```

### Skeleton loading

Pulse animation using Tailwind `animate-pulse` on `bg-border` blocks.
Match skeleton geometry exactly to the loaded content shape.

### Transitions

Page transitions: `opacity 0→1, y 8→0, 250ms ease-out` via layout wrapper.
Tab switches: `opacity 0→1, 150ms`.
Modal open: scale `0.97→1, opacity 0→1, 200ms`.

---

## Icons

Icon library: [lucide-react](https://lucide.dev)

Rules:
- Default size: 16px (`size-4`) for inline, 20px (`size-5`) for standalone
- Nav icons: 18px (`size-[18px]`)
- Empty state icons: 40px (`size-10`), `text-muted`
- Always pair icons with accessible labels (sr-only or aria-label)
- Never use emoji as icons

### Icon → concept mapping

| Concept        | Icon               |
|----------------|--------------------|
| Dashboard      | `LayoutDashboard`  |
| Projects       | `FolderOpen`       |
| Jobs           | `Cpu`              |
| System         | `Activity`         |
| Settings       | `Settings`         |
| Status OK      | `CheckCircle2`     |
| Status Error   | `XCircle`          |
| Status Warning | `AlertTriangle`    |
| Retry          | `RotateCcw`        |
| Delete         | `Trash2`           |
| View/Open      | `ExternalLink`     |
| Copy           | `Copy`             |
| Refresh        | `RefreshCw`        |
| Search         | `Search`           |
| Filter         | `SlidersHorizontal`|
| Close          | `X`                |

---

## Page Layouts

### Shell

```
┌──────────────────────────────────────────────────────┐
│  Sidebar (240px fixed)  │  Main content area          │
│  ─────────────────────  │  ─────────────────────────  │
│  Logo + brand           │  Header (56px)              │
│                         │    Page title + actions     │
│  Nav items              │  ─────────────────────────  │
│    Dashboard            │  Page content               │
│    Projects             │    max-w-[1280px] mx-auto   │
│    Jobs                 │    px-6 md:px-8             │
│    System               │    py-8                     │
│                         │                             │
│  ─────────────────────  │                             │
│  Version tag            │                             │
└──────────────────────────────────────────────────────┘
```

### Dashboard layout

```
Stats row (4 cards, responsive grid)
──────────────────────────────────
Recent Jobs table (last 10)    │  System Health (sidebar card)
                               │  Recent Events list
```

### Projects layout

```
Page header: title + "New Project" button (future)
──────────────────────────────────
Filter bar (status tabs)
──────────────────────────────────
Projects table (full width)
```

### Jobs layout

```
Page header: title + filter controls
──────────────────────────────────
Status tab filters
──────────────────────────────────
Jobs table with expandable log preview
```

### System layout

```
Status overview row (3 health cards: DB, Storage, Queue)
──────────────────────────────────
Info grid (Version, Environment, Worker Count, Uptime)
```

---

## Empty States

Every list, table, and data surface must have an empty state.

```
┌──────────────────────┐
│                      │
│   [Icon 40px]        │
│   No projects yet    │  ← heading-3, text-primary
│   Create your first  │  ← body, text-secondary
│   project to start.  │
│                      │
│   [Action Button]    │  ← optional
│                      │
└──────────────────────┘
```

Centered vertically and horizontally within its container.
Minimum height: 240px.

---

## Loading States

Three patterns:

1. **Skeleton** — for known content shapes (tables, cards). Use `animate-pulse` on `bg-border` blocks.
2. **Spinner** — for actions (button click, form submit). 16px spinning ring, accent color.
3. **Full-page** — initial app load only. Centered logo + subtle spinner.

Never show a blank white/black flash. Always mount skeletons before data arrives.

---

## Error States

```
┌──────────────────────┐
│   [XCircle 40px]     │  ← text-danger
│   Something went     │  ← heading-3, text-primary
│   wrong              │
│   Error message here │  ← body, text-secondary
│                      │
│   [Retry button]     │  ← ghost variant
└──────────────────────┘
```

---

## Responsive Breakpoints

```
Mobile:   < 768px   (sm)  — sidebar collapses (future), single column
Tablet:   768–1024px (md) — sidebar visible, 2-col grids
Desktop: > 1024px   (lg)  — full layout, 4-col stat grids
Wide:    > 1280px   (xl)  — content capped at max-w-[1280px]
```

Mobile-first CSS. Stats grid: `grid-cols-1 sm:grid-cols-2 lg:grid-cols-4`.

---

## Do's and Don'ts

**Do:**
- Use `border` not `shadow` for card separation in dark UI
- Pair every status with a colored dot or badge — never text-only
- Keep icon sizes consistent within a context
- Use relative timestamps ("2 min ago") for recent events; absolute for older ones
- Use `font-mono` for all IDs and technical strings
- Include `aria-label` on every icon-only button

**Don't:**
- Use `bg-white`, `bg-gray-100`, or any light background
- Mix badge styles on the same page
- Animate layout (width/height changes) — only transform/opacity
- Use tooltips as the primary affordance
- Use more than 3 font sizes in a single card
- Add decorative gradients that don't carry meaning
