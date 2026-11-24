# TendonBench 数据分诊总表 v2（DATA TRIAGE）

> 目标：**一个数据库/模态 = 一个模块**（对标 LongevityBench 的 6 来源结构），判断量统一为肌腱四态
> = `Neonatal` / `Mature-healthy` / `Aged` / `Pathological`。
> 状态标记：✅已解析可用 | ⬇下载中 | 📋已确认可下待下 | 🔒受控访问 | ❌排除 | ⛔库内不存在
> 最后更新：2026-11-24 00:05（**M4 空间模块建成：Zenodo Visium 594.7MB 落地，3 切片 6,273 spot，128 题并入总表 → 4 模块 / 16 任务 / 349 题**）

---

## 0. 模块规划总览（论文 Table 1 骨架）

| 模块 | 数据库 | 模态 | 可用数据集 | 四态覆盖 | 状态 |
|------|--------|------|-----------|----------|------|
| **M1** GEO-Bulk-human | GEO | bulk 转录组 | GSE26051 + GSE108933 | Neo(0)/Mat/P* / Aged / Path | ✅ 可出题 |
| **M2** GEO-Bulk-mouse | GEO | bulk 转录组 | GSE272888 + GSE291185 | Neo / Mat | ✅ 可出题 |
| **M3** CELLxGENE-scRNA | CELLxGENE | 人肌腱 snRNA（4 数据集） | foetal/hamstring/Achilles/quadriceps | **Neo+Mat+Aged+Path** 全四态 | ✅ 已出 70 题 |
| **M4** Zenodo-Visium | Zenodo | 10x Visium 空转 | 10.5281/zenodo.18403632（3 张切片，供体 DEV16126） | Neo（20 pcw 单状态） | ✅ 已出 128 题（TB-0014..0016） |
| **M4b** GEO-Xenium | GEO | Xenium 亚细胞空转 | GSE315470（3 张 FFPE，自定义 100 基因 panel） | Neo（胎儿单状态） | 🔄 长尾下载中（23.69 GB） |
| **M5** GEO-ATAC-human | GEO | 10x Multiome ATAC+GEX | GSE213803 | Path（n=1 供体） | ⚠️ 模态展示，不进判别 |
| **M6** PRIDE-Proteomics | PRIDE | LFQ / mzTab | PXD018212 / PXD005322 | 区域·年龄（体外） | ⚠️ 仅鉴定型，弱 |
| **M7** MetaboLights | MetaboLights | LC-MS 代谢/脂质 | MTBLS10869 | Path | 🔒 401 未公开 |
| **M8** GSA/NGDC | NGDC | scRNA + bulk | HRA001687 / HRA006534 | Neo+Mat+Path | 🔒 需申请 |
| **M9** 甲基化 | GEO | 450K/EPIC | — | — | ⛔ **人源不存在** |

> 关键判断：**能支撑四态判别的是 M1/M2/M3**；M4 只提供单一状态（胎儿）的空间分区信息、M6–M8 是"多模态广度"的证据、M9 是阴性结论。
> 这就是论文里必须如实写的一段：肌腱领域的公开数据，广度远大于可判别深度。
>
> **M4 已建成（23:5x）**：Zenodo Visium 落地（594,698,235 B，字节级校验通过），3 张切片 6,273 个 in-tissue spot，
> 53 基因 panel **全部命中**。按特异标记打分得到四分区分（肌腱体/止点软骨/肌/疏松结缔），
> 出 3 个任务 128 题，已并入总表。
> **更正**：DEV16126 **不在** snRNA 的 8 个胎儿供体里（那是 DEV15983/15984/15985/16127/16134/16136/16569 + pooled 16171/16135），
> 所以是「同研究、独立供体」，**不能**做同供体配对验证；snRNA 只提供标记先验。
> 同时 **GSE317327 被排除**：15 个样本 `library_strategy` 全为 RNA-Seq，无 spatial，且与 CELLxGENE 胎儿图谱同源重复。
> 详见 `survey/CELLXGENE_AUDIT.md` 与 `survey/SPATIAL_PLAN.md`。

