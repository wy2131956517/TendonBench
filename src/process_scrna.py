#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
GSE317327 (human fetal tendon, snRNA/scRNA) -> pseudobulk module input.

Input : raw/GSE317327_foetal_tendon.h5ad
Output: processed/gse317327_pseudobulk.parquet   gene x sample (sum counts)
        processed/gse317327_meta.parquet        sample-level metadata

Step 1 `inspect`  : dump obs columns / categories, no heavy compute (backed mode)
Step 2 `build`    : aggregate raw counts per obs-group into pseudobulk

Why pseudobulk: the benchmark asks one question per *sample* (donor x tendon),
so single cells must be collapsed to a donor-level profile, which also removes
cell-type-composition artefacts from the prompt.
"""
import os
import sys

import anndata as ad
import numpy as np
import pandas as pd
import scipy.sparse as sp

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "raw", "GSE317327_foetal_tendon.h5ad")
PROC = os.path.join(BASE, "processed")


def inspect():
    a = ad.read_h5ad(RAW, backed="r")
    print("shape:", a.shape)
    print("obs cols:", list(a.obs.columns))
    for c in a.obs.columns:
        v = a.obs[c]
        nu = v.nunique()
        print(f"--- {c}: dtype={v.dtype} nunique={nu}")
        if nu <= 40:
            print("    ", v.value_counts().to_dict())
    print("var cols:", list(a.var.columns)[:20])
    print("obsm:", list(a.obsm.keys()))
    print("layers:", list(a.layers.keys()))
    print("uns:", list(a.uns.keys())[:15])


def pick_group_col(a):
    """Choose the obs column that identifies a biological sample."""
    cands = ["sample", "Sample", "donor", "Donor", "library", "Library",
             "batch", "orig.ident", "pool", "sample_id", "library_id"]
    for c in cands:
        if c in a.obs.columns and 2 <= a.obs[c].nunique() <= 60:
            return c
    # fallback: lowest-cardinality column with >1 category
    best, bestn = None, 10 ** 9
    for c in a.obs.columns:
        n = a.obs[c].nunique()
        if 2 <= n < bestn:
            best, bestn = c, n
    return best


def build():
    a = ad.read_h5ad(RAW)
    gcol = pick_group_col(a)
    print("group column:", gcol, "->", a.obs[gcol].nunique(), "groups")

    X = a.X
    if not sp.issparse(X):
        X = sp.csr_matrix(X)
    X = X.tocsr()

    genes = pd.Index([str(g) for g in a.var_names])
    groups = a.obs[gcol].astype(str).values
    uniq = pd.Index(sorted(pd.unique(groups)))

    cols = []
    for g in uniq:
        idx = np.where(groups == g)[0]
        cols.append(np.asarray(X[idx].sum(axis=0)).ravel())
    pb = pd.DataFrame(np.vstack(cols).T, index=genes, columns=uniq)
    # drop genes detected in <3 samples
    pb = pb[(pb > 0).sum(axis=1) >= 3]
    pb.to_parquet(os.path.join(PROC, "gse317327_pseudobulk.parquet"))

    # metadata: carry over obs columns that are constant per group
    rows = []
    for g in uniq:
        sub = a.obs[groups == g]
        row = {"sample": g, "n_cells": int(len(sub)), "state": "Neonatal",
               "species": "Human", "source": "GSE317327", "modality": "snRNA"}
        for c in sub.columns:
            vals = sub[c].astype(str).unique()
            if len(vals) == 1 and c != gcol:
                row[c] = vals[0]
        # parse pcw age out of any string field
        for c in list(row):
            s = str(row[c]).lower()
            if "pcw" in s:
                import re
                m = re.search(r"(\d{1,2})\s*pcw", s)
                if m:
                    row["age_pcw"] = int(m.group(1))
        rows.append(row)
    meta = pd.DataFrame(rows)
    meta.to_parquet(os.path.join(PROC, "gse317327_meta.parquet"))
    print(meta.to_string(index=False))
    print("pseudobulk:", pb.shape, "-> saved")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "inspect"
    if not os.path.exists(RAW):
        print("MISSING:", RAW)
        sys.exit(1)
    {"inspect": inspect, "build": build}[cmd]()
