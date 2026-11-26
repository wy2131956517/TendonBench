# -*- coding: utf-8 -*-
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import matplotlib.font_manager as fm
OUT="/home/user/Doubao/chats/38452692470645506/tendonbench/output"
MAROON="#7B1E2B"; LIGHT="#F4EEEE"; GRAY="#E7E2E2"; INK="#222222"
serif=fm.FontProperties(family="DejaVu Serif")
rows=[
 ("TB-0001","Degeneration / Binary","GSE26051 (microarray)","46 (23 pairs)","46"),
 ("TB-0002","Degeneration / Pairwise","GSE26051 (microarray)","23 donors","23"),
 ("TB-0003","Degeneration / Binary","GSE190085 (RNA-seq)","48 (6 donors)","48"),
 ("TB-0004","Degeneration / Pairwise","GSE190085 (RNA-seq)","6 donors","24"),
]
headers=["Task ID","Question format","Data source","Samples","N prompts"]
xb=[0.0,0.10,0.40,0.66,0.85,1.0]
fig=plt.figure(figsize=(12,4.3),dpi=200); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis("off")
title_h=0.125; sub_h=0.075; head_h=0.10; BOTTOM=0.085
top=1.0-title_h
ax.add_patch(Rectangle((0,top),1,title_h,facecolor=MAROON,edgecolor="none"))
ax.text(0.018,top+title_h/2,"Table 1 | TendonBench core — composition",va="center",ha="left",color="white",fontproperties=serif,fontsize=14,fontweight="bold")
sy=top-sub_h
ax.add_patch(Rectangle((0,sy),1,sub_h,facecolor="#9C3A47",edgecolor="none"))
ax.text(0.018,sy+sub_h/2,"One core question — healthy vs degenerated tendon — in 2 formats across 2 sources (mirrors LongevityBench's young-vs-old design)",
        va="center",ha="left",color="white",fontproperties=serif,fontsize=9.2,style="italic")
hy=sy-head_h
ax.add_patch(Rectangle((0,hy),1,head_h,facecolor=GRAY,edgecolor="none"))
for j,h in enumerate(headers):
    cx=(xb[j]+xb[j+1])/2; ha="center"
    if j in (1,2): ha="left"; cx=xb[j]+0.01
    ax.text(cx,hy+head_h/2,h,va="center",ha=ha,color=INK,fontproperties=serif,fontsize=10.5,fontweight="bold")
n=len(rows)+1; row_h=(hy-BOTTOM)/n; y=hy
for i,r in enumerate(rows):
    y-=row_h; bg="white" if i%2==0 else LIGHT
    ax.add_patch(Rectangle((0,y),1,row_h,facecolor=bg,edgecolor="none"))
    for j,val in enumerate(r):
        cx=(xb[j]+xb[j+1])/2; ha="center"
        if j in (1,2): ha="left"; cx=xb[j]+0.01
        fw="bold" if j==0 else "normal"
        ax.text(cx,y+row_h/2,val,va="center",ha=ha,color=INK,fontproperties=serif,fontsize=9.6,fontweight=fw)
y-=row_h
ax.add_patch(Rectangle((0,y),1,row_h,facecolor=MAROON,edgecolor="none",alpha=0.92))
ax.text(xb[1]+0.01,y+row_h/2,"Total — 1 question, 2 formats, 2 sources",va="center",ha="left",color="white",fontproperties=serif,fontsize=10,fontweight="bold")
ax.text((xb[4]+xb[5])/2,y+row_h/2,"141",va="center",ha="center",color="white",fontproperties=serif,fontsize=10.5,fontweight="bold")
ax.plot([0,1],[BOTTOM,BOTTOM],color=MAROON,lw=1.2)
fig.text(0.018,0.028,"Binary: is this sample degenerated or healthy?  Pairwise: which of two samples is degenerated?  Gold labels from published disease-state fields.",
         fontproperties=serif,fontsize=8.2,color="#555555")
fig.savefig(f"{OUT}/TendonBench_core_Table1.png",dpi=200,facecolor="white"); print("saved core table")
