# -*- coding: utf-8 -*-
"""TB-0015 GEO Tendon GeneSet-State / Multiclass: grounded in REAL GSE26051 expression.
For each curated tendon gene set and each sample, classify the set's mean expression as
Up / Down / Unchanged relative to the non-lesional (healthy) reference mean.
Ground truth is computed from real data (label_source = real expression)."""
import json
import pandas as pd, numpy as np

PROC = "/home/user/Doubao/chats/38452692470645506/tendonbench/processed"
OUT = "/home/user/Doubao/chats/38452692470645506/tendonbench/output"
SYSTEM = "You are a biomedical AI specialized in tendon biology, trained on genomic, transcriptomic, and clinical data."

SETS = {
 "Tenogenic-ECM": ["COL1A1","COL1A2","COL3A1","DCN","BGN","FMOD","LUM","TNMD","SCX","MKX","COMP","TNC"],
 "Inflammatory-MMP": ["MMP1","MMP3","MMP13","ADAMTS4","ADAMTS5","IL6","IL1B","PTGS2","CXCL8","TNF"],
 "Chondrogenic": ["ACAN","SOX9","COL2A1","COMP"],
 "Osteogenic": ["RUNX2","SP7","ALPL","SPP1","BGLAP"],
 "Proliferation": ["MKI67","PCNA","BAX","BCL2","CASP3"],
}

def main():
    expr = pd.read_parquet(f"{PROC}/gse26051_gene_matrix.parquet")
    md = pd.read_parquet(f"{PROC}/gse26051_meta.parquet").set_index("gsm")
    non = [g for g in md.index if md.loc[g,"label"]=="non-lesional"]
    rows = []
    for setname, genes in SETS.items():
        present = [g for g in genes if g in expr.index]
        if len(present) < 3:
            continue
        ref_mean = float(expr.loc[present, non].values.mean())
        # tolerance band = 0.5 * std of reference sample-set-means
        ref_sample_means = expr.loc[present, non].mean(axis=0).values
        tol = max(0.15, 0.5*float(np.std(ref_sample_means)))
        for gsm in md.index:
            if md.loc[gsm,"label"] not in ("lesional","non-lesional"):
                continue
            vals = {g: float(expr.loc[g, gsm]) for g in present}
            smean = float(np.mean(list(vals.values())))
            diff = smean - ref_mean
            state = "Up" if diff > tol else ("Down" if diff < -tol else "Unchanged")
            opts = ["Up","Down","Unchanged"]
            ans = {"Up":"A","Down":"B","Unchanged":"C"}[state]
            prof = "\n".join(f"{g}: {v:.2f}" for g,v in vals.items())
            user = (f"Gene set: {setname}\n\nRelative to the healthy (non-lesional) tendon reference "
                    f"(set mean = {ref_mean:.2f}), is this sample's expression of the {setname} gene set "
                    f"upregulated, downregulated, or unchanged? Answer with one letter.\n\n"
                    f"Options: A. Up  B. Down  C. Unchanged\n\n"
                    f"Sample gene expression (log2):\n{prof}")
            meta = {"source":"GSE26051","gsm":gsm,"gene_set":setname,"genes":present,
                    "sample_set_mean":round(smean,3),"reference_mean":round(ref_mean,3),
                    "tolerance":round(tol,3),"state":state,"label_source_category":"real expression"}
            rows.append({"lb_id":"TB-0015","pool":"geo_tendon_geneset_state","display_name":"GEO Tendon GeneSet-State / Multiclass",
                         "display_group":"GEO Tendon GeneSet-State","domain":"transcriptomics","format":"multiclass","metric":"accuracy","units":None,
                         "messages":[{"role":"system","content":SYSTEM},{"role":"user","content":user},{"role":"assistant","content":ans}],
                         "task":"geo_tendon_geneset_state","metadata":json.dumps(meta,ensure_ascii=False)})
    df = pd.DataFrame(rows)
    df.to_parquet(f"{OUT}/geneset_gse26051.parquet", index=False)
    print("TB-0015 geneset items:", len(df))
    print("state distribution:", df.messages.apply(lambda m: m[2]['content']).value_counts().to_dict())

if __name__ == "__main__":
    main()
