"""
M4: Zenodo Visium (foetal human Achilles / quadriceps tendon) -> spot-level panel table
Source: 10.5281/zenodo.18403632  spatial_data.zip (594.7 MB, 3 sections, donor DEV16126)

Output
  processed/visium_spot_panel.parquet   spot-level: per-spot panel score + compartment call
  processed/visium_section_summary.csv  section-level composition
  survey/visium_qc.json                 diagnostics

Design notes
  - Visium spot = 55um, multi-cell. So this module is COMPARTMENT-level, not cell-type level.
  - Panels are scored as mean z-score over a fixed gene list, per section (z within section),
    to remove section-to-section staining/sequencing depth differences.
  - Compartment call = argmax of panel z, with a minimum margin; ambiguous spots -> "mixed".
"""
import argparse
import glob
import json
import os
import zipfile

import numpy as np
import pandas as pd

ZENODO_ZIP = "raw/zenodo/spatial_data.zip"
EXTRACT_DIR = "raw/zenodo/spatial_data"
DONOR = "DEV16126"
STATE = "Neonatal"          # 20 post-conception weeks
MODALITY = "Visium"

# canonical 53-gene tendon panel (same list used by build_modules.py)
PANEL = [
    "ACAN", "ASPN", "BGN", "BMP4", "COL11A1", "COL11A2", "COL12A1", "COL14A1",
    "COL1A1", "COL1A2", "COL2A1", "COL3A1", "COL5A1", "COL5A2", "COL6A1", "COL6A2",
    "COL6A3", "COMP", "DCN", "EGR1", "ELN", "FBN1", "FBN2", "FMOD", "FN1", "FOS",
    "FOSB", "H19", "HIF1A", "JUN", "JUNB", "LOX", "LUM", "MKI67", "MKX", "MMP2",
    "MMP3", "MMP9", "MMP13", "MMP14", "POSTN", "SCX", "SOX9", "SPARC", "TGFB1",
    "TGFB2", "TGFB3", "THBS1", "THBS2", "THBS4", "TIMP1", "TNMD", "VIM",
]

# compartment marker sets (small, unambiguous, tendon-specific where possible)
# compartment marker sets — deliberately SPECIFIC, not pan-collagen.
# COL1A1/COL1A2/DCN/LUM are shared by tendon AND loose connective, so including them
# makes "loose connective" win every collagen-rich spot (verified: tendon call dropped
# to 2-9% with a 44% "mixed" rate). These sets separate cleanly (TNMD/MKX/SCX/THBS4
# peak only in tendon proper; MYH/ACTA1 only in muscle; ACAN/COL2A1/COMP only at enthesis).
COMPARTMENTS = {
    "tendon": ["TNMD", "MKX", "SCX", "THBS4"],
    "enthesis_cartilage": ["ACAN", "COL2A1", "COMP", "CHAD", "HAPLN1", "COL11A1", "COL11A2", "IBSP"],
    "muscle": ["MYH1", "MYH2", "MYH3", "MYH7", "ACTA1", "DES", "CKM", "MYL1", "TNNT3", "MYOD1", "MYOG"],
    "loose_connective": ["COL3A1", "COL6A1", "COL6A2", "COL5A1", "COL14A1", "COL12A1", "ELN", "FBN1"],
    "immune_vascular": ["PTPRC", "CD68", "CSF1R", "LYZ", "CD14", "PECAM1", "VWF", "PLVAP"],
}


def find_sections(root):
    """A section dir = contains a 10x matrix (h5 or mtx dir) plus a spatial/ folder."""
    hits = []
    for h5 in glob.glob(os.path.join(root, "**", "*filtered_feature_bc_matrix*.h5"), recursive=True):
        hits.append((os.path.dirname(h5), h5, "h5"))
    for mtx in glob.glob(os.path.join(root, "**", "*filtered_feature_bc_matrix*"), recursive=True):
        if os.path.isdir(mtx) and os.path.exists(os.path.join(mtx, "matrix.mtx.gz")):
            if not any(os.path.dirname(os.path.abspath(mtx)) == os.path.dirname(os.path.abspath(h[1])) for h in hits):
                hits.append((os.path.dirname(mtx), mtx, "mtx"))
    return sorted(hits)


