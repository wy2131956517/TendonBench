# CELLxGENE Discover 肌腱数据集穷尽审计

> 目的：回答「CELLxGENE 上是否漏掉了第 5、6 个肌腱数据集」
> 执行：`src/survey_cellxgene_full.py`（可重跑，结果完全可复现）
> 时间：2026-11-23 22:2x

---

## 0. 一句话结论

**没有漏。** 对 CELLxGENE Discover 全库 **408 个 collection / 2,299 个 dataset** 做三层匹配 + 原文全文兜底检索后，
人源肌腱数据集**恰好 4 个**（4 个 collection，各 1 个 dataset，全部已下载）。
并且全库 **664 个 spatial 数据集里，0 个是肌腱组织** —— 空转模块无法从 CELLxGENE 取得。

---

## 1. 方法与判据

### 1.1 数据源（全量，非采样）

| 端点 | 返回 |
|---|---|
| `GET /curation/v1/collections` | 408 collections（3.2 MB） |
| `GET /curation/v1/datasets` | 2,299 datasets（10.0 MB） |

原始响应已落盘：`survey/cellxgene/raw_collections.json`、`raw_datasets.json`，便于离线复核。

### 1.2 三层匹配（防漏设计）

单一 `tissue` 标签匹配会漏掉「tissue 被标成 connective tissue、但标题写了 tendon」的情况，因此做三层：

| 层 | 匹配对象 | 作用 |
|---|---|---|
| L1 | `dataset.tissue[].label` | 组织本体标签（UBERON） |
| L2 | `dataset.title` | 数据集标题 |
| L3 | `collection.name` + `collection.description` | 合集名与描述 |

### 1.3 词表分级（防假阳性）

- **STRICT（算肌腱本体）**：tendon / tenocyte / tenoblast / tendinopathy / tendinosis / tendinitis / achilles / enthesis / myotendinous / aponeurosis
- **WEAK（仅解剖学邻近，单独出现不算）**：calcaneal / patellar / quadriceps / rotator cuff / supraspinatus / flexor / extensor / hamstring / semitendinosus / tibialis / plantaris / popliteus / peroneus
- **ADJACENT（对照层）**：ligament / cruciate / meniscus / synovium / fascia / connective tissue

> 早期版本把 WEAK 词也当 STRICT，导致 4 条肌肉数据误判为肌腱（见 §4）。修正后 STRICT 命中数从 8 降到 4。

### 1.4 兜底全文检索

对 2,299 个 dataset 与 408 个 collection 的**完整 JSON 文本**做正则 `tendon|tenocyte|tendinopath|achilles|calcaneal|enthes` 扫描，
不依赖任何字段结构 —— 这是「穷尽性」的最后一道保险。

---

## 2. 结果：Tier A = 4 个人源肌腱数据集

| # | cells | donors | tissue | disease | assay | 来源合集 |
|---:|---:|---:|---|---|---|---|
| 1 | 91,859 | 8 | calcaneal tendon + tendon of quadriceps femoris | normal | 10x 3′ v3 | Single nucleus transcriptomic atlas of human foetal tendon |
| 2 | 64,862 | 5 | calcaneal tendon | normal | 10x 3′ v3 | Fibroblast specialisation across microanatomy…Achilles tendon |
| 3 | 12,808 | 6 | tendon of quadriceps femoris | injury + normal | 10x 3′ v3 | Exploring cellular changes in ruptured human quadriceps tendons |
| 4 | 10,533 | 4 | tendon of semitendinosus | normal | 10x 3′ v3 | Single nucleus and spatial transcriptomic profiling…hamstring |

**共 180,062 个细胞核 / 23 个供体**，全部为 `suspension_type = nucleus`。

### 2.1 关键结构事实

- 4 个 collection **各自只含 1 个 dataset**（`n_datasets_in_collection = 1`），没有「同合集里还有第二个肌腱文件」的情况。
- 全文检索命中的 collection 总数 = **4**，与 L1/L2 命中完全一致 —— 没有任何「tissue 标签泛化但描述提及肌腱」的漏网数据集（Tier A3 = 0）。
- WEAK 层额外命中 4 条，全部为肌肉数据（§4），排除后不影响结论。

### 2.2 四态覆盖（已处理为供体级伪 bulk：23 个样本）

| 状态 | 样本数 | 来源与年龄 |
|---|---:|---|
| Neonatal | 8 | 胎儿 13 / 18 / 21 孕周（含 1 个双供体合并文库） |
| Mature-healthy | 10 | Achilles 45/51/58y + Hamstring 18/24/26/37y + Quadriceps 25/29/44y |
| Aged | 2 | Achilles 74y、76y |
| Pathological | 3 | Quadriceps 断裂 67 / 69 / 75y |

> 注意一个**混杂**：Pathological 的 3 个供体年龄 67–75 岁，与 Aged 组（74/76 岁）年龄重叠。
> 做四态判别时若不加控制，「Pathological vs Aged」的差异可能部分来自年龄而非病理。这一点必须在题目设计里显式处理
> （建议：pairwise 题目只在同年龄段内做对比，或把年龄作为 metadata 一并给出）。

---

## 3. 为什么可以断定「没有第 5、6 个」

四条相互独立的证据：

