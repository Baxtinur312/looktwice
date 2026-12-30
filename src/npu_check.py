"""Does the chip-ready Korean reader read kiosk text like the original? Practice kiosks only. Crops come from clean screens and from simulated 12 MP camera pictures."""
import json,sys,time; from world import *; from camsim import *; from fast import Stream; from guard import View; from ocr import OCR,_crop,_sess,ROOT; from device import calibrate
from parse import PRICE,norm
def crops():
    cv2.setNumThreads(1); O=OCR(1); A=[]; r=np.random.default_rng(0)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=EXE)
        for j,u in enumerate(['dev1_a','dev1_b','dev1_c','dev1_d','dev2_e','dev2_f','dev2_g']):
            k=Kiosk(b,f'file:///home/user/workspace/kioskpilot/runs/{u}.html',j+3); cam=Camera((-200+r.normal(0,5),-150+r.normal(0,5),-300+r.normal(0,5)),(20,20,0),fov=102,size=(2592,4608)); S=Stream(Scene(cam,j,glare=.25,ambient=.4,noise=4,blur=1.3)); V=View(calibrate(cam,seed=j)); n=0
            for step in range(9):
                im=k.shot(); 
                for src in ('clean','camera'):
                    z=im if src=='clean' else V.full(S.frame(im,(j,step)))
                    for bx,_ in O.detect(z): A.append((u,src,_crop(z,bx)))
                g=[q for q in k.vis() if q['gt'].split(':')[0] in(('start',) if k.state()['screen']=='start' else ('cat','item') if step<6 else ('opt','next','add'))]
                if not g: break
                q=g[int(r.integers(len(g)))]; k.tap(q['x']+q['w']/2,q['y']+q['h']/2)
            k.close()
    return A,O
def run(sess,C,ch):
    out=[]
    for c in C:
        w0=max(8,int(np.ceil(48*c.shape[1]/c.shape[0]))); W=next((w for w in (160,320,640) if w0<=w),640); w=min(W,w0); X=np.zeros((1,3,48,W),np.float32); X[0,:,:,:w]=(cv2.resize(c,(w,48)).astype(np.float32)/127.5-1).transpose(2,0,1); P=sess[W].run(None,{'x':X})[0][0]; a=P.argmax(1); k=[t for t in range(len(a)) if a[t]!=0 and (t==0 or a[t]!=a[t-1])]; out.append((''.join(ch[a[t]] for t in k),float(P.max(1)[k].mean()) if k else 0.))
    return out
def digits(t): return re.sub(r'\D','',t)
import re
if __name__=='__main__':
    A,O=crops(); print('crops',len(A)); C=[a[2] for a in A]; ch=open(f'{ROOT}/korean_rec_dx_chars.txt',encoding='utf-8').read().split('\n'); ref=O.recognize(C); import pickle; pickle.dump((A,ref),open('/tmp/crops.pkl','wb'))
    S={w:_sess(f'{ROOT}/korean_rec_dx_{w}.onnx',1) for w in (160,320,640)}; new=run(S,C,ch); use=[i for i in range(len(C)) if ref[i][0].strip() and ref[i][1]>=.5]
    same=[i for i in use if ref[i][0]==new[i][0]]; pr=[i for i in use if PRICE.search(ref[i][0])]; print('same text',len(same),'/',len(use),'| same digits on price lines',sum(digits(ref[i][0])==digits(new[i][0]) for i in pr),'/',len(pr)); [print('  diff',A[i][:2],repr(ref[i][0]),round(ref[i][1],2),'->',repr(new[i][0]),round(new[i][1],2)) for i in use if ref[i][0]!=new[i][0]][:0]
    for i in [i for i in use if ref[i][0]!=new[i][0]][:15]: print('  diff',A[i][:2],repr(ref[i][0]),round(ref[i][1],2),'->',repr(new[i][0]),round(new[i][1],2))
