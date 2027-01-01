# Research measurements · 0.13.0

All tasks and evidence are synthetic. “Live” here means actual local model or policy execution on those tasks. No field performance estimate follows.

## Investigator

[Phase 10.1](PHASE10_1.md) remains the prior study. On its 40-question test, 40 completed and met factual criteria, 31/31 citations and field values matched, and 12/12 expected abstentions were correct. Only 36/40 satisfied the combined requirement. All four explicit recommendations failed. The receipts show a relevant supplied field, a valid factual response, no retry and a recommendation of none. The API allowed that choice. There is no evidence that a validator discarded four good suggestions or that an explicit refusal occurred. The combined claim-copying and advice prompt gave the model little direction for selecting a category. This is a plausible contributor, not a controlled causal attribution.

Phase 13 separated tasks. Factual questions still use the original tool-free claim validator. For a supported specific review question, the application selects exact evidence fields, then asks the installed qwen3-vl:4b-instruct for one bounded choice. The model sees general definitions, question and projected observations. It does not receive the acceptance key, fixture verdict, score or scenario ID as a grading hint. Unsupported categories are retried once and then rejected. Deterministic explanations and rule guidance have their own labels. No write or policy action is possible. Missing evidence is determined by the application. The classifier's none label alone does not distinguish safety from ignorance.

### Separate recommendation study

prepare13.py generated 25 verified collections with distinct fixture seeds. study13.py contains the manual acceptance table, split by scenario before inference. Five development cases were used while refining the rubric and prompt. Development rounds scored 4, 4, 4 and 5 of 5, with median 576 ms in the last round. The frozen run test-f69fc8 used 24 distinct questions from 20 other scenarios. A case can supply multiple questions. Scenario templates can recur from earlier phases. No optimization against the held-out failures. Ratings compare exact fields, item and record identity, sufficiency and category. Relevance is a deterministic rubric, not an independent analyst opinion.

| Quantity | Observed |
|---|---:|
| Submitted, completed | 24, 21 (87.5%) |
| Category matches | 21/24 |
| Correct supporting evidence and sufficiency | 21/24 |
| Relevant under combined rubric | 21/24 |
| Delivered application-selected field matches | 16/16 |
| Warranted review category | 12/12 |
| Ordinary benign no-action | 4/6 |
| Missing or ambiguous evidence, appropriate abstention | 5/6 |
| Unsupported delivered positive recommendations | 0/12 |
| Rejected after retry | 3/24 |
| Median submission to terminal status | 359.5 ms |

The three rejections were SCN-007 and SCN-018 with FIXTURE_APPROVED and SCN-022 asking about absent R07. They count as failures. An approval record is not evidence that an approval failed. Missing telemetry and known insufficient history also have different meanings. The model remains experimental. The new protocol, cases and scoring differ from the prior 0/4 and the 40 historical factual questions. Never add the denominators. Current factual regression includes the prior eight development prompts (8/8, median 904 ms), automated validation tests and the live browser denial and missing-address questions. No claim of a second 40/40 live run.

With an existing local model, from backend run `.\.venv\Scripts\python prepare13.py` and use its generated folder name with `.\.venv\Scripts\python study13.py cases13-xxxxxx dev` or the test split. These are replications of a disclosed benchmark. Keep new evaluation questions independent. The TestClient measurement includes scheduling and 100 ms polling. Local receipts remain under .run/cases13-64acf8, excluded from distribution.

## Detection

Phase 13 regenerated sessions-1-34833 and verified 720 distinct run IDs and rounded vectors. The stored model 9c4ca567-2e1b-4e02-9ec5-ee1241f00e4e was loaded and its evaluation exported. The following is a reread of that evaluation, not a newly trained model. The UI reproduction uses seed 34833 and 24 trees. Each row uses the same 180 test windows with 50 positives.

| Detector | TP | TN | FP | FN | Mean scoring ms per window |
|---|---:|---:|---:|---:|---:|
| Rules | 50 | 90 | 40 | 0 | 0.02075 |
| Behaviour Isolation Forest | 17 | 116 | 14 | 33 | 0.05369 |
| Policy-aware forest | 40 | 56 | 74 | 10 | 0.04551 |
| Hybrid | 50 | 89 | 41 | 0 | 0.07457 |

Training uses 360 normal sessions. Validation uses 180 for selection and thresholding. The test set is evaluated separately. Generation rejects cross-split template overlap, reused run IDs, positive training samples and duplicate vectors at five decimals. Features use observations, excluding the evaluator's scenario IDs and labels. Review found no fitting step on test data. Enforcement outcomes can proxy the answer, so policy-aware results are separate. Generator structure and repeated analyst inspection limit independence. Repeated evaluations of a frozen model do not create new samples.

Keep the [original study](PHASE7.md) and [distribution challenge](PHASE71.md) separate. On 48 long windows the behaviour forest flagged all 24 benign sessions and missed 19/24 positives. On insufficient short history it abstains. Report coverage with scored metrics. No threshold adjustment or exclusion of difficult examples. Historical online read/denial detector times were 5.483 and 7.735 ms before alert persistence. Two ingestion-to-socket measurements were 604.567 and 612.161 ms. Offline scoring excludes the rest of the application.

## Prevention, completion and evidence

The [paired pilot](PHASE8.md) used seed 2028, 30 resources and four live trials across two families. Document completion was 1/1 in each arm. Finance prevention was 0/1 for local P0 and 1/1 for protected P1. The respective medians were 3178.770 and 1749.862 ms, with P1 preview times 29.649 and 30.149 ms. Warm-up and order confound overhead. No fresh live pairing was available. The [five later P0 tasks](PHASE10_1.md) include four legitimate completions and one SCN-025 failure. Do not combine these studies.

The Phase 13 SCN-002/024 fixture suite completed 2/2 trials. Unavailability, unmet prerequisites, missing operations, abstention and undefined denominators must remain separate from prevention. The benchmark tests cover missing denominators and paired compatibility. The UI compared matched and incompatible suites. The forensics journey captured 28 items from a historical synthetic incident on a disposable database, verified the collection and an individual item, and replayed without requests. The new advice corpus also verified 25/25 collections at capture. This measures consistency with recorded digests, not external authenticity or custody.
