# Reproducing the recorded studies

Begin with [clean setup](../development/CLEAN_INSTALLATION.md) and a new, private checkout. Record the revision, package versions, configuration, seeds, time and any missing services. Separate fixtures from actual local inference.

## Detector evaluation

1. Start the local app. In ML Analytics generate the sessions-1 dataset with seed **34833**. Check for 720 independent run IDs and distinct five-decimal vectors. Confirm disjoint base motifs. The [model card](DETECTION.md) also describes an earlier seed 2028 experiment.
2. Train with a 24-tree budget. Fit only on the 360 normal training observations. The search compares half and full budgets on 180 validation windows, using F1 for selection. For each forest the highest validation threshold wins an F1 tie. If both sizes tie, the smaller forest wins. Each tree samples 128 observations. Freeze the chosen model and threshold before evaluating the remaining 180 windows.
3. Export the evaluation. Check that TP + FN = 50 and TN + FP = 130 for each full-coverage row. Record abstentions separately. Compare [the original counts](../development/RESEARCH_RESULTS.md#detection). Keep behaviour-only and policy-aware results distinct. The hybrid combines rule and anomaly findings.
4. Report recall as TP / (TP + FN), false-positive rate as FP / (FP + TN), and precision as TP / (TP + FP). Mark undefined ratios explicitly. Keep the [distribution challenge](../development/PHASE71.md) separate. Re-evaluating the same windows adds no independent evidence.

## Prevention and investigation

Follow the [paired pilot](../development/PHASE8.md) with matching synthetic configurations only when both native services are available. Separate paired trials from fixtures. Count missing operations, unavailable previews and legitimate completions explicitly.

For the revised review study, use the [local model](../development/WORKFLOW.md#native-ollama) and a disposable checkout. In the backend directory run `.\.venv\Scripts\python prepare13.py`. Use the generated case directory name as the first argument to `.\.venv\Scripts\python study13.py` and `dev` or `test` as the second. Keep the 20 test scenarios out of prompt tuning. Score all 24 submissions including rejected answers. Verify the collection before inspection. Repeating this disclosed rubric cannot produce a new blind study.

The [40 factual questions](../development/PHASE10_1.md) relied on historical local captures. These are excluded from Git. Their exact state cannot be reconstructed from a clone. The [viewer](../development/PUBLIC_DEMO.md) includes a bounded projection for replay only. Model timing and output can vary between runs.
