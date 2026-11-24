# -*- coding: utf-8 -*-
"""Render paper-style Table 1 composition figure (deterministic, matplotlib)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import matplotlib.font_manager as fm

OUT="/home/user/Doubao/chats/38452692470645506/tendonbench/output"
MAROON="#7B1E2B"; LIGHT="#F4EEEE"; GRAY="#E7E2E2"; INK="#222222"
serif=fm.FontProperties(family="DejaVu Serif")

rows=[
 ("TB-0002","GEO Tendon Degeneration / Binary","Transcriptomics","Binary","Accuracy","46","GSE26051"),
 ("TB-0003","GEO Tendon Degeneration / Pairwise","Transcriptomics","Pairwise","Accuracy","23","GSE26051"),
 ("TB-0005","GEO Tendon Scaffold-Alignment / Binary","Transcriptomics","Binary","Accuracy","48","GSE190085"),
 ("TB-0015","GEO Tendon GeneSet-State / Multiclass","Transcriptomics","Multiclass","Accuracy","230","GSE26051"),
 ("TB-0019","GEO Tendon Fiber-Diameter / Multiclass","Transcriptomics","Multiclass","Accuracy","48","GSE190085"),
 ("TB-0017","WetLab Protocol / Binary","Functional","Binary","Accuracy","31","Curated"),
]
headers=["Task ID","Task","Domain","Format","Metric","N prompts","Source"]
# column x boundaries (fraction of width)
xb=[0.0,0.085,0.40,0.535,0.635,0.735,0.835,1.0]

fig_w,fig_h=12.0,4.6
fig=plt.figure(figsize=(fig_w,fig_h),dpi=200)
ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis("off")

title_h=0.135; head_h=0.10; BOTTOM=0.085
n=len(rows)+1  # +total
top=1.0-title_h
hy=top-head_h
row_h=(hy-BOTTOM)/n
# title bar
ax.add_patch(Rectangle((0,top),1,title_h,facecolor=MAROON,edgecolor="none"))
ax.text(0.018,top+title_h/2,"Table 1 | TendonBench v0.1 — composition by task and data source",
        va="center",ha="left",color="white",fontproperties=serif,fontsize=14,fontweight="bold")
# header
ax.add_patch(Rectangle((0,hy),1,head_h,facecolor=GRAY,edgecolor="none"))
for j,h in enumerate(headers):
    cx=(xb[j]+xb[j+1])/2
    ha="center"
    if j in (1,): ha="left"; cx=xb[j]+0.008
    if j in (5,): ha="center"
    ax.text(cx,hy+head_h/2,h,va="center",ha=ha,color=INK,fontproperties=serif,fontsize=10.5,fontweight="bold")
# data rows
y=hy
for i,r in enumerate(rows):
    y-=row_h
    bg="white" if i%2==0 else LIGHT
    ax.add_patch(Rectangle((0,y),1,row_h,facecolor=bg,edgecolor="none"))
    for j,val in enumerate(r):
        cx=(xb[j]+xb[j+1])/2; ha="center"
        if j==1: ha="left"; cx=xb[j]+0.008
        fw="bold" if j==0 else "normal"
        fs=9.3 if j==1 else 9.6
        ax.text(cx,y+row_h/2,val,va="center",ha=ha,color=INK,fontproperties=serif,fontsize=fs,fontweight=fw)
# total row
y-=row_h
ax.add_patch(Rectangle((0,y),1,row_h,facecolor=MAROON,edgecolor="none",alpha=0.92))
ax.text(xb[1]+0.008,y+row_h/2,"Total (6 tasks, 2 domains)",va="center",ha="left",color="white",fontproperties=serif,fontsize=10,fontweight="bold")
ax.text((xb[5]+xb[6])/2,y+row_h/2,"426",va="center",ha="center",color="white",fontproperties=serif,fontsize=10.5,fontweight="bold")
# thin horizontal rules
for yy in [hy, hy-row_h*len(rows)]:
    ax.plot([0,1],[yy,yy],color="#BBBBBB",lw=0.6)
ax.plot([0,1],[BOTTOM,BOTTOM],color=MAROON,lw=1.2)
# caption
fig.text(0.018,0.028,"One task = one source family; one sample = one prompt = one row (shared task-level ID). Schema byte-compatible with LongevityBench.",
         fontproperties=serif,fontsize=8.2,color="#555555")
fig.savefig(f"{OUT}/TendonBench_Table1_composition.png",dpi=200,facecolor="white")
print("saved TendonBench_Table1_composition.png")
