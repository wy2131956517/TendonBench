# TendonBench v0.4 — 一个按 LongevityBench 方法构建的肌腱生物学基准

**版本** v0.4 · 2026-11-26
**规模** 6,775 题 / 23 任务 / 13 任务组 / 6 种格式 / 15 个数据源 / **2 个域**（转录组 + 蛋白组）
**状态** 题目已构建并通过结构校验（0 hard / 0 soft）；**未运行任何模型评分**

> v0.2 描述的 447 题是按自创格式生成的，已按用户指令全部删除，不再引用。
> v0.3（6,607 题）已冻结，其 parquet 文件保持不变。v0.4 在其上**追加蛋白组域**
> 3 个任务（168 题），不改动任何既有题目。题面模板、格式体系、任务组织均对照
> LongevityBench 论文实测规则。

---

## 1. 为什么重建

v0.2 的三个问题：

1. **题面格式自创**——"组织背景 → 53 行长特征 → 问题"，与论文的"问题 → 单行 Options → 内联特征段"不一致，无法与已发表基准对照；
2. **格式覆盖不足**——只有 binary / multiclass / pairwise 三种，缺 regression、ternary、generation；
3. **题量来源单一**——基本是一样本一题，没有利用论文"同一标签 × 多格式"和"配对组合"的倍增机制。

v0.3 的每条规则都从官方 parquet（728 行 / 17 任务）量化得到，写死在 `src/promptfmt.py` 里，5 个建题脚本各自拼模板的情况被消除。

## 2. 方法：从数据到题目的编译链

### 2.1 六个步骤

1. **先定标签，后定题目。** 对每个数据源先问"哪一列是客观事实"。找不到就不出题。
2. **压缩到同一表示。** 取 53 基因肌腱 panel → 按数据集逐基因 z-score → 渲染成 `GENE: +0.42` 的内联段落。z-score 消除平台与绝对表达水平差异，使芯片、bulk RNA-seq、snRNA 假 bulk、Visium spot 共用同一模板。
3. **定预测单元与题量。** 单样本任务：一个样本一题；配对任务：从可用对子中按论文的做法抽样（GTEx 900 供体 → 900 对；Olink 93 供体 → 1,615 对）。
4. **同一标签走多格式。** 年龄标签同时产出 regression（77）、ternary（438）、pairwise（900）；状态标签同时产出 multiclass（65）和同供体 pairwise（23）。
5. **渲染题面。** 问题句 → 单行 `Options: A. x  B. y` → 特征段。regression 与 generation 无 Options 行。
6. **查表出答案 + 强制校验。** 答案由标签查表得到，字母位置与样本位置都由确定性轮转分配；随后跑 `src/validate_benchmark.py` 的 10 类检查。

### 2.2 标签的四条来源

| 来源 | 例子 | 任务 |
|---|---|---|
| **设计事实** | GSE190085 列名 `i01-Disease1-Aligned-300` | TB-0010 / TB-0011 |
| **结构化元数据** | GSE180836 的 `condition: Degenerative/Traumatic` | TB-0003 / TB-0006 / TB-0007 / TB-0017 |
| **确定性规则** | GSE26051：lesional→Pathological；年龄 ≤50→Mature；≥60→Aged | TB-0001 / TB-0002 |
| **表达推导**（唯一需要特殊说明的） | Visium spot 的解剖分区 | TB-0013～0015 |

### 2.3 信号门槛（signal gate）

**结构正确不等于题目可做。** 如果某个任务的标签与题面给出的 53 个 z 值无关，
那么无论模型多强都只能靠生物学先验猜，这类题不应该进入基准。

因此每个任务在发布前都要过一道门槛（`src/label_predictability.py`，**不涉及任何 LLM**）：
从已发布的题面文本里解析出模型实际看到的那 53 个特征，用逻辑回归与随机森林做
5 折交叉验证（N<25 时留一），取两者的较优平衡准确率，与"多数类"和"随机"两个基线比较。
配对任务用 A−B 差值向量；回归任务报 MAE 与常数预测基线；生成任务不适用。

