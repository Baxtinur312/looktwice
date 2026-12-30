"""Checks a kiosk page against CONTRACT.md using only the markup. Prints counts, never the layout. Usage: python3 validate.py file.html [...]"""
import sys,random,json; from playwright.sync_api import sync_playwright
import os
_X='/home/user/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell'
EXE=os.environ.get('CHROME') or (_X if os.path.exists(_X) else None)      # None: Playwright's own browser
VIS="""()=>[...document.querySelectorAll('[data-gt]')].map(e=>{const r=e.getBoundingClientRect();const x=r.x+r.width/2,y=r.y+r.height/2;const t=document.elementFromPoint(x,y);const h=t&&t.closest('[data-gt]');return {gt:e.dataset.gt,x:r.x,y:r.y,w:r.width,h:r.height,top:h===e}}).filter(o=>o.w>0&&o.h>0&&o.top)"""
def oracle(st,vis,goal,menu,seen):
    """Next correct control, from ground truth. Used to prove an order is possible and to count its presses."""
    G=[v['gt'] for v in vis]; has=lambda *p:next((g for q in p for g in G if g.startswith(q)),None)
    if st['modal'] and has('close:popup'): return 'close:popup'
    if st['screen']=='start': return has('start:'+goal['togo'],'start:any')
    if has('close:popup'): return 'close:popup'
    ok=lambda c:c['base']==goal['base'] and c['temp']==goal['temp'] and c['size']==goal['size'] and c['qty']==1
    if not st['cart']:
        o=[]
        if goal['temp'] and not goal['fixed']: o.append('opt:temp='+goal['temp'])
        if goal['size']: o.append('opt:size='+goal['size'])
        vo=[g for g in o if g in G and g not in seen]
        if vo: seen.add(vo[0]); return vo[0]
        if has('add:cart'): return 'add:cart'
        if has('next:step'): return 'next:step'
        if 'item:'+goal['id'] in G: return 'item:'+goal['id']
        c='cat:'+goal['cat']
        if c in G and c not in seen: seen.add(c); return c
        return has('nav:next')
    if not(len(st['cart'])==1 and ok(st['cart'][0])): return None
    if st['screen']=='pay': return 'DONE'
    return has('pay:go') or has('cart:open') or has('next:step')
def goals(menu,rng,n):
    o=[m for m in menu if not m.get('soldout')]; dr=[m for m in o if m['temps'] or m['fixedTemp'] or m['sizes']]; out=[]
    for k in range(n):
        m=rng.choice(dr if k%4 and dr else o); t=m['fixedTemp'] or (rng.choice(m['temps']) if m['temps'] else None); z=rng.choice(m['sizes'])['key'] if m['sizes'] else None
        out.append(dict(id=m['id'],name=m['name'],base=m['base'],cat=m['cat'],temp=t,fixed=bool(m['fixedTemp']),size=z,togo=rng.choice(['here','togo'])))
    return out
def main():
    bad=0
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=EXE); 
        for f in sys.argv[1:]:
            err=[]; pg=b.new_page(viewport=dict(width=1080,height=1920)); pg.on('pageerror',lambda e:err.append(str(e)[:120])); pg.on('request',lambda r:err.append('network '+r.url[:60]) if r.url.startswith('http') else None); L=[]
            for seed in (1,2,5):
                pg.goto(f'file://{f}?seed={seed}'); menu=pg.evaluate('kioskMenu()')
                if len(menu)<14: err.append(f'only {len(menu)} items')
                if len({m['cat'] for m in menu})<3: err.append('fewer than 3 categories')
                if sum(bool(m['temps'] or m['fixedTemp']) for m in menu)<6: err.append('fewer than 6 hot/ice items')
                if sum(bool(m['sizes']) for m in menu)<4: err.append('fewer than 4 sized items')
                for g in goals(menu,random.Random(seed),6):
                    pg.goto(f'file://{f}?seed={seed}'); seen=set(); n=0
                    while n<25:
                        st=pg.evaluate('kioskState()'); vis=pg.evaluate(VIS); small=[v['gt'] for v in vis if min(v['w'],v['h'])<59]
                        if small: err.append('small target '+small[0])
                        a=oracle(st,vis,g,menu,seen)
                        if a=='DONE': break
                        if a is None: err.append(f"stuck on {st['screen']} modal={st['modal']} for seed {seed}"); n=99; break
                        v=next(v for v in vis if v['gt']==a); pg.mouse.click(v['x']+v['w']/2,v['y']+v['h']/2); n+=1
                    if n>14: err.append(f'{n} presses')
                    L.append(n)
                for k in ('promo','timeout','notice'):
                    pg.goto(f'file://{f}?seed={seed}'); v=[v for v in pg.evaluate(VIS) if v['gt'].startswith('start:')]
                    if v: pg.mouse.click(v[0]['x']+v[0]['w']/2,v[0]['y']+v[0]['h']/2)
                    pg.evaluate(f"triggerPopup('{k}')"); q=[v for v in pg.evaluate(VIS) if v['gt']=='close:popup']
                    if not q: err.append(f'popup {k} has no close:popup'); continue
                    pg.mouse.click(q[0]['x']+q[0]['w']/2,q[0]['y']+q[0]['h']/2)
                    if pg.evaluate('kioskState()')['modal']: err.append(f'popup {k} does not close')
                while pg.evaluate('kioskState()')['screen']=='start':
                    v=[v for v in pg.evaluate(VIS) if v['gt'].startswith('start:')][0]; pg.mouse.click(v['x']+v['w']/2,v['y']+v['h']/2)
                for k in ('swap','price','soldout'):
                    h0=pg.screenshot()
                    if pg.evaluate(f"mutate('{k}',3)") is False: err.append(f'mutate {k} returned false on the menu')
                    elif pg.screenshot()==h0: err.append(f'mutate {k} shows no change')
                pg.evaluate('tickAd(1)'); pg.evaluate('window.hasAd')
            err=sorted(set(err)); bad+=bool(err); print(f.split('/')[-1],'PASS' if not err else 'FAIL','presses',sorted(L)[len(L)//2],'max',max(L),err[:6]); pg.close()
        b.close()
    sys.exit(bad>0)
if __name__=='__main__': main()
