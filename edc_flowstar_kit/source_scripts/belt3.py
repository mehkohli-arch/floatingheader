import os
_prev=os.environ.get('PREVONLY'); os.environ['PREVONLY']='1'
_a=open('accessories.py').read(); exec(_a[:_a.index("# ---------- preview sheet ----------")])
if _prev is None: del os.environ['PREVONLY']
from matplotlib.patches import Ellipse
from scipy.interpolate import splprep, splev
OUT3='jester_belt_v3'; os.makedirs(OUT3,exist_ok=True)
PW3=float(os.environ.get('PENNANT_W',90)); PL3=float(os.environ.get('PENNANT_L',200)); LS3=float(os.environ.get('LACE_SCALE',1.7))
SR=float(os.environ.get('STAR_R',30))   # star centre -> point (60 mm tip to tip)
HOLE=2.3                                 # 4.6 mm hole for a 4 mm-post Chicago screw
SCHEMES={'lavender': lambda I,J,k: ('lavender','lavender') if k!='yellow' else ('pink','lavender'),
         'pink':     lambda I,J,k: ('pink','pink') if k!='yellow' else ('lavender','pink'),
         'yellow':   lambda I,J,k: ('pink','yellow') if k!='yellow' else ('lavender','yellow')}
def pennant(scheme):
    f=LS3; w=PW3; L=PL3
    tri=Polygon([(-w/2,0),(w/2,0),(0,-L)])
    band=box(-w/2,-4,w/2,0)
    discs=unary_union([Point(sx*w/2,-1).buffer(7.5) for sx in (-1,1)])
    holes=unary_union([Point(sx*w/2,-1).buffer(HOLE) for sx in (-1,1)])
    bell=Point(0,-L-3.2).buffer(3.8).difference(Point(0,-L-3.2).buffer(1.8))
    extra=unary_union([band,discs,bell])
    sd=lambda g: affinity.scale(g,1/f,1/f,origin=(0,0))
    g0=dict(STONE_W=STONE_W,STONE_H=STONE_H,CLEAR=CLEAR,BEZEL=BEZEL)
    globals().update(STONE_W=STONE_W/f,STONE_H=STONE_H/f,CLEAR=CLEAR/f,BEZEL=BEZEL/f)
    try: G=lace(sd(tri),origin=(0,-L*0.40/f),extra_gold=sd(extra),cut=sd(holes),colorfn=SCHEMES[scheme])
    finally: globals().update(g0)
    G={k:affinity.scale(v,f,f,origin=(0,0)) for k,v in G.items()}
    G={k:v.difference(holes) for k,v in G.items()}
    return G,[(x*f,y*f,0) for x,y in SOCKETS]
def flowstar(side,end=None):
    s2=SR/math.sqrt(2)
    sq1=Polygon([(-s2,-s2),(s2,-s2),(s2,s2),(-s2,s2)]); sq2=affinity.rotate(sq1,45,origin=(0,0)); star=unary_union([sq1,sq2])
    hub=Point(0,0).buffer(6.5); hole=Point(0,0).buffer(HOLE)
    G={'yellow':[star],'pink':[],'lavender':[],'gold':[],'floor':[]}
    inner=star.buffer(-1.2).difference(hub.buffer(0.5))
    if side=='A':
        n=8; da=2*math.pi/n; tw=0.028
        for k in range(n):
            rs=np.linspace(0,SR+2,50)
            Lp=[(r*math.cos(k*da+tw*r),r*math.sin(k*da+tw*r)) for r in rs]
            Rp=[(r*math.cos((k+1)*da+tw*r),r*math.sin((k+1)*da+tw*r)) for r in rs[::-1]]
            b=Polygon(Lp+Rp).buffer(0).intersection(inner)
            if k%4==0: G['pink'].append(b)
            elif k%4==2: G['lavender'].append(b)
    else:
        for r0,r1,c in [(7,12,'pink'),(17,22,'lavender'),(22,27,'pink')]:
            G[c].append(Point(0,0).buffer(r1).difference(Point(0,0).buffer(r0)).intersection(inner))
        for k in range(8):
            t=k*math.pi/4+math.pi/8; G['gold'].append(LineString([(0,0),(40*math.cos(t),40*math.sin(t))]).buffer(0.55).intersection(star))
    for sq in (sq1,sq2): G['gold'].append(sq.exterior.buffer(1.2,join_style=2,mitre_limit=5))
    G['gold'].append(hub)
    bl=Point(0,-SR-2.4); G['gold'].append(bl.buffer(3.4).difference(bl.buffer(1.6)))
    if end:
        sx=1 if end=='R' else -1; hw=RIBBON/2
        frame=box(min(sx*(SR-6),sx*(SR+9)),-(hw+3),max(sx*(SR-6),sx*(SR+9)),hw+3)
        slot=box(min(sx*(SR+3),sx*(SR+6)),-(hw+0.8),max(sx*(SR+3),sx*(SR+6)),hw+0.8)
        G['gold'].append(frame.difference(slot)); G['yellow'].append(Polygon())
        cutslot=slot
    else: cutslot=Polygon()
    G={k:unary_union(v) for k,v in G.items()}
    # 8 radial rhinestone settings in the points
    stones=[]; socks=[]; outers=[]
    for k in range(8):
        a=k*45+(0 if True else 0); t=math.radians(a); r=23.5
        cx,cy=r*math.cos(t),r*math.sin(t); rot=a-90
        sock=affinity.translate(affinity.rotate(rhomb(0,0,STONE_W+2*CLEAR,STONE_H+2*CLEAR*STONE_H/STONE_W),rot,origin=(0,0)),cx,cy)
        socks.append(sock); outers.append(sock.buffer(BEZEL,join_style=2,mitre_limit=3)); stones.append((cx,cy,rot))
    S_=unary_union(socks); O_=unary_union(outers)
    for k in G: G[k]=G[k].difference(O_)
    G['floor']=S_.buffer(0.05); G['gold']=unary_union([G['gold'],O_.difference(S_)])
    G={k:v.difference(hole).difference(cutslot) for k,v in G.items()}
    return G,stones

