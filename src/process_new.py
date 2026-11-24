#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Process newly triaged datasets into unified processed/ parquet:
  {gse}_gene_matrix.parquet  (gene x sample, raw values as provided)
  {gse}_meta.parquet         (gsm, sample, state, species, source, modality, extra)
States follow the four-state axis: Neonatal/Mature-healthy/Aged/Pathological.
Relative paths from project root; run from repo root on any OS.
"""
import os
import sys

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "raw")
PROC = os.path.join(BASE, "processed")
os.makedirs(PROC, exist_ok=True)


def save(gse, matrix, meta, modality="bulk_rna"):
    matrix.to_parquet(os.path.join(PROC, f"{gse}_gene_matrix.parquet"))
    meta.to_parquet(os.path.join(PROC, f"{gse}_meta.parquet"), index=False)
    print(f"[ok] {gse}: matrix {matrix.shape}, meta {meta.shape}, "
          f"states={meta['state'].value_counts().to_dict()}")


# ---------------------------------------------------------------- GSE291185
def _unmangle_gene(g):
    """Excel auto-converts gene symbols like 'Mar1'/'Sep15' to datetime; restore text form."""
    import datetime as _dt
    if isinstance(g, (_dt.datetime, _dt.date)):
        return g.strftime("%b") + str(g.day)
    return str(g)


def process_gse291185():
    """Mouse neonatal vs adult tendon cells bulk CPM (xlsx)."""
    gse = "GSE291185"
    df = pd.read_excel(os.path.join(RAW, "GSE291185_CPM.xlsx"))
    df["geneID"] = df["geneID"].map(_unmangle_gene)
    df = df.set_index("geneID")
    meta_rows = []
    for c in df.columns:
        state = "Neonatal" if c.startswith("neo") else "Mature-healthy"
        meta_rows.append({
            "gsm": None, "sample": c, "state": state, "species": "Mouse",
            "source": gse, "modality": "bulk_rna", "timepoint": "neonatal" if c.startswith("neo") else "adult",
        })
    meta = pd.DataFrame(meta_rows)
    df.columns = meta["sample"].tolist()
    save(gse, df, meta)


# ---------------------------------------------------------------- GSE108933
def process_gse108933():
    """Human peritendinous fibrosis (post-injury) vs normal tendon, FPKM."""
    gse = "GSE108933"
    raw = pd.read_excel(os.path.join(RAW, "GSE108933_mRNA_Expression_Profiling.xlsx"),
                        sheet_name="mRNA Expression", header=None, skiprows=17)
    raw = raw.dropna(how="all")
    # columns: 0 gene_short_name, 1 gene_id, 2 biotype, 3 strand, 4 locus, 5 Length,
    # 6-11 FPKM x6, 12-17 counts x6
    hdr = pd.read_excel(os.path.join(RAW, "GSE108933_mRNA_Expression_Profiling.xlsx"),
                        sheet_name="mRNA Expression", header=None, nrows=18)
    fpkm_names = [str(x) for x in hdr.iloc[16, 6:12].tolist()]
    genes = raw[0].astype(str)
    fpkm = raw.iloc[:, 6:12].copy()
    fpkm.columns = fpkm_names
    fpkm.index = genes
    fpkm = fpkm[~fpkm.index.duplicated(keep="first")]
    # state from sample names, verified against GEO page + PMID 30581612:
    # fibrosis = WLN, XJB, 210 ; normal controls = C1-1, C2, 3
    FIBROSIS = {"wln", "xjb", "210"}
    states = []
    for s in fpkm.columns:
        sl = str(s).replace("_FPKM", "").strip().lower()
        states.append("Pathological" if sl in FIBROSIS else "Mature-healthy")
    meta = pd.DataFrame({
        "gsm": None,
        "sample": [str(s) for s in fpkm.columns],
        "state": states,
        "species": "Human", "source": gse, "modality": "bulk_rna",
        "disease_state": ["peritendinous fibrosis" if s == "Pathological" else "normal tendon"
                          for s in states],
    })
    fpkm.columns = meta["sample"].tolist()
    save(gse, fpkm, meta)


if __name__ == "__main__":
    todo = sys.argv[1:] or ["gse291185", "gse108933"]
    fns = {"gse291185": process_gse291185, "gse108933": process_gse108933}
    for k in todo:
        if k in fns:
            fns[k]()
    print("DONE")