---

## 1. M1 GEO-Bulk-human

| 数据集 | 物种 | 设计 | 样本 | 四态映射 | 状态 | 结论 |
|--------|------|------|------|----------|------|------|
| GSE26051 | 人 | 肌腱病 lesional vs 非 lesional（GPL570，带年龄） | 48 | Mature-healthy 12 / **Aged 7** / Pathological 23 | ✅ | 核心；Aged 唯一来源（同队列高龄供体） |
| GSE108933 | 人 | 肌腱周纤维化 vs 正常 | 6 | Pathological 3 / Mature-healthy 3 | ✅ | **纳入**：补病理态第二队列（已修正 GEO 标题错位） |
| GSE236746 | 人 | 肩袖撕裂 FPKM | 21 | 全 Pathological，无对照 | ✅ | **不入判别**；作病理态外部验证集 |
| GSE298211 | 人 | 症状性 vs 无症状肌腱 | 13 | 疑 3 组（N19xx/N29xx/N13xx） | ✅ | 待原文分组映射；暂列备选 |
| GSE190085 | 人 | 健康/疾病供体细胞 × 纳米支架 | 48 | 培养体系混杂 | ✅ | ❌ 组织 vs 培养混杂 |
| GSE293788 | 人 | 肌腱病细胞 AMPK 干预 | — | 体外干预 | ✅ | ❌ 体外 |
| GSE244543 / GSE246391 | 人 | Tendon-on-a-chip | 26/— | 体外 | ✅ | ❌ 体外芯片 |
| GSE180836 | 人 | 退行性 vs 创伤性撕裂 | 31 | 全 Pathological | 📋 | 不入判别（无健康对照） |
| E-MTAB-2449 | 人 | 跟腱 young vs old（FASTQ） | — | Aged | 📋 | 需重比对，暂缓（是唯一独立衰老队列） |

## 2. M2 GEO-Bulk-mouse / 发育

| 数据集 | 物种 | 设计 | 样本 | 四态映射 | 状态 | 结论 |
|--------|------|------|------|----------|------|------|
| GSE272888 | 小鼠 | 发育肌腱 P0–P35 | 43 | Neonatal（P0） | ✅ | 核心发育来源 |
| GSE291185 | 小鼠 | 新生 vs 成年肌腱细胞 CPM | 18 | Neonatal 9 / Mature 9 | ✅ | **纳入**：结构最干净的 bulk 对照 |
| GSE139558 | 小鼠 | P7 肌腱 TGFβR2 敲除 | 2 | 发育+基因操作 | ⬇ | ❌ 基因操作混杂 |
| GSE173770 | 小鼠 | 新生/成年肌腱 Treg | — | 特定细胞群 | ✅ | ❌ 非全组织 |
| GSE270400 | 大鼠 | 运动模型 | — | — | 📋 | ❌ 无四态维度 |
| GSE291860 | 人/鼠 | 月面重力模拟（earth vs lunar） | 18 | 废用性萎缩 | ✅ | ❌ 不属于四态（可作"环境扰动"扩展） |

## 3. M3 CELLxGENE-scRNA（人源四态，已建成）

> 关键转折：GEO 原始 h5ad（GSE317327，3.3GB）在 30KB/s 下要 30 小时，
> 而 **CELLxGENE 用 CDN 发同一批已标准化的 h5ad，速度 1.9MB/s**，2.3GB 共 20 分钟下完。
> 这条路彻底绕开了 NCBI 的限速。

