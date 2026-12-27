import os
os.environ['PREVONLY']='1'
_h=open('hatlace.py').read(); exec(_h[:_h.index("# hat points (mm)")])
_b=open('belt3.py').read(); SR=30.0; HOLE=2.3
exec(_b[_b.index("def flowstar(side,end=None):"):_b.index("PEN={")])
BAND_L=140; BAND_H=45
bands={k:scaled_lace(box(-BAND_L/2,-BAND_H/2,BAND_L/2,BAND_H/2),c) for k,c in [('A','lavender'),('B','pink')]}
star=flowstar('B')
fig=plt.figure(figsize=(24,6)); fig.patch.set_facecolor('#fbf7ff')
a=fig.add_axes([0.0,0.05,1,0.8]); a.set_aspect('equal'); a.axis('off')
xs=[-1.5*BAND_L-6,-0.5*BAND_L-2,0.5*BAND_L+2,1.5*BAND_L+6]
for x,k in zip(xs,['A','B','A','B']):
    G,S=bands[k]; a.add_patch(Rectangle((x-BAND_L/2-3,-BAND_H/2-3),BAND_L+6,BAND_H+6,fc='#2c2233',zorder=0)); draw(a,G,S,x,0)
G,S=star; draw(a,G,[(x,y,r) for x,y,r in S],0,0,zoff=300)
a.add_patch(Circle((0,0),3.4,fc='#E3BB55',ec='#8a6418',zorder=400))
a.set_xlim(xs[0]-BAND_L/2-8,xs[-1]+BAND_L/2+8); a.set_ylim(-SR-6,SR+4)
a.set_title('Hat trim (brim band): lavender A · pink B · lavender A · pink B = 56 cm, belt flowstar (halo) at front centre',color='#5b3f86',fontsize=14,fontweight='bold')
fig.savefig('PREVIEW_hat_trim.png',dpi=100,bbox_inches='tight'); print('ok')
