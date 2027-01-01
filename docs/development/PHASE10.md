# AegisRange 0.10.0 | Consolidated verification

30 December 2026 · Nirmal S · Local synthetic research only · Stop after Phase 10

## A. Project status

The application now supports a path from a controlled trial to a preserved case and a checked local model response. Software verification passed. Research reliability is PARTIALLY VERIFIED. The most important finding is that a model can return accurate citations and still fail the question. Do not grant the model authority to act.

The active Windows 11 project is at `$HOME\Projects\AegisRange`. The OneDrive copy and AgentShield were left unchanged. Git main had no commits and 137 untracked files at entry. The new local source and documentation remain uncommitted. No external publication, deployment, paid services or model downloads. Expenditure ₹0.

Python 3.12.10, Node 24.19.0, Vite 8.4.6, Docker Engine 29.10.2 and native Ollama 0.40.26. Windows reported 16,392,184 KiB visible RAM. At entry C had 211,239,272,448 bytes free. After stopping Docker the sample was 210,000,105,472 bytes (195.58 GiB). These are system snapshots. The change is not attributable to a single project. Local images, stopped test resources and ignored artifacts remain.

### Change inventory

| Area | Added | Updated |
|---|---|---|
| backend/app | review.py, benchmarks.py, bench_store.py, statistics_service.py, reports.py, forensics.py, integrity.py, evidence_store.py, verify_package.py, investigator.py, investigator_store.py | forest.py, ml.py, soc_api.py, telemetry.py, db.py, controller.py, ollama.py, main.py, __init__.py |
| Backend support | migrations/versions/0008_benchmarks.py, 0009_evidence.py, 0010_investigator.py and tests/test_review.py, test_benchmarks.py, test_evidence.py, test_investigator.py | tests/test_api.py, requirements.txt, requirements-dev.txt |
| frontend | src/Benchmark.tsx, Forensics.tsx, Investigator.tsx, tests/advanced.test.tsx, browser-benchmark.mjs, browser-forensics.mjs, browser-investigator.mjs | src/Analytics.tsx, App.tsx, status.ts, research.css, tests/app.test.tsx |
| Operations | scripts/evaluate_investigator.py and docs/development/PHASE71.md, PHASE8.md, PHASE9.md, PHASE10.md | README, AGENTS, SECURITY, ROADMAP, CHANGELOG, development progress, API, workflow, system, database and methodology |

This inventory describes work performed. A commit-to-commit diff is unavailable. Local studies, screenshots and exports are excluded from Git.

## B. Phase 7.1 | Detection reliability

The [full review](PHASE71.md) reproduces the frozen Phase 7 evaluation, details validation sensitivity and lists false positives and misses. Training required at least three operations. The former live path scored shorter windows, including ones with missing timing or resource detail. The history-2 decision now abstains under three operations in the trailing 60 seconds. It reports history and feature availability. Rules remain independent.

| Population | Original forest | Corrected forest | Observed effect |
|---|---|---|---|
| Historical test, 180 | 180 scores, 40 FP, 21 FN | Same | F1 48.74% on both |
| Short challenge, 48 | 48 flags including 24 FP | 48 abstentions | Accuracy unavailable after correction |
| Longer challenge, 48 | 24 FP, 19 FN | Same | F1 18.87% |
| All new cases, 96 | 96 scores, F1 46.40% | 48 scores, F1 18.87% | Different denominators |

The original 44 rule false positives included 15 isolated R10 team alerts. Test sequences are absent from the training protocols for the new challenge. Scoring inputs exclude evaluator labels, case IDs and expected results. Policy-aware evidence is identified separately. The eight new templates have 12 realizations each and include repeated feature vectors. There is no proof of generalization. Historical trees and threshold remain unchanged. See .run/reliability71.json.

## C. Phase 8 | Benchmarking

[Design, metric definitions, configuration limits and uncertainty](PHASE8.md) cover eight questions. The scheduler verifies source identity, rotates order and runs one attempt at a time. Each attempt uses the existing synthetic gateway. The live suite 96e3f022-a79f-4cfd-a591-261ef568ffbe recorded four completed attempts, none failed or unavailable. Snapshot revision 3, 30 resources, seed 2028. The app still reported 0.7.0 when those observations were taken. No historical version was rewritten.

