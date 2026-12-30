"""Fingertip tracker: MediaPipe palm detector (192x192) + hand landmarks (224x224), Apache-2.0.
DEEPX publishes compiled .dxnn builds of both at these input sizes, so this file has one inference call each to swap."""
import os,numpy as np,cv2,onnxruntime as ort
R=os.path.join(os.path.dirname(__file__),'..','models')
def _anchors():
    a=[]
    for g,n in ((24,2),(12,6)):
        for y in range(g):
            for x in range(g): a+= [[(x+.5)/g,(y+.5)/g]]*n
    return np.float32(a)
class HandTracker:
    def __init__(s,threads=1,palm_thresh=.35,lm_thresh=.4):
        o=ort.SessionOptions(); o.intra_op_num_threads=threads; o.log_severity_level=3
        s.palm=ort.InferenceSession(f'{R}/palm_detection_mediapipe_2023feb.onnx',o,providers=['CPUExecutionProvider'])
        s.lm=ort.InferenceSession(f'{R}/handpose_estimation_mediapipe_2023feb.onnx',o,providers=['CPUExecutionProvider'])
        s.A=_anchors(); s.pt,s.lt=palm_thresh,lm_thresh; s.roi=None; s.n_palm=0
    def reset(s): s.roi=None
    def _palm(s,img):
        s.n_palm+=1; h,w=img.shape[:2]; r=192/max(h,w); nh,nw=int(h*r),int(w*r); X=np.zeros((192,192,3),np.float32); oy,ox=(192-nh)//2,(192-nw)//2
        X[oy:oy+nh,ox:ox+nw]=cv2.cvtColor(cv2.resize(img,(nw,nh),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB)/255.
        b,c=s.palm.run(None,{'input_1':X[None]}); c=1/(1+np.exp(-np.clip(c[0,:,0],-50,50))); k=int(c.argmax())
        if c[k]<s.pt: return None
        kp=(b[0,k,4:].reshape(7,2)/192+s.A[k])*192; bx=(b[0,k,:2]/192+s.A[k])*192; sz=b[0,k,2:4]
        kp=(kp-[ox,oy])/r; bx=(bx-[ox,oy])/r; sz=sz/r; v=kp[2]-kp[0]; th=np.arctan2(v[0],-v[1])    # wrist -> middle MCP
        S=2.6*max(sz); d=v/(np.linalg.norm(v)+1e-6); return (*(bx+d*.5*max(sz)),S,th)
    def _lm(s,img,roi):
        cx,cy,S,th=roi; c,n=np.cos(th),np.sin(th); f=224/S
        M=np.float32([[f*c,f*n,112-f*(c*cx+n*cy)],[-f*n,f*c,112-f*(-n*cx+c*cy)]])
        x=cv2.cvtColor(cv2.warpAffine(img,M,(224,224),flags=cv2.INTER_LINEAR),cv2.COLOR_BGR2RGB).astype(np.float32)/255
        l,cf,hd,wl=s.lm.run(None,{'input_1':x[None]}); l=l[0].reshape(21,3).copy(); Mi=cv2.invertAffineTransform(M)
        P=np.c_[l[:,:2],np.ones(21)]@Mi.T; return P,float(cf[0,0]),float(hd[0,0]),wl[0].reshape(21,3)
    def __call__(s,img):
        for t in range(2):
            fresh=s.roi is None
            if fresh: s.roi=s._palm(img)
            if s.roi is None: return None
            P,cf,hd,wl=s._lm(img,s.roi)
            if cf>=s.lt:
                v=P[9]-P[0]; th=np.arctan2(v[0],-v[1]); lo,hi=P.min(0),P.max(0); c,n=np.cos(th),np.sin(th); Q=P@np.array([[c,-n],[n,c]]); a,b=Q.min(0),Q.max(0); m=(a+b)/2; ctr=np.array([[c,-n],[n,c]])@m
                s.roi=(*ctr,max(b-a)*1.75,th); return dict(pts=P,conf=cf,hand=hd,world=wl,tip=P[8],fresh=fresh)
            s.roi=None
            if fresh: return None
        return None
