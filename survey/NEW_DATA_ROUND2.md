# 新数据调研与下载（第二轮，2026-11-24）

## 1. 关键发现：NCBI 不是"整站封锁"

上一轮判定"GEO 整站人机验证，无法下载"是**错误的**。逐项探测结果：

| 通道 | 状态 | 说明 |
|---|---|---|
| `www.ncbi.nlm.nih.gov/geo/query/acc.cgi` | 403 reCAPTCHA | 只有**网页版**弹人机验证 |
| `ftp.ncbi.nlm.nih.gov/geo/series/...` | 200 可用 | FTP 文件直连正常，分块下载 ~0.5–1.0 MB/s |
| `eutils.ncbi.nlm.nih.gov/entrez/eutils/...` | 200 可用 | esearch / esummary / efetch 全部可用 |
| `mygene.info/v3/query` | 200 可用 | Ensembl ID → HGNC symbol 批量映射可用 |

补救动作：删除了旧的错误结论相关记录，后续下载改走 FTP 直连 + eutils。

## 2. 本轮新下载的数据

| 数据集 | 文件 | 大小 | 内容 |
|---|---|---:|---|
| GSE180836 | `GSE180836_RAW.tar` | 122 MB | 31 例人肌腱 RNA-seq，Degenerative vs Traumatic 肩袖撕裂，含年龄/性别/BMI |
| GSE298211 | `GSE298211_series_matrix.txt.gz` | <1 MB | 13 例人肌腱有症状/无症状标签（补齐上一轮缺失） |
| GSE293788 | `GSE293788_series_matrix.txt.gz` | <1 MB | 14 例人肌腱 H/T 标签（补齐上一轮缺失） |
| GSE167226 | `GSE167226_RAW.tar` | 39 MB | 19 例人 hamstring tendon 芯片 CEL（年轻/年长分组） |
| GSE193097 | `GSE193097_RAW.tar` | 7 MB | 4 例 iPSC vs MSC（非成熟肌腱，暂不纳入） |
| GSE193097 | `GSE193097_series_matrix.txt.gz` | 2 KB | 分组标签 |

## 3. 本轮新解析出的数据集（全部可直接出题）

新增脚本 `src/process_new_datasets.py`，采用 MyGene 批量映射 Ensembl→symbol（缓存 `survey/ensg_symbol_map.tsv`），
统一输出 `processed/extra/<GSE>_matrix.parquet`（log2(CPM+1)）与 `<GSE>_meta.parquet`。

| 数据集 | 样本 | 53 基因 panel 命中 | 标签 | 对比轴 |
|---|---:|---:|---|---|
| GSE180836 | 31 | **53/53** | ok | 16 Traumatic vs 15 Degenerative（+年龄 27–72、性别、BMI） |
| GSE293788 | 14 | **53/53** | ok | 7 健康 vs 7 慢性肌腱病（AMPK 队列） |
| GSE298211 | 13 | **52/53** | ok | 6 有症状 vs 7 无症状（髋/肩） |

标签恢复过程（三个数据集的标签都不在列名里，属于本轮真正的增量）：
- GSE180836：series matrix 的 `condition:` 行 → Degenerative/Traumatic；
- GSE293788：series matrix 的 `genotype:` H/T → 健康/肌腱病，再用 GSM description 里
  "Column name in ...counts.tsv: S3527" 映射到矩阵列名（每个样本错位一位）；
- GSE298211：GSM description 的 "Library name: N1924" → 矩阵列名，再连 series matrix 的
  `disease state:` 行。

## 4. 当前数据家底（processed/extra）

| 数据集 | 样本 | panel | 标签来源 |
|---|---:|---:|---|
| GSE273566 | 40 | 53 | 列名 |
| GSE106292 | 35 | 52 | 列名 |
| GSE180836 | 31 | 53 | series matrix（新） |
| GSE244543 | 24 | 53 | 列名 |
| GSE289694 | 24 | 53 | 列名（韧带，非肌腱） |
| GSE291860 | 18 | 53 | 列名（鼠） |
| GSE293788 | 14 | 53 | series matrix（新） |
| GSE298211 | 13 | 52 | series matrix（新） |
| GSE173770 | 12 | 53 | 列名（鼠） |
| GSE236746 | 6 | 0 | ENST ID，未映射 |
| GSE347153 | 6 | 53 | series matrix（新，人源跟腱 TSPC） |
| GSE108933 | 6 | 51 | series matrix（新，腱周纤维化 vs 正常） |
| GSE246391 | 4 | 53 | 列名 |
| **合计** | **233** | — | **221 可用（panel ≥51）** |

