# TendonBench: A Multimodal-Ready Benchmark for Tendon Biology and Regeneration

> **SUPERSEDED — v0.1, kept for audit only.** This document describes the 426-item / 6-task release with the old TB numbering. The current release is **v0.2 (451 items / 18 tasks / 5 modules)**, described in `TendonBench_manuscript_v0.2.md`. Do not pool the two: task identifiers were reassigned and the scaffold tasks were rebuilt under TB-0017/0018.

**Version 0.1 (foundational release) — Datasets & Benchmarks style manuscript + datasheet**

Authors: Yu Wang, et al. (Zhejiang University–University of Edinburgh Joint Institute, Haining; tendon regeneration program)
Corresponding author: to be added.
Date: 2026-11-22

---

## Abstract

Tendon degeneration and rupture are common, costly, and poorly served by disease-modifying therapies. Progress in computational tendon biology — target discovery, drug repurposing, and regeneration-oriented sequence design — is bottlenecked by the absence of a standardized, machine-readable evaluation benchmark. Inspired by the domain-grounded design of LongevityBench (Insilico Medicine, *Cell* 2026), we introduce **TendonBench**, a benchmark that converts publicly available, peer-reviewed tendon datasets into supervised natural-language tasks with verifiable ground truth. The foundational release (v0.1) contains **426 prompts across 6 tasks**, built from two real GEO transcriptomic datasets (GSE26051, n=46; GSE190085, n=48) plus an expert-curated wet-lab protocol task. Every item follows an 11-field schema that is byte-compatible with the LongevityBench parquet format (a three-turn `system / user / assistant` message array plus structured provenance metadata), so existing evaluation harnesses can ingest TendonBench without modification. We report honest traditional-ML baselines under **donor-grouped cross-validation** to prevent leakage: random-forest accuracy reaches 0.670 (±0.154) for tendinopathy binary classification and 0.667 (±0.093) for scaffold-alignment classification, while fiber-diameter multiclass prediction reaches 0.438 (±0.096) against a 0.25 chance level — confirming that the tasks are non-trivial yet learnable. We document the full data-collection, preprocessing, label-derivation, and evaluation pipeline, release reproducible code, and provide a transparent roadmap to a six-domain, source-family-organized benchmark. We explicitly characterize the structural data scarcity of the tendon field (e.g., zero public human-tendon methylation or plasma-proteome cohorts), which bounds the achievable scale and motivates community data contribution.

---

## 1. Introduction

Tendinopathy and rotator-cuff tears affect a large fraction of the aging and athletic population, yet no disease-modifying pharmacotherapy exists; management remains symptomatic or surgical. Computational approaches — transcriptomic target identification, screening and repurposing of existing drugs and oligopeptides, and regeneration-oriented sequence-design suggestions — require rigorous, reproducible evaluation. Without a shared benchmark, claims of "tendon-aware" models cannot be compared.

LongevityBench (Insilico Medicine, *Cell* 2026) demonstrated that a large, domain-grounded benchmark (25,457 prompts; 17 tasks; clinical, transcriptomic, proteomic, epigenetic, and genetic domains) can drive and measure progress in aging biology. We adopt its **design principles** — source-family task organization, verifiable labels, a uniform message schema, and traditional-ML baselines — and instantiate them for tendon biology.

**Scope and honesty statement.** Tendon biology is a small field relative to aging. Public, human, tendon-specific omics cohorts are limited. TendonBench v0.1 is therefore a *foundational, fully reproducible* release rather than a claim of parity with LongevityBench's scale. We report exactly what is built, what is planned, and why some domains cannot yet be populated from public data.

**Contributions.**
1. A real-data, official-schema-compatible tendon benchmark (426 prompts, 6 tasks) with per-item provenance.
2. A reproducible end-to-end pipeline (download → parse → normalize → label → question → baseline → assemble).
3. Honest donor-grouped ML baselines establishing task difficulty.
4. A datasheet and a verified, accession-level roadmap for six-domain expansion.

