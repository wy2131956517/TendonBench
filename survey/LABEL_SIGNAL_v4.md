# TendonBench — label-predictability check

**No language model is involved.** This report asks only whether a classical classifier can recover the gold label from the 53 z-scores shown in the prompt. It exists to catch tasks whose labels are not encoded in the features.

Features are re-parsed from the released `messages[1]` text, so the check uses exactly what a model would read. Pairwise items use the A−B difference vector. Reported score is balanced accuracy under 5-fold CV (leave-one-out when N<25).

| task | format | N | CV score (balanced acc, or MAE for regression) | baseline (majority share, or constant-predictor MAE) | chance | logreg | rf | verdict |
|---|---|---:|---:|---:|---:|---:|---:|---|
| TB-0001 | binary | 42 | 0.633 | 0.548 | 0.5 | 0.611 | 0.633 | **moderate** |
| TB-0002 | pairwise | 23 | 0.735 | 0.522 | 0.5 | 0.697 | 0.735 | **moderate** |
| TB-0003 | binary | 31 | 0.646 | 0.516 | 0.5 | 0.646 | 0.579 | **moderate** |
| TB-0004 | binary | 20 | 0.8 | 0.5 | 0.5 | 0.8 | 0.8 | **strong** |
| TB-0005 | binary | 13 | 0.845 | 0.538 | 0.5 | 0.845 | 0.762 | **strong** |
| TB-0006 | regression | 900 | 6.92 | 13.98 | nan | nan | nan | **signal** |
| TB-0007 | ternary | 438 | 0.619 | 0.333 | 0.333 | 0.616 | 0.619 | **moderate** |
| TB-0008 | binary | 24 | 0.958 | 0.5 | 0.5 | 0.958 | 0.875 | **strong** |
| TB-0009 | multiclass | 18 | 0.867 | 0.333 | 0.2 | 0.867 | 0.667 | **strong** |
| TB-0010 | binary | 48 | 0.688 | 0.5 | 0.5 | 0.688 | 0.646 | **moderate** |
| TB-0011 | binary | 48 | 0.771 | 0.5 | 0.5 | 0.771 | 0.583 | **strong** |
| TB-0012 | multiclass | 26 | 0.933 | 0.5 | 0.2 | 0.933 | 0.651 | **strong** |
| TB-0013 | multiclass | 2322 | 0.954 | 0.258 | 0.25 | 0.954 | 0.902 | **strong** |
| TB-0014 | binary | 1158 | 0.993 | 0.5 | 0.5 | 0.993 | 0.941 | **strong** |
| TB-0015 | pairwise | 515 | 0.998 | 0.501 | 0.5 | 0.998 | 0.967 | **strong** |
| TB-0016 | generation | 10 | — | — | — | — | — | skipped |
| TB-0017 | pairwise | 900 | 0.886 | 0.5 | 0.5 | 0.886 | 0.776 | **strong** |
| TB-0018 | multiclass | 24 | 0.625 | 0.25 | 0.25 | 0.583 | 0.625 | **moderate** |
| TB-0019 | binary | 24 | 1.0 | 0.5 | 0.5 | 1.0 | 1.0 | **strong** |
| TB-0021 | multiclass | 23 | 0.725 | 0.435 | 0.25 | 0.725 | 0.667 | **moderate** |
| TB-0022 | binary | 56 | 0.893 | 0.5 | 0.5 | 0.893 | 0.821 | **strong** |
| TB-0023 | binary | 56 | 0.643 | 0.5 | 0.5 | 0.643 | 0.589 | **moderate** |
| TB-0024 | multiclass | 56 | 0.607 | 0.25 | 0.25 | 0.589 | 0.607 | **moderate** |

## Interpretation

- **strong**: a linear/ensemble model recovers the label well above chance — the task is solvable from the released features.
- **moderate**: signal present but noisy; expect low LLM scores and wide CIs.
- **weak / none**: the label is not recoverable from these 53 genes. Items are unanswerable in principle and should be fixed or dropped.

Tasks with at least moderate signal: 22/22.


## Caveat

A strong score here does **not** mean an LLM will do well, and a weak score does not prove an LLM must fail (an LLM may use biological priors the panel does not contain). The check bounds *feature-level* solvability only.

