import os
exec(open('harlequin_build.py').read().split("# ---------- 1) print-ready")[0])
import manifold3d as mf
# ---- perfect symmetric 8-point star, sized from your top (measured from the trace) ----
R_OUT=float(os.environ.get('R_OUT',73.0))     # centre -> point tip (mm)   => 146 mm tip-to-tip
R_IN =float(os.environ.get('R_IN',59.0))      # centre -> inner corner (mm)
TIP_R=1.5                                     # soft rounding on the tips (sewn tips are never razor sharp)
MOCK_ROT=-4.4                                 # your photo is rotated ~4 deg; only used for the mockup
def ideal_star():
    pts=[((R_OUT if k%2==0 else R_IN)*math.cos(math.radians(k*22.5)),(R_OUT if k%2==0 else R_IN)*math.sin(math.radians(k*22.5))) for k in range(16)]
    return Polygon(pts)
STAR=ideal_star()
P=STAR.buffer(-TIP_R,join_style=2).buffer(TIP_R,join_style=1)
OV=P.buffer(-1.5,join_style=2)
from shapely.geometry import MultiLineString
OUT='harlequin_lace'; os.makedirs(OUT,exist_ok=True)
LW=0.8; LH=0.3
W_,H_=20.0,28.0                       # diamond cell size
COLS=['lavender','yellow','pink','yellow']
STONE_W=float(os.environ.get('STONE_W',5.0))   # rhombus flatback, short tip-to-tip (mm)
STONE_H=float(os.environ.get('STONE_H',8.0))   # long tip-to-tip (mm)
CLEAR=0.3                                      # gap all round so the stone drops in
BEZEL=0.8                                      # rim wall width
def rhomb(cx,cy,wd,ht): return Polygon([(cx,cy+ht/2),(cx+wd/2,cy),(cx,cy-ht/2),(cx-wd/2,cy)])
def setting(cx,cy):
    sock=rhomb(cx,cy,STONE_W+2*CLEAR,STONE_H+2*CLEAR*STONE_H/STONE_W)
    outer=sock.buffer(BEZEL,join_style=2,mitre_limit=3)
    return sock,outer
C.update(dict(lavender='#C3A6EE', yellow='#FFE98C', pink='#F6ADCB', gold='#D8AA45', floor='#E9D58A'))

def line(pts,wd=LW): return LineString(pts).buffer(wd/2,cap_style=1,resolution=6)
def ring(cx,cy,r,wd=LW): return Point(cx,cy).buffer(r+wd/2,resolution=24).difference(Point(cx,cy).buffer(r-wd/2,resolution=24))
def dot(cx,cy,r): return Point(cx,cy).buffer(r,resolution=12)
def ellipse_ring(cx,cy,a,b,th,wd=LW):
    e=affinity.rotate(affinity.scale(Point(0,0).buffer(1,resolution=24),a,b),th,origin=(0,0),use_radians=True)
    e=affinity.translate(e,cx,cy); return e.buffer(wd/2).difference(e.buffer(-wd/2))
def diamond(cx,cy,s=1.0): return Polygon([(cx,cy+H_/2*s),(cx+W_/2*s,cy),(cx,cy-H_/2*s),(cx-W_/2*s,cy)])

