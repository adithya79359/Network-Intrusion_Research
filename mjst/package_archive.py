"""Build whitelisted public staging and a complete local reproducibility ZIP.

No Git mutation or upload occurs here. Run --check until all research artifacts
are complete; run --build only after the final documents have been reviewed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile


BASE = Path(__file__).resolve().parent
PROJECT = BASE.parent
PUBLIC = PROJECT / 'publication_repo/research/cic-cross-year-2026-12'
ZIP_PATH = PROJECT / 'output/CIC_complete_reproducibility_2026-12.zip'
REPOSITORY = 'https://github.com/adithya79359/Network-Intrusion-Detection-System'
CODE = ['experiment.py', 'rerun.py', 'day_sensitivity.py', 'analyse.py',
        'download_data.py', 'sample_cic2018.py', 'verify_archive.py',
        'requirements-research.txt', 'requirements.txt']
RESULT_SUFFIXES = {'.json', '.csv', '.txt', '.parquet', '.npz', '.png', '.pdf', '.md', '.svg'}

RECONSTRUCTOR = r'''"""Reconstruct the omitted 2017 sample and verify its archived checksum.

This verifies identity with the sampled mirror release; it does not authenticate
the mirror against CIC's official release. Review dataset terms before use.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import experiment as ex
from download_data import download, extract_2017

BASE = Path(__file__).resolve().parent


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--csv-root', type=Path, help='Folder containing the eight original CSVs, including MachineLearningCVE/')
    source.add_argument('--archive', type=Path, help='Existing original MachineLearningCSV ZIP')
    source.add_argument('--download-mirror', action='store_true', help='Fetch the pinned unofficial mirror ZIP (235 MB)')
    parser.add_argument('--output', type=Path, default=BASE/'samples/2017.parquet')
    args = parser.parse_args()
    provenance = json.loads((BASE/'inputs/cic2017_source.json').read_text(encoding='utf-8'))
    reference = json.loads((BASE/'reference/metadata.json').read_text(encoding='utf-8'))
    expected = json.loads((BASE/'results/run.json').read_text(encoding='utf-8'))['sample_sha256']['2017.parquet']
    output = args.output.resolve()
    if output.exists():
        if sha(output) != expected:
            raise ValueError('Output exists with a different hash; choose a new --output.')
        print('PASS: existing 2017 sample matches the recorded SHA-256')
        return
    with tempfile.TemporaryDirectory(prefix='cic2017-reconstruct-') as temp:
        work = Path(temp)
        if args.csv_root:
            csv_root = args.csv_root.resolve()
        else:
            archive = args.archive.resolve() if args.archive else work/'MachineLearningCSV.zip'
            if args.download_mirror:
                print('Downloading the pinned UNOFFICIAL mirror; this is not official-source authentication.', flush=True)
                download(provenance['source_url'], archive, provenance['archive_size_bytes'])
            if sha(archive) != provenance['archive_sha256']:
                raise ValueError('Archive differs from the recorded release; an exact replication requires the recorded bytes.')
            csv_root = work/'2017'
            extract_2017(archive, csv_root)
        raw, audit = ex.load(csv_root, 30000, 101)
        for item in audit:
            item['file'] = item['file'].replace('/', '\\')
        if audit != reference['files']['2017']:
            raise ValueError('CSV hashes, row counts, labels or sampled counts differ from the recorded inputs.')
        raw['group'] = raw.group.str.replace('/', '\\', regex=False)
        raw = raw[ex.FEATURES + ['label', 'group']].reset_index(drop=True)
        candidate = work/'2017.parquet'
        raw.to_parquet(candidate, index=False, compression='zstd')
        if sha(candidate) != expected:
            raise ValueError('Parquet bytes differ; install exact requirements-research.txt versions and Python 3.13.5.')
        output.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive create: never overwrite a sample changed by another process.
        with output.open('xb') as target, candidate.open('rb') as stream:
            while block := stream.read(1024*1024):
                target.write(block)
    print(f'PASS: reconstructed {len(raw):,} rows with the exact archived SHA-256: {expected}')


if __name__ == '__main__':
    main()
'''

PUBLIC_README = '''# Reproducible CIC cross-year intrusion-detection audit

