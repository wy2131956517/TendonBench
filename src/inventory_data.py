#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Inventory every dataset on disk and reconcile it against the built benchmark.

Answers three questions:
  1. what is downloaded (file, bytes, accession, species, modality, n samples)?
  2. which downloads are actually used by a released task (via metadata.source)?
  3. how many samples/items sit unused on disk -- i.e. how much free capacity the
     current release leaves on the table.

No network access, no scoring.
"""
import glob
import json
import os
import re

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "raw")
OUT = os.path.join(BASE, "output")
SURVEY = os.path.join(BASE, "survey")

ACC_RE = re.compile(r"(GSE\d{4,7}|PXD\d{6}|E-MTAB-\d+|HRA\d{6}|PRJ[A-Z]{2}\d+)")


def catalog():
    p = os.path.join(SURVEY, "gse_catalog.csv")
    if not os.path.exists(p):
        return pd.DataFrame(columns=["accession", "title", "taxon", "gdstype",
                                     "n_samples", "summary"])
    c = pd.read_csv(p)
    return c.drop_duplicates("accession").set_index("accession")


def used_sources():
    """accessions referenced by any built module's metadata."""
    used = {}
    for fn in glob.glob(os.path.join(OUT, "*.parquet")):
        try:
            d = pd.read_parquet(fn)
        except Exception:
            continue
        if "metadata" not in d:
            continue
        for s in d["metadata"].dropna():
            try:
                m = json.loads(s)
            except Exception:
                continue
            for key in ("source", "sources"):
                v = m.get(key)
                if isinstance(v, str):
                    v = [v]
                for x in (v or []):
                    for a in ACC_RE.findall(str(x)):
                        used.setdefault(a, set()).add(os.path.basename(fn))
    return used


def scan_files():
    rows = []
    patterns = ["raw/*", "raw/geo/*", "raw/pride/*/*", "raw/cellxgene/*",
                "raw/zenodo/*", "raw/zenodo/spatial_data/*"]
    for pat in patterns:
        for p in glob.glob(os.path.join(BASE, pat)):
            if os.path.isdir(p):
                continue
            fn = os.path.basename(p)
            acc = ACC_RE.findall(fn) or ACC_RE.findall(p)
            size = os.path.getsize(p)
            rows.append({"file": os.path.relpath(p, BASE), "accession": acc[0] if acc else "",
                         "bytes": size, "mb": round(size / 1e6, 1)})
    return pd.DataFrame(rows)


def main():
    cat = catalog()
    used = used_sources()
    f = scan_files()
    if f.empty:
        print("no raw files")
        return

    f["used_by"] = f["accession"].map(lambda a: ",".join(sorted(used.get(a, []))) if a else "")
    f["status"] = f.apply(
        lambda r: "used" if r["used_by"] else ("unused" if r["accession"] else "aux"), axis=1)

    g = (f.groupby("accession")
           .agg(files=("file", "size"), mb=("mb", "sum"), status=("status", "first"))
           .reset_index())
    g = g.merge(cat[["title", "taxon", "gdstype", "n_samples"]],
                left_on="accession", right_index=True, how="left")
    g["title"] = g["title"].fillna("").str.slice(0, 90)
    g = g.sort_values(["status", "mb"], ascending=[True, False])

    os.makedirs(SURVEY, exist_ok=True)
    g.to_csv(os.path.join(SURVEY, "data_inventory.csv"), index=False, encoding="utf-8-sig")
    f.to_csv(os.path.join(SURVEY, "data_files.csv"), index=False, encoding="utf-8-sig")

    print(g.to_string(index=False))
    print()
    for st in ("used", "unused", "aux"):
        sub = g[g.status == st]
        ns = pd.to_numeric(sub["n_samples"], errors="coerce").fillna(0).sum()
        print(f"{st:7s}: {len(sub):2d} accessions, {sub['mb'].sum()/1000:8.1f} GB, "
              f"declared samples={int(ns)}")
    print("\n-> survey/data_inventory.csv")


if __name__ == "__main__":
    main()
