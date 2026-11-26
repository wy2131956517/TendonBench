# -*- coding: utf-8 -*-
"""Mouse postnatal tendon developmental-stage multiclass (GSE272888, 6 timepoints).
Within-source, same-platform multiclass — the developmental analog of LongevityBench age-bracket."""
import tarfile, gzip, json, re, io
import numpy as np, pandas as pd

RAW="/home/user/Doubao/chats/38452692470645506/tendonbench/raw"
PROC="/home/user/Doubao/chats/38452692470645506/tendonbench/processed"
OUT="/home/user/Doubao/chats/38452692470645506/tendonbench/output"
SYSTEM="You are a biomedical AI specialized in tendon biology, trained on genomic, transcriptomic, and clinical data."
STAGES=["P0","P7","P14","P21","P28","P35"]
OPT={s:chr(65+i) for i,s in enumerate(STAGES)}  # A..F

# mouse symbol -> human panel symbol
def to_human(sym):
    s=sym.upper()
    if s in ("MMP1A","MMP1B"): return "MMP1"
    if s in ("CCN2","CTGF"): return "CTGF"
    return s

def load_tx2gene():
    d={}
    for line in open(f"{RAW}/mouse_tx2gene.tsv"):
        p=line.rstrip("\n").split("\t")
        if len(p)>=2 and p[0]:
            d[p[0]]=to_human(p[1])
    return d

def gene_tpm(sf_bytes, tx2gene, panel):
    txt=gzip.decompress(sf_bytes).decode("utf-8",errors="replace")
    df=pd.read_csv(io.StringIO(txt),sep="\t")
    df["tid"]=df["Name"].str.split(".").str[0]
    df["gene"]=df["tid"].map(tx2gene)
    df=df[df["gene"].notna() & df["gene"].isin(panel)]
    g=df.groupby("gene")["TPM"].sum()
    return g

def main():
    tx2gene=load_tx2gene()
    panel=sorted(set(tx2gene.values()))
    print("panel genes mapped:",len(panel))
    t=tarfile.open(f"{RAW}/GSE272888_RAW.tar")
    cols={}; meta={}
    for m in t.getmembers():
        if not m.name.endswith(".quant.sf.gz"): continue
        data=t.extractfile(m).read()
        g=gene_tpm(data,tx2gene,panel)
        # sample id and timepoint from filename: GSM8414093_P0-10_S3.quant.sf.gz
        base=m.name.replace(".quant.sf.gz","")
        gsm=base.split("_")[0]
        tp=re.search(r"_(P\d+)",base).group(1)
        cols[gsm]=g.reindex(panel).fillna(0.0)
        meta[gsm]={"sample":base,"timepoint":tp,"species":"Mus musculus","source":"GSE272888"}
    mat=pd.DataFrame(cols).fillna(0.0)
    log=np.log2(mat+1)
    log.to_parquet(f"{PROC}/gse272888_gene_matrix.parquet")
    md=pd.DataFrame(meta).T; md.to_parquet(f"{PROC}/gse272888_meta.parquet")
    print("matrix:",log.shape,"| stage counts:",md.timepoint.value_counts().to_dict())
    rows=[]
    for gsm in log.columns:
        tp=md.loc[gsm,"timepoint"]; prof="\n".join(f"{g}: {log.loc[g,gsm]:.2f}" for g in panel)
        opts="  ".join(f"{OPT[s]}. {s}" for s in STAGES)
        u=("This is a bulk RNA-seq profile of a postnatal mouse tendon. At which postnatal age "
           "was it collected? Answer with one letter.\n\n"
           f"Options: {opts}\n\nTendon gene expression profile (log2 TPM, {len(panel)} tendon-relevant genes):\n{prof}")
        meta_i={"source":"GSE272888","sample":md.loc[gsm,"sample"],"species":"Mus musculus",
                "platform":"bulk RNA-seq (Salmon)","timepoint":tp,"label":tp,"n_genes":len(panel)}
        rows.append({"lb_id":"TB-0005","pool":"TB-0005",
                     "display_name":"GEO Tendon Developmental-Stage / Multiclass","display_group":"GEO Tendon",
                     "domain":"transcriptomics","format":"multiclass","metric":"accuracy","units":"",
                     "messages":np.array([{"role":"system","content":SYSTEM},{"role":"user","content":u},
                                          {"role":"assistant","content":OPT[tp]}],dtype=object),
                     "task":"TB-0005","metadata":json.dumps(meta_i,ensure_ascii=False)})
    df=pd.DataFrame(rows); df.to_parquet(f"{OUT}/dev_gse272888.parquet",index=False)
    print("TB-0005 developmental multiclass:",len(df),"items,",df.metadata.str.extract(r'\"label\": \"(P\\d+)\"')[0].nunique(),"classes")

if __name__=="__main__":
    main()