| 数据集（CELLxGENE） | 细胞数 | 供体 | 四态映射 | 状态 |
|---------------------|--------|------|----------|------|
| Single nucleus transcriptomic atlas of human foetal tendon（Cell Rep 2026） | 91,859 | 8 | **Neonatal**（9–20pcw） | ✅ 799MB |
| snRNA-seq of the human Achilles tendon（AJP Cell 2025） | 64,862 | 5（18 区域） | Mature-healthy（45/51/58y）+ **Aged（74/76y）** | ✅ 1.1GB |
| Single nucleus and spatial profiling of human healthy hamstring tendon（FASEB J 2023） | 10,533 | 4（18–37y） | Mature-healthy | ✅ 90MB |
| snRNA-seq of ruptured human quadriceps tendon（J Physiol 2026） | 12,808 | 6（3 正常 + 3 撕裂） | Mature-healthy / **Pathological** | ✅ 317MB |

- 处理：单细胞 → **供体级 pseudobulk**（同一供体多区域取均值，避免伪重复）→ 53 基因面板 z-score
- 供体级样本：Neonatal 8 / Mature 10 / Aged 2 / Pathological 3 = **23 样本**
- 已出题 **70 题 / 6 任务**（TB-0008…TB-0013）
- 已声明的混杂：断裂供体 67–75 岁，Pathological vs Mature 同时携带年龄差异（同研究正常供体 25–44 岁控制方案，不控年龄）

| 原始 GEO 来源 | 说明 | 状态 |
|---------------|------|------|
| GSE317327 | 同一批胎儿数据（3.3GB） | ⏸ 暂停（CELLxGENE 已有，无需重下） |
| GSE315470 | 胎儿跟腱 Xenium 23.7GB | ⬇ 后置（空间模块） |
| GSE213803 | 肌腱病 Multiome（1 供体） | ⚠️ 仅模态展示 |
| GSE150482 | 肌腱祖细胞 ± 拉伸（体外） | ❌ 体外 |

## 4. M4 Zenodo-Visium（已建成）+ M4b GEO-Xenium（长尾下载）

| 数据集 | 内容 | 状态 | 结论 |
|--------|------|------|------|
| **Zenodo 18403632** | Visium，3 张切片，DEV16126（20 pcw, female） | ✅ 已下载并处理 | M4 主轨：6,273 spot，53/53 panel 命中，出 128 题 |
| GSE315470 | 人胎跟腱 Xenium，3 张 FFPE，自定义 100 基因 panel（Cell 2026, HSS） | 🔄 计划任务下载 23.69 GB | M4b：唯一亚细胞分辨率来源，单状态；落盘后先查 panel 覆盖 |
| GSE317327 | 同研究 h5ad（标题含 spatial） | ❌ 排除 | 15 样本全 RNA-Seq，无 spatial，且与 CELLxGENE 胎儿图谱同源重复 |

**M4 实际结果（可复核）**

| section | in-tissue spots | 肌腱体 | 止点软骨 | 肌 | 疏松结缔 | 免疫血管 | 模糊 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dev16126_Ach_EnthMB_H | 1,519 | 233 | 235 | 116 | 177 | 291 | 467 |
| Dev16126_Quad_MB_H | 2,069 | 143 | 205 | 673 | 171 | 327 | 550 |
| Dev16126_Quad_MB2_H | 2,685 | 203 | 279 | 910 | 195 | 365 | 733 |

- 空间梯度自洽：Quad_MB 沿 y 轴由肌（MYH2 1.01）过渡到肌腱（TNMD/MKX 0.5–1.7），符合 MTJ 解剖
- 分区**打分用特异标记**（TNMD/MKX/SCX/THBS4、ACAN/COL2A1/COMP、MYH/ACTA1 等），
  **不用** COL1A1/DCN/LUM 这类泛胶原（否则疏松结缔会抢走肌腱 spot：实测肌腱只剩 2–9%、模糊率 44%）
- 出题**特征**只给 53 基因 panel，标签来自另一套标记 → 不是"照着标签基因选答案"

## 5. M6 PRIDE（蛋白组）— 本轮最需要"排除"的模块