判定：**strong** ≥ max(0.75, 随机+0.25)；**moderate** ≥ max(0.55, 随机+0.10)；否则判为无信号。

这道门槛直接改掉了三个任务：

| 任务 | 原设计 | 检验结果 | 处理后 |
|---|---|---|---|
| TB-0001 | 四态多分类（GSE26051 + CELLxGENE 合并，65 题） | 汇总 0.608 看似可用，但**按来源拆开后 GSE26051 只有 0.401**（= 多数类 0.40），CELLxGENE 0.725 → 汇总分是**平台识别**而非生物学 | 拆成两个单来源任务：TB-0001 改为 GSE26051 的 lesional/非 lesional 二分类（42 题，0.633）；另立 TB-0021 CELLxGENE 四态（23 题，0.725） |
| TB-0006 | 绝对年龄回归（单样本，77 题） | MAE 9.1 vs 常数 8.0，R² 为负；两个队列内部分别检验同样劣于常数 → **绝对年龄不在 53 基因里** | 改为**配对年龄差回归**（900 题，MAE 6.9 vs 常数 14.0，r = 0.84）——相对比较可解，绝对水平不可解 |
| TB-0011 | 孔径四分类（300/1000/2000/4000 um，48 题） | 0.333 vs 随机 0.25 → 相邻孔径不可分 | 改为**小孔 vs 大孔**二分类（48 题，0.771） |
| TB-0020 | 糖尿病状态二分类（6 题） | 0.500 = 随机，且仅 6 题 | **删除**（数据已映射并留档，见 `survey/LABEL_SIGNAL.md`） |

v0.3 的 19 个可检验任务中：**11 个 strong、7 个 moderate、1 个回归达标**，无弱任务。
v0.4 追加的 3 个蛋白组任务基于同一门槛在**题面文本**上复核（题面只给 53 蛋白 z 值，
比样本级全特征更严格）：TB-0022 0.893 strong、TB-0023 0.643 moderate、
TB-0024 0.607 moderate，均高于多数类基线；至此 **22 个可检验任务全部过门槛**
（`survey/LABEL_SIGNAL_v4.md`）。
另有 `src/source_confound_check.py` 专门审计多来源任务：按来源分别重算，
若组内分数崩到随机，则说明汇总分来自平台识别。当前 TB-0004/0007/0008/0017 的组内分数与汇总一致，无混淆。

### 2.4 蛋白组域的引入（v0.4 新增）

v0.3 只覆盖转录组一个域。v0.4 补入蛋白组域，数据来自 PRIDE **PXD029202**
（ Chen J et al., *Front Immunol* 2023 14:1225957 与 *Cell Mol Life Sci* 2023 80:128）。
该研究对急性跟腱断裂患者取材的透析液做 label-free 定量，按 1 年 ATRS 结局分为
`Healthy / Injured`（取材侧）与 `ATRS <70 / >90`（结局组）四类，每类 14 个样本。

**一处需要公开更正的判断。** 早期调研（`survey/PROTEOMICS_REVIEW.md`）认为
"PRIDE 只提供未归一化的 raw intensity，必须另找论文补充 LFQ 表"，并用 MaxQuant
的 `proteinGroups.txt` 把列名中的 `DX/SN` 解释为配对侧别，得到 bacc 0.44（≈随机），
据此判定该数据"无信号"。v0.4 核实后发现两点：① PRIDE 项目文件列表中本就有独立定量表
`HF2_Junyu_Dialysates_LFQ_v2.xlsx`（Proteome Discoverer，1,891 蛋白 × 56 样本，含样本级
分组标签）；② `proteinGroups.txt` 的 LFQ 列与这张表是两套流程，前者不含分组标签，
`DX/SN` 也不是所求的结局轴。用带标签的独立表重跑同一套信号门槛后，四个轴均过门槛：
`Injured vs Healthy` bacc 0.875、结局 `>90 vs <70` 0.911、伤侧内 0.857、健康侧内 0.786
（`survey/PROTEOMICS_LABELED_GATE.md`）。因此"肌腱领域无有信号蛋白组数据"的旧结论被推翻。

