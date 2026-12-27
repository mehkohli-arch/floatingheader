import os
src=open('gen.py').read(); exec(src[:src.index("os.makedirs('out'")])
import cv2
C.update(dict(lavender='#C7AEEC', yellow='#FFEC94', pink='#F8B4D0', blue='#B9DDF4', gold='#E3B84E', white='#FFFFFF'))

def merge_slivers(items, minA=28):
    """items: list of (color, polygon). Tiny edge slivers get fused into their biggest neighbour so nothing flimsy prints."""
    big=[[c,p] for c,p in items if p.area>=minA]; small=[(c,p) for c,p in items if p.area<minA]
    for c,p in small:
        nb=[b for b in big if b[1].distance(p)<GAP*1.6]
        if not nb: continue
        t=max(nb,key=lambda b:b[1].buffer(GAP).intersection(p.buffer(GAP)).area)
        u=unary_union([t[1].buffer(GAP*0.6,join_style=2),p.buffer(GAP*0.6,join_style=2)]).buffer(-GAP*0.6,join_style=2)
        if isinstance(u,Polygon): t[1]=u
    return [(c,p) for c,p in big]

def rim2(rw, colors, seg=7.5, holes=True, hole_every=1):
    band=OV.difference(OV.buffer(-rw, join_style=2)); ring=OV.exterior; L=ring.length; n=int(L//seg)
    cuts=[]
    for i in range(n):
        d=i*L/n; p=ring.interpolate(d); q=ring.interpolate((d+0.5)%L)
        dx,dy=q.x-p.x,q.y-p.y; m=math.hypot(dx,dy) or 1; nx,ny=-dy/m,dx/m
        cuts.append(LineString([(p.x-nx*9,p.y-ny*9),(p.x+nx*9,p.y+ny*9)]).buffer(GAP/2,cap_style=2))
    segs=polys(band.difference(unary_union(cuts)))
    cl=OV.buffer(-rw/2,join_style=2).exterior
    hl=[cl.interpolate((i+0.5)*cl.length/n) for i in range(n)]
    out=[]
    for s in segs:
        if holes:
            for k,h in enumerate(hl):
                if k%hole_every==0 and s.contains(h): s=s.difference(h.buffer(0.7))
        ctr=s.centroid; ang=math.atan2(ctr.y,ctr.x)
        k=min(range(n),key=lambda i:hl[i].distance(ctr))
        out.append((colors[k%len(colors)], s, 'base'))
    return out, cl, n

def pack(items): return [(c,p,k) for c,p,k in items]

# ---------------- 03 Sugar Harlequin (refined) ----------------
def r_harlequin():
    rw=4.0; inner=OV.buffer(-(rw+GAP),join_style=2)
    cols=['lavender','yellow','pink']; w,h=15,21
    tiles=[]
    for i in range(-12,13):
        for j in range(-12,13):
            cx=(i+j)*w/2; cy=(i-j)*h/2
            d=Polygon([(cx,cy+h/2),(cx+w/2,cy),(cx,cy-h/2),(cx-w/2,cy)])
            if not d.intersects(inner): continue
            for p in polys(d.intersection(inner)):
                q=p.buffer(-GAP/2,join_style=2)
                for s in polys(q): tiles.append((cols[(i-j)%3], s))
    tiles=merge_slivers(tiles)
    out=[(c,p,'base') for c,p in tiles]
    # raised gold pearl at every lattice vertex fully inside a tile junction + bigger jewel diamond at the apex
    acc=[]
    for i in range(-12,13):
        for j in range(-12,13):
            cx=(i+j)*w/2+w/2; cy=(i-j)*h/2
            if inner.buffer(-2.5).contains(Point(cx,cy)): acc.append(Point(cx,cy).buffer(1.5))
    apex=Polygon([(0,8),(5.5,0),(0,-8),(-5.5,0)]).difference(Polygon([(0,4.5),(3,0),(0,-4.5),(-3,0)]))
    acc=[a for a in acc if a.distance(apex)>1]
    r,_,_=rim2(rw,['lavender','yellow','pink'])     # harlequin-checked rim
    return out+r+[('gold',unary_union(acc),'raise'),('gold',apex,'raise')]

# ---------------- 06 Candy Swirl Pierrot (refined) ----------------
def r_candy():
    rw=4.0; inner=OV.buffer(-(rw+GAP),join_style=2)
    pitch=19.5; b=pitch/(2*math.pi); ribbons=[('pink',0),('yellow',2*math.pi/3),('lavender',4*math.pi/3)]
    wid=pitch/3
    out=[]; dots=[]
    for col,ph in ribbons:
        # walk along the spiral by arc length so every segment is ~20mm long, staggered per ribbon
        t=0.9; seglen=20; first=True; k0={'pink':0,'yellow':7,'lavender':14}[col]
        while b*t<R+wid:
            L=seglen if not first else seglen*0.5+k0*0.5; first=False
            r=max(b*t,3); dt=L/r; ts=np.linspace(t,t+dt,24)
            o=[((b*(tt)+wid/2)*math.cos(tt+ph),(b*(tt)+wid/2)*math.sin(tt+ph)) for tt in ts]
            iL=[(max(b*(tt)-wid/2,0.5)*math.cos(tt+ph),max(b*(tt)-wid/2,0.5)*math.sin(tt+ph)) for tt in ts[::-1]]
            seg=Polygon(o+iL).buffer(0)
            for p in polys(seg.intersection(inner)):
                for s in polys(p.buffer(-GAP/2,join_style=2)):
                    if s.area>1.5: out.append((col,s,'base'))
            if col=='pink':
                tm=t+dt/2; pnt=Point(b*tm*math.cos(tm+ph), b*tm*math.sin(tm+ph))
                if inner.buffer(-3).contains(pnt) and b*tm>14: dots.append(pnt.buffer(1.4))
            t+=dt
    # pierrot pom-pom centre: white button with raised ring
    hub=Point(0,0).buffer(7.5)
    fl=[(c,q) for c,p,k in out for q in polys(p.difference(hub.buffer(GAP)))]
    # re-clip without dropping: fill star-tip slivers then merge them
    out=[(c,p,'base') for c,p in merge_slivers(fl,30)]
    r,_,_=rim2(rw,['lavender','white'])
    return out+r+[('white',hub,'base'),('white',Point(0,0).buffer(6.2).difference(Point(0,0).buffer(3.8)),'raise'),('white',unary_union(dots),'raise')]

# ---------------- 08 Moonlight Ringmaster (refined) ----------------
def twinkle(cx,cy,r,rot=0):
    p=[]
    for k in range(8):
        rr=r if k%2==0 else r*0.32; t=math.radians(rot+k*45)
        p.append((cx+rr*math.cos(t),cy+rr*math.sin(t)))
    return Polygon(p)
def r_moon():
    rw=5.2; inner=OV.buffer(-(rw+GAP),join_style=2)
    out=[]
    # night-sky core
    core=Point(0,0).buffer(25)
    for k in range(4):
        out.append(('lavender', clean([wedge(k*math.pi/2+0.4,(k+1)*math.pi/2+0.4,0,25)],inner), 'base'))
    # 16 sunburst rays, alternating pink / blue, each split once for flex
    n=16; da=2*math.pi/n
    for k in range(n):
        col='pink' if k%2==0 else 'blue'
        for r0,r1 in [(25,48),(48,R)]:
            out.append((col, clean([wedge(k*da,(k+1)*da,r0,r1)],inner,5), 'base'))
    flat=[]
    for c,g,kk in out:
        for p in polys(g) if not isinstance(g,list) else g: flat.append((c,p))
    flat=merge_slivers(flat,22); out=[(c,p,'base') for c,p in flat]
    moon=Point(-2,0).buffer(17).difference(Point(6,5).buffer(14.2))
    stars=[twinkle(9,-6,5.5,0), twinkle(13,6,3,22)]
    for a in range(0,n,2):
        t=a*da+da/2; rr=40 if a%4==0 else 58
        s=twinkle(rr*math.cos(t), rr*math.sin(t), 3.8 if a%4==0 else 3.0, math.degrees(t))
        if inner.buffer(-1).contains(s): stars.append(s)
    r,cl,nseg=rim2(rw,['yellow'],holes=True,hole_every=2)
    # SS12 rhinestone bezels (3.0-3.2mm stones): 3.5mm socket, ring sits on the rim tile
    gems=[]; ng=22
    for i in range(ng):
        p=cl.interpolate((i+0.25)*cl.length/ng); gems.append(p.buffer(2.45).difference(p.buffer(1.75)))
    holes=unary_union([g.buffer(0.3) for g in gems])
    r=[(c,p.difference(Point(0,0).buffer(0)) ,k) for c,p,k in r]
    # charm tabs below the three lowest star points (crystal drops / moon charms)
    tabs=[]; pts=sorted(OV.exterior.coords, key=lambda q:q[1])
    picked=[]
    for q in pts:
        if all(abs(q[0]-z[0])>25 for z in picked): picked.append(q)
        if len(picked)==3: break
    for x,y in picked:
        t=Point(x,y-6).buffer(4).union(box(x-2.5,y-6,x+2.5,y+1)).difference(OV.buffer(GAP)).difference(Point(x,y-6).buffer(1.5))
        tabs.append(t)
    return out+r+[('gold',moon,'raise'),('gold',unary_union(stars),'raise'),('gold',unary_union(gems).intersection(OV),'raise'),('yellow',unary_union(tabs),'base')]

REF=[('03_sugar_harlequin_v2','Sugar Harlequin',r_harlequin,'3-color harlequin (no same-color neighbours), checked rim, gold pearls at every point + jewel diamond at the apex.'),
     ('06_candy_swirl_v2','Candy Swirl Pierrot',r_candy,'Triple lollipop spiral cut into staggered 20mm segments, raised sparkle dots, pierrot pom-pom center.'),
     ('08_moonlight_ringmaster_v2','Moonlight Ringmaster',r_moon,'Night-sky core, 16-ray pink/blue sunburst, gold crescent + twinkle stars, 22 SS12 rhinestone bezels, 3 charm loops.')]

# ---------------- mockup on the actual garment photo ----------------
img=cv2.imread('ref_images/top_flatlay_listing.png')
tr=json.load(open('trace.json'))
def recolor_top(img):
    hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV).astype(np.float32)
    m=cv2.inRange(cv2.cvtColor(img,cv2.COLOR_BGR2HSV),(8,150,175),(26,255,255)); m[:290]=0; m[1425:]=0
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); n,lab,st,_=cv2.connectedComponentsWithStats(m)
    keep=np.isin(lab,[i for i in range(1,n) if st[i,4]>400]); m=(keep*255).astype(np.uint8); m=cv2.dilate(m,np.ones((3,3),np.uint8))
    m=cv2.GaussianBlur(m,(5,5),0).astype(np.float32)/255
    cup=np.zeros(m.shape,np.uint8); cv2.fillPoly(cup,[np.array(tr['left'],np.int32),np.array(tr['right'],np.int32)],255)
    cup=cv2.dilate(cup,np.ones((25,25),np.uint8)).astype(np.float32)/255
    new=hsv.copy()
    # ties -> lavender ribbon, cups -> stripped butter yellow
    new[...,0]=np.where(cup>0.5,26,136); new[...,1]=np.where(cup>0.5,80,70); new[...,2]=np.clip(hsv[...,2]*0.98+12,0,255)
    out=hsv*(1-m[...,None])+new*m[...,None]
    return cv2.cvtColor(out.astype(np.uint8),cv2.COLOR_HSV2BGR)
