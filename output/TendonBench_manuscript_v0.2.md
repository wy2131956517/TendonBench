> **已被 v0.3 取代（2026-11-24）。** 本文描述的 447 题已按用户指令删除，格式为自创、非论文模板。当前版本见 `output/TendonBench_manuscript_v0.3.md`（1,059 题 / 16 任务 / 6 格式 / 校验 0 hard 0 soft）。

# TendonBench v0.2 — A multi-source, schema-compatible benchmark for tendon biology

**Version 0.2 (five-module release). Supersedes v0.1 (426 items / 6 tasks).**

Authors: Yu Wang, et al. (Zhejiang University–University of Edinburgh Joint Institute, Haining; tendon regeneration program)
Corresponding author: to be added.
Date: 2026-11-24

---

## Abstract

Tendon degeneration and rupture are common, costly, and still lack disease-modifying therapy. Computational work on tendon biology — target discovery, repurposing, regeneration-oriented sequence design — is limited by the absence of a shared, machine-readable evaluation set. Building on the source-family design of LongevityBench (Insilico Medicine, *Cell* 2026), we present **TendonBench v0.2**: **447 prompts across 18 tasks and 5 modules**, each derived from public, peer-reviewed data with a verifiable label.

The release spans four measurement regimes: bulk microarray and bulk RNA-seq (human tendinopathy, human peritendinous fibrosis, murine neonatal-to-adult maturation, electrospun-scaffold mechanobiology), single-nucleus RNA-seq (four human tendon atlases, 180,062 nuclei collapsed to 23 donor-level pseudobulk samples), and 10x Visium spatial transcriptomics (three sections, 6,273 in-tissue spots, one 20 post-conception-week donor). Every item follows the 11-field LongevityBench parquet schema and is accompanied by JSON provenance (accession, sample, donor, age, species, modality, derived label).

This release reports **no model scores**. Task definitions changed substantially from v0.1, so previously published baseline numbers no longer apply; we instead publish, for every task, the accuracy a constant-label classifier would obtain, and we ship a structural validator that fails the build on schema violations, invalid answer keys, duplicated prompts, or answer-letter skew. The validator currently reports **zero hard and zero soft failures**. We document, in machine-readable metadata and in Section 8, the confounding structure we could not remove from public data — most importantly that the neonatal class of the four-state task is entirely murine, and that ruptured and control donors differ in age. Naming these limits is part of the contribution: the field's scarcity is structural, not an artefact of curation effort.

---

## 1. Introduction

Tendinopathy and rotator-cuff tears affect a large fraction of the ageing and athletic population, yet management remains symptomatic or surgical. Computational claims about tendon targets, drugs, or regenerative sequences cannot be compared without a common evaluation set.

LongevityBench demonstrated that a large, domain-grounded benchmark (25,457 prompts; 17 tasks) can organise and measure progress in ageing biology. We adopt its **design principles** — one task per source family, verifiable labels, a uniform message schema, provenance metadata — and instantiate them for tendon biology.

**Scope and honesty statement.** Tendon biology is a small field. Public, human, tendon-specific cohorts are few, and most are single-state or single-donor. TendonBench v0.2 is therefore a *foundational, fully reproducible* release, not a claim of parity with LongevityBench's scale. Where a desired comparison is not identifiable from public data, we say so rather than manufacture it (Section 8).

**Contributions.**

1. A five-module, real-data tendon benchmark (447 prompts / 18 tasks) in the official schema, with per-item provenance.
2. Coverage of four measurement regimes — bulk microarray, bulk RNA-seq, snRNA-seq pseudobulk, and spatial transcriptomics — plus a controlled mechanobiology module.
3. A reproducible pipeline (download → parse → normalise → label → question → assemble → validate) that rebuilds the release from raw accessions.
4. A machine-readable confound register and a structural validator, so that known weaknesses travel with the data instead of being discovered by reviewers.
5. Negative results for three source families that cannot currently be populated (Section 10).

---

## 2. Related work

**LongevityBench (Insilico Medicine, *Cell* 2026).** A multi-domain ageing benchmark organised by data source (NHANES, GEO DNAm, GTEx, Olink, OpenGenes, SynergyAge), with a uniform parquet schema. TendonBench mirrors the schema and the source-family philosophy.

