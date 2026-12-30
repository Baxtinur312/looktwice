"""The guard: every camera frame, compare the live screen with the last accepted reading. Anything the pen, hand or a known advert
does not explain revokes permission in the same frame. It never explains WHAT changed; the reader does that afterwards."""
import numpy as np, cv2
from camsim import MM,SCR_W,SCR_H,scr2mm
from pen import _tube,LEN,R as PR
W,H=540,960; T=20
S2C=np.array([[W/SCR_W,0,0],[0,H/SCR_H,0],[0,0,1.]])
class View:
    """Fixed camera: calibrated once at installation. Turns frames into an upright 540x960 (guard) or 1080x1920 (reader) screen picture."""
    def __init__(s,cam,corner_noise=0.,seed=0):
        s.cam=cam; Hm=cam.H(); q=cv2.perspectiveTransform(np.float32([[[0,0],[SCR_W,0],[SCR_W,SCR_H],[0,SCR_H]]]),Hm)[0]; q=q+np.random.default_rng(seed).normal(0,corner_noise,q.shape); s.q=np.float32(q)
        s.Hc=cv2.getPerspectiveTransform(s.q,np.float32([[0,0],[W,0],[W,H],[0,H]])); s.Hr=cv2.getPerspectiveTransform(s.q,np.float32([[0,0],[SCR_W,0],[SCR_W,SCR_H],[0,SCR_H]]))
    def small(s,im): return cv2.warpPerspective(im,s.Hc,(W,H),flags=cv2.INTER_AREA if False else cv2.INTER_LINEAR)
    def full(s,im,k=1.):
        """k: ratio of this image's size to the calibrated camera's size (the 12 MP still is 2x the guard stream)."""
        return cv2.warpPerspective(im,s.Hr@np.diag([1/k,1/k,1.]),(SCR_W,SCR_H),flags=cv2.INTER_CUBIC)
def hand_zone(view,x,mir=1):
    """Area that the shaft, hand and forearm may cover, from the solved pen pose. 255 = certainly hand or pen. 128 = could be hand: a change here is
    blamed on the hand only if it is joined to the certain part."""
    m=np.zeros((H,W),np.uint8)
    if x is None: return m
    cam=view.cam; d=np.array([x[2],x[3],-np.sqrt(max(1e-4,1-x[2]**2-x[3]**2))]); t=np.array([x[0],x[1],0.]); Hc=view.Hc
    def add(P): 
        Q=cv2.perspectiveTransform(np.asarray(P,np.float32)[None],Hc)[0]; cv2.fillConvexPoly(m,cv2.convexHull(np.clip(Q,-9000,9000))[:,0].astype(np.int32),255)
    def ball(c,r): 
        th=np.linspace(0,2*np.pi,14,endpoint=False); v=(cam.pos-c)/np.linalg.norm(cam.pos-c); a=np.cross(v,[0,1.,0]); a/=np.linalg.norm(a); b=np.cross(v,a); return cam.project(c+r*(np.cos(th)[:,None]*a+np.sin(th)[:,None]*b))[0]
    add(_tube(cam,t,d,-2.5,LEN+3,PR+3.,PR+4.)); g=t+d*34; hd=t+d*62+np.array([4*mir,44,-6.]); el=hd+np.array([40*mir,290,-150.])
    add(np.r_[ball(g,15),ball(hd,52)]); add(np.r_[ball(hd,50),ball(el,58)]); k=np.ones((9,9),np.uint8); inner=cv2.dilate(m,k)
    add(np.r_[ball(g,26),ball(hd,74)])
    for e in ((150,230,-150),(60,290,-150),(-50,300,-150)): add(np.r_[ball(hd,68),ball(hd+np.array([e[0]*mir,e[1],e[2]]),72)])
    return np.where(inner>0,255,np.where(cv2.dilate(m,k)>0,128,0)).astype(np.uint8)
