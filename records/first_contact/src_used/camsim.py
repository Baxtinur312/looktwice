"""Simulated camera looking at a flat kiosk screen with a real 3D hand in front of it. Units mm; z<0 is the user's side."""
import numpy as np, cv2
from hand3d import Hand
SCR_W,SCR_H=1080,1920; MM=298.0/1080   # 24-inch portrait panel, 298 x 530 mm
SKIN=[(150,180,224),(120,155,205),(90,125,180),(60,90,140),(45,65,100)]  # BGR
class Camera:
    def __init__(s,pos,look,fov=70,size=(1280,720),roll=0,k1=0.0):
        s.pos=np.asarray(pos,float); s.size=size; W,H=size; f=.5*max(W,H)/np.tan(np.radians(fov)/2); s.K=np.array([[f,0,W/2],[0,f,H/2],[0,0,1.]])
        z=np.asarray(look,float)-s.pos; z/=np.linalg.norm(z); d=np.array([0,1.,0]); d=d-z*(d@z); d/=np.linalg.norm(d); x=np.cross(d,z)
        c,sn=np.cos(np.radians(roll)),np.sin(np.radians(roll)); s.R=np.stack([c*x+sn*d,-sn*x+c*d,z])
    def project(s,X):
        Y=(np.asarray(X,float)-s.pos)@s.R.T; p=Y@s.K.T; return p[...,:2]/p[...,2:3],Y[...,2]
    def H(s):
        """screen px -> image px"""
        S=np.array([[MM,0,-SCR_W*MM/2],[0,MM,-SCR_H*MM/2],[0,0,0],[0,0,1.]]); P=s.K@np.c_[s.R,-s.R@s.pos]; H=P@S; return H/H[2,2]
def scr2mm(p,z=0.): p=np.asarray(p,float); return np.array([(p[0]-SCR_W/2)*MM,(p[1]-SCR_H/2)*MM,z])
def mm2scr(m): return np.array([m[0]/MM+SCR_W/2,m[1]/MM+SCR_H/2])
def _fill(m,T):
    for t in T: cv2.fillConvexPoly(m,t,255)