**Tendon transcriptomics.** Millar et al. (2011) profiled lesional versus non-lesional human tendon in 23 paired donors (GSE26051), the backbone of our state module. Bulk RNA-seq of tendon fibroblasts on electrospun scaffolds (GSE190085) established that fibre architecture alone reprograms the transcriptional phenotype — a rare case where the label is exact by construction.

**Tendon single-cell and spatial atlases.** Four human tendon datasets are available on CELLxGENE Discover (foetal Achilles/quadriceps, healthy Achilles microanatomy, quadriceps rupture, hamstring). The foetal atlas additionally deposits 10x Visium sections on Zenodo, which we use as the spatial module.

---

## 3. Benchmark design

### 3.1 Principles

- **One module = one source family; one task = one question format.** A module is a coherent measurement regime (e.g. *GEO Tendon Scaffold*); a task fixes the question and the answer space (e.g. *Scaffold / Alignment*, binary).
- **Verifiable labels only.** Labels come from a structured metadata field (disease state, age, genotype-free design factor, donor pairing) or from a deterministic, recomputable rule. No label is a model opinion.
- **One item = one sample (or one pair, or one spot).** No item aggregates across donors in a way that hides donor identity.
- **Leakage-aware by construction.** Features and labels are derived from *disjoint* gene sets wherever the label is expression-derived (spatial module); pairwise items are drawn within a source so that platform and species are constant.
- **Position balance.** Option order is assigned deterministically so that no task can be solved by always answering the same letter.

### 3.2 Task taxonomy

| Axis | Levels | Items |
|---|---|---:|
| Format | binary / multiclass / pairwise | 188 / 169 / 90 |
| Domain | transcriptomics / spatial transcriptomics | 319 / 128 |
| Species | human / mouse | 412 / 35 |
| Question target | state, disease, maturation, compartment, mechanobiology | — |

### 3.3 Schema

Each row is a parquet record with exactly these 11 columns, in official order:

`lb_id, pool, display_name, display_group, domain, format, metric, units, messages, task, metadata`

Field semantics follow the released LongevityBench file, not a reinterpretation of it:

| field | meaning | example |
|---|---|---|
| `lb_id` | stable task identifier | `TB-0014` |
| `pool` | source-task slug (lower-case snake) | `spatial_compartment` |
| `task` | same slug as `pool`; the key harnesses group by | `spatial_compartment` |
| `display_name` | human-readable task name, **repeated on every row** | `Visium / Compartment (4-way)` |
| `display_group` | module / source family | `Zenodo Visium Tendon (foetal)` |
| `messages` | exactly three turns: `system`, `user`, `assistant` | — |
| `metadata` | JSON string with provenance | see below |

`metadata` always carries `species` and either `source` or `sources`; it identifies a donor (directly or through the sample/pair list) for 415 of 447 rows, and adds `confound` on the 23 rows where a known confounder applies.

The schema was checked programmatically against `official/longebench_mini.parquet`: identical column names, identical order, identical message-role sequence, identical `task == pool` convention.

---

## 4. Data sources

All sources are public. Accessions, byte sizes and integrity checks are recorded in the pipeline; nothing is derived from restricted or re-identified data.

| Module | Source | Accession | Modality | Species | Samples used | Raw size |
|---|---|---|---|---|---:|---:|
| GEO Tendon State | Millar et al. 2011 | GSE26051 (GPL570) | microarray | human | 42 (23 donors) | 10.7 MB |
| GEO Tendon State | neonatal P0 tendon | GSE272888 | microarray | mouse | 8 | 86.5 MB |
| GEO Tendon Bulk | peritendinous fibrosis | GSE108933 | bulk RNA-seq (FPKM) | human | 6 | 9.0 MB |
| GEO Tendon Bulk | neonatal→adult maturation | GSE291185 | bulk RNA-seq (CPM) | mouse | 18 | 3.7 MB |
| GEO Tendon Scaffold | fibre architecture | GSE190085 | bulk RNA-seq (counts) | human | 48 (6 donors) | 1.4 MB |
| CELLxGENE snRNA | 4 tendon atlases | see Table 1 note | snRNA-seq | human | 23 donors / 180,062 nuclei | 2.2 GB (h5ad) |
| Zenodo Visium | foetal tendon unit | 10.5281/zenodo.18403632 | 10x Visium | human | 3 sections / 6,273 spots / 1 donor | 594.7 MB |

