"""Kenar yoğunluğu filtrasyonu ve F₂ üzerinde H₀/H₁ hesabı."""

from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from scipy.spatial.distance import pdist, squareform


def density_matrix(points):
    """Eşit uzaklıkları birlikte ekle; köşegen sıfır kalsın."""
    distances = pdist(points)
    if len(distances) == 0 or not np.isfinite(distances).all():
        raise ValueError("En az iki sonlu nokta gerekir.")
    ranks = np.searchsorted(np.sort(distances), distances, side="right")
    return squareform(ranks / len(distances))


def betti(bars, grid):
    """Doğum dahil, ölüm hariç: [b, d)."""
    bars = np.asarray(bars).reshape(-1, 2)
    return ((bars[:, :1] <= grid) & (grid < bars[:, 1:])).sum(axis=0)


def simplify_cycle(edges, matrix, birth):
    """Doğumda mevcut üçgen sınırları ekleyerek aynı sınıfı kısalt."""
    edges = {tuple(sorted(edge)) for edge in edges}
    while True:
        adjacent = {}
        for u, v in sorted(edges):
            adjacent.setdefault(u, []).append(v)
            adjacent.setdefault(v, []).append(u)
        replacement = None
        for u, neighbors in adjacent.items():
            for i, v in enumerate(neighbors):
                for w in neighbors[i + 1:]:
                    if matrix[v, w] <= birth:
                        replacement = {tuple(sorted(e)) for e in ((u, v), (u, w), (v, w))}
                        break
                if replacement:
                    break
            if replacement:
                break
        if not replacement:
            return sorted(edges)
        edges ^= replacement


def eirene_batch(matrices, julia="julia"):
    """Tüm matrisleri tek Julia sürecinde hesapla; eksik Julia'yı gizleme."""
    executable = shutil.which(julia)
    if not executable:
        raise RuntimeError("Julia bulunamadi. Julia kurun veya --julia ile dosya yolunu verin.")
    project = Path(__file__).resolve().parent / "julia"
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        for k, matrix in enumerate(matrices):
            np.savetxt(path / f"{k}.csv", matrix, delimiter=",")
        subprocess.run([executable, f"--project={project}", str(project / "compute.jl"),
                        str(path), str(len(matrices))], check=True)
        results = []
        for k in range(len(matrices)):
            bars = {}
            for d in (0, 1):
                file = path / f"{k}_h{d}.csv"
                bars[d] = (np.loadtxt(file, delimiter=",", ndmin=2).reshape(-1, 2)
                           if file.stat().st_size else np.empty((0, 2)))
            edge_file = path / f"{k}_cycle.csv"
            edges = (np.loadtxt(edge_file, delimiter=",", dtype=int, ndmin=2) - 1
                     if edge_file.stat().st_size else np.empty((0, 2), dtype=int))
            results.append((bars, edges.tolist()))
        version = (path / "version.txt").read_text().strip()
    return results, version
