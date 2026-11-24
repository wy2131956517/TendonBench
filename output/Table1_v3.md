# Table 1 — TendonBench v0.3 composition and prompt length

Token counts use the `cl100k_base` tokenizer over the prompt (system + user turns), matching the statistic reported in the LongevityBench release.

| ID | Task | Group | Format | Metric | Units | N | Tokens mean / median / p90 / max / total | Source |
|---|---|---|---|---|---|---:|---|---|
| TB-0001 | Tendon Lesional Status / Binary | Tendon State | binary | accuracy | — | 42 | 535 / 535 / 535 / 535 / 22,470 | GSE26051 |
| TB-0002 | Tendon State / Pairwise (within-donor) | Tendon State | pairwise | accuracy | — | 23 | 989 / 989 / 989 / 989 / 22,747 | GSE26051 |
| TB-0003 | Rotator Cuff Tear / Binary | Rotator Cuff | binary | accuracy | — | 31 | 538 / 538 / 538 / 538 / 16,678 | GSE180836 |
| TB-0004 | Tendinopathy / Binary | Tendinopathy | binary | accuracy | — | 20 | 514 / 514 / 514 / 514 / 10,280 | GSE293788 |
| TB-0005 | Symptom Status / Binary | Symptom Status | binary | accuracy | — | 13 | 533 / 533 / 533 / 533 / 6,929 | GSE298211 |
| TB-0006 | Tendon Age Difference / Regression | Tendon Age | regression | mae | years | 900 | 958 / 958 / 958 / 958 / 862,200 | GSE180836 |
| TB-0007 | Tendon Age / Ternary | Tendon Age | ternary | accuracy | years | 438 | 1,003 / 1,003 / 1,003 / 1,003 / 439,314 | GSE180836 |
| TB-0008 | Developmental Stage / Binary | Developmental Stage | binary | accuracy | — | 24 | 516 / 516 / 516 / 516 / 12,384 | GSE291185 |
| TB-0009 | Loading Regimen / Multiclass | Loading Regimen | multiclass | accuracy | — | 18 | 571 / 571 / 571 / 572 / 10,279 | GSE273566 |
| TB-0010 | Scaffold Alignment / Binary | Scaffold | binary | accuracy | — | 48 | 533 / 533 / 533 / 533 / 25,584 | GSE190085 |
| TB-0011 | Scaffold Pore Size / Binary | Scaffold | binary | accuracy | um | 48 | 552 / 552 / 552 / 552 / 26,496 | GSE190085 |
| TB-0012 | Tissue Identity / Multiclass | Tissue Identity | multiclass | accuracy | — | 26 | 543 / 543 / 543 / 543 / 14,118 | GSE106292 |
| TB-0013 | Spatial Compartment / Multiclass | Spatial | multiclass | accuracy | — | 2,322 | 569 / 569 / 569 / 569 / 1,321,218 | Zenodo Visium |
| TB-0014 | Enthesis / Binary | Spatial | binary | accuracy | — | 1,158 | 544 / 544 / 544 / 544 / 629,952 | Zenodo Visium |
| TB-0015 | Tendon vs Paratenon / Pairwise | Spatial | pairwise | accuracy | — | 515 | 1,018 / 1,018 / 1,018 / 1,018 / 524,270 | Zenodo Visium |
| TB-0016 | Marker Gene Generation / Generation | Generation | generation | jaccard | — | 10 | 85 / 84 / 92 / 92 / 852 | GSE293788 |
| TB-0017 | Tendon Age / Pairwise | Tendon Age | pairwise | accuracy | years | 900 | 957 / 957 / 957 / 957 / 861,300 | GSE180836 |
| TB-0018 | Tendon-on-Chip Treatment / Multiclass | Tendon-on-Chip | multiclass | accuracy | — | 24 | 560 / 560 / 560 / 560 / 13,439 | GSE244543 |
| TB-0019 | Endothelial Co-culture / Binary | Tendon-on-Chip | binary | accuracy | — | 24 | 544 / 544 / 544 / 544 / 13,056 | GSE244543 |
| TB-0021 | Tendon State (snRNA) / Multiclass | Tendon State | multiclass | accuracy | — | 23 | 511 / 511 / 511 / 511 / 11,753 | cellxgene_achilles_healthy |
| **total** | **6,607 rows, 20 tasks** | | | | | **6,607** | **629 / — / — / — / 4,845,319** | |

## Format coverage

- `multiclass`: 2,413 rows (36.5%)
- `pairwise`: 1,438 rows (21.8%)
- `binary`: 1,408 rows (21.3%)
- `regression`: 900 rows (13.6%)
- `ternary`: 438 rows (6.6%)
- `generation`: 10 rows (0.2%)

## Notes

- `units` is empty for tasks where the answer is a category.
- Prompt tokens are dominated by the 48–53 gene expression paragraph, which is why every task sits in a narrow band.
- The largest task (TB-0013, 2,322 rows) is a spatial task; see `survey/EVAL_PROTOCOL.md` for why the headline score is a macro average over tasks rather than a row-weighted accuracy.

