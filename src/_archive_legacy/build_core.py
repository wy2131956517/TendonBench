# -*- coding: utf-8 -*-
"""Focused TendonBench core: ONE question (healthy vs degenerated), official-style formats
(binary + pairwise), replicated per source. Mirrors LongevityBench's single-quantity design."""
import json, random
import numpy as np, pandas as pd

PROC="/home/user/Doubao/chats/38452692470645506/tendonbench/processed"
OUT="/home/user/Doubao/chats/38452692470645506/tendonbench/output"
SYSTEM="You are a biomedical AI specialized in tendon biology, trained on genomic, transcriptomic, and clinical data."
rng=random.Random(42)

def row(lb_id,name,fmt,user,ans,meta):
    return {"lb_id":lb_id,"pool":lb_id,"display_name":name,"display_group":"GEO Tendon",
            "domain":"transcriptomics","format":fmt,"metric":"accuracy","units":"",
            "messages":np.array([{"role":"system","content":SYSTEM},
                                 {"role":"user","content":user},
                                 {"role":"assistant","content":ans}],dtype=object),
            "task":lb_id,"metadata":json.dumps(meta,ensure_ascii=False)}

def profile(s,genes): return "\n".join(f"{g}: {s[g]:.2f}" for g in genes)

def binary_q(prof,ngenes):
    # randomize letter position to avoid bias
    deg_first=rng.random()<0.5
    opts="A. Degenerated  B. Healthy" if deg_first else "A. Healthy  B. Degenerated"
    u=("Is this tendon sample degenerated (tendinopathy) or healthy? Answer with one letter.\n\n"
       f"Options: {opts}\n\nTendon gene expression profile (log2 normalized, {ngenes} tendon-relevant genes):\n{prof}")
    return u,deg_first

def pairwise_q(pA,pB,ngenes):
    u=("Which tendon sample is degenerated (tendinopathic)? Answer with one letter.\n\n"
       "Options: A. Sample A  B. Sample B\n\n"
       f"Sample A expression profile ({ngenes} genes):\n{pA}\n\nSample B expression profile ({ngenes} genes):\n{pB}")
    return u

def main():
    m26=pd.read_parquet(f"{PROC}/gse26051_gene_matrix.parquet")   # genes x samples
    meta26=pd.read_parquet(f"{PROC}/gse26051_meta.parquet").set_index("gsm")
    m19=pd.read_parquet(f"{PROC}/gse190085_gene_matrix.parquet")
    meta19=pd.read_parquet(f"{PROC}/gse190085_meta.parquet")
    genes=sorted(set(m26.index)&set(m19.index))
    ng=len(genes); print("common panel:",ng)
    rows=[]
    # ---- GSE26051 ----
    for s in m26.columns:
        lab=meta26.loc[s,"label"]; deg=(lab=="lesional")
        u,deg_first=binary_q(profile(m26[s],genes),ng)
        ans=("A" if deg_first else "B") if deg else ("B" if deg_first else "A")
        meta={"source":"GSE26051","gsm":s,"donor":str(meta26.loc[s,"donor"]),
              "disease_state":meta26.loc[s,"disease_state"],"platform":"GPL570",
              "label":"degenerated" if deg else "healthy"}
        rows.append(row("TB-0001","GEO Tendon Degeneration / Binary","binary",u,ans,meta))
    # pairwise within donor
    for d,grp in meta26.groupby("donor"):
        if len(grp)!=2: continue
        les=grp[grp.label=="lesional"].index[0]; non=grp[grp.label=="non-lesional"].index[0]
        a_is_deg=rng.random()<0.5
        A,B=(les,non) if a_is_deg else (non,les)
        u=pairwise_q(profile(m26[A],genes),profile(m26[B],genes),ng)
        meta={"source":"GSE26051","donor":str(d),"pair":[A,B],"platform":"GPL570","label":"degenerated"}
        rows.append(row("TB-0002","GEO Tendon Degeneration / Pairwise","pairwise",u,"A" if a_is_deg else "B",meta))
    # ---- GSE190085 ----
    for s in m19.columns:
        deg=(meta19.loc[s,"disease"]=="Diseased")
        u,deg_first=binary_q(profile(m19[s],genes),ng)
        ans=("A" if deg_first else "B") if deg else ("B" if deg_first else "A")
        meta={"source":"GSE190085","sample":s,"donor":meta19.loc[s,"donor"],
              "disease_state":meta19.loc[s,"disease"],"platform":"RNA-seq hg38/ensembl94",
              "label":"degenerated" if deg else "healthy"}
        rows.append(row("TB-0003","GEO Tendon Degeneration / Binary","binary",u,ans,meta))
    # pairwise: match each diseased sample to a healthy sample of same alignment+diameter
    healthy=meta19[meta19.disease=="Healthy"]
    diseased=meta19[meta19.disease=="Diseased"]
    for s in diseased.index:
        al=meta19.loc[s,"alignment"]; di=meta19.loc[s,"diameter"]
        cand=healthy[(healthy.alignment==al)&(healthy.diameter==di)]
        h=cand.index[rng.randrange(len(cand))]
        a_is_deg=rng.random()<0.5
        A,B=(s,h) if a_is_deg else (h,s)
        u=pairwise_q(profile(m19[A],genes),profile(m19[B],genes),ng)
        meta={"source":"GSE190085","pair":[A,B],"matched_condition":f"{al}-{di}",
              "platform":"RNA-seq hg38/ensembl94","label":"degenerated"}
        rows.append(row("TB-0004","GEO Tendon Degeneration / Pairwise","pairwise",u,"A" if a_is_deg else "B",meta))
    df=pd.DataFrame(rows)
    df.to_parquet(f"{OUT}/tendonbench_core.parquet",index=False)
    mini=df.groupby("lb_id",group_keys=False).head(8).reset_index(drop=True)
    mini.to_parquet(f"{OUT}/tendonbench_core_mini.parquet",index=False)
    comp=df.groupby(["lb_id","display_name","format"]).size().reset_index(name="N")
    comp.to_csv(f"{OUT}/composition_core.csv",index=False)
    print(comp.to_string(index=False)); print("CORE total:",len(df),"| mini:",len(mini))

if __name__=="__main__":
    main()
