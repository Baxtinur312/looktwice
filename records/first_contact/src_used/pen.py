"""Corded pen: geometry, a renderer for the simulator, and the tracker used by the device.
Two lit colour codes sit on the shaft: code A near the tip (green then magenta), code C near the top (magenta then green).
The tip rests on the glass (a plunger switch says so), so two image points fix the whole pose."""
import numpy as np, cv2
from camsim import MM,SCR_W,SCR_H,scr2mm,mm2scr
R=4.5; LEN=165.; A=(9.,16.,23.); C=(132.,140.,148.)          # mm from the tip along the shaft: start, colour change, end
GREEN=(70,255,60); MAGENTA=(235,40,255)                       # BGR of the lit rings
def direction(pitch,yaw):
    """Unit vector from the tip up the shaft. pitch: angle to the glass. yaw: 0 = leaning straight down the screen, + = to the right."""
    p,y=np.radians(pitch),np.radians(yaw); return np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),-np.sin(p)])
def _tube(cam,tip,d,a,b,ra,rb,n=20):
    u=np.cross(d,[1.,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u); th=np.linspace(0,2*np.pi,n,endpoint=False); ring=lambda t,r:tip+d*t+r*(np.cos(th)[:,None]*u+np.sin(th)[:,None]*w)
    p,_=cam.project(np.r_[ring(a,ra),ring(b,rb)]); return cv2.convexHull(p.astype(np.float32))[:,0]
def draw_pen(scene,im,tip,pitch=62,yaw=35,which='all',lit=1.):
    """Draws the shaft from the glass upward. which: 'low' = part below the grip, 'high' = part above the hand."""
    cam=scene.cam; tip=np.asarray(tip,float); d=direction(pitch,yaw); segs=[(0,2.5,2.2,3.2,(70,70,72)),(2.5,A[0],3.4,R,(225,225,225)),(A[0],A[1],R,R,GREEN),(A[1],A[2],R,R,MAGENTA),(A[2],70,R,R,(228,228,230)),(70,C[0],R,R,(228,228,230)),(C[0],C[1],R,R,MAGENTA),(C[1],C[2],R,R,GREEN),(C[2],LEN,R,R*.8,(215,215,218))]
    if which=='low': segs=segs[:5]
    if which=='high': segs=segs[5:]
    if which!='high':
        s0=tip.copy(); e=tip+d*LEN; sh=np.array([[s0[0],s0[1],0],[e[0]-.075*e[2],e[1]-.25*e[2],0]]); p,_=cam.project(sh); w=max(2,int(np.linalg.norm(cam.project(tip+[R,0,0])[0]-cam.project(tip)[0])*2)); m=np.zeros(im.shape[:2],np.uint8); cv2.line(m,*[tuple(int(v) for v in q) for q in p],255,w); x,y,ww,hh=cv2.boundingRect(p.astype(np.int32)); x,y=max(0,x-3*w),max(0,y-3*w); S=np.s_[y:y+hh+6*w,x:x+ww+6*w]
        if m[S].size: k=cv2.GaussianBlur(m[S],(0,0),max(1.,w*.35)).astype(np.float32)/255; im[S]=np.clip(im[S]-(.7*14*scene.amb*k[...,None]+im[S]*.01*k[...,None]),0,255).astype(np.uint8)
    mk=np.zeros(im.shape[:2],np.uint8)
    for a,b,ra,rb,col in segs:
        P=_tube(cam,tip,d,a,b,ra,rb); on=col in(GREEN,MAGENTA); q=(P*8).astype(np.int32); base=np.array(col,float)*(lit if on else (.45+.6*scene.amb)); cv2.fillConvexPoly(im,q,np.clip(base,0,255).tolist(),cv2.LINE_AA,3); cv2.fillConvexPoly(mk,q,255,cv2.LINE_8,3)
        if not on: # soft highlight along the shaft
            p,_=cam.project(np.stack([tip+d*a,tip+d*b])); cv2.line(im,*[tuple(int(v) for v in z) for z in p],np.clip(base*1.12,0,255).tolist(),max(1,int(R*.5)),cv2.LINE_AA)
    return im,mk>0
def draw_hand_pen(scene,im,tip,pitch=62,yaw=35,grip=46.,hand=True,lit=1.):
    """Hand holding the pen: lower shaft, hand, then the upper shaft that sticks out above the hand."""
    im=im.copy(); im,m1=draw_pen(scene,im,tip,pitch,yaw,'low',lit); m=m1
    if hand: d=direction(pitch,yaw); g=np.asarray(tip,float)+d*grip+np.array([-3.,-2.,-6.]); im=scene.draw_hand(im,g,pitch=min(58,pitch-12),yaw=-min(20,yaw*.5),curl=.85,thumb=.9,index_bend=.35); m=m|(scene.mask if scene.mask is not None else False)
    im,m2=draw_pen(scene,im,tip,pitch,yaw,'high',lit); scene.mask=m|m2; return im
class PenTracker:
    """Finds both colour codes, checks that together they form a possible pen, and solves the tip position on the glass."""
    def __init__(s,cam): s.cam=cam; s.last=None; s.x=None; s.bg=None
    def learn(s,img,hid=None):
        """The screen as the camera saw it when it was last read. Coloured pixels that were already there cannot be the pen. hid: where the hand was."""
        s.bg=img if hid is None else np.where(hid[...,None]>0,np.uint8(0),img)
    def reset(s): s.last=None; s.x=None
    def _blobs(s,img,off,k):
        b,g,r=cv2.split(img); gm=cv2.inRange(cv2.subtract(g,cv2.max(r,b)),56,255)&cv2.inRange(g,121,255); mm=cv2.inRange(cv2.subtract(cv2.min(r,b),g),56,255)&cv2.inRange(r,121,255)&cv2.inRange(b,111,255); gm&=1; mm&=1; out=[]
        if s.bg is not None: q=cv2.split(cv2.absdiff(img,s.bg[off[1]:off[1]+img.shape[0],off[0]:off[0]+img.shape[1]])); q=cv2.inRange(cv2.max(cv2.max(q[0],q[1]),q[2]),31,255); gm&=q; mm&=q
        x,y,w,h=cv2.boundingRect(gm|mm)
        if w==0 or not gm.any() or not mm.any(): return out
        gm=gm[y:y+h,x:x+w]; mm=mm[y:y+h,x:x+w]; off=off+np.array([x,y])
        dg=cv2.dilate(gm,np.ones((3,3),np.uint8),iterations=2); dm=cv2.dilate(mm,np.ones((3,3),np.uint8),iterations=2); touch=dg&dm
        if not touch.any(): return out
        ng,lg,sg,cg=cv2.connectedComponentsWithStats(gm); nm,lm,sm,cm=cv2.connectedComponentsWithStats(mm); n,lt,st,ct=cv2.connectedComponentsWithStats(touch); seen=set()
        for i in range(1,n):
            x,y,w,h,_=st[i]; x0,y0=max(0,x-3),max(0,y-3); G=np.bincount(lg[y0:y+h+3,x0:x+w+3].ravel(),minlength=1); M=np.bincount(lm[y0:y+h+3,x0:x+w+3].ravel(),minlength=1); G[0]=0; M[0]=0
            if G.max()==0 or M.max()==0: continue
            a,c=int(G.argmax()),int(M.argmax())
            if (a,c) in seen: continue
            seen.add((a,c)); Ag,Am=sg[a,4],sm[c,4]
            if min(Ag,Am)<10 or max(Ag,Am)>k*4000 or max(Ag,Am)/min(Ag,Am)>4.5: continue
            pg,pm=cg[a]+off,cm[c]+off; out.append((pg,pm,Ag,Am))
        return out
    def _pred(s,x):
        """x = tip_x, tip_y (mm), dir_x, dir_y. Returns the image points of the four band centres."""
        dz=-np.sqrt(max(1e-4,1-x[2]**2-x[3]**2)); d=np.array([x[2],x[3],dz]); t=np.array([x[0],x[1],0.]); return s.cam.project(np.stack([t+d*(A[0]+A[1])/2,t+d*(A[1]+A[2])/2,t+d*(C[0]+C[1])/2,t+d*(C[1]+C[2])/2]))[0]
    def _solve(s,obs,x0,use):
        x=np.array(x0,float); W=np.repeat(use,2).astype(float); lam=1e-3; f=lambda x:((s._pred(x)-obs).ravel()*W)
        r=f(x); c=r@r
        for _ in range(12):
            J=np.stack([(f(x+e)-r)/1e-3 for e in np.eye(4)*1e-3],1); H=J.T@J; dx=-np.linalg.solve(H+lam*np.diag(np.diag(H)+1e-9),J.T@r); y=x+dx; n=np.hypot(y[2],y[3])
            if n>.985: y[2:]*=.985/n
            r2=f(y); c2=r2@r2
            if c2<c: done=c-c2<1e-6*c; x,r,c=y,r2,c2; lam*=.4
            else: lam*=6; done=lam>1e6
            if done: break
        return x,np.sqrt(c/max(1,use.sum()))
    def __call__(s,img):
        H,W=img.shape[:2]; k=W/1296
        def search(roi):
            x0,y0,x1,y1=roi; return s._blobs(img[y0:y1,x0:x1],np.array([x0,y0]),k)
        tries=[]
        if s.last is not None:
            lo,hi=s.last.min(0)-90*k,s.last.max(0)+90*k; tries.append((max(0,int(lo[0])),max(0,int(lo[1])),min(W,int(hi[0])),min(H,int(hi[1]))))
        tries.append((0,0,W,H)); best=None
        for roi in tries:
            B=search(roi)
            for i,a in enumerate(B):
                for j,c in enumerate(B):
                    if i==j: continue
                    v=c[0]*.5+c[1]*.5-(a[0]*.5+a[1]*.5); n=np.linalg.norm(v)
                    if n<8: continue
                    v/=n
                    if (a[1]-a[0])@v<=0 or (c[0]-c[1])@v<=0: continue   # order along the shaft must be green, magenta ... magenta, green
                    obs=np.array([a[0],a[1],c[1],c[0]]); t0=s._plane((a[0]+a[1])/2); x,e=s._solve(obs,s.x if s.x is not None else [t0[0]-3,t0[1]-8,.3,.45],np.ones(4))
                    if best is None or e<best[1]: best=(x,e,obs,np.array([a[2],a[3],c[3],c[2]],float))
            if best is not None and best[1]<3.5*k: break
        if best is None or best[1]>3.5*k: s.last=None; s.x=None; return None
        # the same two codes can fit a pen tilted toward or away from the camera: try several tilts, keep the one whose size also fits
        x0,_,obs,area=best; cand=[]
        if s.x is not None and best[1]<1.2*k and np.abs(x0-s.x)[2:].max()<.12:   # already locked on and the size still fits: no need to search other tilts
            s._bias(x0); v=np.median(area/np.maximum(s.area,1))
            if .8<v<1.25: cand=[(0,x0,None)]
        for dx,dy in [] if cand else ([(x0[2],x0[3])] if s.x is not None else [])+[(x0[2],x0[3]),(.1,.3),(.5,.3),(.2,.75),(-.3,.4),(.7,.6)]:
            x=np.array([x0[0],x0[1],dx,dy]); x,e=s._solve(obs,x,np.ones(4))
            if any(np.abs(x-c[1]).max()<.05 for c in cand): continue
            off=s._bias(x); v=area/np.maximum(s.area,1); cand.append((e+6*k*abs(np.log(np.clip(np.median(v),.2,5))),x,v))
        cand.sort(key=lambda c:c[0]); x=cand[0][1]
        for _ in range(2):   # a band seen at an angle is not centred on the shaft axis: correct with the modelled outline
            off=s._bias(x); s.vis=area/np.maximum(s.area,1); w=np.clip((s.vis-.55)/.3,.02,1); x,e=s._solve(obs-off,x,w)
        p=mm2scr(x[:2]); s.last=obs; s.x=x; return dict(tip=p,err=e,dir=x[2:],obs=obs,vis=s.vis,ok=bool(s.vis.min()>.7 and s.vis.max()<1.25 and e<2.*k))
    def _bias(s,x):
        d=np.array([x[2],x[3],-np.sqrt(max(1e-4,1-x[2]**2-x[3]**2))]); t=np.array([x[0],x[1],0.]); ax=s._pred(x); out=[]; s.area=[]
        # later bands are painted over the end cap of earlier ones, so remove the overlap before taking the centre
        for (a,b),(u,v),q in (((A[0],A[1]),(A[1],A[2]),ax[0]),((A[1],A[2]),None or (A[2],70),ax[1]),((C[0],C[1]),(C[1],C[2]),ax[2]),((C[1],C[2]),(C[2],LEN),ax[3])):
            P=_tube(s.cam,t,d,a,b,R,R); Q=_tube(s.cam,t,d,u,v,R,R); o=np.floor(np.minimum(P.min(0),q))-2; z=np.ceil(P.max(0)-o).astype(int)+3; m=np.zeros((z[1]*4,z[0]*4),np.uint8); cv2.fillConvexPoly(m,((P-o)*4*8).astype(np.int32),1,cv2.LINE_8,3); cv2.fillConvexPoly(m,((Q-o)*4*8).astype(np.int32),0,cv2.LINE_8,3); M=cv2.moments(m,True)
            out.append((np.array([M['m10'],M['m01']])/M['m00']/4+o-q) if M['m00']>0 else np.zeros(2)); s.area.append(M['m00']/16)
        return np.array(out)
    def _plane(s,p):
        d=np.linalg.inv(s.cam.K)@np.array([p[0],p[1],1.]); d=d@s.cam.R; t=-s.cam.pos[2]/d[2]; return (s.cam.pos+d*t)[:2]
def shaft_mask(cam,x,w,h,H_can,grow=1.6):
    """Canonical-pixel area the pen and hand may cover, predicted from the solved pose (generous on the grip side)."""
    d=np.array([x[2],x[3],-np.sqrt(max(1e-4,1-x[2]**2-x[3]**2))]); t=np.array([x[0],x[1],0.]); m=np.zeros((h,w),np.uint8); P=np.r_[_tube(cam,t,d,-3,LEN,R*grow+3,R*grow+4)]; Q=cv2.perspectiveTransform(P[None].astype(np.float32),H_can)[0]; cv2.fillConvexPoly(m,Q.astype(np.int32),255); return m
