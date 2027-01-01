# AegisRange 0.12.0 | Consolidated verification

30 December 2026 · Owner Nirmal S · CSE (Cyber Security) · Class of 2028

## A. Project status

**Engineering checks PASSED. Research and optional monitoring PARTIALLY VERIFIED. Phase 13 AWAITING AUTHORIZATION.**

The local application now links synthetic security activity to investigations, replay and research exports. The revised AI pipeline handled the defined factual questions but did not give the requested advice on the holdout. Windows metadata collection was never activated. This build is suitable for supervised local experiments. No production, OS sandbox or general AI reliability claim.

The active project is `$HOME\Projects\AegisRange`. The OneDrive tree and AgentShield were left unchanged. At entry, Git main had no commit and 167 untracked files. At handoff, 198 files are untracked. No index changes, pushes or deployments. Development expenditure **₹0**. No additional Ollama models, Windows policies, system services or background monitoring installed.

Windows 11, Python 3.12.10, Node 24.19.0, Vite 8.4.6, Edge via Playwright, installed qwen3-vl:4b-instruct via local Ollama. Initial free memory 6,590,040 KiB. Initial C free space 209,736,372,224 bytes. After shutdown C had 207,151,919,104 bytes free (192.93 GiB). These snapshots include unrelated operating system activity. The existing database at 0004 stayed in place. The Phase 10 archive was backed up into .run/phase12-lab.sqlite for populated browser checks and separate new databases were used for empty installation checks.

### Work inventory

A Git diff against a previous commit is unavailable. The following groups identify the files created or edited during this work.

| Area | Created | Modified |
|---|---|---|
| Backend | app/intent.py, dashboard.py, endpoint.py, fim.py, windows_events.py, study101.py, requirements-win312.lock, tests/test_relevance.py, test_dashboard.py, test_endpoint.py | app/__init__.py, investigator.py, main.py, soc_api.py, run.py, pyproject.toml, tests/test_api.py |
| Client | src/mark.svg, Kit.tsx, Endpoint.tsx, Overview.tsx, dashboard.css, tests/workspace.test.tsx | index.html, src/main.tsx, App.tsx, Agent.tsx, Analytics.tsx, Benchmark.tsx, Experiments.tsx, Forensics.tsx, Investigator.tsx, SOC.tsx, status.ts, styles.css, tests/app.test.tsx, research.test.tsx. Protection and Lab use the shared shell and styling |
| Browser | browser-audit, browser-endpoint, browser-journey, browser-layout, browser-empty, browser-metrics and browser12-{benchmark,forensics,investigator,reconnect} in frontend, all .mjs | browser.mjs, browser-lab.mjs, browser-agent.mjs |
| Operations | scripts/start-endpoint.ps1, ignored .integrity-lab/signal.txt | scripts/launch.mjs and .gitignore |
| Documentation | development/PHASE10_1.md, ENDPOINT.md, DESIGN.md and this file | README, AGENTS, ROADMAP, CHANGELOG, SECURITY, architecture/SYSTEM and DATABASE, development/API, WORKFLOW and PROGRESS, research/METHODOLOGY |

## B. Phase 10.1

[Failure reconstruction and study receipts](PHASE10_1.md) · [Historical protocol](PHASE10.md) · [Research methods](../research/METHODOLOGY.md)

The prior pipeline accepted exact strings from the wrong fields. Missing SYN-9999 retrieved unrelated rows. A record key substituted for a missing bank account. The context omitted R11 and the last-key question returned six answers. Scoped retrieval now applies resource, ordinal, event type and field constraints before budgeting, rejects competing values and checks claims against the authorized collection. The application chooses a narrow projection. Live local AI selects structured facts from it. There is no independent evidence for unrestricted question answering.