def cell(cx,cy,kind):
    V=[(cx,cy+H_/2),(cx+W_/2,cy),(cx,cy-H_/2),(cx-W_/2,cy)]
    M=[((V[i][0]+V[(i+1)%4][0])/2,(V[i][1]+V[(i+1)%4][1])/2) for i in range(4)]
    inner=diamond(cx,cy).buffer(-2.4,join_style=2)
    parts=[inner.exterior.buffer(0.35+0.0,cap_style=1)]                     # fine inner frame (0.7)
    if kind=='lavender':          # ROSA: ring, 8 spokes, 4 leaf petals with veins, picots
        r=2.4; parts+= [ring(cx,cy,r), dot(cx,cy,0.9)]
        parts+=[line([(cx,cy),(cx+r*math.cos(t),cy+r*math.sin(t))],0.6) for t in (math.pi/4,3*math.pi/4,5*math.pi/4,7*math.pi/4)]
        for p in V: 
            d=math.hypot(p[0]-cx,p[1]-cy); ux,uy=(p[0]-cx)/d,(p[1]-cy)/d
            parts.append(line([(cx+ux*r,cy+uy*r),p],0.7))
        for p in V:
            d=math.hypot(p[0]-cx,p[1]-cy); ux,uy=(p[0]-cx)/d,(p[1]-cy)/d; L=min(3.0,(d-r-2.6)/2)
            parts.append(ellipse_ring(cx+ux*(r+L),cy+uy*(r+L),L,1.35,math.atan2(uy,ux),0.7))
    elif kind=='pink':            # STELLA: scalloped ring of 8 loops, centre ring + bars, spokes to points
        r=3.3; parts+= [ring(cx,cy,r,0.7), ring(cx,cy,1.1,0.7)]
        for k in range(8):
            t=k*math.pi/4+math.pi/8; parts.append(ring(cx+r*math.cos(t),cy+r*math.sin(t),1.05,0.6))
        for k in range(4):
            t=k*math.pi/2; parts.append(line([(cx+1.1*math.cos(t),cy+1.1*math.sin(t)),(cx+r*math.cos(t),cy+r*math.sin(t))],0.6))
        for p in V:
            d=math.hypot(p[0]-cx,p[1]-cy); ux,uy=(p[0]-cx)/d,(p[1]-cy)/d
            parts.append(line([(cx+ux*(r+1.0),cy+uy*(r+1.0)),p],0.7))
    else:                         # FIORE: open window, small quatrefoil flower on 4 slender bars
        parts=[]
        for k in range(4):
            t=k*math.pi/2+math.pi/4; parts.append(ring(cx+1.55*math.cos(t),cy+1.55*math.sin(t),1.25,0.6))
        parts.append(dot(cx,cy,0.75))
        for p in V:
            d=math.hypot(p[0]-cx,p[1]-cy); ux,uy=(p[0]-cx)/d,(p[1]-cy)/d
            parts.append(line([(cx+ux*1.4,cy+uy*1.4),p],0.6)); parts.append(dot(cx+ux*d*0.62,cy+uy*d*0.62,0.6))
    return unary_union(parts)

_HEX=None
def honeycomb(a=1.15,wd=0.45,ext=240):
    global _HEX
    if _HEX is None:
        segs=set(); dx=1.5*a; dy=math.sqrt(3)*a
        for i in range(int(-ext/dx),int(ext/dx)+1):
            for j in range(int(-ext/dy),int(ext/dy)+1):
                cx=i*dx; cy=j*dy+(dy/2 if i%2 else 0)
                pts=[(round(cx+a*math.cos(k*math.pi/3),3),round(cy+a*math.sin(k*math.pi/3),3)) for k in range(6)]
                for k in range(6):
                    e=tuple(sorted([pts[k],pts[(k+1)%6]])); segs.add(e)
        _HEX=MultiLineString([list(e) for e in segs]).buffer(wd/2,cap_style=1,resolution=3)
        print('honeycomb valid',_HEX.is_valid,_HEX.area)
    return _HEX
