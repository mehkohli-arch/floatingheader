import os
_prev=os.environ.get('PREVONLY'); os.environ['PREVONLY']='1'
_a=open('accessories.py').read(); exec(_a[:_a.index("# ---------- preview sheet ----------")])
if _prev is None: del os.environ['PREVONLY']
import manifold3d as mf
from matplotlib.patches import Ellipse, Rectangle, Circle, FancyBboxPatch
OUTC='center_flowstar'; os.makedirs(OUTC,exist_ok=True)
SR=float(os.environ.get('STAR_R',32))          # 64 mm tip to tip
RING_OD=float(os.environ.get('RING_OD',30)); WIRE=float(os.environ.get('RING_WIRE',4))
BASE=1.5                                         # solid plate under the colour layers (front plate = 3.0 mm)
GAP=1.0                                          # clearance in front of the ring for the fabric loops
RM=(RING_OD-WIRE)/2                              # wire centre-line radius
R_IN=RM-WIRE/2-0.3-2.8; R_OUT=RM+WIRE/2+0.3+2.8  # screw positions (pad radius 2.8)
SCREWS=[(0,s*r) for s in (1,-1) for r in (R_IN,R_OUT)]
STONE_R=SR-6.0
def center_star(side):
    s2=SR/math.sqrt(2)
    sq1=Polygon([(-s2,-s2),(s2,-s2),(s2,s2),(-s2,s2)]); sq2=affinity.rotate(sq1,45,origin=(0,0)); star=unary_union([sq1,sq2])
    hub=Point(0,0).buffer(7.0)
    G={'yellow':[star],'pink':[],'lavender':[],'gold':[],'floor':[]}
    inner=star.buffer(-1.3).difference(hub.buffer(0.5))
    if side=='A':
        n=8; da=2*math.pi/n; tw=0.027
        for k in range(n):
            rs=np.linspace(0,SR+2,50)
            Lp=[(r*math.cos(k*da+tw*r),r*math.sin(k*da+tw*r)) for r in rs]
            Rp=[(r*math.cos((k+1)*da+tw*r),r*math.sin((k+1)*da+tw*r)) for r in rs[::-1]]
            b=Polygon(Lp+Rp).buffer(0).intersection(inner)
            if k%4==0: G['pink'].append(b)
            elif k%4==2: G['lavender'].append(b)
    else:
        for r0,r1,c in [(7.5,12.5,'pink'),(18,23,'lavender'),(23,28,'pink')]:
            G[c].append(Point(0,0).buffer(r1).difference(Point(0,0).buffer(r0)).intersection(inner))
        for k in range(8):
            t=k*math.pi/4+math.pi/8; G['gold'].append(LineString([(0,0),(45*math.cos(t),45*math.sin(t))]).buffer(0.6).intersection(star))
    for sq in (sq1,sq2): G['gold'].append(sq.exterior.buffer(1.3,join_style=2,mitre_limit=5))
    G['gold'].append(hub)
    for x,y in SCREWS: G['gold'].append(Point(x,y).buffer(2.9))          # rivet collars under the screw heads
    bl=Point(0,-SR-2.6); G['gold'].append(bl.buffer(3.6).difference(bl.buffer(1.7)))
    G={k:unary_union(v) for k,v in G.items()}
    stones=[]; socks=[]; outers=[]
    spots=[(STONE_R*math.cos(math.radians(a)),STONE_R*math.sin(math.radians(a)),a-90) for a in range(0,360,45)]+[(0,0,90)]
    for cx,cy,rot in spots:
        sock=affinity.translate(affinity.rotate(rhomb(0,0,STONE_W+2*CLEAR,STONE_H+2*CLEAR*STONE_H/STONE_W),rot,origin=(0,0)),cx,cy)
        socks.append(sock); outers.append(sock.buffer(BEZEL,join_style=2,mitre_limit=3)); stones.append((cx,cy,rot))
    S_=unary_union(socks); O_=unary_union(outers)
    for k in G: G[k]=G[k].difference(O_)
    G['floor']=S_.buffer(0.05); G['gold']=unary_union([G['gold'],O_.difference(S_)])
    holes=unary_union([Point(x,y).buffer(1.4) for x,y in SCREWS])
    G={k:v.difference(holes) for k,v in G.items()}
    outline=unary_union([star,bl.buffer(3.6)]).difference(holes).difference(bl.buffer(1.7))
    return G,stones,outline
