# 空转（spatial）模块路线决策

> 前置：`survey/CELLXGENE_AUDIT.md` 已证明 CELLxGENE 664 个 spatial 数据集里 **0 个肌腱**，空转只能外求。
> 本文基于**实测带宽 + 逐样本元数据核实**给出路线。结论在最后一节。

---

## 1. 三个硬门槛

| 门槛 | 要求 | 理由 |
|---|---|---|
| G1 物种 | 人源 | 用户明确「尽量用人的数据」；四态以人年龄定义 |
| G2 状态 | 覆盖 ≥ 2 个肌腱状态 | 否则出不了四态题 |
| G3 可达 | 体积/带宽可落地 | 见 §2 |

## 2. 实测带宽（2026-11-23 22:2x–23:0x）

| 通道 | 单连接 | 并发聚合 | 判断 |
|---|---:|---:|---|
| NCBI GEO `ftp.ncbi.nlm.nih.gov` | 9–17 KB/s | 10 并发 ≈ 300–800 KB/s（瞬时）实际持续仅 ~11 KB/s | **按连接限速**，且晚高峰严重 |
| **Zenodo** | ~2 KB/s | 支持 Range（206），可并行 | 慢但**可分块**，594 MB 可接受 |
| CELLxGENE CDN (Fastly) | **2.5 MB/s** | — | 快 300 倍，但无肌腱空转 |
| HCA Azul | — | 只有 fastq | 不给矩阵，不是捷径 |
| biosino / NGDC 镜像 | 不可达 | — | 代理与直连均失败 |

工程结论：国际链路整体被压，**「体积小」比「带宽高」更重要**。这直接决定下面的选择。

## 3. 候选矩阵（全部逐样本核实过元数据，非标题猜测）

| 候选 | 物种 | 平台 | 状态 | 体积 | 判定 |
|---|---|---|---|---:|---|
| **Zenodo 10.5281/zenodo.18403632** | 人 | **Visium 10x** | 胎儿 20 pcw（单状态） | **594.7 MB** | ✅ G1 ✅ G3，⚠️ G2 |
| GSE317327 | 人 | snRNA（15 样本全 RNA-Seq） | 胎儿 12/17/20 pcw | 3.34 GB | ❌ **无 spatial**（见 §4） |
| GSE315470 | 人 | Xenium（100 基因 panel） | **仅胎儿** | 23.7 GB 单 tar.gz | ✅ G1，❌ G2，⚠️ G3 |
| Hamstring Visium (HCA) | 人 | Visium | 仅健康成人 | 14.4 GB fastq | ❌ 需自跑 Space Ranger |
| GSE248646 | 大鼠 | Visium | 成年髌腱（单状态） | 估 0.3–1 GB | ❌ G1 ❌ G2 |
| CELLxGENE 肌肉 Visium ×12 | 人 | Visium | 骨骼肌，非肌腱 | 小 | ❌ 组织不符 |

**没有候选能同时满足 G1+G2。** 这是数据可及性的客观限制，不是调研不充分。

## 4. 关键排除：GSE317327 不含 spatial（实测）

一度认为 GSE317327（标题含 "spatial"）是唯一希望。逐样本查 `library_strategy` 后否定：

| GSM | library_strategy | 年龄 | 组织 |
|---|---|---|---|
| GSM9469373–387（15 个） | **全部 RNA-Seq** | 12 / 17 / 20 pcw | Achilles / quadriceps midbody 或 whole |

- 无一个 `Spatial Transcriptomics` / `Other` 样本
- 组织全部为胎儿，**就是我们已在用的那 8 个供体**
- 其 `RAW_DATA` 外链正是 CELLxGENE 胎儿图谱 collection 指向的同一个 GSE

→ 下载 3.34 GB 只会得到**已有数据的重复品**。已中止，节省 3.3 GB 流量。

## 5. 关键发现：Visium 数据在 Zenodo，只有 594.7 MB

Cell Reports 论文（Kurjan et al., 10.1016/j.celrep.2026.117085，即我们已用的胎儿图谱）的
**Data availability** 明确写道：

> Visium fetal spatial data have been deposited at Zenodo: http://www.doi.org/10.5281/zenodo.18403632

Zenodo record `18403632`（version `18403631`）实际内容：

| 文件 | 体积 |
|---|---:|
| `spatial_data.zip` | 594.7 MB |
| `metadata_spatialRNAseq.csv` | 543 B |

`spatial_data.zip` 内含 3 个 Visium 样本的 **cellranger `filtered_feature_bc_matrix` + `spatial/` 坐标文件 + Loupe**：

