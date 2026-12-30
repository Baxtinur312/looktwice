"""Finds and tracks the kiosk panel, rectifies it, and detects any change the hand does not explain."""
import numpy as np, cv2
CW,CH=540,960                                   # canonical size used by the watchdog
CORN=np.float32([[0,0],[1080,0],[1080,1920],[0,1920]])
def find_screen(img):
    """First lock-on: the largest lit, roughly rectangular region with a plausible aspect ratio."""
    g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY); s=640/max(g.shape); q=cv2.GaussianBlur(cv2.resize(g,None,fx=s,fy=s,interpolation=cv2.INTER_AREA),(0,0),1.2); best=None
    cands=[]
    for t in (cv2.threshold(q,0,255,cv2.THRESH_OTSU)[0]*k for k in (.5,.7,.9,1.,1.15)):
        cands.append(((q>t)*255).astype(np.uint8))
    e=cv2.dilate(cv2.Canny(q,30,90),np.ones((3,3),np.uint8)); cands.append(e)
    for m in cands:
        m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        for c in sorted(cs,key=cv2.contourArea,reverse=True)[:3]:
            h=cv2.convexHull(c); A=cv2.contourArea(h)
            if A<.06*q.size: continue
            for ep in (.015,.03,.05,.08):
                p=cv2.approxPolyDP(h,ep*cv2.arcLength(h,True),True)
                if len(p)==4: break
            if len(p)!=4: continue
            p=order(p[:,0].astype(np.float32)); w=(np.linalg.norm(p[1]-p[0])+np.linalg.norm(p[2]-p[3]))/2; hh=(np.linalg.norm(p[3]-p[0])+np.linalg.norm(p[2]-p[1]))/2
            fill=cv2.contourArea(c)/A; sc=A*fill*(1 if .8<hh/w<3.2 else .1)
            if best is None or sc>best[0]: best=(sc,p/s)
    if best is None: return None
    q=best[1]
    for _ in range(3):
        r=refine_quad(g,q,rad=14)
        if r is None: break
        q=r[0]
    return q
def order(p):
    c=p.mean(0); a=np.arctan2(p[:,1]-c[1],p[:,0]-c[0]); p=p[np.argsort(a)]; k=np.argmin(p.sum(1)); return np.roll(p,-k,0).astype(np.float32)
def refine_quad(g,q,rad=12,n=60,min_in=12):
    """Snap each side to the lit-panel / dark-bezel edge. Robust to a hand crossing one or two sides."""
    H,W=g.shape; L=[]; tot=0
    for i in range(4):
        a,b=q[i],q[(i+1)%4]; d=b-a; ln=np.linalg.norm(d); 
        if ln<20: return None
        d/=ln; nrm=np.float32([d[1],-d[0]]); t=np.linspace(.04,.96,n)[:,None]; P=a+t*(b-a); o=np.arange(-rad,rad+1,.5,dtype=np.float32); S=P[:,None]+o[None,:,None]*nrm
        v=cv2.remap(g,S[...,0].astype(np.float32),S[...,1].astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        gr=v[:,:-4]-v[:,4:]; gr*=np.exp(-(o[2:-2]/(rad*.75))**2)[None]   # inside brighter than outside
        k=gr.argmax(1); mx=gr[np.arange(n),k]; ok=mx>8
        if ok.sum()<min_in: L.append((a,d,0)); continue
        off=o[2:-2][k]; pts=(P+off[:,None]*nrm)[ok].astype(np.float32); vx,vy,x0,y0=cv2.fitLine(pts,cv2.DIST_WELSCH,0,.01,.01).ravel(); r=np.abs((pts-[x0,y0])@np.float32([-vy,vx])); g2=r<max(1.2,np.median(r)*2.5)
        if g2.sum()>=min_in: vx,vy,x0,y0=cv2.fitLine(pts[g2],cv2.DIST_HUBER,0,.01,.01).ravel()
        L.append((np.float32([x0,y0]),np.float32([vx,vy]),int(g2.sum()))); tot+=1
    out=[]
    for i in range(4):
        (p,d,_),(p2,d2,_)=L[i-1],L[i]; A=np.array([d,-d2]).T
        if abs(np.linalg.det(A))<1e-3: return None
        out.append(p+np.linalg.solve(A,p2-p)[0]*d)
    return np.float32(out),tot,[x[2] for x in L]
class ScreenTracker:
    def __init__(s): s.q=None; s.prev=None; s.pts=None; s.v=np.zeros((4,2),np.float32); s.bad=0
    def update(s,img):
        g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY) if img.ndim==3 else img
        if s.q is None: s.q=find_screen(img); s.prev=g; s.v[:]=0; return s.q
        # coarse motion from optical flow of points near the bezel and on the panel, then snap to the edges
        pr=s.q.copy(); small=.5; a,b=[cv2.resize(x,None,fx=small,fy=small,interpolation=cv2.INTER_AREA) for x in (s.prev,g)]
        U=np.float32([(s.q[i]*(1-t)+s.q[(i+1)%4]*t) for i in range(4) for t in (0.02,.12,.25,.4,.6,.75,.88)])[:,None]*small
        n,st,er=cv2.calcOpticalFlowPyrLK(a,b,U,None,winSize=(21,21),maxLevel=3); ok=st.ravel()>0
        if ok.sum()>=8:
            M,inl=cv2.findHomography(U[ok],n[ok],cv2.RANSAC,2.)
            if M is not None and inl.sum()>=8: pr=cv2.perspectiveTransform(s.q[None]*small,M.astype(np.float32))[0]/small
        r=refine_quad(g,pr,rad=9); s.prev=g
        if r is None or r[1]<3: s.bad+=1; s.q=pr.astype(np.float32); s.ok=False
        else:
            q=r[0]; j=np.abs(q-pr).max()
            if j>25: s.bad+=1; s.ok=False; s.q=pr.astype(np.float32)
            else: s.q=q; s.bad=0; s.ok=True
        if s.bad>12: s.q=None
        return s.q
