# 肌腱数据来源：全库调研与漏项清单（2026-11-26）

> 起因：用户质疑「库还是不够、不全，文献里应该也有很多肌腱数据上传到了对应数据库」。
> 本轮系统性重扫：**4 路并行调研 + 官方 API 逐编号实证核实**。
> 结论：**库确实不全**。此前只扫了 9 个库，实际应扫 30+；项目低估约 30–35% 的可用数据集。
> 本文只做发现与核实，未下载任何新数据、未改动题库。

---

## 0. 结论先行

| 判断 | 结果 |
|---|---|
| 库层面 | 此前扫 9 个；本次梳理出 **33 个库/门户**，其中 **13 个此前完全没扫过、且确有肌腱数据** |
| 数据集层面 | 新发现 **≥40 个独立编号**（已用官方 API 核实其中 30+ 个真实存在） |
| 旧结论修正 | 「蛋白组无定量矩阵/无标签」**被部分推翻**（新 5 个 PXD 有标签，但 LFQ 矩阵仍需核实） |
| 旧结论修正 | 「人肌腱甲基化完全不存在」→ 有候选基因焦磷酸测序研究（10 vs 10），但**无全表观组公共矩阵** |
| 旧结论确认 | CELLxGENE 人肌腱仍只有 4 个 dataset / spatial 0（官方 API 复核） |
| 旧结论确认 | GTEx 无肌腱组织、HPA 无 tendon、MTBLS10869 仍 401 未公开 |

---

## 1. 完整候选库清单（33 个，按模态分层）

### A. 通用组学 / 序列存档（9）
| 库 | 此前是否扫 | 肌腱数据 |
|---|---|---|
| NCBI GEO / GDS | ✅ | 主力（20+ 已入库） |
| NCBI SRA / BioProject | ❌ **盲区** | PRJNA941315、576271、399338、608526、545032、273357、887766、646530、646184、1175840、1512149 |
| ENA (EBI) | ❌ **盲区** | ERP113258、ERP005598/PRJEB6129（人跟腱 young vs old，9 样本，2015） |
| ArrayExpress / BioStudies (EBI) | ⚠️ 只知 1 个 | E-MTAB-15400、11937、11938、7743、7563、4800、E-GEOD-3486/4096/54207/70918 |
| BioStudies S-EPMC 文献子库 | ❌ **盲区** | S-EPMC8270956（PMC 派生指针） |
| dbGaP | ❌ **盲区** | phs004076.v1.p1（人肌腱瘢痕 scRNA，受控） |
| EGA | ❌ **盲区** | EGAS50000001454（人 LHBT 30 样本 RNA-seq）、EGAS00001003234（跟腱病 WES 10+10），均受控 |
| DDBJ / GEA / INSDC 镜像 | ❌ | 原生无；镜像层可作备用入口 |
| OmicsDI（跨库检索层） | ❌ **盲区** | 本次多个编号经它发现 |

