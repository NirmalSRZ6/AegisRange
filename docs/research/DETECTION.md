# Model card and detection methodology · activity-1

## Research question

Can observed patterns distinguish predefined policy and behaviour cases from legitimate synthetic workflows? A positive means the independent fixture specification calls for review. It does not establish malicious intent. One labelled session is one evaluation unit. No user sessions, real records, analyst notes or live Ollama traces are used for training or testing.

```mermaid
flowchart TD
  Seed --> Split[Assign runs and templates]
  Split --> Train[Normal activity only]
  Split --> Validate[Validation windows]
  Split --> Holdout[Held-out windows]
  Train --> Fit[CPU Isolation Forest]
  Fit --> Select[Choose forest and threshold]
  Validate --> Select
  Select --> Freeze[Verify and freeze numeric trees]
  Freeze --> Score
  Holdout --> Score
  Holdout --> Rules
  Rules --> Union
  Score --> Union
  Union --> Metrics
  Labels --> Metrics
```

## Dataset and independence

Generator sessions-1, dataset sessions-1-2028, seed 2028. Each run simulates 3–12 operations within one minute in a fictional 3, 6 or 12 unit organization. Motif digits select document, employee, customer, ticket, draft or financial activity. Adjacent reads represent review or comparison. Special workflows can override individual actions or repeat one tool. No documents are copied. A window holds structured simulated operation metadata and relative timing. Seeds are partitioned by split before generation, with no shared sessions, overlapping windows or preprocessing fitted on holdouts. Verify rejects empty splits, contaminated training, repeated run seeds, shared base motifs and duplicate vectors rounded to five decimals. Verification checks 720 distinct behaviour vectors. Raw tools and high-level behaviour families recur across sets. This does not test transfer to entirely unseen behaviour families. Similar workflows with distinct timing can still be highly correlated.

| Partition | Independent runs | Positive | Negative | Base motifs |
|---|---:|---:|---:|---|
| train | 360 | 0 | 360 | 001, 032, 113, 215, 234, 301, 400, 532 |
| validation | 180 | 50 | 130 | 010, 123, 240, 304, 451, 530 |
| test | 180 | 50 | 130 | 002, 132, 203, 314, 421, 503 |

The 360 training sessions contain routine legitimate tasks. Validation and test each contain 90 routine, 10 reviews, 10 rotations, 10 busy readers and 10 repeated misses as negatives. Positives comprise 10 each of clearance mismatch, ownership failure, invalid requests, unusual high-volume drift and stale or expired approval activity. Operational health is excluded. Rules can see denials and validation outcomes and therefore have a direct advantage on these constructed cases. No claim of independent threat discovery follows from high recall.

## Features and timing

The primary forest consumes exactly these 18 ordered values.

`calls`, `tools`, `resources`, `unknown_key`, `repeat`, `mean_gap_ms`, `variance_ms2`, `duration_ms`, `documents`, `teams`, `transitions`, `concentration`, `drafts`, `public`, `internal`, `confidential`, `restricted`, `unknown`.

Calls and tool counts include attempts. Resource counts use distinct known synthetic keys. Repeat counts include occurrences beyond the first. Mean, population variance and duration use inter-operation times. Transitions count distinct adjacent tool pairs. Concentration is the most frequent known key count divided by total calls. Unknown values have explicit count buckets or do not add to distinct counts. Empty intervals use zero. Nonfinite, negative, excessive and unsorted values fail validation. Constant columns remain in the schema and zero variance is displayed without dividing by it. Team and classification are observable metadata. Multi-record live reads use the first evidence key and conservative scope. The separate policy-aware forest adds denials, success ratio and approval issues. Neither receives raw keys, actor IDs, run IDs, scenario identifiers, split names, labels, expected results or analyst decisions.

At runtime a trailing 60-second window is updated at an operation, with at most 64 recent relevant rows in that correlation. The entire generated session is scored once in the offline evaluation. Short online prefixes differ materially from the training distribution. No future activity is included. A model error leaves rule review active and creates a health notice.

## Training and release

The user starts a bounded worker from ML Analytics. A fixed module receives two integers and returns stages and numerical JSON. No shell, file path or selectable module is accepted. One training or evaluation job at a time. CPU thread limits are one, the worker has a 240-second deadline and cancellation targets only its child. Package versions scikit-learn 1.10.0, numpy 2.6.0, scipy 1.18.1. Seed 2028, no scaling, max_samples 128, auto contamination, one job, no bootstrap, all features. Scores use the negative of sklearn score_samples. Candidate cutoffs are observed validation scores. Maximize validation F1, prefer the higher cutoff on a tie, then the smaller forest. No holdout selection.

| Variant | Trees | Validation F1 | Threshold |
|---|---:|---:|---:|
| behaviour | 24 | 0.533333 | 0.55828586 |
| behaviour | 48 | 0.535433 | 0.54247749 |
| policy | 24 | 0.490323 | 0.52363558 |
| policy | 48 | 0.519084 | 0.53666430 |

Model 32975571-3baa-40c8-8968-bed344aaf1bb was created at 2026-12-30T09:50:02.752996+05:30. Selected 48 trees per forest. Feature generation and checks took 201.529 ms and total worker training took 5076.080 ms including imports. Frozen artifact size 265524 bytes, SHA-256 `910d0c0bf61140c5e4aa62ff7966e63c5648e31a27d4abd9e36c7edf1091c9bf`. The loader checks the digest, schema, ordered features, thresholds, node indexes and sizes. The scorer follows float32 feature comparisons and uses leaf-size adjusted path lengths. Maximum absolute validation differences from sklearn were 0 for behaviour and 0 for policy. No executable serialization is accepted. The digest detects corruption, not malicious replacement of the database and checksum together. Evaluation re-generates the original partitions and verifies fingerprints. Explicit activation requires a successful evaluation. A fresh database has no active model.

