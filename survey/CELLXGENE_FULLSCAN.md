# CELLxGENE Discover 全量扫描（肌腱）

- 扫描时间：2026-11-23T22:28:50
- API：`https://api.cellxgene.cziscience.com/curation/v1/collections` + `/datasets`
- 全库规模：**408 collections / 2299 datasets**（含所有物种、所有组织）
- 全库 distinct tissue 标签：**732**
- 命中肌腱/邻近组织的数据集：**18**（Tier A 4，Tier B 8）
- spatial 数据集：**664**

## Tier A：肌腱本体数据集（tissue 标签或标题含 strict 词）

| cells | donors | organism | tissue | disease | assay | title |
|---:|---:|---|---|---|---|---|
| 91859 | 8 | Homo sapiens | calcaneal tendon;tendon of quadriceps femoris | normal | 10x 3' v3 | Single nucleus transcriptomic atlas of human foetal tendon |
| 64862 | 5 | Homo sapiens | calcaneal tendon | normal | 10x 3' v3 | snRNA-seq of the human Achilles tendon |
| 12808 | 6 | Homo sapiens | tendon of quadriceps femoris | injury;normal | 10x 3' v3 | snRNA-seq of the human quadriceps tendon |
| 10533 | 4 | Homo sapiens | tendon of semitendinosus | normal | 10x 3' v3 | Single nucleus transcriptomic profiling of human healthy hamstring ten |

**Tier A3（tissue 标签泛化，但合集名/描述写明肌腱）：0 条**


**结论：人类肌腱数据集 = 4 个，无第 5/6 个。**


## 人类肌腱 collection 汇总

| # | collection | datasets | cells | tissue |
|---:|---|---:|---:|---|
| 1 | Single nucleus transcriptomic atlas of human foetal tendon | 1 | 91859 | calcaneal tendon;tendon of quadriceps femoris |
| 2 | Fibroblast specialisation across microanatomy in a single-cell atlas of healthy  | 1 | 64862 | calcaneal tendon |
| 3 | Exploring cellular changes in ruptured human quadriceps tendons at single-cell r | 1 | 12808 | tendon of quadriceps femoris |
| 4 | Single nucleus and spatial transcriptomic profiling of human healthy hamstring t | 1 | 10533 | tendon of semitendinosus |

## 全库 spatial 数据集（前 25）

| cells | tissue | assay | title |
|---:|---|---|---|
| 677256 | cortex of kidney;renal medulla | Slide-seqV2 | Spatial transcriptomics in the healthy human kidney: Merged |
| 608096 | ovary | Slide-seqV2 | Mouse Ovary SlideSeq |
| 533116 | embryo | Slide-seqV2 | All integrated |
| 93788 | apex of heart;atrioventricular node;heart left ventricle;heart right ventricle;interventricular septum;left cardiac atrium;right cardiac atrium;sinoatrial node | Visium Spatial Gene Expression V1 | Visium spatial - OCT |
| 44588 | renal medulla | Slide-seqV2 | Spatial transcriptomics in the healthy human kidney: Puck_20 |
| 40982 | lymph node | Slide-seqV2 | Cutaneous melanoma, lymph node metastasis Puck_220408_07 |
| 40436 | cortex of kidney | Slide-seqV2 | Spatial transcriptomics in the healthy human kidney: Puck_20 |
| 40217 | lung | Slide-seqV2 | Renal cell carcinoma, post aPD1, lung metastasis Puck_220408 |
| 38024 | cortex of kidney | Slide-seqV2 | Spatial transcriptomics in the healthy human kidney: Puck_20 |
| 37742 | kidney | Slide-seqV2 | Spatial transcriptomics in mouse: Puck_191204_23 |
| 37568 | lung | Slide-seqV2 | Renal cell carcinoma, post aPD1, lung metastasis Puck_220408 |
| 37563 | lung | Slide-seqV2 | Renal cell carcinoma, post aPD1, lung metastasis Puck_220408 |
| 37275 | lymph node | Slide-seqV2 | Cutaneous melanoma, lymph node metastasis Puck_220408_09 |
| 37193 | lymph node | Slide-seqV2 | Cutaneous melanoma, lymph node metastasis Puck_220408_12 |
| 36785 | lymph node | Slide-seqV2 | Cutaneous melanoma, lymph node metastasis Puck_220215_14 |
| 36299 | kidney | Slide-seqV2 | Spatial transcriptomics in mouse: Puck_191223_19 |
| 35987 | renal medulla | Slide-seqV2 | Spatial transcriptomics in the healthy human kidney: Puck_20 |
| 35896 | kidney | Slide-seqV2 | Spatial transcriptomics in mouse: Puck_191204_16 |
| 35839 | lung | Slide-seqV2 | Renal cell carcinoma, post aPD1, lung metastasis Puck_220408 |
| 35132 | kidney | Slide-seqV2 | Spatial transcriptomics in mouse: Puck_191204_15 |
| 34844 | kidney | Slide-seqV2 | Spatial transcriptomics in mouse: Puck_191204_17 |
| 34638 | kidney | Slide-seqV2 | Spatial transcriptomics in mouse: Puck_191223_15 |
| 34355 | kidney | Slide-seqV2 | Spatial transcriptomics in mouse: Puck_191223_18 |
| 34093 | kidney | Slide-seqV2 | Spatial transcriptomics in mouse: Puck_191223_20 |
| 33272 | axilla | Slide-seqV2 | HTAPP-514-SMP-6760 Slide-seq |

## Tier C：假阳性（仅命中解剖学弱词，实为肌肉/肌腱旁组织）

共 6 条，全部排除，不作为肌腱数据源：

- 102688c · Mus musculus · tissue=`gastrocnemius;skeletal muscle tissue of tibialis anterior` · hit=`tibialis` · Sciatic nerve cut, BoTX injected and MuSK knockout muscles
- 65272c · Mus musculus · tissue=`gastrocnemius;skeletal muscle tissue of tibialis anterior` · hit=`tibialis` · Denervated by sciatic nerve transection
- 36191c · Mus musculus · tissue=`gastrocnemius;skeletal muscle tissue of tibialis anterior` · hit=`tibialis` · Innervated only
- 4992c · Homo sapiens · tissue=`quadriceps femoris` · hit=`quadriceps` · Visium Spatial of Human muscle in Dystrophinopathies_1
- 4992c · Homo sapiens · tissue=`tibialis anterior` · hit=`tibialis` · Visium Spatial of Human muscle in Dystrophinopathies_5
- 4992c · Homo sapiens · tissue=`quadriceps femoris` · hit=`quadriceps` · Visium Spatial of Human muscle in Dystrophinopathies_7

## Tier B（邻近结缔组织，仅作对照）

- 1220178c · adenohypophysis;anterior lateral plate mesoderm;anterior seg · Developmental Zebrafish Atlas
- 226157c · blood;layer of synovial tissue;synovial fluid · Integrated global cells
- 172370c · abdomen;craniocervical region;genitourinary system;limb;orbi · Extension Cohort: 36 samples containing normal & malignant n
- 117791c · craniocervical region;genitourinary system;limb;orbital regi · Normal & malignant cells from 18 RMS patients and 4 Ewings p
- 78799c · anterior segment of eyeball;bulbus arteriosus;head;head conn · Sub UMAP of the head mesenchyme
- 64793c · blood;synovial fluid · Innate lymphocytes
- 24271c · mammary gland connective tissue · Stromal cell diversity associated with immune evasion in hum
- 15063c · blood;synovial fluid · Dendritic cells