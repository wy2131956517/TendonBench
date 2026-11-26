# TendonBench 项目交接文档（PROJECT CONTEXT）

> 本文件是项目的**规格 brief**。**接手第一步请先读 [HANDOFF.md](./HANDOFF.md)**（决策历史+踩坑+下一步），
> 本文件是项目的**唯一权威交接 brief**。任何接手的 agent 请先完整读完本文件，再动手。
> 最后更新：**2026-11-26 16:20**｜当前版本：**v0.4**｜维护者：MainAgent

---

## 0. 一句话现状

对标英矽智能 **LongevityBench（Cell 2026）** 的肌腱生物学基准 **TendonBench v0.4**：
**23 个任务 / 6,775 题 / 6 种格式 / 15 个数据源 / 2 个域（转录组+蛋白组）**，
结构校验 **0 hard / 0 soft**，**22 个可检验任务全部通过信号门槛**，构建完全确定性。
v0.3（6,607 题）已冻结不改动；v0.4 由 `src/build_v4.py` 在 v0.3 基础上追加蛋白组 3 任务（168 题）。
**按用户硬约束，尚未运行任何模型评分**，报告中不含任何模型表现数字。
手稿见 `output/TendonBench_manuscript_v0.4.md`。

---

## 1. 用户硬约束（违反即返工）

1. **不跑分**。用户在多个版本反复要求"先立题、不跑分"。除非用户明确解禁，不得运行任何模型评测。
   标签统计量（多数类占比、常数预测 MAE）不算跑分，可以报告。
2. **题型严格学官方 benchmark**，不要自创格式。官方模板已量化并写死在 `src/promptfmt.py`。
3. **不微调**，用现成 LLM 当主 Agent。
4. 软件装 **E 盘**（本机无 D 盘），不装根目录；下载数据一律落 E 盘项目目录。
5. 交付偏好：**结构化表格 + 可溯源 + 术语精准**；回复先给结论，不重复总结。

---

## 2. 当前规格（v0.4；v0.3 已冻结）

### 2.1 规模

| 指标 | v0.3（冻结） | v0.4（当前） |
|---|---|---|
| 题数 | 6,607 | **6,775** |
| 任务数 | 20 | **23** |
| 任务组 | 12 | 13 |
| 格式 | 6（binary / multiclass / ternary / pairwise / regression / generation） | 同 |
| 数据源 | 14 | 15 |
| 域 | 转录组 1 域 | **转录组 + 蛋白组 2 域** |
| 物种 | 人 6,583 / 鼠 24 | 人 6,751 / 鼠 24 |
| 全卷 prompt | 4,845,319 cl100k token，平均 733/题 | v0.4 增量同构（未重算 token） |
| mini split | 371 题 / 20 任务 | 沿用 v0.3 mini |
| 构建哈希 | `049c15bb…` | `40f7c500…`（两次一致） |

### 2.2 任务清单

| ID | 任务 | 格式 | 指标 | 单位 | N | 来源 |
|---|---|---|---|---:|---|---|
| TB-0001 | Tendon Lesional Status / Binary | binary | accuracy | — | 42 | GSE26051 |
| TB-0002 | Tendon State / Pairwise (within-donor) | pairwise | accuracy | — | 23 | GSE26051 |
| TB-0003 | Rotator Cuff Tear / Binary | binary | accuracy | — | 31 | GSE180836 |
| TB-0004 | Tendinopathy / Binary | binary | accuracy | — | 20 | GSE293788 + GSE108933 |
| TB-0005 | Symptom Status / Binary | binary | accuracy | — | 13 | GSE298211 |
| TB-0006 | Tendon Age Difference / Regression | regression | mae | years | 900 | GSE180836 + GSE26051 |
| TB-0007 | Tendon Age / Ternary | ternary | accuracy | years | 438 | GSE180836 |
| TB-0008 | Developmental Stage / Binary | binary | accuracy | — | 24 | GSE291185 + GSE173770（鼠） |
| TB-0009 | Loading Regimen / Multiclass | multiclass | accuracy | — | 18 | GSE273566（5 方案） |
| TB-0010 | Scaffold Alignment / Binary | binary | accuracy | — | 48 | GSE190085 |
| TB-0011 | Scaffold Pore Size / Binary | binary | accuracy | um | 48 | GSE190085 |
| TB-0012 | Tissue Identity / Multiclass | multiclass | accuracy | — | 26 | GSE106292 |
| TB-0013 | Spatial Compartment / Multiclass | multiclass | accuracy | — | 2,322 | Zenodo Visium |
| TB-0014 | Enthesis / Binary | binary | accuracy | — | 1,158 | Zenodo Visium |
| TB-0015 | Tendon vs Paratenon / Pairwise | pairwise | accuracy | — | 515 | Zenodo Visium |
| TB-0016 | Marker Gene Generation / Generation | generation | jaccard | — | 10 | 5 个对比轴 |
| TB-0017 | Tendon Age / Pairwise | pairwise | accuracy | years | 900 | GSE180836 + GSE26051 |
| TB-0018 | Tendon-on-Chip Treatment / Multiclass | multiclass | accuracy | — | 24 | GSE244543 |
| TB-0019 | Endothelial Co-culture / Binary | binary | accuracy | — | 24 | GSE244543 |
| TB-0021 | Tendon State (snRNA) / Multiclass | multiclass | accuracy | — | 23 | CELLxGENE |