def ext(g,z0,z1):
    rings=[]
    for p in polys(g.simplify(0.02)):
        for r in [p.exterior,*p.interiors]: rings.append(np.array(r.coords)[:-1])
    return mf.Manifold.extrude(mf.CrossSection(rings,mf.FillRule.EvenOdd),z1-z0).translate((0,0,z0)) if rings else None
def save(U,path):
    me=U.to_mesh(); M=trimesh.Trimesh(np.array(me.vert_properties)[:,:3],np.array(me.tri_verts)); os.makedirs(os.path.dirname(path),exist_ok=True); M.export(path)
    print(os.path.basename(path),'watertight',M.is_watertight,'~%.1f g PETG'%(M.volume/1000*1.27),'h=%.1f'%M.extents[2]); return M
def export_front(G,outline,path):
    U=ext(outline,0,BASE)
    for k,g in G.items():
        m=ext(g,0,BASE+Z[k])
        if m: U=U+m
    return save(U,path)
def clamp_bar():
    # radial bar (along y), skin side on the bed, rounded ends; pads rise to the plate, channel cradles the ring wire
    L0,L1=R_IN-3.6,R_OUT+3.6; W=7.6; BASE_B=2.0; DEPTH=WIRE+GAP; TOP=BASE_B+DEPTH
    outline=LineString([(0,L0+W/2),(0,L1-W/2)]).buffer(W/2)
    U=ext(outline.buffer(-0.6),0,0.6)+ext(outline,0.6,BASE_B)
    ch0,ch1=RM-WIRE/2-0.3,RM+WIRE/2+0.3
    pads=outline.difference(box(-10,ch0,10,ch1))
    U=U+ext(pads,BASE_B,TOP)
    for x,y in [(0,R_IN),(0,R_OUT)]:
        U=U-ext(Point(x,y).buffer(1.8),BASE_B-1.0,TOP+0.1)    # 3.6 mm hole for M2.5 heat-set insert
    return U,TOP
FRONT={s:center_star(s) for s in ('A','B')}
if not os.environ.get('PREVONLY'):
    for s,(G,S,o) in FRONT.items(): export_front(G,o,f'{OUTC}/center_flowstar_{s}/center_flowstar_{s}_front_PETG.stl')
    U,TOP=clamp_bar(); save(U,f'{OUTC}/clamp_bar/clamp_bar_PETG_print2.stl')
print('screws at',[round(y,1) for _,y in SCREWS],'bar height',round(2+WIRE+GAP,1))

# ---------------- previews ----------------
def draw(a,G,stones,dx=0,dy=0,zoff=0,sc=1):
    for k in ['floor','yellow','pink','lavender','gold']:
        g=affinity.translate(G[k],dx,dy); z=zoff+Z[k]*10
        for gg,fc,al,dz in [(affinity.translate(g,0.6,-0.9),'#1a1020',0.3,0),(g,darken(C[k],0.8),1,0.1),(g.buffer(-0.2),C[k],1,0.2),(affinity.translate(g.buffer(-0.45),-0.15,0.2),lighten(C[k],0.45),0.7,0.3)]:
            for p in polys(gg):
                verts=[];codes=[]
                for r in [p.exterior,*p.interiors]:
                    vv=list(r.coords); verts+=vv; codes+=[MPath.MOVETO]+[MPath.LINETO]*(len(vv)-2)+[MPath.CLOSEPOLY]
                a.add_patch(PathPatch(MPath(verts,codes),fc=fc,ec='none',alpha=al,zorder=z+dz))
    for x,y,rot in stones:
        st=affinity.translate(affinity.rotate(rhomb(0,0,STONE_W,STONE_H),rot,origin=(0,0)),x+dx,y+dy); V=list(st.exterior.coords)[:4]; c=(x+dx,y+dy)
        a.add_patch(PathPatch(MPath(list(st.exterior.coords)),fc='#d9d2f2',ec='#8f80b8',lw=0.3,zorder=zoff+30))
        for i,(fc,al) in enumerate([('#ffffff',0.9),('#b9a8e8',0.9),('#f4d9ff',0.85),('#9fd8f0',0.8)]):
            t=Polygon([c,V[i],V[(i+1)%4]]).buffer(-0.1)
            if not t.is_empty: a.add_patch(PathPatch(MPath(list(t.exterior.coords)),fc=fc,ec='none',alpha=al,zorder=zoff+31))
    for x,y in SCREWS:
        a.add_patch(Circle((x+dx,y+dy),2.35,fc='#E3BB55',ec='#8a6418',lw=0.6,zorder=zoff+40)); a.add_patch(Circle((x+dx-0.6,y+dy+0.6),0.8,fc='#FFF4C8',zorder=zoff+41))
        a.plot([x+dx-0.9,x+dx+0.9],[y+dy-0.9,y+dy+0.9],color='#7a5a10',lw=0.6,zorder=zoff+42)
