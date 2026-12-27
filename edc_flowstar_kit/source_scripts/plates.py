import os, math, numpy as np, trimesh, glob
from PIL import Image, ImageDraw
from scipy.signal import fftconvolve
from scipy.ndimage import binary_dilation
K='EDC_Flowstar_Jester_Kit'; BED=int(os.environ.get('BED',256)); MARGIN=4; CLEAR=3; RES=1.0
OUT=f'{K}/04_print_plates_{BED}mm'; os.makedirs(OUT,exist_ok=True)
def f(p): return glob.glob(f'{K}/**/{p}.stl',recursive=True)[0]
ORDER=[('harlequin_lace_cup_PRINT_x2','Top cup',2), ('pennant_lavender','Belt pennant lavender',2),('pennant_pink','Belt pennant pink',2),('pennant_yellow','Belt pennant yellow',2),
 ('flowstar_A','Flowstar A',5),('flowstar_B','Flowstar B',5),('flowstar_A_end_L','Flowstar end L',1),('flowstar_A_end_R','Flowstar end R',1),
 ('left_point_A_lavender','Hat L-A lavender',1),('left_point_B_pink','Hat L-B pink',1),('back_point_A_yellow','Hat back-A yellow',1),
 ('back_point_B_lavender','Hat back-B lavender',1),('right_point_A_pink','Hat R-A pink',1),('right_point_B_yellow','Hat R-B yellow',1),
 ('hat_trim_A_lavender','Hat trim A lavender',2),('hat_trim_B_pink','Hat trim B pink',2)]
MESH={}; FOOT={}
for name,_,_ in ORDER:
    m=trimesh.load(f(name)); MESH[name]=m
    fz=m.vertices[m.faces][:,:,2].max(1)<1e-3
    tri=m.vertices[m.faces[fz]][:,:,:2]
    if len(tri)==0: tri=m.vertices[m.faces][:,:,:2]
    FOOT[name]=tri
ANG=list(range(0,360,10))
CACHE={}
def mask(name,a):
    k=(name,a)
    if k in CACHE: return CACHE[k]
    t=math.radians(a); R=np.array([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]])
    tri=FOOT[name]@R.T; mn=np.floor(tri.reshape(-1,2).min(0)); mx=np.ceil(tri.reshape(-1,2).max(0))
    w,h=int((mx[0]-mn[0])/RES)+2,int((mx[1]-mn[1])/RES)+2
    im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im)
    for tr in (tri-mn)/RES: d.polygon([tuple(p) for p in tr],fill=1)
    M=np.array(im,bool); Md=binary_dilation(M,iterations=int(CLEAR/RES))
    CACHE[k]=(M,Md,mn); return CACHE[k]
items=[]
for name,label,n in ORDER:
    for i in range(n): items.append((name,label))
area=lambda nm: mask(nm,0)[0].sum()
items.sort(key=lambda it:-area(it[0]))
G=int(BED/RES)
plates=[]
while items:
    occ=np.zeros((G,G),bool); m=int(MARGIN/RES); occ[:m,:]=occ[-m:,:]=occ[:,:m]=occ[:,-m:]=True
    placed=[]; rest=[]
    for name,label in items:
        best=None
        for a in ANG:
            M,Md,mn=mask(name,a); h,w=Md.shape
            if h>G or w>G: continue
            C=fftconvolve(occ.astype(np.float32),Md[::-1,::-1].astype(np.float32),mode='valid')
            ok=np.argwhere(C<0.5)
            if len(ok)==0: continue
            sc=(ok[:,0]+h)*G*2+ok[:,1]
            j=sc.argmin(); gy,gx=ok[j]; score=sc[j]
            if best is None or score<best[0]: best=(score,a,gy,gx)
        if best is None: rest.append((name,label)); continue
        _,a,gy,gx=best; M,Md,mn=mask(name,a)
        off=int(CLEAR/RES)  # dilated mask is same size as M (binary_dilation keeps shape)
        occ[gy:gy+M.shape[0],gx:gx+M.shape[1]]|=M
        placed.append((name,label,a,gx*RES-mn[0],gy*RES-mn[1]))
    if not placed: print('could not place',rest); break
    plates.append(placed); items=rest
