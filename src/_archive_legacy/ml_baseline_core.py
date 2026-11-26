# -*- coding: utf-8 -*-
"""Baselines for focused core (donor-grouped). Binary + pairwise per source."""
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

PROC="/home/user/Doubao/chats/38452692470645506/tendonbench/processed"
OUT="/home/user/Doubao/chats/38452692470645506/tendonbench/output"
rows=[]

def binary_baseline(tag,X,y,groups):
    gkf=GroupKFold(n_splits=min(6,len(set(groups))))
    rows.append({"task":tag,"model":"MajorityClass","accuracy":round(max(y.mean(),1-y.mean()),4),"std":0.0})
    for name,m in {"LogisticRegression":make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000,C=0.5)),
                   "RandomForest":RandomForestClassifier(n_estimators=300,random_state=0)}.items():
        sc=cross_val_score(m,X,y,groups=groups,cv=gkf,scoring="accuracy")
        rows.append({"task":tag,"model":name,"accuracy":round(sc.mean(),4),"std":round(sc.std(),4)})
        print(f"{tag} {name}: {sc.mean():.3f} +/- {sc.std():.3f}")
    # fit full logistic for pairwise scoring
    lr=make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000,C=0.5)).fit(X,y)
    return lr

def pairwise_acc(lr,mat,pairs,gold_is_first):
    correct=0
    for (a,b),gf in zip(pairs,gold_is_first):
        pa=lr.predict_proba(mat[[a]].T)[0,1]; pb=lr.predict_proba(mat[[b]].T)[0,1]
        pred_first=pa>=pb
        correct+= (pred_first==gf)
    return correct/len(pairs)

# GSE26051
m=pd.read_parquet(f"{PROC}/gse26051_gene_matrix.parquet"); meta=pd.read_parquet(f"{PROC}/gse26051_meta.parquet").set_index("gsm")
X=m.T; y=(meta.loc[X.index,"label"]=="lesional").astype(int).values; g=meta.loc[X.index,"donor"].values
lr26=binary_baseline("TB-0001",X,y,g)
pairs=[]; gf=[]
for d,grp in meta.groupby("donor"):
    if len(grp)!=2: continue
    les=grp[grp.label=="lesional"].index[0]; non=grp[grp.label=="non-lesional"].index[0]
    pairs.append((les,non)); gf.append(True)  # gold degenerated = les = first
acc=pairwise_acc(lr26,m,pairs,gf)
rows.append({"task":"TB-0002","model":"LogisticScore-Pairwise","accuracy":round(acc,4),"std":0.0})
print(f"TB-0002 pairwise: {acc:.3f} ({int(acc*len(pairs))}/{len(pairs)})")

# GSE190085 disease
m19=pd.read_parquet(f"{PROC}/gse190085_gene_matrix.parquet"); meta19=pd.read_parquet(f"{PROC}/gse190085_meta.parquet")
X19=m19.T; y19=(meta19.loc[X19.index,"disease"]=="Diseased").astype(int).values; g19=meta19.loc[X19.index,"donor"].values
lr19=binary_baseline("TB-0003",X19,y19,g19)
import random; rng=random.Random(42)
healthy=meta19[meta19.disease=="Healthy"]; diseased=meta19[meta19.disease=="Diseased"]
pairs=[]; gf=[]
for s in diseased.index:
    al=meta19.loc[s,"alignment"]; di=meta19.loc[s,"diameter"]
    cand=healthy[(healthy.alignment==al)&(healthy.diameter==di)]
    h=cand.index[rng.randrange(len(cand))]
    a_deg=rng.random()<0.5
    pairs.append((s,h) if a_deg else (h,s)); gf.append(a_deg)
acc=pairwise_acc(lr19,m19,pairs,gf)
rows.append({"task":"TB-0004","model":"LogisticScore-Pairwise","accuracy":round(acc,4),"std":0.0})
print(f"TB-0004 pairwise: {acc:.3f} ({int(round(acc*len(pairs)))}/{len(pairs)})")

pd.DataFrame(rows).to_csv(f"{OUT}/ml_baseline_core.csv",index=False)
print("saved ml_baseline_core.csv")