def lace(region_outer, swatch=False, origin=(0,0), shift=(0,0), extra_gold=None, cut=None, colorfn=None):
    rim_in = region_outer.buffer(-4.8,join_style=2) if not swatch else region_outer
    clip   = rim_in.buffer(0.3)
    groups={'yellow':[], 'pink':[], 'lavender':[], 'gold':[]}
    cord=[]; pearls=[]
    _N=globals().get('LAT_N',10)
    for i in range(-_N,_N+1):
        for j in range(-_N,_N+1):
            cx=(i+j)*W_/2+origin[0]; cy=(i-j)*H_/2+origin[1]
            d=diamond(cx,cy)
            if not d.intersects(rim_in): continue
            I,J=i+shift[0],j+shift[1]
            k=('lavender' if I%2==0 else 'pink') if I%2==J%2 else 'yellow'
            kind,col=colorfn(I,J,k) if colorfn else (k,k)
            motif=cell(cx,cy,kind).intersection(clip)
            groups[col].append(motif)
            if kind!='yellow':
                reg=d.buffer(-0.3,join_style=2).intersection(clip).difference(motif.buffer(-0.05))
                groups[col].append(honeycomb().intersection(reg))
            cord.append(list(d.exterior.coords))
            vx,vy=cx+W_/2,cy
            if rim_in.buffer(-0.3).contains(setting(vx,vy)[1]): pearls.append((vx,vy))
    # gold cordonnet (diamond outlines, 1.0 wide) + pearls at the crossings
    groups['gold'].append(MultiLineString(cord).buffer(0.45,cap_style=2,join_style=2).intersection(clip))
    if not swatch:
        # picot-scallop lace edge: inner cord, chain of loops, picot on every loop
        groups['gold'].append(rim_in.exterior.buffer(0.5))
        c0=region_outer.buffer(-2.9,join_style=2,mitre_limit=10)
        V=list(c0.exterior.coords)[:-1]
        if len(V)!=16: V=list(c0.simplify(globals().get('EDGE_SIMP',0.05)).exterior.coords)[:-1]
        for a_,b_ in zip(V,V[1:]+V[:1]):
            el=math.hypot(b_[0]-a_[0],b_[1]-a_[1]); n=max(1,round(el/4.0))
            ex,ey=(b_[0]-a_[0])/el,(b_[1]-a_[1])/el
            for k in range(n):
                px,py=a_[0]+ex*el*k/n, a_[1]+ey*el*k/n
                groups['gold'].append(ring(px,py,1.9,0.7))
                if k==0:   # corner loop: picot along the bisector, pointing outward from the centre
                    m=math.hypot(px,py); ox,oy=px/m,py/m
                else:
                    ox,oy=ey,-ex
                    if region_outer.buffer(-2.9).contains(Point(px+ox*3,py+oy*3)): ox,oy=-ox,-oy
                groups['gold'].append(dot(px+ox*2.7,py+oy*2.7,0.6))
    if extra_gold is not None: groups['gold'].append(extra_gold)
    out={k:unary_union(v) for k,v in groups.items()}
    if cut is not None:
        for k in out: out[k]=out[k].difference(cut)
    # rhinestone settings at every lattice crossing: clear the pocket, add a glue floor + gold bezel rim
    socks=unary_union([setting(x,y)[0] for x,y in pearls]); outers=unary_union([setting(x,y)[1] for x,y in pearls])
    for k in out: out[k]=out[k].difference(outers)
    out['floor']=socks.buffer(0.05)
    out['gold']=unary_union([out['gold'],outers.difference(socks)])
    global SOCKETS; SOCKETS=[(x,y) for x,y in pearls]
    # keep only lace that is physically connected to the main piece (nothing loose)
    allg=unary_union(list(out.values())); main=max(polys(allg),key=lambda q:q.area)
    for k in out:
        out[k]=unary_union([q for q in polys(out[k]) if q.intersects(main.buffer(-0.05))])
    return out
# heights: colour by layer height (single extruder). yellow lace 0-0.6, pink 0-0.9, lavender 0-1.2, gold cord/edge 0-1.5
Z={'floor':0.6,'yellow':0.6,'pink':0.9,'lavender':1.2,'gold':1.5}

def mf_layer(g,z0,z1,mirror):
    rings=[]
    for p in polys(g.simplify(0.02)):
        for r in [p.exterior,*p.interiors]:
            c=np.array(r.coords)[:-1]
            if mirror: c[:,0]*=-1
            rings.append(c)
    if not rings: return None
    return mf.Manifold.extrude(mf.CrossSection(rings,mf.FillRule.EvenOdd),z1-z0).translate((0,0,z0))
def export(G,prefix,mirror=False):
    os.makedirs(os.path.dirname(prefix),exist_ok=True)
    U=None
    for k,g in G.items():
        m=mf_layer(g,0,Z[k],mirror)
        if m is None: continue
        U=m if U is None else U+m
    me=U.to_mesh(); M=trimesh.Trimesh(np.array(me.vert_properties)[:,:3],np.array(me.tri_verts)); M.export(prefix+'.stl')
    print(os.path.basename(prefix),'tris',len(M.faces),'~%.1f g'%(M.volume/1000*1.21)); return M

G=lace(OV); CUP_SOCKETS=list(SOCKETS)
# connectivity check: lace must be one piece
allg=unary_union(list(G.values())); print('separate pieces:',len(polys(allg)), 'areas of small:',sorted(round(p.area,1) for p in polys(allg))[:5])
if not os.environ.get('PREVONLY'):
    export(G,f'{OUT}/cup/harlequin_lace_cup_PRINT_x2')
    sw=box(-30,-30,30,30); Gs=lace(sw,swatch=True); export(Gs,f'{OUT}/test_swatch/harlequin_lace_swatch_60mm')

