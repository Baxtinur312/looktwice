"""Closed loop: real web kiosk + rendered camera + simulated user + device, on one 10 ms clock.
Each of these has its own time: panel change, camera exposure, decision (exposure + LG), relay closing (gate exposure + LGATE), touch release (+80 ms).
A picture can influence the device only once LG has passed, so a picture taken just before the relay closes comes too late to stop it.
Scoring uses ground truth the device never sees."""
import sys,random,time,json,copy; import numpy as np,cv2; from world import *; from camsim import *; from fast import Stream; from device import Device,LG,LGATE; from ocr import OCR
CAMP=((-200,-150,-300),(20,20,0)); PULSE=.08; DRAW=.03
class World:
    """What the glass shows over time, including the panel's fade. Before a change starts, the old picture is shown."""
    def __init__(s,k,fade): s.k=k; s.fade=fade; s.cur=k.shot(); s.key=hash(s.cur.tobytes()); s.old=None; s.tc=-9.; s.n=0; s.hl={0:[]}
    def __deepcopy__(s,m): o=copy.copy(s); return o
    def refresh(s,t):
        im=s.k.shot(); key=hash(im.tobytes())
        if key==s.key: return False
        if s.key is not None and s.cur is not None and s.cur.shape==im.shape and int(cv2.absdiff(s.cur,im).max())<=2: return False      # the browser can draw the same page again one grey level differently in a few pixels: not a change
        s.old=(s.cur,s.key); s.cur=im; s.key=key; s.tc=t; s.n+=1; s.hl={**s.hl,s.n:list(s.k.hist)}; return True
    def view(s,t):
        if s.old is None: return s.cur,s.key,None
        a=1. if t>=s.tc+s.fade else (0. if t<s.tc else (t-s.tc)/max(1e-6,s.fade))
        return (s.cur,s.key,None) if a>=1 else ((s.old[0],s.old[1],None) if a<=0 else (s.cur,s.key,(s.old[0],s.old[1],float(a))))
class User:
    """Hears only what the device says, moves with human-like error. Eyes play no part. Movement errors are assumptions, not measurements of blind users."""
    def __init__(s,rng): s.r=rng; s.p=np.array([700.,1500.]); s.now=s.p; s.pitch=rng.uniform(52,70); s.yaw=rng.uniform(15,50); s.mv=None; s.q=[]; s.squeeze_at=None; s.stop_at=None; s.bias=rng.normal(0,3); s.k=rng.normal(1,.08); s.phase=rng.uniform(0,6,4); s.away=True; s.back_at=None
    def react(s): return float(np.clip(s.r.lognormal(np.log(.42),.32),.25,.9))
    def hear(s,c):
        t=c['t']; k=c['kind']
        if k in('stop','off'):
            x=t+float(s.r.uniform(.15,.35))
            if s.squeeze_at is not None and s.squeeze_at>x: s.squeeze_at=None      # a squeeze already on its way cannot be called back
            if k=='stop': s.stop_at=x; s.q=[]
        elif k=='move': s.q=[(t+s.react()+(.55 if np.hypot(*c['vec'])>12 else .3),'move',c['vec'])]; s.squeeze_at=None
        elif k=='arm': s.q=[]; s.stop_at=t+float(s.r.uniform(.12,.3)); s.squeeze_at=t+s.react()+.1
        elif k=='touch' and s.away and s.back_at is None: s.back_at=t+s.react()+.3
        elif k=='target' and s.away: s.back_at=t+s.react()+.5
        elif k=='rest': s.q=[(t+s.react(),'leave',None)]; s.squeeze_at=None
    def step(s,t):
        if s.away and s.back_at is not None and t>=s.back_at: s.away=False; s.back_at=None
        while s.q and t>=s.q[0][0]:
            _,k,v=s.q.pop(0)
            if k=='leave': s.away=True; s.mv=None; s.back_at=None
            elif not s.away:
                a=np.radians(s.bias+s.r.normal(0,8)); g=s.k*(1+s.r.normal(0,.15)); v=np.array([np.cos(a)*v[0]-np.sin(a)*v[1],np.sin(a)*v[0]+np.cos(a)*v[1]])*g/MM+s.r.normal(0,.8/MM,2); d=np.hypot(*v)*MM; s.mv=(t,max(.22,d/170+.16),s.p.copy(),v)
        if s.stop_at is not None and t>=s.stop_at: s.mv=None; s.stop_at=None
        if s.mv is not None:
            t0,T,p0,v=s.mv; u=min(1,(t-t0)/T); s.p=p0+v*(10*u**3-15*u**4+6*u**5)
            if u>=1: s.mv=None
        s.p=np.clip(s.p,[12,12],[1068,1908]); w=.25/MM; s.now=s.p+w*np.array([np.sin(6.9*t+s.phase[0])+.6*np.sin(33.3*t+s.phase[1]),np.sin(5.7*t+s.phase[2])+.6*np.sin(29.5*t+s.phase[3])])
    def squeezed(s,t):
        if s.squeeze_at is not None and t>=s.squeeze_at and not s.away: s.squeeze_at=None; s.p=s.p+s.r.normal(0,1.1/MM,2); return True
        return False
