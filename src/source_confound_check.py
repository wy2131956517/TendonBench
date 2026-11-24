#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Source-confound check for multi-source tasks.

A task that pools two cohorts can be solved by recognising the cohort's platform
signature rather than the biology. This script recomputes the same
label-predictability metric *within each source separately*:

  * if within-source balanced accuracy stays high -> the label is genuinely
    encoded in the 53 genes;
  * if it collapses to chance -> the pooled score was a cohort confound and the
    task must be flagged (or restricted to one source).

Writes survey/SOURCE_CONFOUND.md.
"""
import json
import os
import re
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import (LeaveOneOut, StratifiedKFold,
                                     cross_val_predict)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "output")
SURVEY = os.path.join(BASE, "survey")

PAIR = re.compile(r"([A-Z0-9\-]+):\s*([+-]?\d+\.\d+)")

# regression tasks are excluded: their "labels" are numbers, not classes
TARGETS = ["TB-0001", "TB-0004", "TB-0007", "TB-0008", "TB-0017"]


def parse_features(text):
    blocks = re.split(r"\n\nSample [AB]:\n", "\n\n" + text)
    out = []
    for b in blocks[1:] if len(blocks) > 1 else [text]:
        out.append({g: float(v) for g, v in PAIR.findall(b)})
    return out


def option_map(user):
    line = next((l for l in user.split("\n") if l.startswith("Options:")), "")
    body = line[len("Options: "):]
    return {p[0]: p[3:].strip() for p in re.split(r"\s{2,}", body)
            if len(p) > 3 and p[1] == "."}


def cv_score(X, y):
    if len(set(y)) < 2 or len(y) < 6:
        return None
    classes = sorted(set(y))
    yy = np.array([classes.index(v) for v in y])
    k = min(5, int(pd.Series(yy).value_counts().min()))
    if k < 2:
        return None
    cv = LeaveOneOut() if len(y) < 25 else StratifiedKFold(n_splits=k, shuffle=True,
                                                          random_state=0)
    best = np.nan
    for clf in [make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000)),
                RandomForestClassifier(n_estimators=300, min_samples_leaf=2,
                                       random_state=0, n_jobs=-1)]:
        try:
            pred = cross_val_predict(clf, X, yy, cv=cv)
            s = balanced_accuracy_score(yy, pred)
            best = s if np.isnan(best) else max(best, s)
        except Exception:
            pass
    return best


def main():
    d = pd.read_parquet(os.path.join(OUT, "tendonbench_v3.parquet"))
    lines = ["# TendonBench — source-confound check\n",
             "Within-source balanced accuracy for every task that pools more than one "
             "dataset. A large drop from the pooled score indicates the pooled task was "
             "partly solvable by recognising the cohort/platform rather than the biology.\n",
             "| task | source subset | n | within-source balanced acc |",
             "|---|---|---:|---:|"]

    detail = []
    for lb in TARGETS:
        g = d[d.lb_id == lb]
        if g.empty:
            continue
        fmt = g.format.iloc[0]
        recs = []
        for _, r in g.iterrows():
            meta = json.loads(r.metadata)
            user = r.messages[1]["content"]
            ans = r.messages[2]["content"].strip()
            if fmt == "regression":
                text = ans
            else:
                text = option_map(user).get(ans, "")
            blocks = parse_features(user)
            if fmt == "pairwise":
                if len(blocks) != 2:
                    continue
                genes = sorted(set(blocks[0]) & set(blocks[1]))
                x = [blocks[0][k] - blocks[1][k] for k in genes]
                lab = "A" if text.startswith("Sample A") else "B"
                srcs = meta.get("sources") or [meta.get("source", "?")]
                same = len(set(srcs)) == 1
                src = srcs[0] if same else None
            else:
                if not blocks:
                    continue
                b = blocks[0]
                genes = sorted(b)
                x = [b[k] for k in genes]
                lab = text
                src = meta.get("source", "?")
            recs.append((src, x, lab))

        df = pd.DataFrame(recs, columns=["src", "x", "lab"])
        sub = df[df.src.notna()]
        for src, gg in sub.groupby("src"):
            s = cv_score(np.vstack(gg.x.values), gg.lab.tolist())
            if s is None:
                lines.append(f"| {lb} | {src} | {len(gg)} | — (too few / single class) |")
            else:
                lines.append(f"| {lb} | {src} | {len(gg)} | {s:.3f} |")
            detail.append({"lb_id": lb, "source": src, "n": len(gg),
                           "within_bacc": None if s is None else round(float(s), 3)})
        if (df.src.isna()).any():
            lines.append(f"| {lb} | (跨来源配对) | {int(df.src.isna().sum())} | 不计入 |")

    with open(os.path.join(SURVEY, "SOURCE_CONFOUND.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    pd.DataFrame(detail).to_csv(os.path.join(SURVEY, "source_confound.csv"),
                                index=False, encoding="utf-8-sig")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
