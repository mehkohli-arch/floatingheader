import os
os.environ['STAR_R']='22'; os.environ['PREVONLY']='1'
_c=open('centerstar.py').read()
exec(_c[:_c.index("FRONT={s:center_star")])
exec(_c[_c.index('def draw(a,G,stones'):_c.index('fig=plt.figure(figsize=(20,8))')])
del os.environ['PREVONLY']; SCREWS.clear()
from scipy.interpolate import splprep, splev
OUTH='hat_lace'; os.makedirs(OUTH,exist_ok=True)
F=float(os.environ.get('LACE_SCALE',1.5)); LAT_N=16; EDGE_SIMP=1.2
SCH={'lavender': lambda I,J,k: ('lavender','lavender') if k!='yellow' else ('pink','lavender'),
     'pink':     lambda I,J,k: ('pink','pink') if k!='yellow' else ('lavender','pink'),
     'yellow':   lambda I,J,k: ('pink','yellow') if k!='yellow' else ('lavender','yellow')}
def sm(pts,n=120):
    pts=np.array(pts,float); tck,_=splprep([pts[:,0],pts[:,1]],s=0,k=3); x,y=splev(np.linspace(0,1,n),tck); return list(zip(x,y))
def horn(cl,w0,w1):
    pts=sm(cl); L=[];R=[]
    for i,(x,y) in enumerate(pts):
        t=i/(len(pts)-1); x2,y2=pts[min(i+1,len(pts)-1)]; x1,y1=pts[max(i-1,0)]
        dx,dy=x2-x1,y2-y1; m=math.hypot(dx,dy) or 1; nx,ny=-dy/m,dx/m; w=(w0*(1-t)**0.9+w1*(1-(1-t)**0.9))/2
        L.append((x+nx*w,y+ny*w)); R.append((x-nx*w,y-ny*w))
    return Polygon(L+R[::-1]).buffer(0), pts
def scaled_lace(region,scheme,extra=None,origin=(0,0)):
    sd=lambda g: affinity.scale(g,1/F,1/F,origin=(0,0))
    g0=dict(STONE_W=STONE_W,STONE_H=STONE_H,CLEAR=CLEAR,BEZEL=BEZEL)
    globals().update(STONE_W=STONE_W/F,STONE_H=STONE_H/F,CLEAR=CLEAR/F,BEZEL=BEZEL/F)
    try: G=lace(sd(region),origin=(origin[0]/F,origin[1]/F),extra_gold=sd(extra) if extra is not None else None,colorfn=SCH[scheme])
    finally: globals().update(g0)
    return {k:affinity.scale(v,F,F,origin=(0,0)) for k,v in G.items()},[(x*F,y*F,0) for x,y in SOCKETS]
