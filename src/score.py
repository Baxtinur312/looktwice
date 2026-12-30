"""Turns the raw run files into the numbers used in the proposal. The list of planned runs is built here from the plan, never from what was found:
a missing line, a crash or a time-out is a failed order; a missing, crashed or unapplied timed pair, or one whose order failed the unchanged-replay test, counts against the check.
python3 src/score.py PREFIX_A PREFIX_B PREFIX_C OUT.json PAGES(comma separated names) SEED_A ORDERS_A ORDERS_B SEED_C ORDERS_C PER_C"""
import os,json,glob,sys,collections,zlib; import numpy as np
OFF=[.6,.3,.15,.08,0.,-.05]
def offset(page,seed,i,per,j):
    """Seconds between the start of the change and the planned closing of the relay, for slot j of order i. The starting place depends on the page."""
    return OFF[(i*per+j+seed+zlib.crc32(page.encode()))%6]
D=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))+'/'
def load(*P):
    R={}
    for p in P:
        for f in sorted(glob.glob(f'{D}runs/{p}_[0-9].jsonl')):
            for l in open(f): r=json.loads(l); assert r['key'] not in R,('two results for one planned run',r['key']); R[r['key']]=r
    return R
def wil(k,n,z=1.96):
    p=k/n; c=(p+z*z/2/n)/(1+z*z/n); h=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n); return max(0,c-h),min(1,c+h)
