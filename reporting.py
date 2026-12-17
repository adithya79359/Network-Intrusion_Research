"""Render measured experiment outputs as figures and a research results draft.

Figures use a non-interactive backend, so this module also runs on a server.
Confusion counts are always presented for one seed; repeated test flows are never
pooled across seeds as though they were independent observations.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


MODEL_NAMES = {
    "LR": "Logistic Regression",
    "RF": "Random Forest",
    "HGB": "HistGradientBoosting",
}
MODEL_ORDER = ["RF", "HGB", "LR"]
MEASURES = {
    "accuracy": ("Accuracy (%)", 100),
    "f1": ("F1 score (%)", 100),
    "fpr": ("False positive rate (%)", 100),
    "single_p95_ms": ("Single-flow p95 latency (ms)", 1),
    "serialized_kib": ("Serialized model size (KiB)", 1),
}
SUMMARY_MEASURES = [*MEASURES, "precision", "recall", "fit_s", "ap", "roc_auc"]
GROUP_COLUMNS = ["data_mode", "source", "target", "scenario", "model", "k", "operating_point"]
ROW_KEY = [*GROUP_COLUMNS, "seed"]


def load_results(results_dir: str | Path) -> tuple[pd.DataFrame, dict]:
    """Read and validate the metrics/metadata pair from one experiment run."""
    root = Path(results_dir)
    metrics = pd.read_csv(root / "metrics.csv", dtype={"source": str, "target": str})
    metadata = json.loads((root / "metadata.json").read_text(encoding="utf-8"))
    if metadata.get("status", "complete") != "complete":
        raise ValueError("The experiment is not complete. Finish training before generating reports.")
    required = set(ROW_KEY + list(MEASURES) + ["n", "tn", "fp", "fn", "tp"])
    missing = required.difference(metrics.columns)
    if missing:
        raise ValueError(f"Metrics file is missing columns: {', '.join(sorted(missing))}")
    if metrics.empty:
        raise ValueError("No evaluation rows are available.")
    modes = set(metrics.data_mode.dropna().unique())
    if len(modes) != 1 or metadata.get("data_mode") not in modes:
        raise ValueError("Metrics and metadata must describe the same single data mode.")
    if not modes.issubset({"synthetic_demo", "benchmark_csv"}):
        raise ValueError("Unrecognized data mode; cannot label report provenance.")
    if metrics.duplicated(ROW_KEY).any():
        raise ValueError("Duplicate evaluation rows found; refusing to double-count results.")
    counts = metrics[["tn", "fp", "fn", "tp"]]
    if counts.isna().any().any() or (counts < 0).any().any() or ((counts % 1) != 0).any().any():
        raise ValueError("Confusion counts must be non-negative integers.")
    if not np.array_equal(counts.sum(axis=1).to_numpy(), metrics.n.to_numpy()):
        raise ValueError("Confusion counts do not sum to the evaluation sample size.")
    return metrics, metadata


def select_results(
    metrics: pd.DataFrame,
    k: int = 12,
    operating_point: str = "fixed",
    scenario: str = "external",
) -> pd.DataFrame:
    """Select one feature budget, decision rule and evaluation scenario."""
    selected = metrics.loc[
        (metrics.k == k)
        & (metrics.operating_point == operating_point)
        & (metrics.scenario == scenario)
    ].copy()
    if selected.empty:
        raise ValueError(
            f"No evaluations match k={k}, operating_point={operating_point!r}, "
            f"scenario={scenario!r}. Choose a configuration present in metrics.csv."
        )
    selected["source"] = selected.source.astype(str)
    selected["target"] = selected.target.astype(str)
    return selected.sort_values(["source", "target", "model", "seed"])


def summarize_results(selected: pd.DataFrame) -> pd.DataFrame:
    """Descriptive mean and sample SD across seeds, without pooling flows."""
    measures = [name for name in SUMMARY_MEASURES if name in selected]
    summary = selected.groupby(GROUP_COLUMNS, sort=True)[measures].agg(["mean", "std"])
    summary.columns = [f"{measure}_{stat}" for measure, stat in summary.columns]
    summary = summary.join(selected.groupby(GROUP_COLUMNS).seed.nunique().rename("seeds"))
    summary = summary.join(selected.groupby(GROUP_COLUMNS).n.agg(n_min="min", n_max="max"))
    return summary.reset_index()


def _direction(source: str, target: str, synthetic: bool) -> str:
    if synthetic:
        names = {"2017": "synthetic A", "2018": "synthetic B"}
        source, target = names.get(source, source), names.get(target, target)
    return f"{source} → {target}"


def _save_figure(fig, stem: Path) -> list[str]:
    paths = []
    for extension in ("png", "pdf"):
        path = stem.with_suffix(f".{extension}")
        fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
        paths.append(str(path))
    plt.close(fig)
    return paths


def _comparison_figure(summary: pd.DataFrame, metadata: dict, out: Path) -> list[str]:
    synthetic = metadata["data_mode"] == "synthetic_demo"
    directions = list(summary[["source", "target"]].drop_duplicates().itertuples(index=False, name=None))
    models = [model for model in MODEL_ORDER if model in set(summary.model)]
    models.extend(sorted(set(summary.model).difference(models)))
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.4), layout="constrained")
    colors = ["#2563eb", "#0f766e", "#a855f7", "#d97706"]
    width = 0.8 / len(directions)
    x = np.arange(len(models))
    for ax, (measure, (label, factor)) in zip(axes.flat, MEASURES.items()):
        any_measured = False
        for index, (source, target) in enumerate(directions):
            values = summary.loc[(summary.source == source) & (summary.target == target)].set_index("model")
            means = values.reindex(models)[f"{measure}_mean"].to_numpy(dtype=float) * factor
            stds = values.reindex(models)[f"{measure}_std"].to_numpy(dtype=float) * factor
            valid = np.isfinite(means)
            any_measured |= valid.any()
            offset = (index - (len(directions) - 1) / 2) * width
            ax.bar(
                (x + offset)[valid], means[valid], width,
                yerr=np.nan_to_num(stds[valid], nan=0), capsize=3,
                color=colors[index % len(colors)],
                label=_direction(source, target, synthetic),
            )
        ax.set_ylabel(label)
        ax.set_xticks(x, models)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.18)
        ax.set_axisbelow(True)
        ax.set_ylim(bottom=0)
        if not any_measured:
            ax.text(0.5, 0.5, "Not measured", transform=ax.transAxes, ha="center", va="center")
    axes.flat[5].axis("off")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    axes.flat[5].legend(handles, labels, loc="upper left", frameon=False, title="Train → test")
    axes.flat[5].text(
        0, 0.55,
        "Bars: mean across seeds\nWhiskers: sample standard deviation\n"
        "One seed: SD is unavailable\n\nRF: Random Forest\nHGB: HistGradientBoosting\nLR: Logistic Regression",
        transform=axes.flat[5].transAxes, fontsize=10, va="top", linespacing=1.6,
    )
    config = summary.iloc[0]
    prefix = "SYNTHETIC DEMO — " if synthetic else ""
    fig.suptitle(
        f"{prefix}Model performance comparison\n"
        f"{config.scenario} evaluation · {config.k} features · {config.operating_point}",
        fontsize=16,
    )
    return _save_figure(fig, out / "model_comparison")


def _confusion_figures(selected: pd.DataFrame, metadata: dict, out: Path) -> list[str]:
    synthetic = metadata["data_mode"] == "synthetic_demo"
    paths = []
    for (source, target, seed), rows in selected.groupby(["source", "target", "seed"], sort=True):
        order = {name: i for i, name in enumerate(MODEL_ORDER)}
        rows = rows.assign(_order=rows.model.map(order).fillna(99)).sort_values("_order")
        fig, axes = plt.subplots(1, len(rows), figsize=(4.5 * len(rows), 4.5), squeeze=False, layout="constrained")
        for ax, (_, row) in zip(axes.flat, rows.iterrows()):
            counts = np.array([[row.tn, row.fp], [row.fn, row.tp]], dtype=int)
            totals = counts.sum(axis=1, keepdims=True)
            percentages = np.divide(counts, totals, out=np.zeros_like(counts, dtype=float), where=totals != 0)
            ax.imshow(percentages, cmap="Blues", vmin=0, vmax=1)
            for (y, x), count in np.ndenumerate(counts):
                percent_text = f"{percentages[y, x]:.1%}" if totals[y, 0] else "n/a"
                ax.text(x, y, f"{count:,}\n({percent_text})", ha="center", va="center", color="white" if percentages[y, x] > 0.5 else "#172554", fontsize=12)
            ax.set_xticks([0, 1], ["Benign", "Malicious"])
            ax.set_yticks([0, 1], ["Benign", "Malicious"])
            ax.set_xlabel("Predicted class")
            ax.set_ylabel("Actual class")
            ax.set_title(f"{MODEL_NAMES.get(row.model, row.model)}\nn={int(row.n):,}", fontsize=11)
        prefix = "SYNTHETIC DEMO — " if synthetic else ""
        fig.suptitle(
            f"{prefix}{_direction(source, target, synthetic)} · seed {seed}\n"
            f"Counts and percentage within each actual class · {rows.iloc[0].operating_point}",
            fontsize=13,
        )
        paths.extend(_save_figure(fig, out / f"confusion_{source}_to_{target}_seed_{seed}"))
    return paths


def _format_stat(row: pd.Series, measure: str, multiplier: float = 1) -> str:
    mean = row.get(f"{measure}_mean", float("nan"))
    std = row.get(f"{measure}_std", float("nan"))
    if pd.isna(mean):
        return "not measured"
    formatted = f"{mean * multiplier:.3f}"
    return f"{formatted} ± {std * multiplier:.3f}" if pd.notna(std) else f"{formatted} (SD n/a)"


def _write_results_draft(summary: pd.DataFrame, selected: pd.DataFrame, metadata: dict, out: Path) -> str:
    synthetic = metadata["data_mode"] == "synthetic_demo"
    first = summary.iloc[0]
    lines = ["# Network intrusion detection — measured results", ""]
    if synthetic:
        lines += [
            "> **SYNTHETIC DEMO — NOT CIC BENCHMARK RESULTS.** These measurements validate the implementation on generated data. Do not use them as evidence of real network intrusion detection effectiveness.",
            "",
            "The output codes `2017` and `2018` represent synthetic domains A and B in this run; no CIC traffic was evaluated.",
        ]
    else:
        lines += [
            "These results were computed from the supplied benchmark CSV files. Dataset coverage is limited to the files and sampled rows recorded in `metadata.json`; this report does not certify that the complete official releases were used.",
        ]
    lines += [
        "", "## Evaluation configuration", "",
        f"- Scenario: `{first.scenario}`; selected feature count: {int(first.k)}; decision rule: `{first.operating_point}`.",
        f"- Seeds included: {', '.join(str(value) for value in sorted(selected.seed.unique()))}.",
        "- Source capture files are separated into training, validation, and internal test groups. The external test uses the other domain after removing feature-vector overlap with the source domain.",
        "- Feature selection, imputation, and scaling are fitted using source training data. The `source_fpr_1pct` rule selects its threshold on source validation data; it does not guarantee a 1% false positive rate on the external test.",
    ]
    if not synthetic:
        cap = metadata.get("cap_per_file", "unrecorded")
        lines.append(f"- Uniform sampling cap: {cap} valid rows per input CSV. This is a per-file cap, not a per-class cap; rare attacks may be absent after sampling.")
        files = metadata.get("files", {})
        for domain, entries in files.items():
            sampled = sum(entry.get("sampled", 0) for entry in entries)
            lines.append(f"- Domain {domain}: {len(entries)} input CSV files; {sampled:,} sampled rows before duplicate/conflict cleaning.")
    lines += [
        "", "## Model comparison", "",
        "Values are the mean ± sample standard deviation across seeds. With one seed, standard deviation is unavailable. These are descriptive repeated-run statistics, not confidence intervals or independent replicated traffic samples.",
        "",
        "| Train → test | Model | Seeds | Accuracy (%) | F1 (%) | FPR (%) | p95 latency (ms) | Model size (KiB) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for _, row in summary.iterrows():
        lines.append("| " + " | ".join([
            _direction(row.source, row.target, synthetic),
            MODEL_NAMES.get(row.model, row.model), str(int(row.seeds)),
            *[_format_stat(row, measure, multiplier) for measure, (_, multiplier) in MEASURES.items()],
        ]) + " |")
    lines += [
        "", "## Interpretation limits", "",
        "Accuracy must be read alongside F1, recall, and false positive rate because benign and malicious flow counts may be unequal. The CSV comparison also includes precision, recall, average precision, ROC AUC, and fit time when those measurements are present.",
        "",
        "Latency measures only local model-pipeline inference, including its imputer and scaler. It excludes packet capture, feature extraction, file I/O, dashboard rendering, and network overhead. Model size is serialized artifact size, not runtime RAM. If latency was skipped, it is reported as not measured.",
        "",
        "Confusion matrices are exported separately for every selected direction and seed. Counts are never summed across seeds because repeated runs can evaluate the same flows. Matrix percentages are normalized within the actual class.",
        "",
        "Review original dataset versions, feature units, attack-label distributions, sampling sensitivity, and capture-group composition before making a research claim. Cross-dataset results estimate transfer under these recorded conditions; they do not establish live-deployment performance or coverage of unseen attack types.",
        "", "## Generated artifacts", "",
        "- `comparison.csv`: numeric descriptive results and evaluation sample-size ranges.",
        "- `model_comparison.png` and `.pdf`: comparison figures with seed variability.",
        "- `confusion_<source>_to_<target>_seed_<seed>.png` and `.pdf`: separate measured confusion matrices.",
        "- Parent `metrics.csv` and `metadata.json`: individual evaluations, environment, file provenance, and split audit.",
        "",
    ]
    path = out / "research_results.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return str(path)


def generate_reports(
    results_dir: str | Path,
    output_dir: str | Path | None = None,
    k: int = 12,
    operating_point: str = "fixed",
    scenario: str = "external",
) -> dict:
    """Create figures, comparison CSV and an evidence-labeled Markdown draft."""
    metrics, metadata = load_results(results_dir)
    selected = select_results(metrics, k=k, operating_point=operating_point, scenario=scenario)
    summary = summarize_results(selected)
    out = Path(output_dir) if output_dir is not None else Path(results_dir) / "reports"
    out.mkdir(parents=True, exist_ok=True)
    comparison_path = out / "comparison.csv"
    summary.to_csv(comparison_path, index=False)
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10, "pdf.fonttype": 42}):
        comparison_figures = _comparison_figure(summary, metadata, out)
        confusion_figures = _confusion_figures(selected, metadata, out)
    draft = _write_results_draft(summary, selected, metadata, out)
    manifest = {"source_hashes": {
        filename: hashlib.sha256((Path(results_dir) / filename).read_bytes()).hexdigest()
        for filename in ["metrics.csv", "metadata.json"]
    }, "k": k, "operating_point": operating_point, "scenario": scenario}
    (out / "report_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {
        "comparison_csv": str(comparison_path),
        "comparison_figures": comparison_figures,
        "confusion_figures": confusion_figures,
        "research_results": draft,
        "data_mode": metadata["data_mode"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", required=True, help="Experiment output directory")
    parser.add_argument("--out", help="Output directory (default: <results>/reports)")
    parser.add_argument("--k", type=int, default=12, help="Feature count to compare")
    parser.add_argument("--operating-point", default="fixed", choices=["fixed", "source_fpr_1pct"])
    parser.add_argument("--scenario", default="external", choices=["external", "internal"])
    args = parser.parse_args()
    try:
        outputs = generate_reports(args.results, args.out, args.k, args.operating_point, args.scenario)
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as error:
        parser.exit(1, f"Report generation failed: {error}\n")
    print(f"Wrote reports to {Path(outputs['research_results']).parent}; mode={outputs['data_mode']}")


if __name__ == "__main__":
    main()