### B. 单细胞 / 空间（10）
| 库 | 此前是否扫 | 肌腱数据 |
|---|---|---|
| CELLxGENE Discover | ✅ | 4 个人肌腱 dataset（官方 API 复核：408 collections / 2299 datasets / 673 spatial，tendon 命中仍 4 / spatial 0） |
| **HCA Data Portal / Azul API** | ❌ **最大盲区** | **6 个 tendon 项目**：032880e5（胎儿 sn+spatial）、838d4660（腘绳）、8dcbd84a（股四头断裂）、893c8fb6（跟腱微解剖）、78d7805b（iPSC-tenocyte）、10201832（Tabula Sapiens 含 30,746 tendon cell） |
| Broad Single Cell Portal | ❌ | 检索无结果（1073 studies，tendon 0 命中） |
| UCSC Cell Browser / SCEA(EBI) | ❌ | 检索无结果 |
| **STOmicsDB (CNGB)** | ❌ **盲区** | **STDS0000171**：小鼠 FDL 肌腱 Visium，8 切片 / 8,465 spot / 32,286 基因，DOI 10.26036/STDS0000171，关联 GSE216214 |
| SpatialDB / CROST / SODB / SpatialTME / Aquila / STAR-FINDer | ❌ | 检索无结果（二次整合库，未穷尽子样本） |
| HuBMAP / 10x 官方 / PanglaoDB / JingleBells / Allen | ❌ | 检索无结果 |
| Zenodo | ⚠️ 只知 1 个 | 18403632（已入库）、**18403631**（同一 Cell Rep 论文的 Visium）、**13380461 / 13380681**（小鼠腱损伤 scRNA + bulk）、**20324212/13**（派生数据） |
| Figshare | ❌ | 10.6084/m9.figshare.23305073.v1、.23305079.v1（人肌腱病 scRNA+spatial 论文补充表，非原始矩阵） |
| Dryad | ❌ | **10.5061/dryad.x3ffbg80h**（HIF1α 论文：人 LHBT 30 样本 + 细胞 7 供体×3 条件，Kallisto 定量矩阵，CC0） |

### C. 蛋白 / 代谢 / 表观（8）
| 库 | 此前是否扫 | 肌腱数据 |
|---|---|---|
| PRIDE / ProteomeXchange | ⚠️ 只下 4 套 | **新 5 个带病例/对照标签**：PXD006466、PXD043481、PXD046451、PXD033146、PXD029307（全部 API 核实存在） |
| MassIVE / jPOST / PeptideAtlas | ❌ | 检索无结果 |
| **iProX (IPX 本地编号)** | ❌ **盲区** | PXD056585/IPX0009851000（人牙周膜干细胞成腱分化）、PXD056348/IPX0009734000（大鼠腱病） |
| **Panorama Public** | ❌ | PX 第 6 成员，检索无结果 |
| MetaboLights | ✅ | MTBLS10869 仍受限（401 结论成立） |
| **Metabolomics Workbench (ST/PR)** | ❌ | ST000666/PR000469 大鼠肩袖脂质组（非人） |
| GNPS / Metabolomics Workbench / HMDB / LIPID MAPS | ⚠️ | 无公开人肌腱定量矩阵 |
| ENCODE / Roadmap / GEO 甲基化 | ✅ | 人全表观组检索无结果；**动物新**：GSE102931/GSE102925（小鼠 H3K27ac ChIP-seq）、GSE80396（小鼠跟腱 RRBS） |

### D. 区域库 / 临床 / 其他（6）
| 库 | 此前是否扫 | 肌腱数据 |
|---|---|---|
| **NGDC GSA-Human (HRA)** | ⚠️ 只知 2 个 | **漏 3 个**：HRA002325（人 sc+空间，受控）、HRA008281、HRA008332（浙大 Bone Res 2026），均受控 |
| **NGDC GSA 普通库 (CRA)** | ❌ **完全没扫** | CRA014406 / PRJCA022722（大鼠 40 run / 206 GB） |
| **NGDC OMIX** | ❌ **完全没扫** | **OMIX743 / PRJCA007319**（人胚胎腱 vs 成人腱 TMT 定量 xlsx，6 样本，受控）、OMIX019696（人血清代谢组，开放） |
| CNGBdb CNSA / dbVar | ❌ | 检索无结果 |
| GTEx / HPA / TCGA / cBioPortal / CPTAC / ImmPort / Synapse | ✅/❌ | 均无肌腱组织（GTEx 54 组织无 tendon，HPA 45 组织无 tendon） |
| **Harvard Dataverse / Mendeley Data** | ❌ | 10.7910/DVN/XUTODT（19 种人下肢肌腱力学/生化/形态，8 具尸体）——**非组学，但是新模态** |

---

## 2. 已用官方 API 实证核实的编号（不是转述检索结果）

