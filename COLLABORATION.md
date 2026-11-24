# TendonBench 协作开发说明（COLLABORATION）

> 本文件写给**即将加入的协作者**：怎么拿到代码和数据、怎么复现、怎么贡献。
> 接手项目先读 `HANDOFF.md`，再看本文件。

---

## 0. 仓库地址与当前同步状态（2026-11-24 23:26）

- **远端**：https://github.com/wy2131956517/TendonBench （**私有**，main 分支）
- 本地 `origin` 已配置；当前 `HEAD = origin/main = 479d597`
- 已推送 2 个提交：`8cc3fce`（v0.3 冻结）、`479d597`（协作/数据说明）
- **你和我（AI）怎么协作**：你在这个项目目录继续对话即可。我改文件 → `git add/commit` → `git push`；
  你随时 `git pull` 就能看到改动。涉及推翻既有结论/删数据的操作，我会先问你。
- **你和真人协作者怎么协作**：见 §6；在 GitHub Settings → Collaborators 把对方加进来，
  对方 clone 后开分支、提 PR，你 review 后 merge。

---

## 1. 仓库里有什么、没有什么

| 内容 | 是否进 git | 说明 |
|---|---|---|
| `src/` 代码 | ✅ | 20 个脚本，核心交付 |
| `*.md` 文档 | ✅ | 手稿、交接、审计、协议 |
| `project_state.json` | ✅ | 机器可读状态 |
| `official/` | ✅ | 官方 LongevityBench mini parquet（6.7MB，仅参考） |
| `processed/` | ✅ | 44 个文件 / 50MB 处理好的矩阵，**已进 git**；clone 后免下载 raw 直接复现题目 |
| `raw/` | ❌ | **实测 4.19GB / 132 文件**，本地完整存在；因体积大被 `.gitignore` 排除，不进 git |
| `.workbuddy/` | ❌ | 项目数据，勿删 |

## 2. "不能同步修改，只能别人下载后改"——这是误解

Git **不是**"你传一份、别人下载一份、各改各的再也回不来"。它是**双向增量同步**：

| 动作 | 命令 | 效果 |
|---|---|---|
| 别人首次拿代码 | `git clone <url>` | 拿到当前快照（含 50MB `processed/`） |
| 别人改完传回 | `git push origin feat/xxx` | 改动进入**同一个远端仓库**，你能看到 |
| 你拿到别人的改动 | `git pull` | 别人改过的代码/文档进入你的本地目录 |
| 合并到主干 | 提 PR → 评审 → merge 到 `main` | 所有人 `git pull` 后拿到同一版本 |

- **不能"同时改同一行"**：两人同时改同一文件同一处会产生 conflict，需要人工选留；这是所有代码协作的常态，不是 GitHub 的缺陷。
- **`main` 目前未开 GitHub 分支保护**：因为 AI 助手需要直接 commit/push 同步；真人协作者按 §6 走分支 + PR。
  如果以后只让真人改、禁止直推，可在 GitHub Settings → Branches 里加保护规则。
- **如果你要的是"看到对方光标在动"那种实时共编**：代码用 VS Code Live Share / JetBrains 协作；文档用腾讯文档、石墨文档；表格用腾讯文档在线表格。但 4GB 的 raw 矩阵/parquet 本身不适合实时共编，**数据靠"共享一份 + 脚本复现"，代码/文档靠 Git + PR**——两者组合才是正解。

## 3. 新手三步上手

```bash
# 1. 克隆仓库
git clone <仓库地址>
cd TendonBench

# 2. 建环境（Python 3.13）
conda create -n tendonbench python=3.13 -y
conda activate tendonbench
pip install pandas pyarrow scikit-learn anndata scanpy tiktoken requests

# 3. 复现题目（processed/ 已在仓库里，无需 4.2GB 原始数据）
python src/build_v3.py            # 生成 6,607 题
python src/validate_benchmark.py  # 0 hard / 0 soft
python src/label_predictability.py # 信号门槛（19/19 通过）
```

## 4. 数据从哪来；为什么"我的原始数据这么少"

