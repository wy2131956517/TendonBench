# -*- coding: utf-8 -*-
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import matplotlib.font_manager as fm
OUT="/home/user/Doubao/chats/38452692470645506/tendonbench/output"
MAROON="#7B1E2B"; LIGHT="#F4EEEE"; GRAY="#E7E2E2"; INK="#222222"
serif=fm.FontProperties(family="DejaVu Serif")
rows=[
 ("TB-0001","State / Multiclass","Neonatal · Mature-healthy · Aged · Pathological","50","GSE26051 + GSE272888"),
 ("TB-0002","State / Pairwise","Pathological vs Mature-healthy","23","GSE26051"),
 ("TB-0003","State / Binary","Pathological vs Healthy","42","GSE26051"),
]
headers=["Task ID","Question format","State labels","N prompts","Source"]
xb=[0.0,0.095,0.30,0.62,0.72,1.0]
fig=plt.figure(figsize=(12.5,4.9),dpi=200); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis("off")
title_h=0.11; sub_h=0.065; head_h=0.085; BOTTOM=0.16
top=1.0-title_h
ax.add_patch(Rectangle((0,top),1,title_h,facecolor=MAROON,edgecolor="none"))
ax.text(0.018,top+title_h/2,"Table 1 | TendonBench — state-axis composition",va="center",ha="left",color="white",fontproperties=serif,fontsize=14,fontweight="bold")
sy=top-sub_h
ax.add_patch(Rectangle((0,sy),1,sub_h,facecolor="#9C3A47",edgecolor="none"))
ax.text(0.018,sy+sub_h/2,"One question — tendon biological state — in the paper's three classification formats (multiclass / pairwise / binary)",
        va="center",ha="left",color="white",fontproperties=serif,fontsize=9.2,style="italic")
hy=sy-head_h
ax.add_patch(Rectangle((0,hy),1,head_h,facecolor=GRAY,edgecolor="none"))
for j,h in enumerate(headers):
    cx=(xb[j]+xb[j+1])/2; ha="center"
    if j in (1,2,4): ha="left"; cx=xb[j]+0.008
    ax.text(cx,hy+head_h/2,h,va="center",ha=ha,color=INK,fontproperties=serif,fontsize=10.3,fontweight="bold")
n=len(rows)+1; row_h=(hy-BOTTOM)/n; y=hy
for i,r in enumerate(rows):
    y-=row_h; bg="white" if i%2==0 else LIGHT
    ax.add_patch(Rectangle((0,y),1,row_h,facecolor=bg,edgecolor="none"))
    for j,val in enumerate(r):
        cx=(xb[j]+xb[j+1])/2; ha="center"
        if j in (1,2,4): ha="left"; cx=xb[j]+0.008
        fw="bold" if j==0 else "normal"; fs=8.6 if j==2 else 9.5
        ax.text(cx,y+row_h/2,val,va="center",ha=ha,color=INK,fontproperties=serif,fontsize=fs,fontweight=fw)
y-=row_h
ax.add_patch(Rectangle((0,y),1,row_h,facecolor=MAROON,edgecolor="none",alpha=0.92))
ax.text(xb[1]+0.008,y+row_h/2,"Total — 1 question, 3 formats",va="center",ha="left",color="white",fontproperties=serif,fontsize=10,fontweight="bold")
ax.text((xb[3]+xb[4])/2,y+row_h/2,"115",va="center",ha="center",color="white",fontproperties=serif,fontsize=10.5,fontweight="bold")
ax.plot([0,1],[BOTTOM,BOTTOM],color=MAROON,lw=1.2)
# state definition legend
leg=("State ground truth:  Neonatal = mouse postnatal P0 (GSE272888, n=8);  Mature-healthy = human healthy donor age ≤50 (GSE26051, n=12);\n"
     "Aged = human healthy donor age ≥60 (GSE26051, n=7);  Pathological = human lesional tendon (GSE26051, n=23).  Per-sample z-score; 53-gene panel.")
fig.text(0.018,0.075,leg,fontproperties=serif,fontsize=8.0,color="#444444",va="center")
fig.text(0.018,0.022,"Schema byte-compatible with LongevityBench (11 fields; system/user/assistant; pool/display_group/metric). Neonatal is mouse — cross-species caveat noted.",
         fontproperties=serif,fontsize=7.8,color="#777777")
fig.savefig(f"{OUT}/TendonBench_state_Table1.png",dpi=200,facecolor="white"); print("saved state table")
