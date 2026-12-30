"""Every counterexample from the independent pre-score audit (council/round3/astra_audit.md), kept as a permanent check. Run: python3 src/checks.py"""
import numpy as np,cv2,sys,types
from guard import Guard,W,H; from brain import Brain,Goal,card_score; from parse import El,role_of,price_of
from world import order_ok,judge; import device as DV
R=[]
def ck(n,c): R.append(bool(c)); print('ok  ' if c else 'FAIL',n)
# --- guard: one price digit, with part of the line hidden somewhere else
def pic(t): im=np.full((H,W,3),235,np.uint8); cv2.putText(im,t,(101,117),cv2.FONT_HERSHEY_SIMPLEX,.49,(0,0,0),1,cv2.LINE_AA); return im
a,b=pic('4,800'),pic('4,900'); box=[200,200,320,240]; saf=[200,200,360,380]
def G0(im,known=None): g=Guard(); g.accept(im,known=np.ones((H,W),bool) if known is None else known); g.set_lines([box]); return g
Z=np.zeros((H,W),np.uint8)
ck('digit change, nothing hidden, is seen',G0(a).check(b,Z,saf)['changed']); ck('same picture is quiet',not G0(a).check(a,Z,saf)['changed'])
m=Z.copy(); m[96:124,141:155]=255; g=G0(a); ck('digit change is seen although another part of the line is hidden',any(g.check(b,m,saf)['changed'] for _ in range(6)))
c1=pic('4,800'); c1[100:145,150:210]=(0,0,255); c2=pic('4,800'); c2[100:145,150:210]=(0,130,0); ck('colour-only change is seen',G0(c1).check(c2,Z,saf)['changed'])
k=np.ones((H,W),bool); k[60:200,60:260]=False; g=G0(a,k); g.absorb(a,Z); g.absorb(a,Z); n=pic('4,800'); cv2.rectangle(n,(70,70),(250,190),(40,40,40),-1); ck('area hidden while reading is learned later and then guarded',g.check(n,Z,saf)['changed'])
# --- the hand's shadow, and fragments too thin to compare (30 Dec)
def dk(t,sh=False):
    im=np.full((H,W,3),40,np.uint8); cv2.putText(im,t,(101,117),cv2.FONT_HERSHEY_SIMPLEX,.49,(120,120,120),1,cv2.LINE_AA)
    if sh: im=np.clip(im.astype(float)-np.clip((np.arange(W)-110)/20,0,1)[None,:,None]*9,0,255).astype(np.uint8)
    return im
