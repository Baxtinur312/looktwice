"""Adds explanatory counts to proposal/results.json, from the raw run lines. It changes no scored number. Written after the test."""
import json,glob,os,collections
D=os.path.dirname(os.path.abspath(__file__)); L=lambda s:[json.loads(l) for f in sorted(glob.glob(f'{D}/../runs/final{s}_*.jsonl')) for l in open(f)]
r=json.load(open(D+'/results_round2.json')); A=L('A'); C=L('C'); Y={y['key']:y for y in C}; kind=lambda q:'none' if q['judge']=='miss' else ('other' if q['gt']!=q['planned'] else 'step')
t=collections.Counter(kind(q) for y in A for q in y['presses'] if q['bad']); assert sum(t.values())==r['wrong']
ok=[y for y in A if y['ok']]; bad=[y for y in A if not y['ok'] and y['cart']]; e=collections.Counter(); k=collections.Counter()
for key,y in Y.items():
    if not key.endswith('|nolive') or y.get('void'): continue
    k[y['plan'][0]]+=1
    if y['plan'][2]<.08-1e-9: continue
    for m,z in (('off',y),('on',Y[key.replace('|nolive','|full')])):
        b=[q for q in z['new'] if q['bad']]
        if b: e[m+('_empty' if b[0]['judge']=='miss' else '_other')]+=1
new=dict(wrong_split=dict(t),orders_ok_clean=sum(not any(q['bad'] for q in y['presses']) for y in ok),fail_with_basket=len(bad),fail_wrong_temp=sum(any(i['temp']!=y['goal']['temp'] for i in y['cart']) for y in bad),timed_kinds=dict(k),early_off_empty=e['off_empty'],early_off_other=e['off_other'],early_on_empty=e['on_empty'],early_on_other=e['on_other'])
for a,b in new.items(): print(a,b,'' if r.get(a)==b else 'NEW OR CHANGED')
r.update(new); json.dump(r,open(D+'/results_round2.json','w'),indent=1,ensure_ascii=False)
