import os
os.environ['PREVONLY']='1'
_a=open('accessories.py').read(); exec(_a[:_a.index("# ---------- preview sheet ----------")])
from matplotlib.patches import Ellipse, FancyBboxPatch
from scipy.interpolate import splprep, splev
GC=lace(OV); CS=list(SOCKETS)
fig=plt.figure(figsize=(17,15)); fig.patch.set_facecolor('#f7f1fb')
ax=fig.add_axes([0.0,0.0,0.70,0.95]); ax.set_aspect('equal'); ax.axis('off')
I=lambda x,y:(x,y)
def tr(G,dx,dy,rot=0):
    return {k:affinity.translate(affinity.rotate(v,rot,origin=(0,0)),dx,dy) for k,v in G.items()}
def trs(S,dx,dy,rot=0): return [(lambda p:(p.x+dx,p.y+dy))(affinity.rotate(Point(x,y),rot,origin=(0,0))) for x,y in S]
def poly_fill(g,fc,ec='none',lw=0,z=1,alpha=1):
    for p in polys(g):
        verts=[];codes=[]
        for r in [p.exterior,*p.interiors]:
            v=list(r.coords); verts+=v; codes+=[MPath.MOVETO]+[MPath.LINETO]*(len(v)-2)+[MPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MPath(verts,codes),fc=fc,ec=ec,lw=lw,zorder=z,alpha=alpha))
def smooth(pts,n=200):
    pts=np.array(pts,float); tck,_=splprep([pts[:,0],pts[:,1]],s=0,k=min(3,len(pts)-1)); u=np.linspace(0,1,n); x,y=splev(u,tck); return list(zip(x,y))
def ribbon(pts,w=10,z=5,fc='#C7AEEE',ec='#8f74c4'):
    ln=LineString(smooth(pts)); g=ln.buffer(w/2,cap_style=2,join_style=1)
    poly_fill(affinity.translate(g,1.5,-2),'#3a2a4a',z=z-0.1,alpha=0.18); poly_fill(g,fc,ec,0.7,z)
    poly_fill(ln.parallel_offset(w*0.18,'left').buffer(w*0.12),'#e6dafb',z=z+0.05,alpha=0.7) if True else None
def bell(x,y,r=5,z=80):
    ax.plot([x,x],[y+r+0.5,y+r+4.5],color='#9a7420',lw=1.3,zorder=z-1)
    ax.add_patch(plt.Circle((x,y),r,fc='#E3BB55',ec='#9a7420',lw=0.9,zorder=z))
    ax.add_patch(plt.Circle((x-r*0.3,y+r*0.3),r*0.3,fc='#FFF6D2',zorder=z+1,alpha=0.9))
    ax.plot([x-r*0.55,x+r*0.55],[y-r*0.45,y-r*0.45],color='#7a5a10',lw=0.9,zorder=z+1)

# ================= TOP =================
CX=90; TY=60
for sx in (-1,1):
    cx=sx*CX
    poly_fill(affinity.translate(P,cx+2,TY-3),'#3a2a4a',z=1,alpha=0.18)
    poly_fill(affinity.translate(P,cx,TY),'#F8EAB8','#e2cf8f',0.8,1.2)       # colour-stripped / dyed cup
    render(ax,tr(GC,cx,TY),socks=trs(CS,cx,TY))
# O-ring + short arms (wrapped in lavender ribbon)
for sx in (-1,1):
    for dy in (9,-9): ribbon([(sx*14,TY+dy*0.7),(sx*CX*0.0+sx*12+sx*6,TY+dy),(sx*(CX-60),TY+dy*1.6)],w=5,z=3)
ax.add_patch(plt.Circle((0,TY),15,fc='none',ec='#D8AA45',lw=5,zorder=6)); ax.add_patch(plt.Circle((0,TY),15,fc='none',ec='#FFF0B8',lw=1.4,zorder=7))
# halter straps -> bow at the neck
for sx in (-1,1):
    ribbon([(sx*(CX-15),TY+70),(sx*70,TY+130),(sx*35,TY+200),(sx*6,TY+232)],w=6,z=4)
for sx in (-1,1):   # bow
    ax.add_patch(Ellipse((sx*15,TY+240),30,16,angle=sx*20,fc='#C7AEEE',ec='#8f74c4',lw=0.8,zorder=8))
    ribbon([(sx*3,TY+232),(sx*14,TY+205),(sx*22,TY+170)],w=6,z=7)
ax.add_patch(plt.Circle((0,TY+236),5,fc='#b99be6',ec='#8f74c4',lw=0.8,zorder=9))
# side ties + long wrap ties
for sx in (-1,1):
    ribbon([(sx*(CX+70),TY+5),(sx*215,TY+15),(sx*262,TY-20),(sx*250,TY-95),(sx*270,TY-150)],w=6,z=4)
    ribbon([(sx*(CX+45),TY-55),(sx*190,TY-95),(sx*165,TY-140),(sx*205,TY-185)],w=6,z=4)
    bell(sx*270,TY-160,4.2); bell(sx*205,TY-195,4.2)

