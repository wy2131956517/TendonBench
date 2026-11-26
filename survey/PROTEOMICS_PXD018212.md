# PXD018212 mzTab signal gates

**NOT an LLM evaluation.** 13 mzTab files (11 repaired from PRIDE `generated/` dir) parsed to per-protein PSM counts; log1p + per-protein z.

mzTab type is *Identification*, so this is semi-quantitative only. Common proteins across all 13 samples: **36**.

| task | N | counts | majority | chance | logreg | rf | verdict |
|---|---:|---|---:|---:|---:|---:|---|
| IFM vs FM (all 13) | 13 | 0:6, 1:7 | 0.538 | 0.5 | 1.0 | 0.929 | **strong** |
| AT vs ATT (all 13) | 13 | 0:5, 1:8 | 0.615 | 0.5 | 0.412 | 0.475 | **weak / none** |
| IFM vs FM within AT | 8 | 1:5, 0:3 | 0.625 | 0.5 | 1.0 | 1.0 | **strong** |

=> At least one axis clears the gate; items can be built if sample size and prompt panel permit.