| 样本 | 组织与切面 |
|---|---|
| `Dev16126_Ach_EnthMB` | 跟腱，**止点 → 肌腱-肌接头**（保留 enthesis-to-MTJ） |
| `Dev16126_Quad_MB` | 股四头肌腱，肌腹侧 |
| `Dev16126_Quad_MB2` | 股四头肌腱，肌腹侧（第二张） |

三个样本来自**同一个供体 DEV16126**（Zenodo `metadata_spatialRNAseq.csv` 原文）：

| Donor | Age (pcw) | Sex | Tissue | Microanatomy | Kit | Seq Type |
|---|---|---|---|---|---|---|
| DEV16126 | 20 | female | Achilles tendon | Full tendon + muscle | 3' v1 | 10X Visium spatial RNA-seq |
| DEV16126 | 20 | female | Quadriceps tendon | Full tendon + muscle | 3' v1 | 10X Visium spatial RNA-seq |
| DEV16126 | 20 | female | Quadriceps tendon | Full tendon + muscle | 3' v1 | 10X Visium spatial RNA-seq |

**重要更正**：此前写的「DEV16126 就在我们已用的 snRNA 图谱里」是**错的**。逐查胎儿 h5ad 的
`donor_id`，8 个供体是 DEV15983 / DEV15984 / DEV15985 / DEV16127 / DEV16134 / DEV16136 / DEV16569
+ pooled[DEV16171,DEV16135]，**不含 DEV16126**；孕期为 13 / 18 / 21 周（不是 9–20）。

→ 准确定位是「**同一研究、相邻编号的独立供体**」的多模态，**不是同供体配对**。
  snRNA 不能当 Visium 的 ground truth 做供体级验证，只能提供标记基因与细胞类型先验。
  这一点必须在 Methods 里写准，否则等于造假。

→ 体积 594.7 MB，是 23.7 GB Xenium 的 **1/40**。

---

## 6. 决策

### 6.1 采用：Zenodo Visium（主轨，唯一落地路径）

**理由**：唯一同时满足「人源 + 有真实空间坐标 + 体积可下载 + 与已有 snRNA 同供体可配对」的选项。

**它不能做什么（必须写清楚）**：只有 20 pcw 一个状态，**无法**支撑四态判别。
因此 M4 的定位是 **「空间分区（spatial compartment）」模块**，与四态模块并列而非混同：
- 判断量：肌腱体 / 疏松结缔组织（LCT）/ 肌 / 止点 等**空间分区**
- 数据：spot × 基因矩阵（Visium），配合同供体 snRNA 做参考
- metadata 标注 `modality = Visium`、`state = Neonatal (20 pcw)`

### 6.2 备选：GSE315470（Xenium）—— 已启动，长尾后台，不阻塞主线

**出身已核实**（不是标题猜测）：

| 项 | 值 |
|---|---|
| 论文 | Hu L. et al., *Identification of the tendon/ligament stem cell in mice and humans*, **Cell 2026**, DOI 10.1016/j.cell.2026.08.018 |
| 单位 | Hospital for Special Surgery（Weill Cornell） |
| 样本 | GSM9429206/207/208，3 张 FFPE **人胎**跟腱切片（Rep1/2/3） |
| 平台 | 10x Xenium，预设计 multi-tissue panel + **自定义 100 基因 panel（Table S1）** |
| 体积 | 单文件 `GSE315470_data_files.tar.gz` = **23,690,749,666 B（23.69 GB）**，支持 Range |
| 镜像 | **无**。ENA `PRJNA1397199` 返回 0 条 run；GEO 三个 GSM 的 supplementary 均为 `NONE`；只有这一个整包 |
| 状态 | 全胎儿 → 单状态（Neonatal） |

**为什么仍然下**：它是目前唯一公开的**人源肌腱亚细胞分辨率**空间数据，能提供 Visium（55 µm 多细胞 spot）
给不了的信息——单个 tenocyte / 肌腱干细胞在空间上的位置关系。作为 M5 与 M4 互补，而不是替代。

**代价与风险（实测，必须如实记录）**：
- NCBI 对长连接的限速极不稳定：短探针 16 并发可达 736–989 KB/s，持续跑就掉到 **25–42 KB/s** 并大量 503
- 按 40 KB/s 计，23.7 GB 需 **~170 h**；按 1 MB/s 计需 **6.5 h**。真实 ETA 取决于 NCBI 何时解除惩罚
- 因此**不阻塞主线**：挂成计划任务 `TendonBench-GSE315470`（8 并发 / 2 MB 分块 / 每 30 min 自恢复 / `state.json` 续传），
  会话结束也会自己接着下。取消方式：`Unregister-ScheduledTask -TaskName TendonBench-GSE315470`
