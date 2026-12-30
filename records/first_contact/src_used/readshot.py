"""What the text reader really read on the demo menu, from the simulated 12 MP camera, hand away. For the video only.
python3 readshot.py OUT.pkl page seed item"""
import pickle; from sim import *; from record import pick
out,u,sd,gi=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4]; cv2.setNumThreads(1)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=EXE); k=Kiosk(b,'file://'+os.path.abspath(u),sd); g=pick(k.menu,gi,sd); S=Sim(k,g,OCR(1),seed=sd*100+7)
    for gt in ('start:any','start:togo'):
        q=k.pg.evaluate("g=>{const e=document.querySelector(`[data-gt=\"${g}\"]`).getBoundingClientRect();return [(e.left+e.right)/2,(e.top+e.bottom)/2]}",gt); k.tap(*q); k.pg.wait_for_timeout(400)
    im=k.shot(); big=S.Z.frame(im,'menu_read',None,None,60,30); got=[]; o=S.D.ocr.read
    def rd(x): L=o(x); got.append(L); return L
    S.D.readmask=np.zeros((SCR_H,SCR_W),np.uint8); S.D.ocr.read=rd; t=time.time(); P=S.D.read(big,2.); print('state',k.state()['screen'],'lines',len(got[0]),'seconds on this computer (busy)',round(time.time()-t,1))
    for l in sorted(got[0],key=lambda l:l['box'][1]): print(l['text'],round(l['conf'],2),[int(v) for v in l['box']])
    pickle.dump(dict(im=im,lines=[(l['text'],l['conf'],[float(v) for v in l['box']]) for l in got[0]]),open(out,'wb'))
