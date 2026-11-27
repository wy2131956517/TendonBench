# 数据下载状态总表

> 最后核实：**2026-11-27 15:10**（脚本 `--status` + 文件校验实测，非估算）
> 本表区分「正在下 / 下好了没处理 / 下载受阻 / 受控访问 / 主动放弃」五类。

---

## 1. 正在断点续传（2 个）

### GSE315470 Xenium（人胎跟腱亚细胞空间，3 张 FFPE，100 基因 panel）

| 项 | 值 |
|---|---|
| 目标大小 | 22.06 GB（16 分块 × 1.41 GB） |
| 已完成 | **71.43%（15.76 GB），8/16 块** |
| 还需 | 约 6.3 GB |
| 位置 | `raw/to_download/GSE315470_data_files.tar.gz.chunks/` |
| 命令 | `python src/download_xenium.py` / `--status` / `--assemble`（16 块全满后合并） |
| 备注 | 前 8 块已满（1.44–1.59GB），后 8 块 0.17–0.62GB 未满；需等 16 块全满才能 assemble |

### E-MTAB-2449 衰老队列（人跟腱 Young 14–27y vs Old 60–79y，9 样本）

| 项 | 值 |
|---|---|
| 目标大小 | 44.25 GB（18 个 fastq） |
| 已完成 | **13.9%（6.16 GB），0/18 文件完成** |
| 还需 | 约 38.1 GB |
| 位置 | `raw/to_download/E-MTAB-2449/fastq/*.part` |
| 命令 | `python src/download_emtab2449.py` / `--status` |
| 当前 | 只在下 ERR480247（1/2）和 ERR480250（1/2），各约 1.55–1.60GB，均未完成 |

**磁盘**：E 盘剩余 **144.5 GB**，两个任务全下完还需约 44.4 GB，空间充足。

---

## 2. 下好了、但还没做成矩阵（6 个，按价值排序）

| 数据集 | 本地内容 | 为什么没处理 | 价值判断 |
|---|---|---|---|
| **GSE167226** | 19 CEL + 19 `rma.chp.gz`（38MB） | R 的 affy 包装不上（Bioconductor 验证失败）；GEO series matrix 当前 503 | ⭐ **最高**：人腘绳肌腱 19 样本，**年轻 vs 老年**，是第二个独立衰老队列，比下 44GB fastq 便宜得多 |
| GSE209948 | `RAW.tar` 353MB | 人胚胎全膝关节 scRNA，肌腱细胞需重新注释 | 中：可补发育轴，但工作量大 |
| GSE213803 | `RAW.tar` 83MB | 肌腱病 Multiome 仅 2 例 | 低：只作模态展示 |
| GSE270400 | series matrix | 大鼠运动模型，无四态维度 | 低 |
| GSE293949 | 表达矩阵 | 肩袖脂肪组织，非肌腱 | 排除 |
| GSE193097 | RAW.tar 7MB | iPSC vs MSC，非肌腱 | 排除 |

> **GSE167226 的关键提示**：它同时有 CEL 和 GEO 预处理的 `rma.chp.gz`。
> 除了装 R，还有两条低成本路径：① 等 NCBI 恢复后直接下
> `matrix/GSE167226_series_matrix.txt.gz`（几百 KB，含表达值）；
> ② 用 Python 的 CEL 读取库自己做 RMA。**不需要**重跑 44GB fastq。

---

## 3. 下载受阻（4 个，网络原因）

| 数据 | 卡在哪 | 已尝试 |
|---|---|---|
| **E-MTAB-15400**（人 8 样本 snRNA，Control vs Exercise） | `ftp.ebi.ac.uk` 实测 24KB/s + Windows curl schannel 截断；下到的 Con1 三件套 gzip 校验损坏，已删 | Python urllib 同样超时；需换网络/Aspera |
| **Dryad x3ffbg80h**（628MB Kallisto 矩阵） | API `401 Unauthorized, must have current bearer token` | 加 Referer / Accept 均无效；需浏览器登录态 |
| **GSE167226 series matrix** | NCBI FTP 当前 `503 Service Unavailable` | 路径已确认存在，属临时限流 |
| **GSE167226 的 R 处理** | `affy` 装不上（Bioconductor 验证失败） | 可绕过，见 §2 |

已知环境限制（供后续接手）：`ftp.ebi.ac.uk` 慢且截断、`zenodo.org/api` 403、
NCBI 网页 reCAPTCHA、Dryad API 401；可稳定访问 PRIDE API / E-utilities /
BioStudies 元数据接口 / NGDC OMIX 页。

---

## 4. 受控访问（下载解决不了，需 DAC 申请）

| 编号 | 内容 | 状态 |
|---|---|---|
| MTBLS10869 | 人肌腱 LC-MS/MS 代谢组 | 401，提交未完成 |
| HRA001687 / HRA006534 | 人肌腱 bulk（浙大） | 受控 |
| HRA002325 | 人 scRNA + 空间（华西） | 受控 |
| HRA008281 / HRA008332 | 人 bulk（浙大 Bone Res 2026） | 受控 |
| OMIX743 | 人胚胎腱 vs 成人腱 TMT | 受控 |
| phs004076 | 人肌腱瘢痕 scRNA（dbGaP） | 受控 |
| EGAS50000001454 / EGAS00001003234 | 人 LHBT RNA-seq / 跟腱病 WES | 受控 |

写入 limitation 与 future work，不硬凑。

---

## 5. 主动放弃（价值低，无需再下）

- GSE55027 / GSE70853 / GSE80356：CEL 需 RMA + NCBI 503
- GSE156753 / E-MTAB-11938 / GSE223748 / GSE42948：与肌腱四态无关或重复
- PXD004612 / 003094 / 069113 / 064264 / 062414：仅 RAW，无定量矩阵
- GSE317327：文件损坏，且与 CELLxGENE 胎儿图谱同源重复

---

## 6. 已确认完整的本地数据

- CELLxGENE 4 个 h5ad（1,072 / 762 / 302 / 86 MB）→ `h5py` 全部可打开
- Zenodo Visium `spatial_data.zip` 567MB → 43 个成员，`testzip` 无损坏
- raw 根目录 19 个 `.gz` → `gzip -t` 全部 OK
- 4 个 `RAW.tar`（GSE209948/213803/272888/180836）→ `tar -tf` 全部 OK
- `processed/` 17 个 GSE 矩阵 + CELLxGENE pseudobulk + Visium panel → 齐全

---

## 7. 一句话回答「还有什么没下好的」

**真正在下的只有 2 个**：GSE315470（71%，还差 6.3GB）、E-MTAB-2449（14%，还差 38GB）。
**最值得补的不是继续下，而是把已在本地的 GSE167226 处理掉**——19 个 CEL 已下完，
是独立的「年轻 vs 老年腘绳肌腱」队列，卡点只是 R 的 affy 包。