fig=plt.figure(figsize=(20,8)); fig.patch.set_facecolor('#fbf7ff')
for i,(s,t) in enumerate([('A','Front plate · side A spiral'),('B','Front plate · side B halo')]):
    a=fig.add_axes([0.0+i*0.25,0.05,0.24,0.8]); a.set_aspect('equal'); a.axis('off')
    a.add_patch(Rectangle((-40,-42),80,80,fc='#2c2233',zorder=0))
    G,S,_=FRONT[s]; draw(a,G,S); bellr=4.5; a.plot([0,0],[-SR-4.3,-SR-8],color='#9a7420',lw=1,zorder=99)
    a.add_patch(Circle((0,-SR-8-bellr),bellr,fc='#E3BB55',ec='#8a6418',zorder=100))
    a.set_xlim(-40,40); a.set_ylim(-48,38); a.set_title(f'{t}\n{2*SR:g} mm · 9 stones · 4 gold rivet screws',color='#5b3f86',fontsize=13,fontweight='bold')
# back view
a=fig.add_axes([0.5,0.05,0.22,0.8]); a.set_aspect('equal'); a.axis('off'); a.add_patch(Rectangle((-40,-42),80,80,fc='#efe9f6',zorder=0))
G,S,o=FRONT['A']
for p in polys(affinity.scale(o,-1,1,origin=(0,0))): a.add_patch(PathPatch(MPath(list(p.exterior.coords)),fc='#e8dcc0',ec='#9a8a60',lw=1,zorder=1))
a.add_patch(Circle((0,0),RM,fc='none',ec='#b8b8c4',lw=WIRE*3.2,zorder=3)); a.add_patch(Circle((0,0),RM,fc='none',ec='#e9e9f2',lw=WIRE*1.2,zorder=4))
for sy in (1,-1):
    bar=LineString([(0,sy*(R_IN-3.6+3.8)),(0,sy*(R_OUT+3.6-3.8))]).buffer(3.8)
    a.add_patch(PathPatch(MPath(list(bar.exterior.coords)),fc='#cbb6ef',ec='#6d55a0',lw=1,zorder=5,alpha=0.95))
    for r in (R_IN,R_OUT): a.add_patch(Circle((0,sy*r),1.3,fc='#E3BB55',ec='#8a6418',zorder=6))
for sx in (-1,1):
    a.add_patch(FancyBboxPatch((sx*RM-3+(-4 if sx<0 else -2),-7),9,14,boxstyle='round,pad=0,rounding_size=2',fc='#f5a43a',ec='#b36a10',lw=1,zorder=2.5,alpha=0.85))
    a.text(sx*31,-14,'cup loop\nwraps ring',ha='center',fontsize=8.5,color='#8a5a10',zorder=10)
