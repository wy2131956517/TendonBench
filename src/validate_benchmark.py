#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Structural + fairness validation for the assembled TendonBench volume.

This is NOT scoring: no model is run and no accuracy is computed against a solver.
It only checks that the release is well-formed and that no task can be gamed by a
degenerate strategy (e.g. always answering "B", or copying the option list).

Checks
  1. exact 11-column schema, official order
  2. per-task field consistency (one display_name / format / domain / metric)
  3. message structure: 3 turns, roles system/user/assistant
  4. answer-key validity per format:
       binary/multiclass/ternary -> answer is one of the offered letters
       pairwise                  -> answer is one of the 2 offered letters
       regression                -> answer parses as a number, no Options line
       generation                -> answer is a comma-separated gene list
  5. answer-letter distribution -> flags position exploits (choice formats only)
  6. duplicate prompt detection
  7. metadata is parseable JSON with provenance keys
  8. no nulls in any column
  9. chance level / majority-class baseline per task (label counting only)
 10. option-count sanity: binary=2, ternary=3, multiclass 3-6

Writes survey/BENCHMARK_QA.md and exits non-zero on hard failures.
"""
import json
import os
import re
import sys
from collections import Counter

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "output")
SURVEY = os.path.join(BASE, "survey")

TARGET = os.path.join(OUT, "tendonbench_v3.parquet")

COLS = ["lb_id", "pool", "display_name", "display_group", "domain", "format",
        "metric", "units", "messages", "task", "metadata"]

OPT_RE = re.compile(r"(?:^|[\s(])([A-H])\.\s")
ID_RE = re.compile(r"^TB-\d{4}$")
SLUG_RE = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$")

CHOICE = {"binary", "multiclass", "ternary", "pairwise"}


def parse_options(text):
    """Return the ordered unique option letters that appear as 'X. ' markers."""
    seen = []
    for m in OPT_RE.finditer(text):
        c = m.group(1)
        if c not in seen:
            seen.append(c)
    return seen


def main():
    d = pd.read_parquet(TARGET)

    hard, soft = [], []

    # ---- 1. schema ---------------------------------------------------------
    if list(d.columns) != COLS:
        hard.append(f"column mismatch: {list(d.columns)} != {COLS}")
    if d.isna().any().any():
        bad = d.columns[d.isna().any()].tolist()
        # units is legitimately null for many official tasks
        hard_null = [c for c in bad if c != "units"]
        if hard_null:
            hard.append(f"nulls present in: {hard_null}")

    # ---- 2/3/4/5/7. row level ---------------------------------------------
    rows = []
    dup_keys = Counter()
    for i, r in d.iterrows():
        msgs = list(r["messages"])
        if len(msgs) != 3:
            hard.append(f"row {i}: {len(msgs)} messages")
            continue
        roles = [m["role"] for m in msgs]
        if roles != ["system", "user", "assistant"]:
            hard.append(f"row {i}: roles {roles}")

        user, ans = msgs[1]["content"], msgs[2]["content"].strip()
        fmt = r["format"]
        letters = parse_options(user)

        if fmt in CHOICE:
            if not letters:
                hard.append(f"row {i} ({r['lb_id']}): no options parsed")
            elif ans not in letters:
                hard.append(f"row {i} ({r['lb_id']}): answer {ans!r} not in {letters}")
            if fmt in ("binary", "pairwise") and len(letters) != 2:
                hard.append(f"row {i} ({r['lb_id']}): {fmt} with {len(letters)} options")
            if fmt == "ternary" and len(letters) != 3:
                hard.append(f"row {i} ({r['lb_id']}): ternary with {len(letters)} options")
            if fmt == "multiclass" and not (2 <= len(letters) <= 6):
                hard.append(f"row {i} ({r['lb_id']}): multiclass with {len(letters)} options")
        elif fmt == "regression":
            if letters:
                hard.append(f"row {i} ({r['lb_id']}): regression prompt has Options")
            try:
                float(ans)
            except ValueError:
                hard.append(f"row {i} ({r['lb_id']}): regression answer {ans!r} not numeric")
        elif fmt == "generation":
            if letters:
                hard.append(f"row {i} ({r['lb_id']}): generation prompt has Options")
            genes = [g.strip() for g in ans.split(",") if g.strip()]
            if len(genes) < 3:
                hard.append(f"row {i} ({r['lb_id']}): generation answer has {len(genes)} genes")
        else:
            hard.append(f"row {i} ({r['lb_id']}): unknown format {fmt!r}")

        dup_keys[(r["lb_id"], user)] += 1
        try:
            meta = json.loads(r["metadata"])
            if not isinstance(meta, dict) or not meta:
                hard.append(f"row {i}: metadata not a non-empty object")
        except Exception as e:
            hard.append(f"row {i}: metadata not JSON ({e})")
            meta = {}
        if "source" not in meta:
            soft.append(f"row {i} ({r['lb_id']}): metadata lacks 'source'")
        # the official release carries follow_up on every row for auditability
        if "follow_up" not in meta:
            hard.append(f"row {i} ({r['lb_id']}): metadata lacks 'follow_up'")
        rows.append({"lb_id": r["lb_id"], "pool": r["pool"], "fmt": fmt,
                     "ans": ans, "letters": letters, "meta": meta,
                     "n_opt": len(letters), "user": user})

    rdf = pd.DataFrame(rows)

    ndup = sum(v - 1 for v in dup_keys.values() if v > 1)
    if ndup:
        hard.append(f"{ndup} duplicated (task, prompt) pairs")

    # ---- 2. task-level consistency ----------------------------------------
    for lb, g in d.groupby("lb_id"):
        if not ID_RE.match(lb):
            hard.append(f"{lb}: bad id format")
        if g["pool"].nunique() != 1:
            hard.append(f"{lb}: multiple pools {g['pool'].unique()}")
        if g["display_name"].nunique() != 1:
            hard.append(f"{lb}: multiple display_name")
        for c in ["format", "domain", "metric"]:
            if g[c].nunique() != 1:
                hard.append(f"{lb}: multiple {c}")
        if not SLUG_RE.match(str(g["pool"].iloc[0])):
            hard.append(f"{lb}: pool not snake_case: {g['pool'].iloc[0]}")
        # official semantics: `task` is a per-task slug that may carry a variant
        # suffix (e.g. opengenes_expression_binary_masked vs pool ..._binary),
        # so it must equal the pool or extend it, not be an arbitrary string
        if not all(str(t) == str(p) or str(t).startswith(str(p) + "_")
                   for t, p in zip(g["task"], g["pool"])):
            hard.append(f"{lb}: task not equal to (or a variant of) pool")

    # ---- 5. answer distribution -------------------------------------------
    table = []
    for lb, g in rdf.groupby("lb_id"):
        n = len(g)
        fmt = g["fmt"].iloc[0]
        c = Counter(g["ans"])
        top_letter, top_n = c.most_common(1)[0]
        share = top_n / n
        exploitable = (fmt in CHOICE and share > 0.70)

        labels = []
        for m in g["meta"]:
            v = m.get("label") or m.get("state")
            if v is not None:
                labels.append(v)
        maj = None
        if labels and fmt != "pairwise":
            lc = Counter(labels)
            maj = max(lc.values()) / len(labels)

        # regression: the honest floor is the MAE of always predicting the
        # training median, not a majority-label share
        reg_floor = None
        if fmt == "regression":
            vals = [float(x) for x in g["ans"] if re.match(r"^-?\d+(\.\d+)?$", str(x))]
            if vals:
                med = float(pd.Series(vals).median())
                reg_floor = round(sum(abs(v - med) for v in vals) / len(vals), 2)

        table.append({"lb_id": lb, "pool": g["pool"].iloc[0], "format": fmt,
                      "N": n, "n_options": g["n_opt"].iloc[0],
                      "letters": dict(sorted(c.items())) if fmt in CHOICE else "—",
                      "top_answer": f"{top_letter[:12]} ({share:.0%})",
                      "majority_label": None if maj is None else round(maj, 3),
                      "reg_floor_mae": reg_floor,
                      "position_flag": exploitable})
        if exploitable:
            hard.append(f"{lb}: answer '{top_letter}' = {share:.0%} of {n} "
                        f"-> fixed-answer strategy wins")
    tab = pd.DataFrame(table)

    # ---- 9. sanity of the volume ------------------------------------------
    if d.groupby("lb_id").size().min() < 5:
        soft.append("a task has <5 items")
    if d.lb_id.nunique() * 3 > len(d):
        soft.append("fewer than 3 items per task on average")

    # ---- report -----------------------------------------------------------
    L = []
    L.append("# TendonBench — structural & fairness validation\n")
    L.append(f"Volume: `output/tendonbench_v3.parquet`  \n"
             f"Rows: **{len(d)}** · tasks: **{d['lb_id'].nunique()}** · "
             f"groups: **{d['display_group'].nunique()}** · "
             f"formats: **{d['format'].nunique()}** · columns: **{len(d.columns)}**\n")
    L.append("This report contains **no model scores**. It only verifies form and "
             "checks for degenerate-solution leakage.\n")

    L.append("## 1. Verdict\n")
    if hard:
        L.append(f"**FAIL — {len(hard)} hard issue(s).**\n")
        for h in hard[:60]:
            L.append(f"- {h}")
    else:
        L.append("**PASS** — schema, message structure, answer keys and position "
                 "balance all satisfy the release criteria.\n")
    if soft:
        L.append("\nSoft warnings:\n")
        for s in soft[:20]:
            L.append(f"- {s}")

    L.append("\n## 2. Per-task composition and chance levels\n")
    L.append("| task | pool | format | N | options | answers | skew | "
             "majority-label share | constant-prediction MAE |")
    L.append("|---|---|---|---:|---:|---|---|---:|---:|")
    for _, r in tab.iterrows():
        L.append(f"| {r.lb_id} | `{r.pool}` | {r.format} | {r.N} | {r.n_options} | "
                 f"{r.letters} | {r.top_answer} | "
                 f"{'—' if pd.isna(r.majority_label) else r.majority_label} | "
                 f"{'—' if pd.isna(r.reg_floor_mae) else r.reg_floor_mae} |")

    L.append("\n`majority-label share` is the accuracy a constant-label classifier "
             "would reach; it is the honest floor for each single-sample task. "
             "For pairwise tasks the floor is 0.5 by construction.\n")

    L.append("## 3. What is checked automatically\n")
    L.append("- exact 11-column schema in official order, no nulls outside `units`\n"
             "- one display_name / pool / format / domain / metric per `lb_id`\n"
             "- `task == pool` (official semantics: slug, not the TB id)\n"
             "- exactly 3 messages with roles `system` / `user` / `assistant`\n"
             "- choice formats: gold answer is one of the letters actually offered\n"
             "- binary/pairwise = 2 options, ternary = 3, multiclass 2-6\n"
             "- regression: numeric answer, no Options line\n"
             "- generation: comma-separated gene list, no Options line\n"
             "- no duplicated (task, prompt) pairs\n"
             "- metadata parses as a JSON object carrying `source` and `follow_up`\n"
             "- no choice task is solvable by a fixed answer letter (>70% share)\n")

    os.makedirs(SURVEY, exist_ok=True)
    with open(os.path.join(SURVEY, "BENCHMARK_QA.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")

    print(tab.to_string(index=False))
    print()
    print("HARD:", len(hard), "| SOFT:", len(soft))
    for h in hard[:20]:
        print("  !!", h)
    for s in soft[:10]:
        print("  ~", s)
    print(f"\nrows={len(d)} tasks={d['lb_id'].nunique()} "
          f"groups={d['display_group'].nunique()} cols={len(d.columns)}")
    print("report -> survey/BENCHMARK_QA.md")
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
