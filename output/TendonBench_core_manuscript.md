# TendonBench: A Focused Benchmark for Tendon Degeneration

**Version 0.2 (focused core) — single-question design, Datasets & Benchmarks style**

Authors: Yu Wang, et al. (Zhejiang University–University of Edinburgh Joint Institute, Haining)
Date: 2026-11-22

---

## Abstract

We present TendonBench, a benchmark that evaluates whether a model can read tendon molecular profiles and judge **degeneration** — the tendon analog of the "young vs. old" question that organizes LongevityBench (Insilico Medicine, *Cell* 2026). Following the official design principle of *one core biological quantity, asked in a small set of fixed formats, replicated across data sources*, TendonBench v0.2 poses a single question — *is this tendon healthy or degenerated?* — in two formats (binary classification and pairwise comparison) across two real, peer-reviewed GEO transcriptomic datasets (GSE26051, n=46; GSE190085, n=48), yielding **141 prompts**. Every item uses an 11-field schema byte-compatible with LongevityBench and carries verifiable, published disease-state labels plus full provenance. Donor-grouped ML baselines reach 0.806 (random forest) and 0.979 (logistic regression) for binary degeneration classification on the two sources, and 23/23 and 24/24 for within-condition pairwise comparison. We release the data, reproducible code, and this datasheet, and document a roadmap that extends the same single question to additional sources and to ordinal degeneration-grade formats.

---

## 1. Design rationale: one question, asked cleanly

LongevityBench is organized around a single dominant quantity — **age** — asked as multiclass (age bracket), pairwise (who is older), and regression (exact age), replicated across DNAm, transcriptomic, clinical, and proteomic sources; a second quantity (mortality) is asked similarly. Its strength is *focus*: the same biological question, in consistent formats, across every source.

TendonBench adopts exactly this principle. The core quantity is **tendon degeneration** (healthy ↔ tendinopathic), the central pathological axis of tendon disease and the natural analog of aging. We ask it in two formats that map directly onto the official paradigm:

- **Binary** — *Is this tendon sample degenerated or healthy?* (analog of a yes/no biological-state question).
- **Pairwise** — *Which of two tendon samples is degenerated?* (analog of "who is older").

Each format is replicated per data source. Earlier multi-topic drafts (scaffold alignment, fiber diameter, gene-set state, protocol correctness) are **removed from the core** because they introduce unrelated questions; they are retained only as an optional auxiliary track, not part of the focused benchmark.

---

## 2. Composition (Table 1)

| Task ID | Question format | Data source | Samples | N prompts |
|---|---|---|---|---:|
| TB-0001 | Degeneration / Binary | GSE26051 (microarray) | 46 (23 pairs) | 46 |
| TB-0002 | Degeneration / Pairwise | GSE26051 (microarray) | 23 donors | 23 |
| TB-0003 | Degeneration / Binary | GSE190085 (RNA-seq) | 48 (6 donors) | 48 |
| TB-0004 | Degeneration / Pairwise | GSE190085 (RNA-seq) | 6 donors | 24 |
| **Total** | **1 question, 2 formats, 2 sources** | | | **141** |

---

## 3. Data and labels (all public, peer-reviewed)

**GSE26051.** Millar NL, et al. *Regulation of gene expression in human tendinopathy.* BMC Musculoskelet Disord 12:86 (2011). doi:10.1186/1471-2474-12-86. 46 samples = 23 donors × {non-lesional, lesional}; GPL570; publisher-normalized, log2. Binary label = disease-state field; pairwise = within-donor lesional vs non-lesional.

**GSE190085.** *Electrospun Scaffold Micro-Architecture Induces an Activated Transcriptional Phenotype within Tendon Fibroblasts.* Front Bioeng Biotechnol 9:795748 (2021). doi:10.3389/fbioe.2021.795748. PMID 35096791. 48 samples = 6 donors (3 healthy, 3 diseased) × scaffold conditions; featureCounts hg38/Ensembl94; CPM + log2. Binary label = disease-state field; pairwise = a diseased sample matched to a healthy sample of identical scaffold alignment + fiber diameter (isolating disease state).

**Common gene panel (52):** collagens, proteoglycans, tenogenic markers (TNMD/SCX/MKX), MMPs/ADAMTS/TIMPs, inflammation (IL6/IL1B/TNF/PTGS2/CXCL8/CCL2), ectopic-fate (ACAN/SOX9/RUNX2/PPARG), myofibroblast (ACTA2/TAGLN), growth factors (TGFB1/CTGF/FGF2). The identical panel is used across both sources so the question is asked uniformly.

