"""ApTViz çizimlerini Eirene tablolarına bağla; çevrimleri gerçek dolgularla göster."""

import argparse
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
from aptviz import viz, aptviz_themes as theme
from plotly.offline import get_plotlyjs
import plotly.io as pio

from cycle_view import prepare_view
from results import read_results
from topology import density_matrix
import figures

INK, GRID = theme.my_charcoal, theme.my_lightgray
PALETTE = [np.fromstring(c[1][4:-1], sep=",") / 255 for c in theme.davos]
NAVY = "#" + "".join(f"{int(round(c*255)):02x}" for c in PALETTE[1])
ACCENT = theme.highlight
DAVOS = LinearSegmentedColormap.from_list("aptviz_davos", PALETTE)


def bar_frame(run):
    """Yalnız dışa aktarılmış temsilciyi bağla; diğer çubuklara temsilci uydurma."""
    bars = run["bars"][1]
    frame = pd.DataFrame(bars, columns=["bar_birth", "bar_death"])
    frame["bar_id"] = np.arange(len(frame))
    frame["bar_dim"] = "1"
    frame["rep"] = "Not exported"
    frame["selected"] = 0
    if len(frame):
        longest = int(np.argmax(np.diff(bars, axis=1)))
        frame.loc[longest, "selected"] = 1
        frame.loc[longest, "rep"] = str(run["cycle"])
    return frame


def interactive_plots(run):
    """Özgün ApTViz işlevlerini çağır; etiketleri ve vurguyu veri bağlamına uyarla."""
    frame = bar_frame(run)
    barcode = viz.plot_barcode_highlighted(frame, [0, 1], "selected")
    ordered = frame.sort_values(["bar_dim", "bar_birth"], kind="stable")
    for trace, (_, row) in zip(barcode.data, ordered.iterrows()):
        trace.line.color = ACCENT if row.selected else NAVY
        trace.line.width = 3 if row.selected else 2
        trace.opacity = 1 if row.selected else .25
        trace.showlegend = False
        trace.hovertemplate = (f"Class {row.bar_id}<br>Birth {row.bar_birth:.6f}"
                               f"<br>Death {row.bar_death:.6f}<br>Lifetime "
                               f"{row.bar_death-row.bar_birth:.6f}<extra></extra>")
    barcode.layout.annotations = [a for a in barcode.layout.annotations if "H<sub>1" in a.text]
    diagram = viz.plot_pd(frame, [0, 1])
    diagram.update_traces(marker_color=NAVY, selector=dict(mode="markers"))
    for chart, title in [(barcode, "H₁ barcode"), (diagram, "H₁ persistence diagram")]:
        chart.update_layout(title=dict(text=title, x=.04), height=340,
                            margin=dict(l=55, r=38, t=50, b=48), showlegend=False,
                            font=dict(family="Avenir, Arial, sans-serif", size=12),
                            hovermode="closest")
        chart.update_xaxes(title_text="Edge-density threshold ρ", showgrid=True)
    barcode.update_yaxes(title_text="Classes · ordered by birth")
    diagram.update_xaxes(title_text="Birth density")
    diagram.update_yaxes(title_text="Death density")
    return barcode, diagram


