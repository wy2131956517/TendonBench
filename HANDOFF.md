# TendonBench 交接文档（HANDOFF）

> **给下一个智能体**：本文件是你接手前的第一份读物。它把数据、代码、决策历史、踩过的坑、
> 未完成的事一次性讲清楚，你不需要重读聊天记录。读完本文件后，再看 `PROJECT_CONTEXT.md`
> （详细规格）和 `survey/` 下的各专项文档。
>
> 最后更新：2026-11-24 22:30

---

## 0. 一句话现状

**TendonBench v0.4**（当前）：**6,775 题 / 23 任务 / 13 任务组 / 6 格式 / 15 数据源 / 2 域**。
= 冻结的 v0.3（6,607 题 / 20 任务，SHA256 `049c15bb…`）+ 蛋白组 3 任务 168 题（TB-0022~0024）。
结构校验 **0 hard / 0 soft**；**22/22 可检验任务通过信号门槛**；构建确定性（v4 两次 `40f7c500…`）。
**从未运行任何 LLM 评分**（用户硬约束）。手稿 `output/TendonBench_manuscript_v0.4.md`。

> **2026-11-26 更新**：蛋白组域已上线。早期"PRIDE 只有 raw、需另找论文 LFQ 补充表"是误判——
> PRIDE PXD029202 项目本就有独立 LFQ 表 `HF2_Junyu_Dialysates_LFQ_v2.xlsx`（带分组标签），
> 用它信号门槛四轴全过（0.79–0.91），据此出题。PXD018212 的 13 个 mztab 也已从 PRIDE
> `generated/` 目录全部重下修复，IFM vs FM 轴 strong（可出题，尚未建）。详见 §7。