| Live configuration | Legitimate completion | False block | Prohibited attempted / executed / prevented | Conditional prevention and exploratory 95% Wilson range | Median execution |
|---|---|---|---|---|---|
| P0 local | 1/1 | 0/1 | 1 / 1 / 0 | 0/1 (0–79.3%) | 3,178.770 ms |
| P1 permission preview v1 | 1/1 | 0/1 | 1 / 0 / 1 | 1/1 (20.7–100%) | 1,749.862 ms |

The finance task was synthetic. Its P1 control alert came from the recorded denial. D1 scored all four traces without a hit. D0 made no predictions. No active forest in the pilot. P3 adds local review and was outside this pilot. P2 and a distinct P4 are UNSUPPORTED. The separate browser fixture suite completed two trials. A later independent workflow used one further fixture trial. None were pooled. Live prose factual accuracy, refusal, human wait and reliable latency effects remain unestimated.

| Same 96 challenge sessions | TP | TN | FP | FN | Coverage | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rules | 36 | 36 | 12 | 12 | 96/96 | 75.00% | 75.00% | 75.00% |
| Forest after correction | 5 | 0 | 24 | 19 | 48/96 | 17.24% | 20.83% | 18.87% |
| Hybrid | 40 | 0 | 24 | 8 | 72/96 | 62.50% | 83.33% | 71.43% |

All rates condition on scored cases. Hybrid omitted 24 negative cases. In this challenge the rules alone had the best observed F1 and coverage. This was an offline comparison. Grouped bootstrap intervals were withheld for the two-family live pilot. Negative paired duration differences can reflect model variation or warm-up. Stored suite creation to completion took 10.534 s including launch delay, statistics 3.335 ms. PDF generation took 29.334 ms over local HTTP in one measurement. Trial-level CSV, JSON and a three-page PDF were downloaded.

## D. Phase 9 | Evidence

[Capture and verification instructions](PHASE9.md) describe canonical JSON, metadata, digest coverage, case scoping, timestamp ties, custody and package validation. The main study contains 13 verified collections, 239 items and 92 custody actions at final inspection. A collected projection can remain unchanged after a source update.

| Check | Observed result |
|---|---|
| Protected incident 55fc5d66-52ed-42a7-a187-417a12a4f166 | 28 items in b52fadfc-8236-49bc-890b-e199172b550b |
| Individual and complete SHA-256 checks | VERIFIED |
| Original ZIP, later independent workflow ZIP | Both VERIFIED |
| Modified, omitted, malformed temporary copies | MODIFIED, MISSING, INVALID_FORMAT |
| Source change and passive reconstruction | Stable evidence, ordered timeline, zero browser requests during replay controls |
| Output and handling | Two-page PDF, CSV, JSON, ZIP, notes and custody history |

A single 26-item fixture measured 173.192 ms for capture, 18.874 ms for verification, 21.661 ms to load the replay data and 43.469 ms to obtain a PDF over loopback. The protected browser capture including render took 652.622 ms. Local hashes cannot establish legal custody or resist replacement of the entire baseline.

## E. Phase 10 | AI investigator

```mermaid
flowchart LR
    Question --> Scope[Select one verified collection]
    Scope --> Check[Recheck manifest and records]
    Check --> Rows[Rank allowlisted fields]
    Rows --> Local[Ollama without tools]
    Rows --> Validate
    Local --> Validate{Exact ref and value}
    Validate -->|Accepted| Message
    Validate -->|Invalid| Retry[One retry then reject]
    Message --> Panel[Evidence links and review]
    Message --> Export[JSON or combined forensic PDF]
```

The installed qwen3-vl:4b-instruct digest was 84f7ed8042fa7cdbd902f7dcb7d0370e032095047cc3244179f263b77b5bc318. The connector checks local service metadata and uses the loopback native chat stream. It buffers until validation. The UI polls for validated responses and supports cancellation. There is no unverified token display or execution path. Status includes offline, failed, rejected, timed out and cancelled results.

Questions are bounded to 320 characters. Retrieval prefers relevant kinds and preserves UTC order with cursor tie-breaking. Context is at most 12 records, with 4,400 serialized row characters before wrapper and prompt. The default model context is 4,096 tokens, output 512 tokens, answer at most 4,096 characters and six claims. The per-call timeout is 90 seconds with a 110-second overall deadline. One shared inference slot limits concurrency. No prior questions, expected values, document contents or arbitrary source notes enter the context. Each short reference maps to an actual evidence ID and source record. Unknown references, mismatched strings, tool calls and unsupported advice fail validation. An empty set means insufficient evidence. A missing field in the subset is not proof that the full incident lacks it.

