# -*- coding: utf-8 -*-
"""Traditional ML baselines for TendonBench bulk tasks (donor-grouped CV, leak-safe)."""
import json, warnings
import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score
warnings.filterwarnings("ignore")

PROC = "/home/user/Doubao/chats/38452692470645506/tendonbench/processed"
OUT = "/home/user/Doubao/chats/38452692470645506/tendonbench/output"
PANEL = ["COL1A1","COL1A2","COL3A1","COL5A1","COL5A2","COL6A1","COL6A2","COL6A3",
         "COL12A1","COL14A1","DCN","BGN","FMOD","LUM","KERA","COMP","TNC","TNMD",
         "SCX","MKX","THBS4","ELN","FBN1","POSTN","MMP1","MMP2","MMP3","MMP9",
         "MMP13","ADAMTS4","ADAMTS5","TIMP1","TIMP2","IL6","IL1B","PTGS2","TNF",
         "CXCL8","VEGFA","HIF1A","ACAN","SOX9","COL2A1","RUNX2","SP7","ALPL",
         "SPP1","MKI67","PCNA","BAX","BCL2","CASP3"]

def main():
    expr = pd.read_parquet(f"{PROC}/gse26051_gene_matrix.parquet")
    md = pd.read_parquet(f"{PROC}/gse26051_meta.parquet").set_index("gsm")
    panel = [g for g in PANEL if g in expr.index]
    gsms = [g for g in md.index if md.loc[g,"label"] in ("lesional","non-lesional")]
    X = expr.loc[panel, gsms].T.values
    y = np.array([1 if md.loc[g,"label"]=="lesional" else 0 for g in gsms])
    groups = np.array([md.loc[g,"donor"] for g in gsms])
    print("X:", X.shape, "| lesional:", int(y.sum()), "| donors:", len(set(groups)))
    cv = GroupKFold(n_splits=5)
    models = {
        "LogisticRegression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0)),
        "GradientBoosting": GradientBoostingClassifier(n_estimators=150, max_depth=2, random_state=42),
        "RandomForest": RandomForestClassifier(n_estimators=300, max_depth=4, random_state=42),
    }
    results = []
    # majority baseline
    maj = max(np.mean(y), 1-np.mean(y))
    results.append({"task":"TB-0002","model":"MajorityClass","accuracy":round(float(maj),4),"std":0.0})
    for name, mdl in models.items():
        accs = []
        for tr, te in cv.split(X, y, groups):
            mdl.fit(X[tr], y[tr])
            accs.append(accuracy_score(y[te], mdl.predict(X[te])))
        results.append({"task":"TB-0002","model":name,"accuracy":round(float(np.mean(accs)),4),"std":round(float(np.std(accs)),4)})
        print(f"{name}: {np.mean(accs):.3f} +/- {np.std(accs):.3f}")
    # pairwise baseline: logistic degeneration score, pick higher
    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
    # train on all but evaluate pairwise via leave-donor-out score
    score = np.zeros(len(gsms))
    for tr, te in cv.split(X, y, groups):
        lr.fit(X[tr], y[tr])
        score[te] = lr.predict_proba(X[te])[:,1]
    smap = dict(zip(gsms, score))
    correct = 0; total = 0
    for donor, grp in md.groupby("donor"):
        les = grp[grp.label=="lesional"]; non = grp[grp.label=="non-lesional"]
        if len(les)>=1 and len(non)>=1:
            lg, ng = les.index[0], non.index[0]
            if lg in smap and ng in smap:
                total += 1
                if smap[lg] > smap[ng]: correct += 1
    results.append({"task":"TB-0003","model":"LogisticScore-Pairwise","accuracy":round(correct/total,4) if total else 0,"std":0.0})
    print(f"Pairwise (logistic score): {correct}/{total} = {correct/total:.3f}")
    rdf = pd.DataFrame(results)
    rdf.to_csv(f"{OUT}/ml_baseline_results.csv", index=False)
    print("saved ml_baseline_results.csv")

if __name__ == "__main__":
    main()
