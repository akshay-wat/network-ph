# Topology of CIC-IDS2017 flow samples

200 flows per group; seeds [11, 22, 33, 44, 55]. Engine: **Julia 1.10.14; Eirene 1.4.0**.

Mean total H1 persistence is **0.4437** for BENIGN and **0.0727** for DoS Hulk in these samples.

| Group | Mean total persistence | Range across seeds | Mean H1 count |
|---|---:|---:|---:|
| BENIGN | 0.4437 | 0.2886–0.5640 | 40.0 |
| DoS Hulk | 0.0727 | 0.0405–0.1122 | 16.2 |

![Betti curves and persistence](02_betti_curves.png)

**Reading the figure.** Vertices are flows; edges join flows that are similar in five standardized features. These are not physical network links. Every clique is filled as a simplex. H0 counts components; H1 counts independent unfilled loops. Total persistence is the exact sum of H1 interval lengths, equal to the area under the Betti curve. It combines the number of loops and how long they persist.

Lines show means; shading spans the observed seed minimum and maximum, not a confidence interval. Each dot is one sampled point cloud. The curves use every interval endpoint, so short-lived classes are retained.

![Representative cycles](03_cycle_filtration.png)

**Representative cycles.** The first configured seed is shown. Each row follows its longest-lived H1 representative before birth, at birth and at death. Hollow vertices support an explicit triangle filling whose boundary equals the cycle over F2. Positions are schematic; birth and death refer to the full complex.

**Scope.** This is a descriptive comparison of one day and one attack type, not a detector or an accuracy estimate. Seeds resample the same capture and may overlap. Feature choices, shared scaling, duplicated flows and capture conditions can affect the result. Rank filtration discards absolute distance scales. Longer persistence alone does not establish statistical significance or a traffic mechanism.

**Next experiment.** Repeat on time-separated windows and shuffled-feature controls.


## ApTViz presentation

[Open the offline explorer](explorer.html). The birth/death figure includes verified filling triangles and their additional vertices. The F₂ sum of their boundaries equals the highlighted cycle. Circular positions are schematic. Layers show density thresholds, not time. ApTViz functions and Crameri colour tables are credited in ../../THIRD_PARTY.md.
