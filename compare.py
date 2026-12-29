"""İki çalışmanın bütün aralıklarını karşılaştır; temsilciler tek değildir."""

import argparse
import numpy as np
from results import read_results

parser = argparse.ArgumentParser(description="Compare saved samples and H0/H1 intervals")
parser.add_argument("first")
parser.add_argument("second")
args = parser.parse_args()
first, _ = read_results(args.first)
second, _ = read_results(args.second)
assert [(r["label"], r["seed"]) for r in first] == [(r["label"], r["seed"]) for r in second]
for a, b in zip(first, second):
    np.testing.assert_array_equal(a["points"], b["points"])
    np.testing.assert_array_equal(a["source_rows"], b["source_rows"])
    for dim in (0, 1):
        x = np.array(sorted(map(tuple, a["bars"][dim]))).reshape(-1, 2)
        y = np.array(sorted(map(tuple, b["bars"][dim]))).reshape(-1, 2)
        np.testing.assert_allclose(x, y, rtol=0, atol=1e-12,
                                   err_msg=f"{a['label']} seed={a['seed']} H{dim}")
print(f"Matched every H0/H1 interval in {len(first)} samples (absolute tolerance 1e-12).")
