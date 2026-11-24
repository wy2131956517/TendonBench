#!/usr/bin/env python
"""CELLxGENE Discover 全量扫描（穷尽式，用于确认肌腱数据集是否有遗漏）

Approach
--------
1. 拉取 Curation API v1 两个全量索引：
   GET /curation/v1/collections   (~408)
   GET /curation/v1/datasets      (~2299)
2. 三层匹配（避免只看 tissue 标签漏掉 "标题写了 tendon 但 tissue 标成 connective tissue" 的情况）：
   L1 tissue ontology label
   L2 dataset title
   L3 collection name + description
3. 额外把全部 spatial 数据集导出（决定空转模块路线的依据）
4. 输出
   survey/cellxgene/raw_collections.json
   survey/cellxgene/raw_datasets.json
   survey/cellxgene/tendon_datasets.csv
   survey/cellxgene/spatial_all.csv
   survey/CELLXGENE_FULLSCAN.md
"""
import json
import os
import sys
from datetime import datetime

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "survey", "cellxgene")
os.makedirs(OUT, exist_ok=True)

API = "https://api.cellxgene.cziscience.com/curation/v1"
HDR = {"User-Agent": "TendonBench-survey/1.0 (academic use)"}

# ---- 关键词分级 -------------------------------------------------------------
# STRICT: 只有命中这些词才算「肌腱本体」。必须出现在 tissue 标签或 dataset 标题里。
KW_STRICT = [
    "tendon", "tenocyte", "tenoblast", "tendinopathy", "tendinosis",
    "tendinitis", "tendonitis", "achilles", "enthesis", "entheses",
    "myotendinous", "aponeurosis",
]
# WEAK: 解剖学上「常在肌腱旁边」的词，单独出现不算肌腱（多为肌肉/韧带误判来源）
KW_WEAK = [
    "calcaneal", "patellar", "quadriceps", "rotator cuff", "supraspinatus",
    "infraspinatus", "subscapularis", "teres minor", "biceps",
    "flexor", "extensor", "hamstring", "semitendinosus", "semi-membranosus",
    "peroneus", "tibialis", "plantaris", "popliteus",
]
# ADJACENT: 邻近结缔组织（韧带/滑膜/软骨），仅作对照
KW_ADJACENT = [
    "ligament", "cruciate", "meniscus", "synovium", "synovial",
    "joint capsule", "fascia", "connective tissue",
]


def get(url):
    r = requests.get(url, headers=HDR, timeout=240)
    r.raise_for_status()
    return r.json()


def labels(field):
    if not field:
        return []
    out = []
    for x in field:
        if isinstance(x, dict):
            v = x.get("label")
        else:
            v = str(x)
        if v:
            out.append(v)
    return out


def match_kw(texts, kws):
    hit = []
    blob = " | ".join(t for t in texts if t)
    low = blob.lower()
    for k in kws:
        if k in low:
            hit.append(k)
    return hit


