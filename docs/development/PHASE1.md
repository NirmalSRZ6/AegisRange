# Phase 1 verification report

**Historical record.** This report describes the original OneDrive workspace. The [Phase 1.1 report](PHASE11.md) supersedes its Git, storage, dependency and acceptance status. Use the relocated repository for ongoing development.

Recorded 29 December 2026 on the selected Windows machine. Overall status is **PARTIALLY VERIFIED**. The runtime checklist passed. Git could not initialize a local repository, so the dependency files remain uncommitted.

## Environment and scope

The selected AAA directory was empty, including hidden entries, with no repository or project instructions. The folder itself is the project root. The audit found Python 3.12.10 with venv and pip 25.0.1, Node 24.19.0, npm 11.17.0, Git 2.44.0.windows.1, Docker CLI and engine 29.10.2 and Compose 5.8.1. Python aliases required execution outside the restricted shell. Ports 8000 and 5173 were available and later successfully bound.

Ollama CLI was present and its local endpoint did not respond on 11434. Local model manifests listed qwen3-vl:4b and qwen3-vl:4b-instruct. Model integrity and inference are UNVERIFIED. No model downloads or agent actions took place. Docker Desktop was offline at audit and started for runtime testing. Free space on C fell from approximately 8.01 GiB to 5.90 GiB during the session. Docker images and build caches remain. No global cleanup or security changes were made.

## Delivered files and design

- backend/app contains settings, version, SQLAlchemy engine, API factory and offline interactive docs. backend/migrations and tests cover the minimal SQLite baseline. Python lists pin runtime and development dependencies.
- frontend/src contains the React layout, pages, status client and local styles. frontend/tests and browser.mjs cover UI behavior. package-lock.json pins installation.
- scripts contains six PowerShell entry points and a shared Node launcher. Each app has a Dockerfile and build context exclusions. compose.yaml uses a named SQLite volume.
- Root files document configuration, privacy, change history, future work and agent instructions. See the [guide](../../README.md) for design, research, security and workflow documents. Generated data, local environments and build outputs are excluded by .gitignore. Git ignore behavior could not be verified in a live repository.

## Verification evidence

| Check | Status | Observation |
|---|---|---|
| Native API | PASSED | Four GET calls returned 200 with running, ready, version 0.1.0 and current phase 1 status. |
| Backend tests | PASSED | 14 pytest cases. One Starlette warning about future HTTPX TestClient support. |
| Database | PASSED | Fresh temporary database upgraded twice to 0001. Only alembic_version exists. Verified WAL, foreign keys, rollback, 503 on inaccessible database and independent liveness. |
| Frontend tests | PASSED | 7 Vitest and React Testing Library cases. Loading, navigation, success, refresh, unavailable database, theme, disconnection, invalid responses and empty data covered. |
| Static checks | PASSED | Ruff check, Ruff format check, strict mypy over 8 files, ESLint and tsc --noEmit succeeded. |
| Build | PASSED | Vite 8.4.6 transformed 2250 modules. Final native build produced HTML, CSS and JS under frontend/dist. |
| Setup and consistency | PASSED | Local venv, pinned Python installation, npm ci, pip check and npm ls --depth=0 succeeded. |
| Advisory scans | PASSED | Initial pip-audit flagged pip 25.0.1. Updated only virtual environment pip to 26.3.1. Final pinned-list scan found no known vulnerabilities. npm reported zero vulnerabilities across 236 audited packages. No container OS vulnerability scan claimed. |
| Launchers | PASSED | Ran setup, combined and standalone starts, test and stop scripts. Observed clean shutdown. A port collision failed safely. |
| Browser | PASSED | Headless Edge against both native and Compose builds at 1366×850 and 375×850. All three pages, two successful status requests including refresh, persistent theme on reload, no normal request or console errors, no horizontal overflow. Blocked the status request to verify disconnection and restored it to verify retry. Reviewed overview screenshots at both widths. |
| Docker | PASSED | Compose config validated. Both images built and became healthy. UID 10001 API and UID 101 UI. Only 127.0.0.1 ports published. Set SQLite user_version to 2917 in disposable volume, recreated backend, confirmed marker and revision 0001, reset marker and confirmed readiness. Removed test containers, volume and network. Compose ps showed no remaining test containers. |
| Git | BLOCKED | Repeated git init attempts reported .git: No such file or directory. No local commit, remote or push. No changes to system protections. |

### Failures resolved during verification

The sandbox blocked initial Python aliases and native browser connections. Local checks were repeated outside the restricted network context. Corrected settings type declarations, database return typing, stop signal resolution, a browser locator and PowerShell single-argument handling. One test run overlapped npm ci and lost a dependency mid-run. The full script succeeded after installation finished. Do not install while testing.

## Acceptance checklist

1. PASSED — Workspace and prerequisite audit
2. PASSED — Project structure
3. PASSED — API startup
4. PASSED — Health endpoint
5. PASSED — Readiness including database failure
6. PASSED — Repeatable migrations
7. PASSED — UI startup
8. PASSED — Live UI to API connection
9. PASSED — Navigation
10. PASSED — Theme switching and persistence
11. PASSED — Automated tests
12. PASSED — Lint and type checks
13. PASSED — Production build
14. PASSED — Windows scripts
15. PASSED — Compose validation
16. PASSED — Docker runtime and persistence
17. PASSED — Browser verification
18. PASSED — Architecture documentation
19. PASSED — Research methodology
20. PASSED — Security boundaries
21. PASSED — No fabricated security results
22. PASSED — No external deployment
23. PASSED — AgentShield untouched
24. PASSED — Limitations recorded

## Operating the project

From the selected workspace, run .\scripts\start-dev.ps1 and open http://127.0.0.1:5173/. The other pages are /status and /project. Interactive documentation is at http://127.0.0.1:8000/docs. From a second terminal run .\scripts\stop-dev.ps1. See [workflow](WORKFLOW.md) for setup, test, audit and optional Compose instructions.

## Limitations and next decision

The runtime is local and unauthenticated. The folder is under OneDrive. Git exclusions cannot control cloud synchronization. Use a dedicated unsynced location before storing sensitive future research artifacts. Python dependencies are version pinned without hashes. Container base tags are mutable. Browser checks used one engine and emulated widths. No measurements of defence effectiveness exist.

Only Phase 1 has implementation evidence. The technical foundation supports a future Phase 2 review. Resolve repository setup before relying on revision history. Phase 2 remains unauthorized and unstarted.
