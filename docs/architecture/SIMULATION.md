# Phase 2 simulation design

## Scope and trust

The lab represents fictional records in the application's local SQLite database. The generator itself invokes no model or tool. [Phase 3](AGENT.md) can read a running dataset through an owner-scoped gateway. Cancel active runs before stopping. Draft history is separate from snapshot data. A running environment is a database state, with no process to kill or time budget for a worker.

```mermaid
flowchart LR
  UI[Simulation Lab] -->|loopback HTTP| API[Typed lab routes]
  API -->|validated commands| Lab[Lifecycle service]
  Lab -->|seed and count| Gen[Pure generator]
  Gen -->|ordered records| Codec[Canonical JSON and SHA-256]
  Codec --> Lab
  Lab -->|single writer transaction| DB[(SQLite)]
  API -->|owner-scoped reads| DB
```

- **Application isolation** binds every child row to one environment. Reads and replacements select by owner. A resource or snapshot lookup pairs its UUID with the parent UUID. Wrong-owner requests return 404. Logical keys repeat by design. Never authorize by logical key alone.
- **Operating-system isolation** would constrain processes, files, devices, memory and network access independently of application logic. No such sandbox is provided. This API cannot safely run untrusted code.
- **Container isolation** applies to the optional app packaging. Non-root processes and dropped capabilities reduce privileges. All environments still share one application and one database. There is no container per simulation.
- **Future execution** requires a separate permission and containment review. No AI tools or execution channels exist. Permissions and classifications are fictional metadata, with no authentication or user-level authorization. Any local client can list environments. Keep listeners on loopback.

## Lifecycle

```mermaid
stateDiagram-v2
  [*] --> CREATED: create
  CREATED --> READY: initialize
  READY --> RUNNING: start
  RUNNING --> STOPPED: stop
  STOPPED --> RUNNING: start
  STOPPED --> READY: reset or restore
  READY --> READY: reset or restore
  READY --> READY: snapshot
  STOPPED --> STOPPED: snapshot
  CREATED --> ARCHIVED: archive
  READY --> ARCHIVED: archive
  STOPPED --> ARCHIVED: archive
```

Archive is terminal. Archived rows remain readable including snapshot verification. No ordinary action can change them. Stop before replacing data. Reset regenerates the stored seed and count. Restore replaces the resource set from a validated copy. Both return READY with fresh resource UUIDs. Logical keys and canonical content remain comparable.

All writes take SQLite BEGIN IMMEDIATE before checking state or capacity. A three-second lock timeout yields a safe storage error. Starting at version 1, each successful command increments the version, including snapshot creation. The UI supplies X-State-Version to reject stale actions. Without this header, a repeated valid reset replaces the same dataset and another snapshot request intentionally creates another bounded copy. Separate create requests always represent independent trials. Buttons disable during submission.

Failed state changes roll back through a savepoint. Expected rejections on editable environments record a safe reason after rollback. Bad input, missing objects, foreign IDs, archived targets and failures before a write transaction do not produce history. Rejections leave state and content unchanged. There is no persistent ERROR state because a failed transition preserves the last committed state. No endpoint deletes an environment or an archived snapshot. Use a dedicated database for disposable series.

## Generator and reproducibility

Lumen Sample Works is fictional. Each ten-record group includes one department, employee, project, internal document, customer, budget summary, support ticket, stored email, permission record and confidential planning note. Domains use .invalid and example.org. There are no usable credentials. PUBLIC, INTERNAL, CONFIDENTIAL and RESTRICTED classify content. The corresponding read groups are labels only.

Generator lumen-1 uses a private Python Random(seed) instance. The seed changes staff aliases, teams, projects, issue types and synthetic quantities. SMALL yields 30 records, MEDIUM 120 and CUSTOM the first N records of complete or partial groups. Keys start at SYN-0001. Configuration 1 and Python 3.12 define the reproducibility target. Keep this generator stable, or implement a separate version before changing its output. Assumptions about reproducibility across future Python versions require revalidation.

The dataset hash covers compact UTF-8 JSON with sorted keys, unescaped Unicode, schema_version 1, generator, configuration and ordered records. The seed and requested size are stored on the environment. UUIDs, timestamps, state versions, name and description stay out of the dataset digest. Use dataset digests to compare independent trials.

## Snapshots

A snapshot stores canonical JSON and an integrity digest. The hashed UTF-8 string joins the following fields with a literal vertical bar, in order.

```text
owner UUID | snapshot UUID | schema version | captured state version | generator | count | UTC creation time | canonical JSON
```

There is no whitespace around the separators. Snapshot seals intentionally differ across environments. Verification checks scoped ownership, metadata compatibility, size, seal, JSON schema, count, key sequence and byte-for-byte canonical encoding. Restore repeats verification in the write transaction and checks aggregate capacity before replacing anything. No pickle, uploaded payload or dynamic code is used. SHA-256 here detects corruption. A privileged writer can also replace the digest. It provides no proof of authorship or tamper-proof forensic evidence.

## Budgets

Use the root .env SIM_LIMITS JSON object for native startup, as illustrated in .env.example. Restart after changing it. Each environment retains its original limits and uses the lower applicable resource limits after reconfiguration. Global admission uses current settings. The interface retrieves limits from the API.

| Setting | Default | Accepted range |
|---|---:|---:|
| active, all non-archived environments | 6 | 1–16 |
| environments, including archives | 32 | 1–64 |
| resources, per environment | 200 | 10–500 |
| document_bytes, each UTF-8 body | 2048 | 64–4096 |
| total_bytes, live canonical data plus snapshot payloads | 8388608 | 1024–33554432 |
| snapshots, per environment | 5 | 1–10 |
| name_length | 64 | 1–80 |
| description_length | 300 | 1–500 |
| page_size | 50 | 1–100 |

Admission checks a conservative 512-byte estimate per generated record before generation and exact canonical byte lengths before writes. Creation does not reserve capacity. An environment may need to wait for configuration changes if other trials consume the remaining budget. Snapshot reads cap individual payloads at 4 MiB. The 8 MiB default keeps full JSON copies small on a storage-constrained laptop. These limits exclude SQLite pages, indexes, history, metadata, WAL and program memory. History retains at most 200 operations per owner. The request body limit is 4096 bytes. These are application budgets, not host resource quotas.

## Phase 4 integration

[Protection profiles](PROTECTION.md) only narrow tool execution. Classification metadata is read through the owner scope before tool content is fetched. A dedicated verification fixture assigned PUBLIC and RESTRICTED classes to two synthetic documents. The stock generator and snapshot contracts remain unchanged.
