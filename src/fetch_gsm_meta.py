#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Fetch GSM-level sample metadata (title + characteristics) for GSE accessions.
Saves survey/gsm_meta/{GSE}.json  {gsm: {title, characteristics, source, description}}
"""
import json
import os
import re
import sys
import time

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "survey", "gsm_meta")
os.makedirs(OUT, exist_ok=True)

s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0 TendonBench/1.0"})


def fetch(acc):
    dest = os.path.join(OUT, f"{acc}.json")
    if os.path.exists(dest):
        print(f"[skip] {acc}")
        return
    for attempt in range(4):
        try:
            r = s.get("https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi",
                      params={"acc": acc, "targ": "gsm", "form": "text", "view": "brief"},
                      timeout=120)
            if r.status_code != 200 or "!Series" not in r.text and "!Sample" not in r.text:
                time.sleep(5)
                continue
            break
        except Exception as e:
            print(f"  retry {acc}: {type(e).__name__}")
            time.sleep(8)
    else:
        print(f"[FAIL] {acc}")
        return
    txt = r.text
    # parse blocks
    blocks = re.split(r"(?=^!Sample_geo_accession)", txt, flags=re.M)
    meta = {}
    for b in blocks:
        m = re.search(r"!Sample_geo_accession\s*=\s*(GSM\d+)", b)
        if not m:
            continue
        gsm = m.group(1)
        def grab(field):
            mm = re.findall(rf"!Sample_{field}\s*=\s*(.+)", b)
            return [x.strip() for x in mm]
        meta[gsm] = {
            "title": (grab("title") or [""])[0],
            "characteristics": grab("characteristics"),
            "source": (grab("source_name_ch1") or [""])[0],
            "description": " | ".join(grab("description"))[:400],
        }
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print(f"[ok] {acc}: {len(meta)} samples")
    time.sleep(1)


if __name__ == "__main__":
    accs = sys.argv[1:] or [
        # vm-era datasets needing state labels
        "GSE236746", "GSE298211", "GSE244543", "GSE246391", "GSE293788",
        "GSE347153", "GSE293949", "GSE108933", "GSE106292", "GSE289694",
        "GSE291860", "GSE273566",
        # new downloads
        "GSE291185", "GSE173770", "GSE285276", "GSE213803", "GSE209948",
        "GSE150482", "GSE286346", "GSE139558", "GSE315470", "GSE317327",
        "GSE180836",
    ]
    for a in accs:
        fetch(a)
    print("DONE")
