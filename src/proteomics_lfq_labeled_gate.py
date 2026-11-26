#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Labeled signal gate on PXD029202's *dedicated* LFQ table.

Source: raw/pride/PXD029202/HF2_Junyu_Dialysates_LFQ_v2.xlsx (Proteome Discoverer,
1891 proteins x 56 samples, downloaded from PRIDE 2026-11-26).

Unlike proteinGroups.txt (MaxQuant, DX/SN column names), this table carries
EXPLICIT group labels per sample:
  Side:    Healthy / Injured   (dialysate collection side)
  Outcome: less_than_70 / more_than_90  (1-yr ATRS score group)

We ask the SAME question as label_predictability.py, at the sample level:
  can a classical classifier recover a group label from the protein abundances?

NOT an LLM evaluation. No language model is run.
Writes survey/PROTEOMICS_LABELED_GATE.md and .json.
"""
import json
import os
import re
import warnings

import numpy as np
import openpyxl
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XLSX = os.path.join(BASE, "raw", "pride", "PXD029202", "HF2_Junyu_Dialysates_LFQ_v2.xlsx")
SURVEY = os.path.join(BASE, "survey")


def load():
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    ws = wb["sheet1"]
    it = ws.iter_rows(values_only=True)
    hdr = list(next(it))
    rows = [r for r in it if r[3] is not None]  # has Accession

    gene_i = hdr.index("Gene Symbol")
    acc_i = hdr.index("Accession")

    # sample abundance columns + their labels, parsed from column header
    samp = []
    for i, h in enumerate(hdr):
        m = re.match(r"Abundances \(Normalized\): F(\d+): Sample, (Healthy|Injured), (less_than_70|more_than_90)$", str(h))
        if m:
            samp.append((i, "F" + m.group(1), m.group(2), m.group(3)))
    print(f"rows={len(rows)} samples={len(samp)}")

    genes, mat = [], []
    for r in rows:
        g = str(r[gene_i] or r[acc_i]).strip()
        if not g or g == "None":
            continue
        genes.append(g)
        mat.append([float(r[i]) if isinstance(r[i], (int, float)) else np.nan
                    for i, _, _, _ in samp])
    X = np.array(mat, dtype=float)  # proteins x samples
    return X, genes, samp


def gate(X, y, label):
    """5-fold CV balanced accuracy; report logreg and RF, majority baseline."""
    from collections import Counter
    maj = Counter(y).most_common(1)[0][1] / len(y)
    n = min(5, min(Counter(y).values()))
    if n < 2:
        return None
    cv = StratifiedKFold(n_splits=n, shuffle=True, random_state=0)
    out = {}
    for name, clf in [
        ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=0.1))),
        ("rf", RandomForestClassifier(n_estimators=300, min_samples_leaf=2,
                                      random_state=0, n_jobs=-1)),
    ]:
        try:
            pred = cross_val_predict(clf, X.T, y, cv=cv)
            out[name] = round(float(balanced_accuracy_score(y, pred)), 3)
        except Exception as e:
            out[name] = None
    best = max([v for v in out.values() if v is not None], default=0)
    chance = 1.0 / len(set(y))
    verdict = ("strong" if best >= max(0.75, chance + 0.25) else
               "moderate" if best >= max(0.55, chance + 0.10) else
               "weak / none")
    return {"label": label, "n_samples": len(y), "class_counts": dict(Counter(y)),
            "majority": round(maj, 3), "chance": round(chance, 3),
            "logreg_bacc": out["logreg"], "rf_bacc": out["rf"],
            "best_bacc": best, "verdict": verdict}


def main():
    X, genes, samp = load()
    # log2 + impute (zeros/NaN -> per-protein min observed)
    X = np.log2(np.where(X > 0, X, np.nan))
    col_med = np.nanmedian(X, axis=0)
    X = np.where(np.isnan(X), col_med, X)
    # keep proteins with finite variance
    ok = np.nanvar(X, axis=1) > 0
    X, genes = X[ok], [g for g, k in zip(genes, ok) if k]
    print(f"proteins usable: {X.shape[0]}")

    sides = [s[2] for s in samp]
    outcomes = [s[3] for s in samp]

    results = []
    # Task 1: Injured vs Healthy (all 56 samples)
    r = gate(X, [1 if s == "Injured" else 0 for s in sides], "Injured vs Healthy (all)")
    if r: results.append(r)
    # Task 2: good vs poor outcome (more_than_90 vs less_than_70), all samples
    r = gate(X, [1 if o == "more_than_90" else 0 for o in outcomes],
             "Outcome >90 vs <70 (all)")
    if r: results.append(r)
    # Task 3: within Injured only, outcome
    idx = [i for i, s in enumerate(sides) if s == "Injured"]
    r = gate(X[:, idx], [1 if outcomes[i] == "more_than_90" else 0 for i in idx],
             "Outcome within Injured")
    if r: results.append(r)
    # Task 4: within Healthy only, outcome
    idx = [i for i, s in enumerate(sides) if s == "Healthy"]
    r = gate(X[:, idx], [1 if outcomes[i] == "more_than_90" else 0 for i in idx],
             "Outcome within Healthy")
    if r: results.append(r)

    print("\n=== labeled gates ===")
    for r in results:
        print(f"{r['label']:32s} n={r['n_samples']:2d} maj={r['majority']:.2f} "
              f"lr={r['logreg_bacc']} rf={r['rf_bacc']} -> {r['verdict']}")

    os.makedirs(SURVEY, exist_ok=True)
    with open(os.path.join(SURVEY, "proteomics_labeled_gate.json"), "w", encoding="utf-8") as f:
        json.dump({"source": os.path.basename(XLSX), "n_proteins": int(X.shape[0]),
                   "results": results}, f, ensure_ascii=False, indent=2)

    L = ["# PXD029202 labeled LFQ signal gates\n"]
    L.append("**NOT an LLM evaluation.** Classical-ML gates on the dedicated LFQ table "
             "`HF2_Junyu_Dialysates_LFQ_v2.xlsx` from PRIDE (Proteome Discoverer, "
             "1891 proteins x 56 samples), which carries explicit group labels.\n")
    L.append("This is the table the project actually needed — it is DIFFERENT from "
             "`proteinGroups.txt`. Sample labels: `Healthy`/`Injured` (dialysate side) "
             "and `less_than_70`/`more_than_90` (1-yr ATRS outcome group).\n")
    L.append(f"Proteins usable after log2 + imputation: {X.shape[0]}\n")
    L.append("| task | N | class counts | majority | chance | logreg bacc | rf bacc | verdict |")
    L.append("|---|---:|---|---:|---:|---:|---:|---|")
    for r in results:
        cc = ", ".join(f"{k}:{v}" for k, v in r["class_counts"].items())
        L.append(f"| {r['label']} | {r['n_samples']} | {cc} | {r['majority']} | "
                 f"{r['chance']} | {r['logreg_bacc']} | {r['rf_bacc']} | **{r['verdict']}** |")
    good = [r for r in results if r["verdict"] in ("strong", "moderate")]
    L.append("\n=> " + ("At least one labeled task has signal; a proteomics item set can be "
                        "built from that axis and re-checked by the main gate."
                        if good else
                        "No labeled task clears the signal gate; do NOT build items."))
    with open(os.path.join(SURVEY, "PROTEOMICS_LABELED_GATE.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\nreport -> survey/PROTEOMICS_LABELED_GATE.md")


if __name__ == "__main__":
    main()
