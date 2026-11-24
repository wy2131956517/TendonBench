#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build the TendonBench volume with the paper's method, in one place.

Design rules (measured on official/longebench_mini.parquet):
  * one data source family = one group of tasks (display_group)
  * every task declares format / metric / units, exactly as the release does
  * six formats are covered: binary, multiclass, ternary, pairwise, regression,
    generation
  * prompts are rendered ONLY through src/promptfmt.py
  * gold answers are looked up (never typed by hand) then verified by
    src/validate_benchmark.py
  * answer letters are assigned by a deterministic rotation so no task can be
    solved by always answering one letter

Feature representation: the 53-gene tendon panel, z-scored per dataset (across
samples), rendered as one inline paragraph of `GENE: +0.42` items.  Z-scoring
removes platform/absolute-level differences so chip, bulk RNA-seq, snRNA
pseudobulk and Visium spots can share one prompt template.

Writes output/tendonbench_v3.parquet and output/composition_v3.csv.
No model is run and nothing is scored.
"""
import json
import os
import re
import itertools

import numpy as np
import pandas as pd

import promptfmt as P
from process_visium import PANEL

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "processed")
EXTRA = os.path.join(PROC, "extra")
OUT = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

LETTERS = P.LETTERS


# ------------------------------------------------------------------ helpers
def load_matrix(path, panel=PANEL):
    """Gene x sample matrix restricted to the panel, index uppercased."""
    m = pd.read_parquet(path)
    m.index = [str(x).upper() for x in m.index]
    m = m[~m.index.duplicated()]
    keep = [g for g in panel if g in m.index]
    return m.loc[keep]


def zscore(m):
    """Per-gene z-score across samples (row-wise)."""
    mu = m.mean(axis=1)
    sd = m.std(axis=1, ddof=0).replace(0, np.nan)
    z = m.sub(mu, axis=0).div(sd, axis=0)
    return z.fillna(0.0)


def body(z, sample, genes):
    """One inline paragraph of signed z-scores, official style."""
    return P.para({g: float(z.loc[g, sample]) for g in genes})


def rotate(labels, correct, counter):
    """Place `correct` at position counter % n, fill the rest deterministically."""
    n = len(labels)
    idx = counter % n
    rest = [x for x in labels if x != correct]
    out = rest[:idx] + [correct] + rest[idx:]
    return out, idx


_ROW_COUNTER = itertools.count(0)


def row(lb, pool, name, group, fmt, metric, units, user, answer, meta):
    idx = next(_ROW_COUNTER)
    meta = dict(meta)
    meta.setdefault("format", fmt)
    meta.setdefault("follow_up", P.follow_up(meta))
    # official provenance triple: which config / which source task / which index
    meta.setdefault("source_config", "benchmark")
    meta.setdefault("source_lb_id", lb)
    meta.setdefault("source_index", idx)
    return {
        "lb_id": lb, "pool": pool, "display_name": name, "display_group": group,
        "domain": "transcriptomics", "format": fmt, "metric": metric,
        "units": units, "task": pool,
        "messages": [
            {"role": "system", "content": P.SYSTEM},
            {"role": "user", "content": user},
            {"role": "assistant", "content": answer},
        ],
        "metadata": json.dumps(meta, ensure_ascii=False),
    }


def clean_meta(meta):
    """Drop numpy scalars so json.dumps works, keep provenance keys."""
    out = {}
    for k, v in meta.items():
        if isinstance(v, (np.integer,)):
            v = int(v)
        elif isinstance(v, (np.floating,)):
            v = float(v)
        elif isinstance(v, (np.bool_,)):
            v = bool(v)
        if v is None or (isinstance(v, float) and np.isnan(v)):
            continue
        out[k] = v
    return out


# ============================================================ task builders
def task_genes(zframes):
    """Genes present in EVERY dataset of a task, in canonical PANEL order.

    Tasks that pool several platforms must show the same gene set in every
    prompt; otherwise prompt length itself leaks which source a sample is from.
    """
    common = None
    for z in zframes:
        s = set(z.index)
        common = s if common is None else (common & s)
    return [g for g in PANEL if g in (common or set())]


def build_state_multiclass():
    """TB-0001 / TB-0021 · tendon state, **one source per task**.

    An earlier version pooled GSE26051 (bulk array) with CELLxGENE pseudobulk in
    a single four-state task. A within-source audit showed the pooled score was
    carried by platform recognition (GSE26051 alone: balanced accuracy 0.401,
    i.e. the majority rate; CELLxGENE alone: 0.725). The two sources are now
    split so no task can be solved by recognising the assay.
      TB-0001  GSE26051 only, three states (no neonatal in this cohort)
      TB-0021  CELLxGENE pseudobulk only, four states
    """
    # ---------------- TB-0001: GSE26051, lesional vs non-lesional ----------
    # A three-way state split (mature / aged / pathological) was tested first and
    # failed the signal gate: balanced accuracy 0.414 against a 0.548 majority
    # rate, i.e. the age sub-split is not encoded in these 53 genes. Only the
    # pathology axis survives, so TB-0001 is the binary form of that axis.
    m = load_matrix(os.path.join(PROC, "gse26051_gene_matrix.parquet"))
    st = pd.read_parquet(os.path.join(PROC, "state_meta.parquet"))
    st = st[st["source"] == "GSE26051"]
    meta1 = st.reindex([c for c in m.columns if c in st.index])
    z1 = zscore(m[meta1.index])
    genes1 = task_genes([z1])
    labels1 = ["Non-lesional (control)", "Lesional (tendinopathy)"]

    rows, ctr = [], 0
    for s in meta1.index:
        ds = str(meta1.loc[s, "disease_state"])
        if ds not in ("Lesional", "Non-lesional"):
            continue
        correct = ("Lesional (tendinopathy)" if ds == "Lesional"
                   else "Non-lesional (control)")
        opts, idx = rotate(labels1, correct, ctr)
        ctr += 1
        q = ("A tendon biopsy was taken during surgery. Is this tissue lesional "
             "(tendinopathic) or non-lesional? Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z1, s, genes1))
        rows.append(row("TB-0001", "tendon_lesional_status_binary",
                        "Tendon Lesional Status / Binary", "Tendon State",
                        "binary", "accuracy", None, u, LETTERS[idx],
                        clean_meta({"source": "GSE26051", "sample": s,
                                    "label": correct, "species": "Human",
                                    "donor": meta1.loc[s].get("donor"),
                                    "age": meta1.loc[s].get("age"),
                                    "format": "binary"})))

    # ---------------- TB-0021: CELLxGENE, four states ----------------------
    mc = load_matrix(os.path.join(PROC, "cellxgene_pseudobulk.parquet"))
    meta2 = pd.read_parquet(os.path.join(PROC, "cellxgene_meta.parquet")).set_index("sample")
    meta2 = meta2.loc[[c for c in mc.columns if c in meta2.index]]
    z2 = zscore(mc[meta2.index])
    genes2 = task_genes([z2])
    labels2 = ["Neonatal", "Mature-healthy", "Aged", "Pathological"]

    ctr = 0
    for s in meta2.index:
        state = meta2.loc[s, "state"]
        if state not in labels2:
            continue
        opts, idx = rotate(labels2, state, ctr)
        ctr += 1
        q = ("Which biological state best describes this human tendon sample? "
             "Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z2, s, genes2))
        rows.append(row("TB-0021", "tendon_state_cellxgene_multiclass",
                        "Tendon State (snRNA) / Multiclass", "Tendon State",
                        "multiclass", "accuracy", None, u, LETTERS[idx],
                        clean_meta({"source": meta2.loc[s].get("source", "cellxgene"),
                                    "sample": s, "label": state, "species": "Human",
                                    "donor": meta2.loc[s].get("donor"),
                                    "age": meta2.loc[s].get("age"),
                                    "tissue": meta2.loc[s].get("tissue"),
                                    "format": "multiclass"})))
    return rows


def build_state_pairwise():
    """TB-0002 · within-donor lesional vs non-lesional pairs (same patient, same site)."""
    lb, pool = "TB-0002", "tendon_state_within_donor_pairwise"
    name, group = "Tendon State / Pairwise (within-donor)", "Tendon State"
    meta = pd.read_parquet(os.path.join(PROC, "gse26051_meta.parquet")).set_index("gsm")
    m = load_matrix(os.path.join(PROC, "gse26051_gene_matrix.parquet"))
    meta = meta.loc[[c for c in m.columns if c in meta.index]]
    z = zscore(m[meta.index])
    genes = task_genes([z])

    rows, ctr = [], 0
    for donor, g in meta.groupby("donor"):
        les = g[g.disease_state == "Lesional"]
        non = g[g.disease_state == "Non-lesional"]
        if les.empty or non.empty:
            continue
        a, b = non.index[0], les.index[0]
        # alternate which slot holds the lesional sample: otherwise a model can
        # learn "the answer is always Sample B" without reading the profiles
        if ctr % 2 == 0:
            a, b = les.index[0], non.index[0]
            correct = "Sample A is lesional"
        else:
            correct = "Sample B is lesional"
        labels = ["Sample A is lesional", "Sample B is lesional"]
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("Two tendon biopsies were taken from the SAME donor, at the same "
             "anatomical site; one is lesional (tendinopathic) and one is not. "
             "Which sample is the lesional one? Answer with one letter.")
        u = P.pair(q, P.opts_line(opts),
                   "Sample A", body(z, a, genes),
                   "Sample B", body(z, b, genes))
        rows.append(row(lb, pool, name, group, "pairwise", "accuracy", None, u,
                        LETTERS[idx],
                        clean_meta({"source": "GSE26051", "donor": donor,
                                    "samples": [a, b],
                                    "states": (["Lesional", "Non-lesional"]
                                               if correct == "Sample A is lesional"
                                               else ["Non-lesional", "Lesional"]),
                                    "answer_label": correct,
                                    "species": "Human",
                                    "format": "pairwise"})))
    return rows


def build_rotator_cuff():
    """TB-0003 · degenerative vs traumatic rotator cuff tear (GSE180836, 31)."""
    lb, pool = "TB-0003", "rotator_cuff_tear_binary"
    name, group = "Rotator Cuff Tear / Binary", "Rotator Cuff"
    m = load_matrix(os.path.join(EXTRA, "GSE180836_matrix.parquet"))
    meta = pd.read_parquet(os.path.join(EXTRA, "GSE180836_meta.parquet"))
    meta = meta.set_index("sample")
    z = zscore(m[meta.index])
    genes = [g for g in PANEL if g in z.index]
    labels = ["Degenerative tear", "Traumatic tear"]

    rows, ctr = [], 0
    for s in m.columns:
        lab = meta.loc[s, "group"]
        correct = "Degenerative tear" if lab == "Degenerative" else "Traumatic tear"
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("A rotator cuff tendon was repaired surgically. Was the tear "
             "degenerative or traumatic in origin? Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z, s, genes))
        rows.append(row(lb, pool, name, group, "binary", "accuracy", None, u,
                        LETTERS[idx],
                        clean_meta({"source": "GSE180836", "sample": s,
                                    "label": lab, "species": "Human",
                                    "age": meta.loc[s, "age"],
                                    "sex": meta.loc[s, "sex"],
                                    "format": "binary"})))
    return rows


def build_tendinopathy_binary():
    """TB-0004 · healthy vs tendinopathic tendon (GSE293788 + GSE108933)."""
    lb, pool = "TB-0004", "tendinopathy_healthy_binary"
    name, group = "Tendinopathy / Binary", "Tendinopathy"
    parts = [("GSE293788", "genotype"), ("GSE108933", None)]
    labels = ["Healthy tendon", "Tendinopathic tendon"]

    loaded = []
    for gse, _ in parts:
        m = load_matrix(os.path.join(EXTRA, f"{gse}_matrix.parquet"))
        meta = pd.read_parquet(os.path.join(EXTRA, f"{gse}_meta.parquet")).set_index("sample")
        meta = meta.reindex(m.columns)
        loaded.append((gse, zscore(m), meta))
    genes = task_genes([z for _, z, _ in loaded])

    rows, ctr = [], 0
    for gse, z, meta in loaded:
        for s in z.columns:
            g = meta.loc[s, "group"]
            correct = "Healthy tendon" if g == "Healthy" else "Tendinopathic tendon"
            opts, idx = rotate(labels, correct, ctr)
            ctr += 1
            q = ("Is this human tendon sample healthy or tendinopathic? "
                 "Answer with one letter.")
            u = P.choice(q, P.opts_line(opts),
                         "Gene expression profile (53 tendon genes, per-gene z-score)",
                         body(z, s, genes))
            rows.append(row(lb, pool, name, group, "binary", "accuracy", None, u,
                            LETTERS[idx],
                            clean_meta({"source": gse, "sample": s, "label": g,
                                        "species": "Human", "format": "binary"})))
    return rows


def build_symptom_binary():
    """TB-0005 · symptomatic vs asymptomatic tendon (GSE298211)."""
    lb, pool = "TB-0005", "tendon_symptom_status_binary"
    name, group = "Symptom Status / Binary", "Symptom Status"
    m = load_matrix(os.path.join(EXTRA, "GSE298211_matrix.parquet"))
    meta = pd.read_parquet(os.path.join(EXTRA, "GSE298211_meta.parquet")).set_index("sample")
    z = zscore(m[meta.index])
    genes = [g for g in PANEL if g in z.index]
    labels = ["Asymptomatic", "Symptomatic"]

    rows, ctr = [], 0
    for s in m.columns:
        g = meta.loc[s, "group"].lower()
        correct = "Symptomatic" if g.startswith("sympt") else "Asymptomatic"
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("A tendon biopsy was taken from a patient with a chronic tendon "
             "disorder. Was this tendon symptomatic or asymptomatic? "
             "Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z, s, genes))
        rows.append(row(lb, pool, name, group, "binary", "accuracy", None, u,
                        LETTERS[idx],
                        clean_meta({"source": "GSE298211", "sample": s,
                                    "label": g, "species": "Human",
                                    "site": meta.loc[s, "tissue_site"],
                                    "format": "binary"})))
    return rows


def _age_pairs(cap=900):
    """Shared, deterministic pool of age-annotated pairs from both cohorts.

    Returns (pairs, z, genes, age_of, src_of) where pairs are (older, younger).
    Used by TB-0017 (which is older?) and TB-0006 (how much older?), the same
    way the official release derives several formats from one sample set.
    """
    loaded = []
    for gse, mp, metap in [
        ("GSE180836", os.path.join(EXTRA, "GSE180836_matrix.parquet"),
         os.path.join(EXTRA, "GSE180836_meta.parquet")),
        ("GSE26051", os.path.join(PROC, "gse26051_gene_matrix.parquet"),
         os.path.join(PROC, "gse26051_meta.parquet")),
    ]:
        m = load_matrix(mp)
        meta = pd.read_parquet(metap)
        key = "gsm" if "gsm" in meta.columns else "sample"
        meta = meta.set_index(key).reindex(m.columns)
        loaded.append((gse, zscore(m), meta))
    genes = task_genes([z for _, z, _ in loaded])

    recs = []
    for gse, z, meta in loaded:
        for s in z.columns:
            if "age" in meta and pd.notna(meta.loc[s, "age"]):
                recs.append((gse, s, float(meta.loc[s, "age"])))
    recs.sort(key=lambda x: x[1])

    pairs = []
    for i in range(len(recs)):
        for j in range(i + 1, len(recs)):
            ga, sa, aa = recs[i]
            gb, sb, ab = recs[j]
            if abs(aa - ab) >= 5:
                pairs.append((sa, sb) if aa > ab else (sb, sa))
    print(f"  age pair pool: {len(recs)} samples, {len(pairs)} pairs (gap>=5y)")

    target = min(cap, len(pairs))
    idxs = [int(round(k * (len(pairs) - 1) / max(target - 1, 1))) for k in range(target)]
    sampled = [pairs[i] for i in idxs]

    zs = {s: z for _, z, _ in loaded for s in z.columns}
    age_of = {s: a for _, s, a in recs}
    src_of = {s: g for g, z, _ in loaded for s in z.columns}
    return sampled, zs, genes, age_of, src_of


def build_age_regression():
    """TB-0006 · how much older is one donor than the other (years, MAE).

    An absolute-age version was tested first and failed the signal gate: ridge on
    single profiles gave MAE 9.1 against 8.0 for a constant predictor (R2 < 0),
    within each cohort too. The relative form works (MAE 6.9 vs 14.0, r = 0.84),
    so the regression task asks for the age DIFFERENCE of a pair.
    """
    lb, pool = "TB-0006", "tendon_age_difference_regression"
    name, group = "Tendon Age Difference / Regression", "Tendon Age"
    pairs, zs, genes, age_of, src_of = _age_pairs()

    rows, ctr = [], 0
    for older, younger in pairs:
        diff = age_of[older] - age_of[younger]
        # alternate which slot holds the older donor; the answer is signed so
        # the prompt never gives away which sample is older
        if ctr % 2 == 0:
            a, b, signed = younger, older, -diff
        else:
            a, b, signed = older, younger, diff
        ctr += 1
        q = ("Two human tendon samples are shown. How many years older is "
             "Sample A than Sample B? Answer with a single signed number in "
             "years (negative if Sample B is older).")
        u = (f"{q}\n\nSample A:\n{body(zs[a], a, genes)}"
             f"\n\nSample B:\n{body(zs[b], b, genes)}")
        rows.append(row(lb, pool, name, group, "regression", "mae", "years", u,
                        str(int(round(signed))),
                        clean_meta({"samples": [a, b],
                                    "ages": [age_of[a], age_of[b]],
                                    "sources": [src_of[a], src_of[b]],
                                    "source": (src_of[a] if src_of[a] == src_of[b]
                                               else f"{src_of[a]}+{src_of[b]}"),
                                    "species": "Human",
                                    "answer": int(round(signed)),
                                    "units": "years",
                                    "format": "regression"})))
    return rows


def build_age_ternary():
    """TB-0007 · compare two profiles: older / younger / same decade."""
    lb, pool = "TB-0007", "tendon_age_ternary"
    name, group = "Tendon Age / Ternary", "Tendon Age"
    m = load_matrix(os.path.join(EXTRA, "GSE180836_matrix.parquet"))
    meta = pd.read_parquet(os.path.join(EXTRA, "GSE180836_meta.parquet")).set_index("sample")
    z = zscore(m[meta.index])
    genes = [g for g in PANEL if g in z.index]
    ages = meta["age"].dropna().astype(float).sort_values()
    samples = list(ages.index)

    pairs = []
    for i in range(len(samples)):
        for j in range(i + 1, len(samples)):
            a, b = samples[i], samples[j]
            a_dec, b_dec = int(ages[a] // 10), int(ages[b] // 10)
            if a_dec == b_dec:
                pairs.append((a, b, "same"))
            else:
                older, younger = (a, b) if ages[a] > ages[b] else (b, a)
                # deterministic alternation of which slot shows the older donor
                if len(pairs) % 2 == 0:
                    pairs.append((older, younger, "A"))
                else:
                    pairs.append((younger, older, "B"))

    # balance the three answer classes; the same-decade class is the bottleneck
    # at 172 pairs, so every class can go that high
    by_cls = {"A": [], "B": [], "same": []}
    for a, b, c in pairs:
        by_cls[c].append((a, b))
    cap = min(len(v) for v in by_cls.values())
    pairs = ([(a, b, "A") for a, b in by_cls["A"][:cap]] +
             [(a, b, "B") for a, b in by_cls["B"][:cap]] +
             [(a, b, "same") for a, b in by_cls["same"][:cap]])

    rows, ctr = [], 0
    labels = ["Sample A is older", "Sample B is older", "Same age decade"]
    for a, b, older in pairs:
        if older == "same":
            correct = "Same age decade"
        elif older == "A":
            correct = "Sample A is older"
        else:
            correct = "Sample B is older"
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("Two tendon samples are shown. Which donor is older, or are they "
             "in the same age decade? Answer with one letter.")
        u = P.pair(q, P.opts_line(opts),
                   "Sample A", body(z, a, genes),
                   "Sample B", body(z, b, genes))
        rows.append(row(lb, pool, name, group, "ternary", "accuracy", "years", u,
                        LETTERS[idx],
                        clean_meta({"source": "GSE180836", "samples": [a, b],
                                    "ages": [float(ages[a]), float(ages[b])],
                                    "answer_label": correct,
                                    "species": "Human",
                                    "format": "ternary"})))
    return rows


def build_developmental_binary():
    """TB-0008 · neonatal vs adult tendon (GSE291185 human? mouse; GSE173770 mouse)."""
    lb, pool = "TB-0008", "tendon_developmental_stage_binary"
    name, group = "Developmental Stage / Binary", "Developmental Stage"
    labels = ["Neonatal tendon", "Adult tendon"]
    loaded = []
    for gse, mp, metap, col in [
        ("GSE291185", os.path.join(PROC, "GSE291185_gene_matrix.parquet"),
         os.path.join(PROC, "GSE291185_meta.parquet"), "state"),
        ("GSE173770", os.path.join(EXTRA, "GSE173770_matrix.parquet"),
         os.path.join(EXTRA, "GSE173770_meta.parquet"), "group"),
    ]:
        m = load_matrix(mp)
        meta = pd.read_parquet(metap)
        if "sample" in meta.columns:
            meta = meta.set_index("sample")
        meta = meta.reindex(m.columns)
        loaded.append((gse, zscore(m), meta, col))
    genes = task_genes([z for _, z, _, _ in loaded])

    rows, ctr = [], 0
    for gse, z, meta, col in loaded:
        for s in z.columns:
            v = str(meta.loc[s, col])
            if "spleen" in v.lower():
                continue
            if "neonatal" in v.lower() or v == "Neonatal":
                correct = "Neonatal tendon"
            elif "adult" in v.lower() or v == "Mature-healthy":
                correct = "Adult tendon"
            else:
                continue
            opts, idx = rotate(labels, correct, ctr)
            ctr += 1
            q = ("Is this tendon sample from a neonatal (young) or adult donor? "
                 "Answer with one letter.")
            u = P.choice(q, P.opts_line(opts),
                         "Gene expression profile (53 tendon genes, per-gene z-score)",
                         body(z, s, genes))
            rows.append(row(lb, pool, name, group, "binary", "accuracy", None, u,
                            LETTERS[idx],
                            clean_meta({"source": gse, "sample": s,
                                        "label": correct,
                                        "species": "Mouse",
                                        "format": "binary"})))
    return rows


def build_loading_multiclass():
    """TB-0009 · mechanical loading regimen (GSE273566, five regimens).

    The supplementary table carries BOTH `_count` and `_fpkm` columns for the
    same library; using both would emit the same biological sample twice. Only
    `_count` columns are used here (one row per library). The GEO series
    registers 9 libraries (static/MFR25/MFR50); the remaining 9 (Static_4-6,
    UFR25, UFR50) exist only as named columns of the supplementary table, so
    their regimen is taken from the column name and flagged in metadata.
    """
    lb, pool = "TB-0009", "tendon_loading_regimen_multiclass"
    name, group = "Loading Regimen / Multiclass", "Loading Regimen"
    m = load_matrix(os.path.join(EXTRA, "GSE273566_matrix.parquet"))
    meta = pd.read_parquet(os.path.join(EXTRA, "GSE273566_meta.parquet")).set_index("sample")
    # one column per biological library: drop the _fpkm duplicates
    count_cols = [c for c in m.columns if str(c).endswith("_count")]
    m = m[count_cols]
    meta = meta.reindex(count_cols)
    z = zscore(m)
    genes = [g for g in PANEL if g in z.index]

    mapping = {"static": "Static control", "mfr25": "MFR 25%", "mfr50": "MFR 50%",
               "ufr25": "UFR 25%", "ufr50": "UFR 50%"}
    labels = ["Static control", "MFR 25%", "MFR 50%", "UFR 25%", "UFR 50%"]

    rows, ctr = [], 0
    for s in m.columns:
        base = re.sub(r"_(count|fpkm)$", "", str(s))
        reg = base.split("_")[0].lower()
        if reg not in mapping:
            continue
        correct = mapping[reg]
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("Human mesenchymal stem cells were seeded in a tendon "
             "tissue-engineering construct and cultured under one mechanical "
             "loading regimen. Which regimen was applied? Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z, s, genes))
        rows.append(row(lb, pool, name, group, "multiclass", "accuracy", None, u,
                        LETTERS[idx],
                        clean_meta({"source": "GSE273566", "sample": s,
                                    "label": correct, "species": "Human",
                                    "regimen_from": "GEO sample record" if reg in
                                    ("static", "MFR25", "MFR50") and
                                    base in ("Static_1", "Static_2", "Static_3",
                                             "MFR25_1", "MFR25_2", "MFR25_3",
                                             "MFR50_1", "MFR50_2", "MFR50_3")
                                    else "supplementary column name",
                                    "format": "multiclass"})))
    return rows


def build_scaffold_tasks():
    """TB-0010/TB-0011 · scaffold alignment (binary) and pore diameter (multiclass)."""
    m = load_matrix(os.path.join(PROC, "gse190085_gene_matrix_v3.parquet"))
    meta = pd.read_parquet(os.path.join(PROC, "gse190085_meta.parquet"))
    z = zscore(m[meta.index])
    genes = [g for g in PANEL if g in z.index]
    out = []

    # TB-0010 alignment
    labels = ["Aligned fibres", "Random fibres"]
    rows, ctr = [], 0
    for s in m.columns:
        al = str(meta.loc[s, "alignment"])
        correct = "Aligned fibres" if al == "Aligned" else "Random fibres"
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("Human tendon cells were seeded on an electrospun scaffold. Were "
             "the scaffold fibres aligned or randomly oriented? "
             "Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z, s, genes))
        rows.append(row("TB-0010", "scaffold_alignment_binary", "Scaffold Alignment / Binary",
                        "Scaffold", "binary", "accuracy", None, u, LETTERS[idx],
                        clean_meta({"source": "GSE190085", "sample": s,
                                    "label": correct, "species": "Human",
                                    "donor": meta.loc[s, "donor"],
                                    "diameter": int(meta.loc[s, "diameter"]),
                                    "format": "binary"})))
    out += rows

    # TB-0011 diameter, binned small vs large
    # A four-way version (300/1000/2000/4000 um) failed the signal gate
    # (balanced accuracy 0.333 vs 0.25 chance): adjacent diameters are not
    # distinguishable in these genes. Binning into <=1000 vs >=2000 works
    # (0.729 vs 0.500) and keeps all 48 libraries.
    labels = ["Small pore (<=1000 um)", "Large pore (>=2000 um)"]
    rows, ctr = [], 0
    for s in m.columns:
        d = int(meta.loc[s, "diameter"])
        correct = "Small pore (<=1000 um)" if d <= 1000 else "Large pore (>=2000 um)"
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("Human tendon cells were seeded on an electrospun scaffold. Was the "
             "nominal fibre pore size small (<=1000 um) or large (>=2000 um)? "
             "Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z, s, genes))
        rows.append(row("TB-0011", "scaffold_pore_size_binary", "Scaffold Pore Size / Binary",
                        "Scaffold", "binary", "accuracy", "um", u, LETTERS[idx],
                        clean_meta({"source": "GSE190085", "sample": s,
                                    "label": correct, "species": "Human",
                                    "donor": meta.loc[s, "donor"],
                                    "alignment": meta.loc[s, "alignment"],
                                    "diameter": d,
                                    "format": "binary"})))
    out += rows
    return out


def build_tissue_identity():
    """TB-0012 · identify the musculoskeletal tissue of origin (GSE106292)."""
    lb, pool = "TB-0012", "musculoskeletal_tissue_identity_multiclass"
    name, group = "Tissue Identity / Multiclass", "Tissue Identity"
    m = load_matrix(os.path.join(EXTRA, "GSE106292_matrix.parquet"))
    meta = pd.read_parquet(os.path.join(EXTRA, "GSE106292_meta.parquet")).set_index("sample")
    z = zscore(m[meta.index])
    genes = [g for g in PANEL if g in z.index]
    mapping = {"tendon": "Tendon", "ligament": "Ligament", "cartilage": "Cartilage",
               "bone": "Bone", "muscle": "Skeletal muscle"}
    labels = ["Tendon", "Ligament", "Cartilage", "Bone", "Skeletal muscle"]

    rows, ctr = [], 0
    for s in m.columns:
        g = str(meta.loc[s, "group"]).lower()
        if g not in mapping:
            continue
        correct = mapping[g]
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("A human musculoskeletal tissue sample was profiled. Which tissue "
             "does this expression profile come from? Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z, s, genes))
        rows.append(row(lb, pool, name, group, "multiclass", "accuracy", None, u,
                        LETTERS[idx],
                        clean_meta({"source": "GSE106292", "sample": s,
                                    "label": correct, "species": "Human",
                                    "format": "multiclass"})))
    return rows


def build_spatial_compartment():
    """TB-0013 · anatomical compartment of a single Visium spot."""
    lb, pool = "TB-0013", "visium_compartment_multiclass"
    name, group = "Spatial Compartment / Multiclass", "Spatial"
    v = pd.read_parquet(os.path.join(PROC, "visium_spot_panel.parquet"))
    keep = ["tendon", "enthesis_cartilage", "muscle", "loose_connective"]
    v = v[v["compartment"].isin(keep)].copy()
    # Use all spots, but cap the largest class at 600 so the majority-class
    # floor stays near 0.26 instead of 0.48 (muscle alone is 1,699 spots).
    v = (v.sort_values(["compartment", "section", "barcode"])
           .groupby("compartment", group_keys=False).head(600))
    genes = [g for g in PANEL if g in v.columns]
    labels = ["tendon proper", "enthesis / fibrocartilage", "skeletal muscle",
              "loose connective tissue / paratenon"]
    lab_map = dict(zip(keep, labels))

    rows, ctr = [], 0
    for _, r in v.iterrows():
        correct = lab_map[r["compartment"]]
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("This is one 55 um spot from a 10x Visium section of human foetal "
             "tendon. Which anatomical compartment does it most likely belong to? "
             "Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Spot expression (per-gene z-score, log-normalized counts)",
                     P.para({g: float(r[g]) for g in genes}))
        rows.append(row(lb, pool, name, group, "multiclass", "accuracy", None, u,
                        LETTERS[idx],
                        clean_meta({"source": "Zenodo Visium", "section": r["section"],
                                    "barcode": r["barcode"], "label": correct,
                                    "donor": r["donor"], "species": "Human",
                                    "format": "multiclass"})))
    return rows


def build_spatial_enthesis(binary=True):
    """TB-0014 · enthesis vs tendon proper (binary)."""
    lb, pool = "TB-0014", "visium_enthesis_binary"
    name, group = "Enthesis / Binary", "Spatial"
    v = pd.read_parquet(os.path.join(PROC, "visium_spot_panel.parquet"))
    v = v[v["compartment"].isin(["enthesis_cartilage", "tendon"])].copy()
    # use every available spot of the smaller class (tendon, 579) in both
    v = (v.sort_values(["compartment", "section", "barcode"])
           .groupby("compartment", group_keys=False).head(579))
    genes = [g for g in PANEL if g in v.columns]
    labels = ["tendon proper", "enthesis / fibrocartilage"]

    rows, ctr = [], 0
    for _, r in v.iterrows():
        correct = "enthesis / fibrocartilage" if r["compartment"] == "enthesis_cartilage" \
            else "tendon proper"
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("Is this Visium spot from the tendon proper or from the enthesis "
             "(fibrocartilaginous insertion)? Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Spot expression (per-gene z-score, log-normalized counts)",
                     P.para({g: float(r[g]) for g in genes}))
        rows.append(row(lb, pool, name, group, "binary", "accuracy", None, u,
                        LETTERS[idx],
                        clean_meta({"source": "Zenodo Visium", "section": r["section"],
                                    "barcode": r["barcode"], "label": correct,
                                    "donor": r["donor"], "species": "Human",
                                    "format": "binary"})))
    return rows


def build_spatial_pairwise():
    """TB-0015 · tendon proper vs paratenon, paired spots from one section."""
    lb, pool = "TB-0015", "visium_tendon_vs_paratenon_pairwise"
    name, group = "Tendon vs Paratenon / Pairwise", "Spatial"
    v = pd.read_parquet(os.path.join(PROC, "visium_spot_panel.parquet"))
    genes = [g for g in PANEL if g in v.columns]
    rows, ctr = [], 0
    for sec, g in v.groupby("section"):
        # pair every tendon spot with a paratenon spot from the same section,
        # limited by the smaller class in that section
        t = g[g.compartment == "tendon"].sort_values("barcode")
        l = g[g.compartment == "loose_connective"].sort_values("barcode")
        n = min(len(t), len(l))
        t, l = t.head(n), l.head(n)
        for (_, ta), (_, lb_) in zip(t.iterrows(), l.iterrows()):
            # alternate which slot holds the tendon spot so position alone
            # cannot solve the item
            if ctr % 2 == 0:
                a, b = lb_, ta
                correct = "Sample B is tendon proper"
            else:
                a, b = ta, lb_
                correct = "Sample A is tendon proper"
            labels = ["Sample A is tendon proper", "Sample B is tendon proper"]
            opts, idx = rotate(labels, correct, ctr)
            ctr += 1
            q = ("Two Visium spots were taken from the same section of human "
                 "foetal tendon. One is tendon proper and one is paratenon "
                 "(loose connective tissue). Which spot is tendon proper? "
                 "Answer with one letter.")
            u = P.pair(q, P.opts_line(opts),
                       "Sample A", P.para({x: float(a[x]) for x in genes}),
                       "Sample B", P.para({x: float(b[x]) for x in genes}))
            rows.append(row(lb, pool, name, group, "pairwise", "accuracy", None, u,
                            LETTERS[idx],
                            clean_meta({"source": "Zenodo Visium", "section": sec,
                                        "samples": [a["barcode"], b["barcode"]],
                                        "states": (["tendon", "paratenon"]
                                                   if correct == "Sample A is tendon proper"
                                                   else ["paratenon", "tendon"]),
                                        "answer_label": correct,
                                        "species": "Human", "format": "pairwise"})))
    return rows


def build_age_pairwise():
    """TB-0017 · which of two donors is older (sampled pairs, GTEx-style).

    The official GTEx pairwise task draws 900 pairs from 900 donors; Olink draws
    1,615 pairs from 93.  Here 77 age-annotated tendon samples support 2,926
    pairs; we sample 900 deterministically, requiring an age gap of >= 5 years
    so the question has a defensible answer.
    """
    lb, pool = "TB-0017", "tendon_age_pairwise"
    name, group = "Tendon Age / Pairwise", "Tendon Age"

    loaded = []
    for gse, mp, metap in [
        ("GSE180836", os.path.join(EXTRA, "GSE180836_matrix.parquet"),
         os.path.join(EXTRA, "GSE180836_meta.parquet")),
        ("GSE26051", os.path.join(PROC, "gse26051_gene_matrix.parquet"),
         os.path.join(PROC, "gse26051_meta.parquet")),
    ]:
        m = load_matrix(mp)
        meta = pd.read_parquet(metap)
        key = "gsm" if "gsm" in meta.columns else "sample"
        meta = meta.set_index(key).reindex(m.columns)
        loaded.append((gse, zscore(m), meta))
    genes = task_genes([z for _, z, _ in loaded])

    # pool all samples that have an age
    pool_recs = []
    for gse, z, meta in loaded:
        for s in z.columns:
            if "age" in meta and pd.notna(meta.loc[s, "age"]):
                pool_recs.append((gse, s, float(meta.loc[s, "age"])))
    pool_recs.sort(key=lambda x: (x[1]))
    print(f"  age pairwise pool: {len(pool_recs)} samples")

    pairs = []
    for i in range(len(pool_recs)):
        for j in range(i + 1, len(pool_recs)):
            ga, sa, aa = pool_recs[i]
            gb, sb, ab = pool_recs[j]
            if abs(aa - ab) >= 5:
                older, younger = ((sa, sb) if aa > ab else (sb, sa))
                pairs.append((older, younger))
    print(f"  candidate pairs (gap>=5y): {len(pairs)}")

    # deterministic even spacing across the candidate list, capped at 900
    target = min(900, len(pairs))
    idxs = [int(round(k * (len(pairs) - 1) / max(target - 1, 1))) for k in range(target)]
    sampled = [pairs[i] for i in idxs]

    zs = {s: z for _, z, _ in loaded for s in z.columns}
    age_of = {s: a for _, s, a in pool_recs}
    src_of = {s: g for g, z, _ in loaded for s in z.columns}
    rows, ctr = [], 0
    labels = ["Sample A is older", "Sample B is older"]
    for a, b in sampled:
        # a is the older sample by construction; alternate slots so the answer
        # is not always in the same position
        if ctr % 2 == 0:
            a, b = b, a
            correct = "Sample B is older"
        else:
            correct = "Sample A is older"
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("Two human tendon samples are shown. Which donor is older? "
             "Answer with one letter.")
        u = P.pair(q, P.opts_line(opts),
                   "Sample A", body(zs[a], a, genes),
                   "Sample B", body(zs[b], b, genes))
        rows.append(row(lb, pool, name, group, "pairwise", "accuracy", "years", u,
                        LETTERS[idx],
                        clean_meta({"source": (src_of[a] if src_of[a] == src_of[b]
                                               else f"{src_of[a]}+{src_of[b]}"),
                                    "samples": [a, b],
                                    "ages": [age_of[a], age_of[b]],
                                    "sources": [src_of[a], src_of[b]],
                                    "species": "Human",
                                    "answer_label": correct,
                                    "format": "pairwise"})))
    return rows


def build_chip_tasks():
    """TB-0018/TB-0019 · tendon-on-a-chip (GSE244543).

    24 libraries = 8 conditions x 3 replicates. Column names encode a 2 x 4
    design: with/without endothelial co-culture (EC_ prefix) crossed with
    control / ECM scaffold / ECM+TGF-b1 / rapamycin. Two tasks are derived from
    the same libraries because the two axes answer different questions:
      TB-0018 four-way treatment (6 per class)
      TB-0019 binary endothelial co-culture (12 vs 12)
    """
    m = load_matrix(os.path.join(EXTRA, "GSE244543_matrix.parquet"))
    z = zscore(m)
    genes = [g for g in PANEL if g in z.index]

    def parse(col):
        c = str(col)
        ec = c.upper().startswith("EC")
        low = c.lower()
        if "rapa" in low:
            treat = "Rapamycin"
        elif "pos_tgfb1" in low:
            treat = "ECM + TGF-beta1"
        elif "neg_tgfb1" in low:
            treat = "ECM scaffold only"
        elif "ctrl" in low:
            treat = "Control (cells only)"
        else:
            treat = "?"
        return ec, treat

    out = []

    # ---- TB-0018: four treatment classes -----------------------------------
    labels = ["Control (cells only)", "ECM scaffold only",
              "ECM + TGF-beta1", "Rapamycin"]
    rows, ctr = [], 0
    for s in m.columns:
        ec, treat = parse(s)
        if treat not in labels:
            continue
        opts, idx = rotate(labels, treat, ctr)
        ctr += 1
        q = ("Human tenocytes and macrophages were cultured in a collagen "
             "hydrogel tendon-injury model. Which treatment condition was "
             "applied? Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z, s, genes))
        rows.append(row("TB-0018", "tendon_chip_treatment_multiclass",
                        "Tendon-on-Chip Treatment / Multiclass", "Tendon-on-Chip",
                        "multiclass", "accuracy", None, u, LETTERS[idx],
                        clean_meta({"source": "GSE244543", "sample": s,
                                    "label": treat, "species": "Human",
                                    "endothelial_coculture": ec,
                                    "format": "multiclass"})))
    out += rows

    # ---- TB-0019: endothelial co-culture binary ----------------------------
    labels2 = ["Without endothelial co-culture", "With endothelial co-culture"]
    rows, ctr = [], 0
    for s in m.columns:
        ec, treat = parse(s)
        if treat == "?":
            continue
        correct = ("With endothelial co-culture" if ec
                   else "Without endothelial co-culture")
        opts, idx = rotate(labels2, correct, ctr)
        ctr += 1
        q = ("Was this tendon-injury hydrogel construct cultured with or "
             "without an endothelial cell co-culture? Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z, s, genes))
        rows.append(row("TB-0019", "tendon_chip_endothelium_binary",
                        "Endothelial Co-culture / Binary", "Tendon-on-Chip",
                        "binary", "accuracy", None, u, LETTERS[idx],
                        clean_meta({"source": "GSE244543", "sample": s,
                                    "label": correct, "species": "Human",
                                    "treatment": treat,
                                    "format": "binary"})))
    out += rows
    return out


def build_diabetes_binary():
    """TB-0020 · diabetic vs non-diabetic rotator cuff tear (GSE236746).

    Small on purpose: the series has 3+3 libraries. Transcript-level FPKM was
    mapped to gene symbols by src/map_gse236746.py. Reported separately and
    excluded from the headline macro average (6 items -> one item = 16.7%).
    """
    lb, pool = "TB-0020", "rotator_cuff_diabetes_binary"
    name, group = "Diabetes Status / Binary", "Rotator Cuff"
    m = load_matrix(os.path.join(EXTRA, "GSE236746_matrix.parquet"))
    meta = pd.read_parquet(os.path.join(EXTRA, "GSE236746_meta.parquet")).set_index("sample")
    meta = meta.reindex(m.columns)
    z = zscore(m)
    genes = [g for g in PANEL if g in z.index]
    labels = ["Non-diabetic patient", "Diabetic patient"]

    rows, ctr = [], 0
    for s in m.columns:
        g = str(meta.loc[s, "group"])
        correct = "Diabetic patient" if g == "Diabetic" else "Non-diabetic patient"
        opts, idx = rotate(labels, correct, ctr)
        ctr += 1
        q = ("A rotator cuff tendon sample was taken at repair surgery. Did the "
             "patient have diabetes? Answer with one letter.")
        u = P.choice(q, P.opts_line(opts),
                     "Gene expression profile (53 tendon genes, per-gene z-score)",
                     body(z, s, genes))
        rows.append(row(lb, pool, name, group, "binary", "accuracy", None, u,
                        LETTERS[idx],
                        clean_meta({"source": "GSE236746", "sample": s,
                                    "label": correct, "species": "Human",
                                    "format": "binary"})))
    return rows


def build_generation():
    """TB-0016 · generate marker genes for a stated contrast (Jaccard).

    The official GTEx generation task has one prompt per tissue x age group
    (900 prompts).  The equivalent here is one prompt per contrast x direction,
    with the gold list computed from the corresponding dataset.
    """
    lb, pool = "TB-0016", "tendon_marker_gene_generation"
    name, group = "Marker Gene Generation / Generation", "Generation"

    contrasts = [
        # (label, matrix, meta, group column, positive label, negative label, context)
        ("chronic tendinopathy vs healthy tendon",
         os.path.join(EXTRA, "GSE293788_matrix.parquet"),
         os.path.join(EXTRA, "GSE293788_meta.parquet"), "group",
         "Pathological", "Healthy", "bulk RNA-seq"),
        ("degenerative vs traumatic rotator cuff tear",
         os.path.join(EXTRA, "GSE180836_matrix.parquet"),
         os.path.join(EXTRA, "GSE180836_meta.parquet"), "group",
         "Degenerative", "Traumatic", "bulk RNA-seq"),
        ("symptomatic vs asymptomatic tendon",
         os.path.join(EXTRA, "GSE298211_matrix.parquet"),
         os.path.join(EXTRA, "GSE298211_meta.parquet"), "group",
         "symptomatic", "asymptomatic", "bulk RNA-seq"),
        ("fibrotic (post-injury) vs normal tendon",
         os.path.join(EXTRA, "GSE108933_matrix.parquet"),
         os.path.join(EXTRA, "GSE108933_meta.parquet"), "group",
         "Pathological", "Healthy", "bulk RNA-seq"),
        ("neonatal vs adult tendon",
         os.path.join(PROC, "GSE291185_gene_matrix.parquet"),
         os.path.join(PROC, "GSE291185_meta.parquet"), "state",
         "Neonatal", "Mature-healthy", "bulk RNA-seq (mouse)"),
    ]

    rows = []
    for label, mp, metap, col, pos, neg, assay in contrasts:
        m = load_matrix(mp)
        meta = pd.read_parquet(metap)
        if "sample" in meta.columns:
            meta = meta.set_index("sample")
        meta = meta.reindex(m.columns)
        z = zscore(m)
        a = [s for s in z.columns if str(meta.loc[s, col]) == pos]
        b = [s for s in z.columns if str(meta.loc[s, col]) == neg]
        if not a or not b:
            continue
        diff = z[a].mean(axis=1) - z[b].mean(axis=1)
        up = list(diff.sort_values(ascending=False).head(10).index)
        down = list(diff.sort_values().head(10).index)
        for direction, genes, lbl in [
            ("up-regulated", up, f"Upregulated: {label}"),
            ("down-regulated", down, f"Downregulated: {label}"),
        ]:
            q = (f"List the tendon genes that are {direction} in {label}. "
                 f"Answer with a comma-separated list of gene symbols.")
            u = P.generation(
                q, "Context",
                f"Tissue: tendon; comparison: {label}; assay: {assay}; "
                f"report the 10 genes with the largest expression difference.")
            rows.append(row(lb, pool, name, group, "generation", "jaccard", None, u,
                            ", ".join(genes),
                            clean_meta({"source": os.path.basename(mp).split("_")[0],
                                        "label": lbl, "species": "Human",
                                        "format": "generation",
                                        "n_answer_genes": len(genes),
                                        "answer_genes": genes})))
    return rows


# ================================================================== assemble
BUILDERS = [
    build_state_multiclass,
    build_state_pairwise,
    build_rotator_cuff,
    build_tendinopathy_binary,
    build_symptom_binary,
    build_age_regression,
    build_age_ternary,
    build_age_pairwise,
    build_developmental_binary,
    build_loading_multiclass,
    build_scaffold_tasks,
    build_tissue_identity,
    build_chip_tasks,
    build_spatial_compartment,
    build_spatial_enthesis,
    build_spatial_pairwise,
    build_generation,
]


def main():
    rows = []
    for b in BUILDERS:
        r = b()
        print(f"{b.__name__:32s} -> {len(r):4d} rows "
              f"({r[0]['lb_id'] if r else '-'})")
        rows += r
    d = pd.DataFrame(rows)
    cols = ["lb_id", "pool", "display_name", "display_group", "domain", "format",
            "metric", "units", "messages", "task", "metadata"]
    d = d[cols]
    d.to_parquet(os.path.join(OUT, "tendonbench_v3.parquet"), index=False)

    comp = (d.groupby(["lb_id", "pool", "display_name", "display_group", "format",
                       "metric", "units"], dropna=False)
              .size().reset_index(name="n"))
    comp.to_csv(os.path.join(OUT, "composition_v3.csv"), index=False,
                encoding="utf-8-sig")
    print()
    print(comp.to_string(index=False))
    print(f"\nrows={len(d)} tasks={d.lb_id.nunique()} "
          f"groups={d.display_group.nunique()} formats={d.format.nunique()}")
    return d


if __name__ == "__main__":
    main()
