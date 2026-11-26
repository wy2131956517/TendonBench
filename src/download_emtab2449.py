#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""E-MTAB-2449 (ERP005598) human Achilles young-vs-old RNA-seq fastq downloader.

9 runs, 18 fastq files, ~44.25 GB. Reads manifest from survey/_emtab2449_fastq.tsv
(fetch via ENA portal filereport). Resumable via .part files; verifies sizes.

  python src/download_emtab2449.py            # start/resume (4 parallel)
  python src/download_emtab2449.py --status   # progress
"""
import argparse
import os
import threading
import time
import urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(BASE, "survey", "_emtab2449_fastq.tsv")
DEST = os.path.join(BASE, "raw", "to_download", "E-MTAB-2449", "fastq")

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
urllib.request.install_opener(opener)


def log(*a):
    print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)


def manifest():
    rows = [l.rstrip("\n").split("\t") for l in open(MANIFEST, encoding="utf-8")]
    out = []
    for r in rows[1:]:
        if len(r) < 4 or not r[2]:
            continue
        for f, s in zip(r[2].split(";"), r[3].split(";")):
            if f and s:
                out.append(("https://" + f, int(s), os.path.basename(f)))
    return out


def part(name):
    return os.path.join(DEST, name + ".part")


def dl(item):
    url, size, name = item
    p = part(name)
    have = os.path.getsize(p) if os.path.exists(p) else 0
    if have >= size:
        return
    req = urllib.request.Request(url, headers={"Range": f"bytes={have}-",
                                              "User-Agent": "TendonBench-downloader/1.0"})
    for attempt in range(10):
        try:
            with urllib.request.urlopen(req, timeout=120) as r, open(p, "ab") as f:
                while True:
                    b = r.read(262144)
                    if not b:
                        break
                    f.write(b)
            return
        except Exception as e:
            log(f"{name} attempt {attempt+1}: {type(e).__name__}: {e} "
                f"(have {os.path.getsize(p) if os.path.exists(p) else 0}/{size})")
            have = os.path.getsize(p) if os.path.exists(p) else 0
            req = urllib.request.Request(url, headers={"Range": f"bytes={have}-",
                                                      "User-Agent": "TendonBench-downloader/1.0"})
            time.sleep(2 * (attempt + 1))


def status(items):
    got = sum(min(os.path.getsize(part(n)), s) if os.path.exists(part(n)) else 0
              for _, s, n in items)
    tot = sum(s for _, s, _ in items)
    done = sum(1 for _, s, n in items
               if os.path.exists(part(n)) and os.path.getsize(part(n)) >= s)
    log(f"files done: {done}/{len(items)} | {got/1024**3:.2f}/{tot/1024**3:.2f} GB "
        f"({got/tot*100:.1f}%)")
    return done, len(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    os.makedirs(DEST, exist_ok=True)
    items = manifest()

    if args.status:
        status(items)
        return

    log(f"start/resume: {len(items)} fastq files -> {DEST}")
    for rnd in range(10000):
        done, total = status(items)
        if done == total:
            log("all files complete. rename .part -> final when ready.")
            break
        threads = []
        for it in items:
            _, s, n = it
            if os.path.exists(part(n)) and os.path.getsize(part(n)) >= s:
                continue
            t = threading.Thread(target=dl, args=(it,), daemon=True)
            t.start()
            threads.append(t)
            if len(threads) >= 4:
                break
        for t in threads:
            t.join(timeout=180)
        time.sleep(3)


if __name__ == "__main__":
    main()