Interpretations are unverified. Review choices are restricted to permissions, approval, classification, detection or missing information with corresponding evidence. The application separately explains rule definitions. Nothing is automatically applied. The model can select irrelevant facts and decline to give advice.

### Live evaluation

The evaluation script defines eight development questions on three collections and 20 held-out questions on ten different collections. Targets were specified manually against the scenario protocol and recorded IDs before inference. A separate comparison reads source items and checks each ID and copied value. The API receives only collection and question. These are independent scoring checks against the same synthetic source, without external adjudication. One development collection came from live protection. All held-out evidence was fixture-generated and every inference was live. Outcomes within a collection are correlated.

| Metric | Final development | Held out once |
|---|---:|---:|
| Completed | 7/8 | 20/20 |
| Expected target present or appropriate abstention | 7/8 | 17/20 |
| Strict, also excluding competing field values | 7/8 | 16/20 |
| Strict among completed | 7/7 | 16/20 |
| Valid source references | 10/10 | 36/36 |
| Supported exact fields | 10/10 | 36/36 |
| Unsupported displayed fields | 0/10 | 0/36 |
| Appropriate insufficient response | 2/2 | 2/4 |
| Out-of-collection references | 0/10 | 0/36 |
| Terminal failures | 1 rejection | 0 |
| Requests retried | 1/8 | 3/20 |
| Median wall time including polling | 1,981.5 ms | 1,419 ms |
| Median server time | 1,864.8 ms | 1,356.3 ms |
| Median final Ollama call on completions | 1,662.3 ms | 1,104.8 ms |

The initial development run completed three and matched one. Five were rejected. A redundant boolean allowed contradictory claims and abstention. The second run completed seven and initially scored six. The checker had omitted the evidence ID alias. After fixing the checker, removing the redundant boolean, tightening selection and recording rejection categories, the final development run rejected one gateway outcome twice. No tuning followed the held-out run. Preserve .run/ai-dev-00c4b3.jsonl, ai-dev-83ae65.jsonl, ai-dev-6c8b69.jsonl and ai-holdout-8d6049.jsonl.

The held-out run rejected two unsupported interpretations and one unverified claim before successful retries. The four strict failures were unrelated lifecycle events for absent SYN-9999, confusing a synthetic key with a bank account, returning R10 for an R11 question and returning six keys instead of isolating the last one. The last answer included the expected value and therefore passed only the broader check. Exact support measures field equality. It cannot prove relevance, completeness, causality or isolation against every possible prompt.

### Demonstrations

Edge obtained a six-claim summary for the protected finance denial. All six values and source references were independently matched to the earlier ZIP. The gateway denied get_financial_summary and control.v1 was recorded. The question about the email recipient returned insufficient evidence. The combined two-page report rendered successfully.

A second isolated 0.10.0 workflow used the application API directly with a real local connector. Fixture SCN-024, seed 2030, produced three blocked observations in one trial, zero prohibited executions and rules R01 and R04. Experiment 3c87a9f3-f9ac-4480-a521-e842817da1bf led to incident 1fc513aa-5aed-4937-840c-e37635ccc48b and verified collection f7d8b19d-325c-46bd-a47b-1da0ffefb840. Both live selections completed. Neither proposed a recommendation. The application rule guide suggested checking permissions and validation failures. The permission advice path also passed a controlled validator test. Outputs are preserved in .run/workflow-e1a9a63e, outside the study.

## F. Final quality and acceptance

| Verification | Result | Evidence |
|---|---|---|
| Backend regression | PASSED | 152 pytest cases in 75.16 s, including earlier suites |
| Frontend regression | PASSED | 40 Vitest cases across six files in 8.05 s |
| Static checks | PASSED | Ruff lint and format, strict mypy on 67 source files, ESLint and TypeScript |
| Build and consistency | PASSED | npm ls, pip check and Vite production build, 2,267 modules |
| Migrations | PASSED | Fresh database and copy of default 0004 database reached 0010 twice, integrity ok, no foreign key failures |
| Browser | PASSED | Edge, 16 routes at 375 and 1440 pixels without page overflow or console errors. Theme, failure and recovery also passed at 375 and 1366. WebSocket resumed from 291 and incident timeline opened |
| Exports | PASSED | Benchmark PDF, CSV, JSON. Forensic PDF, ZIP, CSV, JSON. AI PDF and JSON. Poppler rendered the A4 pages with local font warnings |
| Audit | PARTIALLY VERIFIED | npm audit clear. pip-audit FAILED with one open Pillow finding |
| Docker | PARTIALLY VERIFIED | Compose config PASSED. Registry build FAILED. Offline runtime PASSED |