- 落盘后只解 `cell_feature_matrix` + `experiment.xenium` + `features.tsv.gz`，跳过 morphology 大图
- **panel 限制必须先查**：自定义 panel 只有 100 基因，53 基因核心 panel 能命中多少，要读 `features.tsv.gz` 才知道；
  命中不足则该模块降级为「细胞类型空间定位」，不参与 panel 打分

### 6.3 兜底：区域轴模块（零下载）

Achilles 图谱的 `microanatomical_site`（Enth 12,647 / MTJ 18,718 / MB 16,994 / muscle 16,503，5 供体 19 样本）
可在 Visium 到不了时提供「沿肌腱长轴的分区」判别。
标注必须诚实：`modality = snRNA-region`，**不得**标 spatial。

### 6.4 明确不做

- 不把单状态空间数据包装成「四态空间模块」
- 不用 HCA 的 14.4 GB fastq 自跑 Space Ranger（成本远超收益，且 Zenodo 已有成品）
- 不在论文里声称「已覆盖空间转录组四态」——公开数据不存在这样的东西

---

## 7. 执行状态

| 步骤 | 状态 |
|---|---|
| Zenodo API 解析文件清单 | ✅ 完成（`survey/zenodo_spatial_record.json`） |
| `spatial_data.zip` 下载 | ✅ 594,698,235 B，65.2 min，字节级校验通过 |
| 处理 | ✅ `src/process_visium.py` → 6,273 in-tissue spot，53/53 panel 命中 |
| 出题 | ✅ `src/build_visium_module.py` → TB-0014(48) / TB-0015(50) / TB-0016(30) = 128 题 |
| 并入总表 | ✅ 4 模块 / 16 任务 / **349 题**（`output/tendonbench_multimodule.parquet`） |
| 与 snRNA 供体对齐 | ❌ **不可行**：DEV16126 不在 snRNA 的 8 个胎儿供体内 |
| GSE315470 下载 | 🔄 计划任务长尾（8 并发 / 2 MB / `--no-proxy` / 断点续传）；NCBI 当前单连接仅 2 KB/s |

### 7.1 M4 跑出来的实际问题与修正

| 问题 | 现象 | 修正 |
|---|---|---|
| 泛胶原基因污染分区 | COL1A1/COL1A2/DCN/LUM 同时高表达于肌腱与疏松结缔 → 肌腱只剩 2–9%，`mixed` 占 44% | 改用特异标记（TNMD/MKX/SCX/THBS4；ACAN/COL2A1/COMP；MYH/ACTA1；COL3A1/COL6A1） |
| 免疫/血管类噪声大 | 占 15.7%，且不属于肌腱单元分区概念 | 出题时剔除该类，只用四分区分 |
| 特征与标签同源 | 若直接打印标签所用标记，等于给答案 | 特征只用 **53 基因 panel**，标签来自另一套标记 |
| 答案位置偏斜 | A/B/C/D = 8/17/11/12 | 正确项轮转定位 → 12/12/12/12 |
| 原 TB-0016 泄题 | 切片摘要写"dominant signal: enthesis" | 弃用构成比较题，改为**肌腱体 vs 腱旁疏松结缔**配对（更难且不泄题） |

### 7.2 Xenium 的现实结论（必须如实写）

NCBI 对长连接限速极不稳定：本晚 22:2x 短探针可达 736–989 KB/s，23:5x 持续只有 **2 KB/s/连接**。
23.69 GB 在 2 KB/s×8 下需 ≈17 天，在 1 MB/s 下需 6.5 h。因此：

- 不把它算作交付路径，M4（Visium）已足够支撑「空间分区」模块
- 后台任务保留（`TendonBench-GSE315470`，每 30 min 自恢复），换时段可能自己下完
- 若长期下不完，可行替代：向通讯作者（Greenblatt, HSS）索取仅含 `cell_feature_matrix` 的裁剪包，
  或等 NCBI 解除对本 IP 的限速

## 8. 论文叙事（Methods 里必须写）

1. CELLxGENE 全库 2,299 个 dataset 中肌腱仅 4 个，全部 snRNA；664 个 spatial 中 0 个肌腱
2. 公开的人源肌腱空转**没有覆盖多状态的**：Zenodo Visium 仅 20 pcw 胎儿，GSE315470 仅胎儿，hamstring 仅健康成人
3. 因此本 benchmark 的 spatial 模块是**单状态空间分区**模块，与四态模块分工明确；
   四态判断由 bulk + snRNA 模块承担

把这条写成 limitation，比硬凑一个假「四态空间模块」更站得住。
