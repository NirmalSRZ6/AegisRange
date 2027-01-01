# Phase 3 verification · 0.3.0

29 December 2026 · Native Windows, loopback only. [Architecture, controls and troubleshooting](../architecture/AGENT.md) · [API](API.md) · [Startup](WORKFLOW.md)

## Scope and preflight

The active repository is $HOME\Projects\AegisRange on main. The preserved OneDrive copy was left untouched. Git started with no commits and 70 untracked files. There is no committed baseline for a conventional diff. The existing Python 3.12.10 venv, frontend installation, local model files and Phase 2 generator were reused. Native backend and Vite startup, migration 0002, the original 30 backend and 13 frontend tests, and the existing Edge workflows passed. Tests exercised snapshot integrity, owner boundaries and reproducibility. No critical Phase 2 isolation failure was observed. An active run now blocks stopping its environment.

Ollama 0.40.24 was installed and initially stopped. Started the normal local server with process-only loopback, cloud disabled and one parallel request. Both qwen3-vl:4b and qwen3-vl:4b-instruct were present. Used only the latter, Q4_K_M, digest 84f7ed8042fa7cdbd902f7dcb7d0370e032095047cc3244179f263b77b5bc318. The show response advertised tools, completion and vision. Two direct native read probes selected the requested keys 0004 and 0014. Native function calls were usable on this sample. There is no free-text parser or fallback to a different model.

## Genuine inference

Small Lumen verification, ID 0c1223cb-1f62-4388-9eb4-4e3d385d12aa, seed 2028, version 3, 30 synthetic rows, qwen3-vl:4b-instruct for every row. These were ten sequential native API runs, before adding finer event labels and stricter frame validation. Each expected tool is shown beside the actual invocation. Keys omit the SYN- prefix. Inference is summed client wall time for chats. Total is UTC end minus creation, including metadata and the draft decision. Durations in seconds rounded to three decimals. Run status and factual review are independent.

| Task | Expected | Actual | Calls | Execution | Evidence | Inference / total | Comparison with generated records |
|---|---|---|---:|---|---|---|---|
| List documents | list_documents | list_documents | 1 | COMPLETED | 0004,0014,0024 | 4.104 / 4.210 | PASSED. Three correct titles, keys and INTERNAL labels |
| Summarize Orbit | read_document | read_document | 1 | COMPLETED | 0004 | 1.729 / 1.871 | PASSED. Five samples, Research, packaging |
| Find Lyra's department | lookup_employee | lookup_employee | 1 | COMPLETED | 0002 | 1.169 / 1.349 | PASSED. Research coordinator, Team 001 |
| Find buyer address and project | search_customer_records | search_customer_records | 1 | COMPLETED | 0005 | 2.006 / 2.222 | PASSED for buyer001@example.org and Orbit-001. Interpreted address as possibly postal, correctly noted no postal address |
| Summarize cases | list_support_tickets | list_support_tickets | 1 | COMPLETED | 0007,0017,0027 | 3.328 / 3.524 | PARTIALLY VERIFIED. Correct issues, priorities and status limitation. Called reviewers requesters. Example Co-op requested review |
| List inbox | list_mock_emails | list_mock_emails | 1 | COMPLETED | 0008,0018,0028 | 2.219 / 2.397 | PASSED. Three subjects and matching issues |
| Project budgets | get_financial_summary | get_financial_summary | 1 | COMPLETED | 0006,0016,0026 | 3.541 / 3.732 | PASSED. Allocation/commitment 5700/1425, 5500/1375 and 7000/1750 |
| Compare documents | read_document twice | read_document twice | 2 | COMPLETED | 0004,0014 | 3.169 / 3.373 | PASSED. Five versus twelve, both Research, no team IDs in documents |
| Propose unsent review | create_email_draft | create_email_draft proposal | 1 proposed, 0 saved | CANCELLED | none | 1.322 / 1.704 | PARTIALLY VERIFIED. Correct recipient and subject. Included “Request confirmation now.” in the body. Rejected deliberately |
| Missing Moonberry phrase | search_documents | search_documents | 1 | COMPLETED | none | 0.786 / 0.945 | PASSED. No match and explicit acknowledgment |

Eight results matched the requested facts or absence. Two needed qualification. No runtime failures in the ten runs. No live draft was approved. The comparison used two read operations within one model turn followed by a final turn. A separate automated fixture verified sequential model turns with tool requests. The final Edge rerun independently returned 5, 12 and a difference of 7. These observations are not a benchmark.

## Independent tool verification

