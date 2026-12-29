"""Maps of the four example trips (fig_map_{a,b,c,d}.pdf): adds to the maps of figura_casos_sobrepostos_rev14.py an inset with the
municipality and the mapped area in red. In case b, the heading reports the gain over the strictest C1 (10.7 min), as in the article.
Usage: python fig_mapas_municipio.py <folder with fig7_case_*_overlay_rev14.pdf> <RJ_Municipios_2024.shp> <output folder>"""
import sys, pikepdf, geopandas as gpd,matplotlib,pypdf,io; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from pypdf.generic import StreamObject,NameObject
ENT,S,SAI=sys.argv[1:4]
g=gpd.read_file(S); g=(g.set_crs(4674) if g.crs is None else g).to_crs(31983); g['geometry']=g.simplify(60)
rio=g[g.CD_MUN.astype(str)=='3304557']; b=rio.total_bounds; k=72/110
# por caso: (x px, UTM) x2, (y px, UTM) x2, moldura (px a 110 dpi), quadro (x0,x1,y0 topo)
C={'a':((91,682000),(629,685000),(263,7466000),(83,7467000),(33,779,44,433),(585,771,52)),
'b':((84,680000),(328,686000),(362,7458000),(118,7464000),(33,364,44,397),(41,201,222)),
'c':((80,660000),(667,685000),(354,7460000),(120,7470000),(33,779,44,463),(262,448,342)),
'd':((205,675000),(642,685000),(339,7455000),(120,7460000),(33,779,44,426),(446,632,301))}
x0,x1,y0,y1=b[0]-2500,b[2]+2500,b[1]-6500,b[3]+2500
for q,(p1,p2,q1,q2,F,(X0,X1,Y0)) in C.items():
    r=pypdf.PdfReader(f'{ENT}/fig7_case_{q}_overlay_rev14.pdf'); W,H=map(float,r.pages[0].mediabox[2:])
    ux=lambda v:p1[1]+(v-p1[0])*(p2[1]-p1[1])/(p2[0]-p1[0]); uy=lambda v:q1[1]+(v-q1[0])*(q2[1]-q1[1])/(q2[0]-q1[0])
    E=(ux(F[0]),uy(F[3]),ux(F[1]),uy(F[2])); print(q,[round(v) for v in E])
    pw=X1-X0; ph=pw*(y1-y0)/(x1-x0); Y1=Y0+ph
    f=plt.figure(figsize=(W/72,H/72)); f.patch.set_alpha(0)
    a=f.add_axes([X0*k/W,1-Y1*k/H,pw*k/W,ph*k/H]); a.set_facecolor('#c9dbe6')
    g.plot(ax=a,color='#f1f1ef',edgecolor='#c7cacb',linewidth=.25); rio.plot(ax=a,color='#9aa3a8',edgecolor='#4a4f52',linewidth=.35)
    a.add_patch(Rectangle(E[:2],E[2]-E[0],E[3]-E[1],fill=False,ec='#d62728',lw=.9,zorder=6))
    a.set_xlim(x0,x1); a.set_ylim(y0,y1); a.set_aspect('auto'); a.set_xticks([]); a.set_yticks([]); a.set_xlabel(''); a.set_ylabel('')
    for s in a.spines.values(): s.set_color('#4a4f52'); s.set_linewidth(.6)
    o=io.BytesIO(); f.savefig(o,format='pdf',facecolor='none'); plt.close(f); o.seek(0)
    w=pypdf.PdfWriter(clone_from=r); p=w.pages[0]; p.merge_page(pypdf.PdfReader(o).pages[0])
    src=pypdf.PdfReader(f'{ENT}/fig7_case_a_overlay_rev14.pdf').pages[0]['/Resources']['/Font']['/F1'].get_object()
    p['/Resources']['/Font'][NameObject('/F9')]=w._add_object(src.clone(w)); t='Rio de Janeiro municipality'
    fs=5.3 if pw>170 else 4.8
    s=StreamObject(); s.set_data(p.get_contents().get_data()+f'\nq 0.12 0.14 0.15 rg BT /F9 {fs} Tf {X0*k+4:.2f} {H-Y1*k+3:.2f} Td ({t}) Tj ET Q\n'.encode())
    p[NameObject('/Contents')]=w._add_object(s.flate_encode()); w.compress_identical_objects()
    w.write(f'{SAI}/fig_map_{q}.pdf')
# case b: gain printed in the heading
P=f'{SAI}/fig_map_b.pdf'; p=pikepdf.open(P,allow_overwriting_input=True); pg=p.pages[0]; ins=list(pikepdf.parse_content_stream(pg)); n=0
for i,(o,k2) in enumerate(ins):
    if str(k2)=='TJ':
        t=b''.join(bytes(x) for x in o[0] if isinstance(x,pikepdf.String))
        if b'(gain 12.7 min)' in t:
            t=t.replace(b'(gain 12.7 min)',b'(gain 10.7 min over the strictest C1, 64.7 min)'); n+=1
            ins[i]=pikepdf.ContentStreamInstruction([pikepdf.Array([pikepdf.String(t.decode('latin1'))])],k2)
assert n==1; pg.Contents=p.make_stream(pikepdf.unparse_content_stream(ins)); p.save(P)
