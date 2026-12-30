"""Batch runner. Writes one JSON line per run; every planned run gets a line (crashes and impossible changes too), so nothing can drop out of the totals.
order : a whole order with random disruptions, each seed run in every mode.
timed : one clean order per seed; at chosen guide starts the state is saved, then a single change is placed at (relay time - offset) and replayed in every mode from the same saved state."""
import argparse,json,os,time,random,sys,traceback,hashlib,zlib; from sim import *; from score import OFF,offset
KINDS=['promo','timeout','notice','swap','price','soldout']
def disruptions(r,has_ad):
    n=r.choice([0,1,2,3]); o=[(r.uniform(6,70),r.choice(KINDS),r.randrange(1,999)) for _ in range(n)]
    if has_ad: o+=[(6+i*5.,'ad',(i+1)%6) for i in range(29)]
    return sorted(o,key=lambda e:e[0])
def codehash():
    h=hashlib.sha256(); d=os.path.dirname(os.path.abspath(__file__))
    for f in ('ocr','parse','camsim','hand3d','pen','guard','brain','world','device','sim','fast','bench','score','customer_text','sem'): h.update(open(f'{d}/{f}.py','rb').read())
    h.update(open(f'{d}/../kiosks/validate.py','rb').read())
    return h.hexdigest()[:12]
def relevant(k,cp,fire_gt,kinds,r):
    """Try up to 14 (kind, seed) pairs on the restored kiosk and prefer one that changes what sits under the planned point. Falls back to any that works. Uses ground truth, never the device's output."""
    hist=cp['cp']['h']; p=cp['cp']['st']['D'].aim; any_=None; tries=[(kd,r.randrange(1,999)) for _ in range(5) for kd in r.sample(kinds,len(kinds))][:14]
    for kd,a in tries:
        k.restore(hist); st=k.state(); g0=k.at(*p); b0=k.shot()
        if st['done'] or st['screen'] in('start','pay','done'): return None      # the simulator refuses changes here
        if kd in('swap','price','soldout') and (st['screen']!='menu' or st['modal']): continue
        if kd in('promo','timeout','notice') and st['modal'] not in(None,'options'): continue
        if k.js(f"triggerPopup('{kd}')" if kd in('promo','timeout','notice') else f"mutate('{kd}',{a})") is False: continue
        b1=k.shot(); x,y=map(int,p); d=np.abs(b1.astype(int)-b0).max(2)>25
        if not d.any(): continue
        if any_ is None: any_=(kd,a,False)
        if k.at(*p)!=g0 or d[max(0,y-70):y+30,max(0,x-110):x+60].mean()>.02: return kd,a,True
    return any_
