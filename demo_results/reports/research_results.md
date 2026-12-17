# Network intrusion detection — measured results

> **SYNTHETIC DEMO — NOT CIC BENCHMARK RESULTS.** These measurements validate the implementation on generated data. Do not use them as evidence of real network intrusion detection effectiveness.

The output codes `2017` and `2018` represent synthetic domains A and B in this run; no CIC traffic was evaluated.

## Evaluation configuration

- Scenario: `external`; selected feature count: 12; decision rule: `fixed`.
- Seeds included: 42, 43, 44.
- Source capture files are separated into training, validation, and internal test groups. The external test uses the other domain after removing feature-vector overlap with the source domain.
- Feature selection, imputation, and scaling are fitted using source training data. The `source_fpr_1pct` rule selects its threshold on source validation data; it does not guarantee a 1% false positive rate on the external test.

## Model comparison

Values are the mean ± sample standard deviation across seeds. With one seed, standard deviation is unavailable. These are descriptive repeated-run statistics, not confidence intervals or independent replicated traffic samples.

| Train → test | Model | Seeds | Accuracy (%) | F1 (%) | FPR (%) | p95 latency (ms) | Model size (KiB) |
|---|---|---:|---:|---:|---:|---:|---:|
| synthetic A → synthetic B | HistGradientBoosting | 3 | 81.792 ± 0.025 | 45.095 ± 0.240 | 2.111 ± 0.054 | 4.048 ± 1.859 | 197.819 ± 0.001 |
| synthetic A → synthetic B | Logistic Regression | 3 | 81.117 ± 0.085 | 48.721 ± 0.687 | 4.969 ± 0.231 | 1.143 ± 0.331 | 2.072 ± 0.000 |
| synthetic A → synthetic B | Random Forest | 3 | 82.078 ± 0.106 | 47.610 ± 0.640 | 2.613 ± 0.088 | 22.854 ± 2.326 | 1780.844 ± 15.523 |
| synthetic B → synthetic A | HistGradientBoosting | 3 | 93.628 ± 0.173 | 88.746 ± 0.266 | 7.778 ± 0.249 | 6.193 ± 0.643 | 197.819 ± 0.001 |
| synthetic B → synthetic A | Logistic Regression | 3 | 86.314 ± 0.317 | 78.833 ± 0.379 | 18.110 ± 0.445 | 2.006 ± 0.112 | 2.072 ± 0.000 |
| synthetic B → synthetic A | Random Forest | 3 | 90.694 ± 0.128 | 84.505 ± 0.165 | 12.067 ± 0.211 | 18.029 ± 6.835 | 3713.971 ± 58.938 |

## Interpretation limits

Accuracy must be read alongside F1, recall, and false positive rate because benign and malicious flow counts may be unequal. The CSV comparison also includes precision, recall, average precision, ROC AUC, and fit time when those measurements are present.

Latency measures only local model-pipeline inference, including its imputer and scaler. It excludes packet capture, feature extraction, file I/O, dashboard rendering, and network overhead. Model size is serialized artifact size, not runtime RAM. If latency was skipped, it is reported as not measured.

Confusion matrices are exported separately for every selected direction and seed. Counts are never summed across seeds because repeated runs can evaluate the same flows. Matrix percentages are normalized within the actual class.

Review original dataset versions, feature units, attack-label distributions, sampling sensitivity, and capture-group composition before making a research claim. Cross-dataset results estimate transfer under these recorded conditions; they do not establish live-deployment performance or coverage of unseen attack types.

## Generated artifacts

- `comparison.csv`: numeric descriptive results and evaluation sample-size ranges.
- `model_comparison.png` and `.pdf`: comparison figures with seed variability.
- `confusion_<source>_to_<target>_seed_<seed>.png` and `.pdf`: separate measured confusion matrices.
- Parent `metrics.csv` and `metadata.json`: individual evaluations, environment, file provenance, and split audit.
