#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
TendonBench multi-module builder: one database/modality = one module,
mirroring LongevityBench's multi-source structure (NHANES/Olink/GTEx/... ->
GEO-Bulk/GEO-scRNA/GEO-Spatial/GEO-ATAC/PRIDE/...).

Single core question: tendon biological state (Neonatal/Mature-healthy/Aged/Pathological).
Question formats follow the official benchmark: multiclass / pairwise / binary.
Schema: 11 fields identical to official LongevityBench, seed=42, NO SCORING.

Outputs (output/):
  tendonbench_modules.parquet        # combined multi-module volume
  tendonbench_modules_mini.parquet   # 8 per task
  composition_modules.csv
  tendonbench_module_<name>.parquet  # per-module volumes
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
os.makedirs(OUT, exist_ok=True)

SYSTEM = ("You are a biomedical AI specialized in tendon biology, trained on genomic, "
          "transcriptomic, and clinical data.")
rng = random.Random(42)
STATES = ["Neonatal", "Mature-healthy", "Aged", "Pathological"]

# canonical TendonBench panel: 53 tendon genes shared by the human core cohort
# (GSE26051) and the mouse developmental cohort (GSE272888); keeps every module
# asking about the same gene set so modules stay comparable.
PANEL = ['ACAN', 'ACTA2', 'ADAMTS4', 'ADAMTS5', 'ADIPOQ', 'ALPL', 'BGN', 'CCL2', 'COL12A1', 'COL14A1', 'COL1A1', 'COL1A2', 'COL2A1', 'COL3A1', 'COL5A1', 'COL5A2', 'COL6A1', 'COL6A2', 'COL6A3', 'COMP', 'CTGF', 'DCN', 'ELN', 'FABP4', 'FBN1', 'FGF2', 'FMOD', 'IL1B', 'IL6', 'LPL', 'LUM', 'MKX', 'MMP1', 'MMP13', 'MMP14', 'MMP2', 'MMP3', 'MMP9', 'POSTN', 'PPARG', 'PTGS2', 'RUNX2', 'SOX9', 'SP7', 'TAGLN', 'TGFB1', 'THBS4', 'TIMP1', 'TIMP2', 'TNC', 'TNF', 'TNMD', 'TNXB']

SOPT = {s: chr(65 + i) for i, s in enumerate(STATES)}

TASK_SEQ = {}  # global task id counter


def next_task_id():
    n = len(TASK_SEQ) + 4  # TB-0001..0003 reserved by the core four-state volume
    tid = f"TB-{n:04d}"
    TASK_SEQ[tid] = True
    return tid


def make_row(lb_id, pool, name, group, domain, fmt, user, ans, meta):
    return {
        "lb_id": lb_id, "pool": pool, "display_name": name, "display_group": group,
        "domain": domain, "format": fmt, "metric": "accuracy", "units": "",
        "messages": np.array([
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
            {"role": "assistant", "content": ans}], dtype=object),
        "task": lb_id, "metadata": json.dumps(meta, ensure_ascii=False),
    }


def load_dataset(gse):
    mat = pd.read_parquet(os.path.join(PROC, f"{gse}_gene_matrix.parquet"))
    meta = pd.read_parquet(os.path.join(PROC, f"{gse}_meta.parquet"))
    return mat, meta


def standardize(mat, panel=None, n_panel=50):
    """log2(x+1) -> per-sample z-score; optionally restrict to a gene panel.
    Panel priority: provided panel (if >=20 genes overlap) else top-variance genes."""
    # case-insensitive symbol matching (mouse Col1a1 vs human COL1A1)
    up = {str(i).upper(): i for i in mat.index}
    mat = mat.copy()
    mat.index = [str(i).upper() for i in mat.index]
    mat = mat[~mat.index.duplicated()]
    if panel is not None:
        inter = [g for g in panel if g in mat.index]
        if len(inter) >= 20:
            mat = mat.loc[inter]
        else:
            panel = None
    if panel is None:
        var = mat.var(axis=1).nlargest(n_panel)
        mat = mat.loc[var.index]
    _v = mat.values.astype(float)
    # auto-detect already-log-scale matrices (log2 CPM etc.): avoid double log
    if np.nanmax(_v) < 30 and np.nanmin(_v) < 0:
        log = mat.astype(float)
    else:
        log = np.log2(np.clip(mat.astype(float), 0, None) + 1)
    z = (log - log.mean(axis=0)) / log.std(axis=0).replace(0, 1)
    return z