格式分布：multiclass 2,413 · pairwise 1,438 · binary 1,408 · regression 900 · ternary 438 · generation 10。

### 2.3 schema（与官方 11 列逐字段一致）

`lb_id, pool, display_name, display_group, domain, format, metric, units, messages, task, metadata`

- `messages`：三条，角色 system / user / assistant
- `pool` / `task`：小写 snake_case slug，**`task` 必须等于 `pool`**（官方语义，不是 TB 编号）
- `metadata`：JSON 字符串，含 `source`、`sample`/`samples`、`label`/`answer_label`、`species`、`format`

### 2.4 特征表示

53 基因肌腱 panel（`src/process_visium.PANEL`）→ 每个数据集内逐基因 z-score → 渲染成一行
`ACAN: +0.42, ASPN: -0.09, ...`。**同一任务内基因集严格一致**（`task_genes()` 取交集），
否则题面长度会泄漏样本来自哪个数据源。

---

## 3. 代码结构与职责

| 文件 | 职责 | 备注 |
|---|---|---|
| `src/promptfmt.py` | **唯一**题面渲染器，6 种格式 | 规则全部从官方 parquet 量化 |
| `src/build_v3.py` | **唯一**出题编译器，20 个任务函数 | 答案查表 + 字母/样本位置双轮转 |
| `src/validate_benchmark.py` | 10 类结构/公平性检查 | 有 hard 即非零退出 |
| `src/make_mini.py` | mini split，SHA1 定序分层 | 确定性 |
| `src/make_table1.py` | Table 1 + cl100k token 统计 | |
| `src/process_*.py` | 各数据源解析 → `processed/*.parquet` | |
| `src/map_gse236746.py` | ENST→symbol 映射，转录本 FPKM 聚合 | 本次新增 |
| `src/rebuild_190085.py` | 从原始 featureCounts 重建支架矩阵 | 29→52 基因 |
| `src/survey_*.py` | 数据源调研 | |

**不要**再新增"每个模块一个 build 脚本"的分裂写法——历史上 5 个脚本各写一套模板，导致格式不一致，已全部废弃。

---

## 4. 复现（4 条命令）

```bash
python src/build_v3.py              # output/tendonbench_v3.parquet      6,607 行
python src/validate_benchmark.py    # survey/BENCHMARK_QA.md             0 hard / 0 soft
python src/label_predictability.py  # survey/LABEL_SIGNAL.md             信号门槛
python src/source_confound_check.py # survey/SOURCE_CONFOUND.md          平台混淆审计
python src/make_mini.py             # output/tendonbench_v3_mini.parquet 371 行
python src/make_table1.py           # output/Table1_v3.md / table1_v3.csv
```

**发布前必须重跑** `label_predictability.py`：任何新任务若判为 "weak / none"，必须改设计或删除，
不得进入主榜。

---

## 5. 交付物

| 文件 | 内容 |
|---|---|
| `output/tendonbench_v3.parquet` | **冻结**：6,607 题，11 列（`049c15bb…`） |
| `output/tendonbench_v4.parquet` | **当前**：6,775 题 / 23 任务 / 2 域（`40f7c500…`） |
| `output/tendonbench_v3_mini.parquet` | 371 题，20 任务 |
| `output/composition_v3.csv` / `composition_v4.csv` | 各版任务构成 |
| `output/Table1_v3.md` / `table1_v3.csv` | 每任务 N + token 统计（v0.3） |
| `output/TendonBench_manuscript_v0.4.md` | **当前手稿**（v0.3 手稿为历史版本） |
| `survey/BENCHMARK_QA.md` / `BENCHMARK_QA_v4.md` | 两版结构校验报告（无模型分数） |
| `survey/EVAL_PROTOCOL.md` | 评测协议（19 任务宏平均、解析规则、泄漏审计） |
| `survey/LABEL_SIGNAL.md` / `LABEL_SIGNAL_v4.md` | 两版信号门槛（53 特征能否解题） |
| `survey/PROTEOMICS_LABELED_GATE.md` | 蛋白组 LFQ 信号门槛（含旧误判更正） |
| `survey/PROTEOMICS_PXD018212.md` | PXD018212 修复 + IFM/FM 信号门槛 |
| `survey/SOURCE_CONFOUND.md` | 多来源任务的平台混淆审计 |
| `survey/DATA_INVENTORY.md` / `NEW_DATA_ROUND2.md` | 数据盘点与新源复核 |
| `survey/STATUS_VS_PAPER_AND_NEXT.md` | 与论文逐维对比 |

**历史文件**（已加横幅，勿引用其数字）：`output/TendonBench_manuscript_v0.2.md`（447 题，已删）、
`output/TendonBench_v0.3_manuscript.md`（2026-11-22 旧稿，名字与当前 v0.3 无关）。