def _g(rect): return cv2.GaussianBlur(cv2.cvtColor(rect,cv2.COLOR_BGR2GRAY),(3,3),0)
def _c(rect): return cv2.cvtColor(cv2.resize(rect,(W//4,H//4),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2YCrCb)[...,1:].astype(np.int16)
class Guard:
    def __init__(s,tol=22,frac=.14,line_tol=.075): s.tol,s.frac,s.lt=tol,frac,line_tol; s.ref=None; s.known=None; s.ads=[]; s.lines=[]
    def accept(s,rect,known=None):
        """rect: clean picture of the screen we just read. known: pixels actually seen (False where the hand hid them)."""
        g=_g(rect); k=np.ones((3,3),np.uint8); s.ref=g; s.refc=rect.copy(); s.hi=cv2.dilate(g,k).astype(np.int16); s.lo=cv2.erode(g,k).astype(np.int16); s.A=None; s.known=np.ones((H,W),bool) if known is None else known.copy(); s.cc=_c(rect); s.new=np.zeros((H,W),np.uint8); s.occ=np.zeros((H,W),bool)
    def set_lines(s,boxes): s.lines=[[max(0,int(b[0]/2)-2),max(0,int(b[1]/2)-2),min(W,int(b[2]/2)+3),min(H,int(b[3]/2)+3)] for b in boxes]
    def diff(s,rect,mask):
        g=_g(rect); free=(mask<255)&s.known; f0=(mask==0)&s.known; a=s.ref[::4,::4][f0[::4,::4]].astype(np.float32); b=g[::4,::4][f0[::4,::4]].astype(np.float32)
        sh=float(np.clip(np.median(b-a),-12,12)) if a.size>50 else 0.; x=g.astype(np.int16)-int(round(sh)); return g,free,np.maximum(x-s.hi,s.lo-x),sh
    def check(s,rect,mask,target=None):
        g,free,d,sh=s.diff(rect,mask); ex=np.ones((H,W),bool)
        for a in s.ads:
            if target is None or not _hit(a,[v/2 for v in target]): ex[a[1]:a[3],a[0]:a[2]]=False
        hz=(mask>0); s.occ=mask==255
        if (mask==128).any():
            q=np.abs(_c(rect)-s.cc).max(2)>12; q=cv2.resize(q.astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST)>0; c=(((d>s.tol*.6)|q)&(mask==128))|(mask==255); c=cv2.morphologyEx(c.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)); n,l=cv2.connectedComponents(c); j=np.unique(l[mask==255]); keep=np.zeros(n,bool); keep[j]=True; keep[0]=False; s.occ=cv2.dilate((keep[l]).astype(np.uint8),np.ones((9,9),np.uint8))>0; s.occ&=hz; s.occ|=mask==255
        free&=~s.occ; ok=free&ex; r=dict(changed=False,why='',free=float(free.mean()),box=None,shift=sh)
        if free.mean()<.10: r.update(changed=True,why='covered'); return r
        bad=((d>s.tol)&ok); B=cv2.resize(bad.astype(np.float32),(W//T,H//T),interpolation=cv2.INTER_AREA); F=cv2.resize(ok.astype(np.float32),(W//T,H//T),interpolation=cv2.INTER_AREA); t=(B>s.frac*np.maximum(F,.35))&(F>.35)
        if t.any():
            n,_,st,_=cv2.connectedComponentsWithStats(t.astype(np.uint8),connectivity=8); big=st[1:][st[1:,4]>=2]
            if len(big): x0,y0=big[:,0].min(),big[:,1].min(); x1,y1=(big[:,0]+big[:,2]).max(),(big[:,1]+big[:,3]).max(); r.update(changed=True,why='area',box=[int(x0*T),int(y0*T),int(x1*T),int(y1*T)],tiles=int(big[:,4].sum())); return r
        # colour check: same brightness, different colour (a selection highlight, a greyed button)
        cd=np.abs(_c(rect)-s.cc); o4=cv2.resize(ok.astype(np.uint8),(W//4,H//4),interpolation=cv2.INTER_AREA)>0; cd=(cd-np.median(cd[o4],axis=0) if o4.any() else cd).max(2); cb=((cd>14)&(cv2.erode(o4.astype(np.uint8),np.ones((3,3),np.uint8))>0)).astype(np.float32); cb=cv2.resize(cb,(W//T,H//T),interpolation=cv2.INTER_AREA)>.5
        if cb.sum()>=2: ys,xs=np.where(cb); r.update(changed=True,why='area',box=[int(xs.min()*T),int(ys.min()*T),int((xs.max()+1)*T),int((ys.max()+1)*T)],tiles=int(cb.sum())); return r
        # fine check on every line we read: one changed digit must be enough
        z,bx=s.line_scores(g,ok); r['line']=z
        if z>s.lt: r.update(changed=True,why='line',box=bx,tiles=0)
        return r
    def line_scores(s,g,ok):
        """Compares every readable stretch of every line, about one character wide. A hidden stretch is skipped, the visible rest is still compared."""
        best=0.; bb=None; D=g.astype(np.float32)-s.ref.astype(np.float32); D[~ok]=0; s.A=D if s.A is None else .5*s.A+.5*D; D=s.A; s.cols=[]   # a short average: noise fades, a real change stays
        for b in s.lines:
            f=ok[b[1]:b[3],b[0]:b[2]]
            if f.size==0: s.cols.append(None); continue
            c=f.mean(0)>.97; h=b[3]-b[1]; w=min(len(c),max(5,int(h*.6))); s.cols.append(np.zeros(len(c),bool))
            if c.sum()<w: continue
            q=D[b[1]:b[3],b[0]:b[2]]; r=s.ref[b[1]:b[3],b[0]:b[2]]; con=max(40.,float(np.percentile(r,97)-np.percentile(r,3))); q=q-np.median(q[:,c]); e=np.where(c,(q*q).mean(0),0.); mu=np.where(c,q.mean(0),0.); k=np.ones(w)/w; full=np.convolve(c.astype(float),k,'valid')>.999
            if not full.any(): continue
            s.cols[-1]=np.convolve(full.astype(int),np.ones(w,int))[:len(c)]>0      # only stretches that were really compared count as seen
            v=float(np.sqrt(max(0.,((np.convolve(e,k,'valid')-np.convolve(mu,k,'valid')**2)*full).max())))/con      # minus the stretch's own average: a hand that blocks room light darkens smoothly, a new letter changes strokes
            if v>best: best,bb=v,b
        return best,bb
    def absorb(s,rect,mask):
        """Parts hidden by the hand when the screen was read join the reference as soon as they are seen twice, so later changes there count too."""
        nv=(mask==0)&~s.known&~s.occ; s.new[nv]+=1; s.new[~nv]=0; t=s.new>=2
        if t.any(): g=_g(rect); k=np.ones((3,3),np.uint8); s.ref[t]=g[t]; s.hi[t]=cv2.dilate(g,k)[t]; s.lo[t]=cv2.erode(g,k)[t]; s.known|=t; s.cc=np.where(cv2.resize(t.astype(np.uint8),(W//4,H//4),interpolation=cv2.INTER_AREA)[...,None]>0,_c(rect),s.cc)
    def visible(s,box,mask=None):
        """Share of a button that the camera can see right now and that was also seen when it was read."""
        b=[int(v/2) for v in box]; f=((~s.occ)&s.known)[max(0,b[1]):b[3],max(0,b[0]):b[2]]; return float(f.mean()) if f.size else 0.
def _hit(a,b): return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
