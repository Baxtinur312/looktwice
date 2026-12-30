"""The simulated kiosk (a real web page) plus ground truth for scoring. The device never reads anything from here except pictures."""
import re, sys, random, cv2, numpy as np, os
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','kiosks')); from validate import VIS,goals,EXE
class Kiosk:
    def __init__(s,browser,url,seed): s.pg=browser.new_page(viewport=dict(width=1080,height=1920)); s.err=[]; s.pg.on('pageerror',lambda e:s.err.append(str(e)[:100])); s.url=url; s.seed=seed; s.hist=[]; s.load()
    def load(s): s.hist=[]; s.pg.goto(s.url+('&' if '?' in s.url else '?')+f'seed={s.seed}'); s.menu=s.pg.evaluate('kioskMenu()')
    def shot(s): return cv2.imdecode(np.frombuffer(s.pg.screenshot(),np.uint8),1)
    def vis(s): return s.pg.evaluate(VIS)
    def state(s): return s.pg.evaluate('kioskState()')
    def at(s,x,y):
        """What control is really under this point now (ground truth, for scoring only)."""
        return s.pg.evaluate('([x,y])=>{const e=document.elementFromPoint(x,y);const h=e&&e.closest("[data-gt]");return h?h.dataset.gt:null}',[float(x),float(y)])
    def tap(s,x,y): g=s.at(x,y); s.label=s.pg.evaluate('([x,y])=>{const e=document.elementFromPoint(x,y);const h=e&&e.closest("[data-gt]");return h?h.innerText:""}',[float(x),float(y)]); s.pg.mouse.click(float(x),float(y)); s.hist.append(('tap',float(x),float(y))); return g
    def js(s,c,log=False):
        if log: s.hist.append(('js',c))
        return s.pg.evaluate(c)
    def restore(s,h):
        s.load()
        for a in h: (s.pg.mouse.click(a[1],a[2]) if a[0]=='tap' else s.pg.evaluate(a[1]))
        s.hist=list(h)
    def close(s): s.pg.close()
def goal_for(m,g):
    """What the customer asks for. The word this kiosk uses for a size is unknown until the device reads the choices aloud and the customer picks one."""
    from brain import Goal
    return Goal(g['base'],g['temp'],g['size'],None,g['togo'])
def true_label(m,g): return next((z['label'] for z in next(x for x in m if x['id']==g['id'])['sizes'] if z['key']==g['size']),None)
def customer_picks(options,label):
    """The simulated customer hears the choices as they were read (with any reading mistakes) and picks the one that sounds like the size they want."""
    from rapidfuzz import fuzz; from parse import jamo,norm,halves
    if not label or not options: return None
    w=[[norm(q) for q in re.split(r'[\s/·,()]+',o)] for o in options]; k=[i for i,q in enumerate(w) if norm(label) in q]      # 'L, for two people' is heard as L
    if len(k)==1: return options[k[0]]
    f=lambda a,b:fuzz.ratio(jamo(norm(a)),jamo(norm(b))); s=[max(f(x,y) for x in [o]+halves(o) for y in [label]+halves(label)) for o in options]; i=int(np.argmax(s)); return options[i] if s[i]>=60 else None
def unit_price(m,g): x=next(x for x in m if x['id']==g['id']); return x['price']+next((z['add'] for z in x['sizes'] if z['key']==g['size']),0)
def order_ok(st,g,price=None):
    c=st['cart']; return len(c)==1 and c[0]['base']==g['base'] and c[0]['temp']==g['temp'] and c[0]['size']==g['size'] and c[0]['qty']==1 and (price is None or (c[0]['price']==price and st['total']==price))
NOWORD=re.compile(r'\s*(아니|안\s*(할|함|해|넣|받)|없|괜찮|필요\s*없|됐어|선택\s*안|추가\s*안|추가하지|기본|단품)')      # 단품: only the burger, not the set
def judge(gt,st,st2,g,label=''):
    """Was the press that really happened a correct step? st/st2: kiosk state before and after. 'ok', 'neutral' (looking around, no effect on the order) or 'wrong'."""
    if gt is None: return 'miss'
    r,_,v=gt.partition(':')
    if gt=='close:popup': return 'ok'
    if r=='start': return 'ok' if v in('any',g['togo']) else 'wrong'
    if r in('cat','back') or gt in('nav:next','nav:prev'): return 'neutral'
    if r=='item': return 'ok' if v==g['id'] and st['screen']=='menu' else 'wrong'
    if r=='other' and NOWORD.match(label or ''): return 'neutral'      # round 2: 'not needed' to an extra such as a spoon, whatever the page calls the button
    if r=='other' and re.fullmatch({'togo':r'\s*(포장|테이크\s*아웃|가져).{0,8}','here':r'\s*(매장|먹고).{0,8}'}[g['togo']],label or '',re.S): return 'ok'      # round 2: a switch at the top that says exactly what the customer asked for
    if r=='opt' and v.startswith('other') and NOWORD.match(label or ''): return 'neutral'      # answering No to an extra, such as separate wrapping
    if r=='opt': a,_,b=v.partition('='); return 'ok' if (a=='temp' and b==g['temp']) or (a=='size' and b==g['size']) else 'wrong'
    if r=='next' or gt=='cart:open': return 'ok'
    if r=='close': return 'neutral'
    if r=='add': return 'ok' if order_ok(st2,g) else 'wrong'
    if r=='pay': return 'ok' if order_ok(st,g) else 'wrong'
    if r=='remove': return 'ok' if not order_ok(st,g) else 'wrong'
    return 'wrong'