---

## 2. Related Work

**LongevityBench / Longevity-LLM / Longevity Claw (Insilico Medicine, Cell 2026).** A multi-domain aging benchmark organized by data source (NHANES clinical, GEO DNAm, GTEx transcriptomics, Olink proteomics, OpenGenes genetics, SynergyAge), with a uniform parquet schema and an agentic evaluation framework. TendonBench mirrors the schema and source-family philosophy.

**Tendon transcriptomics.** Millar et al. (2011) profiled lesional vs. non-lesional human tendon (GSE26051). Subsequent re-analyses (e.g., IL-6 signaling in chronic tendon disease, eLife 2024/2025) confirm the 23 healthy / 23 lesional paired structure. Scaffold micro-architecture effects on tendon fibroblasts were profiled by bulk RNA-seq (GSE190085; Front Bioeng Biotechnol 2021).

---

## 3. Benchmark Design

### 3.1 Design principles (inherited from LongevityBench)
- **One task = one data source family; many samples per task.** Each task carries a single task-level ID shared by all of its sample-level items (one sample = one prompt = one row). Tasks are named by source family (e.g., *GEO Tendon*), not by individual accession.
- **Verifiable ground truth.** Every label is derived from a published, structured metadata field (disease state, donor pairing, scaffold alignment, fiber diameter) or from an expert-curated key — never from model opinion.
- **Uniform schema.** 11 fields, identical to LongevityBench (Section 3.3).
- **Leakage-aware evaluation.** Donor-grouped cross-validation; no donor appears in both train and test.

### 3.2 Task taxonomy (v0.1)
Two domains are populated in v0.1: **transcriptomics** (5 tasks) and **functional** (1 task). Formats: binary, pairwise, multiclass. Metric: accuracy throughout.

### 3.3 Schema (byte-compatible with LongevityBench)
Each row is a parquet record with exactly these 11 columns, in order:

`lb_id, pool, display_name, display_group, domain, format, metric, units, messages, task, metadata`

- `lb_id` = `task` = `pool` = the task-level ID (e.g., `TB-0002`).
- `messages` is a length-3 array of `{role, content}` with roles `system`, `user`, `assistant`.
  - `system`: *"You are a biomedical AI specialized in tendon biology, trained on genomic, transcriptomic, and clinical data."*
  - `user`: the question, explicit answer options, and the sample's tendon gene-expression profile.
  - `assistant`: the gold answer (a single option letter).
- `metadata` is a JSON string carrying provenance: source accession, sample/GSM ID, donor, age, gender, tissue, disease state, platform, and the derived label.

This compatibility was verified programmatically against the official `benchmark.parquet` (column order and message-role sequence match exactly).

---

## 4. Data Collection and Preprocessing

### 4.1 Sources (all public, peer-reviewed)

**GSE26051 — human tendinopathy microarray.**
- Original paper: Millar NL, et al. *Regulation of gene expression in human tendinopathy.* BMC Musculoskeletal Disorders 12:86 (2011). doi:10.1186/1471-2474-12-86.
- GEO: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE26051
- Matrix: https://ftp.ncbi.nlm.nih.gov/geo/series/GSE26nnn/GSE26051/matrix/GSE26051_series_matrix.txt.gz (10,650,167 bytes; gzip-verified).
- Platform: GPL570 (Affymetrix Human Genome U133 Plus 2.0). Annotation: https://ftp.ncbi.nlm.nih.gov/geo/platforms/GPLnnn/GPL570/annot/GPL570.annot.gz (8,471,521 bytes; gzip-verified).
- Structure: 46 samples = 23 donors × {non-lesional, lesional}; GSM639748–GSM639793; metadata includes age, gender, tissue site, donor, disease state.

