# -*- coding: utf-8 -*-
"""Parse GSE26051 series matrix + GPL570 annotation -> gene-level matrix + metadata."""
import gzip, re, sys
import pandas as pd, numpy as np

RAW = "/home/user/Doubao/chats/38452692470645506/tendonbench/raw"
OUT = "/home/user/Doubao/chats/38452692470645506/tendonbench/processed"

def read_gpl570(path):
    """probe -> gene symbol (first symbol)."""
    rows = []
    in_table = False
    header = None
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("!platform_table_begin"):
                in_table = True; continue
            if line.startswith("!platform_table_end"):
                break
            if in_table:
                if header is None:
                    header = line.split("\t")
                    continue
                rows.append(line.split("\t"))
    df = pd.DataFrame(rows, columns=header)
    idcol = "ID" if "ID" in df.columns else df.columns[0]
    gcol = None
    for c in df.columns:
        if c.lower().strip() in ("gene symbol", "gene_symbol", "symbol"):
            gcol = c; break
    if gcol is None:
        for c in df.columns:
            if "symbol" in c.lower():
                gcol = c; break
    m = {}
    for pid, sym in zip(df[idcol], df[gcol]):
        if isinstance(sym, str) and sym.strip():
            s = sym.split("///")[0].strip()
            if s and s != "---":
                m[pid] = s
    return m

def parse_series_matrix(path):
    meta_lines = {}
    table = []
    in_table = False
    header = None
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("!series_matrix_table_begin"):
                in_table = True; continue
            if line.startswith("!series_matrix_table_end"):
                break
            if in_table:
                parts = line.split("\t")
                if header is None:
                    header = [p.strip('"') for p in parts]; continue
                table.append([p.strip('"') for p in parts])
            elif line.startswith("!Sample_") or line.startswith("!Series_"):
                key = line.split("\t")[0]
                vals = [p.strip('"') for p in line.split("\t")[1:]]
                meta_lines.setdefault(key, []).append(vals)
    expr = pd.DataFrame(table, columns=header).set_index(header[0])
    expr = expr.apply(pd.to_numeric, errors="coerce")
    return expr, meta_lines, header[1:]

def main():
    probe2gene = read_gpl570(f"{RAW}/GPL570.annot.gz")
    print("probe->gene mappings:", len(probe2gene))
    expr, meta, gsms = parse_series_matrix(f"{RAW}/GSE26051_series_matrix.txt.gz")
    print("expr shape (probes x samples):", expr.shape)
    print("value range:", float(np.nanmin(expr.values)), float(np.nanmax(expr.values)))
    # map probes to genes
    genes = pd.Series({p: probe2gene.get(p, None) for p in expr.index})
    expr_g = expr.copy()
    expr_g["gene"] = genes.values
    expr_g = expr_g.dropna(subset=["gene"])
    expr_g = expr_g.groupby("gene").mean()  # collapse probes per gene
    print("gene-level shape:", expr_g.shape)
    # if values look linear (max>50), log2
    vmax = float(np.nanmax(expr_g.values))
    if vmax > 50:
        expr_g = np.log2(expr_g.clip(lower=1))
        print("applied log2")
    # metadata
    def get(key):
        v = meta.get(key, [])
        return v[0] if v else [""]*len(gsms)
    titles = get("!Sample_title")
    source = get("!Sample_source_name_ch1")
    chars = meta.get("!Sample_characteristics_ch1", [])
    # chars is list of rows (gender, tissue, age, donor, disease state)
    def char_row(prefix):
        for row in chars:
            if row and row[0].startswith(prefix):
                return [x.split(":",1)[1].strip() if ":" in x else x for x in row]
        return [""]*len(gsms)
    md = pd.DataFrame({
        "gsm": gsms,
        "title": titles,
        "source": source,
        "gender": char_row("gender"),
        "tissue": char_row("tissue"),
        "age": char_row("age"),
        "donor": char_row("donor"),
        "disease_state": char_row("disease state"),
    })
    md["label"] = md["disease_state"].map(lambda s: "lesional" if "Lesional" in s else ("non-lesional" if "Non-lesional" in s else "unknown"))
    expr_g.to_parquet(f"{OUT}/gse26051_gene_matrix.parquet")
    md.to_parquet(f"{OUT}/gse26051_meta.parquet")
    print("samples:", len(md), "| labels:", md.label.value_counts().to_dict())
    print("donors:", md.donor.nunique())
    print("saved processed matrices")

if __name__ == "__main__":
    main()
