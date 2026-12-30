"""The device: watch, read, plan, guide, and allow a press only when a fresh picture agrees with the last reading.
It sees camera frames, the pen's contact switch and the squeeze button. Nothing else. All times are camera exposure times; `LG` is the assumed
time from exposure to decision. mode 'full': every frame is compared with the last reading. mode 'nolive': same device without that comparison."""
import numpy as np, cv2, re
from camsim import MM,mm2scr,Camera,SCR_W,SCR_H
from pen import PenTracker
from guard import View,hand_zone,Guard,W,H
from parse import parse
from brain import Brain,Act
from rapidfuzz import fuzz
LG=.045; LGATE=.060; LABEL_AGE=4.
def calibrate(cam,noise=.4,seed=0):
    """Installation step: the kiosk shows a grid, the camera finds it with some error, and the device solves its own camera position. It never gets the true one."""
    r=np.random.default_rng(seed+991); g=np.stack(np.meshgrid(np.linspace(-130,130,6),np.linspace(-240,240,9)),-1).reshape(-1,2); X=np.c_[g,np.zeros(len(g))]; p=cam.project(X)[0]+r.normal(0,noise,(len(g),2)); f=cam.K[0,0]*(1+r.normal(0,.003)); K=np.array([[f,0,cam.K[0,2]+r.normal(0,2)],[0,f,cam.K[1,2]+r.normal(0,2)],[0,0,1.]])
    ok,rv,tv=cv2.solvePnP(X.astype(np.float64),p.astype(np.float64),K,None); R=cv2.Rodrigues(rv)[0]; e=Camera.__new__(Camera); e.size=cam.size; e.K=K; e.R=R; e.pos=(-R.T@tv).ravel(); return e
def ov(b,m):  # share of a box (screen px) that lies under the mask (guard px)
    q=m[max(0,int(b[1]/2)):max(1,int(b[3]/2)),max(0,int(b[0]/2)):max(1,int(b[2]/2))]; return float((q>0).mean()) if q.size else 0.
def quant(v):
    """Exactly what is said out loud: whole or half centimetres, two directions. The user gets nothing finer than this."""
    x=round(v[0]/5)*5; y=round(v[1]/5)*5; n=lambda a:'반 센티' if abs(a)==5 else (f'{int(abs(a)//10)}센티'+(' 반' if abs(a)%10 else ''))
    o=([('아래' if y>0 else '위')+' '+n(y)] if y else [])+([('오른쪽' if x>0 else '왼쪽')+' '+n(x)] if x else []); return ', '.join(o),np.array([x,y],float)
