# 流程重做 · 第一步：选数据源（2026-11-26）

> 背景：按「LongevityBench 构建六步」重做一遍。旧做法是**先下载、后找标签**，
> 导致 27GB 残包和一批无标签源闲置。本步按正确顺序：**先广扫全部库 → 再设标签判据 → 才锁定入题源**。
> 本文件只记录选源决策，不含题目、不含跑分。

---

## 1. 先广扫：扫过哪些库（不预设范围）

官方只锁定 6 个队列（GEO DNAm / GTEx / NHANES / Olink / OpenGenes / SynergyAge），
那是**扫过很多库之后**被标签判据筛剩的结果，不是一开始就只看这 6 个。
我们同样先广扫，实测覆盖 9 个库 / 平台：

| 库 / 平台 | 扫描规模 | 肌腱命中 | 证据文件 |
|---|---:|---:|---|
| GEO | 全库检索 | 20+ 系列 | `DATA_INVENTORY.md` |
| CELLxGENE | 408 collections / 2,299 datasets，732 种组织 | 18（本体仅 4） | `CELLXGENE_FULLSCAN.md` |
| Zenodo | 空间数据检索 | 1 | `DATA_TRIAGE.md` M4 |
| PRIDE | 人肌腱蛋白组 73 项 | 4 套下载 | `PROTEOMICS_REVIEW.md` |
| MetaboLights | 全库 | 1 项（401 未公开） | `DATA_TRIAGE.md` M7 |
| GSA / NGDC | 3 项 | 2 受控 + 1 开放 | `DATA_TRIAGE.md` M8 |
| ENCODE | 全库 | **0** | `DATA_TRIAGE.md` §7 |
| Single Cell Portal | 全库 | **0** | `DATA_TRIAGE.md` §7 |
| ArrayExpress / BioStudies / Europe PMC | 全库 + 文献反查 | 仅文献链接 | `DATA_TRIAGE.md` §7 |

结论：肌腱领域的公开数据本来就分散在这 9 个库里；**先限定"只看某几个库"是错的**，
正确做法是把能出客观标签的库全扫一遍。

---

## 2. 判据：为什么官方最终只剩那 6 个

benchmark 的题目本质是「给特征预测标签」，所以选源硬判据只有一条——
**有客观、可验证的金标准**。官方 6 个队列的共同点：

- GEO DNAm / GTEx / NHANES / Olink → 真实**年龄**
- NHANES → **死亡率随访**
- OpenGenes / SynergyAge / CellAge → 基因-**寿命**实验关系

其他大库（ENCODE、1000 Genomes、TCGA）不是没数据，是**没有「衰老」这条标签轴**。
这不是局限，是被标签判据筛掉。

我们的判据在官方基础上多一条领域约束，共 3 条：

1. **有客观标签**——设计事实 / 元数据 / 确定性规则 / 表达推导；无标签不出题。
2. **在肌腱范围**——排除黄韧带（GSE289694）、肩袖脂肪组织（GSE293949）等非肌腱组织。
3. **信号可解**——后续用传统 ML 验证 53 基因能否推出标签；GSE236746 糖尿病队列因 bacc=0.5（随机）被删。

---

## 3. 锁定：16 入题源 / 13 淘汰源（题库 metadata 实测）

### 入选 16 源（全部能在题库里查到标签证据）

| 数据源 | 题数 | 标签证据（metadata.label 实测） | 标签来源类型 |
|---|---:|---|---|
| Zenodo Visium | 3,995 | enthesis / paratenon / skeletal muscle | 表达推导 + 空间坐标 |
| GSE180836 | 733 | Degenerative / Traumatic；age | 设计事实 + 元数据 |
| GSE26051 | 685 | Lesional / Non-lesional | 设计事实 |
| GSE190085 | 96 | Aligned / Random fibres；Large / Small pore | 设计事实 |
| GSE244543 | 48 | Control / TGF-beta1 / Rapamycin | 设计事实 |
| GSE106292 | 26 | Tendon / Ligament / Cartilage / Bone / Muscle | 列名（组织类型） |
| GSE291185 | 20 | Neonatal / Adult tendon | 设计事实 |
| GSE273566 | 18 | Static / MFR25 / MFR50 | 设计事实（力学方案） |
| GSE293788 | 16 | Pathological / Healthy | 设计事实 |
| GSE298211 | 15 | symptomatic / asymptomatic | 元数据 |
| GSE108933 | 8 | Pathological / Healthy | 设计事实 |
| GSE173770 | 6 | Neonatal / Adult tendon | 设计事实 |
| cellxgene_foetal | 8 | Neonatal | 供体年龄（孕周） |
| cellxgene_quadriceps_rupture | 6 | Mature-healthy / Pathological | 疾病状态 |
| cellxgene_achilles_healthy | 5 | Aged / Mature-healthy | 供体年龄 |
| cellxgene_hamstring_healthy | 4 | Mature-healthy | 供体年龄 |

> 跨源年龄配对（GSE180836+GSE26051 共 918 题）是上表两源的组合，不单独计数。

### 淘汰 13 源（下载了但按判据不入选）

| 数据源 | 淘汰原因（对应判据） |
|---|---|
| GSE289694 | 黄韧带肥厚——**非肌腱**（判据 2） |
| GSE293949 | 肩袖脂肪组织——**非肌腱**（判据 2） |
| GSE236746 | 糖尿病 vs 非糖尿病——有标签但**信号=随机**（判据 3，bacc 0.5） |
| GSE347153 | 只有 ENSG 转录本 ID，无 symbol，无法映射到 53 panel |
| GSE246391 | 腱芯片 II，仅 4 样本，信号不足 |
| GSE291860 | 微重力（lunar vs earth）——不属于肌腱四态轴 |
| GSE272888 | 早期并入旧模块，v0.3 重建后未纳入 |
| GSE209948 | 全膝关节 scRNA，肌腱细胞需重新注释 |
| GSE213803 | Multiome，仅 2 例，只作模态展示 |
| PXD029202 / 071372 / 018212 / 064992 | 蛋白组：LFQ 信号 ≤ 随机 / 论文自述无差异 / 文件损坏 / 非肌腱组织 |
| GSE315470 / GSE317327 | 下载失败：23.7GB 与 3.3GB 残包，gzip 校验失败（**这 27GB 是旧顺序的代价**） |

---

## 4. 与旧做法的顺序差异（这次重做要修的）

| | 旧做法（实际发生） | 正确顺序（本次） |
|---|---|---|
| 起点 | 先定「肌腱四态」框架，再按框架找数据 | 先广扫 9 库，不预设 |
| 下载 | 广撒网下载 29 个数据集 | 只下通过标签判据的源 |
| 代价 | 27GB 残包 + 13 源闲置 | 避免无效下载 |
| 筛选 | 下载后回头分诊（DATA_TRIAGE v1/v2） | 下载前先筛（本文件） |

**第一步结论**：选源环节本身我们做得不比官方差（扫了 9 个库），错的是**顺序**——
先下载后筛选。按正确顺序，这一步应该在零下载的情况下产出上面这张入题/淘汰清单。

---

## 5. 下一步

第二步：下载 + 处理成统一矩阵 → 见 `STEP2_...`（待生成）。
