#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Proteomics (PXD029202) signal gate: is DX vs SN encoded in LFQ intensities?

NOT an LLM evaluation. Same classical-ML gate as label_predictability.py:
  * 27 paired patients (DX = healing side, SN = contralateral healthy)
  * LFQ intensity -> log2 -> per-protein z-score across samples
  * features = paired DX-minus-SN delta (removes patient/platform effect)
  * 5-fold CV on patient pairs, balanced accuracy vs majority baseline
  * logistic regression + random forest, same thresholds as the project gate

Reads raw/pride/PXD029202/proteinGroups.txt (MaxQuant output, 56 LFQ cols).
Writes survey/PROTEOMICS_SIGNAL.md and survey/proteomics_signal.csv.
"""
import os
import re
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "raw", "pride", "PXD029202", "proteinGroups.txt")
SURVEY = os.path.join(BASE, "survey")

PAT = re.compile(r"(?:D\d{3}|B\d{3})_(DX|SN)_")


def load_lfq():
    df = pd.read_csv(RAW, sep="\t", low_memory=False)
    lfq_cols = [c for c in df.columns if c.startswith("LFQ intensity ")]
    mat = df[lfq_cols].copy()
    mat.columns = [c.replace("LFQ intensity ", "") for c in lfq_cols]

    # protein identifier: prefer Gene Names, fall back to Protein IDs
    if "Gene Names" in df.columns:
        genes = df["Gene Names"].fillna("").astype(str).str.split(";").str[0].str.strip()
        genes = genes.replace("", pd.Series(df.get("Protein IDs", df.index).astype(str)))
    else:
        genes = df.get("Protein IDs", pd.Series(df.index)).astype(str)
    mat.index = genes
    # collapse duplicate gene symbols by mean
    mat = mat.groupby(level=0).mean()
    return mat


def make_pairs(mat):
    """Return (patient_id, DX_col, SN_col) for patients having both sides."""
    by_patient = {}
    for c in mat.columns:
        m = re.search(r"(D\d{3}|B\d{3})_(DX|SN)_", c)
        if not m:
            continue
        pid, side = m.group(1), m.group(2)
        by_patient.setdefault(pid, {})[side] = c
    return [(pid, d["DX"], d["SN"]) for pid, d in sorted(by_patient.items())
            if "DX" in d and "SN" in d]


def main():
    print("Loading LFQ matrix ...")
    mat = load_lfq()
    pairs = make_pairs(mat)
    print(f"proteins: {mat.shape[0]}, LFQ samples: {mat.shape[1]}, paired patients: {len(pairs)}")

    # log2 transform; treat 0 as missing
    log = np.log2(mat.replace(0, np.nan))
    # keep proteins with >= 70% non-missing across all 56 samples
    keep = log.notna().mean(axis=1) >= 0.70
    log = log.loc[keep]
    print(f"proteins after >=70% completeness: {log.shape[0]}")

    # per-protein z-score across samples (protein-centric, like the 53-gene panel)
    z = log.sub(log.mean(axis=1), axis=0).div(log.std(axis=1, ddof=0).replace(0, np.nan), axis=0)

    # paired delta DX - SN; impute remaining NaN with 0 (no difference)
    delta_cols = []
    for pid, dx, sn in pairs:
        delta_cols.append(z[dx].sub(z[sn], axis=0).fillna(0.0))
    D = pd.concat(delta_cols, axis=1)
    D.columns = [p[0] for p in pairs]

    # ---- Task A: paired classification DX vs SN on the full protein panel ----
    # X rows = patients, features = per-protein delta. Label 1 = DX higher than SN
    # (they are paired so every pair yields exactly one DX>SN and one SN>DX by construction
    #  if we use signed delta; instead we test: can sign of a held-out patient's
    #  proteomic delta be predicted from OTHER patients' deltas? That is the real task.)
    # Simpler & faithful to "healing side vs contralateral": per-pair, is the
    # aggregate proteomic signature distinguishable from zero? We frame it as:
    #   for each protein, across 27 pairs, is delta consistently > 0 or < 0?
    # Report count of proteins with |mean delta| > threshold and consistency.
    mean_d = D.mean(axis=1)
    sd_d = D.std(axis=1, ddof=1).replace(0, np.nan)
    consistency = (D.gt(0).sum(axis=1) / len(pairs))
    strong = ((mean_d.abs() > 0.3) & (consistency > 0.75)).sum()
    print(f"proteins with |mean delta|>0.3 & >75% consistent sign: {strong}")

    # ---- Task B: pairwise "which side is DX" from 53-protein panel ----
    # Build prompt-like features: pick top-variance 53 proteins from training,
    # For each patient, X = z-score of those 53 proteins in DX sample minus SN sample?
    # Since pair deltas are symmetric, instead use a different, testable task:
    #   Given TWO patient samples (one DX one SN) described by 53 proteins,
    #   predict which is DX. Use leave-one-patient-out with a global label model
    #   trained on OTHER patients' DX/SN z-profiles.
    top = z.var(axis=1).nlargest(53).index
    Z = z.loc[top].T  # rows = samples, cols = proteins
    sample_labels, sample_patient = [], []
    for pid, dx, sn in pairs:
        sample_labels += ["DX", "SN"]
        sample_patient += [pid, pid]
    Xall = Z.loc[[c for _, dx, sn in pairs for c in (dx, sn)]].values
    Xall = np.nan_to_num(Xall, nan=0.0, posinf=0.0, neginf=0.0)
    yall = np.array([1 if l == "DX" else 0 for l in sample_labels])
    groups = np.array(sample_patient)

    rows = []
    for name, clf in [
        ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=1.0))),
        ("rf", RandomForestClassifier(n_estimators=300, min_samples_leaf=2,
                                      random_state=0, n_jobs=-1)),
    ]:
        # Leave-one-patient-out (both DX and SN of a patient held out together)
        pred = np.zeros(len(yall), dtype=int)
        for pid in np.unique(groups):
            te = groups == pid
            tr = ~te
            clf.fit(Xall[tr], yall[tr])
            pred[te] = clf.predict(Xall[te])
        bacc = balanced_accuracy_score(yall, pred)
        acc = accuracy_score(yall, pred)
        rows.append({"model": name, "bacc": round(float(bacc), 3),
                     "acc": round(float(acc), 3)})
        print(f"{name}: bacc={bacc:.3f} acc={acc:.3f}")

    best = max(r["bacc"] for r in rows)
    chance = 0.5
    maj = max(np.mean(yall), 1 - np.mean(yall))
    verdict = ("strong" if best >= max(0.75, chance + 0.25) else
               "moderate" if best >= max(0.55, chance + 0.10) else
               "weak / none")

    result = {
        "n_proteins_raw": int(mat.shape[0]),
        "n_proteins_complete": int(log.shape[0]),
        "n_pairs": len(pairs),
        "n_strong_consistent_proteins": int(strong),
        "best_bacc": best,
        "majority_baseline": round(float(maj), 3),
        "chance": chance,
        "verdict": verdict,
        "models": rows,
    }

    os.makedirs(SURVEY, exist_ok=True)
    import json
    with open(os.path.join(SURVEY, "proteomics_signal.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    L = ["# PXD029202 LFQ signal gate\n"]
    L.append("**NOT an LLM evaluation.** Classical-ML gate on the MaxQuant LFQ table "
             "that is already in `raw/pride/PXD029202/proteinGroups.txt` "
             "(56 LFQ columns, 27 DX/SN patient pairs).\n")
    L.append("This **overturns** `PROTEOMICS_REVIEW.md`'s claim that only raw intensity was "
             "available and a supplementary LFQ table had to be downloaded. "
             "The LFQ intensities are present locally.\n")
    L.append(f"- proteins (raw): {result['n_proteins_raw']}\n"
             f"- proteins (>=70% complete): {result['n_proteins_complete']}\n"
             f"- paired patients: {result['n_pairs']}\n"
             f"- proteins with |mean DX-SN delta|>0.3 and >75% consistent sign: {strong}\n")
    L.append("| model | balanced acc (leave-one-patient-out) | acc |")
    L.append("|---|---:|---:|")
    for r in rows:
        L.append(f"| {r['model']} | {r['bacc']} | {r['acc']} |")
    L.append(f"\n**Verdict: {verdict}** (best bacc {best}, majority {maj:.3f}, chance 0.5)\n")
    if verdict in ("strong", "moderate"):
        L.append("=> Task is solvable; a `domain=proteomics` item set can be constructed "
                 "following the official pairwise format and re-checked by the main gate.\n")
    else:
        L.append("=> Label not recoverable from LFQ features; do NOT construct items. "
                 "Investigate normalization/imputation or drop this data source.\n")
    with open(os.path.join(SURVEY, "PROTEOMICS_SIGNAL.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("\nverdict:", verdict, "-> survey/PROTEOMICS_SIGNAL.md")


if __name__ == "__main__":
    main()
