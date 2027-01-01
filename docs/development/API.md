# HTTP contract

## Additions in 0.12.0

- GET /api/v1/overview accepts span session, day or week. Session ends just after the latest event, others end at observation time. The 24 UTC bins are 30 seconds, one hour or seven hours. Mode all, fixture, local, protected or system filters only these bins. Counts cover stored synthetic data. Verified means last recorded collection integrity. This query never performs verification or inference.
- GET /api/v1/events accepts an additional mode filter. Chart links use inclusive UTC since and until bounds for a single interval.
- POST /api/v1/endpoint requires the exact local origin and host, numeric loopback client and X-Aegis-Agent header set to 1. JSON fields include mode demo or local, action, offset and optional parameters. Status returns 25 sanitized records with aggregated scope counts. Start accepts channels, interval and optional demo watch. Stop ends a session. Retention uses 50–500 records. Register, baseline, verify and replace are demonstration-only commands. Clear, replace, reducing retention and local start require confirmation. All private commands require a separately issued startup code in the request body. See [endpoint verification](ENDPOINT.md). No public access.
- Investigator answers can contain requested field, projection protocol and application rationale. Older evidence remains readable.

## Research API in 0.10.0

Each row below is relative to /api/v1. The server exposes OpenAPI through /docs. Related comparison, integrity and reporting actions are grouped with the resource they use. Replay reads a captured array in the client.

| Path | Operations |
|---|---|
| /benchmarks | GET history, POST a design with scenarios, profiles, detectors, seed, repetitions, optional parent and environment_id |
| /benchmarks/{id} | GET protocol, attempts, results and summary. POST /start or /cancel. GET /export/{pdf,csv,json} |
| /evidence | GET collections, optionally filter by incident. POST kind incident or experiment with source key |
| /evidence/{id} | POST /view, /verify with optional item query, or /notes with note. GET /custody pages of 50 or /export/{pdf,json,csv,zip} |
| /investigator | GET history by collection. POST collection and question to request local selection |
| /investigator/{id} | GET state, POST /cancel, GET /export/{pdf,json}. GET /investigator/latest/{collection} returns latest completed answer or null |

The benchmark-1 JSON contract is Report in app/benchmarks.py with Header metadata, spec, at most 60 ordered Row objects and summary. Group rates expose count, n, rate and interval. Missing estimates use null. CSV rows represent attempts. Manifest-1 entries store ID, digest and byte size. The ZIP includes evidence-1 bodies. See [forensic verification](PHASE9.md). AI JSON records origin, question, model, version, collection, created and answer. The answer contains exact claims, limitations, recommendations and inference diagnostics. A completed result may contain no facts.

## Shared request rules

Use the /api/v1 prefix. POSTs below require X-Aegis-Agent set to 1, the configured origin when supplied, a known content length no greater than 4,096 bytes and no transfer encoding. Use JSON for input objects and empty bodies for actions. Responses carry X-Request-ID. Read lists by offset. Event pages have 50 rows. Other paged lists have 20.

| Method and path | Contract |
|---|---|
| GET /scenarios | Sealed catalogue with research criteria. Evaluator access only. Never pass this response to the detector. |
| POST /experiments | Send scenario, mode (fixture, local or protected), optional environment_id, matching seed, repetitions 1–5 and profile. Use baseline for fixture/local and permission or review for protected. |
| GET /experiments and /experiments/{key} | History and exportable detail. A trial ID is the event correlation key. |
| POST /experiments/{key}/start, /cancel or /reset | Queue, stop or recreate from the verified source. A reset retains the old history. |
| GET /events and /events/summary | Filter by q, category, source, outcome, simulation, experiment, correlation, since, until. Use after for cursor replay or timeline=true for chronological ordering. |
| WS /events/live?after=0 | Read-only batches with events and gap fields. Empty batches are heartbeats. Supply the exact browser origin. Reopen using the highest received cursor. |
| GET /soc/alerts or /soc/incidents | Case list. Append /{key} to load associated evidence, notes and alerts. |
| POST /soc/{kind}/{key} | Send text and optionally status. Alert resolution requires disposition. |
| GET /detection/rules and /detection/results | Versioned predicates and paged scores. Filter results by correlation. |
| POST /ml/training | Optional seed and even trees limit 16–96 in a JSON object. Training is asynchronous. POST /ml/training/{key}/cancel to stop. |
| GET /ml/models and /ml/active | Status, configuration, dataset manifest, references and validation summary. No artifact upload or executable serialization endpoint. |
| POST /ml/models/{key}/evaluate or /activate | Score a frozen artifact or select an evaluated version for new activity. |
| GET /ml/evaluations and /ml/evaluations/{key}/csv | Evaluation history with JSON metrics and curve, or fixed-column spreadsheet-safe CSV. |

Use the Scenario Library, SOC Monitor and ML Analytics pages for the corresponding workflows. Live inference and AgentShield are native-only. The default Compose configuration supports fixture runs and local training.

Default base URL is http://127.0.0.1:8000. Visit /docs in development to execute local GET requests or /openapi.json for typed schemas. The local UI sends no credentials. Use only the configured origin.

| GET path | Successful JSON fields | Failure meaning |
|---|---|---|
| /api/v1/health | status = running | No HTTP response means the listener could not be reached. |
| /api/v1/ready | status = ready | HTTP 503 with status unavailable if SQLite or the required baseline cannot be read. |
| /api/v1/version | version from app/__init__.py | Independent of database. |
| /api/v1/system/status | backend, database, version, phase and UTC timestamp | HTTP 200 can include database unavailable. Connection failure is shown separately in the UI. |

