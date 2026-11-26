#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Module M4: Zenodo Visium, foetal human tendon (donor DEV16126, 20 pcw).

This is a COMPARTMENT module, not a four-state module: public human tendon spatial
data is single-state (foetal). Spots are 55 um multi-cell, so the target of
prediction is the anatomical compartment, not the cell type.

Tasks
  TB-0014  compartment multiclass  (5-way: tendon / enthesis-fibrocartilage / muscle /
                                    loose connective / immune-vascular)
  TB-0015  compartment binary       (enthesis-fibrocartilage vs rest), balanced
  TB-0016  section composition      (which section carries the enthesis end)
"""
import json
import os
import random

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "processed")
OUT = os.path.join(BASE, "output")

SYSTEM = ("You are a biomedical AI specialized in tendon biology and spatial "
          "transcriptomics, trained on genomic, transcriptomic, and clinical data.")

DISPLAY_GROUP = "Zenodo Visium Tendon (foetal)"

# Features shown to the model = the SAME 53-gene canonical panel used by every other
# module. Labels come from a DIFFERENT, broader marker set (see process_visium.py), so the
# task is not "read the marker that produced the label".
from process_visium import PANEL as _PANEL  # noqa: E402

SHOW = list(_PANEL)

LABEL = {
    "tendon": "tendon proper (dense regular connective tissue)",
    "enthesis_cartilage": "enthesis / fibrocartilage",
    "muscle": "skeletal muscle",
    "loose_connective": "loose connective tissue / paratenon",
    "immune_vascular": "immune / vascular-rich stroma",
}
# only these four are used for questions; immune/vascular spots are left out because the
# call is noisy and it is not a compartment of the tendon unit proper
ORDER = ["tendon", "enthesis_cartilage", "muscle", "loose_connective"]

IDS = {
    "multiclass": "TB-0014",
    "enthesis_binary": "TB-0015",
    "tendon_vs_lct": "TB-0016",
}

rng = random.Random(42)


def row(lb_id, pool, name, fmt, user, ans, meta):
    return {
        "lb_id": lb_id, "pool": pool, "display_name": name,
        "display_group": DISPLAY_GROUP,
        "domain": "spatial transcriptomics", "format": fmt,
        "metric": "accuracy", "units": "",
        "messages": np.array([
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
            {"role": "assistant", "content": ans}], dtype=object),
        "task": lb_id, "metadata": json.dumps(meta, ensure_ascii=False),
    }


def profile_lines(spot, genes_present):
    parts = [f"{g}: {spot[g]:+.2f}" for g in SHOW if g in genes_present]
    return ", ".join(parts)


def main():
    path = os.path.join(PROC, "visium_spot_panel.parquet")
    if not os.path.exists(path):
        raise SystemExit(f"missing {path}; run src/process_visium.py first")

    spots = pd.read_parquet(path)
    spots = spots[spots["compartment"].isin(ORDER)].copy()
    if spots.empty:
        raise SystemExit("no confidently-labelled spots")

    # per-spot marker z-scores are recomputed in process_visium for the panel only;
    # here we print a fixed marker set from the same normalized matrix, so require it.
    genes_present = set(spots.columns) & set(SHOW)
    have_profile = len(genes_present) >= 10

    rows = []

    # ---------- TB-0014 compartment multiclass -------------------------------
    present = [c for c in ORDER if (spots["compartment"] == c).sum() >= 30]
    if len(present) >= 3:
        cap = 12
        pick = []
        for c in present:
            sub = spots[spots["compartment"] == c]
            pick.append(sub.sample(n=min(cap, len(sub)), random_state=42))
        mc = pd.concat(pick, ignore_index=True).sample(frac=1, random_state=42)
        for k, (_, spot) in enumerate(mc.iterrows(), 1):
            opts = present[:]
            rng.shuffle(opts)
            # put the correct option on a rotating position so A/B/C/D stay balanced
            correct_pos = (k - 1) % len(opts)
            ci = opts.index(spot["compartment"])
            opts[correct_pos], opts[ci] = opts[ci], opts[correct_pos]
            letters = [chr(65 + j) for j in range(len(opts))]
            ans_letter = letters[correct_pos]
            body = "\n".join(f"{letters[j]}. {LABEL[o]}" for j, o in enumerate(opts))
            prof = (f"\nExpression (per-spot z-score of log-normalized counts):\n"
                    f"{profile_lines(spot, genes_present)}\n" if have_profile else "\n")
            user = (f"Tissue: human foetal Achilles / quadriceps tendon, 20 post-conception weeks.\n"
                    f"Modality: 10x Visium, one 55 um spot, section {spot['section']}.\n"
                    f"{prof}\n"
                    f"Which anatomical compartment does this spot most likely belong to?\n"
                    f"{body}\nAnswer with the letter only.")
            rows.append(row(IDS["multiclass"], "spatial_compartment",
                            "Visium / Compartment (4-way)",
                            "multiclass", user, ans_letter,
                            {"section": spot["section"], "barcode": str(spot["barcode"]),
                             "label": spot["compartment"], "donor": spot["donor"],
                             "state": spot["state"], "modality": spot["modality"],
                             "source": "Zenodo 10.5281/zenodo.18403632", "species": "Human",
                             "n_options": len(opts), "profile_available": bool(have_profile)}))

    # ---------- TB-0015 enthesis binary, balanced ----------------------------
    pos = spots[spots["compartment"] == "enthesis_cartilage"]
    neg = spots[spots["compartment"] != "enthesis_cartilage"]
    if len(pos) >= 20 and len(neg) >= 20:
        n = min(25, len(pos), len(neg))
        sel = pd.concat([pos.sample(n=n, random_state=7), neg.sample(n=n, random_state=7)])
        sel = sel.sample(frac=1, random_state=7)
        for k, (_, spot) in enumerate(sel.iterrows(), 1):
            is_pos = spot["compartment"] == "enthesis_cartilage"
            prof = (f"\nExpression (per-spot z-score of log-normalized counts):\n"
                    f"{profile_lines(spot, genes_present)}\n" if have_profile else "\n")
            user = (f"Tissue: human foetal Achilles / quadriceps tendon, 20 post-conception weeks.\n"
                    f"Modality: 10x Visium, one 55 um spot, section {spot['section']}.\n"
                    f"{prof}\n"
                    f"Is this spot part of the enthesis / fibrocartilage compartment "
                    f"(the tendon-to-bone insertion, where ACAN/COL2A1/COMP dominate)?\n"
                    f"A. yes\nB. no\nAnswer with the letter only.")
            rows.append(row(IDS["enthesis_binary"], "spatial_enthesis",
                            "Visium / Enthesis vs rest",
                            "binary", user, "A" if is_pos else "B",
                            {"section": spot["section"], "barcode": str(spot["barcode"]),
                             "label": spot["compartment"], "donor": spot["donor"],
                             "state": spot["state"], "modality": spot["modality"],
                             "source": "Zenodo 10.5281/zenodo.18403632", "species": "Human"}))

    # ---------- TB-0016 tendon proper vs loose connective (same section) -----
    # both compartments are collagen-rich; separating them needs tenocyte identity genes
    # rather than "high collagen", so this is the harder discrimination of the module
    ten = spots[spots["compartment"] == "tendon"]
    lct = spots[spots["compartment"] == "loose_connective"]
    pairs = 0
    if len(ten) >= 15 and len(lct) >= 15:
        for k in range(1, 31):
            t = ten.sample(n=1, random_state=100 + k).iloc[0]
            same = lct[lct["section"] == t["section"]]
            if same.empty:
                continue
            l = same.sample(n=1, random_state=200 + k).iloc[0]
            first_is_tendon = (k % 2 == 1)
            a, b = (t, l) if first_is_tendon else (l, t)
            user = (f"Tissue: human foetal Achilles / quadriceps tendon, 20 post-conception weeks.\n"
                    f"Modality: 10x Visium, section {t['section']}. Two 55 um spots from this section:\n\n"
                    f"Spot A: {profile_lines(a, genes_present)}\n\n"
                    f"Spot B: {profile_lines(b, genes_present)}\n\n"
                    f"Which spot comes from the tendon proper (dense regular connective tissue with "
                    f"aligned tenocytes) rather than the loose connective tissue / paratenon?\n"
                    f"A. Spot A\nB. Spot B\nAnswer with the letter only.")
            rows.append(row(IDS["tendon_vs_lct"], "spatial_tendon_vs_paratenon",
                            "Visium / Tendon vs Paratenon", "pairwise",
                            user, "A" if first_is_tendon else "B",
                            {"section": t["section"],
                             "barcode_tendon": str(t["barcode"]), "barcode_lct": str(l["barcode"]),
                             "donor": t["donor"], "state": t["state"], "modality": t["modality"],
                             "source": "Zenodo 10.5281/zenodo.18403632", "species": "Human"}))
            pairs += 1

    if not rows:
        raise SystemExit("no questions built")

    df = pd.DataFrame(rows)
    os.makedirs(OUT, exist_ok=True)
    df.to_parquet(os.path.join(OUT, "module_m4_visium.parquet"), index=False)

    comp_tbl = (df.groupby(["lb_id", "pool", "format"]).size()
                  .reset_index(name="N"))
    comp_tbl.to_csv(os.path.join(OUT, "composition_m4_visium.csv"), index=False)
    print(comp_tbl.to_string(index=False))
    print(f"\nM4 questions: {len(df)}")


if __name__ == "__main__":
    main()
