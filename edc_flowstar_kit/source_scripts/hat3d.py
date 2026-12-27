import os
os.environ.setdefault('LACE_SCALE','1.4')
_h=open('hatlace.py').read()
_pv=os.environ.get('PREVONLY'); os.environ['PREVONLY']='1'
exec(_h[:_h.index("# hat points (mm)")])
if _pv is None: os.environ.pop('PREVONLY',None)
else: os.environ['PREVONLY']=_pv
OUT6='hat_lace_3d'; os.makedirs(OUT6,exist_ok=True)
HC=float(os.environ.get('HEAD',560)); PL=float(os.environ.get('POINT_L',250)); HV=60.0; SEAM=10.0; INSET=5.0
w=HC/6
# panel A stitch line: base, valley edge (left, to HV), back edge to tip, point seam (right) back to base
tip=(w/2-24,PL)
back=sm([(-w/2+4,HV),(-w/2+9,HV+50),(-w/2+26,HV+115),(tip[0]-16,PL-35),tip],80)
seam_pt=sm([tip,(w/2-14,PL*0.55),(w/2-4,PL*0.2),(w/2,0)],60)
PANEL_A=Polygon([(-w/2,0),(-w/2+4,HV)]+back[1:]+seam_pt[1:]).buffer(0)
PANEL_B=affinity.scale(PANEL_A,-1,1,origin=(0,0))
def panel_lace(shape,scheme):
    reg=shape.buffer(-INSET,join_style=1)
    c=reg.centroid
    G,S=scaled_lace(reg,scheme,None,origin=(c.x,c.y))
    main=max(polys(unary_union(list(G.values()))),key=lambda q:q.area)
    G={k:unary_union([q for q in polys(v) if q.intersects(main.buffer(-0.05))]) for k,v in G.items()}
    return G,S
PRONGS=[('left',('lavender','pink')),('back',('yellow','lavender')),('right',('pink','yellow'))]
PANELS={}
for pr,(ca,cb) in PRONGS:
    PANELS[f'{pr}_point_A_{ca}']=panel_lace(PANEL_A,ca)
    PANELS[f'{pr}_point_B_{cb}']=panel_lace(PANEL_B,cb)
for k,(G,S) in PANELS.items():
    b=unary_union(list(G.values())).bounds
    print(k,'pieces',len(polys(unary_union(list(G.values())))),'stones',len(S),'size',round(b[2]-b[0]),'x',round(b[3]-b[1]))
    if not os.environ.get('PREVONLY'): export(G,f'{OUT6}/{k}/{k}')
# ---------- 1:1 cutting template (SVG + tiled letter PDF) ----------
CUT_A=PANEL_A.buffer(SEAM,join_style=1)
def svgp(g):
    s=''
    for p in polys(g):
        for r in [p.exterior,*p.interiors]: s+='M'+' L'.join(f'{x:.2f},{-y:.2f}' for x,y in r.coords)+' Z '
    return s
bx=CUT_A.bounds; Wd=bx[2]-bx[0]+20; Ht=bx[3]-bx[1]+20
svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wd:.1f}mm" height="{Ht:.1f}mm" viewBox="{bx[0]-10:.1f} {-bx[3]-10:.1f} {Wd:.1f} {Ht:.1f}">'
svg+=f'<path d="{svgp(CUT_A)}" fill="none" stroke="#000" stroke-width="0.5"/><path d="{svgp(PANEL_A)}" fill="none" stroke="#E07A10" stroke-width="0.4" stroke-dasharray="3 2"/>'
svg+=f'<path d="{svgp(PANEL_A.buffer(-INSET,join_style=1))}" fill="#C7AEEE33" stroke="#7d62b3" stroke-width="0.3"/>'
svg+=f'<line x1="{-w/2-12}" y1="{-HV}" x2="{-w/2-2}" y2="{-HV}" stroke="#d00" stroke-width="0.6"/><text x="{-w/2-30}" y="{-HV-3}" font-size="5">valley</text>'
svg+=f'<text x="{-w/2+8}" y="-10" font-size="5">HAT PANEL · cut 6 (3 pairs: fold or flip for mirror)</text>'
svg+=f'<text x="{-w/2+8}" y="-4" font-size="4">black = cut · orange dashed = stitch (1 cm seam) · lavender = lace position</text>'
svg+=f'<rect x="{bx[0]}" y="{-bx[1]+2}" width="50" height="4"/><text x="{bx[0]+52}" y="{-bx[1]+6}" font-size="4">50 mm</text></svg>'
open(f'{OUT6}/TEMPLATE_hat_panel_1to1.svg','w').write(svg)
from matplotlib.backends.backend_pdf import PdfPages
PW_,PH_=190,250
with PdfPages(f'{OUT6}/TEMPLATE_hat_panel_letter_tiled.pdf') as pdf:
    cols=math.ceil((bx[2]-bx[0]+10)/PW_); rows=math.ceil((bx[3]-bx[1]+10)/PH_)
    for r in range(rows):
        for c in range(cols):
            fig=plt.figure(figsize=(8.5,11)); a=fig.add_axes([12.95/215.9,14.7/279.4,PW_/215.9,PH_/279.4]); a.axis('off')
            x0=bx[0]-5+c*PW_; y1=bx[3]+5-r*PH_
            for g,col,ls,lw in [(CUT_A,'k','-',1.2),(PANEL_A,'#E07A10','--',0.9),(PANEL_A.buffer(-INSET,join_style=1),'#7d62b3','-',0.6)]:
                xx,yy=g.exterior.xy; a.plot(xx,yy,color=col,ls=ls,lw=lw)
            a.plot([-w/2-12,-w/2-2],[HV,HV],color='r',lw=1.2); a.text(-w/2-30,HV+3,'valley',fontsize=7)
            a.add_patch(Rectangle((x0+5,y1-PH_+5),25,25,fill=False,ec='k',lw=0.8)); a.text(x0+7,y1-PH_+17,'25 mm',fontsize=6)
            a.text(x0+35,y1-6,f'Jester hat panel · page row {r+1} col {c+1} of {rows}×{cols} · print at 100% · cut 6',fontsize=7)
            a.set_xlim(x0,x0+PW_); a.set_ylim(y1-PH_,y1); a.set_aspect('equal')
            pdf.savefig(fig); plt.close(fig)
