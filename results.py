"""Kayıtlı örnekler ve kalıcılık aralıkları."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from data import FEATURES, LABELS


def read_results(directory, include_bars=True):
    """CSV satır sırasını koru: çevrim indisleri bu sıraya bağlıdır."""
    directory = Path(directory)
    metadata = json.loads((directory / "provenance.json").read_text(encoding="utf-8"))
    points = pd.read_csv(directory / "sampled_points.csv", float_precision="round_trip")
    intervals = pd.read_csv(directory / "intervals.csv", float_precision="round_trip") if include_bars else None
    cycles = {(r["label"], r["seed"]): r["edges"] for r in json.loads(
        (directory / "cycles.json").read_text(encoding="utf-8"))} if include_bars else {}
    runs = []
    for seed in metadata["seeds"]:
        for label in LABELS:
            group = points[(points.label == label) & (points.seed == seed)]
            values = group[list(FEATURES)].to_numpy()
            if len(values) != metadata["n_per_class"] or not np.isfinite(values).all():
                raise ValueError(f"Eksik veya geçersiz örnek: {label}, {seed}")
            item = {"label": label, "seed": seed, "points": values,
                    "source_rows": group.source_row.to_numpy()}
            if include_bars:
                subset = intervals[(intervals.label == label) & (intervals.seed == seed)]
                item["bars"] = {d: subset.loc[subset.dim == d, ["birth", "death"]].to_numpy()
                                for d in (0, 1)}
                for d, bars in item["bars"].items():
                    if (not np.isfinite(bars[:, 0]).all() or np.isnan(bars).any()
                            or (bars[:, 1] <= bars[:, 0]).any()
                            or (bars[:, 0] < 0).any() or (bars[:, 0] > 1).any()
                            or (d == 1 and not np.isfinite(bars).all())):
                        raise ValueError("Geçersiz kalıcılık aralığı.")
                if len(item["bars"][0]) != len(values):
                    raise ValueError("H0 aralık sayısı, örnek sayısıyla uyuşmuyor.")
                item["cycle"] = cycles.get((label, seed), [])
                edges = np.asarray(item["cycle"], dtype=int).reshape(-1, 2)
                if edges.size and ((edges < 0).any() or (edges >= len(values)).any()):
                    raise ValueError("Çevrim köşe indisi örnek aralığının dışında.")
            runs.append(item)
    return runs, metadata
