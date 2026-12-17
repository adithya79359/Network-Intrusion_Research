# CIC cross-year score and reproducibility rerun

This package contains real, sampled CIC-IDS2017 / CSE-CIC-IDS2018 experiments.
It is an offline flow-classification study, not a validated live intrusion detector.
Do not replace these results with the dashboard's synthetic demonstration values.

## Reproduce

Use Python 3.13.5. The measured environment is `results/environment.txt`.
In a new virtual environment, from this directory:

```powershell
python -m pip install -r requirements-research.txt
python verify_archive.py
python rerun.py --out replication_results
```

The default `rerun.py` reads the **exact pre-filter samples** in `samples/`.
For a full replacement run use `python rerun.py` (overwrites `results/`). Then run:

```powershell
python day_sensitivity.py
python analyse.py
```

Day sensitivity and analysis intentionally use the recorded `results/` path.
Retain the deposited result directory before replacing it. Timings will vary by
hardware/load; stochastic algorithms may differ with changed libraries/platforms.
`reference/` contains the prior three-seed run, against which overlapping seeds
are checked. This is provenance, not evidence that the prior run's hardware was
known. The new run records its own hardware and all parameters.

## Data and sampling

`samples/2017.parquet` contains 240,000 pre-filter rows; `samples/2018.parquet`
contains 300,000. Columns are twelve canonical measurements, binary label and
capture filename. The zero-based row position is `sample_id` in all exports.
The retained data are fully specified by `results/rows_2017.parquet` and
`rows_2018.parquet`: label, feature hash, capture file/date and filter status.

2017 comes from the bencorn mirror pinned to revision
`811c007f08d693a8a8b4226c197c138391806ce6`; it has not been authenticated against
an official publisher download. See `inputs/cic2017_source.json` for archive and
per-file hashes. The publisher's download portal requires registration.
https://www.unb.ca/cic/datasets/ids-2017.html

2018 comes directly from the official AWS bucket. Forty-eight seeded, byte
stratified 320-KiB windows per capture file were fetched using conditional Range
requests. All ten files are represented. This is not a uniform sample of all
2018 flows. Exact byte offsets, ETags, sample checksums and line counts are in
`inputs/cic2018_windows.json`; reconstruction is implemented in
`sample_cic2018.py`. The second stage selects 30,000 rows per file using the
smallest seeded random keys; see `experiment.load` (seeds101/202).
https://registry.opendata.aws/cse-cic-ids2018/

To reconstruct the samples from CSVs, place the original eight 2017 CSVs under
`RAW/2017/` and the reconstructed ten 2018 window CSVs under `RAW/sampled2018/`,
then use `python rerun.py --raw-root RAW --out reconstructed_results`.
Input audit hashes/counts must exactly match `reference/metadata.json`.
`download_data.py --help` and `sample_cic2018.py --help` document acquisition.

Dataset credit: Sharafaldin, I., Lashkari, A.H., & Ghorbani, A.A. (2018).
Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic
Characterization. ICISSP,108-116. https://doi.org/10.5220/0006639801080116
2018 dataset: Communications Security Establishment and Canadian Institute for
Cybersecurity, A Realistic Cyber Defense Dataset (CSE-CIC-IDS2018), retrieved via
the AWS registry above. UNB's 2018 terms permit redistribution with credit.
The 2017 page does not explicitly specify blanket redistribution of derived
rows; the full local archive includes them for the owner's research review.
The separate publication package omits 2017 sample values and supplies the
deterministic reconstruction recipe. Confirm applicable dataset terms before
republishing those rows.

## Exact experimental design

Seeds42-46 vary source capture splits and estimator random states. They do not
resample the benchmark inputs and are not independent network deployments.
The main run fits LR, RF and HGB with six and twelve features in both transfer
directions. Selection of the top six by mutual information, imputation and
scaling use source training data only. Hyperparameters, versions, hardware,
thread limits, timestamps and script hashes are in `results/run.json`.

Main cleaning removes all rows whose twelve-feature vector has conflicting
binary labels, then collapses identical non-conflicting vectors. Such conflicts
can arise because the limited representation loses information; they are not
proved annotation errors. Cross-year exact-feature overlap is excluded.
Capture-FILE groups are disjoint in train/validation/internal test; multiple
2017 files can share a date. `split_manifest.csv` explicitly records dates.
`day_results/` adds fifteen date-disjoint 2017-source fits (twelve features).
2018 has one capture file per date, so its main split is already date-disjoint.

Thresholds are 0.5 and maximum validation recall subject to source-validation
FPR<=1%. Neither uses target labels. Scores are positive-class probabilities.
`scores/*.npz` stores full-length `sample_id`, `y` and unrounded `p` arrays;
load with `numpy.load(..., allow_pickle=False)`. Each file is referenced by
`metrics.csv`, which contains both thresholds, AP, ROC-AUC and confusion counts.
Models are not serialized on disk; their exact serialized size and in-memory
artifact hash are recorded along with selected features and parameters.

Sensitivity restores target conflicts that pass the same source-overlap screen
(`inclusive`). A paired refit adds conflicts to the original source training
files, fixes the clean validation set, and compares both models on the same
target after removing overlap with augmented training (`matched`). This keeps
leakage controls and nonconflicting deduplication; it is not an unrestricted
raw-data experiment. The full counts are in `fits.csv`.

Latency is warm pipeline inference on precomputed vectors:100 single calls
(p50/p95) and20 batches of512 (median throughput), one thread. It excludes flow
completion, packet capture, feature extraction, transfer, disk and alerting.
It is not end-to-end detection delay. Size is Python pickle protocol5 KiB,
including preprocessing, feature names and artifact metadata, not memory use.

## Validation and interpretation

`analyse.py` independently recomputes all scores/metrics, checks sample IDs,
labels, partition membership, overlap controls and original-seed replication.
It writes audit JSON, descriptive tables, PR/ROC figures and explicit date
overlap evidence. Target-optimal threshold diagnostics are optimistic analyses,
not deployable results. Five-seed means/SD are descriptive; no significance or
confidence-interval claim is made for overlapping holdouts.

## Archive and public availability

`SHA256SUMS.json` authenticates every included file relative to this archive;
`verify_archive.py` checks them. It does not establish publisher authenticity.
The archive creation script records full and publication-package contents.
The public package is deposited on the `research-cic-2026` branch of
https://github.com/adithya79359/Network-Intrusion-Detection-System at commit
`ebc67604c654ea7a1e6995820f5311654f48349b`, under
`research/cic-cross-year-2026-12/`. The remote branch commit was verified after
push. The repository default branch was not changed. No Zenodo DOI is claimed.
`publication.json` records the immutable public link. The blind manuscript
withholds the identifying repository URL for anonymous review.

Code authorship/licensing and human author declarations require owner review;
this package does not invent an institutional email, funding statement,
proofreading certificate, repository URL or DOI.
