# Security policy

## Version 0.13.0

The [security review](docs/development/SECURITY_REVIEW.md) describes the one-operator trust boundary. Never expose the research API, Vite, databases or model services publicly. The [public dashboard](docs/development/PUBLIC_DEMO.md) serves only static assets and reviewed synthetic projections. Keep the provider boundary, CSP, asset checks and the historical viewer’s read-only allowlist intact. Report suspected exposure privately to the maintainer without attaching endpoint logs, local paths or credentials.

Windows metadata collection is locked by default. No authorization for real records is implied by access to this repository. [Session and retention controls](docs/development/ENDPOINT.md) require an explicit operator, restricted startup mode and selected channels. The separate local database contains sensitive metadata if used. Restrict workstation access. SQLite retention and logical clearing do not ensure physical erasure. Never share the project data directory, ignored files or session codes. A same-account process is outside the protection model.

## PDF dependency remediation on main

The original v0.13.0 tag pins Pillow 13.0.0 through ReportLab. [CVE-2026-137940](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) affects that version. The current main branch removes both packages and uses pydyf for text PDFs. The public viewer has no Python environment.

Use [the Windows upgrade procedure](docs/development/CLEAN_INSTALLATION.md#upgrading-an-existing-checkout) or install main in a new checkout. Installing updated pins alone can leave old packages behind. Rebuild existing backend images before reuse. Do not run old copies as a substitute for the updated application. See [verification and provenance](docs/development/SECURITY_REVIEW.md).

AegisRange is for local synthetic research. Environment ownership separates records within the application. It provides no operating-system sandbox or protection against another local API client. The application has no login and no production security boundary. Keep both listeners on loopback. Do not use tunnels, port forwarding or shared hosting. Do not put real secrets, real telemetry or personal data in this workspace.

[Report a vulnerability privately](https://github.com/NirmalSRZ6/AegisRange/security/advisories/new) using GitHub’s Security tab. Otherwise use only an established private channel with Nirmal S. Provide a minimal synthetic reproduction, affected version and sanitized expected and observed behavior. Do not publish private data or active exploit material.

See [security design](docs/security/BOUNDARIES.md) for limitations, retention and future approval gates.

Phase 3 permits the fixed loopback model and nine synthetic operations only. Never expose Ollama or add a host tool. A local client with API access can read history and approve drafts. Check the exact proposal. No mail transport exists. See the [agent boundary](docs/architecture/AGENT.md).

Only use the [paired native workflow](docs/development/WORKFLOW.md#paired-native-startup) with a trusted AgentShield console. Its operator credential is privileged. Never save it to Git, frontend settings, logs or screenshots. The adapter sends mapped catalog identifiers only. It does not scan raw Lumen content. See [security limitations](docs/architecture/PROTECTION.md).

## Controlled research boundary

Only local synthetic application events are in scope. Scenario data and rule predicates ship with the application. No evaluation endpoint accepts prompts, expressions, URLs, paths or uploaded models. The CPU worker uses a fixed module with validated numeric inputs. The server checks numeric artifacts, digest and schema before use. Treat local database access as trusted. Keep credentials out of analyst notes and exports.

The SOC socket checks the exact configured origin and streams only committed observations. There is no authentication for other local clients. Untrusted workloads and external access remain outside the design. Any approved future Windows observations are restricted to the separate private endpoint store. Training and scoring are advisory. Check [research limitations](docs/research/DETECTION.md) before interpreting any result.

## Synthetic investigations and reports

Only use synthetic questions and notes. Questions persist in SQLite and in AI exports. Notes may appear in local custody packages. Limit file access to the project operator. Exports are unencrypted. Do not upload them. Local access, identifiers, request headers and digests provide no authentication. A collection check detects changes against the stored baseline. Anyone able to rewrite the entire baseline could defeat that check.

The local assistant reads a bounded verified projection. It has no tools. One model operation runs at a time. Validated exact values can still be irrelevant. Treat interpretations and advice as review suggestions. Conversation history is for display and is excluded from later model inputs. The application records local views and maintains investigation messages separately. Replay never calls a service. Retained data can grow and no automatic research purge runs.

Keep image input disabled. The report writer supports text only. No audit exceptions are required.
