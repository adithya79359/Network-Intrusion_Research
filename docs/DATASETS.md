# Original CIC benchmark data

The application works with flow-feature CSV files exported by CICFlowMeter. It does not need raw packet captures. Synthetic demo data are for checking the implementation and must not appear as CIC research results.

## Official sources and access

- [CIC-IDS2017 description and citation](https://www.unb.ca/cic/datasets/ids-2017.html). Its current [download portal](https://cicresearch.ca/CICDataset/CIC-IDS-2017/) asks for registration details. Complete this yourself, select **MachineLearningCSV.zip**, and retain the original archive. The helper never invents or submits registration information.
- [CSE-CIC-IDS2018 description](https://www.unb.ca/cic/datasets/ids-2018.html) and [AWS registry entry](https://registry.opendata.aws/cse-cic-ids2018/). The `cse-cic-ids2018` bucket in `ca-central-1` permits public unsigned reads. No AWS account or paid cloud service is required for this download.

The processed 2018 prefix, `Processed Traffic Data for ML Algorithms/`, contained **10 CSV files totaling 6,886,649,507 bytes (6.89 GB; 6.41 GiB)** when checked on 11 December 2026. One CSV is approximately 4.05 GB. This is separate from the much larger raw captures and logs. The helper lists current sizes before downloading. The 2017 ZIP size depends on the file supplied by the portal; `--list --archive2017` reports its uncompressed CSV sizes.

## Download and extract

From the project root, using Python 3.11 or later:

```powershell
# Inspect the current 2018 listing; no data files are downloaded.
python scripts/download_data.py --dataset 2018 --list

# Inspect and safely extract the ZIP downloaded from the official CIC2017 portal.
python scripts/download_data.py --dataset 2017 --archive2017 "C:\Downloads\MachineLearningCSV.zip" --list
python scripts/download_data.py --dataset 2017 --archive2017 "C:\Downloads\MachineLearningCSV.zip" --dest data

# Download only the processed 2018 CSVs.
python scripts/download_data.py --dataset 2018 --dest data
```

Alternatively, pass `--url2017 "https://..."` with the actual official ZIP URL obtained after registration. A registration page URL is not a ZIP URL. URLs must use HTTPS. Downloads use a temporary `.part` file, can resume when the server supports byte ranges, check the expected byte count, and record local SHA-256 digests in `data/download-manifest.json`. Existing 2018 files matching the official byte count are retained; this size check alone is not proof of integrity, so compare recorded hashes when reusing data. ZIP extraction rejects traversal, symlinks, duplicate CSV destinations, and existing CSV files to avoid mixing releases.

The resulting layout is:

```text
data/
  2017/                     # Original CSVs, possibly within the ZIP's subfolder
  2018/                     # Ten original daily CSVs
  download-manifest.json
```

Keep capture files separate. The experiment recursively finds CSVs and uses their relative filenames as capture groups. Do not combine all files into one CSV or put reports/unrelated CSVs into these folders.

```powershell
python experiment.py --data2017 data/2017 --data2018 data/2018 --cap 30000 --seeds 42 43 44 --out real_results
```

The cap is a uniform sample maximum **per original CSV**, applied while reading chunks; it does not reduce the downloaded file size. The experiment saves input hashes, class counts, sampling counts and capture splits in its metadata. Rare attacks may disappear at low caps; examine class counts and repeat larger-cap experiments before making research claims.

## Smaller exploratory download

`--file` accepts filename globs and may be repeated. For example, the following selects three 2018 captures totaling about 646 MB:

```powershell
python scripts/download_data.py --dataset 2018 --dest exploratory_data --file "Thursday-01-03-2018*" --file "Wednesday-28-02-2018*" --file "Wednesday-21-02-2018*" --list
python scripts/download_data.py --dataset 2018 --dest exploratory_data --file "Thursday-01-03-2018*" --file "Wednesday-28-02-2018*" --file "Wednesday-21-02-2018*"
```

This is a deliberately incomplete exploratory subset. It excludes most attack days and cannot support claims about the full CSE-CIC-IDS2018 benchmark. At least three usable capture groups with both benign and malicious classes in each resulting partition are needed; three files alone do not guarantee that cleaning and splitting will succeed. Download all original files for the planned cross-year benchmark.

## Feature compatibility and research scope

The benchmark selects 12 common numeric features: flow duration; forward/backward packet counts; forward/backward byte counts; forward/backward mean packet length; flow IAT mean and standard deviation; forward/backward IAT means; and overall mean packet length. It excludes labels, timestamps, IP addresses, ports and flow IDs as predictors. Both the abbreviated 2018 names (`Tot Fwd Pkts`, `Pkt Len Mean`) and the original 2017 names are recognized; the official 2018 headers were verified with small byte-range reads. Keep original units. Unknown labels and missing required columns fail explicitly.

These are the **original** releases, not corrected BCCC releases or a third-party repackaging. Corrections can change labels, feature semantics and capture boundaries; use a separate documented sensitivity experiment if those are added. The application's binary target combines all recognized attacks into “malicious.” A binary score does not identify an attack family or establish live-network protection.

For CIC2017, cite Sharafaldin, Lashkari and Ghorbani, *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization*, ICISSP 2018, as requested by its official page. For CSE-CIC-IDS2018, cite the dataset and link to its AWS registry page, including the actual access date. Do not publish synthetic results as measured benchmark outcomes.
