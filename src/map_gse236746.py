#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Map GSE236746 transcript-level FPKM to gene symbols and build a matrix.

The supplementary file is gene-level-in-name but transcript-level in content:
row IDs are ENST accessions. This script maps ENST -> HGNC symbol through
MyGene (cached at survey/enst_symbol_map.tsv), sums FPKM per symbol, and writes
processed/extra/GSE236746_matrix.parquet and _meta.parquet.

No questions are built here.
"""
import os
import sys
import time

import numpy as np
import pandas as pd
import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "raw")
OUT = os.path.join(BASE, "processed", "extra")
CACHE = os.path.join(BASE, "survey", "enst_symbol_map.tsv")
os.makedirs(OUT, exist_ok=True)

S = requests.Session()
S.trust_env = False
S.headers.update({"User-Agent": "TendonBench/1.1 (academic benchmarking)"})


def load_cache():
    c = {}
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as f:
            for line in f:
                a, b = line.rstrip("\n").split("\t")
                c[a] = b
    return c


def map_enst(ids):
    cache = load_cache()
    todo = [x for x in ids if x not in cache]
    print(f"cache {len(cache)}; to map {len(todo)}")
    for i in range(0, len(todo), 900):
        batch = todo[i:i + 900]
        for attempt in range(3):
            try:
                r = S.post("https://mygene.info/v3/query", data={
                    "q": ",".join(batch), "scopes": "ensembl.transcript",
                    "fields": "symbol", "species": "human"}, timeout=120)
                if r.status_code == 200:
                    for rec in r.json():
                        q = rec.get("query", "").split(".")[0]
                        sym = rec.get("symbol")
                        if q:
                            cache[q] = str(sym) if sym else ""
                    break
            except Exception as e:
                print("  retry", type(e).__name__)
            time.sleep(1 + attempt)
        if (i // 900) % 20 == 0:
            print(f"  {i + len(batch)}/{len(todo)}")
    with open(CACHE, "w", encoding="utf-8") as f:
        for k, v in sorted(cache.items()):
            f.write(f"{k}\t{v}\n")
    return cache


def main():
    # The header line is "#ID\tDM-1\t...", i.e. a normal header whose first
    # column name starts with '#'. Passing comment='#' would delete that column
    # and shift every sample, so read it plainly and strip the '#' afterwards.
    df = pd.read_csv(os.path.join(RAW, "GSE236746_mRNA.FPKM.txt.gz"),
                     sep="\t", low_memory=False)
    df.columns = [str(c).strip().lstrip("#") for c in df.columns]
    idcol = df.columns[0]
    samples = [c for c in df.columns if c not in (idcol, "length")]
    print("shape", df.shape, "samples", samples)

    ids = [str(x).split(".")[0] for x in df[idcol]]
    mp = map_enst(sorted(set(ids)))
    df["symbol"] = [mp.get(x, "") for x in ids]
    df = df[df["symbol"] != ""]
    print("mapped rows with symbol:", len(df))

    mat = df.groupby("symbol")[samples].sum()
    mat = mat.replace([np.inf, -np.inf], np.nan).dropna(how="all")
    # log2(FPKM+1) keeps the same scale as the other bulk modules
    mat = np.log2(mat + 1)

    sys.path.insert(0, os.path.join(BASE, "src"))
    from process_visium import PANEL
    hits = [g for g in PANEL if g in mat.index]
    print(f"panel hits {len(hits)}/{len(PANEL)}; missing "
          f"{[g for g in PANEL if g not in mat.index]}")

    meta = pd.DataFrame({
        "sample": samples,
        "group": ["Diabetic" if s.upper().startswith("DM") else
                  ("Non-diabetic" if s.upper().startswith("N") else "unknown")
                  for s in samples],
    })
    meta["species"] = "Human"
    meta["source"] = "GSE236746"
    meta["contrast"] = "diabetic vs non-diabetic rotator cuff tear"
    meta["scale"] = "log2(FPKM+1) summed over transcripts"
    meta["label_status"] = "ok"

    mat.to_parquet(os.path.join(OUT, "GSE236746_matrix.parquet"))
    meta.to_parquet(os.path.join(OUT, "GSE236746_meta.parquet"))
    print("saved", mat.shape, meta.group.value_counts().to_dict())


if __name__ == "__main__":
    main()