class Device:
    held=0; nq=0; loops=0      # held: how often a changed screen ended the guidance; nq: questions asked; loops: readings in a row that were interrupted
    def __init__(s,cam,goal,ocr,mode='full',read_time=1.2,seed=0,asks=True):
        s.errs=[]
        s.cam=calibrate(cam,seed=seed); s.V=View(s.cam,0.,seed); s.T=PenTracker(s.cam); s.G=Guard(); s.B=Brain(goal); s.ocr=ocr; s.mode=mode; s.rt=read_time; s.state='settle'; s.ver=0; s.prev=None; s.still=0.; s.t0=0.; s.el=None; s.act=None; s.out=[]; s.P=None; s.hist=[]; s.last_cue=-9; s.permit=None; s.adlog=[]; s.adsig=[]; s.admem=[]; s.adev=[]; s.adbox=[]; s.oldL=None; s.oldmd=None; s.oldm=None; s.adseen=-9.; s.end=None; s.reads=0; s.stops=[]; s.armed=False; s.lost=0; s.rest=0; s.r=None; s.cuts=None; s.askn=0; s.tb=0.; s.relook=0; s.asks=asks; s.nq=0
    def say(s,t,kind,text,**k): s.out.append(dict(t=t+LG,kind=kind,text=text,ver=s.ver,**k))
    def zone(s,r): return hand_zone(s.V,None if r is None else np.r_[(r['tip']-[540,960])*MM,r['dir']])
    def revoke(s,t,why,box=None):
        """Any unexplained change: the reading, the sound and the permission all end in this frame. A plan step that was not carried out is taken back."""
        s.loops+=s.state=='read'; s.ver+=1; s.stops.append((t+LG,why,box,s.state,s.permit is not None)); live=s.state in('guide','firing')
        if live: s.B.undo(); s.held+=1; s.say(t,'stop','화면이 바뀌어서 안 눌렀어요' if s.permit else '화면이 바뀌었어요')
        s.armed=False; s.permit=None; s.state='settle'; s.still=0.; s.t0=t; s.el=None
    # ---- every guard frame
    def frame(s,t,im,contact,dt):
        r=s.T(im) if contact else None; s.r=r; R=s.V.small(im); m=s.zone(r); s.m=m
        if r is not None: s.hist=(s.hist+[(t,r['tip'],r['ok'])])[-12:]; s.lost=0
        else: s.lost+=1
        blind=contact and r is None; s.tb=s.tb+dt if blind else 0.; g=cv2.cvtColor(R,cv2.COLOR_BGR2GRAY)
        if s.state=='settle':
            if s.prev is not None:
                pm,pg=s.prev; f=(m==0)&(pm==0); d=cv2.blur(np.abs(g.astype(np.int16)-pg).astype(np.uint8),(5,5)); b=(d>13)&f
                for a in s.G.ads: b[a[1]:a[3],a[0]:a[2]]=False
                s.still=s.still+dt if b.mean()<.0012 else 0.
            if s.tb>1.2 or (contact and (t-s.t0>6 or s.loops>=5)): s.lift(t); s.prev=None; return      # a reading that keeps being interrupted while the hand is on the screen: ask for the hand to leave instead of trying for ever
            if s.still>=.19 and not blind: s.state='read'; s.t0=t; s.G.accept(R,known=(m==0)); s.T.learn(im,s._offscreen(m,im)); s.readmask=m.copy(); s.ver+=1; s.G.lines=[]; s.need_still=True
        elif s.state in('read','guide','firing','fired','ask'):
            live=s.mode=='full' or s.state in('fired',); lost_pen=blind and s.state in('guide','firing') and s.tb<.6
            if lost_pen:                                                    # pen not located: no permission and no guidance, in every mode
                if s.permit is not None: s.permit=None; s.state='guide'
                if s.armed: s.armed=False; s.say(t,'off','')
            if live:
                c=s.G.check(R,m,s.el.safe if s.state in('guide','firing') and s.el is not None else None)
                if lost_pen: pass
                elif c['changed'] and not(blind and c['why']!='area'):
                    if s.state!='fired': s.adlog.append((t,c['box'],c['why']))
                    s.revoke(t,'pressed' if s.state=='fired' else c['why'],c['box'])
                else:
                    if s.state in('guide','firing'): s.evidence(t)
                    if not blind: s.G.absorb(R,m)
            if s.state=='fired' and t-s.t_fired>1.6: s.nochange(t)
        elif s.state=='rest':
            if not contact: s.state='settle'; s.still=0.; s.t0=t
            elif t-s.t0>4: s.t0=t; s.say(t,'rest','펜을 화면 밖으로 빼 주세요')
        s.prev=(m,g.astype(np.int16))
        if s.state=='guide': s.guide(t,contact)
    def _offscreen(s,m,im):
        """Camera pixels that must not be learned as screen: the hand, the pen, and everything outside the glass."""
        k=cv2.dilate(m,np.ones((9,9),np.uint8)); k[k>0]=1; return 1-cv2.warpPerspective(1-k,s.V.Hc,(im.shape[1],im.shape[0]),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP)
    def lift(s,t): s.state='rest'; s.loops=0; s.t0=t; s.armed=False; s.say(t,'rest','펜을 화면 밖으로 빼 주세요')
    def unseen(s,t): s.state='rest'; s.B.undo(); s.t0=t; s.armed=False; s.say(t,'rest','글자가 가려졌어요. 펜을 화면 밖으로 빼 주세요')
    # ---- reading
    def read(s,big,k):
        """Whole-screen reading of the 12 MP still. Text or buttons touched by the hand are marked hidden, never guessed."""
        im=s.V.full(big,k); L=s.ocr.read(im); s.reads+=1; q=s.T(cv2.resize(big,tuple(s.cam.size),interpolation=cv2.INTER_AREA)); m=s.readmask if q is None else cv2.max(s.readmask,s.zone(q)); s.readmask=m; keep=[]      # the hand may have moved a little between the last small picture and the still
        for l in L:
            o=ov(l['box'],m)
            if o<.15: l['hid']=o>.02; keep.append(l)
        ch=s.stops[-1][2] if s.stops and s.stops[-1][2] is not None else None
        try: P=parse(im,keep,None)
        except Exception as x: s.errs.append(f'read {type(x).__name__}: {x}'[:120]); P=dict(els=[],modal=None,lines=keep)      # this picture could not be understood: look again, never press from it
        s.P=P
        for e in P['els']: e.hidden=ov(e.box,m)>.02 or (e.region is not None and ov(e.region,m)>.65) or _near_hidden(e,m)
        P['hidden_area']=float((m>0).mean()); return P
    def after_read(s,t):
        """The reading is finished and no frame since the still disagreed with it."""
        s.loops=0; P=s.P; s.G.set_lines([l['box'] for l in P['lines']]); s._ads(P); v=dict(P); v['els']=[e for e in P['els'] if not e.hidden]
        s.B.hold=s.relook<1; s.B.mayask=s.relook>=2 and s.asks      # a question comes only where the device would otherwise give up
        try: a=s.B.plan(v)
        except Exception as x: s.errs.append(f'plan {type(x).__name__}: {x}'[:120]); a=Act('lost',why='internal error')
        cover=any(e.hidden for e in P['els']) or P['hidden_area']>.05; over=cover or P['hidden_area']>.002      # over: at least the pen tip is on the picture, and words under it were left out
        if over and s.rest<3 and (a.kind in('lost','unverified','mismatch','ask') or cover and (a.kind=='press' and a.why not in('togo','item','temp','size','keep','decline','start')) or cover and (a.why=='decline' and s.B.expect_opts and s.B.phase=='find')):
            s.rest+=1; s.B.undo(); s.state='rest'; s.t0=t; s.say(t,'rest','펜을 화면 밖으로 빼 주세요'); return
        if a.kind=='lost' and s.relook<2: s.relook+=1; s.B.undo(); s.state='settle'; s.still=-.6; s.t0=t; return      # look once more before giving up
        s.act=a; s.rest=0
        if a.kind=='press': s.relook=0
        if a.kind=='ask' and a.why=='button': s.state='ask'; s.t0=t; s.nq+=1; s.say(t,'ask','어느 것을 누를까요? '+', '.join(a.options)+'. 없으면 없음',options=a.options,button=True); return
        if a.kind=='ask' and s.askn<3: s.askn+=1; s.state='ask'; s.t0=t; s.say(t,'ask','사이즈를 골라 주세요: '+', '.join(a.options),options=a.options); return
        if a.kind!='press': s.end=a; s.state='end'; s.say(t,'end',closing(a,s.B,s.nq,s.held)); return
        s._go(t)
    def _go(s,t):
        a=s.act; P=s.P; e=a.el; s.el=e; s.state='guide'; s.aim=aim_point(e); s.last_cue=t; s.armed=False; s.cues=0; s.cue_tip=None; s.speak_until=t+.9
        c=e.region or e.box; s.crit=[]; 
        for i,l in enumerate(P['lines']):
            b=l['box']; x,y=(b[0]+b[2])/2,(b[1]+b[3])/2
            if c[0]<=x<=c[2] and c[1]<=y<=c[3]: q=s.G.lines[i]; s.crit.append([i,np.full(q[2]-q[0],t)])
        s.say(t,'target',PLAIN.get(a.why,e.text))
    def answer(s,t,text):
        if s.state!='ask': return
        if s.act.why=='button':      # the choice counts only for the screen it was read from: any change on it has already cancelled the question
            i=s.act.options.index(text) if text in s.act.options else None
            if i is None: s.end=Act('lost',why='none of the choices'); s.state='end'; s.say(t,'end',closing(s.end,s.B,s.nq,s.held)); return
            s.relook=0; s.act=s.B.chosen(s.act.els[i],s.act); s._go(t); return
        if text is None: s.end=type(s.act)('lost',why='size not offered'); s.state='end'; s.say(t,'end',closing(s.end,s.B,s.nq,s.held)); return
        s.B.g.size_label=text; s.state='settle'; s.still=0.; s.t0=t
    def _ads(s,P):
        """An area that keeps changing while everything else on the page stays the same is an advert. Words are compared by place, with small reading differences allowed.
        A popup is never an advert. An area with a price counts only if all its words were replaced each time, so a changed price or a sold-out mark never makes one.
        On a new page it is trusted again at once only if it shows words already seen in that advert; otherwise it must change once more. Whatever lies under the target is checked in any case."""
        L=[(l['text'],[v/2 for v in l['box']]) for l in P['lines']]; half=lambda b:[v/2 for v in b]; md=half(P['modal']) if P.get('modal') else None; old,oldmd,oldm=s.oldL,s.oldmd,s.oldm; s.oldL,s.oldmd,s.oldm=L,md,s.readmask.copy(); keep=[]
        mid=lambda b,a:a[0]<=(b[0]+b[2])/2<=a[2] and a[1]<=(b[1]+b[3])/2<=a[3]; ins=lambda a,Q:[l for l in Q if mid(l[1],a)]; out=lambda a,Q:[l for l in Q if not mid(l[1],a)]; words=lambda a,Q:[_n(t) for t,_ in ins(a,Q) if _n(t)]
        free=lambda a:not any(e.price is not None and mid(half(e.box),a) for e in P['els']); under=lambda a,m=md:m is not None and _part(a,m)>.1; known=lambda a,w:bool(words(a,L)) and all(any(fuzz.ratio(t,x)>=75 for x in w) for t in words(a,L)); area=lambda b:(b[2]-b[0])*(b[3]-b[1])/(W*H)
        def add(a,g):
            if under(a): return
            for q in keep:
                if _over(q[0],a)>.5: q[0]=_join(q[0],a); return
            keep.append([a,g])
        for a,g in zip(s.adbox,s.adsig):
            o=out(a,L); w=next((w for b,w in s.admem if _over(a,b)>.5),())
            if (free(a) or known(a,w)) and sum(any(_like(l,q) for q in g) for l in o)>=.6*max(1,len(o)): add(a,g)
        for a,w in s.admem:
            if known(a,w): add(a,out(a,L))
        if s.adlog and s.adlog[-1][1] is not None and s.adlog[-1][0]>s.adseen:
            s.adseen,b,why=s.adlog[-1]; m=next((a for a,_ in s.admem if a[0]<=b[0]+8 and a[1]<=b[1]+8 and a[2]>=b[2]-8 and a[3]>=b[3]-8 and not under(a)),None); u=list(b); ok=rep=False
            if old:
                ch=[x for t,x in L if not any(_like((t,x),q) for q in old) and ov([2*v for v in x],oldm)<.02]+[x for t,x in old if not any(_like((t,x),q) for q in L) and ov([2*v for v in x],s.readmask)<.02]      # words that came or went; words under the hand do not count
                for _ in range(4):
                    for x in ch:
                        if min(u[3],x[3])-max(u[1],x[1])>-8: u=_join(u,x)
                for r in [half(e.region) for e in P['els'] if e.region is not None]:
                    if _part(u,r)>.8 and area(r)<.35 and r[3]-r[1]<=2.5*(u[3]-u[1]): u=_join(u,r)
                if m is not None: u=_join(u,m) if area(_join(u,m))<1.4*area(m) else list(m)
                A,B=out(u,L),out(u,old); n=min(len(A),len(B)); x,y=''.join(words(u,L)),''.join(words(u,old)); rep=bool(x and y) and fuzz.ratio(x,y)<60
                ok=area(u)<.35 and n>=3 and sum(any(_like(l,q) for q in B) for l in A)>=.8*n and not under(u) and not under(u,oldmd)      # the hand hides different words each time, so compare with the shorter list
            if ok:
                pv=[q for q in s.adev if _over(q[0],u)>.5]
                if m is not None and (free(u) or rep or known(u,next(w for a,w in s.admem if a is m))): add(u,A)
                elif m is None and pv and why=='area' and (free(u) or rep and any(q[1] for q in pv)): add(_join(pv[-1][0],u) if area(_join(pv[-1][0],u))<.35 else u,A)
            if why=='area' and area(u)<.35: s.adev.append((u if ok else list(b),rep and ok))
        for a,_ in keep:
            q=next((q for q in s.admem if _over(a,q[0])>.5),None)
            if q is None: s.admem.append([a,set(words(a,L))])
            else: q[1].update(words(a,L)); q[0]=_join(a,q[0]) if area(_join(a,q[0]))<1.4*area(q[0]) else q[0]
        s.G.ads=[_trim([max(0,int(a[0]-3)),max(0,int(a[1]-3)),min(W,int(a[2]+4)),min(H,int(a[3]+4))],[half(e.region) for e in P['els'] if e.region is not None]) for a,_ in keep]; s.adsig=[g for _,g in keep]; s.adbox=[a for a,_ in keep]
    # ---- evidence that the words on the target are still the words we read
    def evidence(s,t):
        for q in s.crit:
            c=s.G.cols[q[0]] if q[0]<len(s.G.cols) else None
            if c is not None and len(c)==len(q[1]): q[1][c]=t
    def label_age(s,t):
        """Age of the oldest part of the target's text, ignoring the least visible tenth."""
        return max([t-float(np.percentile(q[1],10)) for q in s.crit] or [0.])
    # ---- voice and tone guidance
    def guide(s,t,contact):
        if t<s.speak_until: return
        if not contact or s.r is None:
            if (not contact and t-s.last_cue>2.2) or (contact and s.lost>6 and t-s.last_cue>1.6): s.last_cue=t; s.say(t,'touch','펜을 화면에 대 주세요' if not contact else '펜을 조금 세워 주세요')
            return
        tip=s.r['tip']; v=(s.aim-tip)*MM; sp=s.speed(t); inside=s.inside(tip,2.2)
        if s.armed and not inside: s.armed=False; s.say(t,'off','')
        if inside and sp<14 and s.r['ok']:
            if not s.armed and s.mode=='full' and s.label_age(t)>LABEL_AGE-1.2: s.unseen(t); return      # the words will be too old by the time of the squeeze: say so before inviting one
            if not s.armed: s.armed=True; s.say(t,'arm','여기예요. 꾹 쥐어 주세요')
            return
        if inside and sp<14 and t-s.last_cue>1.7: s.last_cue=t; s.say(t,'touch','펜을 조금 세워 주세요'); return
        moved=s.cue_tip is not None and np.hypot(*(tip-s.cue_tip))*MM>max(1.5,.35*s.cue_d)
        if sp<14 and not s.armed and not inside and (t-s.last_cue>(1.7 if s.cues else 0.) or (moved and t-s.last_cue>.35)):   # speak again only after the last move has finished
            w,q=quant(v)
            if not w: b=s.el.safe; c=np.array([(b[0]+b[2])/2,(b[1]+b[3])/2]); q=np.sign((c-tip)*MM)*5*(np.abs((c-tip)*MM)>2); w,q=quant(q)
            if w: s.last_cue=t; s.cue_tip=tip.copy(); s.cue_d=float(np.hypot(*q)); s.cues+=1; s.say(t,'move',w,vec=q)
    def speed(s,t):
        h=[q for q in s.hist if t-q[0]<=.25]; return 99. if len(h)<2 else float(np.hypot(*(h[-1][1]-h[0][1]))*MM/max(.03,h[-1][0]-h[0][0]))
    def inside(s,p,mm):
        b=s.el.safe; k=min(mm/MM,(b[2]-b[0])*.3,(b[3]-b[1])*.3); return b[0]+k<=p[0]<=b[2]-k and b[1]+k<=p[1]<=b[3]-k
    # ---- the gate: runs on a frame taken after the squeeze
    def gate(s,t,im,contact):
        """Returns (allow, reason). Every rule must pass on this one new frame. The permission can still be withdrawn until the relay closes."""
        if s.state!='guide' or not s.armed: return False,'not ready'
        if not contact: return False,'pen not on glass'
        r=s.T(im)
        if r is None or not r['ok']: return False,'pen not clear'
        s.r=r; R=s.V.small(im); m=s.zone(r)
        if s.mode=='full':
            c=s.G.check(R,m,s.el.safe)
            if c['changed']: s.adlog.append((t,c['box'],c['why'])); s.permit=True; s.revoke(t,c['why'],c['box']); return False,'screen changed'
            s.evidence(t)
            if s.label_age(t)>LABEL_AGE: s.unseen(t); return False,'label hidden'
        if not s.inside(r['tip'],1.2): return False,'outside the button'
        if not s.hist or t-s.hist[-1][0]>.3 or np.hypot(*(s.hist[-1][1]-r['tip']))*MM>5: return False,'moving'
        s.permit=dict(at=t+LGATE,ver=s.ver); s.state='firing'; return True,''
    def close(s,t,contact):
        """The relay is about to close. True only if nothing withdrew the permission since the gate."""
        if s.permit is None or s.state!='firing': return False
        if not contact: s.permit=None; s.state='guide'; s.armed=False; return False
        s.permit=None; s.state='fired'; s.t_fired=t; s.armed=False; return True
    def nochange(s,t):
        s.say(t,'info','이미 골라져 있어요' if s.B.nochange() else '아직 안 눌렸어요')
        s.state='settle'; s.still=0.; s.t0=t; s.ver+=1
