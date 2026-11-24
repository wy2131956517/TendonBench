#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Windows chunked Range downloader for NCBI/EBI files.
Usage:
  python src/download_win.py <manifest.json> [--workers 8]
Manifest: JSON list of {"url": ..., "dest": "raw/xxx", "size": optional}
Robust: N threads x 512KB ranged chunks, per-chunk verify+retry,
final integrity check (gzip/tar/xlsx/h5ad magic), resume log.
"""
import gzip
import json
import os
import sys
import tarfile
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNK = 512 * 1024
WORKERS = 8
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TendonBench/1.0"
lock = threading.Lock()
done_bytes = [0]
LOG_PATH = os.path.join(BASE, "survey", "download_log_win.json")

session = requests.Session()
session.headers.update({"User-Agent": UA})


def load_log():
    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_log(log):
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=1)


def get_total(url):
    for _ in range(5):
        try:
            r = session.get(url, headers={"Range": "bytes=0-0"}, timeout=60)
            cr = r.headers.get("Content-Range")
            if cr and "/" in cr:
                return int(cr.split("/")[-1])
            if r.status_code == 200 and len(r.content) > 0:
                return None  # server ignores Range; caller should stream whole
        except Exception:
            time.sleep(3)
    return None


def fetch_chunk(url, start, end, fh):
    expect = end - start + 1
    for attempt in range(12):
        try:
            r = session.get(url, headers={"Range": f"bytes={start}-{end}"}, timeout=180)
            data = r.content
            if len(data) == expect:
                with lock:
                    fh.seek(start)
                    fh.write(data)
                    done_bytes[0] += expect
                return True
        except Exception:
            time.sleep(1.5 + attempt)
    return False


def stream_download(url, dest):
    """Plain streaming download (for servers that ignore Range)."""
    for attempt in range(5):
        try:
            with session.get(url, stream=True, timeout=600) as r:
                r.raise_for_status()
                with open(dest, "wb") as fh:
                    for chunk in r.iter_content(1 << 20):
                        fh.write(chunk)
            return True
        except Exception as e:
            print(f"  [retry{attempt}] stream: {type(e).__name__}", flush=True)
            time.sleep(5 + 5 * attempt)
    return False


def verify(path):
    """Best-effort integrity check by magic bytes / structure."""
    name = path.lower()
    try:
        if name.endswith((".gz", ".tgz")):
            with gzip.open(path, "rb") as g:
                while g.read(1 << 22):
                    pass
            if name.endswith(".tgz"):
                with tarfile.open(path) as t:
                    t.getmembers()
        elif name.endswith((".tar",)):
            with tarfile.open(path) as t:
                t.getmembers()
        elif name.endswith((".h5ad", ".h5")):
            with open(path, "rb") as f:
                if f.read(8) != b"\x89HDF\r\n\x1a\n":
                    return "bad HDF5 magic"
        elif name.endswith((".xlsx",)):
            import zipfile
            with zipfile.ZipFile(path) as z:
                bad = z.testzip()
                if bad:
                    return f"zip corrupt: {bad}"
        elif name.endswith((".zip",)):
            import zipfile
            with zipfile.ZipFile(path) as z:
                bad = z.testzip()
                if bad:
                    return f"zip corrupt: {bad}"
        return None
    except Exception as e:
        return str(e)


def download(url, path, total=None):
    dest = os.path.join(BASE, path) if not os.path.isabs(path) else path
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest):
        err = verify(dest)
        if err is None:
            print(f"  [skip] {os.path.basename(dest)} already OK")
            return True, "cached"
        print(f"  [redl] {os.path.basename(dest)} corrupt ({err}), redownloading")
        os.remove(dest)
    # probe: does server honor Range?
    ranged = True
    try:
        pr = session.get(url, headers={"Range": "bytes=0-0"}, timeout=60)
        cr = pr.headers.get("Content-Range")
        if cr and "/" in cr:
            total = total or int(cr.split("/")[-1])
        else:
            ranged = False
    except Exception:
        ranged = False
    if not ranged:
        # server ignores Range -> plain streaming download
        print(f"  {os.path.basename(dest)} streaming (no Range support)", flush=True)
        if not stream_download(url, dest):
            print(f"  [FAIL] stream {url}")
            return False, "stream-fail"
        err = verify(dest)
        if err:
            print(f"  [FAIL] {os.path.basename(dest)} verify: {err}")
            return False, f"verify: {err}"
        print(f"  [OK] {os.path.basename(dest)} {os.path.getsize(dest)/1e6:.1f}MB (streamed)", flush=True)
        return True, "streamed"
    if not total:
        print(f"  [FAIL] cannot size {url}")
        return False, "no-size"
    print(f"  {os.path.basename(dest)} total={total/1e6:.1f}MB", flush=True)
    ranges = []
    off = 0
    while off < total:
        end = min(off + CHUNK - 1, total - 1)
        ranges.append((off, end))
        off = end + 1
    done_bytes[0] = 0
    t0 = time.time()
    ok_chunks = True
    with open(dest, "wb") as fh:
        fh.truncate(total)
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            futs = {ex.submit(fetch_chunk, url, s, e, fh): (s, e) for s, e in ranges}
            fails = []
            for i, f in enumerate(as_completed(futs)):
                if not f.result():
                    fails.append(futs[f])
                if (i + 1) % 16 == 0:
                    pct = 100 * done_bytes[0] // total
                    rate = done_bytes[0] / 1e6 / max(time.time() - t0, 1)
                    print(f"    {done_bytes[0]/1e6:.0f}/{total/1e6:.0f}MB {pct}% {rate:.1f}MB/s", flush=True)
    if fails:
        with open(dest, "r+b") as fh:
            for s, e in fails:
                if not fetch_chunk(url, s, e, fh):
                    ok_chunks = False
                    break
    if not ok_chunks:
        # fallback: plain stream download
        print(f"  [chunk-fail] falling back to stream for {os.path.basename(dest)}", flush=True)
        try:
            if os.path.exists(dest):
                os.remove(dest)
        except OSError:
            pass
        if stream_download(url, dest):
            err = verify(dest)
            if err is None:
                print(f"  [OK] {os.path.basename(dest)} (stream fallback)", flush=True)
                return True, "stream-fallback"
        print(f"  [FAIL] {os.path.basename(dest)} all methods failed")
        return False, "chunk+stream-fail"
    err = verify(dest)
    if err:
        print(f"  [FAIL] {os.path.basename(dest)} verify: {err}")
        return False, f"verify: {err}"
    print(f"  [OK] {os.path.basename(dest)} {os.path.getsize(dest)/1e6:.1f}MB verified", flush=True)
    return True, "downloaded"


def main():
    manifest = sys.argv[1]
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else WORKERS
    globals()["WORKERS"] = workers
    with open(manifest, encoding="utf-8") as f:
        items = json.load(f)
    log = load_log()
    results = {}
    for i, it in enumerate(items):
        if i > 0:
            time.sleep(2)  # be gentle with EBI servers
        url, dest = it["url"], it["dest"]
        ok, note = download(url, dest, it.get("size"))
        results[dest] = {"ok": ok, "note": note, "url": url,
                         "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        log[dest] = results[dest]
        save_log(log)
    n_ok = sum(1 for r in results.values() if r["ok"])
    print(f"BATCH DONE {n_ok}/{len(items)}")
    if n_ok < len(items):
        sys.exit(1)


if __name__ == "__main__":
    main()
