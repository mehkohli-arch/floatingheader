# Fits the mirrored design onto each cup as photographed (handles camera skew) with affine ICP.
def _dense_contours():
    im=cv2.imread('ref_images/top_flatlay_listing.png')
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); m=cv2.inRange(hsv,(8,150,180),(25,255,255)); m[:300]=0; m[1420:]=0
    o=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(31,31)))
    cs,_=cv2.findContours(o,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    cs=sorted(sorted(cs,key=cv2.contourArea,reverse=True)[:2],key=lambda c:cv2.boundingRect(c)[0])
    return [c[:,0,:].astype(np.float64) for c in cs]
def _icp(src,dst,iters=60):
    A=np.eye(2,3)
    for _ in range(iters):
        s=src@A[:,:2].T+A[:,2]
        d2=((s[:,None,:]-dst[None,:,:])**2).sum(-1); nn=dst[d2.argmin(1)]
        # symmetric: also pull dst points to nearest src so tips are matched both ways
        nn2=s[d2.argmin(0)]
        S=np.vstack([src, src[d2.argmin(0)]]); D=np.vstack([nn, dst])
        A2,_=cv2.estimateAffine2D(S.astype(np.float32),D.astype(np.float32),method=cv2.LMEDS)
        if A2 is None: break
        if np.abs(A2-A).max()<1e-4: A=A2; break
        A=A2
    s=src@A[:,:2].T+A[:,2]; err=np.sqrt(((s[:,None,:]-dst[None,:,:])**2).sum(-1).min(1)).mean()
    return A,err
_cl,_cr=_dense_contours()
_seam=np.array([mm_to_img_left(x,y) for x,y in P.exterior.coords])
_seam_r=np.array([mm_to_img_right(x,y) for x,y in P.exterior.coords])
_sub=lambda a,n=260: a[np.linspace(0,len(a)-1,n).astype(int)]
AL,eL=_icp(_sub(_seam),_sub(_cl,400)); AR,eR=_icp(_sub(_seam_r),_sub(_cr,400))
print('fit error px  left %.1f  right %.1f'%(eL,eR))
_ml,_mr=mm_to_img_left,mm_to_img_right
def mm_to_img_left(x,y):
    X,Y=_ml(x,y); return (AL[0,0]*X+AL[0,1]*Y+AL[0,2], AL[1,0]*X+AL[1,1]*Y+AL[1,2])
def mm_to_img_right(x,y):
    X,Y=_mr(x,y); return (AR[0,0]*X+AR[0,1]*Y+AR[0,2], AR[1,0]*X+AR[1,1]*Y+AR[1,2])
