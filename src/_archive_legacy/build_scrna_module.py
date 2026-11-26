#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Module M3: CELLxGENE human tendon snRNA (donor-level pseudobulk).

Question formats follow LongevityBench exactly: one letter answer, options A/B/...,
profile printed as "GENE: z" lines.

Four states in ONE species:
  Neonatal        foetal atlas, 8 donors (13 / 18 / 21 pcw; DEV15983-16569 + pooled 16171/16135)
  Mature-healthy  hamstring 4 + Achilles 45/51/58y + quadriceps normal 25/29/44y
  Aged            Achilles normal donors 74 / 76 y
  Pathological    ruptured quadriceps, 3 donors (67 / 69 / 75 y)

Declared confound: rupture donors are old, so Pathological-vs-Mature also carries
age; the same-study quadriceps normals control protocol but not age. Written into
every metadata row so the paper can report it honestly.
"""
import json
import os
import random

import numpy as np
import pandas as pd

import promptfmt as pf

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "processed")
OUT = os.path.join(BASE, "output")

SYSTEM = ("You are a biomedical AI specialized in tendon biology, trained on genomic, "
          "transcriptomic, and clinical data.")
STATES = ["Neonatal", "Mature-healthy", "Aged", "Pathological"]
SOPT = {s: chr(65 + i) for i, s in enumerate(STATES)}
PANEL = ["ACAN", "ACTA2", "ADAMTS4", "ADAMTS5", "ADIPOQ", "ALPL", "BGN", "CCL2", "COL12A1",
         "COL14A1", "COL1A1", "COL1A2", "COL2A1", "COL3A1", "COL5A1", "COL5A2", "COL6A1",
         "COL6A2", "COL6A3", "COMP", "CTGF", "DCN", "ELN", "FABP4", "FBN1", "FGF2", "FMOD",
         "IL1B", "IL6", "LPL", "LUM", "MKX", "MMP1", "MMP13", "MMP14", "MMP2", "MMP3",
         "MMP9", "POSTN", "PPARG", "PTGS2", "RUNX2", "SOX9", "SP7", "TAGLN", "TGFB1",
         "THBS4", "TIMP1", "TIMP2", "TNC", "TNF", "TNMD", "TNXB"]

# task ids continue after the bulk module (TB-0004..TB-0007)
IDS = {
    "multiclass": "TB-0008",
    "neonatal_binary": "TB-0009",
    "neonatal_pairwise": "TB-0010",
    "rupture_binary": "TB-0011",
    "rupture_pairwise": "TB-0012",
    "aged_pairwise": "TB-0013",
}

rng = random.Random(42)


def row(lb_id, pool, name, fmt, user, ans, meta):
    return {
        "lb_id": lb_id, "pool": pool, "display_name": name,
        "display_group": "CELLxGENE Tendon snRNA",
        "domain": "transcriptomics", "format": fmt, "metric": "accuracy", "units": "",
        "messages": np.array([
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
            {"role": "assistant", "content": ans}], dtype=object),
        "task": lb_id, "metadata": json.dumps(meta, ensure_ascii=False),
    }


def main():
    mat = pd.read_parquet(os.path.join(PROC, "cellxgene_pseudobulk.parquet"))
    meta = pd.read_parquet(os.path.join(PROC, "cellxgene_meta.parquet")).set_index("sample")

    mat = mat.copy()
    mat.index = [str(g).upper() for g in mat.index]
    mat = mat[~mat.index.duplicated()]
    panel = [g for g in PANEL if g in mat.index]
    z = mat.loc[panel]
    z = (z - z.mean(axis=0)) / z.std(axis=0).replace(0, 1)   # already log-normalised
    ng = len(z)

    st_of = meta["state"].to_dict()
    # official layout: one inline paragraph of "GENE: value" per sample
    prof = {s: pf.para({g: float(z.loc[g, s]) for g in z.index}) for s in z.columns}

    def pick(state):
        return [c for c in z.columns if st_of[c] == state]

    neo, mh, aged, path = pick("Neonatal"), pick("Mature-healthy"), pick("Aged"), pick("Pathological")
    ach_mature = [c for c in mh if "achilles" in str(meta.loc[c, "source"]).lower()]
    quad_norm = [c for c in mh if "quadriceps" in str(meta.loc[c, "source"]).lower()]
    print("states:", {k: len(v) for k, v in
                      [("Neonatal", neo), ("Mature", mh), ("Aged", aged), ("Path", path)]})
    print("achilles mature:", ach_mature, "\nquad normal:", quad_norm)

    rows = []

    # ---------- 1. four-state multiclass
    for s in z.columns:
        opts = "  ".join(f"{SOPT[k]}. {k}" for k in STATES)
        u = ("Which biological state is this tendon in? Answer with one letter.\n\n"
             f"Options: {opts}\n\n"
             f"Tendon single-nucleus pseudobulk profile (per-sample standardized, {ng} genes):\n"
             f"{prof[s]}")
        rows.append(row(IDS["multiclass"], "geotendon_scrna_state_multiclass",
                        "CELLxGENE snRNA / Four-state", "multiclass", u, SOPT[st_of[s]],
                        {"state": st_of[s], "species": "Human", "modality": "snRNA",
                         "source": meta.loc[s, "source"], "donor": meta.loc[s, "donor"],
                         "age": None if pd.isna(meta.loc[s, "age"]) else int(meta.loc[s, "age"]),
                         "tissue": meta.loc[s, "tissue"], "n_cells": int(meta.loc[s, "n_cells"])}))

    # ---------- 2. Neonatal vs adult binary
    pos = {"Neonatal": 0, "Adult": 0}
    for s in neo + mh:
        is_neo = st_of[s] == "Neonatal"
        lab = "Neonatal" if is_neo else "Adult"
        flip = (pos[lab] % 2 == 1)
        pos[lab] += 1
        opts = "A. Adult  B. Neonatal" if flip else "A. Neonatal  B. Adult"
        ans = ("B" if flip else "A") if is_neo else ("A" if flip else "B")
        u = ("Is this human tendon sample neonatal (foetal) or adult? Answer with one letter.\n\n"
             f"Options: {opts}\n\n"
             f"Tendon single-nucleus pseudobulk profile (per-sample standardized, {ng} genes):\n"
             f"{prof[s]}")
        rows.append(row(IDS["neonatal_binary"], "geotendon_scrna_neonatal_binary",
                        "CELLxGENE snRNA / Neonatal Binary", "binary", u, ans,
                        {"label": "Neonatal" if is_neo else "Adult", "species": "Human",
                         "modality": "snRNA", "source": meta.loc[s, "source"], "sample": s,
                         "donor": meta.loc[s, "donor"],
                         "age": None if pd.isna(meta.loc[s, "age"]) else int(meta.loc[s, "age"])}))

    # ---------- 3. Neonatal vs adult pairwise
    for i, n in enumerate(neo):
        a = mh[i % len(mh)]
        flip = (i % 2 == 1)
        A, B = (n, a) if not flip else (a, n)
        u = ("Which human tendon sample is neonatal (foetal)? Answer with one letter.\n\n"
             "Options: A. Sample A  B. Sample B\n\n"
             f"Sample A profile ({ng} genes):\n{prof[A]}\n\nSample B profile ({ng} genes):\n{prof[B]}")
        rows.append(row(IDS["neonatal_pairwise"], "geotendon_scrna_neonatal_pairwise",
                        "CELLxGENE snRNA / Neonatal Pairwise", "pairwise", u,
                        "A" if not flip else "B",
                        {"samples": [A, B], "answer_label": "Neonatal", "species": "Human",
                         "modality": "snRNA", "states": [st_of[A], st_of[B]],
                         "sources": [meta.loc[A, "source"], meta.loc[B, "source"]]}))

    # ---------- 4. rupture vs healthy binary + pairwise (same study)
    pos2 = {"Pathological": 0, "Healthy": 0}
    for s in path + quad_norm:
        is_p = st_of[s] == "Pathological"
        lab2 = "Pathological" if is_p else "Healthy"
        flip = (pos2[lab2] % 2 == 1)
        pos2[lab2] += 1
        opts = "A. Healthy  B. Pathological" if flip else "A. Pathological  B. Healthy"
        ans = ("B" if flip else "A") if is_p else ("A" if flip else "B")
        u = ("Is this human tendon sample ruptured (pathological) or healthy? "
             "Answer with one letter.\n\n"
             f"Options: {opts}\n\n"
             f"Tendon single-nucleus pseudobulk profile (per-sample standardized, {ng} genes):\n"
             f"{prof[s]}")
        rows.append(row(IDS["rupture_binary"], "geotendon_scrna_rupture_binary",
                        "CELLxGENE snRNA / Rupture Binary", "binary", u, ans,
                        {"label": "Pathological" if is_p else "Healthy", "species": "Human",
                         "modality": "snRNA", "source": meta.loc[s, "source"], "sample": s,
                         "donor": meta.loc[s, "donor"],
                         "age": None if pd.isna(meta.loc[s, "age"]) else int(meta.loc[s, "age"]),
                         "confound": "rupture donors 67-75y vs control 25-44y (age co-varies)"}))

    k = 0
    for p in path:
        for q in quad_norm:
            flip = (k % 2 == 1)
            k += 1
            A, B = (p, q) if not flip else (q, p)
            u = ("Which human quadriceps tendon sample is ruptured? Answer with one letter.\n\n"
                 "Options: A. Sample A  B. Sample B\n\n"
                 f"Sample A profile ({ng} genes):\n{prof[A]}\n\n"
                 f"Sample B profile ({ng} genes):\n{prof[B]}")
            rows.append(row(IDS["rupture_pairwise"], "geotendon_scrna_rupture_pairwise",
                            "CELLxGENE snRNA / Rupture Pairwise", "pairwise", u,
                            "A" if not flip else "B",
                            {"samples": [A, B], "answer_label": "Pathological", "species": "Human",
                             "modality": "snRNA", "states": [st_of[A], st_of[B]],
                             "sources": [meta.loc[A, "source"], meta.loc[B, "source"]],
                             "confound": "rupture donors 67-75y vs control 25-44y (age co-varies)"}))

    # ---------- 5. Aged vs Mature pairwise (same Achilles cohort)
    k2 = 0
    for a in aged:
        for m in ach_mature:
            flip = (k2 % 2 == 1)
            k2 += 1
            A, B = (a, m) if not flip else (m, a)
            u = ("Which Achilles tendon sample is from an aged donor? Answer with one letter.\n\n"
                 "Options: A. Sample A  B. Sample B\n\n"
                 f"Sample A profile ({ng} genes):\n{prof[A]}\n\n"
                 f"Sample B profile ({ng} genes):\n{prof[B]}")
            rows.append(row(IDS["aged_pairwise"], "geotendon_scrna_aged_pairwise",
                            "CELLxGENE snRNA / Aged Pairwise", "pairwise", u,
                            "A" if not flip else "B",
                            {"samples": [A, B], "answer_label": "Aged", "species": "Human",
                             "modality": "snRNA", "states": [st_of[A], st_of[B]],
                             "sources": [meta.loc[A, "source"], meta.loc[B, "source"]],
                             "ages": [meta.loc[a, "age"], meta.loc[m, "age"]]}))

    df = pd.DataFrame(rows)
    os.makedirs(OUT, exist_ok=True)
    df.to_parquet(os.path.join(OUT, "tendonbench_module_geo_scrna.parquet"), index=False)
    comp = df.groupby(["lb_id", "pool", "display_name", "format"]).size().reset_index(name="N")
    print(comp.to_string(index=False))
    print("TOTAL", len(df))


if __name__ == "__main__":
    main()