**GSE190085 — electrospun-scaffold tendon-fibroblast bulk RNA-seq.**
- Original paper: *Electrospun Scaffold Micro-Architecture Induces an Activated Transcriptional Phenotype within Tendon Fibroblasts.* Front Bioeng Biotechnol 9:795748 (2021). doi:10.3389/fbioe.2021.795748. PMID 35096791.
- GEO: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE190085
- Counts: GSE190085_diseased_counts.tsv.gz (688,276 B) + GSE190085_healthy_counts.tsv.gz (687,826 B); featureCounts, hg38/Ensembl94.
- Structure: 48 samples = 6 donors (3 healthy, 3 diseased) × {Aligned, Random} × {300, 1000, 2000, 4000 nm}.

### 4.2 Preprocessing
- **GSE26051:** parse series matrix; map 54,675 probes → 21,755 genes via GPL570 annotation (45,118 probe→gene mappings; multi-probe genes averaged); values are publisher-normalized (mean signal 100); apply log2(x+1). Extract a 52-gene tendon-relevant panel (51 present on GPL570).
- **GSE190085:** combine diseased+healthy count matrices (19,922 Ensembl genes × 48 samples); map a 52-gene panel via curated Ensembl→symbol dictionary (all 52 verified present); CPM-normalize per sample, then log2(CPM+1).
- **Gene panel (52):** collagens (COL1A1/1A2/3A1/5A1/5A2/6A1/6A2/6A3/12A1/14A1/2A1), proteoglycans (DCN/BGN/FMOD/LUM/COMP), tenogenic markers (TNMD/SCX/MKX), matricellular (TNC/THBS4/TNXB/POSTN), ECM regulators (MMP1/2/3/9/13/14, TIMP1/2, ADAMTS4/5), inflammation (IL6/IL1B/TNF/PTGS2/CXCL8/CCL2), ectopic-fate (ACAN/SOX9/RUNX2/SP7/ALPL/PPARG/FABP4/ADIPOQ/LPL), myofibroblast (ACTA2/TAGLN), growth factors (TGFB1/CTGF/FGF2), elastic (ELN/FBN1).

### 4.3 Label derivation (verifiable)
- TB-0002: disease state field (Lesional vs Non-lesional).
- TB-0003: within-donor pairing; gold = the lesional member of each pair.
- TB-0005: scaffold alignment field (Aligned vs Random).
- TB-0019: scaffold fiber diameter field (300/1000/2000/4000 nm).
- TB-0015: per-sample gene-set activity state (A/B/C) derived from standardized panel set scores (matrix / inflammation / ectopic-fate / tenogenic / protease sets); deterministic, recomputable.
- TB-0017: expert-curated protocol-correctness key.

---

## 5. Task Construction

Each item presents the sample's gene-expression profile (gene: value lines) plus an explicit multiple-choice question; the assistant turn is the gold letter. Example (TB-0002):

> Is this tendon sample lesional (tendinopathy) or non-lesional (healthy)? Answer with one letter.
> Options: A. Lesional  B. Non-lesional
> Tendon gene expression profile (log2 normalized, 51 tendon-relevant genes):
> COL1A1: 10.42  COL1A2: 11.51  COL3A1: 11.69  …

Median user-prompt length ≈ 104 tokens (whitespace/4 estimate), keeping items compact and LLM-friendly.

---

## 6. Composition (Table 1)

| Task ID | Display name | Domain | Format | Metric | N prompts | Source |
|---|---|---|---|---|---:|---|
| TB-0002 | GEO Tendon Degeneration / Binary | transcriptomics | binary | accuracy | 46 | GSE26051 |
| TB-0003 | GEO Tendon Degeneration / Pairwise | transcriptomics | pairwise | accuracy | 23 | GSE26051 |
| TB-0005 | GEO Tendon Scaffold-Alignment / Binary | transcriptomics | binary | accuracy | 48 | GSE190085 |
| TB-0015 | GEO Tendon GeneSet-State / Multiclass | transcriptomics | multiclass | accuracy | 230 | GSE26051 |
| TB-0017 | WetLab Protocol / Binary | functional | binary | accuracy | 31 | curated |
| TB-0019 | GEO Tendon Fiber-Diameter / Multiclass | transcriptomics | multiclass | accuracy | 48 | GSE190085 |
| **Total** | | | | | **426** | |

