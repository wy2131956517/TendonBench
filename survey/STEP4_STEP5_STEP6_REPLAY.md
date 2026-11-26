# 流程重做 · 第四~六步：任务矩阵 + 重编译 + 质检（2026-11-26）

> 按六步顺序重做的最终验证。本轮**真跑了编译器和全部质检脚本**，不是纸面推演。
> 结论：按正确顺序能从零重建出与冻结版**内容逐格一致**的 6,607 题。

---

## 第四步：任务 × 格式矩阵（已锁定）

20 任务 × 6 格式 × 12 组，编译器 `src/build_v3.py` 的 `BUILDERS` 列表写死。
其中 4 个任务是质检阶段**砍掉/改掉**后才定稿的（见第六步）：

| 原设计 | 质检发现 | 处置 |
|---|---|---|
| TB-0001 跨源病变二分类 | 平台混淆（不同 GEO 批次） | 拆成 GSE26051 lesional + CELLxGENE 四态 TB-0021 |
| TB-0006 绝对年龄回归 | 53 基因推不出绝对年龄 | 改**配对年龄差**回归（MAE 6.92 vs 常数 13.98） |
| TB-0009 count/fpkm 混用 | 伪重复 | 只取 `_count`，5 regimen / 18 唯一样本 |
| TB-0020 糖尿病队列 | 信号=随机（bacc 0.5） | 整任务删除，映射保留在 STEP1 淘汰表 |

---

## 第五步：重编译验证（本次实测）

```bash
python src/build_v3.py       # 备份冻结版后重跑
```

| 指标 | 冻结版 | 本次重编译 | 判定 |
|---|---|---|---|
| 行数 | 6,607 | 6,607 | ✅ |
| 任务 / 组 / 格式 | 20 / 12 / 6 | 20 / 12 / 6 | ✅ |
| 内容级 `DataFrame.equals` | — | **True** | ✅ 逐格一致 |
| parquet 字节哈希 | `049c15bb…` | `749ba321…` | ⚠️ 仅元数据时间戳不同 |

**哈希差异说明**：parquet 写入时记录了当前时间戳，所以字节哈希不同；
但 `pandas.equals()` 对全部 11 列 × 6,607 行逐格比对为 True——**题目内容完全复现**。
验证后已把冻结版拷回，工作区干净（哈希回到 `049c15bb…`）。

---

## 第六步：质检（本次实测重跑）

三个脚本全部重跑通过，结果与冻结报告一致（报告文件无 diff）：

| 检查 | 脚本 | 结果 |
|---|---|---|
| 结构校验 | `validate_benchmark.py` | HARD 0 / SOFT 0；answers 轮转 binary/pairwise 均 50/50 |
| 信号门槛 | `label_predictability.py` | 19/19 任务 ≥ moderate（11 strong / 7 moderate / 1 regression） |
| 来源混淆 | `source_confound_check.py` | 多源任务按源拆开重算，within-source 信号均在（如 TB-0017 0.939/0.955） |

环境备注：本机两个 Python 各缺一半依赖（Python314 有 pyarrow 缺 sklearn，
WorkBuddy Python 有 sklearn 缺 pyarrow）。本轮给 Python314 补装了 `scikit-learn 1.9.1`，
现在 `python src/label_predictability.py` 可直接跑通。

---

## 六步顺序重做总结

| 步骤 | 旧做法 | 本次按序重做 | 产物 |
|---|---|---|---|
| 1 选源 | 先定四态框架，广撒网下载 | 广扫 9 库 → 标签判据 → 16 入题/13 淘汰 | `STEP1_SOURCE_SELECTION.md` |
| 2 统一矩阵 | 下载后回头处理 | 核查 16 源矩阵齐全 | `STEP2_STEP3_*.md` |
| 3 统一表示 | 53 基因 panel | 核对 panel 定义与命中 51–53/53 | 同上 |
| 4 任务×格式 | 边做边加任务 | 20 任务矩阵锁定，4 个经质检修正 | 本文件 |
| 5 渲染编译 | 5 个脚本各写一套 | 单编译器重跑，内容逐格复现 | 本文件 |
| 6 质检 | 事后补做 | 三脚本重跑，19/19 通过 | 本文件 |

**一句话**：顺序修正后，每一步都可从零复现；题库本身无需改动——
错的不是题库内容，是**当初"先下载后筛选"的路径**。

---

## 复现命令（按顺序）

```bash
# 1 选源决策见 STEP1（无需下载未入选题的源）
# 2-3 矩阵与 panel 已在 processed/，clone 即得
python src/validate_benchmark.py      # 6 结构校验
python src/label_predictability.py    # 6 信号门槛
python src/source_confound_check.py   # 6 来源混淆
python src/build_v3.py                # 5 重编译（会覆盖 output，先备份冻结版）
```