def H_canon(q,w=1080,h=1920): return cv2.getPerspectiveTransform(np.float32(q),np.float32([[0,0],[w,0],[w,h],[0,h]]))
def rectify(img,q,w=CW,h=CH,interp=cv2.INTER_LINEAR): return cv2.warpPerspective(img,H_canon(q,w,h),(w,h),flags=interp)
def hand_mask(pts_scr,w=CW,h=CH,grow=26,arm=None):
    """Region the hand may explain, in canonical pixels: landmark hull, forearm, and a margin for blur and shadow."""
    m=np.zeros((h,w),np.uint8)
    if pts_scr is None: return m
    P=(np.asarray(pts_scr)*[w/1080,h/1920]).astype(np.float32); P=np.clip(P,-4000,4000); cv2.fillConvexPoly(m,cv2.convexHull(P).astype(np.int32),255)
    wr,mc=P[0],P[9]; d=wr-mc; n=np.linalg.norm(d)+1e-6; d/=n; pw=np.linalg.norm(P[5]-P[17])*.75+8; s=np.float32([-d[1],d[0]]); far=wr+d*1600
    cv2.fillConvexPoly(m,np.int32([wr+s*pw,wr-s*pw,far-s*pw*2.6,far+s*pw*2.6]),255)
    return cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*grow+1,2*grow+1)))
class Watchdog:
    """Fails closed: any unexplained difference from the accepted screen revokes permission in the same frame."""
    T=20
    def __init__(s,tol=20,frac=.12,min_tiles=2): s.ref=None; s.tol,s.frac,s.mt=tol,frac,min_tiles; s.crit=None
    def _g(s,rect): return cv2.GaussianBlur(cv2.cvtColor(rect,cv2.COLOR_BGR2GRAY),(3,3),0)
    def accept(s,rect):
        g=s._g(rect); k=np.ones((5,5),np.uint8); s.ref=g; s.hi=cv2.dilate(g,k).astype(np.int16); s.lo=cv2.erode(g,k).astype(np.int16); s.gain=1.
    def set_critical(s,boxes): s.crit=boxes   # canonical 1080x1920 boxes that must be visible and unchanged
    def check(s,rect,mask):
        g=s._g(rect); free=mask==0
        if free.mean()<.12: return dict(changed=True,why='covered',tiles=0,free=float(free.mean()))
        a=s.ref[::4,::4][free[::4,::4]].astype(np.float32); b=g[::4,::4][free[::4,::4]].astype(np.float32); sh=np.float32(np.median(b-a)); sh=float(np.clip(sh,-14,14))
        x=g.astype(np.int16)-int(round(sh)); d=np.maximum(x-s.hi,s.lo-x); bad=((d>s.tol)&free).astype(np.uint8); T=s.T; h,w=g.shape
        B=cv2.resize(bad.astype(np.float32),(w//T,h//T),interpolation=cv2.INTER_AREA); F=cv2.resize(free.astype(np.float32),(w//T,h//T),interpolation=cv2.INTER_AREA)
        t=(B>s.frac*np.maximum(F,.3))&(F>.3); n=int(t.sum()); con=0
        if n: k,_,st,_=cv2.connectedComponentsWithStats(t.astype(np.uint8),connectivity=8); con=int(st[1:,4].max()) if k>1 else 0
        r=dict(changed=con>=s.mt,why='tiles' if con>=s.mt else '',tiles=n,con=con,shift=sh,free=float(free.mean()),map=t)
        if s.crit is not None and not r['changed']:
            for bx in s.crit:
                x0,y0,x1,y1=[int(v/2) for v in bx]; f=free[y0:y1,x0:x1]
                if f.size and f.mean()>.25 and bad[y0:y1,x0:x1].sum()/max(1,f.sum())>.02: r.update(changed=True,why='critical'); break
        return r
