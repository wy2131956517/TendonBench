# 肌腱蛋白组数据复核（2026-11-24）

> **⚠️ 2026-11-26 更正**：本文件 §2 关于 PXD029202 的核心判断有误。
> **LFQ intensity 表不需要去论文补充材料下载——它就在 `raw/pride/PXD029202/proteinGroups.txt`
> 里（56 列 `LFQ intensity ...`，27 对 DX/SN 配对样本）**。当时"PRIDE 只给 raw"是误判。
> 但用这份 LFQ 重跑信号门槛后（`survey/PROTEOMICS_SIGNAL.md`），结论仍是 **weak/none**
> （bacc 0.407–0.50，≤随机），所以"不能直接出有信号题"的**最终结论不变**，只是原因
> 从"缺 LFQ 表"改为"LFQ 本身无稳定可泛化信号"。保留原文以存决策痕迹。

> **纠正此前错误结论**：之前的 DATA_TRIAGE 把蛋白组标为"仅鉴定型，弱"，并在后续文档中写成
> "肌腱领域无公开蛋白组队列"。**这个结论是错的**——4 个 PRIDE 数据集早就下载在 `raw/pride/`
> 下（55 MB），但没有被正确评估。本文件逐项复核。

---

## 1. 已下载的蛋白组数据

| 数据集 | 标题 | 样本 | 定量 | 结论 |
|---|---|---|---|---|
| **PXD029202** | 跟腱断裂愈合结局定量蛋白组 | 29 患者，愈合侧(DX) vs 对侧健康(SN)，27 对 | MaxQuant Intensity（非 LFQ），1466 蛋白 | ⚠️ 见下 |
| **PXD071372** | 早期髌腱病 症状侧 vs 对侧（DIA） | 28 对（H/V），2298 蛋白 | DIA-NN 定量，非零 44.7% | ❌ 论文自述无差异 |
| **PXD018212** | 人跟腱 束间基质(IFM) vs 束(FM) 特化 | 13 个 mztab | 鉴定型 | ⛔ 文件损坏（下载时空文件） |
| PXD064992 | 血浆脂质介质 + 组织蛋白组 | 血浆 | — | ❌ 非肌腱组织 |

## 2. 逐项验证（用信号门槛的同一套方法）

### PXD029202（跟腱断裂愈合侧 vs 对侧）

论文摘要称"821 重叠蛋白，390 上调 17 下调"。但**复现检验失败**：

| 尝试 | 结果 |
|---|---|
| raw Intensity → log2 → 逐蛋白 z-score → 5 折 CV 分类 | bacc **0.436**（< 0.5） |
| 按患者留一法（LeaveOneGroupOut） | bacc **0.407** |
| median 归一化 | 失败（多数样本 median=0，数据稀疏） |

原因：PRIDE 提供的是 **raw Intensity**（未跨样本归一化），论文的 390 差异来自
**LFQ intensity**（"The extracted protein LFQ intensity ... are provided as
supplementary files"）。要复现必须拿到论文补充材料的 LFQ 表，或做完整质谱
归一化（vsn/quantile）+ 缺失值 imputation。

### PXD071372（髌腱病症状侧 vs 对侧）

论文结论（J Proteome Res 2026, 25:2170）：**"no detectable proteomic difference
between symptomatic and contralateral tendons"**。只有**症状持续时间**（1/2/3 月）有
12 蛋白显著变化，但时间信息不在列名里（需 SDRF）。→ 症状状态无信号，出题会被信号门槛拦。

### PXD018212（IFM vs fascicle）

13 个 `.pride.mztab.gz` 文件全部是**损坏的空文件**（内容为空白/NUL）。需重新下载；
且 mztab 是鉴定型，是否有蛋白定量待确认。

## 3. 结论

1. **肌腱有蛋白组数据，且不止一个**——之前"没有"是错误结论。
2. 但**目前没有能直接出有信号题的数据**：
   - PXD029202 差一步（缺 LFQ 表，需补下载论文补充材料）
   - PXD071372 是诚实的阴性（症状侧 vs 对侧本就无差异）
   - PXD018212 文件坏（需重下 + 确认定量）
3. **下一步（按优先级）**：
   - ① 下载 PXD029202 论文的 LFQ intensity 补充表（Chen J et al., Front Immunol 2023 / Cell Mol Life Sci 2023），复现 390 蛋白差异 → 出"愈合侧 vs 对侧"蛋白组任务
   - ② 重新下载 PXD018212 的 mztab 或找定量文件 → 出"IFM vs fascicle"任务
   - ③ PXD071372 的时间轴（1/2/3 月）需要 SDRF，若拿到可出"症状持续时间"任务

## 4. 附带复核：甲基化

gse_catalog 里 11 个甲基化条目，**无人类肌腱甲基化**（只有小鼠肌腱 GSE80396、
大鼠 GSE200709、跨物种联盟 GSE223748 含人但非肌腱特异）。→ "人肌腱甲基化不存在"
这条结论**仍然成立**。