**GSE26051.** 46 samples from 23 donors, each contributing a lesional and a non-lesional sample. We drop samples whose donor age falls in 51–59 years, leaving 42 samples, so that *Mature-healthy* (≤50 y) and *Aged* (≥60 y) are separated by a defined gap rather than an arbitrary cut point.

**CELLxGENE.** Four collections, each containing exactly one dataset: foetal Achilles/quadriceps (91,859 nuclei, 8 donors), healthy Achilles microanatomy (64,862 nuclei, 5 donors), quadriceps rupture (12,808 nuclei, 4 donors), hamstring (10,533 nuclei, 4 donors). A full-index scan of Discover (408 collections / 2,299 datasets / 732 tissue ontology labels) found **no fifth or sixth human tendon dataset**; 664 spatial datasets contain none.

**Zenodo Visium.** Three sections from a single 20 post-conception-week donor (DEV16126): `Dev16126_Ach_EnthMB` (enthesis → myotendinous junction), `Quad_MB` and `Quad_MB2` (quadriceps tendon, muscle side). 6,273 in-tissue spots after filtering.

---

## 5. Preprocessing

All modules reduce to the same representation: a **53-gene tendon panel**, per-sample standardised, printed as `GENE: value` lines. Standardising within a sample removes absolute expression level (which is dominated by platform and RNA quality) and retains the relative programme, which is what the question asks about.

- **Microarray (GSE26051):** series-matrix parse; 54,675 probes → 21,755 genes via GPL570 annotation, multi-probe genes averaged; publisher-normalised values, log2(x+1).
- **Bulk RNA-seq:** count/FPKM tables → CPM → log2(CPM+1); Ensembl → symbol for GSE190085 (52 of the 53 panel genes present in the Ensembl 94 annotation), case-insensitive symbol matching for the murine matrices.
- **snRNA-seq:** per-dataset h5ad (CELLxGENE), cells collapsed to **donor-level pseudobulk** (mean of log-normalised counts within donor), which prevents pseudo-replication: the 180,062 nuclei are not 180,062 independent observations. Gene symbols taken from `var["feature_name"]` (Ensembl IDs in `var_names`). Four-state labels: foetal or age <18 → Neonatal; disease ≠ normal → Pathological; age ≥60 → Aged; otherwise Mature-healthy.
- **Visium:** `filtered_feature_bc_matrix` per section, in-tissue spots only, CP10k + log1p, then per-spot z-score over the panel. Compartment labels are assigned from **marker sets disjoint from the 53 panel genes** (tendon: TNMD/MKX/SCX/THBS4; fibrocartilage: ACAN/COL2A1/COMP/CHAD/HAPLN1/COL11A1/2/IBSP; muscle: MYH/ACTA1/DES/CKM; loose connective: COL3A1/COL6A1/2/COL5A1/COL14A1/COL12A1/ELN/FBN1), with a margin rule that leaves ambiguous spots unlabelled rather than forcing a call.

A note on an error we made and fixed: the first spatial labelling used pan-collagen genes (COL1A1/COL1A2/DCN/LUM) as tendon markers. Because the paratenon is also collagen-rich, tendon shrank to 2–9% of spots and 44% became ambiguous. Replacing them with tenocyte-identity genes restored an anatomically coherent gradient (along the muscle axis of `Quad_MB`, MYH2 falls from +1.01 to background while TNMD/MKX rise to +0.5…+1.7). Marker choice, not clustering, determined whether the module was meaningful.

---

## 6. Tasks and composition (Table 1)

