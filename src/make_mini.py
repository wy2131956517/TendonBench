#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build the `mini` split: a balanced, small subsample of the full volume.

The official LongevityBench ships three configs: `benchmark` (25,457 rows /
17 tasks), `mini` (728 rows / 17 tasks, balanced on sex or age) and `extra`.
TendonBench now mirrors that: this script writes `tendonbench_v3_mini.parquet`.

Sampling rule (deterministic, no RNG):
  * stratify each task by its label (or answer_label, or age decade for
    regression) so every class is represented;
  * take ceil(target / n_strata) per stratum, capped by availability;
  * order rows by a stable hash of the prompt, then take the first k, so the
    split is reproducible and not biased toward data-source order.

Usage:  python src/make_mini.py [--target 300]
"""
import argparse
import hashlib
import json
import os

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "output")


def stratum(meta, fmt):
    """Return a label string used for stratification."""
    if fmt == "regression":
        age = meta.get("answer")
        if age is None:
            return "?"
        return f"{int(age) // 10}0s"
    for k in ("label", "answer_label", "state"):
        if meta.get(k):
            return str(meta[k])
    return "?"


def stable_key(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=300,
                    help="approximate number of rows in the mini split")
    args = ap.parse_args()

    d = pd.read_parquet(os.path.join(OUT, "tendonbench_v3.parquet"))
    tasks = sorted(d.lb_id.unique())
    per_task = max(10, args.target // len(tasks))

    picked = []
    report = []
    for lb in tasks:
        g = d[d.lb_id == lb].copy()
        g["_meta"] = g.metadata.apply(json.loads)
        g["_stratum"] = [stratum(m, f) for m, f in zip(g["_meta"], g["format"])]
        g["_key"] = g.messages.apply(
            lambda m: stable_key(m[1]["content"] + "|" + m[2]["content"]))
        g = g.sort_values("_key")

        strata = g["_stratum"].value_counts()
        k = max(2, -(-per_task // max(len(strata), 1)))   # ceil division
        take = []
        for s in sorted(strata.index):
            sub = g[g["_stratum"] == s].head(k)
            take.append(sub)
        sel = pd.concat(take).head(per_task * 2)
        # keep determinism after concat
        sel = sel.sort_values("_key").head(per_task)
        picked.append(sel.drop(columns=["_meta", "_stratum", "_key"]))
        report.append({"lb_id": lb, "pool": g.pool.iloc[0], "format": g.format.iloc[0],
                       "full_N": len(g), "mini_N": len(sel),
                       "n_strata": len(strata),
                       "per_stratum": k})

    mini = pd.concat(picked).reset_index(drop=True)
    path = os.path.join(OUT, "tendonbench_v3_mini.parquet")
    mini.to_parquet(path, index=False)

    rep = pd.DataFrame(report)
    rep.to_csv(os.path.join(OUT, "composition_v3_mini.csv"), index=False,
               encoding="utf-8-sig")
    print(rep.to_string(index=False))
    print(f"\nmini rows={len(mini)} tasks={mini.lb_id.nunique()} -> {path}")
    print(f"full rows={len(d)}")


if __name__ == "__main__":
    main()