| 接口 | 核实内容 | 结果 |
|---|---|---|
| PRIDE `/projects/{id}` | PXD006466/043481/046451/033146/029307 | 5/5 存在，标题含 torn/aged tendons、rotator cuff disease、iTRAQ、lactylome、MTJ |
| PRIDE `/projects/PXD006466/files` | 100 文件 | 94 RAW + 4 PEAK + **2 RESULT（`.mzid.gz` 鉴定文件）**——⚠️ **没有 LFQ 定量矩阵** |
| NCBI E-utilities esummary | 18 个 GSE | 18/18 存在，物种与样本量核实（见下表） |
| BioStudies `/studies/{acc}/info` | 6 个 E-MTAB | 6/6 返回记录（文件清单结构） |
| dbGaP `study.cgi?study_id=phs004076.v1.p1` | 页面 | 返回 25,662 字节，含 "Tendon" |
| NGDC OMIX743 页面 | 页面 | 返回 11,921 字节，含 "tendon" |
| CELLxGENE 官方 API | 全库重算 | 408 / 2299 / 673 spatial，tendon 4 / spatial 0 |

### 核实到的 GEO 新编号（E-utilities 实测）

| 编号 | 标题（截断） | 物种 | 样本 |
|---|---|---|---:|
| GSE332930 | Stem cells after tenogenic differentiation | **人** | 9 |
| GSE234040 | Human Skeletal Development（含 SSC FetalTendon） | **人** | 39 |
| GSE285276 | iPSC → tenogenic scRNA | **人** | 7 |
| GSE156753 | iPSC-derived tenocytes grafting | **人** | 9 |
| GSE216214 | Spatial-molecular map of fibrotic tendon healing（=STDS0000171） | 鼠 | 8 |
| GSE248646 | Spatial Gene Expression in Adult Rat Patellar Tendon | 大鼠 | 2 |
| GSE245097 | Spatial transcriptomics of injured Achilles tendon | 鼠 | 4 |
| GSE226742 | Optogenetic muscle loading transcriptomics | 鼠 | 30 |
| GSE102931 | Transcriptomic + epigenetic landscapes（含 H3K27ac） | 鼠 | **459** |
| GSE138541 | Tendon comparative transcriptional atlas | 鼠/大鼠 | 32 |
| GSE80396 | Genome-wide DNA methylation in tendinopathy | 鼠 | 6 |
| GSE214929 / GSE290020 / GSE268244 / GSE286346 / GSE290823 / GSE311158 / GSE246448 | 各类鼠腱 sc/空间/损伤 | 鼠 | 3–6 |

---

## 3. 漏项分级（按能否补进 benchmark）

### A 级：开放、人源、有客观标签 → 优先补
| 编号 | 库 | 标签轴 | 备注 |
|---|---|---|---|
| **E-MTAB-15400** | ArrayExpress | 急性离心运动 vs 对照（4+4 人 snRNA） | 运动干预，全新对比轴 |
| **E-MTAB-11937 / 11938** | ArrayExpress | 健康/病变髌腱 × 昼夜节律（9AM vs 9PM） | 时间轴，全新 |
| **GSE332930 / GSE234040 / GSE285276 / GSE156753** | GEO | 成腱分化 / 发育 / iPSC | 人源，但偏体外分化 |
| **Dryad x3ffbg80h** | Dryad | HIF1α 过载应答，人 LHBT 30 + 细胞 21 | Kallisto 矩阵现成，CC0 |
| **ERP005598 / PRJEB6129** | ENA | **人跟腱 young vs old，9 样本** | 项目此前把 E-MTAB-2449 当"唯一独立衰老队列"，这个可能是第二个 |
| **Zenodo 13380461 / 13380681** | Zenodo | 小鼠腱 sham vs injured，scRNA + bulk | 动物但配对清晰 |
| **GSE248646 / GSE245097 / GSE216214** | GEO | 空间转录组（大鼠髌腱 / 鼠跟腱损伤 / FDL 纤维化） | **我们空间数据只有 1 个胎儿供体，这些能提供独立供体** |
| **CRA014406** | NGDC GSA | 大鼠腱病模型 40 run / 206GB | 开放但体积大 |