g=G0(dk('4,800')); ck('a smooth shadow on a dark screen is not a change',not any(g.check(dk('4,800',True),Z,saf)['changed'] for _ in range(6)))
g=G0(dk('4,800')); ck('a digit change under the same shadow is a change',any(g.check(dk('4,900',True),Z,saf)['changed'] for _ in range(6)))
m2=Z.copy(); m2[90:130,90:200]=255; m2[90:130,118:122]=0; g=G0(a); g.check(a,m2,saf); ck('a visible sliver of text does not count as seen',not g.cols[0].any())
# --- brain
def el(t,x,y,w=200,h=90,kind='btn',price=None,lines=None,**kw): r,s=role_of(t); return El(text=t,lines=lines or [t],box=[x+20,y+20,x+w-20,y+h-20],safe=[x,y,x+w,y+h],region=[x,y,x+w,y+h],role=r,rs=s,price=price,kind=kind,conf=.99,hidden=False,**kw)
def P(els,modal=False): return dict(els=els,modal=modal,lines=[dict(text=t,box=[e.box[0],e.box[1]+34*i,e.box[2],e.box[1]+34*i+28]) for e in els for i,t in enumerate(e.lines)])
ck('split card 디카페인 | 아메리카노 is not 아메리카노',card_score('아메리카노',['디카페인','아메리카노','3,000원'])<.8); ck('plain card is',card_score('아메리카노',['BEST','아메리카노','3,000원'])>=.8); ck('헤이즐넛 아메리카노 is not 아메리카노',card_score('아메리카노',['헤이즐넛 아메리카노','3,000원'])<.8)
B=Brain(Goal('아메리카노','ICE','L','라지')); B.expect_opts=True; O=P([el('HOT',100,300),el('ICE',400,300),el('담기',300,900,400,120)],True); x=B.plan(O); B.undo(); y=B.plan(O); ck('a cancelled ICE press is planned again',x.why=='temp' and y.why=='temp' and y.el.text=='ICE')
def basket(*ls): return P([el(t,60,300+60*i,600,60) for i,t in enumerate(ls)])
def V(*ls): B=Brain(Goal('아메리카노','ICE','L','라지')); B.phase='checkout'; B.price=4900; return B.verify(basket(*ls))
ck('correct basket verifies',V('아메리카노 1개','아이스 라지 4,900원','합계 4,900원')=='ok'); ck('two cups are not accepted',V('아메리카노 2개','아이스 라지 4,900원','합계 9,800원')!='ok'); ck('another drink is not accepted',V('헤이즐넛 아메리카노','아이스 라지 4,900원','합계 4,900원')!='ok'); ck('hot instead of ice is not accepted',V('아메리카노 1개','따뜻한 라지 4,900원','합계 4,900원')!='ok'); ck('wrong total is not accepted',V('아메리카노 1개','아이스 라지 4,900원','합계 12,345원')!='ok')
B=Brain(Goal('아메리카노','ICE','L','라지')); B.phase='checkout'; B.price=4900; B.verified=True; z=B.plan(basket('아메리카노 1개','따뜻한 라지 4,900원','신용카드','카카오페이')); ck('a wrong temperature cancels an earlier approval',z.kind!='finish')
# --- size and temperature are never skipped in silence (found on a practice kiosk, 30 Dec)
def bare(e): e.region=None; e.safe=e.box; e.kind='text'; return e
def OP(g,*els): B=Brain(g); B.expect_opts=True; B.done_opts={'temp'} if g.temp is None else set(); return B.plan(P(list(els)))
x=OP(Goal('핫초코',None,'L'),bare(el('Regular 추가금 없음',100,400)),el('Large +700원',400,400),el('주문 담기',300,900,400,120)); ck('one size as a button and one as bare text: the customer is asked',x.kind=='ask' and len(x.options)==2)
x=OP(Goal('핫초코',None,'L'),el('컵 크기',100,400),el('주문 담기',300,900,400,120)); ck('no readable size: the default cup is not added',x.kind=='lost')
x=OP(Goal('핫초코','HOT',None),el('ICED',100,400),el('주문 담기',300,900,400,120)); ck('only the other temperature is readable: nothing is added',x.kind=='lost')
x=OP(Goal('감자튀김',None,None),el('담기',300,900,400,120)); ck('an item without choices is still added',x.kind=='press' and x.why=='add')
def VP(price,*ls): B=Brain(Goal('아메리카노','ICE','L','라지')); B.phase='checkout'; B.price=price; B.add=500; return B.verify(basket(*ls))
ck('an unread price does not turn a right order into a wrong one',VP(None,'아메리카노 1개','아이스 라지 4,900원','합계 4,900원')=='ok'); ck('a known price still catches a wrong total',VP(4400,'아메리카노 1개','아이스 라지 4,900원','합계 9,800원')=='금액이 다릅니다')
B=Brain(Goal('핫초코','HOT','L')); B.expect_opts=True; B.plan(P([el('핫초코',100,200,price=6900,lines=['핫초코','6,900원'],extra=None),el('HOT',100,300),el('ICED',400,300),el('담기',300,900,400,120)])); ck('the price is learned from the options window',B.price==6900)
# --- false "correct" and dead ends found by an independent review (30 Dec): ordinary cafe and fast-food screens the practice kiosks do not have
def CO(g=None,**k):
    B=Brain(g or Goal('불고기버거',None,None)); B.phase='checkout'; B.price=6500; B.togo_done=True
    for a,v in k.items(): setattr(B,a,v)
    return B
