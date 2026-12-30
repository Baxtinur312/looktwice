"""Fast practice: page picture -> reader -> planner -> tap. No camera, no hand. Finds planning faults only; not evidence.
quick.py PAGES(glob) [orders] [seed] [outdir]"""
import sys,random,time,json,glob,os,pickle,hashlib; from world import *; from brain import *; from parse import parse; from ocr import OCR
from logic_test import run
def main():
    pages=sorted(sum([glob.glob(p) for p in sys.argv[1].split(',')],[])); N=int(sys.argv[2]) if len(sys.argv)>2 else 4; sd=int(sys.argv[3]) if len(sys.argv)>3 else 1; out=sys.argv[4] if len(sys.argv)>4 else None
    cf='/tmp/r2_ocr_%d.pkl'%(os.getpid()%1) if False else '/tmp/r2_ocr_'+hashlib.md5(sys.argv[1].encode()).hexdigest()[:8]+'.pkl'; O=OCR(1); O.memo=pickle.load(open(cf,'rb')) if os.path.exists(cf) else {}; tot=[0,0,0]; T=time.time()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=EXE)
        for u in pages:
            k=Kiosk(b,'file://'+os.path.abspath(u),sd); pt=[0,0,0]; pn=os.path.basename(u)[:-5]
            for i in range(N):
                k.load(); g=goals(k.menu,random.Random(sd*1000+i),i%4+1)[-1]; pop=[None,('promo',3),('timeout',4),('notice',5)][i%4]
                try: r,w,n,a,log,st=run(k,g,O,popup=pop,ask=bool(int(os.environ.get('ASK','0'))))
                except Exception as x: import traceback; r,w,n,a,log,st=False,0,0,traceback.format_exc()[-500:],[],k.state()
                pt[0]+=r; pt[1]+=1; pt[2]+=w
                if not r or w: print('  ',pn,i,'FAIL' if not r else 'ok-but-wrong',g['base'],g['temp'],g['size'],g['togo'],pop,a,'|',[l[:3] for l in log if not l[3]][:5] or '','| last',[l[:3] for l in log[-4:]],st['screen'],st['modal'],st['cart'],flush=True)
                if not r and out: os.makedirs(out,exist_ok=True); cv2.imwrite(f'{out}/{pn}_{i}.jpg',cv2.resize(k.shot(),(540,960),interpolation=cv2.INTER_AREA),[1,80])
            print(pn,pt,round(time.time()-T),flush=True); tot=[x+y for x,y in zip(tot,pt)]; k.close(); pickle.dump(O.memo,open(cf,'wb'))
    print('TOTAL',tot)
if __name__=='__main__': main()