---

## 4. Schema (byte-compatible with LongevityBench)

11 columns: `lb_id, pool, display_name, display_group, domain, format, metric, units, messages, task, metadata`. `messages` = 3-turn `system/user/assistant`; `assistant` = gold option letter; `metadata` = JSON provenance (source, GSM/sample, donor, disease state, platform, label). Binary option order is randomized per item (seed 42) to prevent position bias. Verified against the official `benchmark.parquet`.

Example (TB-0001):
> Is this tendon sample degenerated (tendinopathy) or healthy? Answer with one letter.
> Options: A. Healthy  B. Degenerated
> Tendon gene expression profile (log2 normalized, 52 tendon-relevant genes): COL1A1: 10.42 …

---

## 5. Baselines (Table 2, donor-grouped CV)

| Task | Model | Accuracy | ±Std |
|---|---|---:|---:|
| TB-0001 | Majority class | 0.500 | 0.000 |
| TB-0001 | Logistic regression | 0.764 | 0.193 |
| TB-0001 | Random forest | **0.806** | 0.117 |
| TB-0002 | Logistic-score pairwise | **1.000 (23/23)** | — |
| TB-0003 | Majority class | 0.500 | 0.000 |
| TB-0003 | Logistic regression | **0.979** | 0.047 |
| TB-0003 | Random forest | 0.958 | 0.059 |
| TB-0004 | Logistic-score pairwise | **1.000 (24/24)** | — |

**Interpretation.** Degeneration carries a strong, real transcriptomic signature: trained models separate healthy from degenerated tendon well, and within-donor / within-condition pairwise comparison removes inter-individual noise so ranking is near-perfect. This is expected and honest — the benchmark's discriminating power lies in whether a *general-purpose LLM, reading raw expression values zero-shot*, can recover the same judgment without task-specific training. LLM exact-match evaluation is supported by `evaluate.py` (API key required) and reported separately.

---

## 6. Datasheet (summary)

- **Motivation:** a focused, comparable yardstick for tendon-degeneration reasoning.
- **Composition:** 141 instances; 1 question; 2 formats; 2 sources; 3-turn messages + JSON provenance.
- **Collection/preprocessing:** public GEO + GPL570; gzip-verified downloads; probe→gene / Ensembl→symbol collapse; log2 / log2-CPM; 52-gene panel; deterministic labels.
- **Uses:** benchmarking LLMs/ML on tendon state; not for clinical diagnosis.
- **Distribution:** `tendonbench_core.parquet` (+ mini), composition/baseline CSVs, code, this datasheet.
- **Ethics:** public de-identified human research data; cite the two original papers; no new subjects.

---

## 7. Roadmap (same question, more sources and formats)

- **More sources for the same binary/pairwise question:** GSE180836 (tear tissue, n=31), GSE226742 (n=30), GSE288444 (n=29), GSE293788 (n=14).
- **Ordinal degeneration-grade format (multiclass):** add when a graded source (e.g., histological Bonar grade or injury-stage cohort) provides a public gold grade — mirroring the official age-bracket multiclass.
- **Regression (continuous degeneration score):** reserved; requires a public continuous gold score.
- **Auxiliary track (separate, not core):** scaffold mechanobiology, gene-set state, protocol reasoning — kept out of the focused core to preserve the single-question design.

**Scope constraints honored:** no de novo peptide design; no model fine-tuning assumed; evaluation targets off-the-shelf LLMs.

---

## 8. Reproducibility

Linux, Python 3.12, pandas 2.2.3, pyarrow 26.0.1, scikit-learn 1.9.1. Pipeline in `src/`: `parallel_download.py` → `parse_gse26051.py` / `build_gse190085.py` → `build_core.py` → `ml_baseline_core.py` → schema validation. Seeds fixed; labels recomputable from public inputs.

## 9. References

1. Millar NL, et al. BMC Musculoskelet Disord 12:86 (2011). doi:10.1186/1471-2474-12-86.
2. Front Bioeng Biotechnol 9:795748 (2021). doi:10.3389/fbioe.2021.795748. PMID 35096791.
3. LongevityBench / Longevity-LLM / Longevity Claw. Insilico Medicine, *Cell* (2026).
4. GEO: GSE26051, GSE190085, GPL570 (ncbi.nlm.nih.gov/geo).