**先给结论：你的原始数据一点都不少，实测 `E:\02_个人文档\Desktop\TendonBench\raw\` = 4.19GB / 132 文件。**
看起来少，是因为 `.gitignore` 第 3 行的 `raw/` 让它**不进 git**：GitHub 网页端、别人 `git clone` 后的目录里都看不到它。这是故意的体积控制，不是数据丢失。

实测构成（给你和协作者核对用）：

| 子目录/文件 | 大小 | 内容 |
|---|---|---|
| `raw/cellxgene/` | 2,222 MB | CELLxGENE 单细胞（h5ad 等） |
| `raw/zenodo/` | 1,139 MB | Zenodo Visium 空间转录组 |
| `raw/geo/` | 161 MB | GEO 系列矩阵 |
| `raw/_tmp180836/` | 117 MB | GSE180836 临时下载 |
| `raw/pride/` | 54 MB | 4 个蛋白组数据集 |
| `raw/new/` | 12 MB | 新增小数据集 |
| `raw/*.gz/.xlsx/.tar`（根目录 27 个文件） | 586 MB | GSE26051/190085/236746/244543 等 |

**"单细胞不是很大吗？"——是的，2.22GB 就是最大的一块（占 raw 53%）：**

- 实测 4 个 h5ad：`cellxgene_achilles_healthy` 1,072 MB、`cellxgene_foetal` 762 MB、
  `cellxgene_quadriceps_rupture` 302 MB、`cellxgene_hamstring_healthy` 86 MB；合计 **180,062 个细胞核 / 23 供体**。
- **没有更大是因为只下"人肌腱"**：全库扫描 408 collection / 2,299 dataset 后确认人肌腱恰好 4 个
  （见 `survey/CELLXGENE_AUDIT.md`），664 个 spatial 数据集中 0 个肌腱。全库搬运既无关也浪费。
- **被压小的是 `processed/`**：单细胞已 collapse 成供体级 pseudobulk（3.5MB parquet）。
  这是方法学要求（180,062 个核 ≠ 180,062 个独立样本，否则伪重复），不是数据丢失。
- **历史上删过 27GB 残包**（`survey/STATUS_VS_PAPER_AND_NEXT.md`）：GSE317327 3.3GB 与 CELLxGENE 胎儿图谱
  同源重复；GSE315470 Xenium 23.7GB 后置。若需要，可另下 Xenium，但它不新增"供体"级标签轴。

**怎么把 raw 给协作者（三选一）：**

1. **网盘/对象存储（推荐）**：把整个 `raw/` 同步到腾讯微云 / OneDrive / 百度网盘 / COS 共享文件夹，
   对方下载后放到 `E:\...\TendonBench\raw\` 即可；`processed/` 已在 git 里，不下载 raw 也能直接复现题目。
2. **下载脚本重建**：用项目里的 GEO FTP / CELLxGENE CDN / Zenodo / PRIDE 链接重新拉（慢，且部分链接会变）。
3. **Git LFS**（不推荐）：4.19GB 放进 LFS 会快速吃掉免费额度，且 clone 变慢；除非团队付费，否则用 1。

> 注意：**不要**把 raw 直接 `git add -f` 提交——仓库会膨胀到 GB 级，之后每次 clone 都拖 4GB。

## 5. 贡献规范

1. **任何新任务必须先过信号门槛**：`python src/label_predictability.py`。
   判 `weak/none` 的任务改设计或删除，不得提交。
2. **不要新增 build 脚本**：出题只改 `src/build_v3.py`；题面只改 `src/promptfmt.py`。
3. **数字一律由脚本从 parquet 现算**，不要手写进文档。
4. **不跑 LLM 评分**（用户硬约束，除非用户解禁）。
5. 提交信息用英文或中文均可，说明"改了什么、为什么"。

## 6. 两个人怎么一起做（标准流程）

**一次性设置（你做）**：GitHub 仓库页 → Settings → Collaborators → Add people → 输入对方 GitHub 用户名。
对方接受邀请后即可 push 分支（私有仓库不需要 fork）。

**对方（协作者）每次开工**：

```bash
git clone https://github.com/wy2131956517/TendonBench.git
cd TendonBench
git checkout main && git pull
git checkout -b feat/tb-0022        # 一个任务/一个改动 = 一个分支
# 改代码或文档……
python src/validate_benchmark.py    # 必须通过
python src/label_predictability.py  # 新任务必须过信号门槛
git add <改过的文件>
git commit -m "feat: add TB-0022 ..."
git push -u origin feat/tb-0022
# 去 GitHub 网页开 Pull Request → 你 review → merge
```

**你（仓库主人）收活**：

```bash
git checkout main && git pull        # 拿到别人 merge 的改动
# review PR 时重点看：是否动 promptfmt/build_v3、是否过信号门槛、是否跑分（禁止）
```

**约定**：

- **真人协作者**不直接 push `main`，所有改动走 PR；功能分支命名 `feat/<任务名>`、`fix/<问题>`。
  **我（AI）**经你授权后可直接 commit/push 到 `main`（目前未开分支保护）。
- 提 PR 时附上 `validate_benchmark.py`（0 hard / 0 soft）和 `label_predictability.py` 输出。
- 数据文件（raw）不进 git，走网盘；代码/文档/processed 走 Git。
- 我（AI）在本地直接改并通过 `git push` 同步；你看到新提交后 `git pull` 即可。
