# -*- coding: utf-8 -*-
"""Assemble all task parquets into official-format TendonBench + mini subset; validate schema."""
import glob, json
import pandas as pd, numpy as np

OUT = "/home/user/Doubao/chats/38452692470645506/tendonbench/output"
COLS = ["lb_id","pool","display_name","display_group","domain","format","metric","units","messages","task","metadata"]

def main():
    files = sorted(glob.glob(f"{OUT}/bulk_*.parquet") + glob.glob(f"{OUT}/functional_*.parquet") + glob.glob(f"{OUT}/geneset_*.parquet"))
    dfs = []
    for f in files:
        d = pd.read_parquet(f)
        dfs.append(d)
        print("loaded", f.split("/")[-1], len(d))
    df = pd.concat(dfs, ignore_index=True)
    # ensure column order
    df = df[COLS]
    # validate
    assert list(df.columns)==COLS, "schema mismatch"
    bad = 0
    for _,r in df.iterrows():
        m = list(r["messages"])
        if [x["role"] for x in m]!=["system","user","assistant"]:
            bad += 1
    print("rows:", len(df), "| tasks:", df.lb_id.nunique(), "| bad messages:", bad)
    assert bad==0
    # write full benchmark
    df.to_parquet(f"{OUT}/tendonbench.parquet", index=False)
    # mini: up to 8 per task
    mini = df.groupby("lb_id", group_keys=False).head(8).reset_index(drop=True)
    mini.to_parquet(f"{OUT}/tendonbench_mini.parquet", index=False)
    # composition summary
    comp = df.groupby(["lb_id","display_name","domain","format","metric"]).size().reset_index(name="N prompts")
    comp.to_csv(f"{OUT}/composition_built.csv", index=False)
    print(comp.to_string(index=False))
    print("TOTAL built:", len(df), "| mini:", len(mini))
    # token stats
    import statistics
    tok = [len(str(list(r["messages"])[1]["content"]))//4 for _,r in df.iterrows()]
    print("median user tokens approx:", int(statistics.median(tok)))

if __name__ == "__main__":
    main()
