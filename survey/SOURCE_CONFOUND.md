# TendonBench — source-confound check

Within-source balanced accuracy for every task that pools more than one dataset. A large drop from the pooled score indicates the pooled task was partly solvable by recognising the cohort/platform rather than the biology.

| task | source subset | n | within-source balanced acc |
|---|---|---:|---:|
| TB-0001 | GSE26051 | 42 | 0.633 |
| TB-0004 | GSE108933 | 6 | 1.000 |
| TB-0004 | GSE293788 | 14 | 0.786 |
| TB-0007 | GSE180836 | 438 | 0.619 |
| TB-0008 | GSE173770 | 6 | 1.000 |
| TB-0008 | GSE291185 | 18 | 1.000 |
| TB-0017 | GSE180836 | 131 | 0.939 |
| TB-0017 | GSE26051 | 310 | 0.955 |
| TB-0017 | (跨来源配对) | 459 | 不计入 |
