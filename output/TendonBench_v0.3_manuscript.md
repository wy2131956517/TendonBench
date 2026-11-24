> **历史文件（2026-11-22），文件名中的 v0.3 与当前 v0.3 无关。** 当前版本是 `TendonBench_manuscript_v0.3.md`（2026-11-24）。

# TendonBench: A State-Axis Benchmark for Tendon Biology

**Version 0.3 — single-theme, three-format design (binary / pairwise / multiclass)**

Authors: Yu Wang, et al. (Zhejiang University–University of Edinburgh Joint Institute, Haining)
Date: 2026-11-22

---

## Abstract

TendonBench evaluates whether a model can read tendon molecular profiles and judge **biological state** — the tendon analog of the age question that organizes LongevityBench (Insilico Medicine, *Cell* 2026). Following the official principle of *one theme, a small set of fixed formats, replicated across sources*, v0.3 poses tendon-state questions in three formats — binary, pairwise, and multiclass — across three real, peer-reviewed GEO datasets, yielding **184 prompts / 5 tasks**. Two axes are populated: a **degeneration axis** in human tendon (healthy vs pathological; GSE26051 n=46, GSE190085 n=48) and a **developmental-stage axis** in mouse postnatal tendon (P0→P35, six ordered stages; GSE272888 n=43), the latter providing the multiclass format that mirrors the official age-bracket task. All items use an 11-field schema byte-compatible with LongevityBench and carry verifiable published labels plus provenance. Donor-grouped / stratified ML baselines reach 0.806 (human degeneration, random forest), 0.979 (human disease, logistic regression), and 0.672 (six-class developmental stage, random forest; chance 0.167). We document a verified feasibility map for the full five-state vision (neonatal / mature / healthy / aged / pathological) and transparently report which states lack ready public human data.

---

## 1. Design: one theme, three formats

LongevityBench is organized around one dominant quantity (age) asked as multiclass / pairwise / regression across sources. TendonBench's unifying theme is **tendon biological state**, asked in three formats:

- **Binary** — degenerated or healthy?
- **Pairwise** — which of two samples is degenerated?
- **Multiclass** — which developmental stage (P0/P7/P14/P21/P28/P35)?

The degeneration axis (human) and developmental-stage axis (mouse) are separate source-level tasks, exactly as the official keeps source-level tasks separate while sharing one theme. Earlier unrelated topics (scaffold alignment, fiber diameter, gene-set state, protocol) remain excluded from the core.

---

## 2. Composition (Table 1)

| Task ID | Question format | Source | Species | N |
|---|---|---|---|---:|
| TB-0001 | Degeneration / Binary | GSE26051 | Human | 46 |
| TB-0002 | Degeneration / Pairwise | GSE26051 | Human | 23 |
| TB-0003 | Degeneration / Binary | GSE190085 | Human | 48 |
| TB-0004 | Degeneration / Pairwise | GSE190085 | Human | 24 |
| TB-0005 | Developmental-Stage / Multiclass | GSE272888 | Mouse | 43 |
| **Total** | **3 formats, 3 sources** | | | **184** |

---

## 3. Data and labels (public, peer-reviewed)

- **GSE26051** — Millar NL, et al. *Regulation of gene expression in human tendinopathy.* BMC Musculoskelet Disord 12:86 (2011). doi:10.1186/1471-2474-12-86. 23 donors × {non-lesional, lesional}; GPL570; log2.
- **GSE190085** — *Electrospun Scaffold Micro-Architecture… Tendon Fibroblasts.* Front Bioeng Biotechnol 9:795748 (2021). doi:10.3389/fbioe.2021.795748. PMID 35096791. 6 donors × conditions; bulk RNA-seq; CPM+log2. Pairwise matches diseased to healthy at identical scaffold condition.
- **GSE272888** — *Dynamic transcriptional and epigenetic changes define postnatal tendon growth.* PLOS Genetics (2025). doi:10.1371/journal.pgen.1011902. Mouse postnatal tendon, six timepoints P0/P7/P14/P21/P28/P35; Salmon bulk RNA-seq; transcript→gene summed TPM, log2; mouse symbols uppercased to the human panel (Mmp1a/b→MMP1, Ccn2→CTGF). 54-gene panel.

Labels are published fields (disease state, donor pairing, timepoint), never model opinion. Binary option order randomized (seed 42).

---

## 4. Baselines (Table 2)

