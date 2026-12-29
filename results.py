"""Kayıtlı örnekleri oku, aralıkları doğrula ve kısa sonuç metnini yaz."""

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


def write_report(summary, metadata, out):
    """Örnekleme tekrarlarını bağımsız deney ya da başarı ölçüsü olarak sunma."""
    frame = pd.DataFrame(summary)
    means = frame.groupby("label").h1_area.mean()
    title = "Synthetic demonstration" if metadata["synthetic"] else "Topology of CIC-IDS2017 flow samples"
    lines = [f"# {title}", "", f"{metadata['n_per_class']} flows per group; "
             f"seeds {metadata['seeds']}. Engine: **{metadata['engine_version']}**.", ""]
    if metadata["synthetic"]:
        lines += ["Synthetic ring/blob fixtures; these are not network-traffic findings.", ""]
    else:
        lines += [f"Mean total H1 persistence is **{means[LABELS[0]]:.4f}** for BENIGN and "
                  f"**{means[LABELS[1]]:.4f}** for DoS Hulk in these samples.", ""]
    lines += ["| Group | Mean total persistence | Range across seeds | Mean H1 count |",
              "|---|---:|---:|---:|"]
    for label in LABELS:
        group = frame[frame.label == label]
        lines.append(f"| {label} | {group.h1_area.mean():.4f} | "
                     f"{group.h1_area.min():.4f}–{group.h1_area.max():.4f} | {group.h1_count.mean():.1f} |")
    lines += ["", "![Betti curves and persistence](02_betti_curves.png)", "",
              "**Reading the figure.** Vertices are flows; edges join flows that are similar in five "
              "standardized features. These are not physical network links. Every clique is filled "
              "as a simplex. H0 counts components; H1 counts independent unfilled loops. "
              "Total persistence is the exact sum of H1 interval lengths, equal to the area under "
              "the Betti curve. It combines the number of loops and how long they persist.", "",
              "Lines show means; shading spans the observed seed minimum and maximum, not a "
              "confidence interval. Each dot is one sampled point cloud. The curves use every "
              "interval endpoint, so short-lived classes are retained.", "",
              "![Representative cycles](03_cycle_filtration.png)", "",
              "**Representative cycles.** The first configured seed is shown, without selecting "
              "a seed for its appearance. Each panel draws the longest-lived H1 representative "
              "and edges among its vertices at birth. Positions are schematic and carry no distance "
              "information. Birth and death refer to the full complex; omitted vertices can participate "
              "in filling the cycle. The separate four-vertex method figure explains this operation.", "",
              "**Scope.** This is a descriptive comparison of one day and one attack type, not a "
              "detector or an accuracy estimate. Seeds resample the same capture and may overlap. "
              "Feature choices, shared scaling, duplicated flows and capture conditions can affect "
              "the result. Rank filtration discards absolute distance scales. Longer persistence "
              "alone does not establish statistical significance or a traffic mechanism.", "",
              "**Next experiment.** Repeat on time-separated windows and shuffled-feature controls."]
    if metadata["backend"] != "eirene":
        lines += ["", "**Provenance.** These intervals came from the original Python reducer. "
                  "Replotting does not validate them with Eirene. Recompute the saved samples "
                  "with Eirene and compare intervals before describing them as Eirene results."]
    (Path(out) / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
