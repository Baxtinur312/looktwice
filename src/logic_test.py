import sys,random,time,json; from world import *; from brain import *; from parse import parse; from ocr import OCR
def run(k,g,ocr,verbose=False,maxn=26,popup=None,ask=False):
    B=Brain(goal_for(k.menu,g)); B.mayask=ask; n=0; log=[]; said=[]; wrong=0; seen={}; prev=None
    while n<maxn:
        im=k.shot(); key=__import__('hashlib').md5(im.tobytes()).hexdigest()
        if key not in ocr.memo: ocr.memo[key]=ocr.read(im)
        P=parse(im,ocr.memo[key]); a=B.plan(P); st=k.state()
        if a.kind=='ask' and a.why=='button':
            w=customer_answers(g,said,a.options,true_label(k.menu,g)); log.append(('ASK',' / '.join(a.options)[:60],w,True)); n+=1
            if w is None: a=Act('lost',why='none of the choices'); break
            a=B.chosen(a.els[a.options.index(w)],a)
        if a.kind=='ask': B.g.size_label=customer_picks(a.options,true_label(k.menu,g)); log.append(('ask',str(a.options),B.g.size_label,True)); n+=1; a=None if B.g.size_label else a
        if a is None or a.why=='a tab is hidden': continue
        if a.kind!='press': break
        said.append(a.el.text); x,y=a.el.c; gt=k.at(x,y); k.tap(x,y); j=judge(gt,st,k.state(),g,getattr(k,'label','')); ok=j not in('wrong','miss'); wrong+=not ok; log.append((a.why,a.el.text[:14],gt,ok)); n+=1
        if __import__('hashlib').md5(k.shot().tobytes()).hexdigest()==key: B.nochange()
        if popup and n==popup[1]: k.js(f"triggerPopup('{popup[0]}')")
    st=k.state(); res=a.kind=='finish' and st['screen']=='pay' and order_ok(st,g,unit_price(k.menu,g)) and togo_ok(st,g,asks_togo(k.url))
    return res,wrong,n,a,log,st
if __name__=='__main__':
    import glob; D='file:///home/user/workspace/kioskpilot/kiosks/dev/'; U=[D+f'dev.html?skin={s}' for s in 'abcd']+[D+f'dev2.html?skin={s}' for s in 'efg']; U=U if len(sys.argv)<3 else [u for u in U if u[-1] in sys.argv[2]]; N=int(sys.argv[1]) if len(sys.argv)>1 else 4; O=OCR(1); O.memo={}; T=time.time(); tot=[0,0,0,0]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=EXE)
        for u in U:
            for sd in (map(int,sys.argv[3].split(',')) if len(sys.argv)>3 else (1,2)):
                k=Kiosk(b,u,sd)
                for i,g in enumerate(goals(k.menu,random.Random(sd*10+1),N)):
                    k.load(); pop=[None,('promo',3),('timeout',4),('notice',5)][i%4]; r,w,n,a,log,st=run(k,g,O,popup=pop); tot[0]+=r; tot[1]+=1; tot[2]+=w; tot[3]+=n
                    if not r or w: print(u[-6:],sd,'FAIL' if not r else 'ok-but-wrong',g['name'],g['temp'],g['size'],g['togo'],pop,a,'|',[l for l in log if not l[3]] or log[-3:],st['screen'],st['cart'])
                k.close()
            print(u[-6:],tot,round(time.time()-T),flush=True)
