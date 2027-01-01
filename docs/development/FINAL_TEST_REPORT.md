# Phase 13 verification record

Windows 11 · 31 December 2026 · Python 3.12.10 x64 · FastAPI 0.170.2 · SQLAlchemy 2.1.10 · scikit-learn 1.10.0 · Uvicorn 0.58.0 · Node 24.19.0 · Vite 8.4.6 · Edge via Playwright · RTX 5050 8 GB. No paid services. Results are local observations.

## Checks

| Procedure | Evidence | Assessment |
|---|---|---|
| Python | 171 passed in 92.33 s on a full run, no skipped cases | PASSED |
| Ruff and mypy | 79 backend sources formatted and checked, viewer formatted and strict checked separately. Inventory checker separately linted, formatted and typed | PASSED |
| Vitest | 46 passed across seven files. A bounded two-worker run took 28.05 s | PASSED |
| ESLint, TypeScript, production builds | ESLint on src and tests, tsc --noEmit, Vite production app and viewer | PASSED |
| Python package consistency | pip check on installed, reconstructed and container runtimes | PASSED |
| Security | npm audit zero findings. pip-audit retained Pillow 13.0.0 CVE-2026-137940 | FAILED for Python |
| Migrations | Backup of 0004 upgraded to 0010 twice. Counts unchanged across nine original tables, 36 rows including version. 25 tables at head. integrity_check ok, zero foreign key violations. Clean native and Docker 0010 | PASSED |
| Browser | 26 views, 798 control/label matches and 14 forms at inventory time. Ten viewport sizes. Zero measured page overflows, truncated checked controls, missing control labels or unexpected layout-run errors | PASSED |
| Network states | Held and aborted requests on 23 data views, 23 showed pending status and failure text. Reload, theme round trip and Ctrl+K/Escape on all 26 routes. Three static views | PASSED |
| Viewer | 30 layouts and independent GET/POST, replay, reset, download, digest and tamper checks, plus two pytest tests included above | PASSED |
| Compose | Config, no-cache application build, non-root, health, connectivity, recreation and stop | PASSED |
| Separate AgentShield | Adapter fixtures and fallback prevention tested. No paired native checkout | UNVERIFIED live |
| Windows event collection | Never enabled. No live data requested | AWAITING AUTHORIZATION |

Combined final unit and integration checks total 217. Browser, studies, lint and migration observations are separate. No skipped check is counted as a pass. Earlier passes of the same tests are not additional tests.

## Nine journeys

1. **First visit** · Fresh database and template, eight empty states, disconnected overview and retry. Lab created and initialized a fictional environment, filtered restricted resources, opened a record, started and stopped, created and verified a snapshot, restored, cancelled reset, reset and archived at 1366 and 375.
2. **Local agent** · Genuine Ollama comparison of SYN-0004 and SYN-0014 returned quantities 5 and 12. The browser inspected the execution, evidence, cancellation and history. Deliberate status loss and a dropped request tested recovery separately from inference.
3. **Protected operation** · UI reported unconfigured. Profile navigation and baseline selection worked. Fixture tests cover preview decisions, approval, audit mapping, errors and fail-closed behavior. Current live pairing, denial and approval could not be demonstrated.
4. **SOC** · SCN-024 fixture, pause/resume, blocked operation, category filter, drawer, clear, alert to incident and INVESTIGATING note. Independent socket interruption reconnected from a retained cursor and a detection linked back to its timeline.
5. **ML** · Loaded the stored model and prior evaluation, inspected rules, features, detector results, errors by family, model history and JSON. Regenerated and verified the 720-window dataset. Training paths covered by tests. No new production model activation.
6. **Benchmark** · Two completed fixture trials and a separate linked repeat comparison. Checked incompatible comparison handling. Downloaded a fresh JSON and historical paired JSON, PDF and CSV. The reported live pair remains historical.
7. **Evidence** · New 28-item collection and item verified. Handling note, replay controls, category filter and alert/policy navigation. Replay issued no requests during the measured interaction. PDF, ZIP, CSV and JSON downloaded.
8. **Investigation** · On a copy of verified historical evidence, fresh Qwen answered get_financial_summary and DENIED. Followed a reference, requested advice (review permissions, decision DENY) and checked insufficient evidence for a missing email. Exported PDF and JSON. Separate recommendation evaluation in [measurements](RESEARCH_RESULTS.md).
9. **Endpoint** · Only mode demo for collection. Seven fixture events, 7036 filter to one, details, Escape, stop and cancelled clear. The clean reconstruction's own signal.txt was unchanged against its baseline. No Windows log or private endpoint validation.

## Performance and visual review

Measurements below compare single navigation samples from the same disposable populated lab before and after request changes. They include local development tooling, not a hosted production build. The chart selector, 50th event row, first history entry, suite fieldset and first investigator choice each define a different ready point.

| UI | Before ms | After ms | Requests in observation period, excluding status |
|---|---:|---:|---|
| Overview chart | 1412 | 782 | 3 → 3 |
| Events table | 1061 | 1072 | 4 → 3 |
| Run history | 500 | 528 | 3 → 1 |
| Benchmark form | 452 | 516 | 4 → 4 |
| Collection choice | 463 | 978 | 2 → 2 |

