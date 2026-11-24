# -*- coding: utf-8 -*-
"""Build the mechanobiology module from GSE190085 (electrospun scaffold, 48 samples).

TB-0017 Scaffold-Alignment / Binary   (aligned vs randomly oriented fibres)
TB-0018 Fibre-Diameter / Multiclass   (300 / 1000 / 2000 / 4000 nm)

The scaffold is a controlled in-vitro system: fibre architecture is the only
variable, so labels are exact by construction rather than inferred."""
import json, os, re
import numpy as np, pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "raw")
PROC = os.path.join(BASE, "processed")
OUT = os.path.join(BASE, "output")
GROUP = "GEO Tendon Scaffold"
SYSTEM = "You are a biomedical AI specialized in tendon biology, trained on genomic, transcriptomic, and clinical data."

# High-confidence Ensembl gene IDs for tendon panel (verified against count index at runtime)
ENS2SYM = {
"ENSG00000108821":"COL1A1","ENSG00000164692":"COL1A2","ENSG00000168542":"COL3A1",
"ENSG00000130635":"COL5A1","ENSG00000204262":"COL5A2","ENSG00000142156":"COL6A1",
"ENSG00000142173":"COL6A2","ENSG00000163359":"COL6A3","ENSG00000111799":"COL12A1",
"ENSG00000187955":"COL14A1","ENSG00000011465":"DCN","ENSG00000182492":"BGN",
"ENSG00000122176":"FMOD","ENSG00000139329":"LUM","ENSG00000105664":"COMP",
"ENSG00000041982":"TNC","ENSG00000113296":"THBS4","ENSG00000168477":"TNXB",
"ENSG00000049540":"ELN","ENSG00000166157":"FBN1","ENSG00000196611":"MMP1",
"ENSG00000087245":"MMP2","ENSG00000149968":"MMP3","ENSG00000100985":"MMP9",
"ENSG00000137745":"MMP13","ENSG00000157227":"MMP14","ENSG00000102265":"TIMP1",
"ENSG00000035862":"TIMP2","ENSG00000158859":"ADAMTS4","ENSG00000154736":"ADAMTS5",
"ENSG00000136244":"IL6","ENSG00000125538":"IL1B","ENSG00000232810":"TNF",
"ENSG00000073756":"PTGS2","ENSG00000169429":"CXCL8","ENSG00000108691":"CCL2",
"ENSG00000157766":"ACAN","ENSG00000125398":"SOX9","ENSG00000139219":"COL2A1",
"ENSG00000124813":"RUNX2","ENSG00000170365":"SP7","ENSG00000162551":"ALPL",
"ENSG00000132170":"PPARG","ENSG00000170323":"FABP4","ENSG00000181092":"ADIPOQ",
"ENSG00000175445":"LPL","ENSG00000107796":"ACTA2","ENSG00000149591":"TAGLN",
"ENSG00000133110":"POSTN","ENSG00000105329":"TGFB1","ENSG00000118523":"CTGF",
"ENSG00000138798":"FGF2","ENSG00000188554":"MKX","ENSG00000215424":"TNMD",
}

def read_counts(path):
    df = pd.read_csv(path, sep="\t", comment="#")
    df = df.rename(columns={df.columns[0]:"Geneid"}).set_index("Geneid")
    df.columns = [c.replace(".bam","") for c in df.columns]
    return df

def parse_label(col):
    # i01-Disease1-Aligned-300_S15
    m = re.match(r"i\d+-(Disease|Healthy)(\d+)-(Aligned|Random)-(\d+)_", col)
    if not m: return None
    dis, dn, al, di = m.groups()
    return {"disease": "Diseased" if dis=="Disease" else "Healthy",
            "donor": f"{dis}{dn}", "alignment": al, "diameter": int(di)}

