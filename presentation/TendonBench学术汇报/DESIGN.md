# DESIGN — TendonBench 学术汇报 PPT

## Step 1 需求对齐（已确认）

| 维度 | 结论 |
|---|---|
| 主题 | TendonBench：对标 LongevityBench 的肌腱领域可验证 LLM 基准 |
| 目标 | 学术汇报，详细介绍「做了什么、怎么做的、做到什么程度、还有什么限制」 |
| 受众 | 导师 / 同行 / 答辩评委（有生物医学 + ML 背景） |
| 场合 | 学术汇报（中文） |
| 页数 | 26 页（用户未指定，按 IMRaD + 详细成果展示推算） |
| 语言 | 中文，专业术语保留英文原名 |
| 风格 | 学术风（宝蓝 + 白底），证据驱动、诚实报告局限 |

## 全局视觉约定（全篇不换）

### ① 画布与安全区
- 画布 1280×720；左右 padding 60px；顶部标题条 70px（通栏）；内容区 y=70..660（高 590px）；页脚 y=670。
- 封面 / 目录 / 章节扉页 / 结束页不加顶条与页脚。

### ② 配色（学术宝蓝 + 白底）
| 槽位 | Hex | 用途 |
|---|---|---|
| 主色 | `#1E4FA8` | 顶条、编号、章节号、关键强调 |
| 辅色 | `#3D7BD9` / `#E8EFF8` | 描边、图表第二序列、浅蓝底条 |
| 强调色 | `#D9534F` | 关键发现、风险（≤3%，稀缺） |
| 数据黄 | `#FFC107` | 图表第二序列（≤3%） |
| 正文 | `#1A2230` / `#4A5568` / `#8B97A8` | 主 / 副 / 辅助 |
| 底色 | `#FFFFFF` | 主背景（≥60%） |
| 辅底 | `#F7F9FC` | 表头底、局部卡片底 |
| 线框 | `#D6DCE5` / `#E5E7EB` | 1px 分隔线 |

纪律：蓝族 20-40%；白底 ≥60%；红+黄 ≤5%；金色 0；禁紫粉玫红、彩虹渐变、纯黑大底。

### ③ 字体系统
- 中文：`Microsoft YaHei`（Windows 环境对思源黑体的可用替代，同为黑体，保证答辩现场可读）
- 数字 / 英文：`Arial`；巨型数字可用 `Georgia`
- 字号阶梯：封面主标 60 / 章节大字 140 / 巨型数据 72-96 / 页主标 34 / 卡片小标 24 / 正文 18-20 / 注释 14
- 全篇只用这一组；数字跟随所在文本字体，仅巨型强调数字换字体。

### ④ 视觉母题（贯穿全篇）
- **顶部深蓝标题条**：高 70px，左侧页主标（白 34px Bold），右侧 `NN · 章节英文名`（白 16px）。
- **标题下 1px 贯通细线**：紧贴顶条底部（内容区上沿）。
- **页脚**：左「TendonBench v0.3 · 学术汇报」，右页码 `NN / 26`，灰 14px，y=670。
- 内容页底部可加浅蓝底结论条 `#E8EFF8`，一句 takeaway。

### ⑤ 配图清单（跨页，全部为真实数据可视化，不用生成位图）
| 载体 | 类型 | 真实内容 | 使用页 |
|---|---|---|---|
| Chart(条形) | 格式覆盖 | 6 格式题量（真实计数） | P16 |
| Chart(条形) | 信号门槛 | 11 strong/7 moderate/1 regression | P18 |
| SVG(流程) | 编译链六步 | 从数据到题目 | P10 |
| SVG(流程) | 信号门槛机制 | z 值→CV→基线比较 | P17 |
| Table | 任务全景 | Table 1 真实 20 任务 | P14-15 |
| Table | 对标 / 局限 / 问题 | 真实数值 | P5,19,23 |
| 大数字 | KPI | 6607/20/12/6/4.19GB/180062/6273 | P8,13,22 |

