"""Scientific invariants of the offline benchmark."""
import tempfile
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

from experiment import ATTACKS, FEATURES, clean, demo, load, metrics, model, norm, resolve, split, threshold


class ExperimentTests(unittest.TestCase):
    def test_capture_groups_and_rows_are_disjoint(self):
        frame = clean(demo(101, 0, 80))
        partitions = split(frame, 42)
        for i, first in enumerate(partitions):
            self.assertEqual(first.label.nunique(), 2)
            for second in partitions[i + 1:]:
                self.assertFalse(set(first.group) & set(second.group))
                self.assertFalse(set(first.hash) & set(second.hash))
        self.assertEqual(sum(map(len, partitions)), len(frame))

    def test_duplicate_and_conflicting_labels_are_removed(self):
        frame = demo(101, 0, 10).iloc[:3].copy()
        duplicate = frame.iloc[[0]].copy()
        conflict = frame.iloc[[1]].copy()
        conflict['label'] = 1 - conflict.label
        cleaned = clean(pd.concat([frame, duplicate, conflict], ignore_index=True))
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(cleaned.attrs['cleaning_audit']['conflicting_label_rows_removed'], 2)
        self.assertEqual(cleaned.attrs['cleaning_audit']['duplicate_rows_removed'], 1)

    def test_threshold_meets_source_constraint_and_reject_all_is_finite(self):
        labels, scores = [0, 0, 1, 1], [.1, .3, .2, .9]
        cutoff = threshold(labels, scores, alpha=0)
        self.assertEqual(metrics(labels, scores, cutoff)['fp'], 0)
        cutoff = threshold([0, 1], [1., 0.], alpha=0)
        self.assertTrue(np.isfinite(cutoff))
        self.assertGreater(cutoff, 1)

    def test_duplicate_hashes_are_consistent_across_numeric_dtypes(self):
        integers = pd.DataFrame([[1] * 12], columns=FEATURES)
        integers['label'], integers['group'] = 0, 'capture'
        floats = integers.copy()
        floats[FEATURES] = floats[FEATURES].astype(float)
        self.assertEqual(clean(integers).hash.iloc[0], clean(floats).hash.iloc[0])

    def test_csv_loader_handles_repeated_headers_and_unknown_labels(self):
        with tempfile.TemporaryDirectory() as directory:
            frame = demo(101, 0, 5).iloc[:5][FEATURES].copy()
            frame['Label'] = ['BENIGN', 'DDoS', 'BENIGN', 'PortScan', 'BENIGN']
            header = pd.DataFrame([list(frame.columns)], columns=frame.columns)
            path = Path(directory) / 'capture.csv'
            pd.concat([frame, header], ignore_index=True).to_csv(path, index=False)
            loaded, audit = load(directory, cap=100, seed=42)
            self.assertEqual(len(loaded), 5)
            self.assertEqual(audit[0]['repeated_headers_removed'], 1)
            frame.loc[0, 'Label'] = 'Unknown Attack'
            frame.to_csv(path, index=False)
            with self.assertRaisesRegex(ValueError, 'unknown labels'):
                load(directory, 100, 42)

    def test_schema_ambiguity_and_unknown_model_fail(self):
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            resolve([*FEATURES, 'Flow Duration'], require_label=False)
        with self.assertRaisesRegex(ValueError, 'Unknown model'):
            model('invalid', 42)
        self.assertIn(norm('Web Attack – Brute Force'), ATTACKS)
        self.assertIn(norm('Web Attack \u00e2\u0080\u0093 XSS'), ATTACKS)


if __name__ == '__main__':
    unittest.main()