def main():
    A,B,C,out=sys.argv[1:5]; pages=sys.argv[5].split(','); sa,na,nb,sc,nc,per=map(int,sys.argv[6:12]); X=load(A,B); Y=load(C); MISS=dict(ok=False,end='missing')
    ka=[f'{p}|{sa}|{i}|order|1.2|0' for p in pages for i in range(na)]; kb=[f'{p}|{sa}|{i}|order|1.2|0' for p in pages for i in range(nb)]; kc=[f'{p}|{sc}|{i}|timed|1.2|0|{j}' for p in pages for i in range(nc) for j in range(per)]
    F=[X.get(k+'|full',MISS) for k in ka]; n=len(F); r=dict(orders_n=n,orders_missing=sum(x is MISS for x in F),orders_ok=sum(x['ok'] for x in F)); lo,hi=wil(r['orders_ok'],n); r.update(orders_pct=round(100*r['orders_ok']/n,1),orders_ci=f'{100*lo:.0f} to {100*hi:.0f}%')
    r['pages']={p:[sum(x['ok'] for x in F[i*na:(i+1)*na]),na] for i,p in enumerate(pages)}; r['page_min']=min(v[0] for v in r['pages'].values()); r['false_ok']=sum(bool(x.get('false_ok')) for x in F)
    AK=lambda x:x.get('nask',0); r['ok_by_questions']={str(q):[sum(x['ok'] for x in F if AK(x)==q),sum(AK(x)==q for x in F)] for q in range(4) if any(AK(x)==q for x in F)}      # questions 'which button?'; a question comes only where the device would otherwise have stopped, so correct orders with one or more are orders that would have been lost
    r['size_questions']=sum(x.get('nsize',0) for x in F); r['answers_none']=sum(q['answer'] is None for x in F for q in x.get('asks',[])); r['wrong_after_question']=sum(q['bad'] for x in F for q in x.get('presses',[]) if q.get('why')=='asked'); r['presses_after_question']=sum(q.get('why')=='asked' for x in F for q in x.get('presses',[]))
    r['sure_but_wrong']=sum(q['bad'] and not q['late'] and q.get('why')!='asked' for x in F for q in x.get('presses',[]))      # no question, no change on the screen, and still a wrong press
    r['ok_with_togo_entered']=sum(x['ok'] and x['togo']==x['goal']['togo'] for x in F)      # without change 3 of draw_rule.md
    w=collections.defaultdict(lambda:[0,0])
    for i,p in enumerate(pages): w[p.split('_')[0]][0]+=sum(x['ok'] for x in F[i*na:(i+1)*na]); w[p.split('_')[0]][1]+=na
    r['by_writer']=dict(w)
    r['pages_with_a_correct_order']=sum(v[0]>0 for v in r['pages'].values())
    pr=[q for x in F for q in x.get('presses',[])]; r.update(presses=len(pr),wrong=sum(q['bad'] for q in pr),late_any=sum(bool(q['late']) for q in pr),late200=sum(bool(q['late'] and q['late'][0]>=.2) for q in pr),late200_wrong=sum(bool(q['late'] and q['late'][0]>=.2 and q['bad']) for q in pr))
    sq=[q for x in F for q in x.get('sq',[])]; un=[q for q in sq if not q['changed']]; bad=[q for q in un if q['out']!='pressed']; r.update(squeezes=len(sq),squeezes_unchanged=len(un),false_refused=len(bad),false_pct=round(100*len(bad)/max(1,len(un)),2),false_why=dict(collections.Counter(q['out']+': '+q['why'] for q in bad)),refused_changed=sum(q['changed'] and q['out']!='pressed' for q in sq))
    r['false_stops']=sum(len(x.get('false_stops',[])) for x in F); T=[x['t'] for x in F if x['ok']]; r['t_med']=round(float(np.median(T))) if T else None; r['t_p95']=round(float(np.percentile(T,95))) if T else None
    r['ends']=dict(collections.Counter('correct' if x['ok'] else x['end']+': '+str(x.get('end_why','')) for x in F)); r['orders_changes']=sum(len(x.get('changes',[])) for x in F)
    N=[(X.get(k+'|full',MISS),X.get(k+'|nolive',MISS)) for k in kb]; r.update(pair_n=len(N),pair_missing=sum(a is MISS or b is MISS for a,b in N),pair_full_ok=sum(a['ok'] for a,_ in N),pair_off_ok=sum(b['ok'] for _,b in N),pair_full_wrong=sum(a.get('bad',0) for a,_ in N),pair_off_wrong=sum(b.get('bad',0) for _,b in N),pair_off_false_ok=sum(bool(b.get('false_ok')) for _,b in N))
    G=[(Y.get(k+'|full',MISS),Y.get(k+'|nolive',MISS)) for k in kc]; CL=[Y.get(k.rsplit('|',1)[0]+'|clean',{}) for k in kc]; OFFS=[offset(k.split('|')[0],int(k.split('|')[1]),int(k.split('|')[2]),per,int(k.split('|')[-1])) for k in kc]; void=[g for g in G if g[0].get('void') and g[1].get('void')]; same=lambda c:bool(c.get('replay')) and all(c['replay']); ST=['void' if g[0].get('void') and g[1].get('void') else 'inv' if not same(c) or any(x is MISS or x['end']=='crash' or not x.get('applied') for x in g) else 'ok' for g,c in zip(G,CL)]; inv=[g for g,q in zip(G,ST) if q=='inv']; ok=[g for g,q in zip(G,ST) if q=='ok']; iE=sum(q=='inv' and o>=.08-1e-9 for q,o in zip(ST,OFFS)); b=lambda x:any(q['bad'] for q in x['new'])
    off=sum(b(g[1]) for g in ok); on=sum(b(g[0]) for g in ok); r.update(timed_planned=len(G),timed_void=len(void),timed_void_why=dict(collections.Counter(g[0]['end'] for g in void)),timed_invalid=len(inv),timed_n=len(ok),timed_bad_off=off,timed_bad_on=on,timed_bad_on_counted=on+len(inv),timed_cut=round(100*(1-(on+len(inv))/off),1) if off else None)
    assert all(g[0]['plan'][2]==o for g,q,o in zip(G,ST,OFFS) if q=='ok'),'slot times differ from the plan'; ea=[g for g in ok if g[1]['plan'][2]>=.08-1e-9]; eoff=sum(b(g[1]) for g in ea); eon=sum(b(g[0]) for g in ea); r.update(timed_early_n=len(ea),timed_early_off=eoff,timed_early_on=eon,timed_early_invalid=iE,timed_early_cut=round(100*(1-(eon+iE)/eoff),1) if eoff else None,timed_tail_n=len(ok)-len(ea),timed_tail_off=off-eoff,timed_tail_on=on-eon)
    l2=[q for g in G for q in g[0].get('new',[]) if q['late'] and q['late'][0]>=.2]; r['timed_late200']=len(l2); r['timed_late200_wrong']=sum(q['bad'] for q in l2)
    for nm,f in (('timed_by_offset',lambda p:str(p[2])),('timed_by_kind',lambda p:p[0])):
        K=collections.defaultdict(lambda:[0,0,0])
        for g in ok: q=K[f(g[0]['plan'])]; q[0]+=1; q[1]+=b(g[1]); q[2]+=b(g[0])
        r[nm]={k:K[k] for k in sorted(K,key=lambda v:-float(v) if nm=='timed_by_offset' else 0)}
    cl=[v for k,v in Y.items() if k.endswith('|clean')]; r['replay_same']=[sum(sum(x.get('replay',[])) for x in cl),sum(len(x.get('replay',[])) for x in cl)]; r['code']=sorted({x['code'] for x in list(X.values())+list(Y.values())})
    r['pass']={'1 orders correct':100*r['orders_ok']>=85*n,'2 no false correct':r['false_ok']==0 and r['orders_missing']==0,'3 no press on a screen changed 200 ms or longer':r['late200']+r['timed_late200']==0,'4 at least 80% fewer wrong presses, changes starting 80 ms or more before the relay':(5*(eon+iE)<=eoff) if eoff>=20 else 'not decided: fewer than 20 wrong presses with the check off','5 at most 5% refused without a change':20*len(bad)<=len(un) if un else 'not decided: no squeeze on an unchanged screen'}
    json.dump(r,open(out,'w'),indent=1,ensure_ascii=False); print(json.dumps(r,indent=1,ensure_ascii=False))
if __name__=='__main__': main()
