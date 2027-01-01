# Local workflow

## Version 0.13.0

Use the ordinary start-dev script for all synthetic development. Avoid working against historical study databases. See [verification and exact startup](PHASE13.md) and [endpoint safeguards](ENDPOINT.md). Do not launch the private adapter without separate authorization. For an isolated Windows x64 3.12 dependency check use an unused venv with the matching wheel hashes.

```powershell
Set-Location "$HOME\Projects\AegisRange"
py -3.12 -m venv .run\check-win312
.\.run\check-win312\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r backend\requirements-win312.lock
.\.run\check-win312\Scripts\python.exe -m pip check
```

The Windows lock pins 69 wheel hashes. Refresh it alongside the development pins after provenance review. Other platforms need their own reviewed wheels. The Windows setup script uses this hash lock. See [reconstruction and upgrades](CLEAN_INSTALLATION.md) and [viewer startup](PUBLIC_DEMO.md).

Use Windows PowerShell or PowerShell 7, the Python launcher with 3.12, Node 24 and npm 11. No virtual environment activation is needed. From the root run .\scripts\setup.ps1 while servers and tests are stopped. It creates backend\.venv if absent, installs the Windows wheel lock and replaces frontend node_modules with npm ci. Registry access is required during install. Keep both dependency lists and package-lock.json with the source. Do not change execution policy or elevate for normal use.

Run .\scripts\start-dev.ps1 in the foreground. Alternatively run .\scripts\start-backend.ps1 and .\scripts\start-frontend.ps1 in separate terminals. Wait for Uvicorn startup and the Vite URL. Use .\scripts\stop-dev.ps1 from another terminal. This writes a project-specific notification watched by existing launchers. It never searches for or kills a PID. Wait for shutdown before restarting.

Defaults need no .env. To customize native settings copy .env.example to .env only if absent. Use distinct free ports and the numeric loopback origin. Vite reads BACKEND_PORT at startup. Restart both processes after changing settings or backend source. If a port is occupied the launcher fails instead of choosing a different port. Leave unrelated listeners alone. Use a dedicated unsynced SQLite path for any future study. The default data directory is created on migration. Keep reports under ignored reports/ or .run/output/.

## Changes and checks

Run .\scripts\test.ps1 for dependency consistency, pytest, Ruff, mypy, ESLint, Vitest, TypeScript and production build. With the default app running, run node frontend/browser.mjs for Edge verification. This uses a temporary browser profile and writes local screenshots to .run. The disconnect check blocks only the browser test request. Do not run setup concurrently.

```powershell
.\backend\.venv\Scripts\python.exe -m pip_audit -r backend\requirements-dev.txt --disable-pip --no-deps
.\backend\.venv\Scripts\python.exe -m pip_audit -r backend\requirements.txt --disable-pip --no-deps
.\backend\.venv\Scripts\python.exe -m pip_audit --local
npm.cmd --prefix frontend audit
docker compose config -q
```

Audits query public registries with dependency metadata. Review changes individually. The runtime Python list is a subset of the Windows development lock. Verify pip check after updates. For schema changes add a reviewed migration under backend/migrations/versions, update the expected revision and test upgrades twice on a new temporary database. From backend use .\.venv\Scripts\python.exe -m alembic upgrade head. Native launch does this automatically.

## Optional Docker path

Stop native launchers first. With Docker Desktop running Linux containers, run these from the root. Compose uses fixed default ports and a named volume, independent of native .env settings. Container listeners bind internally and only loopback ports are published.

```powershell
docker compose up --build -d --wait
docker compose ps
docker compose exec backend id
docker compose exec frontend id
Invoke-RestMethod http://127.0.0.1:8000/api/v1/ready
Invoke-WebRequest http://127.0.0.1:5173/
docker compose stop
```

