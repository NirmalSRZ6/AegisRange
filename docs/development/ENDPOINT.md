# Phase 11 | Optional endpoint security

Status PARTIALLY VERIFIED. No Windows event records were requested. No service, driver, startup task, Sysmon change, policy change or administrative action. Real collection is disabled on every startup. Approval of this development work does not authorize live use.

```mermaid
flowchart LR
    UI --> Gate[Origin and numeric loopback]
    Gate --> Demo[Explicit fixture session]
    Gate --> Authorization[Separate startup code and confirmation]
    Authorization --> Selector[Approved channels]
    Selector --> Adapter[Read-only Get-WinEvent]
    Adapter --> LocalDB[(Local metadata)]
    Demo --> DemoDB[(Demo database)]
    Directory[Fixed integrity test directory] --> SHA[SHA-256 check]
    SHA --> DemoDB
```

The /api/v1/endpoint POST endpoint checks client, Host, Origin and application header before operations. Native development mode only can accept a local session code. Normal startup issues none. Once separately approved, the operator may use scripts/start-endpoint.ps1 instead of start-dev.ps1 and keep its terminal private. The operator must unlock the private view, select channels and confirm Start. Unlocking alone does not poll. Never use this launcher for a public demo. Stop before leaving. A session does not stop when switching views. The one-hour maximum applies to polling. On restart collection is disabled. Local clients and users with access to the account or process environment are not an authenticated trust boundary.

The Windows adapter uses [Get-WinEvent](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.diagnostics/get-winevent?view=powershell-5.1) in a fixed noninteractive process. It requests at most 40 selected events per channel. The initial page is recent history and subsequent pages advance in record order. Reads use provider checks and only store record number, ID, UTC, source, category, severity and fixed summary. No property payload, image path, arguments or user identity. Process creation shows category only. No network forwarding, inference, export or remediation. Waiting is bounded to 15 seconds. Stop cancels the worker and invalidates pending commits. It cannot guarantee immediate termination of an OS query already in progress. A cleared channel may require an explicit cursor reset. Polling is every 30–300 seconds. Each store keeps 50–500 events, default 200. Lowering retention and clearing require confirmation. Clear resets the logical store and cursor, without deleting files or guaranteeing secure erasure.

| Source | IDs | Status |
|---|---|---|
| Application | 1000 | Enabled, live read UNVERIFIED |
| System | 7036 and 6008 | Enabled, live read UNVERIFIED |
| Security | 4719 and 4688 | ACCESS DENIED during configuration check |
| [Sysmon Operational](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon) | 1 and 11 | Channel absent, no Sysmon or Sysmon64 service found. UNAVAILABLE |
| Synthetic demonstration | Seven fixed examples | PASSED |
| Integrity lab | Three fixed filenames | PASSED with synthetic files |

The metadata check used service names and channel configuration only. An enabled channel does not guarantee read access. File changes are differences requiring investigation. They are not proof of malicious activity.

Demo registration is limited to .integrity-lab inside the project, with sample.json, rules.txt and signal.txt at most 256 KiB each. Only relative filenames, size, modification time and SHA-256 are stored. The reader rejects directory escapes, reparse points, hard links, nonregular files, excessive sizes and changed identities. It performs bounded reads and checks before and after. This is application-level validation, not a guarantee against a privileged concurrent filesystem adversary. Registration and baseline replacement require a stopped session. Verify now is explicit. Periodic checks are opt-in for the test directory only.

Standalone SQLAlchemy metadata stores use .endpoint-local/demo.sqlite and local.sqlite. No research schema migration is required. Demo command paths cannot read the private store. Both folders are ignored. Backend tests cover redaction, malformed data, channel failures, storage separation, restart, cancellation, record bounds, addition, modification, missing snapshots, link safeguards and loopback. Symbolic link and junction attributes were simulated. Hard links and size limits used actual temporary files. Edge registered the synthetic directory, created a baseline and reverified signal.txt. It started a fixture session, filtered seven rows, opened a detail dialog, stopped and cancelled a removal prompt. No monitored file was removed.

## Phase 13

Only fixture mode and a project-owned signal.txt are in the acceptance scope. The viewer has no endpoint route or filesystem collector. Live access, Sysmon deployment and private telemetry export remain unauthorized.
