"""Generate the portfolio architecture diagram. Requires matplotlib."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib import patheffects

OUT = Path(__file__).resolve().parent
fig, ax = plt.subplots(figsize=(18, 11), dpi=160)
fig.patch.set_facecolor("#FFFFFF")
ax.set_xlim(0, 1800); ax.set_ylim(1100, 0); ax.axis("off")
fig.subplots_adjust(0,0,1,1)
NAVY="#142C45"; INK="#1C3952"; MUTED="#526C82"; BLUE="#2563A5"; PALE="#F0F6FC"; EDGE="#C5D5E4"
GREEN="#08765B"; GREEN_BG="#EAF7F1"; GREEN_EDGE="#93CBB5"
AMBER="#946412"; AMBER_BG="#FFF8EA"; AMBER_EDGE="#DEC08A"
RED="#A33F39"; RED_BG="#FFF0EE"; RED_EDGE="#E4B2AB"

def box(x,y,w,h,fc="white",ec=EDGE,rad=14,lw=1.3,ls="-"):
    p=FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={rad}",linewidth=lw,edgecolor=ec,facecolor=fc,linestyle=ls)
    ax.add_patch(p); return p
def txt(x,y,s,size=11,color=INK,weight="normal",ha="left",va="center"):
    ax.text(x,y,s,fontsize=size,color=color,weight=weight,ha=ha,va=va,fontfamily="DejaVu Sans")
def tlines(x,y,lines,size=10,color=MUTED,step=24):
    for i,line in enumerate(lines): txt(x,y+i*step,line,size,color)
def arrow(x1,y1,x2,y2,c=BLUE,ls="-",lw=1.6):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle="-|>",mutation_scale=16,lw=lw,color=c,linestyle=ls,shrinkA=0,shrinkB=0))
def line(x1,y1,x2,y2,c=BLUE,ls="-",lw=1.5):
    ax.plot([x1,x2],[y1,y2],color=c,linestyle=ls,lw=lw,solid_capstyle="round")
def card(x,y,w,h,title,lines,fc=PALE,ec=EDGE,tc=NAVY,subsize=10):
    box(x,y,w,h,fc,ec)
    txt(x+16,y+26,title,13,tc,"bold")
    tlines(x+16,y+53,lines,subsize,tc if fc in (GREEN_BG,RED_BG) else MUTED,24)

# Header
txt(55,47,"SECURE AI SANDBOX",29,NAVY,"bold")
txt(56,91,"Regulated-enterprise AI governance  |  Google Cloud reference architecture",16,MUTED)
txt(56,127,"Independent portfolio  •  Synthetic data  •  Cloud infrastructure not provisioned",11,MUTED)

# Legend
for x, col, bg, label in [(1125,GREEN,GREEN_BG,"Implemented code"),(1350,BLUE,PALE,"IaC reference"),(1545,AMBER,AMBER_BG,"Proposed / optional")]:
    box(x,42,17,17,bg,col,4,1.4); txt(x+24,50,label,9.7,col,"bold")

# Main request flow
box(48,158,1704,488,"#FAFCFE",EDGE,20,1.4)
txt(70,189,"01   AI REQUEST CONTROL",15,NAVY,"bold")
txt(70,217,"Local demo runs without cloud services. The same gateway is the application layer of the reference deployment.",10.7,MUTED)

# distinct request pipeline and model dispatch lanes
card(70,286,228,136,"Internal application",["Synthetic request","Developer / employee","API client"],"white",EDGE,NAVY,10)
card(327,286,264,136,"Policy gateway",["API key in live mode","Request rate + concurrency","Prompt size limits"],GREEN_BG,GREEN_EDGE,GREEN,10)
card(620,286,264,136,"Screen & decide",["Injection screening","PII redaction","Allow / redact / block"],GREEN_BG,GREEN_EDGE,GREEN,10)
arrow(298,354,327,354); arrow(591,354,620,354)

# dispatch three branches; horizontal trunk then split vertically
box(943,238,390,112,GREEN_BG,GREEN_EDGE)
txt(960,260,"Local demo",13,GREEN,"bold")
txt(960,286,"Deterministic response",10.3,GREEN)
txt(960,312,"No model call or cloud cost",10.3,GREEN)
box(943,365,390,122,AMBER_BG,AMBER_EDGE,14,1.4,"--")
txt(960,387,"Gemini Enterprise Agent Platform",12.2,AMBER,"bold")
txt(960,411,"Optional Gemini inference via API",10.2,AMBER)
txt(960,435,"Workload Identity / ADC • token cap",10.2,AMBER)
txt(960,459,"Formerly Vertex AI • not live-validated",9.7,AMBER)
box(943,505,390,73,RED_BG,RED_EDGE)
txt(960,527,"Deny immediately",13,RED,"bold")
txt(960,553,"No model call",10.3,RED)
# Branch arrows, use separate y positions from source right
line(884,354,910,354); line(910,294,910,541)
arrow(910,294,943,294); arrow(910,426,943,426,c=AMBER,ls="--"); arrow(910,541,943,541,c=RED)
# merge demo + optional provider return
card(1410,299,317,136,"Output & response",["Output screening + redaction","Decision + request ID","No raw prompt in decision logs"],GREEN_BG,GREEN_EDGE,GREEN,10.0)
line(1333,294,1370,294); line(1370,294,1370,426); line(1333,426,1370,426,c=AMBER,ls="--"); arrow(1370,367,1410,367)
# block outcome to terminal with separate arrow not into output
line(1333,541,1380,541,c=RED); arrow(1380,541,1410,541,c=RED)
box(1410,505,317,73,"white",RED_EDGE)
txt(1426,527,"Blocked response",12.3,RED,"bold")
txt(1426,553,"Return denial + request ID",10.0,RED)
# annotation/cross cutting
txt(70,472,"Audit evidence",11,NAVY,"bold")
tlines(70,497,["Policy decision, request ID and latency metadata.","Provider usage when available; no invented token counts.","Budget is per process, not an enterprise-wide spending cap."],10,MUTED,26)

# Foundations
box(48,670,1704,235,"white",EDGE,20)
txt(70,700,"02   GCP PLATFORM FOUNDATION",15,NAVY,"bold")
txt(70,728,"Terraform and Kubernetes reference files — cloud resources must be configured, validated and deployed separately.",10.7,MUTED)
cards=[
(70, "Network boundary", ["Custom VPC + private GKE nodes","Cloud NAT • reviewed egress"]),
(405,"GKE Autopilot",["ClusterIP • restricted pods","HPA • probes • resource limits"]),
(740,"Identity & isolation",["Workload Identity binding","Deny-all sandbox namespace"]),
(1075,"Release pipeline",["GitHub Actions test + scan","Artifact Registry reference"]),
(1410,"Telemetry",["Decision logs + metrics endpoint","Cloud monitoring design"]),
]
for x,title,lines in cards:
    card(x,754,317,119,title,lines,PALE,EDGE,NAVY,9.7)

# roadmap
box(48,928,1704,133,AMBER_BG,AMBER_EDGE,20,1.3,"--")
txt(70,953,"03   PRODUCTION READINESS ROADMAP",13,AMBER,"bold")
for x,title,detail in [
(70,"Identity & access","SSO • scoped authorization"),
(405,"AI safety & data","Model Armor • data classification"),
(740,"Agent governance","Agent Identity • Registry • Gateway"),
(1075,"Release & reliability","Harness • New Relic • SLOs"),
(1410,"Spend & audit","Central quotas • billing export")]:
    txt(x,987,title,11.5,AMBER,"bold"); txt(x,1013,detail,9.5,AMBER)
txt(70,1042,"These are proposed enterprise integrations, not installed capabilities. No production insurance deployment or compliance claim.",9.6,AMBER)
fig.savefig(OUT/"architecture.png",dpi=160,facecolor="white")
plt.close(fig)
