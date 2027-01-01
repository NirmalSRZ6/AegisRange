# Release decision · 0.13.0

See the [publication decision](PHASE14.md). Version 0.13.0 remains a research preview pending further independent evaluation. Only the recorded static package is eligible for hosting.

[Research prerelease v0.13.0](https://github.com/NirmalSRZ6/AegisRange/releases/tag/v0.13.0) and the [interactive synthetic viewer](https://aegisrange.onrender.com/) are public. Hosted quality passed at the tag. The separate Python audit failed on that tag. Main [removes the dependency](SECURITY_REVIEW.md). Use updated main for installations. Keep real monitoring disabled and do not deploy the lab.

## Historical Phase 13 assessment

Local research is ready for supervised synthetic work. The standalone viewer passed local demonstration checks. Source packaging is prepared for owner review. Phase 14, external publication, license choice, real monitoring and deployment are separate decisions. There is no production readiness claim.

## Acceptance matrix

| Area | Status | Evidence or boundary |
|---|---|---|
| Local application | PASSED | Windows native setup, populated lab and fresh shutdown |
| Backend | PASSED | 171 tests, migrations, Ruff and strict mypy |
| Frontend | PASSED | 46 tests, TypeScript, ESLint and production build |
| Simulation environment | PASSED | Two-width lifecycle, resources and restore |
| Local Ollama | PASSED | Installed Qwen, real agent and investigator calls |
| AgentShield | UNVERIFIED | No current live checkout. Contract and failure tests passed |
| Scenario engine | PASSED | 25 scenario captures and browser fixture workflow |
| SOC monitoring | PASSED | Synthetic stream, cursor recovery, investigation and note |
| Machine learning | PARTIALLY VERIFIED | Frozen evaluation and checks passed. Long-window errors persist |
| Research benchmarking | PARTIALLY VERIFIED | Fixture suite, comparisons and exports verified. Sparse live evidence |
| Digital forensics | PASSED | Collection, item, replay, note, exports |
| AI investigation | PARTIALLY VERIFIED | Experimental advice 21/24. Rejections count as failures |
| Optional endpoint monitoring | PARTIALLY VERIFIED | Demonstration only. Live collection awaits authorization |
| File integrity monitoring | PASSED | Approved project fixture and automated tests only |
| UI/UX | PARTIALLY VERIFIED | Visual and keyboard review, no accessibility certification |
| Mobile responsiveness | PASSED | Edge viewport emulation only |
| Automated tests | PASSED | 217 final checks across both suites |
| Browser verification | PASSED | 26 routes, recovery and targeted workflows. Live pairing excluded |
| Docker runtime | PASSED | Non-root processes, health, volume recreation and shutdown |
| Clean installation | PASSED | New environments and empty database with warm package caches |
| Dependency security | FAILED | One unresolved Python advisory |
| Data privacy | PARTIALLY VERIFIED | Synthetic projection, ignored data, source review. Trusted host required |
| Public demonstration | PASSED | Standalone viewer tested locally. No hosted environment |
| Local Git repository | PASSED | Reviewed inventory and configured local identity. No remote |
| Documentation | PASSED | Source inventory, operating guides, evidence and limits |
| GitHub publication readiness | AWAITING AUTHORIZATION | Local review candidate only. Review metadata and dependency disposition |
| Deployment readiness | BLOCKED | No host review or release authorization. Full backend unsuitable |

## Decision gates

- No identified P0. One P1 boundary applies if anyone attempts to host the research service. No P1 found for the intended standalone recorded viewer.
- Review [P2 and P3 issues](KNOWN_LIMITATIONS.md) and [advisory](SECURITY_REVIEW.md). Recheck patched releases, inspect author privacy, decide licensing separately and require explicit permission before publication.
- Keep the research service and all ignored data off any future viewer host. The offline test cannot establish network, logging, TLS, load or resource isolation on an unknown platform.
- Phase 13 work ends at the local candidate. A Phase 14 decision can be made with the limitations visible. No implicit approval follows from a passing local check.
