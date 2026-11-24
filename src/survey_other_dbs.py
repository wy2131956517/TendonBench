#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Survey non-GEO public databases for tendon-related datasets.
One database = one module (mirroring LongevityBench multi-source design).
Output: survey/other_db/<db>_hits.csv + <db>_raw.json

Databases queried (human-priority):
  - ArrayExpress / BioStudies (EBI)      bulk RNA-seq / microarray / scRNA
  - Single Cell Portal (Broad)           scRNA / snRNA
  - PRIDE / ProteomeXchange              proteomics
  - MetaboLights (EBI)                   metabolomics
  - ENCODE / SCREEN                      ATAC-seq / epigenomics
  - GWAS Catalog                         tendon trait associations
  - Zenodo / Europe PMC (supplementary)  catch-all
"""
import json
import os
import sys
import time
import csv

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "survey", "other_db")
os.makedirs(OUT, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TendonBench/1.0 (academic research)",
    "Accept": "application/json",
}

TERMS = [
    "tendon",
    "tendinopathy",
    "tenocyte",
    "rotator cuff",
    "achilles tendon",
    "tendon stem cell",
    "patellar tendon",
    "tendinosis",
]

session = requests.Session()
session.headers.update(HEADERS)


def get_json(url, params=None, retries=3, timeout=60):
    for i in range(retries):
        try:
            r = session.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 503):
                time.sleep(10 * (i + 1))
                continue
            print(f"  [warn] {url} -> HTTP {r.status_code}")
            return None
        except Exception as e:
            print(f"  [warn] {url} -> {type(e).__name__}: {e}")
            time.sleep(5 * (i + 1))
    return None


def save(db, rows, raw=None):
    if raw is not None:
        with open(os.path.join(OUT, f"{db}_raw.json"), "w", encoding="utf-8") as f:
            json.dump(raw, f, ensure_ascii=False, indent=1)
    if not rows:
        print(f"  [!!] {db}: 0 hits")
        return
    cols = sorted({k for r in rows for k in r})
    with open(os.path.join(OUT, f"{db}_hits.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"  [ok] {db}: {len(rows)} hits -> {db}_hits.csv")


def dedup(rows, key):
    seen = set()
    out = []
    for r in rows:
        k = r.get(key)
        if k and k not in seen:
            seen.add(k)
            out.append(r)
    return out


# ---------------------------------------------------------------- ArrayExpress/BioStudies
def survey_biostudies():
    print("[BioStudies/ArrayExpress]")
    rows = []
    for term in TERMS:
        for page in range(1, 4):
            js = get_json(
                "https://www.ebi.ac.uk/biostudies/api/v1/search",
                params={
                    "query": f'"{term}"',
                    "page": page,
                    "pageSize": 25,
                    "type": "study",
                },
            )
            if not js:
                break
            hits = js.get("hits", [])
            if not hits:
                break
            for h in hits:
                rows.append(
                    {
                        "accession": h.get("accession", ""),
                        "title": h.get("title", ""),
                        "type": h.get("type", ""),
                        "release_date": h.get("release_date", ""),
                        "author": h.get("author", ""),
                        "link": f"https://www.ebi.ac.uk/biostudies/{h.get('accession','')}",
                        "search_term": term,
                    }
                )
            time.sleep(1)
    save("biostudies", dedup(rows, "accession"))


# ---------------------------------------------------------------- Single Cell Portal
def survey_scp():
    print("[Single Cell Portal]")
    rows = []
    for term in ["tendon", "tendinopathy", "tenocyte"]:
        js = get_json(
            "https://singlecell.broadinstitute.org/single_cell/api/v1/search",
            params={"type": "study", "terms": term},
        )
        if not js:
            continue
        for m in js.get("matchingAccessions", []):
            rows.append(
                {
                    "accession": m.get("accession", ""),
                    "title": m.get("title", ""),
                    "organ": m.get("organ", ""),
                    "organism": m.get("organism", ""),
                    "disease": m.get("disease", ""),
                    "technology": m.get("technology", ""),
                    "cell_count": m.get("cellCount", ""),
                    "link": f"https://singlecell.broadinstitute.org/single_cell/study/{m.get('accession','')}",
                    "search_term": term,
                }
            )
        time.sleep(1)
    save("scp", dedup(rows, "accession"))


# ---------------------------------------------------------------- PRIDE proteomics
def survey_pride():
    print("[PRIDE/ProteomeXchange]")
    rows = []
    for term in ["tendon", "tendinopathy", "tenocyte", "rotator cuff", "achilles"]:
        for page in range(0, 3):
            js = get_json(
                "https://www.ebi.ac.uk/pride/ws/archive/v2/search/projects",
                params={
                    "keyword": term,
                    "pageNumber": page,
                    "pageSize": 50,
                },
            )
            if not js:
                break
            pr = js.get("_embedded", {}).get("compactprojects", [])
            if not pr:
                break
            for p in pr:
                rows.append(
                    {
                        "accession": p.get("accession", ""),
                        "title": p.get("title", ""),
                        "species": p.get("species", ""),
                        "tissues": p.get("tissues", ""),
                        "diseases": p.get("diseases", ""),
                        "instrument": p.get("instrumentNames", ""),
                        "px_accession": p.get("projectAccession", ""),
                        "link": f"https://www.ebi.ac.uk/pride/projects/{p.get('accession','')}",
                        "search_term": term,
                    }
                )
            time.sleep(1)
    save("pride", dedup(rows, "accession"))


# ---------------------------------------------------------------- MetaboLights
def survey_metabolights():
    print("[MetaboLights]")
    rows = []
    for term in ["tendon", "tendinopathy", "rotator cuff", "achilles"]:
        js = get_json(
            "https://www.ebi.ac.uk/metabolights/ws/studies",
            params={"search": term, "pageSize": 100},
        )
        if not js:
            continue
        content = js.get("content", js if isinstance(js, list) else [])
        if isinstance(content, dict):
            content = content.get("studies", [])
        for s in content:
            rows.append(
                {
                    "accession": s.get("studyIdentifier", s.get("accession", "")),
                    "title": s.get("studyTitle", s.get("title", "")),
                    "organism": s.get("organism", ""),
                    "tissue": s.get("tissue", ""),
                    "study_type": s.get("studyType", ""),
                    "link": f"https://www.ebi.ac.uk/metabolights/ws/studies/{s.get('studyIdentifier', '')}",
                    "search_term": term,
                }
            )
        time.sleep(1)
    save("metabolights", dedup(rows, "accession"))


# ---------------------------------------------------------------- ENCODE
def survey_encode():
    print("[ENCODE]")
    rows = []
    for term in ["tendon", "tenocyte"]:
        js = get_json(
            "https://www.encodeproject.org/search/",
            params={"searchTerm": term, "type": "Experiment", "format": "json", "limit": "all"},
        )
        if not js:
            continue
        for g in js.get("@graph", []):
            rows.append(
                {
                    "accession": g.get("accession", ""),
                    "title": g.get("description", "")[:200],
                    "assay": ";".join(g.get("assay_titles", [])),
                    "biosample": ";".join(
                        b.get("term_name", "") for b in g.get("biosamples", [])
                    )[:200],
                    "organism": ";".join(g.get("organism_names", [])),
                    "link": f"https://www.encodeproject.org/experiments/{g.get('accession','')}/",
                    "search_term": term,
                }
            )
        time.sleep(1)
    save("encode", dedup(rows, "accession"))


# ---------------------------------------------------------------- GWAS Catalog
def survey_gwas():
    print("[GWAS Catalog]")
    rows = []
    for term in ["tendon", "tendinopathy", "rotator cuff", "achilles tendinopathy"]:
        js = get_json(
            "https://www.ebi.ac.uk/gwas/rest/api/efoTraits/search/findByTrait",
            params={"trait": term},
        )
        if not js:
            continue
        for t in js.get("_embedded", {}).get("efoTraits", []):
            rows.append(
                {
                    "trait": t.get("trait", ""),
                    "efo_uri": t.get("uri", ""),
                    "link": t.get("_links", {}).get("studies", {}).get("href", ""),
                    "search_term": term,
                }
            )
        time.sleep(1)
    # also full text association search
    js = get_json(
        "https://www.ebi.ac.uk/gwas/rest/api/studies/search/findByDiseaseTrait",
        params={"diseaseTrait": "tendon"},
    )
    if js:
        for s in js.get("_embedded", {}).get("studies", []):
            rows.append(
                {
                    "trait": s.get("diseaseTrait", {}).get("trait", ""),
                    "efo_uri": s.get("accessionId", ""),
                    "pubmed": s.get("publicationInfo", {}).get("pubmedId", ""),
                    "n_samples": s.get("initialSampleSize", "")[:150],
                    "link": "https://www.ebi.ac.uk/gwas/studies/" + s.get("accessionId", ""),
                    "search_term": "diseaseTrait=tendon",
                }
            )
    save("gwas", rows)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    todo = {
        "biostudies": survey_biostudies,
        "scp": survey_scp,
        "pride": survey_pride,
        "metabolights": survey_metabolights,
        "encode": survey_encode,
        "gwas": survey_gwas,
    }
    for name, fn in todo.items():
        if which in ("all", name):
            try:
                fn()
            except Exception as e:
                print(f"  [ERR] {name}: {type(e).__name__}: {e}")
    print("DONE")