蛋白组题面沿用同一渲染规则：取 53 个高方差蛋白，按样本做 z-score，渲染为
`GENE: +0.42` 的内联段落。这样蛋白组与转录组题面在格式、长度、答案轮转上完全同构，
唯一区别是 `domain=proteomics`。金的标签来自数据表内的分组列，不手写；
`build_v3.py` 的冻结产物不变，新增题由独立模块 `src/build_proteomics.py` 生成，
`src/build_v4.py` 复用 v0.3 全部 builder 后再追加这 3 个任务。

## 3. 任务矩阵（23 个任务）

| 任务 | 名称 | 格式 | 指标 | 单位 | N | 数据源 |
|---|---|---|---|---:|---|---|
| TB-0001 | Tendon Lesional Status / Binary | binary | accuracy | — | 42 | GSE26051 |
| TB-0002 | Tendon State / Pairwise (within-donor) | pairwise | accuracy | — | 23 | GSE26051 |
| TB-0003 | Rotator Cuff Tear / Binary | binary | accuracy | — | 31 | GSE180836 |
| TB-0004 | Tendinopathy / Binary | binary | accuracy | — | 20 | GSE293788 + GSE108933 |
| TB-0005 | Symptom Status / Binary | binary | accuracy | — | 13 | GSE298211 |
| TB-0006 | Tendon Age Difference / Regression | regression | mae | years | 900 | GSE180836 + GSE26051 |
| TB-0007 | Tendon Age / Ternary | ternary | accuracy | years | 438 | GSE180836 |
| TB-0008 | Developmental Stage / Binary | binary | accuracy | — | 24 | GSE291185 + GSE173770 |
| TB-0009 | Loading Regimen / Multiclass | multiclass | accuracy | — | 18 | GSE273566 |
| TB-0010 | Scaffold Alignment / Binary | binary | accuracy | — | 48 | GSE190085 |
| TB-0011 | Scaffold Pore Size / Binary | binary | accuracy | um | 48 | GSE190085 |
| TB-0012 | Tissue Identity / Multiclass | multiclass | accuracy | — | 26 | GSE106292 |
| TB-0013 | Spatial Compartment / Multiclass | multiclass | accuracy | — | 2,322 | Visium |
| TB-0014 | Enthesis / Binary | binary | accuracy | — | 1,158 | Visium |
| TB-0015 | Tendon vs Paratenon / Pairwise | pairwise | accuracy | — | 515 | Visium |
| TB-0016 | Marker Gene Generation / Generation | generation | jaccard | — | 10 | 5 个对比轴 |
| TB-0017 | Tendon Age / Pairwise | pairwise | accuracy | years | 900 | GSE180836 + GSE26051 |
| TB-0018 | Tendon-on-Chip Treatment / Multiclass | multiclass | accuracy | — | 24 | GSE244543 |
| TB-0019 | Endothelial Co-culture / Binary | binary | accuracy | — | 24 | GSE244543 |
| TB-0021 | Tendon State (snRNA) / Multiclass | multiclass | accuracy | — | 23 | CELLxGENE |
| TB-0022 | Dialysate Injury Status / Binary | binary | accuracy | — | 56 | PXD029202（蛋白组） |
| TB-0023 | Healing Outcome Group / Binary | binary | accuracy | — | 56 | PXD029202（蛋白组） |
| TB-0024 | Dialysate Injury & Outcome / Multiclass | multiclass | accuracy | — | 56 | PXD029202（蛋白组） |

