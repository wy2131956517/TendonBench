# TendonBench 模块设计说明书（对照 LongevityBench 论文格式）

> 目的：把"一个数据库一个模块"落成**可写进论文 Table 1**的结构。
> 判断量恒定：肌腱生物学状态 `Neonatal / Mature-healthy / Aged / Pathological`。
> schema 与官方逐字段一致（11 列），seed=42，**不跑分**。
> 版本：v1（2026-11-23）

---

## 1. 官方结构 vs 本基准结构

| 维度 | LongevityBench（Cell 2026） | TendonBench（本工作） |
|------|-----------------------------|------------------------|
| 来源数 | 6（NHANES / Olink / GTEx / CellAge / UKB / …） | 9 个候选模块，**4 个已可出题** |
| 任务数 | 17 | 核心 3 + 扩展 4（本轮）+ 待落地 4 |
| 题型 | pairwise 9032 / multiclass 7062 / regression 4825 / binary 4538 | multiclass / pairwise / binary（无 regression：肌腱无连续"年龄"金标） |
| 每题结构 | system + user（选项 + 数值面板）+ assistant（单字母） | **完全同构** |
| 溯源 | metadata 记录队列/年龄/性别 | metadata 记录 GSE/供体/年龄/疾病/物种 |
| 归一化 | 面板内 z-score | **53 基因肌腱面板内 per-sample z-score** |

> 关键设计决定：官方用"panel 数值 → 选一个字母"的**受限数值推理**形态；本基准沿用，
> 但把面板固定为 53 个肌腱基因（human GSE26051 ∩ mouse GSE272888），
> 保证**跨模块题目可比**——这是审稿人会问的第一件事。

## 2. 模块清单与题目配额

| 模块 | pool 前缀 | display_group | 来源 | 题型 | 题数 | 状态 |
|------|-----------|---------------|------|------|------|------|
| M0 核心四态 | `geotendon_state_*` | GEO Tendon State | GSE26051 + GSE272888 | multiclass/pairwise/binary | **115** | ✅ 已建成 |
| M1 纤维化扩展 | `geotendon_bulk_fibrosis_*` | GEO Tendon Bulk | GSE108933（人，3v3） | pairwise/binary | **9** | ✅ 本轮 |
| M2 新生扩展 | `geotendon_bulk_neonatal_*` | GEO Tendon Bulk | GSE291185（鼠，9v9） | pairwise/binary | **27** | ✅ 本轮 |
| M3 人源单细胞 | `geotendon_scrna_*` | CELLxGENE Tendon snRNA | 4 数据集 / 23 供体 | multiclass/binary/pairwise | **70** | ✅ 本轮建成 |
| M4 空间转录组 | `spatial_*` | Zenodo Visium Tendon (foetal) | Zenodo 18403632（3 切片，DEV16126） | multiclass/pairwise/binary | **128** | ✅ 本轮建成 |
| M4b 亚细胞空间 | `xenium_*` | GEO Tendon Xenium | GSE315470（3 FFPE，100 基因 panel） | 待定 | — | 🔄 23.69GB 长尾下载 |
| M5 ATAC 多组学 | `geotendon_atac_*` | GEO Tendon Multiome | GSE213803（1 供体） | — | 仅展示 | ⚠️ n=1 |
| M6 蛋白组 | `pride_proteomics_*` | PRIDE Proteomics | PXD018212 等 | — | 0–10 | ⚠️ 仅鉴定型 |
| M7 代谢组 | `metabolights_*` | MetaboLights | MTBLS10869 | — | — | 🔒 未公开 |
| M8 GSA | `gsa_*` | NGDC GSA | HRA001687/6534 | — | — | 🔒 需申请 |
| M9 甲基化 | — | — | 无人源数据 | — | 0 | ⛔ 阴性结论 |

当前已可出题：**111 + 42 + 70 + 128 + 96 = 447 题 / 18 任务 / 5 模块**（`output/tendonbench_multimodule.parquet`）。
结构与公平性校验见 `survey/BENCHMARK_QA.md`（0 hard / 0 soft）；质量门为 `src/validate_benchmark.py`。

### M4 任务明细（Zenodo Visium，胎儿空间分区）

| id | pool | format | N | 判断量 |
|----|------|--------|---|--------|
| TB-0014 | `spatial_compartment` | multiclass（4 选 1） | 48 | 肌腱体 / 止点软骨 / 肌 / 疏松结缔 |
| TB-0015 | `spatial_enthesis` | binary | 50 | 是否止点软骨（腱-骨插入处） |
| TB-0016 | `spatial_tendon_vs_paratenon` | pairwise | 30 | 同一张切片内，哪一 spot 属肌腱体而非腱旁疏松结缔 |

> **设计要点**：给模型的特征只有 **53 基因 panel**（与其他模块同构），而标签来自另一套更宽的特异标记
> （TNMD/MKX/SCX/THBS4；ACAN/COL2A1/COMP；MYH/ACTA1；COL3A1/COL6A1），
> 因此不是"照着标签基因选答案"。答案位轮转，A/B/C/D 各 12 题。
>
> **必须写进 limitation**：单状态（20 pcw）、单供体（DEV16126）、Visium 55 µm 为多细胞 spot，
> 所以判断量是「分区」而非「状态」或「细胞类型」；且该供体不在 snRNA 的 8 个胎儿供体内，
> 不能做同供体配对验证。