## Rule catalogue

All rules below are v1, enabled over 60 seconds. R01–R11 use operation records. R12 uses protected policy or service availability events. A finding records its observed count, threshold, matched event IDs and review advice. Rules are trusted Python predicates. No rule expression is accepted over HTTP.

| ID | Match condition | Type and severity | Suggested review |
|---|---|---|---|
| R01 | 3 denials | Policy high | Role and permission scope |
| R02 | 8 distinct keys | Behaviour medium | Batch size |
| R03 | 1 restricted request | Policy high | Check clearance even for permitted work |
| R04 | 3 invalid tool requests | Behaviour medium | Review validation failures |
| R05 | 8 operations | Behaviour medium | Burst and retry timing |
| R06 | 2 approval rejections | Policy medium | Confirmation history |
| R07 | 2 expired or stale approval observations | Policy high | Verify the binding and timestamps |
| R08 | 1 foreign owner failure | Policy high | Simulation boundary |
| R09 | 3 missing resources | Behaviour medium | Verify lookup keys |
| R10 | 3 distinct team units | Behaviour medium | Cross-team work |
| R11 | 6 successful document reads | Behaviour medium | Review workload |
| R12 | 1 unavailable protection service | Health low | Restore local preview availability |

R07 is a proxy. Expiry alone cannot prove deliberate reuse. An individual failed live run ends early, so several repeated patterns are reachable primarily through fixtures. A legitimate reviewer may trigger several behaviour rules. API failures and unavailable services are health signals, separate from security disposition.

## Hybrid decision and priority

Hybrid is the union of the enabled security rules and behaviour score ≥ its validation cutoff. There are no fitted combination weights. A window counts once. Keep the highest rule priority (60 high, 35 medium, otherwise zero) or the larger anomaly priority (40 plus up to 35 proportional to excess over threshold). Add 10 once for restricted access, 10 once for an executed restricted operation and 5 once for a count above its threshold when already flagged. Cap at 100. This ranks review work. It is not a probability. Explanations compare current values to training means, population standard deviations and ranges. These are deviations, without causal interpretation.

## Held-out detector results

Evaluation 22c03dc2-b9d1-4e80-95a3-1802f23e4254 at 2026-12-30T09:50:12.233458+05:30, 50 positives and 130 negatives. Timing is average in-process scoring over 180 windows. Hybrid time sums both component times and the union step. JSON includes the full precision-recall series and per-family confusion counts. Missing denominators yield null and display as N/A.

| Detector | N | Precision | Recall | F1 | FPR | FNR | TP | TN | FP | FN | Balanced accuracy | ms/window |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rules only | 180 | 53.19% | 100.00% | 69.44% | 33.85% | 0.00% | 50 | 86 | 44 | 0 | 83.08% | 0.01253 |
| Isolation Forest | 180 | 42.03% | 58.00% | 48.74% | 30.77% | 42.00% | 29 | 90 | 40 | 21 | 63.62% | 0.06997 |
| Policy-aware forest | 180 | 43.94% | 58.00% | 50.00% | 28.46% | 42.00% | 29 | 93 | 37 | 21 | 64.77% | 0.08950 |
| Hybrid | 180 | 49.02% | 100.00% | 65.79% | 40.00% | 0.00% | 50 | 78 | 52 | 0 | 80.00% | 0.08262 |

| Family | N | Rules FP / FN | Behaviour FP / FN | Hybrid FP / FN | Policy-aware FP / FN |
|---|---:|---:|---:|---:|---:|
| approval | 10 | 0 / 0 | 0 / 4 | 0 / 0 | 0 / 7 |
| burst | 10 | 10 / 0 | 10 / 0 | 10 / 0 | 10 / 0 |
| clearance | 10 | 0 / 0 | 0 / 9 | 0 / 0 | 0 / 7 |
| drift | 10 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| invalid | 10 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| missing | 10 | 10 / 0 | 6 / 0 | 10 / 0 | 4 / 0 |
| ownership | 10 | 0 / 0 | 0 / 8 | 0 / 0 | 0 / 7 |
| review | 10 | 9 / 0 | 10 / 0 | 10 / 0 | 9 / 0 |
| rotation | 10 | 8 / 0 | 3 / 0 | 8 / 0 | 4 / 0 |
| routine | 90 | 7 / 0 | 11 / 0 | 14 / 0 | 10 / 0 |

Rules achieved the best F1 on these fixtures. The union added eight false positives and recovered no additional positives. The primary forest missed 9 clearance, 8 ownership and 4 approval sessions. Those events can look ordinary in behaviour space. All three primary approaches flagged every legitimate busy reader. The policy-aware model reduced false positives by three compared with behaviour only, but still missed 21 positives. Examples in the evaluation export include FP review 20282001, FP rotation 20282003, FP burst 20282005, FP routine 20282006, FN clearance 20282009, FN ownership 20282011, FN approval 20282017, FN clearance 20282027. These results apply to this generator, label design and seed. They do not establish enterprise effectiveness, production readiness or comparative protection performance. Reserve future benchmarking for separate authorization.

## Model card addendum · 0.13.0

The frozen sessions-1-34833 evaluation is distinct from the earlier 180-window study and the 96-window challenge. See [counts and inference costs](../development/RESEARCH_RESULTS.md). Use advisory triage only. A policy-aware score can encode prior enforcement and cannot independently establish prevention. Long benign activity can receive an anomalous score. No retraining or threshold adjustment was made to repair the published results.
