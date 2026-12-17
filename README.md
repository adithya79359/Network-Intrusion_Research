# AI Network Intrusion Detection

A Python/Streamlit application that classifies offline network-flow CSVs as benign or malicious. It compares Random Forest, HistGradientBoosting and Logistic Regression, evaluates both cross-year directions, and exports research figures and tables.

**Included results use synthetic data. They are measured implementation checks, not genuine CIC benchmark results.** The illustrative 98.5% from the design brief is never substituted for an experimental result.

## Start the demo

Windows PowerShell, from this folder (Python 3.13 recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe experiment.py --demo --seeds 42 --out demo_results
.\.venv\Scripts\python.exe reporting.py --results demo_results
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1
```

Open **http://localhost:8501**. Alternatively run `powershell -ExecutionPolicy Bypass -File .\run_demo.ps1`; it installs dependencies, trains missing demo models, generates reports and starts Streamlit. A fresh checkout needs training because model files are excluded from Git. On macOS/Linux use `.venv/bin/python`.

## Dashboard

- **Traffic overview:** total flows, predicted normal/malicious counts, accuracy, three-model comparison, confusion matrix, flow table, alert filters and CSV export.
- **Analyze a CSV:** upload original CICFlowMeter headers or canonical feature names. Labels are optional; accuracy is shown only when labels exist. Use `examples/synthetic_flows.csv` to try the workflow.
- **Research & exports:** metrics, metadata, tables and generated charts.
- Select training domain, internal/cross-dataset test, seed, feature count and threshold rule. Each card represents one evaluation. Capped flow previews are labeled; cards use every evaluated flow.

Uploads allow 50 MB / 100,000 rows. Missing numeric cells use training medians; entirely invalid rows and unknown labels are rejected. Attack scores are not calibrated probabilities. Live packet capture and attack-family classification are outside this application's scope.

## Genuine benchmark data

Follow [dataset instructions](docs/DATASETS.md). CIC2017 currently requires registration at its official portal. Keep original capture files separate.

```powershell
python scripts/download_data.py --dataset 2017 --archive2017 "C:\Downloads\MachineLearningCSV.zip" --dest data
python scripts/download_data.py --dataset 2018 --list
python scripts/download_data.py --dataset 2018 --dest data
python experiment.py --data2017 data/2017 --data2018 data/2018 --cap 30000 --seeds 42 43 44 --out real_results
python reporting.py --results real_results
```

Use the virtual environment's Python. The dashboard finds result folders immediately inside the project. Reload and select **Real Results**. Use a separate output folder for each configuration.

## Experiment design

Twelve common numeric features are used. IP addresses, ports, timestamps and flow IDs are excluded as predictors. The loader recognizes original/abbreviated headers, removes repeated headers and invalid rows, samples uniformly per file, removes conflicting labels and duplicate feature rows, and records SHA-256 hashes and cleaning counts.

Whole capture files are separated into training, validation and internal-test partitions with both classes in each. Feature ranking, imputation, scaling and fitting use training data only. Six-feature and twelve-feature settings are compared. External testing removes feature duplicates shared with any source split. File separation does not establish independence between related captures from the same day/environment.

Each model uses a fixed 0.5 threshold and a threshold chosen on source validation data to target at most 1% false positives. This constraint does not guarantee 1% FPR on test data. Target labels never select features or thresholds.

Metrics include accuracy, precision, recall, F1, FPR, AP, ROC AUC, confusion counts, fitting time, p50/p95 single-flow inference latency, batch throughput and serialized size. Timing excludes capture, feature extraction, I/O and UI overhead. Disk size is not runtime RAM.

The 30,000-row default cap applies per CSV, not per class. Rare attacks can disappear. Review class counts, versions, units, split composition and cap sensitivity before publishing. Repeated-seed means/sample SD are descriptive, not confidence intervals or independent replicated traffic samples.

```powershell
# Quick functional check without latency measurements.
python experiment.py --demo --demo-rows-per-group 100 --models LR --feature-counts 12 --seeds 42 --skip-latency --out smoke_results
# Reports for the validation-selected threshold.
python reporting.py --results real_results --operating-point source_fpr_1pct --out real_results/reports_fpr
```

`--prediction-limit 2000` saves at most 2,000 uniformly sampled preview flows per evaluation; `0` disables previews. All flows contribute to metrics.

## Outputs

| File | Contents |
|---|---|
| `metrics.csv` | Every model, seed, direction, feature count, scenario and threshold |
| `summary.csv` | Mean and sample SD across seeds |
| `predictions.csv` | Bounded flow preview, labels, scores and predictions |
| `metadata.json` | Provenance, hashes, versions, cleaning and capture splits |
| `model_*.pkl` | Pipeline, features, threshold and provenance |
| `reports/comparison.csv` | Research comparison table |
| `reports/model_comparison.png` / `.pdf` | Accuracy, F1, FPR, latency and size figures |
| `reports/confusion_*.png` / `.pdf` | Matrices separately by direction and seed |
| `reports/research_results.md` | Results draft with provenance and limitations |

Only load your own trusted models: pickle can execute code. The dashboard accepts CSV uploads, never model uploads. Keep dependency versions aligned with training.

## Validation and demonstration

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests cover schema/labels, duplicate conflicts, group isolation, thresholds, inference and report provenance. GitHub Actions runs the suite on push and pull requests. See [demonstration instructions](docs/DEMO.md).

## Docker (optional)

```powershell
docker build -t ai-network-ids .
docker run --rm -p 127.0.0.1:8501:8501 ai-network-ids
```

Build after generating demo models. Mount trusted real results at `/app/real_results` if needed. Raw data and virtual environments are excluded; the image runs as a non-root user. Docker requires local installation and is optional.

## Paper and GitHub

Use the generated research draft only after reviewing genuine benchmark results. No manuscript was supplied, so a separate results draft is exported. Preserve dataset citations and document sampling and limitations.

To publish, choose a GitHub repository, initialize Git here, add the source/documentation, commit, set the remote and push. `.gitignore` excludes raw data, models, environments and real results. No destination has been configured or code uploaded by this implementation.
