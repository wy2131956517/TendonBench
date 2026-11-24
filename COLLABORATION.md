# TendonBench 协作开发说明（COLLABORATION）

> 本文件写给**即将加入的协作者**：怎么拿到代码和数据、怎么复现、怎么贡献。
> 接手项目先读 `HANDOFF.md`，再看本文件。

---

## 1. 仓库里有什么、没有什么

| 内容 | 是否进 git | 说明 |
|---|---|---|
| `src/` 代码 | ✅ | 20 个脚本，核心交付 |
| `*.md` 文档 | ✅ | 手稿、交接、审计、协议 |
| `project_state.json` | ✅ | 机器可读状态 |
| `official/` | ✅ | 官方 LongevityBench mini parquet（6.7MB，仅参考） |
| `processed/` | ⚠️ 可选 | 50MB 处理好的矩阵；默认被 `.gitignore` 排除（由 `process_*.py` 生成）。若想 clone 后免下载 raw 直接复现，可从 `.gitignore` 去掉该行 |
| `raw/` | ❌ | 4.2GB 原始数据，不进 git |
| `.workbuddy/` | ❌ | 项目数据，勿删 |

## 2. 新手三步上手

```bash
# 1. 克隆仓库
git clone <仓库地址>
cd TendonBench

# 2. 建环境（Python 3.13）
conda create -n tendonbench python=3.13 -y
conda activate tendonbench
pip install pandas pyarrow scikit-learn anndata scanpy tiktoken requests

# 3. 复现题目（若 processed/ 在仓库里，直接可跑，无需 4.2GB 原始数据）
python src/build_v3.py            # 生成 6,607 题
python src/validate_benchmark.py  # 0 hard / 0 soft
python src/label_predictability.py # 信号门槛（19/19 通过）
```

## 3. 数据从哪来

- **processed/（50MB）**：处理好的矩阵。若仓库里没有，跑 `process_*.py` 重新生成，
  但需要先下载 `raw/`。
- **raw/（4.2GB）**：用项目里的下载脚本重新拉取（GEO FTP / CELLxGENE CDN / Zenodo / PRIDE），
  或从团队网盘/对象存储获取。**不要提交到 git。**

## 4. 贡献规范

1. **任何新任务必须先过信号门槛**：`python src/label_predictability.py`。
   判 `weak/none` 的任务改设计或删除，不得提交。
2. **不要新增 build 脚本**：出题只改 `src/build_v3.py`；题面只改 `src/promptfmt.py`。
3. **数字一律由脚本从 parquet 现算**，不要手写进文档。
4. **不跑 LLM 评分**（用户硬约束，除非用户解禁）。
5. 提交信息用英文或中文均可，说明"改了什么、为什么"。

## 5. 分支与评审

- `main` 保护分支，直接 push 需评审。
- 功能分支命名：`feat/<任务名>`、`fix/<问题>`。
- 提 PR 时附上 `label_predictability.py` 和 `validate_benchmark.py` 的输出。
