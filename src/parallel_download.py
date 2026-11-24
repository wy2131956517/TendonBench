# -*- coding: utf-8 -*-
"""Parallel chunked Range downloader: N threads, each writes its range via seek; verified."""
import urllib.request, os, gzip, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

RAW = "/home/user/Doubao/chats/38452692470645506/tendonbench/raw"
CHUNK = 512*1024
WORKERS = 10
lock = threading.Lock()
done_bytes = [0]

def get_total(url):
    req = urllib.request.Request(url, headers={"Range":"bytes=0-0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        cr = r.headers.get("Content-Range")
        if cr and "/" in cr: return int(cr.split("/")[-1])
    return None

def fetch_chunk(url, start, end, fh):
    expect = end-start+1
    for attempt in range(10):
        try:
            req = urllib.request.Request(url, headers={"Range":f"bytes={start}-{end}"})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if len(data)==expect:
                with lock:
                    fh.seek(start); fh.write(data); fh.flush()
                    done_bytes[0]+=expect
                return True
        except Exception:
            time.sleep(1.5)
    return False

def download(url, path, total=None):
    total = total or get_total(url)
    print(f"{os.path.basename(path)} total={total}", flush=True)
    ranges=[]
    off=0
    while off<total:
        end=min(off+CHUNK-1,total-1); ranges.append((off,end)); off=end+1
    done_bytes[0]=0
    with open(path,"wb") as fh:
        fh.truncate(total)
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            futs={ex.submit(fetch_chunk,url,s,e,fh):(s,e) for s,e in ranges}
            fails=[]
            for i,f in enumerate(as_completed(futs)):
                if not f.result(): fails.append(futs[f])
                if (i+1)%8==0:
                    print(f"  {done_bytes[0]}/{total} ({100*done_bytes[0]//total}%)", flush=True)
    if fails:
        print(f"  retrying {len(fails)} failed chunks", flush=True)
        with open(path,"r+b") as fh:
            for s,e in fails:
                if not fetch_chunk(url,s,e,fh):
                    print(f"FAILED {s}-{e}", flush=True); return False
    try:
        with gzip.open(path,"rb") as g:
            while g.read(1<<20): pass
        print(f"{os.path.basename(path)} GZIP OK size={os.path.getsize(path)}", flush=True)
        return True
    except Exception as e:
        print(f"{os.path.basename(path)} GZIP BAD {e}", flush=True); return False

if __name__=="__main__":
    download("https://ftp.ncbi.nlm.nih.gov/geo/series/GSE26nnn/GSE26051/matrix/GSE26051_series_matrix.txt.gz",
             f"{RAW}/GSE26051_series_matrix.txt.gz", total=10650167)
    download("https://ftp.ncbi.nlm.nih.gov/geo/platforms/GPL570/annot/GPL570.annot.gz",
             f"{RAW}/GPL570.annot.gz")
    print("ALL DONE", flush=True)
