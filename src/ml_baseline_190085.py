# -*- coding: utf-8 -*-
"""ML baselines for GSE190085 tasks (donor-grouped CV)."""
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

PROC="/home/user/Doubao/chats/38452692470645506/tendonbench/processed"
OUT="/home/user/Doubao/chats/38452692470645506/tendonbench/output"

X=pd.read_parquet(f"{PROC}/gse190085_gene_matrix.parquet").T  # samples x genes
meta=pd.read_parquet(f"{PROC}/gse190085_meta.parquet").loc[X.index]
groups=meta["donor"].values
print("X:",X.shape,"| donors:",len(set(groups)))

def run(task, y, models):
    res=[]
    gkf=GroupKFold(n_splits=min(6,len(set(groups))))
    for name,m in models.items():
        pipe=make_pipeline(StandardScaler(),m) if name=="LogisticRegression" else m
        sc=cross_val_score(pipe,X,y,groups=groups,cv=gkf,scoring="accuracy")
        res.append({"task":task,"model":name,"accuracy":round(sc.mean(),4),"std":round(sc.std(),4)})
        print(f"{task} {name}: {sc.mean():.3f} +/- {sc.std():.3f}")
    return res

rows=[]
# TB-0005 alignment binary
y=(meta["alignment"]=="Aligned").astype(int).values
rows.append({"task":"TB-0005","model":"MajorityClass","accuracy":0.5,"std":0.0})
rows+=run("TB-0005",y,{"LogisticRegression":LogisticRegression(max_iter=2000,C=0.5),
                       "RandomForest":RandomForestClassifier(n_estimators=300,random_state=0),
                       "GradientBoosting":GradientBoostingClassifier(random_state=0)})
# TB-0019 diameter multiclass
y2=meta["diameter"].astype(int).values
rows.append({"task":"TB-0019","model":"MajorityClass","accuracy":0.25,"std":0.0})
rows+=run("TB-0019",y2,{"LogisticRegression":LogisticRegression(max_iter=2000,C=0.5),
                        "RandomForest":RandomForestClassifier(n_estimators=300,random_state=0),
                        "GradientBoosting":GradientBoostingClassifier(random_state=0)})
df=pd.DataFrame(rows)
df.to_csv(f"{OUT}/ml_baseline_gse190085.csv",index=False)
print("saved ml_baseline_gse190085.csv")
