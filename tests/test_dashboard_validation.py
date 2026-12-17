"""Reject mixed model artifacts and stale prediction previews."""
import json
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from dashboard_data import read_run, select_predictions, validate_artifact
from experiment import FEATURES


class DashboardProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.metadata = {"data_mode": "synthetic_demo", "status": "complete"}
        self.row = pd.Series({
            "data_mode": "synthetic_demo", "source": "2017", "target": "2018",
            "model": "RF", "seed": 42, "k": 12, "scenario": "external",
            "operating_point": "source_fpr_1pct", "threshold": .8,
            "features": ";".join(FEATURES), "prediction_preview_rows": 2, "n": 100,
            "accuracy": .9, "f1": .8, "fpr": .1, "tn": 75, "fp": 5, "fn": 5, "tp": 15,
        })
        self.artifact = {
            "data_mode": "synthetic_demo", "source": "2017", "model_name": "RF",
            "seed": 42, "k": 12, "features": FEATURES.copy(), "threshold": .8,
        }

    def test_model_identity_feature_order_and_rule_match(self):
        validate_artifact(self.artifact, self.row, self.metadata)
        fixed = self.row.copy()
        fixed["operating_point"], fixed["threshold"] = "fixed", .5
        validate_artifact(self.artifact, fixed, self.metadata)
        for key, value in [("source", "2018"), ("model_name", "LR"), ("seed", 43),
                           ("k", 6), ("data_mode", "benchmark_csv"), ("threshold", .7),
                           ("features", FEATURES[::-1])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_artifact({**self.artifact, key: value}, self.row, self.metadata)

    def preview(self):
        keys = ["data_mode", "source", "target", "model", "seed", "k", "scenario", "operating_point", "threshold"]
        return pd.DataFrame({**{key: self.row[key] for key in keys}, "flow_id": ["a", "b"],
                             "actual": [0, 1], "prediction": [0, 1], "probability": [.2, .9]})

    def test_preview_provenance_threshold_and_count(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "metadata.json").write_text(json.dumps(self.metadata), encoding="utf-8")
            self.preview().to_csv(folder / "predictions.csv", index=False)
            self.assertEqual(len(select_predictions(folder, self.row)), 2)
            for column, value in [("data_mode", "benchmark_csv"), ("threshold", .7),
                                  ("prediction", 0), ("flow_id", "duplicate")]:
                with self.subTest(column=column):
                    preview = self.preview()
                    preview[column] = value
                    preview.to_csv(folder / "predictions.csv", index=False)
                    with self.assertRaises(ValueError):
                        select_predictions(folder, self.row)
            self.preview().iloc[:1].to_csv(folder / "predictions.csv", index=False)
            with self.assertRaises(ValueError):
                select_predictions(folder, self.row)

    def test_required_threshold_and_legacy_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "metadata.json").write_text(json.dumps({"data_mode": "synthetic_demo"}), encoding="utf-8")
            pd.DataFrame([self.row]).to_csv(folder / "metrics.csv", index=False)
            metrics, _ = read_run(folder)
            self.assertEqual(len(metrics), 1)
            pd.DataFrame([self.row.drop("threshold")]).to_csv(folder / "metrics.csv", index=False)
            with self.assertRaises(ValueError):
                read_run(folder)


if __name__ == "__main__":
    unittest.main()
