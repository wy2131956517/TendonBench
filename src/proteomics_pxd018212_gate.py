#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""PXD018212 mzTab identification→PSM signal gate.

13 repaired mzTab files (PRIDE generated/ dir). mzTab type = Identification,
but carries num_psms_ms_run[1] per protein -> usable as semi-quantitative PSM count.

Axes:
  * region: IFM (interfascicular matrix) vs FM (fascicle)
  * tendon: AT (Achilles, energy-storing) vs ATT (anterior tibialis, positional)

NOT an LLM evaluation. Classical 5-fold/LOO balanced accuracy vs majority/chance.
Writes survey/PROTEOMICS_PXD018212.md and .json.
"""
import glob
import gzip
import json
import os
import warnings
from collections import Counter

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import LeaveOneOut, StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(BASE, "raw", "pride", "PXD018212")
SURVEY = os.path.join(BASE, "survey")


def load():
    files = sorted(glob.glob(os.path.join(D, "*.mztab.gz")))
    data = {}
    for f in files:
        name = os.path.basename(f).replace(".pride.mztab.gz", "")
        prot = {}
        with gzip.open(f, "rt", errors="replace") as fh:
            for line in fh:
                if line.startswith("PRT\t"):
                    p = line.rstrip("\n").split("\t")
                    acc = p[1]
                    try:
                        psm = int(p[10]) if len(p) > 10 and p[10] not in ("null", "") else 0
                    except (ValueError, TypeError):
                        psm = 0
                    prot[acc] = psm
        data[name] = prot
    common = sorted(set.intersection(*[set(v) for v in data.values()]))
    names = sorted(data)
    X = np.array([[data[n][g] for n in names] for g in common], dtype=float)  # protein x sample
    # log1p PSM, then per-protein z across samples
    X = np.log1p(X)
    mu, sd = X.mean(axis=1, keepdims=True), X.std(axis=1, keepdims=True)
    Z = np.nan_to_num((X - mu) / np.where(sd == 0, np.nan, sd))
    meta = []
    for n in names:
        tendon = "ATT" if n.startswith("ATT") else "AT"
        region = "IFM" if "IFM" in n else "FM"
        meta.append({"sample": n, "tendon": tendon, "region": region})
    return Z, common, meta


def gate(X, y, label):
    cnt = Counter(y)
    maj = cnt.most_common(1)[0][1] / len(y)
    chance = 1.0 / len(cnt)
    if len(cnt) < 2 or min(cnt.values()) < 2:
        return {"label": label, "n": len(y), "verdict": "insufficient"}
    cv = LeaveOneOut() if len(y) < 25 else StratifiedKFold(5, shuffle=True, random_state=0)
    out = {}
    for name, clf in [
        ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=0.1))),
        ("rf", RandomForestClassifier(n_estimators=300, min_samples_leaf=1,
                                      random_state=0, n_jobs=-1)),
    ]:
        try:
            pred = cross_val_predict(clf, X.T, y, cv=cv)
            out[name] = round(float(balanced_accuracy_score(y, pred)), 3)
        except Exception:
            out[name] = None
    best = max([v for v in out.values() if v is not None], default=0)
    verdict = ("strong" if best >= max(0.75, chance + 0.25) else
               "moderate" if best >= max(0.55, chance + 0.10) else "weak / none")
    return {"label": label, "n": len(y), "counts": dict(cnt),
            "majority": round(maj, 3), "chance": round(chance, 3),
            "logreg": out["logreg"], "rf": out["rf"],
            "best": best, "verdict": verdict}


def main():
    Z, genes, meta = load()
    print(f"13 samples, {len(genes)} common proteins")
    results = []
    results.append(gate(Z, [1 if m["region"] == "IFM" else 0 for m in meta],
                        "IFM vs FM (all 13)"))
    results.append(gate(Z, [1 if m["tendon"] == "AT" else 0 for m in meta],
                        "AT vs ATT (all 13)"))
    # within AT: IFM vs FM
    idx = [i for i, m in enumerate(meta) if m["tendon"] == "AT"]
    results.append(gate(Z[:, idx], [1 if meta[i]["region"] == "IFM" else 0 for i in idx],
                        "IFM vs FM within AT"))
    for r in results:
        print(f"{r['label']:24s} n={r['n']:2d} maj={r.get('majority')} "
              f"lr={r.get('logreg')} rf={r.get('rf')} -> {r['verdict']}")

    os.makedirs(SURVEY, exist_ok=True)
    with open(os.path.join(SURVEY, "proteomics_pxd018212.json"), "w", encoding="utf-8") as f:
        json.dump({"source": "PXD018212 mzTab (repaired)", "n_proteins": len(genes),
                   "n_samples": len(meta), "results": results}, f, ensure_ascii=False, indent=2)
    L = ["# PXD018212 mzTab signal gates\n"]
    L.append("**NOT an LLM evaluation.** 13 mzTab files (11 repaired from PRIDE "
             "`generated/` dir) parsed to per-protein PSM counts; log1p + per-protein z.\n")
    L.append("mzTab type is *Identification*, so this is semi-quantitative only. "
             f"Common proteins across all 13 samples: **{len(genes)}**.\n")
    L.append("| task | N | counts | majority | chance | logreg | rf | verdict |")
    L.append("|---|---:|---|---:|---:|---:|---:|---|")
    for r in results:
        cc = ", ".join(f"{k}:{v}" for k, v in r.get("counts", {}).items())
        L.append(f"| {r['label']} | {r['n']} | {cc} | {r.get('majority','—')} | "
                 f"{r.get('chance','—')} | {r.get('logreg','—')} | {r.get('rf','—')} | "
                 f"**{r['verdict']}** |")
    any_sig = any(r["verdict"] in ("strong", "moderate") for r in results)
    L.append("\n=> " + ("At least one axis clears the gate; items can be built if "
                        "sample size and prompt panel permit." if any_sig else
                        "No axis clears the gate; do NOT build items from this dataset."))
    with open(os.path.join(SURVEY, "PROTEOMICS_PXD018212.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\nreport -> survey/PROTEOMICS_PXD018212.md")


if __name__ == "__main__":
    main()