| Task | Model | Accuracy | ±Std |
|---|---|---:|---:|
| TB-0001 | Random forest | **0.806** | 0.117 |
| TB-0001 | Logistic regression | 0.764 | 0.193 |
| TB-0002 | Logistic-score pairwise | **1.000 (23/23)** | — |
| TB-0003 | Logistic regression | **0.979** | 0.047 |
| TB-0003 | Random forest | 0.958 | 0.059 |
| TB-0004 | Logistic-score pairwise | **1.000 (24/24)** | — |
| TB-0005 | Majority class | 0.186 | 0.000 |
| TB-0005 | Logistic regression | 0.603 | 0.119 |
| TB-0005 | Random forest | **0.672** | 0.114 |

Human degeneration uses donor-grouped CV; mouse developmental stage uses stratified 5-fold (independent biological replicates per timepoint). All learned models exceed chance; the six-class developmental task is genuinely non-trivial. LLM zero-shot exact-match evaluation is supported by `evaluate.py` (API key required).

---

## 5. Five-state vision: verified feasibility map

The proposed full state vocabulary is **neonatal / mature / healthy / aged / pathological**. We verified public-data feasibility per state:

| State | Best public source | Platform / species | Ready? | Blocker |
|---|---|---|---|---|
| Pathological 病理 | GSE26051 lesional; GSE190085 diseased | microarray·bulk / human | ✅ built | — |
| Mature-healthy 成熟健康 | GSE26051 non-lesional; GSE190085 healthy | microarray·bulk / human | ✅ built | "mature"≈"healthy" in tendon → merged |
| Neonatal 新生 | GSE317327 fetal tendon (12/17/20 pcw) | snRNA-seq / human | ⚠️ heavy | h5ad = **3.3 GB**; needs pseudobulk |
| Neonatal 新生 (proxy) | GSE272888 postnatal P0 | bulk / mouse | ✅ built (TB-0005) | cross-species |
| Aged 衰老 | E-MTAB-2449 (Peffers 2015, PMID 25888722) | bulk RNA-seq / human | ⚠️ heavy | **FASTQ only**; needs alignment+quantification |

**Key honest findings.** (1) "Mature" and "healthy" are the same tendon state and cannot be two distinct gold classes without arbitrary age splitting; we merge them. (2) A clean, ready-to-use **human** neonatal or aged tendon expression matrix does not exist publicly: fetal data is a 3.3 GB single-cell object, and the human aging cohort deposits only raw FASTQ. Ready processed alternatives are rodent. We therefore built the developmental multiclass in mouse (clearly labeled) rather than confound a human task with cross-platform fetal pseudobulk, and we leave the human aged axis pending heavy processing.

---

## 6. Limitations

- The developmental-stage task is **mouse** (cross-species relative to the human core); species is explicit in every item's metadata and in Table 1.
- The **aged** state is not yet populated (human FASTQ requires alignment).
- Scale (184) is far below LongevityBench (25,457), reflecting tendon-field data scarcity.
- LLM baselines pending an API key.

## 7. Roadmap

- Authorize heavy processing to add the **human aged** axis (E-MTAB-2449 FASTQ → salmon/STAR → counts) and the **human fetal** axis (GSE317327 h5ad → pseudobulk), enabling a unified human five-state multiclass.
- Add more human degeneration sources (GSE180836/226742/288444) under the same binary/pairwise question.
- Optional ordinal degeneration-grade multiclass when a public graded cohort is available.

## 8. Reproducibility

Linux, Python 3.12, pandas 2.2.3, pyarrow 26.0.1, scikit-learn 1.9.1. `src/`: parallel_download → parse_gse26051 / build_gse190085 / build_mouse_dev (BioMart mouse tx2gene) → build_core → ml_baseline_core / ml_baseline_dev → assemble. Seeds fixed; labels recomputable.

## 9. References

1. Millar NL, et al. BMC Musculoskelet Disord 12:86 (2011). doi:10.1186/1471-2474-12-86.
2. Front Bioeng Biotechnol 9:795748 (2021). doi:10.3389/fbioe.2021.795748. PMID 35096791.
3. Dynamic transcriptional and epigenetic changes define postnatal tendon growth. PLOS Genetics (2025). doi:10.1371/journal.pgen.1011902. GSE272888.
4. Peffers MJ, et al. Transcriptome analysis of ageing in uninjured human Achilles tendon. Arthritis Res Ther (2015). PMID 25888722. E-MTAB-2449.
5. Kurjan et al. Cellular and molecular landscapes of human tendons across the lifespan. (2025). GSE317327.
6. LongevityBench / Longevity-LLM / Longevity Claw. Insilico Medicine, *Cell* (2026).