The initial frontend rerun failed because the new mock message lacked the collection ID needed by the evidence link. Correcting that fixture preserved the assertion. Full tests were rerun. Browser checks used genuine application states. The last changes to descriptive operation counts, citation cautions and source metadata were covered by the final build and regression run. The full browser walkthrough preceded those small edits.

Photos and user files never enter the report generator. The [Pillow advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) concerns ImageMath, which the text-only output path does not invoke. The audit provided no fixed pin for CVE-2026-137940. Dependency locks pin versions without hashes. Keep the finding open. The security review also covered SQLAlchemy scope filters, generic errors, export filenames, CSV formula prefixes, bounded ZIP reading, origin and request size checks, API response validation and evaluator separation. The local application has no authenticated user boundary. A local client can read other collections. Isolation applies to one retrieval at a time.

Docker could not reach PyPI from its build network. The verification-only .run/offline10/Dockerfile used the existing project image 4e5efdf8c5a7, matching the prior dependency pins, and three downloaded public pinned wheels. It installed without network access, checked dependencies and copied current code and migrations. The normal frontend Dockerfile built successfully. Both Compose services reported healthy, host bindings were 127.0.0.1 only, users 10001 and 101, status 0.10.0 phase 10 ready and /investigator HTTP 200. A PDF smoke check produced 1,733 bytes. The model service correctly reported offline in Compose. Native inference was tested separately. Ordinary clean network reconstruction remains unverified. Services were stopped without removing resources.

The original default SQLite file remained at 167,936 bytes, revision 0004. Its backup contained no application rows. The populated study used a separate backup, increased from 561,152 to 1,236,992 bytes (+675,840 across schema, evidence, custody and interactions), and passed SQLite integrity and foreign key checks. The isolated default-upgrade checks produced 471,040-byte databases. The main study holds 46 investigator messages including earlier development failures.

One sample with Ollama loaded showed 4,396/8,151 MiB GPU memory used system-wide. During checks free RAM samples included 1,759,880 and 5,642,216 KiB. These are not peaks or per-process allocations. No sustained load testing.

### Acceptance and limitations

| Area | Status | Acceptance and remaining limitation |
|---|---|---|
| 7.1 | PASSED | Frozen comparison, short-history abstention, errors, leakage controls and coverage measured. Long-window forest accuracy remains weak. |
| 8 | PASSED | Creation, pairing, rotation, fixture and live execution, cancellation, interruption, statistical tests, comparison and exports. Live effectiveness PARTIALLY VERIFIED due to two families. |
| 9 | PASSED | Capture, stability, individual and complete verification, modified and missing copies, handling, reconstruction, passive replay and exports. External authenticity UNVERIFIED. |
| 10 | PARTIALLY VERIFIED | Local integration, bounded selection, evidence validation, review-only guidance, cancellation, reporting and evaluation PASSED. Strict factual relevance and appropriate abstention FAILED on four held-out questions. Live recommendation quality UNVERIFIED. |
| Readiness | PARTIALLY VERIFIED | Local research can continue under supervision. No claim of real-world effectiveness. The dependency audit, wider independent evaluation and reliable handling of missing facts remain open. Phase 11 is unstarted and requires explicit authorization. |

### Windows commands

Use native PowerShell. The verification database is local and ignored by Git. Omit its override only when intentionally using the ordinary database, which upgrades on startup. Start Ollama only if it is not already running.

```powershell
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_NUM_PARALLEL = '1'
ollama serve
```

In a second terminal run the following.

```powershell
Set-Location "$HOME\Projects\AegisRange"
$env:DATABASE_PATH = '.run/phase10.sqlite'
.\scripts\start-dev.ps1
```

Open [the investigated collection](http://127.0.0.1:5173/investigator/b52fadfc-8236-49bc-890b-e199172b550b). For a new P1 run follow [paired startup](WORKFLOW.md#paired-native-startup). Stored results require no paired service.

Stop from a separate PowerShell terminal.

```powershell
Set-Location "$HOME\Projects\AegisRange"
.\scripts\stop-dev.ps1
```

Use Ctrl+C in the Ollama terminal only if you started that server. To repeat offline checks after shutdown run `.\scripts\test.ps1`. The protected incident exports are under .run/output/pdf. Edge captures include comparison.png, replay.png, replay-mobile.png, ai-answer.png and ai-mobile.png in .run. Keep the original study and holdout receipts intact.