Retain the volume unless intentionally discarding its contents. For persistence verification use a distinct test project, write a unique harmless marker next to the database in the test volume, recreate the backend, then verify the marker, SQLite revision and readiness. Never use another project's volume. Configuration validation alone cannot prove runtime behavior.

## Dependency maintenance after Phase 1.1

Use Python 3.12 on Windows and Linux AMD64 for the container build. Direct runtime requirements are FastAPI, Uvicorn, Pydantic, pydantic-settings, SQLAlchemy, Alembic and httpx2. The remaining entries in requirements.txt pin their dependency closure. The Windows requirements-dev.txt includes those exact pins plus pytest, mypy, Ruff, pip, pip-audit and their dependencies. The two lists target these environments. They are version pins, not artifact hashes.

1. Review one change at a time in a fresh local environment. Preserve unaffected pins. Check both the Windows and Linux dependency trees and reconcile transitive versions before updating both files. Compare installed distributions including pip against the Windows list. Run pip check, the security audits above and the full test script. Treat the pip-audit no-deps option as valid only with a complete pinned closure.
2. Use npm 11 with Node 24. Keep package.json and the version 3 package-lock.json together. Review integrity, source URLs and optional platform dependencies in lock diffs. Run npm ci on a clean copy, npm audit and the full checks. Never edit integrity values manually.
3. For each base image run docker buildx imagetools inspect with the tag alone (python:3.12-slim, node:24-alpine and nginxinc/nginx-unprivileged:stable-alpine). Check the repository and Linux AMD64 support. Record the returned top-level index digest in the corresponding FROM tag@sha256 line. Rebuild and verify health, non-root identity, loopback access, SQLite persistence and both browser widths. Digest pinning requires explicit refresh to receive fixes.
4. Use docker compose exec backend python -m pip --no-cache-dir check for runtime inspection. The non-root image has no writable home cache. Use docker compose stop to retain its database volume.

## Native Ollama

Use the existing local installation. In PowerShell check ollama list. If no server is running, use a dedicated terminal with process-local settings.

```powershell
$env:OLLAMA_HOST = "127.0.0.1:11434"
$env:OLLAMA_NO_CLOUD = "1"
$env:OLLAMA_NUM_PARALLEL = "1"
ollama serve
```

Start the project in a second terminal. Use stop-dev.ps1 from another terminal in the same directory. Ctrl+C stops a foreground Ollama server you started. Do not stop a shared daemon. The Compose backend's loopback is inside its own container. Never widen the host binding for this reason.

For browser tests use the [isolated Lab procedure](LAB.md). Start one Small running seed 2028 simulation in that test database. Run node frontend/browser-agent.mjs with the native model available. The script performs a real comparison, rejects a proposed draft, cancels another run and verifies history. Browser-only offline and reconnect probes are controlled fixtures. Screenshots under .run contain genuine local trial states. See [model settings and troubleshooting](../architecture/AGENT.md).

## Paired native startup

Substitute the actual location of your separately installed AgentShield for the example checkout below.

Use separate PowerShell windows. Stop competing servers first. Run AgentShield directly with its existing frontend build and virtual environment. The isolated data folder keeps trial records outside both source trees.

```powershell
Set-Location "$HOME\Projects\AgentShield"
$env:AGENTSHIELD_DATA = Join-Path $env:LOCALAPPDATA 'AgentShield\AegisRangeTrials'
.\.venv\Scripts\python.exe -B backend\serve.py
```

Open http://127.0.0.1:8000 and unlock it privately using the code shown in the terminal. In Local workspace use simulation mode. Choose a registered synthetic agent or register a Standard Agent in this dedicated trial workspace. Its 32-character ID is the id field in the registration response. The browser's Network panel shows the response to POST /api/lab/agents. Do not copy request headers. Keep the per-launch operator code private. The temporary verification identity has expired.

Start the AegisRange API in a second PowerShell. The launcher prompts for the synthetic agent ID and masks the operator code. Only the backend launcher and its child receive the process-local SHIELD JSON configuration. Keep credentials out of files, URLs, chat and Vite.