# ---------- previews ----------
from matplotlib.colors import to_rgb
def lighten(c,f): r,g,b=to_rgb(c); return (r+(1-r)*f,g+(1-g)*f,b+(1-b)*f)
def darken(c,f): r,g,b=to_rgb(c); return (r*f,g*f,b*f)
def patch(ax,g,f,fc,z,alpha=1):
    for p in polys(g):
        verts=[];codes=[]
        for r in [p.exterior,*p.interiors]:
            v=[f(x,y) for x,y in r.coords]; verts+=v; codes+=[MPath.MOVETO]+[MPath.LINETO]*(len(v)-2)+[MPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MPath(verts,codes),fc=fc,ec='none',zorder=z,alpha=alpha))
def render(ax,G,f=lambda x,y:(x,y),s=1.0,stones=True,socks=None):
    for k in ['floor','yellow','pink','lavender','gold']:
        g=G[k]; z=Z[k]*10
        patch(ax,affinity.translate(g,0.35*s,-0.45*s),f,'#1a1020',z,0.35)
        patch(ax,g,f,darken(C[k],0.8),z+0.1)
        patch(ax,affinity.translate(g.buffer(-0.18),-0.08,0.1),f,C[k],z+0.2)
        patch(ax,affinity.translate(g.buffer(-0.3),-0.15,0.2),f,lighten(C[k],0.45),z+0.3,0.7)
    if stones:
        for x,y in (socks or []):
            st=rhomb(x,y,STONE_W,STONE_H)
            patch(ax,affinity.translate(st,0.35*s,-0.45*s),f,'#1a1020',40,0.35)
            patch(ax,st,f,'#d9d2f2',41)
            V=list(st.exterior.coords)[:4]; ctr=(x,y)
            facet=[('#ffffff',0.9),('#b9a8e8',0.9),('#f4d9ff',0.85),('#9fd8f0',0.8)]
            for i in range(4):
                tri=Polygon([ctr,V[i],V[(i+1)%4]]).buffer(-0.12)
                patch(ax,tri,f,facet[i][0],42,facet[i][1])
            patch(ax,rhomb(x,y,STONE_W*0.38,STONE_H*0.38),f,'#ffffff',43,0.9)
fig,axs=plt.subplots(1,3,figsize=(22,7.8),gridspec_kw=dict(width_ratios=[1.1,1,1])); fig.patch.set_facecolor('#fbf7ff')
ax=axs[0]; ax.set_aspect('equal'); ax.axis('off')
patch(ax,P.buffer(5),lambda x,y:(x,y),'#2c2233',0); render(ax,G,socks=CUP_SOCKETS); b=P.bounds; ax.set_xlim(b[0]-6,b[2]+6); ax.set_ylim(b[1]-6,b[3]+6)
ax.set_title(f'Symmetric star, {2*R_OUT:g} mm tip-to-tip · {len(CUP_SOCKETS)} rhinestones',color='#5b3f86',fontsize=14,fontweight='bold')
ax=axs[1]; ax.set_aspect('equal'); ax.axis('off')
patch(ax,box(-60,-60,60,60),lambda x,y:(x,y),'#2c2233',0); render(ax,G,stones=False); ax.set_xlim(-22,22); ax.set_ylim(-22,22)
ax.set_title(f'Close-up, 44 mm: empty {STONE_W:g}x{STONE_H:g} mm rhinestone settings',color='#5b3f86',fontsize=14,fontweight='bold')
ax=axs[2]; ax.imshow(cv2.cvtColor(recolor_top(img),cv2.COLOR_BGR2RGB)); ax.axis('off')
import shapely
def rotG(G): return {k:affinity.rotate(v,MOCK_ROT,origin=(0,0)) for k,v in G.items()}
def rotS(S): return [affinity.rotate(Point(x,y),MOCK_ROT,origin=(0,0)).coords[0] for x,y in S]
render(ax,rotG(G),mm_to_img_left,2.2,socks=rotS(CUP_SOCKETS)); render(ax,rotG(G),mm_to_img_right,2.2,socks=rotS(CUP_SOCKETS)); ax.set_xlim(150,960); ax.set_ylim(1300,700)
ax.set_title('On your top (cups color-stripped)',color='#5b3f86',fontsize=14,fontweight='bold')
fig.savefig(f'{OUT}/PREVIEW_harlequin_lace.png',dpi=130,bbox_inches='tight')