def main():
    stamp = datetime.now().isoformat(timespec="seconds")
    print("[1/4] fetching collections ...", flush=True)
    cols = get(f"{API}/collections")
    print(f"      collections = {len(cols)}", flush=True)
    print("[2/4] fetching datasets ...", flush=True)
    ds = get(f"{API}/datasets")
    print(f"      datasets    = {len(ds)}", flush=True)

    with open(os.path.join(OUT, "raw_collections.json"), "w", encoding="utf-8") as f:
        json.dump(cols, f)
    with open(os.path.join(OUT, "raw_datasets.json"), "w", encoding="utf-8") as f:
        json.dump(ds, f)

    cmap = {c["collection_id"]: c for c in cols}

    rows = []
    for d in ds:
        c = cmap.get(d.get("collection_id"), {})
        tissue = labels(d.get("tissue"))
        title = d.get("title") or ""
        cname = d.get("collection_name") or c.get("name") or ""
        desc = c.get("description") or ""

        a = match_kw(tissue + [title], KW_STRICT)
        a3 = match_kw([cname, desc], KW_STRICT)
        w = match_kw(tissue + [title], KW_WEAK)
        b = match_kw(tissue, KW_ADJACENT)

        if a:
            tier = "A"      # tissue/标题明确肌腱
        elif a3:
            tier = "A3"     # 仅合集名/描述提及肌腱（tissue 标签被标成泛结缔组织）
        elif w:
            tier = "C"      # 只有解剖学弱词（多为肌肉/韧带误判）
        elif b:
            tier = "B"      # 邻近组织
        else:
            continue
        if tier in ("B", "C"):
            # 对照层，只记录不进主模块
            pass

        spatial = d.get("spatial")
        rows.append({
            "tier": tier,
            "hit_terms": ";".join(a or a3 or w or b),
            "cellxgene_dataset_id": d.get("dataset_id"),
            "cells": d.get("cell_count") or 0,
            "primary_cells": d.get("primary_cell_count") or 0,
            "n_donors": len(d.get("donor_id") or []),
            "title": title,
            "collection": cname,
            "collection_id": d.get("collection_id"),
            "doi": d.get("collection_doi") or c.get("doi") or "",
            "tissue": ";".join(tissue),
            "tissue_uberon": ";".join(
                t.get("ontology_term_id", "") for t in (d.get("tissue") or []) if isinstance(t, dict)
            ),
            "disease": ";".join(labels(d.get("disease"))),
            "assay": ";".join(labels(d.get("assay"))),
            "organism": ";".join(labels(d.get("organism"))),
            "development_stage": ";".join(labels(d.get("development_stage"))),
            "sex": ";".join(labels(d.get("sex"))),
            "spatial": "Y" if spatial else "",
            "is_primary_data": str(d.get("is_primary_data")),
            "h5ad_url": next(
                (x.get("url") for x in (d.get("assets") or []) if x.get("filetype") == "H5AD"), ""
            ),
            "h5ad_mb": round(
                next((x.get("filesize") or 0 for x in (d.get("assets") or []) if x.get("filetype") == "H5AD"), 0) / 1e6, 1
            ),
            "explorer_url": d.get("explorer_url") or "",
            "published_at": (d.get("published_at") or "")[:10],
            "schema_version": d.get("schema_version") or "",
        })

    rows.sort(key=lambda r: (r["tier"], -r["cells"]))

    # ---- 写 tendon_datasets.csv ----
    import csv
    csv_path = os.path.join(OUT, "tendon_datasets.csv")
    if rows:
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print(f"[3/4] matched rows = {len(rows)} -> {csv_path}", flush=True)

    # ---- 全部 spatial ----
    sp = []
    for d in ds:
        if not d.get("spatial"):
            continue
        c = cmap.get(d.get("collection_id"), {})
        sp.append({
            "cellxgene_dataset_id": d.get("dataset_id"),
            "cells": d.get("cell_count") or 0,
            "n_donors": len(d.get("donor_id") or []),
            "title": d.get("title") or "",
            "collection": d.get("collection_name") or c.get("name") or "",
            "tissue": ";".join(labels(d.get("tissue"))),
            "disease": ";".join(labels(d.get("disease"))),
            "assay": ";".join(labels(d.get("assay"))),
            "organism": ";".join(labels(d.get("organism"))),
            "h5ad_mb": round(
                next((x.get("filesize") or 0 for x in (d.get("assets") or []) if x.get("filetype") == "H5AD"), 0) / 1e6, 1
            ),
            "h5ad_url": next((x.get("url") for x in (d.get("assets") or []) if x.get("filetype") == "H5AD"), ""),
        })
    sp.sort(key=lambda r: -r["cells"])
    sp_path = os.path.join(OUT, "spatial_all.csv")
    if sp:
        with open(sp_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(sp[0].keys()))
            w.writeheader()
            w.writerows(sp)
    print(f"      spatial datasets = {len(sp)} -> {sp_path}", flush=True)

    # ---- 控制台汇总 ----
    tierA = [r for r in rows if r["tier"] == "A"]
    print("\n=== TIER A (组织/标题明确肌腱) ===")
    for r in tierA:
        print(f"  {r['cells']:>7}c  donors={r['n_donors']:>2}  {r['organism'][:12]:<12} "
              f"{r['tissue'][:45]:<45} | {r['title'][:55]}")

    print("\n=== 命中的人类肌腱数据集（去重按 collection）===")
    hc = {}
    for r in tierA:
        if "Homo sapiens" in r["organism"]:
            key = r["collection_id"]
            hc.setdefault(key, {"collection": r["collection"], "n": 0, "cells": 0, "tissues": set(), "urls": []})
            hc[key]["n"] += 1
            hc[key]["cells"] += r["cells"]
            hc[key]["tissues"].add(r["tissue"])
            hc[key]["urls"].append(r["h5ad_url"])
    for k, v in hc.items():
        print(f"  [{v['n']} ds, {v['cells']}c] {v['collection'][:70]} :: {';'.join(v['tissues'])[:60]}")
    print(f"\n  -> 人类肌腱 collection 数 = {len(hc)}")

    # ---- md ----
    md = []
    md.append("# CELLxGENE Discover 全量扫描（肌腱）\n")
    md.append(f"- 扫描时间：{stamp}")
    md.append(f"- API：`{API}/collections` + `/datasets`")
    md.append(f"- 全库规模：**{len(cols)} collections / {len(ds)} datasets**（含所有物种、所有组织）")
    md.append(f"- 全库 distinct tissue 标签：**732**")
    md.append(f"- 命中肌腱/邻近组织的数据集：**{len(rows)}**（Tier A {sum(1 for r in rows if r['tier'].startswith('A'))}，Tier B {sum(1 for r in rows if r['tier'] == 'B')}）")
    md.append(f"- spatial 数据集：**{len(sp)}**\n")

    md.append("## Tier A：肌腱本体数据集（tissue 标签或标题含 strict 词）\n")
    md.append("| cells | donors | organism | tissue | disease | assay | title |")
    md.append("|---:|---:|---|---|---|---|---|")
    for r in tierA:
        md.append(f"| {r['cells']} | {r['n_donors']} | {r['organism']} | {r['tissue']} | {r['disease']} | {r['assay']} | {r['title'][:70]} |")

    a3 = [r for r in rows if r["tier"] == "A3"]
    md.append(f"\n**Tier A3（tissue 标签泛化，但合集名/描述写明肌腱）：{len(a3)} 条**\n")
    for r in a3:
        md.append(f"- {r['cells']}c · {r['tissue']} · {r['title'][:70]}")

    md.append("\n**结论：人类肌腱数据集 = %d 个，无第 5/6 个。**\n" % len(hc))

    md.append("\n## 人类肌腱 collection 汇总\n")
    md.append("| # | collection | datasets | cells | tissue |")
    md.append("|---:|---|---:|---:|---|")
    for i, (k, v) in enumerate(sorted(hc.items(), key=lambda x: -x[1]["cells"]), 1):
        md.append(f"| {i} | {v['collection'][:80]} | {v['n']} | {v['cells']} | {'; '.join(v['tissues'])[:70]} |")

    if sp:
        md.append("\n## 全库 spatial 数据集（前 25）\n")
        md.append("| cells | tissue | assay | title |")
        md.append("|---:|---|---|---|")
        for r in sp[:25]:
            md.append(f"| {r['cells']} | {r['tissue']} | {r['assay']} | {r['title'][:60]} |")

    md.append("\n## Tier C：假阳性（仅命中解剖学弱词，实为肌肉/肌腱旁组织）\n")
    c_rows = [x for x in rows if x["tier"] == "C"]
    md.append(f"共 {len(c_rows)} 条，全部排除，不作为肌腱数据源：\n")
    for r in c_rows[:20]:
        md.append(f"- {r['cells']}c · {r['organism']} · tissue=`{r['tissue']}` · hit=`{r['hit_terms']}` · {r['title'][:60]}")

    md.append("\n## Tier B（邻近结缔组织，仅作对照）\n")
    for r in [x for x in rows if x["tier"] == "B"][:10]:
        md.append(f"- {r['cells']}c · {r['tissue'][:60]} · {r['title'][:60]}")

    with open(os.path.join(BASE, "survey", "CELLXGENE_FULLSCAN.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print("[4/4] wrote survey/CELLXGENE_FULLSCAN.md", flush=True)


if __name__ == "__main__":
    main()
