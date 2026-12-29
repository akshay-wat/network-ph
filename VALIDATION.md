# Validation status

29 December 2026:

- User completed the Eirene square, triangle and tied-point checks on Julia
  1.10.14 / Eirene 1.4.0, then computed all ten real-data samples in WSL.
- Every H0/H1 interval matches the original Python results within absolute
  tolerance 1e-12; the comparison was repeated against the local saved files.
- Five Python tests check preprocessing, saved results and all ten explicit
  triangle fillings. Each filling has the selected cycle as its F2 boundary
  and completes at the Eirene death value.
- ApTViz source is vendored unchanged at the revision recorded in
  THIRD_PARTY.md. Its barcode and persistence-diagram functions are called
  directly; static figures use the same barcode trace coordinates.
- Static layouts were visually inspected. HTML data and JavaScript syntax
  were checked; the viewer was not opened in a browser, as requested.

GitHub Actions has not yet run. No inference of attack-detection accuracy
or statistical significance is made. Original and Eirene results retain
separate provenance.
