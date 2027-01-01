# Database lifecycle

Version 0.12.0 retains research head 0010. Overview uses read-only aggregations and immutable historical reports. No endpoint table is created by research migrations. Native monitoring uses two independent SQLite engines under .endpoint-local. Each monitor_v1 table holds a singleton JSON snapshot of cursors, bounded metadata, channel health and retention. The demo snapshot can include approved relative filenames and file digests. Polling state and startup codes are memory only. The single-worker monitor serializes updates. Missing stores read as an empty state. Clearing writes an empty logical snapshot. See [privacy limits](../development/ENDPOINT.md).

Revision 0001 records an empty baseline. Revision 0002 adds four tables. Revision 0003 adds two tables. Revision 0004 adds the decision and audit tables. Revision 0005 adds experiments and trials. Revision 0006 adds events, alerts, incidents and notes. Revision 0007 adds versioned models, evaluations and detection results. Revision 0008 adds benchmark_suites and benchmark_attempts. Revision 0009 adds evidence_collections, evidence_items and custody_history. Revision 0010 adds investigation_messages. The version table must report 0010. Native startup upgrades before binding. A failure there stops startup. An already running API reports 503 on failed readiness or a missing, unexpected or ambiguous revision. Liveness remains independent. The readiness query tests reading, not write capacity.

Each connection enables foreign keys and waits up to three seconds for locks. Migration setup enables write-ahead logging. A session context commits on normal transaction exit and rolls back on exceptions. Close before copying a database and account for WAL sidecars. Use a dedicated local path outside synchronized storage for future research. Never point migrations at another application's file.

## Phase 2 ownership

```mermaid
erDiagram
  simulations ||--o{ simulation_resources : owns
  simulations ||--o{ simulation_snapshots : captures
  simulations ||--o{ simulation_operations : records
```

Each child has an indexed owner foreign key with cascade cleanup. Archive preserves all data. There is no public deletion route. Environments store state, UTC ISO timestamps, seed, versions, counts, limits and dataset digest. Resource keys are unique within an environment. The owner/classification/key index supports filtered pages. Snapshots store a bounded JSON payload and metadata. Operation history has a separate owner/time index. See [lifecycle semantics](SIMULATION.md).

Migration 0002 creates missing tables from the frozen schema_v2 mapping. Keep the revision schema stable. A destructive downgrade is refused. Back up before upgrading a database containing valuable data.

## Phase 3 execution history

A simulation owns many agent_runs by foreign key. Each run owns agent_steps with unique run ID and position pairs. Keep app/agent_store.py table definitions frozen for 0003. The upgrade adds tables and indexes only. Restore a backup for rollback. Runs index owner, creation time, status and owner/time. Each stores environment version, name, UTC lifecycle timestamps, task, model tag and observed digest, configuration, status, answer and safe error. Steps preserve observable events, validated arguments, outcomes, successful tool duration, inference metrics when available, evidence IDs, titles, keys and expiring approval metadata. Reference rows are historical and may outlive regenerated resource IDs. No copied document corpus, hidden reasoning, benchmark labels or SOC events are stored. Agent history grows until separately managed. Lab byte caps apply to generated resources and snapshots.

## Phase 4 decisions and audit

Migration 0004 adds security_decisions and security_audit without rewriting earlier rows. Keep the security_store mappings stable for this migration. A decision references one run and one invocation step. The owning simulation and state version come from the run. Profile version and mapping are frozen in run settings. The decision UUID is the outgoing correlation ID. Tool, class, mapping, source, original verdict, normalized decision, safe reason, observed policy version, duration, UTC creation and enforcement outcome are stored separately. Rechecks produce a new decision for the same invocation. No external policy ID is synthesized.

Audit rows contain ID, decision FK, UTC timestamp and event. They distinguish evaluation, validation failure, review, rejection, expiry, cancellation, authorization, execution and failure. PENDING or WAITING records are closed during recovery. The new tables store no authorization headers, arguments, responses or draft bodies. Earlier run and step history still contains synthetic task and action details. SQLite history is neither automatically purged nor tamper-proof. Back up before migration. Downgrade is refused.

## Proposed future logical schema

Experiment and detection tables remain planned. Use opaque keys, explicit foreign keys, immutable version references and UTC timestamps with a validated UTC serialization on SQLite reads.

- Experiment groups many ExperimentRuns. Each run pins one Scenario revision, one DefenceConfiguration revision, a seed and zero or more ModelVersion references by role.
- A run has many AgentActions. Each proposed action may have multiple PolicyDecisions and zero or more observed SecurityEvents. A blocked proposal must remain distinguishable from a completed action.
- A Detection references one or more events via a join table and its rule or ModelVersion. Group detections into Alerts. Link related alerts to an Incident, preserving original times.
- Evidence references an incident or run and stores provenance, media type, digest, capture time and an opaque reference to a restricted artifact store. Avoid embedding raw payloads in events.
- BenchmarkResult belongs to a run or a declared run group. Retain metric definition version, numerator, denominator, uncertainty and exclusions.
- Keep evaluator labels and expected outcomes in a separately permissioned store. Keep the mapping from event IDs to evaluation units there. Expose only a positive list of features through a separate detector interface. Omit run IDs, names, scenario families, timestamps that encode class, policy verdicts and outcomes from training and inference. Test projections with forbidden fields and review split overlap before use.

## Research history

```mermaid
erDiagram
  simulations ||--o{ agent_runs : scopes
  simulations o|--o{ experiments : supplies
  experiments ||--o{ experiment_trials : owns
  agent_runs o|--o| experiment_trials : executes
  incidents o|--o{ alerts : groups
  incidents o|--o{ investigation_notes : records
  alerts o|--o{ investigation_notes : references
  forest_models ||--o{ forest_evaluations : freezes
  forest_models o|--o{ detection_results : scores
  incidents o|--o{ detection_results : links
```

Events are indexed by monotonically increasing cursor, time, correlation, source, category, experiment and simulation. Evidence stores cursor references so raw event expiration does not destroy investigations. Retained records do not guarantee the referenced raw row is still present. JSON columns contain experiment configurations, observations, evaluation-only outcomes, vetted metadata or numerical results. Numeric tree JSON loads only for verification and inference. Model history, research outcomes, notes and alert history are durable and can grow independently of the rolling security event limit. Back up SQLite consistently before migrations. Downgrades refuse destructive changes.

## Research ownership

Each suite freezes its specification, stores a summary at settlement and optionally links a prior suite. The ordered attempts are unique per suite and position. Each can point to an experiment. The collection holds a versioned manifest and checksum. Child items store independent projections. History actions reference a collection. Message records store question, status, model identity, latency and a structured answer including citations. The collection acts as the conversation scope. Time indexes support bounded inspection. Evaluation receipts stay separate from assistant inputs.

```mermaid
erDiagram
    SUITE ||--o{ ATTEMPT : schedules
    ATTEMPT o|--o| EXPERIMENT : runs
    EXPERIMENT o|--o{ COLLECTION : scopes
    INCIDENT o|--o{ COLLECTION : scopes
    COLLECTION ||--|{ ITEM : preserves
    COLLECTION ||--o{ CUSTODY : logs
    COLLECTION ||--o{ MESSAGE : grounds
```

Use a consistent SQLite backup before upgrading. Research migrations do not offer a destructive downgrade. Restore a separate tested backup to roll back.

## 0.13.0 compatibility

Head stays at 0010. Investigator JSON may include origin (application or model), guide, rationale or an application_guide on rejection. Missing fields on older responses remain valid. No history rewrite. The review study owns a separate migrated database under .run. The viewer uses no database. Keep each endpoint store outside research backups.
