# Phase 10.1 | Reliability and engineering review

The original pilot remains in .run/phase10.sqlite. The preflight used a SQLite backup in .run/phase12-lab.sqlite. Its status was ready on 0010. Native Ollama was online after loading the existing model. AgentShield reported unconfigured. The documented paired checkout was unavailable. No changes to that product. At entry main had no commit and C had 209,736,372,224 bytes free with 6,590,040 KiB available RAM. Python 3.12.10 and Node 24.19.0. Existing test.ps1 passed. The 23-route browser inventory is in .run/before12/inventory.json with numbered screenshots.

## Failure investigation

Rebuilt the exact previous contexts from the frozen captures and original extraction function before editing. SYN-9999 was absent but a different key and unrelated lifecycle rows were supplied. A financial key was mistaken for a bank account that was never collected. R11 was outside the first 12 records because six operations plus earlier findings filled the context. All six document keys passed the old exact-match check despite a request for the last key. The broad scoring endpoint credited the final case. The strict endpoint correctly failed it. Earlier development failures included contradictory flags and mismatched references. Raw rejected text was not retained.

Scoped-2 projects by requested field, resource or rule, operation type and ordinal before budgeting. It deduplicates values, declines ambiguous singular requests, restricts claims to the selected fields and rejects competing or incomplete lists. Unsupported intents and missing data yield an empty projection. A bounded structured call still runs for every study question. No answer key is transmitted. Evidence filtering supplies strong application assistance. This is a test of the complete pipeline, not a model-only evaluation.

## Live local results

From backend run the project Python with study101.py dev or study101.py test. Every execution creates a new SQLite study and JSONL receipt. Original receipts are in .run/study101-dev-16aa89 and .run/study101-test-9f25f6. The first development harness stopped after two questions because it treated PREPARING as terminal. The incomplete run is preserved in study101-dev-ba9d2a. The rerun waits for settlement.

Eight development questions used four families. Forty new questions used 14 different families with new seeds. No identical prior holdout wording. Scenario families and synthetic keys can recur from previous research. Trials sharing a collection are dependent. Expected fields and review categories live in the evaluation script. Record identity comes from the original projected event. Ordered field equality, abstention and exact reference/value equality are checked outside the assistant. Per-question receipts preserve failures. Scoring excludes recommendations from factual correctness.

| Measure | Previous holdout | Development | Fresh holdout |
|---|---:|---:|---:|
| Live completion | 20/20 | 8/8 | 40/40 |
| Strict factual result | 16/20 | 8/8 | 40/40 |
| Valid references | 36/36 | 5/5 | 31/31 |
| Supported fields | 36/36 | 5/5 | 31/31 |
| Unsupported fields | 0/36 | 0/5 | 0/31 |
| Appropriate abstention | 2/4 | 3/3 | 12/12 |
| Foreign references | 0/36 | 0/5 | 0/31 |
| Requested recommendation matched | N/A | 1/2 | 0/4 |
| Final failures / retries | 0 / 3 | 0 / 0 | 0 / 0 |
| Median wall time, ms | 1,419 | 1,574.5 | 1,486 |

The four held-out requests for advice returned none. One development suggestion identified approval review. The application provides a bounded rationale or further-investigation notice. Subjective quality remains UNVERIFIED. A stricter combined check requiring advice as well as facts passed 36/40. The revised timing uses FastAPI TestClient with real Ollama and 100 ms polling, unlike the prior HTTP harness. No latency improvement claim. The 4B model remains dependent on a narrow English grammar and highly structured evidence. Unsupported free-form questions can over-abstain.

## Dependencies and detection

Pillow 13.0.0 comes through ReportLab 5.2.0. The [maintainer advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) names 13.1.0 as patched. [PyPI](https://pypi.org/project/pillow/) and the Windows pip index offered 13.0.0, and pip-audit reported CVE-2026-137940 with no available fix. Keep the pin under review. No ImageMath or user image input in the report path. Upgrading to unpublished builds would compromise reproducibility. The pinned numerical and API stack remains unchanged. npm audit found zero issues.

The historical 180-window behaviour forest had 40 FP and 21 FN. Policy features reduced FP to 37 while retaining 21 misses. Enforcement outcomes encode policy and are unsuitable as independent behavioural evidence. The new 96-window challenge already recorded in PHASE71.md showed 24/24 false alarms on longer benign windows. Volume and team diversity overlap ordinary work. Short-history abstention prevents extrapolation while reducing coverage. No new threshold or model was fitted and the frozen results were preserved.

A new live local P0 pilot bba309be-ecea-43e5-8cd1-b326878be1a9 used one 30-resource simulation, seed 2028 and the installed Qwen model. The five additional families were team, customer, tickets, compare and missing. The first four completed with legitimate verdicts. SCN-025 failed with an unverified resource reference. D1 made no flags. All five histories were short. The suite finished with one failed trial. Report files in .run/local12-221626 include JSON, CSV and two PDF pages inspected with Poppler. The measurement preceded the 0.12.0 version bump. No new protected or paired inference claims. Fixture-based investigator measurements are separate.
