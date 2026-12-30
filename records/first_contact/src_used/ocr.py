"""Korean screen text reader: PP-OCRv5 mobile detection + Korean recognition (Apache-2.0, PaddlePaddle)."""
import os, numpy as np, cv2, onnxruntime as ort, pyclipper, yaml
ROOT=os.path.join(os.path.dirname(__file__),'..','models')
def _sess(p,n=2):
    o=ort.SessionOptions(); o.intra_op_num_threads=n; o.log_severity_level=3
    return ort.InferenceSession(p,o,providers=['CPUExecutionProvider'])
class OCR:
    def __init__(s,threads=2,long_side=1280,thresh=.3,box_thresh=.55,unclip=1.5):
        s.threads=threads; s.det=_sess(f'{ROOT}/PP-OCRv5_mobile_det_onnx_inference.onnx',threads)
        s.rec=_sess(f'{ROOT}/korean_PP-OCRv5_mobile_rec_onnx_inference.onnx',threads)
        y=yaml.safe_load(open(f'{ROOT}/korean_PP-OCRv5_mobile_rec_onnx_inference.yml',encoding='utf-8'))
        s.chars=['']+[str(c) for c in y['PostProcess']['character_dict']]+[' ']
        s.long,s.th,s.bth,s.un=long_side,thresh,box_thresh,unclip
    def detect(s,img):
        h,w=img.shape[:2]; r=s.long/max(h,w); H=max(32,round(h*r/32)*32); W=max(32,round(w*r/32)*32)
        x=cv2.resize(img,(W,H)).astype(np.float32)/255; x=(x-np.float32([.485,.456,.406]))/np.float32([.229,.224,.225])
        p=s.det.run(None,{'x':x.transpose(2,0,1)[None].astype(np.float32)})[0][0,0]
        cs,_=cv2.findContours((p>s.th).astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE); out=[]
        for c in cs:
            if len(c)<4: continue
            m=np.zeros(p.shape,np.uint8); x0,y0,ww,hh=cv2.boundingRect(c)
            cv2.drawContours(m,[c],-1,1,-1); sc=float(p[y0:y0+hh,x0:x0+ww][m[y0:y0+hh,x0:x0+ww]>0].mean())
            if sc<s.bth: continue
            rect=cv2.minAreaRect(c); 
            if min(rect[1])<3: continue
            pts=cv2.boxPoints(rect); A=cv2.contourArea(pts); L=cv2.arcLength(pts,True)
            o=pyclipper.PyclipperOffset(); o.AddPath(pts.astype(int).tolist(),pyclipper.JT_ROUND,pyclipper.ET_CLOSEDPOLYGON)
            e=o.Execute(A*s.un/L)
            if not e: continue
            b=cv2.boxPoints(cv2.minAreaRect(np.array(e[0],np.float32))); b=b*np.float32([w/W,h/H])
            out.append((_order(b),sc))
        return out
    def recognize(s,crops,bs=8):
        res=[None]*len(crops); order=sorted(range(len(crops)),key=lambda i:crops[i].shape[1]/crops[i].shape[0])
        for k in range(0,len(order),bs):
            ix=order[k:k+bs]; W=max(int(np.ceil(48*max(crops[i].shape[1]/crops[i].shape[0] for i in ix)/32)*32),64)
            X=np.zeros((len(ix),3,48,W),np.float32)
            for j,i in enumerate(ix):
                c=crops[i]; w=min(W,max(8,int(np.ceil(48*c.shape[1]/c.shape[0])))); z=cv2.resize(c,(w,48)).astype(np.float32)/127.5-1
                X[j,:,:,:w]=z.transpose(2,0,1)
            P=s.rec.run(None,{'x':X})[0]; a=P.argmax(2); m=P.max(2)
            for j,i in enumerate(ix):
                keep=[t for t in range(a.shape[1]) if a[j,t]!=0 and (t==0 or a[j,t]!=a[j,t-1])]
                res[i]=(''.join(s.chars[a[j,t]] if a[j,t]<len(s.chars) else '' for t in keep),float(m[j,keep].mean()) if keep else 0.)
        return res
    def read(s,img,min_conf=.5):
        d=s.detect(img); cr=[_crop(img,b) for b,_ in d]; r=s.recognize(cr) if cr else []
        few=[i for i,(t,c) in enumerate(r) if 0<len(t.strip())<=2 and c<.92]      # one or two letters alone (톨, 1, L) are easily misread: read again with more space around them and add up the scores
        if few:
            V=((.12,.08),(.3,.1),(.5,.15)); h=[float(np.linalg.norm(d[i][0][3]-d[i][0][0])) for i in few]; q=s.recognize([_crop(img,_wider(d[i][0],x*z,y*z)) for i,z in zip(few,h) for x,y in V])
            for k,i in enumerate(few):
                v={}
                for t,c in [r[i]]+q[k*len(V):(k+1)*len(V)]: v.setdefault(t.strip(),[]).append(c)
                t=max((t for t in v if t),key=lambda t:sum(v[t]),default=''); r[i]=(t,max(max(v[t]),.55 if len(v[t])>=3 else 0.)) if t else r[i]
        o=[dict(text=t,conf=c,quad=b,box=[*b.min(0),*b.max(0)]) for (b,_),(t,c) in zip(d,r) if t.strip() and c>=min_conf]; return o+s.letters(img,o)
    def letters(s,img,L):
        """One large letter in front of a line ('L  둘이 먹기 좋아요') is often not found as text at all. Look for a single clean mark there and read it; only a cup size letter is accepted."""
        H,W=img.shape[:2]; C=[]
        for l in L:
            b=l['box']; h=b[3]-b[1]; yc=(b[1]+b[3])/2; x0,x1,y0,y1=int(b[0]-3.4*h),int(b[0]-.35*h),int(yc-1.15*h),int(yc+1.15*h)
            if h<18 or x0<0 or y0<0 or y1>=H or len(l['text'].strip())<2 or any(q is not l and q['box'][3]-q['box'][1]>.5*h and q['box'][2]>x0 and q['box'][0]<x1 and q['box'][3]>y0 and q['box'][1]<y1 for q in L): continue
            g=cv2.cvtColor(img[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY).astype(int); m=abs(g-int(np.median(g)))
            if m.max()<60: continue
            n,_,st,_=cv2.connectedComponentsWithStats((m>.45*m.max()).astype(np.uint8)); q=[v for v in st[1:].tolist() if v[4]>.02*h*h]
            q=[v for v in q if .75*h<v[3]<2.05*h and .3*v[3]<v[2]<1.35*v[3] and v[0]>1 and v[1]>1 and v[0]+v[2]<x1-x0-1 and v[1]+v[3]<y1-y0-1] if len(q)<=2 else []      # at most the letter and one edge of the button
            if len(q)==1: v=q[0]; C.append((x0+v[0],y0+v[1],v[2],v[3]))
        C=sorted(set(C))[:10]
        if not C: return []
        cr=[np.ascontiguousarray(img[max(0,int(y-.22*k)):int(y+1.22*k),max(0,int(x-.35*k)):min(W,int(x+w+.35*k))]) for x,y,w,k in C]; o=[]
        for (x,y,w,k),(t,c) in zip(C,s.recognize(cr)):
            if t.strip() in('S','M','L','R','XL') and c>=.75: b=np.float32([[x,y],[x+w,y],[x+w,y+k],[x,y+k]]); o.append(dict(text=t.strip(),conf=c,quad=b,box=[x,y,x+w,y+k]))
        return o
def _wider(b,x,y):
    u=(b[1]-b[0])/max(float(np.linalg.norm(b[1]-b[0])),1e-3); v=(b[3]-b[0])/max(float(np.linalg.norm(b[3]-b[0])),1e-3)
    return np.float32([b[0]-u*x-v*y,b[1]+u*x-v*y,b[2]+u*x+v*y,b[3]-u*x+v*y])
def _order(p):
    p=p[np.argsort(p.sum(1))]; tl,br=p[0],p[3]; a,b=p[1],p[2]
    if (a[0]-a[1])<(b[0]-b[1]): a,b=b,a
    return np.float32([tl,a,br,b])
def _crop(img,b):
    w=int(max(np.linalg.norm(b[0]-b[1]),np.linalg.norm(b[3]-b[2]),4)); h=int(max(np.linalg.norm(b[0]-b[3]),np.linalg.norm(b[1]-b[2]),4))
    c=cv2.warpPerspective(img,cv2.getPerspectiveTransform(b,np.float32([[0,0],[w,0],[w,h],[0,h]])),(w,h),borderMode=cv2.BORDER_REPLICATE)
    return np.rot90(c).copy() if h>1.8*w else c