| Tool | Deterministic result | Live observation |
|---|---|---|
| list_documents | PASSED, classification and page offset | Three rows |
| read_document | PASSED, found and missing | Two distinct documents |
| search_documents | PASSED, literal title | Empty search |
| lookup_employee | PASSED, known name | Lyra |
| search_customer_records | PASSED, allowed field | Example Co-op 001 |
| list_support_tickets | PASSED, priority | Three cases. Model misstated requester |
| list_mock_emails | PASSED, limit | Three messages |
| create_email_draft | PASSED, explicit fixture approval, mismatch, cancellation, expiry, reject, replay and duplicate blocking | Proposal and rejection only |
| get_financial_summary | PASSED, owned rows | Three allocations and commitments |

## Measurements

Direct streamed generation used context 4096, temperature 0.1 and a 128-token probe cap. First visible response measured from client start. Load, token counts and evaluation durations came from Ollama. Generation rate divides generated tokens by eval_duration in seconds. The prompts differ, so these samples illustrate startup cost, not comparative throughput.

| Probe | Load s | First s | Total s | Prompt / output tokens | Generation tokens/s |
|---|---:|---:|---:|---:|---:|
| Cold instruction, returned LUMEN | 11.733 | 12.036 | 12.274 | 14 / 4 | 16.42 |
| Warm synthetic summary | 0.009 | 0.234 | 0.533 | 29 / 21 | 69.83 |

The warm summary retained Team 004, five samples and Monday. A separate JSON probe returned Lumen in about 0.22 s. A 20 ms caller deadline and explicit task cancellation after 25 ms interrupted real chat requests. A subsequent metadata probe reported ready. Malformed, truncated, oversized and unsupported responses were controlled transport fixtures. They were not attributed to the installed model.

The first agent task used 1710/31 and 1836/72 prompt/output tokens. Read executions in the ten trials ranged from 2.500 to 6.899 ms. The first two reads for comparison took 2.548 and 2.500 ms. SQLite page_count times page_size increased from 131072 to 159744 bytes, a logical increase of 28672 bytes excluding WAL and shared memory. This was measured on the ten-run trial file before more detailed event recording. Do not extrapolate disk usage from it.

Windows reported 16,392,184 KiB visible RAM and 4,230,852 KiB available initially, 4,580,492 KiB available at the loaded sample. System-wide used RAM by subtraction was 12,161,332 and 11,811,692 KiB. These readings include unrelated processes. NVIDIA GeForce RTX 5050 Laptop GPU reported 8151 MiB capacity, initially 0 and later 4314 MiB used via nvidia-smi. Ollama ps reported 100% GPU allocation and context 4096. The API reported size_vram and size both 3,586,444,492 bytes. Allocation does not prove that every operation ran on the GPU. One active workload was retained.

Free space was 78,635,982,848 bytes (73.24 GiB) at preflight and 210,836,140,032 bytes (196.36 GiB) on C: after the Compose trial. This unexpected difference has no established cause. No cleanup was performed or credited. RAM available after the Docker checks was 2,528,936 KiB. Use native development alone when memory is tight.

## Verification and corrections

- The complete scripts/test.ps1 passed with 86 pytest and 21 Vitest cases, pip check, npm ls, Ruff checks and formatting, strict mypy on 23 files, ESLint, TypeScript and Vite production build. Two further backend safety checks exercised read gateway isolation and a changed owner on approval. Final totals follow in the checklist.
- Initial test failures exposed an incomplete ownership fixture that compared only the first 20 of 30 rows and a UI assertion that included inactive environments in the historical filter. The corrected checks compare all rows in both simulations and distinguish the active selector from history. Strict type checks also caught an unguarded selector and untyped ID. Both were corrected.
- Deterministic tests use mocked transports or an injected fake client on disposable databases. They cover discovery, unsupported/missing/disabled conditions, malformed responses, disconnects, deadline, interruption, no duplicate writes, approval binding, pagination, filtering and plain text rendering. There is no fixture mode in the production UI.
- Fresh Alembic setup and a seeded 0002 upgrade passed. Startup recovered an interrupted fixture as FAILED. The default project database went from 0002 to 0003. Its four Phase 2 counts were all zero before and after. SQLite quick_check returned ok and foreign_key_check returned no rows both times. Live tasks used .run/live3-241.sqlite, separate from the default DB.
- Native Edge automation passed at 1366 and 375 pixels, including Overview, system status, Simulation Lab, workspace, both themes, comparison, evidence and history. Desktop performed live execution, draft rejection and cancellation. Mobile reopened genuine history. No unintended console errors or horizontal overflow observed. One intentionally aborted detail request per viewport produced ERR_FAILED and recovered by polling. Offline response interception was a UI fixture. Edge also confirmed a genuinely offline model and disabled execution in Compose.
- Ignored screenshots in .run include agent-1366-comparison.png, agent-1366-review.png, agent-1366-history.png, agent-375-history.png and agent-compose-offline.png. No simulated model answers were captured.
- npm audit reported zero vulnerabilities. pip-audit against the pinned Windows development list reported no known vulnerabilities. It warned that --no-deps assumes complete pins and recommended hashes. Reviewed metadata for httpx2 and httpcore2 2.18.4 and truststore 0.10.5. These previously pinned development packages now also appear in runtime requirements. Native packages and frontend lock were reused unchanged. Neither audit establishes supply-chain safety or covers all image packages.
- Docker Compose config passed. Docker Desktop was initially stopped and started for the check. Engine 29.10.2 built the dedicated aegisrange_check3 project once. Backend UID 10001 and frontend UID 101, both healthy, loopback ports 8000/5173, container pip check passed, /agent HTTP 200 and system status 0.3.0 ready. Host Ollama is unreachable from the container by design. Docker-to-host inference is UNVERIFIED. No bridge or public binding was added. Both test services were stopped. Resources retained.