L1 主视觉统一为「真实数据图表 / 大数字 / SVG 流程图」，不混用摄影插画。无 L3 徽标（学术母版靠顶条+页脚建立一致性）。

## 页面角色与节奏预算
- Hero/peak：P1 封面、P8 数据家底、P13 成果总览、P22 量化对标、P26 结束 = 5/26 ≈ 19%（学术风克制，符合）。
- Transition：P3、P7、P12、P21 四个章节扉页。
- 相邻 Hero 均间隔 ≥1 页；连续 valley 用章节扉页打断。

## 逐页字段

### P01 封面
- type cover / role hero / rhythm peak / layout 居中主标 + 底部信息层
- visual: 无数据图（封面禁数据）；底部一条细蓝线作母题呼应
- description: 中文主标「TendonBench：肌腱领域的可验证 LLM 基准」；英文副标「A Verifiable LLM Benchmark for Tendon Biology」；说明行「对标 LongevityBench (Cell 2026) 的领域基准构建」；底部信息「学术汇报 · 2026-11-26」。
- density: 字数约 60 / 图片 0 / 留白约 45%
- anti_pattern: 禁止任何数据指标；禁止巨型数字看板；禁止页脚页码；禁止 emoji

### P02 目录
- type catalog / role supporting / rhythm valley / layout 4 章节清单（编号 + 中文名 + 页码）
- visual: 仅结构（L3 无）
- description: 01 背景与目标 p03 / 02 数据与方法 p07 / 03 成果与质量 p12 / 04 对标与展望 p21。只列章节，无统计块、无阅读顺序条。
- density: 字数约 60 / 图片 0 / 留白约 35%
- anti_pattern: 禁止「N 个章节」统计块；禁止主线预告；禁止页码之外的装饰数字

### P03 章节扉页 01
- type section / role transition / rhythm transition / layout 左侧巨号 01 + 章节名
- description: 01 背景与目标；一句关键词「为什么需要肌腱基准 · 对标什么 · 回答什么」。
- density: 字数约 40 / 图片 0 / 留白约 55%
- anti_pattern: 禁止四卡预览；禁止大段导语；禁止页脚

### P04 研究背景与核心问题
- type content / supporting / valley / layout 信息横幅 + 左右两区（痛点 6:4 核心问题）
- description: 横幅 kicker「关键问题」+「大模型进入生物医学，但肌腱领域没有可验证的评测基准」。左区三条痛点：无领域基准、题面无金标准、自建格式无法与已发表基准对照。右区核心问题（可被质疑验证）：能否把公开肌腱数据编译成「有客观金标准、可跨任务对照」的自然语言题？
- visual_role evidence；密度 字数约 280 / 图片 0 / 留白约 18%
- anti_pattern: 禁止中性陈述式问题；禁止三卡等宽罗列当作结论

### P05 对标 LongevityBench
- type content / supporting / valley / layout 文献对比表 + 底部结论条
- description: 表格列「维度 / LongevityBench (Cell 2026) / TendonBench」：规模 25,457 vs 6,607；任务 17 vs 20；域 5 vs 12 任务组；格式 6 vs 6；题目来源 NHANES 临床队列占 78% vs 公开肌腱多组学；题面规则 官方 parquet 量化 vs 逐条对齐量化。结论条：结构逐字段对齐，差距来自领域数据可得性而非方法。
- visual_role evidence；密度 字数约 300 / 图片 0 / 留白约 16%
- anti_pattern: 禁止夸大「超越」；表格禁整行底色填充（重点行用加粗+边框）

