#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Process newly recovered GEO datasets that now have both data and labels.

Sources recovered in the 2026-11-24 round (GEO FTP direct, eutils labels):
  GSE180836 - 31 human tendon RNA-seq, Degenerative vs Traumatic, age/sex/BMI
  GSE298211 - 13 human tendon, symptomatic vs asymptomatic (label from series matrix)
  GSE293788 - 14 human tendon, healthy vs chronic tendinopathy (H/T genotype codes)

Writes processed/extra/<GSE>_matrix.parquet and <GSE>_meta.parquet, same
representation as process_extra_bulk.py (log2(CPM+1), gene symbols).
No questions are built and nothing is scored.
"""
import glob
import json
import gzip
import gzip
import os
import re
import time

import numpy as np
import pandas as pd
import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "raw")
NEW = os.path.join(RAW, "new")
TMP = os.path.join(RAW, "_tmp180836")
OUT = os.path.join(BASE, "processed", "extra")
os.makedirs(OUT, exist_ok=True)

S = requests.Session()
S.trust_env = False
S.headers.update({"User-Agent": "TendonBench/1.1 (academic benchmarking)"})

_MAP_CACHE = os.path.join(BASE, "survey", "ensg_symbol_map.tsv")


def symbol_map(ids):
    """Map Ensembl gene IDs to HGNC symbols via MyGene, with on-disk cache."""
    ids = sorted({str(x).split(".")[0] for x in ids if str(x).startswith("ENSG")})
    cache = {}
    if os.path.exists(_MAP_CACHE):
        with open(_MAP_CACHE, encoding="utf-8") as f:
            for line in f:
                a, b = line.rstrip("\n").split("\t")
                cache[a] = b
    todo = [x for x in ids if x not in cache]
    if todo:
        print("mapping", len(todo), "Ensembl IDs via MyGene...")
        for i in range(0, len(todo), 900):
            batch = todo[i:i + 900]
            for attempt in range(3):
                try:
                    r = S.post("https://mygene.info/v3/query", data={
                        "q": ",".join(batch), "scopes": "ensembl.gene",
                        "fields": "symbol", "species": "human"}, timeout=90)
                    if r.status_code == 200:
                        for rec in r.json():
                            q = rec.get("query", "").split(".")[0]
                            sym = rec.get("symbol")
                            if q and sym:
                                cache[q] = str(sym)
                        break
                except Exception:
                    pass
                time.sleep(1 + attempt)
            print("  mapped", min(i + 900, len(todo)), "/", len(todo))
        with open(_MAP_CACHE, "w", encoding="utf-8") as f:
            for k, v in sorted(cache.items()):
                f.write(f"{k}\t{v}\n")
    return cache


def parse_series_matrix(path):
    """Return (samples list, dict of field -> list of values)."""
    op = gzip.open if path.endswith(".gz") else open
    samples, fields = [], {}
    with op(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("!Sample_geo_accession"):
                samples = [x.strip('"') for x in line.rstrip("\n").split("\t")[1:]]
                fields["Sample_geo_accession"] = [samples]
            elif line.startswith("!Sample_") or line.startswith("!Sample_title"):
                parts = line.rstrip("\n").split("\t")
                key = parts[0].lstrip("!")
                vals = [x.strip('"') for x in parts[1:]]
                if len(vals) == len(samples):
                    fields.setdefault(key, []).append(vals)
    return samples, fields


def char_values(fields, prefix):
    """Collect all characteristics rows starting with prefix -> list of values."""
    for key, rows in fields.items():
        if key.startswith("Sample_characteristics"):
            for row in rows:
                if all(v.lower().startswith(prefix.lower()) for v in row):
                    return [v.split(":", 1)[1].strip() if ":" in v else v for v in row]
    return None


def to_log_cpm(df):
    v = df.values.astype(float)
    finite = v[np.isfinite(v)]
    if finite.size and (finite >= 0).all() and np.nanmax(finite) > 50 and \
            np.allclose(finite[:min(2000, finite.size)], np.round(finite[:min(2000, finite.size)]), atol=1e-6):
        cpm = df.div(df.sum(axis=0), axis=1) * 1e6
        return np.log2(cpm + 1), "log2(CPM+1) from counts"
    return df, "as given"


def save(gse, mat, meta):
    mat.to_parquet(os.path.join(OUT, f"{gse}_matrix.parquet"))
    meta.to_parquet(os.path.join(OUT, f"{gse}_meta.parquet"))
    print(f"  saved {gse}: matrix {mat.shape}, meta {meta.shape}")


# ---------------------------------------------------------------- GSE180836
def process_180836():
    tar_dir = TMP
    files = sorted(glob.glob(os.path.join(tar_dir, "*.gene_counts.txt.gz")))
    mats = {}
    ids = []
    for p in files:
        gsm = os.path.basename(p).split("_")[0]
        df = pd.read_csv(p, sep="\t", usecols=["Feature", "Count"], low_memory=False)
        df = df.dropna(subset=["Feature"]).set_index("Feature")
        df = df[~df.index.duplicated()]
        mats[gsm] = df["Count"].astype(float)
        if len(mats) == 1:
            ids = list(df.index)
    mp = symbol_map(ids)
    mat = pd.DataFrame(mats)
    mat.index = [mp.get(str(x).split(".")[0], str(x).split(".")[0]) for x in mat.index]
    mat = mat[~mat.index.duplicated()].dropna(how="all")
    mat, scale = to_log_cpm(mat)

    samples, fields = parse_series_matrix(os.path.join(RAW, "GSE180836_series_matrix.txt.gz"))
    # map GSM -> row index in series matrix
    order = {s: i for i, s in enumerate(samples)}
    cond = char_values(fields, "condition")
    sex = char_values(fields, "sex")
    age = char_values(fields, "age")
    bmi = char_values(fields, "bmi")
    print("GSE180836 labels:", "cond", sorted(set(cond or [])),
          "sex", sorted(set(sex or [])), "n_age", len(age or []))

    rows = []
    for gsm in mat.columns:
        i = order.get(gsm)
        if i is None:
            rows.append(dict(sample=gsm, group="unknown"))
            continue
        rows.append(dict(
            sample=gsm,
            group=(cond[i] if cond else "unknown"),
            sex=(sex[i] if sex else ""),
            age=float(age[i]) if age and re.match(r"^[\d.]+$", age[i]) else np.nan,
            bmi=float(bmi[i]) if bmi and re.match(r"^[\d.]+$", bmi[i]) else np.nan,
        ))
    meta = pd.DataFrame(rows)
    meta["species"] = "Human"
    meta["source"] = "GSE180836"
    meta["contrast"] = "degenerative vs traumatic rotator cuff tear, human tendon"
    meta["scale"] = scale
    meta["label_status"] = "ok" if (meta.group != "unknown").all() else "partial"
    save("GSE180836", mat, meta)


# ---------------------------------------------------------------- GSE298211
def process_298211():
    mat = pd.read_parquet(os.path.join(OUT, "GSE298211_matrix.parquet"))
    old = pd.read_parquet(os.path.join(OUT, "GSE298211_meta.parquet"))
    samples, fields = parse_series_matrix(os.path.join(NEW, "GSE298211_series_matrix.txt.gz"))
    titles = fields.get("Sample_title", [[]])[0]
    dis = char_values(fields, "disease state")
    tissue = char_values(fields, "tissue")
    print("GSE298211 labels:", sorted(set(dis or [])), sorted(set(tissue or [])))

    # Matrix columns are library names (N1924 etc.). GSM descriptions in
    # survey/gsm_meta/GSE298211.json map library -> GSM; the series matrix maps
    # GSM -> disease state/tissue. Chain the two to recover labels per column.
    gsm_path = os.path.join(BASE, "survey", "gsm_meta", "GSE298211.json")
    gsm_meta = json.load(open(gsm_path, encoding="utf-8")) if os.path.exists(gsm_path) else {}
    lib_to_gsm = {}
    for gsm, rec in gsm_meta.items():
        m = re.search(r"Library name:\s*(\S+)", rec.get("description") or "")
        if m:
            lib_to_gsm[m.group(1).strip()] = gsm
    accessions = fields.get("Sample_geo_accession", [[]])[0]
    gsm_to_label = {g: (d, ti) for g, d, ti in zip(accessions, dis or [], tissue or [])}
    print("  library->gsm:", len(lib_to_gsm), "gsm->label:", len(gsm_to_label))

    meta = pd.DataFrame({"sample": list(mat.columns)})
    groups, tis = [], []
    for col in mat.columns:
        gsm = lib_to_gsm.get(str(col))
        d, ti = gsm_to_label.get(gsm, ("unknown", "unknown"))
        groups.append(d)
        tis.append(ti)
    meta["group"] = groups
    meta["tissue_site"] = tis
    meta["species"] = "Human"
    meta["source"] = "GSE298211"
    meta["contrast"] = "symptomatic vs asymptomatic tendon (hip/shoulder)"
    meta["scale"] = old["scale"].iloc[0] if "scale" in old else ""
    meta["label_status"] = "ok" if "unknown" not in groups else "partial"
    save("GSE298211", mat, meta)


# ---------------------------------------------------------------- GSE293788
def process_293788():
    rawp = os.path.join(RAW, "GSE293788_TENDONseq_counts.tsv.gz")
    # This file has sample names as the FIRST data row and gene IDs in col 0,
    # so pandas' default header inference shifts every column by one.
    with gzip.open(rawp, "rt", encoding="utf-8", errors="replace") as fh:
        header = fh.readline().rstrip("\n").split("\t")
    samples_in_file = [str(x).strip() for x in header]
    names = ["gene_id"] + [f"s{i}" for i in range(len(samples_in_file))]
    df = pd.read_csv(rawp, sep="\t", header=None, skiprows=1, names=names,
                     low_memory=False)
    df.columns = ["gene_id"] + samples_in_file
    mat = df.set_index("gene_id").apply(pd.to_numeric, errors="coerce")
    mp = symbol_map(list(mat.index))
    mat.index = [mp.get(str(x).split(".")[0], str(x).split(".")[0]) for x in mat.index]
    mat = mat[~mat.index.duplicated()].dropna(how="all")
    mat, scale = to_log_cpm(mat)

    samples, fields = parse_series_matrix(os.path.join(NEW, "GSE293788_series_matrix.txt.gz"))
    geno = char_values(fields, "genotype")
    print("GSE293788 labels:", sorted(set(geno or [])))
    # GSM titles are shifted by one from the matrix column names; the GSM
    # description states the exact column name explicitly.
    gsm_path = os.path.join(BASE, "survey", "gsm_meta", "GSE293788.json")
    gsm_meta = json.load(open(gsm_path, encoding="utf-8")) if os.path.exists(gsm_path) else {}
    gsm_to_geno = dict(zip(samples, geno or []))
    col_to_geno = {}
    for gsm, rec in gsm_meta.items():
        m = re.search(r"Column name in \S*counts\.tsv:\s*(\S+)", rec.get("description") or "")
        if m:
            col_to_geno[m.group(1).strip()] = gsm_to_geno.get(gsm, "unknown")
    print("  column->genotype:", len(col_to_geno))
    # H = healthy hamstring tendon, T = chronic tendinopathy rotator cuff (series design)
    lab = {"H": "Healthy", "T": "Pathological"}
    rows = []
    for col in mat.columns:
        g = col_to_geno.get(str(col), "unknown")
        rows.append(dict(sample=col, group=lab.get(g, g), genotype=g))
    meta = pd.DataFrame(rows)
    meta["species"] = "Human"
    meta["source"] = "GSE293788"
    meta["contrast"] = "healthy hamstring (H) vs chronic tendinopathy (T)"
    meta["scale"] = scale
    meta["label_status"] = "ok" if meta.group.isin(["Healthy", "Pathological"]).all() else "partial"
    save("GSE293788", mat, meta)


# ---------------------------------------------------------------- GSE347153
def process_347153():
    """Human Achilles tendon stem/progenitor cells: Mn-Tyr treated vs control."""
    rawp = os.path.join(RAW, "GSE347153_MnTyr_gene_TPM.tsv.gz")
    mat = pd.read_csv(rawp, sep="\t", index_col=0)
    mp = symbol_map(list(mat.index))
    mat.index = [mp.get(str(x).split(".")[0], str(x).split(".")[0]) for x in mat.index]
    mat = mat[~mat.index.duplicated()].dropna(how="all")
    # already TPM; keep as given (same representation as other TPM modules)
    rows = []
    for col in mat.columns:
        g = "Mn-Tyr" if "Mn_Tyr" in col else ("control" if "Con" in col else "unknown")
        rows.append(dict(sample=col, group=g))
    meta = pd.DataFrame(rows)
    meta["species"] = "Human"
    meta["source"] = "GSE347153"
    meta["contrast"] = "Mn-Tyr nanozyme vs control, human Achilles TSPCs (senescence)"
    meta["scale"] = "TPM as given"
    meta["label_status"] = "ok"
    save("GSE347153", mat, meta)


# ---------------------------------------------------------------- GSE108933
def process_108933():
    """Human tendon: peritendinous fibrosis (injury) vs normal, 3+3 FPKM."""
    rawp = os.path.join(NEW, "GSE108933_mRNA_Expression_Profiling.xlsx")
    import openpyxl
    wb = openpyxl.load_workbook(rawp, read_only=True, data_only=True)
    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)
    header = None
    data = []
    for r in rows_iter:
        vals = [x for x in r if x is not None]
        if header is None and vals and str(vals[0]).strip() == "gene_short_name":
            header = [str(x).strip() if x is not None else f"c{i}" for i, x in enumerate(r)]
            continue
        if header is not None:
            data.append(list(r))
    wb.close()
    df = pd.DataFrame(data, columns=header)
    fpkm = [c for c in header if c.endswith("_FPKM")]
    sym_col = next((c for c in header if c == "gene_short_name"), header[0])
    ens_col = next((c for c in header if c == "gene_id"), None)
    mat = df.set_index(sym_col)[fpkm].apply(pd.to_numeric, errors="coerce")
    # prefer gene symbols; fall back to Ensembl mapping for unnamed genes
    missing = mat.index.isna() | (mat.index.astype(str) == "") | (mat.index.astype(str) == "nan")
    if ens_col and missing.any():
        mp = symbol_map(df.loc[missing, ens_col].tolist())
        idx = mat.index.astype(str).tolist()
        for i in np.where(missing)[0]:
            e = str(df.iloc[i][ens_col]).split(".")[0]
            idx[i] = mp.get(e, e)
        mat.index = idx
    mat = mat[~mat.index.duplicated()].dropna(how="all")
    mat.columns = [c.replace("_FPKM", "") for c in mat.columns]
    meta = pd.DataFrame({"sample": list(mat.columns)})
    meta["group"] = ["Pathological" if c in ("WLN", "XJB", "210") else
                     ("Healthy" if c in ("3", "C1-1", "C2") else "unknown")
                     for c in mat.columns]
    meta["species"] = "Human"
    meta["source"] = "GSE108933"
    meta["contrast"] = "peritendinous fibrosis (2-3wk post injury) vs normal tendon"
    meta["scale"] = "FPKM as given"
    meta["label_status"] = "ok" if (meta.group != "unknown").all() else "partial"
    save("GSE108933", mat, meta)


if __name__ == "__main__":
    process_180836()
    process_298211()
    process_293788()
    process_347153()
    process_108933()
    # panel coverage report
    import sys
    sys.path.insert(0, os.path.join(BASE, "src"))
    from process_visium import PANEL
    for gse in ("GSE180836", "GSE298211", "GSE293788", "GSE347153", "GSE108933"):
        m = pd.read_parquet(os.path.join(OUT, f"{gse}_matrix.parquet"))
        hits = [g for g in PANEL if g in m.index]
        print(f"{gse}: panel {len(hits)}/{len(PANEL)}, samples {m.shape[1]}")
