#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""PRIDE human tendon proteomics survey (speciesFilter=9606)."""
import os
import time
import csv

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "survey", "other_db")

s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0 TendonBench/1.0 (academic)"})


def get(url, params=None, tries=5):
    delay = 3
    for i in range(tries):
        try:
            r = s.get(url, params=params, timeout=60)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 503):
                time.sleep(delay)
                delay *= 2
                continue
            return None
        except Exception:
            time.sleep(delay)
            delay *= 2
    return None


TERMS = ["tendon", "tendinopathy", "tenocyte", "rotator cuff", "achilles",
         "patellar tendon", "tendinosis"]

rows, seen = [], set()
for term in TERMS:
    for page in range(0, 5):
        d = get("https://www.ebi.ac.uk/pride/ws/archive/v2/search/projects",
                params={"keyword": term, "speciesFilter": 9606,
                        "pageSize": 100, "pageNumber": page})
        if not d:
            break
        new = 0
        for p in d:
            acc = p.get("accession", "")
            if not acc or acc in seen:
                continue
            seen.add(acc)
            new += 1
            rows.append({
                "accession": acc,
                "title": (p.get("title", "") or "")[:200],
                "description": (p.get("projectDescription", "") or "")[:400].replace("\n", " "),
                "publication": (p.get("publicationDate", "") or "")[:10],
                "search_term": term,
            })
        print(f"{term} p{page}: +{new} (total {len(rows)})", flush=True)
        if not d or len(d) < 100:
            break
        time.sleep(1)

# enrich with details (tissue/disease/instrument)
for i, r in enumerate(rows):
    d = get(f"https://www.ebi.ac.uk/pride/ws/archive/v2/projects/{r['accession']}")
    time.sleep(0.6)
    if d:
        r["tissues"] = ";".join(x.get("name", "") for x in (d.get("tissues") or []))
        r["diseases"] = ";".join(x.get("name", "") for x in (d.get("diseases") or []))
        r["instruments"] = ";".join(x.get("name", "") for x in (d.get("instrumentNames") or []))
        r["experiment_types"] = ";".join(x.get("name", "") for x in (d.get("experimentTypes") or []))
        r["n_protein_reports"] = d.get("numProteinReports", "")
    else:
        for k in ("tissues", "diseases", "instruments", "experiment_types", "n_protein_reports"):
            r[k] = ""
    if (i + 1) % 20 == 0:
        print(f"detail {i+1}/{len(rows)}", flush=True)

cols = list(rows[0].keys()) if rows else []
with open(os.path.join(OUT, "pride_human_hits.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
print(f"SAVED {len(rows)} -> pride_human_hits.csv")
