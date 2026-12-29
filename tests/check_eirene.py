"""Eirene köprüsünü bilinen kare, dolu üçgen ve eş noktalarla doğrula."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from topology import density_matrix, eirene_batch

square = density_matrix([[0, 0], [1, 0], [1, 1], [0, 1]])
cases = [square, density_matrix(np.eye(3)), density_matrix(np.zeros((5, 2)))]
results, version = eirene_batch(cases)
bars, edges = results[0]
np.testing.assert_allclose(bars[1], [[4 / 6, 1]])
assert len(bars[0]) == 4
assert np.isinf(bars[0][:, 1]).sum() == 1
assert len(edges) == 4 and set(np.asarray(edges).ravel()) == {0, 1, 2, 3}
assert all(square[u, v] == 4 / 6 for u, v in edges)
assert all(len(result[0][1]) == 0 for result in results[1:])
print(f"Passed square, triangle and tied-point checks: {version}")
