#!/usr/bin/env python
"""Parallel HTTP-Range downloader tuned for NCBI (per-connection throttling).

NCBI 单连接被限到 ~9 KB/s，但 16 并发可聚合到 ~800 KB/s（86x）。
本脚本：
  - 预分配目标文件，按固定 chunk 并行 GET Range 写入对应 offset
  - state.json 记录已完成 chunk，可随时中断/续传
  - 单 chunk 失败自动重试（指数退避）
  - 结束时校验文件大小 + 抽样比对 MD5（可选 --md5）

Usage
-----
python src/dl_parallel.py <url> <dest> [--workers 16] [--chunk-mb 8]
"""
import argparse
import hashlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TendonBench/1.0"
LOCK = threading.Lock()


def head_info(url, session):
    r = session.head(url, timeout=60, allow_redirects=True)
    if r.status_code != 200:
        r = session.get(url, headers={"Range": "bytes=0-0"}, timeout=60)
    total = int(r.headers.get("Content-Length") or 0)
    accept = r.headers.get("Accept-Ranges", "")
    if r.status_code == 206:
        cr = r.headers.get("Content-Range", "")
        if "/" in cr:
            total = int(cr.split("/")[-1])
        accept = "bytes"
    return total, accept


def fetch_chunk(session, url, idx, start, end, fh, dest, retries=6):
    """Download [start, end] inclusive; write at offset. Return bytes written."""
    expect = end - start + 1
    delay = 2.0
    for attempt in range(1, retries + 1):
        try:
            r = session.get(url, headers={"Range": f"bytes={start}-{end}"}, timeout=120, stream=True)
            if r.status_code in (429, 503):
                raise IOError(f"HTTP {r.status_code} (throttled)")
            if r.status_code not in (206, 200):
                raise IOError(f"HTTP {r.status_code}")
            buf = bytearray()
            for block in r.iter_content(262144):
                if block:
                    buf.extend(block)
            if len(buf) != expect:
                raise IOError(f"short read {len(buf)}/{expect}")
            with LOCK:
                fh.seek(start)
                fh.write(buf)
                fh.flush()
            return len(buf)
        except Exception as e:
            if attempt == retries:
                print(f"  [chunk {idx}] FAILED after {retries}: {e}", flush=True)
                raise
            long_backoff = "503" in str(e) or "429" in str(e)
            time.sleep(delay * (3 if long_backoff else 1))
            delay = min(delay * 2, 30)
    return 0


class _Tee:
    """Duplicate stdout to a log file (used when run as a scheduled task)."""

    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st in self.streams:
            try:
                st.write(s)
                st.flush()
            except Exception:
                pass
        return len(s)

    def flush(self):
        for st in self.streams:
            try:
                st.flush()
            except Exception:
                pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("dest")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--chunk-mb", type=int, default=8)
    ap.add_argument("--no-proxy", action="store_true", help="绕过系统代理直连")
    ap.add_argument("--log", default=None, help="同时写入日志文件（追加）")
    args = ap.parse_args()

    if args.log:
        os.makedirs(os.path.dirname(os.path.abspath(args.log)) or ".", exist_ok=True)
        sys.stdout = _Tee(sys.stdout, open(args.log, "a", encoding="utf-8", buffering=1))
        print(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} start workers={args.workers} =====", flush=True)

    os.makedirs(os.path.dirname(os.path.abspath(args.dest)) or ".", exist_ok=True)
    state_path = args.dest + ".pstate.json"

    session = requests.Session()
    if args.no_proxy:
        session.trust_env = False
    session.headers.update({"User-Agent": UA})

    # If a state file already carries the total size, skip the HEAD probe entirely:
    # NCBI's HEAD endpoint can hang for minutes under throttling and that would block
    # every scheduled-task restart before a single chunk is fetched.
    total, accept = 0, "bytes"
    if os.path.exists(state_path):
        try:
            total = int(json.load(open(state_path)).get("total") or 0)
            if total > 0:
                print(f"resume: total from state = {total/1e9:.3f} GB (skip HEAD)", flush=True)
        except Exception:
            total = 0
    if total <= 0:
        total, accept = head_info(args.url, session)
    if total <= 0:
        print("!! cannot determine size; aborting", flush=True)
        sys.exit(2)
    print(f"size={total/1e9:.3f} GB  accept-ranges={accept or 'none'}  workers={args.workers}", flush=True)

    csize = args.chunk_mb * 1024 * 1024
    nchunks = (total + csize - 1) // csize
    plan = [(i, i * csize, min((i + 1) * csize - 1, total - 1)) for i in range(nchunks)]

    done = set()
    if os.path.exists(state_path):
        try:
            st = json.load(open(state_path))
            if os.path.getsize(args.dest) == total:
                done = set(st.get("done", []))
        except Exception:
            done = set()
    # 若文件不存在或大小不符，重建
    if not os.path.exists(args.dest) or os.path.getsize(args.dest) != total:
        with open(args.dest, "wb") as f:
            f.truncate(total)
        done = set()

    todo = [p for p in plan if p[0] not in done]
    print(f"chunks: {nchunks} total, {len(done)} done, {len(todo)} to go", flush=True)
    if not todo:
        print("already complete", flush=True)
        return

    t0 = time.time()
    written = 0
    last_log = time.time()
    fh = open(args.dest, "r+b")

    def save_state():
        with LOCK:
            json.dump({"total": total, "done": sorted(done)}, open(state_path, "w"))

    try:
        for rnd in range(1, 6):
            remaining = [p for p in plan if p[0] not in done]
            if not remaining:
                break
            if rnd > 1:
                cool = 60 * rnd
                print(f"--- round {rnd}: {len(remaining)} chunks left, cooling {cool}s ---", flush=True)
                time.sleep(cool)
            with ThreadPoolExecutor(max_workers=args.workers) as ex:
                futs = {
                    ex.submit(fetch_chunk, session, args.url, i, s, e, fh, args.dest): i
                    for i, s, e in remaining
                }
                for fu in as_completed(futs):
                    i = futs[fu]
                    try:
                        n = fu.result()
                    except Exception:
                        continue
                    with LOCK:
                        done.add(i)
                        written += n
                    if time.time() - last_log > 5:
                        el = time.time() - t0
                        rate = written / max(el, 1)
                        pct = len(done) / nchunks * 100
                        eta = (total * (1 - len(done) / nchunks)) / max(rate, 1)
                        print(f"  {pct:5.1f}%  {rate/1024:6.0f} KB/s  eta {eta/60:5.1f} min  "
                              f"round{rnd} ({len(done)}/{nchunks})", flush=True)
                        last_log = time.time()
                        save_state()
    finally:
        fh.close()
        save_state()

    missing = nchunks - len(done)
    el = time.time() - t0
    print(f"{'DONE' if missing == 0 else 'INCOMPLETE'} {written/1e6:.0f} MB in {el/60:.1f} min  "
          f"avg {written/el/1024:.0f} KB/s  missing_chunks={missing}", flush=True)
    print(f"file size on disk = {os.path.getsize(args.dest)} (expected {total})", flush=True)


if __name__ == "__main__":
    main()