def row(lb_id, pool, name, group, domain, fmt, metric, user, ans, meta):
    return {"lb_id":lb_id,"pool":pool,"display_name":name,"display_group":group,
            "domain":domain,"format":fmt,"metric":metric,"units":"",
            "messages":np.array([{"role":"system","content":SYSTEM},
                                 {"role":"user","content":user},
                                 {"role":"assistant","content":ans}],dtype=object),
            "task":pool,"metadata":json.dumps(meta,ensure_ascii=False)}

def profile(series, genes):
    return "\n".join(f"{g}: {series[g]:.2f}" for g in genes)

def main():
    d = read_counts(f"{RAW}/GSE190085_diseased_counts.tsv.gz")
    h = read_counts(f"{RAW}/GSE190085_healthy_counts.tsv.gz")
    cnt = pd.concat([d,h], axis=1)
    print("combined counts:", cnt.shape)
    present = {e:s for e,s in ENS2SYM.items() if e in cnt.index}
    genes = sorted(set(present.values()))
    print(f"panel mapped: {len(genes)} genes")
    sub = cnt.loc[[e for e in present], :].copy()
    sub.index = [present[e] for e in sub.index]
    sub = sub.groupby(level=0).mean()
    # CPM + log2
    cpm = sub.div(sub.sum(axis=0), axis=1)*1e6
    log = np.log2(cpm+1)
    log.to_parquet(f"{PROC}/gse190085_gene_matrix.parquet")
    labels = {c:parse_label(c) for c in log.columns}
    meta = pd.DataFrame(labels).T
    meta.to_parquet(f"{PROC}/gse190085_meta.parquet")
    print("alignment:", meta["alignment"].value_counts().to_dict(),
          "| diameter:", meta["diameter"].value_counts().to_dict())
    rows=[]
    for col in log.columns:
        lab = labels[col]; prof = profile(log[col], genes)
        base = {"source":"GSE190085","species":"Human","sample":col,"donor":lab["donor"],
                "disease_state":lab["disease"],"platform":"RNA-seq hg38/ensembl94",
                "modality":"bulk RNA-seq", "n_genes":len(genes)}
        # TB-0017 scaffold alignment binary
        ans = "A" if lab["alignment"]=="Aligned" else "B"
        u = ("Tendon fibroblasts were seeded on an electrospun scaffold. Were the fibers "
             "aligned or randomly oriented? Answer with one letter.\n\n"
             "Options: A. Aligned  B. Random\n\n"
             f"Tendon gene expression profile (log2 CPM, {len(genes)} tendon-relevant genes):\n{prof}")
        m = dict(base); m.update({"scaffold_alignment":lab["alignment"],"label":lab["alignment"]})
        rows.append(row("TB-0017","geotendon_scaffold_alignment",
                        "GEO Tendon Scaffold / Alignment", GROUP,
                        "transcriptomics","binary","accuracy",u,ans,m))
        # TB-0018 fibre diameter multiclass
        diam = lab["diameter"]; opts={300:"A",1000:"B",2000:"C",4000:"D"}
        u2 = ("Tendon fibroblasts were cultured on an electrospun scaffold. What was the "
              "fiber diameter (nm)? Answer with one letter.\n\n"
              "Options: A. 300  B. 1000  C. 2000  D. 4000\n\n"
              f"Tendon gene expression profile (log2 CPM, {len(genes)} tendon-relevant genes):\n{prof}")
        m2 = dict(base); m2.update({"fiber_diameter_nm":diam,"label":str(diam)})
        rows.append(row("TB-0018","geotendon_scaffold_diameter",
                        "GEO Tendon Scaffold / Fibre Diameter", GROUP,
                        "transcriptomics","multiclass","accuracy",u2,opts[diam],m2))
    df = pd.DataFrame(rows)
    df.to_parquet(f"{OUT}/module_m5_scaffold.parquet", index=False)
    print("TB-0017:",(df.lb_id=="TB-0017").sum(),"| TB-0018:",(df.lb_id=="TB-0018").sum(),"| total:",len(df))

if __name__=="__main__":
    main()