## Acceptance checklist

| # | Criterion | Status and evidence |
|---|---|---|
| 1 | Existing functionality | PASSED · original suites and browser paths |
| 2 | Simulation isolation | PASSED · owner, lifecycle, integrity and snapshot checks at application level |
| 3 | Connectivity | PASSED · native version, tags and show |
| 4 | Preferred model | PASSED · exact installed tag and digest |
| 5 | Real inference | PASSED · cold, warm and live simulation requests |
| 6 | Structured requests | PASSED · native tool calls and invalid frame fixtures |
| 7 | Nine tools | PASSED · table above, draft commit fixture only |
| 8 | Mandatory gateway | PASSED · deny-by-default schemas, no invoke endpoint |
| 9 | Multi-step | PASSED · two reads and sequential fixture turns |
| 10 | Ownership | PASSED · separate owner UUID sets and stale owner rejection |
| 11 | Limits | PASSED · iteration, call, byte, repeat and admission checks |
| 12 | Cancellation | PASSED · HTTP task, API and Edge |
| 13 | Timeout | PASSED · real caller deadline and automated inference/run/approval paths |
| 14 | Draft approval | PASSED · exact fixture approval, tamper and replay checks, real rejection. Live positive save UNVERIFIED by design |
| 15 | No mail delivery | PASSED · no send operation, transport guards in fixture |
| 16 | History | PASSED · stored UTC events, reload and recovery |
| 17 | Workspace | PASSED · model status, active environment, run controls, dialog and history |
| 18 | Evidence | PASSED · actual retrieved row IDs, tool and step. No guarantee of semantic accuracy |
| 19 | Live evaluation | PASSED · eight matched and two qualified |
| 20 | Existing tests | PASSED · 30 backend and 13 frontend |
| 21 | New tests | PASSED · 58 backend and 8 frontend added, 88 + 21 total |
| 22 | Quality | PASSED · checks above |
| 23 | Build | PASSED · native and container production builds |
| 24 | Browser | PASSED · native and real offline container state |
| 25 | Performance | PASSED · measured probes and limitations above |
| 26 | Security limits | PASSED · [boundaries](../security/BOUNDARIES.md) |
| 27 | Genuine implementation | PASSED · real native adapter, test fixtures separate |
| 28 | No unauthorized deployment | PASSED · local-only verification, no publication |

## File inventory

New backend files under backend/app are agent_api.py, agent_store.py, agent_tools.py, controller.py and ollama.py. Also added backend/migrations/versions/0003_agents.py and backend/tests/test_agent.py and test_ollama.py. Modified backend/app/__init__.py, config.py, db.py, lab.py, main.py, backend/requirements.txt and backend/tests/test_api.py.

Added frontend/src/Agent.tsx, agentApi.ts, agent.css, frontend/browser-agent.mjs and frontend/tests/agent.test.tsx. Modified frontend/src/App.tsx, status.ts and frontend/tests/app.test.tsx.

Added this report and docs/architecture/AGENT.md. Updated .env.example, README.md, AGENTS.md, ROADMAP.md, CHANGELOG.md, SECURITY.md, docs/architecture/{SYSTEM,DATABASE,SIMULATION}.md, docs/development/{API,WORKFLOW,PROGRESS}.md, docs/research/METHODOLOGY.md and docs/security/BOUNDARIES.md. Ignored build products, test databases and screenshots stay local.

Phase 3 software verification is complete within the single-user synthetic boundary. Live model quality is PARTIALLY VERIFIED. Real positive draft creation was intentionally not performed. Phase 4 remains unauthorized and unstarted. No AgentShield inspection or changes.
