#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
CELLxGENE human tendon snRNA -> sample-level pseudobulk (module M3 input).

Why CELLxGENE instead of the GEO original: the GEO h5ad (GSE317327, 3.3GB) was
unreachable at 30 KB/s while CELLxGENE serves the same class of data over a CDN
at ~2 MB/s, already harmonised to the CELLxGENE schema (donor_id / disease / age).

Pseudo-bulk definition used here: per (donor, disease) group, the MEAN of the
cell-level log-normalised expression. Averaging in log space is the standard
"pseudobulk mean profile"; it keeps the prompt identical in shape to the bulk
modules (one number per gene per sample) and removes cell-type-composition
effects that would otherwise leak the label.

Outputs (processed/):
  cellxgene_pseudobulk.parquet   gene x sample
  cellxgene_meta.parquet         sample / state / donor / age / tissue / disease
"""
import os

import anndata as ad
import numpy as np
import pandas as pd
import scipy.sparse as sp

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "raw", "cellxgene")
PROC = os.path.join(BASE, "processed")

FILES = {
    "cellxgene_foetal.h5ad": "foetal",
    "cellxgene_hamstring_healthy.h5ad": "adult_healthy",
    "cellxgene_achilles_healthy.h5ad": "adult_healthy",
    "cellxgene_quadriceps_rupture.h5ad": "mixed",
}


def age_of(stage):
    s = str(stage)
    for tok in s.replace("-", " ").split():
        if tok.isdigit():
            return int(tok)
    return np.nan


def main():
    mats, metas = [], []
    for fn, kind in FILES.items():
        p = os.path.join(RAW, fn)
        if not os.path.exists(p):
            print(f"[skip] {fn} missing")
            continue
        a = ad.read_h5ad(p)
        print(f"== {fn}: {a.shape}")

        # group key = biological sample
        if "sample" in a.obs.columns:
            key = a.obs["sample"].astype(str)
        else:
            key = (a.obs["donor_id"].astype(str) + "|" + a.obs["disease"].astype(str))
        groups = key.values
        uniq = pd.Index(sorted(pd.unique(groups)))

        X = a.X
        if not sp.issparse(X):
            X = sp.csr_matrix(np.asarray(X))
        X = X.tocsr()

        cols = []
        for g in uniq:
            idx = np.where(groups == g)[0]
            cols.append(np.asarray(X[idx].mean(axis=0)).ravel())  # mean log-expr
        # CELLxGENE var_names are Ensembl IDs; gene symbols live in var['feature_name']
        if "feature_name" in a.var.columns:
            symbols = a.var["feature_name"].astype(str)
        else:
            symbols = pd.Series([str(v) for v in a.var_names])
        pb = pd.DataFrame(np.vstack(cols).T,
                          index=[v.upper() for v in symbols], columns=uniq)
        pb = pb[~pb.index.duplicated()]
        mats.append(pb)

        rows = []
        for g in uniq:
            sub = a.obs[groups == g]
            dis = str(sub["disease"].iloc[0]) if "disease" in sub else "normal"
            stage = str(sub["development_stage"].iloc[0]) if "development_stage" in sub else ""
            tissue = str(sub["tissue"].iloc[0]) if "tissue" in sub else ""
            age = age_of(stage)
            if kind == "foetal" or (not np.isnan(age) and age < 18):
                state = "Neonatal"
            elif dis != "normal":
                state = "Pathological"
            elif not np.isnan(age) and age >= 60:
                state = "Aged"          # same-cohort high-age normal donor
            else:
                state = "Mature-healthy"
            rows.append({"sample": g, "state": state, "species": "Human",
                         "source": fn.replace(".h5ad", ""), "donor": str(sub["donor_id"].iloc[0]),
                         "age": age, "tissue": tissue, "disease": dis,
                         "n_cells": int(len(sub)), "modality": "snRNA"})
        metas.append(pd.DataFrame(rows))
        print(f"   groups={len(uniq)} cells={a.n_obs} genes={pb.shape[0]}")

    mat = pd.concat(mats, axis=1, join="inner")
    meta = pd.concat(metas, ignore_index=True)
    meta = meta.set_index("sample").loc[mat.columns].reset_index()

    # --- donor-level collapse: one donor contributing 4 regions must not count as
    # 4 independent samples (pseudo-replication).  Mean of the region profiles.
    meta["donor_key"] = meta["source"] + "|" + meta["donor"].astype(str)
    grp = meta.groupby("donor_key")
    dmat = mat.T.groupby(meta["donor_key"].values).mean().T
    dmeta = grp.agg(state=("state", "first"), species=("species", "first"),
                    source=("source", "first"), donor=("donor", "first"),
                    age=("age", "first"), tissue=("tissue", "first"),
                    disease=("disease", "first"), n_cells=("n_cells", "sum"),
                    n_regions=("sample", "size"), modality=("modality", "first")).reset_index()
    dmeta = dmeta.rename(columns={"donor_key": "sample"})
    mat, meta = dmat, dmeta
    mat.to_parquet(os.path.join(PROC, "cellxgene_pseudobulk.parquet"))
    meta.to_parquet(os.path.join(PROC, "cellxgene_meta.parquet"))
    print("\ncombined:", mat.shape)
    print(meta.to_string(index=False))


if __name__ == "__main__":
    main()