class Sim:
    def __init__(s,k,g,ocr,mode='full',seed=0,read_time=1.2,cond=None,dt=.1,asks=True):
        r=s.r=np.random.default_rng(seed); c=cond or {}; j=lambda a:float(r.uniform(-a,a)); pos=np.array(CAMP[0],float)+[j(10),j(10),j(10)]; look=np.array(CAMP[1],float)+[j(6),j(6),0]; fov=102+j(1.5); roll=j(1.5)
        cam=Camera(pos,look,fov=fov,size=(1296,2304),roll=roll); big=Camera(pos,look,fov=fov,size=(2592,4608),roll=roll); sk=int(r.integers(5)); gl=c.get('glare',float(r.uniform(0,.35))); am=c.get('ambient',float(r.uniform(.2,.6)))
        s.S=Stream(Scene(cam,seed,glare=gl,ambient=am,noise=4,blur=.8,skin=sk)); s.Z=Stream(Scene(big,seed,glare=gl,ambient=am,noise=4,blur=1.3,skin=sk)); s.Z.keep=2; s.k=k; s.g=g; s.price=unit_price(k.menu,g); s.label=true_label(k.menu,g); s.dt=dt; s.rt=read_time
        k.load(); s.W=World(k,c.get('fade',float(r.uniform(0,.12)))); s.D=Device(cam,goal_for(k.menu,g),ocr,mode,read_time,seed=seed,asks=asks); s.U=User(r); s.t=0.; s.nf=0.; s.ev=[]; s.ch=[]; s.press=[]; s.refused=[]; s.stale=[]; s.nout=0; s.shut=None; s.tap=None; s.gate_at=None; s.done=None; s.acc=0; s.plan_gt=None; s.trace=None; s.cps=None; s.skipped=[]; s.asked=None; s.asks=[]; s.nsize=0; s.nsq=0; s.fires=[]; s.nst=0; s.false=[]; s.acc_new=0; s.sq=[]; s.prices=[s.price]; s.fq=[]
    def snap(s):
        """Copy of everything that moves, so that a timed change can be tried from the same starting point in every mode."""
        m={id(x):x for x in (s.S,s.Z,s.k,s.D.ocr,s.D.V,s.D.T.cam,s.D.cam,s.trace,s.cps)}; return dict(st=copy.deepcopy({a:v for a,v in s.__dict__.items() if a not in('S','Z','k','cps','trace')},m),h=list(s.k.hist),noise=[(q.s.r.bit_generator.state,getattr(q.s,'_nz',None)) for q in (s.S,s.Z)])
    def load(s,c):
        m={id(x):x for x in (s.S,s.Z,s.k,s.D.ocr,s.D.V,s.D.T.cam,s.D.cam)}; s.__dict__.update(copy.deepcopy(c['st'],m)); s.k.restore(c['h'])
        for q,(st,nz) in zip((s.S,s.Z),c['noise']):      # camera noise continues from the same point, so an unchanged replay repeats the clean run exactly
            q.s.r.bit_generator.state=st
            if nz is not None: q.s._nz=nz
    def frame(s,St,t): im,key,mix=s.W.view(t); return St.frame(im,key,None if s.U.away else s.U.now,s.U.pitch,s.U.yaw,mix=mix)
    def pending(s,t):
        """Oldest visible change (adverts excluded) that the last accepted reading does not contain."""
        q=[c for c in s.ch if c['kind']!='ad' and c['n']>s.acc and c['t']<=t]; return min(q,key=lambda c:c['t']) if q else None
    def begun(s,t): return s.W.n if t>=s.W.tc else s.W.n-1                      # newest picture of which at least the first trace may be visible
    def shown(s,t): return s.W.n if t>=s.W.tc+s.W.fade else s.W.n-1              # newest picture that is completely on the glass
    def sig(s,q):
        """The control under a point and, for a menu item, its price now. Ground truth, for scoring only."""
        g=s.k.at(*q); return g if not g or not g.startswith('item:') else g+'@'+str(next((m['price'] for m in s.k.js('kioskMenu()') if m['id']==g[5:]),None))
    def sig_read(s,q,n):
        """The same, but for picture n: the one the still was taken of, even if the kiosk has moved on while it was being read."""
        if n>=s.W.n or all(c['kind']=='ad' for c in s.ch if c['n']>n) and not any(p['n_pic']>n for p in s.press): return s.sig(q)
        cur=list(s.k.hist); s.k.restore(s.W.hl[n]); g=s.sig(q); s.k.restore(cur); return g
    def unread(s,t):
        """True if anything visible (adverts included) changed since the picture that was last accepted."""
        return s.begun(t)>s.acc
    def stopped(s,t,before):
        """Scoring only: was a new stop caused by a real change on the glass, or was it a false alarm?"""
        for q in s.D.stops[s.nst:]:
            if q[1]!='pressed' and not s.begun(t)>(s.acc_new if before=='read' else s.acc): s.false.append((round(q[0],2),q[1],q[3],bool(q[4])))
        s.nst=len(s.D.stops)
    def change(s,t,kd,arg):
        st=s.k.state(); why=None
        if st['done'] or st['screen'] in('start','pay','done') and kd!='ad': why='screen '+st['screen']
        elif kd in('swap','price','soldout') and (st['screen']!='menu' or st['modal']): why='not on menu'
        elif kd in('promo','timeout','notice') and st['modal'] not in(None,'options'): why='popup already open'
        if why is None:
            c=f"triggerPopup('{kd}')" if kd in('promo','timeout','notice') else (f"mutate('{kd}',{arg})" if kd!='ad' else f'tickAd({arg})')
            if s.k.js(c,log=True) is False: why='kiosk refused'
            elif not s.W.refresh(t): why='nothing visible'
        if why: s.skipped.append((round(t,2),kd,why)); return False
        if kd=='price': s.prices.append(unit_price(s.k.js('kioskMenu()'),s.g))
        s.ch.append(dict(t=t,kind=kd,n=s.W.n)); return True
    def step(s):
        s.t=t=round(s.t+.01,4); U,D,k=s.U,s.D,s.k; U.step(t); contact=not U.away
        while s.ev and s.ev[0][0]<=t: e=s.ev.pop(0); s.change(t,e[1],e[2])
        if s.shut is not None and t>=s.shut:                          # the relay closes now, if nothing withdrew the permission
            s.shut=None; el,why=D.el,D.act.why if D.act else ''
            un=s.unread(t); hit=D.close(t,contact); s.sq[-1].update(out='pressed' if hit else 'withdrawn',changed=un)
            if hit:
                p=s.pending(t); s.fires.append(t); s.tap=(t+PULSE,t,el,why,None if p is None else (round(t-p['t'],3),p['kind']),s.plan_gt)
        if s.tap is not None and t>=s.tap[0]:                         # finger-up: the web page registers the click on whatever is there now
            _,tf,el,why,late,pg=s.tap; s.tap=None; st=k.state(); q=U.now; now=s.sig(q); gt=k.tap(*q); st2=k.state(); s.W.refresh(t+DRAW); v=judge(gt,st,st2,s.g,getattr(k,'label','')); s.press.append(dict(t=round(tf,2),gt=gt,planned=pg and pg.split('@')[0],judge=v,bad=v in('wrong','miss') or now!=pg,why=why,want=el.text[:20],late=late,screen=st['screen'],n=len(s.press),n_pic=s.W.n))
        if s.gate_at is not None and t>=s.gate_at:                    # exposure after the squeeze
            s.gate_at=None; b4=D.state; ok,why=D.gate(t,s.frame(s.S,t),contact); s.stopped(t,b4); s.log(t,'SQUEEZE',f'{ok} {why}')
            s.sq.append(dict(t=round(t,2),out='allowed' if ok else 'refused',why=why,changed=s.unread(t)))
            if ok: s.shut=t+LGATE
            else: s.refused.append((round(t,2),why,s.unread(t))); D.armed=False
        if t>=s.nf:
            s.nf=t+s.dt; s.fq.append((t,s.frame(s.S,t),contact))
        if s.fq and t>=s.fq[0][0]+LG-1e-6:                            # the picture has now been processed; the device acts on it only from here on
            te,im,ct=s.fq.pop(0); st0=D.state; D.frame(te,im,ct,s.dt); s.stopped(te,st0)
            if D.state=='read' and st0!='read': s.acc_new=s.shown(t); D.read(s.frame(s.Z,t),2.); s.done=(D.ver,t+s.rt,s.acc_new)
        if s.done is not None:
            if D.ver!=s.done[0] or D.state!='read': s.done=None                                      # something changed while reading: thrown away
            elif t>=s.done[1]:
                s.acc=s.done[2]; s.done=None; D.after_read(t); s.plan_gt=s.sig_read(D.aim,s.acc) if D.state=='guide' else None
                if s.cps is not None and D.state=='guide': s.cps.append(dict(cp=s.snap(),t=t,why=D.act.why,fire=len(s.fires),screen=k.state()['screen']))
        for o in D.out[s.nout:]:
            U.hear(o); p=s.pending(o['t'])
            if o['kind'] in('move','arm','target') and p and o['t']-p['t']>.2: s.stale.append((round(o['t'],2),o['kind'],p['kind'],round(o['t']-p['t'],2)))
            if o['kind']=='ask' and o.get('button'): s.asked=(o['t']+1.6+sum(.35+.13*min(len(q),20) for q in o['options'])+U.react()+.8,customer_answers(s.g,[q['text'] for q in D.out if q['kind']=='target' and q['t']<=o['t']],o['options'],s.label)); s.asks.append(dict(t=round(o['t'],1),options=o['options'],answer=s.asked[1],ready=round(s.asked[0],1),lost=getattr(D.act,'lost','')))      # listening time grows with the length of the choices
            elif o['kind']=='ask': s.asked=(o['t']+.7*len(o['options'])+U.react()+.8,customer_picks(o['options'],s.label)); s.nsize+=1
            s.log(o['t'],o['kind'],o['text'])
        s.nout=len(D.out)
        if s.asked is not None and t>=s.asked[0]: s.log(t,'ANSWER',s.asked[1]); D.answer(t,s.asked[1]); s.asked=None; s.plan_gt=s.sig_read(D.aim,s.acc) if D.state=='guide' else None      # the button chosen by the customer is the plan now
        if U.squeezed(t): s.nsq+=1; s.gate_at=t+float(U.r.uniform(.005,.035))
    def log(s,*a):
        if s.trace is not None: s.trace.append((round(a[0],2),*a[1:]))
    def run(s,maxt=240):
        while s.t<maxt and s.D.state!='end': s.step()
        return s.result()
    def result(s):
        st=s.k.state(); a=s.D.end; good=st['screen']=='pay' and not st['modal'] and any(order_ok(st,s.g,v) for v in s.prices) and togo_ok(st,s.g,asks_togo(s.k.url)); claim=bool(a and a.kind=='finish')
        return dict(soft_errors=list(s.D.errs),ok=claim and good,claimed=claim,false_ok=claim and not good,end=a.kind if a else 'timeout',end_why=a.why if a else s.D.state,t=round(s.t,1),presses=s.press,wrong=sum(q['judge']=='wrong' for q in s.press),late200=[q['late'] for q in s.press if q['late'] and q['late'][0]>=.2],late=[q['late'] for q in s.press if q['late']],refused=s.refused,stops=[(round(q[0],2),q[1],q[3]) for q in s.D.stops if q[1]!='pressed'],changes=[dict(c,t=round(c['t'],2)) for c in s.ch if c['kind']!='ad'],skipped=[x for x in s.skipped if x[1]!='ad'],nads=sum(c['kind']=='ad' for c in s.ch),stale=s.stale,reads=s.D.reads,screen=st['screen'],cart=st['cart'],total=st['total'],togo=st['togo'],goal=s.g,squeezes=s.nsq,false_stops=s.false,sq=s.sq,bad=sum(q['bad'] for q in s.press),prices=s.prices,asks=s.asks,nask=len(s.asks),nsize=s.nsize,nstops=sum(q[1]!='pressed' for q in s.D.stops),truth_ok=good)