def item(t,p,x,y): return el(t,x,y,300,300,kind='item',price=p,lines=[t,f'{p:,}원'],extra=None)
CARD=[el('신용카드',60,1200,300,200),el('카카오페이',500,1200,300,200)]
def bk(*ls,y=300): return [el(t,60,y+60*i,600,60) for i,t in enumerate(ls)]
B=Brain(Goal('초코쿠키',None,None)); B.expect_opts=True; B.price=3000; B.last=('item','초코쿠키'); B.togo_done=True; x=B.plan(P([item(n,p,60+340*i,300) for i,(n,p) in enumerate((('초코쿠키',3000),('치즈케이크',6000),('스콘',3500)))]+bk('초코쿠키 1개 3,000원','합계 3,000원',y=1300)+[el('결제하기',700,1700,300,120)])); ck('one-tap add: the item is not pressed a second time',x.why!='item' and B.phase=='checkout')
x=CO().plan(P(bk('불고기버거 1개 6,500원','총 결제금액 13,000원')+CARD)); ck('a total that does not fit is never called correct',x.kind!='finish')
O6=[el('불고기버거',60,900,600,60),el('취소',60,1700,300,120),el('이대로 담기',400,1700,500,120)]
B=CO(phase='checkout'); B.addtxt='이대로담기'; B.last=('decline','아니요'); x=B.plan(P(O6,[0,864,1080,1920])); ck('an advert took the Add press: Add is pressed again',x.why=='add')
B=CO(phase='checkout'); B.addtxt='이대로담기'; B.last=('decline','취소'); x=B.plan(P([item(n,p,60+340*i,300) for i,(n,p) in enumerate((('불고기버거',6500),('치즈버거',6000),('새우버거',5500)))]+bk('총 0개 0원',y=1500)+[el('결제하기',700,1700,300,120)])); ck('an empty basket is never paid for: the item is chosen again',x.why=='item')
B=CO(verified=True); x=B.plan(P(CARD)); ck('no readable total: not called correct',x.kind=='unverified')
B=CO(); x=B.plan(P(bk('불고기버거 1개 6,500원','총 결제금액 6,500원')+CARD)); ck('basket and total fit: called correct',x.kind=='finish')
B=CO(togo_done=False); B.seen_togo=True; x=B.plan(P(bk('불고기버거 1개 6,500원','총 결제금액 6,500원')+CARD)); ck('eat-in or take-away was offered but not chosen: not called correct',x.kind=='unverified')
B=CO(togo_done=False); q=P(bk('불고기버거 1개 6,500원','총 결제금액 6,500원')+CARD); q['lines'].append(dict(q['lines'][0],text='포장 여부를 확인해 주세요')); x=B.plan(q); ck('the kiosk only mentions take-away and nothing was chosen: not called correct',x.kind=='unverified')
B=CO(togo_done=False); x=B.plan(P(bk('불고기버거 1개 6,500원','총 결제금액 6,500원')+CARD)); from device import closing; ck('kiosk never asked eat-in or take-away: finished, and the customer is told so',x.kind=='finish' and x.noask and '묻지 않았어요' in closing(x,B))
B=CO(togo_done=False); x=B.plan(P([el('매장',60,800),el('포장',400,800)]+bk('불고기버거 1개 6,500원','총 결제금액 6,500원')+CARD)); ck('eat-in or take-away asked on the card page is answered',x.why=='togo' and x.el.text=='포장')
B=Brain(Goal('불고기버거',None,None)); B.expect_opts=True; B.togo_done=True; x=B.plan(P([el('불고기버거',60,300,600,60),el('세트로 변경',60,700,300,120),el('아니요',500,700,300,120)],True)); ck('a set offer that names our item is declined',x.why=='decline' and x.el.text=='아니요')
B=Brain(Goal('불고기버거',None,None)); B.expect_opts=True; B.togo_done=True; x=B.plan(P([el('불고기버거',60,300,600,60),el('단품',60,500),el('세트 +2,400원',400,500,kind='opt',price=2400,extra=2400),el('담기',60,900,300,120)],True)); ck('single item is chosen before adding when a set is offered',x.why=='single')
B=CO(verified=True); x=B.plan(P(bk('총 결제금액 6,500원')+CARD+[el('취소',60,1700,300,120)])); ck('a cancel button on the card page does not block the finish and is not pressed',x.kind=='finish')
B=CO(); x=B.plan(P(bk('불고기버거 1개 6,500원','합계 6,500원')+[el('취소',60,1700,300,120),el('주문하기',500,1700,300,120)])); ck('주문하기 after the basket means pay',x.why=='pay')
B=CO(); x=[B.plan(P([el('결제하기',500,1700,300,120)])) if i%2==0 else B.plan(P([el('확인',500,900,300,120),el('안내문입니다',100,500,600,60)],True)) for i in range(14)]; ck('the same two screens in a circle end with a call for help',x[-1].kind=='lost')
ck('two cups shown as a bare number are not accepted',V('아메리카노','아이스 라지 4,900원','2','합계 9,800원')!='ok'); ck('a decaf note under the name is not accepted',V('아메리카노 1개','아이스 라지 디카페인 4,900원','합계 4,900원')!='ok')
def EX(kind,price,extra,base=6800): B=Brain(Goal('아메리카노','HOT','L')); B.price=base; return B._extra(el('라지',60,500,kind=kind,price=price,extra=extra))
ck('size surcharge with a plus sign',EX('opt',1000,1000)==1000); ck('size surcharge when the reader lost the plus sign',EX('item',1000,None)==1000); ck('full price printed on a size',EX('item',7800,None)==1000 and EX('item',6300,None)==-500); ck('no surcharge printed',EX('btn',None,None)==0)
def FAR(y):      # '라지 ........ +500원': the extra stands far away
    B=Brain(Goal('아메리카노','HOT','L')); B.expect_opts=True; B.price=1900; B.add=0; B.done_opts={'temp','size'}; B.g.size_label='라지'; B.togo_done=True
    x=B.plan(P([el('레귤러',130,900),el('라지',130,1010),el('+500원',850,y,kind='opt',price=500,extra=500),el('2,400원 담기',560,1700,300,120,price=2400)])); return x.why,B.add
