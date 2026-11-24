# -*- coding: utf-8 -*-
"""Batch download GEO supplementary processed-matrix files with retry + verification."""
import urllib.request, os, time, gzip, json, sys
RAW="/home/user/Doubao/chats/38452692470645506/tendonbench/raw"
HDR={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
# (accession, filename)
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
 ("GSE190085","GSE190085_diseased_counts.tsv.gz"),  # placeholder; already have, skip if exists
]
def url(acc,fn): return f"https://ftp.ncbi.nlm.nih.gov/geo/series/{acc[:-3]}nnn/{acc}/suppl/{fn}"
def dl(acc,fn):
    dest=os.path.join(RAW,fn)
    if os.path.exists(dest) and os.path.getsize(dest)>1000:
        return ("SKIP",os.path.getsize(dest))
    u=url(acc,fn)
    for attempt in range(4):
        try:
            req=urllib.request.Request(u,headers=HDR)
            with urllib.request.urlopen(req,timeout=120) as r: data=r.read()
            if len(data)<500: raise ValueError("too small")
            if fn.endswith('.gz'):
                gzip.decompress(data)  # verify integrity
            with open(dest,'wb') as f: f.write(data)
            return ("OK",len(data))
        except Exception as e:
            time.sleep(2+attempt*2)
    return ("FAIL",str(e)[:60])
if __name__=="__main__":
    log=[]
    for acc,fn in MANIFEST:
        st,info=dl(acc,fn)
        print(f"{st:5} {acc:10} {fn[:55]:55} {info}",flush=True)
        log.append({"acc":acc,"file":fn,"status":st,"info":str(info)})
        time.sleep(0.5)
    json.dump(log,open("/home/user/Doubao/chats/38452692470645506/tendonbench/survey/download_log.json","w"),indent=1)
    ok=sum(1 for x in log if x['status'] in ('OK','SKIP'))
    print(f"DONE {ok}/{len(log)} usable",flush=True)
