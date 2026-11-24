#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Round 2 survey: fix PRIDE (list response) + Europe PMC literature mining
for tendon multi-omics data accessions across all repositories.

Output: survey/other_db/{pride,europepmc}_hits.csv
"""
import json
import os
import re
import time
import csv

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "survey", "other_db")
os.makedirs(OUT, exist_ok=True)

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 TendonBench/1.0 (academic)"})

ACC_RE = re.compile(
    r"\b(GSE\d+|E-MTAB-\d+|PXD\d{4,7}|MTBLS\d+|S-BIAD\d+|phs\d{6}(?:\.v\d+\.p\d+)?)\b"
)


def save(db, rows):
    if not rows:
        print(f"  [!!] {db}: 0 hits")
        return
    cols = sorted({k for r in rows for k in r})
    with open(os.path.join(OUT, f"{db}_hits.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"  [ok] {db}: {len(rows)} rows -> {db}_hits.csv")


# --------------------------------------------------------------- PRIDE v2 (returns list)
def survey_pride():
    print("[PRIDE]")
    rows, seen = [], set()
    terms = ["tendon", "tendinopathy", "tenocyte", "rotator cuff", "achilles",
             "patellar tendon", "tendinosis", "tendon proteomics"]
    for term in terms:
        for page in range(0, 6):
            try:
                r = session.get(
                    "https://www.ebi.ac.uk/pride/ws/archive/v2/search/projects",
                    params={"keyword": term, "pageNumber": page, "pageSize": 100},
                    timeout=60,
                )
                if r.status_code != 200:
                    print(f"  [warn] {term} p{page} -> HTTP {r.status_code}")
                    break
                data = r.json()
            except Exception as e:
                print(f"  [warn] {term} p{page} -> {e}")
                break
            if not data:
                break
            for p in data:
                acc = p.get("accession", "")
                if acc in seen:
                    continue
                seen.add(acc)
                rows.append(
                    {
                        "accession": acc,
                        "title": p.get("title", ""),
                        "species": ";".join(p.get("species", []) or []) if isinstance(p.get("species"), list) else p.get("species", ""),
                        "tissues": ";".join(p.get("tissues", []) or []) if isinstance(p.get("tissues"), list) else p.get("tissues", ""),
                        "diseases": ";".join(p.get("diseases", []) or []) if isinstance(p.get("diseases"), list) else p.get("diseases", ""),
                        "instruments": ";".join(p.get("instrumentNames", []) or []),
                        "n_files": p.get("fileCount", ""),
                        "publication": (p.get("publicationDate", "") or "")[:10],
                        "search_term": term,
                    }
                )
            time.sleep(1)
    save("pride", rows)


# --------------------------------------------------------------- Europe PMC literature mining
MODALITIES = {
    "proteomics": '"tendon" AND ("proteomics" OR "proteomic" OR "mass spectrometry")',
    "metabolomics": '"tendon" AND ("metabolomics" OR "metabolomic" OR "metabolome")',
    "single_cell": '("tendon" OR "tendinopathy" OR "tenocyte") AND ("single-cell" OR "single cell" OR "scRNA" OR "snRNA")',
    "spatial": '("tendon" OR "tendinopathy" OR "tenocyte") AND ("spatial transcriptomics" OR "spatial proteomics" OR "Visium" OR "MERFISH")',
    "atac": '("tendon" OR "tenocyte" OR "tendinopathy") AND ("ATAC" OR "chromatin accessibility" OR "single-cell ATAC")',
    "methylation": '("tendon" OR "tendinopathy" OR "tenocyte") AND ("DNA methylation" OR "methylome" OR "epigenom*")',
    "aging": '("tendon" OR "tendinopathy") AND ("aging" OR "aged" OR "senescen*")',
    "development": '("tendon" OR "tendinopathy" OR "tenocyte") AND ("development" OR "neonatal" OR "embryonic" OR "postnatal")',
    "bulk_rna_any": '("tendon" OR "tendinopathy" OR "tenocyte" OR "rotator cuff") AND ("RNA-seq" OR "transcriptom*" OR "microarray")',
}


def survey_europepmc():
    print("[Europe PMC literature mining]")
    rows, seen = set(), set()
    for mod, q in MODALITIES.items():
        cursor = None
        for page in range(2):  # up to 2x100 papers per modality
            params = {"query": q, "format": "json", "pageSize": 100,
                      "resultType": "core", "sort": "CITED desc"}
            if cursor:
                params["cursorMark"] = cursor
            try:
                r = session.get(
                    "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                    params=params, timeout=90,
                )
                d = r.json()
            except Exception as e:
                print(f"  [warn] {mod} -> {e}")
                break
            res = d.get("resultList", {}).get("result", [])
            for x in res:
                txt = " ".join(
                    str(x.get(k, "") or "")
                    for k in ("title", "abstractText", "accessionIds",
                              "commentList", "fullTextUrlList", "authorString")
                )
                accs = sorted(set(ACC_RE.findall(txt)))
                pmid = x.get("pmid", "") or x.get("id", "")
                key = (pmid, mod)
                if key in seen or not accs:
                    continue
                seen.add(key)
                rows.add(json.dumps({
                    "pmid": pmid,
                    "doi": x.get("doi", ""),
                    "pubYear": x.get("pubYear", ""),
                    "title": x.get("title", "")[:180],
                    "modality": mod,
                    "accessions": ";".join(accs),
                    "n_citations": x.get("citedByCount", ""),
                }, ensure_ascii=False))
            cursor = d.get("nextCursorMark")
            if not res or cursor is None:
                break
            time.sleep(1)
        print(f"  {mod}: cumulative {len(rows)} paper-accession rows")
    save("europepmc", [json.loads(r) for r in rows])


if __name__ == "__main__":
    survey_pride()
    survey_europepmc()
    print("DONE")