Five-seed binary classification experiments using Random Forest,
HistGradientBoosting and Logistic Regression, with 6/12 features in both
CICIDS2017/CSE-CIC-IDS2018 transfer directions. This is sampled offline research,
not a validated live detector. Scores are real experimental outputs; dashboard
demonstration values are unrelated.

The package contains 90 main/sensitivity model fits and 330 complete score files,
plus 15 date-disjoint fits and 45 score files. `results/analysis_report.md`
contains measured results and graphs; `results/analysis.json` records independent
metric, row-membership and split checks. Five seeds are repeated splits of the
same sampled inputs, not independent populations. Standard deviations are
descriptive rather than confidence intervals.

## Reproduce

Use Python 3.13.5 and the pinned research dependencies. `results/environment.txt`
records the larger environment that was actually used. From this directory:

```powershell
python -m pip install -r requirements-research.txt
python verify_archive.py
python reconstruct_2017.py --download-mirror
python rerun.py --out replication_results
```

The reconstruction command explicitly downloads the pinned unofficial 2017 mirror
(235 MB ZIP; approximately 1 GB extracted temporarily). Alternatively, supply a
local ZIP with `--archive PATH` or the original extracted directory containing
`MachineLearningCVE/` with `--csv-root PATH`. Every input audit must match, and
the output Parquet checksum must equal the recorded sample checksum. This is
byte identity with the used release, not proof of official CIC provenance.

For a complete fresh analysis, preserve this deposited `results/` directory,
then run `python rerun.py`, `python day_sensitivity.py`, and `python analyse.py`.
These latter two commands intentionally read/write the recorded default result
directories. Timings depend on hardware and load; package/platform changes can
alter fitted models and Parquet serialization.

The exact 300,000-row pre-filter 2018 sample is included. The exact 240,000-row
2017 sample is omitted from this public package because its official page does
not explicitly grant blanket redistribution; the reconstruction program and
hashes preserve a route to reproducing it. There is no claim that both exact
sample-value files are directly deposited here.

## Evidence map

| Path | Meaning |
|---|---|
| `results/run.json` | Seeds, exact parameters, hardware, effective threads, timestamps, input/sample/code hashes |
| `results/fits.csv` | Feature selections, fit costs, serialized sizes and conflict sensitivity counts |
| `results/metrics.csv` | Both thresholds, AP, ROC-AUC, confusion counts and inference costs |
| `results/scores/*.npz` | Complete `sample_id`, true binary `y`, and unrounded attack probability `p`; open with `allow_pickle=False` |
| `results/rows_*.parquet` | Zero-based sample IDs, labels, feature hashes, source files/dates and cleaning status |
| `results/split_manifest.csv` | Source train, validation, internal and external partition files and counts |
| `day_results/` | Supplementary 2017 source splits grouped by capture date, all scores and paired summaries |
| `inputs/` | Source URLs, pinned mirror revision, per-file hashes and official 2018 byte-window provenance |
| `reference/` | Earlier three-seed inputs/splits/metrics used to verify the rerun; no earlier-hardware claim |
| `SHA256SUMS.json` | SHA-256 of every package file except this self-referential manifest |

## Design and limits

Seeds 42-46 vary source partitioning and estimator randomness. The main splits
keep entire capture files apart; several 2017 files share dates. The additional
2017 date-group experiment resolves this distinction explicitly; the ten 2018
files already correspond to separate dates. Neither protocol is a claim of
chronological future-only testing.

Main cleaning discards all vectors with conflicting binary labels and collapses
other identical 12-feature vectors. Conflicts may reflect a lossy feature space,
not incorrect ground truth. Exact cross-year feature overlap is excluded. The
target-restoration sensitivity retains conflicts passing the original overlap
screen. A paired source refit adds conflicting training-file records, keeps
clean validation fixed and screens new training overlap from both target
evaluations. These are controlled sensitivity analyses, not wholly unfiltered
population estimates.

All feature selection and preprocessing fit source training data only. Decision
thresholds are 0.5 or source-validation maximum recall subject to FPR <=1%.
The target-oracle diagnostics use test labels retrospectively and must never be
reported as deployable threshold selection. AP should be interpreted relative
to target prevalence; neither high accuracy nor an AUC above 0.5 establishes
operational suitability.

