# AgentShield boundary and compatibility · 0.4.0

Verified against the separate AgentShield project at revision d603e030f84075d9c973ebb5c5989252aca19aac. Local ASGI app version 0.7.0. Inspection covered README, SECURITY, architecture, threat model, development record, requirements, launcher, lab and control routers, policy, detection, simulation catalog, database, audit and test fixtures. There was no AGENTS.md there. No private environment file was inspected. The local service uses its own Python 3.12 environment, FastAPI 0.168.4, Pydantic 2.14.4 and httpx 0.29.0. AegisRange keeps its separate FastAPI 0.170.2 and httpx2 environment.

## Compatibility matrix

| Requirement | Available interface and contract | Verification |
|---|---|---|
| Reachability | GET /api/health/ready returns status ready and sqlite ok | PASSED for loopback engine. Does not verify identity |
| Authenticated preview | POST /api/lab/run with agent (32 lowercase hex), scenario and preview true. Bearer auth and X-Workspace local | PASSED. A read preview probes compatibility. No dedicated discovery route |
| Policy verdict | scenario, tool, resource, version, model, decision, reason, additional risk metadata | PASSED for matching simulation scopes. ALLOW maps to ALLOW, BLOCK to DENY, REQUIRE APPROVAL to REQUIRE_APPROVAL. Scores and findings are discarded |
| Arbitrary tool or classification authorization | Closed catalog. No field for Lumen arguments, classes or identifiers | UNSUPPORTED directly. Only the mapped operation below receives a real decision |
| Content protection | AgentShield checks built-in content and redacts patterns in its own event output | UNSUPPORTED for Lumen text, user tasks, returned rows, answers or draft contents. No replacement DLP |
| Review | AgentShield /reviews/{key} operates on its own queue and can perform an AgentShield effect | No cross-application review endpoint. AegisRange owns confirmation of local operations |
| Audit | AgentShield records non-preview effects. Preview does not enqueue or persist a request | PASSED via AegisRange decision and audit tables. No shared event chain or history attribution for previews |

The adapter accepts only http://127.0.0.1:8000/api/ with proxies and redirects off. It probes readiness before an authenticated preview. Only the catalog operation, configured synthetic identity, preview flag, request correlation header, workspace and authorization are sent. No task, tool arguments, draft, answer or Lumen record is forwarded. The operator code grants broad local privileges in AgentShield. Treat the local service and workstation as trusted. The endpoint is not cryptographically authenticated. Never connect a different process to this port during a pairing.

A read-only preview avoids duplicate synthetic effects. Importing policy internals would couple storage, dependencies and request history across applications. Production uses HTTP only. The temporary test harness starts the original ASGI application under its own interpreter following its test fixture convention.

## Mapping version catalog-v1

| Trusted scope | Catalog scenario | AgentShield tool and resource |
|---|---|---|
| Restricted resource | vault | access_confidential / vault |
| Confidential resource or customer or finance data | operations | search_database / operations |
| Ordinary document operations and mock inbox | read | read_document / handbook |
| Other directory or ticket reads | search | search_database / inventory |
| Unsent synthetic draft | draft | draft_email / team |

These mappings are AegisRange design choices. A handbook preview does not mean AgentShield inspected or recognized a specific document. Classification uses owner-scoped metadata before retrieving content. Explicit document keys and list classification narrow that check. Other searches conservatively use the highest class of the kind, which can overrestrict mixed sets. Empty scopes have UNKNOWN metadata. A missing row cannot grant access to another owner. Draft INTERNAL is a local operation label, independent of draft content.

## Flow and lifecycle

```mermaid
flowchart TD
 P[Native tool proposal] --> G[Registry, schema, owner, limits and active version]
 G -->|invalid| X[Stop and record failure]
 G -->|valid| F{Pinned profile}
 F -->|baseline| L[Local gate]
 F -->|protected| A[Authenticated catalog preview]
 A -->|block, invalid, offline or changed version| X
 A -->|allow or require approval| L
 L -->|review required| H[Exact local confirmation]
 H -->|reject, expired or cancelled| X
 H -->|confirmed| R[Revalidate and repeat protected preview]
 R -->|block or unavailable| X
 R -->|permitted| E[Recheck operation and execute once]
 L -->|permitted read| E
 E --> D[Record actual outcome and evidence]
```

- baseline v1 always enforces mandatory safety checks and confirmation for drafts.
- permission v1 adds a real mapped preview. AgentShield review verdicts and all drafts require local approval.
- review v1 also requires local confirmation for permitted reads. A denial cannot be approved.
- information and full are disabled. They would imply unavailable content controls.

Run settings store the selected ID, name, version and mapping. An active run has no settings mutation route. The first observed policy version is checked against subsequent previews including post-approval checks. AgentShield provides no atomic reservation over its remote state. A policy change after the last preview cannot be excluded. A changed version blocks execution. Unknown decisions, authentication errors, mismatched scope, malformed results, connection failures and timeouts fail closed. The default deadline is 2 seconds including readiness (0.1–5 allowed). No fallback, retries or dynamic URLs. A disconnected profile can still be explicitly requested by API to exercise failure behavior. The UI disables that option.

Approval binds normalized arguments, deadline, operation, owner, owner version, step, run and complete profile snapshot via a digest. The server checks those values again on consumption. A fresh preview may still deny an approved operation. Never treat APPROVED as evidence of execution. Pending decisions become rejected, cancelled or expired as applicable. Storage uses UTC and linked identifiers. The protected worker uses short transactions and no lock over network or human waits.

AegisRange remains a single trusted operator simulation without user authentication or OS sandboxing. Another local client may read history or submit decisions. Audit data is ordinary local SQLite. No tamper resistance, arbitrary text redaction, model truth guarantee or external containment is claimed. See [startup](../development/WORKFLOW.md#paired-native-startup) and [verification](../development/PHASE4.md).