| ID | Task | Module | Format | N | Source | Species |
|---|---|---|---|---:|---|---|
| TB-0001 | Four-state | GEO Tendon State | multiclass | 50 | GSE26051 + GSE272888 | human + mouse |
| TB-0002 | Lesional vs non-lesional (within donor) | GEO Tendon State | pairwise | 19 | GSE26051 | human |
| TB-0003 | Lesional vs non-lesional | GEO Tendon State | binary | 42 | GSE26051 | human |
| TB-0004 | Fibrosis vs normal | GEO Tendon Bulk | pairwise | 9 | GSE108933 | human |
| TB-0005 | Fibrosis vs normal | GEO Tendon Bulk | binary | 6 | GSE108933 | human |
| TB-0006 | Neonatal vs adult | GEO Tendon Bulk | pairwise | 9 | GSE291185 | mouse |
| TB-0007 | Neonatal vs mature | GEO Tendon Bulk | binary | 18 | GSE291185 | mouse |
| TB-0008 | Four-state | CELLxGENE snRNA | multiclass | 23 | 4 atlases | human |
| TB-0009 | Neonatal vs adult | CELLxGENE snRNA | binary | 18 | 4 atlases | human |
| TB-0010 | Neonatal vs adult | CELLxGENE snRNA | pairwise | 8 | 4 atlases | human |
| TB-0011 | Rupture vs healthy | CELLxGENE snRNA | binary | 6 | quadriceps rupture | human |
| TB-0012 | Rupture vs healthy | CELLxGENE snRNA | pairwise | 9 | quadriceps rupture | human |
| TB-0013 | Aged vs mature | CELLxGENE snRNA | pairwise | 6 | healthy Achilles | human |
| TB-0014 | Compartment (4-way) | Zenodo Visium | multiclass | 48 | 10.5281/zenodo.18403632 | human |
| TB-0015 | Enthesis vs rest | Zenodo Visium | binary | 50 | 10.5281/zenodo.18403632 | human |
| TB-0016 | Tendon vs paratenon | Zenodo Visium | pairwise | 30 | 10.5281/zenodo.18403632 | human |
| TB-0017 | Fibre alignment | GEO Tendon Scaffold | binary | 48 | GSE190085 | human |
| TB-0018 | Fibre diameter | GEO Tendon Scaffold | multiclass | 48 | GSE190085 | human |
| **Total** | | **5 modules** | | **447** | **10 datasets** | |

Per module: Visium 128, State 111, Scaffold 96, snRNA 70, Bulk 42.

A `tendonbench_multimodule_mini.parquet` subset (8 items per task; 138 items) is provided for harness smoke-tests.

**Answer-space floors (not model scores).** For single-sample tasks we report the accuracy of predicting the majority label; for pairwise tasks the floor is 0.5 by construction.

| Task | N | options | majority-label floor |
|---|---:|---:|---:|
| TB-0001 | 50 | 4 | 0.460 |
| TB-0003 | 42 | 2 | 0.548 |
| TB-0005 | 6 | 2 | 0.500 |
| TB-0007 | 18 | 2 | 0.500 |
| TB-0008 | 23 | 4 | 0.435 |
| TB-0009 | 18 | 2 | 0.556 |
| TB-0011 | 6 | 2 | 0.500 |
| TB-0014 | 48 | 4 | 0.250 |
| TB-0015 | 50 | 2 | 0.500 |
| TB-0017 | 48 | 2 | 0.500 |
| TB-0018 | 48 | 4 | 0.250 |

---

## 7. Structural validation

`src/validate_benchmark.py` runs on every build and fails on any hard violation. It checks:

1. exact 11-column schema in official order; no nulls;
2. one `display_name` / `pool` / `format` / `domain` / `metric` per task;
3. `task == pool` (official semantics — the slug, not the TB id);
4. exactly three messages with roles `system` / `user` / `assistant`;
5. every gold answer is one of the letters actually offered;
6. binary and pairwise tasks carry exactly two options;
7. no duplicated (task, prompt) pairs;
8. `metadata` parses as a non-empty JSON object;
9. no task is solvable by a fixed answer letter (>70% share).

Current state: **447 rows, 18 tasks, 5 modules, 0 hard failures, 0 soft warnings** (`survey/BENCHMARK_QA.md`).

Three defects were found and fixed in this release, and are recorded because they are the kind of error that silently inflates scores:

- **Answer-position skew.** Randomised option order produced TB-0013 with 6/6 answers "B" and TB-0012 with 8/9 "A". A solver could have scored by always answering the second option. Option order is now assigned deterministically and alternates within each task; every task's majority letter is ≤62%, and all pairwise tasks are at 50–56%.
- **A three-item task.** The fibrosis pairwise task used a diagonal pairing (3 pairs) out of a possible 3×3 factorial. It now uses all 9 pairs.
- **`task` carrying the task id instead of the slug**, which would have broken harness grouping.
- **Cross-donor pairing in the lesion task.** TB-0002 originally paired each lesional sample with an arbitrary non-lesional sample from a *different* donor, while the design text called it a paired task. That silently reintroduced age and sex as cues. It now uses the 19 within-donor pairs the study actually provides (same patient, same anatomical site), and the prompt states that both biopsies come from the same donor. The task therefore held 19 items, not 23.