```powershell
Set-Location "$HOME\Projects\AegisRange"
.\scripts\start-protected.ps1
```

Start the frontend in a third window.

```powershell
Set-Location "$HOME\Projects\AegisRange"
$env:BACKEND_PORT = '8001'
.\scripts\start-frontend.ps1
```

Use http://127.0.0.1:5173/protection to refresh, then start a simulation and select a profile in Agent Workspace. Keep Ollama at its normal 127.0.0.1:11434 address. Without AgentShield, use standalone start-dev.ps1 on its normal ports with baseline selected. Do not run those defaults alongside AgentShield on 8000.

To shut down the paired AegisRange API and frontend, use another terminal.

```powershell
Set-Location "$HOME\Projects\AegisRange"
.\scripts\stop-dev.ps1
```

Press Ctrl+C in the AgentShield terminal. Stop any foreground Ollama server you started separately with Ctrl+C in its own terminal. The launcher does not stop shared services. A failed check can indicate an expired eight-hour code, wrong workspace or agent ID, non-simulation mode, busy service or port conflict. Correct the cause, restart the backend for a new identity, refresh and start a new run. A prior failure does not resume.

## Isolated paired verification

For maintainers only. Run the test harness from the AegisRange root in place of the first two terminals. It loads the trusted AgentShield FastAPI application in its own venv using the test fixture convention, uses a newly generated test credential only in memory and creates independent synthetic databases in a fresh ignored .run folder. No existing operator session is accessed. Port 8000 is bound before credentials are used. Keep 8001 free.

```powershell
$project = $PWD.Path
$code = Get-Content -Raw scripts\verify_pair.py
Set-Location "$HOME\Projects\AgentShield\backend"
$code | & ..\.venv\Scripts\python.exe -B -u - $project
```

Start the frontend as above. Before running node frontend/browser-protection.mjs, ensure the disposable study includes a denied budget request and allowed document read in the permission profile. The script checks existing history and creates additional live runs. Use the printed pair folder name below. The disconnect signal stops just the disposable policy server. Initiate a protected API run to verify the outage and use node frontend/browser-protection.mjs --offline after an unavailable decision exists. The stop signal ends the pair.

```powershell
$pair = Read-Host 'Printed pair folder name'
if ($pair -notmatch '^pair-[0-9a-f]{8}$') { throw 'Invalid pair folder' }
New-Item -ItemType File -Path ".run\$pair\disconnect"
# After the outage checks
New-Item -ItemType File -Path ".run\$pair\stop"
.\scripts\stop-dev.ps1
```

## Phase 10 research workspace

Use the native Ollama instructions above. An empty database has no pre-populated findings. Run a synthetic fixture via Scenario Library, capture its completed experiment in Forensics Center, verify the collection, then open AI Investigator. Start a small fixture benchmark from Benchmark Center. Only supported live profiles use the paired local gateway. Stop before changing the path.

To inspect the existing local study in a new PowerShell session run the following.

```powershell
Set-Location "$HOME\Projects\AegisRange"
$env:DATABASE_PATH = '.run/phase10.sqlite'
.\scripts\start-dev.ps1
```

Use the normal stop-dev script in another terminal. The environment override lasts for the current terminal. The study files are local only. Running scripts/evaluate_investigator.py again adds new history. It requires those specific captures and a running native API. Repeats are follow-up measurements. Preserve original holdouts.

Runtime pins include WebSockets, the numerical detection stack and pydyf 0.13.0 for text PDFs. See [dependency review](SECURITY_REVIEW.md). The development environment retains charset-normalizer for Requests. Run both manifest audits plus a local installed-package check after dependency updates.

The Windows test launcher limits Vitest to two workers for repeatability on 16 GB systems. Run separately from other builds. For the slower-connection check use node frontend/browser-states.mjs after the populated inventory pass. Its deliberate network failures are confined to the test browser.