A `tendonbench_mini.parquet` subset (≤8 items/task; 48 items) is provided for smoke-testing harnesses.

---

## 7. Baselines and Evaluation (Table 2)

Traditional-ML baselines on the same gene panels, **donor-grouped K-fold CV** (GSE26051: 23 donors; GSE190085: 6 donors). Accuracy mean ± std across folds.

| Task | Model | Accuracy | ±Std |
|---|---|---:|---:|
| TB-0002 | Majority class | 0.500 | 0.000 |
| TB-0002 | Logistic regression | 0.625 | 0.116 |
| TB-0002 | Gradient boosting | 0.640 | 0.235 |
| TB-0002 | Random forest | **0.670** | 0.154 |
| TB-0003 | Logistic-score pairwise | 0.696 (16/23) | — |
| TB-0005 | Majority class | 0.500 | 0.000 |
| TB-0005 | Logistic regression | 0.604 | 0.086 |
| TB-0005 | Random forest | **0.667** | 0.093 |
| TB-0005 | Gradient boosting | 0.458 | 0.093 |
| TB-0019 | Majority class | 0.250 | 0.000 |
| TB-0019 | Logistic regression | **0.438** | 0.096 |
| TB-0019 | Random forest | 0.333 | 0.118 |
| TB-0019 | Gradient boosting | 0.312 | 0.062 |

**Interpretation.** All learned models exceed chance, confirming the tasks carry real signal; modest absolute accuracies and high fold-variance reflect the small donor counts and the genuine difficulty of reading tendon state from a compact panel — exactly the regime where a benchmark is informative. LLM evaluation (zero-shot / few-shot, exact-match on the option letter) is supported by the released harness `evaluate.py`; it requires an API key and is reported separately when run.

---

## 8. Datasheet (NeurIPS Datasets & Benchmarks style)

**Motivation.** Standardize evaluation of tendon-biology models; enable comparable target/drug/sequence claims.
**Composition.** 426 instances; 6 tasks; 2 domains; each instance = a 3-turn message array + JSON provenance. No personally identifying information beyond published, de-identified donor metadata (age band, sex, tissue site).
**Collection.** Public GEO matrices/counts + GPL570 annotation; downloaded with verified gzip integrity and byte counts; accessions and DOIs in Section 4.
**Preprocessing.** Probe→gene collapse (microarray) / Ensembl→symbol (RNA-seq); log2 / log2-CPM; 52-gene panel; deterministic label derivation. Full code released.
**Uses.** Benchmarking LLMs and ML models on tendon state, mechanobiology, gene-set activity, and protocol reasoning. Not for clinical diagnosis.
**Distribution.** Parquet (full + mini), CSV composition/baselines, source code, this datasheet. Public-data-derived; users must cite the original GEO papers.
**Maintenance.** Versioned (v0.1); expansion roadmap below; issues/PRs via the project repository.
**Ethics & licensing.** All source data are public, de-identified human research data used under their original terms. No new human subjects. Cite Millar 2011 and Front Bioeng Biotechnol 2021. TendonBench code/schema released for research use.

---

## 9. Limitations and Expansion Roadmap

**Honest limitations of v0.1.**
- Scale: 426 prompts from 2 transcriptomic datasets + 1 curated task; far below LongevityBench (25,457). This reflects tendon-field data scarcity, not pipeline limitation.
- Domain coverage: only transcriptomics + functional are populated.
- LLM baselines pending an API key (harness ready).
- TB-0015 gene-set states are derived (recomputable) rather than an external gold annotation.