ck('an extra far away on the chosen row is counted when the Add button went up by it',FAR(1010)==('add',500)); ck('an extra on another row is not counted',FAR(900)==('add',0))
TB=[el(t,0,200+90*i) for i,t in enumerate(('한줄','한그릇','곁들임','입가심'))]; q=TB[3]; q.region=[0,470,200,1200]; q.safe=[8,478,192,1192]; Brain(Goal('매실차'))._tab(q,TB); ck('a last tab that looks too tall is aimed at its name, not at the empty space',q.safe[1]<=(q.box[1]+q.box[3])/2<=q.safe[3] and q.safe[3]<600)
# --- scoring
it=dict(base='아메리카노',temp='ICE',size='L',qty=1,price=4900,id='i1'); gl=dict(id='i1',base='아메리카노',temp='ICE',size='L',togo='togo')
ck('scorer: wrong total fails',not order_ok(dict(cart=[it],total=12345),gl,4900)); ck('scorer: two cups fail',not order_ok(dict(cart=[dict(it,qty=2)],total=9800),gl,4900)); ck('scorer: adding a wrong cup is wrong',judge('add:cart',dict(cart=[],screen='menu'),dict(cart=[dict(it,temp='HOT')],total=4900,screen='menu'),gl)=='wrong')
st0=dict(cart=[],screen='options'); ck('scorer: No to an extra is not a wrong press',judge('opt:other=nowrap',st0,st0,gl,'아니요')=='neutral'); ck('scorer: an extra shot is a wrong press',judge('opt:other=shot',st0,st0,gl,'샷 추가 +500원')=='wrong')
# --- device gate, with a stubbed tracker and camera
def dev(im):
    D=DV.Device.__new__(DV.Device); D.V=types.SimpleNamespace(small=lambda x:x); D.T=lambda x:dict(tip=np.array([290.,275.]),dir=np.array([0,0,-1.]),ok=D.tok); D.tok=True; D.zone=lambda r:D.zm; D.zm=Z; D.G=G0(im); D.B=Brain(Goal('아메리카노')); D.B.old={k:getattr(D.B,k) for k in D.B.KEEP}; D.mode='full'; D.state='guide'; D.ver=1; D.el=types.SimpleNamespace(safe=saf,box=box); D.armed=True; D.hist=[(.3,np.array([290.,275.]),True),(.4,np.array([290.,275.]),True)]; D.permit=None; D.stops=[]; D.adlog=[]; D.out=[]; D.t0=0; D.still=0; D.crit=[[0,np.full(D.G.lines[0][2]-D.G.lines[0][0],.4)]]; D.r=None; D.act=types.SimpleNamespace(why='item'); return D
