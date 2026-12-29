"""Tek komutla veri hazırlama, kalıcı homoloji, figürler ve kısa rapor."""

import argparse
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
import pandas as pd

from data import FILENAME, FEATURES, LABELS, demo_flows, download, load_flows, samples
from figures import draw_figures
from results import read_results, write_report
from topology import density_matrix, eirene_batch, simplify_cycle


def run(csv=None, *, demo=False, n=200, seeds=(11, 22, 33, 44, 55),
        out=None, julia="julia", cached=None, replot=False):
    """Sonuçları açık köken bilgisiyle yaz; eski sonuçların üzerine yazma."""
    out = Path(out or ("results/demo" if demo else "results/cic2017"))
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"Çıktı klasörü dolu: {out}. Yeni bir --out yolu seçin.")
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("En az bir, birbirinden farklı rastgelelik tohumu gerekir.")
    start = time.perf_counter()
    if replot and not cached:
        raise ValueError("Yeniden çizim için kayıtlı sonuç klasörü gerekir.")
    if cached:
        runs, metadata = read_results(cached, include_bars=replot)
        scaler = metadata["scaler"]
        seeds = metadata["seeds"]
        n = metadata["n_per_class"]
        demo = metadata["synthetic"]
    else:
        values, labels, rows, metadata = demo_flows() if demo else load_flows(csv)
        runs, scaler = samples(values, labels, rows, n, seeds)
    for item in runs:
        item["matrix"] = density_matrix(item["points"])
    version = metadata.get("engine_version")
    if not replot:
        results, version = eirene_batch([item["matrix"] for item in runs], julia)
        for item, (bars, cycle) in zip(runs, results):
            item.update(bars=bars, cycle=cycle)

    for item in runs:
        bars = item["bars"][1]
        if len(bars):
            birth = bars[np.argmax(np.diff(bars, axis=1)), 0]
            item["cycle"] = simplify_cycle(item["cycle"], item["matrix"], birth)

    # Tüm hesaplar tamamlanmadan sonuç klasörünü oluşturma.
    out.mkdir(parents=True, exist_ok=True)
    summary, intervals, selected = [], [], []
    for item in runs:
        bars = item["bars"][1]
        lifetime = np.diff(bars, axis=1).ravel()
        summary.append({"label": item["label"], "seed": item["seed"], "n": n,
                        "h1_count": len(bars), "h1_area": float(lifetime.sum()),
                        "h1_max_lifetime": float(lifetime.max()) if len(bars) else 0})
        for d in (0, 1):
            for birth, death in item["bars"][d]:
                intervals.append({"label": item["label"], "seed": item["seed"], "dim": d,
                                  "birth": birth, "death": death})
        for row, point in zip(item["source_rows"], item["points"]):
            selected.append({"label": item["label"], "seed": item["seed"], "source_row": int(row),
                             **dict(zip(FEATURES, point))})
    pd.DataFrame(summary).to_csv(out / "summary.csv", index=False)
    pd.DataFrame(intervals).to_csv(out / "intervals.csv", index=False)
    pd.DataFrame(selected).to_csv(out / "sampled_points.csv", index=False)
    (out / "cycles.json").write_text(json.dumps([
        {"label": item["label"], "seed": item["seed"], "edges": item["cycle"]}
        for item in runs], indent=2), encoding="utf-8")
    if cached:
        metadata["derived_from"] = {"directory": Path(cached).name,
                                    "backend": metadata["backend"],
                                    "engine_version": metadata["engine_version"],
                                    "elapsed_seconds": metadata.get("elapsed_seconds")}
    metadata.update(n_per_class=n, seeds=list(seeds),
                    backend=metadata["backend"] if replot else "eirene", engine_version=version,
                    python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__,
                    features=FEATURES, scaler=scaler, elapsed_seconds=round(time.perf_counter() - start, 3),
                    filtration="Distance upper ranks / n-choose-2; ties enter together; diagonal=0.",
                    operation="replot" if replot else "compute")
    (out / "provenance.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    draw_figures(runs, out, synthetic=demo)
    write_report(summary, metadata, out)
    print(f"Saved {out.resolve()}")
    return pd.DataFrame(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Small CIC-IDS2017 persistent-homology study")
    parser.add_argument("--csv", type=Path, default=Path("data") / FILENAME)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--cached", type=Path, help="Kayıtlı örneklerden Eirene ile yeniden hesapla")
    parser.add_argument("--replot", action="store_true", help="Kayıtlı aralıkları yeniden çiz; homoloji hesaplama")
    parser.add_argument("--julia", default="julia")
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--seeds", type=int, nargs="+", default=[11, 22, 33, 44, 55])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.replot and not args.cached:
        parser.error("--replot için --cached gerekir.")
    if args.cached and (args.demo or args.download):
        parser.error("--cached, --demo veya --download ile kullanılamaz.")
    if args.demo and args.download:
        parser.error("--demo ve --download birlikte kullanılamaz.")
    try:
        if args.download:
            download(args.csv)
        if not args.demo and not args.cached and not args.csv.is_file():
            parser.error("CSV bulunamadı. --download veya --csv kullanın; önizleme için --demo.")
        run(args.csv, demo=args.demo, n=args.n, seeds=args.seeds, out=args.out, julia=args.julia,
            cached=args.cached, replot=args.replot)
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(str(error))