格式分布：multiclass 2,469 · pairwise 1,438 · binary 1,520 · regression 900 · ternary 438 · generation 10。
物种：人源 6,751 / 鼠源 24。
域：转录组 6,607 / 蛋白组 168。
数据源：Visium 3,995 · GSE180836 633 · GSE26051 421 · 混合配对 459 · GSE190085 96 · GSE244543 48 · PXD029202 168 · GSE106292 26 · GSE291185 20 · GSE273566 18 · GSE293788 16 · GSE298211 15 · GSE108933 8 · GSE173770 6 · CELLxGENE 23。

## 4. 题量从哪来（与论文同一套算术）

| 倍增方式 | 论文 | 本基准 |
|---|---|---|
| 单样本 × 多格式 | GTEx 900 供体 → multiclass 900 + pairwise 900 | 年龄 77 样本 → regression 77 + ternary 438 + pairwise 900 |
| 配对组合抽样 | Olink 93 供体 → 1,615 对 | Visium 同切片配对 515 对；年龄配对 900 对 |
| 空间 spot 级 | 论文无空间任务 | 6,273 spot → 3,995 题 |
| 小数据源保底 | SynergyAge 26 对 → 52 题 | Tissue Identity 26、Loading 18、Generation 10 |

**关键对照**：论文 25,457 题中 **19,972 题（78%）来自 NHANES 一个 4,206 人的临床队列**。
扣除该队列后，论文全部生物分子类任务合计 **5,485 题**。本基准 v0.3 的 6,607 题
**已超过论文全部非临床队列部分（120%）**；v0.4 追加蛋白组后为 6,775 题（124%），
且 6 种格式全覆盖、覆盖 2 个生物数据域。

## 5. 题面示例（真实输出）

### 5.1 multiclass（TB-0013）

```
This is one 55 um spot from a 10x Visium section of human foetal tendon. Which anatomical compartment does it most likely belong to? Answer with one letter.

Options: A. enthesis / fibrocartilage  B. skeletal muscle  C. loose connective tissue / paratenon  D. tendon proper

Spot expression (per-gene z-score, log-normalized counts):
ACAN: +0.42, ACTA1: -1.10, ...
```

答案 `A`，metadata 记 `{"section":"Dev16126_Ach_EnthMB_H","barcode":"AAACACCAATAACTGC-1","label":"enthesis / fibrocartilage","donor":"DEV16126"}`——可回溯到原始 spot。

### 5.2 regression（TB-0006）

```
Based on this tendon gene expression profile, estimate the donor's exact age. Answer in years.

Gene expression profile (53 tendon genes, per-gene z-score):
ACAN: +0.62, ASPN: +0.09, BGN: +1.04, ...
```

答案 `66`（无 Options 行，metric=mae，units=years）。

### 5.3 pairwise（TB-0017）

```
Two human tendon samples are shown. Which donor is older? Answer with one letter.

Options: A. Sample A is older  B. Sample B is older

Sample A:
ACAN: +0.31, ...

Sample B:
ACAN: -0.27, ...
```

900 题中"较老者"出现在 A/B 各 450 次，metadata 同时记录两侧真实年龄供审计。

### 5.4 ternary（TB-0007）

```
Two tendon samples are shown. Which donor is older, or are they in the same age decade? Answer with one letter.

Options: A. Sample A is older  B. Sample B is older  C. Same age decade
```

三类答案各 146 题，"same decade" 是真实可发生的答案。

## 6. 校验结果

`src/validate_benchmark.py` 对 v0.3 的 6,607 行与 v0.4 的 6,775 行分别做 10 类检查，
两版均为 **0 hard / 0 soft**（v4 报告见 `survey/BENCHMARK_QA_v4.md`）：

- 11 列 schema 与官方一致，除 `units` 外无空值
- 每个 `lb_id` 的 display_name / pool / format / domain / metric 唯一
- `task == pool`（官方语义，不是 TB 编号）
- 3 条消息，角色 system / user / assistant
- 选择题答案必为实际给出的字母；binary/pairwise=2 项、ternary=3 项、multiclass 2–6 项
- regression 答案为数字且无 Options 行；generation 为逗号分隔基因列表
- 无重复（任务, 题面）
- metadata 可解析且含 `source`、`follow_up`（人类可读金标准）与溯源三元组 `source_config`/`source_lb_id`/`source_index`
- **答案位置无偏斜**：选择题最高单字母占比 ≤ 50%

