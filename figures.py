"""Ortak renkler ve düzenlenebilir vektörel çıktılarla bilimsel çizimler."""

from itertools import combinations
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
import numpy as np

from data import LABELS
from topology import betti

COLORS = ("#356B82", "#C87842")
INK, GRAY = "#26343C", "#B9C2C7"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                     "text.color": INK, "axes.labelcolor": INK,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GRAY, "axes.linewidth": .7,
                     "xtick.major.size": 3, "ytick.major.size": 3,
                     "pdf.fonttype": 42, "svg.fonttype": "none"})


def panel(ax, letter, title):
    ax.set_title(title, loc="left", pad=13, fontsize=10)
    ax.text(-.14, 1.05, letter, transform=ax.transAxes, weight="bold", fontsize=13)


def save(fig, out, name, note, synthetic=False):
    """Dipnot için ayrı alan ayır; SVG metinlerini düzenlenebilir tut."""
    fig.text(.055, .025, note, fontsize=7.6, color="#54646D", va="bottom")
    if synthetic:
        fig.text(.5, .99, "SYNTHETIC DEMO · not CIC-IDS2017 findings", ha="center", fontsize=9)
    for suffix in ("png", "svg", "pdf"):
        fig.savefig(out / f"{name}.{suffix}", dpi=240, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def network(ax, positions, edges, cycle, color, triangles=()):
    """Konumlar şematiktir; yalnız verilen kenar ve üçgenleri göster."""
    ax.add_collection(PolyCollection([[positions[v] for v in t] for t in triangles],
                                    facecolors=color, alpha=.16, edgecolors="none"))
    ax.add_collection(LineCollection([[positions[u], positions[v]] for u, v in edges],
                                    colors=GRAY, linewidths=.9))
    ax.add_collection(LineCollection([[positions[u], positions[v]] for u, v in cycle],
                                    colors=INK, linewidths=1.8))
    ax.scatter(*np.array(list(positions.values())).T, s=32, color=color,
               edgecolors="white", linewidths=.7, zorder=4)
    ax.set(xlim=(-1.25, 1.25), ylim=(-1.25, 1.25), aspect="equal")
    ax.axis("off")


def method_figure(out):
    """Dört köşeli öğretici örnek; gerçek veri değildir."""
    fig, axes = plt.subplots(1, 3, figsize=(8.5, 3.1))
    fig.subplots_adjust(left=.065, right=.98, top=.78, bottom=.27, wspace=.3)
    positions = {0: (-1, 0), 1: (0, 1), 2: (1, 0), 3: (0, -1)}
    ring = [(0, 1), (1, 2), (2, 3), (0, 3)]
    stages = [(ring[:3], (), "Before birth", "β₁ = 0"),
              (ring, (), "A loop is born", "β₁ = 1"),
              (ring + [(0, 2)], [(0, 1, 2), (0, 2, 3)], "Triangles fill the loop", "β₁ = 0")]
    for k, (ax, (edges, triangles, title, count)) in enumerate(zip(axes, stages)):
        network(ax, positions, edges, [e for e in edges if e in ring], COLORS[0], triangles)
        panel(ax, chr(97 + k), title)
        ax.text(.5, -.12, count, ha="center", transform=ax.transAxes)
    save(fig, out, "00_method", "SCHEMATIC · Increasing edge threshold, left to right. Every clique is filled as a simplex.\n"
         "Two triangle boundaries sum to the square boundary over F₂; the H₁ class dies.")


def draw_figures(runs, out, synthetic=False):
    """Aralıkları değiştirmeden barkod, Betti eğrisi ve çevrim panellerini çiz."""
    names = ("Synthetic ring", "Synthetic blob") if synthetic else LABELS
    selected = [next(r for r in runs if r["label"] == label) for label in LABELS]
    method_figure(out)
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 4.4), sharex=True, sharey=True)
    fig.subplots_adjust(left=.09, right=.98, bottom=.21, top=.85, wspace=.17)
    limit = max([r["bars"][1][:, 1].max() for r in selected if len(r["bars"][1])] + [.1]) * 1.04
    count = max([len(r["bars"][1]) for r in selected] + [1])
    for k, (ax, run) in enumerate(zip(axes, selected)):
        bars = run["bars"][1]
        bars = bars[np.argsort(-(bars[:, 1] - bars[:, 0]), kind="stable")]
        ax.hlines(np.arange(1, len(bars) + 1), bars[:, 0], bars[:, 1], color=COLORS[k], lw=2)
        panel(ax, chr(97 + k), f"{names[k]} · {len(bars)} loops")
        ax.set(xlabel="Edge-density threshold ρ", xlim=(0, min(1, limit)), ylim=(count + 1, 0))
        ax.grid(axis="x", color="#EDF0F2", lw=.6)
        ax.set_axisbelow(True)
        if len(bars):
            ax.text(.98, .97, f"Longest lifetime: {np.diff(bars[0])[0]:.4f}",
                    transform=ax.transAxes, ha="right", va="top", fontsize=8, color=COLORS[k])
    axes[0].set_ylabel("H₁ class · longest lifetime first")
    save(fig, out, "01_barcodes", f"Seed {selected[0]['seed']} · Each segment is one [birth, death) interval; all positive lifetimes are shown.\n"
         "Longer segments indicate loops that survive over a wider range of edge-density thresholds.", synthetic)

    fig, axes = plt.subplots(1, 3, figsize=(10.6, 3.9), gridspec_kw={"width_ratios": [1, 1, .9]})
    fig.subplots_adjust(left=.065, right=.98, bottom=.24, top=.84, wspace=.38)
    # Son sonlu ölümden sonraki sabit kuyruk dipnotla belirtilir.
    endpoints = np.concatenate([r["bars"][d].ravel() for r in runs for d in (0, 1)])
    limit = min(1, np.ceil(endpoints[np.isfinite(endpoints)].max() * 20) / 20 + .025)
    for d, ax in enumerate(axes[:2]):
        for k, label in enumerate(LABELS):
            group = [r for r in runs if r["label"] == label]
            endpoints = np.concatenate([r["bars"][d].ravel() for r in group])
            grid = np.unique(np.r_[0, endpoints[np.isfinite(endpoints)], limit])
            curves = np.array([betti(r["bars"][d], grid) for r in group])
            ax.fill_between(grid, curves.min(0), curves.max(0), step="post", color=COLORS[k], alpha=.13, lw=0)
            ax.step(grid, curves.mean(0), where="post", color=COLORS[k], label=names[k], lw=1.5)
        panel(ax, chr(97 + d), "Connected components" if d == 0 else "Independent loops")
        ax.set(xlabel="Edge-density threshold ρ", ylabel=f"β{'₀' if d == 0 else '₁'}(ρ)", xlim=(0, limit), ylim=(0, None))
    axes[0].legend(frameon=False, fontsize=8, handlelength=1.5)
    for k, label in enumerate(LABELS):
        values = [np.diff(r["bars"][1], axis=1).sum() for r in runs if r["label"] == label]
        axes[2].scatter(k + np.linspace(-.11, .11, len(values)), values, s=30,
                        color=COLORS[k], edgecolors="white", lw=.6, zorder=3)
        axes[2].hlines(np.mean(values), k - .25, k + .25, color=COLORS[k], lw=2)
        axes[2].text(k, max(values) + .025, f"mean {np.mean(values):.4f}", ha="center", fontsize=8, color=COLORS[k])
    panel(axes[2], "c", "Total loop persistence")
    axes[2].set(xticks=[0, 1], xticklabels=names, xlim=(-.55, 1.55), ylim=(0, None),
                ylabel="Area under β₁(ρ)")
    axes[2].margins(y=.19)
    save(fig, out, "02_betti_curves", f"{len(runs)//2} seeds · {len(runs[0]['points'])} flows per group · Lines/bars: means; shading: seed range; dots: individual seeds.\n"
         f"Curves shown through ρ = {limit:g}; thereafter β₀ = 1 and β₁ = 0. Total persistence uses the full interval [0, 1].", synthetic)

    fig, axes = plt.subplots(1, 2, figsize=(8, 4.4))
    fig.subplots_adjust(left=.08, right=.98, bottom=.26, top=.83, wspace=.32)
    for k, (ax, run) in enumerate(zip(axes, selected)):
        bars, edges = run["bars"][1], run["cycle"]
        if not len(bars) or not edges:
            ax.axis("off")
            ax.text(.5, .5, "No representative cycle", ha="center")
            continue
        birth, death = bars[np.argmax(np.diff(bars, axis=1).ravel())]
        nodes = sorted({v for edge in edges for v in edge})
        adjacent = {v: [] for v in nodes}
        for u, v in edges:
            adjacent[u].append(v)
            adjacent[v].append(u)
        ordered = [nodes[0]]
        while len(ordered) < len(nodes):
            choices = [v for v in sorted(adjacent[ordered[-1]]) if v not in ordered]
            if not choices:
                break
            ordered.append(choices[0])
        if len(ordered) == len(nodes) and all(len(adjacent[v]) == 2 for v in nodes):
            nodes = ordered
        angle = np.linspace(np.pi / 2, np.pi / 2 - 2 * np.pi, len(nodes), endpoint=False)
        positions = dict(zip(nodes, np.column_stack((np.cos(angle), np.sin(angle)))))
        present = [e for e in combinations(nodes, 2) if run["matrix"][e] <= birth]
        triangles = [t for t in combinations(nodes, 3) if all(run["matrix"][e] <= birth for e in combinations(t, 2))]
        network(ax, positions, present, edges, COLORS[k], triangles)
        panel(ax, chr(97 + k), f"{names[k]} · longest-lived class")
        ax.text(.5, -.09, f"Birth {birth:.4f}     Death {death:.4f}\nLifetime {death-birth:.4f} · {len(nodes)} displayed vertices",
                ha="center", va="top", transform=ax.transAxes, fontsize=8.5, linespacing=1.6)
    save(fig, out, "03_cycle_filtration", f"Seed {selected[0]['seed']} · Real representatives at birth; circular positions are schematic, not distances.\n"
         "Dark edges: representative; pale edges/triangles: induced complex. Death uses all sampled vertices, including omitted ones.", synthetic)
