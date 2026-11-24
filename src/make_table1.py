#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build Table 1: per-task composition plus prompt token statistics.

Mirrors the per-task panels of the official LongevityBench README, which report
`mean / median / p90 / max / total` tokens computed with cl100k_base. Here the
same five statistics are computed over the prompt (system + user turns), because
that is what a model is billed for and what the official panels describe.

Writes output/Table1_v3.md and output/table1_v3.csv.
"""
import json
import os

import pandas as pd
import tiktoken

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "output")


def main():
    enc = tiktoken.get_encoding("cl100k_base")
    d = pd.read_parquet(os.path.join(OUT, "tendonbench_v3.parquet"))
    d["n_tok"] = [
        len(enc.encode(m[0]["content"] + "\n" + m[1]["content"]))
        for m in d.messages
    ]
    d["n_user"] = [len(enc.encode(m[1]["content"])) for m in d.messages]

    rows = []
    for (lb, name, grp, fmt, metric, units), g in d.groupby(
            ["lb_id", "display_name", "display_group", "format", "metric", "units"],
            dropna=False):
        t = g["n_tok"]
        meta0 = json.loads(g.metadata.iloc[0])
        rows.append({
            "lb_id": lb, "display_name": name, "group": grp, "format": fmt,
            "metric": metric, "units": units if isinstance(units, str) else "",
            "N": len(g),
            "tokens_mean": round(t.mean()),
            "tokens_median": round(t.median()),
            "tokens_p90": round(t.quantile(0.9)),
            "tokens_max": int(t.max()),
            "tokens_total": int(t.sum()),
            "source": meta0.get("source", ""),
        })
    tab = pd.DataFrame(rows).sort_values("lb_id")
    tab.to_csv(os.path.join(OUT, "table1_v3.csv"), index=False, encoding="utf-8-sig")

    L = []
    L.append("# Table 1 — TendonBench v0.3 composition and prompt length\n")
    L.append("Token counts use the `cl100k_base` tokenizer over the prompt "
             "(system + user turns), matching the statistic reported in the "
             "LongevityBench release.\n")
    L.append("| ID | Task | Group | Format | Metric | Units | N | "
             "Tokens mean / median / p90 / max / total | Source |")
    L.append("|---|---|---|---|---|---|---:|---|---|")
    for _, r in tab.iterrows():
        L.append(f"| {r.lb_id} | {r.display_name} | {r.group} | {r.format} | "
                 f"{r.metric} | {r.units or '—'} | {r.N:,} | "
                 f"{r.tokens_mean:,} / {r.tokens_median:,} / {r.tokens_p90:,} / "
                 f"{r.tokens_max:,} / {r.tokens_total:,} | {r.source} |")
    L.append(f"| **total** | **{tab.N.sum():,} rows, {len(tab)} tasks** | | | | | "
             f"**{tab.N.sum():,}** | "
             f"**{round(tab.tokens_mean.mean()):,} / — / — / — / "
             f"{tab.tokens_total.sum():,}** | |")

    by_fmt = d.groupby("format").size().sort_values(ascending=False)
    L.append("\n## Format coverage\n")
    for k, v in by_fmt.items():
        L.append(f"- `{k}`: {v:,} rows ({v / len(d):.1%})")

    L.append("\n## Notes\n")
    L.append("- `units` is empty for tasks where the answer is a category.\n"
             "- Prompt tokens are dominated by the 48–53 gene expression "
             "paragraph, which is why every task sits in a narrow band.\n"
             "- The largest task (TB-0013, 2,322 rows) is a spatial task; see "
             "`survey/EVAL_PROTOCOL.md` for why the headline score is a macro "
             "average over tasks rather than a row-weighted accuracy.\n")

    with open(os.path.join(OUT, "Table1_v3.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(tab.to_string(index=False))
    print(f"\nrows={len(d)} total_tokens={int(d.n_tok.sum()):,} "
          f"mean={round(d.n_tok.mean()):,}")


if __name__ == "__main__":
    main()
