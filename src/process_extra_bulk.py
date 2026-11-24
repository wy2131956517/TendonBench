#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Parse the supplementary matrices that were downloaded but never processed.

These are datasets already sitting in raw/ (GEO supplementary tables, one
series per study). The benchmark currently uses only 10 datasets; this script
turns the remaining human/mouse tendon bulk series into the same processed
representation used by the released modules, so they can be assigned to a
module later without re-downloading anything.

For each series it writes:
  processed/extra/<GSE>_matrix.parquet   gene x sample, log2(CPM+1) or as given
  processed/extra/<GSE>_meta.parquet     sample, contrast, group, species, source

Labels are recovered from the sample column names (the only label source that
is machine-readable without hand curation). Series whose labels are NOT encoded
in column names are written out as matrices but flagged `label_status =
needs_gsm_metadata`, so nothing is silently guessed.

No questions are built here and nothing is scored.
"""
import os
import re

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "raw")
PROC = os.path.join(BASE, "processed")
OUTDIR = os.path.join(PROC, "extra")
os.makedirs(OUTDIR, exist_ok=True)

# non-sample columns that appear in GEO supplementary tables
META_COLS = {
    "gene id", "gene name", "gene_name", "gene", "genes", "geneid", "gene_id",
    "gene description", "gene_description", "description", "chr", "start", "end",
    "strand", "length", "igv coordinates", "sort0", "ensembl_ids", "ensembl_id",
    "entrez_id", "entrezid", "refseq", "protein_id", "transcript_id", "tx_id",
    "base mean", "base_mean", "log2fc", "log2foldchange", "pvalue", "padj", "pval",
    "stat", "locus", "#id", "id", "uniprot", "symbol",
}

# dataset registry: file, species, label rule, description of the contrast
SERIES = [
    dict(gse="GSE291860", file="GSE291860_read_counts.csv.gz", species="Mouse",
         contrast="hindlimb unloading analogue (lunar) vs normal loading (earth)",
         tissue_field="column"),
    dict(gse="GSE244543", file="GSE244543_deSeq2_NormCounts_011023.txt.gz", species="Human",
         contrast="tendon-on-a-chip: endothelium / TGFb1 / rapamycin conditions"),
    dict(gse="GSE246391", file="GSE246391_deSeq2_NormCounts_091622.txt.gz", species="Human",
         contrast="tendon-on-a-chip II: vascular inflammatory fibrosis"),
    dict(gse="GSE236746", file="GSE236746_mRNA.FPKM.txt.gz", species="Human",
         contrast="rotator cuff tear in diabetic (DM) vs non-diabetic (N) patients"),
    dict(gse="GSE173770", file="GSE173770_TPM.csv.gz", species="Mouse",
         contrast="neonatal vs adult tendon (Treg study), tendon + spleen"),
    dict(gse="GSE289694", file="GSE289694_human_hypertrophic_LF_salmon.merged.gene_counts.tsv.gz",
         species="Human", contrast="hypertrophic (hyp) vs normal (nor) ligamentum flavum",
         tissue="ligament (ligamentum flavum), NOT tendon", in_scope=False),
    dict(gse="GSE298211", file="GSE298211_norm_counts.txt.gz", species="Human",
         contrast="symptomatic vs asymptomatic tendon (labels not in column names)"),
    dict(gse="GSE293788", file="GSE293788_TENDONseq_counts.tsv.gz", species="Human",
         contrast="tendinopathy AMPK cohort (S/T coded, mapping not in column names)"),
    dict(gse="GSE106292", file="GSE106292_Human_Matrix_final.xlsx", species="Human",
         contrast="five musculoskeletal tissues (tendon, ligament, cartilage, bone, muscle)"),
    dict(gse="GSE273566", file="GSE273566_Original_data.txt.gz", species="Human",
         contrast="mechanical loading regimen (static vs MFR25 vs MFR50) in tendon constructs"),
]


def read_table(path):
    if path.endswith(".xlsx"):
        xl = pd.ExcelFile(path)
        return xl.parse(xl.sheet_names[0])
    sep = "\t" if (".tsv" in path or ".txt" in path) else ","
    df = pd.read_csv(path, sep=sep, comment=None, low_memory=False)
    df.columns = [str(c).replace("\ufeff", "").strip() for c in df.columns]
    return df


def split_gene_and_samples(df):
    """Return (gene_series, sample_columns) using the metadata blacklist."""
    cols = list(df.columns)
    lower = [c.lower().strip() for c in cols]
    # prefer a human-readable symbol column over an Ensembl id column
    gene_col = None
    for cand in ("gene name", "gene_names", "gene_name", "symbol", "gene",
                 "gene id", "gene_id", "geneid", "ensembl_ids", "#id"):
        if cand in lower:
            gene_col = cols[lower.index(cand)]
            if cand not in ("ensembl_ids",):
                break
    if gene_col is None:
        gene_col = cols[0]
    samples = [c for c, l in zip(cols, lower)
               if l not in META_COLS and c != gene_col]
    return gene_col, samples


def to_symbol(x):
    s = str(x).strip().strip('"')
    if not s or s.lower() == "nan":
        return None
    return s.upper()


def normalise(df, gene_col, samples, species):
    g = df[gene_col].map(to_symbol)
    mat = df[samples].apply(pd.to_numeric, errors="coerce")
    mat.index = g
    mat = mat[mat.index.notna()]
    mat = mat.groupby(level=0).mean()
    mat = mat.dropna(axis=1, how="all")
    v = mat.values.astype(float)
    finite = v[np.isfinite(v)]
    nonneg = finite.size and (finite >= 0).all()
    integerish = nonneg and np.allclose(finite[:5000], np.round(finite[:5000]), atol=1e-6)
    if integerish and np.nanmax(finite) > 50:
        cpm = mat.div(mat.sum(axis=0), axis=1) * 1e6
        mat = np.log2(cpm + 1)
        scale = "log2(CPM+1) from integer counts"
    elif nonneg:
        mat = np.log2(mat + 1)
        scale = "log2(x+1) from normalised values"
    else:
        scale = "as given (negative values present)"
    return mat, scale, integerish


def label_rule(gse, sample):
    """Recover the group label from the column name only. Returns (group, note)."""
    s = str(sample)
    low = s.lower()
    if gse == "GSE291860":
        cond = "unloaded" if "lunar" in low else ("loaded" if "earth" in low else "unknown")
        tissue = "achilles" if "achilles" in low else (
            "quadriceps" if "quadriceps" in low else (
                "brown_adipose" if "brown" in low else "unknown"))
        return f"{tissue}|{cond}", "tissue and loading condition both in column name"
    if gse == "GSE244543" or gse == "GSE246391":
        return low, "condition in column name"
    if gse == "GSE236746":
        if low.startswith("dm"):
            return "diabetic", "DM prefix"
        if low.startswith("n-") or low.startswith("n_"):
            return "non-diabetic", "N prefix"
        return "unknown", "no rule"
    if gse == "GSE173770":
        age = "neonatal" if low.startswith("neo") else (
            "adult" if low.startswith("adult") else "unknown")
        tissue = "tendon" if "tendon" in low else ("spleen" if "spleen" in low else "unknown")
        return f"{tissue}|{age}", "age and tissue in column name"
    if gse == "GSE289694":
        return ("hypertrophic" if low.startswith("hyp") else
                ("normal" if low.startswith("nor") else "unknown")), "hyp/nor prefix"
    if gse == "GSE298211":
        return "unknown", "labels require GSM characteristics (not captured)"
    if gse == "GSE293788":
        return "unknown", "S/T codes require the study design table"
    if gse == "GSE106292":
        for k in ("tendon", "ligament", "cartilage", "bone", "muscle", "psc"):
            if k in low:
                return k, "tissue in column name"
        return "unknown", "no tissue keyword"
    if gse == "GSE273566":
        if "static" in low:
            return "static", "regimen in column name"
        if "mfr25" in low:
            return "MFR25", "regimen in column name"
        if "mfr50" in low:
            return "MFR50", "regimen in column name"
        return "unknown", "no regimen keyword"
    return "unknown", "no rule"


def main():
    rows = []
    for spec in SERIES:
        path = os.path.join(RAW, spec["file"])
        if not os.path.exists(path):
            print(f"[skip] {spec['gse']}: {spec['file']} missing")
            continue
        try:
            df = read_table(path)
            gene_col, samples = split_gene_and_samples(df)
            if len(samples) < 2:
                print(f"[skip] {spec['gse']}: only {len(samples)} sample columns")
                continue
            mat, scale, counts = normalise(df, gene_col, samples, spec["species"])
            lab = [label_rule(spec["gse"], s) for s in mat.columns]
            groups = [x[0] for x in lab]
            labelled = sum(g != "unknown" for g in groups)

            mat.to_parquet(os.path.join(OUTDIR, f"{spec['gse']}_matrix.parquet"))
            meta = pd.DataFrame({
                "sample": mat.columns, "group": groups,
                "label_note": [x[1] for x in lab],
                "species": spec["species"], "source": spec["gse"],
                "tissue": spec.get("tissue", "tendon"),
                "in_tendon_scope": spec.get("in_scope", True),
                "contrast": spec["contrast"], "scale": scale,
                "n_genes": mat.shape[0],
            })
            meta.to_parquet(os.path.join(OUTDIR, f"{spec['gse']}_meta.parquet"))

            rows.append({"gse": spec["gse"], "species": spec["species"],
                         "samples": len(samples), "genes": mat.shape[0],
                         "labelled": labelled,
                         "label_status": "ok" if labelled == len(samples) else "partial",
                         "scale": scale,
                         "tissue": spec.get("tissue", "tendon"),
                         "in_scope": spec.get("in_scope", True),
                         "contrast": spec["contrast"]})
            print(f"[ok] {spec['gse']}: {mat.shape[0]} genes x {len(samples)} samples "
                  f"({labelled} labelled) | {scale}")
        except Exception as e:
            print(f"[fail] {spec['gse']}: {type(e).__name__}: {e}")

    if not rows:
        print("nothing parsed")
        return
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(OUTDIR, "extra_bulk_summary.csv"), index=False,
             encoding="utf-8-sig")
    print()
    print(t.to_string(index=False))
    print(f"\ntotal new samples: {t['samples'].sum()} | "
          f"labelled: {t['labelled'].sum()} | datasets: {len(t)}")


if __name__ == "__main__":
    main()