各任务的多数类基线（majority-label floor，仅统计标签，不跑模型）：

| 任务 | N | 多数类占比 | 说明 |
|---|---:|---:|---|
| TB-0001 | 65 | 0.400 | 四态分布不均（Pathological 26/65） |
| TB-0003 | 31 | 0.516 | 退变 15 / 创伤 16 |
| TB-0006 | 77 | MAE 8.0 | 常数预测（中位数）的 MAE |
| TB-0009 | 18 | 0.333 | 五种加载方案，static 最多 6 例 |
| TB-0012 | 26 | 0.500 | 软骨 13/26，其余四类各 3–6 |
| TB-0013 | 2,322 | 0.258 | 四分区近似平衡（最大类被截到 600） |

## 7. 构建过程中修掉的四个实质缺陷

这些不是格式问题，是会直接让基准失效的错误，均已在代码里修掉：

1. **伪重复（TB-0009）**：GSE273566 补充表对同一份 RNA 同时提供 `_count` 和 `_fpkm` 两列，初版把两者当成两个样本，24 题实际只有 12 个生物学样本。现只取 `_count`，并改用 5 种加载方案（static/MFR25/MFR50/UFR25/UFR50），18 个唯一样本。
2. **内容位置泄漏（TB-0002/0015/0017）**：初版"较老者 / lesional / 肌腱"永远排在 Sample B（或 A），模型不看表达也能全对。现按确定性奇偶交替放置，三任务的答案标签与字母分布均为 50/50。
3. **三元题退化（TB-0007）**：初版第三个选项"Same age decade"从不出现。改为按整十年判定后，三类各 146 题。
4. **题面基因数不一致**：不同数据源 panel 覆盖 48–53 不等，同一任务内长度不同会泄漏来源。新增 `task_genes()` 取任务内交集。

## 8. 已知限制（必须与结果一起报告）

1. **年龄回归不能用 GSE180836 代表健康肌腱衰老**：31 例均为肩袖撕裂手术人群，年龄 27–72，缺少年龄匹配的健康对照。TB-0006/0007/0017 衡量的是"撕裂人群中的年龄信号"，不是"肌腱衰老曲线"。
2. **TB-0007 的 ternary 按整十年判定**：61 与 66 岁判为"同十年"，59 与 61 岁判为"不同十年"。这符合题目设定，但不是生物学意义上的衰老差异。
3. **空间模块仅一个供体**：6,273 个 spot 全部来自 DEV16126（胎儿），三张切片。TB-0013～0015 衡量切片内分区判别，不能外推到成人肌腱。
4. **TB-0013 对最大类做了截断**：肌肉 1,699 个 spot 截到 600，使多数类基线从 0.48 降到 0.26；肌腱（579）与腱旁（543）全部使用。
5. **鼠源 24 题在 TB-0008**，metadata 已标 `species: Mouse`；不与人类任务混算。
6. **TB-0009 中 9 个样本的方案来自补充表列名**：GEO 只登记了 9 个样本（static/MFR25/MFR50），其余 9 个（Static_4-6、UFR25/50）只存在于补充表列名，metadata 用 `regimen_from` 区分。
7. **TB-0012 的组织标签极不平衡**：软骨 13/26，肌腱仅 3 例；多数类基线 0.5 偏高。
8. **TB-0016 只有 10 题**，金标准基因列表来自同一批数据的组间均值差，存在"用数据定义答案"的循环性；仅作格式覆盖。
9. **GSE289694 是韧带不是肌腱**、**GSE236746 的 ENST ID 未映射**，均未纳入。
10. **题面比论文短 4.4 倍**：论文平均 3,075 token/题（GTEx 单题 2.2 万），我们 696 token/题。
    原因是把全转录组压成 53 基因 panel。这降低了上下文负担，也意味着**不能直接与论文成绩比较**——
    同样的准确率，在本卷代表的生物学难度更高（信息更少）。若要严格对齐，需要另做一版全基因题面。