a.set_xlim(-40,40); a.set_ylim(-42,38); a.set_title('Back view (skin side)\nmetal ring carries the load · bars clamp at 12 & 6',color='#5b3f86',fontsize=13,fontweight='bold')
# cross-section
a=fig.add_axes([0.75,0.12,0.24,0.66]); a.set_aspect('equal'); a.axis('off')
a.add_patch(Rectangle((-SR,0),2*SR,BASE+1.5,fc='#E3BB55',ec='#8a6418',zorder=3)); a.text(0,7.2,'front flowstar plate (3 mm)',ha='center',fontsize=9,color='#5b3f86')
TOPB=2+WIRE+GAP
for sy in (1,-1):
    y0,y1=sy*(R_IN-3.6),sy*(R_OUT+3.6); lo,hi=min(y0,y1),max(y0,y1)
    a.add_patch(Rectangle((lo,-TOPB),hi-lo,2,fc='#cbb6ef',ec='#6d55a0',zorder=3))
    ch0,ch1=sorted([sy*(RM-WIRE/2-0.3),sy*(RM+WIRE/2+0.3)])
    for p0,p1 in [(lo,ch0),(ch1,hi)]: a.add_patch(Rectangle((p0,-TOPB+2),p1-p0,WIRE+GAP,fc='#cbb6ef',ec='#6d55a0',zorder=3))
    a.add_patch(Circle((sy*RM,-TOPB+2+WIRE/2),WIRE/2,fc='#c9c9d4',ec='#6f6f80',zorder=4))
    for r in (R_IN,R_OUT):
        a.add_patch(Rectangle((sy*r-1.25,-TOPB+1),2.5,TOPB+1+BASE+1.5,fc='#d9b552',ec='#8a6418',lw=0.6,zorder=5))
        a.add_patch(Rectangle((sy*r-2.35,BASE+1.5),4.7,1.3,fc='#E3BB55',ec='#8a6418',zorder=6))
a.text(0,-TOPB-4,'clamp bars (PETG) · M2.5 heat-set inserts · ring wire in channel\n1 mm clearance so the cup fabric can wrap the ring',ha='center',fontsize=8.5,color='#5b3f86')
a.set_xlim(-SR-3,SR+3); a.set_ylim(-TOPB-9,10); a.set_title('Cross-section (12–6 o\'clock)',color='#5b3f86',fontsize=13,fontweight='bold')
fig.savefig(f'{OUTC}/PREVIEW_center_flowstar.png',dpi=120,bbox_inches='tight'); plt.close(fig)
# on the top
GC=lace(OV); CS=list(SOCKETS)
fig,a=plt.subplots(figsize=(13,6.5)); fig.patch.set_facecolor('#fbf7ff'); a.set_aspect('equal'); a.axis('off')
def ribb(pts,w=6,z=5):
    for p in polys(LineString(pts).buffer(w/2,cap_style=2,join_style=1)): a.add_patch(PathPatch(MPath(list(p.exterior.coords)),fc='#C7AEEE',ec='#7d62b3',lw=0.8,zorder=z))
CX=90
for sx in (-1,1):
    for dy in (7,-7): ribb([(sx*12,dy),(sx*20,dy*1.2),(sx*28,dy*1.6)],w=5,z=1)
    a.add_patch(PathPatch(MPath(list(affinity.translate(P,sx*CX,0).exterior.coords)),fc='#F8EAB8',ec='#cdb877',lw=0.8,zorder=2))
    draw(a,{k:affinity.translate(v,sx*CX,0) for k,v in GC.items()},[(x+sx*CX,y,0) for x,y in CS],zoff=3) if False else None
    render(a,{k:affinity.translate(v,sx*CX,0) for k,v in GC.items()},socks=[(x+sx*CX,y) for x,y in CS])
    ribb([(sx*(CX-15),70),(sx*60,110),(sx*30,150)],w=6,z=1); ribb([(sx*(CX+72),5),(sx*210,10),(sx*235,-30)],w=6,z=1)
G,S,_=FRONT['A']; draw(a,G,S,zoff=200)
a.plot([0,0],[-SR-4.3,-SR-8],color='#9a7420',lw=1.2,zorder=299); a.add_patch(Circle((0,-SR-12.5),4.5,fc='#E3BB55',ec='#8a6418',zorder=300))
a.set_xlim(-250,250); a.set_ylim(-95,160)
a.set_title('Star lace top with the flowstar centrepiece replacing the visible O-ring',color='#5b3f86',fontsize=14,fontweight='bold')
fig.savefig(f'{OUTC}/PREVIEW_on_top.png',dpi=120,bbox_inches='tight'); plt.close(fig)
print('previews saved')