# ================= SHORTS =================
SY=-260   # waistband top
outline=[(-185,SY),(185,SY),(198,SY-60),(212,SY-150),(222,SY-245),(120,SY-262),(18,SY-238),(0,SY-205),
         (-18,SY-238),(-120,SY-262),(-222,SY-245),(-212,SY-150),(-198,SY-60)]
right=smooth([(185,SY),(196,SY-60),(210,SY-150),(222,SY-245)],80)
crR=smooth([(18,SY-238),(7,SY-222),(0,SY-205)],20)
pts=right+[(120,SY-262)]+crR+[(-x,y) for x,y in crR[::-1]][1:]+[(-120,SY-262)]+[(-x,y) for x,y in right[::-1]]
body=Polygon(pts).buffer(0)
poly_fill(affinity.translate(body,3,-4),'#3a2a4a',z=0.5,alpha=0.15); poly_fill(body,'#ffffff','#d9d2e3',1.0,1)
# shirring lines
for k in range(1,16):
    y=SY-34-k*14; xs=np.linspace(-240,240,400); ys=y+1.6*np.sin(xs/4.5)+0.8*np.sin(xs/1.7)
    ln=LineString(list(zip(xs,ys))).intersection(body.buffer(-3))
    for g in getattr(ln,'geoms',[ln]):
        if not g.is_empty: ax.plot(*g.xy,color='#ddd5e6',lw=0.9,zorder=1.5)
# red polka-dot waistband (mostly hidden by the belt)
band=box(-186,SY-30,186,SY).intersection(body.buffer(1)); poly_fill(band,'#d8333d',z=1.6)
for x in np.arange(-180,182,9):
    for y in (SY-8,SY-20):
        ax.add_patch(plt.Circle((x+(4.5 if y==SY-20 else 0),y),1.6,fc='white',zorder=1.7))
# ruffles: waist edge + leg hems
def ruffle(p0,p1,depth=11,n=None,z=2.2):
    L=math.hypot(p1[0]-p0[0],p1[1]-p0[1]); n=n or int(L/11); ux,uy=(p1[0]-p0[0])/L,(p1[1]-p0[1])/L; nx,ny=uy,-ux
    for k in range(n):
        a=(p0[0]+ux*L*k/n,p0[1]+uy*L*k/n); seg=L/n
        cxk,cyk=a[0]+ux*seg/2,a[1]+uy*seg/2
        th=np.linspace(0,math.pi,24); ang=math.atan2(uy,ux)
        arc=[(cxk+math.cos(ang)*(-math.cos(t))*seg*0.62+nx*math.sin(t)*depth, cyk+math.sin(ang)*(-math.cos(t))*seg*0.62+ny*math.sin(t)*depth) for t in th]
        g=Polygon(arc).buffer(0.2); poly_fill(affinity.translate(g,0.8,-1),'#3a2a4a',z=z-0.05,alpha=0.12); poly_fill(g,'#ffffff','#cfc6dc',0.8,z)
        ax.plot([cxk+nx*2,cxk+nx*depth*0.8],[cyk+ny*2,cyk+ny*depth*0.8],color='#e1dae9',lw=0.7,zorder=z+0.01)
ruffle((-222,SY-245),(-120,SY-262)); ruffle((-120,SY-262),(-18,SY-238))
ruffle((18,SY-238),(120,SY-262)); ruffle((120,SY-262),(222,SY-245))
ruffle((186,SY+1),(-186,SY+1),depth=8,n=36,z=1.8)

# leg bands (one per leg front) + bells
LG,LS=results['leg_band_5_diamonds']
for sx in (-1,1):
    rot=-sx*2.0; dx,dy=sx*120,SY-222
    render(ax,tr(LG,dx,dy,rot),socks=trs(LS,dx,dy,rot))
    for k in range(5):
        p=affinity.rotate(Point(k*W_-2*W_,-H_/2-2.6),rot,origin=(0,0)); bell(p.x+dx,p.y+dy-9,3.6)
# hip patches
PG,PS=results['harlequin_patch']
for sx in (-1,1):
    dx,dy=sx*168,SY-150; render(ax,tr(PG,dx,dy,sx*-6),socks=trs(PS,dx,dy,sx*-6))
# jester belt: 5 pennants across the front on lavender ribbon, bow at the left hip
seq=['belt_pennant_A_lavender','belt_pennant_C_yellow','belt_pennant_B_pink','belt_pennant_C_yellow','belt_pennant_A_lavender']
pitch=PW+4; by=(SY-15)-(PT+3+RIBBON/2)
sl=PW/2-12
ribbon([(-215,by+PT+3+RIBBON/2),(215,by+PT+3+RIBBON/2)],w=RIBBON,z=58)
for k,name in enumerate(seq):
    G,st=results[name]; dx=(k-2)*pitch
    # tab hides the ribbon between its slots
    render(ax,tr(G,dx,by),socks=trs(st,dx,by))
    poly_fill(box(dx-sl-1.2,by+PT+2.5,dx-sl+1.2,by+PT+3.5+RIBBON),'#C7AEEE',z=59)
    poly_fill(box(dx+sl-1.2,by+PT+2.5,dx+sl+1.2,by+PT+3.5+RIBBON),'#C7AEEE',z=59)
    tb=unary_union(list(G.values())).bounds[1]; bell(dx,by+tb-9,5)
