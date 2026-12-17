"""Data access and CSV inference for the local Streamlit application."""
from __future__ import annotations

import io
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from experiment import ATTACKS, FEATURES, norm, resolve

MODEL_NAMES = {"RF": "Random Forest", "HGB": "HistGradientBoosting", "LR": "Logistic Regression"}
MAX_UPLOAD_ROWS = 100_000
METRIC_COLUMNS = {
    "data_mode", "seed", "source", "target", "scenario", "model", "k",
    "operating_point", "threshold", "accuracy", "f1", "fpr", "tn", "fp", "fn", "tp", "n",
}


def discover_runs(root: Path) -> list[Path]:
    """Only offer result folders directly inside this project."""
    runs = [p for p in root.iterdir() if p.is_dir() and (p / "metrics.csv").is_file()]
    return sorted(runs, key=lambda p: (p.name != "real_results", p.name != "demo_results", p.name))


def read_run(folder: Path) -> tuple[pd.DataFrame, dict]:
    metrics = pd.read_csv(folder / "metrics.csv", dtype={"source": str, "target": str}, float_precision="round_trip")
    missing = METRIC_COLUMNS - set(metrics.columns)
    if missing:
        raise ValueError(f"Results are missing columns: {', '.join(sorted(missing))}")
    if metrics.empty:
        raise ValueError("This result folder has no completed evaluations.")
    metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    if metadata.get("status", "complete") != "complete":
        raise ValueError("This experiment has not completed. Wait for training or re-run it.")
    mode = metadata.get("data_mode")
    if mode not in {"synthetic_demo", "benchmark_csv"} or set(metrics.data_mode) != {mode}:
        raise ValueError("Result provenance is missing or inconsistent. Re-run the experiment.")
    return metrics, metadata


def select_predictions(folder: Path, row: pd.Series) -> pd.DataFrame:
    path = folder / "predictions.csv"
    if not path.exists():
        return pd.DataFrame()
    keys = ["seed", "source", "target", "scenario", "model", "k", "operating_point"]
    metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    expected_mode = metadata.get("data_mode")
    if expected_mode not in {"synthetic_demo", "benchmark_csv"}:
        raise ValueError("Prediction provenance is missing from the run metadata.")
    if "data_mode" in row and row["data_mode"] != expected_mode:
        raise ValueError("Prediction selection provenance does not match this run.")
    required = set(keys) | {"data_mode", "threshold", "flow_id", "actual", "prediction", "probability"}
    pieces = []
    with pd.read_csv(path, chunksize=50_000, dtype={"source": str, "target": str}, float_precision="round_trip") as chunks:
        for chunk in chunks:
            if not required <= set(chunk.columns):
                raise ValueError("Saved predictions have an unsupported schema. Re-run the experiment.")
            mask = pd.Series(True, index=chunk.index)
            for key in keys:
                mask &= chunk[key].astype(str).eq(str(row[key]))
            preview = chunk.loc[mask]
            if not preview.empty:
                if not preview.data_mode.eq(expected_mode).all():
                    raise ValueError("Saved prediction provenance does not match this run.")
                try:
                    cutoffs = pd.to_numeric(preview.threshold, errors="raise").to_numpy(dtype=float)
                    scores = pd.to_numeric(preview.probability, errors="raise").to_numpy(dtype=float)
                except (TypeError, ValueError) as exc:
                    raise ValueError("Saved predictions contain invalid scores or thresholds.") from exc
                if not np.isfinite(cutoffs).all() or not np.isfinite(scores).all():
                    raise ValueError("Saved prediction scores and thresholds must be finite.")
                if ((scores < 0) | (scores > 1)).any():
                    raise ValueError("Saved prediction scores must be between zero and one.")
                if "threshold" in row and not np.isclose(cutoffs, float(row["threshold"]), rtol=1e-12, atol=1e-15).all():
                    raise ValueError("Saved prediction thresholds do not match the selected evaluation.")
                if not preview.actual.isin([0, 1]).all() or not preview.prediction.isin([0, 1]).all():
                    raise ValueError("Saved predictions must use binary labels.")
                if not np.array_equal(preview.prediction.to_numpy(), (scores >= cutoffs).astype(int)):
                    raise ValueError("Saved predictions are inconsistent with their scores and thresholds.")
            pieces.append(preview)
    result = pd.concat(pieces, ignore_index=True) if pieces else pd.DataFrame()
    if "prediction_preview_rows" in row and len(result) != int(row["prediction_preview_rows"]):
        raise ValueError("Saved prediction count does not match the selected evaluation.")
    if "n" in row and len(result) > int(row["n"]):
        raise ValueError("Saved prediction count exceeds the evaluated flow count.")
    if not result.empty and result.flow_id.duplicated().any():
        raise ValueError("Saved prediction preview contains duplicate flow IDs.")
    return result