### B 级：受控访问 / 需申请
HRA002325（人 sc+空间）、HRA008281、HRA008332、OMIX743（人 TMT）、phs004076（dbGaP）、EGAS50000001454、EGAS00001003234、MTBLS10869。
→ 可写进 limitation / 未来工作，但要申请 DAC，短期不可用。

### C 级：有编号但**不能直接出题**（重要，避免高估）
- **PXD006466**：标题有 "torn and aged tendons" 标签，但实测 RESULT 只有 2 个 `.mzid.gz` 鉴定文件，**没有 LFQ 定量矩阵**——与项目原判断「PRIDE 多为鉴定型沉积」一致。要复现论文定量须从 94 个 RAW 重新跑 Progenesis/MaxQuant。
- PXD043481：TMT 结果 xlsx 仅 2 文件，样本量未公开。
- PXD046451：15 例急性跟腱断裂，**无健康对照**。
- 人肌腱甲基化：仅有 10 vs 10 的候选基因焦磷酸测序（PMID 28888475 / 30787663），**无公共矩阵**。
- Harvard Dataverse / Mendeley：力学、影像数据，**非组学**，与 53 基因 panel 不兼容。
- Zenodo 20324212/13：派生自 GSE150482+GSE26051，**不是新数据源**。
- Figshare 两个 DOI：论文补充表，非原始矩阵。

### D 级：需重处理 / 物种不符
鼠源大批 GSE（102931/138541/226742/214929/286346/290020/268244/290823/311158/246448 等）——项目已有鼠源 TB-0008（24 题），但新增这些需统一映射、且物种偏移会稀释人源主轴。

---

## 4. 对已有结论的修正

| 原结论 | 核实后 |
|---|---|
| 「PRIDE 人肌腱仅 4–5 项能给定量矩阵，且都不含标签」 | ❌ **部分推翻**：至少 5 个新 PXD 带病例/对照标签；但「定量矩阵可直接用」仍未证实（PXD006466 实测仅 mzid）。准确说法应为「有标签的蛋白组项目 ≥9 项，但均需从 RAW 重处理」 |
| 「人肌腱甲基化不存在」 | ⚠️ 需加注脚：候选基因甲基化研究存在（10 vs 10），全表观组公共矩阵仍不存在；动物有 GSE102931/GSE80396 |
| 「人肌腱代谢组仅 MTBLS10869 且未公开」 | ✅ 成立；但新增 OMIX019696（血清代谢组，开放）、ST000666（大鼠，非人） |
| 「CELLxGENE 人肌腱只有 4 个」 | ✅ 官方 API 复核成立（新增 1 个 2026-04 collection 已含在这 4 个内） |
| 「GTEx / HPA 无肌腱」 | ✅ 成立 |
| 「人肌腱空间只有 Zenodo 1 个供体」 | ⚠️ 仍成立（人源），但**动物空间数据至少 3 套**可补，且 HCA 项目 032880e5 关联 GSE317327 可能有额外切片 |

---

## 5. 库层面盲区清单（13 个，按重要性）

1. **NGDC GSA-Human / GSA (CRA) / OMIX** ← 最严重，浙大团队一家贡献 ≥6 个编号
2. **HCA Data Portal / Azul API** ← 6 个 tendon 项目
3. **dbGaP**（受控，人 scRNA）
4. **EGA**（受控，人 LHBT RNA-seq + 跟腱病 WES）
5. **ArrayExpress / BioStudies + S-EPMC 子库**（6 个 E-MTAB）
6. **ENA / BioProject / SRA 项目层**
7. **STOmicsDB / CNGBdb**（独立空间数据集）
8. **iProX（IPX 本地编号体系）**
9. **Dryad / Figshare / Harvard Dataverse**（论文补充数据仓库）
10. **Zenodo 除 18403632 外的 DOI**
11. **OmicsDI**（跨库发现层，方法论盲区）
12. **Panorama Public**（PX 第 6 成员）
13. **Metabolomics Workbench 的 ST/PR 编号体系**