PEN={c:pennant(c) for c in ('lavender','yellow','pink')}
STAR={'A':flowstar('A'),'B':flowstar('B'),'A_end_R':flowstar('A','R'),'A_end_L':flowstar('A','L')}
for k,(G,S) in {**{f'pennant_{c}':v for c,v in PEN.items()},**{f'flowstar_{k}':v for k,v in STAR.items()}}.items():
    print(k,'pieces',len(polys(unary_union(list(G.values())))),'stones',len(S))
    if not os.environ.get('PREVONLY'): export(G,f'{OUT3}/{k}/{k}')

# ---------------- previews ----------------
def draw(a,G,stones,dx=0,dy=0,zoff=0,hl=True):
    for k in ['floor','yellow','pink','lavender','gold']:
        if k not in G: continue
        g=affinity.translate(G[k],dx,dy); z=zoff+Z[k]*10
        lay=[(affinity.translate(g,0.6,-0.9),'#1a1020',0.3,0),(g,darken(C[k],0.8),1,0.1),(g.buffer(-0.2),C[k],1,0.2)]
        if hl: lay.append((affinity.translate(g.buffer(-0.45),-0.15,0.2),lighten(C[k],0.45),0.7,0.3))
        for gg,fc,al,dz in lay:
            for p in polys(gg):
                verts=[];codes=[]
                for r in [p.exterior,*p.interiors]:
                    vv=list(r.coords); verts+=vv; codes+=[MPath.MOVETO]+[MPath.LINETO]*(len(vv)-2)+[MPath.CLOSEPOLY]
                a.add_patch(PathPatch(MPath(verts,codes),fc=fc,ec='none',alpha=al,zorder=z+dz))
    for x,y,rot in stones:
        st=affinity.translate(affinity.rotate(rhomb(0,0,STONE_W,STONE_H),rot,origin=(0,0)),x+dx,y+dy)
        V=list(st.exterior.coords)[:4]; c=(x+dx,y+dy)
        a.add_patch(PathPatch(MPath(list(st.exterior.coords)),fc='#d9d2f2',ec='#8f80b8',lw=0.3,zorder=zoff+30))
        for i,(fc,al) in enumerate([('#ffffff',0.9),('#b9a8e8',0.9),('#f4d9ff',0.85),('#9fd8f0',0.8)]):
            tri=Polygon([c,V[i],V[(i+1)%4]]).buffer(-0.1)
            if not tri.is_empty: a.add_patch(PathPatch(MPath(list(tri.exterior.coords)),fc=fc,ec='none',alpha=al,zorder=zoff+31))
def screw(a,x,y,z):
    a.add_patch(plt.Circle((x,y),3.4,fc='#E3BB55',ec='#8a6418',lw=0.8,zorder=z)); a.add_patch(plt.Circle((x-0.9,y+0.9),1.1,fc='#FFF4C8',zorder=z+1))
def bellp(a,x,y,r,z):
    a.plot([x,x],[y+r,y+r+4],color='#9a7420',lw=1.1,zorder=z-1)
    a.add_patch(plt.Circle((x,y),r,fc='#E3BB55',ec='#8a6418',lw=0.8,zorder=z)); a.add_patch(plt.Circle((x-r*.3,y+r*.3),r*.3,fc='#FFF6D2',zorder=z+1))
    a.plot([x-r*.55,x+r*.55],[y-r*.45,y-r*.45],color='#7a5a10',lw=0.8,zorder=z+1)