---

## 6. 关键设计决定（含踩过的坑）

1. **同一标签走多格式**：年龄同时出 regression(77) / ternary(438) / pairwise(900)；状态出 multiclass(65) + 同供体 pairwise(23)。
2. **配对必须交替样本位置**。初版"较老者/lesional 恒在 Sample B"，模型不看表达也能全对；现已奇偶交替，三个配对任务标签均 50/50。
3. **三元题的第三选项必须真能出现**。初版"Same age decade"从不正确，已改为按整十年判定（146×3）。
4. **伪重复**：GSE273566 对同一份 RNA 同时给 `_count` 与 `_fpkm`，初版当两个样本用（24 题只有 12 个生物学样本）；现只取 `_count`。
5. **题面基因数必须任务内一致**：不同数据源 panel 覆盖 48–53，混用时长度泄漏来源。
6. **不跨供体配对**：会引入年龄/性别混杂，只用同供体同部位。
7. **51–59 岁样本直接弃用**，不硬切 Aged 边界。
8. **信号门槛是硬约束**：结构校验只保证格式，不保证题目可做。已用传统 ML 检验过
   （`label_predictability.py`），四个任务因无法通过而重做或删除：
   TB-0001 平台混淆（拆分）、TB-0006 绝对年龄不可解（改年龄差）、TB-0011 四分类不可分（合并二分）、
   TB-0020 六题随机（删除）。**新增任务必须过同一道门槛。**

---

## 7. 已知限制（必须与结果一起报告）

1. **年龄轴只代表撕裂人群**：GSE180836 31 例均为肩袖撕裂手术，27–72 岁，无年龄匹配健康对照。
   TB-0006/0007/0017 是"撕裂肌腱中的年龄信号"，不是肌腱衰老曲线。
2. **空间仅一个胎儿供体**：6,273 spot 全来自 DEV16126（三张切片），不能外推到成人。
3. **TB-0013 对最大类截断**：肌肉 1,699→600，使多数类基线 0.48→0.26；肌腱 579、腱旁 543 全部使用。
4. **TB-0016 仅 10 题**且金标准来自同批数据组间差值，循环性强；TB-0020 仅 6 题（单题 16.7%）。
   二者均**不计入主榜宏平均**。
5. **TB-0018/0019 条件名来自列名**（GSE244543 的 GEO 记录只有统一描述），与 GSE190085 同样处理。
6. **鼠源 24 题**在 TB-0008，metadata 标 `species: Mouse`。
7. **题面比论文短 4.2 倍**（论文 3,075 token/题 vs 我们 733），因压成 53 基因 panel，**不能直接与论文成绩比较**。
8. GSE289694 是韧带非肌腱；GSE167226/55027/70853 需 RMA（本机无 R）；均未纳入。

---

## 8. 与论文的对照（一句话）

论文 25,457 题中 **19,972（78%）来自 NHANES 一个 4,206 人临床队列**；扣除后生物分子类合计 **5,485 题**。
本基准 6,607 题 = **论文非临床部分的 120%**，6 格式全覆盖、多出空间维度。差距来自领域数据可得性。

> **领域覆盖更正（2026-11-26 最终版）**：此前"肌腱无公开蛋白组"及"PRIDE 只有 raw、
> 需论文补充 LFQ"均为错误结论。PRIDE PXD029202 项目文件列表中本就有独立 LFQ 定量表
> `HF2_Junyu_Dialysates_LFQ_v2.xlsx`（带 Healthy/Injured × 结局分组标签），用它做信号门槛
> 四轴全过（bacc 0.79–0.91），据此 v0.4 新增蛋白组 3 任务 168 题。
> PXD018212 的 13 个 mztab 已从 PRIDE `generated/` 目录全部修复，IFM vs FM 轴 bacc 1.0
> strong（可出题，待建）；PXD071372 症状侧 vs 对侧 ≈ 随机且无 SDRF 时间标签，不出题。
> 人类肌腱**甲基化**确实无公开队列，是真正的数据可得性缺口。
> 详见 `survey/PROTEOMICS_LABELED_GATE.md`、`PROTEOMICS_PXD018212.md`。

---

## 9. 如果下一步要扩充，优先级

1. 全转录组题面变体（对齐论文 token 预算）——但会大幅拉高成本，需用户确认。
2. 补 GSE167226（19 例人 hamstring 芯片）——需装 R 做 RMA。
3. 补 GSE156753（9 例 iPSC 移植，1.2 GB）——需下载。
4. **不要再堆题**：现有 5,790 题每题都有可验证金标准，继续加只能靠重复题面或把噪声当标签。

---

## 10. 禁止事项

- ❌ 运行任何模型评分（除非用户明确解禁）。
- ❌ 引用 v0.2 的 447 题或 2026-11-22 旧稿的数字。
- ❌ 恢复"一个模块一个 build 脚本"的分裂结构。
- ❌ 删除 `.workbuddy/` 目录（项目数据）。