### M3 任务明细（CELLxGENE，人源四态）

| id | pool | format | N | 对照 |
|----|------|--------|---|------|
| TB-0008 | `geotendon_scrna_state_multiclass` | multiclass | 23 | 四态齐全（Neo 8 / Mat 10 / Aged 2 / Path 3） |
| TB-0009 | `geotendon_scrna_neonatal_binary` | binary | 18 | 胎儿 vs 成人 |
| TB-0010 | `geotendon_scrna_neonatal_pairwise` | pairwise | 8 | 同上，配对 |
| TB-0011 | `geotendon_scrna_rupture_binary` | binary | 6 | 断裂 vs 同研究正常 |
| TB-0012 | `geotendon_scrna_rupture_pairwise` | pairwise | 9 | 同上，配对 |
| TB-0013 | `geotendon_scrna_aged_pairwise` | pairwise | 6 | 74/76y vs 45/51/58y（同队列同肌腱） |

> 这一模块的价值：**用同一物种、同一模态、同一归一化，一次覆盖四态**，
> 直接回应"新生态是小鼠、Aged 只有 7 例、病理态单队列"三条审稿质疑。

## 3. 题型与官方措辞对齐

### 3.1 multiclass（官方 4 态版）
```
Which biological state is this tendon in? Answer with one letter.

Options: A. Neonatal  B. Mature-healthy  C. Aged  D. Pathological

Tendon gene expression profile (per-sample standardized, 53 tendon-relevant genes):
ACAN: -0.61
...
```
- 答案：单字母
- 何时用：样本同时具备四态之一且组内样本量 ≥3

### 3.2 pairwise（官方对照题）
```
Which tendon sample is pathological (fibrotic/injured)? Answer with one letter.

Options: A. Sample A  B. Sample B

Sample A profile (48 genes):
...
Sample B profile (48 genes):
...
```
- 答案：`A` / `B`
- 强制**随机左右交换**（rng 固定 seed=42），防止位置偏置
- 配对策略：同数据集内两类样本按序轮转配对，避免同一对重复

### 3.3 binary（官方是非题）
```
Is this tendon sample neonatal or mature (adult)? Answer with one letter.

Options: A. Mature  B. Neonatal
```
- 答案：`A` / `B`
- 选项顺序随机

## 4. schema（11 列，与官方逐字段一致）

| 列 | 本基准取值 |
|----|-----------|
| lb_id | `TB-0001`… 递增；同一 pool 内共享（与官方 lb_id=任务号 的约定一致） |
| pool | `geotendon_bulk_fibrosis_binary` 等 |
| display_name | `GEO Tendon Bulk / Fibrosis Binary` |
| display_group | 模块名（论文 Table 1 的行） |
| domain | `transcriptomics`（蛋白组模块为 `proteomics`） |
| format | `multiclass` / `pairwise` / `binary` |
| metric | `accuracy` |
| units | 空串 |
| messages | 三段：system / user / assistant |
| task | = lb_id |
| metadata | `{source, species, label, disease_state, pair|timepoint, …}` 真实溯源 |

## 5. 质量控制（写进 Methods）

1. **面板固定**：53 基因（前胶原/交联/蛋白聚糖/MMP-TIMP/腱转录因子/脂肪-炎症轴）。
2. **per-sample z-score**：跨物种/平台批次的主缓解手段（局限：不消除物种效应）。
3. **配对无泄漏**：同一供体的 lesional / 非 lesional **不互相配对**（GSE26051 的 23 对同源样本不进入 pairwise 对）。
4. **模糊年龄剔除**：GSE26051 中 51–59 岁样本不参与四态分组（避免 Mature/Aged 边界污染）。
5. **重复检测**：pairwise 题中同一 (A,B) 组合只出现一次。
6. **不跑分**：本轮产出仅到 `output/*.parquet`，无任何基线结果。

## 6. 论文可写的"数据可得性"结论（本工作原创发现）

1. 人肌腱**甲基化**在公开库中**不存在**（GEO/ArrayExpress/BioStudies 全阴性，仅有马/大鼠/小鼠）。
2. 人肌腱**代谢组**仅 1 项（MTBLS10869），且截至撰稿未公开。
3. 人肌腱**蛋白组**项目 73 项，但沉积几乎全是"鉴定型"（mzTab/mzid 无丰度矩阵），
   能给出定量矩阵且带四态标签的 **为 0**；最接近的 PXD071372 原文明确报告
   symptomatic 与对侧**无蛋白组差异**。
4. 人源**新生态（胎儿/新生儿）**数据全领域集中在一项研究：GSE317327（12/17/20 pcw，15 样本，
   是 CELLxGENE 胎儿图谱 8 供体的原始存档）+ 同一研究的 Visium 空间数据（Zenodo，3 切片，20 pcw，
   供体 DEV16126，**不在**那 8 个 snRNA 供体之内）。
5. 综上，"肌腱四态"的可判别深度受限于**人源衰老队列缺失**（E-MTAB-2449 需重比对）与
   **病理态单队列依赖**（GSE26051 一队列贡献 23/23 病理样本）。
