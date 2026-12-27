import json, math, os, sys, numpy as np, trimesh
from shapely.geometry import Polygon, Point, LineString, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath

CUP_WIDTH = float(os.environ.get('CUP_WIDTH', 150))   # mm, widest point of ONE star panel (not incl. O-ring arms)
BASE_UNDER = 0.4   # printed below the tulle (pause here, lay tulle)
BASE_TOP   = 1.2   # total tile thickness
RAISE      = 1.8   # raised accent height
RIM_W, GAP = 4.0, 0.9

C = dict(yellow='#FFEE9E', pink='#F7B9D3', lavender='#C9B3EC', blue='#B5DDF3', white='#FFFFFF', gold='#E5BE5A')

# ---------- traced outline ----------
pts = np.array(json.load(open('trace.json'))['left'], float)
pts[:,1] *= -1
P = Polygon(pts).buffer(0)
minx,miny,maxx,maxy = P.bounds
P = affinity.scale(P, CUP_WIDTH/(maxx-minx), CUP_WIDTH/(maxx-minx), origin=(minx,miny))
P = affinity.translate(P, -P.centroid.x, -P.centroid.y)
P = P.buffer(2, join_style=1).buffer(-2, join_style=1)        # soften point tips slightly
OV = P.buffer(-1.5, join_style=2)                              # overlay sits 1.5mm inside the cup seam
INNER = OV.buffer(-(RIM_W+GAP), join_style=2)
R = max(math.hypot(x,y) for x,y in OV.exterior.coords)+5

def shrink(g, g2=GAP/2):
    out=[]
    for p in getattr(g,'geoms',[g]):
        q=p.buffer(-g2, join_style=2)
        if not q.is_empty: out.append(q)
    return unary_union(out)

def polys(g):
    if g.is_empty: return []
    if isinstance(g,Polygon): return [g]
    return [p for p in getattr(g,'geoms',[]) if isinstance(p,Polygon)] + sum([polys(p) for p in getattr(g,'geoms',[]) if not isinstance(p,Polygon) and hasattr(p,'geoms')],[])

def clean(lst, region, minA=6):
    out=[]
    for p in lst:
        q=p.intersection(region)
        for r in polys(q):
            r=r.buffer(-GAP/2, join_style=2)
            for s in polys(r):
                if s.area>minA: out.append(s)
    return out

def wedge(a0,a1,r0,r1,n=24):
    a=np.linspace(a0,a1,n)
    outer=[(r1*math.cos(t),r1*math.sin(t)) for t in a]
    inner=[(r0*math.cos(t),r0*math.sin(t)) for t in a[::-1]]
    return Polygon(outer+inner).buffer(0)

def spiral_band(a0, da, twist, r0=0, r1=None, n=60):
    r1 = r1 or R
    rs=np.linspace(r0,r1,n)
    L=[(r*math.cos(a0+twist*r), r*math.sin(a0+twist*r)) for r in rs]
    Rr=[(r*math.cos(a0+da+twist*r), r*math.sin(a0+da+twist*r)) for r in rs[::-1]]
    return Polygon(L+Rr).buffer(0)

def star(cx,cy,ro,ri=None,n=5,rot=90):
    ri = ri or ro*0.45
    p=[]
    for k in range(2*n):
        r=ro if k%2==0 else ri; t=math.radians(rot+k*180/n)
        p.append((cx+r*math.cos(t), cy+r*math.sin(t)))
    return Polygon(p)

