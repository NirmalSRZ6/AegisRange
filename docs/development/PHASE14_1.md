# Phase 14.1 · Shared interactive dashboard

[Demo](https://aegisrange.onrender.com/) · [Operating guide](PUBLIC_DEMO.md) · [Previous publication](PHASE14.md)

## Why the pages differed

The prior static script ran the standalone viewer build. The viewer entered through demo.html and showcase.tsx with showcase.css, a fixed five-case sample and three navigation views. Packaging selected demo.html, showcase assets, two copies of one JSON file, notices and the mark. It bypassed main.tsx, App, the route tree, shared styles, charts and research screens. The earlier host was serving exactly that output.

The dashboard build now enters the same main.tsx as development. App owns the rail, navigation groups, command search, collapsible sidebar, theme, settings, dialogs and route splits. The same CSS, type scale, SVG mark and icons apply to both builds. The static build selects HashRouter for reloadable deep links without server rewrites and substitutes demoProvider for the transport at build time. The ordinary build keeps BrowserRouter, REST and the live SOC stream. The historical viewer remains independently testable on loopback.

## Route and component review

The old viewer had case extracts, a detector comparison and an extract integrity check. It lacked the application workspaces below. Each row describes the reused page and how it operates publicly.

| Shared route | Public behavior and scope |
|---|---|
| / | Overview totals, interactive activity histogram, severity links, incidents, detector bars, trial outcomes and study excerpts. Refresh recalculates the current tab. |
| /lab | Lab form, resource browser and history. One baseline plus up to five temporary environments. Seeds rotate a subset of the 30 reviewed resources. Initialize, start, stop, snapshot, verify, restore, reset and archive in memory. |
| /experiments | All 25 scenario definitions, search, category, difficulty and capability filters. The runner offers recorded configurations on 12 scenarios and explains missing runs. |
| /experiments/history | Paged history, detail routes, expected and observed operations, JSON and trial timeline. |
| /agent | Model and task panel, history, stepped playback, execution steps, outcome and linked resource details. No prompt input. |
| /protection | Configuration cards, recorded AgentShield decisions, Lab decisions, filters and audit trail. Approval exercise only changes its own label. |
| /soc | Summary, recorded hourly volume, severity, alert and source breakdown. |
| /soc/events | Bounded chronological playback with compressed intervals, speed and seek. Grid search, filter, time range, pagination, drawer and correlation routes operate on the full archive. |
| /soc/alerts | Search, severity, acknowledgement and incident links. |
| /soc/incidents | Linked findings, notes, status transitions, disposition workflow and correlated timeline. |
| /endpoint | Seven synthetic Windows examples, health, shared event table, category chart and SHA-256 comparison of two sample strings. No monitoring controls. |
| /analytics | Frozen model splits and thresholds, confusion matrices, measured errors, comparison, operational windows and rules. No forest scores exist in the included operation windows. No training. |
| /benchmarks | Suite and trial history, family filter, paired pilot, eligibility checks, compatible comparisons and report links. |
| /forensics | Collection details, SHA-256 checks, modified copy exercise, handling history, timeline seek and replay. |
| /investigator | Recorded questions and validated citations into replay. Rejections and insufficient evidence remain visible. |
| /reports | Three sample PDFs, trial CSV, research JSON and evidence manifest. Detail pages export their own JSON. |
| /status | Public capability and storage information. No service probes. |
| /settings | Theme, rail, groups, reset and privacy guidance. |
| /project | Research objectives, source and local installation information. |

## Source and integrity

The reviewed Phase 14 disposable study supplied 32 experiments, 601 security events, 28 alerts, 15 incidents, 15 collections with 295 items, 10 agent sessions, 10 decisions, 10 benchmark suites with 16 trials, and 51 investigator records (44 completed and seven rejected). The 84 SOC detection events and 56 operation result windows are different populations. The held-out detector study remains separate from both. The original measurements, backend, schema, lockfiles and research prerelease are unchanged.

The maintainer can reproduce the projection from the matching disposable synthetic study on loopback with the backend environment using `python demo/prepare_dashboard.py`. This is a manual offline publication step. The script checks the study fingerprint and expected endpoint fixture health. Evidence views append custody records to the disposable database. Never use an operator database. Review the ignored staging directory, PDFs and CSV before running `node demo/seal.mjs`. The public checkout already contains the reviewed results. Building requires neither Python nor a database.

Study identifiers are remapped consistently. Hardware and model provenance used in compatibility checks is represented by equivalence groups. Notes, raw telemetry, model binaries, settings, server paths and original evidence packages stay private. The projected items use SHA-256 over compact UTF-8 JSON in stored property order before adding digest and byte count. The public collection checksum covers the ordered JSON array of item digests. These hashes verify consistency with the published baseline. They do not authenticate the original investigator, server or build system.

## Verification protocol

Capture the full local application on a disposable copy and compare six equivalent views at 1480 × 960 with the static build and deployed site in light mode. Inspect rail, header, type, spacing, cards, chart geometry, tables and action substitutions. The original screenshot attachment was unavailable in the active workspace, so the running application and checked-in gallery served as references.

The Edge harness in frontend/browser-dashboard.mjs covers 19 navigation entries plus eight detail paths at 11 viewports. It checks main content, page width, key chart bounds and header, tile and board overlaps. It also exercises navigation, temporary changes, playback, citations, report bytes and hostile preference values. It records initial chart visibility, resources and two browser heap samples during replay. Heap samples are sensitive to garbage collection. These checks cannot establish leak freedom, pixel identity across engines or physical device behavior. Hosted evidence is tied to the actual commit and deployment in the completion report.

## Local verification record

- PASSED · 174 backend tests, 53 frontend tests including seven new provider checks, lint, static types, local production, legacy viewer and public builds. Two frontend tests timed out during a contended run. The full rerun passed with the original timeouts.
- PASSED · npm audit and pip-audit on the installed lab environment reported no known vulnerabilities. Source and staged inventory checks covered 286 files and 271 npm entries.
- PASSED · Local Edge regression at widths 1366 and 375 including service loss and recovery. Reviewed six paired captures. The SOC replay controls were compacted after comparison. Its summary uses the same detection event and denied operation predicates as the local service.
- PASSED · Static preview with research listeners stopped. Edge checked 297 route and size combinations and all six report hub downloads. No unexpected application requests or console errors. Browser-internal downloads UI traffic was recorded separately.
- The local production demo occupied 1,256,042 bytes, including 823,210 bytes of JSON loaded by section. One cold preview visit made five initial requests with the chart present at 1,185 ms. The two short replay heap samples were 11,719,994 and 10,316,677 bytes. These are observations from a single desktop run.