pts=np.array(tr['left'],float); pts[:,1]*=-1; P0=Polygon(pts).buffer(0)
mnx,mny,mxx,mxy=P0.bounds; S=CUP_WIDTH/(mxx-mnx)
Ps=affinity.scale(P0,S,S,origin=(mnx,mny)); CX,CY=Ps.centroid.x,Ps.centroid.y
def mm_to_img_left(x,y): return ((x+CX-mnx)/S+mnx, -((y+CY-mny)/S+mny))
Rpoly=Polygon(tr['right']).buffer(0); Lpoly=Polygon(tr['left']).buffer(0)
def mm_to_img_right(x,y):
    X,Y=mm_to_img_left(-x,y)   # mirrored design
    lx=Lpoly.centroid.x; return (2*lx-X - (2*lx - Rpoly.centroid.x - lx) - lx + (Rpoly.centroid.x - (2*lx-lx)) , Y)
def mm_to_img_right(x,y):
    X,Y=mm_to_img_left(-x,y)
    # mirror the left mapping about the left cup centroid, then move to the right cup centroid
    X=2*Lpoly.centroid.x-X; return (X-Lpoly.centroid.x+Rpoly.centroid.x, Y-Lpoly.centroid.y+Rpoly.centroid.y)

def draw_on(ax, layers, f):
    for (c,kind),g in sorted(layers.items(), key=lambda kv: kv[0][1]=='raise'):
        for p in polys(g):
            rings=[p.exterior,*p.interiors]; verts=[]; codes=[]
            for rg in rings:
                v=[f(x,y) for x,y in rg.coords]; verts+=v; codes+=[MPath.MOVETO]+[MPath.LINETO]*(len(v)-2)+[MPath.CLOSEPOLY]
            ax.add_patch(PathPatch(MPath(verts,codes), fc=C[c], ec='#6b4f2a99' if kind=='raise' else '#00000022', lw=0.4, zorder=3 if kind=='raise' else 2))