### P06 研究目标 Q1/Q2/Q3
- type content / supporting / valley / layout 三栏并列（编号 Q1/Q2/Q3）+ 底部结论条
- description: Q1 覆盖度——能否建成足够规模、多格式、多数据源的题库（目标：≥5,000 题、6 格式全覆盖）。Q2 可解性——题面给出的特征是否真的能推出标签（目标：每任务过信号门槛）。Q3 严谨性——如何避免平台识别、伪重复、位置泄漏（目标：来源混淆审计 + 结构校验 0 hard）。
- visual_role evidence；密度 字数约 290 / 图片 0 / 留白约 18%
- anti_pattern: 禁止虚词「深入研究/提升效果」；三卡顶底严格对齐

### P07 章节扉页 02
- type section / transition / transition / layout 同 P03
- description: 02 数据与方法；关键词「数据家底 · 编译链 · 统一渲染与单编译」。

### P08 数据家底（Hero）
- type content / hero / peak / layout KPI 三联数 + 下方数据分层条
- description: 三联巨数「4.19 GB 原始数据（132 文件）」「50 MB 处理矩阵（44 文件）」「14 个数据源」；下方分层：raw/cellxgene 2,222MB（4 图谱 / 180,062 核 / 23 供体）、Zenodo Visium 6,273 spot、GEO 12+ 系列、PRIDE 4 蛋白组集 54MB。强调：单细胞占 raw 53%，是最大一块。
- visual_role anchor；密度 字数约 180 / 图片 0 / 留白约 30%
- anti_pattern: 禁止等宽四卡横排；核心数字不做成图表角落；单位右下角底部对齐

### P09 十四个数据源全景
- type content / supporting / valley / layout 表格（分组 + 数据源 + 出题任务）
- description: 按组列出核心来源：Tendon State(GSE26051/CELLxGENE)、Rotator Cuff(GSE180836)、Tendinopathy(GSE293788/190085)、Age(GSE180836)、Development(GSE291185/173770)、Loading(GSE273566)、Scaffold(GSE190085)、Tissue(GSE106292)、Spatial(Zenodo Visium)、Chip(GSE244543)、Symptom(GSE298211)。结论条：一个数据源 → 一组任务 → 同一标签走多格式。
- visual_role evidence；密度 字数约 320 / 图片 0 / 留白约 14%
- anti_pattern: 禁整行底色；表格字号 ≥16px

### P10 编译链六步（技术路线）
- type content / supporting / valley / layout SVG 流程链（6 节点横排 + 阶段输出条）
- description: ①先定标签 ②压缩到同一表示（53 基因 panel → z-score）③定预测单元与题量 ④同一标签走多格式 ⑤渲染题面（问题→Options→特征段）⑥查表答案 + 强制校验。阶段输出条：output/tendonbench_v3.parquet（6,607 行）。
- visual_role evidence；密度 字数约 230 / 图片 1(SVG) / 留白约 20%
- anti_pattern: 装饰线不得压文本；节点 ≤6 不用 Kroki；禁 3D 字

### P11 方法学核心：统一渲染 + 单编译
- type content / supporting / valley / layout 左右两区（5:5）+ 底部结论条
- description: 左「唯一渲染器 promptfmt.py」——6 格式规则从官方 parquet 量化写死；P.choice/pair/regression/generation；稳定输出 Options 单行、answer 裸值。右「唯一编译器 build_v3.py」——20 任务、答案查表 + 确定性轮转、任务内基因交集。结论：消除 5 个脚本各写一套模板的历史错误；确定性构建 SHA256=b008650d9684d12e。
- visual_role evidence；密度 字数约 300 / 图片 0 / 留白约 16%
- anti_pattern: 禁代码大段粘贴；禁夸「创新」；禁卡片浮起阴影

### P12 章节扉页 03
- type section / transition / transition / layout 同 P03
- description: 03 成果与质量；关键词「规模 · 结构校验 · 信号门槛」。

### P13 成果总览（Hero）
- type content / hero / peak / layout KPI 三联数 + 下方格式带
- description: 三联巨数「6,607 题」「20 任务」「12 任务组」；副数字一行「6 格式全覆盖 · 14 数据源 · 19/19 信号门槛通过 · 0 hard / 0 soft」。强调：唯一未跑分（用户硬约束）。
- visual_role anchor；密度 字数约 150 / 图片 0 / 留白约 32%
- anti_pattern: 禁止把核心数字塞进图表卡角落；禁止等宽四卡；单位右下角对齐