11. **cellxgene 的 pooled 样本**（DEV16171+DEV16135 合并）作为单个 Neonatal 样本使用，未拆分。
12. **TB-0018/0019 的条件名来自列名**：GSE244543 的 GEO 记录只给统一描述，8 种条件（EC × CTRL/ECM/ECM+TGFβ1/RAPA）
    由列名解析而来，与 GSE190085 的处理方式相同。TB-0019 与 TB-0018 共用同一批 24 个样本，属于同一数据两种问法。
13. **GSE236746（糖尿病状态）已映射但未纳入**：ENST→symbol 映射率 74%，panel 53/53，
    但 6 个样本的信号等于随机（0.500），故不建题；映射脚本与矩阵保留备查。
14. **信号门槛只界定"特征层可解性"**：强分不等于 LLM 会做得好（模型可能依赖 panel 之外的先验），
    弱分也不等于 LLM 必然失败。它是必要非充分条件，用来剔除"连线性模型都做不到"的题。
15. **TB-0006 与 TB-0017 共用同一批 900 个配对**，只是问法不同（差多少岁 / 谁更老），
    与论文在 GTEx 上同时出 multiclass 与 pairwise 的做法一致。
16. **蛋白组域仅 PXD029202 一个来源**，56 个透析液样本、3 个任务共 168 题，规模远小于
    转录组；其标签是"取材侧 × 结局组"，反映的是跟腱断裂愈合的蛋白组信号，
    不能外推为健康肌腱的蛋白组衰老图谱。
17. **蛋白组题面同样压成 53 蛋白 panel**，与转录组一样牺牲了全蛋白组信息；
    用独立 LFQ 表而非 `proteinGroups.txt` 是本域结论成立的前提（见 §2.4）。
18. **人类肌腱甲基化仍无公开队列**：11 个候选仅见小鼠/大鼠/跨物种数据，
    故表观遗传域在 v0.4 仍为空——这与蛋白组不同，是真正的数据可得性缺口。

## 9. 与 LongevityBench 的对照

| 维度 | LongevityBench | TendonBench v0.4 |
|---|---|---|
| 题数 | 25,457 | 6,775（v0.3 冻结 6,607 + 蛋白组 168） |
| 非临床队列题数 | 5,485 | **6,775** |
| 任务数 | 17 | 23 |
| 数据源家族 | 6 | 15 |
| 格式 | 6 | 6（全覆盖） |
| 域 | 表观/转录/蛋白/临床/遗传 | **转录组（bulk + 空间）+ 蛋白组 = 2 域** |
| 最大单任务 N | 4,206（NHANES） | 2,322（Visium 分区） |
| 平均题面长度 | 3,075 token/题（全卷 78.3M） | 733 token/题（v0.3 统计；v0.4 增量同构） |
| 特征表示 | 全转录组/全蛋白组（数百至数千个特征） | 53 特征 panel 的 z-score（转录组基因 / 蛋白组蛋白） |
| 题面模板 | 问题→Options→特征 | 同（逐条对齐官方 parquet） |
| 答案生成 | 查表 | 查表 + 字母与样本位置双重轮转 |
| 校验 | 未公开 | 10 类自动检查，0 hard / 0 soft |

题数差距的唯一来源已量化：论文 19,972 题来自一个 4,206 人的临床队列（NHANES），
肌腱领域不存在同量级队列。**这是领域数据可得性的差异，不是收集或方法问题。**

## 10. 交付物与复现

