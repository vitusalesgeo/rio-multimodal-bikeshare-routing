"""Overview of the procedure (fig_workflow_multra.pdf). Usage: python fig_workflow_multra.py <output folder>"""
import sys; from pathlib import Path
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams.update({"font.family":"DejaVu Sans","pdf.fonttype":42})
f,ax=plt.subplots(figsize=(7.2,5.1)); ax.set_xlim(0,100); ax.set_ylim(0,72); ax.axis("off")
def b(x,y,w,h,t,s,fc,ec,tc="#111"):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0,rounding_size=1",fc=fc,ec=ec,lw=.9))
    ax.text(x+w/2,y+h-2.0,t,ha="center",va="top",fontsize=7.8,weight="bold",color=tc)
    ax.text(x+w/2,y+h-5.3,s,ha="center",va="top",fontsize=6.5,color=tc,linespacing=1.3)
def ar(x,y0,y1): ax.annotate("",(x,y1),(x,y0),arrowprops=dict(arrowstyle="-|>",color="#444",lw=1))
g,e="#f3f1ec","#8a877e"
for i,(t,s) in enumerate([("Homes","702 census\naddresses"),("Destinations","10 university\nentrances"),("Timetable","integrated GTFS,\n12 Nov 2026"),("Streets, terrain","OpenStreetMap,\nFABDEM"),("Bike-share","402 stations")]): b(i*20.2,60,19.2,12,t,s,g,e)
ar(50,60,56.6); b(0,47.5,100,9,"Network preparation (3.3)","fast roads closed to bikes; restricted areas closed; walking connectors in integrated terminals","#dbe9fb","#2a78d6")
ar(50,47.5,44.1)
b(0,34,32.4,10,"C1","walk + public transport + walk","#e1e0d9",e); b(33.8,34,32.4,10,"C2","bike-share at one or both ends","#f6c9ae","#d9591f"); b(67.6,34,32.4,10,"C3","direct bike-share ride","#bfe8d6","#14845a")
ar(50,34,30.6); b(0,21.5,100,9,"Path choice (3.4)","lowest generalised cost over six routing rounds; rules against implausible paths","#dbe9fb","#2a78d6")
ar(50,21.5,18.1); b(0,11,100,7.6,"Confirmed gain (3.5)","more than 60 s faster than the strictest C1","#0d366b","#0d366b","white")
for i,(t,s) in enumerate([("Frequency, size","4.1"),("Sources of gains","4.2–4.3"),("Robustness","4.4"),("Price and rivals","4.5–4.6")]):
    x=i*25.3; ar(x+12,11,8.1); b(x,0,24.1,8,t,"Section "+s,"white","#2a78d6")
f.savefig(Path(sys.argv[1])/"fig_workflow_multra.pdf",bbox_inches="tight",pad_inches=.03)
