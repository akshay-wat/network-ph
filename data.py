"""CIC-IDS2017 verisini indir, doğrula ve beş özelliğe indirgeme yap."""

import hashlib
from pathlib import Path
import urllib.request

import numpy as np
import pandas as pd


FILENAME = "Wednesday-workingHours.pcap_ISCX.csv"
SOURCE = "https://huggingface.co/datasets/c01dsnap/CIC-IDS2017/resolve/main/" + FILENAME
EXPECTED_SHA256 = "893c27dc968bf7a8adef1689f90be55ca4a4dc3088fb63d6ff247ac56856df2a"
LABELS = ("BENIGN", "DoS Hulk")
FEATURES = ("duration", "packets", "bytes", "packet_length_mean", "iat_mean")
RAW = ("Flow Duration", "Total Fwd Packets", "Total Backward Packets",
       "Total Length of Fwd Packets", "Total Length of Bwd Packets",
       "Packet Length Mean", "Flow IAT Mean")


def sha256(path):
    """Dosyayı belleğe bütünüyle almadan içerik özetini hesapla."""
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download(path):
    """Açık aynadan indir; doğrulanmamış dosyayı sonuç olarak kullanma."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if sha256(path) != EXPECTED_SHA256:
            raise ValueError("Var olan dosyanın özeti farklı; üzerine yazılmadı.")
        return
    temporary = path.with_suffix(".part")
    request = urllib.request.Request(SOURCE, headers={"User-Agent": "cic-flow-topology/0.1"})
    print("Downloading Wednesday CSV (~225 MB)...", flush=True)
    with urllib.request.urlopen(request, timeout=60) as response, temporary.open("wb") as out:
        while chunk := response.read(1024 * 1024):
            out.write(chunk)
    if sha256(temporary) != EXPECTED_SHA256:
        raise ValueError("SHA256 uyuşmadı; .part dosyası inceleme için korundu.")
    temporary.replace(path)


def load_flows(path):
    """Yalnız kullanılan sütunları temizle; kaynak satır numaralarını koru."""
    frame = pd.read_csv(path, usecols=lambda c: c.strip() in (*RAW, "Label"),
                        low_memory=False)
    frame.columns = frame.columns.str.strip()
    missing = set((*RAW, "Label")) - set(frame.columns)
    if missing:
        raise ValueError(f"Eksik sütunlar: {sorted(missing)}")
    frame["Label"] = frame["Label"].str.strip()
    selected = frame.loc[frame.Label.isin(LABELS)].copy()
    numbers = selected[list(RAW)].apply(pd.to_numeric, errors="coerce")
    good = np.isfinite(numbers).all(axis=1) & numbers.ge(0).all(axis=1)
    numbers, selected = numbers.loc[good], selected.loc[good]
    values = np.column_stack((numbers[RAW[0]], numbers[RAW[1]] + numbers[RAW[2]],
                              numbers[RAW[3]] + numbers[RAW[4]],
                              numbers[RAW[5]], numbers[RAW[6]]))
    labels = selected.Label.to_numpy()
    counts = {label: int((labels == label).sum()) for label in LABELS}
    if min(counts.values()) == 0:
        raise ValueError(f"İki sınıf da gerekli: {counts}")
    metadata = {"source_file": Path(path).name, "sha256": sha256(path),
                "rows_read": len(frame), "invalid_selected_rows": int((~good).sum()),
                "clean_class_counts": counts, "synthetic": False}
    return values, labels, selected.index.to_numpy() + 2, metadata


def demo_flows(seed=31415, count=1000):
    """Yalnız doğrulama ve görsel önizleme: gerçek ağ trafiği değildir."""
    rng = np.random.default_rng(seed)
    angle = rng.uniform(0, 2 * np.pi, count)
    ring = np.column_stack((np.cos(angle), np.sin(angle)))
    disk = rng.normal(0, 0.35, (count, 2))
    values = []
    for shape in (ring, disk):
        latent = np.column_stack((shape, shape[:, 0] + shape[:, 1],
                                  shape[:, 0] - shape[:, 1], shape[:, 0]))
        values.append(np.expm1(4 + latent + rng.normal(0, 0.08, (count, 5))))
    labels = np.repeat(LABELS, count)
    return (np.vstack(values), labels, np.arange(2 * count),
            {"synthetic": True, "generator_seed": seed,
             "clean_class_counts": dict.fromkeys(LABELS, count),
             "note": "Synthetic ring/blob fixtures; labels are placeholders, not traffic."})


def samples(values, labels, rows, n, seeds):
    """Tek ortak, sınıf-dengeli ölçekleyiciyi bütün tekrarlarda sabit tut."""
    transformed = np.log1p(values)
    pools = [np.flatnonzero(labels == label) for label in LABELS]
    if n < 4 or any(len(pool) < n for pool in pools):
        raise ValueError("Her sınıfta örnek sayısı kadar satır ve n >= 4 gerekir.")
    means = [transformed[pool].mean(axis=0) for pool in pools]
    mean = np.mean(means, axis=0)
    variance = np.mean([((transformed[pool] - mean) ** 2).mean(axis=0) for pool in pools], axis=0)
    scale = np.where(variance > 0, np.sqrt(variance), 1)
    standardized = (transformed - mean) / scale
    runs = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        for label, pool in zip(LABELS, pools):
            indices = rng.choice(pool, n, replace=False)
            runs.append({"label": label, "seed": seed, "points": standardized[indices],
                         "source_rows": rows[indices]})
    return runs, {"mean_log1p": mean.tolist(), "scale_log1p": scale.tolist(),
                  "fit": "All cleaned selected rows, equal class weights; descriptive analysis."}