| 项目 | 人源 | 内容 | 定量文件 | 结论 |
|------|------|------|----------|------|
| PXD071372 | ✔ | 早期髌腱病 29 人×2 侧（DIA） | ProteinGroups + Peptides | ❌ **排除**：原文明确"symptomatic 与对侧无蛋白组差异"，且 H/V 无元数据 → 无判别信号 |
| PXD018212 | ✔ | 跟腱 FM/IFM × AT/ATT（40 样本） | 40 × mzTab（**仅鉴定**） | ⚠️ 只有 PSM 计数，可做"区域/年龄"弱模块 |
| PXD005322 | ✔ | 年轻 vs 老年细胞构建的组织工程腱 | mgf + mzid（仅鉴定） | ⚠️ 年龄对比但在体外 |
| PXD029202 | ✔ | 跟腱断裂愈合透析液（纵向） | proteinGroups.txt | ⚠️ 体液非组织，无健康对照 |
| PXD004612 / PXD003094 | ✔ | 性别差异 / 腱 vs 韧带 | mzTab（仅鉴定） | ❌ 无四态维度 |
| PXD064992 | ✔ | 血浆+组织脂质/蛋白组 | MQ zip | ⚠️ 脂质为主 |
| PXD069113 / PXD064264 / PXD062414 | ✔ | 肩袖撕裂 / 全层撕裂 | 仅 RAW | ❌ 需重处理（无 MQ 输出） |

> **结论**：PRIDE 的人肌腱蛋白组几乎是"鉴定型"沉积（mzTab/mzid 无丰度矩阵），能用于四态判别的定量矩阵近乎为零。
> 论文中这一条要写成 limitation，而不是硬凑模块。

## 6. M7 MetaboLights / M8 GSA

| 来源 | 编号 | 内容 | 状态 |
|------|------|------|------|
| MetaboLights | MTBLS10869 | 人肌腱 LC-MS/MS（浙大沈炜亮组，Bone Research 2026） | 🔒 401，待公开 |
| MetaboLights（全库） | — | 其余命中均为血清/尿/其他组织 | ⛔ 无第二个人肌腱代谢组 |
| NGDC GSA | HRA001687 | 人肌腱 scRNA | 🔒 受控，需提交申请 |
| NGDC GSA | HRA006534 | 人肌腱 bulk | 🔒 受控 |
| NGDC GSA | CRA014406 | 肌腱病动物模型 | 📋 开放 |

## 7. 阴性结论（写进论文"数据可得性"段）

1. **人肌腱甲基化在公开库中不存在**：GEO 全库检索仅马（GSE223748 联盟）、大鼠（GSE200709）、小鼠；ArrayExpress/BioStudies 亦无。
2. **人肌腱代谢组仅 1 项**（MTBLS10869）且未公开。
3. **ENCODE、Single Cell Portal 无人肌腱数据**（0 命中）。
4. **ArrayExpress 已并入 BioStudies**，肌腱相关命中主要是文献链接（S-EPMC\*），无独有原始数据。
5. **PRIDE 人肌腱项目 73 项（限人源后）**，能直接给出定量矩阵的仅 4–5 项，且都不含四态标签。
6. **人源新生态只靠 GSE317327 一项**——这是全领域唯一的人胎儿肌腱多模态图谱。

## 8. 待办（按优先级）

- [x] ~~GSE317327 h5ad 落地~~ → **排除**：全 RNA-Seq，与 CELLxGENE 胎儿图谱同一研究的原始存档，无新信息
- [x] ~~M4 空间模块~~ → **已建成**：Zenodo Visium 3 切片 6,273 spot，TB-0014..0016 共 128 题
- [ ] GSE315470 Xenium（23.69 GB，计划任务长尾下载）→ M4b；落盘后先查 100 基因 panel 覆盖 53/53 多少
- [ ] GSE298211 原文分组映射 → M1 病理态第三队列
- [ ] MTBLS10869 解禁检测（每周）→ M7
- [ ] GSA 申请（HRA001687/HRA006534）→ M8
