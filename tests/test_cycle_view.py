"""Her gösterilen dolgunun sınırını ve eşiklerini bağımsız olarak denetle."""

from itertools import combinations
from pathlib import Path
import unittest
import numpy as np
from cycle_view import prepare_view
from results import read_results


class FillingTests(unittest.TestCase):
    def test_all_eirene_fillings(self):
        source = Path(__file__).resolve().parents[1] / "results/eirene"
        runs, metadata = read_results(source)
        self.assertEqual(metadata["backend"], "eirene")
        for run in runs:
            view = prepare_view(run)
            boundary = set()
            for a, b, c, weight in view["triangles"]:
                self.assertLessEqual(weight, view["death"])
                boundary ^= {tuple(sorted(e)) for e in combinations([a,b,c],2)}
            expected = {tuple(sorted((a,b))) for a,b,w,selected in view["edges"] if selected}
            self.assertEqual(boundary, expected)
            self.assertEqual(max(t[3] for t in view["triangles"]), view["death"])
            self.assertLess(view["before"], view["birth"])
            self.assertTrue(all(w <= view["birth"] for a,b,w,selected in view["edges"] if selected))


if __name__ == "__main__":
    unittest.main()
