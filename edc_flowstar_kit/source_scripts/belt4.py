import os, math
# ---------------- sizing (US 6 reference) ----------------
CIRC=float(os.environ.get('BELT_CIRC',860))   # mm around where the belt sits (shorts waistband, ~34")
N=int(os.environ.get('N_PENNANTS',6))
GAP_NOM=40.0                                  # nominal ribbon gap at the back (adjusts ~10-100 mm)
SR=30.0; SLOT_OFF=SR+4.5                       # end-star centre -> ribbon slot centre
W=(CIRC-2*SLOT_OFF-GAP_NOM)/N
os.environ['PENNANT_W']=f'{W:.1f}'
_b=open('belt3.py').read()
exec(_b[:_b.index("PEN={")])
exec(_b[_b.index("def draw(a,G,stones"):_b.index("ORDER=")])
OUT4='jester_belt_v4'; os.makedirs(OUT4,exist_ok=True)
ORDER=['lavender','pink','yellow','lavender','pink','yellow'][:N] if N==6 else (['lavender','pink','yellow']*4)[:N]
PEN={c:pennant(c) for c in set(ORDER)}
STAR={'A':flowstar('A'),'B':flowstar('B'),'A_end_R':flowstar('A','R'),'A_end_L':flowstar('A','L')}
JOINT=['A_end_L']+[('B' if k%2==0 else 'A') for k in range(N-1)]+['A_end_R']
lo=2*SLOT_OFF+N*W+10; hi=2*SLOT_OFF+N*W+100
print(f'pennant width {W:.1f} mm x {PL3:g} | chain {N*W/10:.1f} cm | fits {lo/10:.0f}-{hi/10:.0f} cm ({lo/25.4:.1f}-{hi/25.4:.1f} in) around')
if not os.environ.get('PREVONLY'):
    for k,(G,S) in {**{f'pennant_{c}':v for c,v in PEN.items()},**{f'flowstar_{k}':v for k,v in STAR.items()}}.items():
        export(G,f'{OUT4}/{k}/{k}')

# ---------------- previews ----------------
from matplotlib.patches import Ellipse as _E, Circle
def ribbonp(a,pts,z=150,w=RIBBON):
    for p in polys(LineString(pts).buffer(w/2,cap_style=2,join_style=1)):
        a.add_patch(PathPatch(MPath(list(p.exterior.coords)),fc='#C7AEEE',ec='#7d62b3',lw=0.8,zorder=z))
# 1) laid flat, full length
fig,a=plt.subplots(figsize=(26,7)); fig.patch.set_facecolor('#fbf7ff'); a.set_aspect('equal'); a.axis('off')
xs=[(k-(N-1)/2)*W for k in range(N)]; jx=[xs[0]-W/2]+[x+W/2 for x in xs]
for x,c in zip(xs,ORDER):
    G,S=PEN[c]; draw(a,G,S,x,0,zoff=0); tb=unary_union(list(G.values())).bounds[1]; bellp(a,x,tb-8,6.5,60)
for x,j in zip(jx,JOINT):
    G,S=STAR[j]; draw(a,G,S,x,-1,zoff=200); screw(a,x,-1,240); bellp(a,x,-1-SR-2.4-9,5.2,245)
for sx,x in [(-1,jx[0]),(1,jx[-1])]: ribbonp(a,[(x+sx*SLOT_OFF,-1),(x+sx*(SLOT_OFF+25),-10),(x+sx*(SLOT_OFF+35),-70)])
a.annotate('',xy=(jx[0]-SLOT_OFF,SR+18),xytext=(jx[-1]+SLOT_OFF,SR+18),arrowprops=dict(arrowstyle='<->',color='#5b3f86'))
a.text(0,SR+24,f'{(N*W+2*SLOT_OFF)/10:.1f} cm slot to slot  +  {GAP_NOM/10:g} cm ribbon gap at the back  =  {CIRC/10:g} cm ({CIRC/25.4:.1f}") around   ·   adjusts {lo/25.4:.1f}"–{hi/25.4:.1f}"',ha='center',fontsize=13,color='#5b3f86')
a.set_xlim(jx[0]-80,jx[-1]+80); a.set_ylim(-PL3-30,SR+34)
a.set_title(f'Belt v4 laid flat: {N} pennants {W:.0f} × {PL3:.0f} mm joined by {N+1} flowstars (US 6 reference)',color='#5b3f86',fontsize=15,fontweight='bold')
fig.savefig(f'{OUT4}/PREVIEW_belt_flat.png',dpi=95,bbox_inches='tight'); plt.close(fig)

# 2) worn: front + back projection on an 86 cm hip ellipse
A_,B_=None,None
def ell_ab(C,ratio=1.4):
    lo_,hi_=50,400
    for _ in range(60):
        a_=(lo_+hi_)/2; b_=a_/ratio; c=math.pi*(3*(a_+b_)-math.sqrt((3*a_+b_)*(a_+3*b_)))
        lo_,hi_=(a_,hi_) if c<C else (lo_,a_)
    return a_,a_/ratio