ORDER=['lavender','yellow','pink','yellow','lavender']
JOINT=['A_end_L','B','A','A','B','A_end_R']
def lay_belt(a,y0=0,zp=0,zs=200):
    n=len(ORDER); xs=[(k-(n-1)/2)*PW3 for k in range(n)]
    for k,(x,c) in enumerate(zip(xs,ORDER)):
        G,S=PEN[c]; draw(a,G,S,x,y0,zoff=zp)
        tb=unary_union(list(G.values())).bounds[1]; bellp(a,x,y0+tb-8,6.5,zp+60)
    jx=[xs[0]-PW3/2]+[x+PW3/2 for x in xs]
    for x,j in zip(jx,JOINT):
        G,S=STAR[j]; draw(a,G,S,x,y0-1,zoff=zs); screw(a,x,y0-1,zs+40)
        bellp(a,x,y0-1-SR-2.4-9,5.2,zs+45)
    return xs,jx
# 1) pieces sheet
fig=plt.figure(figsize=(20,13)); fig.patch.set_facecolor('#fbf7ff')
for i,c in enumerate(['lavender','yellow','pink']):
    a=fig.add_axes([0.01+i*0.165,0.05,0.16,0.85]); a.set_aspect('equal'); a.axis('off')
    G,S=PEN[c]; b=unary_union(list(G.values())).bounds
    a.add_patch(PathPatch(MPath(list(box(b[0]-5,b[1]-5,b[2]+5,b[3]+5).exterior.coords)),fc='#2c2233',zorder=0))
    draw(a,G,S); a.set_xlim(b[0]-6,b[2]+6); a.set_ylim(b[1]-6,b[3]+6)
    a.set_title(f'Pennant · {c}\n{PW3:g} × {PL3:g} mm · {len(S)} stones',color='#5b3f86',fontsize=13,fontweight='bold')
for i,(k,t) in enumerate([('A','Flowstar joint · side A spiral'),('B','Flowstar joint · side B halo'),('A_end_R','End star · ribbon slot')]):
    a=fig.add_axes([0.52+(i%2)*0.24,0.50-(i//2)*0.46,0.22,0.40]); a.set_aspect('equal'); a.axis('off')
    G,S=STAR[k]; b=unary_union(list(G.values())).bounds
    a.add_patch(PathPatch(MPath(list(box(-SR-12,-SR-10,SR+14,SR+6).exterior.coords)),fc='#2c2233',zorder=0))
    draw(a,G,S); screw(a,0,0,60); a.set_xlim(-SR-12,SR+14); a.set_ylim(-SR-10,SR+6)
    a.set_title(f'{t}\n{2*SR:g} mm · 8 stones · Chicago screw centre',color='#5b3f86',fontsize=12,fontweight='bold')
fig.savefig(f'{OUT3}/PREVIEW_pieces.png',dpi=110,bbox_inches='tight'); plt.close(fig)
# 2) belt flat
fig,a=plt.subplots(figsize=(22,8.5)); fig.patch.set_facecolor('#fbf7ff'); a.set_aspect('equal'); a.axis('off')
xs,jx=lay_belt(a)
for sx,x in [(-1,jx[0]),(1,jx[-1])]:
    xr=x+sx*(SR+4.5)
    pts=[(xr,0),(xr+sx*30,-6),(xr+sx*55,-40),(xr+sx*48,-110)]; ln=LineString(pts)
    for p in polys(ln.buffer(RIBBON/2,cap_style=2,join_style=1)): a.add_patch(PathPatch(MPath(list(p.exterior.coords)),fc='#C7AEEE',ec='#7d62b3',lw=0.8,zorder=150))
a.set_xlim(jx[0]-100,jx[-1]+100); a.set_ylim(-PL3-30,SR+15)
a.set_title('Jester belt v3 laid flat: 5 lace points joined by 6 flowstars (Chicago screws), ribbon ties at the end stars, bells at every tip',color='#5b3f86',fontsize=14,fontweight='bold')
fig.savefig(f'{OUT3}/PREVIEW_belt_flat.png',dpi=110,bbox_inches='tight'); plt.close(fig)
# 3) on the shorts
_o=open('outfit.py').read()
helpers=_o[_o.index("I=lambda x,y:(x,y)"):_o.index("# ================= TOP =================")]
shorts=_o[_o.index("# ================= SHORTS ================="):_o.index("# leg bands (one per leg front)")]
fig,ax=plt.subplots(figsize=(14,11)); fig.patch.set_facecolor('#f7f1fb'); ax.set_aspect('equal'); ax.axis('off')
exec(helpers); exec(shorts)
xs,jx=lay_belt(ax,y0=SY-8,zp=20,zs=200)
for sx,x in [(-1,jx[0]),(1,jx[-1])]:
    xr=x+sx*(SR+4.5); ribbon([(xr,SY-8),(xr+sx*20,SY-14),(xr+sx*30,SY-60),(xr+sx*22,SY-130)],w=RIBBON,z=150)
ax.set_xlim(-330,330); ax.set_ylim(SY-300,SY+50)
ax.set_title('Belt v3 over your ruffle shorts (front, flat lay)',color='#5b3f86',fontsize=14,fontweight='bold')
fig.savefig(f'{OUT3}/PREVIEW_belt_on_shorts.png',dpi=120,bbox_inches='tight'); plt.close(fig)
print('previews saved')
