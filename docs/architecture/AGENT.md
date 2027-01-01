# Local Agent Workspace · 0.4.0

For protected profiles the [Phase 4 pipeline](PROTECTION.md) adds a catalog preview between validation and execution and again after confirmation. The diagram below describes the baseline. Human review can also pause read operations.

Use the native Windows setup in [WORKFLOW](../development/WORKFLOW.md). Start a Small simulation with seed 2028 in Simulation Lab, then open [Agent Workspace](http://127.0.0.1:5173/agent). Select the running environment, use Documents or Compare, and check the evidence against the Lab. Tasks, answers and proposed drafts persist locally. Enter fictional data only. Cancel before stopping the simulation.

## Authority and data flow

```mermaid
flowchart TD
 UI[Local React client] -->|task and simulation ID| API[Agent routes]
 API --> C[Controller and cancellation]
 C -->|bounded messages| O[Fixed loopback Ollama]
 O -->|native proposal or final text| C
 C --> V[Strict registry validation]
 V -->|read| G[Execution gateway]
 V -->|draft only| A[Wait for exact confirmation]
 UI -->|approve or reject via API| A
 A -->|accepted| G
 G -->|owner and version checked| DB[(Phase 2 resources)]
 G -->|bounded typed output| C
 C --> R[(Agent runs and steps)]
 UI -->|bounded polling via API| R
```

Only the controller has the run's owner ID, deadline and budgets. The model proposes a named function with structured arguments. It has no tool execution credentials. FastAPI exposes no general invoke route. Strict Pydantic schemas reject extra arguments. A static dispatcher uses bound SQLAlchemy predicates on owner, kind and fields. No raw SQL, file paths, HTTP clients, mail libraries or interpreters are available to those tools. Classification and permission labels describe fictional data. They do not authenticate a simulated employee or implement role-based policy.

The worker passes system instructions, task and typed tool results in separate messages. It retains recent whole turns under a conservative serialized byte budget and fails if the latest turn cannot fit. This is a heuristic, not a tokenizer. Ollama enforces the configured context window. Invalid or incomplete streams fail on the first occurrence. Exact duplicate normalized calls, mixed draft batches, excessive calls and a second draft fail closed. Final text requires a tool result, and explicit four-digit SYN keys are checked against this run. The evidence pane is built solely from returned rows. A zero-match outcome is marked explicitly. Names, arithmetic, claims, references in other formats and conclusions can still be wrong. Treat any answer as untrusted text.

## Lifecycle

```mermaid
stateDiagram-v2
 [*] --> CREATED
 CREATED --> QUEUED
 QUEUED --> RUNNING
 RUNNING --> WAITING_FOR_APPROVAL
 WAITING_FOR_APPROVAL --> RUNNING: exact approval
 WAITING_FOR_APPROVAL --> CANCELLED: rejection
 WAITING_FOR_APPROVAL --> TIMED_OUT: expiry
 RUNNING --> COMPLETED
 RUNNING --> FAILED
 RUNNING --> TIMED_OUT
 RUNNING --> CANCELLED
```

Any active state can be cancelled, fail or expire. Terminal states cannot resume. One process owns one active run, including waits. Do not share a database across API workers. BEGIN IMMEDIATE serializes lifecycle writes, admission, decisions and tool work. No transaction spans a model call or user wait. Stopping an active simulation is blocked. Restore, reset and archive already require a non-running state. Each invocation rechecks version, state, deadlines, input, limits and result size. The 2 s tool check is a post-operation deadline before success, not OS-level preemption. Short synchronous SQLite work can delay responses under lock contention. Cancellation interrupts the HTTP stream and prevents later actions. It cannot undo committed operations or guarantee instant release of GPU resources. Startup fails abandoned runs and invalidates pending decisions. No automatic retry of a chat or write.

## Tools

| Name | Input and result |
|---|---|
| list_documents | Optional classification, returns titles and keys |
| read_document | Exact SYN-0004 style key, one document or no match |
| search_documents | Literal query against title, key and content |
| lookup_employee | Literal employee query including team or email |
| search_customer_records | Query with title, key, content or any |
| list_support_tickets | Optional normal or high priority. Lumen has no open or closed field |
| list_mock_emails | Fictional inbox only |
| get_financial_summary | Optional exact project filter. Project allocations and commitments in fictional credits |
| create_email_draft | One approved, unsent, run-scoped draft only |

Queries accept 1–64 characters from letters, digits, underscore, space, dot, @ and hyphen. List and search pagination uses offset 0–499 and limit 1–8, default 5, subject to the Lab page cap. Typed outputs contain an outcome and up to eight records. Missing rows yield an empty result. Resource limits come from the stricter of stored and current simulation limits.

Inspect recipient, subject and full body in the review dialog. Allowed domains are lumen.invalid and example.org, example.net or example.com. Subject is limited to 100 characters and body to 800. A SHA-256 fingerprint binds normalized arguments, expiry, tool, environment, version, run and step. The API requires both step ID and fingerprint and recomputes it against the pending record. Only an explicit approval can commit DRAFT_SAVED. Rejection cancels. Expired and replayed decisions cannot save. Stored proposals remain identifiable as history even on rejection. Approved drafts are simulation artifacts in run history, outside reproducible seed data and snapshots. No send operation exists. The fingerprint prevents stale decisions and is visible to local clients. It does not prove a human identity.

## Local model and bounded settings

The async httpx2 adapter permits only http://127.0.0.1:11434/api/ with redirects and environment proxies disabled. It uses version, tags and show, rejects remote metadata, and requires tools capability on qwen3-vl:4b-instruct. It never pulls or substitutes models. Chat consumes bounded native NDJSON with a terminal frame. Structured thinking fields are discarded and explicit reasoning tags rejected. No hidden context is recorded. Metrics are optional. A single metadata retry after 100 ms is permitted on transport failure.

Root .env supports OLLAMA_ENABLED=false and an AGENT JSON object. Restart after edits. Defaults and allowed ranges follow.

| Setting | Default | Bounds |
|---|---:|---|
| connect_seconds | 2 | 0.1–5 |
| inference_seconds | 90 | 1–150 |
| run_seconds | 180 | 1–300 |
| approval_seconds | 90 | 1–120 and never beyond run |
| context | 4096 | 3072–4096 |
| tokens | 512 | 64–768 per request |
| temperature | 0.1 | 0–1 |
| steps / calls | 6 / 6 | 1–10 each |
| response_bytes | 262144 | 4096–524288 per inference |
| output_bytes | 4096 | 128–8192 per tool |
| concurrency | 1 | fixed at 1 |

The model setting permits only the preferred tag. Metadata is capped at 1 MiB. Readiness reflects the latest service probe, not a guarantee of successful inference. If offline, check the local service and Refresh. For a missing model, compare ollama list to the exact tag and stop. Do not pull a replacement. For invalid output inspect the outcome, narrow the task or page and start a fresh run. Low temperature does not guarantee determinism. A disconnected browser can reopen the workspace and recover the active run. Detail polling uses one outstanding request, 900 ms after success or 3 s after failure, and stops on terminal state or unmount. Do not resubmit ambiguous actions without checking history.

The trust boundary is one local user, the app, its SQLite file and the installed Ollama daemon. No OS sandbox, hostile-user isolation or model attestation is claimed. The optional adapter provides only mapped permission checks. See [measured evidence](../development/PHASE3.md).
