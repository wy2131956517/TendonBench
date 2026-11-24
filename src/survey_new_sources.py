#!/usr/bin/env python
"""Survey additional public tendon datasets via GEO eutils / ENA / ArrayExpress.

Writes survey/NEW_SOURCES.md and survey/new_source_candidates.csv.
"""
import csv
import json
import os
import re
import time

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = requests.Session()
S.trust_env = False
S.headers.update({"User-Agent": "Mozilla/5.0 TendonBench/1.1"})

def get(url, params=None, timeout=60):
    for attempt in range(3):
        try:
            r = S.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r
        except Exception:
            pass
        time.sleep(1 + attempt)
    return None

# ---------- what we already have ----------
existing = set()
for fn in ("survey/gse_catalog.csv", "survey/gse_relevant.csv"):
    p = os.path.join(ROOT, fn)
    if os.path.exists(p):
        with open(p, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                acc = row.get("accession") or row.get("gse") or ""
                if acc.startswith("GSE"):
                    existing.add(acc)

# ---------- GEO eutils: every series mentioning tendon ----------
queries = [
    'tendon[Title] AND "Homo sapiens"[Organism]',
    'tendinopathy[Title] AND "Homo sapiens"[Organism]',
    'tendon[Title/Abstract] AND "Homo sapiens"[Organism] AND GSE[Entry Type]',
]
ids = set()
for q in queries:
    r = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
            {"db": "gds", "term": q, "retmode": "json", "retmax": 500})
    if r:
        try:
            ids.update(r.json()["esearchresult"].get("idlist", []))
        except Exception:
            pass
    time.sleep(0.4)

rows = []
for chunk in [list(ids)[i:i + 100] for i in range(0, len(ids), 100)]:
    r = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
            {"db": "gds", "id": ",".join(chunk), "retmode": "json"})
    if not r:
        continue
    try:
        res = r.json()["result"]
    except Exception:
        continue
    for uid in res.get("uids", []):
        d = res[uid]
        acc = d.get("accession", "")
        if not acc.startswith("GSE"):
            continue
        n = int(d.get("n_samples") or 0)
        rows.append({
            "accession": acc,
            "title": d.get("title", ""),
            "n_samples": n,
            "taxon": d.get("taxon", ""),
            "gdstype": d.get("gdstype", ""),
            "suppfile": d.get("suppfile", ""),
            "already_have": acc in existing,
            "source": "GEO",
        })
    time.sleep(0.4)

# ---------- ENA: human tendon sequencing studies ----------
r = get("https://www.ebi.ac.uk/ena/portal/api/search",
        {"result": "read_study", "query": 'study_title="tendon"',
         "fields": "study_accession,study_title,study_description", "limit": 200,
         "format": "tsv"})
if r:
    seen = set()
    for line in r.text.strip().split("\n")[1:]:
        parts = line.split("\t")
        if len(parts) < 2 or parts[0] in seen:
            continue
        seen.add(parts[0])
        desc = parts[2] if len(parts) > 2 else ""
        rows.append({
            "accession": parts[0], "title": parts[1], "n_samples": 0,
            "taxon": "Homo sapiens" if re.search(r"human|homo", desc, re.I) else "?",
            "gdstype": "ENA study", "suppfile": "", "already_have": False,
            "source": "ENA",
        })

# ---------- ArrayExpress / BioStudies ----------
r = get("https://www.ebi.ac.uk/biostudies/api/v1/search",
        {"query": "tendon", "pageSize": 100})
if r:
    try:
        for hit in r.json().get("hits", []):
            acc = hit.get("accession", "")
            title = hit.get("title", "")
            if not acc:
                continue
            rows.append({
                "accession": acc, "title": title, "n_samples": 0,
                "taxon": "?", "gdstype": "ArrayExpress", "suppfile": "",
                "already_have": False, "source": "ArrayExpress",
            })
    except Exception:
        pass

# dedup
uniq = {}
for row in rows:
    key = (row["source"], row["accession"])
    if key not in uniq or row["n_samples"] > uniq[key]["n_samples"]:
        uniq[key] = row
rows = sorted(uniq.values(), key=lambda x: (x["already_have"], -x["n_samples"], x["accession"]))

csv_path = os.path.join(ROOT, "survey", "new_source_candidates.csv")
with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["accession"])
    w.writeheader()
    w.writerows(rows)

new = [x for x in rows if not x["already_have"]]
msg = [
    "# 新数据源调研（GEO eutils / ENA / ArrayExpress）",
    "",
    f"共有候选 **{len(rows)}** 条，其中未收录 **{len(new)}** 条。",
    "",
    "## 人源 + 有样本量的新候选（按样本数排序）",
    "",
    "| accession | 来源 | 样本数 | 类型 | 标题 | 补充文件 |",
    "|---|---|---:|---|---|---|",
]
for x in sorted([z for z in new if z["n_samples"] >= 4 and ("Homo" in z["taxon"] or z["source"] != "GEO")],
                key=lambda z: -z["n_samples"])[:60]:
    msg.append("| {accession} | {source} | {n_samples} | {gdstype} | {title} | {suppfile} |".format(
        accession=x["accession"], source=x["source"], n_samples=x["n_samples"],
        gdstype=x["gdstype"][:18], title=x["title"].replace("|", "/")[:80],
        suppfile=x["suppfile"].replace("|", "/")[:50]))

with open(os.path.join(ROOT, "survey", "NEW_SOURCES.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(msg) + "\n")
print("candidates", len(rows), "new", len(new))
for x in msg[6:26]:
    print(x)
