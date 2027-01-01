# System design

## Phase 12 runtime

The shell mounts one route at a time. Dashboard queries select counts, grouped alert and event summaries and recent records directly from the synthetic database. The event stream owns a reconnecting socket and closes it on unmount. Chart drill-downs use UTC bounds. Investigator context is projected by requested field before inference.

```mermaid
flowchart LR
    Browser --> API[FastAPI]
    API --> Overview --> Research[(Synthetic data)]
    API --> SOC --> Research
    API --> Gate{Origin and loopback}
    Gate --> Demo --> Samples[(Demonstration only)]
    Gate --> Consent{Authorized session and confirmation}
    Consent --> Windows[Allowlisted metadata] --> Private[(Local only)]
    Files[Fixed test files] --> Digests --> Samples
```

See [endpoint boundaries](../development/ENDPOINT.md). Nothing in the Windows or demo stores flows to the research engine.

## Research subsystem introduced in Phase 10

```mermaid
flowchart TD
    UI[React] --> API[FastAPI on loopback]
    API --> Scheduler --> Runner --> Gateway
    Gateway --> Preview[Optional catalog preview]
    Gateway --> Observations --> Detector
    Observations --> Evaluator
    Detector --> Evaluator
    Evaluator --> Trials[(SQLite)]
    Observations --> Trials
    Trials --> Capture --> Evidence[(Preserved evidence)]
    Evidence --> Verified{Digest and scope checks}
    Verified -->|Complete| Context --> Ollama[Local structured selection]
    Ollama --> Validator
    Context --> Validator
    Validator --> History[(Investigation messages)]
    Evidence --> Viewer[Client replay]
    History --> Report
    Evidence --> Report
```

One application worker owns the local queue. Review cases in [the pilot](../development/PHASE8.md), [replay design](../development/PHASE9.md) and [assistant protocol](../development/PHASE10.md). The agent gateway alone can invoke simulation tools. The investigator shares only the connector and concurrency guard. Its result cannot drive execution.

## Phase 7 runtime

One FastAPI instance owns the simulation, one inference controller, a four-slot experiment queue, a transaction-scoped event collector and a single CPU training supervisor. SQLite is the source of truth for browser reconnects. Collection is application-level. A disposable numerical training process isolates native library startup and exits after returning JSON.

```mermaid
flowchart LR
  UI[React] --> API[FastAPI]
  API --> Runner
  Runner --> Gateway
  Gateway --> Ollama
  Gateway --> Preview[AgentShield preview]
  API --> CPU[Fixed CPU worker]
  Runner --> DB[(SQLite)]
  Gateway --> DB
  DB --> Socket[Cursor stream]
  Socket --> UI
  CPU --> Frozen[Numerical forest]
  Frozen --> Advisory
  Advisory --> DB
```

See [experiment architecture](../development/PHASE5.md), [SOC design](../development/PHASE6.md) and [model methodology](../research/DETECTION.md).

## Phase 4 runtime

The [local agent](AGENT.md) uses the same application with one worker and an asynchronous loopback HTTP adapter. The browser never calls Ollama directly.

See [simulation architecture and state machine](SIMULATION.md). The Lab uses the same API process and SQLite database.

```mermaid
flowchart LR
  UI[React in local browser] -->|GET and POST /api/v1| API[FastAPI]
  API -->|short SQLAlchemy session| DB[(SQLite)]
  Boot[Startup] -->|Alembic upgrade head| DB
  Boot --> API
```

Vite serves the native development UI. The optional Compose build serves static files with Nginx. Both clients contact the API directly from the host browser. One API process owns its connection pool and disposes it during shutdown. Synchronous lab routes use a worker thread. The agent uses short synchronous SQLite transactions around asynchronous model calls. Check the [HTTP contract](../development/API.md) for failure behavior.

## Architecture decision records

| Decision | Rationale | Consequence and review trigger |
|---|---|---|
| ADR 001 · Modular monolith | A single backend and relational store fit one laptop and permit offline use after installation. | Keep domain imports one-way through narrow interfaces. Extract services only after measuring resource contention or identifying a trust boundary. |
| ADR 002 · SQLite and migrations | A local file removes server setup. WAL permits concurrent readers and a writer. | Keep transactions short and use one writer at a time. Reconsider the database if contention becomes measurable. Avoid live synced copies. |
| ADR 003 · Pull status over HTTP | Manual status checks only need a request and response. | The SOC uses WebSockets for committed observations with bounded batches and reconnect cursors. |
| ADR 004 · Separate evaluation | Labels can trivially disclose the expected answer. | Export allowlisted observations to detectors. Give only the evaluator access to truth and join keys. Audit features before training. |
| ADR 005 · Local assets and explicit origins | Avoid third-party page requests and hosted inference. | A changed port requires matching origin and restart. CORS provides no client authentication. |

## Module contracts

The current runtime adds optional local policy previews to Phase 3 inference and its mandatory gateway. Later module contracts remain design proposals. A module in the same Python process cannot isolate untrusted execution. A separate restricted runtime must be reviewed before untrusted execution. Phase 2 only models records.

| Owner | Inputs and outputs | Boundary |
|---|---|---|
| Experiment orchestration | Frozen manifest to run identifiers, lifecycle and termination | Holds seed and scenario references. Sends only task material into simulation. |
| Isolated simulation | Disposable synthetic workspace to observed state changes | No host resources. Deny external effects. |
| AI execution | Synthetic task and approved context to proposed structured action | The local Ollama adapter receives native proposals. Never grant model output execution authority. |
| Policy | Validated proposal to decision and reason code | Deny by default. Only an approved mock operation can proceed. |
| Collection | Observed operations to normalized UTC events | Validate sizes, redact, assign opaque correlation identifiers and discard labels. Stream only approved fields. |
| Detection | Feature projection to rule matches or Isolation Forest scores | Cannot query evaluator, scenario metadata, evidence or policy verdicts. |
| Investigation | Alerts and redacted evidence references to incident timeline | Read-only replay. AI factual selections must match supplied evidence. |
| Benchmarking | Frozen predictions, observed outcomes and sealed truth to metrics | Only this module joins labels after prediction freeze. |
| Reporting | Reviewed aggregates to export | Require approval and remove private metadata. |
| Endpoint collection | Opt-in Windows adapter and separate fixture store | Independently authorized, never a dependency of experiments or public demonstrations. |

## Phase 4 AgentShield adapter

The [compatibility matrix and decision flow](PROTECTION.md) describe the separate HTTP preview service, local confirmation, mapping limits and failure handling. AegisRange and AgentShield have independent lifecycles and databases.

## Phase 13 runtime separation

The native launcher starts a loopback research worker and Vite. The alternate demo launcher builds a different entry point and runs demo/viewer.py with isolated Python imports. A fixed JSON digest, four named UI files and an attachment are its entire read surface. It imports no research application, settings, data access, worker or provider client. The full research API remains a private workstation service.
