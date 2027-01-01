# Windows installation and recovery · 0.13.0

Follow the [current quick start](../../README.md#windows-quick-start) to obtain the source. See [publication verification](PHASE14.md) for the clean-clone checks and [static build instructions](PUBLIC_DEMO.md) for the independent demo.

Use a fresh local folder on Windows 11, the Windows launcher with CPython 3.12 x64, Node 24 and npm. Edge is used by the browser checks. This procedure installs into backend/.venv and frontend/node_modules. npm ci replaces the latter, so stop any running workspace first. Keep the default numeric loopback addresses. Do not change execution policy or security protections.

```powershell
Set-Location "$HOME\Projects\AegisRange"
.\scripts\setup.ps1
.\scripts\test.ps1
.\scripts\start-dev.ps1
```

For a new extraction substitute its root in the first command. Default settings work without .env. If needed, copy the template to a new .env without overwriting an existing file. Never distribute that copy. Startup migrates data/aegis.sqlite. Back up any pre-existing database before an upgrade. Empty activity on a new installation is expected. Start a synthetic environment in the Lab or configure a deterministic experiment. No downloads of models or pairing credentials are required.

Use a second PowerShell in the same folder.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/ready
Invoke-RestMethod http://127.0.0.1:8000/api/v1/system/status
.\scripts\stop-dev.ps1
```

The [workspace](http://127.0.0.1:5173/) and [API docs](http://127.0.0.1:8000/docs) are local. For the separate [viewer](PUBLIC_DEMO.md), use `.\scripts\start-demo.ps1` and the same stop script. Stop the native processes before Compose. Check for conflicting ports or a missing Python launcher before changing settings. Use the [workflow](WORKFLOW.md) for the installed local model or supported optional preview pairing. Never use the private endpoint launcher for these checks.

## Upgrading an existing checkout

The original v0.13.0 tag and older builds can leave ReportLab and Pillow installed. Stop AegisRange, preserve your local data and update the source from main. Use a fresh checkout and the normal setup above if your existing environment is shared or customized.

For a dedicated AegisRange virtual environment only, run these commands in the updated project root. They target the local environment exclusively. The installation must succeed before removing the retired packages.

```powershell
.\backend\.venv\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r backend\requirements-win312.lock
if ($LASTEXITCODE) { throw 'Installation failed' }
.\backend\.venv\Scripts\python.exe -m pip uninstall reportlab pillow
.\scripts\setup.ps1
.\scripts\test.ps1
.\backend\.venv\Scripts\python.exe -m pip_audit --local
```

Setup rejects an existing environment with either retired module. Review any conflicts before continuing. The frontend install refreshes node_modules. For Docker, rebuild from updated source with `docker compose up --build -d --wait`. Keep the named volume. Existing containers and historical virtual environments retain their original packages until replaced.

## Historical reconstruction evidence

A new .run/r13 received the intended code, build inputs, manifests, tests and configuration template only. Documentation and Git metadata were unnecessary. No copied venv, node_modules, reports, model weights, original database, evidence, operator configuration or endpoint storage. The template was copied to a local .env there. A new .integrity-lab/signal.txt served as the sole purpose-made integrity fixture.

- New venv and pip installation from requirements-win312.lock with wheel-only, hash-required mode. 70 cache hits, zero wheel downloads recorded. pip check passed. This is a fresh install using a warm cache.
- npm ci created a new tree, reported 229 packages added, 236 audited and zero vulnerabilities. Individual npm cache hits were not recorded. Network independence is unverified.
- The production build succeeded. After final UI and launcher edits the changed inputs were refreshed in the disposable tree and built again. The clean build emitted a plugin timing diagnostic for Tailwind. Restricting discovery to src produced the same entry bundles in both builds. No compilation error.
- Startup reached 0010, readiness and system status. Eight first-use views and forced overview recovery, Lab create through archive, settings, status retry and fixture-only endpoint checks ran. The launcher logged shutdown completion and returned code zero. See [details](FINAL_TEST_REPORT.md).
- The populated study IDs in some browser research scripts exist only in the private laboratory copy. They are not clean-install prerequisites. Run the empty check before creating data. The lab check creates and archives synthetic environments. Use disposable databases only.

## Local Docker alternative

```powershell
docker compose config -q
docker compose up --build -d --wait
docker compose ps
docker compose exec backend alembic current
docker compose exec backend id
docker compose exec frontend id
docker compose stop
```

Use the same local app address. Standard Compose is a local fixture environment. It has no native pairing or remote Ollama bridge. Host ports are bound to 127.0.0.1 and the SQLite volume survives stop. Never mount personal directories or the Docker socket.

The isolated aegisrange_qa13 project built both images without build-layer cache, then rebuilt the frontend for the final style changes. Both health checks passed, the API was ready, pip check passed, head was 0010 and the UIDs were 10001 and 101. Edge completed the eight empty-state checks and recovery through the actual frontend. A new SCN-002 experiment retained its ID across forced recreation. Both containers subsequently exited 0. Only the two test containers, test network, named test volume and two project images were removed. Docker Desktop returned to its original stopped state. No registry push or pruning.
