"""AI Network Intrusion Detection — offline flow classification dashboard."""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from dashboard_data import (
    MODEL_NAMES, discover_runs, display_flows, load_trusted_model,
    predict_flows, read_flow_csv, read_run, select_predictions, validate_artifact,
)

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="AI Network Intrusion Detection", page_icon="🛡️", layout="wide")
st.markdown("""<style>
.block-container {padding-top: 2.4rem; padding-bottom: 3rem; max-width: 1500px;}
h1 {letter-spacing: -.045em; font-weight: 750 !important;}
h2, h3 {letter-spacing: -.025em;}
[data-testid="stMetric"] {background: white; border: 1px solid #e1e8f0;
    border-radius: 14px; padding: 1.15rem 1.3rem; border-top: 3px solid #0d9488;}
[data-testid="stMetricLabel"] {color: #62748a;}
[data-testid="stMetricValue"] {font-weight: 700; letter-spacing: -.04em;}
[data-testid="stSidebar"] {border-right: 1px solid #e1e8f0;}
.eyebrow {font-size: .76rem; font-weight: 700; letter-spacing: .15em; color: #0d9488;}
.intro {color: #62748a; font-size: 1.05rem; margin-bottom: 1.4rem;}
</style>""", unsafe_allow_html=True)


@st.cache_data
def cached_run(path, stamp, meta_stamp):
    return read_run(Path(path))


@st.cache_data
def cached_predictions(path, stamp, selection):
    return select_predictions(Path(path), pd.Series(selection))


@st.cache_resource
def cached_model(path, stamp):
    return load_trusted_model(Path(path))


def flow_table(predictions, key):
    status = st.radio("Show traffic", ["All flows", "Alerts only", "Safe only"], horizontal=True, key=key)
    visible = predictions
    if status != "All flows":
        visible = predictions.loc[predictions.prediction.eq(int(status == "Alerts only"))]
    table = display_flows(visible)
    st.dataframe(table, hide_index=True, width="stretch", height=330,
                 column_config={"Attack score": st.column_config.ProgressColumn(
                     "Attack score", min_value=0, max_value=1, format="%.3f")})
    st.caption(f"Showing {len(table):,} flows. Attack scores are model outputs, not calibrated risk probabilities.")
    st.download_button("Download these predictions", table.to_csv(index=False),
                       file_name="traffic_predictions.csv", mime="text/csv", key=f"download_{key}")


def confusion_plot(row):
    matrix = np.array([[row.tn, row.fp], [row.fn, row.tp]], dtype=int)
    fig, ax = plt.subplots(figsize=(4.3, 2.6), layout="constrained")
    fig.patch.set_alpha(0)
    ax.imshow(matrix, cmap="GnBu")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{matrix[i, j]:,}", ha="center", va="center", fontsize=14,
                    color="white" if matrix[i, j] > matrix.max() * .55 else "#142b43")
    ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Benign", "Malicious"],
           yticklabels=["Benign", "Malicious"], xlabel="Predicted label", ylabel="Actual label")
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    st.pyplot(fig, width="stretch")
    plt.close(fig)


with st.sidebar:
    st.markdown("### 🛡️ NETWORK INTELLIGENCE")
    st.caption("Offline intrusion detection workspace")
    st.divider()
    runs = discover_runs(ROOT)
    if not runs:
        st.info("Create your first experiment using the command on the main page.")
        folder = None
    else:
        folder = st.selectbox("Experiment", runs, format_func=lambda p: p.name.replace("_", " ").title())

st.markdown('<div class="eyebrow">SECURITY ANALYTICS / FLOW CLASSIFICATION</div>', unsafe_allow_html=True)
st.title("AI Network Intrusion Detection")
st.markdown('<div class="intro">Explore network traffic, compare detection models, and investigate suspicious flows.</div>', unsafe_allow_html=True)

if folder is None:
    st.info("Run the demo once to train the models and create the dashboard results.")
    st.code("python experiment.py --demo --seeds 42 --out demo_results\npython reporting.py --results demo_results")
    st.stop()

try:
    metrics, metadata = cached_run(str(folder), (folder / "metrics.csv").stat().st_mtime_ns,
                                  (folder / "metadata.json").stat().st_mtime_ns)
except (ValueError, OSError, KeyError) as exc:
    st.error(f"Cannot open this experiment: {exc}")
    st.stop()

is_demo = metadata["data_mode"] == "synthetic_demo"
if is_demo:
    st.warning("DEMO · Synthetic traffic. These measured demo results are not CIC-IDS benchmark results or evidence of real-world detection accuracy.")
else:
    st.info("BENCHMARK CSV RUN · Results reflect the supplied capture files and sampling limits. Review provenance before using them in your paper.")

