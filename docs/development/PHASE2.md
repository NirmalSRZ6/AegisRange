# Phase 2 verification · 0.2.0

29 December 2026 · Local Windows verification · **PASSED** within the application-level simulation scope.

## Preflight and changes

The shell initially selected the preserved OneDrive directory. All development took place in the relocated Git root at `$HOME\Projects\AegisRange`. The initial branch was main with 55 untracked files and no commits. Git has no prior commit against which to distinguish user edits. Existing files were inspected and edited in place without a reset, staging or publication. Available drive space measured 5,009,068,032 bytes before work and 4,831,576,064 bytes after Docker verification. The final native shutdown sample was 4,807,798,784 bytes. No dependencies were reinstalled. Use caution before further builds.

Python 3.12.10 and the installed frontend packages were usable. Before modifications the test client returned running and ready, migration 0001 was current and the existing 14 backend and 7 frontend tests passed. The local project database was then upgraded twice. Revision 0002 was current, readiness succeeded and GET simulations returned an empty collection. Browser and research fixtures used separate databases.

### File inventory

- New backend modules in backend/app include synthetic.py, schema_v2.py, lab.py and lab_api.py. Added migrations/versions/0002_simulations.py, tests/test_lab.py and tests/test_reproduction.py under backend.
- Updated backend/app/__init__.py, config.py, db.py, main.py and docs.html, backend/tests/test_api.py and root .env.example.
- New frontend/src/Lab.tsx, labApi.ts and lab.css, frontend/tests/lab.test.tsx and frontend/browser-lab.mjs. Updated frontend/src/App.tsx, status.ts, styles.css and frontend/tests/app.test.tsx.
- New [architecture](../architecture/SIMULATION.md), [user guide](LAB.md) and this record. Updated README, AGENTS, SECURITY, ROADMAP, CHANGELOG, progress, system and database design, security boundaries and API contract. No new packages or external services.

## Demonstrations A through D

Run the [reproduction test](LAB.md) to repeat. The following observations come from a single final temporary database run with the default limits. IDs and timing vary by execution.

| Dataset | Owner | Count | Initialization including TestClient and SQLite |
|---|---|---:|---:|
| SMALL 2028 A | acfe82ae-e752-43ac-b04a-4ddb3e4c9ef9 | 30 | 38.970 ms |
| SMALL 2028 B | 124992f8-6a0a-449e-b713-1d121716d135 | 30 | 26.006 ms |
| SMALL 2029 | 5d25fc56-8eb6-4252-98b1-7de3b5a9fe6e | 30 | 29.000 ms |
| MEDIUM 2028 | c777e7d7-6423-491c-b2cd-55cd89438e11 | 120 | 35.953 ms |

| Canonical dataset | SHA-256 |
|---|---|
| SMALL 2028 A, B and restored A | `775eb62b089ab50eda19b839411dacfc7e17c8f216e2bbc1a20aba966e56014a` |
| SMALL 2029 | `1811d5d7e0dc275044265ff5a49e4c6f451c39d196e1c8ab26f70f385bcb12bc` |
| A after controlled fixture change | `af2ac4adfedb6f7c23e1fad491681f17cd4ffe22783d7b37f938e44a2cf615e9` |
| MEDIUM 2028 | `53c61dedbdca57ec389c15636b491caa1ffc4a843fa16b3844fbdf153f98596c` |

- **A · PASSED.** A and B had distinct owner IDs. All canonical records matched after excluding per-instance IDs.
- **B · PASSED.** Changing the seed to 2029 changed 26 of 30 records, including the financial summary.
- **C · PASSED.** A test-only transaction edited the first synthetic record. Restoration recovered every original record and its digest. No HTTP editing endpoint exists.
- **D · PASSED.** Looking up A's resource through B returned 404, restoring A's snapshot through B returned 404 and stopping a READY environment returned 409. Both environment summaries and datasets remained unchanged. Lifecycle history can record rejected state changes.

## Measurements and interpretation

Python perf_counter measured individual calls. Generating the SMALL and MEDIUM objects took 0.561 and 1.580 ms respectively. Separate tracemalloc calls during generation plus encoding peaked at 50,826 and 204,652 Python-allocated bytes. Snapshot creation took 31.297 ms and restore took 30.939 ms including API and storage. SQLite page_count multiplied by page_size increased from 81,920 to 188,416 bytes, a difference of 106,496 bytes for four environments, one snapshot and associated operations. This excludes WAL and filesystem allocation. The native API process working set after the first browser workflow was 90,644,480 bytes. The final rerun measured 90,832,896 bytes and confirmed both listeners closed. These single-machine samples include normal scheduling variability. They provide no security effectiveness or capacity estimate.

## Acceptance checklist

| Criteria | Status | New evidence |
|---|---|---|
| 1 · Phase 1 preserved | PASSED | All original pages and API cases retained with current phase and schema expectations. |
| 2–3 · Creation and generation | PASSED | SMALL, MEDIUM and CUSTOM exercised, including a 17-record partial group. |
| 4–6 · Isolation and seeds | PASSED | Demonstrations A, B and D. |
| 7–9 · Lifecycle, invalid transitions and reset | PASSED | Concurrent initialization accepted one writer and rejected the other. Forced rollback preserved resources. Stale writes rejected and reset recovered baseline. |
| 10–12 · Snapshots and corruption | PASSED | Demonstration C, schema mismatch, digest substitution and invalid JSON structure rejected. |
| 13–15 · Limits, ownership and synthetic scope | PASSED | Size, byte, pagination, snapshot, state version and origin checks. File-open, SMTP, socket, process launch and system call guards during service tests. These mocks are regression checks, not a sandbox. |
| 16–17 · API and lab | PASSED | 19 OpenAPI paths including original four. Real local GET and POST interactions, classification filters, disabled actions, confirmations and history. |
| 18–20 · Tests, quality and build | PASSED | 30 pytest and 13 Vitest cases. Ruff lint and format, strict mypy over 15 files, tsc, ESLint, pip check, npm ls, Vite build with 2253 modules. pip-audit and npm audit reported no known package findings. Python pins remain unhashed. |
| 21–22 · Boundaries and reproducibility | PASSED | Design, isolation limits, canonical encoding and reproducible test instructions documented. |
| 23 · Browser | PASSED | Headless Edge native and Compose at 1366×850 and 375×850. Overview, status, project, lab, theme persistence, live refresh, simulated disconnect and recovery. Created, initialized, filtered, started, stopped, verified, restored, cancelled and confirmed reset, inspected history and archived. No unexpected console or request errors, no horizontal overflow in the tested views. |
| 24 · Research integrity | PASSED | No fabricated scores, external operations from simulations, model calls or later phase implementations. |

The first development test runs exposed a missing pre-initialization digest, strict conversion of stored UUID strings in resource responses and typing issues. These were corrected and the complete checks passed. The response model permits parsing stored UUIDs while the canonical JSON schema and creation inputs retain strict validation.

Compose configuration and runtime both passed. The pinned builds ran as UID 10001 and 101, published only to loopback and became healthy. Two archived environment summaries survived recreation of the backend and both snapshot checks succeeded afterward. The test project was stopped and its volume aegisrange_phase2_7f2a_sqlite retained. Browser databases and screenshots are ignored in .run. No pruning or unrelated cleanup occurred.

## Remaining limitations

Loopback clients share the same unauthenticated application. There is no per-user access control, untrusted execution boundary, tamper-proof storage, agent or tool execution. RUNNING denotes state only. Archived trials count toward retention limits. There is no delete endpoint. Performance figures are single observations on this laptop. Review available storage before larger workloads. Phase 3 requires explicit authorization.