---

## 8. Confounds and limitations

These are properties of the public data, not of the pipeline, and they are recorded in `metadata.confound` where they apply (23 rows).

**8.1 Species co-varies with the neonatal class (TB-0001).** The four-state multiclass task mixes 42 human samples (GSE26051) with 8 murine P0 samples (GSE272888). The *Neonatal* class is 100% mouse, so a model can reach non-trivial accuracy by detecting species rather than developmental state. Per-sample z-scoring reduces, but does not remove, the batch gap. The human alternative — foetal snRNA pseudobulk — exists (TB-0008/0009) but is a different platform; substituting it would trade a species confound for a platform confound. We flag the rows instead of hiding the issue, and treat TB-0008 as the cleaner neonatal contrast.

**8.2 Age co-varies with rupture (TB-0011/0012).** Ruptured donors are 67–75 years; controls are 25–44. The pairwise task holds source constant but not age, so "old" and "ruptured" are partially aliased. TB-0013 (aged vs mature, same Achilles cohort) exists precisely to separate the age axis.

**8.3 Age bands are coarse.** GSE26051 contributes ages only as integers per donor, and 4 samples in the 51–59 window were dropped rather than assigned. This costs items but keeps the *Aged* boundary honest.

**8.4 The spatial module is single-state, single-donor.** All three Visium sections come from one 20 pcw foetus. TB-0014–0016 therefore ask about **anatomical compartment**, never about developmental state. A 55 µm spot contains several cells, so spot-level labels are tissue-level, not cell-level. Compartment labels are marker-derived, not pathologist-annotated; the mitigation is that the features shown to the model (53 panel genes) are disjoint from the labelling markers, but the labels remain derived, and a spot with mixed identity is dropped rather than adjudicated.

**8.5 No same-donor multimodal pairing.** The Visium donor (DEV16126) is **not** among the eight snRNA foetal donors (DEV15983/15984/15985/16127/16134/16136/16569 plus pooled 16171/16135). The two modalities are from the same study and adjacent in design, but they cannot be used to validate one against the other at donor level. An earlier version of our own notes claimed otherwise; it was wrong and is corrected here.

**8.6 Small denominators.** TB-0005 and TB-0011 have 6 items; TB-0013 has 6; TB-0010 has 8. Confidence intervals at these sizes are wide, and per-task accuracy should be read as descriptive. The aged and rupture classes rest on 2 and 3 donors respectively.

**8.7 Murine tasks are labelled as such.** TB-0006/0007 derive from mouse; they test cross-species transfer of maturation programmes, and must not be pooled with human tasks when reporting a single score.

**8.8 No model evaluation in this release.** We deliberately publish no LLM or ML accuracies. v0.1 reported baselines on task definitions that no longer exist, and reusing those numbers would misrepresent this release. Chance floors are given so that any future number can be read against a known reference.

**8.9 Expression-derived labels.** TB-0014–0018 labels are either design facts (scaffold alignment, fibre diameter — exact by construction) or marker-derived calls (spatial compartments). The former are as objective as labels get; the latter carry the caveat in 8.4.

---

## 9. Datasheet (NeurIPS Datasets & Benchmarks style)

**Motivation.** Standardise evaluation of tendon-biology models so that target, drug and sequence claims are comparable.
**Composition.** 447 instances; 18 tasks; 5 modules; 4 measurement regimes; 10 public datasets. Each instance is a 3-turn message array plus JSON provenance. No personally identifying information beyond published, de-identified donor metadata.
**Collection.** Public GEO series matrices and count tables, CELLxGENE h5ad files, one Zenodo archive; downloads verified by byte count and gzip/zip integrity.
**Preprocessing.** Probe→gene collapse, CPM/log2, donor-level pseudobulk for snRNA, CP10k/log1p per spot for Visium, 53-gene panel, per-sample z-score. Deterministic seeds; all labels recomputable.
**Uses.** Benchmarking LLMs and classical models on tendon state, maturation, disease, compartment identity and mechanobiology. Not for clinical diagnosis.
**Distribution.** Parquet (full + mini), composition CSV, QA report, source code. Public-data-derived; users must cite the original studies.
**Maintenance.** Versioned; v0.2 supersedes v0.1. The validator is part of the release contract: a build that fails it is not a release.
**Ethics & licensing.** All source data are public, de-identified research data used under their original terms. No new human subjects.

