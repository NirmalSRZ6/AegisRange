# AegisRange 0.13.0 · Phase 13 engineering record

31 December 2026 · Nirmal S · CSE (Cyber Security) · Graduation batch 2028 · ₹0

**Local engineering verified with documented limitations.** Read the [test evidence](FINAL_TEST_REPORT.md), [release decision](RELEASE_READINESS.md), [research measurements](RESEARCH_RESULTS.md), [security review](SECURITY_REVIEW.md), [known limitations](KNOWN_LIMITATIONS.md), [clean installation](CLEAN_INSTALLATION.md) and [viewer guide](PUBLIC_DEMO.md).

## Starting point and scope

The Windows project was the active local checkout under $HOME/Projects. The legacy copy and unrelated projects were outside the work. Preflight found unborn main, no remote, 198 candidate files, existing personal Git identity and ignored local stores. No prior history was rewritten. The historical 161 Python and 45 frontend passes and 234 layouts describe 0.12.0. All new mutation studies used disposable cases. The populated browser lab used a SQLite backup of the historical fixture lab. Real endpoint collection stayed disabled.

Review covered the launchers, configuration, source and tests, routes and contracts, schema and migrations, seed generation, evaluator separation, model lifecycle, evidence and export paths, earlier phase reports, dependencies, Docker build contexts and repository boundaries. The candidate has 26 new files and 59 edited files relative to the original 198, including this report. No dependency version change. The [distribution inventory](DISTRIBUTION.txt) lists intended source. Historic browser scripts capture different stages and data requirements. Prefer the current sequence in the test report. No clear case for deleting a working dependency or historical reproduction harness emerged. Static imports cannot prove every transitive dependency is necessary.

## Feature and interaction inventory

Numbers are counts of matching buttons, links, labels and summaries in main and actual HTML forms at capture. They are sensitive to record count and do not measure independent tests. Main navigation, keyboard search, themes and collapsed groups are shared. Each row had a visible heading, reload and viewport checks. API families are relative to /api/v1. Details are dynamic routes. F = FUNCTIONAL AND VERIFIED for listed checks. L = FUNCTIONAL WITH LIMITATIONS. P = PARTIALLY IMPLEMENTED. U = UNVERIFIED. X = UNSUPPORTED. The viewer is assessed separately.

| View | Controls / forms | API and interactions | State |
|---|---:|---|---|
| Overview | 50 / 0 | overview, integration checks, time, origin, chart to events and retry | F |
| Simulation Lab | 25 / 0 | simulations, initialization, classification filter, snapshots, restore, reset, lifecycle | F |
| Scenario Library | 30 / 0 | scenarios, case search, category, mode and configuration links | F |
| Experiment Runner | 8 / 1 | scenarios, simulations, experiments, seed, validation and start | F |
| Experiment History | 26 / 0 | experiments, page filter, pagination, refresh, run link | F |
| Experiment Details | 5 / 0 | trials, expected versus observed results and linked timeline | F |
| Agent Workspace | 18 / 0 | agent, simulations, protection, execution, approval, cancellation and history | L |
| Protection Center | 19 / 0 | protection, profile selection, availability, refresh and audit | L |
| SOC Overview | 5 / 0 | events/summary, retained activity, integration status and socket | F |
| Live Event Stream | 83 / 1 | events, pause, resume, reconnect, server query, local sort, density, column visibility and evidence drawer | F |
| Alert Center | 62 / 0 | soc/alerts, finding selection, grid and paging | F |
| Incident Workspace | 48 / 0 | soc/incidents, case list, paging and selection | F |
| Incident Details | 60 / 2 | linked alerts, timeline, notes and transition to investigating | F |
| ML Analytics | 13 / 1 | ml and detection, rules, model history, matrix, families, scores and event links | L |
| Benchmark Center | 48 / 1 | benchmarks, scenario selection, suite creation and history | L |
| Defence Comparison | 24 / 0 | suite detail, repeat, compatible and incompatible comparisons, exports | L |
| Forensics Center | 23 / 1 | evidence, incident selection, capture and collections | F |
| Evidence Details | 57 / 2 | verify, notes, handling history, replay steps, speed, filters and downloads | F |
| AI Investigator | 22 / 0 | incident and collection scope, selection and paging | L |
| Investigation Detail | 68 / 1 | investigator, question, history, references, export and experimental review | L |
| System Status | 1 / 0 | system/status, refresh and failure recovery | F |
| Project Information | 0 / 0 | Static attribution, purpose and limits | F |
| Alert Details | 56 / 2 | linked incident, detector evidence and disposition form | L |
| Endpoint Security | 38 / 2 | endpoint, explicit fixture, filtering, detail, baseline, stop and cancel clear | L |
| Settings | 4 / 0 | Browser theme, navigation preferences and endpoint link | F |
| Reports | 5 / 0 | Directory linking to domain-owned result and download views | F |

Physical endpoint verification and fresh native AgentShield pairing are U. Real collection requires separate permission. Arbitrary information inspection, custom executable tools, shared-user isolation and production operations are X. General English interpretation is P. Detection rules, frozen models and research results are tabs or subviews. Integrity and replay are in evidence details. Historical and current browser scripts overlap intentionally. No dead navigation or broken critical control remained in the exercised paths. Coverage excludes exhaustive button permutations, destructive actions and physical devices.

## Prioritized issue register

| ID | Module / severity | Evidence | Correction and verification | Disposition |
|---|---|---|---|---|
| 13-01 | Research API · P1 if exposed | Single trusted operator, no tenant authentication | Isolate recorded viewer, restrict Hosts, test blocked methods and unavailable APIs | Mitigated for viewer. Public research service BLOCKED |
| 13-02 | Distribution · P1 | Runtime folders and personal paths near source, no initial snapshot | Explicit inventory, path cleanup, scanner and staged comparison | Local source review |
| 13-03 | Dependencies · P2 | Pillow advisory, patched release unavailable at check | Keep finding visible, re-audit compatible patch and re-render reports | Open |
| 13-04 | Investigator · P2 | 0/4 advice despite exact claims | Separate claim projection and enum selection, verify fresh questions | Partial, 21/24 |
| 13-05 | Protection · P2 | No supported sibling checkout at authorized paths | Test adapter, configuration and failure branches. Reverify pair before any new live claim | UNVERIFIED live |
| 13-06 | Detection · P2 | All long benign workflows flagged | Preserve frozen thresholds, explain coverage and stratify future validation | Open |
| 13-07 | Benchmark · P2 | Two live paired families only | Keep fixture and local denominators separate | Open |
| 13-08 | SOC and history · P3 | Stale fields, redundant reads, hard-to-distinguish runs | Reset actual form, cursor-driven refresh, filter and seed/ID metadata, rerun timings | Corrected |
| 13-09 | Browser tests · P3 | Old text locators, duplicate category labels and premature reload | Target actual controls, wait for integration probe and measure status calls relative to page entry | Corrected |
| 13-10 | Installation · P2 | Setup previously ignored Windows hash lock | Require reviewed wheels, repeat install and clean build | Corrected |
| 13-11 | Runtime · P3 | Windows reset callback and graceful timeout during repeated disconnects | Use a selector loop in ordinary Windows sessions. Retain subprocess support for the separate private launcher. Repeat interrupted connections and layouts | Corrected in repeat |
| 13-12 | Research UI · P3 | Delayed API checks lacked a status on many views | Track concurrent slow requests, improve errors, repeat route tests | Rechecked |

No public release, remote setup, license choice, deployment or Phase 14 work is authorized by this record.
