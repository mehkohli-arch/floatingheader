import os, math, pickle, numpy as np, trimesh
from PIL import Image, ImageDraw
from collections import Counter
_p=open('plates.py').read(); exec(_p[:_p.index("ANG=")])
BED=220; MARGIN=2; CLEAR=1.5
plates=pickle.load(open(os.environ.get('PKL','best_plates_220_m2_c1.5_s7.pkl'),'rb'))
# order plates: fullest first
OUT='EDC_Flowstar_Jester_Kit/04_print_plates_220mm'
import shutil; shutil.rmtree(OUT,ignore_errors=True); os.makedirs(OUT)
sw=trimesh.load(f('harlequin_lace_swatch_60mm')); b=sw.bounds; sw.apply_translation([BED/2-(b[0][0]+b[1][0])/2,BED/2-(b[0][1]+b[1][1])/2,0])
sw.export(f'{OUT}/plate_00_TEST_SWATCH.stl'); trimesh.Scene(sw).export(f'{OUT}/plate_00_TEST_SWATCH.3mf')
cols=['#C7AEEE','#F6ADCB','#FFE98C','#E3BB55','#9fd8f0','#b8e6c4','#f7c59f']
lines=[]; S=3
for pi,pl in enumerate(plates,1):
    scene=trimesh.Scene(); parts=[]
    im=Image.new('RGB',(BED*S,BED*S),'#f6f2fa'); d=ImageDraw.Draw(im); d.rectangle([0,0,BED*S-1,BED*S-1],outline='#888',width=3)
    for k,(name,label,a,tx,ty) in enumerate(pl):
        m=MESH[name].copy(); T=trimesh.transformations.rotation_matrix(math.radians(a),[0,0,1]); T[0,3]=tx; T[1,3]=ty; m.apply_transform(T)
        scene.add_geometry(m,node_name=f'{k:02d}_{name}'); parts.append(m)
        t=math.radians(a); R=np.array([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]]); tri=FOOT[name]@R.T+[tx,ty]
        for tr in tri: d.polygon([(x*S,(BED-y)*S) for x,y in tr],fill=cols[k%len(cols)])
        cx,cy=tri.reshape(-1,2).mean(0); d.text((cx*S-60,(BED-cy)*S-10),label,fill='#2c2233',font_size=20)
    d.text((10,8),f'Plate {pi} · {len(pl)} pieces · 220x220 (Ender 3 V3 SE)',fill='#5b3f86',font_size=28)
    im.save(f'{OUT}/plate_{pi:02d}.png')
    M=trimesh.util.concatenate(parts); M.export(f'{OUT}/plate_{pi:02d}.stl'); scene.export(f'{OUT}/plate_{pi:02d}.3mf')
    bb=M.bounds; assert bb[0][0]>=0 and bb[0][1]>=0 and bb[1][0]<=BED and bb[1][1]<=BED, (pi,bb)
    cnt=Counter(l for _,l,*_ in pl); lines.append(f'| {pi} | '+', '.join(f'{v}x {k}' if v>1 else k for k,v in cnt.items())+' |')
    print(pi,dict(cnt),bb[0][:2].round(1),bb[1][:2].round(1))
ims=[Image.open(f'{OUT}/plate_{i:02d}.png').resize((400,400)) for i in range(1,len(plates)+1)]
sheet=Image.new('RGB',(4*410+10,math.ceil(len(ims)/4)*410+10),'#fbf7ff')
for i,x in enumerate(ims): sheet.paste(x,(10+(i%4)*410,10+(i//4)*410))
sheet.save(f'{OUT}/ALL_PLATES.png')
open(f'{OUT}/PLATES.md','w').write(f'''# Print plates: Creality Ender 3 V3 SE (220 x 220 mm)
**Print `plate_00_TEST_SWATCH` first, on its own.** Check that the honeycomb prints, the colors change at the right heights, the stones fit, and the feel is right. Then print plates 1–{len(plates)}.

The colors in the plate pictures only tell the pieces apart. They are **not** filament colors.
- Every plate prints the same way: 0.3 mm layers, TPU 95A, Arachne (thin walls) on.
- Filament: **yellow at the start, then pink at Z 0.6, lavender at Z 0.9, gold at Z 1.2**.
- Use `plate_XX.3mf` (separate objects) or `plate_XX.stl` (merged).
- Pieces are {CLEAR} mm apart and {MARGIN} mm in from the bed edge. Don't add a brim or skirt that crosses into that space. Turn the skirt off, or set it to 1 mm away.

| Plate | Contents |
|---|---|
'''+'\n'.join(lines)+f'''

**{sum(len(p) for p in plates)} pieces on {len(plates)} plates** (plus the test swatch).
- The 6 belt pennants (216 mm long) and 6 hat panels (213 mm) barely fit a 220 bed, so each plate can only take about two of them. That makes about 8 plates the realistic minimum for this printer.

## Ender 3 V3 SE notes
- **TPU:** use 95A. Print at **20–30 mm/s** with a 15 mm/s first layer. Retraction 0.5–1 mm at 20 mm/s, hotend 220–230 °C, bed 45–50 °C with glue stick on the PEI sheet.
- **Color changes:** in Creality Print, right-click the layer slider and choose **Add Pause**. In Cura, use *Extensions > Post Processing > Pause at height*. Add pauses at Z 0.6 / 0.9 / 1.2.
  - At each pause, use **Prepare > Retract/Extrude** to swap filament.
  - Purge until the new color runs clean, wipe the nozzle, then resume.
- **Before each plate:** run auto-level. The edge pieces sit 2 mm from the bed edge.
''')