def closing(a,B,asked=0,held=0):
    """The last spoken line always says what happened. It never stops in silence, and it says when something may be left in the basket."""
    if a.kind=='finish':      # the two counts are what the device really did in this order
        c=lambda n:{1:'한',2:'두',3:'세',4:'네'}.get(n,str(n))+' 번'; w=([c(asked)+' 여쭤봤']if asked else [])+([c(held)+'은 화면이 바뀌어서 안 눌렀']if held else [])
        nt=getattr(a,'noask',False)      # this kiosk never asked: say so, never claim it
        return (('메뉴와 금액이 말씀하신 것과 같아요. 여기는 포장 전문점이라고 쓰여 있어요. 매장인지 포장인지는 기계가 묻지 않았어요. 결제 화면이에요' if getattr(a,'only',False) else '메뉴와 금액이 말씀하신 것과 같아요. 매장인지 포장인지는 기계가 묻지 않았어요. 직원에게 말씀해 주세요. 결제 화면이에요') if nt else '주문이 말씀하신 것과 같아요. 결제 화면이에요')+('. '+'고, '.join(w)+'어요' if w else '')
    left=' 장바구니에 담긴 메뉴가 있을 수 있어요.' if B.phase=='checkout' else ''
    if a.kind=='mismatch': return f'주문이 말씀하신 것과 달라요. {a.why}.{left} 직원을 불러 주세요'
    if a.kind=='unverified': return f'주문이 맞는지 확인하지 못했어요.{left} 직원에게 확인해 주세요'
    if a.why=='sold out': return f'말씀하신 메뉴는 품절이에요.{left} 다른 메뉴를 원하시면 다시 말씀해 주세요'
    return f'여기서는 끝까지 도와드리지 못했어요.{left} 직원을 불러 주세요'
