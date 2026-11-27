# TendonBench 交接文档（HANDOFF）

> **给下一个智能体**：这是你接手前的第一份读物。数据、代码、决策历史、踩过的坑、
> 未完成的事都在这里，**不需要重读聊天记录**。读完再看 `PROJECT_CONTEXT.md`（详细规格）
> 和 `survey/` 下的专项文档。
>
> 最后更新：**2026-11-27 15:00**（补 GitHub 状态、文件夹地图、全库调研结论）

---

## 0. 一句话现状

**TendonBench v0.4**：**6,775 题 / 23 任务 / 13 组 / 6 格式 / 15 数据源 / 2 域**
（转录组 6,607 + 蛋白组 168）。结构校验 **0 hard / 0 soft**；**22/22 可检验任务过信号门槛**；
构建确定性（v4 两次 SHA256 均为 `40f7c500…`）。**从未运行任何 LLM 评分**（用户硬约束）。

- 冻结基线 **v0.3**：6,607 题 / 20 任务，`output/tendonbench_v3.parquet`
- 当前版本 **v0.4**：`output/tendonbench_v4.parquet`，手稿 `output/TendonBench_manuscript_v0.4.md`
- **GitHub 私有仓库**：https://github.com/wy2131956517/TendonBench
- 项目目录：`E:\02_个人文档\Desktop\TendonBench\`（E 盘，符合用户"不装 C 盘"要求）

---

## 1. 项目是什么

对标英矽智能 **LongevityBench（Cell 2026，25,457 题 / 17 任务 / 5 域）** 的**肌腱领域** LLM 基准：
把公开肌腱数据编译成「有可验证金标准」的自然语言题，schema 与官方 parquet 逐字段对齐。
核心设计 = **一个数据源 → 一组任务 → 同一标签走多种格式**（multiclass / pairwise / regression /
ternary / binary / generation）。

---

## 2. 用户是谁、硬约束（必须遵守）

用户：王誉，浙大海宁-爱丁堡联培生物医学博二，方向肌腱再生。

- **硬约束 1：不跑分**。用户多次批评"题都没有你跑什么分"。评测脚本可以写，不能运行模型，
  除非明确解禁。
- **硬约束 2：题型严格学官方**，不自创格式。模板量化写死在 `src/promptfmt.py`。
- **硬约束 3：不微调**，用现成 LLM 当主 Agent。
- **硬约束 4：软件/数据装 E 盘**（本机无 D 盘），不装 C 盘根目录；E 盘也要整洁。
- **用户风格**：会质疑想当然（戳穿过：猜错文件名、数据闲置、说"没有蛋白组"其实有、
  说"库扫全了"其实漏 13 个库）。要**诚实、结构化、先给结论**，不要粉饰。

---

## 3. 版本演进（为什么是现在这样）

| 时间 | 事件 | 教训 |
|---|---|---|
| 早期 | 四态版 115 题 → 多模块 447 题（自创格式） | — |
| 11-24 | 用户令：按论文方法重建，删全部旧题 | 自创格式走不通 |
| 11-24 | v0.3：统一渲染器 + 单编译器，16 任务 → 1,059 题 | 5 个脚本各写一套模板是历史错误 |
| 11-24 | 用户"题太少" → Visium 6,273 spot 只用 500 → 扩容 5,736 | 数据闲置 = 收集没做透 |
| 11-24 | 加信号门槛 → 揪出 4 个致命问题 → 6,607 题冻结 | 结构校验 ≠ 题目可做 |
| 11-26 | 蛋白组域上线：PRIDE PXD029202 自带 LFQ 表（早期"只有 raw"是误判）→ 3 任务 168 题 → v0.4 | 想当然会反复犯错 |
| 11-26 | 六步流程按正确顺序重做一遍（先筛源后下载） | 旧错：先下载后筛，代价 27GB 残包 |
| 11-26 | 全库调研：33 库 / 13 个库层盲区 / 40+ 新编号 | 库确实没扫全 |

---

## 4. 当前数据家底

- `processed/`（约 50MB，**已进 git**）：15 个源的统一矩阵 + 元数据
  （GSE26051/180836/293788/298211/108933/273566/190085/106292/291185/173770/244543/236746、
  CELLxGENE ×4、Zenodo Visium、PRIDE LFQ）
- `raw/`（4.19GB，**不进 git**）：原始下载，含 `raw/pride/` 4 套蛋白组
- 空间：Visium **6,273 spot**，但只来自 **1 个胎儿供体** DEV16126
- 蛋白组：PXD029202 的 LFQ 表 `HF2_Junyu_Dialysates_LFQ_v2.xlsx`（27 对，带分组）
- PXD018212 的 13 个 mztab 已从 PRIDE `generated/` 修复，IFM vs FM 信号 strong（**尚未出题**）

---

## 5. 信号门槛（本项目最重要的方法论）

**结构校验只保证格式对，不保证题目可做。** 每任务必须过 `src/label_predictability.py`：
从题面解析出模型实际看到的 53 个 z 值 → 逻辑回归/随机森林 5 折 CV → 平衡准确率必须超过
`max(多数类, 随机+0.10)`。**这是传统 ML 质检，不是 LLM 跑分。**

它揪出过 4 个致命问题（都已修）：

| 问题 | 症状 | 修复 |
|---|---|---|
| 平台混淆 | TB-0001 汇总 0.608，按来源拆开 GSE26051 只有 0.401 | 拆成 TB-0001 + TB-0021 |
| 绝对年龄不可解 | TB-0006 回归 MAE 9.1 vs 常数 8.0 | 改配对年龄差（r=0.84） |
| 伪重复 | TB-0009 的 24 题只有 12 个生物学样本 | 只取 count，改 5 方案 |
| 位置泄漏 | 配对题答案恒在 Sample B | 奇偶交替 50/50 |

**铁律：新增任何任务，必须先过信号门槛，判 weak/none 就改设计或删除。**

---

## 6. 代码结构与复现

| 文件 | 职责 |
|---|---|
| `src/promptfmt.py` | **唯一**题面渲染器（6 格式，规则从官方 parquet 量化） |
| `src/build_v3.py` | v0.3 编译器（20 任务，答案查表 + 轮转） |
| `src/build_v4.py` | **当前**编译器（v3 + 蛋白组 3 任务 = 23 任务） |
| `src/validate_benchmark.py` | 结构校验（11 列 / 答案合法 / follow_up 必填） |
| `src/label_predictability.py` | **信号门槛**（传统 ML，非 LLM） |
| `src/source_confound_check.py` | 多来源任务的平台混淆审计 |
| `src/make_mini.py` / `make_table1.py` | mini split / Table 1 token 统计（仅 v3） |
| `src/process_*.py` | 各数据源解析 → `processed/*.parquet` |

**复现（v0.4）**：
```bash
PY=/c/Python314/python.exe                  # 或原 venv
$PY src/build_v4.py                         # output/tendonbench_v4.parquet  6,775 行
$PY src/validate_benchmark.py               # survey/BENCHMARK_QA_v4.md      0 hard/0 soft
$PY src/label_predictability.py             # survey/LABEL_SIGNAL_v4.md      22/22 通过
$PY src/source_confound_check.py            # survey/SOURCE_CONFOUND.md
```

**Python 环境（2026-11-27 实测）**：
- `/c/Python314/python.exe`：pandas 3.0.2、pyarrow 24、**sklearn 1.9.1**（本轮补装）→ 全部脚本可跑
- `E:\software\anacoda3\envs\tendonbench\Scripts\python.exe`：原 venv，仍在，py3.13
- 注意：WorkBuddy 自带 python 缺 pyarrow，**不能**跑 parquet 脚本

---

## 7. 文件夹地图（每个目录是什么）

```
TendonBench/
├── HANDOFF.md              ← 本文件，接手第一读物
├── PROJECT_CONTEXT.md      ← 项目规格 brief（早期版，部分数字过时，以本文件为准）
├── README.md               ← 对外简介
├── COLLABORATION.md         ← Git/多人协作说明（clone/push/PR、raw 共享方式）
├── .gitignore              ← 排除 raw/（4.19GB）和 .workbuddy/；processed/ 保留
│
├── src/                    ← 全部代码（约 50 个脚本）
│   ├── promptfmt.py        ← 唯一渲染器（不要另写模板）
│   ├── build_v3.py / build_v4.py  ← 编译器
│   ├── validate_benchmark.py / label_predictability.py / source_confound_check.py
│   └── process_*.py / survey_*.py / dl_*.py  ← 处理、调研、下载器
│
├── processed/              ← 统一矩阵（50MB，已进 git，clone 即可复现）
│   └── extra/              ← 补充数据集的矩阵（GSE106292/173770/180836/…）
│
├── raw/                    ← 原始数据 4.19GB（不进 git）
│   ├── cellxgene/ 2222MB   ← 4 个 h5ad
│   ├── zenodo/ 567MB       ← Visium
│   ├── geo/ 161MB          ← GSE 原始包
│   ├── pride/ 55MB         ← 4 套蛋白组
│   └── *.gz / *.xlsx       ← 根目录 27 个文件 586MB
│
├── output/                 ← 交付物
│   ├── tendonbench_v3.parquet      ← 冻结基线 6,607 题
│   ├── tendonbench_v4.parquet      ← **当前版本 6,775 题**
│   ├── tendonbench_v3_mini.parquet ← 371 题 mini
│   ├── TendonBench_manuscript_v0.4.md ← 当前手稿
│   ├── composition_v4.csv / Table1_v3.md
│   └── *.md（旧手稿 v0.2/v0.3，数字已过时，勿引用）
│
├── survey/                 ← 所有调研/质检报告（23 份 md）
│   ├── BENCHMARK_QA_v4.md / LABEL_SIGNAL_v4.md  ← 当前质检结果
│   ├── SOURCE_DATABASE_SURVEY.md  ← **33 库全库调研 + 漏项分级**（本轮新增）
│   ├── STEP1_SOURCE_SELECTION.md / STEP2_STEP3_… / STEP4_STEP5_STEP6_…  ← 六步重做记录
│   ├── PROTEOMICS_*.md     ← 蛋白组复核（含"LFQ 表其实在"的更正）
│   ├── EVAL_PROTOCOL.md    ← 评测协议（宏平均 19 任务，generation 单列）
│   └── DATA_TRIAGE.md / CELLXGENE_FULLSCAN.md / ALIGNMENT_AUDIT.md …
│
├── official/               ← 官方 LongevityBench 参考（README + 728 题 mini）
├── presentation/           ← 26 页学术汇报 PPT + DESIGN.md + slides/
└── .workbuddy/             ← 项目数据，**不要删**
```

---

## 8. GitHub 与协作

- **仓库**：https://github.com/wy2131956517/TendonBench（**私有**）
- **分支**：`main`，未开分支保护（AI 可直推；真人建议走分支 + PR）
- **remote**：`origin` 已配置
- **当前同步状态（2026-11-27 核对）**：本地 `main` 比 `origin/main` **ahead 2**
  （`5a09baf` 可续传下载器、`625376b` E-MTAB-2449 元数据），另有未提交的调研文档
- **协作方式**：Settings → Collaborators 加人（私有仓库不用 fork）；对方
  `git clone` → `git checkout -b feat/xxx` → PR
- **raw 不进 git**：4.19GB，用网盘共享；`processed/`（50MB）已在仓库，clone 后可直接复现
- **`.git` 体积**：约 58MB

---

## 9. 全库调研结论（2026-11-26，详见 `survey/SOURCE_DATABASE_SURVEY.md`）

此前只扫了 9 个库，实际梳理出 **33 个库/门户**，其中 **13 个此前完全没扫、且确有肌腱数据**：

| 盲区 | 关键内容 |
|---|---|
| **NGDC GSA-Human / GSA(CRA) / OMIX** | 浙大团队一家 6 个编号（HRA001687/002325/006534/008281/008332、CRA014406） |
| **HCA Data Portal** | 6 个 tendon 项目（含 iPSC-tenocyte、Tabula Sapiens 30,746 tendon cell） |
| **dbGaP / EGA** | phs004076（人肌腱瘢痕 scRNA）、EGAS50000001454、EGAS00001003234，均受控 |
| **ArrayExpress/BioStudies** | 6 个 E-MTAB（此前只知 E-MTAB-2449） |
| **ENA / BioProject / SRA** | 一批 PRJNA/ERP 编号 |
| **STOmicsDB** | STDS0000171（小鼠 FDL 肌腱 Visium，8,465 spot） |
| **iProX（IPX 编号）** | PXD056585/IPX0009851000 等 |
| **Dryad / Figshare / Dataverse** | 人 LHBT Kallisto 矩阵、力学数据 |
| **OmicsDI** | 跨库检索层 |

**新发现 ≥40 个独立编号**，已用官方 API 核实 30+（18 个 GSE、5 个 PXD、6 个 E-MTAB、
dbGaP/NGDC 页面）。旧结论修正：
- 「PRIDE 仅 4–5 项有定量、无标签」→ 至少 5 个新 PXD 带病例/对照标签；
  但 PXD006466 实测只有 2 个 `.mzid.gz`、**无 LFQ 矩阵**（仍要从 RAW 重跑）
- 「人肌腱甲基化完全不存在」→ 有 10v10 候选基因焦磷酸测序，但**无全表观组公共矩阵**
- 「CELLxGENE 人肌腱 4 个 / spatial 0」→ 官方 API 复核**仍成立**

**本轮下载全部受阻（重要，别重复踩）**：本机稳定能访问 PRIDE API / E-utilities /
BioStudies 元数据 / NGDC OMIX 页；但 `ftp.ebi.ac.uk` 实测 **24KB/s + 截断**、
Zenodo API **403**、NCBI 网页 **reCAPTCHA**、Dryad API **401（需浏览器 token）**。
所以"补全"目前是**发现与核实完成、数据未落地**，raw/ 无残留。

---

## 10. 未完成的事（按优先级）

0. **GSE167226（最省力的补数据机会，优先）**：人腘绳肌腱 19 样本，**年轻 vs 老年**，
   是第二个独立衰老队列。**19 个 CEL + 19 个 rma.chp.gz 已在本地**
   （`raw/to_download/GSE167226/`，38MB），只卡在 R 的 affy 包。
   两条绕过路径：① 等 NCBI 恢复后下 `matrix/GSE167226_series_matrix.txt.gz`（几百 KB，含表达值）；
   ② 用 Python CEL 读取库自己做 RMA。**不需要**像 E-MTAB-2449 那样下 44GB fastq。
1. **E-MTAB-15400**（人 8 样本 snRNA，Control vs Exercise 标签干净）：换网络/Aspera 重下，
   压 53 panel → 供体级 pseudobulk → 过信号门槛 → 可出 8 题补新任务。
2. **动物空间 3 套**（GSE248646 大鼠髌腱 / GSE245097 鼠跟腱损伤 / GSE216214 鼠 FDL）：
   走 **E-utilities 拿 GSM 矩阵**，绕开网页 reCAPTCHA；可缓解"空间只有 1 供体"短板。
3. **Dryad x3ffbg80h**（628MB Kallisto 矩阵）：浏览器登录 Dryad 取 bearer token 后下载。
4. **NGDC 人源 HRA**（HRA006534 154 人 + 3 亚型、HRA008332 72 人、HRA002325 配对）：
   走 DAC 申请，短期不可用，写进 limitation。
5. **PXD018212 出题**（IFM vs FM bacc 1.0 strong）：需新建 build 任务，可作 v0.5。
6. **全基因题面变体**（可选）：当前 53 panel 使题面比论文短 4.2 倍，成绩不可直接比。
7. **评测脚本**（解禁后）：按 `survey/EVAL_PROTOCOL.md`，需用户提供 API key。**当前明确不做**。
8. **v0.4 mini / Table1 缺失**：只有 v3 的，v4 需补跑 `make_mini.py` / `make_table1.py`（要适配）。

---

## 11. 已知限制（结果里必须一起报告）

1. 年龄轴只代表肩袖撕裂人群（GSE180836 31 例 27–72 岁），非健康衰老曲线。
2. 空间仅一个胎儿供体（DEV16126），不能外推成人。
3. 鼠源 24 题（TB-0008），metadata 标 species。
4. TB-0016 仅 10 题且金标准循环性强；TB-0021 四态含 pooled 样本。
5. 人肌腱**甲基化无公开队列**（11 个候选全是鼠/大鼠/跨物种）。
6. 题面比论文短 4.2 倍（733 vs 3,075 token），成绩不可直接与官方比。
7. 蛋白组 168 题只来自 PXD029202 一个项目（27 对透析液），非组织蛋白组。

---

## 12. 关键对照（一句话）

论文 25,457 题中 19,972（78%）来自 NHANES 一个 4,206 人临床队列；扣除后生物分子类 5,485 题。
我们 **6,775 题 = 论文非临床部分的 124%**，6 格式全覆盖 + 多出空间维度与蛋白组域。
**差距只来自领域数据可得性，不是方法。**

---

## 13. 禁止事项

- ❌ 运行任何模型评分（除非用户明确解禁）
- ❌ 引用旧手稿数字（v0.2 的 447 题、`TendonBench_v0.3_manuscript.md` 的旧题）
- ❌ 恢复"一个模块一个 build 脚本"的分裂结构
- ❌ 新增任务不过信号门槛
- ❌ 想当然下结论（猜文件名、猜物种、说"没有"之前先查真实目录/官方 API）
- ❌ 删除 `.workbuddy/` 目录
- ❌ `git add -f raw/`（4.19GB，会让仓库爆掉）