def main():
    a=argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('--pages'); a.add_argument('--seeds',default='1'); a.add_argument('--orders',type=int,default=2); a.add_argument('--modes',default='full'); a.add_argument('--kind',default='order'); a.add_argument('--part',default='0/1'); a.add_argument('--salt',type=int,default=0); a.add_argument('--read',type=float,default=1.2); a.add_argument('--per',type=int,default=4); a.add_argument('--only',default='')
    a=a.parse_args(); i0,n0=map(int,a.part.split('/')); cv2.setNumThreads(1); O=OCR(1); done=set(); H=codehash(); modes=a.modes.split(',')
    if os.path.exists(a.out):
        old=[json.loads(l) for l in open(a.out)]; done={r['key'] for r in old}
        if any(r['code']!=H for r in old): sys.exit('this file holds results of other code: refused')
    J=[(u,sd,i) for u in a.pages.split(',') for sd in map(int,a.seeds.split(',')) for i in range(a.orders)]; J=[j for q,j in enumerate(J) if q%n0==i0]
    def put(key,res,**k):
        if key in done: return
        done.add(key)
        res=dict(res); res.update(key=key,code=H,**k); open(a.out,'a').write(json.dumps(res,ensure_ascii=False,default=str)+'\n')
        print(key,'OK' if res.get('ok') else 'no',res.get('end'),str(res.get('end_why',''))[:50],'wrong',res.get('wrong'),'late200',res.get('late200'),'t',res.get('t'),'real',res.get('real'),k.get('plan',''),'bad',res.get('bad'),'replay',res.get('replay',''),flush=True)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=EXE); cur=None
        for u,sd,i in J:
            pn=u.split('/')[-1]; base=f'{pn}|{sd}|{i}|{a.kind}|{a.read}|{a.salt}'; keys=[f'{base}|{m}' for m in modes] if a.kind=='order' else [f'{base}|{j}|{m}' for j in range(a.per) for m in modes]
            if all(k in done for k in keys) or (a.only and a.only not in base): continue
            try:
                if cur is None or cur[0]!=(u,sd):
                    if cur: cur[1].close()
                    cur=((u,sd),Kiosk(b,'file://'+u,sd))
                k=cur[1]; k.load(); rs=sd*1000+i+a.salt; g=goals(k.menu,random.Random(rs),i%4+1)[-1]; r=random.Random(rs+7)
                if a.kind=='order':
                    ev=disruptions(r,bool(k.js('!!window.hasAd')))
                    for m,key in zip(modes,keys):
                        if key in done: continue
                        T=time.time()
                        try: S=Sim(k,g,O,mode=m,seed=rs,read_time=a.read); S.ev=list(ev); res=S.run()
                        except Exception: res=dict(ok=False,end='crash',error=traceback.format_exc()[-900:])
                        put(key,res,page=pn,seed=sd,i=i,mode=m,events=[e for e in ev if e[1]!='ad'],real=round(time.time()-T,1))
                else:
                    T=time.time(); S=Sim(k,g,O,mode='full',seed=rs,read_time=a.read); S.cps=[]; res=S.run(); C=list({c['fire']:c for c in S.cps if c['fire']<len(S.fires) and S.fires[c['fire']]-c['t']<40 and c['screen'] not in('start','pay','done')}.values())   # the last guide start before each press
                    res['replay']=[]
                    for c in ([C[0],C[-1]] if C else []):                     # self-check: an unchanged replay must repeat the clean run to the millisecond
                        Q=Sim(k,g,O,mode='full',seed=rs,read_time=a.read); Q.load(c['cp']); n0_=len(Q.press)
                        while Q.t<S.fires[c['fire']]+2 and len(Q.press)==n0_ and Q.D.state!='end': Q.step()
                        res['replay'].append(bool(len(Q.press)>n0_ and Q.press[n0_]==S.press[n0_]))
                    res['slots']=len(C); put(base+'|clean',res,page=pn,seed=sd,i=i,mode='clean',real=round(time.time()-T,1))
                    if not C: [put(key,dict(ok=False,end='no pressing step',void=True),page=pn,seed=sd,i=i,mode=key.split('|')[-1]) for key in keys if key not in done]; continue
                    pick=[C[int(q)] for q in np.linspace(0,len(C)-1,a.per).round()]
                    for j,cp in enumerate(pick):
                        ch=relevant(k,cp,None,KINDS,r); off=offset(pn,sd,i,a.per,j)      # a different start on every page, so that one moment is not always paired with one step
                        fire=S.fires[cp['fire']]
                        for m in modes:
                            key=f'{base}|{j}|{m}'; T=time.time()
                            if key in done: continue
                            if ch is None: put(key,dict(ok=False,end='no change possible here',void=True),page=pn,seed=sd,i=i,mode=m); continue
                            try:
                                Q=Sim(k,g,O,mode='full',seed=rs,read_time=a.read); Q.load(cp['cp']); Q.D.mode=m; n0_=len(Q.press); Q.ev=[(round(fire-off,2),ch[0],ch[1])]; lim=fire+1.2
                                while Q.t<lim and Q.D.state!='end' and len(Q.fires)==cp['fire']: Q.step()
                                while Q.tap is not None: Q.step()
                                res=Q.result(); res['new']=Q.press[n0_:]; res['applied']=bool(res['changes'])
                            except Exception: res=dict(ok=False,end='crash',error=traceback.format_exc()[-900:])
                            put(key,res,page=pn,seed=sd,i=i,mode=m,plan=[ch[0],ch[1],off,ch[2],cp['why']],real=round(time.time()-T,1))
            except Exception:
                e=traceback.format_exc()[-900:]; cur=None; print(e,flush=True); [put(key,dict(ok=False,end='crash',error=e),page=pn,seed=sd,i=i,mode=key.split('|')[-1]) for key in keys if key not in done]
if __name__=='__main__': main()
