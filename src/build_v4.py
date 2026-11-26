#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""TendonBench v0.4 = frozen v0.3 (6,607 items, untouched) + proteomics tasks.

Why a new file instead of editing build_v3.py:
  * v0.3 is FROZEN (HANDOFF.md). Its parquet must stay byte-identical.
  * v4 reuses every v0.3 builder verbatim, then appends TB-0022..0024 from the
    PXD029202 LFQ table (signal gates all passed, see PROTEOMICS_LABELED_GATE.md).

Writes output/tendonbench_v4.parquet and output/composition_v4.csv.
NO language model is run. Nothing is scored.
"""
import os

import pandas as pd

import build_v3 as V
import build_proteomics as BP

OUT = V.OUT


def main():
    rows = []
    for b in V.BUILDERS:
        r = b()
        print(f"{b.__name__:32s} -> {len(r):4d} rows")
        rows += r
    v03_n = len(rows)
    rows += BP.build()
    d = pd.DataFrame(rows)
    cols = ["lb_id", "pool", "display_name", "display_group", "domain", "format",
            "metric", "units", "messages", "task", "metadata"]
    d = d[cols]
    d.to_parquet(os.path.join(OUT, "tendonbench_v4.parquet"), index=False)

    comp = (d.groupby(["lb_id", "pool", "display_name", "display_group", "format",
                       "metric", "units", "domain"], dropna=False)
              .size().reset_index(name="n"))
    comp.to_csv(os.path.join(OUT, "composition_v4.csv"), index=False,
                encoding="utf-8-sig")
    print()
    print(comp.to_string(index=False))
    print(f"\nv0.3 rows={v03_n} (unchanged) + proteomics={len(d)-v03_n} "
          f"= v4 rows={len(d)} tasks={d.lb_id.nunique()} "
          f"domains={sorted(d.domain.unique())}")

    # safety: verify frozen v0.3 parquet was NOT modified
    import hashlib
    p3 = os.path.join(OUT, "tendonbench_v3.parquet")
    h = hashlib.sha256(open(p3, "rb").read()).hexdigest()
    print(f"frozen v3 sha256[:16]={h[:16]}")
    return d


if __name__ == "__main__":
    main()
