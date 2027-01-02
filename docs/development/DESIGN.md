# Workspace design review

The pre-change Edge capture set is local under .run/before12. The landing illustration displaced useful activity. The long flat menu repeated links above the content on phones. Page-local CSS changed with import order. The event list buried timestamps inside prose and a fixed section served as a drawer without focus containment. Identifiers were hard to reuse. Grouped trials needed explicit comparability criteria. Replay steps and citations separated readers from their context. Service checks and asynchronous routes need explicit pending and failure feedback.

## Implementation plan

1. Give the local workspace a geometric mark, consistent typography, semantic colour tokens and a searchable, grouped rail. Use a native modal on phones. Preserve the existing URLs and scope links to implemented actions.
2. Lead with real synthetic counts and a time histogram with keyboard-accessible links. Distinguish observation time from the last event. Keep endpoint telemetry separate.
3. Share tables, badges, copy feedback, bars and focus-managed dialogs. Place context beside selected records on desktop and stack in reading order on phones. Make uncertainty and provenance visible beside results.
4. Split route code, keep system fonts, respect reduced motion and verify both colours, long values, empty data and connection failures in Edge. Keep evidence, tool decisions and advisory model output separate.

## Implementation

The faceted shield and open A use a two-tone teal silhouette. The same glyph serves the wordmark, narrow rail, loading view and favicon. Wordmark lettering inherits the theme. Local Segoe UI and Consolas fall back to system fonts. The token set in styles.css controls surfaces, text, borders, accent colours and shadows. Layout spacing uses 4 and 8 px increments with 16 px panel gaps. Dashboard rules are in dashboard.css.

App composes the grouped rail, header, native search dialog, preferences and route boundaries. Local storage contains theme, rail and folded groups only. Kit shares Modal, CopyValue, Badge, Grid and Bars. The grid filters and sorts the current server page only. research.tsx provides paging and download helpers. SVG, CSS bars and text values avoid separate chart dependencies. Mobile replaces the rail with a focus-managed dialog at 860 px. Tables scroll inside labelled containers. Additional event filters fold away on narrow screens. Reduced motion disables transitions. The [verification report](PHASE12.md) describes the actual checks and remaining limits.

## 0.13.0 refinements

History separates scenario, time, seed, short ID and status. Search applies to the visible page. Event search is server-side and the table has a separate page filter. On small screens the table keeps a focusable horizontal scroll region. The investigator distinguishes the source of facts from model output. The recorded viewer adds system theme support and opt-in replay with pause and frame controls.

Slow API calls display shared pending status after 250 ms until the last pending response or failure. Scope Tailwind discovery to the source directory for reproducible clean builds.

## Public dashboard

The [Phase 14.1 build](PHASE14_1.md) uses the same shell, icons, layout, charts, tables, responsive rules and themes. A compact status control opens scope and reset. Public routes use hash navigation and the static provider. Local research routes retain their original service connections. Only appearance preferences persist between public visits.