def read_10x_h5(path):
    """Read 10x filtered_feature_bc_matrix.h5 -> (genes, barcodes, dense CSC->CSR matrix)."""
    import h5py
    from scipy import sparse

    with h5py.File(path, "r") as f:
        grp = f["matrix"] if "matrix" in f else f
        shape = tuple(grp["shape"][()])
        data = grp["data"][()]
        indices = grp["indices"][()]
        indptr = grp["indptr"][()]
        feats = grp["features"]
        names = feats["name"][()] if "name" in feats else feats["id"][()]
        names = np.array([n.decode() if isinstance(n, bytes) else str(n) for n in names])
        bcs = grp["barcodes"][()]
        bcs = np.array([b.decode() if isinstance(b, bytes) else str(b) for b in bcs])
    # 10x stores genes x cells in CSC order -> build as CSC then transpose
    mat = sparse.csc_matrix((data, indices, indptr), shape=shape)
    return names, bcs, mat.T.tocsr()


def read_10x_mtx(path):
    import scanpy as sc

    ad = sc.read_10x_mtx(path, var_names="gene_symbols", cache=False)
    return np.array(ad.var_names), np.array(ad.obs_names), ad.X


def read_positions(sec_dir):
    """tissue_positions.csv (newer) or tissue_positions_list.csv (older)."""
    cands = glob.glob(os.path.join(sec_dir, "**", "tissue_positions*.csv"), recursive=True)
    if not cands:
        return None
    p = cands[0]
    head = pd.read_csv(p, nrows=0)
    if head.columns[0].startswith("barcode"):
        df = pd.read_csv(p)
    else:
        df = pd.read_csv(
            p, header=None,
            names=["barcode", "in_tissue", "array_row", "array_col", "px_row", "px_col"],
        )
    return df


def score_panels(expr_norm, genes):
    """expr_norm: spots x genes dense log-normalized. Returns DataFrame of panel z-scores."""
    idx = {g: i for i, g in enumerate(genes)}
    out = {}
    for name, glist in [("panel53", PANEL)] + list(COMPARTMENTS.items()):
        present = [g for g in glist if g in idx]
        if len(present) < 3:
            out[name] = np.zeros(expr_norm.shape[0])
            out[name + "_n_genes"] = len(present)
            continue
        sub = expr_norm[:, [idx[g] for g in present]]
        s = sub.mean(axis=1)
        sd = s.std()
        out[name] = (s - s.mean()) / sd if sd > 0 else np.zeros_like(s)
        out[name + "_n_genes"] = len(present)
    return pd.DataFrame(out)