def read_flow_csv(content: bytes) -> pd.DataFrame:
    if len(content) > 50 * 1024 * 1024:
        raise ValueError("Upload a CSV smaller than 50 MB.")
    try:
        frame = pd.read_csv(io.BytesIO(content), encoding="utf-8-sig", nrows=MAX_UPLOAD_ROWS + 1, low_memory=False)
    except UnicodeDecodeError:
        frame = pd.read_csv(io.BytesIO(content), encoding="latin1", nrows=MAX_UPLOAD_ROWS + 1, low_memory=False)
    if frame.empty:
        raise ValueError("The CSV has no network flows.")
    if len(frame) > MAX_UPLOAD_ROWS:
        raise ValueError(f"Upload at most {MAX_UPLOAD_ROWS:,} flows per file.")
    # Some CIC files concatenate exports with the full header repeated mid-file.
    # Check every cell in candidate lines so stray labels or bad values still fail.
    first = frame.columns[0]
    candidates = frame.index[frame[first].astype(str).str.strip().eq(first.strip())]
    repeated = [i for i in candidates if all(
        str(value).strip() == name.strip() for name, value in frame.loc[i].items()
    )]
    if repeated:
        frame = frame.drop(index=repeated).reset_index(drop=True)
        if frame.empty:
            raise ValueError("The CSV contains only header rows.")
    frame.attrs["repeated_headers_removed"] = len(repeated)
    return frame


def load_trusted_model(path: Path) -> dict:
    """Load only application-generated local artifacts, never user uploads."""
    with path.open("rb") as handle:
        artifact = pickle.load(handle)
    if not isinstance(artifact, dict) or not {"model", "features", "threshold"} <= artifact.keys():
        raise ValueError("This file is not a supported model artifact.")
    if not artifact["features"] or not set(artifact["features"]) <= set(FEATURES):
        raise ValueError("The model uses an unsupported feature schema.")
    if artifact.get("data_mode") not in {"synthetic_demo", "benchmark_csv"}:
        raise ValueError("This model has no data provenance. Re-train it with experiment.py.")
    if list(artifact["model"].classes_) != [0, 1]:
        raise ValueError("Expected a binary model with benign=0 and malicious=1.")
    return artifact


def validate_artifact(artifact: dict, row: pd.Series, metadata: dict) -> None:
    """Ensure a local model actually belongs to the selected evaluation."""
    mode = metadata.get("data_mode")
    if mode not in {"synthetic_demo", "benchmark_csv"} or artifact.get("data_mode") != mode:
        raise ValueError("Model provenance does not match these results.")
    if "data_mode" in row and row["data_mode"] != mode:
        raise ValueError("Evaluation provenance does not match these results.")
    for artifact_key, row_key in [("source", "source"), ("model_name", "model"), ("seed", "seed"), ("k", "k")]:
        if artifact_key not in artifact or str(artifact[artifact_key]) != str(row[row_key]):
            raise ValueError(f"Model {artifact_key} does not match the selected evaluation.")
    features = artifact.get("features")
    if not isinstance(features, (list, tuple)) or len(features) != int(row["k"]) or len(set(features)) != len(features):
        raise ValueError("Model feature count does not match the selected evaluation.")
    if not set(features) <= set(FEATURES):
        raise ValueError("The model uses an unsupported feature schema.")
    if "features" in row and list(features) != str(row["features"]).split(";"):
        raise ValueError("Model feature order does not match the selected evaluation.")
    try:
        cutoff, source_cutoff = float(row["threshold"]), float(artifact["threshold"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Model or evaluation threshold is missing or invalid.") from exc
    if not np.isfinite(cutoff) or not np.isfinite(source_cutoff):
        raise ValueError("Model and evaluation thresholds must be finite.")
    if row["operating_point"] == "fixed":
        expected = .5
    elif row["operating_point"] == "source_fpr_1pct":
        expected = source_cutoff
    else:
        raise ValueError("The selected evaluation has an unsupported decision rule.")
    if not np.isclose(cutoff, expected, rtol=1e-12, atol=1e-15):
        raise ValueError("Model threshold does not match the selected evaluation.")


def predict_flows(frame: pd.DataFrame, artifact: dict, cutoff: float) -> tuple[pd.DataFrame, int]:
    columns = artifact["features"]
    mapping = resolve(frame.columns, require_label=False, features=columns)
    values = pd.DataFrame({key: pd.to_numeric(frame[mapping[key]], errors="coerce") for key in columns})
    values = values.replace([np.inf, -np.inf], np.nan)
    invalid = values.isna().all(axis=1)
    if invalid.any():
        raise ValueError(f"{int(invalid.sum()):,} flows have no valid model features. Remove or repair these rows.")
    missing = int(values.isna().sum().sum())
    with threadpool_limits(limits=1):
        scores = artifact["model"].predict_proba(values.to_numpy())[:, 1]
    flow_col = next((c for c in frame.columns if norm(c) == "flowid"), None)
    result = pd.DataFrame({
        "flow_id": frame[flow_col].astype(str).to_numpy() if flow_col else np.arange(1, len(frame) + 1),
        "probability": scores,
        "prediction": (scores >= cutoff).astype(int),
    })
    label_col = next((c for c in frame.columns if norm(c) == "label"), None)
    if label_col is not None:
        labels = frame[label_col].map(norm)
        if not labels.isin(ATTACKS | {"benign"}).all():
            raise ValueError("The optional Label column contains unknown labels. Use official CIC attack labels or remove it.")
        result["actual"] = labels.ne("benign").astype(int).to_numpy()
    return result, missing


def display_flows(predictions: pd.DataFrame) -> pd.DataFrame:
    table = pd.DataFrame({
        "Flow ID": predictions.flow_id.astype(str),
        "Prediction": predictions.prediction.map({0: "Benign", 1: "Malicious"}),
        "Status": predictions.prediction.map({0: "🟢 Safe", 1: "🔴 Alert"}),
        "Attack score": predictions.probability,
    })
    if "actual" in predictions:
        table["Actual label"] = predictions.actual.map({0: "Benign", 1: "Malicious"})
    return table
