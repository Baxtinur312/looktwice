"""trace.py PAGE ORDER_INDEX [seed]: save every step of one practice order as one picture, with what the reader saw."""
import sys,random,os,cv2,numpy as np,hashlib; from world import *; from brain import *; from parse import parse; from ocr import OCR
import logic_test
u,i=sys.argv[1],int(sys.argv[2]); sd=int(sys.argv[3]) if len(sys.argv)>3 else 1; F=[]; O=OCR(2); O.memo={}
op=logic_test.parse
def p2(im,L):
    cv2.imwrite(f'/tmp/raw/{os.path.basename(u)[:-5]}_{i}_{len(F)+1}.png',im); P=op(im,L); v=im.copy()
    for e in P['els']:
        c=(0,0,255) if e.role else ((255,0,0) if e.kind=='item' else (0,160,0)); b=e.region or e.box; cv2.rectangle(v,(int(b[0]),int(b[1])),(int(b[2]),int(b[3])),c,4); cv2.putText(v,str(e.role or e.kind),(int(b[0])+4,int(b[1])+30),0,1.1,c,3)
    if P['modal']: m=P['modal']; cv2.rectangle(v,(m[0],m[1]),(m[2],m[3]),(255,0,255),8)
    F.append(cv2.resize(v,(432,768),interpolation=cv2.INTER_AREA)); print('--- step',len(F),'modal' if P['modal'] else ''); print('  '.join(f"{e.role or e.kind}:{e.text}{'('+str(e.price)+')' if e.price is not None else ''}{'' if e.region else '~'}" for e in P['els'])); return P
logic_test.parse=p2
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=EXE); k=Kiosk(b,'file://'+os.path.abspath(u),sd); g=goals(k.menu,random.Random(sd*1000+i),i%4+1)[-1]; print(g['name'],g['temp'],g['size'],g['togo']); r=logic_test.run(k,g,O,popup=[None,('promo',3),('timeout',4),('notice',5)][i%4],ask=bool(int(os.environ.get('ASK','0'))))
print(r[0],r[1],r[3]); [print(l) for l in r[4]]; print(r[5]['screen'],r[5]['modal'],r[5]['cart'])
F=F[-8:]; F+= [F[0]*0+255]*((-len(F))%4); cv2.imwrite('/tmp/trace.jpg',np.vstack([np.hstack(F[a:a+4]) for a in range(0,len(F),4)]),[1,85])
