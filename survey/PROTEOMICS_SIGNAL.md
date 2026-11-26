# PXD029202 LFQ signal gate

**NOT an LLM evaluation.** Classical-ML gate on the MaxQuant LFQ table that is already in `raw/pride/PXD029202/proteinGroups.txt` (56 LFQ columns, 27 DX/SN patient pairs).

This **overturns** `PROTEOMICS_REVIEW.md`'s claim that only raw intensity was available and a supplementary LFQ table had to be downloaded. The LFQ intensities are present locally.

- proteins (raw): 1520
- proteins (>=70% complete): 254
- paired patients: 27
- proteins with |mean DX-SN delta|>0.3 and >75% consistent sign: 0

| model | balanced acc (leave-one-patient-out) | acc |
|---|---:|---:|
| logreg | 0.407 | 0.407 |
| rf | 0.426 | 0.426 |

**Verdict: weak / none** (best bacc 0.426, majority 0.500, chance 0.5)

=> Label not recoverable from LFQ features; do NOT construct items. Investigate normalization/imputation or drop this data source.

## Cross-check (multiple normalizations / thresholds)

To avoid a false negative from one particular preprocessing choice, the gate was re-run
with three completeness thresholds (0.3 / 0.5 / 0.7), both protein-centric and
sample-centric z-scoring, and both logistic regression and random forest:

| completeness | proteins | logreg bacc | rf bacc |
|---|---:|---:|---:|
| >=0.3 | 599 | 0.426 | 0.500 |
| >=0.5 | 414 | 0.444 | 0.463 |
| >=0.7 | 254 | 0.481 | 0.426 |

Mann-Whitney U test (p<0.05, completeness>=0.5): **30 / 414** proteins differ — far
fewer than the paper's claimed 390, and not enough to form a generalizable signature.

Conclusion is stable: **weak / none under every variant**. Do not build items from
PXD029202 unless genuinely different quantitative data is obtained.
