# Publication record · AegisRange 0.13.0

## Release scope

Research preview. Only the source distribution and seven-file [recorded demo](PUBLIC_DEMO.md) are eligible. The full local app assumes one trusted operator. No real Windows monitoring, remote inference, hosted database or public research API.

## Publication checklist

- [x] Review initial history and ignored files. Preserve the original private history locally. Use a separate publication root and the verified GitHub account’s no-reply address.
- [x] Review [license](../../LICENSE), [third-party terms](../../THIRD_PARTY_NOTICES.md), source inventory, lock provenance and Git exclusions. Use only reviewed synthetic material in the [gallery](../screenshots/README.md).
- [x] Verify Windows tests, static packaging, Compose configuration and local walkthroughs.
- [x] Document the [open Python advisory](../../SECURITY.md), historical [research limitations](RESEARCH_RESULTS.md) and disabled monitoring.
- [ ] Verify the published repository, hosted workflow runs and independent clone.
- [ ] Verify a public static deployment, both directions of navigation and release metadata.

## Local verification

Windows, Python 3.12 and Node 24. The project test script passed 171 backend and 46 client tests, lint, formatting, strict typing and both Vite builds. Compose configuration passed. The [previous Docker runtime check](CLEAN_INSTALLATION.md) covers non-root startup and persistence. Native inference and AgentShield evidence remains historical.

Edge exercised three pages across ten viewport sizes in both static and local restricted modes. Checks included navigation after refresh, recorded timeline, alerts, filtering, empty states, detector counts, theme switching, reset, download digest, damaged data rejection and console errors. Static output excludes backend source, research databases, system monitoring, model files and external scripts. Browser checks do not establish cross-engine compatibility or service availability.

Use [Windows installation](../../README.md#windows-quick-start). Run `.\scripts\setup.ps1` once, then `.\scripts\start-dev.ps1` and stop with `.\scripts\stop-dev.ps1` from a second terminal. Run `.\scripts\test.ps1` and follow the [viewer checks](PUBLIC_DEMO.md) before release.

## Maintenance

Keep the research application private. Recheck Pillow availability, update pins and wheel hashes together, rerun tests and both audits, and review the exact static output before deploying any changes. Preserve historical study counts. Review CI results before tagging. No production readiness claim.
