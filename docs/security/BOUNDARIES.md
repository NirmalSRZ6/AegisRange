# Threat model and trust boundaries

## Current exposure

| Boundary and risk | Present control | Remaining risk |
|---|---|---|
| Browser to API, unintended website reads | Single development origin, typed GET and POST routes, write origin checks, no credentials | Other local processes can read and mutate synthetic data. CORS cannot isolate local users. |
| Application to disk, accidental disclosure | Dedicated SQLite path, ignored generated files, generic API errors | Local file permissions and sync software remain outside application control. Git ignores do not prevent OneDrive sync. |
| Developer to package registry, compromised dependency | Project-local environments, pinned installs and repeatable audit commands | Advisories miss unknown issues. Pinned image digests require active review. Review lock diffs. |
| Container to host | Compose specifies loopback publishing, non-root users, dropped capabilities and a named database volume | Runtime verification is separate. These containers are insufficient for hostile simulation. |

Phase 2 also stores fictional environments, resource metadata, snapshot content and bounded lifecycle history. [Simulation boundaries](../architecture/SIMULATION.md) describe the limits. No record contains an executable capability. Request logs go to the console. A browser preference stores the theme locally. Do not record real security logs. Keep test screenshots and generated data private, remove when no longer needed and review backup/sync behavior. Never share a live SQLite database.

## Current agent boundary

A trusted single API process admits one run. See [gateway and limits](../architecture/AGENT.md). Treat task text, model output and resource content as untrusted. The static registry accepts no model-controlled environment or endpoint. All POSTs under agent require a custom header and check supplied Origin. These measures do not authenticate local processes. Unencrypted history includes tasks, rejected proposals and answers. Never use personal records. One local client can approve another local client's proposal. Local daemon integrity and protection of the SQLite file remain host responsibilities.

## Local policy service

The [Phase 4 contract](../architecture/PROTECTION.md) adds an optional privileged bearer credential in backend process memory. Only pair with a trusted local service. Workspace data, AegisRange operation arguments and user tasks never enter a preview request. The service evaluates a mapped catalog fixture. Protected tools fail closed on timeout, unsupported replies, mismatches and policy denial. Baseline does not depend on this service. The adapter cannot provide arbitrary content DLP or revoke an action already committed. A local user can still access the unsecured application or select baseline for a new run.

## Required before future execution

1. Use synthetic fixtures only. Treat model responses, simulated content and uploaded evidence as untrusted data. Never allow real credentials, real email delivery or direct access to personal files.
2. Deny actions by default. Use typed, size-limited mock tools and explicit operation allowlists. No unrestricted shell, host mounts, Docker socket, privileged mode or host device access. Restrict network by default, including outbound connections. Broker only approved synthetic messages.
3. Use disposable state, read-only inputs, resource and time limits, independent termination and cleanup checks. Test denial and containment before authorizing any run. Stop on unknown policy or boundary failure.
4. Require human approval for new permissions, external destinations, evidence export, retention extensions and any later endpoint enrollment. Approval cannot turn a synthetic operation into a real one.
5. Store minimum redacted evidence under access control. Record provenance and digests, quarantine unexpected formats, escape content on display and replay immutable records without re-executing actions. Define a deletion date per study, delete raw evidence after review and retain only approved anonymous aggregates. Document deletion and backup expiry.
6. A public demo must use an independent static, reviewed synthetic dataset with collection, live inference, execution, uploads and private storage unavailable. Optional endpoint data must stay in a separate opt-in local system with revocation and deletion controls. Never merge it with experiment data.

The future execution controls remain requirements. Phase 2 tests exercise record isolation and mocked side effects only.

## 0.13.0

[Review and residual risks](../development/SECURITY_REVIEW.md) · [Demonstration boundaries](../development/PUBLIC_DEMO.md). Do not host the research API. Recorded synthetic material is the only approved viewer input.