class Scene:
    def __init__(s,cam,seed=0,bright=1.,ambient=.35,glare=0.,noise=4.,blur=.6,motion=0,skin=1,side='right',scale=1.0,jpeg=None,wall=None):
        s.cam=cam; s.r=np.random.default_rng(seed); s.b,s.amb,s.glare,s.noise,s.blur,s.motion=bright,ambient,glare,noise,blur,motion
        s.hand=Hand(side); s.skin=np.array(SKIN[skin],float); s.scale=scale; s.F=s.hand.F; W,H=cam.size
        g=s.r.uniform(40,120) if wall is None else wall; small=s.r.normal(g,14,(H//40+2,W//40+2,3)); s.bg=np.clip(cv2.resize(small,(W,H),interpolation=cv2.INTER_CUBIC),0,255).astype(np.uint8)
        s.gl=np.zeros((H,W),np.float32)
        if glare>0:
            Hm=cam.H()
            for _ in range(s.r.integers(1,4)):
                q=cv2.perspectiveTransform(np.float32([[[s.r.uniform(100,980),s.r.uniform(100,1800)]]]),Hm)[0,0]
                m=np.zeros((H,W),np.float32); cv2.ellipse(m,tuple(int(v) for v in q),(int(s.r.uniform(20,70)),int(s.r.uniform(10,30))),float(s.r.uniform(0,180)),0,360,1.,-1); s.gl+=cv2.GaussianBlur(m,(0,0),s.r.uniform(8,22))
        s.mask=None
    def bg_frame(s,screen):
        """Everything except the hand. Cache this while the screen is unchanged."""
        W,H=s.cam.size; Hm=s.cam.H(); im=(s.bg*(.4+.6*s.amb)).astype(np.uint8)
        fr=np.float32([[-45,-60],[SCR_W+45,-60],[SCR_W+45,SCR_H+60],[-45,SCR_H+60]])[None]; cv2.fillConvexPoly(im,cv2.perspectiveTransform(fr,Hm)[0].astype(np.int32),(28,28,30),cv2.LINE_AA)
        # area-correct downsampling: shrink the source first when the camera sees the screen smaller than native
        c=cv2.perspectiveTransform(np.float32([[[0,0],[SCR_W,0],[SCR_W,SCR_H],[0,SCR_H]]]),Hm)[0]; r=max(np.linalg.norm(c[0]-c[1])/SCR_W,np.linalg.norm(c[1]-c[2])/SCR_H,np.linalg.norm(c[2]-c[3])/SCR_W); q=min(1.,max(.25,r*1.3))
        src=cv2.resize(screen,None,fx=q,fy=q,interpolation=cv2.INTER_AREA) if q<1 else screen; M=Hm@np.diag([1/q,1/q,1])
        w=cv2.warpPerspective(src,M,(W,H),flags=cv2.INTER_LINEAR); m=cv2.warpPerspective(np.full(src.shape[:2],255,np.uint8),M,(W,H)); w=cv2.convertScaleAbs(w,alpha=s.b,beta=s.amb*14); a=cv2.merge([m]*3)
        return cv2.add(cv2.multiply(im,cv2.bitwise_not(a),scale=1/255),cv2.multiply(w,a,scale=1/255))
    def draw_hand(s,im,tip_mm,**kw):
        v=s.hand.place(tip_mm,scale=s.scale,**kw); p,d=s.cam.project(v); H,W=im.shape[:2]
        if (d<20).any(): return im
        F=s.F; sh=v.copy(); sh[:,2]=0; sh[:,0]+=-.075*v[:,2]; sh[:,1]+=-v[:,2]*.25; ps,_=s.cam.project(sh)
        # forearm: a tapered tube continuing from the wrist
        wr=v[s.hand.wrist_ring]; c0=wr.mean(0); fd=c0-v[s.hand.palm_ring].mean(0); fd/=np.linalg.norm(fd); r0=np.linalg.norm(wr-c0,axis=1).mean()
        u=np.cross(fd,[1.,0,0]); u/=np.linalg.norm(u); w2=np.cross(fd,u); th=np.linspace(0,2*np.pi,17)[:-1]
        rings=[c0+fd*(L-12)+(r0*k)*(np.cos(th)[:,None]*u*.85+np.sin(th)[:,None]*w2*1.08) for L,k in ((-14,1.),(60,1.1),(140,1.3),(230,1.45))]; av=np.concatenate(rings); ap,ad=s.cam.project(av)
        x0,y0=np.floor(np.minimum(np.minimum(p.min(0),ps.min(0)),ap.min(0)) if (ad>20).all() else np.minimum(p.min(0),ps.min(0))).astype(int)-30; x1,y1=np.ceil(np.maximum(np.maximum(p.max(0),ps.max(0)),ap.max(0)) if (ad>20).all() else np.maximum(p.max(0),ps.max(0))).astype(int)+30
        x0,y0,x1,y1=max(0,x0),max(0,y0),min(W,x1),min(H,y1); s.mask=None
        if x1-x0<4 or y1-y0<4: return im
        out=im.copy(); R=out[y0:y1,x0:x1]; O=np.array([x0,y0]); k4=4; q=max(1,k4)
        m=np.zeros(((y1-y0)//q+1,(x1-x0)//q+1),np.uint8); e=ps[F]; ar=(e[:,1,0]-e[:,0,0])*(e[:,2,1]-e[:,0,1])-(e[:,1,1]-e[:,0,1])*(e[:,2,0]-e[:,0,0]); _fill(m,((e[ar>0]-O)/q).astype(np.int32)); m=cv2.GaussianBlur(m,(0,0),2.6); m=cv2.resize(m,(x1-x0,y1-y0))
        R[:]=cv2.subtract(R,cv2.merge([cv2.convertScaleAbs(m,alpha=(.85*14*s.amb+1.8)/255)]*3))   # an LCD emits light, so a shadow only removes the room light it reflects
        tri=v[F]; n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
        iv=s.hand.weld; acc=np.zeros((iv.max()+1,3)); [np.add.at(acc,iv[F[:,k]],n) for k in range(3)]; vn=acc[iv]; vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-9
        c=tri.mean(1); vis=(n*(s.cam.pos-c)).sum(1)
        if (vis>0).mean()<.3: vn=-vn; vis=-vis
        L1=np.array([-.3,-.85,-.45]); L1/=np.linalg.norm(L1)
        def shade(fn): l=np.clip(fn@L1,0,1); return (.42+.62*l)*(.45+.75*s.amb)+.18*np.clip(fn[:,2],0,1)*s.b, l**12*.12
        sc,sp=shade(vn[F].mean(1)); red=np.exp(-(np.linalg.norm(c-np.asarray(tip_mm),axis=1)/11)**2)[:,None]*np.array([-8,-14,8.])
        col=np.clip((s.skin+red)*sc[:,None]+sp[:,None]*160,0,255); mk=np.zeros(R.shape[:2],np.uint8); lay=R.copy()
        if (ad>20).all():
            T=[]; 
            for g in range(3):
                for i in range(16):
                    a,b,e,f=g*16+i,g*16+(i+1)%16,(g+1)*16+i,(g+1)*16+(i+1)%16; T+=[(a,b,e),(b,f,e)]
            T=np.array(T); at=av[T]; an=(at.mean(1)-(c0+fd*np.clip(((at.mean(1)-c0)@fd),0,None)[:,None])); an/=np.linalg.norm(an,axis=1,keepdims=True)+1e-9; avs=(an*(s.cam.pos-at.mean(1))).sum(1)>0; a1,a2=shade(an); ac=np.clip(s.skin*a1[:,None]+a2[:,None]*160,0,255); ab=((ap[T]-O)*8).astype(np.int32)
            for k in np.argsort(-ad[T].mean(1)):
                if avs[k]: cv2.fillConvexPoly(lay,ab[k],ac[k].tolist(),cv2.LINE_8,3)
            _fill(mk,(ap[T]-O).astype(np.int32))
        big=((p[F]-O)*8).astype(np.int32); cl=col.tolist()
        for k in np.argsort(-d[F].mean(1)):
            if vis[k]>0: cv2.fillConvexPoly(lay,big[k],cl[k],cv2.LINE_8,3)
        _fill(mk,(p[F[vis>-.05*np.abs(vis).max()]]-O).astype(np.int32)); sm=cv2.GaussianBlur(lay,(5,5),0); M=mk>0; cv2.copyTo(sm,mk,R)
        s.mask=np.zeros((H,W),bool); s.mask[y0:y1,x0:x1]=M; return out
    def finish(s,im,motion=None):
        if s.glare>0: im=np.clip(im.astype(np.float32)+s.gl[...,None]*255*s.glare,0,255).astype(np.uint8)
        if s.blur>0: im=cv2.GaussianBlur(im,(0,0),s.blur)
        L=s.motion if motion is None else motion
        if L and L>1: k=np.zeros((int(L),int(L)),np.float32); k[int(L)//2]=1./int(L); im=cv2.filter2D(im,-1,k)
        if s.noise>0:
            H,W=im.shape[:2]
            if not hasattr(s,'_nz'): s._nz=np.clip(cv2.GaussianBlur(s.r.normal(0,s.noise*1.6,(H+64,W+64,3)).astype(np.float32),(0,0),.7),-60,60).astype(np.int16)
            a,b=s.r.integers(0,64,2); im=cv2.add(im,s._nz[a:a+H,b:b+W],dtype=cv2.CV_8U)
        return im
    def frame(s,screen,tip_px=None,height=0.,bg=None,**kw):
        im=s.bg_frame(screen) if bg is None else bg
        s.mask=None
        if tip_px is not None: im=s.draw_hand(im,scr2mm(tip_px,-height),**kw)
        return s.finish(im)
def preset(name,seed=0,jitter=1.):
    """Camera placements to compare. All see the full panel."""
    r=np.random.default_rng(seed); j=lambda a:r.uniform(-a,a)*jitter
    if name=='chest': return Camera([j(40),60+j(40),-430+j(30)],[j(12),10+j(12),0],fov=84,size=(1080,1440),roll=j(4))
    if name=='top': return Camera([j(20),-330+j(10),-270+j(15)],[j(8),-20+j(8),0],fov=100,size=(1080,1440),roll=j(2))
    if name=='side': return Camera([-300+j(15),-120+j(30),-330+j(20)],[10+j(8),j(10),0],fov=92,size=(1080,1440),roll=j(3))
    if name=='head': return Camera([j(50),-300+j(40),-420+j(30)],[j(12),-10+j(15),0],fov=84,size=(1080,1440),roll=j(5))
    raise KeyError(name)
