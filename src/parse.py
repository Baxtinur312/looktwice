"""Turns an unseen kiosk picture into buttons with roles. No layout templates, no per-kiosk training."""
import re,numpy as np,cv2
from rapidfuzz import fuzz
PRICE=re.compile(r'(?<![\d])[+＋]?\s*[₩\\]?\s*(\d{1,3}(?:[,.]\d{3})+|\d{3,6})(?!\d|\s*(?:ml|mg|g|kcal|cc|oz)\b)\s*원?',re.I)
def jamo(t):
    o=[]
    for c in t:
        k=ord(c)-0xAC00; o.append(c if not 0<=k<11172 else chr(0x1100+k//588)+chr(0x1161+(k%588)//28)+(chr(0x11A7+k%28) if k%28 else ''))
    return ''.join(o)
def norm(t): return re.sub(r'[\s·\.\,\-_/\(\)\[\]!~?:]+','',t).lower()
LEX=dict(
 togo=['포장할게요','포장해갈게요','가져갈게요','가져갈래요','포장','테이크아웃','가져가기','포장하기','takeout','togo','takeaway','포장주문'],
 here=['매장에서먹을게요','매장에서먹고갈게요','먹고갈게요','매장식사','매장','먹고가기','매장이용','드시고가기','매장에서','매장주문','eatin','forhere','dinein','매장에서먹기'],
 start=['주문하기','주문시작','시작하기','화면을터치','터치하여주문','터치해주세요','주문시작하기','start','order'],
 add=['장바구니에넣기','장바구니에추가','주문내역에추가','담기','addtocart','addtoorder','장바구니담기','주문담기','선택완료','옵션선택완료','메뉴담기','장바구니에담기','담기완료','주문에추가','주문에담기','카트에담기','담아주세요','선택한메뉴담기','주문추가','메뉴추가','이대로담기','주문서에담기'],
 accept=['추가하기','추가','네추가할게요','좋아요','추가할게요','함께주문하기','적립하기','적립','변경하기','업그레이드','세트로변경'],
 next=['확인','완료','다음','다음단계','다음으로','선택완료하기','확인했습니다','네확인했어요','next','continue','confirm','알겠습니다','ok','계속진행','다음으로진행'],
 yes=['예','네','yes'], no=['아니요','아니오','no'],
 pay=['맞아요','네맞아요','맞습니다','네맞습니다','맞아요주문할게요','이대로결제','이대로결제하기','이대로결제할게요','이대로주문할게요','결제하기','pay','paynow','checkout','payment','결제','주문하기','주문완료','주문결제','결제하러가기','계산하기','주문확인','바로결제','결제하러가기','결제진행','결제하기>','주문서확인','주문서보기','결제단계로','결제로이동','결제할게요','주문완료하기','주문내역확인','결제수단선택'],
 card=['카드결제','card','creditcard','cardpayment','신용카드','카드','신용체크카드','체크카드','신용카드결제','ic카드','카드로결제'],
 easy=['간편결제','삼성페이','카카오페이','네이버페이','모바일결제','qr결제','애플페이'],
 decline=['패스','패스하기','pass','넘길게요','괜찮아요','닫기','취소','아니요괜찮아요','아니요괜찮습니다','괜찮습니다','사양할게요','필요없음','추가하지않음','추가하지않기','추가없이진행','추가없이계속','추가없이주문','이대로주문','선택하지않음','적립하지않음','적립하지않기','적립없이결제','적립없이진행','회원아님','비회원','비회원주문','건너뛰고결제','오늘은괜찮아요','그냥진행','그냥진행하기','담지않기','안함','아니요그냥주문','다음에','다음에할게요','안할래요','오늘하루보지않기','건너뛰기','선택안함','그냥주문','필요없어요','nothanks','skip','close','x','×','✕','나중에','그대로주문','추가안함','안함','적립안함','적립안할래요','그냥결제'],
 keep=['이어가기','주문이어가기','계속하기','계속이용','계속이용하기','네계속할게요','네계속','예계속','주문계속하기','계속주문할게요','이어서주문','이어서하기','시간연장하기','더이용하기','계속주문','계속','주문계속','계속주문하기','네계속할게요','더주문하기','연장하기','시간연장'],
 back=['다시볼게요','다시볼래요','다시보기','다시확인','다시확인할게요','다시고를게요','다시고르기','고칠게요','고칠래요','수정','수정하기','수정할게요','틀려요','그만두기','이전','이전으로','뒤로','뒤로가기','돌아가기','이전화면','메뉴로','메뉴로돌아가기','<'],
 home=['종료','주문종료','나가기','처음으로','처음','홈','home','첫화면','처음화면','처음화면으로'],
 clear=['전체삭제','전체취소','비우기','모두삭제','장바구니비우기','삭제'],
 more=['다음페이지','더보기','다음메뉴','>','▶','›','→','다음>','더보기∨','▼','∨','⌄','아래로'],
 prev=['▲','∧','위로','이전페이지','◀','‹','←'],
 cart=['vieworder','reviewmyorder','vieworderdetails','revieworder','seeorder','myorder','viewbag','viewmycart','주문서볼게요','장바구니볼게요','담은메뉴볼게요','주문서보기','담은메뉴확인','bag','cart','mybag','viewcart','장바구니','주문내역','장바구니보기','주문내역보기','담은메뉴','담은메뉴보기'],
 hot=['hot','핫','따뜻한','따뜻하게','뜨거운','따뜻한음료','뜨겁게'], ice=['ice','iced','아이스','차가운','시원한','차갑게','시원하게','차가운음료'],
 sold=['품절','soldout','준비중','일시품절','매진'],
 plus=['+','＋','더하기','늘리기'], minus=['빼기','줄이기','-','−','–','—','一','ㅡ'])
SIZE={'S':['small','s','스몰','작은','작은컵','톨','tall','레귤러','regular','r','기본','보통','기본사이즈','m','미디엄'],'L':['large','l','라지','큰','큰컵','그란데','grande','벤티','venti','점보','빅','라지사이즈','크게','대','대형','xl']}
def halves(t):
    """'Large 라지' or 'Start over 처음부터': the same words in two languages. Each half is also looked at alone."""
    a=' '.join(re.findall(r"[A-Za-z][A-Za-z'’.,-]*",t)); b=' '.join(re.findall('[가-힣]+',t)); return [a,b] if len(re.sub('[^A-Za-z]','',a))>=3 and len(b)>=2 and not re.search(r'[A-Za-z].*[가-힣].*[A-Za-z]|[가-힣].*[A-Za-z].*[가-힣]',t) else []
_G='(하기|할게요|할래요|합니다|하겠습니다|해주세요|하러가기|하러갈게요|진행|진행하기)?'
_GO='(가기|갈게요|갈래요|가요|갑니다|가져가기|이동|이동하기|나가기)'; _EAT='(먹|드실|드시|드세|취식|즐기|즐길|마시|마실|이용|식사)'
WIDE=[('sold',r'.*(품절|(?<![구판])매진(?!행)|완판|솔드아웃|soldout|outofstock|재고없|재고부족|재고소진|재료소진|소진완료|소진되|주문불가|구매불가|선택불가|주문할수없|재입고|판매종료|판매가종료|판매가끝|판매시간이아|다떨어|다나갔|모두팔|수량이없|수량마감|수량0개|준비중입|재료없음|재료가다|조기마감|금일소진).*'),
 ('add',r'(이대로|그대로)?(주문|선택)?(목록|내역|서)?에?(한개|1개)?(추가하기|넣기|담기완료|담기addtocart)|메뉴담기완료|선택(한)?메뉴추가(하기)?'),
 ('here',r'(가게|매장|실내|홀|식당|휴게소)?(안|내|실내|홀|테이블|자리|좌석|매장|가게|식당|휴게소)(에서|에앉아서|에앉아)'+_EAT+'.{0,8}|(식사하고|먹고|드시고|앉아서|접시에담아먹고)'+'(가실분|가실게요|갈게요|가기|갈래요|가요|먹기|먹을게요)|실내(이용|식사)'),
 ('togo',r'(일회용(컵|기|용기|봉투)|봉투|상자|용기|박스|종이봉투)(에|로)?(담아|포장|넣어|싸)(서)?'+_GO+'?|일회용컵매장밖에서이용|(외부|버스|기차|이동중|야외|공원|길|밖)(에서|에)?(이용|가져가서)?'+_EAT+'.{0,6}|외부이용|걸으면서먹.{1,5}'),
 ('start',r'.{0,10}(주문|구매|발권|선택|고르기|이용|메뉴고르기)(을|를)?시작(하기|할게요|할래요|합니다)?|시작(할게요|할래요|합니다|하기)'),
 ('easy',r'앱카드.{0,8}|(kakao|naver|samsung|apple|google|mobile|qr|zero|lg|toss)pay|payco|nfc결제|(토스|페이코|제로페이|카카오|네이버|삼성|애플)(로|페이로)?(결제|결제하기)|모바일식권|(휴대폰|핸드폰|스마트폰)(으로)?(낼게요|낼래요|계산할게요)'),
 ('card',r'카드(로)?(지불|긁기|낼게요|결제creditdebit)(하기)?|(debit|credit)card|creditdebit(card)?'),
 ('home',r'(처음|첫화면|메인|메인화면|대기화면|초기화면|시작|시작화면)(으로)?(돌아가기|돌아갈게요|복귀|이동|가기|갈게요)|(메인|메인화면|대기화면)으로|(주문|이용|발권)(을)?(중지|마치기|마칩니다|그만하기|종료|종료하기)|(주문)?(처음부터|새로|다시)(다시)?(시작|시작하기|시작할게요|시작할래요)|restart|startover|cancelorder.{0,6}'),
 ('clear',r'(장바구니|주문목록|주문내역|선택|담은|카트|쟁반|접시|이)(항목|상품|메뉴|음식|것)?(을|를|에서)?(모두|전체|전부|다|싹)?(초기화|지우기|삭제|삭제하기|비우기|빼기|치우기|내려놓기)|emptycart'),
 ('back',r'(이전|직전)(선택|설정|질문|화면|단계)(으로|로)?(복귀|수정|돌아가기)?|(사이즈|옵션|온도|결제수단|맛|수량|토핑)다시(고르기|선택하기|선택|고를게요)|previousstep|.{0,8}(뒤로|되돌아가기)|메뉴(판|화면|목록|선택)?(으로|로)?(복귀|돌아가기|둘러보기|보러가기|구경하기|추가선택|돌아가더담기)?(?<!메뉴)(?<!메뉴판)(?<!메뉴목록)(?<!메뉴화면)(?<!메뉴선택)|메뉴판보기|상품목록으로|(추가|더|또)(주문하기|고르기|주문)|(추가)?(상품|주문|메뉴)(추가하러|보러|담으러|더구경하러)가기|상품더구경하기|moreorder.{0,6}'),
 ('next',r'(선택|옵션|수량|맛|사이즈|토핑|온도)(사항|한옵션)?(확정|적용)(하기)?|적용하기|적용|이(옵션|맛|사이즈|구성)(으로|로)(진행|할게요|주문|선택)(하기)?|단계완료|(옵션|맛|토핑|사이즈|메뉴)?다(골랐|했|선택했|정했)(어요|습니다)|다음(순서|질문|옵션|선택)(으로|선택)?|다음next|선택을마칩니다|입력내용확인|(첫번째|두번째|세번째)?(맛|토핑|소스|재료)(고르기|선택하기)'),
 ('cart',r'(지금까지|내가|내)?(선택한|담은|담긴|고른|주문한|선택|주문|구매)(메뉴|상품|음식|내역|목록|빵|것|거)?(을|를)?(\d+개)?(모두|모아|펼쳐)?(보기|보러가기|펼치기|펼쳐보기|열어보기|모아보기)|(쟁반|접시|바구니)보기|(장바구니|카트)불러오기|내주문(확인|보기)(하기)?|총\d+개담음보기|상품목록보기장바구니\d+개'),
 ('pay',r'(총|이금액으로|담은메뉴|담은상품|장바구니|\d+개상품|한번에|모두)(결제|계산)(하기|할게요)?|(결제|계산)(할방법선택|창열기|를시작합니다|부탁해요|시작하기)|proceedtopayment|order&?pay|지불(하기|할게요)|돈내러가기|식권구매(하기)?|구매(하기|할게요)'),
 ('decline',r'(이번엔|이번에는|그냥|지금은)?(생략|건너뛰|패스)(하기|할게요|할래요|합니다|하겠습니다|기|해주세요|하고진행|하고결제)?'),
 ('decline',r'(종이|현금)?(영수증|알림|문자|빨대|수저|포크|물티슈|봉투|쇼핑백)(은|는|을|를)?(안|미|빼|생략|없이|말고|필요없).{0,8}|.{1,8}(생략|거절)(하기|할게요)?|(이번엔|이번에는|이번은)(패스|안|괜찮).{0,6}|다음기회에|사양합니다|(할인|쿠폰|적립|회원)(이|은)?(없음|없어요|없습니다|아니에요|아닙니다)|단품(만|으로)(주문|할게요|주세요)?.{0,3}|.{1,6}추가없이'),
 ('more',r'(오른쪽|아래쪽|뒤쪽|다음)(메뉴|상품|음식)?(\d{1,2}개)?(보기|넘기기)?(?<!다음)(?<!오른쪽)|다음\d{1,2}개(상품|메뉴)?|(메뉴판|한장|옆으로|오른쪽으로|뒷장으로)(넘기기|넘겨보기)|pagedown|moreitems|(상품|메뉴)더불러오기'),
 ('prev',r'(왼쪽|위쪽|앞쪽|앞의|앞에나온|위에있는|이전)(\d{1,2}개)?(메뉴|상품|음식)?(\d{1,2}개)?(보기|넘기기)(?<!이전보기)|이전\d{1,2}개|한장앞으로|앞장으로(넘기기)?|왼쪽으로넘기기|첫장으로|pageup'),
 ('keep',r'(\d{1,2}(초|분))?더(사용|쓰기|있을게요|기다려주세요).{0,3}|\d{1,2}(초|분)더|(현재)?주문이어가기|자동종료막기|주문시간더받기|계속쓰기|아직.{1,10}|종료취소.{0,6}|지금화면에서계속|.{0,5}stillhere|생각중이에요|장바구니유지.{0,6}|keepordering|continue(ordering|order)|더볼게요.{0,8}|계속진행중이에요'),
 ('accept',r'(네|예|좋아요|응)(?!.{0,3}(계속|확인|맞|결제|주문|알겠|괜찮|아니)).{2,12}(주세요|할게요|할래요|해요|하기|받을게요|추가)'),('decline',r'.{1,8}(바꾸|변경하|추가하|업그레이드하)지(않|마).{0,6}'),('page',r'.*페이지.*'),(None,r'.*(페이스트리|페이스츄리|페스츄리).*'),
 ('togo',r'(매장)?(밖에서|외에서|외|나가서|차에서|차안에서|집에서|집에가서|사무실에서|회사에서)(먹|드실|드시|취식|즐기|마시|마실).{0,6}'),
 ('accept',r'(네|예)?세트로(먹을|할|바꿀|바꾸(?!지)|주세요).{0,5}'),
 ('decline',r'(아니요|아니오)?(그냥)?추가(는|주문)?(안|않|없).{0,8}|(창|안내|이창|광고)?닫(기|을게요|아주세요|을래요|습니다)|(이|이번)?(제안|할인|행사)(은|는)?(안|괜찮|필요없).{0,8}'),
 ('keep',r'.{0,6}(종료|초기화|취소|처음으로가)(하)?지(않|마).{0,12}|(아니요|아니오)?(끝내지|나가지)(않|마).{0,8}'),
 ('prev',r'(위로|위쪽|앞)(더)?(보기|보여주세요|넘기기)|.{0,2}(이전|앞)(메뉴|상품|목록|음식|제품|화면목록)(더)?(보기|보여주세요|으로|로)?'),
 ('more',r'(메뉴|상품|음식|제품|목록)?(\d{1,2}개)?(더보기|더보여주세요|더볼게요|더보여줘요)|(이어서|계속|아래로|아래|밑으로|옆으로|오른쪽)(\d{1,2}개)?(더)?(보기|볼게요|넘기기|보여주세요)|(다음|뒤|뒤쪽)(메뉴|상품|목록|음식|제품|쪽)?(더)?(보기|보여주세요|넘기기|넘겨보기)|(메뉴|상품|음식|제품)\d{1,2}개더보기'),
 ('back',r'(앞|전|직전|바로앞|이전|한)(단계|화면)(로|으로)?(가기|갈게요|돌아가기|돌아갈게요|이동)?|(다른|딴)(메뉴|상품|음식|음료|제품)(도|를|을)?(더)?(보기|볼게요|고르기|담기|고를게요|담을게요|보러가기|고르러가기|둘러보기|추가|추가하기|추가할게요)|(메뉴|상품|음식|음료|주문|하나)(를|을)?더(담기|담을게요|담을래요|고르기|고를게요|고르러가기|주문하기|주문할게요|하기|할게요|추가하기|시킬게요|시키기|담으러가기|둘러보기|볼게요)|추가(메뉴|로)(선택하러가기|고르러가기|주문하기|주문하러가기|고르기|담기)'),
 ('home',r'(이제)?(그만할게요|그만할래요|그만둘게요|그만둘래요)|주문(을)?(안할래요|안할게요|취소|취소하기|취소할게요|끝내고나가기|그만하기|그만할게요|그만두기|종료하기|종료할게요)|.{0,6}나가기'),
 ('staff',r'.{0,6}(직원|점원|안내원|도우미|도움|스태프|관리자)(을|를|이|에게|께|의)?(호출|부르|불러|요청|필요|문의|찾|받|도움|연결|주세요).{0,6}'),
 ('sold',r'.{0,6}(품절|(?<![구판])매진(?!행)|소진|다팔렸|다나갔|판매끝)(됐|되었|이에|입니|이요|되어|됨|임|이라)?(어요|습니다|에요|다|요)?'),
 ('cart',r'(장바구니|바구니|카트|주문서|주문표|주문내역|담은메뉴|담은것)(로|으로)?(가기|넘어가기|이동|이동하기|갈게요|보러가기|열기|열어보기|펼치기|볼게요|확인할게요)'),
 ('pay',r'(결제|계산)(로|으로|단계로|화면으로|창으로|하러)?(넘어가기|넘어갈게요|이동|이동하기|가기|갈게요|계속|계속하기|시작|시작하기|이어가기|이어서하기)'),
 ('next',r'(다음|다음단계|다음화면|옵션|수량|사이즈|온도|맛)(단계)?(로|으로)(넘어가기|넘어갈게요|이동|이동하기|가기|갈게요)'),
 ('card',r'(신용|체크|신용체크|ic|실물)?카드(를)?(넣고|꽂고|대고|긁고|넣어|꽂아)(서)?(결제|계산)'+_G)]
def wide(n):
    """Families of wording that the short list above would confuse with something else: '다음 페이지' is not 페이 (mobile pay), '닫아 주세요' is not 담아 주세요."""
    if not 2<=len(n)<=24: return None
    m=re.sub(r'[^0-9a-z가-힣]+$|^[^0-9a-z가-힣]+','',n)
    for r,x in WIDE:
        if re.fullmatch(x,m):
            if r!='sold' and len(m)>18: continue
            if r=='page' and re.search('결제|계산',m): return 'pay',1.
            if r=='page': return ('prev' if re.search('이전|앞|위|첫|왼|prev|전페이지',m) else 'more'),1.
            return r,(1. if r else 0.)
    return None
def role_of(t):
    if re.search('파이|pie',norm(t)): return (None,0.)      # 애플파이 (a pie) is one letter from 애플페이 (Apple Pay)
    """Exact normalised match first, then a careful fuzzy match for OCR slips. Returns (role, score)."""
    n=norm(PRICE.sub('',t)) or norm(t)
    if re.fullmatch('(오늘은?|지금은?|죄송해요|아쉽지만)?(다|모두)?(나갔|팔렸|떨어졌|소진됐|소진되었|끝났|없)(어요|습니다|네요)|재료소진|판매종료|판매완료|판매중지|(오늘|금일)?(판매)?마감',n): return 'sold',1.
    if t.strip() in LEX['plus']: return 'plus',1.
    if t.strip() in LEX['minus']: return 'minus',1.
    if re.fullmatch(r'다음[^가-힣]{0,2}|[^가-힣]{0,1}다음[>▶›→]?',n) or re.fullmatch(r'[>▶›→▼∨]+',n): return ('more' if len(n)>2 or '다' not in n else 'next'),1.
    if re.fullmatch(r'[^가-힣]{0,2}이전[^가-힣]{0,1}|[<◀‹←▲∧]+',n): return 'prev' if len(n)>2 or '이' not in n else 'back',1.
    if re.fullmatch(r'(장바구니|담은메뉴|주문표|주문서|바구니|bag|cart|mybag|mycart|주문내역)(보기|확인|확인하기|열기|가기)?[\(]?\d+(개|건)?\)?',n): return 'cart',1.
    if re.fullmatch('(이용|매장|주문|메뉴|알레르기|알러지|영양|원산지|사용|전체)?(안내|안내문|공지|공지사항|알림|소식|도움말|도움|이용방법|사용방법|사용법|이용법|정보)(보기|사항)?|help|info|notice',n): return 'staff',1.      # opens a page to read; never part of an order
    if re.fullmatch('(네|예)?(계속|이어서)(주문)?(합니다|할게요|하겠습니다|할래요|하기|해요)',n): return 'keep',1.
    w=wide(n)
    if w is not None: return w
    best=(None,0.); J=jamo(n)
    for r,ws in LEX.items():
        if r in('plus','minus'): continue
        for w in ws:
            if n==w: return r,1.
            if len(w)>=3 and len(n)>=3 and abs(len(n)-len(w))<=1:   # one slipped letter part, not a different word
                s=fuzz.ratio(J,jamo(w))/100
                if s>=.87 and s>best[1]: best=(r,s*.98)
    return best
def price_of(t):
    z=re.search(r'\d{1,3}[,.]\d{3}\s*원?[\s→>▶]*(\d{1,3}[,.]\d{3})\s*원',t)      # crossed-out old price, then the real one
    if z: return int(re.sub(r'[,.]','',z.group(1)))
    m=PRICE.search(t)
    if not m: return None
    v=int(re.sub(r'[,.]','',m.group(1))); return v if ('원' in t or ',' in m.group(1) or '₩' in t or re.search(r'[+＋]\s*\d{3}',t)) and 0<=v<1000000 else None
from sem import sem_role,contrast
SEM=True
def plusp(ls): return any(re.search(r'(?<!\d)[+＋]\s*[₩\\]?\s*\d[\d,.]+',l['text']) for l in ls)
class El:
    __slots__=('text','lines','box','safe','role','price','kind','conf','bg','region','active','extra','sold','rs','lh','hidden','title','mean','sem','adds')
    def __init__(s,**k): [setattr(s,a,k.get(a)) for a in s.__slots__]
    @property
    def c(s): b=s.safe or s.box; return np.array([(b[0]+b[2])/2,(b[1]+b[3])/2])
    def __repr__(s): return f'<{s.kind}:{s.role} {s.text!r} {s.price} {[int(v) for v in s.box]}>'
TAGS={'추천','인기','best','new','신메뉴','신상','hot','ice','iced','icedonly','iceonly','hotonly','핫','아이스','시즌','한정','할인','이벤트','품절','일시품절','대표','베스트','md추천','1위'}
def _region(img,g,box,W,H):
    """Grow from the label's own background until an edge. Gives the visible button or card."""
    x0,y0,x1,y1=[int(round(v)) for v in box]; m=np.zeros((H+2,W+2),np.uint8); px=max(3,int((y1-y0)*.18)); seeds=[(x0-px,(y0+y1)//2),(x1+px,(y0+y1)//2),((x0+x1)//2,y0-px),((x0+x1)//2,y1+px)]; best=None
    for sx,sy in seeds:
        if not(0<=sx<W and 0<=sy<H): continue
        m[:]=0; n,_,_,r=cv2.floodFill(img.copy() if False else img,m,(sx,sy),0,(3,3,3),(3,3,3),4|cv2.FLOODFILL_MASK_ONLY|(255<<8))
        rx,ry,rw,rh=r
        if n<30: continue
        cov=(rx<=x0+2 and ry<=y0+4 and rx+rw>=x1-2 and ry+rh>=y1-4)
        if not cov: continue
        A=rw*rh
        if best is None or A<best[0]: best=(A,(rx,ry,rx+rw,ry+rh),n/A)
    if best is None or best[0]>.16*W*H:      # a soft colour gradient let the fill run out of the card: try again with a fixed colour range
        for sx,sy in seeds:
            if not(0<=sx<W and 0<=sy<H): continue
            m[:]=0; n,_,_,(rx,ry,rw,rh)=cv2.floodFill(img,m,(sx,sy),0,(5,5,5),(5,5,5),4|cv2.FLOODFILL_MASK_ONLY|cv2.FLOODFILL_FIXED_RANGE|(255<<8)); A=rw*rh
            if n>=30 and rx<=x0+2 and ry<=y0+4 and rx+rw>=x1-2 and ry+rh>=y1-4 and A<.16*W*H and n/A>.6 and (best is None or A<best[0]): best=(A,(rx,ry,rx+rw,ry+rh),n/A)
    if best is not None:      # a very pale button on a white panel: the fill crept over its soft edge. Believed only if the colour really steps on all four sides
        for sx,sy in seeds:
            if not(0<=sx<W and 0<=sy<H): continue
            m[:]=0; n,_,_,(rx,ry,rw,rh)=cv2.floodFill(img,m,(sx,sy),0,(4,4,4),(4,4,4),4|cv2.FLOODFILL_MASK_ONLY|cv2.FLOODFILL_FIXED_RANGE|(255<<8)); A=rw*rh
            if n>=30 and A<.6*best[0] and n/A>.6 and rx<=x0+2 and ry<=y0+4 and rx+rw>=x1-2 and ry+rh>=y1-4 and rh>1.3*(y1-y0) and _steps(img,rx,ry,rx+rw,ry+rh): best=(A,(rx,ry,rx+rw,ry+rh),n/A)
    return best
def _steps(img,x0,y0,x1,y1,d=5,least=6):
    """Is there a clear step in colour across each side of this rectangle? A slow gradient has none."""
    H,W=img.shape[:2]; k=max(3,(x1-x0)//4); q=max(3,(y1-y0)//4); med=lambda a:np.median(a.reshape(-1,3).astype(np.float32),0)
    if x0<d+2 or y0<d+2 or x1>W-d-2 or y1>H-d-2: return False
    P=[(img[y0+q:y1-q,x0+d:x0+d+3],img[y0+q:y1-q,x0-d-2:x0-d+1]),(img[y0+q:y1-q,x1-d-3:x1-d],img[y0+q:y1-q,x1+d-1:x1+d+2]),(img[y0+3:y0+6,x0+k:x1-k],img[y0-d-2:y0-d+1,x0+k:x1-k]),(img[y1-6:y1-3,x0+k:x1-k],img[y1+d-1:y1+d+2,x0+k:x1-k])]
    return all(a.size and b.size and np.abs(med(a)-med(b)).max()>=least for a,b in P)
def _sign(img,b):
    """A lone + or × is easily confused by the reader, and one adds while the other closes. The strokes decide: a plus has ink on the middle row and column, a cross on the two diagonals. None when unclear."""
    H,W=img.shape[:2]; x0,y0,x1,y1=max(0,int(b[0])-4),max(0,int(b[1])-4),min(W,int(b[2])+4),min(H,int(b[3])+4); g=cv2.cvtColor(img[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY).astype(int)
    if g.size<150: return None
    e=np.concatenate([g[0],g[-1],g[:,0],g[:,-1]]); m=abs(g-int(np.median(e)))
    if m.max()<40: return None
    m=m>.5*m.max(); ys,xs=np.nonzero(m); m=m[ys.min():ys.max()+1,xs.min():xs.max()+1]; h,w=m.shape
    if min(h,w)<10 or not .6<w/h<1.67: return None
    t=np.linspace(.04,.96,40); at=lambda u,v:np.mean([m[int(a*(h-1)+.5),int(c*(w-1)+.5)] for a,c in zip(u,v)]); k=np.full(40,.5); p=min(at(k,t),at(t,k)); d=min(at(t,t),at(t,1-t))
    return '+' if p>.85 and d<.5 else ('×' if d>.8 and p<.5 else None)
def _arrow(img,lines):
    """'1 / 2' with a round or square mark right beside it that has no readable letters: the button for the next page."""
    H,W=img.shape[:2]; o=[]
    for l in lines:
        z=re.fullmatch(r'\s*(\d{1,2})\s*/\s*(\d{1,2})\s*',l['text'])
        if not z or int(z[1])>=int(z[2]): continue
        b=l['box']; h=b[3]-b[1]; y0,y1,x0,x1=int(max(0,b[1]-1.6*h)),int(min(H,b[3]+1.6*h)),int(b[2]+.4*h),int(min(W,b[2]+9*h)); c=img[y0:y1,x0:x1]
        if c.size<900 or any(q is not l and x0<(q['box'][0]+q['box'][2])/2<x1 and y0<(q['box'][1]+q['box'][3])/2<y1 for q in lines): continue
        bg=np.median(np.concatenate([c[:,:max(2,int(.3*h))].reshape(-1,3)]),0); m=(abs(c.astype(int)-bg).max(2)>12).astype('uint8'); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),'uint8')); n,_,st,_=cv2.connectedComponentsWithStats(m)
        s=sorted(q for q in st[1:].tolist() if q[2]>=.4*h and q[3]>=.6*h and .3<q[2]/q[3]<1.8 and q[3]<=4*h and abs(q[1]+q[3]/2-(y1-y0)/2)<.8*h)
        if s: q=s[0]; o.append(dict(text='>',box=[x0+q[0],y0+q[1],x0+q[0]+q[2],y0+q[1]+q[3]],conf=.9,hid=False))
    return o
def _front(V,L,W,H,hi):
    """A window with a coloured title bar on top of a bright body, possibly in front of another window. Everything else on the screen, words included, is dimmed."""
    B=cv2.resize(V,(W//12,H//12),interpolation=cv2.INTER_AREA).astype(np.float32); raw=B>.78*hi; n,_,st,_=cv2.connectedComponentsWithStats(raw.astype(np.uint8),connectivity=4)
    if n<2: return None
    q=st[1+int(np.argmax(st[1:,2]*st[1:,3]))]; x0,y0,x1,y1=[int(v*12) for v in (q[0],q[1],q[0]+q[2],q[1]+q[3])]
    if x1-x0<.4*W or not .05*H<y1-y0<.7*H or raw[q[1]:q[1]+q[3],q[0]:q[0]+q[2]].mean()<.5: return None
    T=[l['reg'] for l in L if l['reg'] is not None and abs(l['reg'][0]-x0)<22 and abs(l['reg'][2]-x1)<22 and abs(l['reg'][3]-y0)<26 and l['reg'][3]-l['reg'][1]<.12*H]
    if not T: return None      # without a title bar the other rules apply
    y0=int(min(r[1] for r in T)); ins=lambda l,m:x0-m<=(l['box'][0]+l['box'][2])/2<=x1+m and y0-m<=(l['box'][1]+l['box'][3])/2<=y1+m
    if sum(ins(l,6) and l['reg'] is not None and l['reg'][2]-l['reg'][0]<.8*(x1-x0) and l['reg'][1]>y0+20 for l in L)<1: return None
    out=np.ones((H,W),bool); out[max(0,y0-20):y1+20,max(0,x0-20):x1+20]=False; o=V[out]
    if o.size<.15*W*H or np.percentile(o[::17],99.3)>.72*hi: return None
    pk=lambda l:float(np.percentile(V[int(l['box'][1]):int(l['box'][3])+1,int(l['box'][0]):int(l['box'][2])+1],98))
    return None if any(not ins(l,14) and pk(l)>.8*hi for l in L) else [x0,y0,x1,y1]
def parse(img,lines,changed=None):
    """img: rectified 1080x1920 BGR. lines: OCR dicts in the same coordinates."""
    H,W=img.shape[:2]; sm=cv2.bilateralFilter(cv2.resize(img,(W//2,H//2),interpolation=cv2.INTER_AREA),5,18,3); h,w=sm.shape[:2]; els=[]
    L=[]
    lines=[{**l,'text':q} for l in lines for q in [re.sub(r'^[ㅇㅁ○◯◎●□■☐☑✓Oo0]\s+(?=[가-힣A-Za-z]{2})','',l['text'].strip())] if q not in('ㅇ','ㅁ','○','◯','◎','●','□','☐','O','o','ㅇㅈ')]      # the circle or box in front of a choice is not a letter
    lines=[{**l,'text':re.sub(r'(?<![\d,.])(\d{1,3}[,.]\d{3})0(?=\s*원)',r'\1',re.sub(r'(?<![A-Za-z])[Ww](?=\s?\d{1,3}(?:[,.]?\d{3}|\d{2})\b)','₩',re.sub(r'(사이즈\s*)ㄴ(?![가-힣ㄱ-ㅣ])',r'\1L',l['text'])))} for l in lines]      # 5,6000원: a comma is always followed by three digits, so the extra 0 is a misread edge of 원
    lines=[{**l,'text':re.sub(r'(?<!\d)(\d{2})\s?0[zZ](?![A-Za-z])',r'\1oz',l['text'])} for l in lines]      # 24oz read as 240z
    lines=[{**l,'text':re.sub(r'(?<![A-Za-z])(ICE|HOT)\s?(XL|[SMLR])(?![A-Za-z])',r'\1 \2',re.sub(r'(\d[,.]?\d{3}\s?원)\s?(부터|~|이상|from)\s*$',r'\1',l['text']))} for l in lines]      # 'ICE · L' whose dot was lost; '2,500원부터' is the lowest price of a product with sizes
    lines=[{**l,'text':re.sub(r'(?<=[가-힣)])\s?(?:[(\[]\s?(?:니|ㄴ|Ｌ)\s?[)\]]|ㄴ(?![ㄱ-ㅎㅏ-ㅣ가-힣]))',' (L)',l['text'])} for l in lines]      # a small L read as the letter ㄴ or 니
    lines=[{**l,'text':_sign(img,l["box"]) or l['text']} if l['text'].strip() in('+','＋','×','x','X','✕','t','十') else l for l in lines]; lines=lines+_arrow(img,lines)
    for l in _thousands(_split_price(_glue(lines))):
        b=[float(np.clip(v,0,(W,H,W,H)[i]-1)) for i,v in enumerate(l['box'])]
        if b[2]-b[0]<6 or b[3]-b[1]<6: continue
        r=_region(sm,None,[v/2 for v in b],w,h); L.append(dict(text=re.sub('레[굴큘쿨귤글률귬][러리]','레귤러',l['text'].strip()),conf=l['conf'],box=b,reg=None if r is None else [v*2 for v in r[1]],h=b[3]-b[1],hid=bool(l.get('hid'))))
    def deco(l):      # '시그니처      >': the small arrow at the end of a tab is a picture on that tab, not the button for the next page
        if not re.fullmatch(r'[>›»→▶〉》❯]',l['text']) or l['reg'] is None: return False
        a=l['reg']; c=((l['box'][0]+l['box'][2])/2,(l['box'][1]+l['box'][3])/2)
        for q in L:
            r=q['reg']
            if q is l or r is None or len(re.findall('[가-힣A-Za-z]',q['text']))<2 or not(r[0]<c[0]<r[2] and r[1]<c[1]<r[3]) or q['box'][2]>l['box'][0]+4: continue
            if abs((q['box'][1]+q['box'][3])/2-c[1])<.6*q['h'] and max(abs(u-v) for u,v in zip(a,r))<14 and r[3]-r[1]<5*q['h']: return True
        return False
    L=[l for l in L if not deco(l)]
    # --- popup: a mid-size panel that is clearly brighter than everything around it
    V=img.max(2); modal=None
    for l in sorted(L,key=lambda l:0 if l['reg'] is None else (l['reg'][2]-l['reg'][0])*(l['reg'][3]-l['reg'][1])):   # smallest first: a popup may sit on top of another window
        r=l['reg']
        if r is None: continue
        A=(r[2]-r[0])*(r[3]-r[1])/(W*H)
        def flank(k):      # a coloured title bar or button row of the same width touching the upper (1) or lower (3) edge
            q={tuple(int(v) for v in x['reg']) for x in L if x['reg'] is not None and abs(x['reg'][4-k]-r[k])<14 and x['reg'][0]>=r[0]-10 and x['reg'][2]<=r[2]+10}; return sum(b[2]-b[0] for b in q)>.9*(r[2]-r[0])
        if not .04<A<.86 or (r[2]-r[0])<.4*W or (r[3]-r[1])<.11*H and not((r[3]-r[1])>.05*H and flank(1) and flank(3)): continue
        if sum(r[0]<=(q['box'][0]+q['box'][2])/2<=r[2] and r[1]<=(q['box'][1]+q['box'][3])/2<=r[3] for q in L)<2: continue
        x0,y0,x1,y1=[int(v) for v in r]; mk=np.ones((H,W),bool); mk[max(0,y0-30):y1+30,max(0,x0-30):x1+30]=False
        o=V[mk]
        if o.size<.1*W*H: continue
        y0,y1=_grow(img,x0,y0,x1,y1)      # a picture on top of the window belongs to it
        for q in sorted((q['reg'] for q in L if q['reg'] is not None and abs(q['reg'][0]-x0)<10 and abs(q['reg'][2]-x1)<10),key=lambda q:-q[1]):      # parts of one window share both side edges
            if q[1]<y0 and y0-q[3]<.09*H: y0=int(q[1])
        if y1-y0>.86*H: continue
        mk[max(0,y0-30):y1+30,max(0,x0-30):x1+30]=False; o=V[mk]
        if o.size<.1*W*H: continue
        po,pi=np.percentile(o[::17],98.5),np.percentile(V[y0:y1,x0:x1][::4,::4],98.5)
        if po<.74*pi and np.percentile(o[::7],99.8)<.85*np.percentile(V[y0:y1,x0:x1][::4,::4],99.8): modal=[x0,y0,x1,y1]; break
    if True:      # a window made of several coloured parts has no single background: on a darkened page, take the block of everything brighter than the page's own edge
        B=cv2.resize(V,(W//12,H//12),interpolation=cv2.INTER_AREA).astype(np.float32); hi=float(np.percentile(V[::6,::6],99)); rim=np.r_[B[:2].ravel(),B[-2:].ravel(),B[:,:2].ravel(),B[:,-2:].ravel()]; lo=float(np.percentile(rim,99)); sheet=False
        if lo>=.6*hi: k=int(.3*len(B)); lo=float(np.percentile(np.r_[B[:2].ravel(),B[:k,:2].ravel(),B[:k,-2:].ravel()],99)); sheet=True      # a window that slides up from the bottom touches the lower edges of the screen
        if lo<(.7 if sheet else .6)*hi:      # a light veil keeps up to 0.7 of the brightness
            raw=(B>lo+.25*(hi-lo)); mk=cv2.morphologyEx(raw.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((7,7),np.uint8)); n,_,st,_=cv2.connectedComponentsWithStats(mk,connectivity=4)
            if n>1:
                q=st[1+int(np.argmax(st[1:,4]))]; x0,y0,x1,y1=[int(v*12) for v in (q[0],q[1],q[0]+q[2],q[1]+q[3])]; A=(x1-x0)*(y1-y0)/(W*H); out=np.ones((H,W),bool); out[max(0,y0-20):y1+20,max(0,x0-20):x1+20]=False; o=V[out]
                z=raw[q[1]+1:q[1]+q[3]-1,q[0]+1:q[0]+q[2]-1]      # one solid block, not a grid of cards with gaps
                if .08<A<.8 and (not sheet or x1-x0>.9*W and y1>.97*H) and x1-x0>.4*W and y1-y0>.1*H and z.size and (z.mean()>.85 and z.mean(0).min()>.5 and z.mean(1).min()>.5 or sheet and z.mean()>.6 and z.mean(0).min()>.35 and z[len(z)//20+1:,:2].mean()>.95 and z[len(z)//20+1:,-2:].mean()>.95) and o.size>.15*W*H and np.percentile(o[::17],99.3)<(.73 if sheet else .66)*hi and (modal is None or x0-15<=modal[0] and y0-15<=modal[1] and x1+15>=modal[2] and y1+15>=modal[3]): modal=[x0,y0,x1,y1]
    hi_=float(np.percentile(V[::6,::6],99))      # a second window on top of a window: only the front one is at full brightness
    if modal is not None:
        B=cv2.resize(V,(W//12,H//12),interpolation=cv2.INTER_AREA).astype(np.float32); raw=B>.78*hi_; n,_,st,_=cv2.connectedComponentsWithStats(raw.astype(np.uint8),connectivity=4)
        if n>1:
            q=st[1+int(np.argmax(st[1:,2]*st[1:,3]))]; x0,y0,x1,y1=[int(v*12) for v in (q[0],q[1],q[0]+q[2],q[1]+q[3])]; A=(x1-x0)*(y1-y0); out=np.ones((H,W),bool); out[max(0,y0-20):y1+20,max(0,x0-20):x1+20]=False; z=raw[q[1]:q[1]+q[3],q[0]:q[0]+q[2]]
            if x1-x0>.4*W and y1-y0>.08*H and A<.85*(modal[2]-modal[0])*(modal[3]-modal[1]) and modal[0]-20<=x0 and modal[1]-20<=y0 and x1<=modal[2]+20 and y1<=modal[3]+20 and z.mean()>.5 and max(z[:,:3].mean(),z[:,1:3].mean())>.8 and max(z[:,-3:].mean(),z[:,-3:-1].mean())>.8 and np.percentile(V[out][::17],99.3)<.72*hi_ and not any(modal[0]-6<=(l['box'][0]+l['box'][2])/2<=modal[2]+6 and modal[1]-6<=(l['box'][1]+l['box'][3])/2<=modal[3]+6 and not(x0-14<=(l['box'][0]+l['box'][2])/2<=x1+14 and y0-14<=(l['box'][1]+l['box'][3])/2<=y1+14) and _pko(V,l['box'],(x0,y0,x1,y1))>.8*hi_ for l in L): modal=[x0,y0,x1,y1]      # bright words elsewhere in the window: its own coloured title bar, so there is no second window
        inn=lambda l:modal[0]-6<=(l['box'][0]+l['box'][2])/2<=modal[2]+6 and modal[1]-6<=(l['box'][1]+l['box'][3])/2<=modal[3]+6; pk=lambda l:float(np.percentile(V[int(l['box'][1]):int(l['box'][3])+1,int(l['box'][0]):int(l['box'][2])+1],98))
        cutw=lambda l:min(l['box'][2],modal[2]+10)>max(l['box'][0],modal[0]-10) and min(l['box'][3],modal[3]+10)>max(l['box'][1],modal[1]-10)      # a word half under the window shows some of the window's own brightness
        R=[l['reg'] for l in L if l['reg'] is not None and pk(l)>.75*hi_ and l['reg'][0]>=modal[0]-16 and l['reg'][2]<=modal[2]+16 and l['reg'][3]-l['reg'][1]<.14*H]      # coloured buttons fixed to the lower (or upper) edge of the window belong to it
        for k,o in ((3,1),(1,3)):
            q=[r for r in R if abs(r[o]-modal[k])<26 and (r[k]>modal[k]+10 if k==3 else r[k]<modal[k]-10)]
            if q and sum(r[2]-r[0] for r in {tuple(int(v) for v in r) for r in q})>.8*(modal[2]-modal[0]): modal[k]=int(max(r[k] for r in q) if k==3 else min(r[k] for r in q))
        if sum(inn(l) for l in L)<2 or sum(pk(l)>.8*hi_ for l in L if not inn(l) and not cutw(l))>=2: modal=None      # one bright button, or bright words outside: a dark page, not a window
    fr=_front(V,L,W,H,hi_)
    if fr is not None and (modal is None or fr[0]>=modal[0]-20 and fr[1]>=modal[1]-20 and fr[2]<=modal[2]+20 and fr[3]<=modal[3]+20 and (fr[2]-fr[0])*(fr[3]-fr[1])<.85*(modal[2]-modal[0])*(modal[3]-modal[1])): modal=fr
    if modal is None:      # the opposite style: a dark window while everything around it is washed out to near white
        Y=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
        for l in L:
            r=l['reg']
            if r is None: continue
            x0,y0,x1,y1=[int(v) for v in r]; A=(x1-x0)*(y1-y0)/(W*H)
            if not .05<A<.6 or x1-x0<.4*W or y1-y0<.09*H or sum(r[0]<=(q['box'][0]+q['box'][2])/2<=r[2] and r[1]<=(q['box'][1]+q['box'][3])/2<=r[3] for q in L)<2: continue
            t=float(np.median(Y[y0:y1:4,x0:x1:4])); out=np.ones((H,W),bool); out[max(0,y0-14):y1+14,max(0,x0-14):x1+14]=False
            if t<110 and float(np.percentile(Y[out][::7],.3))>t+75: modal=[x0,y0,x1,y1]; break
    if modal is None: modal=_framed(img,L,W,H)
    if modal is None and changed is not None:
        x0,y0,x1,y1=changed; A=(x1-x0)*(y1-y0)/(W*H)
        if .08<A<.7 and (x1-x0)>.4*W: modal=[int(x0),int(y0),int(x1),int(y1)]
    if modal:
        for l in L: c=((l['box'][0]+l['box'][2])/2,(l['box'][1]+l['box'][3])/2); l['act']=modal[0]-6<=c[0]<=modal[2]+6 and modal[1]-6<=c[1]<=modal[3]+6 and not _cut(l['reg'],modal)      # a button cut by the window's edge belongs to what lies behind it
    else:
        for l in L: l['act']=True
    L=[l for l in L if l['act']]; big=lambda r:r is None or (r[2]-r[0])*(r[3]-r[1])>.16*W*H or (r[2]-r[0])>.97*W and (r[3]-r[1])>.12*H
    # two or more large panels of the same size with only a few words each are choices ("eat in / take away"), not backgrounds
    C=[]
    for l in L:
        r=l['reg']
        if r is None or not big(r) or (r[2]-r[0])*(r[3]-r[1])>.34*W*H or any(abs(r[k]-q[k])<8 for q in C for k in (0,) if all(abs(r[m]-q[m])<8 for m in range(4))): continue
        n=[k for k in L if r[0]<=(k['box'][0]+k['box'][2])/2<=r[2] and r[1]<=(k['box'][1]+k['box'][3])/2<=r[3]]
        if len(n)<=4 and all(k['reg'] is None or big(k['reg']) for k in n): C.append(r)
    C=[r for r in C if any(q is not r and abs((q[2]-q[0])-(r[2]-r[0]))<20 and abs((q[3]-q[1])-(r[3]-r[1]))<20 and (min(q[2],r[2])-max(q[0],r[0])<4 or min(q[3],r[3])-max(q[1],r[1])<4) for q in C)]
    big0=big; big=lambda r:big0(r) and not (r is not None and any(all(abs(r[m]-q[m])<8 for m in range(4)) for q in C))
    def alone(k,r):
        """A label with its own finger-sized button inside a larger bar or card. Badges, sold-out marks and price tags are not buttons."""
        q=k['reg']; t=norm(PRICE.sub('',k['text']))
        if q is None or big(q) or len(t)<2 or role_of(k['text'])[0]=='sold' and role_of(k['text'])[1]>=.8 or t in TAGS: return False
        return min(q[2]-q[0],q[3]-q[1])>=54 and q[3]-q[1]>=1.35*k['h'] and (q[2]-q[0])*(q[3]-q[1])<.6*(r[2]-r[0])*(r[3]-r[1]) and q[0]>=r[0]-6 and q[1]>=r[1]-6 and q[2]<=r[2]+6 and q[3]<=r[3]+6
    # --- group lines that share one card/button
    used=set(); groups=[]
    for i,l in enumerate(L):
        if i in used: continue
        G=[i]
        if not big(l['reg']):
            r=l['reg']
            for j,k in enumerate(L):
                if j!=i and j not in used:
                    c=((k['box'][0]+k['box'][2])/2,(k['box'][1]+k['box'][3])/2); kr=k['reg']
                    Ar=(r[2]-r[0])*(r[3]-r[1])
                    if r[0]<=c[0]<=r[2] and r[1]<=c[1]<=r[3] and not alone(k,r) and (big(kr) or Ar<.11*W*H or (kr[2]-kr[0])*(kr[3]-kr[1])>.5*Ar): G.append(j)   # a button inside a large panel stays its own button; a badge inside a card joins the card
            if modal and len(G)>1 and Ar>.7*(modal[2]-modal[0])*(modal[3]-modal[1]): G=[j for j in G if j==i or L[j]['reg'] is None or big(L[j]['reg']) or (L[j]['reg'][2]-L[j]['reg'][0])*(L[j]['reg'][3]-L[j]['reg'][1])>.5*Ar]      # buttons of a window are never part of its text
            if len(G)>2:      # a side panel that holds the total and its own wide buttons (pay, start over): each button stays separate
                own=lambda q:q is not None and not big(q) and (q[2]-q[0])*(q[3]-q[1])<.5*Ar and q[2]-q[0]>.6*(r[2]-r[0])
                Z=[j for j in G if j!=i and own(L[j]['reg'])]
                if any(role_of(L[j]['text'])[0] in('pay','clear','home','cart','start') and role_of(L[j]['text'])[1]>=.8 for j in Z) or Z and any(re.match('(모두|합계|총|주문금액|결제금액|결제예정|상품금액|담은금액)',norm(L[j]['text'])) for j in G if j not in Z): G=[j for j in G if j not in Z]
        groups.append(G); used.update(G)
    # --- text with no visible card: attach a price to the closest name above or to its left
    free=[g for g in groups if len(g)==1 and big(L[g[0]]['reg'])]; pr=[g for g in free if price_of(L[g[0]]['text']) is not None and len(norm(PRICE.sub('',L[g[0]]['text'])))<=1 or role_of(L[g[0]]['text'])[0]=='sold' and role_of(L[g[0]]['text'])[1]>=.8]; nm=[g for g in free if g not in pr]
    for p in pr:
        b=L[p[0]]['box']; bh=b[3]-b[1]; bc=(b[0]+b[2])/2; best=None
        for n in nm:
            q=L[n[0]]['box']; dy=b[1]-q[3]; ov=min(b[2],q[2])-max(b[0],q[0]); yc=abs((b[1]+b[3])/2-(q[1]+q[3])/2)
            if yc<.45*max(bh,q[3]-q[1]) and (0<b[0]-q[2]<.4*W or 0<b[0]-q[2]<.72*W and not any(k is not L[n[0]] and k is not L[p[0]] and q[2]<(k['box'][0]+k['box'][2])/2<b[0] and abs((k['box'][1]+k['box'][3])/2-(b[1]+b[3])/2)<.6*bh for k in L)) and re.search('[가-힣A-Za-z]{2}',L[n[0]]['text']) and not any(o is not p and q[2]<=(L[o[0]]['box'][0]+L[o[0]]['box'][2])/2<=b[0] and abs((L[o[0]]['box'][1]+L[o[0]]['box'][3])/2-(b[1]+b[3])/2)<bh for o in pr): s=8+(b[0]-q[2])*.03      # a list: name on the left, price at the end of the same line
            elif -max(4,.3*bh)<=dy<2.4*bh and ov>-.3*bh: s=dy+abs(bc-(q[0]+q[2])/2)*.3
            elif abs((b[1]+b[3])/2-(q[1]+q[3])/2)<.7*bh and 0<b[0]-q[2]<.6*W: s=60+(b[0]-q[2])*.35
            else: continue
            if best is None or s<best[0]: best=(s,n)
        if best and best[1] in groups:
            n=best[1]; n.append(p[0]); groups.remove(p); q=L[n[0]]; qb=q['box']
            up0=[g for g in nm if g is not n and g in groups and len(g)==1 and 0<=qb[1]-L[g[0]]['box'][3]+max(6,.3*q['h'])<.6*q['h']+max(0,.3*q['h']-6) and L[g[0]]['h']>=1.12*q['h'] and abs(L[g[0]]['box'][0]-qb[0])<.4*q['h']]
            two=True
            if not re.search('[가-힣]',q['text']) or q['h']<.8*b[3]-.8*b[1] or up0 or re.fullmatch(r'\W?\(.*\)\W?|\[.*\]',q['text'].strip()):      # the small second line of a name (English or a description): the real name is right above it
                two=False; up=[g for g in nm if g is not n and g in groups and len(g)==1 and 0<=qb[1]-L[g[0]]['box'][3]+max(4,.45*q['h'])<1.2*q['h']+4 and L[g[0]]['h']>=.9*q['h'] and re.search('[가-힣]',L[g[0]]['text']) and (abs(L[g[0]]['box'][0]-qb[0])<.8*q['h'] or abs((L[g[0]]['box'][0]+L[g[0]]['box'][2]-qb[0]-qb[2])/2)<.8*q['h'])]
                if up: n.append(up[-1][0]); groups.remove(up[-1]); q=L[up[-1][0]]; qb=q['box']; two=re.search('[가-힣]',q['text'])
            if two:      # a name written on two lines ('디카페인' above '아메리카노'): same size, tight, lined up, no own colour patch. Reading only the second line would name another product
                same=lambda r,s_:r is None and s_ is None or r is not None and s_ is not None and all(abs(a-c)<6 for a,c in zip(r,s_))
                up=[g for g in nm if g is not n and g in groups and len(g)==1 and -.4*q['h']<=qb[1]-L[g[0]]['box'][3]<.35*q['h'] and .8<L[g[0]]['h']/q['h']<1.25 and re.search('[가-힣]{2}',L[g[0]]['text']) and role_of(L[g[0]]['text'])[1]<.8 and not re.fullmatch(r'\W*(인기|추천|신메뉴|신제품|베스트|대표|한정|품절|행사|할인|시즌)\W*(메뉴)?\W*',L[g[0]]['text']) and same(L[g[0]]['reg'],q['reg']) and (abs(L[g[0]]['box'][0]-qb[0])<.4*q['h'] or abs((L[g[0]]['box'][0]+L[g[0]]['box'][2]-qb[0]-qb[2])/2)<.5*q['h'])]
                if len(up)==1: n.append(up[0][0]); groups.remove(up[0])
    # --- a grid of cards with a wide gap between name and price: the same gap again and again shows that they belong together
    pw=[g for g in groups if len(g)==1 and price_of(L[g[0]]['text']) is not None and len(norm(PRICE.sub('',L[g[0]]['text'])))<=1]; al=lambda a,b,h:abs(a[0]-b[0])<.6*h or abs(a[0]+a[2]-b[0]-b[2])<1.0*h or abs(a[2]-b[2])<.6*h; cand=[]
    for p_ in pw:
        b=L[p_[0]]['box']; h=b[3]-b[1]; up=[g for g in groups if g is not p_ and len(g)==1 and 0<b[1]-L[g[0]]['box'][3]<5*h and min(b[2],L[g[0]]['box'][2])>max(b[0],L[g[0]]['box'][0])]
        if up:
            n_=max(up,key=lambda g:L[g[0]]['box'][3]); q=L[n_[0]]
            if n_ not in pw and al(q['box'],b,h) and re.search('[가-힣A-Za-z]{2}',q['text']) and role_of(q['text'])[1]<.8 and .6<q['h']/h<1.7: cand.append((b[1]-q['box'][3],h,p_,n_))
    if len(cand)>=3:
        m_=float(np.median([c[0] for c in cand]))
        for d_,h,p_,n_ in cand:
            if abs(d_-m_)<.35*h and p_ in groups and n_ in groups: n_.append(p_[0]); groups.remove(p_)
    # --- a tab strip or menu bar shares one background: split words that sit side by side with no price
    split=[]
    for G in groups:
        rw=_choice_rows([L[i] for i in G],W) if len(G)>=3 and L[G[0]]['reg'] is not None else None
        if rw:      # a panel with a list of choices, one per line with a round mark: each line is a choice of its own
            R=L[G[0]]['reg']
            for k,q in enumerate(rw):
                y0,y1=min(l['box'][1] for l in q),max(l['box'][3] for l in q); h=y1-y0; a=R[1] if k==0 else (max(l['box'][3] for l in rw[k-1])+y0)/2; b=R[3] if k==len(rw)-1 else (min(l['box'][1] for l in rw[k+1])+y1)/2; m=min(y0-a,b-y1,1.2*h); m=max(m,2)
                for l in q: l['reg']=[R[0],y0-m,R[2],y1+m]
                split.append([i for i in G if any(L[i] is l for l in q)])
            continue
        if len(G)>1 and all(price_of(L[i]['text']) is None for i in G):
            rows=sorted(G,key=lambda i:L[i]['box'][0]); hh=np.median([L[i]['h'] for i in G]); yc=[(L[i]['box'][1]+L[i]['box'][3])/2 for i in G]; xc=[(L[i]['box'][0]+L[i]['box'][2])/2 for i in G]
            RW=[]      # a header or bar with several rows of words on one background: a row of three or more spaced words is a row of tabs, and every word of the bar stands alone
            for i in sorted(G,key=lambda i:(L[i]['box'][1]+L[i]['box'][3])/2):
                y=(L[i]['box'][1]+L[i]['box'][3])/2; RW.append([i]) if not RW or y-np.mean([(L[j]['box'][1]+L[j]['box'][3])/2 for j in RW[-1]])>.7*hh else RW[-1].append(i)
            RW=[sorted(q,key=lambda i:L[i]['box'][0]) for q in RW]; gap=lambda q:all(L[b]['box'][0]-L[a]['box'][2]>(.8 if len(q)>=4 else 1.2)*hh for a,b in zip(q,q[1:]))
            if len(RW)>1 and any(len(q)>=3 and gap(q) for q in RW):
                R=L[G[0]]['reg'] or [0,0,W,H]
                for q in RW:
                    if not gap(q): split.append(q); continue
                    for k,i in enumerate(q):
                        b=L[i]['box']; lo=R[0] if k==0 else (L[q[k-1]]['box'][2]+b[0])/2; hi=R[2] if k==len(q)-1 else (L[q[k+1]]['box'][0]+b[2])/2; e=min(max(b[0]-lo,0),max(hi-b[2],0),3*hh); v=.8*(b[3]-b[1]); L[i]['reg']=[b[0]-e,max(R[1],b[1]-v),b[2]+e,min(R[3],b[3]+v)]; split.append([i])
                continue
            R=L[G[0]]['reg']
            if R is not None and len(G)>=3 and R[2]-R[0]>.3*W and R[3]-R[1]<.13*H and max(yc)-min(yc)>=.7*hh:      # a tab strip on one background where some names take two lines: columns with clear gaps between them, every column one or two short lines
                C2=[]
                for i in rows:
                    b=L[i]['box']; C2[-1].append(i) if C2 and b[0]<max(L[j]['box'][2] for j in C2[-1])-.2*hh else C2.append([i])
                xb=[(min(L[i]['box'][0] for i in c),max(L[i]['box'][2] for i in c)) for c in C2]; cx=[(a+b)/2 for a,b in xb]; d=[b-a for a,b in zip(cx,cx[1:])]
                if len(C2)>=3 and max(d)<1.6*min(d) and all(b[0]-a[1]>1.2*hh for a,b in zip(xb,xb[1:])) and all(len(c)<=2 and sum(len(norm(L[i]['text'])) for i in c)<=10 for c in C2) and max(L[i]['h'] for i in G)<1.5*min(L[i]['h'] for i in G):
                    for k,c in enumerate(C2):
                        lo=R[0] if k==0 else (xb[k-1][1]+xb[k][0])/2; hi=R[2] if k==len(C2)-1 else (xb[k][1]+xb[k+1][0])/2; e=min(xb[k][0]-lo,hi-xb[k][1],3*hh); c.sort(key=lambda i:L[i]['box'][1])
                        for i in c: L[i]['reg']=[xb[k][0]-e,R[1],xb[k][1]+e,R[3]]
                        split.append(c)
                    continue
            if max(yc)-min(yc)<.7*hh and all(L[b]['box'][0]-L[a]['box'][2]>(.8 if len(rows)>=4 else 1.2)*hh for a,b in zip(rows,rows[1:])): cut='x'
            elif max(xc)-min(xc)<2.2*hh and len(G)>=2 and L[G[0]]['reg'] is not None and L[G[0]]['reg'][2]-L[G[0]]['reg'][0]<.3*W and L[G[0]]['reg'][3]-L[G[0]]['reg'][1]>(.12*H if len(G)<4 else .1*H) and not all(L[b]['box'][1]-L[a]['box'][3]<1.3*hh for a,b in zip(*(lambda r:(r,r[1:]))(sorted(G,key=lambda i:L[i]['box'][1])))):      # a column of tabs at the side, where one label may take two lines
                q=sorted(G,key=lambda i:L[i]['box'][1]); C2=[[q[0]]]; R=L[G[0]]['reg']
                for a,b in zip(q,q[1:]): C2[-1].append(b) if L[b]['box'][1]-L[a]['box'][3]<.8*hh else C2.append([b])
                yb=[(min(L[i]['box'][1] for i in c),max(L[i]['box'][3] for i in c)) for c in C2]
                for k,c in enumerate(C2):
                    lo=max(R[1],yb[k][0]-1.2*hh if k==0 else (yb[k-1][1]+yb[k][0])/2); hi=min(R[3],yb[k][1]+1.2*hh if k==len(C2)-1 else (yb[k][1]+yb[k+1][0])/2); m=min(yb[k][0]-lo,hi-yb[k][1])
                    for i in c: L[i]['reg']=[R[0],yb[k][0]-m,R[2],yb[k][1]+m]
                    split.append(c)
                continue
            elif max(xc)-min(xc)<2.2*hh and len(G)>=3 and all(L[b]['box'][1]-L[a]['box'][3]>1.3*hh for a,b in zip(*(lambda r:(r,r[1:]))(sorted(G,key=lambda i:L[i]['box'][1])))): cut='y'; rows=sorted(G,key=lambda i:L[i]['box'][1])
            else: split.append(G); continue
            a0,a1=(0,2) if cut=='x' else (1,3); R=L[rows[0]]['reg'] or [0,0,W,H]
            for k,i in enumerate(rows):
                b=L[i]['box']; lo=R[a0] if k==0 else (L[rows[k-1]]['box'][a1]+b[a0])/2; hi=R[a1] if k==len(rows)-1 else (L[rows[k+1]]['box'][a0]+b[a1])/2; m=max(b[a0]-lo,0); n=max(hi-b[a1],0); e=min(m,n,3*hh); r=list(R); r[a0]=b[a0]-e; r[a1]=b[a1]+e; L[i]['reg']=r; split.append([i])
        else: split.append(G)
    groups=split
    for G in [g for g in groups if len(g)>1]:      # a bar along the top is never one button: words that do not stand under each other are separate things
        z=L[G[0]]['reg']
        if z is None or z[1]>30 or z[2]-z[0]<.6*W or z[3]-z[1]>.2*H or any(price_of(L[i]['text']) is not None for i in G): continue
        cl=[]
        for i in sorted(G,key=lambda i:L[i]['box'][1]):
            b=L[i]['box']; c=next((c for c in cl if any(min(b[2],L[k]['box'][2])>max(b[0],L[k]['box'][0]) and b[1]-L[k]['box'][3]<.8*(b[3]-b[1]) for k in c)),None)
            if c is None: cl.append([i])
            else: c.append(i)
        if len(cl)>1: groups.remove(G); groups+=cl
    HD=r'\W?\d?\W?((음료|컵|메뉴)?(사이즈|크기|용량)|온도|수량|얼음(양)?|옵션|(사이즈|온도|옵션|크기|용량|맛|수량)(를|을)?선택|(cup)?size|temperature|option|quantity)(필수|선택|required)?\W?'
    for G in [g for g in groups if len(g)>1]:      # the heading of a question is never part of one of its answers: '사이즈' and '크게' are two things
        hd=[i for i in G if re.fullmatch(HD,norm(L[i]['text']))]
        if hd and len(hd)<len(G): [G.remove(i) for i in hd]; groups+=[[i] for i in hd]
    for G in [g for g in groups if len(g)==1 and re.fullmatch(r'\(?\d{1,2}\s?(가지|종류|종)\)?',L[g[0]]['text'].strip())]:      # '6가지' in small print right under a tab's name belongs to the name
        b=L[G[0]]['box']; h=b[3]-b[1]; up=[g for g in groups if g is not G and all(price_of(L[i]['text']) is None for i in g) and -.3*h<b[1]-max(L[i]['box'][3] for i in g)<h and abs((min(L[i]['box'][0] for i in g)+max(L[i]['box'][2] for i in g))/2-(b[0]+b[2])/2)<h]
        if len(up)==1: up[0].extend(G); groups.remove(G)
    for G in groups:
        ls=_rows([L[i] for i in G]); bx=[min(l['box'][0] for l in ls),min(l['box'][1] for l in ls),max(l['box'][2] for l in ls),max(l['box'][3] for l in ls)]
        rg=[l['reg'] for l in ls if not big(l['reg'])]; rg=max(rg,key=lambda r:(r[2]-r[0])*(r[3]-r[1])) if rg else None
        prs=[price_of(l['text']) for l in ls]; names=[l for l,p in zip(ls,prs) if p is None or len(norm(PRICE.sub('',l['text'])))>1]; price=next((p for p in prs if p is not None),None)
        if len(names)>1 and price is None:      # a picture read as one stray letter is not part of the label
            st=lambda l:re.fullmatch(r'[^\w]{1,3}|[0-9A-Za-z가-힣]',l['text'].strip()) and l['text'].strip() not in ['S','M','L','R','톨','대','중','소']+LEX['more']+LEX['plus']+LEX['minus']
            k=[l for l in names if not st(l)] if any(re.search('[가-힣]{2}',l['text']) for l in names) else names[1:] if len(names)==2 and st(names[0]) and re.fullmatch('[가-힣]',names[1]['text'].strip()) and re.fullmatch('[^가-힣]',names[0]['text'].strip()) and names[0]['box'][3]<=names[1]['box'][1]+4 else names
            if k and len(k)<len(names): names=k; q=[l['box'] for l in k]; bx=[min(b[0] for b in q),min(b[1] for b in q),max(b[2] for b in q),max(b[3] for b in q)]
        if len(names)>1:      # '스몰(S)' with '기본 금액' in small print under it: the note is not part of the choice's name
            k=[l for l in names if not NOTE.fullmatch(norm(PRICE.sub('',l['text'])) or '-')]
            if k and len(k)<len(names) and any(re.search('[가-힣A-Za-z]',l['text']) for l in k): names=k
        t=' '.join(l['text'] for l in names) if names else ls[0]['text']; rl=[role_of(l['text']) for l in names] or [(None,0)]; rl+=[q for l in names for v in halves(l['text']) for q in [role_of(v)] if q[1]>=.95]; ro=max(rl,key=lambda r:r[1]); rj=role_of(t) if len(names)>1 and price is None else (None,0.); ro=rj if rj[1]>=.95 else ro;      # one label that the reader split in two
        if price is not None and rg is not None and len(names)>1 and ro[0] in('ice','hot') and any(re.search('[가-힣]{3}',l['text']) and role_of(l['text'])[1]<.8 for l in names): ro=(None,0.)      # a menu card with ICE written under the name is an item, not a temperature button
        if ro[0] in('ice','hot') and len(names)>1 and any(len(re.findall('[가-힣]',l['text']))>=2 and not TEMPW.search(norm(l['text'])) for l in names): ro=(None,0.); card=True
        else: card=False
        ro=ro if ro[1]>=.8 or price is not None and len(names)>1 or card else phrase_role(t,rg is not None)
        if len(names)>1 and price is None and rg is not None and ro[0] in('pay','next','add','start') and rj[1]<.95 and max(l['h'] for l in names)<1.2*min(l['h'] for l in names):      # one label written on two lines: '추가하고' above '결제' is an offer, whatever its last word says alone
            pj=phrase_role(t,True); ro=pj if pj[0] in('accept','decline') else ro
        if ro[1]<.8 and rg is not None and len(names)>1 and price is None: ti=max(names,key=lambda l:l['h']); ro=phrase_role(ti['text'],True) if ti['h']>1.15*min(l['h'] for l in names) else ro      # title and a line of small print: the title says what the button does
        body=rg is not None and modal is not None and (rg[2]-rg[0])*(rg[3]-rg[1])>.5*(modal[2]-modal[0])*(modal[3]-modal[1]) or re.search(r'(신가요|은가요|인가요|까요|나요)[?.]*$|[?]$',t.strip()) is not None or len(norm(t))>13 and re.search(r'(니다|[어아려해세예이]요)[.!]*$',t.strip()) is not None      # the words of a notice, a question or a whole sentence are read, not pressed
        if re.search('비어|비었|없습니다|없어요|0개',norm(t)) and re.search('장바구니|바구니|카트|담긴|담은|쟁반|주문',norm(t)): body=True      # 'the basket is empty' tells a state
        if COUNTL.fullmatch(norm(re.sub(r'(?<!\d)0\s*원','',PRICE.sub('',t)))): body=True; ro=(None,0.)      # '담은 수량 1개' tells how many are in the basket
        if body and price is None: ro=(None,0.)
        bysem=False
        if ro[1]<.8 and SEM and rg is not None and not body and not card and not any(role_of(l['text'])[0]=='sold' for l in ls) and rg[3]-rg[1]>40 and (rg[2]-rg[0])*(rg[3]-rg[1])<.3*W*H:      # no rule knows these words: ask what they mean
            ti=' '.join(l['text'] for l in names if l['h']>.84*max(q['h'] for q in names)) if names else t; bt=lambda x:sem_role(x) if len(norm(PRICE.sub('',x)))>=2 else (None,0.)
            if price is None: ro=max((bt(t),bt(ti)),key=lambda q:q[1]) if ti!=t else bt(t)
            elif not plusp(ls) and len(names)<=1 and rg[2]-rg[0]>.3*W: q=bt(PRICE.sub('',t)); ro=q if q[0] in('pay','add','cart') else ro      # a button that carries the amount
            if ro[0] in('hot','ice') and (ro[1]<.84 or '얼음' in t): ro=(None,0.)
            if ro[0]=='decline' and len(norm(t))<=4 and not re.search('안|않|없|말|됐|노|no|취소|닫|끝|그만|패스|넘|생략|괜찮|거절|빼|나중|다음',norm(t)): ro=(None,0.)      # a refusal of one short word says no in some way
            bysem=ro[0] is not None
        if ro[1]<.8 and price is not None and rg is not None and rg[2]-rg[0]>.6*W and re.search(r'^.{0,3}(바구니|장바구니|카트|담은|주문).{0,9}(펼치기|펼쳐보기|열기|보기|보러가기|확인|열어보기)$',norm(' '.join(l['text'] for l in names))): ro=('cart',.9)      # a bar with the number of items, the amount and 'open'
        if price is not None and ro[0]=='easy' and ro[1]<.999: ro=(None,0.)      # a name that only looks like a way to pay, with its own price, is a product
        sold=any(role_of(l['text'])[0]=='sold' for l in ls)
        e=El(text=t,lines=[l['text'] for l in ls],box=bx,region=rg,role=ro[0] if ro[1]>=.8 else None,price=price,conf=min(l['conf'] for l in ls),active=True,sold=sold,rs=ro[1]); e.sem=bysem; e.adds=''
        s=rg or [bx[0]-6,bx[1]-8,bx[2]+6,bx[3]+8]; mg=8; e.safe=[s[0]+mg,s[1]+mg,s[2]-mg,s[3]-mg]
        if e.safe[2]-e.safe[0]<20 or e.safe[3]-e.safe[1]<20: c=[(bx[0]+bx[2])/2,(bx[1]+bx[3])/2]; e.safe=[c[0]-14,c[1]-14,c[0]+14,c[1]+14]
        e.lh=[l['h'] for l in ls]; hm=max([l['h'] for l in names] or [0]); e.title=' '.join(l['text'] for l in names if l['h']>.84*hm) or t; plus_only=price is not None and any(re.search(r'(?<!\d)[+＋]\s*[₩\\]?\s*\d[\d,.]+',l['text']) for l in ls); e.extra=price if plus_only else None
        e.kind='opt' if plus_only else ('item' if price is not None and names and e.role is None else ('btn' if e.role else 'text')); els.append(e)
    if any(e.role=='decline' and re.fullmatch('(이대로|그대로|이렇게)(계산|결제|주문|진행|선택)(하기|할게요|합니다)?',norm(e.text)) for e in els) and not any(e.role=='accept' for e in els):      # '이대로 계산' refuses an offer only when there is an offer; on a basket page it is the way to pay
        for e in els:
            if e.role=='decline' and re.fullmatch('(이대로|그대로|이렇게)(계산|결제|주문|진행|선택)(하기|할게요|합니다)?',norm(e.text)): e.role='next' if re.search('진행|선택',e.text) else 'pay'
    for e in els:      # '왼쪽 메뉴를 눌러 담아 주세요' printed in an empty basket is an instruction, not the Add button
        if e.role=='add' and e.region is None and norm(e.text).endswith('주세요'): e.role=None
        if e.role in('decline','no','accept','next','pay') and e.region is None and re.search('(면|으면|시면|경우).{0,12}(눌러|선택|골라|누르|터치).{0,6}$',norm(e.text)): e.role=None; e.kind='text'      # '필요 없으시면 0을 눌러 주세요': how to answer, not the answer
    for e in els:      # '창고 김밥 담기 3,700원' is a product card, '휘낭시에 추가' agrees to an offer: a button that names a product never is the plain Add button
        if e.role in('add','accept'):
            e.adds=addname(e.text)
            if e.adds and not re.search('담|추가|넣|더|올리|add|좋아|네|예|주세요|할게|받',norm(e.text)): e.role=None; e.sem=False; e.kind='item' if e.price is not None else 'text'; e.adds=''      # '곁들임': a name without any word of adding
            elif e.adds and e.role=='add': e.role=None if e.price is not None and e.extra is None else 'accept'; e.kind='item' if e.role is None else 'btn'
    if SEM: _meanings(els,modal,W,H)
    # the same check for a button whose role came from the meaning of its words
    for e in els if SEM else []:
        if e.role in('add','accept') and e.sem and not e.adds:
            e.adds=addname(e.text)
            if e.adds and e.role=='add': e.role=None if e.price is not None and e.extra is None else 'accept'; e.kind='item' if e.role is None else 'btn'
    for e in els:      # the pressing area of one button never covers another label
        if e.region is None: continue
        r=list(e.region); A=(r[2]-r[0])*(r[3]-r[1])
        for f in els:
            c=((f.box[0]+f.box[2])/2,(f.box[1]+f.box[3])/2)
            if f is e or not(r[0]<c[0]<r[2] and r[1]<c[1]<r[3]): continue
            own=f.region is not None and (f.region[2]-f.region[0])*(f.region[3]-f.region[1])<.8*A; q=f.region if own else f.box; D=[(q[0]-e.box[2],2),(e.box[0]-q[2],0),(q[1]-e.box[3],3),(e.box[1]-q[3],1)]; d,k=max(D)
            if d>0: v={2:q[0],0:q[2],3:q[1],1:q[3]}[k]; v=v if own else (v+e.box[k])/2; z=.8*max(e.lh or [e.box[3]-e.box[1]]); v=v if own else min(v,e.box[3]+z) if k==3 else max(v,e.box[1]-z) if k==1 else v; r[k]=min(r[k],v) if k>1 else max(r[k],v)
        if r!=list(e.region): e.region=r; e.safe=[r[0]+8,r[1]+8,r[2]-8,r[3]-8]; c=[(e.box[0]+e.box[2])/2,(e.box[1]+e.box[3])/2]; e.safe=e.safe if e.safe[2]-e.safe[0]>=20 and e.safe[3]-e.safe[1]>=20 else [c[0]-14,c[1]-14,c[0]+14,c[1]+14]
    for e in [e for e in els if e.role in('hot','ice') and e.price is None]:      # a HOT or ICE mark that stands inside a product card
        x=(e.box[0]+e.box[2])/2; y=(e.box[1]+e.box[3])/2; a=(e.region[2]-e.region[0])*(e.region[3]-e.region[1]) if e.region is not None else 0
        if e.region is not None and e.region[3]-e.region[1]>2.1*max(e.lh or [1]) or sum(f.kind=='item' and f.price is not None for f in els)<3: continue      # drawn as large as a real button, or not a menu page
        if any(f is not e and f.region is not None and f.region[0]<x<f.region[2] and f.region[1]<y<f.region[3] and (f.region[2]-f.region[0])*(f.region[3]-f.region[1])>max(2.5*a,8*(e.box[2]-e.box[0])*(e.box[3]-e.box[1])) and (f.kind=='item' or len(f.lines)>=2 and any(len(re.findall('[가-힣]',l))>=2 for l in f.lines)) and f.role not in('add',) for f in els): e.role=None; e.kind='text'
    for e in [e for e in els if e.role=='sold' and e.price is None]:      # a sold-out mark alone on a picture belongs to the nearest product in the same column (or the card around it)
        h=e.box[3]-e.box[1]; x=(e.box[0]+e.box[2])/2; y=(e.box[1]+e.box[3])/2; q=[]
        for f in els:
            if f.price is None or f.kind!='item': continue
            g=f.region
            if g is not None: ok=g[0]<=x<=g[2] and g[1]<=y<=g[3]
            else: ok=abs(x-(f.box[0]+f.box[2])/2)<max(1.5*h,.3*(f.box[2]-f.box[0]))
            if ok: q.append((max(f.box[1]-e.box[3],e.box[1]-f.box[3],0) if g is None else 0,id(f),f))
        if q and min(q)[0]>0 and h>=.6*(min(q)[2].box[3]-min(q)[2].box[1]) and any(len(re.findall('[가-힣]',l))>=3 and role_of(l)[0]!='sold' for l in e.lines): continue      # a whole card with a name of its own ('비빔 쌀국수 / 준비 중'): the mark is about that card, not about its neighbour
        if q and min(q)[0]<7*h: min(q)[2].sold=True
    big2=[e for e in els if e.region is not None and e.price is None and (e.region[2]-e.region[0])*(e.region[3]-e.region[1])>.035*W*H]; big2=[e for e in big2 if any(f is not e and abs((f.region[2]-f.region[0])-(e.region[2]-e.region[0]))<30 and abs((f.region[3]-f.region[1])-(e.region[3]-e.region[1]))<30 for f in big2)]
    if len(big2)==2 and sum(e.price is not None for e in els)<3:      # two large twin buttons on a first page: one names eating here, the other names taking away, in whatever words
        hw,tw=r'매장|여기|먹|드시|드실|앉|안에서|홀|here|stay|dinein|eatin',r'포장|싸|가져|가지고|들고|나가서|집에|테이크|togo|takeout|takeaway'; k=[(bool(re.search(hw,norm(e.text))),bool(re.search(tw,norm(e.text)))) for e in big2]
        for i in (0,1):
            if k[i][0] and k[1-i][1] and not(k[1-i][0] and not k[1-i][1]) and not(k[i][1] and k[1-i][0]): big2[i].role,big2[1-i].role='here','togo'; big2[i].kind=big2[1-i].kind='btn'; break
    rs={e.role for e in els}      # '둘이 먹기 좋아요' in a window with a size question is not the eat-in button: that question always has two answers
    if 'add' in rs and len(rs&{'here','togo'})==1:
        for e in els: e.role,e.kind=(None,'item' if e.price is not None and e.kind!='opt' else ('opt' if e.kind=='opt' else 'text')) if e.role in('here','togo') else (e.role,e.kind)
    for e in els:      # a title bar at the very top of the page is not a button when the same kind of button stands lower down
        if e.role in('pay','cart','add','next') and e.region is not None and e.region[1]<6 and e.region[2]-e.region[0]>.45*W and any(f is not e and f.role==e.role and f.region is not None and f.region[1]>.12*H for f in els): e.role=None; e.kind='text'
    for c in els if not modal else []:      # '앞으로  1 / 2  뒤로': two buttons beside a page number turn the page, and their place says which way, whatever word is on them
        q=re.fullmatch(r'\s*(\d{1,2})\s*/\s*(\d{1,2})\s*',c.text)
        if not q or c.price is not None or int(q[1])>int(q[2]): continue
        row=[e for e in els if e is not c and e.region is not None and e.price is None and abs(e.c[1]-c.c[1])<.6*(e.region[3]-e.region[1]) and re.fullmatch('[<◀‹«←]?(앞|뒤|뒷|이전|다음|위|아래|왼쪽|오른쪽|앞쪽|뒤쪽)?(장|쪽|페이지|화면|메뉴)?(으로|로)?(가기|보기|넘기기|넘기기)?[>▶›»→]?',norm(e.text)) and norm(e.text)]; a=[e for e in row if e.c[0]<c.c[0]]; b=[e for e in row if e.c[0]>c.c[0]]
        if len(a)==len(b)==1 and abs((a[0].region[2]-a[0].region[0])-(b[0].region[2]-b[0].region[0]))<24 or len(a)+len(b)==1:      # a grey button that cannot be read leaves only one of the two
            for w,ro in ((a,'prev'),(b,'more')):
                for e in w: e.role=ro; e.kind='btn'; e.rs=.95
    if not modal and not any(e.role=='more' for e in els) and sum(e.price is not None for e in els)>=3:
        for d,x in _arrows(sm,[[v/2 for v in l['box']] for l in lines],img):
            r=[2*v for v in x]; els.append(El(text='▶' if d else '◀',lines=['▶' if d else '◀'],box=r,region=r,role='more' if d else 'prev',price=None,conf=.8,active=True,sold=False,rs=.9,safe=[r[0]+4,r[1]+4,r[2]-4,r[3]-4],extra=None,kind='btn'))
    pm=sum(e.role in('card','easy') and e.region is not None for e in els)
    for e in els:      # '결제 수단 선택' over the ways to pay is the title of that page
        if e.role=='pay' and re.search('(수단|방법|방식)(을|를)?.{0,8}$',norm(PRICE.sub('',e.text))) and (e.region is None or pm>=2): e.role=None; e.kind='text'
    if any(e.role in('hot','ice') or e.kind=='opt' for e in els):      # '사이즈 선택' on the lowest button, under the answers of this step, leads to the next step; as a heading it stands above its answers
        for e in els:
            if e.role is None and e.price is None and e.region is not None and e.region[2]-e.region[0]>.2*W and re.fullmatch('(사이즈|크기|용량|컵|수량|개수|얼음|얼음량|토핑|추가|추가옵션|옵션|당도|원두|온도|음료온도|샷)(을|를)?(선택|고르기|정하기|설정|선택하기|고르러가기)',norm(e.text)) and not any(f is not e and f.role not in('home','back','decline','clear','staff','prev','cart') and f.box[1]>e.box[3] and (modal is None or f.region is not None and f.region[1]<modal[3]) for f in els): e.role='next'; e.kind='btn'; e.rs=.85
    if modal and not any(e.role=='decline' for e in els):
        x=_cross(img,modal)
        if x: els.append(El(text='X',lines=['X'],box=x,region=x,role='decline',price=None,conf=.8,active=True,sold=False,rs=.9,safe=[x[0]+4,x[1]+4,x[2]-4,x[3]-4],extra=None,kind='btn'))
    return dict(els=els,modal=modal,lines=L)
def _twins(E):
    """Two drawn buttons of one size, side by side or one above the other, with no third one in their row: the two answers to one question."""
    w=lambda e:e.region[2]-e.region[0]; h=lambda e:e.region[3]-e.region[1]; o=[]
    for i,a in enumerate(E):
        near=lambda x,k:[b for b in E if b is not x and abs(w(x)-w(b))<16 and abs(h(x)-h(b))<16 and abs(x.region[k]-b.region[k])<14]; pick=lambda x:near(x,1) or near(x,0)      # first the same row, then the same column
        N=pick(a)
        if len(N)==1 and N[0] in E[i+1:] and pick(N[0])==[a]:
            b=N[0]; dx=max(a.region[0],b.region[0])-min(a.region[2],b.region[2]); dy=max(a.region[1],b.region[1])-min(a.region[3],b.region[3])
            if -8<=dx<.8*w(a) and dy<0 or -8<=dy<1.2*h(a) and dx<0: o.append((a,b))
    return o
_AG=['영수증','계산서','장바구니','바구니','카트','쟁반','트레이','주문서','주문표','주문내역','주문목록','주문','내역','목록','리스트','메뉴','상품','제품','음료','음식','디저트','선택한','선택','고른','옵션','완료','합계','금액','총액','결제하기','결제','계산','포장','매장','이대로','그대로','이렇게','이걸로','이거','이것','바로','지금','같이','함께','추가로','추가','하나더','하나','한개','모두','전체','확인','담아주세요','담아주기','담을게요','담을래요','담겠습니다','담겠어요','담아요','담고','담기','담아','담을','담는','넣어주세요','넣을게요','넣을래요','넣겠습니다','넣기','넣어','넣고','올리기','올려','보내기','보내','하겠습니다','할게요','할래요','해주세요','해요','하기','하고','하여','해서','한후','진행','계속','더하기','더하','좋아요','좋습니다','그래요','부탁해요','부탁드려요','주세요','봉투','가방','내','제','원','개','잔','인분','세트로','변경','업그레이드','받을게요','받기','적립','필요해요','있어요','네','예','응','한번에','먹을게요','마실게요','주문하고','돌아가기','가기','이동','쇼핑','계속하기','다음','마치기','마침','끝내기','끝','맞아요','맞습니다','수량','사이즈','크기','온도','설정','적용','저장','오케이','당첨','선택지','빵','케이크','커피','식사','요리','간식','식판','접시','그릇','박스','상자','컵','선물','손님','저도','나도','이제','그럼','저장하기','고르기','골라','고를게요','결정','확정','등록','완성','추천','구성','조합','두기','피자','버거','현재','습니다','니다','합니','세트','쏙쏙','구매','골랐어요','골랐','종류별','나눠','따로','만','도','에','로','으로','을','를','의','이','은','는','와','과','고','요','더','다','또']
_AG2=re.compile('('+'|'.join(sorted({q for q in _AG if len(q)>=2},key=len,reverse=True))+')')
_AG=re.compile('('+'|'.join(sorted(set(_AG),key=len,reverse=True))+')')
def addname(t):
    """What an Add button names beyond the plain words of adding: '창고 김밥 담기' names 창고김밥, '장바구니에 담기' names nothing."""
    n0=re.sub('[^가-힣]','|',norm(PRICE.sub('',t))); n=_AG.sub('|',n0); r=''.join(q for q in n.split('|') if len(q)>=2)
    if r: return r
    n=re.sub(r'\|+','|',_AG2.sub('|',n0))      # 베이글: a single letter that is also a particle (이) stands inside the name
    return ''.join(q for q in n.split('|') if len(q)>=3)
def _meanings(els,modal,W,H):
    """What the words of a button mean also depends on its neighbours."""
    R=[e for e in els if e.region is not None]; n={}
    for e in R: n[norm(e.text)]=n.get(norm(e.text),0)+1
    menu=modal is None and sum(e.kind=='item' and e.price is not None for e in els)>=3
    def off(e): e.role=None; e.sem=False; e.kind='item' if e.price is not None else 'text'
    for e in R:
        if not e.sem: continue
        sib=[f for f in R if f is not e and abs((f.region[2]-f.region[0])-(e.region[2]-e.region[0]))<14 and abs((f.region[3]-f.region[1])-(e.region[3]-e.region[1]))<14 and (abs(f.region[1]-e.region[1])<10 or abs(f.region[0]-e.region[0])<10) and (f.role is None or f.sem) and f.price is None]
        if n[norm(e.text)]>=3 or menu and len(sib)>=2: off(e)      # the same words on every card, or one of a row of menu tabs
    for a,b in _twins([e for e in R if e.price is None or e.extra is not None]):      # two answers: which one is warmer, which one is about staying? A comparison is surer than either name alone
        ta,tb=[PRICE.sub('',e.text) for e in (a,b)]
        if not all(re.search('[가-힣A-Za-z]{2}',t) and len(norm(t))<=24 for t in (ta,tb)): continue
        for x,y in (('here','togo'),('hot','ice')):
            if {a.role,b.role}=={x,y} or not all(e.role is None or e.sem or e.role in(x,y) for e in (a,b)): continue
            if x=='here' and (a.extra is not None or b.extra is not None): continue
            r=contrast(ta,tb,x,y)
            if r is None: continue
            a.role,b.role=r; a.kind=b.kind='btn' if a.extra is None else 'opt'; a.sem=b.sem=True
            if x=='hot': a.mean,b.mean=[{'hot':'HOT','ice':'ICE'}[q] for q in r]
            break
    rs={e.role for e in els if e.role in('here','togo')}
    if len(rs)==1:
        for e in els:
            if e.sem and e.role in rs: off(e)
def _choice_rows(ls,W):
    R=ls[0]['reg']
    if R[2]-R[0]<.4*W: return None
    rows=[]
    for l in sorted(ls,key=lambda l:l['box'][1]+l['box'][3]):
        y=(l['box'][1]+l['box'][3])/2
        if rows and y-np.mean([(q['box'][1]+q['box'][3])/2 for q in rows[-1]])<.6*l['h']: rows[-1].append(l)
        else: rows.append([l])
    rows=[sorted(q,key=lambda l:l['box'][0]) for q in rows]
    if len(rows)<2 or any(b[0]['box'][1]-a[0]['box'][3]<.5*min(a[0]['h'],b[0]['h']) for a,b in zip(rows,rows[1:])): return None
    sz={norm(v) for V in SIZE.values() for v in V}
    def kind(q):
        t=q[0]['text']; n=norm(re.sub(r'[(\[].*','',t)); n=re.sub('^[o0○●◯◉]','',n) if len(n)>2 else n
        if re.fullmatch('(hot|핫|따뜻한|따뜻하게|뜨거운|뜨겁게|따뜻한음료|hot따뜻하게)(으로|것|거)?',n): return 'hot'
        if re.fullmatch('(ice|iced|아이스|차가운|차갑게|시원한|시원하게|차가운음료|ice차갑게)(로|것|거)?',n): return 'ice'
        if n in sz or re.sub('(사이즈|size|컵)$','',n) in sz: return 'size'
        if len(q)>1 and re.fullmatch(r'\W?\+\s?[\d,]+\s?원?|무료',q[-1]['text'].strip()) and q[-1]['box'][0]-q[0]['box'][2]>2*q[0]['h']: return 'extra'
    K=[(kind(q),q) for q in rows]; C=[q for k,q in K if k]; ks={k for k,_ in K}
    if len(C)<2 or max(q[0]['box'][0] for q in C)-min(q[0]['box'][0] for q in C)>.8*C[0][0]['h']: return None
    return rows if {'hot','ice'}<=ks or sum(k in('size','extra') for k,_ in K)>=2 else None
def _framed(img,L,W,H):
    """A window drawn as a box with a strong dark frame over a page that is not darkened, or a strip across the top. It must hold its own answer button."""
    g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.int16); C=lambda q:((q['box'][0]+q['box'][2])/2,(q['box'][1]+q['box'][3])/2)
    for l in sorted((l for l in L if l['reg'] is not None),key=lambda l:(l['reg'][2]-l['reg'][0])*(l['reg'][3]-l['reg'][1])):
        r=l['reg']; w,h=r[2]-r[0],r[3]-r[1]; A=w*h/(W*H); top=w>.97*W and r[1]<8 and h<.25*H
        if not(.04<A<.6 and .4*W<w<.95*W and h>.08*H or top): continue
        n=[q for q in L if r[0]<=C(q)[0]<=r[2] and r[1]<=C(q)[1]<=r[3]]
        if len(n)<2: continue
        ok=False
        for q in n:
            b=q['reg']
            if b is None or (b[2]-b[0])*(b[3]-b[1])>.5*w*h or b[0]<r[0]-4 or b[2]>r[2]+4: continue
            a=role_of(q['text']); a=a if a[1]>=.8 else phrase_role(q['text'],True); ok|=a[0] in('decline','no','keep','next')
        if not ok or any(abs(q['reg'][2]-q['reg'][0]-w)<10 and abs(q['reg'][3]-q['reg'][1]-h)<10 and (abs(q['reg'][0]-r[0])>20 or abs(q['reg'][1]-r[1])>20) for q in L if q['reg'] is not None): continue
        x0,y0,x1,y1=[int(v) for v in r]; S=[]
        for ax,p,d in ((1,y0,-1),(1,y1,1),(0,x0,-1),(0,x1,1)):
            if top and not(ax==1 and d==1): continue
            lo,hi=(x0,x1) if ax else (y0,y1); m=(hi-lo)//10; t=np.arange(lo+m,hi-m,4); lim=H if ax else W
            f=lambda o:(g[np.clip(p+d*o,0,lim-1),t] if ax else g[t,np.clip(p+d*o,0,lim-1)]); fr=np.min([f(o) for o in range(-6,11)],0); S.append(float(np.mean(f(-14)-fr>90)))
        if S and min(S)>.85: return [x0,y0,x1,y1]
    return None
def _grow(img,x0,y0,x1,y1):
    """Follow both side edges of a window up and down as long as they stay straight and visible."""
    H,W=img.shape[:2]
    if x0<24 or x1>W-24: return y0,y1
    a=img.astype(np.int16); d=lambda i,o:np.abs(a[:,i-3:i+3].mean(1)-a[:,o-3:o+3].mean(1)).max(1); L=(d(x0+12,x0-12)>14)&(d(x1-12,x1+12)>14)
    def go(y,st):
        miss=0; z=y; y+=st
        while 0<=y<H and miss<14:
            if L[y]: z=y; miss=0
            else: miss+=1
            y+=st
        return z
    u,v=go(y0+8,-1),go(y1-8,1); return (u if y0-u>40 else y0),(v if v-y1>40 else y1)
def _cross(img,m):
    """The drawn X in the upper corner of a window. Letters are read by OCR; this mark is often only a picture."""
    x0,y0,x1,y1=[int(v) for v in m]; H,W=img.shape[:2]; hh=int(min(.3*(y1-y0),190)); ww=int(.24*(x1-x0)); best=(.62,None)
    for a,b in ((x1-ww,min(W,x1+30)),(max(0,x0-30),x0+ww)):
        t=max(0,y0-30); g=cv2.cvtColor(img[t:y0+hh,a:b],cv2.COLOR_BGR2GRAY).astype(np.float32)
        if min(g.shape)<40: continue
        for sz in (18,24,30,38,48,60):
            T=np.zeros((sz+12,sz+12),np.uint8); cv2.line(T,(6,6),(sz+5,sz+5),255,max(2,sz//9),cv2.LINE_AA); cv2.line(T,(sz+5,6),(6,sz+5),255,max(2,sz//9),cv2.LINE_AA)
            if min(g.shape)<=sz+12: continue
            R=np.abs(cv2.matchTemplate(g,T.astype(np.float32),cv2.TM_CCOEFF_NORMED)); _,v,_,q=cv2.minMaxLoc(R)
            if v>best[0]: c=(a+q[0]+(sz+12)/2,t+q[1]+(sz+12)/2); h=sz/2+8; best=(v,[c[0]-h,c[1]-h,c[0]+h,c[1]+h])
    return best[1]
_TH=re.compile(r'(?<![\d.,/])([+＋]?)\s?(\d{1,2})\.\s?(\d)(?=\s*$)')
def _thousands(ls):
    """Some cafes print 4.5 for 4,500 won. Written out in full here, so the rest of the reader sees one kind of price. Needs a plus sign, or two such numbers on the page, or a number standing alone; ratings and units do not end in one."""
    ls=[dict(l) for l in ls]; gone=set(); many=sum(bool(_TH.fullmatch(l['text'].strip())) for l in ls)>=2      # '5.' and '1' read as two pieces
    for i,l in enumerate(ls):
        if not re.search(r'(^|[^\d.,])\d{1,2}\.$',l['text'].strip()) and not(many and re.fullmatch(r'\d',l['text'].strip())): continue
        b=l['box']; h=b[3]-b[1]
        for j,q in enumerate(ls):
            c=q['box']
            if j!=i and j not in gone and re.fullmatch(r'\d',q['text'].strip()) and -.4*h<c[0]-b[2]<.5*h and abs((c[1]+c[3]-b[1]-b[3])/2)<.45*h: l['text']=l['text'].strip().rstrip('.')+'.'+q['text'].strip(); l['box']=[b[0],min(b[1],c[1]),c[2],max(b[3],c[3])]; gone.add(j); break
    ls=[l for i,l in enumerate(ls) if i not in gone]
    m=[_TH.search(l['text']) if not re.search('[★☆]|평점|별점|버전|ver',l['text']) else None for l in ls]; k=sum(q is not None for q in m)
    return [l if q is None or not(q[1] or k>=2 or q[0].strip()==l['text'].strip()) else {**l,'text':l['text'][:q.start()]+f'{q[1]}{int(q[2])},{q[3]}00'.replace('0,','',1 if q[2]=='0' else 0)} for l,q in zip(ls,m)]
def _split_price(ls):
    """'4' and ',400' or '4,' and '600' read as two pieces of one price. Joined only when they touch, stand on one row, and the page writes its other prices with a comma."""
    ls=[{**l,'text':re.sub(r'(?<![\d,.])(\d{1,3})\s?,\s(\d{3})(?!\d)',r'\1,\2',l['text'])} for l in ls]
    if not any(re.search(r'(?<!\d)\d{1,3},\d{3}(?!\d)',l['text']) for l in ls): return ls
    gone=set()
    for i,a in enumerate(ls):
        if not re.fullmatch(r'[+＋₩\\]?\s?\d{1,3}[,.]?',a['text'].strip()): continue
        for j,b in enumerate(ls):
            if j==i or j in gone or not re.fullmatch(r'[,.]?\s?\d{3}\s?원?',b['text'].strip()): continue
            p,q=a['box'],b['box']; h=max(p[3]-p[1],q[3]-q[1])
            if -.5*h<q[0]-p[2]<.55*h and abs((p[1]+p[3]-q[1]-q[3])/2)<.4*h: a.update(text=a['text'].strip().rstrip(',.')+','+b['text'].strip().lstrip(',. '),box=[p[0],min(p[1],q[1]),q[2],max(p[3],q[3])],conf=min(a['conf'],b['conf']),hid=bool(a.get('hid') or b.get('hid'))); gone.add(j); break
    return [l for i,l in enumerate(ls) if i not in gone]
def _glue(ls):
    """Wide letter spacing makes the reader cut one word in two. Put pieces back together if they touch: same row, same height, a gap smaller than a third of a letter."""
    ar=lambda b:(b[2]-b[0])*(b[3]-b[1]); ins=lambda a,b:max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    ls=[l for l in ls if not any(m is not l and ar(m['box'])>2.5*ar(l['box']) and ins(l['box'],m['box'])>.85*ar(l['box']) and l['box'][3]-l['box'][1]<.85*(m['box'][3]-m['box'][1]) for m in ls)]      # a scrap of a letter found again inside a word already read
    cy=lambda b:(b[1]+b[3])/2; gone=set()
    for i,l in enumerate(ls):      # '음' and '음료' read over each other: one letter seen twice, because a mark above the tab confused the reader
        t=l['text'].strip()
        if not re.fullmatch('[가-힣]',t): continue
        for m in ls:
            b,c=l['box'],m['box']; u=m['text'].strip()
            if m is not l and len(u)>=2 and abs(cy(b)-cy(c))<.5*(c[3]-c[1]) and c[0]<b[2] and b[0]<c[2] and (u[0]==t and b[0]<c[0] or u[-1]==t and b[2]>c[2]): m['box']=[min(b[0],c[0]),min(b[1],c[1]),max(b[2],c[2]),max(b[3],c[3])]; gone.add(i); break
    ls=[l for i,l in enumerate(ls) if i not in gone]
    o=[]
    for l in sorted(ls,key=lambda l:l['box'][0]):
        b=l['box']; h=b[3]-b[1]
        for q in o:
            c=q['box']; k=c[3]-c[1]
            if .8<h/max(k,1)<1.25 and abs((b[1]+b[3]-c[1]-c[3])/2)<.2*h and -.25*h<b[0]-c[2]<.33*h and len(re.findall('[가-힣]',q['text']))==len(re.sub(r'\s','',q['text'])) and re.match('[가-힣]',l['text'].strip()): q.update(text=q['text'].strip()+l['text'].strip(),box=[c[0],min(c[1],b[1]),b[2],max(c[3],b[3])],conf=min(q['conf'],l['conf']),hid=bool(q.get('hid') or l.get('hid'))); break
        else: o.append(dict(l))
    return o
def _pko(V,b,m):
    """Brightness of a word outside a window: the part that touches the window's own edge does not count."""
    v=V[int(b[1]):int(b[3])+1,int(b[0]):int(b[2])+1].astype(np.float32); y=np.arange(v.shape[0])+int(b[1]); x=np.arange(v.shape[1])+int(b[0]); k=((y<m[1]-14)|(y>m[3]+14))[:,None]|((x<m[0]-14)|(x>m[2]+14))[None,:]
    return float(np.percentile(v[k],98)) if k.sum()>40 else 0.
def _cut(r,m): return r is not None and (r[2]-r[0])*(r[3]-r[1])<.5*(m[2]-m[0])*(m[3]-m[1]) and max(m[0]-r[0],m[1]-r[1],r[2]-m[2],r[3]-m[3])>24
def _rows(ls):
    """Reading order: rows from top to bottom, words in a row from left to right. Two words share a row if their middles are closer than half the smaller height."""
    o=[]
    for l in sorted(ls,key=lambda l:l['box'][1]+l['box'][3]):
        y=(l['box'][1]+l['box'][3])/2; q=o[-1] if o else None
        if q and y-q[0]<.5*min(l['h'],q[1]): q[2].append(l)
        else: o.append([y,l['h'],[l]])
    return [l for q in o for l in sorted(q[2],key=lambda l:l['box'][0])]
COUNTL=re.compile(r'(현재|총|나의|내)?(주문|장바구니|바구니|카트)(수량|개수)?0(개|건|잔)?|(주문|담은것|담은메뉴|고른상품|선택상품|선택한상품|선택한메뉴)(개|건)|주문\d{1,2}(개|건|잔)|(메뉴|상품|총|현재|모두)?\d{1,2}(개|건|잔|가지)(의?(메뉴|상품))?(담음|담김|담겼어요|담겼습니다|담겨있음|담겨있어요|담았어요|담았습니다|선택됨|선택함|선택중)|(현재|지금|지금까지)?(담은|담긴|고른|선택한|주문한|주문할)(수량|개수|갯수|(메뉴|상품|제품|음식|것)(수|수량|개수|갯수)|메뉴|상품|제품|음식|것)(총|모두)?\d{1,2}(개|건|잔|가지)?')
TEMPW=re.compile('따뜻|뜨거|뜨겁|차가|차갑|시원|아이스|핫|얼음|음료|온도|기본|추가')
NOTE=re.compile(r'\d{1,2}(개|가지|종|종류)의?(메뉴|상품|음식|제품)?|(기본|추가|별도)(금액|가격|가|요금|비용|온도|제공|포함|선택|구성|옵션|사이즈|설정|값)+|(추가|별도)?(금액|요금|비용|금)?(없음|없어요|무료|무료제공|동일)|(얼음|따뜻하게|시원하게|차갑게|뜨겁게|같은가격|가격동일)(포함|제공|가득)?|기본으로제공|포함|무료|free|included')
NEG=r'(안함|안할게요|안할래요|안받음|안받을게요|안받을래요|안받고|안해요|안하고|않음|않고|않기|않을게요|않을래요|없이|건너뛰고|건너뛰기|괜찮아요|괜찮습니다|필요없어요|필요없음|됐어요)'
PHRASE=[('pay',r'^(추가메뉴|사이드|추천|추천메뉴|디저트){1,2}.{0,3}(결제|계산)(하기|진행|단계)?$'),('pay',r'^(구매|구입)(진행|진행하기|하러가기)$|^(결제|계산)(수단|방법|방식)(을|를)?(고르기|선택|선택하기|고르러가기|정하기|고를게요)$'),('home',r'^(아니오|아니요)?(이만|그만)?(주문)?(을)?(끝냅니다|끝낼게요|끝내기|그만합니다|종료합니다)$'),('keep',r'^(네|예)?(계속|이어서)(주문)?(합니다|할게요|하겠습니다|할래요|하기|해요)$'),('next',r'^(식사|이용|포장|수령)(방식|방법|장소|여부).{0,6}(확인|선택|고르기|정하기)$|^(포장|보냉|일회용품|수저|봉투|쇼핑백|식기|준비물|요청사항)([·및/,&]|방법|용기|여부|옵션|보냉|수저|봉투|선택)*(확인|정하기|고르기)$'),
 ('decline',r'^.{0,10}'+NEG+r'(으로)?(바로)?(결제|주문|계산|진행|다음|계속|이동|넘어|확인|완료).{0,8}$'),('accept',r'^(네|예)?.{0,8}(추가|변경|업그레이드)(하고|후|한후|해서|하여)(바로)?(결제|계산|주문|진행|계속).{0,6}$'),('add',r'^.{0,6}(담고|넣고|추가하고|담은후).{0,8}$'),('more',r'^(다음|다른)(목록|페이지|장|화면|메뉴|쪽|상품|품목)(보기|넘기기|으로|로)?$'),('prev',r'^이전(목록|페이지|장|메뉴|쪽|상품|품목)(보기|넘기기|으로|로)?$'),('back',r'^이전(단계|화면)(로|으로)?(가기|이동)?$'),('pay',r'^.{0,8}(주문|결제|계산)(을|를|서)?(확정|완료|마치|마칠|마무리|끝낼|끝내).{0,8}$|^.{0,6}(및|하고|후)(결제|계산)(하기|할게요|진행|진행하기)?$'),('next',r'^(메뉴|옵션)?(선택|고르기|옵션|고른것)(을|를)?(끝|완료|마침|마치|마칠|끝내|끝낼|다했).{0,4}$'),('more',r'^(다음장|다음으로|옆으로)(넘기기|넘겨보기|보기)?$|^(넘겨보기|다음장|다음쪽|더많은메뉴|메뉴더보기)$'),('prev',r'^(이전장|이전으로)(넘기기|넘겨보기|보기)?$|^(앞장|앞쪽)$'),('pay',r'^(바로|지금)?(구매|구입|주문완료|계산)(하기|할게요|할래요|하러가기)$|^결제하러가기$'),('decline',r'^(해당)(사항)?(없음|없습니다|없어요|안됨|안돼요)$|^(선택|추가|적용)(없음|없이진행)$'),('next',r'^(이제)?다(골랐|정했|담았|됐|했)(어요|습니다|음)$|^(다음으로|다음단계|넘어가기|넘어갈게요|계속진행|진행하기).{0,4}$'),('clear',r'^(전부|모두|다|싹)?(비울래요|비우기|비워주세요|지울래요|지우기|취소할래요)$'),('cart',r'^(view|see|check|review|open)(my|your|the)?(order|cart|bag|basket)$|^.{0,3}(주문서|주문내역|장바구니|담은메뉴|담은것|바구니)(를|을)?(볼게요|볼래요|보러가기|확인|확인하기|확인할게요|열기)$'),('decline',r'^안(먹|마시|살|사|받|할|필요|추가|넣).{0,6}$'),('card',r'^(신용|체크|ic)?.{0,4}카드(로|를)?.{0,6}(결제|투입|꽂|넣).{0,5}$'),('easy',r'^.{0,5}(페이(?!스트|지|퍼|스)|간편결제|바코드결제|qr결제).{0,6}$'),
 ('decline',r'^(선물|보자기|리본|박스|상자)?포장(은|을)?(없이|안함|안할게요|안해요|안해도돼요|필요없어요|필요없음|생략|하지않음)(그대로)?(주세요|드립니다|할게요)?$'),('togo',r'^(?!개별|선물|따로|보자기|리본|예쁜|고급|낱개|포장(은|을)?(없|안|필요|생략|하지)).{0,3}(포장|테이크아웃|가져가|가져갈|가지고가|가지고갈|들고가|들고갈|싸가|싸갈|싸주).{0,9}$'),('here',r'^.{0,3}(매장|먹고|먹을|먹기|드시고|앉아서|여기서).{0,9}$'),
 ('decline',r'^안.{1,7}(요|음|기|함)$|^(아니|괜찮|필요없|사양|건너|관심없|다음에|그냥|이대로(?!담|넣)).{0,12}$|^.{0,10}(안할게요|안할래요|안받을게요|안해요|안함|않을게요|않기|않음|않을래요|없이.{2,6}|됐어요|필요없(어요|음|습니다|어|다|네요)|필요하지않(아요|습니다|음)|않아요|않습니다|괜찮아요|괜찮습니다|(?<!로)넘어가기|건너뛰기|닫기)$|^.{0,9}(않고|안하고|없이)(계속|진행|주문|결제|다음|이용).{0,6}$'),
 ('keep',r'^(네|예)?.{0,3}(계속|이어서|이어|더)(주문|이용|하기|가기|진행|있을|(둘러)?(볼|보|고를|고르|할|갈|담을|시킬)(게|래|기|겠)).{0,5}$|^.{0,4}(시간)?연장.{0,5}$|^.{0,3}시간(을|좀|더)*(늘|늘려|늘리|추가|주세요|필요).{0,6}$|^.{0,3}아직.{0,8}$'),
 ('add',r'^.{0,5}(주문|장바구니|카트|내역|목록|바구니)(에|으로)?(추가|넣기|추가하기|넣을게요|추가할게요)$|^(?!봉투|비닐|쇼핑백|종이|캐리어).{0,7}(에|으로)(추가|넣|올리|올려|담)(하기|기|을게요|할게요|릴게요|어주세요|아주세요|주세요|을래요|어요|아요)?$|^(이대로|이걸로|이렇게|그대로|선택한메뉴)?(넣기|넣을게요|넣어주세요|넣을래요|넣어요)$'),
 ('accept',r'^(네|예)?.{0,2}(같이|함께|추가로|세트로|업그레이드|변경|받을게요|적립할게요).{0,9}$'),
 ('add',r'^(?!봉투|비닐|쇼핑백|종이|캐리어).{0,8}(담기|담을게요|담아주세요|담겠습니다|담아요|담을래요)$'),
 ('pay',r'^.{0,8}(결제|계산)(하기|할게요|하러가기|하러갈게요|하겠습니다|할래요|진행|진행하기|해주세요)$|^.{0,4}주문(할게요|하겠습니다|완료하기|확정|확정하기|진행|진행하기|마치기|마무리하기|끝내기|하러가기)$|^(주문(?!서)|결제|계산)(화면|단계|창)?(으)?로(이동|가기|이동하기|넘어가기)?$'),
 ('cart',r'^(주문서|주문표|장바구니|바구니|카트|주문내역|담은메뉴)(화면)?(으)?로(이동|가기|돌아가기|이동하기)?$'),
 ('sold',r'^.{0,3}(품절|(?<![구판])매진(?!행)|재료소진|판매종료|준비중|판매중지|오늘은끝).{0,5}$'),
 ('clear',r'^.{0,3}(전체|모두|전부|다)(삭제|취소|비우기|지우기|빼기).{0,2}$'),
 ('keep',r'^(네|예)?(있어요|있습니다|여기있어요|아직있어요|주문중이에요|주문중입니다)$'),
 ('home',r'^(이제|아니요)?(그만|종료)(할게요|할래요|하기|두기|둘게요)$|^처음부터.{0,5}$|^주문(그만|끝)하기$'),
 ('next',r'^(네)?(확인|알겠|선택완료|이걸로|이대로할게요).{0,6}$|^.{1,6}(확인|선택|고르기)(완료|끝|했어요|했습니다|마쳤어요)$|^(?!메뉴|다른|더|다시|음식|상품).{1,7}(고르러|선택하러|정하러)(가기|갈게요|가요)$|^(?!메뉴|다른|더|다시|음식|상품|이전|처음).{1,7}(선택|고르기|확인|단계)(으)?로(이동|가기|넘어가기|이동하기)?$')]
def phrase_role(t,button):
    """Second chance for a natural sentence on a button, such as '포장해서 갈게요'. Only for something drawn as a button, only short text, never a notice or a question."""
    n=re.sub(r'\d+(개|잔|원)','',norm(PRICE.sub('',t))); n=re.sub(r'^[^0-9a-z가-힣]+|[^0-9a-z가-힣]+$','',n) or n
    if not 2<=len(n)<=15 or re.search(r'(습니다|됩니다|합니다|입니다|습니까|시겠어요|까요|하세요|계세요|나요|신가요|은가요|인가요|될까요|불가|제한|금지|적립카드|할인)$',n): return (None,0.)
    if re.search(r'(메뉴|상품|음식|제품)(을|를)(선택|골라|고르|눌러|담)|(매장|이용|영업|주문)(안내|정보)$',n): return (None,0.)      # an instruction or a notice title, not a button
    for r,x in PHRASE:
        if (button or r=='decline' and len(n)>=5) and re.search(x,n): return r,.85      # a refusal is often a bare line of text; everything else must look like a button
    return (None,0.)

def _shapes():
    o=[]
    for d,ps in ((1,[(6,2),(18,12),(6,22)]),(0,[(18,2),(6,12),(18,22)]),(1,[(2,6),(12,18),(22,6)]),(0,[(2,18),(12,6),(22,18)])):      # right, left, down, up
        for th in (2,4,-1):
            z=np.zeros((25,25),np.uint8); q=np.array(ps,np.int32); (cv2.fillPoly(z,[q],255) if th<0 else cv2.polylines(z,[q],False,255,th)); ys,xs=np.nonzero(z); o.append((d,(xs.max()-xs.min()+1)/(ys.max()-ys.min()+1),cv2.resize(z[ys.min():ys.max()+1,xs.min():xs.max()+1],(20,20),interpolation=cv2.INTER_AREA).astype(np.float32)))
    return o
_SH=_shapes()
def _alone(full,x,y,w,h):
    """Is this small mark the only thing in a small plain box, like the > button beside '1 / 2'? (x,y,w,h in half-size pixels)"""
    X0,Y0,X1,Y1=max(0,2*x-110),max(0,2*y-110),min(full.shape[1],2*(x+w)+110),min(full.shape[0],2*(y+h)+110); c=full[Y0:Y1,X0:X1].copy(); sx,sy=max(0,2*x-4-X0),y*2+h-Y0; m=np.zeros((c.shape[0]+2,c.shape[1]+2),np.uint8)
    a,_,_,r=cv2.floodFill(c,m,(int(sx),int(sy)),(0,0,0),(5,5,5),(5,5,5),4|cv2.FLOODFILL_FIXED_RANGE|(255<<8)); bx=r[2]*r[3]
    if not(36<=r[2]<=190 and 36<=r[3]<=190) or r[0]<=0 or r[1]<=0 or r[0]+r[2]>=c.shape[1] or r[1]+r[3]>=c.shape[0]: return False
    hole=bx-a; return hole<.35*bx and X0+r[0]<=2*x and X0+r[0]+r[2]>=2*(x+w) and Y0+r[1]<=2*y and Y0+r[1]+r[3]>=2*(y+h) and abs(X0+r[0]+r[2]/2-2*x-w)<.18*r[2]+6 and abs(Y0+r[1]+r[3]/2-2*y-h)<.18*r[3]+6
def _arrows(sm,boxes,full):
    """Page arrows that are drawn, not written: small, alone, and shaped like > < v ^ or a filled triangle."""
    g=cv2.cvtColor(sm,cv2.COLOR_BGR2GRAY); bg=cv2.medianBlur(g,41); mk=(cv2.absdiff(g,bg)>28).astype(np.uint8); n,lab,st,_=cv2.connectedComponentsWithStats(mk,connectivity=8); o=[]; H,W=g.shape
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if not(5<=w<=34 and 5<=h<=34 and a>=12): continue
        c=(x+w/2,y+h/2)
        if any(b[0]-4<=c[0]<=b[2]+4 and b[1]-3<=c[1]<=b[3]+3 for b in boxes): continue
        if x<2 or y<2 or x+w>W-2 or y+h>H-2: continue
        m=8; ring=mk[max(0,y-m):y+h+m,max(0,x-m):x+w+m].sum()-mk[y:y+h,x:x+w].sum()
        if ring>0 and not _alone(full,x,y,w,h): continue      # something else touches it: part of a picture, unless it stands alone in a small plain box
        c0=cv2.cvtColor(full[2*y-2:2*(y+h)+2,2*x-2:2*(x+w)+2],cv2.COLOR_BGR2GRAY).astype(np.float32); D=np.abs(c0-(float(np.median(c0)) if ring>0 else float(bg[y+h//2,x+w//2]))); on=D>.4*D.max(); ys,xs=np.nonzero(on); D=D[ys.min():ys.max()+1,xs.min():xs.max()+1]; T=cv2.resize(D,(20,20),interpolation=cv2.INTER_AREA); T-=T.mean(); best=(.74,None)
        for d,ar,S in _SH:
            if not .6<(w/h)/ar<1.7: continue
            Z=S-S.mean(); v=float((T*Z).sum()/(np.linalg.norm(T)*np.linalg.norm(Z)+1e-6))
            if v>best[0]: best=(v,d)
        if best[1] is not None: o.append((best[1],[c[0]-14,c[1]-14,c[0]+14,c[1]+14]))
    return o if len(o)<=4 else []
