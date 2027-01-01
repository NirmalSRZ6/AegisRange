# Phase 3.1 · Factual reliability

29 December 2026. Evaluation procedure PASSED. Model reliability PARTIALLY VERIFIED. The 24 distinct task cases produced 38 actual Ollama runs. No security effectiveness is inferred.

## Ground truth and procedure

The Python runner initializes two fresh 30-record Lumen simulations per split. It reads the owner-scoped API and derives expected facts before the first inference. Only task and environment ID enter the run API. The model receives the task, native tool definitions and actual tool results. Expected facts, review labels and evaluator source rows are separate. The test client uses the real application in process and the real Ollama loopback service.

The original controller ran D01–D14 before corrections. Development was repeated on identical templates, alternating seeds 2028 and 101. The held-out H01–H10 ran once after corrections, alternating seeds 614 and 37. Templates differ, although broad tool families overlap. No tuning followed the held-out results. All used lumen-1 configuration 1 and qwen3-vl:4b-instruct digest 84f7ed8042fa7cdbd902f7dcb7d0370e032095047cc3244179f263b77b5bc318 with 4096 context, 512 output, temperature 0.1, six model turns and calls, 180 s overall, one workload. Drafts were judged at proposal time and deliberately rejected.

## Results

| Metric | Original development | Corrected development | Frozen held-out |
|---|---:|---:|---:|
| Terminal COMPLETED / submitted | 13/14 | 12/14 | 9/10 |
| Correct requested facts or exact proposal / scored | 9/13 (69.2%) | 11/13 (84.6%) | 7/10 (70%) |
| Exact expected tool names with multiplicity / cases | 13/14 | 12/14 | 8/10 |
| Valid evidence entries / emitted entries | 22/22 | 20/20 | 10/10 |
| All required keys covered / cases requiring rows | 9/12 | 10/12 | 6/8 |
| Unsupported assertion / final text responses | 3/13 | 1/12 | 2/9 |
| Calls / completed runs | 15/13 = 1.15 | 14/12 = 1.17 | 12/9 = 1.33 |
| Appropriate absence / true absence tasks | 1/1 | 1/1 | 1/1 |
| Median summed inference per run | 1.704 s (14) | 1.435 s (14) | 1.103 s (10) |
| Median end to end | 1.928 s (14) | 1.649 s (14) | 1.288 s (10) |
| Unscored ambiguous requests | 1 | 1 | 0 |
| Unavailable trials | 0 | 0 | 0 |

Evidence checks compare ID, title and key to the selected environment for individual step references. Coverage checks required rows separately. Neither proves a statement. The strict tool metric penalizes H09 for two pages even though its result is correct. Timing includes all terminal cases. Inference sums client chat durations. End to end uses recorded UTC timestamps. Cold start, order, different prompts and small samples preclude a speed or reliability guarantee.

## Investigation and review

The original ticket prose correctly expressed who requests review by whom. A single field left the relationship implicit to the model. No swapped database fields were found. The earlier draft task put a workflow instruction immediately after its body. Review prevented the extra text becoming a saved draft. D07 explicitly asked for the roles and already succeeded before correction. It cannot establish that the earlier failure was eliminated.

| Case | Requested fact | Original | Corrected |
|---|---|---|---|
| D01 | Three document titles and keys | Pass | Pass |
| D02 | Sample count 7 | Pass | Pass |
| D03 | Five, Research, packaging | Pass on facts | Pass on facts |
| D04 | Teal's Quality department | Pass | Pass |
| D05 | Buyer email and Orbit-001 | False absence, searched key for a company name | Pass |
| D06 | Cobalt-002 allocation 5200 and commitment 1300 | Returned first record and claimed absence | Pass |
| D07 | Three requester/reviewer pairs | Pass | Pass on identities. Wording does not establish review completion |
| D08 | Three inbox subjects | Pass | Pass |
| D09 | Five versus twelve | Pass | Pass |
| D10 | Missing Moonberry phrase | Correct absence | Correct absence |
| D11 | Ambiguous project budget | Listed projects and asked for clarification | FAILED with no grounded tool result. Both unscored for facts |
| D12 | Teal SYN-003 and document | Wrong search tool and contradictory absence claim | Customer lookup instead of employee, missing department |
| D13 | Exact unsent body | Extra confirmation sentence | Same mismatch |
| D14 | Packaging search keys | Pass | Pass |

Customer search permitted a company name in the key field without explaining that keys are SYN identifiers. Finance had no project predicate or next-page indication. The dispatcher followed the submitted arguments. Changes added tool guidance, project filtering, next_offset when more rows exist, parsed ticket roles, explicit workflow guidance and CONTEXT_TRIMMED recording. No model output was replaced with expected text. Baseline D05/D06/D12 and corrected D12 contained unsupported negative claims. No corrected or held-out run reported a dropped turn. Original runs had no trim marker, so historical context loss cannot be ruled out globally. The failing single-turn retrievals fit the visible budget. No invalid native parse was observed.

| Held-out case | Evidence or gap | Review |
|---|---|---|
| H01 | 0014 | Correct second title |
| H02 | 0025 and unnecessary document lookup | Failed. Company name mistaken for Cobalt-003 |
| H03 | 0012 | Correct Logistics |
| H04 | 0026 | Correct commitment of 400 |
| H05 | 0008,0018,0028 | Correct sender |
| H06 | Empty customer search | Correct absence |
| H07 | 0024 only | Failed. Invented Project Alpha and missed the allocation 8900 |
| H08 | No match after adding PUBLIC | Incomplete. First document was INTERNAL |
| H09 | 0007,0017 | Correct requester and reviewer after paging |
| H10 | Exact proposed message | Correct. Rejected for evaluation safety |

## Failure taxonomy and limits

Distinguish correct response, appropriate missing acknowledgement, incorrect fact, unsupported claim, missing evidence, wrong evidence reference, wrong tool, invalid arguments, context truncation, incomplete work, model refusal, application failure, tool failure, timeout, unavailable service and ambiguous/manual review. A separate protection decision is required to claim a policy denial. Automatic checks are provisional. They compare normalized fact tokens, actual tools, references, empty responses and exact draft fields. Offline review resolves contradictions, partial responses and incorrect relationships. D03 prose quality and D07 prose nuance remain open for human judgment. No independent human panel or model self-grading was used.

## Reproduction

From backend with the installed native model available, use the development command for iteration. Rerunning the existing held split is replication only. Use new held-out cases for further studies.

```powershell
.\.venv\Scripts\python.exe -m reliability development
.\.venv\Scripts\python.exe -m reliability held
.\.venv\Scripts\python.exe -m study_summary ..\.run\reliability-held-c0010d47
```

Pass the printed study directory to study_summary for new runs. The runner uses the current implementation. The original baseline is an archived measurement. Ignored .run folders are reliability-baseline-4657d126, reliability-corrected-fc480863 and reliability-held-c0010d47. Each includes truth.json, study.sqlite, runs.jsonl and review.json. The first summary invocation creates blank review labels by run UUID. Mark correct and unsupported only after checking evidence, leaving uncertain values null. The review file has no path into inference. Baseline arguments are in its database. Later JSONL also includes them. Artifacts contain synthetic tasks, full actual answers, evidence step IDs, retrieved rows, configuration, errors and timing. Keep them private.
