#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Proteomics tasks (TB-0022..0025) from PXD029202's dedicated LFQ table.

This module is intentionally SEPARATE from build_v3.py's v0.3 builders:
  * it appends 4 new tasks, it does not touch any of the frozen 6,607 items;
  * features = 53 high-variance proteins z-scored across the 56 dialysate
    samples (direct analogue of the 53-gene transcriptomic panel);
  * prompts are rendered ONLY through promptfmt.py (official formats);
  * gold labels come from the embedded group labels in the LFQ table;
  * domain = "proteomics" (the row() helper in build_v3 is patched by main).

Signal gates (survey/PROTEOMICS_LABELED_GATE.md) ALL PASSED:
  Injured vs Healthy  bacc 0.875; Outcome>90 vs <70 0.911;
  within Injured 0.857; within Healthy 0.857.

NO language model is run. No scores are produced.
"""
import os
import warnings

import numpy as np
import pandas as pd

import promptfmt as P
from proteomics_lfq_labeled_gate import load as load_lfq

warnings.filterwarnings("ignore")


PANEL_SIZE = 53


def _prepare():
    X, genes, samp = load_lfq()
    X = np.log2(np.where(X > 0, X, np.nan))
    med = np.nanmedian(X, axis=0)
    X = np.where(np.isnan(X), med, X)
    # per-protein z across samples
    mu, sd = X.mean(axis=1, keepdims=True), X.std(axis=1, keepdims=True)
    z = np.nan_to_num((X - mu) / np.where(sd == 0, np.nan, sd))
    var = z.var(axis=1)
    top = np.argsort(var)[::-1][:PANEL_SIZE]
    panel = [str(genes[i]) for i in top]
    Z = z[top]                      # 53 x 56
    labels = [(s[1], s[2], s[3]) for s in samp]
    return Z, panel, labels


def build():
    """Return (rows, domain_patch). `row` is injected by build_v3 to avoid cycles."""
    from build_v3 import row, clean_meta, LETTERS, rotate
    Z, panel, labels = _prepare()
    rows = []
    counter = 0

    def body_for(j):
        return P.para({g: float(Z[k, j]) for k, g in enumerate(panel)})

    def emit(lb, pool, name, group, fmt, metric, units, question, opts,
             correct_text, meta):
        nonlocal counter
        opts_out, idx = rotate(opts, correct_text, counter)
        u = P.choice(question, P.opts_line(opts_out), "Protein abundance profile",
                     body_for(meta["_sample_idx"]))
        m = {k: v for k, v in meta.items() if not k.startswith("_")}
        r = row(lb, pool, name, group, fmt, metric, units, u,
                LETTERS[idx], clean_meta(m))
        r["domain"] = "proteomics"       # <-- the only field that differs
        rows.append(r)
        counter += 1

    # TB-0022: Injured vs Healthy (all 56 dialysate samples)
    lb, pool, name, group = ("TB-0022", "tendon_dialysate_injury_status_binary",
                             "Dialysate Injury Status / Binary", "Proteomics")
    for j, (sid, side, outcome) in enumerate(labels):
        correct = "Injured" if side == "Injured" else "Healthy"
        emit(lb, pool, name, group, "binary", "accuracy", None,
             "Is this tendon dialysate sample from the injured side or the healthy side?",
             ["Injured", "Healthy"], correct,
             {"sample": sid, "label": correct, "outcome_group": outcome,
              "source": "PXD029202", "assay": "LFQ proteomics",
              "species": "Human", "format": "binary", "_sample_idx": j})

    # TB-0023: outcome group (>90 vs <70), all samples
    lb, pool, name, group = ("TB-0023", "tendon_dialysate_healing_outcome_binary",
                             "Healing Outcome Group / Binary", "Proteomics")
    for j, (sid, side, outcome) in enumerate(labels):
        correct = "ATRS >90" if outcome == "more_than_90" else "ATRS <70"
        emit(lb, pool, name, group, "binary", "accuracy", None,
             "Was this tendon dialysate sample from a patient with a 1-year ATRS outcome above 90 or below 70?",
             ["ATRS >90", "ATRS <70"], correct,
             {"sample": sid, "label": correct, "side": side,
              "source": "PXD029202", "assay": "LFQ proteomics",
              "species": "Human", "format": "binary", "_sample_idx": j})

    # TB-0024 / TB-0025: outcome within each side (multiclass 3-way by side+outcome)
    lb, pool, name, group = ("TB-0024", "tendon_dialysate_state_multiclass",
                             "Dialysate Injury & Outcome / Multiclass", "Proteomics")
    for j, (sid, side, outcome) in enumerate(labels):
        correct = f"{side}, {outcome.replace('_', '')}"
        opts = ["Injured, morethan90", "Injured, lessthan70",
                "Healthy, morethan90", "Healthy, lessthan70"]
        emit(lb, pool, name, group, "multiclass", "accuracy", None,
             "Which combination of injury side and 1-year ATRS outcome group does this tendon dialysate sample belong to?",
             opts, correct,
             {"sample": sid, "label": correct, "side": side,
              "outcome_group": outcome, "source": "PXD029202",
              "assay": "LFQ proteomics", "species": "Human",
              "format": "multiclass", "_sample_idx": j})

    print(f"build_proteomics -> {len(rows)} rows "
          f"(TB-0022: 56, TB-0023: 56, TB-0024: 56)")
    return rows
