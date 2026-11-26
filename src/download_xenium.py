#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""GSE315470 Xenium 23.69GB concurrent chunked downloader with resume.

Source: https://ftp.ncbi.nlm.nih.gov/geo/series/GSE315nnn/GSE315470/suppl/GSE315470_data_files.tar.gz
Supports HTTP Range. Downloads N chunks in parallel threads to E drive,
each chunk resumable via a .part file; verifies total size then reassembles.

Usage:
  python src/download_xenium.py            # start/resume
  python src/download_xenium.py --status   # show progress only
"""
import argparse
import json
import os
import threading
import time
import urllib.request

URL = "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE315nnn/GSE315470/suppl/GSE315470_data_files.tar.gz"
TOTAL = 23_690_749_666
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(BASE, "raw", "to_download", "GSE315470_data_files.tar.gz")
CHUNK_DIR = DEST + ".chunks"
STATE = DEST + ".state.json"
NCHUNKS = 16
CHUNK = (TOTAL + NCHUNKS - 1) // NCHUNKS

# bypass proxy (NCBI direct is reachable)
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
urllib.request.install_opener(opener)


def log(*a):
    print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)


def chunk_path(i):
    return os.path.join(CHUNK_DIR, f"chunk_{i:02d}.part")


def size_of(i):
    p = chunk_path(i)
    return os.path.getsize(p) if os.path.exists(p) else 0


def expected(i):
    start = i * CHUNK
    return min(CHUNK, TOTAL - start)


def download_chunk(i):
    p = chunk_path(i)
    have = size_of(i)
    need = expected(i)
    if have >= need:
        return
    start = i * CHUNK + have
    end = min((i + 1) * CHUNK, TOTAL) - 1
    if start > end:
        return
    req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end}",
                                              "User-Agent": "TendonBench-downloader/1.0"})
    for attempt in range(10):
        try:
            with urllib.request.urlopen(req, timeout=120) as r, open(p, "ab") as f:
                while True:
                    buf = r.read(262144)
                    if not buf:
                        break
                    f.write(buf)
            return
        except Exception as e:
            log(f"chunk {i} attempt {attempt+1}: {type(e).__name__}: {e} "
                f"(have {size_of(i)}/{need})")
            have = size_of(i)
            start = i * CHUNK + have
            end = min((i + 1) * CHUNK, TOTAL) - 1
            if start > end:
                return
            req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end}",
                                                      "User-Agent": "TendonBench-downloader/1.0"})
            time.sleep(2 * (attempt + 1))


def status():
    done = sum(1 for i in range(NCHUNKS) if size_of(i) >= expected(i))
    got = sum(size_of(i) for i in range(NCHUNKS))
    log(f"chunks done: {done}/{NCHUNKS} | bytes: {got/TOTAL*100:.2f}% "
        f"({got/1024**3:.2f}/{TOTAL/1024**3:.2f} GB)")
    return done, got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--assemble", action="store_true")
    args = ap.parse_args()
    os.makedirs(CHUNK_DIR, exist_ok=True)

    if args.status:
        status()
        return

    if args.assemble:
        done, got = status()
        if done != NCHUNKS:
            log("not all chunks complete; refuse to assemble")
            return
        with open(DEST, "wb") as out:
            for i in range(NCHUNKS):
                with open(chunk_path(i), "rb") as f:
                    while True:
                        b = f.read(1 << 20)
                        if not b:
                            break
                        out.write(b)
        actual = os.path.getsize(DEST)
        log(f"assembled {DEST} ({actual} bytes), expected {TOTAL}")
        if actual != TOTAL:
            log("SIZE MISMATCH - do not use")
        return

    log(f"start/resume: {NCHUNKS} chunks x {CHUNK/1024**2:.1f} MB -> {DEST}")
    for rnd in range(10000):
        done, got = status()
        if done == NCHUNKS:
            log("all chunks complete. run with --assemble")
            break
        threads = []
        for i in range(NCHUNKS):
            if size_of(i) >= expected(i):
                continue
            t = threading.Thread(target=download_chunk, args=(i,), daemon=True)
            t.start()
            threads.append(t)
            if len(threads) >= 8:
                break
        for t in threads:
            t.join(timeout=180)
        time.sleep(3)


if __name__ == "__main__":
    main()