# ---------- previews ----------
fig=plt.figure(figsize=(22,11)); fig.patch.set_facecolor('#fbf7ff')
for i,(k,(G,S)) in enumerate(PANELS.items()):
    a=fig.add_axes([0.005+i*0.112,0.08,0.105,0.82]); a.set_aspect('equal'); a.axis('off')
    sh=PANEL_A if '_A_' in k else PANEL_B
    a.add_patch(PathPatch(MPath(list(sh.buffer(SEAM,join_style=1).exterior.coords)),fc='#ffffff',ec='#555',lw=0.8,zorder=0))
    a.add_patch(PathPatch(MPath(list(sh.exterior.coords)),fc='none',ec='#E07A10',lw=0.8,ls='--',zorder=1))
    draw(a,G,S,zoff=2); b=sh.buffer(SEAM).bounds; a.set_xlim(b[0]-2,b[2]+2); a.set_ylim(b[1]-2,b[3]+2)
    pr,_,ab,col=k.split('_'); a.set_title(f'{pr} point · {ab}\n{col} · {len(S)} stones',color='#5b3f86',fontsize=11,fontweight='bold')
# construction diagram
a=fig.add_axes([0.69,0.12,0.3,0.76]); a.set_aspect('equal'); a.axis('off')
R0=HC/(2*math.pi)
a.add_patch(Circle((0,0),R0,fc='#f3eef8',ec='#b9aecb',lw=1.5))
names=list(PANELS.keys())
for i in range(6):
    t0=math.radians(90+i*60); t1=math.radians(90+(i+1)*60)
    col=names[i].split('_')[-1]
    th=np.linspace(t0,t1,30); a.plot(R0*np.cos(th),R0*np.sin(th),color=darken(C[col],0.85),lw=12,solid_capstyle='butt')
    tm=(t0+t1)/2; a.text(1.32*R0*math.cos(tm),1.32*R0*math.sin(tm),f"{names[i].split('_')[0]} {names[i].split('_')[2]}",ha='center',va='center',fontsize=9,color='#3d2f55')
    ts=t0; kind='valley seam (60 mm)' if i%2==0 else 'point seam (to tip)'
    a.plot([0.86*R0*math.cos(ts),1.12*R0*math.cos(ts)],[0.86*R0*math.sin(ts),1.12*R0*math.sin(ts)],color='#E07A10' if i%2 else '#d03030',lw=2.5)
a.text(0,R0*1.62,'FRONT (valley + flowstar)',ha='center',fontsize=11,color='#5b3f86',fontweight='bold')
a.text(0,-R0*1.75,'red = valley seams (panels of neighbouring points, 60 mm)\norange = point seams (two halves of one point, base to tip)\nabove the valley the two halves of each point are sewn on both edges',ha='center',fontsize=9,color='#5b3f86')
a.set_xlim(-R0*1.8,R0*1.8); a.set_ylim(-R0*2.1,R0*1.8); a.set_title(f'Top view · {HC/10:g} cm head · 6 panels',color='#5b3f86',fontsize=13,fontweight='bold')
fig.savefig(f'{OUT6}/PREVIEW_hat_panels.png',dpi=105,bbox_inches='tight'); plt.close(fig)
print('saved; panel stitch width',round(w,1),'height',PL)
