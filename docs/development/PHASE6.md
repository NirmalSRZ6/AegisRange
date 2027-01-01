# Phase 6 verification and SOC guide

## Architecture

```mermaid
flowchart LR
  Lab --> Collector
  Runner --> Collector
  Gateway --> Collector
  Audit --> Collector
  Collector --> SQLite[(Events and cases)]
  SQLite --> Replay[Cursor reads]
  Replay --> WebSocket
  Replay --> HTTP
  WebSocket --> Dashboard
  Dashboard --> Investigation
  Investigation --> SQLite
```

A transaction-scoped SQLAlchemy flush observer projects only allowlisted fields into schema 1. Each event has a unique source token, ingestion cursor, UTC occurrence and ingestion times, source, action, outcome, execution origin and correlation. Applicable fields include owner, experiment, agent, invocation, synthetic actor, team, classification, key, decision and reference. Prompts, secrets, drafts, arguments, evaluator labels, analyst text and answers stay out of the stream. This is local synthetic application activity. It is not endpoint monitoring.

The socket accepts only the configured UI origin. It reads committed rows in batches of 50 with a three-second send deadline, five-second heartbeats and no per-client backlog. Reconnect supplies the last cursor. The dashboard refreshes persisted views and falls back to HTTP while reconnecting. Pause disconnects the UI. Ingest order drives replay. The timeline sorts by occurrence then cursor, including late arrivals. EVENT_RETENTION accepts 1,000 to 100,000 rows, default 25,000. Old references can age out. Deduplication by unique event ID is limited to retained history.

## Investigations

Use SOC Monitor to inspect retained event counts and activity by UTC hour. Filters match exact fields or a literal search. Inspect opens metadata and links to related activity. Control v1 flags blocked requests for review. Availability and API failures go to a separate health queue. Security alerts automatically open or join an incident for that exact trial or standalone agent run within five minutes. This stricter key avoids merging unrelated activity from one actor. The same detector updates the open alert for up to 100 evidence cursors. A new alert starts after that or after resolution. Review dispositions are separate from research truth.

Acknowledge, investigate, resolve with a disposition and close an alert. Investigate then resolve the incident after resolving all linked alerts. Each change requires a note. Use synthetic text only. The last 50 notes are shown. This is a working timeline, without forensic integrity guarantees.

## Checks

120 Python tests passed including replay after disconnect, rejected origin, 54-event batch boundary, duplicate ingest, tied and late timestamps, filtering, persistence, correlation, disposition and status guards. A legacy schema regression revealed writes before the telemetry table existed. Standalone migration helpers now leave collection off and the application enables it on its own lab. Strict type checks, Ruff, ESLint and production build passed. Edge exercised subscription, pause, resume, filtering, evidence drawer, alert, incident, note and mobile layout on experiment 8de4cf70-0b56-4a35-b69b-fb4f3ccbedfe. The WebSocket dependency was installed from a binary wheel and pinned to 17.4.