---

## 6. 建议的下一步（未执行，等用户决定）

1. **先补 A 级里最省事的 3 个**：Dryad x3ffbg80h（现成 Kallisto 矩阵）、E-MTAB-15400（人 snRNA 运动干预）、ERP005598（人跟腱衰老，可验证年龄轴）。
2. **空间数据补独立供体**：GSE248646 / GSE245097 / GSE216214 能缓解「空间任务全来自 1 个胎儿供体」这个最大短板。
3. **NGDC 定向爬取**：针对 `ngdc.cncb.ac.cn/gsa-human|gsa|omix` 做一轮定向检索，把 HRA/CRA/OMIX 编号补全。
4. **申请流程单列**：B 级 8 个受控数据写进 `limitations` 与 future work，不硬凑。
5. **蛋白组不要急着下结论**：PXD006466 需从 94 个 RAW 重跑定量才能确认有没有可泛化信号，先做小样本复现实验。

> 所有编号均标注了来源；GEO 直连因本机 NCBI reCAPTCHA 受限，改用 E-utilities API 核实。
> Zenodo API 对本机返回 403，其 DOI 沿用调研来源，待后续单独验证。

---

## 7. 补全执行记录（2026-11-26 17:50，用户要求"补全"后实际执行）

### 7.1 NGDC 定向检索结果（已执行）

对 `ngdc.cncb.ac.cn` 的 GSA-Human / GSA / OMIX 三库做定向检索。脚本直连
GSA/GSA-Human 浏览页触发 `SecurityCheck` 反爬（返回 1,014 字节），改用 seqout.org 镜像、
BioProject/OMIX 页直连、论文 DAS、搜索引擎索引片段四条路径绕过。

**已知 10 个编号元数据补全**（物种/样本/类型/标签/访问）：

| 编号 | 库 | 内容 | 访问 | 能否补题 |
|---|---|---|---|---|
| HRA006534 | GSA-Human | 人 126 病变 + 28 正常肌腱 bulk | 受控 | ❌ 需 DAC |
| HRA001687 | GSA-Human | 人 bulk（Bone Res 2026 多组学） | 受控 | ❌ 需 DAC |
| HRA002325 | GSA-Human | 人 12 样本 scRNA + 空间 | 受控 | ❌ 需 DAC |
| HRA008281 | GSA-Human | 人 18 样本细胞模型 bulk | 受控 | ❌ 需 DAC |
| HRA008332 | GSA-Human | 人 bulk（编号已确认） | 受控 | ❌ 需 DAC |
| CRA014406 | GSA | 大鼠 40 run / 206GB | 开放 | ⚠️ 体积过大、鼠源 |
| OMIX743 | OMIX | 人胚胎腱 vs 成人腱 TMT 6 样本 | 受控 | ❌ 需 DAC |
| **OMIX019696** | OMIX | 人 133×2 **血清代谢组 + 肠道菌群** | **开放** | ❌ **非肌腱组织，无 53 panel** |
| PRJCA009240 / 028742 | BioProject | 上述 HRA 的父项目 | — | — |

**新发现 3 个编号**：CRA029072 / PRJCA044869、HRA011793 / PRJCA041231、
PRJCA022721 / PRJCA028874（后两者为 GSA-Human，预计仍需受控访问）。

**关键判定**：NGDC 这条线**没有**可直接补进 benchmark 的转录组数据——
唯一开放的 OMIX019696 是血清代谢组，与 53 基因 panel 不兼容。人源 HRA 全部需 DAC 申请。

