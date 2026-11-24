# TendonBench 与 LongevityBench 逐字段对标审计（2026-11-24）

本文件记录一次**全面对标**：把官方 `longebench_mini.parquet`（728 行 / 17 任务）与
README 逐字段拆开，对照 TendonBench v0.3，列出差异并修复。结论先行：**结构层已对齐，
本轮修掉 3 处真实差异，其余为数据域的客观限制（已在文档中声明）。**

---

## 1. schema 层（11 列）

| 列 | 官方 | 我方 | 结论 |
|---|---|---|---|
| `lb_id` | `LB-0002` 三位编号 | `TB-0001` | ✅ 同风格 |
| `pool` | snake_case slug | snake_case slug | ✅ |
| `display_name` | `NHANES Age / Multiclass` | `Tendon State / Multiclass` | ✅ 同风格 |
| `display_group` | `NHANES Age`（源+轴） | `Tendon State`（轴） | ✅ 语义等价 |
| `domain` | 5 域之一 | 全部 `transcriptomics` | ⚠️ 客观限制，已声明 |
| `format` | 6 种 | 6 种 | ✅ 全覆盖 |
| `metric` | accuracy / mae / jaccard | 三者 | ✅ |
| `units` | years/months/days/percent/null | years/um/null | ✅ `um` 是孔径物理单位，合理扩展 |
| `task` | slug，**允许变体后缀**（90.25% = pool） | slug | ✅ |
| `messages` | 3 条 | 3 条 | ✅ |
| `metadata` | JSON | JSON | ✅（见 §2） |

## 2. metadata 层（本轮修复 3 处）

官方 metadata 只有 **4 个键**：

```
follow_up        — 人类可读金标准，每行必有（如 "Participant A (SEQN 8359): 30 years old..."）
source_config    — 来源 config 名（"benchmark"）
source_lb_id     — 来源任务 id
source_index     — 来源行索引
```

| 差异 | 修复前 | 修复后 |
|---|---|---|
| `follow_up` 缺失 | metadata 无 follow_up，读者无法直接审计金标准 | **每行自动生成**（`promptfmt.follow_up`，从结构化字段派生，不手写） |
| 溯源三元组缺失 | 无 | 加 `source_config="benchmark"`、`source_lb_id=lb_id`、`source_index=全局行号` |
| `task==pool` 校验过严 | 硬性要求相等 | 官方 2/17 任务用变体后缀（`opengenes_expression_binary_masked`），放宽为 `task == pool or task.startswith(pool+"_")` |

保留我方**额外的**溯源字段（`source`/`sample`/`label`/`species`/`age`/`donor` 等），
它们比官方的 4 键更丰富，属于增强而非差异。

## 3. 题面层

| 项 | 官方 | 我方 | 结论 |
|---|---|---|---|
| system 一句话 | `...aging biology...` | `...tendon biology...` | ✅ 领域词替换正确 |
| 问题句位置 | 首行或首两行 | 首行 | ✅ |
| Options 单行 | 是 | 是 | ✅ |
| 特征段 | `header:\n` + 内联 `key: value, ...` | 同 | ✅ |
| 答案 | bare letter / bare number / 列表 | 同 | ✅ |
| 答案位置轮转 | 是（A=215/B=212 近 50/50） | 是 | ✅ |

## 4. 客观限制（已声明，非 bug）

1. **domain 仅 transcriptomics**：官方 5 域，肌腱领域无公开表观/蛋白/临床队列（表观只有需 RMA 的芯片，本机无 R）。
2. **题面短 4.2 倍**：53 基因 panel vs 官方全转录组（3,075 vs 733 token/题）。成绩不可直接与官方比较。
3. **任务组织**：官方 benchmark 17 + extra 8（ternary/generation 在 extra）；我方 6 格式并入一卷，评测协议已把 TB-0016 单列。
4. **题量**：6,607 vs 25,457，差距唯一来源是官方 NHANES 一个 4,206 人队列出 19,972 题；扣除非临床部分我方已是 120%。

## 5. 本轮改动清单

| 文件 | 改动 |
|---|---|
| `src/promptfmt.py` | `follow_up()` 重写，覆盖 pairwise（states/ages 双侧）与 regression |
| `src/build_v3.py` | `row()` 自动附加 follow_up + source_config/source_lb_id/source_index（全局计数器）；补 `import itertools` |
| `src/validate_benchmark.py` | 新增 follow_up 缺失 = hard；`task==pool` 放宽为"等于或为变体" |
| `README.md` | 加 CC-BY-NC-4.0 许可 + 领域覆盖说明 |
| `output/TendonBench_manuscript_v0.3.md` | §2.3 补 metadata 字段；新增 §11 许可、§12 任务组织差异 |

## 6. 验证结果（改动后重跑全流程）

- `build_v3.py` → 6,607 行 / 20 任务 / 12 组 / 6 格式
- `validate_benchmark.py` → **0 hard / 0 soft**
- `follow_up` 覆盖 6,607/6,607，`source_index` 唯一
- `label_predictability.py` → 19/19 通过（11 strong / 7 moderate / 1 regression）
- `source_confound_check.py` → 多来源任务无平台混淆
- 构建确定性：两次 SHA256 一致