Every application response includes X-Request-ID. Application errors use an error string with a generic message and HTTP status. Validation errors use 422. There are no user input fields on the four GET routes. Middleware logs UTC time, request ID, matched route template and status. Avoid adding query values, request bodies, absolute paths or exception details to responses.

Available means the backend responded. Ready means the database check passed. Unavailable indicates a failed check. Disabled means an implemented component is switched off. Unconfigured means required settings are absent. Unimplemented means there is no runtime component. Only implemented components appear on the wire today. Neither a model manifest nor a configuration comment establishes an integration.

## Phase 2 REST contract

All paths below are relative to /api/v1/simulations. Use UUIDs for key, resource_id and sid. Lists return items and more. Pass limit (default 20 or the configured maximum if lower) and offset (0–10000). The local OpenAPI document includes request and response schemas.

| Method | Relative path | Result |
|---|---|---|
| GET | collection root, /{key}, /limits | Newest environments, one summary or configured budgets |
| POST | collection root | 201 with CREATED summary |
| POST | /{key}/initialize, /start, /stop, /reset, /archive under the same key | 200 with updated summary |
| GET | /{key}/resources | Key order, optional classification and kind filters |
| GET | /{key}/resources/{resource_id} | One owner's complete record |
| GET | /{key}/snapshots or /{key}/snapshots/{sid} | Newest metadata or one entry without payload |
| POST | /{key}/snapshots | 201 with updated environment and snapshot count |
| GET | /{key}/snapshots/{sid}/verify | Valid flag and seal on success |
| POST | /{key}/snapshots/{sid}/restore | 200 with READY summary |
| GET | /{key}/operations | Newest lifecycle history, separate from detection |

Example create body with application/json

```json
{"name":"Review trial","description":"Synthetic only","size":"CUSTOM","count":40,"seed":2028}
```

Omit count for SMALL and MEDIUM. Seed is an integer from 0 to 2147483647. Commands take an empty body and accept a positive X-State-Version header for optimistic concurrency. Send a Content-Length on POST, including 0 for actions. Chunked or oversized requests are rejected. Unknown input fields or invalid identifiers return 422. Foreign and missing records return 404. Invalid transitions, stale versions, capacity conflicts and failed verification return 409. Unexpected origins on writes return 403, oversized bodies 413 and storage unavailability 503. See the [limits and transitions](../architecture/SIMULATION.md).

## Agent Workspace

Under /api/v1/agent each POST needs X-Aegis-Agent set to 1 and a known Content-Length up to 4096 bytes. Use JSON bodies except for cancel. Browser writes must use the configured local origin. Responses include X-Request-ID. See /openapi.json for exact field types.

| Method and path | Contract |
|---|---|
| GET /status | Service, model availability, capabilities, installed local models, ready flag and check time |
| GET /models | Discovered local name, digest and size array. Check status for offline vs missing |
| GET /tools | Read-only registry with input/output schemas and write flag |
| POST /runs | environment_id UUID, task of 1–600 characters and optional protection (baseline by default, permission or review). Returns 202 and queued summary |
| GET /runs | Newest first, optional environment_id and status, offset 0–100000, limit 1–25 default 10 |
| GET /runs/{key} | Summary plus ordered events, evidence and decisions |
| GET /runs/{key}/steps | Ordered bounded event array |
| POST /runs/{key}/cancel | Empty body, cancels an active run |
| POST /runs/{key}/approve | step_id and token from the pending step's id and approval fields. Registers confirmation for the exact operation. Check final outcome after revalidation |
| POST /runs/{key}/reject | Same decision shape. Ends the pending operation without execution |

403 rejects origin or missing header. 404 indicates missing resource, 409 covers stale state or capacity conflicts, 413 covers body limits, 422 invalid input, and 503 disabled execution or storage failure. A queued request may subsequently fail. Inspect its status and error. Only GET requests should be retried automatically.

## Protection Center

All routes below are GET under /api/v1/protection. The adapter accepts no forwarding URLs or user-supplied verdicts. Client controls do not change remote policy. Agent POST protections above remain mandatory. The effective run snapshot is in settings.protection. Older summaries can lack it.

| Path | Returns and filters |
|---|---|
| /status | Current connection state, last successful check in this process, check time, duration, policy version when supplied and safe reason |
| /capabilities | Preview availability, local review owner and unavailable content inspection or redaction |
| /configurations | Versioned profiles with current availability and description |
| /configurations/{key} | Single profile including disabled information and full profiles |
| /decisions | Newest first. Optional environment_id, run_id, decision and literal q search of tool or reason up to 64 characters. Default 20 |
| /decisions/{key} | Decision UUID, run, environment, invocation step, tool, profile, class, source, scenario, policy version, original verdict, normalized decision, reason, duration, UTC time and outcome |
| /runs/{run_id}/decisions | Filtered decision history, default 50 |
| /audit | Event UUID, UTC time, linked decision ID and event. Optional decision_id and run_id, default 25 |

Paged routes use limit 1–50 and offset 0–100000. Decision filters accept PENDING, ALLOW, DENY, REQUIRE_APPROVAL, ERROR and UNAVAILABLE. Unsupported profile submissions or malformed filters return 422. Missing detail returns 404. Protected runs can be accepted into the queue and later fail due to service availability. Inspect the run and actual enforcement outcome. Status and configuration reads may issue an authenticated read preview.

## 0.13.0

Use the numeric loopback Host with the configured port. The investigator keeps its collection-scoped POST and history endpoints. A scoped review may return origin=application for extracted facts, an experimental model recommendation enum, a deterministic rationale and guide lines. A rejected answer can carry application_guide without an accepted model answer. A value of none can accompany supported benign evidence or insufficient coverage. Inspect insufficient, status and claims together. The [viewer](PUBLIC_DEMO.md) has no /api/v1 routes.
