import os
_src=open('lace.py').read(); exec(_src[:_src.index("G=lace(OV)")])
_r=_src[_src.index('# ---------- previews ----------'):_src.index('fig,axs=plt.subplots')]
exec(_r)
OUT='jester_accessories'; os.makedirs(OUT,exist_ok=True)
RIBBON=float(os.environ.get('RIBBON',10))   # ribbon width the belt threads onto (mm)

def check(G,name):
    allg=unary_union(list(G.values())); n=len(polys(allg)); print(f'{name}: pieces={n} stones={len(SOCKETS)}'); return list(SOCKETS)

# ---------- 1) jester belt pennant ----------
PW,PT,PB=64.0,34.0,-50.0                         # width, top y, tip y
def pennant(shift):
    tri=Polygon([(-PW/2,PT),(PW/2,PT),(0,PB)])
    band=box(-PW/2,PT-2,PW/2,PT+RIBBON+6).buffer(2,join_style=1).buffer(-2,join_style=1)
    slots=unary_union([box(x-1.25,PT+3-0.5,x+1.25,PT+3+RIBBON+1.5).buffer(0.6) for x in (-PW/2+12,PW/2-12)])
    bell=Point(0,PB-3.0).buffer(3.6).difference(Point(0,PB-3.0).buffer(1.7))
    extra=unary_union([band,bell]).difference(slots)
    G=lace(tri,shift=shift,extra_gold=extra,cut=slots)
    return G
# ---------- 2) leg band segment: row of jester diamonds, stones at the joins, bell loop under each ----------
def leg_band(n=5):
    groups={'yellow':[],'pink':[],'lavender':[],'gold':[]}; joins=[]
    for k in range(n):
        cx=k*W_-(n-1)*W_/2; cy=0; d=diamond(cx,cy); kind='lavender' if k%2==0 else 'pink'
        motif=cell(cx,cy,kind).intersection(d)
        groups[kind]+= [motif, honeycomb().intersection(d.buffer(-0.3,join_style=2).difference(motif.buffer(-0.05)))]
        groups['gold'].append(d.exterior.buffer(0.6,join_style=2))
        b=Point(cx,-H_/2-2.6); groups['gold'].append(b.buffer(3.1).difference(b.buffer(1.5)))
        # small picots on the upper edges
        for t in (0.33,0.66):
            for sx in (-1,1):
                px,py=cx+sx*W_/2*(1-t),H_/2*t
                groups['gold'].append(dot(px+sx*0.45,py+0.45,0.65))
        if k<n-1: joins.append((cx+W_/2,0))
    out={k:unary_union(v) for k,v in groups.items()}
    socks=unary_union([setting(x,y)[0] for x,y in joins]); outers=unary_union([setting(x,y)[1] for x,y in joins])
    for k in out: out[k]=out[k].difference(outers)
    out['floor']=socks.buffer(0.05); out['gold']=unary_union([out['gold'],outers.difference(socks)])
    global SOCKETS; SOCKETS=joins
    allg=unary_union(list(out.values())); main=max(polys(allg),key=lambda q:q.area)
    for k in out: out[k]=unary_union([q for q in polys(out[k]) if q.intersects(main.buffer(-0.05))])
    return out
# ---------- 3) harlequin patch: 4 lace diamonds around a centre stone ----------
def harlequin_patch():
    big=Polygon([(0,H_),(W_,0),(0,-H_),(-W_,0)])
    outer=big.buffer(4.8,join_style=2,mitre_limit=10)
    return lace(outer,origin=(W_/2,0))

builds=[('belt_pennant_A_lavender',lambda:pennant((0,0))),
        ('belt_pennant_B_pink',lambda:pennant((1,1))),
        ('belt_pennant_C_yellow',lambda:pennant((1,0))),
        ('leg_band_5_diamonds',lambda:leg_band(5)),
        ('harlequin_patch',harlequin_patch)]
results={}
for name,fn in builds:
    G=fn(); st=check(G,name); results[name]=(G,st)
    if not os.environ.get('PREVONLY'): export(G,f'{OUT}/{name}/{name}')