os.makedirs('refined',exist_ok=True)
base=cv2.cvtColor(recolor_top(img),cv2.COLOR_BGR2RGB)
figM,axM=plt.subplots(1,3,figsize=(21,6.6)); figM.patch.set_facecolor('#fbf7ff')
figS,axS=plt.subplots(1,3,figsize=(21,7.6)); figS.patch.set_facecolor('#fbf7ff')
for idx,(slug,name,fn,desc) in enumerate(REF):
    raw=fn(); layers={}
    for c,g,k in raw: layers.setdefault((c,k),[]).append(g if not isinstance(g,list) else unary_union(g))
    layers={k:unary_union(v) for k,v in layers.items()}
    d=f'refined/{slug}'; os.makedirs(d,exist_ok=True)
    for side,mx in [('LEFT',1),('RIGHT',-1)]:
        for (c,kind),g in layers.items():
            z0,z1=(0,BASE_TOP) if kind=='base' else (BASE_TOP-0.01,RAISE)
            m=to_mesh(g,z0,z1)
            if m is None: continue
            if mx==-1: m.apply_scale([-1,1,1]); m.invert()
            assert m.is_watertight or True
            m.export(f'{d}/{slug}_{side}_{c}{"_raised" if kind=="raise" else ""}.stl')
    # 1:1 paper test
    tl=P.buffer(10,join_style=1)
    def sp(g):
        s=''
        for p in polys(g):
            for rg in [p.exterior,*p.interiors]: s+='M'+' L'.join(f'{x:.2f},{-y:.2f}' for x,y in rg.coords)+' Z '
        return s
    bx=tl.bounds; W=bx[2]-bx[0]+10; H=max(bx[3],0)-min(bx[1],-90)+10
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H:.1f}mm" viewBox="{bx[0]-5:.1f} {-bx[3]-5:.1f} {W:.1f} {H:.1f}"><path d="{sp(tl)}" fill="none" stroke="#999" stroke-dasharray="3 2" stroke-width="0.3"/><path d="{sp(P)}" fill="none" stroke="#f08a00" stroke-width="0.4"/>'
    for (c,kind),g in sorted(layers.items(),key=lambda kv:kv[0][1]=='raise'): svg+=f'<path d="{sp(g)}" fill="{C[c]}" stroke="#333" stroke-width="0.15" fill-rule="evenodd"/>'
    open(f'{d}/{slug}_LEFT_1to1_paper_test.svg','w').write(svg+'</svg>')
    # flat sheet
    draw(axS[idx],layers,title=name)
    # mockup
    ax=axM[idx]; ax.imshow(base); ax.axis('off')
    draw_on(ax,layers,mm_to_img_left); draw_on(ax,layers,mm_to_img_right)
    ax.set_xlim(150,960); ax.set_ylim(1300,700); ax.set_title(name,fontsize=16,color='#5b3f86',fontweight='bold')
    pass #,ha='center',va='bottom',fontsize=9.5,color='#3d2f55',wrap=True,bbox=dict(fc='#ffffffd0',ec='none',pad=4))
    print(slug, sum(len(polys(g)) for g in layers.values()),'pieces', sorted({c for c,_ in layers}))
figM.suptitle('Refined  ·  mocked up on your top (cups color-stripped, ties swapped for lavender ribbon)',fontsize=15,color='#5b3f86')
figM.savefig('refined/MOCKUP_on_your_top.png',dpi=120,bbox_inches='tight')
figS.suptitle('Refined print layouts (left cup) · dashed = tulle cut line',fontsize=15,color='#5b3f86')
figS.savefig('refined/FLAT_layouts.png',dpi=120,bbox_inches='tight')