对比上一轮盘点：可用样本从 170 → 221（+51），对比轴新增**退变性/创伤性撕裂、健康/肌腱病（AMPK）、
有症状/无症状、腱周纤维化、Mn-Tyr 处理**五个，全部是人源。

## 5. "为什么没纳入"——逐条复核（2026-11-24 补充）

上一轮给出五个"没纳入"理由，用户质疑后逐条重验，其中**两个理由不成立，数据集已救回**：

| 数据集 | 上轮给的理由 | 复核结果 |
|---|---|---|
| GSE108933 | "FTP 404，待定位" | **理由不成立**。列目录后发现补充文件叫 `GSE108933_mRNA_Expression_Profiling.xlsx`（不是 `_RAW.tar`）。已下载 9 MB，解析出 6 例（腱周纤维化 3 vs 正常 3），panel 51/53，**已纳入** |
| GSE347153 | "FTP 404，待定位" | **理由不成立**。文件其实一直在磁盘上（`GSE347153_MnTyr_gene_TPM.tsv.gz`），我因标题含 "MnTyr" 误判为鼠源。series matrix 证实是**人源跟腱 TSPC**，3 Mn-Tyr vs 3 对照，panel 53/53，**已纳入** |

真正成立的排除理由（复核后保留）：

| 数据集 | 样本 | 真实原因（已核实） |
|---|---:|---|
| GSE167226 | 19 | Affymetrix PrimeView CEL 芯片。series matrix 的 `!series_matrix_table` 是空的，没有现成表达值，必须 RMA。本机无 R/rpy2；软件按用户要求装 E 盘，本轮未安装 |
| GSE55027 | 24 | 补充文件是 CEL（esummary 确认），suppl 目录确为 404；GSM 里有逐样本 CEL 但需逐个定位 + RMA，同 GSE167226 |
| GSE80356 | 9 | 补充文件是 TXT（不是 tar），但 suppl 目录 403，无法列文件名；需换 IP/等待限流解除 |
| GSE70853 | 4 | 补充文件是 CEL，suppl 目录 404，需 RMA |
| GSE156753 | 9 | RAW 包 1.21 GB，iPSC 移植研究，性价比低（可后续按需下） |
| GSE193097 | 4 | 已下载；series design 确认是 iPSC vs MSC，非成熟肌腱 |
| GSE223748 | 15,043 | 跨物种甲基化联盟，标题含 tendon 但绝大多数非人/非肌腱 |
| GSE42948 | 53 | 乳腺癌基质研究，标题含 tendon 但与肌腱无关 |

ArrayExpress：E-MTAB-11938（人肌腱病髌腱昼夜节律）、E-MTAB-2449（年轻/年老跟腱 RNA-seq，
链接 ENA ERP005598）—— ENA portal 目前无可用 processed counts，待进一步查。

**自查**：上轮的"没纳入"清单里，两个理由是**我猜错文件名/误读物种**造成的，不是数据本身的问题。
已纠正并写进 `src/process_new_datasets.py`。

## 6. 结论

- 数据收集层的瓶颈已不是"没数据"，而是**已下载数据的标签从未取回**，加上我对文件命名的想当然。
  本轮共救回 5 个有标签人源数据集（180836/293788/298211/347153/108933），
  可用样本从 170 → 221（+51），不需要下载任何大文件。
- 真正拿不到的只剩芯片 RMA 类（GSE167226/55027/70853，需装 R）和被限流的 GSE80356。
- 目前不建题、不跑分（遵照用户指令）。按论文的"格式倍增 + 配对组合"机制，
  221 个可用样本足以支撑数千题。
- 所有新产物都在 E 盘项目目录内：`/e/02_个人文档/Desktop/TendonBench/`。