PLAIN=dict(decline='거절',keep='계속',dismiss='확인')
def _near_hidden(e,m):
    """A name can continue under the hand (디카페인 | 아메리카노). Look one word to the left and right inside the same card."""
    b=e.box; h=b[3]-b[1]; r=e.region or [b[0]-6*h,b[1],b[2]+6*h,b[3]]; h=min(h,60); return ov([max(r[0],b[0]-5*h),b[1],min(r[2],b[2]+5*h),b[3]],m)>.02
def _n(t): return re.sub(r'[^0-9A-Za-z가-힣]','',t)
def _cut2(a,b): return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def _trim(a,R):
    """Changes are found in squares of 20 points, so an advert is taken up to one square too large. A button that stands right at its edge is not part of it."""
    a=list(a)
    for r in R:
        if _part(r,a)>.5 or _part(a,r)>.5: continue
        w,h=min(a[2],r[2])-max(a[0],r[0]),min(a[3],r[3])-max(a[1],r[1])
        if w<=0 or h<=0: continue
        if h<=24 and h<=w: k,v=(3,int(r[1])+2) if r[3]>a[3] else (1,int(r[3])-2)
        elif w<=24: k,v=(2,int(r[0])+2) if r[2]>a[2] else (0,int(r[2])-2)
        else: continue
        a[k]=min(a[k],v) if k>1 else max(a[k],v)
    return a
