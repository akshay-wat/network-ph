"""Bağlı uzaklıklar, veri temizleme ve kayıtlı sonuçlar için anlamlı kontroller."""

from pathlib import Path
import tempfile
import unittest
import numpy as np
import pandas as pd

from data import RAW, load_flows, samples
from results import read_results
from topology import betti, density_matrix


class PipelineTests(unittest.TestCase):
    def test_tied_edges(self):
        matrix = density_matrix([[0, 0], [1, 0], [1, 1], [0, 1]])
        self.assertEqual(matrix[0, 1], 4 / 6)
        self.assertEqual(matrix[0, 2], 1)
        np.testing.assert_array_equal(np.diag(matrix), 0)
        np.testing.assert_array_equal(betti([[4 / 6, 1]], np.array([0, 4 / 6, 1])), [0, 1, 0])

    def test_cleaning(self):
        frame = pd.DataFrame(np.ones((9, len(RAW))), columns=RAW)
        frame[" Label"] = ["BENIGN"] * 4 + ["DoS Hulk"] * 4 + ["Other"]
        frame.loc[0, RAW[0]] = np.inf
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "flows.csv"
            frame.to_csv(path, index=False)
            values, labels, rows, metadata = load_flows(path)
        self.assertEqual(metadata["invalid_selected_rows"], 1)
        self.assertEqual(len(values), 7)
        self.assertEqual(rows[0], 3)
        with self.assertRaises(ValueError):
            samples(values, labels, rows, 4, [11])

    def test_shared_scaling(self):
        values = np.arange(40).reshape(8, 5)
        runs, _ = samples(values, np.repeat(["BENIGN", "DoS Hulk"], 4), np.arange(8), 4, [11, 22])
        points = np.vstack([r["points"] for r in runs[:2]])
        np.testing.assert_allclose(points.mean(0), 0, atol=1e-14)
        np.testing.assert_allclose(points.var(0), 1, atol=1e-14)

    def test_saved_results(self):
        directory = Path(__file__).resolve().parents[1] / "results/original"
        runs, metadata = read_results(directory)
        summary = pd.read_csv(directory / "summary.csv", float_precision="round_trip")
        self.assertEqual(len(runs), 10)
        self.assertFalse(metadata["synthetic"])
        for run in runs:
            bars = run["bars"][1]
            row = summary[(summary.label == run["label"]) & (summary.seed == run["seed"])].iloc[0]
            self.assertAlmostEqual(np.diff(bars, axis=1).sum(), row.h1_area)
            self.assertEqual(len(bars), row.h1_count)
            matrix = density_matrix(run["points"])
            edges = np.asarray(run["cycle"])
            birth = bars[np.argmax(np.diff(bars, axis=1)), 0]
            self.assertTrue(np.all(matrix[edges[:, 0], edges[:, 1]] <= birth))
            self.assertTrue(np.all(np.bincount(edges.ravel()) % 2 == 0))
            self.assertEqual(betti(run["bars"][0], np.array([1]))[0], 1)
            self.assertEqual(betti(bars, np.array([1]))[0], 0)


if __name__ == "__main__":
    unittest.main()
