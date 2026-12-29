"""Eirene temsilcisinin ölümünde açık bir F₂ dolgu zinciri bul ve çizime hazırla."""

from itertools import combinations
import numpy as np
from topology import density_matrix


def filling(edges, matrix, death):
    """Ölüm eşiğinde ∂₂ c = z denklemini F₂ üzerinde çöz."""
    support = sorted({v for edge in edges for v in edge})
    others = sorted(set(range(len(matrix))) - set(support),
                    key=lambda v: (-np.sum(matrix[v, support] <= death),
                                   np.mean(matrix[v, support]), v))
    for size in sorted(set([0, 4, 12, 32, len(others)])):
        nodes = support + others[:size]
        pairs = [tuple(sorted(e)) for e in combinations(nodes, 2) if matrix[e] <= death]
        index = {e: i for i, e in enumerate(pairs)}
        target = sum(1 << index[tuple(sorted(e))] for e in edges)
        # Sütunlar ve dolgu zincirleri bit dizileriyle gösterilir; toplam XOR.
        basis, triangles, witness = {}, [], 0
        for triple in combinations(nodes, 3):
            boundary = [tuple(sorted(e)) for e in combinations(triple, 2)]
            if not all(e in index for e in boundary):
                continue
            column = sum(1 << index[e] for e in boundary)
            chain = 1 << len(triangles)
            triangles.append(triple)
            while column and column.bit_length() in basis:
                old, previous = basis[column.bit_length()]
                column ^= old
                chain ^= previous
            if column:
                basis[column.bit_length()] = (column, chain)
            while target and target.bit_length() in basis:
                old, previous = basis[target.bit_length()]
                target ^= old
                witness ^= previous
            if not target:
                return [list(t) for k, t in enumerate(triangles) if witness >> k & 1]
    raise ValueError("Temsilci, bildirilen ölümde üçgen sınırlarıyla doldurulamadı.")


def prepare_view(run):
    """Aynı köşeleri üç eşikte tut; ek dolgu köşelerini açıkça kaydet."""
    bars, edges = run["bars"][1], run["cycle"]
    if not len(bars):
        return None
    birth, death = bars[np.argmax(np.diff(bars, axis=1).ravel())]
    matrix = density_matrix(run["points"])
    triangles = filling(edges, matrix, death)
    nodes = sorted({v for edge in edges for v in edge})
    adjacent = {v: [] for v in nodes}
    for u, v in edges:
        adjacent[u].append(v)
        adjacent[v].append(u)
    ordered = [nodes[0]]
    while len(ordered) < len(nodes):
        choices = sorted(set(adjacent[ordered[-1]]) - set(ordered))
        if not choices:
            break
        ordered.append(choices[0])
    if len(ordered) == len(nodes) and all(len(adjacent[v]) == 2 for v in nodes):
        nodes = ordered
    extra = sorted({v for t in triangles for v in t} - set(nodes))
    angle = np.linspace(np.pi / 2, np.pi / 2 - 2 * np.pi, len(nodes), endpoint=False)
    positions = np.column_stack((np.cos(angle), np.sin(angle))).tolist()
    for i in range(len(extra)):
        angle = i * np.pi * (3 - np.sqrt(5))
        radius = 0 if len(extra) == 1 else .58 * np.sqrt((i + .5) / len(extra))
        positions.append([radius * np.cos(angle), radius * np.sin(angle)])
    order = nodes + extra
    lookup = {v: k for k, v in enumerate(order)}
    cycle = {tuple(sorted(e)) for e in edges}
    return {"label": run["label"], "seed": run["seed"], "birth": float(birth),
            "death": float(death), "before": float(np.nextafter(birth, -np.inf)),
            "positions": positions, "nodes": order, "cycle_nodes": len(nodes),
            "source_rows": [int(run["source_rows"][v]) for v in order],
            "edges": [[lookup[u], lookup[v], float(matrix[u, v]), tuple(sorted((u, v))) in cycle]
                      for u, v in combinations(order, 2)],
            "triangles": [[*[lookup[v] for v in t], float(max(matrix[e] for e in combinations(t, 2)))]
                          for t in triangles]}
