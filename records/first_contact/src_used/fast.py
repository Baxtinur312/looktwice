"""Fast frame maker for long simulated runs: same picture as camsim.Scene.finish, but only the part near the hand is recomputed."""
import numpy as np, cv2
from camsim import scr2mm
from pen import draw_hand_pen
class Stream:
    def __init__(s,scene): s.s=scene; s.cache={}; s.order=[]; s.keep=4; s.K=int(3*max(.8,scene.blur)+3)
    def _opt(s,im,off=(0,0)):
        c=s.s
        if c.glare>0: h,w=im.shape[:2]; im=cv2.add(im,s._gl()[off[1]:off[1]+h,off[0]:off[0]+w],dtype=cv2.CV_8U)
        return cv2.GaussianBlur(im,(0,0),c.blur) if c.blur>0 else im
    def _gl(s):
        if not hasattr(s,'g'): s.g=cv2.merge([np.clip(s.s.gl*255*s.s.glare,0,255).astype(np.uint8)]*3)
        return s.g
    def bg(s,screen,key):
        if key not in s.cache:
            b=s.s.bg_frame(screen); s.cache[key]=(b,s._opt(b)); s.order.append(key)
            if len(s.order)>s.keep: s.cache.pop(s.order.pop(0),None)
        return s.cache[key]
    def frame(s,screen,key,tip=None,pitch=60,yaw=35,motion=0,hand=True,mix=None):
        """tip: screen px (or None: pen away). mix: (old screen, old key, share of new) while the panel is changing picture."""
        b,f=s.bg(screen,key)
        if mix is not None: b0,f0=s.bg(mix[0],mix[1]); b=cv2.addWeighted(b0,1-mix[2],b,mix[2],0); f=cv2.addWeighted(f0,1-mix[2],f,mix[2],0)
        s.s.mask=None
        if tip is None: out=f
        else:
            im=draw_hand_pen(s.s,b,scr2mm(tip),pitch=pitch,yaw=yaw,hand=hand); m=s.s.mask; d=(im[::4,::4]!=b[::4,::4]).any(2); ys=np.flatnonzero(d.any(1))*4; xs=np.flatnonzero(d.any(0))*4; out=f
            if len(ys):
                H,W=b.shape[:2]; k=s.K; y0,y1,x0,x1=max(0,ys[0]-2*k-6),min(H,ys[-1]+2*k+6),max(0,xs[0]-2*k-6),min(W,xs[-1]+2*k+6); r=im[y0:y1,x0:x1]; r=s._opt(r,(x0,y0))
                if motion>1: L=int(motion)|1; q=np.zeros((L,L),np.float32); q[L//2]=1/L; r=cv2.filter2D(r,-1,q)
                a,c,e,g=(k if y0>0 else 0),(k if y1<H else 0),(k if x0>0 else 0),(k if x1<W else 0); out=f.copy(); out[y0+a:y1-c,x0+e:x1-g]=r[a:r.shape[0]-c,e:r.shape[1]-g]
        c=s.s
        if c.noise>0:
            H,W=out.shape[:2]
            if not hasattr(c,'_nz'): c._nz=np.clip(cv2.GaussianBlur(c.r.normal(0,c.noise*1.6,(H+64,W+64,3)).astype(np.float32),(0,0),.7),-60,60).astype(np.int16)
            a,e=c.r.integers(0,64,2); out=cv2.add(out,c._nz[a:a+H,e:e+W],dtype=cv2.CV_8U)
        return out
