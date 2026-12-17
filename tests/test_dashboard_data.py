import unittest

import numpy as np
import pandas as pd

from dashboard_data import display_flows, predict_flows, read_flow_csv
from experiment import FEATURES, model


class FlowInferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(8)
        cls.x = rng.uniform(0, 10, size=(100, len(FEATURES)))
        cls.y = (cls.x[:, 0] > 5).astype(int)
        pipeline = model("LR", 42).fit(cls.x, cls.y)
        cls.artifact = {"model": pipeline, "features": FEATURES, "threshold": .5,
                        "data_mode": "synthetic_demo"}

    def test_unlabeled_csv_predictions_and_threshold(self):
        frame = pd.DataFrame(self.x[:5], columns=FEATURES)
        output, missing = predict_flows(frame, self.artifact, 1.1)
        self.assertEqual(len(output), 5)
        self.assertEqual(int(output.prediction.sum()), 0)
        self.assertNotIn("actual", output)
        self.assertEqual(missing, 0)

    def test_aliases_optional_labels_and_imputation(self):
        from experiment import ALIASES
        frame = pd.DataFrame(self.x[:5].copy(), columns=[ALIASES[f][0] for f in FEATURES])
        frame.loc[0, frame.columns[0]] = np.inf
        frame[" Label"] = ["BENIGN", "DDoS", "BENIGN", "PortScan", "BENIGN"]
        output, missing = predict_flows(frame, self.artifact, .5)
        self.assertEqual(output.actual.tolist(), [0, 1, 0, 1, 0])
        self.assertEqual(missing, 1)
        self.assertIn("Status", display_flows(output))

    def test_empty_invalid_and_missing_schema_fail_clearly(self):
        with self.assertRaises(ValueError):
            read_flow_csv(b"duration\n")
        with self.assertRaises(ValueError):
            predict_flows(pd.DataFrame([[np.nan] * 12], columns=FEATURES), self.artifact, .5)
        with self.assertRaises(ValueError):
            predict_flows(pd.DataFrame({"wrong": [1]}), self.artifact, .5)

    def test_labeled_csv_round_trip(self):
        frame = pd.DataFrame(self.x[:3], columns=FEATURES)
        parsed = read_flow_csv(frame.to_csv(index=False).encode())
        np.testing.assert_allclose(parsed, frame)

    def test_concatenated_cic_exports_ignore_only_complete_headers(self):
        frame = pd.DataFrame(self.x[:2], columns=FEATURES)
        frame["Label"] = ["BENIGN", "Bot"]
        csv = frame.to_csv(index=False)
        parsed = read_flow_csv((csv + csv).encode())
        self.assertEqual(parsed.attrs["repeated_headers_removed"], 1)
        result, _ = predict_flows(parsed, self.artifact, .5)
        self.assertEqual(result.actual.tolist(), [0, 1, 0, 1])
        malformed = read_flow_csv(csv.replace("Bot", "Label").encode())
        with self.assertRaisesRegex(ValueError, "unknown labels"):
            predict_flows(malformed, self.artifact, .5)


if __name__ == "__main__":
    unittest.main()
