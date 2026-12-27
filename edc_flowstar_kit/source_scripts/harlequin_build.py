import os
_rsrc=open("refine.py").read(); exec(_rsrc[:_rsrc.index("REF=[")])
exec(_rsrc[_rsrc.index("# ---------------- mockup"):_rsrc.index("os.makedirs('refined'")])
exec(open('fit.py').read())
from PIL import Image, ImageDraw
C.update(dict(lavender='#C7B0EE', yellow='#FFEC9C', pink='#F7B6D2', gold='#D9AE4A', line='#C9A04A'))
OUT='harlequin_build'; os.makedirs(OUT,exist_ok=True)
ALLOW=10.0                       # mm wrap-around allowance for the fabric cover
CUT=P.buffer(ALLOW,join_style=1) # cut line
w,h=17,24                        # v1 diamond size
cols=['lavender','yellow','pink','yellow']
def diamonds(region):
    out=[]
    for i in range(-14,15):
        for j in range(-14,15):
            cx=(i+j)*w/2; cy=(i-j)*h/2
            d=Polygon([(cx,cy+h/2),(cx+w/2,cy),(cx,cy-h/2),(cx-w/2,cy)])
            if d.intersects(region): out.append((cols[(i%2)*2+(j%2)], d.intersection(region)))
    return out
def studs(region):
    s=[]
    for i in range(-14,15):
        for j in range(-14,15):
            cx=(i+j)*w/2+w/2; cy=(i-j)*h/2
            if region.buffer(-3).contains(Point(cx,cy)): s.append(Polygon([(cx,cy+2.4),(cx+1.7,cy),(cx,cy-2.4),(cx-1.7,cy)]))
    return s
RIM=P.difference(P.buffer(-4.5,join_style=2))     # printed yellow border where the trim goes
INSIDE=P.buffer(-4.5,join_style=2)

# ---------- 1) print-ready fabric file, 300 dpi, true scale ----------
DPI=300; pxmm=DPI/25.4; SS=2
bx=CUT.bounds; cw=bx[2]-bx[0]; ch=bx[3]-bx[1]; M=12
Wmm=2*cw+3*M; Hmm=ch+2*M+14
im=Image.new('RGB',(int(Wmm*pxmm*SS),int(Hmm*pxmm*SS)),'white'); dr=ImageDraw.Draw(im)
def poly(g,ox,oy,mirror,fill=None,outline=None,width=1):
    for p in polys(g):
        def T(x,y):
            x=-x if mirror else x
            return ((ox+x)*pxmm*SS,(oy-y)*pxmm*SS)
        dr.polygon([T(x,y) for x,y in p.exterior.coords],fill=fill,outline=outline,width=width)
        for r in p.interiors: dr.polygon([T(x,y) for x,y in r.coords],fill='white')
for k,mirror in enumerate([False,True]):
    ox=M+cw/2+k*(cw+M) if not mirror else M+cw/2+k*(cw+M)
    oy=M+bx[3]
    # pattern runs across the whole cut piece so the wrap-around is printed too
    poly(Polygon(CUT.exterior),ox,oy,mirror,fill=C['yellow'])
    for c,g in diamonds(INSIDE): poly(g,ox,oy,mirror,fill=C[c],outline=C['line'],width=int(0.45*pxmm*SS))
    for s in studs(INSIDE): poly(s,ox,oy,mirror,fill=C['gold'])
    # seam (fold) line and cut line
    for g,col,wd in [(P,'#E07A10',2),(CUT,'#555555',2)]:
        cs=[((ox+(-x if mirror else x))*pxmm*SS,(oy-y)*pxmm*SS) for x,y in g.exterior.coords]
        for a in range(0,len(cs)-1,2): dr.line([cs[a],cs[a+1]],fill=col,width=wd*SS)
    lbl='cup on the LEFT of your flat-lay photo' if not mirror else 'cup on the RIGHT of your flat-lay photo'
    dr.text(((ox-30)*pxmm*SS,(Hmm-14)*pxmm*SS),lbl,fill='#444',font_size=int(4*pxmm*SS))
