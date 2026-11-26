# TendonBench — structural & fairness validation

Volume: `output/tendonbench_v3.parquet`  
Rows: **6775** · tasks: **23** · groups: **13** · formats: **6** · columns: **11**

This report contains **no model scores**. It only verifies form and checks for degenerate-solution leakage.

## 1. Verdict

**PASS** — schema, message structure, answer keys and position balance all satisfy the release criteria.


## 2. Per-task composition and chance levels

| task | pool | format | N | options | answers | skew | majority-label share | constant-prediction MAE |
|---|---|---|---:|---:|---|---|---:|---:|
| TB-0001 | `tendon_lesional_status_binary` | binary | 42 | 2 | {'A': 21, 'B': 21} | A (50%) | 0.548 | — |
| TB-0002 | `tendon_state_within_donor_pairwise` | pairwise | 23 | 2 | {'A': 12, 'B': 11} | A (52%) | — | — |
| TB-0003 | `rotator_cuff_tear_binary` | binary | 31 | 2 | {'A': 16, 'B': 15} | A (52%) | 0.516 | — |
| TB-0004 | `tendinopathy_healthy_binary` | binary | 20 | 2 | {'A': 10, 'B': 10} | A (50%) | 0.5 | — |
| TB-0005 | `tendon_symptom_status_binary` | binary | 13 | 2 | {'A': 7, 'B': 6} | A (54%) | 0.538 | — |
| TB-0006 | `tendon_age_difference_regression` | regression | 900 | 0 | — | -7 (4%) | — | 13.98 |
| TB-0007 | `tendon_age_ternary` | ternary | 438 | 3 | {'A': 146, 'B': 146, 'C': 146} | A (33%) | — | — |
| TB-0008 | `tendon_developmental_stage_binary` | binary | 24 | 2 | {'A': 12, 'B': 12} | A (50%) | 0.5 | — |
| TB-0009 | `tendon_loading_regimen_multiclass` | multiclass | 18 | 5 | {'A': 4, 'B': 4, 'C': 4, 'D': 3, 'E': 3} | A (22%) | 0.333 | — |
| TB-0010 | `scaffold_alignment_binary` | binary | 48 | 2 | {'A': 24, 'B': 24} | A (50%) | 0.5 | — |
| TB-0011 | `scaffold_pore_size_binary` | binary | 48 | 2 | {'A': 24, 'B': 24} | A (50%) | 0.5 | — |
| TB-0012 | `musculoskeletal_tissue_identity_multiclass` | multiclass | 26 | 5 | {'A': 6, 'B': 5, 'C': 5, 'D': 5, 'E': 5} | A (23%) | 0.5 | — |
| TB-0013 | `visium_compartment_multiclass` | multiclass | 2322 | 4 | {'A': 581, 'B': 581, 'C': 580, 'D': 580} | A (25%) | 0.258 | — |
| TB-0014 | `visium_enthesis_binary` | binary | 1158 | 2 | {'A': 579, 'B': 579} | A (50%) | 0.5 | — |
| TB-0015 | `visium_tendon_vs_paratenon_pairwise` | pairwise | 515 | 2 | {'A': 258, 'B': 257} | A (50%) | — | — |
| TB-0016 | `tendon_marker_gene_generation` | generation | 10 | 0 | — | FBN1, HIF1A, (10%) | 0.1 | — |
| TB-0017 | `tendon_age_pairwise` | pairwise | 900 | 2 | {'A': 450, 'B': 450} | A (50%) | — | — |
| TB-0018 | `tendon_chip_treatment_multiclass` | multiclass | 24 | 4 | {'A': 6, 'B': 6, 'C': 6, 'D': 6} | A (25%) | 0.25 | — |
| TB-0019 | `tendon_chip_endothelium_binary` | binary | 24 | 2 | {'A': 12, 'B': 12} | A (50%) | 0.5 | — |
| TB-0021 | `tendon_state_cellxgene_multiclass` | multiclass | 23 | 4 | {'A': 6, 'B': 6, 'C': 6, 'D': 5} | A (26%) | 0.435 | — |
| TB-0022 | `tendon_dialysate_injury_status_binary` | binary | 56 | 2 | {'A': 28, 'B': 28} | A (50%) | 0.5 | — |
| TB-0023 | `tendon_dialysate_healing_outcome_binary` | binary | 56 | 2 | {'A': 28, 'B': 28} | A (50%) | 0.5 | — |
| TB-0024 | `tendon_dialysate_state_multiclass` | multiclass | 56 | 4 | {'A': 14, 'B': 14, 'C': 14, 'D': 14} | A (25%) | 0.25 | — |

`majority-label share` is the accuracy a constant-label classifier would reach; it is the honest floor for each single-sample task. For pairwise tasks the floor is 0.5 by construction.

## 3. What is checked automatically

- exact 11-column schema in official order, no nulls outside `units`
- one display_name / pool / format / domain / metric per `lb_id`
- `task == pool` (official semantics: slug, not the TB id)
- exactly 3 messages with roles `system` / `user` / `assistant`
- choice formats: gold answer is one of the letters actually offered
- binary/pairwise = 2 options, ternary = 3, multiclass 2-6
- regression: numeric answer, no Options line
- generation: comma-separated gene list, no Options line
- no duplicated (task, prompt) pairs
- metadata parses as a JSON object carrying `source` and `follow_up`
- no choice task is solvable by a fixed answer letter (>70% share)