---

## 10. Negative results and roadmap

Three source families could not be populated, and we record why rather than leaving them as silent gaps.

- **Human tendon DNA methylation:** no public cohort identified.
- **Human tendon metabolomics:** MetaboLights MTBLS10869 exists but returns HTTP 401 (not public at time of writing).
- **Controlled-access Chinese cohorts:** GSA HRA001687 / HRA006534 require application.
- **Xenium (GSE315470, 23.7 GB):** human foetal Achilles, three FFPE sections, custom 100-gene panel. NCBI throttles this host to ~2 KB/s per connection at the time of writing (≈17 days for the archive), and there is no ENA mirror, so it is not part of this release. If obtained, it would add subcellular resolution to the spatial module but would not add a new biological state.

Planned next: replicate-aware evaluation splits keyed on `metadata.donor`; a human-only four-state task once enough human neonatal bulk data exist; and an expert-annotated spatial benchmark to replace marker-derived compartment labels.

---

## 11. Reproducibility

Environment: Python 3.13 virtual environment, pandas 2.x, pyarrow, numpy, anndata/scanpy for h5ad, scikit-learn (not used for scoring here).

Build order:

```bash
python src/build_state.py            # TB-0001..0003  (GSE26051 + GSE272888)
python src/build_modules.py          # TB-0004..0007  (GSE108933 + GSE291185)
python src/build_scrna_module.py     # TB-0008..0013  (CELLxGENE pseudobulk)
python src/process_visium.py         # spots -> processed/visium_spot_panel.parquet
python src/build_visium_module.py    # TB-0014..0016  (Zenodo Visium)
python src/build_gse190085.py        # TB-0017..0018  (scaffold mechanobiology)
python src/assemble_modules.py       # merge, schema-normalise, mini split
python src/validate_benchmark.py     # structural + fairness gate
```

Inputs are rebuilt by `src/process_cellxgene.py` (h5ad → donor pseudobulk) and `src/dl_parallel.py` (resumable multi-connection downloads for throttled hosts). All steps are seeded; the only non-determinism is which mirror a download uses.

---

## 12. Version history

| version | items | tasks | modules | status |
|---|---:|---:|---:|---|
| v0.1 | 426 | 6 | 2 | superseded; kept for audit |
| **v0.2** | **447** | **18** | **5** | current |

v0.1 was built on two GEO datasets (GSE26051, GSE190085) plus a curated protocol task, and used a different task numbering. Its parquet is retained but must not be pooled with v0.2: task identifiers were reassigned, and the scaffold tasks were rebuilt under new IDs (TB-0017/0018).

---

## 13. References

1. Millar NL, et al. Regulation of gene expression in human tendinopathy. *BMC Musculoskeletal Disorders* 12:86 (2011). doi:10.1186/1471-2474-12-86.
2. Electrospun scaffold micro-architecture induces an activated transcriptional phenotype within tendon fibroblasts. *Front Bioeng Biotechnol* 9:795748 (2021). doi:10.3389/fbioe.2021.795748.
3. LongevityBench / Longevity-LLM / Longevity Claw. Insilico Medicine, *Cell* (2026). Schema and design reference.
4. CELLxGENE Discover, Curation API v1 (collections 7b9ae565, d2684035, 579203e2, a7e81820). https://cellxgene.cziscience.com
5. Foetal tendon spatial transcriptomics, Zenodo record 10.5281/zenodo.18403632 (Visium, DEV16126).
6. GEO accessions: GSE26051, GSE272888, GSE108933, GSE291185, GSE190085, GPL570.

---

*Release artefacts:* `output/tendonbench_multimodule.parquet` (447), `output/tendonbench_multimodule_mini.parquet` (138), `output/composition_multimodule.csv`, `survey/BENCHMARK_QA.md`, `survey/CELLXGENE_AUDIT.md`, `survey/SPATIAL_PLAN.md`, `survey/DATA_TRIAGE.md`, and the reproducible `src/` pipeline.