# ribbon tails + bow at hip
for ang,ln in [(1,1),(-1,0.8)]:
    ribbon([(-215,by+PT+8),(-238,by+PT-5+ang*10),(-258,by+PT-60),(-250-ang*12,by+PT-110*ln)],w=RIBBON,z=60)
ax.add_patch(Ellipse((-232,by+PT+18),34,16,angle=25,fc='#C7AEEE',ec='#8f74c4',lw=0.8,zorder=61))
ax.add_patch(Ellipse((-212,by+PT+20),30,15,angle=-30,fc='#C7AEEE',ec='#8f74c4',lw=0.8,zorder=61))
ax.add_patch(plt.Circle((-222,by+PT+10),5,fc='#b99be6',ec='#8f74c4',lw=0.8,zorder=62))
ribbon([(215,by+PT+8),(232,by+PT-30),(222,by+PT-80)],w=RIBBON,z=60)

ax.set_xlim(-300,300); ax.set_ylim(SY-310,TY+260)
# labels
def lab(x,y,t,ha='left'): ax.text(x,y,t,fontsize=10.5,color='#5b3f86',ha=ha,va='center',zorder=100,fontweight='bold',
    bbox=dict(fc='#ffffffd8',ec='#d9c9ef',boxstyle='round,pad=0.35'))
lab(-292,TY+150,'Star lace top\n146 mm star cups ×2\n30 rhinestones each')
lab(292,TY+150,'Lavender ribbon\nhalter + ties\ngold O-ring',ha='right')
lab(292,SY+55,'Jester hip belt\n5–9 pennants on\n10 mm ribbon + bells',ha='right')
lab(-292,SY-120,'Harlequin\nhip patches',ha='left')
lab(292,SY-290,'Leg bands, bells & ruffle bloomers\n(tacked on, snip off later)',ha='right')
fig.text(0.35,0.965,'Pastel Flowstar Harlequin  ·  EDC Las Vegas fit',ha='center',fontsize=24,color='#5b3f86',fontweight='bold',family='serif',style='italic')

# ================= SIDE PANEL =================
sp=fig.add_axes([0.71,0.05,0.27,0.87]); sp.axis('off'); sp.set_xlim(0,1); sp.set_ylim(0,1)
sp.add_patch(FancyBboxPatch((0.02,0.0),0.96,1.0,boxstyle='round,pad=0.0,rounding_size=0.03',fc='#fffaff',ec='#d9c9ef',lw=1.5))
sp.text(0.5,0.965,'Flowstar inspiration',ha='center',fontsize=14,color='#5b3f86',fontweight='bold',family='serif',style='italic')
try:
    fs=plt.imread('ref_images/flowstar_025.png'); h,w=fs.shape[:2]
    sp.imshow(fs[int(h*0.04):int(h*0.93),int(w*0.0):int(w*0.97)],extent=(0.12,0.88,0.63,0.94),zorder=2)
except Exception as e: print('no flowstar img',e)
sp.text(0.5,0.595,'Palette',ha='center',fontsize=13,color='#5b3f86',fontweight='bold')
for i,(n,c) in enumerate([('Pastel yellow',C['yellow']),('Pink',C['pink']),('Lavender',C['lavender']),('Gold',C['gold']),('White','#ffffff')]):
    x=0.14+i*0.18; sp.add_patch(plt.Circle((x,0.545),0.04,transform=sp.transData,fc=c,ec='#b9a8d6',lw=1)); sp.text(x,0.49,n,ha='center',fontsize=8.5,color='#5b3f86')
sp.text(0.5,0.435,'Hardware',ha='center',fontsize=13,color='#5b3f86',fontweight='bold')
rows=[('5×8 mm rhombus AB flatbacks','≈120'),('Gold jingle bells 10 mm / 6–8 mm','9 / 30+'),('Lavender satin ribbon 10 mm','≈8 m'),
      ('Gold O-ring 30 mm','1'),('TPU: yellow · pink · lavender · gold','4 spools'),('Clear nylon thread · Fabri-Fuse','—')]
for i,(a,b) in enumerate(rows):
    y=0.39-i*0.042; sp.text(0.08,y,a,fontsize=9.5,color='#3d2f55'); sp.text(0.93,y,b,fontsize=9.5,color='#3d2f55',ha='right',fontweight='bold')
sp.text(0.5,0.07,'Printed lace: one colour-swapped print per piece\n(yellow → pink @0.6 → lavender @0.9 → gold @1.2)\nPair with white platform boots & pastel jester hat',
        ha='center',fontsize=9,color='#6d6280',style='italic')
fig.savefig('OUTFIT_MOCKUP.png',dpi=130,facecolor=fig.get_facecolor())
print('saved')
