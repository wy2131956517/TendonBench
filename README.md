# TendonBench

> **接手先读 [HANDOFF.md](./HANDOFF.md)**——决策历史、踩过的坑、未完成事项、下一步，一份讲清。

对标英矽智能 **LongevityBench（Cell 2026）** 的肌腱生物学基准：把公开、可溯源的肌腱数据编译成**有可验证金标准**的自然语言题目，schema 与官方 parquet 逐字段对齐。

**当前版本：v0.3 —— 20 个任务 / 6,607 题 / 6 种格式。结构校验 0 hard / 0 soft。按用户要求，未跑任何评分。**

> **v0.4 增量（2026-11-26）**：新增蛋白组域 3 任务（TB-0022/0023/0024，168 题），
> `output/tendonbench_v4.parquet` 共 6,775 题 / 23 任务 / 2 域。v0.3 文件保持冻结未改（哈希
> `049c15bb...`）。数据源是 PRIDE 独立 LFQ 表 `HF2_Junyu_Dialysates_LFQ_v2.xlsx`（此前的
> "必须下载论文补充 LFQ"及"用 proteinGroups.txt 的 DX/SN 配对"均为误判，已更正）。
> v4 结构校验 0 hard / 0 soft，信号门槛 22/22 过（3 个新任务：strong/moderate/moderate），
> 两次构建哈希一致 `40f7c500...`。仍未跑任何 LLM 评分。详见 `survey/PROTEOMICS_LABELED_GATE.md`。

> v0.2 的 447 题是自创格式，已全部删除。不要引用 `TendonBench_manuscript_v0.2.md` 的题数。

## 任务矩阵

| 任务 | 名称 | 格式 | 指标 | 单位 | N | 数据源 |
|---|---|---|---|---:|---|---|
| TB-0001 | Tendon Lesional Status / Binary | binary | accuracy | — | 42 | GSE26051 |
| TB-0002 | Tendon State / Pairwise (within-donor) | pairwise | accuracy | — | 23 | GSE26051 |
| TB-0003 | Rotator Cuff Tear / Binary | binary | accuracy | — | 31 | GSE180836 |
| TB-0004 | Tendinopathy / Binary | binary | accuracy | — | 20 | GSE293788 + GSE108933 |
| TB-0005 | Symptom Status / Binary | binary | accuracy | — | 13 | GSE298211 |
| TB-0006 | Tendon Age Difference / Regression | regression | mae | years | 900 | GSE180836 + GSE26051 |
| TB-0007 | Tendon Age / Ternary | ternary | accuracy | years | 180 | GSE180836 |
| TB-0008 | Developmental Stage / Binary | binary | accuracy | — | 24 | GSE291185 + GSE173770 |
| TB-0009 | Loading Regimen / Multiclass | multiclass | accuracy | — | 24 | GSE273566 |
| TB-0010 | Scaffold Alignment / Binary | binary | accuracy | — | 48 | GSE190085 |
| TB-0011 | Scaffold Pore Size / Binary | binary | accuracy | um | 48 | GSE190085 |
| TB-0012 | Tissue Identity / Multiclass | multiclass | accuracy | — | 26 | GSE106292 |
| TB-0013 | Spatial Compartment / Multiclass | multiclass | accuracy | — | 240 | Zenodo Visium |
| TB-0014 | Enthesis / Binary | binary | accuracy | — | 200 | Zenodo Visium |
| TB-0015 | Tendon vs Paratenon / Pairwise | pairwise | accuracy | — | 30 | Zenodo Visium |
| TB-0016 | Marker Gene Generation / Generation | generation | jaccard | — | 10 | 5 个对比轴 |
| TB-0017 | Tendon Age / Pairwise | pairwise | accuracy | years | 900 | GSE180836 + GSE26051 |
| TB-0018 | Tendon-on-Chip Treatment / Multiclass | multiclass | accuracy | — | 24 | GSE244543 |
| TB-0019 | Endothelial Co-culture / Binary | binary | accuracy | — | 24 | GSE244543 |
| TB-0021 | Tendon State (snRNA) / Multiclass | multiclass | accuracy | — | 23 | CELLxGENE |

格式分布：multiclass 2,413 / pairwise 1,438 / binary 1,408 / regression 900 / ternary 438 / generation 10。
物种：人 6,583 / 鼠 24。

## 交付物

| 文件 | 内容 |
|---|---|
| `output/tendonbench_v3.parquet` | **6,607 题**，11 列，与官方 schema 一致 |
| `output/composition_v3.csv` | 每任务构成 |
| `output/TendonBench_manuscript_v0.3.md` | 手稿（方法、任务表、题面示例、限制） |
| `output/tendonbench_v3_mini.parquet` | **371 题** mini split，按标签分层，用于冒烟测试 |
| `output/Table1_v3.md` | Table 1：每任务 N 与 cl100k token 统计 |
| `survey/EVAL_PROTOCOL.md` | 评测协议（宏平均、解析规则、分层报告、泄漏审计） |
| `survey/LABEL_SIGNAL.md` | 信号门槛结果（哪些题真能由 53 基因解出） |
| `survey/BENCHMARK_QA.md` | 结构校验报告（含多数类基线，无模型分数） |
| `survey/STATUS_VS_PAPER_AND_NEXT.md` | 与论文逐维对比 |
| `survey/DATA_INVENTORY.md` / `NEW_DATA_ROUND2.md` | 数据盘点与新源复核 |