with st.sidebar:
    source = st.selectbox("Training dataset", sorted(metrics.source.unique()),
                          format_func=lambda s: f"Synthetic {'A' if s == '2017' else 'B'} ({s} slot)" if is_demo else f"CIC {s}")
    scenario = st.selectbox("Evaluation", [s for s in ["external", "internal"] if s in metrics.scenario.unique()],
                            format_func=lambda s: "Cross-dataset test" if s == "external" else "Held-out capture test")
    source_metrics = metrics.loc[metrics.source.eq(source) & metrics.scenario.eq(scenario)]
    k = st.selectbox("Features", sorted(source_metrics.k.unique(), reverse=True))
    seed = st.selectbox("Experiment seed", sorted(source_metrics.seed.unique()))
    op = st.selectbox("Decision rule", list(source_metrics.operating_point.unique()),
                      format_func=lambda v: "Fixed threshold · 0.50" if v == "fixed" else "Source validation FPR ≤ 1%")
    selected = source_metrics.loc[source_metrics.k.eq(k) & source_metrics.seed.eq(seed) & source_metrics.operating_point.eq(op)]
    if selected.empty:
        st.error("This combination was not evaluated.")
        st.stop()
    model_name = st.selectbox("Detection model", sorted(selected.model.unique(), key=lambda m: ["RF", "HGB", "LR"].index(m)),
                              format_func=lambda m: MODEL_NAMES.get(m, m))
    st.divider()
    st.caption("CSV-based analysis • Binary classification\n\nLive packet capture is not enabled.")

row = selected.loc[selected.model.eq(model_name)].iloc[0]
overview, analyze, research = st.tabs(["Traffic overview", "Analyze a CSV", "Research & exports"])

with overview:
    st.caption(f"{MODEL_NAMES[model_name]} · {int(k)} features · seed {int(seed)} · "
               f"{'synthetic ' if is_demo else ''}{source} → {row.target} · {scenario} evaluation")
    a, b, c, d = st.columns(4)
    a.metric("Total network flows", f"{int(row.n):,}")
    b.metric("Predicted normal", f"{int(row.tn + row.fn):,}")
    c.metric("Predicted malicious", f"{int(row.tp + row.fp):,}")
    d.metric("Detection accuracy", f"{row.accuracy:.1%}")
    st.caption("Counts summarize predictions across the selected evaluation; accuracy compares them with its known labels.")
    left, right = st.columns([1.25, 1], gap="large")
    with left:
        st.subheader("Model performance comparison")
        st.caption("Accuracy on the same test flows and decision rule")
        for _, candidate in selected.sort_values("accuracy", ascending=False).iterrows():
            st.markdown(f"**{MODEL_NAMES.get(candidate.model, candidate.model)}** — {candidate.accuracy:.2%}")
            st.progress(float(candidate.accuracy))
        st.caption(f"Selected model: F1 {row.f1:.3f} · false positive rate {row.fpr:.2%}")
    with right:
        st.subheader("Detection breakdown")
        confusion_plot(row)
    st.subheader("Network traffic analysis")
    predictions_path = folder / "predictions.csv"
    if predictions_path.exists():
        keys = ["seed", "source", "target", "scenario", "model", "k", "operating_point", "data_mode", "threshold"]
        if "prediction_preview_rows" in row:
            keys.append("prediction_preview_rows")
        try:
            predictions = cached_predictions(str(folder), predictions_path.stat().st_mtime_ns, {key: row[key] for key in keys})
        except (ValueError, KeyError, OSError) as exc:
            st.error(f"Cannot open this flow preview: {exc}")
            predictions = pd.DataFrame()
        if len(predictions):
            st.caption(f"Saved preview of {len(predictions):,} / {int(row.n):,} evaluated flows. Summary cards use all evaluated flows.")
            flow_table(predictions, "overview_status")
        else:
            st.info("No flow preview was saved for this evaluation.")
    else:
        st.info("Re-run experiment.py to save individual flow predictions for this result folder.")