# ---------- preview sheet ----------
fig=plt.figure(figsize=(22,12)); fig.patch.set_facecolor('#fbf7ff')
gs=fig.add_gridspec(2,6,height_ratios=[1.15,1])
for idx,name in enumerate(['belt_pennant_A_lavender','belt_pennant_B_pink','belt_pennant_C_yellow']):
    ax=fig.add_subplot(gs[0,idx*2:idx*2+2]); ax.set_aspect('equal'); ax.axis('off')
    G,st=results[name]; allg=unary_union(list(G.values()))
    patch_(ax,allg.buffer(4),lambda x,y:(x,y),'#2c2233',0) if False else None
    ax.add_patch(PathPatch(MPath(list(allg.envelope.buffer(6).exterior.coords)),fc='#2c2233',ec='none',zorder=0))
    render(ax,G,socks=st); b=allg.bounds; ax.set_xlim(b[0]-5,b[2]+5); ax.set_ylim(b[1]-5,b[3]+5)
    ax.set_title(name.replace('_',' ')+f'  ({PW:g} mm wide)',color='#5b3f86',fontsize=13,fontweight='bold')
for idx,name in enumerate(['leg_band_5_diamonds','harlequin_patch']):
    ax=fig.add_subplot(gs[1,idx*3:idx*3+3]); ax.set_aspect('equal'); ax.axis('off')
    G,st=results[name]; allg=unary_union(list(G.values()))
    ax.add_patch(PathPatch(MPath(list(allg.envelope.buffer(6).exterior.coords)),fc='#2c2233',ec='none',zorder=0))
    render(ax,G,socks=st); b=allg.bounds; ax.set_xlim(b[0]-5,b[2]+5); ax.set_ylim(b[1]-5,b[3]+5)
    ax.set_title(name.replace('_',' '),color='#5b3f86',fontsize=13,fontweight='bold')
fig.savefig(f'{OUT}/PREVIEW_pieces.png',dpi=120,bbox_inches='tight')

# ---------- belt assembled preview: pennants on a ribbon ----------
fig,ax=plt.subplots(figsize=(22,5.2)); fig.patch.set_facecolor('#fbf7ff'); ax.set_aspect('equal'); ax.axis('off')
seq=['belt_pennant_A_lavender','belt_pennant_C_yellow','belt_pennant_B_pink','belt_pennant_C_yellow']*2+['belt_pennant_A_lavender']
gap=4; n=len(seq); x0=-(n-1)*(PW+gap)/2
def rib(xa,xb,z):
    ax.add_patch(PathPatch(MPath([(xa,PT+3),(xb,PT+3),(xb,PT+3+RIBBON),(xa,PT+3+RIBBON),(xa,PT+3)]),fc='#C3A6EE',ec='#8f74c4',lw=0.8,zorder=z))
sl=PW/2-12
for k,name in enumerate(seq):
    G,st=results[name]; dx=x0+k*(PW+gap)
    Gs={kk:affinity.translate(v,dx,0) for kk,v in G.items()}
    render(ax,Gs,socks=[(x+dx,y) for x,y in st])
    # ribbon: in front outside the two slots, hidden behind the tab between them
    left_end = dx-sl if k>0 else x0-PW
    rib(x0-PW if k==0 else dx-(PW+gap)+sl, dx-sl, 60)
    if k==n-1: rib(dx+sl,-x0+PW,60)
    # jump ring + bell under the tip loop
    tb=unary_union(list(G.values())).bounds[1]
    ax.plot([dx,dx],[tb+1.5,tb-3.5],color='#9a7420',lw=1.4,zorder=69)
    ax.add_patch(plt.Circle((dx,tb-7.5),4.6,fc='#E3BB55',ec='#9a7420',lw=1,zorder=70))
    ax.add_patch(plt.Circle((dx-1.4,tb-6.2),1.4,fc='#FFF4C8',zorder=71,alpha=0.9))
    ax.plot([dx-2.6,dx+2.6],[tb-9.5,tb-9.5],color='#7a5a10',lw=1,zorder=72)
ax.set_xlim(x0-PW,-x0+PW); ax.set_ylim(PB-20,PT+RIBBON+12)
ax.set_title('Jester hip belt: 9 lace pennants threaded on a 10 mm lavender ribbon (bells hang from the tips)',color='#5b3f86',fontsize=14,fontweight='bold')
fig.savefig(f'{OUT}/PREVIEW_belt_assembled.png',dpi=110,bbox_inches='tight')
