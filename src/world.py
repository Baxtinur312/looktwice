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
def request_of(g):
    """What the customer said when ordering, in words. Nothing about the page, the labels on it or the right button."""
    return dict(name=g['base'],temp=g['temp'],size=g['size'],togo=g['togo'])
def customer_answers(g,spoken,options,label=None):
    """The simulated customer (customer_text.py, written by another model that saw neither this code nor the kiosks) hears the choices as they were read, remembers the button names the device has spoken so far, and names one choice, or none."""
    from customer_text import choose; from parse import norm
    if g['size'] and label:      # the size they want, by the word this kiosk uses for it: they know it when they hear exactly this word
        k=[i for i,o in enumerate(options) if norm(label) in [norm(o)]+[norm(q) for q in re.split(r'[\s/·,()]+',o)]]
        if len(k)==1: return options[k[0]]
    i=choose(request_of(g),list(spoken),list(options)); return None if i is None else options[i]
def customer_picks(options,label):
    """The simulated customer hears the choices as they were read (with any reading mistakes) and picks the one that sounds like the size they want."""
    from rapidfuzz import fuzz; from parse import jamo,norm,halves
    if not label or not options: return None
    w=[[norm(q) for q in re.split(r'[\s/·,()]+',o)] for o in options]; k=[i for i,q in enumerate(w) if norm(label) in q]      # 'L, for two people' is heard as L
    if len(k)==1: return options[k[0]]
    lw=[norm(q) for q in re.split(r'[\s/·,()]+',label) if norm(q)]; k=[i for i,q in enumerate(w) if len(q)==1 and q[0] in lw]      # 'M' is what they know as 'M 470ml'
    if len(k)==1: return options[k[0]]
    f=lambda a,b:fuzz.ratio(jamo(norm(a)),jamo(norm(b))); s=[max(f(x,y) for x in [o]+halves(o) for y in [label]+halves(label)) for o in options]; i=int(np.argmax(s)); return options[i] if s[i]>=60 else None
def unit_price(m,g): x=next(x for x in m if x['id']==g['id']); return x['price']+next((z['add'] for z in x['sizes'] if z['key']==g['size']),0)
def asks_togo(url):
    """Scoring only. Does this kiosk have an eat-in or take-away question at all? If it has none, that part of the order cannot be entered there and is not counted. If in doubt: yes."""
    t=open(url.split('file://')[-1].split('?')[0],encoding='utf8').read()
    if re.search(r"start:(here|togo)|start:['\"`]?\s*[+$]|=(here|togo)\b|set_?(here|togo)|(other|opt|toggle|mode):[^'\"`\s]{0,12}(here|togo|takeout|dine|pack)",t,re.I): return True
    B=re.findall(r'<button.*?</button>|<[a-z]+[^>]*data-gt[^>]*>[^<]*',t,re.S|re.I)      # a control whose words name eating here or taking away, however it is marked
    return any(re.search('매장|포장|먹고|가져|테이크|드시고|eat ?in|dine|take ?(out|away)|to ?go',b,re.I) for b in B)
def togo_ok(st,g,asks=True): return st['togo']==g['togo'] or not asks      # without a question the page's inner starting value was nobody's choice
def order_ok(st,g,price=None):
    c=st['cart']; return len(c)==1 and c[0]['base']==g['base'] and c[0]['temp']==g['temp'] and c[0]['size']==g['size'] and c[0]['qty']==1 and (price is None or (c[0]['price']==price and st['total']==price))
NOWORD=re.compile(r'\s*(?:(?:영수증|출력|발행|번호표|알림|문자|포장)(?:은|는|을|를)?\s*)?(아니|안\s*(할|함|해|넣|받)|없|괜찮|필요\s*없|됐어|선택\s*안|추가\s*안|추가하지|기본|단품)')      # 단품: only the burger, not the set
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
    if r=='other' and v in('here','togo'): return 'ok' if v==g['togo'] else 'wrong'      # round 2, change 9: the same question, marked `other:here` or `other:togo` by the page
    if r=='opt' and v in('other=here','other=togo'): return 'ok' if v=='other='+g['togo'] else 'wrong'      # round 2: the eat-in question asked inside the basket page
    if r=='opt' and v.startswith('other') and NOWORD.match(label or ''): return 'neutral'      # answering No to an extra, such as separate wrapping
    if r=='opt': a,_,b=v.partition('='); return 'ok' if (a=='temp' and b==g['temp']) or (a=='size' and b==g['size']) else 'wrong'
    if r=='next' or gt=='cart:open': return 'ok'
    if r=='close': return 'neutral'
    if r=='add': return 'ok' if order_ok(st2,g) else 'wrong'
    if r=='pay': return 'ok' if order_ok(st,g) else 'wrong'
    if r=='remove': return 'ok' if not order_ok(st,g) else 'wrong'
    return 'wrong'
