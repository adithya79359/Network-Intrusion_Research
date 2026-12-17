"""Checks for report provenance and avoiding misleading result aggregation."""

import json
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from reporting import generate_reports, load_results, select_results, summarize_results


def metrics_frame():
    rows = []
    for seed, accuracy in [(42, 0.8), (43, 0.9)]:
        for scenario, target in [("external", "2018"), ("internal", "2017")]:
            for k in (6, 12):
                for mode in ("fixed", "source_fpr_1pct"):
                    rows.append(dict(
                        data_mode="synthetic_demo", source="2017", target=target,
                        seed=seed, scenario=scenario, model="RF", k=k,
                        operating_point=mode, n=10, tn=7, fp=1, fn=1, tp=1,
                        accuracy=accuracy, f1=0.5, fpr=0.125,
                        single_p95_ms=2.0, serialized_kib=50.0,
                    ))
    return pd.DataFrame(rows)


class ReportingTests(unittest.TestCase):
    def test_selection_does_not_mix_operating_points_or_feature_counts(self):
        selected = select_results(metrics_frame())
        self.assertEqual(len(selected), 2)
        self.assertEqual(set(selected.k), {12})
        self.assertEqual(set(selected.operating_point), {"fixed"})
        self.assertEqual(set(selected.scenario), {"external"})
        with self.assertRaisesRegex(ValueError, "No evaluations match"):
            select_results(metrics_frame(), k=99)

    def test_summary_uses_seed_statistics_without_pooling_flow_counts(self):
        selected = select_results(metrics_frame())
        summary = summarize_results(selected)
        self.assertEqual(len(summary), 1)
        self.assertAlmostEqual(summary.iloc[0].accuracy_mean, 0.85)
        self.assertAlmostEqual(summary.iloc[0].accuracy_std, 0.07071067811865475)
        self.assertEqual(summary.iloc[0].seeds, 2)
        self.assertEqual(summary.iloc[0].n_min, 10)
        self.assertNotIn("tp", summary)

    def test_single_seed_has_no_invented_standard_deviation(self):
        selected = select_results(metrics_frame())
        summary = summarize_results(selected.loc[selected.seed == 42])
        self.assertTrue(pd.isna(summary.iloc[0].accuracy_std))

    def test_loader_rejects_provenance_mismatch_duplicate_rows_and_bad_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            frame = metrics_frame()
            frame.to_csv(root / "metrics.csv", index=False)
            (root / "metadata.json").write_text(json.dumps({"data_mode": "benchmark_csv"}))
            with self.assertRaisesRegex(ValueError, "same single data mode"):
                load_results(root)
            (root / "metadata.json").write_text(json.dumps({"data_mode": "synthetic_demo"}))
            pd.concat([frame, frame.iloc[:1]]).to_csv(root / "metrics.csv", index=False)
            with self.assertRaisesRegex(ValueError, "Duplicate evaluation"):
                load_results(root)
            frame.loc[0, "tp"] = 2
            frame.to_csv(root / "metrics.csv", index=False)
            with self.assertRaisesRegex(ValueError, "do not sum"):
                load_results(root)

    def test_generated_report_labels_demo_and_separates_seed_matrices(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            metrics_frame().to_csv(root / "metrics.csv", index=False)
            (root / "metadata.json").write_text(json.dumps({"data_mode": "synthetic_demo"}))
            artifacts = generate_reports(root)
            draft = Path(artifacts["research_results"]).read_text(encoding="utf-8")
            self.assertIn("SYNTHETIC DEMO — NOT CIC BENCHMARK RESULTS", draft)
            self.assertIn("synthetic A → synthetic B", draft)
            self.assertEqual(len(artifacts["confusion_figures"]), 4)
            self.assertTrue(all(Path(path).stat().st_size > 1000 for path in artifacts["confusion_figures"]))
            self.assertTrue(any("seed_42" in path for path in artifacts["confusion_figures"]))
            self.assertTrue(any("seed_43" in path for path in artifacts["confusion_figures"]))


if __name__ == "__main__":
    unittest.main()