# 50 mm scale bar to check print scale
dr.rectangle([M*pxmm*SS,(Hmm-5)*pxmm*SS,(M+50)*pxmm*SS,(Hmm-3)*pxmm*SS],fill='black')
dr.text(((M+52)*pxmm*SS,(Hmm-7)*pxmm*SS),'50 mm - measure this after printing',fill='#444',font_size=int(3.2*pxmm*SS))
im=im.resize((im.width//SS,im.height//SS),Image.LANCZOS)
im.save(f'{OUT}/FABRIC_PRINT_both_cups_300dpi.png',dpi=(DPI,DPI))
print('fabric sheet mm',round(Wmm),round(Hmm),'in',round(Wmm/25.4,1),round(Hmm/25.4,1))

# ---------- 2) seamless repeat tile (order as repeating fabric) ----------
tw,th=2*w,2*h; T=Image.new('RGB',(int(tw*pxmm*SS),int(th*pxmm*SS)),C['yellow']); td=ImageDraw.Draw(T)
for i in range(-3,4):
    for j in range(-3,4):
        cx=(i+j)*w/2; cy=(i-j)*h/2
        pts=[(cx,cy+h/2),(cx+w/2,cy),(cx,cy-h/2),(cx-w/2,cy)]
        td.polygon([((x%1e9)*pxmm*SS,(th-y)*pxmm*SS) for x,y in pts],fill=C[cols[(i%2)*2+(j%2)]],outline=C['line'],width=int(0.45*pxmm*SS))
T=T.resize((T.width//SS,T.height//SS),Image.LANCZOS); T.save(f'{OUT}/REPEAT_TILE_34x48mm_300dpi.png',dpi=(DPI,DPI))

# ---------- 3) cut files (SVG, mm): HTV / stencil / fabric pattern ----------
def svgpath(g,mirror=False):
    s=''
    for p in polys(g):
        for r in [p.exterior,*p.interiors]:
            s+='M'+' L'.join(f'{(-x if mirror else x):.2f},{-y:.2f}' for x,y in r.coords)+' Z '
    return s
def svg_file(name,layers,mirror):
    b=CUT.bounds; W=b[2]-b[0]+10; H=b[3]-b[1]+10
    x0=(-b[2] if mirror else b[0])-5
    s=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H:.1f}mm" viewBox="{x0:.1f} {-b[3]-5:.1f} {W:.1f} {H:.1f}">'
    for g,fill,stroke in layers: s+=f'<path d="{svgpath(g,mirror)}" fill="{fill}" stroke="{stroke}" stroke-width="0.2" fill-rule="evenodd"/>'
    open(f'{OUT}/{name}','w').write(s+'</svg>')
dm=diamonds(INSIDE)
pinkG=unary_union([g for c,g in dm if c=='pink']).buffer(-0.35,join_style=2)
lavG=unary_union([g for c,g in dm if c=='lavender']).buffer(-0.35,join_style=2)
goldG=unary_union(studs(INSIDE))
for side,mir in [('LEFT',False),('RIGHT',True)]:
    svg_file(f'HTV_{side}_pink.svg',[(pinkG,C['pink'],'#000')],mir)
    svg_file(f'HTV_{side}_lavender.svg',[(lavG,C['lavender'],'#000')],mir)
    svg_file(f'HTV_{side}_gold_glitter.svg',[(goldG,C['gold'],'#000')],mir)
    svg_file(f'PATTERN_{side}_cutline_and_seam.svg',[(CUT,'none','#000'),(P,'none','#E07A10')],mir)
    svg_file(f'GUIDE_{side}_full_color.svg',[(CUT.difference(P),C['yellow'],'none')]+[(g,C[c],C['line']) for c,g in dm]+[(RIM,C['yellow'],'none'),(goldG,C['gold'],'none'),(P,'none','#E07A10')],mir)

# ---------- 4) finished-look mockup on your photo ----------
def patch(ax,g,f,fc,ec='none',lw=0,z=2,alpha=1):
    for p in polys(g):
        verts=[];codes=[]
        for r in [p.exterior,*p.interiors]:
            v=[f(x,y) for x,y in r.coords]; verts+=v; codes+=[MPath.MOVETO]+[MPath.LINETO]*(len(v)-2)+[MPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MPath(verts,codes),fc=fc,ec=ec,lw=lw,zorder=z,alpha=alpha))
def finished(ax,f):
    for c,g in diamonds(P): patch(ax,g,f,C[c],C['line'],0.5,2)
    # braided yellow trim along the edge like the flowstar frame
    tr=P.difference(P.buffer(-4.5,join_style=2)); patch(ax,tr,f,'#FFE680','#C9A04A',0.6,3)
    ring=P.buffer(-2.25,join_style=2).exterior; L=ring.length
    for k in range(int(L/3.2)):
        a=ring.interpolate(k*3.2); b=ring.interpolate(k*3.2+1.6)
        ax.plot(*zip(f(a.x,a.y),f(b.x,b.y)),color='#D8B24E',lw=1.1,zorder=4,solid_capstyle='round')
    for s in studs(INSIDE):
        patch(ax,affinity.translate(s,0.5,-0.6),f,'#3a2a10',z=5,alpha=0.3)
        patch(ax,s,f,'#D9AE4A','#9a7420',0.4,6)
        patch(ax,affinity.translate(affinity.scale(s,0.45,0.45),-0.4,0.5),f,'#FFF4C8',z=7,alpha=0.85)
fig,ax=plt.subplots(figsize=(10,7.4)); fig.patch.set_facecolor('#fbf7ff')
ax.imshow(base if 'base' in dir() else cv2.cvtColor(recolor_top(img),cv2.COLOR_BGR2RGB)); ax.axis('off')
finished(ax,mm_to_img_left); finished(ax,mm_to_img_right)
ax.set_xlim(150,960); ax.set_ylim(1300,700)
ax.set_title('Sugar Harlequin: finished look (printed lycra cover + gold studs + yellow trim + lavender ties)',color='#5b3f86',fontsize=11)
fig.savefig(f'{OUT}/MOCKUP_finished_top.png',dpi=150,bbox_inches='tight')
print('done')
