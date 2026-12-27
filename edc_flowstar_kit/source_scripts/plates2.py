import os, math, random, numpy as np, trimesh, glob, pickle, time
from PIL import Image, ImageDraw
from scipy.signal import fftconvolve
from scipy.ndimage import binary_dilation
_p=open('plates.py').read(); exec(_p[:_p.index("ANG=")])        # loads ORDER, MESH, FOOT
BED=int(os.environ.get('BED',220)); MARGIN=float(os.environ.get('MARGIN',3)); CLEAR=float(os.environ.get('CLEAR',2)); RES=1.0
ANG=list(range(0,360,5)); G=int(BED/RES); TRIES=int(os.environ.get('TRIES',40))
CACHE={}
def mask(name,a):
    k=(name,a)
    if k in CACHE: return CACHE[k]
    t=math.radians(a); R=np.array([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]])
    tri=FOOT[name]@R.T; mn=np.floor(tri.reshape(-1,2).min(0)); mx=np.ceil(tri.reshape(-1,2).max(0))
    w,h=int((mx[0]-mn[0])/RES)+2,int((mx[1]-mn[1])/RES)+2
    im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im)
    for tr in (tri-mn)/RES: d.polygon([tuple(p) for p in tr],fill=1)
    M=np.array(im,bool); Md=binary_dilation(M,iterations=max(1,int(round(CLEAR/RES))))
    CACHE[k]=(M,Md,mn); return CACHE[k]
items=[(n,l) for n,l,c in ORDER for _ in range(c)]
area={n:mask(n,0)[0].sum() for n,_ in items}
usable=(BED-2*MARGIN)**2
print('total footprint %.0f cm2, usable bed %.0f cm2 -> lower bound %.2f plates'%(sum(area[n] for n,_ in items)/100,usable/100,sum(area[n] for n,_ in items)/usable))
def empty():
    occ=np.zeros((G,G),bool); m=int(MARGIN/RES); occ[:m,:]=occ[-m:,:]=occ[:,:m]=occ[:,-m:]=True; return occ
def fits(occ,name,angs):
    best=None; F=occ.astype(np.float32)
    for a in angs:
        M,Md,mn=mask(name,a); h,w=Md.shape
        if h>G or w>G: continue
        C=fftconvolve(F,Md[::-1,::-1].astype(np.float32),mode='valid'); ok=np.argwhere(C<0.5)
        if len(ok)==0: continue
        # bottom-left by top edge, tie on x
        sc=(ok[:,0]+h)*4*G+(ok[:,1]+w)
        j=sc.argmin()
        if best is None or sc[j]<best[0]: best=(sc[j],a,ok[j][0],ok[j][1])
    return best
def run(order,angs):
    plates=[]
    for name,label in order:
        cand=None
        for pi,(occ,pl) in enumerate(plates):
            b=fits(occ,name,angs)
            if b is None: continue
            fill=occ.sum()
            key=(-fill,b[0])            # prefer the fullest plate it fits on
            if cand is None or key<cand[0]: cand=(key,pi,b)
        if cand is None:
            occ=empty(); b=fits(occ,name,angs)
            plates.append((occ,[])); cand=(None,len(plates)-1,b)
        _,pi,(sc,a,gy,gx)=cand; occ,pl=plates[pi]; M,Md,mn=mask(name,a)
        occ[gy:gy+M.shape[0],gx:gx+M.shape[1]]|=M
        pl.append((name,label,a,gx*RES-mn[0],gy*RES-mn[1]))
    return plates
def score(plates):
    fills=sorted(sum(area[n] for n,*_ in pl) for _,pl in plates)
    return (len(plates),fills[0])
best=None; t0=time.time(); rnd=random.Random(int(os.environ.get('SEED',1)))
base=sorted(items,key=lambda it:-area[it[0]])
for t in range(TRIES):
    if t==0: order=base
    else:
        order=base[:]                     # perturb: swap neighbours / shuffle small pieces
        for _ in range(rnd.randint(2,10)):
            i=rnd.randrange(len(order)-1); order[i],order[i+1]=order[i+1],order[i]
    angs=ANG if t%2==0 else ANG[::-1]
    P=run(order,angs); s=score(P)
    if best is None or s<best[0]: best=(s,P); print(f'try {t}: {s[0]} plates, emptiest plate {s[1]/100:.0f} cm2  ({time.time()-t0:.0f}s)',flush=True)
pickle.dump([pl for _,pl in best[1]],open(f'best_plates_{BED}_m{MARGIN:g}_c{CLEAR:g}_s{os.environ.get("SEED",1)}.pkl','wb'))
print('BEST',best[0])
