# Data attribution and licensing

Provider: **Olist**.

Source: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

License: [Creative Commons Attribution–NonCommercial–ShareAlike 4.0 International](https://creativecommons.org/licenses/by-nc-sa/4.0/) ([legal text](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode)).

Original CSV files are not redistributed in this repository. `download.py` retrieves them from the original public source; `data/manifest.json` records their SHA-256 hashes.

Changes: selected delivered single-line-item orders, excluded ambiguous reviews and invalid timestamps, joined order/item/review tables, calculated within-product–seller price comparisons, aggregated statistics and produced charts. Original CSV bytes are retained unchanged locally.

Data-derived tables and charts under `results/` and the analysis content of `REPORT.md`, `report.html` and the README are shared under **CC BY-NC-SA 4.0**, with attribution to Olist for the source data and this repository for the transformations. No endorsement by Olist is implied.

The MIT software license does not relicense the source data or these data-derived outputs. Consult the linked CC license for its attribution, noncommercial and share-alike conditions.
