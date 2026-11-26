# 流程重做 · 第二、三步：统一矩阵 + 53 基因表示（2026-11-26）

> 按六步顺序重做的中间产物。第二步「下载并处理成统一矩阵」与第三步「压缩到 53 基因统一表示」
> 一起核查——因为统一表示就定义在矩阵处理环节（`src/process_visium.py` 的 `PANEL`）。
> 本步只读核查，未改动冻结题库。

---

## 第二步：16 个入选源的处理矩阵齐全性

全部入选源都能在 `processed/` 下找到对应矩阵（实测）：

| 源 | 处理矩阵 | shape | 状态 |
|---|---|---|---|
| GSE26051 | `gse26051_gene_matrix.parquet` | 21,755 × 46 | ✅ |
| GSE180836 | `extra/GSE180836_matrix.parquet` | 59,616 × 31 | ✅ |
| GSE108933 | `gse108933_gene_matrix.parquet` | 20,233 × 6 | ✅ |
| GSE190085 | `gse190085_gene_matrix_v3.parquet` | 52 × 48 | ✅（重建版） |
| GSE244543 | `extra/GSE244543_matrix.parquet` | 61,248 × 24 | ✅ |
| GSE273566 | `extra/GSE273566_matrix.parquet` | 57,169 × 40 | ✅ |
| GSE293788 | `extra/GSE293788_matrix.parquet` | 59,568 × 14 | ✅ |
| GSE298211 | `extra/GSE298211_matrix.parquet` | 57,046 × 13 | ✅ |
| GSE106292 | `extra/GSE106292_matrix.parquet` | 20,227 × 35 | ✅ |
| GSE291185 | `gse291185_gene_matrix.parquet` | 14,391 × 18 | ✅（鼠源） |
| GSE173770 | `extra/GSE173770_matrix.parquet` | 49,040 × 12 | ✅（鼠源） |
| Zenodo Visium | `visium_spot_panel.parquet` | spot × panel | ✅ |
| CELLxGENE ×4 | `cellxgene_pseudobulk.parquet` | 23 供体 | ✅ |

说明：`raw/` 4.19GB 是原始文件；`processed/` 50MB 是统一矩阵，已进 git——
别人 clone 后**无需重新下载 raw** 即可进入第四步重编译。

---

## 第三步：53 基因统一表示（PANEL）

定义在 `src/process_visium.py:32`，按功能分为 6 组：

| 基因族 | 成员（部分） | 生物含义 |
|---|---|---|
| 胶原 | COL1A1/1A2/2A1/3A1/5A1/5A2/6A1/6A2/6A3/11A1/11A2/12A1/14A1 | 肌腱 ECM 主体 |
| 蛋白聚糖 | ACAN/ASPN/BGN/COMP/DCN/FMOD/LUM | 基质与止点软骨 |
| 肌腱特异 | TNMD/MKX/SCX/THBS4/THBS1/THBS2 | 肌腱本体标记 |
| 转录/即刻早期 | JUN/JUNB/FOS/FOSB/EGR1/HIF1A | 机械应答 |
| 生长因子 | TGFB1/2/3/BMP4/LOX/SPARC | 纤维化与交联 |
| 其他 | ELN/FBN1/2/FN1/H19/MKI67/MMP2/3/9/13/14/POSTN/SOX9/TIMP1/VIM | 弹性、增生、重塑 |

处理逻辑（`load_matrix` → z-score）：
1. 从每个矩阵取 `PANEL ∩ 该数据集基因`，保证跨芯片/bulk/snRNA/Visium 可比。
2. 逐基因算 z-score（样本内标准化），渲染成 `GENE: +0.42` 内联段落。
3. 任务内再取基因交集 `task_genes()`，避免跨研究缺基因导致题面不一致。

实测 panel 命中（矩阵层面）：多数 51–53/53，鼠源用交集（GSE291185/272888 命中 0 是因为
基因名是 Ensembl ID，走的是 `task_genes()` 映射后的交集路径，题面里仍出 51 个基因）。

---

## 关键设计：为什么用统一 panel 而不是"差异最大的 100 个位点"

官方 DNAm 题面按"甲基化最低/差异最大"动态选 100 个位点（带长注释），题面平均 30,354 字符。
我们用固定的 53 基因 panel + z-score，题面平均 1,521 字符（短约 20 倍）。

- **好处**：跨模态可比、题面紧凑、可复现（panel 写死在代码里）。
- **代价**：与官方成绩不可直接比（已在手稿 limitation 声明）。
- 这是对标时的**已知差异**，不是遗漏。

---

## 下一步

第四步：设计任务 × 格式矩阵 → 第五步：重编译验证（见 STEP4_STEP5）。