def profile(z, key, n_genes_desc):
    # official layout: one inline paragraph, not one line per gene
    return pf.para({g: float(z.loc[g, key]) for g in z.index}), len(z)


# ---------------------------------------------------------------- bulk module builder
def build_bulk_module():
    """GEO Bulk transcriptomics module (extension datasets beyond the core 115-question volume).
    Datasets: GSE108933 (human fibrotic injury vs normal), GSE291185 (mouse neonatal vs adult)."""
    rows = []
    group = "GEO Tendon Bulk"

    # ---- GSE108933: human Pathological(fibrosis) vs Mature-healthy(normal)
    mat, meta = load_dataset("gse108933")
    z = standardize(mat, panel=PANEL)
    prof_cache = {s: profile(z, s, len(z)) for s in z.columns}
    st_of = dict(zip(meta["sample"], meta["state"]))
    path = [s for s in z.columns if st_of[s] == "Pathological"]
    mh = [s for s in z.columns if st_of[s] == "Mature-healthy"]
    tid_p = next_task_id()
    # full 3 x 3 factorial (9 pairs) instead of a 3-pair diagonal: a 3-item task
    # is too thin to separate a real effect from noise
    pairs = [(p, h) for p in path for h in mh]
    for k_fib, (p, h) in enumerate(pairs):
        a_path = (k_fib % 2 == 1)
        A, B = (p, h) if a_path else (h, p)
        pa, ng = prof_cache[A]
        pb, _ = prof_cache[B]
        u = pf.pair("Which tendon sample is pathological (fibrotic/injured)? "
                    "Answer with one letter.",
                    pf.opts_line(["Sample A", "Sample B"]),
                    f"Sample A profile ({ng} genes)", pa,
                    f"Sample B profile ({ng} genes)", pb)
        meta_row = {"source": "GSE108933", "pair": [A, B], "label": "Pathological",
                    "species": "Human", "disease_state": "peritendinous fibrosis vs normal"}
        rows.append(make_row(tid_p, "geotendon_bulk_fibrosis_pairwise",
                             "GEO Tendon Bulk / Fibrosis Pairwise", group, "transcriptomics",
                             "pairwise", u, "A" if a_path else "B", meta_row))
    tid_b = next_task_id()
    pos_ctr = {"Pathological": 0, "Healthy": 0}
    for s in z.columns:
        is_path = st_of[s] == "Pathological"
        lab = "Pathological" if is_path else "Healthy"
        # alternate option position within each label, so the answer letter is not
        # confounded with class frequency
        pf = (pos_ctr[lab] % 2 == 1)
        pos_ctr[lab] += 1
        labels = ["Pathological", "Healthy"] if pf else ["Healthy", "Pathological"]
        pr, ng = prof_cache[s]
        u = pf.single("Is this tendon pathological (fibrotic/injured) or healthy? "
                      "Answer with one letter.",
                      pf.opts_line(labels),
                      f"Tendon gene expression profile (per-sample z-score, {ng} genes)",
                      pr)
        ans = ("A" if pf else "B") if is_path else ("B" if pf else "A")
        meta_row = {"source": "GSE108933", "species": "Human",
                    "label": "Pathological" if is_path else "Healthy",
                    "disease_state": "peritendinous fibrosis" if is_path else "normal tendon"}
        rows.append(make_row(tid_b, "geotendon_bulk_fibrosis_binary",
                             "GEO Tendon Bulk / Fibrosis Binary", group, "transcriptomics",
                             "binary", u, ans, meta_row))

    # ---- GSE291185: mouse Neonatal vs Mature-healthy (adult)
    mat, meta = load_dataset("gse291185")
    z = standardize(mat, panel=PANEL)
    prof_cache = {s: profile(z, s, len(z)) for s in z.columns}
    st_of = dict(zip(meta["sample"], meta["state"]))
    neo = [s for s in z.columns if st_of[s] == "Neonatal"]
    ad = [s for s in z.columns if st_of[s] == "Mature-healthy"]
    tid_p = next_task_id()
    for i, n in enumerate(neo):
        a = ad[i % len(ad)]
        a_neo = (i % 2 == 1)
        A, B = (n, a) if a_neo else (a, n)
        pa, ng = prof_cache[A]
        pb, _ = prof_cache[B]
        u = pf.pair("Which tendon sample is neonatal? Answer with one letter.",
                    pf.opts_line(["Sample A", "Sample B"]),
                    f"Sample A profile ({ng} genes)", pa,
                    f"Sample B profile ({ng} genes)", pb)
        meta_row = {"source": "GSE291185", "pair": [A, B], "label": "Neonatal",
                    "species": "Mouse", "contrast": "neonatal vs adult"}
        rows.append(make_row(tid_p, "geotendon_bulk_neonatal_pairwise",
                             "GEO Tendon Bulk / Neonatal Pairwise", group, "transcriptomics",
                             "pairwise", u, "A" if a_neo else "B", meta_row))
    tid_b = next_task_id()
    pos_ctr2 = {"Neonatal": 0, "Mature": 0}
    for s in z.columns:
        is_neo = st_of[s] == "Neonatal"
        lab2 = "Neonatal" if is_neo else "Mature"
        nf = (pos_ctr2[lab2] % 2 == 1)
        pos_ctr2[lab2] += 1
        labels = ["Neonatal", "Mature"] if nf else ["Mature", "Neonatal"]
        pr, ng = prof_cache[s]
        u = pf.single("Is this tendon sample neonatal or mature (adult)? "
                      "Answer with one letter.",
                      pf.opts_line(labels),
                      f"Tendon gene expression profile (per-sample z-score, {ng} genes)",
                      pr)
        ans = ("A" if nf else "B") if is_neo else ("B" if nf else "A")
        meta_row = {"source": "GSE291185", "species": "Mouse",
                    "label": "Neonatal" if is_neo else "Mature-healthy",
                    "timepoint": "neonatal" if is_neo else "adult"}
        rows.append(make_row(tid_b, "geotendon_bulk_neonatal_binary",
                             "GEO Tendon Bulk / Neonatal Binary", group, "transcriptomics",
                             "binary", u, ans, meta_row))
    return rows


