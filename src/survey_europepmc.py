#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Europe PMC literature mining (robust version).
For each tendon x modality query, keep only papers with text-mined data
accession numbers, then fetch their ACCESSION term lists one by one.
Robust to EBI 503 throttling: exponential backoff + retry.
Output: survey/other_db/europepmc_hits.csv + europepmc_progress.log
"""
import json
import os
import re
import time
import csv
import sys

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "survey", "other_db")
LOG = os.path.join(OUT, "europepmc_progress.log")

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 (academic research; TendonBench survey)"})


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
    print(msg, flush=True)


def get(url, params=None, tries=6):
    delay = 3
    for i in range(tries):
        try:
            r = session.get(url, params=params, timeout=90)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 503):
                time.sleep(delay)
                delay = min(delay * 2, 90)
                continue
            log(f"  HTTP {r.status_code} {url[:80]}")
            return None
        except Exception as e:
            log(f"  {type(e).__name__} {url[:80]}")
            time.sleep(delay)
            delay = min(delay * 2, 90)
    return None


MODALITIES = {
    "proteomics": '(tendon OR tendinopathy OR tenocyte OR "rotator cuff") AND (proteomic* OR "mass spectrometry")',
    "metabolomics": '(tendon OR tendinopathy OR tenocyte OR "rotator cuff") AND (metabolom* OR metabolome)',
    "single_cell": '(tendon OR tendinopathy OR tenocyte) AND ("single-cell" OR "single cell" OR scRNA OR snRNA)',
    "spatial": '(tendon OR tendinopathy OR tenocyte) AND ("spatial transcriptomic*" OR Visium OR MERFISH OR "spatial proteomic*")',
    "atac": '(tendon OR tenocyte OR tendinopathy) AND (ATAC OR "chromatin accessibility")',
    "methylation": '(tendon OR tendinopathy OR tenocyte) AND ("DNA methylation" OR methylome OR epigenom*)',
    "aging": '(tendon OR tendinopathy) AND (aging OR aged OR senescen*)',
    "development": '(tendon OR tenocyte) AND (development OR neonatal OR embryonic OR postnatal OR "maturation")',
    "bulk_rna": '(tendon OR tendinopathy OR tenocyte OR "rotator cuff") AND ("RNA-seq" OR transcriptom* OR microarray)',
}

KEEP_RE = re.compile(r"^(GSE\d+|E-MTAB-\d+|PXD\d{4,7}|MTBLS\d+|S-BIAD\d+|phs\d{6}.*)$")


def main():
    rows, seen_papers = [], set()
    for mod, q in MODALITIES.items():
        query = f"({q}) AND hasTMAccessionNumbers:y"
        got = 0
        for page in range(1, 3):
            d = get(
                "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                params={"query": query, "format": "json", "pageSize": 100,
                        "resultType": "core", "sort": "CITED desc", "page": page},
            )
            if not d:
                break
            res = d.get("resultList", {}).get("result", [])
            if not res:
                break
            for x in res:
                src, xid = x.get("source", ""), x.get("id", "")
                key = (src, xid)
                if key in seen_papers:
                    continue
                tm = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{src}/{xid}/textMinedTerms/ACCESSION")
                time.sleep(1.2)
                if not tm:
                    continue
                seen_papers.add(key)
                accs = set()
                for st in tm.get("semanticTypeList", []) or []:
                    for ann in st.get("dbAnnotationList", []) or []:
                        t = ann.get("term", "")
                        if KEEP_RE.match(t):
                            accs.add(t)
                # also scan abstract
                abs_accs = set(re.findall(r"\b(GSE\d+|E-MTAB-\d+|PXD\d{4,7}|MTBLS\d+|S-BIAD\d+)\b",
                                          x.get("abstractText", "") or ""))
                accs |= abs_accs
                if accs:
                    got += 1
                    rows.append({
                        "pmid": x.get("pmid", "") or xid,
                        "pubYear": x.get("pubYear", ""),
                        "title": (x.get("title", "") or "")[:180],
                        "modality": mod,
                        "accessions": ";".join(sorted(accs)),
                        "n_citations": x.get("citedByCount", ""),
                        "isOpenAccess": x.get("isOpenAccess", ""),
                    })
            log(f"{mod} p{page}: +{got} papers w/ accessions (total {len(rows)})")
        time.sleep(2)

    if rows:
        cols = sorted(rows[0].keys())
        with open(os.path.join(OUT, "europepmc_hits.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        log(f"SAVED {len(rows)} rows -> europepmc_hits.csv")
    else:
        log("NO ROWS")
    log("DONE")


if __name__ == "__main__":
    main()
