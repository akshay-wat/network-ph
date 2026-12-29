# CIC flow topology

A small descriptive comparison of **BENIGN** and **DoS Hulk** flow samples.
Eirene computes persistent homology; Python handles data, figures and reports.

Across five samples of 200 flows per class, mean total H₁ persistence was
**0.4437 for BENIGN** and **0.0727 for DoS Hulk**. Every benign sample exceeded
every attack sample. This describes one capture; it is not detection accuracy
or a significance test.

![Components, loops and total persistence](results/aptviz/02_betti_curves.png)

**Status:** Eirene 1.4.0 on Julia 1.10.14 successfully recomputed all ten
saved samples. Every H₀/H₁ interval matched the original results within
absolute tolerance 1e-12. The Eirene square, triangle and tied-point smoke
checks passed in the user's WSL environment.

## ApTViz presentation

The finished presentation is in `results/aptviz/`. Open `explorer.html`
directly to switch samples, move through the filtration, inspect barcodes,
and export SVGs. It is self-contained and requires no web server.

![Verified cycle birth and filling](results/aptviz/03_cycle_filtration.png)

![Density layers](results/aptviz/04_filtration_layers.png)

These use Ann Sizemore Blevins's actual ApTViz barcode and persistence-diagram
functions, together with its Crameri davos colours and typography conventions.
The exact upstream source and MIT license are included in `vendor/aptviz/`;
see [code and design credits](THIRD_PARTY.md). Our comments remain Turkish;
unmodified third-party comments retain their original language.

The network view includes additional vertices needed for an explicit filling.
Each displayed triangle exists at its recorded threshold, and the mod-2 sum
of the filling boundaries is exactly the selected Eirene cycle. This linear
algebra check does not replace Eirene or compute new persistence intervals.
The first configured seed is used for the static figures; the viewer includes
all ten samples. Layout coordinates are schematic.

To regenerate the presentation in your activated Python environment:

```bash
python -m pip install -r requirements.txt -r requirements-viz.txt
python aptviz_figures.py --source results/eirene --out results/aptviz-new
```

No raw dataset, Julia rerun, browser automation, or Flask server is needed
for this step. The static files are PNG, SVG and PDF.

## Run in WSL

Extract this revision into a new folder. Use Python 3.11–3.13 and Julia 1.10
on PATH. Do not reuse a Windows virtual environment in WSL.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

# Julia bağımlılıklarını kur; yalnız ilk seferde gerekir.
julia julia/setup.jl
python tests/check_eirene.py

# Aynı kayıtlı örnekleri Eirene ile hesapla; ham CSV gerekmez.
python run.py --cached results/original --out results/eirene-new
python compare.py results/original results/eirene-new
```

The comparison checks samples, source rows and every H₀/H₁ interval
(absolute tolerance 1e-12). Representatives need not be identical.
Eirene's version is recorded in the new output. If comparison fails, retain
both outputs and investigate before replacing the reported findings.
Missing Julia produces an error; no fallback engine runs.

Replot existing intervals without computing homology:

```bash
python run.py --cached results/original --replot --out results/new-figures
```

Or recompute from your full dataset:

```bash
python run.py --csv "/mnt/c/Users/tusha/OneDrive/Desktop/cic-flow-topology/data/Wednesday-workingHours.pcap_ISCX.csv" --out results/new-samples
```

Alternatively use `--download` to fetch and verify the Wednesday CSV.
Start with `--n 60 --seeds 11` for a smaller run. Nonempty output folders
are protected; choose a new `--out` each time. See [data attribution](data/README.md).

## Method

1. Select BENIGN and DoS Hulk. Drop rows with nonnumeric, infinite or negative
   entries in the seven required columns. Retain duplicate flows.
2. Form five features: duration, total packets, total bytes, mean packet
   length, and mean inter-arrival time. Apply log(1 + x).
3. Standardize using all cleaned selected rows and equal class weights.
   Keep this shared scaler fixed across seeds; this is descriptive analysis,
   not train/test preprocessing.
4. Sample 200 flows per class without replacement for seeds 11, 22, 33,
   44 and 55. Compute Euclidean distances in five dimensions.
5. Give each edge its upper distance rank divided by the number of possible
   edges. At threshold ρ include edges of weight ≤ ρ and fill every clique
   as a simplex. Ties enter together; vertices enter at zero.
6. Compute H₀ and H₁ over F₂. βₖ(ρ) counts intervals containing ρ.
   Total H₁ persistence is the sum of interval lengths, equivalently the
   area under the H₁ Betti curve.

The rank matrix need not be a metric. Ties skip some density levels;
the axis is a density threshold, equal to actual density at attained ranks.
Rank filtration discards absolute distance scale.

![Loop birth and filling](results/aptviz/00_method.png)

This four-vertex diagram is schematic. The cycle figure shows actual
representatives and an explicit filling at death, with fixed schematic
positions and the additional vertices used by that filling.

## Files and checks

- `data.py`: cleaning, sampling and scaling.
- `topology.py`, `julia/compute.jl`: rank matrices and Eirene.
- `run.py`, `results.py`: command line, saved results and reports.
- `figures.py`: four figures, each in PNG, editable SVG and PDF.
- `results/original/`: unchanged original numerical outputs.
- `results/eirene/`: verified numerical results and [report](results/eirene/REPORT.md).
- `analysis.ipynb`: optional notebook using the same functions.

For the optional notebook, install Jupyter with `python -m pip install jupyter`.

`python -m unittest discover -s tests -v` checks cleaning, scaling,
tied ranks and saved results. The Julia smoke test checks a square, filled
triangle and coincident points. GitHub Actions runs Python checks and an
Eirene smoke/demo job. See [validation status](VALIDATION.md).
Comments and docstrings are Turkish; figure labels and reports are English.

## GitHub

Create an empty GitHub repository, then run from this folder:

```bash
git init
git add .
git status
git commit -m "Add CIC-IDS2017 persistent homology study"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/cic-flow-topology.git
git push -u origin main
```

Raw data and virtual environments are ignored. Review the staged list.
Keep `julia/Manifest.toml` in Git: it records the verified upstream Eirene
source revision and dependency versions. Check GitHub Actions after pushing.

## Scope and references

Seeds resample the same day and may overlap. Feature choices, repeated flows,
scaling and capture conditions can affect the comparison. Longer persistence
alone does not identify an attack mechanism. Time-separated windows and
shuffled-feature controls are the next experiments.

Method and presentation inspiration: Sizemore, Giusti and Bassett,
[Classification of weighted networks through mesoscale homological
features](https://arxiv.org/abs/1512.06457). These original figures use density
filtrations, Betti curves and restrained network diagrams.

[Eirene documentation](https://github.com/henselman-petrusek/Eirene.jl).
Dataset: Sharafaldin, Lashkari and Ghorbani (2018), *Toward Generating a New
Intrusion Detection Dataset and Intrusion Traffic Characterization*,
[CIC-IDS2017](https://www.unb.ca/cic/datasets/ids-2017.html).
The MIT license covers this project's code, not the dataset or dependencies.
