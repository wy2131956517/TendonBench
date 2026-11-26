# 历史脚本归档（v0.1 / v0.2 时代）

本目录存放 TendonBench 早期版本的 build / render / ml_baseline 脚本。它们**不属于当前复现链**，
仅为决策留档与可追溯性保留，请勿用于生成发布用的 parquet。

## 为什么归档

HANDOFF.md 记录：v0.2 时代"5 个脚本各写一套题面模板"导致格式不一致，是历史错误。
v0.3 起改为唯一渲染器 `promptfmt.py` + 唯一编译器 `build_v3.py`，v0.4 用 `build_v4.py`
复用 v0.3 builder 并追加蛋白组任务。以下脚本已被上述单一链路取代。

## 归档清单（均经检查：无任何当前脚本 import）

- 旧编译器：`build_bulk_questions.py`、`build_core.py`、`build_geneset_tasks.py`、
  `build_gse190085.py`、`build_modules.py`、`build_mouse_dev.py`、`build_protocol_tasks.py`、
  `build_scrna_module.py`、`build_state.py`、`build_visium_module.py`、`assemble.py`、
  `assemble_modules.py`
- 旧基线：`ml_baseline.py`、`ml_baseline_190085.py`、`ml_baseline_core.py`
- 旧表格渲染：`render_core_table.py`、`render_state_table.py`、`render_table.py`、`render_v3_table.py`

## 当前权威链（在 `src/` 根目录）

```
build_v4.py → (build_v3.py + build_proteomics.py) → promptfmt.py
            → validate_benchmark.py / label_predictability.py
数据解析：process_*.py    调研：survey_*.py    蛋白组门槛：proteomics_*.py
```

如需恢复某个历史脚本，直接移回 `src/` 根目录即可（它们内部用相对导入，路径不变则可运行）。
