# PXD029202 labeled LFQ signal gates

**NOT an LLM evaluation.** Classical-ML gates on the dedicated LFQ table `HF2_Junyu_Dialysates_LFQ_v2.xlsx` from PRIDE (Proteome Discoverer, 1891 proteins x 56 samples), which carries explicit group labels.

This is the table the project actually needed — it is DIFFERENT from `proteinGroups.txt`. Sample labels: `Healthy`/`Injured` (dialysate side) and `less_than_70`/`more_than_90` (1-yr ATRS outcome group).

Proteins usable after log2 + imputation: 1891

| task | N | class counts | majority | chance | logreg bacc | rf bacc | verdict |
|---|---:|---|---:|---:|---:|---:|---|
| Injured vs Healthy (all) | 56 | 0:28, 1:28 | 0.5 | 0.5 | 0.875 | 0.821 | **strong** |
| Outcome >90 vs <70 (all) | 56 | 0:28, 1:28 | 0.5 | 0.5 | 0.911 | 0.714 | **strong** |
| Outcome within Injured | 28 | 0:14, 1:14 | 0.5 | 0.5 | 0.857 | 0.75 | **strong** |
| Outcome within Healthy | 28 | 0:14, 1:14 | 0.5 | 0.5 | 0.857 | 0.786 | **strong** |

=> At least one labeled task has signal; a proteomics item set can be built from that axis and re-checked by the main gate.