### P14 任务体系全景（上）
- type content / supporting / valley / layout 表格（TB-0001..0011）
- description: 表格列「ID / 任务 / 组 / 格式 / 题数」11 行；标注最大任务 TB-0006/0017（年龄回归/配对 900 题）、TB-0007 三分类 438 题。底部结论：多格式来自同一标签的多样呈现。
- visual_role evidence；密度 字数约 300 / 图片 0 / 留白约 14%
- anti_pattern: 表头深蓝白字；数据行透明底；重点行加粗

### P15 任务体系全景（下）
- type content / supporting / valley / layout 表格（TB-0012..0021）
- description: 表格列同样 5 列，10 行；重点 TB-0013 空间分区 2,322 题（最大）、TB-0016 生成 10 题（jaccard）、TB-0021 CELLxGENE 四态 23 题。底部结论：空间维度是相对论文的增量。
- visual_role evidence；密度 字数约 290 / 图片 0 / 留白约 15%
- anti_pattern: 同上

### P16 六种格式覆盖
- type content / supporting / valley / layout Chart(横向条形) 占左 65% + 右 35% 说明
- description: 真实题量 multiclass 2,413 / pairwise 1,438 / binary 1,408 / regression 900 / ternary 438 / generation 10；右侧说明：与官方 6 格式逐一对齐，generation 单列评估（jaccard），其余 accuracy、回归 mae。
- visual_role evidence；密度 字数约 170 / 图片 1(Chart) / 留白约 18%
- anti_pattern: 不用饼图；数值为 number；轴标签灰

### P17 信号门槛机制
- type content / supporting / valley / layout SVG 流程（题面→解析 53 z 值→LR/RF 5 折 CV→对比基线→判定）
- description: 说明「结构正确不等于题目可做」；从已发布题面解析模型实际看到的 53 个 z 值；逻辑回归/随机森林 5 折 CV（N<25 留一）；平衡准确率须超过 max(多数类, 随机+0.10)；配对用 A−B 差、回归报 MAE。**强调：传统 ML 质检，不涉及任何 LLM 跑分**。
- visual_role evidence；密度 字数约 250 / 图片 1(SVG) / 留白约 18%
- anti_pattern: 禁止把信号门槛说成 LLM 成绩；装饰不压文本

### P18 信号门槛结果
- type content / supporting / valley / layout Chart(横向条形) + KPI 大数字
- description: 大数字「19/19」通过；分组 11 strong / 7 moderate / 1 regression（generation 不适用）。列出代表性分数：TB-0015 0.998、TB-0014 0.993、TB-0013 0.954、TB-0017 0.886；回归 TB-0006 MAE 6.92 vs 常数 13.98。结论：题面特征确实编码了标签。
- visual_role anchor；密度 字数约 200 / 图片 1(Chart) / 留白约 18%
- anti_pattern: 禁止暗示 LLM 分数；红色仅用于「1 regression」等稀缺强调

### P19 信号门槛揪出的 4 个致命问题
- type content / supporting / valley / layout 2×2 矩阵（问题 / 症状 / 修复）
- description: ①平台混淆 TB-0001 汇总 0.608、拆源 GSE26051 仅 0.401 → 拆为 TB-0001+TB-0021。②绝对年龄不可解 MAE 9.1 vs 常数 8.0 → 改配对年龄差 r=0.84。③伪重复 TB-0009 24 题仅 12 生物样本 → 只取 count、改 5 方案。④位置泄漏 配对答案恒在 Sample B → 奇偶交替。结论：结构校验 ≠ 题目可做。
- visual_role evidence；密度 字数约 340 / 图片 0 / 留白约 12%
- anti_pattern: 四格等宽等高严格对齐；不靠底色填满，用编号 + 细线

