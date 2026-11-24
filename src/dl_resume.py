#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Resume-capable chunked downloader (state sidecar).

Why: this machine's international link is ~0.1 MB/s, so multi-GB files cannot
finish inside one foreground run. Every finished 1MB chunk is recorded in
<dest>.state.json and reused on the next run, so repeated short runs converge.

Usage:
  python src/dl_resume.py <manifest.json> [--workers 12] [--budget 480]
    --budget : wall-clock seconds to spend in this run (default 480), then exit cleanly
Manifest: [{"url":..., "dest":"raw/x", "size": optional}]
"""
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNK = 1 << 20  # 1 MiB
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TendonBench/1.0"
session = requests.Session()
session.headers.update({"User-Agent": UA})
lock = threading.Lock()


def head_size(url):
    for _ in range(4):
        try:
            r = session.get(url, headers={"Range": "bytes=0-0"}, timeout=60)
            cr = r.headers.get("Content-Range")
            if cr and "/" in cr:
                return int(cr.split("/")[-1])
        except Exception:
            time.sleep(2)
    return None


def load_state(path, total):
    sp = path + ".state.json"
    if os.path.exists(sp):
        try:
            st = json.load(open(sp, encoding="utf-8"))
            if st.get("total") == total:
                return set(st.get("done", [])), sp
        except Exception:
            pass
    return set(), sp


def save_state(sp, total, done):
    tmp = sp + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"total": total, "done": sorted(done)}, f)
    os.replace(tmp, sp)


def fetch(url, start, end, path, deadline):
    expect = end - start + 1
    for attempt in range(6):
        if time.time() > deadline:
            return False
        try:
            r = session.get(url, headers={"Range": f"bytes={start}-{end}"}, timeout=120)
            if len(r.content) == expect:
                with lock:
                    with open(path, "r+b") as fh:
                        fh.seek(start)
                        fh.write(r.content)
                return True
        except Exception:
            time.sleep(1.5 + attempt)
    return False


def run_one(url, dest, budget_end, workers):
    path = dest if os.path.isabs(dest) else os.path.join(BASE, dest)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    total = head_size(url)
    if not total:
        print(f"  [FAIL] cannot size {url}", flush=True)
        return False
    done, sp = load_state(path, total)
    if not os.path.exists(path):
        with open(path, "wb") as fh:
            fh.truncate(total)
        done = set()
    n_chunks = (total + CHUNK - 1) // CHUNK
    todo = [i for i in range(n_chunks) if i not in done]
    have = len(done) * CHUNK
    print(f"  {os.path.basename(path)}: {total/1e6:.1f}MB, done {len(done)}/{n_chunks} chunks "
          f"({min(have,total)/1e6:.1f}MB), todo {len(todo)}", flush=True)
    if not todo:
        return True
    t0 = time.time()
    got = [0]

    def task(i):
        if time.time() > budget_end:
            return None
        s = i * CHUNK
        e = min(s + CHUNK - 1, total - 1)
        ok = fetch(url, s, e, path, budget_end)
        if ok:
            with lock:
                done.add(i)
                got[0] += e - s + 1
                if got[0] % (20 * CHUNK) < CHUNK:
                    save_state(sp, total, done)
        return ok

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(task, todo))
    save_state(sp, total, done)
    rate = got[0] / 1e6 / max(time.time() - t0, 1)
    print(f"  progress: {len(done)}/{n_chunks} chunks, +{got[0]/1e6:.1f}MB "
          f"in {time.time()-t0:.0f}s ({rate:.2f}MB/s)", flush=True)
    complete = len(done) == n_chunks
    if complete:
        os.remove(sp) if os.path.exists(sp) else None
        print(f"  [DONE] {os.path.basename(path)} {os.path.getsize(path)/1e6:.1f}MB", flush=True)
    return complete


def main():
    manifest = sys.argv[1]
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 12
    budget = int(sys.argv[sys.argv.index("--budget") + 1]) if "--budget" in sys.argv else 480
    items = json.load(open(manifest, encoding="utf-8"))
    deadline = time.time() + budget
    for it in items:
        if time.time() >= deadline - 20:
            print("  [budget] stopping, rerun to continue", flush=True)
            return
        print(f"== {it['url'].split('/')[-1][:80]}", flush=True)
        run_one(it["url"], it["dest"], deadline, workers)


if __name__ == "__main__":
    main()
