"""Forest plot of the Concentration Index under each measurement choice (fig_lenses.pdf).
Usage: python fig_lenses.py <lentes_medida.json> <tarifas_confirmados.json> <destinos_lentes.json> <output folder>"""
from decimal import Decimal,ROUND_HALF_UP
import json,sys,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","pdf.fonttype":42,"font.size":7.5})
r=json.load(open(sys.argv[1])); t=json.load(open(sys.argv[2])); M=t["rot_p3_tarifas_MENSAL"]; A=t["rot_p3_tarifas_ANUAL"]; z=json.load(open(sys.argv[3])); s=r["sens"]; g=r["gps"]
rows=[("Whose trips count",None),
("Only trips with a station in reach",r["elegiveis"]),("All trips (reference)",r["completo"]),("Homes with a station nearby (E1)",r["E1"]),("Gains using a station near home",r["ponta_casa"]),("Gains at the campus end only",r["ponta_destino_cheio"]),
("Which destinations count",None),
("All trips, without two campuses",z["sem_P03_P07"]["completo"]),("Station in reach, without two campuses",z["sem_P03_P07"]["elegiveis"]),("All trips, only these two campuses",z["so_P03_P07"]["completo"]),
("Whose time counts, and at what price",None),
("Monthly plan, time valued by income",M["por_renda"]),("Monthly plan, equal value of time",M["igual"]),("Annual plan, time valued by income",A["por_renda"]),("Annual plan, equal value of time",A["igual"]),
("Whose service is recorded",None),
("Scheduled timetable†",g["programada_basica"]["completo"]),("Adjusted, median of nine days†",g["mediana"]["completo"]),("Adjusted, day with lowest index (19 Nov)†",g["19"]["completo"]),("Adjusted, day with highest index (4 Nov)†",g["04"]["completo"]),
("Behavioural and technical parameters",None),
("No weight for early arrival (μ = 0)",s["mu00"]),("Full weight for early arrival (μ = 1)",s["mu10"]),("Robust to all penalties and walk weights",s["robusto_lw"]),("Five boardings allowed†",s["emb5"]),("Low-stress streets only (LTS 3)†",s["lts3"])]
f,axs=plt.subplots(1,2,figsize=(7.2,6.3),sharey=True,gridspec_kw={"wspace":.06})
for ax,k,c,t in[(axs[0],"CI_renda","#2a78d6","(a) By income"),(axs[1],"CI_raca","#b5541c","(b) By share of Black and Brown residents")]:
    for i,(n,v) in enumerate(rows):
        y=-i
        if v is None: ax.axhspan(y-.5,y+.5,color="#efeee9",lw=0); continue
        m,l,h=v[k]; ax.plot([l,h],[y,y],color=c,lw=1.4,solid_capstyle="round"); ax.plot(m,y,"o",ms=4.6,color=c,mec="white",mew=.6)
        ax.annotate(f"{Decimal(str(m)).quantize(Decimal('0.01'),ROUND_HALF_UP):+}".replace("-","−"),(l if k=="CI_raca" else h,y),xytext=(-3 if k=="CI_raca" else 3,0),textcoords="offset points",va="center",ha="right" if k=="CI_raca" else "left",fontsize=6.6,color="#333")
    ax.axvline(0,color="#555",lw=.8); ax.set_title(t,loc="left",fontsize=8.2,weight="bold"); ax.grid(axis="x",color="#e3e2dd",lw=.6); ax.set_axisbelow(True)
    for q in("top","right","left"): ax.spines[q].set_visible(False)
    ax.tick_params(axis="y",length=0)
axs[0].set_xlim(-.2,.8); axs[1].set_xlim(-.82,.2); axs[0].set_ylim(-len(rows)+.4,.6)
axs[0].set_yticks([-i for i in range(len(rows))]); axs[0].set_yticklabels([n for n,_ in rows])
for l,(n,v) in zip(axs[0].get_yticklabels(),rows):
    if v is None: l.set_weight("bold")
axs[0].set_xlabel("Concentration Index\npoor  ←  gains concentrated among  →  rich"); axs[1].set_xlabel("Concentration Index\nleast  ←  gains in cells with share  →  most")
f.savefig(sys.argv[4]+"/fig_lenses.pdf",bbox_inches="tight",pad_inches=.03)
