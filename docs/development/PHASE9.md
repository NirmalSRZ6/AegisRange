# Phase 9 · Evidence preservation and historical replay

```mermaid
flowchart LR
 Incident --> Scope[Exact trial correlation]
 Experiment --> Scope
 Scope --> Project[Allowlisted SQLite projection]
 Project --> Items
 Items --> Manifest
 Manifest --> Verify
 Items --> Replay[Client-only replay]
 Verify --> Custody
 Manifest --> Package
```

Forensics Center accepts an existing incident or experiment UUID only. Incidents scope collection by the recorded correlation. An experiment can include multiple trials. Data are projected from registered events, decisions, alerts, runs, tool steps, reviews, findings, benchmark references and source snapshot metadata under a transaction. Draft bodies, raw tasks, model reasoning, investigator note text from the source SOC and document contents are omitted. Snapshot comparison uses recorded digests, revision and seed. No historical contents are reconstructed. Collection is explicitly bounded at 320 event rows and 500 items. Oversized requests fail. Review projections show a bounded recent history. Missing references and unfinished sources are marked incomplete where detected. Completeness is limited by retained source data.

Each item envelope uses evidence-1. The manifest-1 envelope includes ordered item IDs, size in bytes, SHA-256 hex and scoped metadata. Hash input is compact JSON, UTF-8 without BOM, sorted string keys, comma and colon separators, no insignificant whitespace, Unicode preserved. Arrays keep order. Python JSON encodes finite numbers, integer and float forms remain distinct. Timestamps are recorded UTC ISO 8601 strings with offset. Null is distinct from missing. Verification recalculates bytes with standard hashlib, checks schema versions, manifest checksum, item membership, metadata, size and digest. UNVERIFIED is the initial state. An individual successful check does not verify the collection.

Custody actions are append-only through the application. Local application operator is an unauthenticated label. The history covers collection, viewing, notes, checks, failures, exports and packages. Notes should contain synthetic information only. A package uses fixed names, an index digest for each payload and up to 200 recent custody actions. Treat every export as a local research record. To check the downloaded package in PowerShell from backend use:

```powershell
.\.venv\Scripts\python.exe -m app.verify_package ..\.run\output\pdf\case.zip
```

The verifier reads bounded JSON and ZIP members without extracting files or executing content. Compare the manifest checksum to an independently retained reference. Local hashes do not detect an adversary rewriting all data and digests. This is neither tamper-proof storage nor a legal chain of custody.

Replay runs in React on the captured array. Chronology uses source timestamp, cursor and item ID. Equal-time order is uncertain. Source row state reflects capture time even when displayed under the original creation timestamp. Association comes from keys, never from proximity alone. Gap compression caps long waits at two seconds. Stop, seek or change speed without contacting the application. Opening a collection is logged separately.

| Check | Result |
|---|---|
| Individual and complete checks | VERIFIED on the protected finance collection b52fadfc-8236-49bc-890b-e199172b550b, 28 items |
| Untouched ZIP | VERIFIED from the browser download and temporary tests |
| Modified copy | MODIFIED |
| Omitted evidence | MISSING |
| Malformed manifest or unknown version | INVALID_FORMAT |
| Source state change | Preserved items remained identical |
| Replay | Edge observed zero requests during playback navigation. Backend tests rejected any unexpected model, tool or policy execution. |
| Output | Two-page forensic PDF rendered, CSV, JSON and ZIP downloaded on desktop. Mobile dark mode passed. |

On fixture collection 7b443894-1111-4088-a278-7216504016d7, 26 items, one local HTTP sample measured 173.192 ms collection, 18.874 ms verification, 21.661 ms detail load and 43.469 ms report generation including HTTP. A benchmark PDF took 29.334 ms. Browser collection plus initial render on the protected case took 652.622 ms. These are functional observations only.
