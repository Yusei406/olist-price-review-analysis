# Pre-publication audit — 2026-12-11

## Corrections

- Found three orders whose review response timestamp precedes the purchase timestamp. Excluded them from the analysis base: **85,844 → 85,841** orders. None belonged to the 124 main comparison groups; main findings are unchanged.
- DuckDB's median of a two-decimal DECIMAL can discard a half-cent midpoint. In one shipping-inclusive group this misclassified nine orders as equal to the median instead of lower. Median inputs now use four-decimal precision. The main comparison is unchanged; the shipping-inclusive gap changes from **0.110765 to 0.110846** stars, still **0.111** when rounded. This was detected by an independent integer-cent pandas reconstruction.
- Histogram bins now include the full observed range; no group is omitted from the distribution chart.
- Pinned source-data checksums, retained all exploratory scenarios, and removed generator side effects that overwrote README/dependency versions.

## Checks

- Source CSV checksums; unique order IDs and order-item keys.
- One row per order after joins; group totals equal comparison totals.
- All **12** scenarios independently reconstructed with pandas from the original CSV files, including full group statistics and common-weight summary estimates.
- Main comparison: **124 groups, 120 products, 75 sellers, 5,142 orders**.
- Lower-minus-higher mean rating gap: **+0.007431610** stars. Signs: **61 positive, 62 negative, 1 tie**.
- Same-month comparison retains **20 groups and 586 orders** and is less precise. The same-group full-period comparator is included.
- Shipping-inclusive and its follow-up are explicitly exploratory; delivery restrictions change the sample and cannot identify a causal mediation effect.

- Clean-room reproduction: a fresh virtual environment installed pinned dependencies, downloaded and verified the source data, and regenerated all result tables, figures, and reports byte-for-byte.

## Interpretation

“No clear association in this selected sample” is supported. “Prices have no effect” or “the causal effect is zero” is not supported. The seller-cluster bootstrap is a conditional reference interval, not a population-wide or causal confidence statement. It does not redo sample selection or median estimation. Source data include purchase-experience ratings rather than pure product-quality ratings.

Reproduce the independent checks with `python verify.py`; results are written to `results/validation.txt`.
