# 家底盘点 · 与论文逐维对比 · 下一步方案（2026-11-24）

## 0. 一句话结论

**数据侧已经够了，缺的不是数据量，而是"按论文的方法把标签×格式编译成题"这一步。**
上一版 447 题是"一个样本一道题"的自创格式，已按用户指令全部删除。现在从零重建，
这次严格照论文的模板（题面排版、格式倍增、配对组合、metadata 溯源）。

---

## 1. 现有资料总账

### 1.1 数据（raw 4.2 GB / 131 个文件，processed 54 MB）

| 层 | 内容 | 规模 |
|---|---|---|
| 原始数据 | 24+ GEO accession、Zenodo Visium、CELLxGENE、PRIDE、HCA、ENA 调研 | 4.2 GB（已删 27 GB 残包） |
| bulk 矩阵 | `processed/extra/` 13 个数据集 | **233 样本，221 可用**（panel ≥51） |
| 顶层矩阵 | state(50)、cellxgene(23 供体假 bulk)、gse190085(48)、gse26051(46)、gse272888(43)、GSE291185(18)、GSE108933(6) | 234 样本 |
| 空间 | `visium_spot_panel.parquet` | **6,273 spot**，53/53 panel |
| 单细胞 | CELLxGENE 4 数据集 / 23 供体 / 180,062 核 | 已压成假 bulk |

### 1.2 已解析数据集按对比轴归类（这是出题的"标签来源"）

| 对比轴 | 数据集（样本数） | 人/鼠 |
|---|---|---|
| 四态 Neonatal/Mature/Aged/Pathological | GSE26051(46)、state(50)、cellxgene(23) | 人+鼠 |
| 退变性 vs 创伤性撕裂 | **GSE180836(31)** | 人 |
| 健康 vs 肌腱病 | **GSE293788(14)**、GSE190085(48，支架) | 人 |
| 有症状 vs 无症状 | **GSE298211(13)** | 人 |
| 纤维化（损伤后）vs 正常 | **GSE108933(6)** | 人 |
| 新生 vs 成年 | GSE291185(18)、GSE173770(12) | 人+鼠 |
| 力学加载/卸载 | GSE273566(40)、GSE291860(18) | 人+鼠 |
| 腱-芯片炎症 | GSE244543(24)、GSE246391(4) | 人 |
| 多组织对比 | GSE106292(35) | 人 |
| 韧带（非肌腱，需标注） | GSE289694(24) | 人 |
| 处理 vs 对照 | **GSE347153(6)**、GSE236746(6，ID未映射) | 人 |
| 空间分区/止点/腱旁 | Visium 6,273 spot | 人（胎儿） |

### 1.3 软件产物

- `src/` 47 个脚本：下载、解析、调研、建题、校验、基线全套都在；
  本轮新增 `survey_new_sources.py`、`process_new_datasets.py`、`promptfmt.py`、`validate_benchmark.py`。
- `output/` 已清空题目，只剩旧手稿（v0.2 等）和表格图——**手稿描述的是被删除的旧题，需重写**。
- `survey/` 9 份调研文档，含 CELLxGENE 全库扫描（确认人源肌腱恰好 4 个）、数据盘点、新源复核。

---

## 2. 与论文逐维对比

### 2.1 任务结构（论文 17 核心任务 / 25,457 题）

论文 = 6 个数据源家族 × 格式倍增。**25,457 的算术已被我逐项验证**：

| 数据源 | 底层样本 | 格式 | 出题数 |
|---|---:|---|---:|
| GEO DNAm | 500 | mc/pw/reg | 1,500 |
| GTEx | 900 | mc/pw | 1,800 |
| NHANES 临床 | 4,206 | 年龄×3 + 死亡×3 | 19,972 |
| Olink 蛋白 | **93** | mc/reg/pw | 1,801 |
| OpenGenes | 332 基因 | binary | 332 |
| SynergyAge | 26 基因对 | pw/reg | 52 |

关键洞察：**Olink 只有 93 个供体却出了 1,801 题**（93×2 + 1,615 个两两配对）。
题数 ≈ 样本数 × 格式数 + C(n,2) 配对采样。我们 221 个可用样本按此机制可达数千题。

### 2.2 六个维度逐项对照

