#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Label-predictability check: can a simple model recover the gold label from
exactly the 53 z-scores that the prompt shows?

This is NOT an LLM evaluation and produces no model scores for any language
model. It is a data-quality gate answering one question per task:

    "Is the label actually encoded in the features the prompt exposes?"

If a classical classifier cannot beat the majority-class baseline, the items are
unanswerable in principle and should be fixed or dropped before release.

Method
  * features are re-parsed from the released `messages[1]` text, so the check
    operates on precisely what a model would read;
  * pairwise items use the A-minus-B difference vector;
  * stratified k-fold CV (k=5, or leave-one-out when n<25), balanced accuracy;
  * two classifiers: multinomial logistic regression and random forest;
  * regression: ridge, reported as MAE and Pearson r against a constant
    (median) predictor.

Writes survey/LABEL_SIGNAL.md and survey/label_signal.csv.
"""
import json
import os
import re
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, mean_absolute_error,
                             r2_score)
from sklearn.model_selection import (LeaveOneOut, StratifiedKFold, KFold,
                                     cross_val_predict)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "output")
SURVEY = os.path.join(BASE, "survey")

PAIR = re.compile(r"([A-Z0-9\-]+):\s*([+-]?\d+\.\d+)")
OPT = re.compile(r"(?:^|[\s(])([A-H])\.\s")

CHOICE = {"binary", "multiclass", "ternary", "pairwise"}


def parse_features(text):
    """Return list of gene->value dicts, one per sample block in the prompt."""
    blocks = re.split(r"\n\nSample [AB]:\n", "\n\n" + text)
    out = []
    for b in blocks[1:] if len(blocks) > 1 else [text]:
        out.append({g: float(v) for g, v in PAIR.findall(b)})
    return out


def option_map(user):
    line = next((l for l in user.split("\n") if l.startswith("Options:")), "")
    body = line[len("Options: "):]
    m = {}
    for part in re.split(r"\s{2,}", body):
        if len(part) > 3 and part[1] == ".":
            m[part[0]] = part[3:].strip()
    return m


def main():
    d = pd.read_parquet(os.path.join(OUT, "tendonbench_v3.parquet"))
    rows = []

    for lb, g in d.groupby("lb_id"):
        fmt = g.format.iloc[0]
        if fmt == "generation":
            rows.append({"lb_id": lb, "format": fmt, "N": len(g), "status": "skipped",
                         "note": "answer is a gene list; feature-based check not applicable"})
            continue

        # ---- build X, y ---------------------------------------------------
        # NOTE: the answer stored in messages[2] is a LETTER whose position is
        # deliberately rotated per item. Training on the letter would predict a
        # random position; the target must be the *option text* it points to,
        # i.e. the biological class.
        feats, labels, values = [], [], []
        bad = 0
        for _, r in g.iterrows():
            user = r.messages[1]["content"]
            ans = r.messages[2]["content"].strip()
            omap = option_map(user)
            text = omap.get(ans, ans) if fmt != "regression" else ans
            blocks = parse_features(user)
            if fmt in ("pairwise", "regression") and len(blocks) == 2:
                genes = sorted(set(blocks[0]) & set(blocks[1]))
                feats.append([blocks[0][x] - blocks[1][x] for x in genes])
                labels.append(ans if fmt == "regression"
                              else ("A" if text.startswith("Sample A") else "B"))
            elif fmt == "pairwise":
                if len(blocks) != 2:
                    bad += 1
                    continue
                genes = sorted(set(blocks[0]) & set(blocks[1]))
                feats.append([blocks[0][x] - blocks[1][x] for x in genes])
                # target: does the correct answer name Sample A?
                labels.append("A" if text.startswith("Sample A") else "B")
            else:
                if not blocks:
                    bad += 1
                    continue
                b = blocks[0]
                genes = sorted(b)
                feats.append([b[x] for x in genes])
                labels.append(text)
        if bad:
            print(f"{lb}: {bad} unparsable rows")

        X = np.asarray(feats, dtype=float)
        meta = [json.loads(s) for s in g.metadata][:len(X)]

        # ---- regression ---------------------------------------------------
        if fmt == "regression":
            y = np.array([float(v) for v in labels])
            maes, r2s = [], []
            for tr, te in KFold(5, shuffle=True, random_state=0).split(X):
                m = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
                m.fit(X[tr], y[tr])
                pred = m.predict(X[te])
                maes.append(mean_absolute_error(y[te], pred))
                r2s.append(r2_score(y[te], pred))
            const_mae = np.mean(np.abs(y - np.median(y)))
            rows.append({"lb_id": lb, "format": fmt, "N": len(y),
                         "status": "ok",
                         "metric": "mae",
                         "cv_score": round(float(np.mean(maes)), 2),
                         "baseline": round(float(const_mae), 2),
                         "r2": round(float(np.mean(r2s)), 3),
                         "verdict": ("signal" if np.mean(maes) < const_mae * 0.85
                                     else "weak / none")})
            continue

        # ---- classification ----------------------------------------------
        classes = sorted(set(labels))
        if len(classes) < 2:
            rows.append({"lb_id": lb, "format": fmt, "N": len(X), "status": "single-class"})
            continue
        y = np.array([classes.index(v) for v in labels])
        maj = pd.Series(y).value_counts().iloc[0] / len(y)

        n_splits = 5 if len(X) >= 30 else min(5, len(X))
        if len(X) < 25:
            cv = LeaveOneOut()
        else:
            cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=0)

        res = {}
        for name, clf in [
            ("logreg", make_pipeline(StandardScaler(),
                                     LogisticRegression(max_iter=3000, C=1.0))),
            ("rf", RandomForestClassifier(n_estimators=300, min_samples_leaf=2,
                                          random_state=0, n_jobs=-1)),
        ]:
            try:
                pred = cross_val_predict(clf, X, y, cv=cv)
                res[name] = (accuracy_score(y, pred), balanced_accuracy_score(y, pred))
            except Exception as e:
                res[name] = (np.nan, np.nan)
        best = max((v[1] for v in res.values() if not np.isnan(v[1])), default=np.nan)

        chance = 1.0 / len(classes)
        verdict = ("strong" if best >= max(0.75, chance + 0.25) else
                   "moderate" if best >= max(0.55, chance + 0.10) else
                   "weak / none")
        rows.append({
            "lb_id": lb, "format": fmt, "N": len(X),
            "status": "ok", "metric": "balanced_acc",
            "cv_score": round(float(best), 3),
            "baseline": round(float(maj), 3),
            "chance": round(chance, 3),
            "logreg_bacc": round(float(res["logreg"][1]), 3),
            "rf_bacc": round(float(res["rf"][1]), 3),
            "verdict": verdict,
        })

    tab = pd.DataFrame(rows)
    order = {"strong": 0, "moderate": 1, "weak / none": 2}
    tab["_o"] = tab.get("verdict", pd.Series(dtype=str)).map(order).fillna(3)
    tab = tab.sort_values(["lb_id"]).drop(columns=["_o"])
    tab.to_csv(os.path.join(SURVEY, "label_signal.csv"), index=False,
               encoding="utf-8-sig")

    # ---- report -----------------------------------------------------------
    L = ["# TendonBench — label-predictability check\n"]
    L.append("**No language model is involved.** This report asks only whether a classical "
             "classifier can recover the gold label from the 53 z-scores shown in the prompt. "
             "It exists to catch tasks whose labels are not encoded in the features.\n")
    L.append("Features are re-parsed from the released `messages[1]` text, so the check uses "
             "exactly what a model would read. Pairwise items use the A−B difference vector. "
             "Reported score is balanced accuracy under 5-fold CV (leave-one-out when N<25).\n")
    L.append("| task | format | N | CV score (balanced acc, or MAE for regression) | "
             "baseline (majority share, or constant-predictor MAE) | chance | "
             "logreg | rf | verdict |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---|")
    for _, r in tab.iterrows():
        if r.get("status") != "ok":
            L.append(f"| {r.lb_id} | {r.format} | {r.N} | — | — | — | — | — | "
                     f"{r.get('status')} |")
            continue
        L.append(f"| {r.lb_id} | {r.format} | {r.N} | {r.cv_score} | {r.baseline} | "
                 f"{r.chance} | {r.get('logreg_bacc', '—')} | {r.get('rf_bacc', '—')} | "
                 f"**{r.verdict}** |")

    ok = tab[tab.status == "ok"]
    L.append("\n## Interpretation\n")
    L.append("- **strong**: a linear/ensemble model recovers the label well above chance — "
             "the task is solvable from the released features.\n"
             "- **moderate**: signal present but noisy; expect low LLM scores and wide CIs.\n"
             "- **weak / none**: the label is not recoverable from these 53 genes. "
             "Items are unanswerable in principle and should be fixed or dropped.\n")
    if len(ok):
        L.append(f"Tasks with at least moderate signal: "
                 f"{int((ok.verdict.isin(['strong', 'moderate', 'signal'])).sum())}/{len(ok)}.\n")

    L.append("\n## Caveat\n")
    L.append("A strong score here does **not** mean an LLM will do well, and a weak score does "
             "not prove an LLM must fail (an LLM may use biological priors the panel does not "
             "contain). The check bounds *feature-level* solvability only.\n")

    with open(os.path.join(SURVEY, "LABEL_SIGNAL.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")

    print(tab.to_string(index=False))
    print("\nreport -> survey/LABEL_SIGNAL.md")


if __name__ == "__main__":
    main()
