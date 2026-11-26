# 待下载大数据集（断点续传中）

本目录存放 2026-11-26 启动的大数据集下载，均为断点续传，可随时中断/恢复。

## 1. GSE315470 Xenium（23.69 GB）
- 内容：人胎跟腱亚细胞空间转录组，3 张 FFPE 切片，100 基因 panel
- 源：https://ftp.ncbi.nlm.nih.gov/geo/series/GSE315nnn/GSE315470/suppl/GSE315470_data_files.tar.gz
- 下载：`python src/download_xenium.py`（16 分块并发）
- 进度：`python src/download_xenium.py --status`
- 合并：`python src/download_xenium.py --assemble`（16 块全满后）
- 分块：`GSE315470_data_files.tar.gz.chunks/`，日志 `xenium_download.log`

## 2. E-MTAB-2449 衰老队列（44.25 GB）
- 内容：人跟腱 Young(14-27y) vs Old(60-79y) RNA-seq，9 样本
- SDRF：`E-MTAB-2449/E-MTAB-2449.sdrf.txt`（年龄/性别标签已下载）
- 源：ENA ERP005598（9 run / 18 fastq）
- 下载：`python src/download_emtab2449.py`（4 并发）
- 进度：`python src/download_emtab2449.py --status`
- fastq：`E-MTAB-2449/fastq/*.part`（完成后去掉 .part 后缀）

## 3. GSE167226 CEL 芯片（已下载 39MB）
- 位置：`../geo/GSE167226_RAW.tar`，19 个 PrimeView CEL + 19 个 .rma.chp.gz
- 已解压到 `GSE167226/`
- 阻塞：R 4.5.3 已装（E:/software/R-4.5.3）但 affy 包装不上（Bioconductor 验证失败）

## 4. 受控访问（下载解决不了）
- MTBLS10869 代谢组：401 未公开
- GSA HRA001687 / HRA006534：需申请

## 5. 未下载（价值低，无需下）
- GSE55027 / GSE70853 / GSE80356：CEL 芯片需 RMA，NCBI 当前 503 限流
- GSE156753 / E-MTAB-11938 / GSE223748 / GSE42948：无价值
- PXD004612/003094/069113/064264/062414：仅 RAW，无定量矩阵