### 7.2 A 级开放数据下载尝试（已执行，部分受阻）

全部下载限定在 `E:\02_个人文档\Desktop\TendonBench\raw\` 下按库分子目录，未写入 C 盘。

| 数据 | 库 | 结果 | 存放位置 / 原因 |
|---|---|---|---|
| **E-MTAB-15400** | ArrayExpress | ⚠️ 元数据核实通过，**矩阵下载失败** | 8 样本 snRNA，sdrf 有 `Characteristics[stimulus]`=Control/Exercise 二分类标签、年龄、组织部位；但 `ftp.ebi.ac.uk` 在本机实测仅 **24 KB/s**（12MB 文件 20 秒只传 487KB）且 Windows curl 报 `schannel: server closed abruptly`，下到的 Con1 三件套经 gzip 全量校验为**截断损坏**，已删除，未污染 raw/ |
| Dryad x3ffbg80h | Dryad | ❌ 下载受阻 | API 返回 `401 Unauthorized, must have current bearer token`；4 文件共 628MB（Kallisto LHBT 392MB + TendonSheets 236MB），需浏览器登录态取 token |
| ERP005598 | ENA | ❌ 无 fastq 记录 | ENA `read_run` 查询返回空；该研究仅元数据，读段未入库或换号 |
| OMIX019696 | NGDC | ❌ 不下载 | 确认为血清代谢组，非肌腱组织，补题无用 |

**网络环境结论（重要，供后续接手）**：本机对 `ftp.ebi.ac.uk` 的传输既慢又截断，
对 `zenodo.org/api` 返回 403，对 NCBI 网页返回 reCAPTCHA，对 Dryad API 返回 401。
能稳定访问的只有：PRIDE API、E-utilities、BioStudies API（元数据）、NGDC OMIX 页。
所以**本轮"补全"的成果是发现与核实，不是数据落地**——四个 A 级候选全部卡在下载环节。

**E-MTAB-15400 标签结构**（sdrf 实测）：
- `Characteristics[organism part]` = Tendon/Myotendinous junction
- `Characteristics[stimulus]` = Control（Con1/2/3/6）vs 运动（Exe2/3/6/7）
- `Characteristics[age]` = 21 年、`Characteristics[sex]` = male、`Characteristics[disease]` = normal
- 这是一个干净的**急性离心运动 vs 对照**二分类，人源，8 个供体级样本。

### 7.3 结论与状态

- **真实补全的库盲区**：NGDC 三库（GSA-Human/GSA/OMIX）、HCA、dbGaP、EGA、
  ArrayExpress 多编号、ENA、STOmicsDB、iProX、Dryad —— 已写入 §1–§5。
- **真实落地的新数据**：**无**。E-MTAB-15400 下载因 EBI 网络截断失败（文件已删），
  Dryad 需浏览器 token，HRA 全部受控，OMIX019696 不兼容。raw/ 已恢复原状、无残留。
- **未改动**题库 parquet（仍为冻结版 6,607 题）；本轮只做发现、核实，数据落地受阻。

### 7.4 待续（按可行性排序）

1. **E-MTAB-15400（最值得，8 样本人 snRNA，标签干净）**：换网络环境或用 Aspera/ENA 镜像重下；
   下载后从 10x mtx 压到 53 基因 panel、供体级 pseudobulk，跑信号门槛验 Control vs Exercise。
2. **Dryad 628MB**：浏览器登录 Dryad 后手动下载，或用带 bearer token 的脚本。
3. **NGDC 人源 HRA（含新发现 HRA011793）**：走 DAC 申请流程（需机构协议），不硬凑。
4. **动物空间 3 套（GSE248646/245097/216214）**：走 GEO E-utilities 拿 GSM 矩阵，
   不走网页下载，可绕开 reCAPTCHA——这是缓解「空间只有 1 供体」的最短路径。