A_,B_=ell_ab(CIRC)
th=np.linspace(-math.pi,math.pi,4001); ex=A_*np.sin(th); ez=B_*np.cos(th)
sarc=np.r_[0,np.cumsum(np.hypot(np.diff(ex),np.diff(ez)))]; sarc-=np.interp(0,th,sarc)   # s=0 at front centre
def at(s): t=np.interp(s,sarc,th); return A_*math.sin(t),B_*math.cos(t)
joints=[(k-N/2)*W for k in range(N+1)]   # star centres along the arc, front centre = joint N/2
def view(a,front=True,title=''):
    sgn=1 if front else -1
    for k,c in enumerate(ORDER):
        s0,s1=joints[k],joints[k+1]; x0,z0=at(s0); x1,z1=at(s1); zc=at((s0+s1)/2)[1]
        if zc*sgn<=0: continue
        if not front: x0,x1=-x0,-x1
        G,S=PEN[c]; sc=(x1-x0)/W; xc=(x0+x1)/2
        Gt={kk:affinity.translate(affinity.scale(v,sc,1,origin=(0,0)),xc,0) for kk,v in G.items()}
        draw(a,Gt,[],0,0,zoff=int(abs(zc)/4))
        tb=unary_union(list(G.values())).bounds[1]; bellp(a,xc,tb-8,6.5,100)
    for j,s in zip(JOINT,joints):
        x,z=at(s)
        if z*sgn<=-5: continue
        if not front: x=-x
        dxs=abs(at(s+1)[0]-at(s-1)[0])/2
        G,S=STAR[j]; Gt={kk:affinity.translate(affinity.scale(v,max(dxs,0.15),1,origin=(0,0)),x,-1) for kk,v in G.items()}
        draw(a,Gt,[],0,0,zoff=200); 
        if dxs>0.4: screw(a,x,-1,240)
        bellp(a,x,-1-SR-2.4-9,5.2,245)
    if not front:
        xl=-at(joints[0])[0]; xr=-at(joints[-1])[0]
        for x_ in (xl,xr): pass
        ribbonp(a,[(min(xl,xr)+12,-1),(max(xl,xr)-12,-1)],z=250)
        a.add_patch(_E((0,6),26,12,angle=20,fc='#C7AEEE',ec='#7d62b3',zorder=251)); a.add_patch(_E((0,6),26,12,angle=-20,fc='#C7AEEE',ec='#7d62b3',zorder=251))
        ribbonp(a,[(0,0),(-8,-40),(-4,-90)],z=252); ribbonp(a,[(0,0),(9,-35),(12,-80)],z=252)
    a.plot(np.linspace(-A_,A_,200),np.zeros(200)+10,ls=':',color='#b9aecb',lw=1,zorder=0)
    a.set_aspect('equal'); a.axis('off'); a.set_xlim(-A_-40,A_+40); a.set_ylim(-PL3-30,SR+25)
    a.set_title(title,color='#5b3f86',fontsize=14,fontweight='bold')
fig=plt.figure(figsize=(22,8)); fig.patch.set_facecolor('#fbf7ff')
a1=fig.add_axes([0.0,0.0,0.38,0.9]); view(a1,True,'Worn · front')
a2=fig.add_axes([0.38,0.0,0.38,0.9]); view(a2,False,'Worn · back (ribbon tie closure)')
a3=fig.add_axes([0.78,0.1,0.21,0.7]); a3.set_aspect('equal'); a3.axis('off')
a3.add_patch(_E((0,0),2*A_,2*B_,fc='#f3eef8',ec='#b9aecb',lw=1.5,ls='--'))
for k in range(N):
    ss=np.linspace(joints[k],joints[k+1],30); pts=[at(s) for s in ss]
    a3.plot([p[0] for p in pts],[p[1] for p in pts],color=darken(C[ORDER[k]],0.85),lw=7,solid_capstyle='butt')
for s in joints:
    x,z=at(s); a3.add_patch(Circle((x,z),9,fc='#E3BB55',ec='#8a6418',zorder=5))
xe,ze=at(joints[-1]); a3.plot([xe,-xe],[ze-6,ze-6],color='#9b80d6',lw=3,zorder=4)
a3.text(0,B_+25,'FRONT',ha='center',color='#5b3f86',fontsize=11,fontweight='bold'); a3.text(0,-B_-35,f'back: ribbon gap {GAP_NOM/10:g} cm (adjust ±4 cm)',ha='center',color='#5b3f86',fontsize=9.5)
a3.set_xlim(-A_-30,A_+30); a3.set_ylim(-B_-50,B_+40); a3.set_title(f'Top view · {CIRC/10:g} cm around',color='#5b3f86',fontsize=13,fontweight='bold')
fig.savefig(f'{OUT4}/PREVIEW_belt_worn.png',dpi=110,bbox_inches='tight'); plt.close(fig)
print('previews saved')