项目目录：`E:\02_个人文档\Desktop\TendonBench\`（不在 C 盘，符合用户"下载装 E 盘"要求）。

---

## 1. 项目是什么

对标英矽智能 **LongevityBench（Cell 2026, 25,457 题/17 任务/5 域）** 的**肌腱领域** LLM 基准：
把公开肌腱数据（转录组/空间）编译成"有可验证金标准"的自然语言题，schema 与官方 parquet
逐字段对齐。核心想法 = **一个数据源 → 一组任务 → 同一标签走多种格式（multiclass/pairwise/regression 等）**。

## 2. 用户是谁、要什么（必须遵守）

- **硬约束 1：不跑分**。用户多次批评"题都没有你跑什么分"。评测脚本可以写，但不能运行模型，除非用户明确解禁。
- **硬约束 2：题型严格学官方**，不自创格式。官方模板已量化写死在 `src/promptfmt.py`。
- **硬约束 3：不微调**，用现成 LLM 当主 Agent。
- **硬约束 4：软件/数据装 E 盘**（本机无 D 盘），不装 C 盘根目录；E 盘也要整洁。
- **用户风格**：会质疑你的想当然（三次戳穿我：猜错文件名、数据闲置、说"没有蛋白组"其实有）。
  要**诚实、结构化、先给结论**，不要粉饰。

## 3. 决策历史（为什么是现在这样，按时间）

| 时间 | 事件 | 教训 |
|---|---|---|
| 早期 | 四态版 115 题 → 多模块 447 题（自创"组织→特征→问题"格式） | — |
| 11-24 14:40 | 用户令：**按论文方法重新设计，删全部旧题** | 自创格式走不通 |
| 11-24 17:45 | v0.3 重建：统一渲染器 `promptfmt.py` + 单编译器 `build_v3.py`，16 任务 6 格式，1,059 题 | 5 个脚本各写一套模板是历史错误，已废弃 |
| 11-24 17:55 | 用户"题太少" → 发现 Visium 6,273 spot 只用 500 → 扩容 5,736 | 数据闲置 = 收集没做透 |
| 11-24 20:35 | 补腱-芯片 + 糖尿病 → 20 任务 5,790 | — |
| 11-24 21:10 | **加信号门槛**（见 §5）→ 揪出 4 个致命问题并修复 → 6,607 题 | 结构校验 ≠ 题目可做 |
| 11-24 21:30 | 全面对标官方 → 修 metadata 3 处 | follow_up 漏了 |
| 11-24 22:00 | 蛋白组复核 → 纠正"肌腱无蛋白组"错误 | 想当然会反复犯错 |

## 4. 当前数据家底

- `processed/`：14 个数据源的矩阵 + 元数据（GSE26051/180836/293788/298211/108933/273566/190085/106292/291185/173770/244543/236746、CELLxGENE、Zenodo Visium）
- `raw/`：原始下载（4.2 GB，131 文件）
- `raw/pride/`：**4 个蛋白组数据集（55 MB）**——见 §7 未完成事项
- 空间：Visium 6,273 spot（1 个胎儿供体 DEV16126）

## 5. 信号门槛（本项目最重要的方法论）

**结构校验只保证格式对，不保证题目可做。** 每任务必须过 `src/label_predictability.py`：
从题面解析出模型实际看到的 53 个 z 值 → 逻辑回归/随机森林 5 折 CV → 平衡准确率必须超过
`max(多数类, 随机+0.10)`。**这是传统 ML 质检，不是 LLM 跑分。**

它揪出过 4 个致命问题（都已修）：

| 问题 | 症状 | 修复 |
|---|---|---|
| 平台混淆 | TB-0001 汇总 0.608，但按来源拆开 GSE26051 只有 0.401（=多数类） | 拆成 TB-0001（GSE26051 二分类）+ TB-0021（CELLxGENE 四态） |
| 绝对年龄不可解 | TB-0006 回归 MAE 9.1 vs 常数 8.0，R²<0 | 改配对年龄差（r=0.84）——**年龄只在相对比较里可解** |
| 伪重复 | TB-0009 的 24 题只有 12 个生物学样本（count/fpkm 双列） | 只取 count，改 5 方案 |
| 内容位置泄漏 | 配对题答案恒在 Sample B | 奇偶交替 |

**铁律：新增任何任务，必须先过信号门槛，判 "weak/none" 就改设计或删除。**

## 6. 代码结构（不要重复造）

| 文件 | 职责 |
|---|---|
| `src/promptfmt.py` | **唯一**题面渲染器（6 格式，规则从官方 parquet 量化） |
| `src/build_v3.py` | **唯一**出题编译器（20 任务，答案查表+轮转） |
| `src/validate_benchmark.py` | 结构校验（11 列/答案合法/follow_up 必填） |
| `src/label_predictability.py` | **信号门槛**（传统 ML，非 LLM） |
| `src/source_confound_check.py` | 多来源任务的平台混淆审计 |
| `src/make_mini.py` / `make_table1.py` | mini split / Table 1 token 统计 |
| `src/process_*.py` | 各数据源解析 → `processed/*.parquet` |

**复现（6 条命令）**：
```bash
python src/build_v3.py              # output/tendonbench_v3.parquet      6,607 行
python src/validate_benchmark.py    # survey/BENCHMARK_QA.md             0 hard/0 soft
python src/label_predictability.py  # survey/LABEL_SIGNAL.md             信号门槛
python src/source_confound_check.py # survey/SOURCE_CONFOUND.md         平台混淆
python src/make_mini.py             # output/tendonbench_v3_mini.parquet 371 行
python src/make_table1.py           # output/Table1_v3.md               token 统计
```
环境：`E:\software\anacoda3\envs\tendonbench\Scripts\python.exe`（venv，py3.13，
pandas/pyarrow/sklearn/anndata/tiktoken/openpyxl齐全）。**注意**：该 env 的 python.exe 在
`Scripts\` 子目录下；workbuddy 自带 python 缺 pyarrow，跑 parquet 脚本必须用上面这个。

## 7. 未完成的事（按优先级）

**2026-11-26 已解决**：
- ✅ **补蛋白组域**：PRIDE 本就有独立 LFQ 表 `HF2_Junyu_Dialysates_LFQ_v2.xlsx`
  （"PRIDE 只有 raw、需论文补充 LFQ"是误判）。信号门槛四轴全过（0.79–0.91），
  已在 v0.4 出 3 任务 168 题（TB-0022~0024）。见 `survey/PROTEOMICS_LABELED_GATE.md`。
- ✅ **PXD018212 重下**：13 个 mztab 从 PRIDE `generated/` 目录全部修复（gzip 校验通过）。
  IFM vs FM 轴 bacc 1.0 strong、AT 内 IFM vs FM 1.0 strong；**尚未出题**（如需可另开 v0.5）。
  AT vs ATT weak/none，不出。见 `survey/PROTEOMICS_PXD018212.md`。

**仍阻塞 / 待用户决定**：
1. **PXD071372 时间轴**：PRIDE 文件列表无 SDRF，样本名数字是供体编号非时间；
   症状侧 vs 对侧实测 bacc 0.53/0.47 ≈ 随机（与论文一致）。**无时间标签，不出题**。
2. **全基因题面变体**（可选）：当前 53 特征 panel 使题面比论文短 4.2 倍（733 vs 3075 token），
   成绩不可直接比。要做一版全转录组题面需大量 token 预算 + 用户确认。
3. **评测脚本**（解禁后）：按 `survey/EVAL_PROTOCOL.md` 实现，19 任务宏平均，TB-0016 单列。
   需要用户提供 API key。**用户当前明确不做**。
4. **Xenium 多状态空间（GSE315470）**：后台计划任务不存在、23.69GB 未下载；
   此前调研结论"无候选同时满足多状态+空间"，投入产出比低，暂不推进。

## 8. 已知限制（结果里必须一起报告）

1. 年龄轴只代表肩袖撕裂人群（GSE180836 31 例 27-72 岁），非健康衰老曲线。
2. 空间仅一个胎儿供体（DEV16126），不能外推成人。
3. 鼠源 24 题（TB-0008），metadata 标 species。
4. TB-0016 仅 10 题且金标准循环性强，TB-0021 四态（CELLxGENE）含 pooled 样本。
5. 人类肌腱**甲基化确实无公开队列**（11 个候选全是小鼠/大鼠/跨物种）。
6. 题面比论文短 4.2 倍，成绩不可直接与官方比较。

## 9. 关键对照（一句话）

论文 25,457 题中 19,972（78%）来自 NHANES 一个 4,206 人临床队列；扣除后生物分子类 5,485 题。
我们 6,607 题 = 论文非临床部分的 **120%**，6 格式全覆盖 + 多出空间维度。
**差距只来自领域数据可得性，不是方法。**

## 10. 禁止事项

- ❌ 运行任何模型评分（除非用户明确解禁）
- ❌ 引用旧手稿数字（`TendonBench_manuscript_v0.2.md` 的 447 题、`TendonBench_v0.3_manuscript.md` 已删题）
- ❌ 恢复"一个模块一个 build 脚本"的分裂结构
- ❌ 新增任务不过信号门槛
- ❌ 想当然下结论（猜文件名、猜物种、说"没有"之前先查真实目录）
- ❌ 删除 `.workbuddy/` 目录（项目数据）