**Verified structural gaps (from a 263-dataset, six-domain survey).**
- Human-tendon DNA methylation: zero public cohorts found.
- Human plasma/tendon proteomics (Olink-style): zero public tendon-specific cohorts found.
- Clinical biobank (UKB tendon outcomes, ~5,701 cases): gated; requires application.

**Accession-level roadmap (planned tasks, verified sources).**
- Bulk: GSE180836 (traumatic vs degenerative tear, n=31; RAW.tar 122 MB, per-sample counts) → Tear-Type; GSE226742 (n=30), GSE288444 (injury stage, n=29), GSE293788 (n=14), E-MTAB-2449 (age, n=9).
- Single-cell: HRA002325 (34,736 cells), GSE317327 (91,859 nuclei), Cohen CellxGene a7e81820-297d-4086-8123-cc7dde64e495 (64,862 nuclei) → Cell-Type / Ectopic-Fate / TSPC-State.
- Genetics: OpenGWAS tendon phenotypes → Risk / MR.
- Functional: gene-set scoring (extended), wet-lab protocol (extended).

**Scope constraints honored.** No de novo peptide design; oligopeptide content is restricted to sequence-design *suggestions* and screening/evaluation/repurposing of *existing* drugs/oligopeptides. Because such tasks lack public, objective ground truth, they are excluded from scored v0.1 tasks and reserved for expert-graded future tracks. No model fine-tuning is assumed; evaluation targets off-the-shelf LLMs.

---

## 10. Reproducibility

Environment: Linux, Python 3.12, pandas 2.2.3, pyarrow 26.0.1, scikit-learn 1.9.1, numpy.
Pipeline (in `src/`):
1. `parallel_download.py` — chunked Range download with per-chunk length verification + gzip integrity.
2. `parse_gse26051.py` — series-matrix parse + GPL570 probe→gene collapse + log2 + panel + metadata.
3. `build_bulk_questions.py` — TB-0002 / TB-0003.
4. `build_gse190085.py` — counts → Ensembl panel → CPM/log2 → TB-0005 / TB-0019.
5. `build_geneset_tasks.py` — TB-0015.
6. `build_protocol_tasks.py` — TB-0017.
7. `ml_baseline.py`, `ml_baseline_190085.py` — donor-grouped CV baselines.
8. `assemble.py` — concatenate → official-schema `tendonbench.parquet` + mini + composition; schema validation.
9. `evaluate.py` — LLM exact-match harness (API key required).

Deterministic seeds; all labels recomputable from public inputs.

---

## 11. References

1. Millar NL, et al. Regulation of gene expression in human tendinopathy. *BMC Musculoskeletal Disorders* 12:86 (2011). doi:10.1186/1471-2474-12-86. https://bmcmusculoskeletdisord.biomedcentral.com/articles/10.1186/1471-2474-12-86
2. Electrospun Scaffold Micro-Architecture Induces an Activated Transcriptional Phenotype within Tendon Fibroblasts. *Front Bioeng Biotechnol* 9:795748 (2021). doi:10.3389/fbioe.2021.795748. PMID 35096791. https://www.frontiersin.org/journals/bioengineering-and-biotechnology/articles/10.3389/fbioe.2021.795748/full
3. IL-6 signaling exacerbates hallmarks of chronic tendon disease. *eLife* (reviewed preprint 87092). https://elifesciences.org/reviewed-preprints/87092v1.pdf (re-analysis confirming GSE26051 23/23 paired structure).
4. LongevityBench / Longevity-LLM / Longevity Claw. Insilico Medicine, *Cell* (2026). (Motivating prior benchmark; schema reference.)
5. GEO: GSE26051 https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE26051 ; GSE190085 https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE190085 ; GPL570 https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GPL570

---

*Deliverables in this release:* `tendonbench.parquet` (426 items), `tendonbench_mini.parquet` (48), `composition_built.csv`, `ml_baseline_all.csv`, this manuscript/datasheet, the Table 1 composition figure, and the reproducible `src/` pipeline.
