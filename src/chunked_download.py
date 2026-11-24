# -*- coding: utf-8 -*-
"""Robust chunked Range downloader: each chunk verified by length, appended, retried."""
import urllib.request, os, sys, time, gzip

RAW = "/home/user/Doubao/chats/38452692470645506/tendonbench/raw"
CHUNK = 512*1024

def get_total(url):
    req = urllib.request.Request(url, headers={"Range":"bytes=0-0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        cr = r.headers.get("Content-Range")  # bytes 0-0/TOTAL
        if cr and "/" in cr:
            return int(cr.split("/")[-1])
    return None

def download(url, path, total=None):
    if total is None:
        total = get_total(url)
    print(f"{os.path.basename(path)} total={total}", flush=True)
    if os.path.exists(path):
        os.remove(path)
    offset = 0
    with open(path, "ab") as out:
        while offset < total:
            end = min(offset+CHUNK-1, total-1)
            expect = end-offset+1
            ok = False
            for attempt in range(8):
                try:
                    req = urllib.request.Request(url, headers={"Range":f"bytes={offset}-{end}"})
                    with urllib.request.urlopen(req, timeout=90) as r:
                        data = r.read()
                    if len(data)==expect:
                        out.write(data); out.flush()
                        offset += expect
                        ok = True
                        break
                    else:
                        print(f"  chunk {offset} got {len(data)} expect {expect}, retry {attempt}", flush=True)
                except Exception as e:
                    print(f"  chunk {offset} err {e}, retry {attempt}", flush=True)
                    time.sleep(2)
            if not ok:
                print(f"FAILED chunk at {offset}", flush=True)
                return False
            if offset % (CHUNK*4) == 0 or offset==total:
                print(f"  progress {offset}/{total} ({100*offset//total}%)", flush=True)
    # verify gzip
    try:
        with gzip.open(path,"rb") as g:
            while g.read(1<<20):
                pass
        print(f"{os.path.basename(path)} GZIP OK size={os.path.getsize(path)}", flush=True)
        return True
    except Exception as e:
        print(f"{os.path.basename(path)} GZIP BAD {e}", flush=True)
        return False

if __name__=="__main__":
    download("https://ftp.ncbi.nlm.nih.gov/geo/series/GSE26nnn/GSE26051/matrix/GSE26051_series_matrix.txt.gz",
             f"{RAW}/GSE26051_series_matrix.txt.gz", total=10650167)
    download("https://ftp.ncbi.nlm.nih.gov/geo/platforms/GPL570/annot/GPL570.annot.gz",
             f"{RAW}/GPL570.annot.gz")
    print("ALL DONE", flush=True)
