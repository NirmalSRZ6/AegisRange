# Phase 1.1 foundation acceptance

29 December 2026 · Application version 0.1.0 · Local only

**PASSED** for project reconstruction, repository repair, runtime and regression checks. **PARTIALLY VERIFIED** for the historical root cause. Storage remains below the 25 GB goal. This record covers new tests and supersedes the [original verification](PHASE1.md). The original workspace remains untouched.

## Location and Git

Open `$HOME\Projects\AegisRange` in Codex. The original synchronized copy is preserved separately. Use the new folder for all edits. Paths use the home variable to avoid embedding a personal account path in version control.

Git 2.44.0.windows.1 found no repository in the original directory or any ancestor. There was no .git collision or GIT_DIR / GIT_WORK_TREE override. The resolved directory existed. Its ACL included full control grants and a deny on deleting children, which alone does not establish a creation denial. The original Codex workspace profile explicitly restricts .git to read-only. A previous attempt outside the sandbox also failed. Controlled Folder Access was enabled and the old tree is inside Windows Documents. Protection or redirection may have contributed, but no blocking event was examined and attributing this to OneDrive alone would be speculation. No old initialization retry, security change or global Git edit was needed.

The previously absent target was created with authorized access. Git initialized main and reported the exact new root. All 54 allowlisted source files matched their originals by SHA-256 before corrections. No virtual environment, runtime data, generated artifacts or private .env was transferred. A 24-path ignore test passed, and the source inventory includes configuration templates, migration code and all locks. Pattern checks looked for private key material, common secret formats and personal absolute paths without emitting matches. This is a limited review. No remote, publication, staging or commit. Source files remain untracked until the owner chooses a local commit.

## New acceptance checks

| Area | Status | Evidence |
|---|---|---|
| Clean Windows setup | PASSED | Python 3.12, 60 of 60 installed distributions matched requirements-dev.txt exactly including pip. npm ci installed 229 packages. Lockfile v3 uses integrity records for standalone packages and six bundled records in Tailwind's WASM dependency. |
| Client deprecation | PASSED | Starlette 1.11.2 prefers httpx2. Pinned httpx2 and httpcore2 at 2.18.4 and truststore at 0.10.5 in the test environment. Confirmed the active import and ran pytest with -W error. No suppression. |
| Tests and migrations | PASSED | 14 backend cases including fresh and repeated migration to 0001, failed readiness and rollback. 7 frontend cases. The warning-strict run repeats the same backend suite. |
| Static checks and build | PASSED | Ruff lint and format, mypy strict over eight files, ESLint, tsc, Vite production build with 2250 modules. |
| Dependency review | PASSED | pip check, npm ls, pip-audit and npm audit succeeded. No known findings from the two package audits. Version pins lack Python artifact hashes. pip-audit warns about this with --no-deps. No image OS audit claimed. |
| Native operation | PASSED | Combined startup, all four status endpoints HTTP 200, database ready, frontend connected. Stop script succeeded and both ports closed. Standalone launcher coverage is historical. |
| Docker | PASSED | Compose configuration, both builds, health and readiness, loopback publishing and UIDs 10001 and 101. Runtime pip check succeeded and all 20 runtime package versions matched. A non-root pip inspection reported an unwritable cache and disabled it. SQLite inode and creation time matched across recreation and readiness passed. Test containers stopped and network removed. Volume aegisrange_check11_sqlite retained. |
| Browser | PASSED | Fresh headless Edge runs against native and Compose at 1366 and 375 pixels. All routes, theme persistence, refresh, disconnect and recovery, horizontal overflow and normal console/request checks passed. |
| Boundaries | PASSED | No AI actions, model operations, monitoring, external deployment, remote, paid resources or AgentShield changes. No Phase 2 work. |

Docker FROM references pin the registry index digests verified with buildx imagetools inspect. The browser check now resolves screenshots relative to the script so launching from the root keeps them inside .run. See the [update procedure](WORKFLOW.md) for dependency maintenance.

## Read-only storage audit

Decimal units. Logical file lengths exclude links. Docker totals cover the local engine, not just this project. Free space was 6.20 GB at the first sample and 4.76 GB (4.44 GiB) after reconstruction and testing. The change includes other possible disk activity. Values are snapshots before final report edits.

| Category | Measured | Potential reclaim | Regenerable | Risk and action |
|---|---:|---:|---|---|
| Original project | 392.88 MB | None recommended | Mixed | High. Preserve the entire original. Its environment, modules and build were 163.01 MB, 208.14 MB and 278.29 kB. |
| New project total | 394.21 MB | See components | Mixed | High. Keep source, local Git and data. |
| New Python environment | 163.41 MB | Up to 163.41 MB | Yes | Medium. Needed for native work. Keep. |
| New node_modules | 208.14 MB | Up to 208.14 MB | Yes | Medium. Keep for tests and startup. |
| New production build | 278.29 kB | Up to 278.29 kB | Yes | Low. Negligible. |
| New mypy, pytest and Ruff caches | 21.92 MB | Up to 21.92 MB | Yes | Low. Rebuild on next test. |
| User npm cache | 3.888 GB | At most 3.888 GB | Generally | Medium. Shared with other work. Review offline needs before any approved cleanup. |
| User pip cache | 729.64 MB | At most 729.64 MB | Generally | Medium. Retain locally built or unavailable wheels. |
| Docker images | 1.438 GB | Engine reports 817.8 MB | Depends on source | Medium. Review ownership. Keep local-only images. |
| Docker build cache | 5.538 GB | Engine reports 4.099 GB | Generally | Medium. Review unused build entries after checking other projects. |
| Docker volumes | 262.1 kB | None recommended | Unknown | High. Preserve both volumes even when inactive. |

Initial Docker figures were 1.438 GB images, 5.247 GB build cache and 249.9 kB volumes. Do not add project totals to their components or treat Docker shared layers as independent savings. Reclaimed virtual disk space may not return immediately to Windows.

Reaching 25 GB needs roughly 20.24 GB more. First review shared package caches and unused Docker build records. Even their combined optimistic upper bound of about 8.72 GB falls short. Next use Windows Settings > System > Storage to identify other large categories yourself. Consider relocating owner-selected large files to existing storage after verifying a backup. Remeasure free space before more builds. No cache cleanup, volume removal, model removal or personal file review was performed.

## Commands

```powershell
Set-Location "$HOME\Projects\AegisRange"
.\scripts\start-dev.ps1
```

Open http://127.0.0.1:5173/ and http://127.0.0.1:8000/docs. In a second PowerShell window run the following.

```powershell
Set-Location "$HOME\Projects\AegisRange"
.\scripts\stop-dev.ps1
.\scripts\test.ps1
```

The application is ready for local Phase 1 use. Further phases require separate authorization. Review disk headroom before resource-intensive work.