```bash
# v0.3 冻结卷（保持原样，勿覆盖）
python src/build_v3.py              # output/tendonbench_v3.parquet（6,607 行）
python src/validate_benchmark.py    # 结构校验，非零退出即失败

# v0.4 卷 = 冻结 v0.3 + 蛋白组增量
python src/build_v4.py              # output/tendonbench_v4.parquet（6,775 行）
python src/proteomics_lfq_labeled_gate.py  # 蛋白组带标签信号门槛（不涉及 LLM）
# 结构与题面信号门槛报告见 survey/*_v4.md
```

| 产物 | 内容 |
|---|---|
| `output/tendonbench_v3.parquet` | **冻结**：6,607 题，11 列官方 schema（哈希 `049c15bb…`） |
| `output/tendonbench_v4.parquet` | 6,775 题 / 23 任务 / 2 域；两次构建哈希一致 `40f7c500…` |
| `output/composition_v3.csv` / `composition_v4.csv` | 各版每任务构成 |
| `output/tendonbench_v3_mini.parquet` | 371 题 / 20 任务，分层均衡，用于冒烟测试（v0.3） |
| `output/Table1_v3.md` / `table1_v3.csv` | 每任务 N 与 token 统计（v0.3） |
| `raw/pride/PXD029202/HF2_Junyu_Dialysates_LFQ_v2.xlsx` | 蛋白组独立 LFQ 定量表（带分组标签） |
| `survey/BENCHMARK_QA.md` / `BENCHMARK_QA_v4.md` | 两版结构校验报告（含多数类基线，无模型分数） |
| `survey/EVAL_PROTOCOL.md` | 评测协议：任务级宏平均、解析规则、分层报告、泄漏审计 |
| `survey/LABEL_SIGNAL.md` / `LABEL_SIGNAL_v4.md` | 两版题面级标签可预测性（不涉及 LLM） |
| `survey/PROTEOMICS_LABELED_GATE.md` | 蛋白组带标签信号门槛（含对早期误判的更正） |
| `survey/SOURCE_CONFOUND.md` | 多来源任务的平台混淆审计 |

依赖：`processed/` 下的矩阵与元数据（见 `survey/DATA_INVENTORY.md`、`survey/NEW_DATA_ROUND2.md`）。

### 10.1 题量分布带来的评测约束

空间三任务（TB-0013–0015）合计占 v0.3 全卷 **60.5%**、占 v0.4 全卷 **59.0%**，
其中 TB-0013 独占约 34.3%。
若按题数加权，排名将主要由空间分区能力决定。因此协议规定：

- **主指标 = 19 个任务的宏平均**（TB-0016 仅 10 题且金标准循环性较强，单列）；
- 同时报告微平均，并明确标注其为"空间加权"；
- 每任务必须同时给出随机基线与解析失败率。

全卷 prompt 共 4,845,319 个 cl100k token，平均每题 733 token；
`mini` 为 371 题，适合快速验证。

## 11. 许可

题目文本与代码按 **CC-BY-NC-4.0** 发布（与 LongevityBench 一致）。底层数据
（GEO / CELLxGENE / Zenodo / HCA）保留各自许可。

## 12. 与官方在任务组织上的一点差异

官方把 17 个核心任务放在 `benchmark` config，把 ternary 和 generation 放在 `extra`
（辅助分析，不进正式排名）。TendonBench 因规模较小，把 6 种格式统一放在一个卷里
（v0.3 为 20 任务、v0.4 为 23 任务），并在评测协议里单列 TB-0016（generation）不入主榜宏平均，
等价于官方的"核心 19 + 辅助 1"。`domain` 字段在 v0.4 覆盖 `transcriptomics` 与
`proteomics` 两域，对应官方 5 域中的 2 域；表观/临床/遗传三域因肌腱领域公开数据可得性
所限仍为空。

## 13. 声明

本版**未运行任何模型**，不报告任何模型分数。表中所有"基线"均为标签统计量（多数类占比、常数预测 MAE），不是模型表现。评分按用户要求留待后续。