with analyze:
    st.subheader("Analyze network flow features")
    st.write("Upload a CICFlowMeter CSV to classify its flows with the selected model. Labels are optional.")
    artifact_path = folder / f"model_{source}_{int(seed)}_{model_name}_{int(k)}.pkl"
    if not artifact_path.exists():
        st.info("This experiment has no saved model. Run experiment.py to enable CSV analysis.")
    else:
        try:
            artifact = cached_model(str(artifact_path), artifact_path.stat().st_mtime_ns)
            validate_artifact(artifact, row, metadata)
        except Exception as exc:
            st.error(f"Cannot load the local model: {exc}")
            artifact = None
        if artifact is not None:
            if is_demo:
                st.warning("This model was trained on synthetic data. CSV predictions here demonstrate the workflow only.")
            cutoff = float(row.threshold)
            st.caption(f"Model: {MODEL_NAMES[model_name]} · Decision threshold: {cutoff:.6g}")
            st.download_button("Download CSV column template", pd.DataFrame(columns=artifact["features"]).to_csv(index=False),
                               file_name="network_flow_template.csv", mime="text/csv")
            example = ROOT / "examples" / "synthetic_flows.csv"
            if example.exists():
                st.download_button("Download synthetic sample", example.read_bytes(), file_name=example.name, mime="text/csv")
            with st.expander("Supported columns and input limits"):
                st.write("Use original CIC-IDS2017 / CSE-CIC-IDS2018 headers or these canonical feature names:")
                st.code(", ".join(artifact["features"]))
                st.caption("Up to 50 MB and 100,000 rows. Missing numeric cells use training-set medians. Entirely invalid rows are rejected. PCAP files must first be converted to flow features.")
            uploaded = st.file_uploader("Network flows CSV", type=["csv"])
            if st.button("Analyze traffic", type="primary", disabled=uploaded is None):
                try:
                    with st.spinner("Classifying flows…"):
                        flows = read_flow_csv(uploaded.getvalue())
                        result, imputed = predict_flows(flows, artifact, cutoff)
                    st.session_state["analysis_result"] = result
                    st.session_state["analysis_context"] = (str(artifact_path), artifact_path.stat().st_mtime_ns, cutoff, uploaded.file_id)
                    st.session_state["analysis_imputed"] = imputed
                    st.session_state["analysis_headers"] = flows.attrs.get("repeated_headers_removed", 0)
                except (ValueError, KeyError, TypeError, pd.errors.ParserError) as exc:
                    st.error(f"Cannot analyze this CSV: {exc}")
            context = (str(artifact_path), artifact_path.stat().st_mtime_ns, cutoff, uploaded.file_id if uploaded else None)
            if st.session_state.get("analysis_context") == context:
                result = st.session_state["analysis_result"]
                a, b, c = st.columns(3)
                a.metric("Uploaded flows", f"{len(result):,}")
                b.metric("Predicted normal", f"{int(result.prediction.eq(0).sum()):,}")
                c.metric("Predicted malicious", f"{int(result.prediction.sum()):,}")
                if "actual" in result:
                    st.caption(f"Accuracy against uploaded labels: {result.prediction.eq(result.actual).mean():.2%}")
                else:
                    st.caption("Accuracy is unavailable because this file contains no ground-truth labels.")
                if st.session_state["analysis_imputed"]:
                    st.info(f"Imputed {st.session_state['analysis_imputed']:,} missing or invalid numeric cells using training-set medians.")
                if st.session_state.get("analysis_headers"):
                    st.caption(f"Skipped {st.session_state['analysis_headers']:,} repeated CSV header rows.")
                flow_table(result, "upload_status")

with research:
    st.subheader("Reproducible experiment results")
    st.write("Compare all models, both training directions, feature budgets, and decision rules from this run.")
    columns = ["source", "target", "scenario", "model", "seed", "k", "operating_point", "accuracy", "f1", "fpr", "single_p95_ms", "serialized_kib"]
    st.dataframe(metrics[[c for c in columns if c in metrics]], hide_index=True, width="stretch")
    if op != "fixed":
        st.caption("The ≤1% FPR constraint is chosen on source validation data. It does not guarantee ≤1% FPR on the test dataset.")
    st.caption("Latency measures the inference pipeline only. Serialized model size is disk size, not runtime memory. Capture files are isolated within each source split; cross-year feature duplicates are excluded.")
    downloads = st.columns(3)
    for index, filename in enumerate(["metrics.csv", "summary.csv", "metadata.json"]):
        path = folder / filename
        if path.exists():
            downloads[index].download_button(f"Download {filename}", path.read_bytes(), file_name=filename)
    report_dirs = [folder / "reports", folder]
    for report_dir in report_dirs:
        manifest_path = report_dir / "report_manifest.json"
        if not manifest_path.exists():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            current = all(manifest["source_hashes"].get(filename) == hashlib.sha256((folder / filename).read_bytes()).hexdigest()
                          for filename in ["metrics.csv", "metadata.json"])
        except (ValueError, KeyError, OSError):
            current = False
        if not current:
            st.info("The exported report is from an older run. Regenerate it with the command below.")
            continue
        report = report_dir / "research_results.md"
        if report.exists():
            st.download_button("Download research results draft", report.read_bytes(), file_name=report.name)
        chart = report_dir / "model_comparison.png"
        if chart.exists():
            st.image(str(chart), caption="Generated from this run's measured results", width="stretch")
    with st.expander("Dataset provenance and split audit"):
        st.json(metadata)
    st.code(f"python reporting.py --results {folder.name}", language="bash")