print('plates:',len(plates))
# plate 00: the test swatch on its own, centred
sw=trimesh.load(f('harlequin_lace_swatch_60mm')); b=sw.bounds; sw.apply_translation([BED/2-(b[0][0]+b[1][0])/2,BED/2-(b[0][1]+b[1][1])/2,0])
sw.export(f'{OUT}/plate_00_TEST_SWATCH.stl')
try: trimesh.Scene(sw).export(f'{OUT}/plate_00_TEST_SWATCH.3mf')
except Exception as e: print('3mf skipped',e)
cols=['#C7AEEE','#F6ADCB','#FFE98C','#E3BB55','#9fd8f0','#b8e6c4']
lines=[]
for pi,pl in enumerate(plates,1):
    scene=trimesh.Scene(); parts=[]
    fig_im=Image.new('RGB',(BED*3,BED*3),'#f6f2fa'); d=ImageDraw.Draw(fig_im)
    d.rectangle([0,0,BED*3-1,BED*3-1],outline='#888',width=3)
    for k,(name,label,a,tx,ty) in enumerate(pl):
        m=MESH[name].copy(); T=trimesh.transformations.rotation_matrix(math.radians(a),[0,0,1]); T[0,3]=tx; T[1,3]=ty; m.apply_transform(T)
        scene.add_geometry(m,node_name=f'{k:02d}_{name}'); parts.append(m)
        t=math.radians(a); R=np.array([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]])
        tri=FOOT[name]@R.T+[tx,ty]
        c=cols[k%len(cols)]
        for tr in tri: d.polygon([(x*3,(BED-y)*3) for x,y in tr],fill=c)
        cx,cy=tri.reshape(-1,2).mean(0); d.text((cx*3-60,(BED-cy)*3-10),label,fill='#2c2233',font_size=22)
    d.text((10,8),f'Plate {pi} · {len(pl)} pieces · {BED}x{BED} mm (Ender 3 V3 SE)',fill='#5b3f86',font_size=30)
    fig_im.save(f'{OUT}/plate_{pi:02d}.png')
    trimesh.util.concatenate(parts).export(f'{OUT}/plate_{pi:02d}.stl')
    try: scene.export(f'{OUT}/plate_{pi:02d}.3mf')
    except Exception as e: print('3mf skipped',e)
    from collections import Counter
    cnt=Counter(l for _,l,_,_,_ in pl)
    lines.append(f'| {pi} | '+', '.join(f'{v}x {k}' if v>1 else k for k,v in cnt.items())+' |')
    print(pi,dict(cnt))
open(f'{OUT}/PLATES.md','w').write(f'''# Print plates ({BED} x {BED} mm bed)
**Print `plate_00_TEST_SWATCH` first, on its own.** Check that the honeycomb prints, the colors change at the right heights, the stones fit, and the feel is right. Then print the plates below.

Every piece uses the same color changes, so every plate prints the same way:
- 0.3 mm layers, TPU, Arachne (thin walls) on.
- Filament: **yellow at the start, then pink at Z 0.6, lavender at Z 0.9, gold at Z 1.2**.
- Each `plate_XX.3mf` keeps the pieces as separate objects. Open it in Bambu Studio, Orca or PrusaSlicer.
- `plate_XX.stl` is the same layout merged into one file.
- Pieces sit at least {CLEAR} mm apart and {MARGIN} mm in from the bed edges.
- If you print the flowstars in PETG instead of TPU, move them to their own plate.

## Ender 3 V3 SE notes
- **TPU:** direct drive handles it well. Use TPU **95A** (85A is harder to feed). Print at **20–30 mm/s**, ignoring the 250 mm/s max. Retraction 0.5–1 mm at 20 mm/s, hotend 220–230 °C, bed 45–50 °C with glue stick on the PEI sheet.
- **Color changes:** in Creality Print, right-click the layer in the preview slider and choose **Add Pause**. In Cura, use *Extensions > Post Processing > Pause at height*. Add pauses at **Z 0.6, 0.9 and 1.2**.
  - At each pause, use the printer's **Prepare > Retract/Extrude** menu to unload and load the next color.
  - Purge until the new color runs clean, wipe the nozzle, then resume.
- **First layer:** run auto-level, and slow the first layer to 15 mm/s. The thin honeycomb needs a perfect first layer.

| Plate | Contents |
|---|---|
'''+'\n'.join(lines)+f'\n\nTotal: {sum(len(p) for p in plates)} pieces on {len(plates)} plates. A different bed size can be laid out with `BED=220 python3 plates.py`.\n')
# contact sheet
ims=[Image.open(f'{OUT}/plate_{i:02d}.png').resize((384,384)) for i in range(1,len(plates)+1)]
cols_n=4; rows=math.ceil(len(ims)/cols_n); sheet=Image.new('RGB',(cols_n*394+10,rows*394+10),'#fbf7ff')
for i,im in enumerate(ims): sheet.paste(im,(10+(i%cols_n)*394,10+(i//cols_n)*394))
sheet.save(f'{OUT}/ALL_PLATES.png')
