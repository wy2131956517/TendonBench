# -*- coding: utf-8 -*-
"""TendonBench state-axis benchmark: ONE question (tendon biological state: Neonatal /
Mature-healthy / Aged / Pathological), asked in the paper's formats (multiclass / pairwise / binary).
Human states from GSE26051 (GPL570, real donor ages); Neonatal from mouse GSE272888 P0.
Per-sample z-score normalization mitigates cross-species/platform batch. NO scoring here."""
import json, os, random
import numpy as np, pandas as pd

import promptfmt as pf

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "processed")
OUT = os.path.join(BASE, "output")
SYSTEM="You are a biomedical AI specialized in tendon biology, trained on genomic, transcriptomic, and clinical data."
rng=random.Random(42)
STATES=["Neonatal","Mature-healthy","Aged","Pathological"]
SOPT={s:chr(65+i) for i,s in enumerate(STATES)}  # A B C D

def row(lb_id,pool,name,fmt,user,ans,meta):
    return {"lb_id":lb_id,"pool":pool,"display_name":name,"display_group":"GEO Tendon State",
            "domain":"transcriptomics","format":fmt,"metric":"accuracy","units":"",
            "messages":np.array([{"role":"system","content":SYSTEM},{"role":"user","content":user},
                                 {"role":"assistant","content":ans}],dtype=object),
            "task":lb_id,"metadata":json.dumps(meta,ensure_ascii=False)}

