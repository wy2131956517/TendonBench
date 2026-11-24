# -*- coding: utf-8 -*-
"""Batch chunked-Range downloader for GEO processed matrices (gz/xlsx/csv/tsv)."""
import os, time, gzip, json, zipfile, io
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading, urllib.request
RAW="/home/user/Doubao/chats/38452692470645506/tendonbench/raw"
CHUNK=512*1024; WORKERS=10; lock=threading.Lock()
HDR={'User-Agent':'Mozilla/5.0 Chrome/120'}
MANIFEST=[
 ("GSE108933","GSE108933_mRNA_Expression_Profiling.xlsx"),
 ("GSE236746","GSE236746_mRNA.FPKM.txt.gz"),
 ("GSE293788","GSE293788_TENDONseq_counts.tsv.gz"),
 ("GSE246391","GSE246391_deSeq2_NormCounts_091622.txt.gz"),
 ("GSE347153","GSE347153_MnTyr_gene_TPM.tsv.gz"),
 ("GSE347153","GSE347153_MnTyr_gene_expected_counts.tsv.gz"),
 ("GSE293949","GSE293949_Gene_Counts_Organized.xlsx"),
 ("GSE298211","GSE298211_norm_counts.txt.gz"),
 ("GSE244543","GSE244543_deSeq2_NormCounts_011023.txt.gz"),
 ("GSE244543","GSE244543_deSeq2_NormCounts_102722.txt.gz"),
 ("GSE273566","GSE273566_Original_data.txt.gz"),
 ("GSE289694","GSE289694_human_hypertrophic_LF_salmon.merged.gene_counts.tsv.gz"),
 ("GSE106292","GSE106292_Human_Matrix_final.xlsx"),
 ("GSE291860","GSE291860_read_counts.csv.gz"),
]
def url(acc,fn): return f"https://ftp.ncbi.nlm.nih.gov/geo/series/{acc[:-3]}nnn/{acc}/suppl/{fn}"
def get_total(u):
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={**HDR,'Range':'bytes=0-0'}),timeout=60) as r:
                cr=r.headers.get('Content-Range')
                if cr and '/' in cr: return int(cr.split('/')[-1])
        except Exception: time.sleep(2)
    return None
def fetch(u,s,e,fh,db):
    exp=e-s+1
    for _ in range(10):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={**HDR,'Range':f'bytes={s}-{e}'}),timeout=90) as r: d=r.read()
            if len(d)==exp:
                with lock: fh.seek(s); fh.write(d); fh.flush(); db[0]+=exp
                return True
        except Exception: time.sleep(1.5)
    return False
def verify(path,fn):
    try:
        if fn.endswith('.gz'):
            with gzip.open(path,'rb') as g:
                while g.read(1<<20): pass
        elif fn.endswith('.xlsx'):
            with zipfile.ZipFile(path) as z:
                bad=z.testzip()
                if bad: return False
        return os.path.getsize(path)>500
    except Exception: return False
def dl(acc,fn):
    dest=os.path.join(RAW,fn)
    if os.path.exists(dest) and os.path.getsize(dest)>1000 and verify(dest,fn): return ("SKIP",os.path.getsize(dest))
    u=url(acc,fn); total=get_total(u)
    if not total: return ("FAIL","no total")
    ranges=[]; off=0
    while off<total: end=min(off+CHUNK-1,total-1); ranges.append((off,end)); off=end+1
    db=[0]
    with open(dest,'wb') as fh:
        fh.truncate(total)
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            futs={ex.submit(fetch,u,s,e,fh,db):(s,e) for s,e in ranges}
            fails=[futs[f] for f in as_completed(futs) if not f.result()]
    if fails:
        with open(dest,'r+b') as fh:
            for s,e in fails:
                if not fetch(u,s,e,fh,db): return ("FAIL",f"chunk {s}")
    if verify(dest,fn): return ("OK",total)
    return ("FAIL","verify")
if __name__=="__main__":
    log=[]
    for acc,fn in MANIFEST:
        t=time.time(); st,info=dl(acc,fn)
        print(f"{st:5} {acc:10} {fn[:50]:50} {info} ({round(time.time()-t,1)}s)",flush=True)
        log.append({"acc":acc,"file":fn,"status":st,"size":str(info)})
        json.dump(log,open("/home/user/Doubao/chats/38452692470645506/tendonbench/survey/download_log.json","w"),indent=1)
    ok=sum(1 for x in log if x['status'] in ('OK','SKIP'))
    print(f"DONE {ok}/{len(log)} usable",flush=True)