### P20 结构校验与可复现
- type content / supporting / valley / layout 左右两区（5:5）+ 命令块
- description: 左「结构校验」11 列 schema / 答案合法 / follow_up 必填 / task==pool 或变体 → 0 hard / 0 soft；来源混淆审计（TB-0004 跨源 1.000/0.786 等）。右「可复现」6 条构建命令（build/validate/label/source_confound/mini/table1）、确定性 SHA256、mini 371 题。
- visual_role evidence；密度 字数约 300 / 图片 0 / 留白约 14%
- anti_pattern: 命令块只放关键片段；禁大段日志

### P21 章节扉页 04
- type section / transition / transition / layout 同 P03
- description: 04 对标与展望；关键词「量化对照 · 局限 · 接力」。

### P22 量化对标论文（Hero）
- type content / hero / peak / layout KPI 三联数 + 对照条
- description: 三联巨数「25,457 官方题」「19,972 NHANES（78%）」「5,485 非临床题」；对照条「我们 6,607 题 = 论文非临床部分的 120%」，6 格式全覆盖 + 多出空间维度。结论：差距只来自领域数据可得性，不是方法。
- visual_role anchor；密度 字数约 170 / 图片 0 / 留白约 30%
- anti_pattern: 禁等宽四卡；强调色 ≤3%；单位右下角对齐

### P23 已知局限
- type content / supporting / valley / layout 编号清单（6 条）+ 底部结论条
- description: ①年龄轴仅肩袖撕裂人群（31 例 27-72 岁），非健康衰老曲线。②空间仅 1 胎儿供体 DEV16126，不能外推成人。③鼠源 24 题已标 species。④TB-0016 仅 10 题、循环性强；TB-0021 含 pooled 样本。⑤人肌腱甲基化无公开队列。⑥题面比论文短 4.2 倍（733 vs 3,075 token），成绩不可直接比。
- visual_role evidence；密度 字数约 330 / 图片 0 / 留白约 12%
- anti_pattern: 禁轻描淡写；每条带边界条件；同层级行加 1px 细线

### P24 未完成事项与展望
- type content / supporting / valley / layout 阶段优先级清单（按优先级）
- description: ①最优先：补 PXD029202 的 LFQ intensity 补充表 → 出蛋白组域任务（raw intensity 复现仅 0.44，论文 390 蛋白差异来自 LFQ）。②重下 PXD018212（13 个 mztab 空文件）。③PXD071372 时间轴需 SDRF。④全基因题面变体（需 token 预算 + 用户确认）。⑤评测脚本（解禁后，19 任务宏平均、TB-0016 单列，需 API key）。
- visual_role evidence；密度 字数约 330 / 图片 0 / 留白约 12%
- anti_pattern: 禁虚词「未来可期」；每项给可执行动作

### P25 协作、复现与交接
- type content / supporting / valley / layout 左右两区（5:5）
- description: 左「工程资产」GitHub 私有仓库 wy2131956517/TendonBench、origin/main 已同步；HANDOFF.md 自包含交接、project_state.json 机器可读；raw 4.19GB 走网盘不进 git、processed 已进 git。右「协作规则」真人走分支 + PR、AI 经授权直推 main；新任务必须先过信号门槛；不跑 LLM 评分；不新增 build 脚本。
- visual_role evidence；密度 字数约 300 / 图片 0 / 留白约 14%
- anti_pattern: 禁贴完整命令日志；禁暴露凭据

### P26 结束页
- type ending / hero / peak / layout 居中主句 + 一句话总结
- description: 主句「谢谢 · 请指正」；副句「6,607 题已就绪，等待评测解禁」。无致谢对象罗列。
- density: 字数约 40 / 图片 0 / 留白约 55%
- anti_pattern: 禁页码；禁页脚；禁 emoji；禁落款块塞进内容页
