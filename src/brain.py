"""Decides the next step from what was read, never from a stored layout. Every decision is one of: press, verified, finish, mismatch, ask, lost."""
import re, numpy as np
from rapidfuzz import fuzz
from parse import phrase_role, norm, role_of, SIZE, PRICE, LEX, TAGS, NOTE, halves
HOTW=['따뜻한','따뜻하게','뜨거운','뜨겁게','따끈','뜨끈','온차','핫','hot','따듯한','따듯하게']; ICEW=['아이스','차가운','차갑게','시원한','시원하게','차게','냉차','iced','ice','콜드']
CH=[chr(c) for c in range(0x1100,0x1113)]
def jamo(t):
    o=[]
    for c in t:
        k=ord(c)-0xAC00
        if 0<=k<11172: o+=[chr(0x1100+k//588),chr(0x1161+(k%588)//28)]+([chr(0x11A7+k%28)] if k%28 else [])
        else: o.append(c)
    return ''.join(o)
def catn(t):      # a tab may show how many things it holds: '한 그릇 8가지'. The small print is not always read, so it is left out
    n=norm(t); return re.sub(r'\(?\d{1,2}(가지|종류|종|개|items?)?\)?$','',n) or n
_NOTEMP=re.compile('(?<=sl)ice|(?<=ju)ice|(?<=pr)ice|(?<=sp)ice|(?<=off)ice|(?<=v)ice|(?<=cho)ice|(?<=not)ice|(?<=s)hot|(?<=p)hot|hot(?=dog|el|teok)|(?<![a-z])rice|(?<![a-z])nice')      # SLICE, JUICE, SHOT: the letters of ice or hot inside another word
def temp_words(t):
    n=re.sub('핫(초코|도그|케이크|케익|바(?!닐|나|클|질)|윙|소스|치킨|크리스피)|아이스(박스|크림|티)','',_NOTEMP.sub('',norm(t))); h=any(w in n for w in HOTW) or n=='h'; i=any(w in n for w in ICEW if w!='콜드') or n=='i'
    return ({'HOT'} if h else set())|({'ICE'} if i else set()) or temp_phrase(t)
def strip_temp(n):
    if '아이스티' in n or '아이스크림' in n: k='아이스티' if '아이스티' in n else '아이스크림'; a,b=n.split(k,1); return strip_temp(a)+k+strip_temp(b)
    if re.match('핫(초코|도그|케이크|케익|바(?!닐|나|클|질)|윙)',n): return n
    n=_NOTEMP.sub(lambda m:m[0].replace('ice','\1').replace('hot','\2'),n)
    for w in ('따뜻한','뜨거운','따듯한','따끈한','뜨끈한','차가운','시원한','아이스','iced','ice','hot','핫'): n=n.replace(w,'') if n!=w else n
    return n.replace('\1','ice').replace('\2','hot')
_TT='(게|게요|거|것|걸로|거로|거요|거로요|거주세요|걸로주세요|걸로할게요|걸로할래요|걸로요|음료|음료로|잔|컵|국물|국물로|육수|육수로|우유|우유로|차)?(먹기|마시기|즐기기|즐길게요|마실게요|마실래요|먹을게요|먹을래요|할게요|할래요|준비|준비해|준비해드려요|주세요|준비해주세요|데우기|데워드려요|데워주세요|우려주세요|만들어주세요|선택|선택하기|부탁해요|좋아요|가좋아요)?'
_TO='(커피|음료|차|국물|우유|메뉴)?(는|은|를|을|온도)?(아주|살짝|몸이사르르|김이모락모락|머리가띵하게|꽁꽁|완전|더)?'
HOTP=re.compile(_TO+'(따뜻|따듯|따끈|뜨끈|뜨겁|뜨거|핫)(하|한|운|하고)?'+_TT+'|온|온온|온음료|온수|온육수|온장(으로)?(주세요)?|데워(주세요|드려요|먹기|먹을게요)|데우기|호호불어(마실래요|먹기|마시기)|(only)?hot(only|drink|drinks)?|warm|핫(으로|전용|만)?(주세요|할게요|마시기)?')
ICEP=re.compile(_TO+'(차가|차갑|시원|찬|아이스)(하|한|운|하고|움)?'+_TT+'|냉|냉음료|냉수|냉육수|냉장(으로)?(주세요)?|냉으로(주세요|할게요)?|찬물|(살)?얼음(을|이|컵에)?(넣어서|넣어주세요|넣기|넣을게요|동동|있는(걸로|거)|과함께|가득|띄워서|담아서|육수로|육수)|(only)?(ice|iced|cold)(only|drink|drinks)?|아이스(로|전용|만)?(주세요|할게요|마시기|마실게요)?')
def temp_phrase(t):
    """A whole button that says nothing but hot or cold, in any of the usual ways. Product names such as 냉면 or 온면 never match, because the whole text must fit."""
    n=re.sub(r'[^0-9a-z가-힣]','',norm(re.sub(r'[一-龥]','',PRICE.sub('',t)))); h,i=HOTP.fullmatch(n),ICEP.fullmatch(n); return {'HOT'} if h and not i else ({'ICE'} if i and not h else set())
def only_temp(t):
    if temp_phrase(t): return True
    return _only_temp(t)
def _only_temp(t):
    """'HOT 따뜻하게' is a temperature button; '믹스커피 (ICE)' is a product sold cold."""
    r=re.sub('따뜻하게|따뜻한|따뜻|뜨겁게|뜨거운|차갑게|차가운|시원하게|시원한|아이스|핫|hot|iced?|cold|warm','',norm(re.sub(r'[()\[\]]','',t))); return len(re.sub('음료|얼음|가득|듬뿍|동동|넣어서|넣어드려요|넣어|넣은|담아서|담아|띄워서|띄운|데워서|데운|따끈하게|따끈한|따끈|뜨끈하게|뜨끈한|차게|머그|한잔|잔|컵|으로|로|에|선택|기본|제공|온도|포함|마실게요|마실래요|할게요|드릴게요|주세요|만|추가|변경','',r))<=1
HEAD={'메뉴선택','상품선택','메뉴고르기','메뉴판','메뉴분류','카테고리','메뉴','메뉴명','품명','상품명','상품','수량','금액','가격','단가','번호','합계','비고','삭제','옵션','no','qty','price','item','amount','menu'}
def slip(x,y):
    """Two syllables with the same first letter and vowel, both with a bottom letter, which was read differently."""
    i,j=ord(x)-0xAC00,ord(y)-0xAC00; return 0<=i<11172 and 0<=j<11172 and i//28==j//28 and i%28>0 and j%28>0
def name_score(goal,line):
    """1.0 exact. Otherwise a cautious look at letter parts, so that one OCR slip passes but 디카페인 아메리카노 never matches 아메리카노."""
    g=norm(goal); l=norm(PRICE.sub('',line)); 
    if not l: return 0.
    if l==g: return 1.
    a,b=strip_temp(l),strip_temp(g)
    if a==b and a: return 1.
    for w in ('best','new','추천','인기','시그니처','신메뉴','hit','대표'): a=a.replace(w,'') if a.startswith(w) or a.endswith(w) else a
    if a==b: return .99
    if abs(len(a)-len(b))>1 or len(b)<3: return 0.
    r=fuzz.ratio(jamo(a),jamo(b))/100
    same=sum(x==y for x,y in zip(a,b)) if len(a)==len(b) else 0
    if len(a)==len(b) and len(b)-same<=max(1,len(b)//5) and r>=.84: return r*.97
    if len(a)==len(b)>=5 and 0<len(b)-same<=2 and all(x==y or slip(x,y) for x,y in zip(a,b)): return .82      # 돌솔비빙밥 for 돌솥비빔밥: only the bottom letters of one or two syllables were misread
    return r*.95 if r>=.93 else 0.
DIFF=re.compile('디카페인|decaf|세트|set|콤보|combo|더블|double|트리플|제로|zero|무가당|라이트|리필|반마리|하프|half|미니|mini|점보|대용량|가족|패밀리|커플|박스|묶음|순살|매운|이상|이하|추가|전용|제외')
ONLY=re.compile('(포장|테이크아웃|takeout|takeaway|togo)(전문|만가능|만됩니다|만돼요|판매만|only)|onlytogo|takeoutonly')
CAPT=re.compile('(누르면|터치하면|한번에)?(바로|즉시)(담기|담김|담아요|담겨요|담깁니다|추가)|담기[+＋]?|(옵[션선]|사이즈|온도)([선션]택|변경)?(가능|있음|필수)?|옵[션선][선션]택(하기)?|(기본|판매|정상|할인|메뉴|단품)?(가|가격|금액|판매가|정가)?(부터|부터~|from|~)?')      # the word beside a price: 기본가, 가격
def capt(l):
    """A caption beside a name or price, also with the temperature marks printed on the same line: 'ICE 사이즈', 'HOT/ICE 옵션 선택'."""
    n=norm(PRICE.sub('',l)); m=re.sub('^(hot|iced?|핫|아이스|[/·•|&,]|또는)+','',n)
    return CAPT.fullmatch(n) or m!=n and len(m)>=2 and CAPT.fullmatch(m)
def fine_print(goal,lines,lh):
    """A name in large letters with a line of clearly smaller print below it ('카페라떼 / 신선한 우유'). The small line is a description, unless it holds a word that makes it another product."""
    if not lh or len(lh)!=len(lines): return 0.
    K=[i for i,l in enumerate(lines) if norm(PRICE.sub('',l)) and not capt(l)]; best=0.
    free=lambda i:norm(lines[i]) in BADGE or re.fullmatch('(hot|ice|핫|아이스|따뜻한|차가운)?(전용|only|가능|인기|추천|best|new)',norm(lines[i]))      # a mark such as 'ICE 전용' may be as large as the name
    for a in range(len(K)):
        for b in (a+1,a+2):
            if b>len(K): continue
            N=K[a:b]; R=K[:a]+K[b:]; v=name_score(goal,''.join(lines[i] for i in N))
            if v>=.93 and R and all(free(i) or lh[i]<=.93*min(lh[k] for k in N) or v==1. and len(norm(goal))>=8 and i>N[-1] and lh[i]<=1.1*min(lh[k] for k in N) for i in R) and not any(w not in norm(goal) for i in R for w in DIFF.findall(re.sub('(hot|ice|핫|아이스)전용','',norm(lines[i])))): best=max(best,v-.03)
    return best
BADGE=('best','new','hot','ice','iced','추천','인기','시그니처','신메뉴','hit','대표','품절','핫','아이스','hotice','iceonly','hotonly','매진','soldout','인기메뉴','추천메뉴','베스트')
def card_score(goal,lines):
    """A card is judged as a whole: 디카페인 on its own line still makes 아메리카노 a different drink."""
    L=[l for l in lines if norm(PRICE.sub('',l)) and not capt(l)]; L=[l for l in L if not(sum(PRICE.search(q) is not None for q in lines)>=2 and norm(PRICE.sub('',l)) in('s','m','l','r','v','xl'))] or L      # M 4,600 / L 5,200: the sizes on the card, not part of the name
    L=[l for l in L if len(L)<2 or not re.fullmatch('[가-힣ㄱ-ㅣ]',l.strip()) or size_like(l)] or L      # one stray letter on its own line is a small picture
    if not L: return 0.
    f=name_score(goal,''.join(L))
    if f>=.8: return f
    best=0.
    for i,l in enumerate(L):      # a small picture beside the name read as one or two stray letters
        m=re.fullmatch(r'(.*[가-힣]{2,}\)?)\s+([가-힣ㄱ-ㅣ]|[0-9A-Za-z]{1,2}|[^\w\s]{1,2})',l.strip())
        if m and not size_like(m[2]) and not temp_words(m[2]): v=card_score(goal,L[:i]+[m[1]]+L[i+1:]); best=max(best,v-.06 if v>=.9 else 0.)
    for i in range(len(L)):
        for j in (i+1,i+2):
            if j>len(L): continue
            v=name_score(goal,''.join(L[i:j])); rest=[norm(PRICE.sub('',l)) for l in L[:i]+L[j:]]
            if v>=.8 and all(r in BADGE or temp_words(r) and only_temp(r) or re.fullmatch('(따뜻하게|따뜻한|뜨겁게|뜨거운|차갑게|차가운|시원하게|시원한|핫|아이스|hot|iced?|음료|가능|만|둘다|또는|or)+',r) or not re.search('[가-힣]',r) or len(r)>=9 or re.fullmatch(r'\d+(개|개입|조각|인분|입|잔|장|병|캔|줄|컵|팩|구|알|쪽)',r) or NOTE.fullmatch(r) or re.fullmatch('(hot|ice|핫|아이스)?(전용|only|가능|인기|추천|best|new)+',r) or re.search(r'kcal|ml|칼로리',r) for r in rest): best=max(best,v-.02)
    return best
def size_match(label,key,t):
    q=halves(opt_name(t))+['']; w=halves(label); v=max([size_match(label,key,x) for x in q if x]+[size_match(x,key,y) for x in w for y in (q[:-1] or [t])]+[0.])
    if v>=.9: return .97*v if norm(opt_name(t))!=norm(label) else 1.
    t=opt_name(t)
    n=norm(PRICE.sub('',re.sub(r'[+＋].*','',t))); l=norm(label)
    if not n: return 0.
    if n==l: return 1.
    n2=re.sub(r'\d+(ml|oz|g|온스)','',n); l2=re.sub(r'\d+(ml|oz|g|온스)','',l)
    if n2==l2 and n2: return .98
    if len(l2)>=2 and fuzz.ratio(jamo(n2),jamo(l2))>=88: return .9
    if l2 and (n2.startswith(l2) or n2.endswith(l2)) and len(n2)<=len(l2)+4: return .8
    return 0.
def opt_name(t):
    """The choice without its price note: '스몰 추가금없음' and '라지 +500원' are read as 스몰 and 라지."""
    v=re.sub(r'(?<!\d)(\d{2,4}\s*(ml|ML|mL|oz|온스|g)|\d{1,2}\s*(인치|cm))(?![가-힣A-Za-z])','',t); v=v if re.search('[가-힣A-Za-z]',re.sub(r'\([^)]*\)|기본','',PRICE.sub('',v))) else t      # 'Grande 473 ml' is called Grande
    v=re.sub(r'\(?\s*(추가\s*(금|요금|비용)?\s*없음|무료|기본\s*가(격)?)\s*\)?','',PRICE.sub('',re.sub(r'[+＋].*','',v))).strip(' ·•,/-')
    v=re.sub(r'(?<=[가-힣A-Za-z)])\s+기본$','',v); v=re.sub(r'^(스몰|미디엄|라지|레귤러|레귤라|톨|숏|그란데|벤티|점보|작은컵|중간컵|큰컵|[가-힣]{1,4}사이즈|.{1,6}\([SMLR]\))기본$',r'\1',v); return v or t      # '스몰기본': the note was read without its space
_SA='(제일|가장|아주|왕창|넉넉하게|가볍게|조금|더|딱)?'
_SN='(거|것|걸|크기|사이즈|그릇|통|컵|잔|봉지|박스|팩|접시|공기|판|용기|용량|양|병|컵사이즈|크기잔|size)?'
_ST='(으로|로)?(선택|변경|주세요|할게요|할래요|담기|먹을게요|마실게요|고르기)?'
_SQ=r'(\d(\d{0,2})?~?(\d{1,2})?(인|인분|인용|명|명용|ml|oz|온스|리터|l|g|cm|인치))?'
SIZEP=re.compile('(size)?'+_SA+'(작은|작|중간|보통|표준|큰|커다란|넉넉한|적당한|가운데|어린이|키즈|kids|꼬마|아담한|한입|반|미들|family|패밀리|소식가|대형|중형|소형|크게|작게|넉넉하게|소|중|대|특대|왕|미니|mini|big|빅|jumbo|점보|mid|middle|소량|기본|일반|레귤러|스몰|미디엄|미디움|라지|엑스라지|톨|숏|그란데|벤티|xs|s|m|l|xl|xxl)(자|짜|형|용)?'+_SN+_ST+_SQ+'|크지도작지도않게|1(리터|l)(대용량)?|(xl|big|small|medium|large)(엑스라지|큰거|작은거|스몰|미디엄|라지)?|(대|중|소)형패밀리팩|넉넉한대용량|중간것')
def size_like(t):
    n=re.sub(r'[^0-9a-z가-힣~]','',norm(re.sub(r'[一-龥]','',PRICE.sub('',re.sub(r'[+＋].*','',t)))))
    if n and SIZEP.fullmatch(n) and n not in('더','거'): return True
    if any(size_like(v) for v in halves(opt_name(t))): return True
    t=opt_name(t); w=[x for x in re.split(r'[\s·/,()]+',t) if norm(x)]
    if len(w)==2 and all(size_like(x) for x in w): return True      # 싱글 1스쿱
    q=norm(PRICE.sub('',re.sub(r'[+＋].*','',t)))
    if re.fullmatch(r'(한|두|세|네|반|하나|통|\d{1,2})(조각|스쿱|판|통|인분|줄|컵|쪽|근|마리|접시|봉지|호|인|명|분|그릇)(용|분|그릇|컵|이서|세트|사이즈)?',q): return True
    if re.fullmatch(r'(\d{2,3}(ml|oz|온스))|\d{1,2}(인치|cm|호)|[smlr]|x?l|(small|medium|large|regular|tall|grande|venti|short)[smlr]?(\d{2,3}(ml|oz))?|[smlr]?(스몰|미디엄|라지|레귤러|톨|그란데|벤티|숏|점보|빅|기본|보통|작은|중간|큰)(컵|잔|사이즈|size)?([smlr]|\d{2,3}(ml|oz))?',q): return True
    n=re.sub(r'\d+(ml|oz|g|온스)','',norm(PRICE.sub('',re.sub(r'[+＋].*','',t)))); n=n.replace('사이즈','') or n
    if len(n)>=3 and any(fuzz.ratio(jamo(n),jamo(w))>=85 for w in ('레귤러','미디엄','그란데')): return True      # 레굴러: one slipped stroke in a long size word
    return n in {norm(w) for v in SIZE.values() for w in v}|{'medium','미디엄','중','소','대','중간','스몰','일반','곱빼기','곱배기','특대','특','왕','작은것','큰것','작은잔','큰잔','보통맛양','작게','크게','중간으로','보통으로','넉넉하게','작은걸로','큰걸로','싱글컵','더블컵','패밀리컵','하프컵','싱글콘','더블콘','업','업사이즈','대용량','점보','더블','싱글','트리플','미니','패밀리','하프','풀','벤티','그란데','톨','숏','short'}
NOUN=('아메리카노','라떼','카푸치노','모카','마끼아또','마키아토','에이드','스무디','주스','쥬스','쉐이크','셰이크','프라페','케이크','쿠키','머핀','마카롱','크로플','스콘','베이글','와플','샌드위치','버거','김밥','라면','우동','국수','덮밥','돈까스','돈가스','떡볶이','콜라','사이다','녹차','홍차','초코','콜드브루','에스프레소','커피','티')
def productish(t):
    n=norm(t); return any(n.endswith(w) and len(n)>=len(w)+2 for w in NOUN)
CAT_HINT=[(('아메리카노','라떼','카푸치노','모카','마끼아또','마키아토','에스프레소','콜드브루','플랫화이트','아인슈페너','더치'),('커피','에스프레소','콜드브루','음료','coffee')),(('에이드','스무디','주스','쥬스','프라페','쉐이크','셰이크','요거트'),('에이드','스무디','ade','smoothie','주스','juice','음료','drink','프라페','블렌디드','논커피','beverage')),(('차','티','캐모마일','얼그레이','페퍼민트','허니'),('티','차','tea','음료','beverage')),(('아이스크림','토네이도','소프트콘','파르페','빙수','젤라또','선데','셔벗','소르베'),('아이스크림','빙수','디저트','dessert','icecream')),(('케이크','쉬폰','휘낭시에','마들렌','브라우니','타르트','푸딩','머핀','쿠키','빵','마카롱','티라미수','크로플','스콘','베이글','와플'),('디저트','베이커리','dessert','bakery','빵','케이크','간식')),(('버거',),('버거','burger','단품','세트')),(('김밥',),('김밥',)),(('떡볶이','순대','튀김','어묵','오뎅','만두'),('분식','튀김','사이드')),(('도시락',),('도시락',)),(('덮밥','비빔밥','볶음밥'),('덮밥','비빔밥','식사','밥')),(('생수','탄산수','스파클링'),('생수','탄산','기타','음료')),(('라면','우동','국수','쫄면','냉면'),('면','라면','분식','국수')),(('콜라','사이다','환타'),('음료','사이드')),(('감자','치킨','너겟','치즈스틱'),('사이드','side','스낵')),(('초코라떼','녹차라떼','고구마라떼','말차','초콜릿','초코','코코아','밀크티','우유','식혜','미숫가루'),('논커피','라떼','noncoffee','음료'))]
CATW={norm(c) for _,cs in CAT_HINT for c in cs}|{'디카페인','샐러드','샌드위치','토스트','피자','치킨','라떼','스무디','식사','식사류','면류','사이드메뉴','세트메뉴','음료수','핫도그','도넛','떡','떡볶이','돈까스','파스타','주류','신메뉴','추천'}      # words that name a kind of food or drink
TOT=r'합계|총|결제금액|결제할금액|결제하실|주문금액|total|subtotal|내실|낼돈|낼금액|^모두$|모두\d|합쳐|합해|다해서|다하면|전부\d|^전부$|지불|주문\d+[건개]'
CANCEL={'취소','닫기','x','×','✕','close'}
class Goal:
    def __init__(s,base,temp=None,size=None,size_label=None,togo='togo'): s.base,s.temp,s.size,s.size_label,s.togo=base,temp,size,size_label,togo
class Act:
    def __init__(s,kind,el=None,why='',say='',**k): s.kind,s.el,s.why,s.say=kind,el,why,say; s.__dict__.update(k)
    def __repr__(s): return f'<{s.kind} {s.why} {s.el.text if s.el is not None else ""}>'
class Brain:
    def __init__(s,goal): s.g=goal; s.phase='find'; s.alias=None; s.cats=set(); s.done_opts=set(); s.price=None; s.add=0; s.verified=False; s.want=None; s.expect_opts=False; s.n=0; s.last=None; s.repeat=0; s.pages=0; s.fail={}; s.notes=[]; s.cleaned=0; s.togo_done=False; s.dead={}; s.tot_ok=None; s.line_price=[]; s.cnt={}; s.nitems=0; s.names=set(); s.tabs=set(); s.hid=0; s.addtxt=None; s.readd=0; s.moved=False; s.still=False; s.nexp=0; s.hold=False; s.tried=set(); s.empty=0; s.nask=0; s.mayask=False; s.offered=set(); s.rank=None; s.seen_togo=False; s.only_togo=False; s.skips=set(); s.trail=[]; s.shelf=[]; s.gone=False
    # --- helpers
    def _r(s,P,*roles,again=False):
        if 'add' in roles and not P.get('_named'):      # '아메리카노 담기' in our own window is the Add button after all
            P['_named']=True
            for e in P['els']:
                if e.role=='accept' and e.adds and (s.expect_opts or P['modal'] is not None) and max(name_score(s.g.base,e.adds),name_score(s.g.base,re.sub('(장바구니|주문)?(에|으로)?(담기|추가|추가하기|담을게요|넣기)$','',norm(PRICE.sub('',e.text)))))>=.8: e.role='add'; e.adds=''
        L=[e for r in roles for e in P['els'] if e.role==r and not e.sold and not e.hidden]
        L=[e for e in L if again or not any(k[1]==norm(e.text) and n>=2 for k,n in s.dead.items())]; v=[e for e in L if again or not any(k[1]==norm(e.text) for k in s.dead)]; L=v or L      # a button that did nothing is tried again only when there is no other
        if len(L)>1:   # a drawn button beats a bare word such as a page title
            b=[e for e in L if e.region is not None]; L=b or L
        if 'decline' in roles and not P['modal']:      # the same '필요 없음' on two rows or more tells how each row is set now; pressing it would switch the extra on
            cn={}
            for e in P['els']:
                for q in {norm(l) for l in e.lines}: cn[q]=cn.get(q,0)+1
            L=[e for e in L if e.role!='decline' or max(cn.get(norm(l),0) for l in e.lines)<2]
        if 'cart' in roles:      # a bar that only shows the basket and holds a button of its own ('장바구니 [1]   확인하기'): the bar is not the button
            hb=lambda e:e.role=='cart' and e.region is not None and any(f is not e and f.role in('next','pay','cart') and f.region is not None and (f.region[2]-f.region[0])*(f.region[3]-f.region[1])<.6*(e.region[2]-e.region[0])*(e.region[3]-e.region[1]) and (e.region[0]-6<=f.c[0]<=e.region[2]+6 or e.region[2]-e.region[0]>.6*1080 and 0<=f.region[0]-e.region[2]<30) and e.region[1]-6<=f.c[1]<=e.region[3]+6 for f in P['els'])
            L=[e for e in L if not hb(e)]
            L=[e for e in L if not(e.role=='cart' and e.region is None and e.c[1]<.25*1920 and re.fullmatch('(나의|내)?(주문|장바구니|주문내역|주문서|주문목록|주문확인|담은메뉴|선택한메뉴|장바구니확인|주문내역확인)',norm(e.text)) and any(f.region is not None and f.role!='home' for f in P['els']))]      # the title of the basket page
            pb=[f for f in P['els'] if f.region is not None and f.role!='cart' and (f.role in('pay','next') or re.search('결제|주문하기|주문완료|계산',norm(f.text))) and not PRICE.search(norm(f.text)[:3]) and len(norm(f.text))<=14]
            L=[e for e in L if not(e.role=='cart' and e.region is None and re.search(r'\d+(개|건|잔)?$',norm(PRICE.sub('',e.text))) and any(abs(f.c[1]-e.c[1])<150 for f in pb))]      # '주문서 1개' over the total, next to a real button: a count, not a button
        return L
    def _item(s,P):
        best=None; tw_all=[]; rep={}
        for e in P['els']:
            if e.kind=='item':
                for q in {norm(l) for l in e.lines}: rep[q]=rep.get(q,0)+1
        mark={q for q,n in rep.items() if n>=3 and 2<=len(q)<=12 and not DIFF.search(q) and not temp_words(q) and not PRICE.search(q) and name_score(s.g.base,q)<.8}      # the same small word on three cards or more (분식, 커피) names the shelf, not the product
        for e in P['els']:
            if e.kind=='opt': continue
            ls=e.lines; h=getattr(e,'lh',None); sc=max(card_score(s.g.base,ls),fine_print(s.g.base,ls,h))
            if sc<.8 and mark and len(ls)>1: I=[i for i,l in enumerate(ls) if norm(l) not in mark]; l2=[ls[i] for i in I]; sc=max(card_score(s.g.base,l2),fine_print(s.g.base,l2,[h[i] for i in I] if h and len(h)==len(ls) else None))-.02
            if sc<.8 and s.g.temp and not temp_words(s.g.base) and len(norm(s.g.base))<=2:      # 초코, hot, is written as 핫초코 on the card
                w={'HOT':'핫','ICE':'아이스'}[s.g.temp]+s.g.base; sc=max(card_score(w,ls),fine_print(w,ls,h))
            if sc<.8: continue
            tw=set().union(*[temp_words(l) for l in ls]); 
            if s.g.temp and tw and s.g.temp not in tw: continue
            if e.sold: s.notes.append('soldout'); s.gone=sc>=.93; continue
            if e.price is None and not (sc>=(.95 if len(ls)>=3 else .99) and e.region is not None): continue
            k=sc+(.05 if s.g.temp in tw and len(tw)==1 else 0)+(.02 if e.price is not None else 0)
            if best is None or k>best[0]: best=(k,e,sc)
        return best
    def _cats(s,P):      # s.names: words of the shop's name. '커피' in 'BIGCUP 커피' is still a tab when it stands lower than the header
        rep={}; [rep.__setitem__(norm(e.text),rep.get(norm(e.text),0)+1) for e in P['els']]; stp=[e for e in P['els'] if re.match(r'\s*(\d\s*[.)]|(step|단계)\s*\d|[①-⑨])\s*\D',e.text,re.I)]; [rep.__setitem__(norm(e.text),9) for e in stp if len(stp)>=2]      # '1.온도 2.사이즈 3.추가': the steps of a question, not tabs; the same word three times (고르기 on every card) is not a tab
        lh=lambda e:max(getattr(e,'lh',None) or [e.box[3]-e.box[1]])
        row=lambda e:e.region is not None and len(norm(e.text))==1 and e.text.strip().isalpha() and sum(f is not e and f.price is None and f.kind!='item' and abs(f.box[1]+f.box[3]-e.box[1]-e.box[3])<20 and (f.region is None or abs(f.region[1]-e.region[1])<8 and abs(f.region[3]-e.region[3])<8) and re.search('[가-힣]{2}',f.text) is not None for f in P['els'])>=2      # 티 read as E: one letter in a row of equal buttons is still a tab
        E=[e for e in P['els'] if rep[norm(e.text)]<3 and not(norm(e.text) in s.names and (e.region is None or e.region[1]<4 or e.region[2]-e.region[0]>.6*1080) and (e.c[1]<.1*1920 or norm(e.text) not in CATW)) and e.price is None and (e.role in(None,'ice','hot') or not P['modal'] and norm(e.text) in('추가','추가메뉴')) and len(norm(e.text))<=10 and (re.search('[가-힣]|[A-Za-z]{2}',e.text) or row(e)) and norm(e.text) not in HEAD and not re.fullmatch('(hot|ice|핫|아이스|온도|사이즈|옵션|선택|가능)+',norm(e.text)) and not e.sold and not re.search(r'\d{2}|kcal|칼로리|\d/\d|합계|^총|담은|\d\s*(원|개)|주문\s*(목록|내역)',e.text)]; out=[]
        E=[e for e in E if not(e.region is not None and e.region[1]<4 and e.region[2]-e.region[0]>.6*1080)]
        hb=[e for e in E if e.region is not None and e.region[1]<4 and e.region[3]<.08*1920]; E=E if len(hb)>=3 else [e for e in E if e not in hb]      # one or two words in a bar at the very top: the shop's name      # the header band with the shop's name
        wc=lambda e:((e.box[0]+e.box[2])/2,(e.box[1]+e.box[3])/2)      # middle of the words: the edges of a tab are sometimes seen wrongly
        for ax in (0,1):   # a row or a column of similar short labels
            for e in E:
                c=e.c; h=e.box[3]-e.box[1]; g=[f for f in E if min(abs(f.c[1-ax]-c[1-ax]),abs(wc(f)[1-ax]-wc(e)[1-ax]))<(.6*h if ax==0 else 60) and (.78<(f.box[3]-f.box[1])/h<1.28 or ax==0 and f.region is not None and e.region is not None and .78<lh(f)/lh(e)<1.28 and abs(f.region[1]-e.region[1])<8 and abs(f.region[3]-e.region[3])<8 or (ax==0 or abs(f.box[0]-e.box[0])<14 or abs(wc(f)[0]-wc(e)[0])<14) and .55<(f.box[3]-f.box[1])/h<1.8 and min(len(norm(f.text)),len(norm(e.text)))<=2 or ax==1 and abs(wc(f)[0]-wc(e)[0])<14 and .7<(f.box[2]-f.box[0])/(e.box[2]-e.box[0])<1.4 and any((q.box[3]-q.box[1])>1.4*(q.box[2]-q.box[0]) and 2<=len(norm(q.text))<=8 for q in (e,f)))]      # words written from top to bottom
                g=[f for f in g if ax==0 or f.region is not None or lh(f)<1.6*float(np.median([lh(q) for q in g]))]      # a title in much larger letters above a column of tabs is not one of them
                g=[f for f in g if not re.search(r'(니다|세요|해요|까요|습니까)$',norm(f.text)) and f.role not in('sold',) and not re.search('^(점원|직원|도움).{0,5}$',norm(f.text))]
                if len(g)>=3:   # keep only an evenly spaced run: real tabs are evenly spaced, stray text is not
                    g.sort(key=lambda f:f.c[ax]); d=[g[i+1].c[ax]-g[i].c[ax] for i in range(len(g)-1)]; m=float(np.median(d)); run=[[g[0]]]
                    for f,q in zip(g[1:],d): (run[-1].append(f) if q<1.7*m+10 else run.append([f]))
                    g=max(run,key=len)
                if len(g)>=3:
                    for f in g: 
                        if f not in out: out.append(f)
        if len(out)<3 and not P['modal']:      # a block of tabs, two in a row: four or more drawn buttons of exactly one size without a price, above the products
            sz=lambda e:(e.region[2]-e.region[0],e.region[3]-e.region[1]); D=[e for e in E if e.region is not None and e.role is None and e.kind!='item' and sz(e)[0]>.12*1080]; top=min([e.box[1] for e in P['els'] if e.kind=='item' and e.price is not None] or [0])
            for e in D:
                g=[f for f in D if max(abs(a-b) for a,b in zip(sz(e),sz(f)))<10 and f.region[3]<=top+12]
                if len(g)>=4 and len({round(f.c[0]/40) for f in g})>=2 and len(g)>len(out): out=g
        Z=[f for f in out if f.region is not None]      # tabs that did not fit on the first row go on in a second row of the same kind of buttons
        if Z:
            zh=float(np.median([f.region[3]-f.region[1] for f in Z])); x0=min(f.region[0] for f in Z)
            for e in [e for e in E if e not in out and e.region is not None and abs(e.region[3]-e.region[1]-zh)<8 and abs(e.region[0]-x0)<10 and any(.9*zh<e.c[1]-f.c[1]<1.7*zh for f in Z)]: out+=[f for f in E if f not in out and f.region is not None and abs(f.c[1]-e.c[1])<.2*zh and abs(f.region[3]-f.region[1]-zh)<8]
        if len(out)<4 and not P['modal']:      # two short rows of tabs in the same columns, all buttons of one size and touching each other
            Q=[e for e in E if e.region is not None and e.region[3]-e.region[1]<.07*1920]
            for e in Q:
                w,h=e.region[2]-e.region[0],e.region[3]-e.region[1]; q=[f for f in Q if abs(f.region[2]-f.region[0]-w)<12 and abs(f.region[3]-f.region[1]-h)<12 and (abs(f.c[1]-e.c[1])<.2*h or .85*h<f.c[1]-e.c[1]<1.2*h) and min(abs(abs(f.c[0]-e.c[0])-k*w) for k in range(6))<.12*w]
                if len(q)>=4 and sum(f.c[1]-e.c[1]>.5*h for f in q)>=2 and sum(abs(f.c[1]-e.c[1])<.2*h for f in q)>=2: out+=[f for f in q if f not in out]; break
        if sum(f.region is not None for f in out)>=max(3,.6*len(out)): mh=float(np.median([lh(f) for f in out if f.region is not None])); out=[f for f in out if f.region is not None or lh(f)<1.2*mh]      # a page title in larger letters beside a row of drawn tabs
        tg=[f for f in out if norm(f.text) in TAGS]
        rh=[f.region[3]-f.region[1] for f in out if f.region is not None and f not in tg]; mr=float(np.median(rh)) if rh else 0.; out=[f for f in out if f not in tg or (f.region is None)==(not rh) and (f.region is None or f.region[3]-f.region[1]>.7*mr)]; tg=[f for f in out if f in tg]
        if len(tg)>len(out)/2 or len(out)-len(tg)<2: out=[]      # a row of badges (추천, 인기) is not a row of tabs
        nm=[e for e in P['els'] if e.price is not None and e.kind=='item']; out=[f for f in out if not(f.region is None and any(0<=f.box[1]-(q.box[1] if len(q.lines)<3 else q.box[1])<3.2*(q.box[3]-q.box[1])/max(1,1 if abs(q.box[3]-q.box[1])<70 else len(q.lines)) and abs(f.box[0]-q.box[0])<14 and f.box[1]>q.box[1]+6 for q in nm))]      # small print under a name is a description, not a tab
        PO=[e for e in P['els'] if e.price is not None and len(norm(PRICE.sub('',e.text)))<=1]      # a word with a bare price under it and nothing between them is a product, not a tab
        if PO:
            def prod(f):
                h=f.box[3]-f.box[1]
                for p in PO:
                    if abs(p.box[0]-f.box[0])<.6*h and 0<p.box[1]-f.box[3]<5*h and not any(q is not f and q is not p and min(q.box[2],p.box[2])>max(q.box[0],p.box[0]) and f.box[3]-4<q.box[1]<p.box[1] for q in P['els']): return True
                return False
            out=[f for f in out if not prod(f)]
        I=[e.box for e in P['els'] if e.kind=='item' and e.price is not None]     # a drink whose price is hidden or missing is not a tab: it has a product name and stands among the priced items
        if len(I)>=3: x0,x1=min(b[0] for b in I),max(b[2] for b in I); y0,y1=min(b[1] for b in I),max(b[3] for b in I); hs=[e.region[3]-e.region[1] for e in P['els'] if e.kind=='item' and e.price is not None and e.region is not None]; mh=float(np.median(hs)) if hs else 0.; out=[f for f in out if not(productish(f.text) and x0<=f.c[0]<=x1 and y0<=f.c[1]<=y1 and (f.region is None or f.region[3]-f.region[1]>.55*mh))]
        return out
    def _hint(s,t):
        n=norm(t); v=0
        for ks,cs in CAT_HINT:
            if any(k in norm(s.g.base) for k in ks): v=max([v]+[1.-.04*i for i,c in enumerate(cs) if norm(c) in n])
        if any(len(q)>=2 and q in norm(s.g.base) for q in (norm(x) for x in re.split(r'[\s·/,&+()]+',t))): v=max(v,1.05)      # the tab's own word is part of the name: 라떼·초코 for 말차라떼
        tw=temp_words(t)
        if s.g.temp and tw: v+=.25 if s.g.temp in tw else -.6
        if any(w in n for w in ('추천','인기','best','신메뉴','new')): v=max(v,.3)
        return v
    KEEP=('phase','expect_opts','price','add','togo_done','pages','cleaned','want','repeat','last','verified','tot_ok','line_price')
    def _press(s,e,why,**k): s.n+=1; return Act('press',e,why,**k)
    def _tab(s,c,tb):
        """Press a menu tab. The last tab of a column can look as tall as the empty space below it: aim no further from its name than its neighbours reach."""
        h=[e.region[3]-e.region[1] for e in tb if e.region is not None]
        if len(h)>=3 and c.region is not None and getattr(c,'safe',None) is not None:
            m=float(np.median(h)); f=c.safe
            if c.region[3]-c.region[1]>1.5*m: y=(c.box[1]+c.box[3])/2; c.safe=[f[0],max(f[1],y-.42*m),f[2],min(f[3],y+.42*m)]
        return s._press(c,'cat')
    def plan(s,P):
        if s.moved and not s.still: s.dead={}      # the last press did change the screen: buttons that were dead before may work now
        s.moved=s.still=False; sg=frozenset(norm(e.text) for e in P['els'] if len(norm(e.text))>=2)
        if s.phase=='checkout':      # the same press on the same screen for the third time leads nowhere new
            for i,(q,k) in enumerate(s.trail[:-1]):      # a press that only led back to a page from before
                if _alike(q,sg) and not _alike(s.trail[i+1][0],q) and any(_alike(s.trail[i+1][0],o[0]) for o in s.trail[:i]): s.dead[k]=max(2,s.dead.get(k,0))
            for q,k in s.trail:
                if sum(k==k2 and _alike(q,q2) for q2,k2 in s.trail)>=2 and _alike(q,sg): s.dead[k]=max(2,s.dead.get(k,0))
        s.old={k:getattr(s,k) for k in s.KEEP}; s.old.update(done_opts=set(s.done_opts),cats=set(s.cats),fail=dict(s.fail),cnt=dict(s.cnt),tried=set(s.tried)); s.nitems=sum(e.kind=='item' for e in P['els']); a=s._plan(P)
        if a.kind=='lost' and a.why in('item not found','no way to pay'): a=s._explore(P,a)
        if a.kind=='press':
            key=(a.why,norm(a.el.text)); s.repeat=s.repeat+1 if key==s.last else 0; s.last=key
            if s.repeat>=3 or s.dead.get(key,0)>=3: return Act('lost',why='same press repeated')
            if a.why in('pay','skip offer','next','cart','decline','dismiss','main'):      # going round in circles
                s.cnt[key]=s.cnt.get(key,0)+1
                if s.cnt[key]>5: return Act('lost',why='same screens again and again')
            if a.why=='page' and s.dead.get(key,0)>=1: s.undo(); s.fail['more']=1; return s.plan(P)
            s.moved=True
            if s.phase=='checkout': s.trail.append((sg,key))
            if a.why=='skip offer': s.skips.add(norm(a.el.text))
        return a if a.kind!='lost' else s._ask(P,a)
    # --- asking the customer. Only instead of giving up, at most twice per order, at most three buttons, read out exactly as they were read.
    MAXASK,MAXOPT=2,3
    NOASK=re.compile('카드|페이|현금|바코드|qr|상품권|기프티콘|pay$|통신사|적립|처음|취소|삭제|비우|비울|직원|점원|호출|도움|언어|글자|글씨|음량|볼륨|소리|확대|고대비|저시력|낮은화면|화면높이|영수증|로그인|회원가입|번호|종료|나가|english|中文|日本|language|help|call|cancel|home|수량')
    def _ask(s,P,a):
        if not s.mayask or s.nask>=s.MAXASK or a.why=='sold out': return a
        C=s.candidates(P,a)
        if not C: return a
        s.nask+=1; T=[s.spoken(e) for e in C]; s.offered|={(s.phase,norm(t)) for t in T}; return Act('ask',why='button',options=T,els=C,lost=a.why)
    def spoken(s,e): return ' '.join(e.text.split())[:32]
    def candidates(s,P,a):
        """Buttons the customer may choose from. Never one that ends the visit, empties the basket, calls staff or chooses a way to pay; a button that goes on to payment only after the basket was read and fits the order."""
        md=P['modal']; okb=s.verified or s.verify(P) in('ok','partial'); C=[]; g=s.g
        KW=(('담',3),('추가',2),('완료',2),('선택',2),('확인',2),('다음',3),('계속',2),('진행',2),('메뉴',1),('주문',2),('시작',3)) if s.phase=='find' else (('없이',4),('안',2),('괜찮',4),('아니',4),('다음',3),('진행',3),('주문',3),('확인',2),('완료',3),('계속',2),('이동',2),('넘어',3),('장바구니',3),('바구니',3),('담은',3),('결제',3))
        for e in P['els']:
            n=norm(e.text)
            free=e.region is None and s.phase!='checkout' and s.nitems<3 and e.box[3]-e.box[1]>=34 and 2<=len(n)<=12 and not re.search(r'([?？]|까요|세요|니다)[.!]?$',e.text.strip()) and n not in s.names      # a choice without a visible border is still a choice
            if e.region is None and not free or e.sold or e.hidden or e.role in('home','clear','plus','minus','sold','card','easy') or not re.search('[가-힣A-Za-z]',PRICE.sub('',e.text)) or len(n)>26 or s.NOASK.search(n): continue
            if md and not(md[0]<=e.c[0]<=md[2] and md[1]<=e.c[1]<=md[3]): continue
            if s.last and len(n)>=6 and re.search('(을|를|메뉴|버튼|화면).{0,8}(누르세요|눌러주세요|눌러주십시오|선택하세요|선택해주세요|선택해주십시오|고르세요|골라주세요|터치하세요|터치해주세요)$',n): continue      # an instruction on a coloured band is not a button
            if any(q[1]==n for q in s.dead) or (s.phase,norm(s.spoken(e))) in s.offered or (e.role=='pay' or '결제' in n) and not okb: continue
            r=e.region or e.box
            if (r[2]-r[0])*(r[3]-r[1])>.45*1080*1920: continue
            v=max([sum(w for q,w in KW if q in n)*.12]+[name_score(g.base,PRICE.sub('',l)) for l in e.lines] if s.phase=='find' else [sum(w for q,w in KW if q in n)*.12])
            if s.phase=='find' and e.price is None: v=max(v,.8*s._hint(e.text)); v-=.3*(catn(e.text) in s.cats)
            if s.phase=='find' and s.expect_opts: v+=.5*bool(size_like(e.text) and g.size)+.5*(temp_words(e.text)=={g.temp})-.5*bool(temp_words(e.text) and temp_words(e.text)!={g.temp})
            if not s.togo_done and e.role==('togo' if g.togo else 'here'): v+=.6
            C.append((v-.1*free+.05*(r[2]-r[0])/1080+.05*e.c[1]/1920,e))
        go=lambda e:e.role in('back','home') or re.match('(메뉴|메뉴판|첫화면|처음|이전|뒤로|홈)(화면)?(으)?(로|가기|보기|돌아|이동|에서)',norm(e.text)) is not None
        if s.phase!='find' and sum(not go(e) for v,e in C)>=2: C=[q for q in C if not go(q[1])]      # a real answer is present: do not spend one of three places on the way back
        C.sort(key=lambda q:-q[0]); o=[]; seen=set()
        for v,e in C:
            t=norm(s.spoken(e))
            if t not in seen and len(o)<s.MAXOPT: seen.add(t); o.append(e)
        return o
    def chosen(s,e,a):
        """The customer named this button. Press it, and remember only what the press itself says. Whether the order is right is still read from the basket."""
        t=e.text; n=norm(t); g=s.g; why=getattr(a,'lost',''); s.last=('asked',n); s.repeat=0; s.moved=True; s.fail={}; s.tried=set()
        if why=='size choice not readable' or size_like(t) and s.expect_opts: s._rank(e,[f for f in getattr(a,'els',[]) if size_like(f.text)]); s.done_opts.add('size'); g.size_label=g.size_label or opt_name(t); s.add+=s._extra(e)
        elif why=='temperature choice not readable' or g.temp and temp_words(t)=={g.temp} and s.expect_opts: s.done_opts.add('temp'); s.add+=s._extra(e)
        elif e.role in('togo','here'): s.togo_done=True
        elif s.phase=='find' and e.price is not None and max(name_score(g.base,PRICE.sub('',l)) for l in e.lines)>=.6: s.expect_opts=True; s.done_opts=set(); s.price=e.price; s.add=0
        elif s.phase=='find' and s.expect_opts and (e.role=='add' or re.search('담|추가',n)): s.phase='checkout'; s.expect_opts=False; s.addtxt=n
        elif s.phase=='find' and e.price is None and e.role is None: s.cats.add(catn(t))
        return s._press(e,'asked')
    BADKEY=re.compile('처음|취소|삭제|비우|비울|직원|점원|호출|도움|언어|글자|글씨|음량|볼륨|소리|확대|고대비|저시력|낮은화면|화면높이|영수증|쿠폰|이벤트|로그인|회원가입|번호|이전|뒤로|돌아가|종료|나가|그만|다시|수정|english|中文|日本|language|help|call|cancel|home|back|수량')
    def _look(s,P,c):
        """'장바구니 1개' only counts the items: the one drawn button beside it that says 'look at the order' is the way on."""
        if not c or P['modal'] or not re.fullmatch(r'\D{2,8}\d{1,2}(개|건)?',norm(PRICE.sub('',c[-1].text))): return None
        z=[e for e in P['els'] if e.region is not None and e.price is None and not e.sold and not e.hidden and e.role in(None,'start','next') and e.c[1]>.6*1920 and re.search('(주문|담은|바구니).{0,4}(확인|보기|보러)',norm(e.text)) and '결제' not in e.text and not s.BADKEY.search(norm(e.text)) and not any(q[1]==norm(e.text) for q in s.dead)]
        return z[0] if len(z)==1 else None
    def _way(s,P,meth,v):
        """The basket fits, and one button is drawn as the way on: its shape says more than a page title, a small label or a pale page arrow."""
        if P['modal'] or meth or not(s.verified or v=='ok'): return []
        M=[e for e in P['els'] if e.role is None and e.region is not None and e.price is None and not e.sold and not e.hidden and e.kind not in('item','opt') and not s.BADKEY.search(norm(e.text)) and not s.dead.get(('main',norm(e.text))) and norm(e.text) not in s.names and catn(e.text) not in s.tabs and s._main(P,e)]
        c=[e for e in s._r(P,'cart','next') if e.region is not None and e.c[1]>M[0].c[1]-60 and (e.region[2]-e.region[0])>.8*(M[0].region[2]-M[0].region[0])] if M else []
        return M if len(M)==1 and not c else []
    def _main(s,P,e):
        """Is this drawn as the main button: wide, in the lower part of the page or window, with nothing but small or leaving buttons beside it, and filled in a colour that stands out?"""
        md=P['modal'] or [0,0,1080,1920]; w,h=md[2]-md[0],md[3]-md[1]; r=e.region
        if r[2]-r[0]<.35*w or r[3]-r[1]>200 or r[1]<md[1]+.5*h or re.search(r'[?？]$|(니다|세요|어요|아요)[.!]?$',e.text.strip()): return False
        O=[f for f in P['els'] if f is not e and f.region is not None and md[0]-4<=f.c[0]<=md[2]+4 and md[1]-4<=f.c[1]<=md[3]+4 and f.role not in('home','back','decline','clear','staff','prev','plus','minus')]
        if any(f.region[1]>r[3]-8 or abs(f.c[1]-e.c[1])<40 and f.region[2]-f.region[0]>.9*(r[2]-r[0]) for f in O): return False
        b=e.bg
        return b is None or max(b)-min(b)>50 or max(b)<110
    def _explore(s,P,a):
        """Nothing on this screen has a meaning the planner knows. Before giving up, try the most promising button that looks like 'go on': never one that ends the visit, empties the basket, calls staff or carries a price. What was ordered is still read and checked before 'correct' is said."""
        if s.nexp>=4 or s.hold or s.phase=='find' and s.nitems>=3 and not P['modal']: return a      # on a menu page the drink is missing, not a button
        KW=(('담',3),('추가',2),('완료',3),('선택',1),('확인',2),('다음',3),('계속',2),('진행',2),('ok',2),('next',3),('주문',2)) if s.phase=='find' else (('없이',4),('안',2),('괜찮',4),('결제',4),('계산',4),('다음',3),('진행',3),('주문',3),('확인',2),('완료',3),('계속',2),('이동',2),('넘어',3),('next',3),('pay',4))
        tabs={catn(e.text) for e in s._cats(P)} if not P['modal'] and s.nitems else set(); C=[]
        for e in P['els']:
            n=norm(e.text); k=(s.phase,n)
            if any(q[1]==n for q in s.dead) or e.region is None or e.sold or e.hidden or e.price is not None or e.kind in('item','opt') or e.role in('home','clear','plus','minus','prev','back','sold','togo','here','hot','ice') or s.BADKEY.search(n) or k in s.tried or catn(e.text) in tabs or len(n)>18 or not re.search('[가-힣A-Za-z]{2}',e.text): continue
            if re.match('(메뉴|상품|음식|제품)(을|를)',n) or e.region[1]<4 and e.region[3]<.08*1920 or n in s.names: continue      # an instruction or the shop's name
            v=sum(w for q,w in KW if (q in n if q!='담' else re.search('담(기|아|을|은|고)',n)))
            if v<2 and (s.phase=='checkout' or s.expect_opts) and s._main(P,e): v=2      # unknown words on the one button that is drawn as the way on
            if v>=2: C.append((v+(e.region[2]-e.region[0])/1080+e.c[1]/1920,k,e))
        if not C: return a
        v,k,e=max(C,key=lambda q:q[0]); s.nexp+=1; s.tried.add(k); return s._press(e,'explore')
    def undo(s):
        """The press did not change the screen, so it did not happen as far as the plan is concerned."""
        for k,v in s.old.items(): setattr(s,k,v)
        s.still=True
    def nochange(s):
        """The relay closed but the screen stayed the same. A tab, temperature or size was probably selected already; anything else is taken back. Never the same dead press more than twice."""
        a,e=s.last if s.last else ('',''); s.still=True
        if a in('temp','size','cat','single') or (a=='togo' and (s.nitems>=3 or s.dead.get((a,e),0)>=1)): return True      # the last case is a switch that was already set: at once on the menu page, elsewhere after a second try
        s.undo(); s.dead[(a,e)]=s.dead.get((a,e),0)+1; return False
    def options_like(s,P):
        E=P['els']; t=any(e.role in('hot','ice') for e in E); z=sum(size_like(e.text) for e in E)>=2; a=bool(s._r(P,'add')); nm=any(name_score(s.g.base,l)>=.9 for e in E for l in e.lines); return (t and any(e.role in('hot','ice') and temp_words(e.text) for e in E)) or z or (nm and (a or s.expect_opts)) or (a and s.expect_opts)
    # --- one decision
    def _plan(s,P):
        s.seen_togo=s.seen_togo or s.togo_done or any(e.role in('here','togo') for e in P['els']) or any(re.search('매장(?!안내|소식|공지|알림|이벤트|사정|방문|마감|영업|직원|점검|혼잡)|포장|먹고|드시고|테이크|가져가|식사방식|eatin|dinein|togo|takeout',norm(l['text'])) for l in P['lines'] if not l.get('hid') and not ONLY.search(norm(l['text'])))
        s.only_togo=s.only_togo or any(ONLY.search(norm(l['text'])) for l in P['lines'] if not l.get('hid'))      # '포장 전문점': the shop only sells to take away, which is a notice and not a question
        E=P['els']; txt=norm(' '.join(e.text for e in E)); g=s.g
        meth=s._r(P,'card','easy'); start=s._r(P,'togo','here',again=True)
        if len({e.role for e in start})<2 and not s.togo_done and not P['modal'] and not any(e.price is not None or e.kind=='item' for e in E):      # two halves of the screen without a visible border: 먹고 가요 / 포장해요
            q=[(e,phrase_role(max(zip(getattr(e,'lh',None) or [1],e.lines))[1],True)[0] if e.region is None else e.role) for e in E]; h=[e for e,r in q if r=='here']; t=[e for e,r in q if r=='togo']; big=lambda L:max(L,key=lambda e:e.box[3]-e.box[1])
            if h and t:
                h,t=big(h),big(t); a,b=h.box[3]-h.box[1],t.box[3]-t.box[1]
                if (.7<a/b<1.4 or (h.region is None)!=(t.region is None) and .5<a/b<2) and min(a,b)>30: h.role='here'; t.role='togo'; start=[h,t]
        if not meth:      # 'QR로 결제하기' beside '카드로 결제하기': each names a way to pay, so this is the choice of payment
            K=(('카드',r'(신용|체크|ic|실물)*카드.{0,6}'),('폰',r'(qr|바코드|앱|앱카드|핸드폰|휴대폰|스마트폰|모바일|페이|삼성|애플|카카오|네이버).{0,5}'),('현금',r'(현금|동전|지폐).{0,5}'))
            q=[(k,e) for e in P['els'] if e.region is not None and not e.sold for k,x in K if re.fullmatch(x+'(결제|계산)(하기|할게요|할래요|진행)?',norm(e.text))]
            if len({k for k,_ in q})>=2: meth=[e for _,e in q]
        if not meth and not P['modal'] and any(re.search('결제(방법|수단|방식)|(어떻게|무엇으로)(결제|계산)',norm(e.text)) for e in P['els']):      # ways to pay with small print on the button: '카드 결제 / IC카드를 투입구에 넣어 주세요'
            q=[e for e in P['els'] if e.region is not None and re.match('(신용|체크|ic)?카드|모바일|간편결제|현금|삼성페이|애플페이|카카오페이|네이버페이|지역화폐|상품권|기프티콘|qr',norm(e.text))]; meth=q if len(q)>=2 else []
        if s.phase=='checkout' and s.addtxt and not s.verified and s.readd<3 and not start and not meth:      # an advert that opened at the very moment of the press took it: the options window is still open with its Add button, so the drink was never added
            ad=[e for e in s._r(P,'add',again=True) if fuzz.ratio(norm(e.text),s.addtxt)>=88]
            if len(ad)==1 and (P['modal'] or sum(e.kind=='item' for e in E)<3) and any(name_score(g.base,l)>=.9 for e in E for l in e.lines) and s.verify(P)!='ok':
                s.readd+=1; s.phase='find'; s.expect_opts=True; a=s._opts(P)
                if a: return a
                s.phase='checkout'; s.expect_opts=False
        # 1. a popup that is not our options window: decline, or keep going if it is a time-out
        opt=s.options_like(P) and s.phase=='find' and not s.want=='cart'
        if opt and not s.expect_opts and not P['modal'] and not s._r(P,'add') and sum(e.kind=='item' and e.price is not None for e in E)>=3: opt=False      # a menu page before any drink was pressed: HOT and ICE are marks on the cards, not choices
        if P['modal'] and not opt and s.phase=='find' and s.expect_opts and s.price and any(s._cart_name(l)>=.9 for e in E for l in e.lines) and any(e.region is not None and e.price==s.price+s.add for e in E): opt=True      # '핫 초코 / 닫기 | 선택 3,100원': a window about our drink with a button for exactly its price
        if P['modal'] and not s._r(P,'add') and s._r(P,'keep') and any(e.role in('home','clear','no') for e in E) and re.search(r'시간|\d+초|계세요|계신가|계십|아직|둘러보실|더 ?보실|더 ?고르실',txt):      # a time-out question, even when choices of the page behind it are read with it
            return s._press(min(s._r(P,'keep'),key=lambda e:(e.region[2]-e.region[0])*(e.region[3]-e.region[1]) if e.region else 9e9),'keep',say='시간 안내 창')
        if P['modal'] and not start and not meth:      # '좋아요, 담아 주세요 / 다음에요': the button that adds something agrees to an offer, because the window neither names our item nor holds our choices
            w=[e for e in s._r(P,'no','decline') if norm(e.text) not in CANCEL and norm(e.text) not in('x','×','✕')]; ad=s._r(P,'add','accept')
            if w and ad and not any(max(name_score(g.base,l),s._cart_name(l))>=.8 for e in E for l in e.lines) and (any(re.match('(네|예|좋아|응|그래|yes|ok|sure)',norm(e.text)) for e in ad) or not any(e.role in('hot','ice','plus') or size_like(e.text) for e in E)): return s._press(w[-1],'decline')
        if P['modal'] and not start and not meth:      # '메뉴를 더 보시겠어요?  그만 보기 | 이어서 보기': one button stops, the other goes on. The one that goes on is right, whatever the window is called
            mb=P['modal'] if P['modal'] is not True else (0,0,1080,1920); bt=[e for e in E if e.region is not None and mb[0]+8<e.region[0] and e.region[2]<mb[2]-8]; st=[e for e in bt if re.match('(아니요|아뇨)?(이제|여기서|주문|이용)?(그만|종료|나가|나갈|끝낼|끝내|마칠|마치|처음으로|처음화면)',norm(e.text)) and not re.search('결제|계산|담|추가',norm(e.text))]; go=[e for e in bt if e not in st and re.match('(네|예)?(메뉴|주문|시간|이용)?(을|를)?(이어|계속|더(볼|보|고|쓸|필)|연장|늘리)',norm(e.text)) and not re.search('결제|계산|담|추가',norm(e.text))]
            if len(bt)==2 and len(st)==len(go)==1 and all(e.price is None for e in E): return s._press(go[0],'keep',say='시간 안내 창')
        if P['modal'] and not start and not meth:      # '베이글 추가할까요?  닫기 | 베이글 추가': the add button itself names some other product, so closing the window refuses it
            ad=s._r(P,'add','accept'); w=s._r(P,'no','decline'); al=lambda t:not t or t in norm(g.base) or fuzz.partial_ratio(jamo(t),jamo(norm(g.base)))>=75 or size_like(t) or bool(temp_words(t))
            if w and ad and all(e.price is None and len(getattr(e,'adds','') or '')>=2 and not al(e.adds) for e in ad) and any(fuzz.partial_ratio(e.adds,norm(f.text))>=75 and re.search(r'(까요|나요|가요|세요|어때요?|보세요)[?.!]*$',l.strip()) for e in ad for f in E if f is not e for l in f.lines) and not any(max(name_score(g.base,l),s._cart_name(l) or 0)>=.8 for e in E for l in e.lines): return s._press(w[-1],'decline')
        if P['modal'] and s.expect_opts and not start and not meth:      # an offer on top of our own window: the question and the priced article are about something else, and 'yes' would add that
            w=[e for e in s._r(P,'no','decline') if norm(e.text) not in CANCEL and norm(e.text) not in('x','×','✕')]; ad=[e for e in s._r(P,'add','accept') if re.match('(네|예|좋아|응|그래|yes|ok|sure)',norm(e.text))]
            qs=[e for e in E if re.search(r'(까요|나요|가요)[?.]*$|[?]$',e.text.strip())]; ot=[e for e in E if e.price is not None and e.extra is None and e.price!=(s.price or 0)+s.add and len(re.findall('[가-힣]',PRICE.sub('',e.text)))>=3 and not re.search(TOT,norm(e.text)) and not size_like(e.text) and not temp_words(e.text) and max(name_score(g.base,PRICE.sub('',l)) for l in e.lines)<.6]
            if w and ad and ot and qs and not any(max(name_score(g.base,l),s._cart_name(l) or 0)>=.8 for e in qs for l in e.lines): return s._press(w[-1],'decline')
        if P['modal'] and s._r(P,'accept') and not s._r(P,'add') and not start and not meth:      # '세트로 변경 / 아니요': an offer, even if it names our item
            w=[e for e in s._r(P,'no','decline') if norm(e.text) not in CANCEL] or [e for e in E if norm(e.text).startswith('단품') and e.price is None]
            if w: return s._press(w[-1],'decline')
        if P['modal'] and s.expect_opts and not start and not meth:      # a window with a single button and nothing to choose is a notice, even if our drink's name still shows behind it
            q=[e for e in E if e.role is not None]
            if len(q)==1 and q[0].role in('decline','next') and q[0].region is not None and not any(e.price is not None or size_like(e.text) or temp_words(e.text) and only_temp(e.text) or e.mean for e in E): return s._press(q[0],'dismiss')
        cont=bool(P['modal']) and (s._r(P,'keep') or s._r(P,'yes') and re.search('계속|연장|아직(주문|이용|계)',txt))      # 'still there? carry on?': a time-out question, where No ends the order
        if P['modal'] and s.expect_opts and not cont and not start and not meth and not any(s._cart_name(l)>=.84 for e in E for l in e.lines):      # a window with a refusal button and nothing of our drink in it is an offer, not our options
            w=[e for e in s._r(P,'no','decline') if norm(e.text) not in CANCEL]
            if w and not any(e.role in('hot','ice') or size_like(e.text) for e in E): return s._press(w[-1],'decline')
        if P['modal'] and not (opt and s.expect_opts) and not start and not meth:
            k=s._r(P,'keep'); y=s._r(P,'yes'); n=s._r(P,'no'); d=s._r(P,'decline'); 
            if not k and re.search(r'\d+초|시간|계세요|계신|계십|아직|초기화',txt):      # a time-out window with one button that ends the visit and one other: the other one carries on
                lv=lambda e:e.role=='home' or bool(re.search('취소|처음|종료|그만|나가|끝내|초기화',norm(e.text))); hm=[e for e in E if lv(e) and e.region is not None]; o=[e for e in E if not lv(e) and e.region is not None and e.price is None and P['modal'][0]+8<e.region[0] and e.region[2]<P['modal'][2]-8 and (e.region[2]-e.region[0])<.7*(P['modal'][2]-P['modal'][0])]
                if len(hm)==1 and len(o)==1: k=o
            if k: return s._press(min(k,key=lambda e:(e.region[2]-e.region[0])*(e.region[3]-e.region[1]) if e.region else 9e9),'keep',say='시간 안내 창')
            if cont and y and not d: return s._press(y[0],'keep')
            if d: return s._press(d[-1] if len(d)==1 else min(d,key=lambda e:-len(norm(e.text))),'decline')
            if n: return s._press(n[0],'decline')
            nx=s._r(P,'next','yes'); acc=s._r(P,'accept','add')
            if nx and not acc: return s._press(nx[0],'dismiss')
            if not opt: 
                b=[e for e in E if e.region is not None and len(norm(e.text))<=8 and e.role!='accept']
                if len(b)==1: return s._press(b[0],'dismiss')
        if not P['modal'] and s.phase=='find' and not start and not meth and len([e for e in E if e.kind=='item'])<3 and s._r(P,'accept') and not any(name_score(g.base,l)>=.9 for e in E for l in e.lines):      # a full-screen offer
            w=[e for e in s._r(P,'no','decline') if norm(e.text) not in CANCEL]
            if w: return s._press(w[-1],'decline')
        # 2. eat in or take away
        if len({e.role for e in start})==2 and s.togo_done and s.phase=='find' and not P['modal'] and not any(e.kind=='item' for e in E) and s.cnt.get('restart',0)<2 and s.last and s.last[0] in('start','decline','keep','dismiss','cat','page'): s.cnt['restart']=s.cnt.get('restart',0)+1; s.togo_done=False; s.cats=set(); s.pages=0; s.expect_opts=False; s.done_opts=set(); s.price=None; s.add=0      # the kiosk began again: answer its first question again
        if len({e.role for e in start})==2 and not s.togo_done:
            if not any(e.kind=='item' for e in E): s.names|={norm(e.text) for e in E if e.role is None and len(norm(e.text))>=2}      # words beside the first question, such as the shop's name, are never menu tabs later
            t=[e for e in start if e.role==g.togo]; s.togo_done=True; return s._press(max(t,key=lambda e:(e.region[2]-e.region[0])*(e.region[3]-e.region[1]) if e.region else 0),'togo')
        items=[e for e in E if e.kind=='item']
        if s.phase=='find':
            # 3a. our item is already in the basket: it was added by the last tap, without an 'add' button
            if s.price is not None and not P['modal'] and not s._r(P,'add') and (s._r(P,'pay','cart') or any('주문' in norm(e.text) for e in s._r(P,'start'))) and s.last and s.last[0] in('item','step','next','size','temp','single','decline','keep','dismiss') and s._added(P): s.phase='checkout'; s.expect_opts=False; return s._plan(P)
            # 3. options for our item
            if opt and not s.expect_opts and not start and s._r(P,'add') and s.last and s.last[0] in('cat','page') and not any(name_score(g.base,l)>=.8 for e in E for l in e.lines) and any(e.price is not None for e in E):      # a tab press opened the options of some other product: leave it
                w=s._r(P,'decline') or s._r(P,'back','prev')
                if w: return s._press(w[-1],'leave')
            w=s._other(P) if s.expect_opts or opt else None
            if w is not None: s.expect_opts=False; s.done_opts=set(); s.price=None; s.add=0; s.cnt['leave']=s.cnt.get('leave',0)+1; return s._press(w,'leave')
            if s.expect_opts or opt:
                a=s._opts(P)
                if a: return a
                if s.phase!='find': return s._plan(P)      # added with one tap: never press the item a second time
            # 4. the item itself
            b=s._item(P)
            if b and s.expect_opts and not P['modal'] and not opt and len(items)>=3 and s.last and s.last[0] in('decline','keep','dismiss'): s.expect_opts=False     # the options window was closed: choose the item again
            if b and not s.expect_opts:
                if g.temp and not temp_words(g.base) and len(norm(g.base))<=2 and max(card_score(g.base,b[1].lines),fine_print(g.base,b[1].lines,getattr(b[1],'lh',None)))<.8: s.alias={'HOT':'핫','ICE':'아이스'}[g.temp]+g.base      # 핫초코: on this kiosk the temperature is part of the name. The basket is still checked for both
                s.shelf=[(e.region,norm(e.text)) for e in E if e.kind=='item' and e.region is not None and not P['modal']]; s.expect_opts=True; s.done_opts=set(); s.price=b[1].price; s.add=0; return s._press(b[1],'item',score=b[2])
            if not items:
                st=s._r(P,'start') or [e for e in E if re.search('터치|시작|누르|눌러',e.text) and len(norm(e.text))<=16]
                if not st and not s.cats and not s.done_opts and not P['modal'] and s.cnt.get('st0',0)<3:      # '주문하러 가기', '메뉴 고르러 가기' on the very first page: whatever it is called, it is the way in
                    z=[e for e in E if e.region is not None and e.price is None and e.role in('pay','next','back','more','add','keep') and re.search('주문|메뉴|시작|입장|출발|고르|골라|다음|확인',e.text)]; st=z if len(z)==1 else []; s.cnt['st0']=s.cnt.get('st0',0)+bool(st)
                if not st: z=[e for e in E if e.region is not None and not e.role and '주문' in e.text and not P['modal'] and not re.search('[?]|(가요|까요|나요|니다)$',e.text.strip())]; st=z if len(z)==1 else []
                if st: return s._press(max(st,key=lambda e:e.box[3]-e.box[1]),'start')
            # 5. look in another category or page
            m=s._r(P,'more') or [e for e in s._r(P,'next') if len(items)<3 or norm(e.text).startswith(('다음','next'))]; been=lambda t:any(fuzz.ratio(t,q)>=88 or len(q)>=5 and fuzz.ratio(jamo(t),jamo(q))>=88 for q in s.cats); tb=s._cats(P); cs=[e for e in tb if not been(catn(e.text)) and not name_score(g.base,e.text)>.8]
            if items and not P['modal']:      # tabs seen before are remembered: one that the hand or the lighting hides now is not forgotten
                cs+=[e for e in E if e not in tb and e.price is None and catn(e.text) in s.tabs and not been(catn(e.text))]; s.tabs|={catn(e.text) for e in tb if len(tb)>=3 and not name_score(g.base,e.text)>.8}
            if cs and items and not s.cats:   # first look: go straight to the most likely category
                c=max(cs,key=lambda e:s._hint(e.text))
                if s._hint(c.text)>=.6: s.cats.update(catn(e.text) for e in E if e is c or abs(e.c[0]-c.c[0])<24 and abs(e.c[1]-c.c[1])<1.6*min(e.box[3]-e.box[1],c.box[3]-c.box[1]) and e.price is None); s.pages=0; return s._tab(c,tb)
            pg=[re.fullmatch(r'(?:.{0,11}\D)?(\d{1,2})\s*/\s*(\d{1,2})\D{0,3}',e.text.strip()) for e in E if e.price is None]; pg=[(int(q[1]),int(q[2])) for q in pg if q]
            if len(pg)==1 and pg[0][0]==pg[0][1]: m=[]      # '2/2': the last page, so there is nothing after it
            if m and any(e.price is None and (q:=re.fullmatch(r'\s*(\d)\s*([/|Il1])\s*(\d)\s*',e.text)) and q[1]==q[3] and abs(e.c[1]-m[-1].c[1])<.08*1920 for e in E): m=[]      # '2/2' beside the arrow: this is the last page
            if m and s.pages<4 and not s.fail.get('more'): s.pages+=1; return s._press(m[-1],'page')
            if cs and items: c=max(cs,key=lambda e:s._hint(e.text)); s.cats.update(catn(e.text) for e in E if e is c or abs(e.c[0]-c.c[0])<24 and abs(e.c[1]-c.c[1])<1.6*min(e.box[3]-e.box[1],c.box[3]-c.box[1]) and e.price is None); s.pages=0; s.fail.pop('more',None); return s._tab(c,tb)
            if cs and not items: c=max(cs,key=lambda e:s._hint(e.text)); s.cats.update(catn(e.text) for e in E if e is c or abs(e.c[0]-c.c[0])<24 and abs(e.c[1]-c.c[1])<1.6*min(e.box[3]-e.box[1],c.box[3]-c.box[1]) and e.price is None); return s._tab(c,tb)
            if s.hid<2 and len(s.cats)>=2 and any(not been(q) for q in s.tabs): s.hid+=1; return Act('lost',why='a tab is hidden')
            if s.cats and not s.fail.get('again'): s.fail['again']=1; s.cats=set(); s.pages=0; return s._plan(P)
            return Act('lost',why='sold out' if s.gone else 'item not found')      # seen, but sold out: tell the customer, do not look for a way round
        # 6. after adding: check the basket whenever it is readable, then go to payment
        v=s.verify(P); am=s.amounts(P)
        if not s.verified and v not in('ok','partial') and s.readd<3 and s.addtxt and not start and not meth:
            if not P['modal'] and len(items)>=3 and re.search(r'(총|합계|고른|고르신|담은|주문|장바구니)[가-힣]{0,6}(수량|금액)?0(개|원|건)',txt) and not re.search(r'(?<!\d)[1-9]\d?(개|잔)',txt): s.readd+=1; s.phase='find'; s.expect_opts=False; s.done_opts=set(); s.cats=set(); s.want=None; return s._plan(P)      # the basket says 0: choose the drink again
        if v is None and not s.verified and not start and not meth and s.empty<2 and re.search('(주문서|장바구니|바구니|카트|주문내역|주문목록|담은메뉴|담긴메뉴|선택한메뉴|주문한메뉴|담은상품)(가|이|은|는)?(현재)?(비어|비었|없)',txt) and not am_pos(am):      # the basket says it is empty: go back and choose the drink again
            s.empty+=1; s.phase='find'; s.expect_opts=False; s.done_opts=set(); s.cats=set(); s.want=None; s.price=None; s.add=0
            if s.nitems: return s._plan(P)
            b=s._r(P,'more','keep','back') or [e for e in E if e.region is not None and re.search('메뉴|더|돌아',norm(e.text)) and not re.search('처음',norm(e.text))]
            if b: return s._press(b[0],'back to menu')
        if v=='ok': s.verified=True
        elif v=='doubt': s.verified=False
        elif v and v!='partial':
            s.verified=False
            c=s._r(P,'clear')
            if c and s.cleaned<1: s.cleaned+=1; s.phase='find'; s.expect_opts=False; s.cats=set(); s.want=None; return s._press(c[0],'clear',say=v)
            return Act('mismatch',why=v)
        if am: s.tot_ok=any(q in am for q in ([s.price+s.add] if s.price else s.line_price))      # the newest amount to pay that the kiosk shows
        d=s._r(P,'decline'); nd=[e for e in d if norm(e.text) not in CANCEL]; y=s._r(P,'pay')+[e for e in s._r(P,'start') if '주문' in norm(e.text)]; y=[e for e in y if e.region is not None] or y; y=[e for e in y if not s.dead.get(('pay',norm(e.text)))] or y      # a page title such as '주문서 확인' is not a button
        if len([e for e in meth if e.region is not None])>=2: nd=[e for e in nd if e.region is not None]; d=[e for e in d if e.region is not None]      # '영수증 생략' printed over the ways to pay repeats an earlier answer
        if meth and (len(meth)>=2 or '결제' in txt) and not nd: return s._fin()
        if s.skips and not P['modal']: d=[e for e in d if norm(e.text) not in s.skips]; nd=[e for e in nd if e in d]      # 'no spoon' was already chosen and only shows how it is set now
        if not P['modal']: d=[e for e in nd if e in d]                                    # outside a popup, 취소 and 닫기 would throw the order away
        nx=s._r(P,'next')
        if nx and s.last and s.last[0]=='skip offer' and any(norm(e.text)==s.last[1] for e in d+s._r(P,'no')) and not s.dead.get(('next',norm(nx[0].text))): return s._press(nx[0],'next')      # 'No' is chosen now, and the page waits for its Next button
        if not items or not y:
            if d and not (y and v): return s._press(d[-1],'skip offer')
            n=[e for e in s._r(P,'no') if P['modal'] or not s.dead.get(('skip offer',norm(e.text)))]      # 'No' was already chosen: go on
            if n and not y: return s._press(n[0],'skip offer')
        if v is None and not s.verified and not P['modal']:        # only a total is visible: open the basket once and look
            c=[e for e in s._r(P,'cart') if e.region is not None and norm(e.text).startswith(('장바구니','주문내역보기','담은메뉴보기')) and (e.region[3]-e.region[1])<200]
            z=s._look(P,c)
            if z: return s._press(z,'main')
            if c and not s.cnt.get(('cart',norm(c[-1].text))) and not s.dead.get(('cart',norm(c[-1].text))): return s._press(c[-1],'cart')
        M=s._way(P,meth,v); y=[] if M and not any(e.region is not None for e in y) else y
        if y:
            e=max(y,key=lambda e:(e.price is not None,(e.region[2]-e.region[0])*(e.region[3]-e.region[1]) if e.region else 0))
            if not s.verified and v!='ok' and s.price and am_pos(am) and s.price+s.add not in am: return Act('mismatch',why='금액이 다릅니다')      # the basket was not read as ours and the amount is not ours either: never on to payment
            if s.verified and v!='ok' and s.price and am_pos(am) and all(q>s.price+s.add for q in am if q>0): return Act('mismatch',why='금액이 다릅니다')      # something was added after the basket was read
            return s._press(e,'pay')
        if M: return s._press(M[0],'main')
        c=sorted(s._r(P,'cart'),key=lambda e:e.price is None)      # a button that says 'view order' before a line that only counts the items
        z=s._look(P,c)
        if z: return s._press(z,'main')
        if c: return s._press(c[-1],'cart')
        n=s._r(P,'next','yes')
        if n: return s._press(n[0],'next')
        if meth: return s._fin()
        b=[e for e in E if e.region is not None and e.region[2]-e.region[0]>.5*1080 and e.c[1]>.8*1920 and e.price is not None and e.price in ([s.price+s.add] if s.price else [e.price]) and not re.search('[가-힣]{2}',PRICE.sub('',e.text))]      # a bar at the bottom with only pictures and the amount: the basket
        if len(b)==1 and not P['modal'] and not s.dead.get(('cart',norm(b[0].text))): return s._press(b[0],'cart')
        return Act('lost',why='no way to pay')
    def _fin(s):
        """'Correct' is said only if the basket was read and matched, the newest amount to pay matches, and eat-in or take-away was chosen."""
        w='basket not confirmed' if not s.verified else ('total not confirmed' if not s.tot_ok else ('eat-in or take-away not chosen' if not s.togo_done and s.seen_togo else ''))
        return Act('unverified',why=w) if w else Act('finish',why='payment screen',noask=not s.togo_done,only=s.only_togo and not s.togo_done)
    def _opts(s,P):
        g=s.g; E=[e for e in P['els'] if not e.sold]
        if s.price is None and s.add==0 and 'size' not in s.done_opts:     # the hand hid the price on the menu: take it from the options window, before any extra is added
            q={e.price for e in E if e.price is not None and e.extra is None and any(name_score(g.base,l)>=.99 for l in e.lines)}
            if len(q)==1: s.price=q.pop()
        one=[e for e in E if norm(PRICE.sub('',e.text)) in('단품','단품만','단품으로','단품선택')]
        if one and any('세트' in e.text and e not in one for e in E) and 'single' not in s.done_opts and '세트' not in g.base: s.done_opts.add('single'); return s._press(one[0],'single')
        mpage=not P['modal'] and not s._r(P,'add') and sum(e.kind=='item' and e.price is not None and e.extra is None for e in E)>=3      # a menu page: HOT and ICE are marks on cards
        if g.temp and 'temp' not in s.done_opts and not mpage:
            tb=[] if P['modal'] else s._cats(P)      # '따뜻하게 한 잔' as a menu tab is not the hot or cold choice of one drink
            if not(any(catn(e.text) in s.cats for e in tb) or len([e for e in E if e.kind=='item'])>=5 and not s._r(P,'add')): tb=[]
            K=[e for e in tb if catn(e.text) in s.cats]
            if K and s._r(P,'add'):      # only the strip that holds a tab we pressed: a row of choices elsewhere on the page is not part of it
                wc=lambda e:((e.box[0]+e.box[2])/2,(e.box[1]+e.box[3])/2); n0=0
                alike=lambda e,q:(e.region is None)==(q.region is None) and (e.region is None or abs((e.region[3]-e.region[1])-(q.region[3]-q.region[1]))<.3*(q.region[3]-q.region[1]))
                while len(K)>n0: n0=len(K); K+=[e for e in tb if e not in K and any(alike(e,q) and (abs(wc(e)[1]-wc(q)[1])<14 or abs(wc(e)[0]-wc(q)[0])<24 and abs(wc(e)[1]-wc(q)[1])<170) for q in K)]
                tb=K
            tt=lambda e:PRICE.sub('',e.text if len(norm(PRICE.sub('',e.text)))<=9 and only_temp(PRICE.sub('',e.text)) else (getattr(e,'title',None) or e.text)); tq=lambda e:e not in tb and len(norm(tt(e)))<=14 and only_temp(tt(e)) and not productish(tt(e)) and not(e.kind=='item' and e.price is not None and e.price>=.6*(s.price or 9e9)); t=[e for e in E if temp_words(tt(e))=={g.temp} and tq(e) and name_score(g.base,e.text)<.8]
            o=[e for e in E if temp_words(tt(e)) and temp_words(tt(e))!={g.temp} and tq(e)]
            if not t: M=[e for e in E if e.mean]; t=[e for e in M if e.mean==g.temp]; o=[e for e in M if e.mean!=g.temp]
            if o and not t and s._r(P,'add') and s.expect_opts: return Act('lost',why='temperature choice not readable')
            if t and (o or t[0].region is not None): s.done_opts.add('temp'); e=t[0]; s.add+=s._extra(e); return s._press(e,'temp')
        if g.size and not g.size_label and 'size' not in s.done_opts and (s.expect_opts or P['modal'] or s._r(P,'add')):      # on a menu page nothing is a size yet
            E=[e for e in E if not re.fullmatch(r'(무료|포함|추가금없음|추가금액없음|추가요금없음|free|included|\d*원?)?',norm(PRICE.sub('',e.text)))]      # 'free' or a price standing alone beside a choice is not a choice
            stp=[e for e in E if e.region is None and re.match(r'\s*\d\s*[.)]\s*\D',e.text)]; stp=[e for e in stp if sum(abs(f.c[1]-e.c[1])<20 for f in stp)>=2]; E=[e for e in E if e not in stp]      # '1. 온도  2. 사이즈  3. 추가': the steps of the window, not choices
            z=[e for e in E if size_like(e.text) and not(e.region is None and temp_words(e.text))]; z=[e for e in z if e.region is not None] if len({norm(opt_name(e.text)) for e in z if e.region is not None})>=2 else z; hd=[e for e in E if e.price is None and re.search(r'^\W?\d?\W?(컵|음료|메뉴|잔|그릇|제품|상품)?(사이즈|크기|용량|양|size|cupsize)(를|을)?(필수|선택|골라|고르|택1|하나|required|choose|$)|^(select|choose)(a|your)?(cup)?size|^(몇(개|조각|인분|알|피스|입|장|마리|줄|스쿱|분)|얼마나|어느정도|어떤(크기|사이즈|양)|양은).{0,12}(까요|나요|세요|래요)?$',norm(e.text)) and not e.role]
            if hd and (len(z)<2 or len({norm(opt_name(e.text)) for e in z})<2):      # sizes with unusual names: whatever stands in the first row or column under the heading 'size'
                for q in sorted(hd,key=lambda e:-e.c[1]):
                    C=[e for e in E if e is not q and e not in hd and e.role is None and 0<e.c[1]-q.c[1]<9*(q.box[3]-q.box[1]) and re.search('[가-힣A-Za-z0-9]',e.text) and not temp_words(e.text) and '수량' not in e.text and len(norm(opt_name(e.text)))<=12 and name_score(g.base,e.text)<.8]; C=[e for e in C if (e.region is None)==(not any(f.region is not None for f in C))]
                    if len(C)<2: continue
                    t0=min(C,key=lambda e:e.c[1]); hh=(t0.region[3]-t0.region[1]) if t0.region is not None else t0.box[3]-t0.box[1]; row=[e for e in C if abs(e.c[1]-t0.c[1])<.35*hh]; row=row if len(row)>=2 else [e for e in C if abs(e.box[0]-t0.box[0])<.6*hh and abs(e.c[1]-t0.c[1])<3.4*hh]
                    if len({norm(opt_name(e.text)) for e in row})>=2: s.size_opts=[opt_name(e.text) for e in row]; return Act('ask',why='size',options=s.size_opts)
            if len({norm(opt_name(e.text)) for e in z})<2 and s.price:      # a row of equal buttons that each show a full price: the same product in several sizes
                F=[e for e in E if e.region is not None and e.role is None and e.price is not None and e.extra is None and e.price>=.6*s.price and name_score(g.base,e.text)<.8 and len(norm(opt_name(e.text)))<=12]; F=[e for e in F if sum(abs((e.region[2]-e.region[0])-(f.region[2]-f.region[0]))<12 and abs((e.region[3]-e.region[1])-(f.region[3]-f.region[1]))<12 for f in F)>=2]
                if 2<=len(F)<=5 and s.price in {e.price for e in F} and P['modal'] is not None or 2<=len(F)<=5 and s._r(P,'add') and s.price in {e.price for e in F} and len([e for e in E if e.kind=='item'])<=len(F)+4: s.size_opts=[opt_name(e.text) for e in F]; return Act('ask',why='size',options=s.size_opts)
            if z:   # the whole row or column of choices, also the ones with an unusual name
                h=max(e.region[3]-e.region[1] if e.region is not None else e.box[3]-e.box[1] for e in z); w=max(e.region[2]-e.region[0] if e.region is not None else 0 for e in z)
                grp=[e for e in E if e.role in(None,'ice','hot') and re.search('[가-힣A-Za-z0-9]',opt_name(e.text)) and '수량' not in e.text and not temp_words(e.text) and any(abs(e.c[1]-q.c[1])<.35*h or (w and abs(e.c[0]-q.c[0])<.1*w and abs(e.c[1]-q.c[1])<1.6*h) or (not w and abs(e.box[0]-q.box[0])<.5*h and abs(e.c[1]-q.c[1])<3.4*h) for q in z) and (e.region is None)==(z[0].region is None) and name_score(g.base,e.text)<.8 and (e.region is None or .7<(e.region[3]-e.region[1])/h<1.4)]
                if len(grp)<2:      # one choice drawn as a button and another read as bare text, on one row: still choices
                    row=[e for e in E if e.role is None and e.kind!='item' and re.search('[가-힣A-Za-z0-9]',opt_name(e.text)) and '수량' not in e.text and not temp_words(e.text) and name_score(g.base,e.text)<.8 and any(abs(e.c[1]-q.c[1])<.35*(q.box[3]-q.box[1]) and .6<(e.box[3]-e.box[1])/(q.box[3]-q.box[1])<1.7 for q in z)]; grp=row if len(row)>len(z) else z
                if len({norm(opt_name(e.text)) for e in grp})>=2: s.size_opts=[opt_name(e.text) for e in grp]; return Act('ask',why='size',options=s.size_opts)
        if g.size and g.size_label and 'size' not in s.done_opts:
            z=[(size_match(g.size_label,g.size,e.text),e) for e in E if e.price is None or e.extra is not None or e.kind=='item']; z=[q for q in z if q[0]>=.8]; oth=[e for e in E if size_like(e.text)]
            z=[q for q in z if q[0]>=.98 or len(oth)>=2 and '수량' not in q[1].text]
            if not z and len(oth)>=2:      # the chosen word was read a little differently this time: take the offered size that is clearly the closest
                r=sorted(((fuzz.ratio(jamo(norm(opt_name(e.text))),jamo(norm(g.size_label))),k) for k,e in enumerate(oth)),reverse=True)
                if r[0][0]>=60 and r[0][0]-r[1][0]>=25: z=[(.9,oth[r[0][1]])]
            if z and (len(oth)>=2 or max(z,key=lambda q:q[0])[1].region is not None): b=max(z,key=lambda q:q[0]); s._rank(b[1],oth); s.done_opts.add('size'); s.add+=s._extra(b[1],oth) or s._rowextra(P,b[1],oth); return s._press(b[1],'size')
        a=s._r(P,'add') 
        n=s._r(P,'next')
        if not a and not n and s.expect_opts and not mpage:      # '온도 고르기', '토핑 고르러 가기' on the one main button: the next choice is on the next page
            n=[e for e in E if e.region is not None and e.price is None and re.fullmatch('(이제|다음은?)?(음료|컵|메뉴)?(온도|사이즈|크기|용량|컵|옵션|토핑|맛|맵기|수량|개수|추가메뉴|추가|곁들임|사이드|요청사항|얼음|당도|포장)(을|를|도)?(고르기|고르러|고르러가기|선택하기|선택하러가기|정하기|정하러가기|선택으로|보기|보러가기|선택)',norm(e.text)) and s._main(P,e)]
            n=n if len(n)==1 else []
        if n and not P['modal'] and sum(e.kind=='item' and e.price is not None for e in E)>=3 and any(re.fullmatch(r'\s*\d{1,2}\s*/\s*\d{1,2}\s*',l['text']) and abs((l['box'][1]+l['box'][3])/2-n[-1].c[1])<60 for l in P['lines'] if not l.get('hid')): n=[]      # 'Next' beside '1 / 2' under the menu turns the page
        if not a and s.expect_opts and s.price and any(max(name_score(g.base,l),s._cart_name(l) if P['modal'] else 0)>=.9 or len(norm(g.base))>=4 and fuzz.ratio(jamo(norm(g.base)),jamo(norm(l)))>=85 for e in E for l in e.lines):      # '선택 7,400원': the page is about our drink and one button carries exactly the running price
            q=[e for e in E if e.region is not None and e.price==s.price+s.add and e.extra is None and e.role in(None,'next','accept','pay','start','cart') and re.search('선택|완료|확인|주문|결정|고르기|고를게|고를래|정할게|할게요|할래요|넣|담|추가|바구니|카트|ok|add|cart|bag',norm(e.text)) and name_score(g.base,e.text)<.8 and len(norm(PRICE.sub('',e.text)))<=10 and not re.fullmatch('(현재|총)?(주문|결제|선택|상품)?(총|합계)?(금액|합계|총액)',norm(PRICE.sub('',e.text)))]
            if len(q)==1: a=q
        if a and g.temp and 'temp' not in s.done_opts and any(temp_words(l)=={'HOT','ICE'} and only_temp(re.sub('하나를?|골라|선택|필수|택1|온도','',l)) for e in E if e.price is None for l in e.lines) or a and g.temp and 'temp' not in s.done_opts and any(e.region is not None and e.kind!='item' and e.price is None and {'HOT':'ICE','ICE':'HOT'}[g.temp] in temp_words(getattr(e,'title',None) or e.text) and len(norm(e.text))<=16 and not name_score(g.base,e.text)>.8 for e in E): return Act('lost',why='temperature choice not readable')      # the page asks for hot or cold and the choices were not found: never add the default in silence
        if a and g.size and 'size' not in s.done_opts: return s._press(n[-1],'step') if n and s.expect_opts else Act('lost',why='size choice not readable')     # never add the default cup in silence
        if a and s.price and a[-1].price is not None and a[-1].price!=s.price+s.add and 'size' in s.done_opts:      # '라지 ........ +500원': the extra stands far away on the same row. It counts only if the Add button went up by exactly that much
            row=[e for e in E if norm(e.text)==norm(g.size_label or '') or norm(e.text).startswith(norm(g.size_label or '-'))]
            for e in row[:1]:
                h=e.box[3]-e.box[1]; X={int(re.sub(r'[,.]','',m)) for l in P['lines'] if not l.get('hid') and abs((l['box'][1]+l['box'][3])/2-e.c[1])<.6*h and '+' in l['text'] for m in PRICE.findall(l['text'])}
                if len(X)==1 and a[-1].price==s.price+s.add+min(X): s.add+=min(X)
        if a: s.phase='checkout'; s.expect_opts=False; s.addtxt=norm(a[-1].text); return s._press(a[-1],'add')
        if n and g.size and 'size' not in s.done_opts and s.expect_opts and re.search('(사이즈|크기|용량)(를|을)?(선택|골라)',norm(' '.join(e.text for e in E if e.region is None))) and not s.cnt.get('szl'): s.cnt['szl']=1; return Act('lost',why='size choice not readable')
        if n and s.expect_opts and g.temp and 'temp' not in s.done_opts and not s.cnt.get('tpl') and any(re.search('(온도|차가운|따뜻).{0,8}(정해|선택|골라|고르|고르세요|택)',norm(e.text)) for e in E if e.region is None): s.cnt['tpl']=1; return Act('lost',why='temperature choice not readable')
        if n and (s.expect_opts): return s._press(n[-1],'step')
        if s.expect_opts and not s.done_opts: 
            d=[e for e in s._r(P,'accept') if norm(e.text) in('추가','추가하기')]
            if d and P['modal']: s.phase='checkout'; s.expect_opts=False; return s._press(d[0],'add')
            # some shops add a simple item with one tap, without an options window
            if s._r(P,'pay','cart') and s.verify(P) in('ok','partial'): s.phase='checkout'; s.expect_opts=False
        return None
    def _other(s,P):
        """The page shows the choices of some other product, because the wrong card was pressed. Returns the button that leads back."""
        if s.cnt.get('leave',0)>=2: return None
        E=P['els']; b=s._r(P,'back','decline'); b=[e for e in b if e.region is not None]
        if not b or any(max(name_score(s.g.base,l),s._cart_name(l))>=.8 for e in E for l in e.lines) or sum(e.kind=='item' for e in E)>2: return None
        if not(s._r(P,'add','next') or any(e.role in('hot','ice') for e in E)): return None
        T=[e for e in E if e.price is not None and e.extra is None and e.kind=='item' and re.search('[가-힣]{2}',PRICE.sub('',e.text)) and not re.search(TOT,norm(e.text)) and any(productish(l) for l in e.lines) and max(fuzz.ratio(jamo(norm(s.g.base)),jamo(norm(PRICE.sub('',l)))) for l in e.lines)<60]
        return b[0] if len(T)==1 and T[0].price!=s.price else None
    def _extra(s,e,oth=()):
        """What a choice adds to the price. The reader can lose the plus sign, and some kiosks print the full price on each size. The total must still match to the won."""
        if e.extra is not None: return e.extra
        if e.price is None or not s.price: return 0
        q=[f.price for f in oth if f is not e]
        return e.price if e.price<.6*s.price or e.price<.85*s.price and not (q and all(v is not None and v>=.6*s.price for v in q)) else e.price-s.price      # below the menu price: a full price only if the other sizes show full prices too
    def _rowextra(s,P,e,oth):
        """A table of sizes: '라지 ........ +500원' on one row, with the amount in another column. Only a text with a plus sign, only one, and only if no other size stands on that row. The basket must still show exactly the sum."""
        if e.price is not None or e.extra is not None: return 0
        h=e.box[3]-e.box[1]; y=(e.box[1]+e.box[3])/2; on=lambda b:abs((b[1]+b[3])/2-y)<.6*h
        if any(f is not e and on(f.box) for f in oth): return 0
        X={int(re.sub(r'[,.]','',m)) for l in P['lines'] if not l.get('hid') and on(l['box']) and re.search('[+＋]',l['text']) for m in PRICE.findall(l['text'])}
        return X.pop() if len(X)==1 else 0
    def _rank(s,e,oth):
        """Where the chosen size stands among the offered ones, by price: 0 the smallest, 1 the largest. Only if every size has its own price."""
        x=sorted(s._extra(f,oth) for f in {id(q):q for q in list(oth)+[e]}.values()); v=s._extra(e,oth); s.rank=(x.index(v),len(x)) if len(set(x))==len(x)>=2 else None
    def _code(s,near,ok_p):
        """소 / 중 / 대 on the buttons and S / M / L in the basket. The basket shows exactly the price that only the chosen size has, and its letter fits the place of that size in the row."""
        r=getattr(s,'rank',None)
        if not ok_p or not s.price or r is None: return False
        c={_szclass(q) for l in near for q in [norm(w) for w in re.split(r'[\s/·•∙ㆍ.,()\[\]|:+]+',l['text'])] if q in('s','m','l','r','xl')}
        if len(c)!=1: return False
        c=c.pop(); k,n=r
        return c in({'S','R','M'} if k==0 and n==2 else {'S','R'} if k==0 else {'L','XL'} if k==n-1 and n==3 else {'L','M','XL'} if k==n-1 else {'M','R','L'})
    def _same_size(s,t):
        """Does this basket text name the chosen size? L and 라지 may be used for the same cup, but only if the offered choices stay distinct."""
        if any(s._same1(t,x) for x in halves(s.g.size_label or '')+[q for q in re.split(r'[\s/·,()]+',s.g.size_label or '')[:-1] if norm(q) in('s','m','l','r','xl')]): return True      # 'L 둘이 먹기 좋아요' is written as L in the basket
        lt=lambda o:(re.findall(r'(?<![A-Za-z])(XL|[SMLR])(?![A-Za-z])',opt_name(o)) or [None]) if len(re.findall(r'(?<![A-Za-z])(XL|[SMLR])(?![A-Za-z])',opt_name(o)))==1 else [None]
        me=lt(s.g.size_label or '')[0]      # '기본M' on the button, 'HOT /M' in the basket: the letter is enough if no other choice carries it
        if me and not any(lt(o)[0]==me for o in getattr(s,'size_opts',[]) or [] if norm(o)!=norm(s.g.size_label or '')) and me in re.findall(r'(?<![A-Za-z])(XL|[SMLR])(?![A-Za-z])',PRICE.sub('',t)): return True
        op=[norm(o) for o in getattr(s,'size_opts',[]) or [] if norm(o)!=norm(s.g.size_label or '')]; tk=[norm(q) for q in re.split(r'[\s/·,()+]+',t)]      # 더블 2스쿱 is written as 더블: one word is enough if no other choice has it
        if op and any(len(norm(w))>=2 and norm(w) in tk and not any(norm(w) in o for o in op) and size_like(w) for w in re.split(r'[\s/·,()]+',s.g.size_label or '') if norm(w)): return True
        return s._same1(t,s.g.size_label or '')
    def _same1(s,t,label):
        n=norm(PRICE.sub('',t)); l=norm(label); base=norm(s.g.base); n=n.replace(base,'') if base else n
        if not l: return False
        if len(l)>=2 and l in n: return True
        toks=[norm(q) for q in re.split(r'[\s/·•∙ㆍ.,()\[\]|:+]+',t) if norm(q)]; toks+=[re.sub('^사이즈|사이즈$','',q) for q in toks if re.search('^사이즈.|.사이즈$',q)]; toks+=[re.sub('^(ice|hot|아이스|핫)','',q) for q in toks if re.match('(ice|hot|아이스|핫).{1,4}$',q)]      # 'ICE L' read without its space
        if l in toks or any(size_match(label,s.g.size,q)>=.9 for q in toks): return True
        op=[norm(o) for o in getattr(s,'size_opts',[]) or [] if norm(o)]
        for q in toks:      # one slipped letter part, as long as no other offered size comes near
            q=re.sub('^[ㄴ└ㅡ-]+','',q); v=sorted(((fuzz.ratio(jamo(q),jamo(o)),o) for o in op),reverse=True) if len(q)>=2 else []
            if v and v[0][1]==l and (v[0][0]>=80 and (len(v)<2 or v[0][0]-v[1][0]>=20) or len(v)>=2 and len(q)==len(l)>=3 and v[0][0]>=68 and v[0][0]-v[1][0]>=35 and _szclass(q) is None): return True      # two slips only when the other sizes look quite different
        w=t.split(); lw=label.split(); O=[o.split() for o in getattr(s,'size_opts',[]) or [] if norm(o)!=l]      # 세 스룹 | 세 스쿱: the word that tells the choices apart is the same, the shared word had a slip
        if len(w)==len(lw)==2 and O and w[0]==lw[0] and all(len(o)==2 and o[0]!=lw[0] for o in O) and fuzz.ratio(jamo(norm(t)),jamo(l))>=80: return True
        c=_szclass(l); others=[_szclass(norm(o)) for o in getattr(s,'size_opts',[]) if norm(o)!=l]
        if l in('regular','레귤러') and len(others)==1 and others[0]=='L' and 'm' in toks: return True      # Large / Regular on the buttons, L / M in the basket: with two sizes, M can only be the smaller one
        return c is not None and c not in others and any(_szclass(q)==c for q in toks)
    def verify(s,P):
        """Independent check of what the kiosk says was ordered. Uses only text on the screen now, not our memory of earlier presses."""
        g=s.g; cards=[e.region for e in P['els'] if e.kind=='item' and e.region is not None and e.region[3]-e.region[1]>1.6*(e.box[3]-e.box[1]) and len(e.lines)<=3]; cards=cards if len(cards)>=3 else []; IR=[e.region for e in P['els'] if e.kind=='item' and e.region is not None and e.region[2]-e.region[0]<.7*1080]; cards=cards+[r for r in IR if r not in cards and sum(abs((r[2]-r[0])-(q[2]-q[0]))<12 and abs((r[3]-r[1])-(q[3]-q[1]))<12 for q in IR)>=3]   # menu cards are not the basket
        QT=lambda t:re.search(r'[x×X]\s*\d{1,2}(?!\d)|(?<!\d)\d{1,2}\s*(개|잔|건)|수량|담은|담긴|합계|총',PRICE.sub('',t))
        cards=[c for c in cards if not any(e.region is c and QT(e.text) and sum(abs((c[2]-c[0])-(q[2]-q[0]))<12 and abs((c[3]-c[1])-(q[3]-q[1]))<12 for q in IR)<3 for e in P['els'])]      # '콜라 x1 2,200원' on a bar of its own is the basket
        if not P['modal']: cards=cards+[e.region for e in P['els'] if e.region is not None and e.kind=='item' and not QT(e.text) and e.region not in cards and any(max(abs(a-b) for a,b in zip(e.region,r))<14 and fuzz.ratio(norm(e.text),t)>=80 for r,t in s.shelf)]      # the cards that stood here when we chose are still the menu, also when only one or two are left on the page
        I=[e for e in P['els'] if e.kind=='item' and e.region is None and e.price is not None and re.search('[가-힣A-Za-z]{2}',PRICE.sub('',e.text)) and not re.search(TOT+'|금액|할인|포인트|부가세|세금|적립|remove|빼기|삭제|수량|tax|vat',norm(e.text))]; nh=lambda e:max(e.lh or [e.box[3]-e.box[1]])      # and neither are the rows or columns of a menu without visible cards: three or more products of one look, in line with each other
        cards=cards+[e.box for e in I if sum(f is not e and .8<nh(f)/nh(e)<1.25 and (abs(f.box[0]-e.box[0])<14 or abs((f.box[0]+f.box[2])/2-(e.box[0]+e.box[2])/2)<14 or abs(f.box[1]-e.box[1])<14) and name_score(g.base,f.text)<.8 for f in I)>=2]
        L=sorted((l for l in P['lines'] if not l.get('hid') and not any(c[0]<=(l['box'][0]+l['box'][2])/2<=c[2] and c[1]<=(l['box'][1]+l['box'][3])/2<=c[3] for c in cards)),key=lambda l:(l['box'][1]+l['box'][3])/2); hit=[]
        for l in L:
            if s._cart_name(l['text'])>=.84: hit.append(l)
        if not hit:      # a long name written on two lines in the basket
            for a in L:
                for b in L:
                    ha,hb=a['box'][3]-a['box'][1],b['box'][3]-b['box'][1]
                    if b is not a and .75<ha/hb<1.33 and -.4*ha<b['box'][1]-a['box'][3]<.6*ha and b['box'][1]>a['box'][1]+.4*ha and abs(a['box'][0]-b['box'][0])<.5*ha and s._cart_name(a['text']+b['text'])>=.84: hit.append(dict(a,text=a['text']+' '+b['text'],box=[min(a['box'][0],b['box'][0]),a['box'][1],max(a['box'][2],b['box'][2]),b['box'][3]]))
        few=sum(e.kind=='item' and e.price is not None for e in P['els'])<=3
        if not hit: return None
        price=(s.price or 0)+s.add; best=None
        for h in hit:
            hh=h['box'][3]-h['box'][1]; y=(h['box'][1]+h['box'][3])/2; two=h if not any(h is l for l in L) else None; pd=[(l['box'][1]+l['box'][3])/2-y for l in L if PRICE.search(l['text'])]; lo=min([d for d in pd if d>-1.2*hh] or [9e9]); lim=2.9*hh if lo<2.9*hh else min(lo+.5*hh,4.6*hh)      # name, choices, then the price: up to three lines down
            near=[l for l in L if -1.2*hh<(l['box'][1]+l['box'][3])/2-y<lim and (l is h or s._cart_name(l['text'])<.84) and not re.search('합계|총|결제|할인|주문금액|total',norm(l['text']))]+([two] if two else []); t=' '.join(l['text'] for l in near); tw=temp_words(t.replace(g.base,'')) or (temp_words(h['text']) if temp_words(g.base) else set()); pr=[int(re.sub(r'[,.]','',m)) for l in near for m in PRICE.findall(l['text'])]
            t_=re.sub(r'\s*'.join(map(re.escape,re.sub(r'\s','',g.base))),' ',t) if re.search(r'\d',g.base) else t      # '치킨너겟 6개' is a name, not six orders
            if g.size_label and re.search(r'\d',g.size_label): t_=re.sub(r'(?<!\d)'+r'\s*'.join(map(re.escape,re.sub(r'\s','',g.size_label))),' ',t_,count=1)      # the chosen size is called '2개': that is the size, not two orders
            q=[int(v) for m in re.findall(r'(?<!\d)(\d{1,2})\s*개|[x×X]\s*(\d{1,2})(?!\d|[,.]\d)|수량\s*:?\s*(\d{1,2})(?!\d|[,.]\d)',t_) for v in m if v]+[int(l['text']) for l in near if re.fullmatch(r'\s*\d{1,2}\s*',l['text']) and int(l['text']) and not(g.size_label and norm(l['text'])==norm(g.size_label))]      # a bare 0 is an extra price, never a number of cups
            bad=[]; dc='디카페인' in norm(t) or 'decaf' in norm(t)
            if dc and '디카페인' not in norm(g.base): bad.append('디카페인입니다')
            if any(v!=1 for v in q) and not(s.price and price in pr and s.total(P) and set(s.total(P))=={price}): bad.append('수량이 다릅니다')      # if the line and the total both show the price of one, a digit read as 7 was a 1
            if g.temp and tw and g.temp not in tw: bad.append('온도가 다릅니다')
            ok_t=(not g.temp) or tw=={g.temp}; ok_z=(not g.size) or any(s._same_size(l['text']) for l in near); ok_p=price in pr if s.price else bool(pr); ok_z=ok_z or s._code(near,ok_p); sc=ok_t+ok_z+ok_p-2*len(bad)
            if best is None or sc>best[0]: best=(sc,bad,ok_t,ok_z,ok_p,t,pr)
        tot=s.amounts(P); s.vd=best[:6]
        if best[1] and few and s.phase=='checkout': return best[1][0]
        if best[0]==3 and few and tot and s.price and price not in tot: return '금액이 다릅니다'
        if best[0]==3: s.line_price=best[6]
        return 'ok' if best[0]==3 else ('doubt' if best[1] else 'partial')
    def _added(s,P):
        """Does the screen show that exactly our item is in the basket now? Either a basket line with name, choices, price and a count of 1, or a bar that says one item for exactly our price. What was ordered is still checked later, before paying."""
        one=r'(?<![\d,.])1(?![\d,.])'
        if s.verify(P)=='ok' and re.search(one,s.vd[5]): return True
        L=[l for l in P['lines'] if not l.get('hid')]; h=lambda l:l['box'][3]-l['box'][1]; y=lambda l:(l['box'][1]+l['box'][3])/2; v=s.price+s.add
        C=[l for l in L if re.fullmatch(r'\D{0,8}'+one+r'\s*(개|깨|게|건|잔|items?)?\D{0,6}',PRICE.sub('',l['text']).strip()) and re.search('개|깨|건|담|items?|수량|합계',l['text'])]
        return any((abs(y(a)-y(b))<2.5*max(h(a),h(b)) and abs(a['box'][0]-b['box'][0])<360 or abs(y(a)-y(b))<.6*max(h(a),h(b))) and v in [int(re.sub(r'[,.]','',m)) for m in PRICE.findall(b['text'])] for a in C for b in L)
    def _cart_name(s,t):
        n=re.sub(r'(?<!\d)\d{1,2}\s*개|[x×X]\s*\d{1,2}(?!\d)|^\s*\d{1,2}\s*[.)]\s*|^.{0,8}[:：]\s*','',PRICE.sub('',t)); v=name_score(s.g.base,n)
        if v<.84 and re.search(r'\d\s*개',s.g.base): v=max(v,name_score(s.g.base,PRICE.sub('',t)))
        if v<.84: v=max([v]+[name_score(s.g.base,x) for x in halves(n)])      # 'Filter Coffee 필터커피'
        if v<.84 and s.alias: v=name_score(s.alias,n)
        if v>=.84: return v
        for x in (n,re.sub(r'\([^)]*\)|\[[^\]]*\]','',n)):      # '통감자구이 컵(M)', '미숫가루 차가운 것(ICE)': the name, then only words of the choices we know
            for m in re.finditer(r'[\s/·,|(\[]+',x):
                a,b=x[:m.start()],x[m.end():].strip(' )]'); b=b+')' if b.count('(')>b.count(')') else b
                if norm(b) and name_score(s.g.base,a)>=.84 and (temp_phrase(b) or temp_phrase(re.sub(r'\([^)]*\)','',b)) and temp_words(b)==temp_phrase(re.sub(r'\([^)]*\)','',b)) or s.g.size_label and size_match(s.g.size_label,s.g.size,b)>=.9): return name_score(s.g.base,a)
        n=re.sub(r'\([^)]*\)|\[[^\]]*\]','',n); toks=[q for q in re.split(r'[\s/·,|:+\-]+',n) if q and not (temp_words(q) and len(norm(q))<=5) and not size_like(q) and not (s.g.size_label and size_match(s.g.size_label,s.g.size,q)>=.9)]
        v=name_score(s.g.base,''.join(toks))
        if v<.84:      # '인절미 라떼·따뜻하게(HOT), 큰 잔(L) x 1': one part is the name and every other part is a choice we know
            ps=[q for q in re.split(r'\s*[·,/|+]\s*',n) if norm(q)]; k=[q for q in ps if name_score(s.g.base,q)>=.84]
            if len(k)==1 and len(ps)>=2 and all(q is k[0] or only_temp(q) or size_like(q) or norm(q)==norm(s.g.size_label or '-') for q in ps): v=name_score(s.g.base,k[0])
        return v
    def total(s,P):
        """Amounts next to words like 합계 or 총 결제금액."""
        o=[]
        for l in P['lines']:
            if not l.get('hid') and re.search(TOT,norm(l['text'])) and not re.search('할인|수량',l['text']):
                h=l['box'][3]-l['box'][1]; y=(l['box'][1]+l['box'][3])/2; o+=[int(re.sub(r'[,.]','',m)) for q in P['lines'] if not q.get('hid') and abs((q['box'][1]+q['box'][3])/2-y)<.8*h for m in PRICE.findall(q['text'])] or [int(re.sub(r'[,.]','',m)) for q in P['lines'] if not q.get('hid') and .8*h<=(q['box'][1]+q['box'][3])/2-y<2.8*h and q['reg'] is not None and l['reg'] is not None and all(abs(u-v)<8 for u,v in zip(q['reg'],l['reg'])) and l['reg'][3]-l['reg'][1]<.4*1920 for m in PRICE.findall(q['text'])]      # the amount can stand on the next line of the same panel
        return o
    def amounts(s,P):
        """Every amount to pay on this screen: labelled totals and the amount on the pay button."""
        big=[]
        if s.phase=='checkout' and (s._r(P,'pay','start','cart') or len(s._r(P,'card','easy'))>=2) and not s.total(P):      # no word such as 합계: the one amount written clearly larger than all others is the amount to pay
            q=sorted(((l['box'][3]-l['box'][1],int(re.sub(r'[,.]','',m))) for l in P['lines'] if not l.get('hid') for m in PRICE.findall(l['text'])),reverse=True)
            if q and (len(q)==1 or q[0][0]>1.2*q[1][0]): big=[q[0][1]]
        return big+s.total(P)+[e.price for e in s._r(P,'pay')+[e for e in s._r(P,'start') if '주문' in norm(e.text)] if e.price]
def _alike(a,b): return len(a&b)>=.7*max(1,len(a|b))
def am_pos(a): return any(v>0 for v in a)
def _szclass(n):
    for k,ws in (('S',('small','s','스몰','작은','작은컵','톨','tall','숏','short')),('M',('medium','m','미디엄','중간','보통')),('R',('레귤러','regular','r','기본','기본사이즈')),('L',('large','l','라지','큰','큰컵','그란데','grande','라지사이즈')),('XL',('벤티','venti','점보','빅','xl'))):
        if n in ws: return k
    return None
