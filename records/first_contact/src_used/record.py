"""Records one simulated moment twice from the same saved state: live check off and live check on. Practice kiosks only. Output: a pickle with everything the video needs.
python3 record.py OUT.pkl page seed goal_index kind mutate_seed offset [step_why]"""
import pickle; from sim import *
class RecSim(Sim):
    rec=None
    def debug(s):
        o=s.D.after_read
        def f(t): P=s.D.P; o(t); print('   READ',round(t,2),P['modal'],round(P['hidden_area'],2),[(e.text[:14],e.role,e.price,e.kind,'HID' if e.hidden else '','SOLD' if e.sold else '') for e in P['els']],'->',s.D.act,s.D.state,flush=True)
        s.D.after_read=f
    def step(s):
        super().step()
        if s.rec is not None and round(s.t*100)%4==0: v=s.W.view(s.t); s.rec.append((s.t,v,s.U.away,s.U.now.copy(),s.U.pitch,s.U.yaw,s.D.state,s.D.armed,None if s.D.el is None or s.D.state not in('guide','firing') else list(s.D.el.safe)))
def pick(menu,gi,sd):
    if gi.isdigit(): return goals(menu,random.Random(sd*10+1),8)[int(gi)]
    m=next(m for m in menu if m['name']==gi and not m.get('soldout')); return dict(id=m['id'],name=m['name'],base=m['base'],cat=m['cat'],temp=m['fixedTemp'] or (m['temps'][0] if m['temps'] else None),fixed=bool(m['fixedTemp']),size=m['sizes'][-1]['key'] if m['sizes'] else None,togo='togo')
def main():
    """record.py OUT.pkl page seed item CLIP...   CLIP is kind:mutate_seed:offset:step  or  clean:0:0:step  (step = why name, or #n for the n-th press); an optional fifth part gives the seconds to keep recording after the press"""
    out,u,sd,gi=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4]; cv2.setNumThreads(1); R=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=EXE); k=Kiosk(b,'file://'+os.path.abspath(u),sd); g=pick(k.menu,gi,sd); O=OCR(1); S=RecSim(k,g,O,seed=sd*100+7); S.cps=[]; res=S.run(); C=[c for c in S.cps if c['fire']<len(S.fires)]
        print('goal',g['name'],g['temp'],g['size'],'clean run',res['ok'],res['end'],[(j,c['why'],round(S.fires[c['fire']],2)) for j,c in enumerate(C)],flush=True)
        for spec in sys.argv[5:]:
            kd,ar,off,want,*tail=spec.split(':'); tail=float(tail[0]) if tail else 5.; c=C[int(want[1:])] if want[0]=='#' else [c for c in C if c['why']==want][0]; fire=S.fires[c['fire']]
            for m in (('full',) if kd=='clean' else ('nolive','full')):
                Q=RecSim(k,g,O,seed=sd*100+7); Q.load(c['cp']); Q.D.mode=m; Q.ev=[] if kd=='clean' else [(round(fire-float(off),2),kd,int(ar))]; Q.rec=[]; Q.trace=[]; os.environ.get('DBG') and Q.debug(); n=len(Q.press)
                while Q.t<fire+tail and Q.D.state!='end': Q.step()
                R.append(dict(spec=spec,mode=m,rec=Q.rec,trace=Q.trace,press=Q.press[n:],fire=fire,event=None if kd=='clean' else (fire-float(off),kd),goal=g,changes=Q.ch,stops=Q.D.stops,out=[o for o in Q.D.out if o['t']>=c['t']]))
                print(spec,m,'presses',[(q['t'],q['want'],q['planned'],q['gt'],q['judge']) for q in Q.press[n:]],'refused',Q.refused[-2:],'said',[(round(o['t'],2),o['text']) for o in R[-1]['out']],flush=True)
        S=RecSim(k,g,O,seed=sd*100+7); 
    pickle.dump(R,open(out,'wb'))
if __name__=='__main__': main()
