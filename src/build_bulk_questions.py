# -*- coding: utf-8 -*-
"""Build official-format questions for GSE26051 bulk tasks (TB-0002 binary, TB-0003 pairwise)."""
import json, random
import pandas as pd, numpy as np

PROC = "/home/user/Doubao/chats/38452692470645506/tendonbench/processed"
OUT = "/home/user/Doubao/chats/38452692470645506/tendonbench/output"
random.seed(42)

SYSTEM = "You are a biomedical AI specialized in tendon biology, trained on genomic, transcriptomic, and clinical data."

PANEL = ["COL1A1","COL1A2","COL3A1","COL5A1","COL5A2","COL6A1","COL6A2","COL6A3",
         "COL12A1","COL14A1","DCN","BGN","FMOD","LUM","KERA","COMP","TNC","TNMD",
         "SCX","MKX","THBS4","ELN","FBN1","POSTN","MMP1","MMP2","MMP3","MMP9",
         "MMP13","ADAMTS4","ADAMTS5","TIMP1","TIMP2","IL6","IL1B","PTGS2","TNF",
         "CXCL8","VEGFA","HIF1A","ACAN","SOX9","COL2A1","RUNX2","SP7","ALPL",
         "SPP1","MKI67","PCNA","BAX","BCL2","CASP3"]

def profile_text(expr, gsm, panel):
    lines = []
    for g in panel:
        if g in expr.index:
            v = float(expr.loc[g, gsm])
            lines.append(f"{g}: {v:.2f}")
    return "\n".join(lines)

def make_row(lb_id, pool, display_name, display_group, domain, fmt, metric, units, user, answer, metadata):
    return {
        "lb_id": lb_id, "pool": pool, "display_name": display_name,
        "display_group": display_group, "domain": domain, "format": fmt,
        "metric": metric, "units": units,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
            {"role": "assistant", "content": answer},
        ],
        "task": pool, "metadata": json.dumps(metadata, ensure_ascii=False),
    }

def main():
    expr = pd.read_parquet(f"{PROC}/gse26051_gene_matrix.parquet")
    md = pd.read_parquet(f"{PROC}/gse26051_meta.parquet").set_index("gsm")
    panel = [g for g in PANEL if g in expr.index]
    print("panel genes present:", len(panel), "/", len(PANEL))
    rows = []
    # TB-0002 binary: A=Lesional, B=Non-lesional
    for gsm in md.index:
        r = md.loc[gsm]
        if r["label"] not in ("lesional","non-lesional"):
            continue
        prof = profile_text(expr, gsm, panel)
        user = ("Is this tendon sample lesional (tendinopathy) or non-lesional (healthy)? "
                "Answer with one letter.\n\nOptions: A. Lesional  B. Non-lesional\n\n"
                f"Tendon gene expression profile (log2 normalized, {len(panel)} tendon-relevant genes):\n{prof}")
        ans = "A" if r["label"]=="lesional" else "B"
        meta = {"source":"GSE26051","gsm":gsm,"donor":str(r["donor"]),"age":str(r["age"]),
                "gender":r["gender"],"tissue":r["tissue"],"disease_state":r["disease_state"],
                "platform":"GPL570","label":r["label"]}
        rows.append(make_row("TB-0002","geo_tendon_degeneration_binary","GEO Tendon Degeneration / Binary",
                             "GEO Tendon Degeneration","transcriptomics","binary","accuracy",None,user,ans,meta))
    # TB-0003 pairwise: same donor, lesional vs non-lesional, randomized order
    pairs = 0
    for donor, grp in md.groupby("donor"):
        les = grp[grp.label=="lesional"]
        non = grp[grp.label=="non-lesional"]
        if len(les)>=1 and len(non)>=1:
            lg = les.index[0]; ng = non.index[0]
            order = [(lg,"lesional"),(ng,"non-lesional")]
            random.shuffle(order)
            (gA,sA),(gB,sB) = order
            pa = profile_text(expr,gA,panel); pb = profile_text(expr,gB,panel)
            user = ("Which tendon sample is lesional (tendinopathy), based on its gene expression profile? "
                    "Answer with one letter.\n\nOptions: A. Sample A  B. Sample B\n\n"
                    f"Sample A (log2, {len(panel)} genes):\n{pa}\n\nSample B (log2, {len(panel)} genes):\n{pb}")
            ans = "A" if sA=="lesional" else "B"
            meta = {"source":"GSE26051","donor":str(donor),
                    "sample_A":{"gsm":gA,"state":sA},"sample_B":{"gsm":gB,"state":sB},
                    "platform":"GPL570"}
            rows.append(make_row("TB-0003","geo_tendon_degeneration_pairwise","GEO Tendon Degeneration / Pairwise",
                                 "GEO Tendon Degeneration","transcriptomics","pairwise","accuracy",None,user,ans,meta))
            pairs += 1
    df = pd.DataFrame(rows)
    df.to_parquet(f"{OUT}/bulk_gse26051.parquet", index=False)
    print("TB-0002 binary:", (df.lb_id=="TB-0002").sum(), "| TB-0003 pairwise:", pairs)
    print("total rows:", len(df))
    # token estimate
    import statistics
    toks = [len(str(r["messages"][1]["content"]))//4 for _,r in df.iterrows()]
    print("median user tokens (approx):", int(statistics.median(toks)))

if __name__ == "__main__":
    main()