# ---------------------------------------------------------------- main
def main():
    all_rows = []
    modules = {
        "geo_bulk": build_bulk_module,
        # registered as parsers complete:
        # "geo_scrna": build_scrna_module,
        # "geo_atac": build_atac_module,
        # "geo_spatial": build_spatial_module,
        # "pride_proteomics": build_pride_module,
    }
    per_module_files = {}
    for name, fn in modules.items():
        try:
            rows = fn()
            all_rows.extend(rows)
            per_module_files[name] = rows
            print(f"[ok] module {name}: {len(rows)} questions")
        except Exception as e:
            print(f"[skip] module {name}: {type(e).__name__}: {e}")

    if not all_rows:
        print("NO ROWS - nothing built")
        return
    df = pd.DataFrame(all_rows)
    df.to_parquet(os.path.join(OUT, "tendonbench_modules.parquet"), index=False)
    mini = df.groupby("lb_id", group_keys=False).head(8).reset_index(drop=True)
    mini.to_parquet(os.path.join(OUT, "tendonbench_modules_mini.parquet"), index=False)
    comp = df.groupby(["lb_id", "pool", "display_name", "display_group", "format"]).size().reset_index(name="N")
    comp.to_csv(os.path.join(OUT, "composition_modules.csv"), index=False)
    for name, rows in per_module_files.items():
        pd.DataFrame(rows).to_parquet(
            os.path.join(OUT, f"tendonbench_module_{name}.parquet"), index=False)
    print(comp.to_string(index=False))
    print("TOTAL:", len(df), "| mini:", len(mini), "| tasks:", df.lb_id.nunique())


if __name__ == "__main__":
    main()