1. **合集层**：全文正则命中 collection = 4，且这 4 个都已在我们手上。
2. **数据集层**：STRICT 命中 dataset = 4，均为上述 4 个；无 A3 漏网。
3. **合集内展开**：4 个肌腱 collection 各自只有 1 个 dataset（逐一展开核对，见 `survey/cellxgene/tendon_datasets.csv`）。
4. **全库规模对照**：2,299 个 dataset / 732 个 distinct tissue 标签，肌腱相关标签只有 3 个
   （`calcaneal tendon` / `tendon of quadriceps femoris` / `tendon of semitendinosus`），无第 4 个肌腱本体标签。

反向验证：若存在第 5 个数据集，它必然满足「tissue 标签含 3 个肌腱标签之一」或「标题/描述含 STRICT 词」——
两条路径都已遍历，故不存在。

---

## 4. Tier C：4 条假阳性（已排除，记录备查）

| cells | organism | tissue | 误判原因 |
|---:|---|---|---|
| 102,688 | Mus musculus | gastrocnemius; skeletal muscle tissue of tibialis anterior | WEAK 词 `tibialis` |
| 65,272 | Mus musculus | 同上 | 同上 |
| 36,191 | Mus musculus | 同上 | 同上 |
| 4,992 | Homo sapiens | tibialis anterior | WEAK 词 `tibialis`（Dystrophinopathies 肌肉 Visium） |

这 4 条都是**骨骼肌**数据，组织标签里根本没有肌腱，属于「胫骨/胫骨前肌」被 `tibialis` 误命中。
它们本身是有价值的肌-腱界面参考（尤其 4,992 那条是 Visium），但**不能**计入肌腱数据集。

---

## 5. 三个「疑似第 5 个」候选的逐一排除

### 5.1 GSE317327 —— 不是第 5 个，是同一研究的多模态存档

CELLxGENE 胎儿图谱 collection 的 `RAW_DATA` 外链**直接指向 GSE317327**：

```
collection 7b9ae565 "Single nucleus transcriptomic atlas of human foetal tendon"
  doi 10.1016/j.celrep.2026.117085  (Cell Reports)
  RAW_DATA -> https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE317327
```

即 GSE317327 = 我们已在用的胎儿图谱的 GEO 原始提交，**不是独立数据集**。
其标题为「…across the lifespan revealed by **spatial** and single-cell transcriptomics」，15 个样本，
是目前唯一可能同时提供「人源 + 跨生命周期 + spatial」的存档 → 见 `SPATIAL_PLAN.md`。

### 5.2 GSE315470 —— 独立研究，人源 Xenium，但仅胎儿

- 3 张 FFPE 人胎儿跟腱切片，Xenium（预设计 multi-tissue panel + 自定义 100 基因 panel）
- 提交 2026-01-02，与 5.1 非同一 BioProject（PRJNA1397199 vs PRJNA1406746）
- 是真正的人源空转，但**只有胎儿一个状态**，且打包成单个 23.7 GB `.tar.gz`（无法只取矩阵）

### 5.3 Hamstring 那篇的 spatial —— 论文有、CELLxGENE 没有

collection 名称写明 "Single nucleus and **spatial** transcriptomic profiling"，但库里只有 1 个 snRNA dataset。
查 HCA 门户（同项目 `838d4660…`）：**只有原始 fastq**，其中 Visium 10x GE 部分 16 个 fastq 共约 14.4 GB，
无任何已处理矩阵；GEO 侧也无补充矩阵。→ 要拿到 hamstring 空转必须自己跑 Space Ranger。

### 5.4 HCA 三项目文件构成（`survey/hca_tendon_files.json`）

| 项目 | 文件数 | 总体积 | 内容 |
|---|---:|---:|---|
| 胎儿 foetal | 30 | 198.8 GB | 全部 fastq |
| Hamstring | 24 | 126.2 GB | snRNA fastq + Visium fastq（约 14.4 GB） |
| Quadriceps | 14 | 55.7 GB | 全部 fastq |

**HCA 不提供已处理矩阵** —— 走 HCA 不是捷径，反而更重。

---

## 6. 全库 spatial 现状（决定空转路线）

- CELLxGENE 全库 spatial 数据集：**664 个**
- 其中肌腱组织：**0 个**
- 肌肉骨骼相关仅 12 个，全部是 Dystrophinopathies 的**骨骼肌** Visium（quadriceps femoris / vastus lateralis / tibialis anterior / gastrocnemius），每张 4,992 spots

→ **CELLxGENE 这条路对空转模块是死路**，必须去 GEO。

---

## 7. 复现方式

```bash
E:/software/anacoda3/envs/tendonbench/Scripts/python.exe src/survey_cellxgene_full.py
```

产出：
- `survey/CELLXGENE_FULLSCAN.md` — 自动生成的扫描报告（含 Tier A/B/C 全表、spatial 前 25）
- `survey/cellxgene/tendon_datasets.csv` — 18 条命中明细（含 h5ad URL、体积、schema 版本、pubmed）
- `survey/cellxgene/spatial_all.csv` — 664 条 spatial 明细
- `survey/cellxgene/raw_collections.json` / `raw_datasets.json` — 原始 API 响应
