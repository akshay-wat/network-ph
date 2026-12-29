# Third-party code and visual references

## ApTViz — code reused

Author: Ann Sizemore Blevins.
Repository: https://github.com/asizemore/aptviz
Revision: `4b4b775ddab8bdc06f17437e023ff16f69d32770`.

The four Python modules in `vendor/aptviz/` are unmodified copies from this
revision. The MIT license and upstream README are included there. Original
comments are retained; comments in our adapter are Turkish.

`aptviz_figures.py` calls `plot_barcode_highlighted` and `plot_pd` directly
and uses `aptviz_themes`. It then changes axis labels, opacity, highlight
colour and hover text for this study. The adapter removes the empty H₀
annotation from an H₁-only barcode. Matplotlib static barcodes use the
resulting ApTViz traces, including their order, colours and opacity.

Only this tested plotting subset is exposed. Upstream assumptions about
descending weights or unique ranks do not change the analysis: our
filtration increases with density and preserves ties. No upstream synthetic
data generator is used.

## Fabio Crameri — colour maps

The davos and lapaz tables are included in the upstream ApTViz theme.
The presentation uses davos for sequential density layers and the upstream
charcoal/rust highlight theme. Traffic-class summary colours are categorical.

Crameri, F. (2018), *Scientific colour maps*:
https://doi.org/10.5281/zenodo.1243862

Crameri, Shephard and Heron (2020), *The misuse of colour in science
communication*: https://doi.org/10.1038/s41467-020-19160-7

## Multilayer presentation — visual reference

Ann Sizemore Blevins:
https://github.com/asizemore/multilayer_network_examples
Inspected revision: `9c3fe3cd0320145d7d9695ea8de19dc064b485b5`.

The layered figure adapts its repeated-node planes, fine identity guides and
sequential colour treatment. Its code and example data are not bundled or
executed. Our layers are density thresholds of one filtration, not temporal
measurements or a separate multilayer-network analysis.

## Plotly

Plotly.py 6.1.2 is an MIT-licensed dependency. Its bundled Plotly.js runtime
is embedded in the exported HTML so the viewer works without a server or CDN.
The runtime retains its own license header.
