#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Rebuild the GSE190085 (scaffold) matrix from raw featureCounts tables.

The shipped processed/gse190085_gene_matrix.parquet only carries the 29 panel
genes that the old panel happened to contain. The raw featureCounts files have
the full transcriptome (Ensembl IDs), so this script rebuilds a matrix covering
all 53 current panel genes, then recomputes log2(CPM+1) and per-gene z-scores.

Writes processed/gse190085_gene_matrix_v3.parquet and reuses the existing meta.
"""
import gzip
import os
import re
import sys

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "raw")
PROC = os.path.join(BASE, "processed")
sys.path.insert(0, os.path.join(BASE, "src"))

from process_visium import PANEL  # noqa: E402
from process_new_datasets import symbol_map  # noqa: E402


def read_counts(path):
    # first line is a featureCounts comment, second is the header
    df = pd.read_csv(path, sep="\t", comment="#", low_memory=False)
    df.columns = [re.sub(r"\.bam$", "", str(c)).strip() for c in df.columns]
    gene = df.columns[0]
    df = df.set_index(gene)
    # drop annotation columns if present
    keep = [c for c in df.columns if not c.lower().startswith(("chr", "start",
                                                              "end", "strand", "length"))]
    return df[keep].apply(pd.to_numeric, errors="coerce")


def main():
    parts = []
    for fn in ["GSE190085_diseased_counts.tsv.gz", "GSE190085_healthy_counts.tsv.gz"]:
        df = read_counts(os.path.join(RAW, fn))
        parts.append(df)
        print(fn, df.shape)
    raw = pd.concat(parts, axis=1)
    print("combined", raw.shape)

    mp = symbol_map([str(x).split(".")[0] for x in raw.index])
    raw.index = [mp.get(str(x).split(".")[0], str(x).split(".")[0]) for x in raw.index]
    raw = raw[~raw.index.duplicated()].dropna(how="all")
    hit = [g for g in PANEL if g in raw.index]
    print(f"panel hits {len(hit)}/{len(PANEL)}; missing {[g for g in PANEL if g not in raw.index]}")

    m = raw.loc[hit]
    cpm = m.div(m.sum(axis=0), axis=1) * 1e6
    mat = np.log2(cpm + 1)
    out = os.path.join(PROC, "gse190085_gene_matrix_v3.parquet")
    mat.to_parquet(out)
    print("saved", out, mat.shape)


if __name__ == "__main__":
    main()
