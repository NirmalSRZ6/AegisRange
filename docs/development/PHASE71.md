# Phase 7.1 · Reliability review

## Inventory before changes

Rechecked the active Windows project on main, 137 untracked files, no commit. C had 211,239,272,448 bytes free and Windows reported 5,669,036 KiB available. Default database 0004, verified study 0007. Baseline 138 Python and 35 frontend tests, Ruff, mypy, dependency consistency and production build passed. Existing SQLite trials, SOC lifecycle, event replay, 25-case registry and frozen evaluation were present. The installed qwen3-vl:4b-instruct and local AgentShield preview needed startup. In the isolated harness Standard Agent read and draft previews allowed, operations and vault blocked, administrator vault requested approval. This supports catalog permission checks only. No live information protection or delegated approval. Prior protected denial took 76.9 s. One legitimate cold request timed out and a preloaded retry was a detector false positive.

## Frozen comparison

Run `python -m app.review ..\.run\pair-73758119\aegis.sqlite` from backend in the project environment. A read-only connection verified model 32975571-3baa-40c8-8968-bed344aaf1bb, checksum 910d0c0bf61140c5e4aa62ff7966e63c5648e31a27d4abd9e36c7edf1091c9bf. All archived per-method confusion counts, rates, examples and family results reproduced excluding timing. Training, validation, feature order activity-1, 48 trees and threshold 0.5424774942644863 remain frozen. See [source study](../research/DETECTION.md). Validation F1 at cutoff minus .02, unchanged and plus .02 was 0.4774, 0.5354, 0.5091. No test tuning.

The original scored every nonempty prefix despite a three-operation training minimum. Timing and team counts could be zero with missing evidence. History-2 records availability, requires at least three operations in a trailing 60 seconds and distinguishes NO_ACTIVITY, INSUFFICIENT_HISTORY, UNAVAILABLE and SCORED. A positive rule still flags an incomplete window. Without a positive rule, an abstaining forest leaves hybrid undecided. Health-only notices are outside threat classification. Events from another correlation and later timestamps cannot add history. The former cursor cap could be consumed by unrelated policy rows within a run. The operation query now budgets for operation evidence. Historical data are preserved. EVENT_RETENTION bounds recent unfiltered browsing instead of deleting old records.

## Results

One terminal window per synthetic session. The fresh challenge uses eight new ordered task protocols absent from every original split. The challenge has 12 realizations per protocol. Some feature vectors repeat, especially for single actions. Treat this as a clustered stress test, not 96 independent behaviours. Run IDs, labels and expected outcomes are absent from features. A score is compared to the same label before and after. Metrics condition on a decision. Coverage and abstention use the full population. No service exclusions.

| Population | Method | Scored / total | Positive among scored | Precision | Recall | F1 | FPR | FNR | Coverage | Abstained |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| historic | original | 180/180 | 50 | 42.03% | 58.00% | 48.74% | 30.77% | 42.00% | 100.00% | 0.00% |
| historic | corrected | 180/180 | 50 | 42.03% | 58.00% | 48.74% | 30.77% | 42.00% | 100.00% | 0.00% |
| historic | rules | 180/180 | 50 | 53.19% | 100.00% | 69.44% | 33.85% | 0.00% | 100.00% | 0.00% |
| historic | hybrid | 180/180 | 50 | 49.02% | 100.00% | 65.79% | 40.00% | 0.00% | 100.00% | 0.00% |
| short | original | 48/48 | 24 | 50.00% | 100.00% | 66.67% | 100.00% | 0.00% | 100.00% | 0.00% |
| short | corrected | 0/48 | 0 | N/A | N/A | N/A | N/A | N/A | 0.00% | 100.00% |
| short | rules | 48/48 | 24 | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% | 100.00% | 0.00% |
| short | hybrid | 24/48 | 24 | 100.00% | 100.00% | 100.00% | N/A | 0.00% | 50.00% | 50.00% |
| long | original | 48/48 | 24 | 17.24% | 20.83% | 18.87% | 100.00% | 79.17% | 100.00% | 0.00% |
| long | corrected | 48/48 | 24 | 17.24% | 20.83% | 18.87% | 100.00% | 79.17% | 100.00% | 0.00% |
| long | rules | 48/48 | 24 | 50.00% | 50.00% | 50.00% | 50.00% | 50.00% | 100.00% | 0.00% |
| long | hybrid | 48/48 | 24 | 40.00% | 66.67% | 50.00% | 100.00% | 33.33% | 100.00% | 0.00% |
| challenge | original | 96/96 | 48 | 37.66% | 60.42% | 46.40% | 100.00% | 39.58% | 100.00% | 0.00% |
| challenge | corrected | 48/96 | 24 | 17.24% | 20.83% | 18.87% | 100.00% | 79.17% | 50.00% | 50.00% |
| challenge | rules | 96/96 | 48 | 75.00% | 75.00% | 75.00% | 25.00% | 25.00% | 100.00% | 0.00% |
| challenge | hybrid | 72/96 | 48 | 62.50% | 83.33% | 71.43% | 100.00% | 16.67% | 75.00% | 25.00% |

Original numerical scoring mean ms per window historic 0.43985, short 0.28321, long 0.38549, challenge 0.39655. Corrected inference uses the same scorer for eligible windows and skips all short ones. The archived population contains no short sessions. Same results on eligible windows. Corrected challenge F1 falls because short positives are removed from the scored denominator. No improvement in long-window accuracy.

## Error review

On the old test, rules raised 44 false positives. R10 alone contributed 15, R11 alone 7, R09 alone 10, R05 with R11 6 and all three volume/team/document rules 6. Multiple hits are a single classification. Different alert sources can share evidence inside an incident. No cross-trial merge was observed in the regression suite. Behaviour-only misses include 9 clearance, 8 ownership and 4 approval sessions. Policy-aware features expose enforcement outcomes and are evaluated separately. Short training history, scripted task variety, synthetic timing and the 50/180 positive prevalence limit transfer. Every long legitimate challenge workflow also exceeded the forest cutoff. Avoid interpreting priority as a calibrated probability.
