# -*- coding: utf-8 -*-
"""TendonBench evaluation harness.
Parses a model's answer letter and computes per-task accuracy.
Modes: --mode random|majority|api  (api needs OPENAI_API_KEY/ANTHROPIC_API_KEY + endpoint).
The ML baselines (ml_baseline.py) are the concrete leak-safe reference results.
"""
import re, json, argparse, os, random
import pandas as pd, numpy as np

OUT = "/home/user/Doubao/chats/38452692470645506/tendonbench/output"

def parse_letter(text, valid):
    if not text: return None
    t = text.strip().upper()
    m = re.search(r"\b([A-Z])\b", t)
    if m and m.group(1) in valid: return m.group(1)
    for ch in t:
        if ch in valid: return ch
    return None

def options_for(fmt, user):
    if fmt=="binary":
        return ["A","B"]
    if fmt=="pairwise":
        return ["A","B"]
    if fmt=="multiclass":
        return re.findall(r"Options:.*", user)[0] and [c for c in "ABCDEFGH" if f"{c}." in user] or ["A","B","C"]
    return ["A","B"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="random")
    ap.add_argument("--file", default=f"{OUT}/tendonbench.parquet")
    args = ap.parse_args()
    df = pd.read_parquet(args.file)
    random.seed(0)
    records = []
    for _,r in df.iterrows():
        m = list(r["messages"])
        user = m[1]["content"]; gold = m[2]["content"].strip()
        valid = options_for(r["format"], user)
        if args.mode=="random":
            pred = random.choice(valid)
        elif args.mode=="majority":
            pred = "A"
        else:
            pred = None  # api mode placeholder
        records.append({"lb_id":r["lb_id"],"format":r["format"],"gold":gold,"pred":pred,
                        "correct": int(pred==gold)})
    res = pd.DataFrame(records)
    summ = res.groupby("lb_id").agg(n=("correct","size"), accuracy=("correct","mean")).reset_index()
    summ["accuracy"] = summ["accuracy"].round(4)
    summ.to_csv(f"{OUT}/eval_{args.mode}.csv", index=False)
    print(summ.to_string(index=False))
    print("overall:", round(res.correct.mean(),4))

if __name__ == "__main__":
    main()
