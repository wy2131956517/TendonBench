# TendonBench — State-Axis Benchmark (design, v1.0)

**Companion to:** Zhavoronkov et al., *An open benchmark and language models for AI in aging biology*, Cell 189(19):5980–5994.e8 (2026), doi:10.1016/j.cell.2026.08.026.

## 1. Design principle (learned from the official benchmark)
LongevityBench asks **one core quantity** (chronological/biological age) and probes it across many sources in a few fixed question formats (multiclass / pairwise / regression / binary). TendonBench adopts the same structure but the core quantity is **tendon biological state**, with four labels:

> **Neonatal (新生) · Mature-healthy (成熟健康) · Aged (衰老) · Pathological (病理)**

One question — *"what biological state is this tendon in?"* — asked in the paper's three classification formats. This is deliberately focused (not a miscellany of unrelated tasks).

## 2. Tasks (Table 1)
| Task ID | Format | State labels | N | Source |
|---|---|---|---|---|
| TB-0001 | State / Multiclass | Neonatal · Mature-healthy · Aged · Pathological | 50 | GSE26051 + GSE272888 |
| TB-0002 | State / Pairwise | Pathological vs Mature-healthy | 23 | GSE26051 |
| TB-0003 | State / Binary | Pathological vs Healthy | 42 | GSE26051 |
| **Total** | | | **115** | |

- **Multiclass**: four options A–D, answer one letter (mirrors the paper's age-decade multiclass).
- **Pairwise**: two profiles, "which is pathological?" (mirrors the paper's pairwise comparison).
- **Binary**: "pathological or healthy?" (mirrors the paper's binary).

## 3. Ground truth (real, published labels)
- **Neonatal** = mouse postnatal day-0 tendon, GSE272888 (P0, n=8; PLOS Genetics 2025, doi:10.1371/journal.pgen.1011902).
- **Mature-healthy** = human healthy (non-lesional) tendon, donor age ≤50, GSE26051 (n=12; Millar et al. 2011, doi:10.1186/1471-2474-12-86).
- **Aged** = human healthy tendon, donor age ≥60, GSE26051 (n=7; same source, real donor ages).
- **Pathological** = human lesional (tendinopathic) tendon, GSE26051 (n=23).

The Mature-healthy / Aged split uses **real donor age** from the source metadata (a ≤50 vs ≥60 gap; ambiguous 51–59 excluded), exactly analogous to the paper's age stratification. All human states come from a single platform (GSE26051, Affymetrix GPL570) to avoid platform confounding.

## 4. Input representation
Each prompt lists a **53-gene tendon-relevant panel** (intersection of GSE26051 and GSE272888 orthologs; matrix/ECM, tenogenic, catabolic, inflammatory, adipogenic/osteogenic markers). Values are **per-sample z-scores of log2 expression**, a standardization that reduces cross-species/platform scale differences so the four states are comparable. System prompt: *"You are a biomedical AI specialized in tendon biology…"*.

## 5. Schema compatibility
Byte-compatible with the official parquet: the same **11 fields** (`lb_id, pool, display_name, display_group, domain, format, metric, units, messages, task, metadata`); `messages` = NumPy object array of system/user/assistant dicts; `pool` slug `geotendon_state_{format}`; `display_group` "GEO Tendon State"; `domain` transcriptomics; `metric` accuracy. Drops into the released evaluation harness unchanged.

## 6. Limitations (stated, not hidden)
- **Neonatal is mouse** (human fetal tendon expression is a 3.3 GB single-cell object, not processed here). This is a cross-species class; per-sample standardization mitigates but does not eliminate species signal. A human-fetal neonatal class is the priority extension.
- **Small N** (50 multiclass samples; Aged n=7). This is a focused, real-data pilot, not the paper's 25k scale; expansion needs more aged/fetal tendon cohorts.
- **No scores reported here by design** — the benchmark (questions + ground truth + schema) is established first; baseline evaluation is a separate subsequent step.

## 7. Files
- `tendonbench_state.parquet` — 115 prompts, official schema.
- `tendonbench_state_mini.parquet` — 24-prompt balanced subset (8 per task).
- `composition_state.csv` — task composition.
- `TendonBench_state_Table1.png` — paper-style composition table.
- `src/build_state.py` — deterministic builder (seed 42); `src/render_state_table.py` — figure.

## References
1. Zhavoronkov A, et al. Cell 2026;189(19):5980–5994.e8. doi:10.1016/j.cell.2026.08.026.
2. Millar NL, et al. BMC Musculoskelet Disord 2011;12:86. doi:10.1186/1471-2474-12-86. (GSE26051)
3. GSE272888. PLOS Genetics 2025. doi:10.1371/journal.pgen.1011902.
