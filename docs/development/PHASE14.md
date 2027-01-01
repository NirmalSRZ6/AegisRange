# Publication record · AegisRange 0.13.0

> This report describes the original prerelease. The [subsequent PDF dependency fix](SECURITY_REVIEW.md) applies to main. Existing installations need the [upgrade procedure](CLEAN_INSTALLATION.md#upgrading-an-existing-checkout).

## Release scope

Research preview. Only the source distribution and seven-file [recorded demo](PUBLIC_DEMO.md) are eligible. The full local app assumes one trusted operator. No real Windows monitoring, remote inference, hosted database or public research API.

## Publication checklist

- [x] Review initial history and ignored files. Preserve the original private history locally. Use a separate publication root and the verified GitHub account’s no-reply address.
- [x] Review [license](../../LICENSE), [third-party terms](../../THIRD_PARTY_NOTICES.md), source inventory, lock provenance and Git exclusions. Use only reviewed synthetic material in the [gallery](../screenshots/README.md).
- [x] Verify Windows tests, static packaging, Compose configuration and local walkthroughs.
- [x] Document the [open Python advisory](../../SECURITY.md), historical [research limitations](RESEARCH_RESULTS.md) and disabled monitoring.
- [x] Verify the published repository, hosted workflow runs and independent clone.
- [x] Verify a public static deployment, both directions of navigation and release metadata.

## Local verification

Windows, Python 3.12 and Node 24. The project test script passed 171 backend and 46 client tests, lint, formatting, strict typing and both Vite builds. Compose configuration passed. The [previous Docker runtime check](CLEAN_INSTALLATION.md) covers non-root startup and persistence. Native inference and AgentShield evidence remains historical.

Edge exercised three pages across ten viewport sizes in both static and local restricted modes. Checks included navigation after refresh, recorded timeline, alerts, filtering, empty states, detector counts, theme switching, reset, download digest, damaged data rejection and console errors. Static output excludes backend source, research databases, system monitoring, model files and external scripts. Browser checks do not establish cross-engine compatibility or service availability.

Use [Windows installation](../../README.md#windows-quick-start). Run `.\scripts\setup.ps1` once, then `.\scripts\start-dev.ps1` and stop with `.\scripts\stop-dev.ps1` from a second terminal. Run `.\scripts\test.ps1` and follow the [viewer checks](PUBLIC_DEMO.md) before release.

## Public verification · 1 January 2027

| Area | Verified evidence |
|---|---|
| [Public repository](https://github.com/NirmalSRZ6/AegisRange) | NirmalSRZ6, default branch main, recognized MIT license, 17 topics, About link and private vulnerability reporting. The publication root excludes prior private history. |
| [Research prerelease](https://github.com/NirmalSRZ6/AegisRange/releases/tag/v0.13.0) | v0.13.0 at 39158dc, no attached files. The current documentation records subsequent verification. |
| [Quality](https://github.com/NirmalSRZ6/AegisRange/actions/runs/53093841009) | Both hosted jobs passed on the release revision. Windows passed 171 backend tests, migration, inventory, lint and typing. Linux passed 46 frontend tests, both client builds and Compose configuration. |
| [Dependency checks](https://github.com/NirmalSRZ6/AegisRange/actions/runs/53093841070) | npm passed. Python failed on Pillow 13.0.0, CVE-2026-137940. No suppression. Both first workflows had a YAML parsing failure. Block syntax fixed the install commands before this release. |
| [Interactive viewer](https://aegisrange.onrender.com/) | Free Render Static Site, Node 24.19.0, repository root, frontend/dist-public only, automatic deployment off. Build log confirmed successful packaging of 276bb0a. Documentation and workflow changes since that build leave the viewer unchanged. |
| Browser | An anonymous session passed all 30 public layout checks. All seven HTTPS files matched the local build byte for byte. Readiness and OpenAPI paths returned 404. Both links between GitHub and the viewer worked. The banner, live badge and 12 gallery captures loaded. GitHub's external Mermaid rendering was intermittent, so an SVG overview and text summaries accompany the diagrams. |
| Cost | ₹0 spent on this publication. Standard public repository runners and free static hosting only. Monitor [Render usage](https://render.com/docs/static-sites) for monthly bandwidth and pipeline minutes. No paid instance, storage, domain or database provisioned. |

## Clean Windows installation

A fresh shallow clone from public main at 276bb0a used the documented setup with no local configuration file or private database. All 70 Python wheels came from cache and passed the Windows hash lock. npm ci succeeded. The identical application source, locks and demo are present in the release. This is a cached reconstruction. Hosted jobs independently installed the locks on clean runners.

The fresh setup built the static package and passed 171 backend tests. The first client run passed 45/46. The scenario filter test exceeded its five-second limit. All 46 passed when the same command was repeated without changing any time limits. Both client builds passed. The native launcher migrated the empty SQLite file to revision 0010. The ready check succeeded, the frontend served eight empty states and recovered from a simulated connection loss. Shutdown completed and both listeners closed.

## Decision

Keep v0.13.0 as a prerelease. The Python audit and research limitations preclude a clean security sign-off. The [current workflow history](https://github.com/NirmalSRZ6/AegisRange/actions) distinguishes later documentation checks from the tagged run. Review the [risk register](KNOWN_LIMITATIONS.md) before using any local features.

## Maintenance

Keep the research application private. Recheck Pillow availability, update pins and wheel hashes together, rerun tests and both audits, and review the exact static output before deploying any changes. Preserve historical study counts. Review CI results before tagging. No production readiness claim.