def main():
    m26=pd.read_parquet(f"{PROC}/gse26051_gene_matrix.parquet")
    meta26=pd.read_parquet(f"{PROC}/gse26051_meta.parquet").set_index("gsm")
    m27=pd.read_parquet(f"{PROC}/gse272888_gene_matrix.parquet")
    meta27=pd.read_parquet(f"{PROC}/gse272888_meta.parquet")
    genes=sorted(set(m26.index)&set(m27.index)); ng=len(genes)
    # assemble sample table with state labels
    samples=[]  # (key, state, species, source, extra)
    meta26["age"]=pd.to_numeric(meta26["age"])
    for gsm,r in meta26.iterrows():
        if r["label"]=="lesional":
            st="Pathological"
        elif r["age"]<=50:
            st="Mature-healthy"
        elif r["age"]>=60:
            st="Aged"
        else:
            continue  # drop ambiguous 51-59
        samples.append((gsm,st,"Human","GSE26051",{"donor":str(r["donor"]),"age":int(r["age"]),"disease_state":r["disease_state"]}))
    for gsm,r in meta27.iterrows():
        if r["timepoint"]=="P0":
            samples.append((gsm,"Neonatal","Mouse","GSE272888",{"timepoint":"P0"}))
    # build standardized matrix
    mat=pd.DataFrame({k:(m26[k] if src=="GSE26051" else m27[k]).reindex(genes) for k,st,sp,src,ex in samples})
    log=np.log2(mat+1)
    z=(log-log.mean(axis=0))/log.std(axis=0).replace(0,1)  # per-sample z-score
    z.to_parquet(f"{PROC}/state_matrix.parquet")
    smeta=pd.DataFrame([{ "key":k,"state":st,"species":sp,"source":src,**ex} for k,st,sp,src,ex in samples]).set_index("key")
    smeta.to_parquet(f"{PROC}/state_meta.parquet")
    print("state counts:",smeta.state.value_counts().to_dict(),"| panel:",ng)
    def prof(k):
        # official style: one inline paragraph of "GENE: value", not one line per gene
        return pf.para({g: float(z.loc[g, k]) for g in genes})
    rows=[]
    # TB-0001 multiclass (4 states)
    for k,st,sp,src,ex in samples:
        u=pf.single("Which biological state is this tendon in? Answer with one letter.",
                    pf.opts_line(STATES),
                    f"Tendon gene expression profile (per-sample z-score, {ng} genes)",
                    prof(k))
        meta={"state":st,"species":sp,"source":src,"label":st,**ex}
        if sp != "Human":
            # machine-readable warning: the Neonatal class is entirely murine, so
            # species co-varies with the label in this task
            meta["confound"]=("Neonatal class is mouse (GSE272888); "
                              "species co-varies with state")
        rows.append(row("TB-0001","geotendon_state_multiclass","GEO Tendon State / Multiclass","multiclass",u,SOPT[st],meta))
    # TB-0002 pairwise: which sample is lesional, PAIRED WITHIN DONOR.
    # GSE26051 is a paired design (each patient gives lesional + non-lesional
    # tendon from the same site). Pairing within donor holds age, sex and
    # sampling site constant, so the only difference left is the lesion itself.
    # Cross-donor pairing (the earlier version) silently reintroduced age as a cue.
    by_donor={}
    for k,st,sp,src,ex in samples:
        if sp!="Human": continue
        by_donor.setdefault(ex.get("donor"),[]).append((k,st))
    pairs=[]
    for d,items in sorted(by_donor.items(), key=lambda x:str(x[0])):
        les=[k for k,st in items if st=="Pathological"]
        non=[(k,st) for k,st in items if st!="Pathological"]
        if len(les)==1 and len(non)==1:
            pairs.append((les[0], non[0][0], d, non[0][1]))
    for i,(p,h,d,hst) in enumerate(pairs):
        a_path=(i%2==1)
        A,B=(p,h) if a_path else (h,p)
        u=pf.pair("Two tendon biopsies were taken from the SAME donor, one lesional and one "
                  "non-lesional, from the same anatomical site. Which sample is the lesional "
                  "(tendinopathic) one? Answer with one letter.",
                  pf.opts_line(["Sample A", "Sample B"]),
                  f"Sample A profile ({ng} genes)", prof(A),
                  f"Sample B profile ({ng} genes)", prof(B))
        meta={"source":"GSE26051","pair":[A,B],"donor":str(d),"label":"Pathological",
              "species":"Human","design":"within-donor pair (same patient, same site)",
              "states":[("Pathological" if k==p else hst) for k in (A,B)],
              "donor_states":["Pathological", hst]}
        rows.append(row("TB-0002","geotendon_state_pairwise","GEO Tendon State / Pairwise","pairwise",u,"A" if a_path else "B",meta))
    # TB-0003 binary: pathological vs healthy (Mature-healthy + Aged)
    pos_ctr={"Pathological":0,"Healthy":0}
    for k,st,sp,src,ex in samples:
        if st not in ("Pathological","Mature-healthy","Aged"): continue
        is_path=(st=="Pathological"); lab="Pathological" if is_path else "Healthy"
        path_first=(pos_ctr[lab]%2==1); pos_ctr[lab]+=1
        labels=["Pathological","Healthy"] if path_first else ["Healthy","Pathological"]
        u=pf.single("Is this tendon pathological (tendinopathic) or healthy? "
                    "Answer with one letter.",
                    pf.opts_line(labels),
                    f"Tendon gene expression profile (per-sample z-score, {ng} genes)",
                    prof(k))
        ans=("A" if path_first else "B") if is_path else ("B" if path_first else "A")
        meta={"state":st,"species":sp,"source":src,"label":"Pathological" if is_path else "Healthy",**ex}
        rows.append(row("TB-0003","geotendon_state_binary","GEO Tendon State / Binary","binary",u,ans,meta))
    df=pd.DataFrame(rows)
    df.to_parquet(f"{OUT}/tendonbench_state.parquet",index=False)
    mini=df.groupby("lb_id",group_keys=False).head(8).reset_index(drop=True)
    mini.to_parquet(f"{OUT}/tendonbench_state_mini.parquet",index=False)
    comp=df.groupby(["lb_id","display_name","format"]).size().reset_index(name="N")
    comp.to_csv(f"{OUT}/composition_state.csv",index=False)
    print(comp.to_string(index=False)); print("TOTAL:",len(df),"| mini:",len(mini))

if __name__=="__main__":
    main()