def call_compartment(zdf, margin=0.25):
    keys = [k for k in COMPARTMENTS if k in zdf.columns]
    mat = zdf[keys].to_numpy()
    order = mat.argmax(axis=1)
    top = mat.max(axis=1)
    srt = np.sort(mat, axis=1)
    second = srt[:, -2] if mat.shape[1] > 1 else np.zeros_like(top)
    labels = np.array(keys, dtype=object)[order]
    labels = np.where((top - second) >= margin, labels, "mixed")
    return labels


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", default=ZENODO_ZIP)
    ap.add_argument("--extract", default=EXTRACT_DIR)
    ap.add_argument("--min-genes", type=int, default=200)
    args = ap.parse_args()

    if not os.path.exists(args.zip):
        raise SystemExit(f"missing {args.zip}")
    with zipfile.ZipFile(args.zip) as z:
        bad = z.testzip()
        if bad:
            raise SystemExit(f"corrupt zip member: {bad}")
        if not os.path.isdir(args.extract) or not glob.glob(os.path.join(args.extract, "**", "*feature_bc_matrix*"), recursive=True):
            print("extracting...", flush=True)
            z.extractall(args.extract)

    sections = find_sections(args.extract)
    print(f"sections found: {len(sections)}", flush=True)
    if not sections:
        raise SystemExit("no 10x matrix found after extraction")

    all_spots = []
    diag = {"donor": DONOR, "state": STATE, "modality": MODALITY, "sections": []}

    for sec_dir, mat_path, kind in sections:
        sec = os.path.basename(sec_dir.rstrip("/\\"))
        print(f"--- {sec} ({kind})", flush=True)
        genes, bcs, X = read_10x_h5(mat_path) if kind == "h5" else read_10x_mtx(mat_path)

        # keep in-tissue spots only
        pos = read_positions(sec_dir)
        keep = np.ones(len(bcs), dtype=bool)
        if pos is not None:
            pos = pos.set_index("barcode")
            keep = pos.reindex(bcs)["in_tissue"].fillna(0).to_numpy().astype(int) == 1
        X, bcs, genes_sub = X[keep], bcs[keep], genes
        genes = genes_sub

        # QC: gene count per spot
        ng = np.asarray((X > 0).sum(axis=1)).ravel()
        ok = ng >= args.min_genes
        X, bcs, ng = X[ok], bcs[ok], ng[ok]
        if X.shape[0] == 0:
            print("   no spots passed QC", flush=True)
            continue

        # normalize: CP10k + log1p (dense; sections are ~4k spots)
        Xd = np.asarray(X.todense(), dtype=np.float32)
        lib = Xd.sum(axis=1, keepdims=True)
        lib[lib == 0] = 1
        Xn = np.log1p(Xd / lib * 1e4)

        z = score_panels(Xn, genes)
        z["compartment"] = call_compartment(z)
        panel_present = [g for g in PANEL if g in set(genes)]

        spot = pd.DataFrame({
            "section": sec,
            "barcode": bcs,
            "n_genes": ng,
            "n_counts": Xd.sum(axis=1).astype(int),
            "panel53_z": z["panel53"].to_numpy(),
            "compartment": z["compartment"].to_numpy(),
            "donor": DONOR,
            "state": STATE,
            "modality": MODALITY,
        })

        # per-gene z (panel + compartment markers) so the question builder can print profiles
        gidx = {g: i for i, g in enumerate(genes)}
        keep_genes = [g for g in sorted(set(PANEL) | {x for v in COMPARTMENTS.values() for x in v})
                      if g in gidx]
        for g in keep_genes:
            col = Xn[:, gidx[g]]
            sd = col.std()
            spot[g] = (col - col.mean()) / sd if sd > 0 else 0.0
        if pos is not None:
            pis = pos.reindex(bcs)
            for c in ("array_row", "array_col", "px_row", "px_col"):
                spot[c] = pis[c].to_numpy()
        all_spots.append(spot)

        comp_counts = pd.Series(z["compartment"]).value_counts().to_dict()
        print(f"   spots={len(spot)}  genes={len(genes)}  panel hit={len(panel_present)}/53  {comp_counts}", flush=True)
        diag["sections"].append({
            "section": sec,
            "spots": int(len(spot)),
            "genes_total": int(len(genes)),
            "panel_genes_found": panel_present,
            "panel_hit": len(panel_present),
            "compartments": {k: int(v) for k, v in comp_counts.items()},
            "median_genes_per_spot": float(np.median(ng)),
        })

    if not all_spots:
        raise SystemExit("no usable spots")

    spots = pd.concat(all_spots, ignore_index=True)
    os.makedirs("processed", exist_ok=True)
    spots.to_parquet("processed/visium_spot_panel.parquet", index=False)

    summary = (spots.groupby(["section", "compartment"])
                     .agg(n_spots=("barcode", "size"),
                          median_panel_z=("panel53_z", "median"),
                          median_genes=("n_genes", "median"))
                     .reset_index())
    summary["frac"] = summary.groupby("section")["n_spots"].transform(lambda s: s / s.sum())
    summary.to_csv("processed/visium_section_summary.csv", index=False)

    os.makedirs("survey", exist_ok=True)
    json.dump(diag, open("survey/visium_qc.json", "w"), indent=1)

    print("\n=== composition ===")
    print(summary.to_string(index=False))
    print(f"\nsaved {len(spots)} spots -> processed/visium_spot_panel.parquet")


if __name__ == "__main__":
    main()
