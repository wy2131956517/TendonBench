#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Assemble all built modules into one benchmark volume + composition table.

Inputs (output/):
  tendonbench_modules.parquet            GEO bulk extension module (TB-0004..0007)
  tendonbench_module_geo_scrna.parquet   CELLxGENE snRNA module (TB-0008..0013)
  tendonbench_state.parquet              core four-state volume (TB-0001..0003) [optional]

Outputs:
  tendonbench_multimodule.parquet        所有模块合并
  tendonbench_multimodule_mini.parquet   每任务 8 题
  composition_multimodule.csv            Table 1 用
"""
import os

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "output")


def main():
    parts = []
    plan = [
        ("tendonbench_state.parquet", "core"),
        ("tendonbench_modules.parquet", "geo_bulk"),
        ("tendonbench_module_geo_scrna.parquet", "geo_scrna"),
        ("module_m4_visium.parquet", "zenodo_visium"),
        ("module_m5_scaffold.parquet", "geo_scaffold"),
    ]
    for fn, tag in plan:
        p = os.path.join(OUT, fn)
        if not os.path.exists(p):
            print(f"[skip] {fn}")
            continue
        df = pd.read_parquet(p)
        parts.append(df)
        print(f"[ok] {fn}: {len(df)} rows, {df.lb_id.nunique()} tasks")

    if not parts:
        print("nothing to assemble")
        return
    all_df = pd.concat(parts, ignore_index=True)

    # --- schema normalisation to the released LongevityBench parquet -----------
    # In the official file `lb_id` is the stable task number (LB-0307) while
    # `pool` / `task` hold the same source-task slug (nhanes_age_pairwise).
    # Harnesses group by `task`, so it must not carry the LB/TB identifier.
    all_df["task"] = all_df["pool"]
    COLS = ["lb_id", "pool", "display_name", "display_group", "domain", "format",
            "metric", "units", "messages", "task", "metadata"]
    all_df = all_df[COLS]

    # stable order: by task id then pool
    all_df["_n"] = all_df["lb_id"].str.extract(r"TB-(\d+)").astype(int)
    all_df = all_df.sort_values(["_n", "pool"]).drop(columns="_n").reset_index(drop=True)

    all_df.to_parquet(os.path.join(OUT, "tendonbench_multimodule.parquet"), index=False)
    mini = all_df.groupby("lb_id", group_keys=False).head(8).reset_index(drop=True)
    mini.to_parquet(os.path.join(OUT, "tendonbench_multimodule_mini.parquet"), index=False)

    comp = (all_df.groupby(["display_group", "lb_id", "pool", "format"])
            .size().reset_index(name="N"))
    csv_path = os.path.join(OUT, "composition_multimodule.csv")
    try:
        comp.to_csv(csv_path, index=False, encoding="utf-8-sig")
    except PermissionError:
        # the file is often held open by a preview pane; the parquet is the
        # authoritative artefact, so fall back instead of failing the build
        alt = os.path.join(OUT, "composition_multimodule_new.csv")
        comp.to_csv(alt, index=False, encoding="utf-8-sig")
        print(f"[warn] {csv_path} is locked; wrote {alt} instead")
    print()
    print(comp.to_string(index=False))
    print()
    print("TOTAL", len(all_df), "| mini", len(mini), "| tasks", all_df.lb_id.nunique(),
          "| modules", all_df.display_group.nunique())
    print("\nper-module rows:", all_df.display_group.value_counts().to_dict())
    print("format mix:", all_df.format.value_counts().to_dict())


if __name__ == "__main__":
    main()