def _part(a,b): return _cut2(a,b)/max(1,(a[2]-a[0])*(a[3]-a[1]))      # share of a that lies in b
def _over(a,b): return _cut2(a,b)/max(1,min((a[2]-a[0])*(a[3]-a[1]),(b[2]-b[0])*(b[3]-b[1])))
def _join(a,b): return [min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3])]
def _like(l,k):
    """Same words at the same place. Small reading differences and a different split into pieces are allowed."""
    return _over(l[1],k[1])>.5 and fuzz.partial_ratio(_n(l[0]) or l[0],_n(k[0]) or k[0])>=70
def aim_point(e):
    """Below and right of the label when there is room, so that the pen does not hide the words we must keep checking (camera is upper left)."""
    l=e.box; b=e.safe; pd=(36/MM,15/MM); q=[max(b[0],l[0]-pd[0]),max(b[1],l[1]-pd[1]),min(b[2],l[2]+pd[0]),min(b[3],l[3]+pd[1])]; b=q if q[2]-q[0]>8 and q[3]-q[1]>8 else b      # stay near the words: the edge of a large plain area is only a guess
    m=min(9/MM,(b[2]-b[0])*.4,(b[3]-b[1])*.4); best=None
    for x in np.linspace(b[0]+m,b[2]-m,9):
        for y in np.linspace(b[1]+m,b[3]-m,9):
            edge=min(x-b[0],b[2]-x,y-b[1],b[3]-y)*MM; clear=max(y-l[3],0)+.7*max(x-l[2],0); q=min(edge,14)*2+min(clear*MM,12)-.03*np.hypot(x-(b[0]+b[2])/2,y-(b[1]+b[3])/2)*MM
            if best is None or q>best[0]: best=(q,x,y)
    return np.array(best[1:])