D=dev(a); ck('gate allows a normal squeeze',D.gate(.48,a,True)[0]); ck('relay closes with that permission',D.close(.54,True))
D=dev(a); ck('gate refuses a changed price',not D.gate(.48,b,True)[0]); D=dev(a); D.zm=m; ck('gate refuses a changed price beside a hidden part',not D.gate(.48,b,True)[0])
D=dev(a); D.tok=False; ck('gate refuses an unsure pen position',not D.gate(.48,a,True)[0]); D=dev(a); D.armed=False; ck('gate refuses when not armed',not D.gate(.48,a,True)[0]); D=dev(a); D.hist=[]; ck('gate refuses without recent steady positions',not D.gate(.48,a,True)[0]); D=dev(a); ck('gate refuses when the pen is lifted',not D.gate(.48,a,False)[0])
D=dev(a); D.gate(.48,a,True); ck('relay stays open if the pen lifts after the gate',not D.close(.54,False)); D=dev(a); D.gate(.48,a,True); D.revoke(.5,'area'); ck('a later frame can still withdraw the permission',not D.close(.54,True))
D=dev(a); D.crit[0][1][:]=-9.; full=Z.copy(); full[90:130,90:170]=255; D.zm=full; D.G.absorb=lambda *q:None; ck('gate refuses when the target words were hidden too long',not D.gate(.48,a,True)[0])
w,q=DV.quant(np.array([3.9,-3.9])); w2,q2=DV.quant(np.array([-3.9,3.9])); ck('speech and movement use the same rounded direction',w!=w2 and (q==-q2).all())
# --- adverts: learned from two changes in one place, never from a menu item or a popup
def AD(seq):
    """seq: (words in the changing area, its price or None, popup or None, reading of one item name). Every step is one change and one new reading. Returns what is treated as advert at the end."""
    D=DV.Device.__new__(DV.Device); D.G=Guard(); D.adsig=[]; D.adbox=[]; D.admem=[]; D.adev=[]; D.adlog=[]; D.adseen=-9.; D.oldL=D.oldmd=D.oldm=None; D.readmask=np.zeros((H,W),np.uint8)
    for t,(w,pr,md,nm) in enumerate(seq):
        E=[El(text=q,lines=[q],box=[60+350*(i%3),700+300*(i//3),260+350*(i%3),740+300*(i//3)],price=4000+i*100,kind='item') for i,q in enumerate([nm,'카페라떼','바닐라라떼','카푸치노','레몬에이드','녹차'])]; A=El(text=w,lines=[w],box=[60,330,700,380],price=pr,kind='item' if pr else 'text',region=[30,300,1050,420])
        if t: D.adlog.append((float(t),[40,160,240,190],'area'))
        D._ads(dict(els=E+[A],modal=md,lines=[dict(text=e.text,box=e.box) for e in E+[A]]))
    return D.G.ads
n1,n2='돌체라떼','돌체 라떼'
x=AD([('여름 신메뉴 출시',None,None,n1),('앱으로 주문하면 오백원 할인',None,None,n2),('단체 주문은 직원에게',None,None,n1)]); ck('advert: learned after two changes, small reading differences allowed',len(x)==1 and x[0][1]>130 and x[0][3]<230)
ck('advert: one change is not enough',not AD([('여름 신메뉴 출시',None,None,n1),('앱으로 주문하면 오백원 할인',None,None,n2)]))
ck('advert: words with a price, replaced each time',len(AD([('여름 신메뉴 출시',None,None,n1),('와플 세트 7,000원',7000,None,n2),('텀블러 할인 300원',300,None,n1)]))==1)
ck('advert: a price that changes twice is not an advert',not AD([('카페모카 4,500원',4500,None,n1),('카페모카 4,600원',4600,None,n2),('카페모카 4,900원',4900,None,n1)]))
ck('advert: two popups in one place are not an advert',not AD([('카페모카 4,500원',4500,None,n1),('시간이 더 필요하신가요',None,[30,300,1050,420],n2),('행사 안내입니다',None,[30,300,1050,420],n1)]))
from parse import role_of as _ro,phrase_role as _pr,COUNTL as _cl,norm as _nm
from brain import card_score as _cs
_r=lambda t:_ro(t)[0] if _ro(t)[1]>=.8 else _pr(t,True)[0]
ck('words: 구매 진행 is not 매진',_r('구매 진행')=='pay' and _r('구매 진행하기 >')!='sold' and _r('매진')=='sold' and _r('오늘 매진되었습니다')=='sold')
ck('words: a pastry is not a way to pay',_r('페이스트리') is None and _r('삼성페이')=='easy')
ck('words: a count of items is not a button',bool(_cl.fullmatch(_nm('담은 수량 1개'))) and not _cl.fullmatch(_nm('담은 메뉴 보기 1개')))
ck('card: marks on one line with the word 사이즈',_cs('소금 우유 젤라또',['소금 우유 젤라또','ICE 사이즈','4,900원'])>=.9 and _cs('아메리카노',['디카페인','아메리카노','HOT/ICE 사이즈'])<.8)
from device import _trim as _tr
ck('advert: stops at the tab below it',_tr([0,57,540,164],[[21,145,136,205],[150,145,260,205]])==[0,57,540,147])
ck('advert: a button inside it or a card far across it changes nothing',_tr([0,57,540,164],[[400,80,500,120],[0,100,540,400]])==[0,57,540,164])
from brain import Brain as _B; _cn=lambda b,t,l=None,z=None: _B(types.SimpleNamespace(base=b,temp=None,size=z,size_label=l,togo='here'))._cart_name(t)
ck('basket: name and then only words of the choice',_cn('통감자구이','통감자구이 컵(M) x 1','컵(M)','M')>=.84 and _cn('김밥','김밥 세트 컵(M)','컵(M)','M')<.84 and _cn('아메리카노','디카페인 아메리카노 (ICE)')<.84)
print(sum(R),'/',len(R)); sys.exit(0 if all(R) else 1)