| 维度 | 论文 | 我们 | 差距判定 |
|---|---|---|---|
| 题面格式 | 问题在前、选项单行 `A. x  B. y`、末尾 `Answer with one letter` | 旧版自创（组织→特征→问题），已删 | **已定位**，新渲染器 `promptfmt.py` 按论文排版写好 |
| format 种类 | binary/multiclass/ternary/pairwise/regression/generation | 旧版只有 3 种 | **核心缺口**：需补 regression、ternary、generation |
| 标签来源 | 元数据直接给（年龄、死亡、基因-衰老） | 元数据/列名/表达推导 | 相当，我们的更贴肌腱生物学 |
| 特征表示 | 全基因 profile / 选定蛋白 NPX | 53 基因 panel z-score | 相当，panel 是领域适配 |
| 溯源性 | metadata 存 source pointer | 我们有 barcode/sample/gsm | 相当，甚至更细 |
| 域覆盖 | 表观/转录/蛋白/临床/遗传 5 域 | 转录+空间；蛋白/代谢/表观空缺 | 领域数据可得性所限，非方法问题 |
| 题量 | 25,457 | 待建（预计 3,000–8,000） | 样本量为论文 1/20，但格式倍增后够用 |

### 2.3 论文有、我们无的具体格式（下一步要补的）

论文三种我们旧版没做好的格式，从官方题面看清楚：

1. **regression**：`Predict exact chronological age from ...`，答案为数字，`metric: mae`，`units: years`。
   → 我们可用 GSE180836 的 age(27–72)、state_meta 的 age 直接生成。
2. **ternary**：比较两份 profile，答 A older / B older / same decade（GTEx ternary 900 题）。
   → 我们的年龄数据可做。
3. **generation**：`Generate a list of differentially expressed genes for given tissue and age group`，
   metric jaccard。→ 我们的 53 panel 或全基因可做。
4. **pairwise 的正确做法**：不是固定 1 对，而是从 C(n,2) 里采样（Olink 93→1,615）。我们旧版配对太少。

---

## 3. 接下来做什么（建议按此顺序）

### 第一步：确定基准的设计规格（30 分钟决策，需用户拍板 1 个点）
- 沿用论文的 **6 格式**（binary/multiclass/ternary/pairwise/regression/generation）+ `units`/`metric` 字段；
- 每个模块 = 一个数据源家族（论文的"一个来源=一组任务"），我们的模块按数据库/对比轴划分；
- **需要用户决定**：年龄字段只有 GSE180836（31 例）和 state 部分样本有连续值，
  regression/ternary 用这两处够不够，还是只用 discrete 四态不做 age 回归？
  （我建议做，因为论文 5/17 任务是 age regression；没有年龄轴是可见的缺环。）

### 第二步：写唯一的出题编译器（不重复旧版错误）
- 用 `src/promptfmt.py` 统一渲染（已按论文排版写好，旧版 5 个脚本各写一套的格式问题不再出现）；
- 标签→答案查表，不手写；
- 用 `src/validate_benchmark.py` 校验（答案必须是实际选项、无重复题面、单 letter ≤70%）。

### 第三步：按对比轴批量建任务（预计 12–16 个任务）
- 四态多分类（state/GSE26051/GSE291185/cellxgene）
- 二分类×6（退变/创伤、健康/肌腱病、症状/无症状、纤维化、新生/成年、力学）
- 配对×6（同供体内配对优先，如旧版 TB-0002 的做法）
- 年龄回归 + ternary（GSE180836 + state）
- generation（差异基因列表，jaccard）
- 空间分区/止点/腱旁（Visium 6,273 spot，四分类 + 配对）
- scaffold（GSE190085，取向/直径）

### 第四步：手稿重写 + 表格 + 校验
- v0.3 手稿描述新题，不复用 v0.2（旧题已删）；
- 不跑分（用户硬约束），只报 majority-label floor。

---

## 4. 现在不该做的

- 不再补下载：NCBI FTP 可用但剩下的全是 CEL 芯片需 RMA（无 R）或与肌腱无关，
  投入产出比太低。数据侧 221 样本 + 6,273 spot 足够编译数千题。
- 不跑任何模型评分（用户明确"不要管跑分"）。
- 不复用 `output/TendonBench_manuscript_v0.2.md` 的题数/任务描述——它对应的是已删的旧题。

## 5. 风险与诚实披露（写进手稿）

- 年龄 regression 只能用 GSE180836（31 例，肩袖撕裂人群，年龄 27–72），
  不能宣称代表健康肌腱人群的衰老；
- 新生/四态标签多数来自小鼠（需 confound 标注）；
- Visium 是胎儿供体，与成人 bulk 不能直接合并建回归；
- GSE289694 是韧带不是肌腱，需明确标注或剔除。