def rim(color='yellow', seg=7.5, holes=True):
    band = OV.difference(OV.buffer(-RIM_W, join_style=2))
    ring = OV.exterior; L = ring.length; nseg=int(L//seg)
    pieces=[]; hole_list=[]
    for i in range(nseg):
        d=(i+0.5)*L/nseg
        p=ring.interpolate(d); hole_list.append(p)
    # cut band with short normals at segment boundaries
    cuts=[]
    for i in range(nseg):
        d=i*L/nseg; p=ring.interpolate(d); q=ring.interpolate((d+0.5)%L)
        dx,dy=q.x-p.x,q.y-p.y; m=math.hypot(dx,dy) or 1; nx,ny=-dy/m,dx/m
        cuts.append(LineString([(p.x-nx*8,p.y-ny*8),(p.x+nx*8,p.y+ny*8)]).buffer(GAP/2, cap_style=2))
    segs=band.difference(unary_union(cuts))
    hs=unary_union([h.buffer(0.65) if True else None for h in hole_list]) if holes else None
    # hole centres sit on the rim centreline
    if holes:
        cl = OV.buffer(-RIM_W/2, join_style=2).exterior
        hs = unary_union([cl.interpolate((i+0.5)*cl.length/nseg).buffer(0.7) for i in range(nseg)])
        segs = segs.difference(hs)
    return [(color, segs, 'base')]

# ---------- variants ----------
def v_pinwheel():
    out=[]; cols=['yellow','pink','yellow','blue','yellow','lavender']
    n=18; da=2*math.pi/n
    for i in range(n):
        band=spiral_band(i*da, da, twist=0.028)
        for j,(r0,r1) in enumerate([(0,22),(22,48),(48,R)]):
            out.append((cols[i%len(cols)], clean([band.intersection(Point(0,0).buffer(r1).difference(Point(0,0).buffer(r0)))], INNER), 'base'))
    return out+rim()
def v_halo():
    out=[]; rings=[(0,10,'lavender'),(10,22,'yellow'),(22,38,'lavender'),(38,52,'pink'),(52,R,'yellow')]
    for r0,r1,c in rings:
        for k in range(8):
            out.append((c, clean([wedge(k*math.pi/4+0.2, (k+1)*math.pi/4+0.2, r0, r1)], INNER), 'base'))
    return out+rim('lavender')
def v_harlequin():
    out=[]; s=17; cols=['lavender','yellow','pink','yellow']
    for i in range(-8,9):
        for j in range(-8,9):
            cx,cy=i*s/2*1.0, j*s*0.75+ (s*0.375 if i%2 else 0)
            d=Polygon([(cx,cy+s*0.75/1),(cx+s/2,cy),(cx,cy-s*0.75/1),(cx-s/2,cy)])
            # tile plane with diamonds: use a skewed lattice
    out=[]
    w,h=17,24
    for i in range(-10,11):
        for j in range(-10,11):
            cx=(i+j)*w/2; cy=(i-j)*h/2
            d=Polygon([(cx,cy+h/2),(cx+w/2,cy),(cx,cy-h/2),(cx-w/2,cy)])
            c=cols[(i%2)*2 + (j%2)]
            out.append((c, clean([d], INNER, 4), 'base'))
    # tiny gold diamonds raised at lattice vertices
    acc=[]
    for i in range(-10,11):
        for j in range(-10,11):
            cx=(i+j)*w/2+w/2; cy=(i-j)*h/2
            g=Polygon([(cx,cy+2.2),(cx+1.6,cy),(cx,cy-2.2),(cx-1.6,cy)])
            if INNER.buffer(-2).contains(g): acc.append(g)
    return out+[('gold', unary_union(acc), 'raise')]+rim()
def v_frame():
    out=[]; cols=['yellow','pink','blue','lavender']
    n=8; da=2*math.pi/n
    nb=n*3; db=2*math.pi/nb
    bands=[spiral_band(i*db, db, 0.012) for i in range(nb)]
    for k in range(n):
        for r0,r1 in [(9,30),(30,R)]:
            w=wedge(k*da, (k+1)*da, r0, r1, 40)
            for i,b in enumerate(bands):
                out.append((cols[i%4], clean([b.intersection(w)], INNER, 4), 'base'))
    # raised yellow spokes like the flowstar seam lines, segmented
    sp=[]
    for k in range(n):
        a=k*da
        for r0,r1 in [(10,28),(31,R)]:
            sp.append(LineString([(r0*math.cos(a),r0*math.sin(a)),(r1*math.cos(a),r1*math.sin(a))]).buffer(1.2, cap_style=1))
    hub=Point(0,0).buffer(7.5).difference(Point(0,0).buffer(4.5))
    acc=unary_union(sp).intersection(INNER.buffer(-0.5))
    return out+[('gold',acc,'raise'),('white',hub,'base')]+rim('yellow')
def v_jester():
    out=[]
    # bicolor body split along the vertical, like a jester collar
    left=box(-200,-200,0,200); right=box(0,-200,200,200)
    for half,c in [(left,'lavender'),(right,'yellow')]:
        for k in range(8):
            for r0,r1 in [(0,26),(26,R)]:
                out.append((c, clean([wedge(k*math.pi/4,(k+1)*math.pi/4,r0,r1).intersection(half)], INNER), 'base'))
    # pink diamond accents raised
    acc=[Polygon([(x,y+7),(x+4.5,y),(x,y-7),(x-4.5,y)]) for x,y in [(-22,14),(22,14),(-22,-16),(22,-16),(0,0)]]
    # hanging jester points below the bottom edge, each with a bell hole
    flaps=[]; holes=[]
    miny=OV.bounds[1]
    xs=np.linspace(-48,48,5)
    for i,x in enumerate(xs):
        # find bottom edge y at x
        ln=LineString([(x,-200),(x,0)]).intersection(OV)
        yb=min(c[1] for g in getattr(ln,'geoms',[ln]) for c in g.coords) if not ln.is_empty else miny
        tri=Polygon([(x-11,yb+6),(x+11,yb+6),(x,yb-28)])
        hole=Point(x,yb-20).buffer(1.4)
        flaps.append((['pink','lavender','yellow'][i%3], tri.difference(OV.buffer(GAP)).difference(hole).buffer(-GAP/2), 'base'))
    return out+flaps+[('pink',unary_union(acc),'raise')]+rim('yellow')
def v_candy():
    out=[]
    # two interleaved archimedean spiral ribbons, chopped into short flexible segments
    def arch(phase, width, col):
        segs=[]
        b=4.0  # mm per radian
        th=np.linspace(0.6, R/b+0.5, 900)
        for t0 in np.arange(0.6, th[-1], 0.9):
            t=np.linspace(t0, t0+0.85, 20)
            L=[(b*tt*math.cos(tt+phase), b*tt*math.sin(tt+phase)) for tt in t]
            segs.append(LineString(L).buffer(width/2, cap_style=2))
        return (col, clean(segs, INNER, 3), 'base')
    out.append(arch(0, 11.5, 'pink'))
    out.append(arch(math.pi, 11.5, 'yellow'))
    out.append(('white', Point(0,0).buffer(5), 'base'))
    return out+rim('lavender')
def v_scales():
    out=[]; cols=['yellow','pink','blue','lavender']
    s=10.5
    acc=[]
    for i in range(-14,15):
        for j in range(-14,15):
            cx=i*s+(s/2 if j%2 else 0); cy=j*s*0.866
            st=star(cx,cy,6.6,3.3,5,90 + (36 if (i+j)%2 else 0))
            if st.intersects(INNER):
                pc=st.intersection(INNER)
                if pc.area>12:
                    out.append((cols[(i+2*j)%4], pc, 'base'))
                    if INNER.contains(Point(cx,cy).buffer(1.2)): acc.append(Point(cx,cy).buffer(1.1))
    return out+[('white',unary_union(acc),'raise')]+rim('yellow')
def v_moon():
    out=[]
    for k in range(10):
        for r0,r1 in [(0,24),(24,46),(46,R)]:
            c=['lavender','lavender','pink'][[0,24,46].index(r0)] if k%2==0 else ['lavender','pink','lavender'][[0,24,46].index(r0)]
            out.append((c, clean([wedge(k*2*math.pi/10,(k+1)*2*math.pi/10,r0,r1)], INNER), 'base'))
    moon=Point(0,2).buffer(17).difference(Point(7,7).buffer(14.5))
    stars=[star(x,y,r) for x,y,r in [(20,22,5.5),(-24,18,4),(26,-14,4.5),(-18,-24,5),(4,-30,3.5),(-34,-4,3.5),(36,6,3.5)]]
    stars=[s for s in stars if INNER.buffer(-1).contains(s)]
    gem=[]
    cl=OV.buffer(-RIM_W/2, join_style=2).exterior
    for i in range(24):
        p=cl.interpolate(i*cl.length/24); gem.append(p.buffer(2.6).difference(p.buffer(1.6)))
    return out+[('gold',moon,'raise'),('gold',unary_union(stars),'raise')]+rim('yellow',holes=True)+[('gold',unary_union(gem).intersection(OV),'raise')]

VARIANTS=[('01_pinwheel_spiral','Pinwheel Spiral',v_pinwheel,'Side A of the flowstar: 18 twisted stripes in yellow / pink / blue / lavender, split into three rings so it bends over the cup.'),
 ('02_halo_bullseye','Halo Bullseye',v_halo,'Side B: concentric lavender / yellow / pink halo rings, cut on the same 8 spokes as the flowstar seams.'),
 ('03_sugar_harlequin','Sugar Harlequin',v_harlequin,'Classic jester diamonds in lavender / yellow / pink with tiny raised gold diamonds at every point.'),
 ('04_flowstar_frame','Flowstar Frame',v_frame,'A mini flowstar: 8 raised gold spokes, white hub ring and pinwheel stripes in each panel.'),
 ('05_jester_points','Jester Points + Bells',v_jester,'Jester-collar bicolor body (lavender | yellow) with 5 hanging points that each take a jingle bell.'),
 ('06_candy_swirl','Candy Swirl Pierrot',v_candy,'Lollipop double spiral (pink + yellow) in short segments; reads like a spinning poi trail.'),
 ('07_star_scale_mail','Star Scale Mail',v_scales,'The most fabric-like option: ~50 tiny 5-point stars on tulle with raised white centers. Drapes like sequins.'),
 ('08_moonlight_ringmaster','Moonlight Ringmaster',v_moon,'Lavender / pink sunburst, raised gold crescent + stars, and 24 gold settings on the rim for flatback rhinestones.')]

def to_mesh(geom, z0, z1):
    ms=[]
    for p in polys(geom):
        if p.area<0.5: continue
        m=trimesh.creation.extrude_polygon(p.simplify(0.05), z1-z0); m.apply_translation([0,0,z0]); ms.append(m)
    return trimesh.util.concatenate(ms) if ms else None

def build(fn):
    parts=fn(); bycol={}
    for c,g,kind in parts:
        g = unary_union(g) if isinstance(g,list) else g
        bycol.setdefault((c,kind),[]).append(g)
    return {k:unary_union(v) for k,v in bycol.items()}

def draw(ax, layers, mirror=False, title=None):
    ax.set_aspect('equal'); ax.axis('off')
    tulle=P.buffer(10, join_style=1)
    def add(g, fc, ec='#00000030', lw=0.3, ls='-', fill=True, z=1):
        for p in polys(g):
            if mirror: p=affinity.scale(p,-1,1,origin=(0,0))
            verts=list(p.exterior.coords); codes=[MPath.MOVETO]+[MPath.LINETO]*(len(verts)-2)+[MPath.CLOSEPOLY]
            for h in p.interiors:
                hv=list(h.coords); verts+=hv; codes+=[MPath.MOVETO]+[MPath.LINETO]*(len(hv)-2)+[MPath.CLOSEPOLY]
            ax.add_patch(PathPatch(MPath(verts,codes), fc=fc if fill else 'none', ec=ec, lw=lw, ls=ls, zorder=z))
    add(tulle,'#f3eef8','#9a8fb0',0.8,'--',True,0)
    add(P,'#f5a43a',None,0,'-',True,0.5)  # orange top peeking = shows coverage
    for (c,kind),g in sorted(layers.items(), key=lambda kv: kv[0][1]=='raise'):
        add(g, C[c], '#5a4a7055' if kind=='base' else '#7a5a10', 0.35 if kind=='base' else 0.6, '-', True, 2 if kind=='base' else 3)
    b=tulle.bounds; ax.set_xlim(b[0]-2 if not mirror else -b[2]-2, b[2]+2 if not mirror else -b[0]+2); ax.set_ylim(min(b[1],-115)-2,b[3]+2)
    if title: ax.set_title(title, fontsize=11, color='#5b3f86', fontweight='bold')

os.makedirs('out', exist_ok=True)
fig, axs = plt.subplots(2,4, figsize=(20,11.5)); fig.patch.set_facecolor('#fbf7ff')
for ax,(slug,name,fn,desc) in zip(axs.flat, VARIANTS):
    layers=build(fn)
    d=f'out/{slug}'; os.makedirs(d, exist_ok=True)
    scene_l=[]; 
    for side,mx in [('LEFT',1),('RIGHT',-1)]:
        for (c,kind),g in layers.items():
            z0,z1 = (0,BASE_TOP) if kind=='base' else (BASE_TOP-0.01, RAISE)
            m=to_mesh(g,z0,z1)
            if m is None: continue
            if mx==-1:
                m.apply_scale([-1,1,1]); m.invert()
            m.export(f'{d}/{slug}_{side}_{c}{"_raised" if kind=="raise" else ""}.stl')
    # 2D cut + paper-test outline
    tl=P.buffer(10, join_style=1)
    def svgpath(g):
        s=''
        for p in polys(g):
            for ring in [p.exterior,*p.interiors]:
                cs=list(ring.coords); s+='M'+' L'.join(f'{x:.2f},{-y:.2f}' for x,y in cs)+' Z '
        return s
    bx=tl.bounds; W=bx[2]-bx[0]; H=bx[3]-bx[1]
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W+10:.1f}mm" height="{H+10:.1f}mm" viewBox="{bx[0]-5:.1f} {-bx[3]-5:.1f} {W+10:.1f} {H+10:.1f}">'
    svg+=f'<path d="{svgpath(tl)}" fill="none" stroke="#999" stroke-dasharray="3 2" stroke-width="0.3"/><path d="{svgpath(P)}" fill="none" stroke="#f08a00" stroke-width="0.4"/>'
    for (c,kind),g in layers.items(): svg+=f'<path d="{svgpath(g)}" fill="{C[c]}" stroke="#333" stroke-width="0.15" fill-rule="evenodd"/>'
    svg+='</svg>'; open(f'{d}/{slug}_LEFT_1to1_paper_test.svg','w').write(svg)
    draw(ax, layers, title=name)
    f2,a2=plt.subplots(1,2,figsize=(10,5.2)); f2.patch.set_facecolor('#fbf7ff')
    draw(a2[0],layers,False,'left cup'); draw(a2[1],layers,True,'right cup (mirrored)')
    f2.suptitle(name, color='#5b3f86', fontsize=15, fontweight='bold'); f2.savefig(f'{d}/{slug}_preview.png',dpi=110,bbox_inches='tight'); plt.close(f2)
    tiles=sum(len(polys(g)) for g in layers.values())
    print(slug, 'pieces:',tiles, 'colors:', sorted({c for c,_ in layers}))
fig.suptitle('Flowstar 025 Jester Overlays  ·  8 printable variants for the star top', fontsize=18, color='#5b3f86', fontweight='bold')
fig.text(0.5,0.015,'orange = your cup showing through · dashed = tulle cut line (sew here) · outlined gold/white = raised accents', ha='center', color='#6d6280')
fig.savefig('out/ALL_8_VARIANTS.png', dpi=110, bbox_inches='tight')
print('cup bbox mm', [round(v,1) for v in P.bounds])