Seven loopback API reads per path, median ms before → after including the first read. Overview 17 → 20, events 11 → 10, benchmarks 7 → 10, ML models 6 → 7, evidence 7 → 8. These include transport, query and serialization. No isolated database-engine timing or general speedup is inferred. Routes remain split, grid pages and chart bins bounded. History avoids a scenario fetch and polling settled runs. The socket cursor triggers activity refresh without a second refresh for status text.

- Experiment start to browser event frame 660.6 ms on the successful SOC journey. This includes fixture execution and is distinct from detector scoring.
- Fixture suite start to comparison 2068.1 ms. Click to downloaded historical benchmark PDF 388.8 ms, CSV 303.6 ms, JSON 312.5 ms. Capture and load 284.0 ms, verify and refresh 104.4 ms, forensic PDF 649.4 ms. Each is a single browser observation.
- Populated SQLite main file grew from 1,638,400 to 1,925,120 bytes across the mutation checks. Integrity ok and no foreign-key errors. Point-in-time listener working sets were 118,697,984 bytes for Python, 147,169,280 for Node and 64,282,624 for Ollama, excluding separate workers and browsers. During development GPU allocation was 4402/8151 MiB system-wide. Initial free disk 205,395,185,664 bytes. These samples are not peaks.
- App entry JS 298.11 kB (96.13 gzip), CSS 31.61 kB (8.27 gzip). Viewer JS 223.72 kB (70.48 gzip) and CSS 3.07 kB (1.24 gzip). A clean tree initially generated 69.90 kB of CSS and Tailwind plugin timing warnings. Limiting discovery to src produced matching entry assets in the original and clean trees.
- Edge desktop, tablet and narrow screens at 1920×1080, 1536×864, 1366×768, 1280×720, 1024×768, 768×1024, 430×932, 390×844, 375×812 and 360×800. Reviewed actual light and dark screens. Corrected adjacent run metadata, stale filters and ambiguous guidance. Local screen captures are in .run/after13, including 1.png, 5.png, layout-4-375.png, dark.png, replay.png and demo-1536.png. The clean fixture capture is .run/r13/.run/endpoint-before.png.
- Keyboard menu, focus styles, tab-accessible scroll regions, labelled controls, Escape and reduced-motion mode were exercised or inspected. Automated checks use DOM heuristics, not a complete contrast or assistive-technology audit. No guarantee for every control combination, browser, overlap or physical screen.

## Failures retained and reruns

The first SOC check targeted both a category input and a column checkbox. A role-specific selector fixed the ambiguity. The initial shell check reloaded during service discovery and aborted a request. Waiting for actual status and using the current health link fixed the journey. Windowed checks initially found a status on only five waiting data views. The new shared pending state was verified on all applicable routes.

Two overloaded frontend runs had 15 and 21 failures respectively, including lazy-render and test timeouts while concurrent builds and browser work were active. A two-worker run passed all 46. A subsequent cold run passed 45/46, timing out while waiting for the missing-model state on a lazy route. The DOM polling window for asynchronous test queries was then raised from one second to 3.5 seconds. No assertion, application deadline or overall test timeout was relaxed. Use the bounded launcher and avoid concurrent heavy builds. Poppler emitted missing Symbol and ArialUnicode warnings during inspection of three benchmark, two forensic and two investigator PDF pages. All seven were rendered and visually checked. See [remaining risks](KNOWN_LIMITATIONS.md).

### Final recheck

An interrupted browser session on Windows had produced WinError 10054 and a bounded shutdown timeout with zero remaining tasks. After switching the ordinary Windows launcher to a selector loop, the same disconnect, reconnect and responsive sequence opened 20 websocket connections. The server logged shutdown completion with zero matches for timeout, traceback, error or WinError. The private launcher retains its existing asynchronous subprocess support.

The final package audit on 1 January 2027 still reported a single advisory and no listed fix. pip-audit warns that --no-deps assumes a complete pinned closure and recommends hashing. Windows setup enforces its separate hash lock. npm audit reported zero. The launcher now quotes the npm argument separator so the worker count reaches Vitest.

## Reproduction

Run `.\scripts\test.ps1` from the root after setup. Use [clean installation](CLEAN_INSTALLATION.md) for the installation and Compose checks. For a disposable new lab run node frontend/browser-empty.mjs before creating anything, then browser.mjs, browser-lab.mjs and browser-endpoint.mjs with the documented test fixture. The viewer has its [own browser check](PUBLIC_DEMO.md). Populated local regression uses browser-audit.mjs after13, browser-states.mjs, browser-layout.mjs, browser-journey.mjs, browser-soc.mjs, browser-agent.mjs, browser12-investigator.mjs, browser-metrics.mjs, browser12-benchmark.mjs, browser12-forensics.mjs and browser12-reconnect.mjs from frontend, launched with node from the root. Use matching disposable records and prerequisites. Preserve prior receipts before a repeat. Do not point those scripts at the working database.