def draw_barcodes(runs, out):
    """ApTViz çubuk sırasını, renklerini ve saydamlığını vektörel çıktıya aktar."""
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.3), sharex=True, sharey=True)
    fig.subplots_adjust(left=.075, right=.96, top=.83, bottom=.22, wspace=.19)
    for k, (ax, run) in enumerate(zip(axes, runs[:2])):
        barcode, _ = interactive_plots(run)
        for trace in barcode.data:
            ax.plot(trace.x, trace.y, color=trace.line.color, alpha=trace.opacity,
                    lw=trace.line.width * .65, solid_capstyle="butt")
        figures.panel(ax, chr(97 + k), run["label"])
        limit = max(float(r["bars"][1][:, 1].max()) for r in runs[:2]) * 1.08
        ax.set(xlim=(0, min(1, limit)), xlabel="Edge-density threshold ρ")
        ax.text(1.02, .5, "H₁", transform=ax.transAxes, color=NAVY, weight="bold")
        ax.grid(color=GRID, lw=.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Classes · ordered by birth")
    figures.save(fig, out, "01_barcodes", "ApTViz · first seed · Pale bars: all other classes; rust: longest-lived class linked to the network view.\n"
                 "Each interval uses the original Eirene birth and death; all H₁ intervals for this seed are shown.")


def draw_cycle(ax, view, rho):
    """Dolgu üçgenleri için gerçek eşikleri kullan; ek köşeleri içi boş çiz."""
    positions = np.asarray(view["positions"])
    visible = [(u, v) for u, v, weight, _ in view["edges"] if weight <= rho]
    cycle = [(u, v) for u, v, weight, selected in view["edges"] if selected and weight <= rho]
    triangles = [[a, b, c] for a, b, c, weight in view["triangles"] if weight <= rho]
    ax.add_collection(PolyCollection([positions[t] for t in triangles], facecolors=NAVY, alpha=.13, edgecolors="none"))
    ax.add_collection(LineCollection([positions[list(e)] for e in visible], colors="#B7C0C5", linewidths=.7))
    ax.add_collection(LineCollection([positions[list(e)] for e in cycle], colors=INK, linewidths=1.8))
    n = view["cycle_nodes"]
    ax.scatter(*positions[:n].T, color=NAVY, s=28, edgecolors="white", lw=.6, zorder=4)
    if len(positions) > n:
        ax.scatter(*positions[n:].T, facecolors="white", edgecolors=ACCENT, s=29, lw=1.2, zorder=4)
    ax.set(xlim=(-1.3, 1.3), ylim=(-1.3, 1.3), aspect="equal")
    ax.axis("off")


def draw_filtration(views, out):
    """Doğumdan hemen önceyi, doğumu ve ölümü aynı yerleşimde göster."""
    fig, axes = plt.subplots(2, 3, figsize=(10.4, 6.6))
    fig.subplots_adjust(left=.08, right=.98, bottom=.13, top=.89, hspace=.5, wspace=.22)
    for row, view in enumerate(views[:2]):
        for col, (key, title) in enumerate([("before", "Just before birth"), ("birth", "At birth"), ("death", "At death")]):
            ax = axes[row, col]
            draw_cycle(ax, view, view[key])
            density = f"ρ < {view['birth']:.5f}" if key == "before" else f"ρ = {view[key]:.5f}"
            figures.panel(ax, chr(97 + row*3+col), f"{title} · {density}")
            if col == 0:
                ax.text(-.12, .5, view["label"], rotation=90, va="center", transform=ax.transAxes, fontsize=11)
    figures.save(fig, out, "03_cycle_filtration", "Eirene · first seed · Fixed schematic positions. Filled dots: cycle vertices; hollow dots: additional filling vertices.\n"
                 "Shading shows available triangles from a verified F₂ filling chain whose boundary is exactly the highlighted cycle.")


def draw_layers(views, out):
    """Sizemore'un katmanlı sunum düzenini yoğunluk dilimlerine uyarla; zaman ağı değildir."""
    fig, axes = plt.subplots(2, 1, figsize=(11.5, 6.8))
    fig.subplots_adjust(left=.05, right=.98, top=.88, bottom=.14, hspace=.28)
    for row, (ax, view) in enumerate(zip(axes, views[:2])):
        points = np.asarray(view["positions"])
        steps = [0, view["before"], view["birth"], (view["birth"]+view["death"])/2, view["death"]]
        for k, rho in enumerate(steps):
            xy = np.column_stack((k*2.4 + .45*points[:, 0] + .22*points[:, 1], points[:, 1]))
            plane = np.array([[-.8,-1.25], [.3,-1.25], [.8,1.25], [-.3,1.25]]) + [k*2.4, 0]
            color = DAVOS(.15 + k*.13)
            ax.fill(*plane.T, color=color, alpha=.05)
            ax.plot(*np.vstack([plane,plane[0]]).T, color=color, lw=.8, alpha=.6)
            if k:
                previous = xy - [2.4,0]
                ax.add_collection(LineCollection(np.stack([previous,xy],axis=1), colors=GRID, linewidths=.4))
            edges = [(u,v) for u,v,w,_ in view["edges"] if w<=rho]
            ax.add_collection(LineCollection([xy[list(e)] for e in edges], colors=color, linewidths=.55, alpha=.65))
            tris = [[a,b,c] for a,b,c,w in view["triangles"] if w<=rho]
            ax.add_collection(PolyCollection([xy[t] for t in tris],facecolors=color,alpha=.14,edgecolors="none"))
            ax.scatter(*xy.T,s=15,color=color,edgecolors="white",lw=.35,zorder=4)
            labels = ["ρ = 0", "Before birth", f"Birth {view['birth']:.4f}", "Between", f"Death {view['death']:.4f}"]
            ax.text(k*2.4,-1.53,labels[k],ha="center",fontsize=8,color=INK)
        ax.set(xlim=(-1.1,10.6),ylim=(-1.75,1.45))
        ax.axis("off")
        ax.text(0,1.13,view["label"],transform=ax.transAxes,fontsize=12,color=INK)
    figures.save(fig,out,"04_filtration_layers","Crameri davos colours · Same displayed vertices across increasing density thresholds; pale horizontal guides show vertex identity.\n"
                 "Layers are filtration snapshots, not times or separately measured network layers. Positions are schematic.")


def build(source, out):
    """Kayıtlı Eirene sonuçlarından statik ve çevrimdışı etkileşimli çıktılar üret."""
    source, out = Path(source), Path(out)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Çıktı klasörü dolu; yeni bir --out yolu seçin.")
    runs, metadata = read_results(source)
    if metadata["backend"] != "eirene":
        raise ValueError("Bu sunum için doğrulanmış Eirene sonuçları gerekir.")
    out.mkdir(parents=True, exist_ok=True)
    figures.COLORS = (NAVY, ACCENT)
    plt.rcParams.update({"text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": INK})
    for run in runs:
        run["matrix"] = density_matrix(run["points"])
    figures.draw_figures(runs, out)
    views = [prepare_view(r) for r in runs]
    draw_barcodes(runs, out)
    draw_filtration(views, out)
    draw_layers(views, out)
    data, charts = [], []
    for index, (run, view) in enumerate(zip(runs,views)):
        barcode, diagram = interactive_plots(run)
        charts.append(f'<section class="charts" id="charts-{index}" hidden>' +
                      "".join(pio.to_html(f,full_html=False,include_plotlyjs=False,
                                           div_id=f"{kind}-{index}",config={"responsive":True,"displaylogo":False,
                                           "toImageButtonOptions":{"format":"svg"}})
                              for kind,f in [("barcode",barcode),("diagram",diagram)]) + '</section>')
        view["bars"] = run["bars"][1].tolist()
        data.append(view)
    template = Path(__file__).with_name("explorer.html").read_text(encoding="utf-8")
    html = template.replace("__PLOTLY__",get_plotlyjs()).replace("__CHARTS__","".join(charts))
    html = html.replace("__DATA__",json.dumps(data,allow_nan=False))
    (out/"explorer.html").write_text(html,encoding="utf-8")
    (out/"cycle_views.json").write_text(json.dumps(views,indent=2),encoding="utf-8")
    (out/"visualization_provenance.json").write_text(json.dumps({
        "source":source.name,"engine":metadata["engine_version"],
        "aptviz_commit":"4b4b775ddab8bdc06f17437e023ff16f69d32770",
        "reuse":["plot_barcode_highlighted","plot_pd","aptviz_themes"],
        "filling":"F2 triangle-boundary solve at Eirene death; no persistence recomputation"},indent=2),encoding="utf-8")
    report = (source/"REPORT.md").read_text(encoding="utf-8")
    start = report.index("**Representative cycles.**")
    end = report.index("\n\n", start)
    report = report[:start] + (
        "**Representative cycles.** The first configured seed is shown. Each row follows "
        "its longest-lived H1 representative before birth, at birth and at death. "
        "Hollow vertices support an explicit triangle filling whose boundary equals the cycle over F2. "
        "Positions are schematic; birth and death refer to the full complex.") + report[end:]
    report += ("\n\n## ApTViz presentation\n\n[Open the offline explorer](explorer.html). "
               "The birth/death figure includes verified filling triangles and their additional vertices. "
               "The F₂ sum of their boundaries equals the highlighted cycle. Circular positions are schematic. "
               "Layers show density thresholds, not time. "
               "ApTViz functions and Crameri colour tables are credited in ../../THIRD_PARTY.md.\n")
    (out/"REPORT.md").write_text(report,encoding="utf-8")
    print(f"Saved {out.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source",default="results/eirene")
    parser.add_argument("--out",default="results/aptviz")
    args = parser.parse_args()
    build(args.source,args.out)