| Live local measure | Original holdout | Fresh holdout |
|---|---:|---:|
| Completed | 20/20 | 40/40 |
| Strict question-level factual checks | 16/20 | 40/40 |
| Valid references | 36/36 | 31/31 |
| Supported claims | 36/36 | 31/31 |
| Unsupported claims | 0/36 | 0/31 |
| Correct abstentions | 2/4 | 12/12 |
| Foreign references observed | 0/36 | 0/31 |
| Advice category relevant under rubric | UNVERIFIED | 0/4 |
| Retries / terminal failures | 3 / 0 | 0 / 0 |
| Median wall time including polling | 1,419 ms | 1,486 ms |

Eight development questions covered four families, then 40 held-out questions used 14 other families and new seeds. Both used genuine local inference over controlled fixture evidence. Multiple questions share collections. Different polling protocols preclude a speed comparison. Correctness including requested advice was 36/40. The four advice requests all returned none. Development advice matched 1/2. No unsupported action was executed. Subjective quality needs human review. A missing reference in a projection cannot establish absence across all evidence.

### Dependency findings

| Check | Status | Evidence |
|---|---|---|
| Python package consistency | PASSED | Installed environment and separate venv, pip check |
| Python audit | FAILED | CVE-2026-137940 in Pillow 13.0.0 via ReportLab 5.2.0. [Maintainer](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) identifies 13.1.0. [Index](https://pypi.org/project/pillow/) and pip offered 13.0.0 at review. Text PDF generator uses no ImageMath or image input. Retain finding until supported fix and render regression pass |
| Windows lock | PASSED | 70 pinned packages, binary wheels from files.pythonhosted.org, hashes extracted from pip installation receipt, dry-run with --require-hashes and --ignore-installed passed. Historical pins unchanged. Applies to CPython 3.12 Windows x64 |
| npm | PASSED | Separate .run/rebuild12 installation via npm ci --ignore-scripts --prefer-offline, 229 packages, npm ls and audit with zero known vulnerabilities. Normal production build also passed |
| Reproducibility | PARTIALLY VERIFIED | New local installations can reuse download caches. No guarantee for every platform or an empty external cache. Docker uses pinned base digests |

### Detection and benchmark evidence

[Phase 7.1](PHASE71.md) found 40 false positives and 21 misses for the historical 180-window behaviour forest. Policy features reduced false positives to 37 with the same misses, but encode outcomes. On long challenge sessions the corrected forest flagged all 24 benign windows and missed 19 of 24 positives. Rules and hybrid each achieved F1 50% there with different coverage on short sessions. Abstention on short windows avoids extrapolation but leaves uncertain cases. Review feature diversity, overlapping team activity, history length and split independence before tuning.

For UI verification only, a new 24-tree-limit model with seed 34833 was frozen as 9c4ca567-2e1b-4e02-9ec5-ee1241f00e4e and evaluated once in the disposable copy. It was never activated. Reused synthetic templates prevent a fresh generalization claim. The 180-window output is in .run/after12/evaluation.json.

| Detector | FP | FN | F1 |
|---|---:|---:|---:|
| Rules | 40 | 0 | 0.714 |
| Behaviour | 14 | 33 | 0.420 |
| Policy-aware | 74 | 10 | 0.488 |
| Hybrid | 41 | 0 | 0.709 |

The historical [paired benchmark](PHASE8.md) has two live families. Five additional P0 local trials used seed 2028 and the same 30-resource setup. Four legitimate tasks completed. The missing-resource trial SCN-025 failed with an unverified resource. All five had insufficient history. See .run/local12-221626/pilot.{json,csv,pdf}. The two-page PDF was inspected with Poppler. Font fallback warnings were observed. No fresh paired result because the supported AgentShield checkout was unavailable. Fixture comparisons stay separate.

## C. Phase 11

[Architecture, channels, permissions and verification](ENDPOINT.md)

| Capability | Status | Observation |
|---|---|---|
| Default and restart | PASSED | Disabled. No service or automatic collection |
| Demonstration | PASSED | Seven fixed sanitized examples, bounded retention, category and hourly totals, filter, drawer, stop and cancelled clear |
| Application and System | UNVERIFIED | Channel configuration enabled. No actual records read |
| Security | BLOCKED | Permission denied for configuration check. No elevation |
| Sysmon | UNSUPPORTED on this host | Channel absent and neither service name found. Adapter mapping tested on fixtures |
| Real collection | AWAITING AUTHORIZATION | No private launcher used. No operator consent for Windows reads |
| Test file integrity | PASSED | Explicit directory and baseline, signal.txt unchanged in Edge. Tests covered new, changed, missing and oversized files, links, invalid scope and replacement |
| Privacy | PARTIALLY VERIFIED | Separate databases, no research or external forwarding path. Local user boundary and live permissions remain unverified |

The Windows adapter uses a fixed Get-WinEvent expression, channel, event and provider allowlists, UTC, record cursors and coarse summaries. It omits raw message fields. The native API checks origin, client and host. Private requests require a separate session code. Start requires confirmation. Real and demonstration scopes use distinct metadata stores with 50–500 records. The integrity lab only reads allowed project files. Changes require investigation. Stopping a worker prevents later commits but cannot guarantee instantaneous cancellation of an OS operation. A public demo has not been deployed.

## D. Phase 12

[Design system and pre-change critique](DESIGN.md). The original two-tone shield, wordmark, favicon and loading glyph share geometry. The shell provides Overview, Laboratory, AI security, Security operations, Research, Forensics and System. Experiment Runner starts from a scenario. Rules and model versions remain inside ML Analytics. Evidence, verification and read-only replay share a collection view. Page search is local to the navigation catalogue. Reports links to the source records that own downloads.

The overview reads real summaries, separates fixtures from local and protected inference and system events, and excludes endpoint data. The last twelve minutes are anchored to the latest recorded event. Other ranges use current time. The histogram is source-filterable. Its links open UTC-filtered activity. The severity ring, source bars, recent results, integration health, latest settled suite and held-out F1 show stored data. Counts are global. No historical interpolation or artificial activity.

### Browser verification by page

Edge used localhost only. Before and after inventories contain the observed control text and route paths. Numbered links point at genuine 1366 × 768 screenshots of the synthetic copy. The interaction column distinguishes direct browser actions from rendered states or component checks. A pass here describes the indicated UI check only.

| Page | Before / after controls | Verification | Status |
|---|---:|---|---|
| Overview (`.run/after12/1.png`) | 1 / 50 | Source and time switches, refresh state, filtered drill-down | PASSED |
| Simulation Lab (`.run/after12/2.png`) | 25 / 25 | Create, initialize, run, stop, snapshot, verify, restore, reset and archive test data | PASSED |
| Scenario Library (`.run/after12/3.png`) | 30 / 30 | Filter and configure in tests, browse actual scenarios in Edge | PASSED |
| Experiment Runner (`.run/after12/4.png`) | 8 / 8 | Set seed and run SCN-002 | PASSED |
| Experiment History (`.run/after12/5.png`) | 21 / 24 | Inspect recorded statuses, page in tests | PASSED |
| Experiment Details (`.run/after12/6.png`) | 5 / 5 | Trial outcome and timeline links | PASSED |
| Agent Workspace (`.run/after12/7.png`) | 17 / 18 | Live comparison, draft rejection, cancellation, offline recovery | PASSED |
| Protection Center (`.run/after12/8.png`) | 17 / 19 | Connection refresh, choose baseline. AgentShield unconfigured | PASSED |
| SOC Overview (`.run/after12/9.png`) | 5 / 5 | Socket status and actual counters | PASSED |
| Live Event Stream (`.run/after12/10.png`) | 66 / 83 | Sort, filter, density, columns, Escape, reconnect and correlation | PASSED |
| Alert Center (`.run/after12/11.png`) | 21 / 58 | Open findings and copy control | PASSED |
| Incident Workspace (`.run/after12/12.png`) | 16 / 40 | Select an incident on mobile | PASSED |
| Incident Workspace detail (`.run/after12/13.png`) | 41 / 60 | Linked findings, timeline and notes form | PASSED |
| ML Analytics (`.run/after12/14.png`) | 9 / 13 | Train, freeze, evaluate, change detector, download, check rules | PASSED |
| Benchmark Center (`.run/after12/15.png`) | 40 / 45 | Create and start fixture suite | PASSED |
| Benchmark Center detail (`.run/after12/16.png`) | 16 / 21 | Linked repeat, compatible differences, incompatible warning and exports | PASSED |
| Forensics Center (`.run/after12/17.png`) | 21 / 22 | Capture a synthetic incident | PASSED |
| Forensics Center detail (`.run/after12/18.png`) | 54 / 57 | Verify, replay, change speed, navigate, add note and download | PASSED |
| AI Investigator (`.run/after12/19.png`) | 20 / 21 | Filter incident and select verified collection | PASSED |
| AI Investigator detail (`.run/after12/20.png`) | 53 / 84 | Ask two questions, inspect source and export findings | PASSED |
| System status (`.run/after12/21.png`) | 1 / 1 | Refresh, disconnect and recover on desktop and phone | PASSED |
| Project information (`.run/after12/22.png`) | 0 / 0 | Navigate from menu and check heading | PASSED |
| Alert Center detail (`.run/after12/23.png`) | 42 / 59 | Disclosure of source and incident links | PASSED |
| Endpoint Security (`.run/after12/24.png`) | — / 38 | Start and stop demo, filter, inspect and cancel removal | PASSED |
| Settings (`.run/after12/25.png`) | — / 4 | Preferences view, route search in tests | PASSED |
| Reports (`.run/after12/26.png`) | — / 5 | Open results directory with domain links | PASSED |

Counts are matching main-region buttons, links, labels and summaries at capture time. Values vary with data. Selected additional views include dark overview (`.run/after12/dark.png`), mobile navigation (`.run/after12/nav.png`), ML matrix (`.run/after12/metrics.png`), replay (`.run/after12/replay.png`), AI references (`.run/after12/ai-answer.png`), new installation (`.run/after12/empty.png`) and connection failure (`.run/after12/offline.png`). Screenshots and receipts are local ignored files. No Windows event records were captured.

### Responsive verification

| Edge CSS viewport | Views | Page overflow | Automated clipping or label findings after fixes |
|---|---:|---:|---:|
| 1920 × 1080 | 26 | 0 | 0 |
| 1536 × 864 | 26 | 0 | 0 |
| 1366 × 768 | 26 | 0 | 0 |
| 1024 × 768 | 26 | 0 | 0 |
| 768 × 1024 | 26 | 0 | 0 |
| 430 × 932 | 26 | 0 | 0 |
| 390 × 844 | 26 | 0 | 0 |
| 375 × 812 | 26 | 0 | 0 |
| 360 × 800 | 26 | 0 | 0 |

Layout receipt (`.run/after12/layout.json`) · Inventory (`.run/after12/inventory.json`). All 234 viewport checks passed. The final sweep recorded no browser console errors or outside hosts. Intentional offline tests generated expected ERR_FAILED events. A forced socket closure reconnected from cursor 291. During browser teardown Windows asyncio printed WinError 10054 connection reset messages. No failure was observed in the reconnect test. Final review also clarified empty AI guidance. Some interaction screenshots predate these wording changes. The overview retried after a controlled disconnect. Eight empty views passed on a new database.

Visual review corrected wrapped chart axes, excessive filter height on phones and raw empty advice labels. An automated label heuristic flagged Compare inside closed details. It now has an explicit accessible name. Keyboard search, Escape, mobile navigation, drawer focus, theme persistence and reduced-motion styling were checked through tests, browser use or code review. The layout script checks page width, selected controls, headings, chart labels and simple naming rules. It cannot prove contrast, every overlay state or assistive technology compatibility. Full WCAG 2.2 AA and screen reader assessment remain UNVERIFIED. Wide tables deliberately scroll within a panel. Short displays require scrolling the grouped rail.

### Performance

The baseline single JS asset was 350.04 kB / 108.43 kB gzip. The final initial JS was 297.55 / 95.94 kB gzip, with separate page and API chunks. CSS was 30.60 / 8.04 kB gzip. Initial JS fell by 52.49 kB, or 12.49 kB compressed. Total code across all routes increased. No third-party chart or font requests. Event and case lists are paged. Filters and sorting in a Grid apply to the current page. The dedicated event form queries the server. Chart data is bounded to 24 buckets. Large evidence collections and repeated full history polling remain potential bottlenecks. No throughput SLA or load-test claim.

## E. Final quality

| Check | Status | Result |
|---|---|---|
| Python regression | PASSED | 161 tests, previously 152 |
| React regression | PASSED | 45 tests across 7 files, previously 40 |
| Ruff lint and formatting | PASSED | Checked project Python including the new evaluation harness |
| Strict mypy | PASSED | 76 source files |
| ESLint, TypeScript, Vite | PASSED | Production assets emitted, including the local SVG mark |
| Migration and integrity | PASSED | Empty database and SQLite backup of 0004 each upgraded twice to 0010. 25 tables, prior counts retained, integrity OK, foreign key checks clean |
| Compose | PASSED | Configuration, both standard builds, readiness, non-root runtime, synthetic API, production Edge empty states and recovery |
| Dependency audit | FAILED | Python one finding. npm zero |
| Accessibility | PARTIALLY VERIFIED | Automated layout and label heuristics, keyboard tests and visual review. No full WCAG assessment |
| Live Windows collection | AWAITING AUTHORIZATION | Disabled. No private endpoint database created |

The regression run uncovered a document-wide injection assertion that picked up the new logo image. An inline SVG for the rail preserved the original assertion. The first training script timed out locating the evaluation selector. The model had finished and the evaluation was saved. Accessible naming and reopening the stored result verified selection and export with no retraining. A phone test initially matched the hidden rail and the drawer. Role-based visible link selection fixed the test. No security assertions were removed. The initial standalone check of study101.py found three tuple inference errors. The typed question format is now part of the strict check.

Windows browser testing exposed prolonged shutdown waiting on two disposable native launches after their ports closed. Those two test sessions were interrupted. The native launcher now gives outstanding connections 15 seconds to drain on explicit shutdown, then allows application cleanup. After the patch another complete 234-layout sweep passed, the launcher exited with code 0 and no app listeners remained. The idle Ollama instance started for this work was also stopped after verifying its identity.

### Docker runtime

The standard pinned Dockerfiles built successfully with available caches. The earlier Phase 10 offline workaround was unnecessary for this verification. Project aegisrange_check12 used images bf1ffb39d74e and f43871d87161. Backend UID 10001 and frontend UID 101 both healthy. Host bindings 127.0.0.1 only. API version 0.12.0, phase 12, database ready. Investigator deep link returned HTTP 200. pip check succeeded with a non-writable cache warning. PDF smoke output was 1,733 bytes. The container correctly reported no Ollama service. Native AI checks are separate. Both containers and the otherwise idle Docker Desktop were stopped. The later native-only run.py shutdown timeout does not affect the Compose entrypoint. Images, containers and the test volume were retained.

### Security and privacy review

- The endpoint API is local and guarded. Regular startup does not grant a private code. Demo and private stores have no training, reporting, model or research references. Research overview and report routes have no read path to endpoint tables. The real adapter and Sysmon are unverified on this host. Account-level adversaries, cursor reset after a log clear and concurrent filesystem changes remain limits.
- Application requests use typed parameters, bounded filters and fixed-origin checks. SOC checks the WebSocket origin and resumes with a cursor. Export checks covered actual PDF, CSV, ZIP and JSON downloads. Text and identifiers are rendered through React. Model output is a bounded selection, never markup, shell input or evidence authority. Report content stays synthetic. No third-party delivery, paid inference, uploads or real attack activity.
- Replaying a stored timeline generated no requests during playback. Verification and custody changes require explicit actions. A collection digest establishes consistency with recorded values, without authenticating chain of custody or users. A local client can inspect other synthetic records. Do not expose this application externally.

### Known limitations and acceptance

| Item | Status | Remaining work or limitation |
|---|---|---|
| 10.1 factual correction | PASSED | Exact tested field and abstention criteria only. Broader English, ambiguous phrasing and new incident families need independent study |
| 10.1 recommendation quality | FAILED | Zero of four requested categories. Require human review |
| 10.1 dependency review | PARTIALLY VERIFIED | One open Python advisory. Recheck the supported fixed version and regenerate reports on upgrade |
| 10.1 ML and pilot review | PARTIALLY VERIFIED | High benign variation and short-history gaps. One local failed trial. New AgentShield comparisons BLOCKED |
| 11 demonstration and integrity | PASSED | Explicit scope, verification, metadata minimization, retention, cancellation and separation exercised. Junction and symlink attributes were simulated |
| 11 Windows and Sysmon | UNVERIFIED | No live read. Security access denied and Sysmon absent. No public monitoring or remote access supported |
| 12 identity, workflows and visual review | PASSED | 26 views. Compact mobile layouts, restrained themes, measured chart data, search, navigation, tables, replay and exports verified within reported scope |
| 12 conformance | PARTIALLY VERIFIED | Desktop Edge emulation only. No native phone, exhaustive contrast, screen-reader or exhaustive assessment of every control. Dense tables need horizontal scrolling inside their containers |
| Overall progress | PARTIALLY VERIFIED | Engineering implemented through Phase 12. Local regression and runtime checks passed with research and dependency limits |
| Phase 13 | AWAITING AUTHORIZATION | Ready to plan additional testing only after approval. No Phase 13 or 14 implementation, publication, interview preparation or deployment |

### Windows startup and shutdown

Use a new PowerShell window. Existing setup is present. For a fresh checkout only, run .\scripts\setup.ps1 first. Choose one database. Ordinary startup upgrades the configured research database to head. The optional override below opens the populated test copy instead.

```powershell
Set-Location "$HOME\Projects\AegisRange"
# Optional populated copy for local review
# $env:DATABASE_PATH = '.run/phase12-lab.sqlite'
.\scripts\start-dev.ps1
```

Open [Overview](http://127.0.0.1:5173/) and [System status](http://127.0.0.1:5173/status). Synthetic fixtures work without AI. For native inference only, if Ollama is stopped, run the following in its own terminal before opening the workspace.

```powershell
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:OLLAMA_NUM_PARALLEL = '1'
ollama serve
```

Use a second PowerShell window for shutdown. The shutdown command addresses local launchers for this project. Wait for the development terminal to return. If you started Ollama in its own terminal, use Ctrl+C there when finished. Never interrupt another user's model session.

```powershell
Set-Location "$HOME\Projects\AegisRange"
.\scripts\stop-dev.ps1
.\scripts\test.ps1
```

For repeat browser verification, use a new backup of the study database. The lab, benchmark, agent, investigator, endpoint and evidence scripts make changes to their disposable test scope. The layout and journey scripts use specific stored sample IDs. Use browser-empty.mjs only on a new installation. Never run a test that activates local monitoring or clears private records. Preserve previous receipts and choose fresh output locations for new studies.

See [progress](PROGRESS.md), [workflow](WORKFLOW.md), [API](API.md), [system](../architecture/SYSTEM.md), [database](../architecture/DATABASE.md) and [security](../../SECURITY.md). Stop after Phase 12.
