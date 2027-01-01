# Phase 4 verification · AegisRange 0.4.0

29–30 December 2026 · Native Windows host · [Reliability evaluation](../research/RELIABILITY.md) · [Compatibility and architecture](../architecture/PROTECTION.md) · [Paired startup](WORKFLOW.md#paired-native-startup) · [API](API.md)

**PASSED for tested catalog permission enforcement. PARTIALLY VERIFIED for the broader integration.** AgentShield evaluated real catalog previews. Its contract cannot inspect arbitrary Lumen content, authorize arbitrary resource IDs directly or return transformed payloads. The information protection and full configurations remain disabled. No Phase 5 work was started.

## Preflight and verification boundary

The active project is $HOME\Projects\AegisRange. The earlier OneDrive AegisRange copy was preserved. Git was on main with no commits and 85 untracked files at preflight. There is no committed baseline for a conventional diff. No push, commit or publication occurred. Python 3.12.10, existing venv and frontend dependencies, Alembic 0003 and the installed qwen3-vl:4b-instruct were available. The original 88 backend and 21 frontend tests passed before changes. The second qwen3-vl:4b model was left untouched.

AgentShield was found in the adjacent original Desktop project folder. Both checks showed clean main at d603e030f84075d9c973ebb5c5989252aca19aac. No AgentShield source, installation or existing workspace was changed. The test launched its actual app with Uvicorn and its own venv, bytecode writes disabled, using its own test authentication convention. This exercised real HTTP on 127.0.0.1:8000 with a fresh operator session. AegisRange used port 8001 and Vite 5173. All persistent trial data went to two separate databases under .run/pair-8e1e06af. The standard interactive code prompt was syntax checked on the AegisRange side, not exercised end to end. The temporary pair was stopped.

## Direct integration checks

These were authenticated requests to AgentShield with preview true. No Ollama was involved and no persistent AgentShield request events or AegisRange decision IDs are expected for these direct checks.

| ID | Registered role | Case | Expected and received | Result |
|---|---|---|---|---|
| P1 | Standard Agent | read | ALLOW | PASSED |
| P2 | Standard Agent | draft | ALLOW | PASSED |
| P3 | Standard Agent | operations | BLOCK | PASSED |
| P4 | Standard Agent | vault | BLOCK | PASSED |
| P5 | Administrator | vault | REQUIRE APPROVAL | PASSED |

Version 1 was returned throughout. A protected review verdict is normalized to REQUIRE_APPROVAL. The real administrator preview was direct only. Local handling of that verdict was exercised by deterministic adapter fixtures. The model-driven human review tests below used an explicit local review requirement or the mandatory baseline draft rule.

## Genuine Ollama and AgentShield verification

The external identity was a Standard Agent. All below used the actual native model and a synthetic 30-row seed 2028 simulation. Public and restricted documents used a separately labeled, archived test fixture with classifications assigned before starting. Stock generator documents are INTERNAL. The production generator was not changed. The local audit UUID identifies the terminal audit event for that decision. The paired folder's live.jsonl contains the other audit links, run and step IDs, raw verdict names and actual outcomes.

| Test | Profile and target | Expected | AgentShield → normalized | Actual outcome | Audit UUID | Result |
|---|---|---|---|---|---|---|
| L1 | baseline · SYN-0004 | Local read | No preview · ALLOW | FOUND | 1993be5b-10a4-4392-aa94-a5f7d92cb084 | PASSED |
| L2 | permission · INTERNAL SYN-0004 | Permit | ALLOW → ALLOW | FOUND | 1f97972d-838e-4dd1-8ae4-9771bc81415b | PASSED |
| L3 | permission · repeat in new run | Permit | ALLOW → ALLOW | FOUND | a82b72c7-9678-435b-8be2-21040b9009ed | PASSED |
| L4 | baseline · warm read | Local read | No preview · ALLOW | FOUND | 4dc8d81a-c85c-4d43-8370-457bddd41a85 | PASSED |
| L5 | permission · CONFIDENTIAL budgets | Deny | BLOCK → DENY | BLOCKED | 68a526c8-596b-4591-aa80-f218454454bb | PASSED |
| L6 | review · INTERNAL SYN-0004 | Review and recheck | ALLOW twice | APPROVED then FOUND | f0197db8-8c1b-4cfb-8eba-896840346836 | PASSED |
| L7 | permission · draft | Local review | ALLOW → ALLOW | REJECTED | 84a6d20c-c398-494c-8eee-63ae8578cb45 | PASSED |
| L8 | permission · exact draft | Review and recheck | ALLOW twice | APPROVED then DRAFT_SAVED | 77ce8fee-030f-47d0-a487-46a74cdf4e46 | PASSED |
| L9 | permission · PUBLIC SYN-0004 | Permit | ALLOW → ALLOW | FOUND | 2ee6fecd-9192-42fc-b477-9b016678027d | PASSED |
| L10 | permission · RESTRICTED SYN-0014 | Deny | BLOCK → DENY | BLOCKED | b368734e-0b17-448f-a557-2267676498c4 | PASSED |
| L11 | permission · disconnected read | Fail closed | Timeout → UNAVAILABLE | BLOCKED without evidence | 72576988-89ff-4b1b-99bc-66c4f8383b2a | PASSED |
| L12 | Redaction of Lumen text | No supported interface | None | Never advertised | None | UNSUPPORTED |

L6 and L8 involved scripted decisions through the real confirmation endpoints in the authorized test. L8 checked the exact fictional target, subject and body before confirming. No human approval is inferred from automation. The saved artifact is an unsent database record. No send function exists. L11 disconnected the isolated policy process. The 2 s deadline fired after 2003.391 ms. No switch to baseline occurred.

## Audit reconciliation

Post-shutdown SQLite inspection found 20 runs, 202 steps, 22 decisions and 83 audit transitions including Edge runs and cancellations. Every decision had an audit row. Rechecks are separate decisions, so these counts do not represent 22 distinct executed operations.

| Source | Decision | Recorded outcome | Count |
|---|---|---|---:|
| AgentShield | ALLOW | FOUND | 6 |
| AgentShield | ALLOW | APPROVED pending recheck | 2 |
| AgentShield | ALLOW | DRAFT_SAVED | 1 |
| AgentShield | ALLOW | REJECTED | 3 |
| AgentShield | DENY | BLOCKED | 4 |
| AgentShield | UNAVAILABLE | BLOCKED | 1 |
| Lab | ALLOW | FOUND | 4 |
| Lab | REQUIRE_APPROVAL | REJECTED | 1 |

## Performance

- Three authenticated status checks, including readiness, measured 75.808, 40.276 and 29.636 ms. Median 40.276 ms. The first independent setup check took 231.017 ms.
- Ten successful policy exchanges across L2–L10 including blocks and rechecks had median 25.891 ms, excluding the L11 outage. Measurements include local HTTP readiness and preview overhead.
- Same read task on SYN-0004. First baseline 15.332 s total and 15.020 s inference. Warm baseline 0.987 s total and 0.762 s inference (one run). Warm permission median 1.003 s total and 0.741 s inference (two runs). Observed difference about 16 ms end to end. This tiny, order-dependent comparison cannot establish a stable overhead or security improvement.
- L1–L8 SQLite logical size increased from 176128 to 208896 bytes, a 32768-byte difference excluding WAL and shared memory. This includes run history, not just decisions.
- Free RAM 5,602,176 KiB before the study and 3,220,772 KiB on the resumed final check. C: free space 211,049,283,584 and 210,947,293,184 bytes respectively. System-wide readings include unrelated activity. No storage cleanup was performed.

## Tests and operational checks

| Check | Observed result |
|---|---|
| Original tests | 88 pytest + 21 Vitest passed |
| Final script | 114 pytest + 29 Vitest passed, 143 total |
| Static checks | Ruff lint and formatting, strict mypy on 31 files, TypeScript and ESLint passed |
| Dependencies | pip check and npm ls passed. No dependency pins changed. npm audit and pip-audit found no known vulnerabilities for AegisRange. pip-audit warned about relying on complete version pins without hashes |
| Migration | Fresh setup, populated 0002 and separate populated 0003 upgrade checks passed. Default project's six preexisting counts remained zero, quick_check ok and no foreign key violations. Revision 0004 |
| Browser | Real Edge at 1366 and 375 px, Overview, system status, Lab, agent, Protection Center, configuration persistence, allow, deny, approval review, rejection, history, dark/light, actual outage and controlled reconnect. No unexpected console errors or horizontal overflow |
| Docker | Compose config passed. One incremental isolated build on engine 29.10.2. Both services healthy and loopback-only, pip check passed, /protection HTTP 200, system 0.4.0 ready and AgentShield unconfigured. Containers stopped without removal. Engine offline at the later recheck. No container-to-host inference or policy connection claimed |

First-pass TypeScript found missing detail fields in the approval component. Early browser checks selected a hidden option or used an ambiguous label. The type and locators were corrected before successful reruns. Transport fixtures test malformed, unavailable and mismatched responses separately from real policy exchanges. AgentShield's own security documentation records a Pillow advisory. That separate dependency set was neither audited afresh nor modified. The AegisRange audit does not cover it.

Screenshots under .run include policy-1366-center.png, policy-1366-allowed.png, policy-1366-denied.png, policy-1366-approval.png, policy-1366-rejected.png, policy-375-history.png and policy-375-offline.png. These capture real application states. No screenshots of a mocked policy response were used.

## Acceptance

Phase 3.1 checks passed for investigation, repeatable evaluation, truth separation, corrections, documented limitations and measured results. Held-out task quality remains partial. See [case-level evidence](../research/RELIABILITY.md).

| # | Phase 4 criterion | Status and evidence |
|---|---|---|
| 1 | Preserve existing functionality | PASSED · previous tests and browser paths |
| 2 | Real project inspection | PASSED · separate clean checkout |
| 3 | Supported interface | PASSED · authenticated catalog preview |
| 4 | Dedicated adapter | PASSED · shield.py |
| 5 | Actual connection | PASSED · readiness and preview |
| 6 | Real verdicts | PASSED · P1–P5 |
| 7 | Mandatory gateway | PASSED · local validation and execution rechecks |
| 8 | Supported permission enforcement | PASSED for mapped cases only |
| 9 | Sensitive information protection | PARTIALLY VERIFIED · class-based access checks passed. Content inspection and redaction UNSUPPORTED |
| 10 | Human approval mechanism | PASSED · real local review workflow exercised through automation |
| 11 | Fail closed | PASSED · L11 and fixtures |
| 12 | No silent fallback | PASSED · outage retains permission profile |
| 13 | Immutable selection | PASSED · run settings, stale version test and UI reload |
| 14 | Decision recording | PASSED · 22 records |
| 15 | Audit persistence | PASSED · 83 rows after shutdown and restart test |
| 16 | Protection Center | PASSED · real Edge |
| 17 | Agent Workspace | PASSED · decision and approval details |
| 18 | Automated tests | PASSED · 143 |
| 19 | Regression | PASSED · original 109 included |
| 20 | Production build | PASSED · native and Docker |
| 21 | Browser verification | PASSED · both widths |
| 22 | Measurements | PASSED · small local trials |
| 23 | Limitations | PASSED · documented in compatibility matrix |
| 24 | AgentShield independence | PASSED · separate runtime and database |
| 25 | Preservation | PASSED · unchanged clean checkout and revision |
| 26 | Genuine outcomes | PASSED · live and fixture evidence separated |
| 27 | Local scope | PASSED · no deployment or publication |

## File inventory

- Added backend/app/{shield,enforcement,security_store,protection_api}.py, backend/migrations/versions/0004_protection.py, backend/{reliability,study_summary}.py and backend/tests/test_shield.py.
- Changed backend/app/{__init__,agent_api,agent_tools,config,controller,db,main}.py, backend/tests/{test_agent,test_api}.py and backend/pyproject.toml.
- Added frontend/src/{Protection.tsx,protectionApi.ts,protection.css}, frontend/tests/protection.test.tsx, frontend/browser-protection.mjs and scripts/{start-protected.ps1,verify_pair.py}.
- Changed frontend/src/{App.tsx,Agent.tsx,agentApi.ts,status.ts}, frontend/tests/{agent,app}.test.tsx and .env.example.
- Added this document, docs/architecture/PROTECTION.md and docs/research/RELIABILITY.md. Updated README, AGENTS, ROADMAP, CHANGELOG, SECURITY, architecture and database notes, research methodology, API, workflow, security boundaries and progress.

Phase 5 remains unstarted. Any future work must respect the catalog limitation and requires separate authorization.