Inference cost uses already available feature vectors, 100 warmed single calls
and 20 batches of 512 with one thread. It excludes packet capture, flow
completion, feature extraction and downstream response. Serialized size is
pickle protocol-5 bytes for the pipeline plus metadata, not RAM consumption.
Models themselves are not serialized to disk; code, parameters, all scores and
serialized-size/hash records are included.

2018 input acquisition sampled 48 seeded 320-KiB byte windows per file, then
selected up to 30,000 valid rows per file. This is clustered sampling, not a
uniform draw from the full benchmark, and may omit short attack bursts. See
`inputs/cic2018_windows.json` and `sample_cic2018.py`; the latter runs from the
package directory and uses `data/` for its reconstructed windows.

## Dataset attribution and terms

CICIDS2017: [official description](https://www.unb.ca/cic/datasets/ids-2017.html).
The used archive came from the bencorn mirror at revision
`811c007f08d693a8a8b4226c197c138391806ce6`. Its archive and extracted files match
the pinned mirror hashes; no independent official checksum was obtained.

CSE-CIC-IDS2018: Communications Security Establishment and Canadian Institute
for Cybersecurity, [AWS Open Data registry](https://registry.opendata.aws/cse-cic-ids2018/),
accessed 12 December 2026. Data were obtained directly from the official public
S3 bucket. [UNB terms](https://www.unb.ca/cic/datasets/ids-2018.html) permit
redistribution with dataset credit and the AWS link.

Dataset research citation: Sharafaldin, I., Lashkari, A.H., and Ghorbani, A.A.
(2018). Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic
Characterization. ICISSP, 108-116. https://doi.org/10.5220/0006639801080116.

Third-party datasets retain their applicable terms. This package does not assign
new rights to those data. No additional software license is asserted here; see
the repository owner's licensing decisions before redistributing code.

## Publication record

This directory is prepared for the existing public repository:
https://github.com/adithya79359/Network-Intrusion-Detection-System/tree/research-cic-2026/research/cic-cross-year-2026-12
Its presence in a remotely accessible commit, rather than a local build, is the
publication record. No Zenodo DOI is claimed. `PACKAGE.json` records build
scope. No original manuscript, journal template, author contact information or
credential material is included in this research directory.
'''


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def files_for_public():
    mapping = {name: BASE/name for name in CODE}
    for folder in ['inputs', 'reference']:
        for path in sorted((BASE/folder).glob('*')):
            if path.is_file() and path.suffix in {'.json', '.csv'}:
                mapping[path.relative_to(BASE).as_posix()] = path
    mapping['samples/2018.parquet'] = BASE/'samples/2018.parquet'
    for folder in ['results', 'day_results']:
        for path in sorted((BASE/folder).rglob('*')):
            if path.is_file() and path.suffix in RESULT_SUFFIXES:
                mapping[path.relative_to(BASE).as_posix()] = path
    return mapping


def ready():
    errors = []
    for name in ['results', 'day_results']:
        path = BASE/name/'run.json'
        if not path.exists() or read(path).get('status') != 'complete':
            errors.append(f'{name}/run.json is not complete')
    audit = BASE/'results/analysis.json'
    if not audit.exists() or read(audit).get('status') != 'passed':
        errors.append('Independent analysis has not passed')
    for folder, count in [('results', 330), ('day_results', 45)]:
        if len(list((BASE/folder/'scores').glob('*.npz'))) != count:
            errors.append(f'{folder} expected {count} NPZ score files')
    if not (BASE/'deliverables').is_dir() or not list((BASE/'deliverables').glob('*.pdf')):
        errors.append('Final deliverable PDFs are not present')
    for path in files_for_public().values():
        if not path.exists():
            errors.append(f'Missing {path.name}')
        elif path.stat().st_size >= 100*1024*1024:
            errors.append(f'GitHub file size limit: {path}')
    return errors


def generate(root, mapping, kind):
    root.mkdir(parents=True, exist_ok=True)
    for name, source in mapping.items():
        destination = root/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    (root/'reconstruct_2017.py').write_text(RECONSTRUCTOR, encoding='utf-8')
    (root/'.gitattributes').write_text('* -text\n', encoding='ascii')
    if kind == 'public':
        (root/'README.md').write_text(PUBLIC_README, encoding='utf-8')
    package = {
        'created_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'kind': kind,
        'repository': REPOSITORY,
        'public_path': 'research/cic-cross-year-2026-12',
        'local_build_is_not_evidence_of_remote_publication': True,
        'contains_2017_sample_values': kind == 'full_local',
        'contains_2018_sample_values': True,
        'main_score_files': 330, 'day_score_files': 45,
        'model_fits': 105,
        'manifest_note': 'SHA256SUMS.json hashes all included files except itself.'}
    (root/'PACKAGE.json').write_text(json.dumps(package, indent=2)+'\n', encoding='utf-8')
    files = sorted(p for p in root.rglob('*') if p.is_file() and p.name != 'SHA256SUMS.json')
    manifest = {p.relative_to(root).as_posix(): sha(p) for p in files}
    (root/'SHA256SUMS.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    return manifest


def build():
    errors = ready()
    if errors:
        raise RuntimeError('Build blocked:\n'+'\n'.join(errors))
    # Never delete or overwrite an unknown staged tree. Rebuild only files owned
    # by this package, and reject stale files so they cannot silently enter Git.
    mapping = files_for_public()
    generated = {'README.md', 'reconstruct_2017.py', 'PACKAGE.json', 'SHA256SUMS.json', '.gitattributes'}
    expected = set(mapping) | generated
    if PUBLIC.exists():
        unknown = [p.relative_to(PUBLIC).as_posix() for p in PUBLIC.rglob('*')
                   if p.is_file() and p.relative_to(PUBLIC).as_posix() not in expected]
        if unknown:
            raise ValueError(f'Unmanaged files in public staging: {unknown}')
    if (BASE/'publication.json').exists():
        # Once published, preserve its exact bytes and manifest while refreshing
        # local documents. Do not silently create an unpublished public variant.
        public_manifest = read(PUBLIC/'SHA256SUMS.json')
        for name, digest in public_manifest.items():
            if sha(PUBLIC/name) != digest:
                raise ValueError(f'Published staging changed: {name}')
        for name, source in mapping.items():
            if sha(source) != sha(PUBLIC/name):
                raise ValueError(f'Research source differs from published package: {name}')
    else:
        public_manifest = generate(PUBLIC, mapping, 'public')
    full = dict(mapping)
    full['samples/2017.parquet'] = BASE/'samples/2017.parquet'
    full['README.md'] = BASE/'README.md'
    for name in ['journal_audit.md', 'literature_audit.md', 'reference_doi_metadata.json', 'package_archive.py', 'publication.json']:
        full[name] = BASE/name
    for path in sorted((BASE/'deliverables').rglob('*')):
        if path.is_file() and path.suffix in {'.pdf', '.docx', '.md', '.json'}:
            full[path.relative_to(BASE).as_posix()] = path
    ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='cic-full-package-') as temporary:
        staged = Path(temporary)/'cic-cross-year-2026-12'
        full_manifest = generate(staged, full, 'full_local')
        with zipfile.ZipFile(ZIP_PATH, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for path in sorted(staged.rglob('*')):
                if path.is_file():
                    archive.write(path, path.relative_to(staged.parent).as_posix())
    stats = {'public_directory': str(PUBLIC), 'public_files_excluding_manifest': len(public_manifest),
             'public_total_bytes': sum(p.stat().st_size for p in PUBLIC.rglob('*') if p.is_file()),
             'largest_public_file_bytes': max(p.stat().st_size for p in PUBLIC.rglob('*') if p.is_file()),
             'local_zip': str(ZIP_PATH), 'local_zip_bytes': ZIP_PATH.stat().st_size,
             'local_zip_sha256': sha(ZIP_PATH), 'local_files_excluding_manifest': len(full_manifest)}
    print(json.dumps(stats, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    option = parser.add_mutually_exclusive_group(required=True)
    option.add_argument('--check', action='store_true')
    option.add_argument('--build', action='store_true')
    args = parser.parse_args()
    if args.build:
        build()
    else:
        mapping = files_for_public()
        existing = [p for p in mapping.values() if p.exists()]
        print(json.dumps({'ready': not ready(), 'pending': ready(), 'whitelisted_files': len(mapping),
                          'existing_bytes': sum(p.stat().st_size for p in existing),
                          'largest_bytes': max((p.stat().st_size for p in existing), default=0)}, indent=2))