`PROJECT_CONTEXT.md` 是接手背景，`project_state.json` 是机器可读状态。
`output/TendonBench_manuscript_v0.2.md` 与 `TendonBench_v0.3_manuscript.md` 均为**历史文件**，已加横幅。

## 复现

Python 用 `E:\software\anacoda3\envs\tendonbench\Scripts\python.exe`（含 pyarrow/sklearn/openpyxl）。

```bash
# v0.3 冻结卷（勿覆盖）
python src/build_v3.py             # output/tendonbench_v3.parquet（6,607 题）
python src/validate_benchmark.py   # 结构校验，非零退出即失败
python src/label_predictability.py # 信号门槛（不涉及 LLM）
python src/source_confound_check.py# 平台混淆审计
python src/make_mini.py            # mini split（371 题）
python src/make_table1.py          # Table 1（token 统计）

# v0.4 卷（v0.3 + 蛋白组）
python src/build_v4.py             # output/tendonbench_v4.parquet（6,775 题 / 23 任务）
python src/proteomics_lfq_labeled_gate.py   # PXD029202 LFQ 信号门槛
python src/proteomics_signal_check.py       # proteinGroups.txt 复核（已判 weak/none）
python src/proteomics_pxd018212_gate.py     # PXD018212 mzTab 信号门槛（IFM vs FM strong）
# 结构与题面信号门槛报告见 survey/*_v4.md、survey/PROTEOMICS_*.md
```

## 代码结构

| 文件 | 职责 |
|---|---|
| `src/promptfmt.py` | **唯一**题面渲染器，6 种格式的模板规则逐条对齐官方 parquet |
| `src/build_v3.py` | v0.3 冻结卷出题编译器（20 任务），答案查表 + 确定性轮转 |
| `src/build_v4.py` | v0.4 汇编：复用 v0.3 全部 builder + 追加蛋白组任务 |
| `src/build_proteomics.py` | 蛋白组 3 任务（TB-0022~0024）出题 |
| `src/proteomics_*.py` | 蛋白组信号门槛（PXD029202 / PXD018212） |
| `src/validate_benchmark.py` | 10 类结构/公平性检查 |
| `src/process_*.py` | 各数据源解析（GEO / Zenodo / CELLxGENE → `processed/*.parquet`） |
| `src/survey_*.py` | 数据源调研 |
| `src/_archive_legacy/` | 历史 v0.1/v0.2 旧 build 脚本（见该目录 README，勿用于复现） |

> **脚本使用提示**：`src/` 下另有大量 `build_*.py`（v0.1/v0.2 旧编译器）、`render_*.py`、
> `ml_baseline*.py` 等历史脚本，均为可复现性/决策留档，**不作为当前复现链**。
> 当前唯一权威链是 `build_v4.py` → `promptfmt.py` → `validate_benchmark.py`。

## 设计要点

1. **一条数据源 = 一组任务**（论文的组织方式），共 11 组。
2. **同一标签走多格式**：年龄 → regression + ternary；状态 → multiclass + 同供体 pairwise。
3. **特征统一为 53 基因 panel 的 z-score**，内联一段 `GENE: +0.42`，消除平台差异；同一任务内基因集严格一致（`task_genes()` 取交集）。
4. **答案查表 + 确定性轮转**，避免位置偏斜；校验器强制单答案占比 ≤70%。
5. **不跨供体配对、不把单供体当多观测**；51–59 岁样本直接丢弃而非硬切。

## 已知限制

见 `output/TendonBench_manuscript_v0.3.md` §6。要点：年龄回归仅代表撕裂人群、空间仅一个胎儿供体、鼠源单独标注、TB-0016 金标准存在循环性。

## 许可

本基准的**题目文本与代码**按 **CC-BY-NC-4.0** 发布（与 LongevityBench 一致）。
底层数据（GEO / CELLxGENE / Zenodo / HCA）保留各自原始许可与访问条件，使用者须自行合规。

## 领域覆盖说明

LongevityBench 覆盖 5 个生物数据域（表观组 / 转录组 / 蛋白组 / 临床 / 遗传）。
TendonBench 当前**仅覆盖 `transcriptomics` 一个域**（bulk RNA-seq + 单核 + 空间）。

肌腱领域**存在**公开蛋白组数据（4 个 PRIDE 数据集已下载，见
`survey/PROTEOMICS_REVIEW.md`），但目前不能直接出有信号的题：跟腱断裂"愈合侧 vs 对侧"
的定量差异需论文补充材料的 LFQ 表（PRIDE 只给了 raw intensity，复现检验 0.44）；
髌腱病"症状侧 vs 对侧"论文自述无差异；IFM 数据集文件损坏。人类肌腱**甲基化**确实无
公开队列。详见 `survey/PROTEOMICS_REVIEW.md`。