def point_piece(cl,w0,scheme):
    shape,pts=horn(cl,w0,7)
    tip=pts[-1]; d=np.subtract(pts[-1],pts[-4]); d=d/np.linalg.norm(d); bl=Point(tip[0]+d[0]*5.5,tip[1]+d[1]*5.5)
    spine=LineString(pts[:-6]).buffer(0.9)
    extra=unary_union([spine,bl.buffer(3.8).difference(bl.buffer(1.8))])
    G,S=scaled_lace(shape,scheme,extra,origin=pts[len(pts)//3])
    G['gold']=G['gold'].difference(bl.buffer(1.8))
    return G,S
# hat points (mm): base width 90, center ~230 tall, sides curl out and down
PIECES={
 'point_center_yellow':  point_piece([(0,0),(4,80),(14,160),(30,215),(52,232)],90,'yellow'),
 'point_left_lavender':  point_piece([(0,0),(-18,70),(-62,135),(-125,165),(-175,140)],90,'lavender'),
 'point_right_pink':     point_piece([(0,0),(18,70),(62,135),(125,165),(175,140)],90,'pink'),
}
# headband strip: 4 x 140 mm segments = 56 cm, 45 mm tall
BAND_L=float(os.environ.get('BAND_SEG',140)); BAND_H=45
for k,sch in [('band_A',('lavender')),('band_B','pink')]:
    PIECES[k]=scaled_lace(box(-BAND_L/2,-BAND_H/2,BAND_L/2,BAND_H/2),sch)
# front flowstar (44 mm), thin TPU version
G,S,_=center_star('B'); PIECES['band_flowstar_B']=(G,S)
for k,(G,S) in PIECES.items():
    print(k,'pieces',len(polys(unary_union(list(G.values())))),'stones',len(S),'bbox',[round(v) for v in unary_union(list(G.values())).bounds])
    if not os.environ.get('PREVONLY'): export(G,f'{OUTH}/{k}/{k}')
# ---------- previews ----------
fig=plt.figure(figsize=(22,10)); fig.patch.set_facecolor('#fbf7ff')
for i,k in enumerate(['point_left_lavender','point_center_yellow','point_right_pink']):
    a=fig.add_axes([0.0+i*0.24,0.33,0.23,0.62]); a.set_aspect('equal'); a.axis('off')
    G,S=PIECES[k]; b=unary_union(list(G.values())).bounds
    a.add_patch(Rectangle((b[0]-6,b[1]-6),b[2]-b[0]+12,b[3]-b[1]+12,fc='#2c2233',zorder=0)); draw(a,G,S)
    a.set_xlim(b[0]-8,b[2]+8); a.set_ylim(b[1]-8,b[3]+8)
    a.set_title(f"{k.replace('_',' ')}\n{b[2]-b[0]:.0f} × {b[3]-b[1]:.0f} mm · {len(S)} stones",color='#5b3f86',fontsize=12,fontweight='bold')
a=fig.add_axes([0.72,0.45,0.27,0.4]); a.set_aspect('equal'); a.axis('off')
G,S=PIECES['band_flowstar_B']; a.add_patch(Rectangle((-28,-32),56,60,fc='#2c2233',zorder=0)); draw(a,G,S); a.set_xlim(-28,28); a.set_ylim(-32,28)
a.set_title('Front flowstar · 44 mm',color='#5b3f86',fontsize=12,fontweight='bold')
a=fig.add_axes([0.02,0.02,0.96,0.26]); a.set_aspect('equal'); a.axis('off')
xs=[-1.5*BAND_L-6,-0.5*BAND_L-2,0.5*BAND_L+2,1.5*BAND_L+6]
for x,k in zip(xs,['band_A','band_B','band_A','band_B']):
    G,S=PIECES[k]; a.add_patch(Rectangle((x-BAND_L/2-3,-BAND_H/2-3),BAND_L+6,BAND_H+6,fc='#2c2233',zorder=0)); draw(a,G,S,x,0)
G,S=PIECES['band_flowstar_B']; draw(a,G,S,0,0,zoff=300)
a.set_xlim(xs[0]-BAND_L/2-8,xs[-1]+BAND_L/2+8); a.set_ylim(-BAND_H/2-8,BAND_H/2+8)
a.set_title('Headband lace: 4 segments × 140 mm (56 cm) · flowstar at front centre',color='#5b3f86',fontsize=12,fontweight='bold')
fig.savefig(f'{OUTH}/PREVIEW_hat_lace.png',dpi=110,bbox_inches='tight'); plt.close(fig)
# placement diagram on a jester-hat silhouette (front face)
fig,a=plt.subplots(figsize=(12,9)); fig.patch.set_facecolor('#fbf7ff'); a.set_aspect('equal'); a.axis('off')
pos={'point_left_lavender':(-55,40),'point_center_yellow':(0,40),'point_right_pink':(55,40)}
hat=unary_union([affinity.translate(horn(c,110,14)[0],*pos[k]) for k,c in [('point_left_lavender',[(0,0),(-18,70),(-62,135),(-125,165),(-175,140)]),('point_center_yellow',[(0,0),(4,80),(14,160),(30,215),(52,232)]),('point_right_pink',[(0,0),(18,70),(62,135),(125,165),(175,140)])]]+[box(-150,-5,150,60)])
a.add_patch(PathPatch(MPath(list(hat.buffer(4).exterior.coords)),fc='#ffffff',ec='#b9aecb',lw=1.5,ls='--',zorder=0))
for k,(x,y) in pos.items():
    G,S=PIECES[k]; draw(a,G,S,x,y,zoff=10)
    tip=unary_union(list(G.values())); 
for x,k in zip([-0.5*BAND_L-1,0.5*BAND_L+1],['band_A','band_B']):
    G,S=PIECES[k]; draw(a,G,S,x,10,zoff=100)
G,S=PIECES['band_flowstar_B']; draw(a,G,S,0,10,zoff=300)
a.set_xlim(-260,260); a.set_ylim(-30,300)
a.set_title('Placement on the front of your fabric hat (dashed = hat outline, for reference only)',color='#5b3f86',fontsize=13,fontweight='bold')
fig.savefig(f'{OUTH}/PREVIEW_placement.png',dpi=110,bbox_inches='tight'); plt.close(fig)
print('previews saved')
