"""Simulated Korean-speaking blind customer for LookTwice button disambiguation.

Pure Python standard library, deterministic, no external data or models.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Mapping, Sequence

# Pre-warm euc-kr codec once at import time so first call stays sub-millisecond
"가".encode("euc-kr")

# Hangul decomposition constants
_S_BASE = 0xAC00
_S_END = 0xD7A3
_V_COUNT = 21
_T_COUNT = 28
_N_COUNT = _V_COUNT * _T_COUNT

_CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
_JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
_JONG = (
    "", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ",
    "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ",
    "ㅋ", "ㅌ", "ㅍ", "ㅎ",
)
_LOOSE_JAMO = str.maketrans({"ㅐ": "ㅔ", "ㅒ": "ㅖ"})

# Common safe Korean camera OCR typo corrections (non-colliding words only)
_OCR_FIXES = (
    ("결재", "결제"),
    ("스믈", "스몰"),
    ("포징", "포장"),
    ("울료", "음료"),
    ("뒤김", "튀김"),
    ("떡복", "떡볶"),
    ("카폐", "카페"),
    ("라뗴", "라떼"),
    ("라때", "라떼"),
    ("미디염", "미디엄"),
    ("레귤리", "레귤러"),
    ("아메리키노", "아메리카노"),
    ("장비구니", "장바구니"),
    ("테이크아옷", "테이크아웃"),
    ("계신하기", "계산하기"),
    ("주믄", "주문"),
)

# Pre-compiled regular expressions (zero per-call compilation overhead)
_PRICE_RE = re.compile(
    r"(?:₩\s*)?[+\-]?\s*\d{1,3}(?:[,.]\d{3})+\s*원?"
    r"|[+\-]?\s*\d+\s*원"
    r"|₩\s*\d+(?:[,.]\d+)*"
)
_COUNT_BADGE_RE = re.compile(r"\b\d+\s*(?:종|가지|메뉴)\b")
_LEAD_NOISE_RE = re.compile(
    r"^[\s\[\(\{<▶►▸▷●•·✓✔★☆※\-–—~|/+*#]+|[\s\]\)\}>▶►▸▷●•·✓✔★☆※\-–—~|/+*#]+$"
)
_NUM_PREFIX_RE = re.compile(r"^(?:\d+[.)]\s*|[①-⑳]\s*)")
_STR_JUNK_RE = re.compile(r"[^\w\s가-힣]")
_SPLIT_TOK_RE = re.compile(r"[\s·/|,&()\[\]{}:]+")
_SPLIT_TAB_RE = re.compile(r"[\s·/|,&+]+")
_WS_RE = re.compile(r"\s+")
_STRAY_ASCII_RE = re.compile(r"(?:^|\s)[a-kno-qt-wyzA-KNO-QT-WYZ](?=\s|$)")
_STRAY_LEAD_L_RE = re.compile(r"^l\s+(?=[가-힣])")
_COMPAT_JAMO_RE = re.compile(r"[\u3131-\u3163]")
_HANGUL_RE = re.compile(r"[가-힣]")
_ASCII_WORD_RE = re.compile(r"[a-z]+")
_QMARK_INNER_RE = re.compile(r"[가-힣a-zA-Z]\?[가-힣a-zA-Z]")
_CJK_LANG_RE = re.compile(r"(?:中文|中国|日本語|繁體|简体)")
_KR_LANG_RE = re.compile(r"(?:한국어|한글|국문|\bkorean\b|\bkor\b|\bkr\b)")

_TEMP_STRIP_EN_RE = re.compile(
    r"\b(?:hot\s*/\s*ice|ice\s*/\s*hot|hot\s*only|ice\s*only|hot|ice|iced)\b",
    re.IGNORECASE,
)
_TEMP_STRIP_KR_RE = re.compile(
    r"(?:hot\s*전용|ice\s*전용|온음료|냉음료|따뜻한|뜨거운|시원한|차가운|아이스|핫)",
    re.IGNORECASE,
)
_TEMP_BOTH_RE = re.compile(r"(?:hot\s*/\s*ice|ice\s*/\s*hot|핫\s*/\s*아이스|아이스\s*/\s*핫|온\s*/\s*냉)")
_TEMP_HOT_RE = re.compile(r"(?:\bhot\b|따뜻|뜨겁|뜨거|온음료|핫\b|핫\()")
_TEMP_ICE_RE = re.compile(r"(?:\bice\b|\biced\b|아이스|차갑|차가|시원|냉음료)")

_ONLY_BADGE_RE = re.compile(r"(?:only|전용)")
_PACKAGING_STYLE_RE = re.compile(
    r"(?:개별\s*포장|한\s*번에\s*포장|한꺼번에\s*포장|합\s*포장|따로\s*포장|같이\s*포장|함께\s*포장|하나로\s*포장"
    r"|나눠(?:서)?\s*포장|나누어(?:서)?\s*포장|분리\s*포장|모아\s*포장|각각\s*포장|기본\s*포장|선물\s*포장|캔\s*포장|보냉\s*포장"
    r"|비닐\s*포장|종이\s*포장|박스\s*포장|상자\s*포장|랩\s*포장|종이\s*랩|호일\s*포장|포일\s*포장|용기\s*포장|트레이\s*포장"
    r"|포장\s*봉투|포장\s*방식|포장\s*개봉|포장\s*안\s*함|포장\s*없음|포장\s*용기|포장지)"
)
_PICKUP_SPOT_RE = re.compile(
    r"(?:픽업\s*대|픽업\s*존|픽업\s*창구|픽업\s*장소|픽업\s*위치|픽업\s*카운터"
    r"|카운터\s*픽업|셀프\s*픽업|직접\s*픽업|\d+\s*층\s*픽업|창구)"
)
_TOGO_RE = re.compile(
    r"(?:포장|테이크\s*아웃|투고|픽업(?!\s*(?:대|존|창구|장소|위치|카운터))"
    r"|가져\s*가|가져\s*갈|가져\s*갑|가져감"
    r"|가지고\s*가|가지고\s*갈|가지고\s*갑|가지고감|갖고\s*가|갖고\s*갈|갖고\s*갑|갖고감"
    r"|챙겨\s*가|챙겨\s*갈|챙겨\s*갑|챙겨감|챙겨\s*주|챙겨\s*드"
    r"|들고\s*가|들고\s*갈|들고\s*갑|들고\s*나|들고\s*마|들고\s*먹|들고감"
    r"|싸\s*가|싸\s*갈|싸\s*갑|싸\s*주|싸서|싸\s*드|싸감|담아\s*가|담아\s*갈|담아\s*갑|담아감"
    r"|밖에서|밖에|밖으로|바깥|나가서|나가\s*먹|나가\s*마|나갈게|나갈래|나가요|외출"
    r"|집에서|집으로|집에\s*가|집에\s*갈|집에\s*갑|집에\s*들고|집에\s*가져"
    r"|외부에서|외부\s*취식|이동\s*하면서|이동\s*중|걸으면서|가면서|길에서|차에서|사무실|회사에서|학교에서"
    r"|일회용\s*컵|일회용컵|테이크아웃\s*컵"
    r"|\btake\s*out\b|\btakeout\b|\btake\s*away\b|\btakeaway\b|\bto\s*go\b|\btogo\b|\bcarry\s*out\b|\bpick\s*up\b|\bpickup\b)"
)
_HERE_INDOOR_RE = re.compile(
    r"(?:매장|점내|내점|가게에서|가게\s*안|카페에서|카페\s*안"
    r"|홀\s*식사|홀\s*이용|홀\s*취식|홀에서|홀이요|홀이에요|실내|안에서|이곳에서"
    r"|여기서|여기요|여기예|여기야|여기에|여기\s*있|여기\s*먹|여기\s*마|여기\s*앉"
    r"|자리에서|자리에\s*앉|이\s*자리|좌석|테이블에서|방문\s*식사|다회용\s*컵|다회용컵"
    r"|머그|유리컵|유리잔|도자기|쟁반|트레이"
    r"|\bfor\s*here\b|\bforhere\b|\beat\s*in\b|\beatin\b|\bdine\s*in\b|\bdinein\b|\bin\s*store\b|\binstore\b)"
)
_HERE_VERB_RE = re.compile(
    r"(?:먹고\s*가|먹고\s*갈|먹고\s*갑|먹고감|먹고가|먹다\s*가|먹다\s*갈|먹다\s*갑"
    r"|먹을게|먹을래|먹을\s*거|먹으려|먹겠|먹어[요용염영]?|먹고\s*있|먹자"
    r"|마시고\s*가|마시고\s*갈|마시고\s*갑|마시고감|마시고가|마시다\s*가|마시다\s*갈|마시다\s*갑"
    r"|마실게|마실래|마실\s*거|마시려|마시겠|마셔[요용염영]?|마시고\s*있|마시자"
    r"|드시고|드실|드세[요용]|드시다|드시려|드시겠|드셔[요용]|잡수"
    r"|식사\s*하고|식사\s*할|식사\s*합|식사\s*해|식사\s*하|식사\s*이용|식사요|식사예"
    r"|앉아서|앉아\s*있|앉아\s*먹|앉아\s*마|앉을게|앉을래"
    r"|쉬다\s*가|쉬다\s*갈|쉬고\s*가|쉬고\s*갈|쉬어\s*가|쉬어\s*갈|놀다\s*가|놀다\s*갈"
    r"|있다\s*가|있다\s*갈|있다\s*갑|머물|머무르)"
)
_REHEAT_WORD_RE = re.compile(r"(?:데우|데워|데움|전자레인지|오븐|토스팅|굽기)")

# Everyday side-question patterns
_NONZERO_PRICE_RE = re.compile(
    r"(?<![\-\d])(?<!-\s)(?:₩\s*|\+\s*)?(\d{1,3}(?:[,.]\d{3})+|\d+)\s*원"
    r"|(?<![\-\d])(?<!-\s)₩\s*(\d+(?:[,.]\d+)*)"
    r"|\+\s*(\d{2,5})(?!\s*%)"
)
_PAID_WORD_RE = re.compile(r"(?:유료|추가\s*요금|추가\s*금액|추가\s*비용)")
_NAV_ONLY_RE = re.compile(
    r"^(?:이전(?:\s*화면|\s*단계)?|뒤로(?:\s*가기)?|돌아가기|메뉴(?:로(?:\s*돌아가기)?|\s*열기|\s*보기|\s*더\s*보기|\s*화면)?"
    r"|처음(?:으로)?|첫\s*화면|홈(?:\s*화면)?|메인(?:으로|\s*화면)?|다음(?:\s*페이지|\s*화면)?|닫기"
    r"|(?:주문\s*|전체\s*)?취소|back|prev|menu|home|next|close|cancel)$"
)
_PROMO_TAB_RE = re.compile(
    r"^(?:best|new|hot|hit|signature|all|event|promo|베스트|인기(?:\s*메뉴)?|추천(?:\s*메뉴)?"
    r"|대표(?:\s*메뉴)?|시그니처|신메뉴|신상품|시즌(?:\s*메뉴)?|전체(?:\s*메뉴)?|이벤트|할인(?:\s*메뉴)?|특가|프로모션|행사|md\s*추천)$"
)
_SIDE_DOMAINS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("bag", re.compile(
        r"(?:봉투|봉지|쇼핑백|종이\s*가방|비닐\s*가방|캐리어|보냉백|보냉|보온|홀더|컵홀더|슬리브"
        r"|상자|박스|종이\s*랩|비닐\s*랩|종이\s*포장|비닐\s*포장|랩\s*포장|호일|포일|용기\s*포장|트레이\s*포장|포장지"
        r"|개별\s*포장|한\s*번에\s*포장|한꺼번에\s*포장|합\s*포장|따로\s*포장|같이\s*포장|함께\s*포장|하나로\s*포장"
        r"|나눠(?:서)?\s*포장|나누어(?:서)?\s*포장|분리\s*포장|모아\s*포장|각각\s*포장|기본\s*포장|선물\s*포장|포장\s*방식|포장\s*봉투|포장\s*개봉"
        r"|한\s*봉투|여러\s*봉투|같이\s*담|함께\s*담|따로\s*담|나눠(?:서)?\s*담|나누어(?:서)?\s*담|분리\s*담|한\s*번에\s*담|한꺼번에\s*담|하나로\s*담|모아\s*담|하나로\s*합|각각\s*담)"
    )),
    ("straw", re.compile(r"(?:빨대|스트로우|뚜껑|리드|드링킹|실링\s*뚜껑|\bstraw\b|\blid\b)")),
    ("cutlery", re.compile(r"(?:수저|숟가락|젓가락|포크|나이프|스푼|일회용품|일회용\s*수저|물티슈|냅킨|티슈|휴지|이쑤시개)")),
    ("cup", re.compile(r"(?:개인\s*컵|텀블러|리유저블|종이컵|플라스틱\s*컵|일반\s*컵|기본\s*컵|캔\s*실링|캔\s*포장|실링|매장\s*컵|일회용\s*컵|일회용컵|다회용\s*컵|다회용컵|머그)")),
    ("ice", re.compile(r"(?:얼음|각얼음|간얼음)")),
    ("spice", re.compile(r"(?:맵기|매운맛|순한맛|보통맛|안\s*매운|안\s*맵|덜\s*맵|맵게|신라면|불닭|매움|\d\s*단계)")),
    ("receipt_call", re.compile(
        r"(?:영수증|현금\s*영수증|번호표|주문\s*번호|대기\s*번호|번호로\s*(?:호출|호명|부르|불러)"
        r"|진동벨|호출벨|호출\s*방식|호명|직원\s*호명|구두\s*호명|전광판|모니터|화면(?:에|으로)?\s*(?:확인|안내|표시)"
        r"|알림톡|카톡\s*알림|카카오톡\s*알림|문자\s*알림|sms\s*알림|알림\s*받|알림\s*없"
        r"|픽업\s*대|픽업\s*존|픽업\s*창구|픽업\s*장소|픽업\s*위치|픽업\s*카운터|카운터\s*픽업|셀프\s*픽업|직접\s*픽업"
        r"|수령\s*대|수령\s*장소|수령\s*위치|카운터(?:에서)?\s*(?:수령|받)|직접\s*수령|직접\s*받|현장\s*수령"
        r"|테이블\s*서빙|자리로|테이블로|가져다|창구|배식|대기\s*장소|기다리|앉아서\s*대기|서서\s*대기"
        r"|먼저\s*받|같이\s*받|함께\s*받|한꺼번에\s*받|나오게|나오기|\d+\s*층\s*(?:픽업|수령|창구|카운터|대기)|\breceipt\b|\bbuzzer\b)"
    )),
    ("sauce", re.compile(r"(?:소스|케첩|케찹|머스타드|마요네즈|드레싱|간장|단무지|피클|치킨무|고수|와사비|겨자|부먹|찍먹|김치\s*(?:제외|포함|없음|있음|많이|적게|따로)|소금\s*(?:제외|포함|없음|있음|많이|적게|따로|뿌)|설탕\s*(?:제외|포함|없음|있음|많이|적게|따로)|파\s*제외|양파\s*제외|무\s*제외)")),
    ("reheat", re.compile(r"(?:데우|데워|데움|전자레인지|레인지|오븐|커팅|컷팅|절단|자르기|잘라|자르지|안\s*자[르름]|등분|조각|반갈|반으로|슬라이스|통째|통으로|토스팅|굽기|구워|굽지|바삭하게|상온|식혀|식힌\s*상태)")),
    ("strength_sweet", re.compile(r"(?:연하게|진하게|농도|당도|덜\s*달게|달게|무가당|시럽\s*없이|시럽\s*없음|시럽\s*적게|시럽\s*보통|시럽\s*많이|\d+\s*%)")),
    ("whip_yesno", re.compile(r"(?:휘핑\s*있음|휘핑\s*없음|휘핑\s*제외|휘핑\s*포함|휘핑\s*보통|휘핑\s*적게|휘핑\s*많이|휘핑\s*없이|휘핑\s*안\s*함)")),
    ("display_mode", re.compile(
        r"(?:글씨|글자|폰트|텍스트|큰\s*화면|일반\s*화면|기본\s*화면|표준\s*화면|낮은\s*화면|화면\s*크기|화면\s*모드"
        r"|기본\s*모드|일반\s*모드|표준\s*모드|쉬운\s*모드|간편\s*모드|저자세|휠체어|고대비|확대\s*보기|표준\s*보기"
        r"|음성\s*안내|소리\s*켜기|소리\s*끄기|안내\s*음성|읽어주기)"
    )),
    ("guest_age", re.compile(
        r"(?:\d+\s*명|\d+\s*인(?!분)|혼자|둘이|셋이|방문\s*인원|인원\s*수|동반\s*인원|일행"
        r"|\d0\s*대|연령|성인|청소년|어린이|아동|유아|시니어|어르신|남성|여성|처음\s*방문|재방문)"
    )),
    ("stamp_timing", re.compile(r"(?:스탬프|도장|적립)")),
)
_STAMP_DEFER_RE = re.compile(
    r"(?:나중|추후|이따|다음번|다음에|안\s*함|안함|안\s*찍|안\s*받|미적립|없이|없음|받지\s*않|찍지\s*않|필요\s*없|필요없|건너뛰|생략|패스|스킵|아니오|아니요|괜찮|\bno\b|\bskip\b)"
)
_GUEST_ONE_RE = re.compile(r"(?:(?<!\d)1\s*(?:명|인(?!분))|혼자)")
_GUEST_MULTI_RE = re.compile(r"(?:(?:[2-9]|\d{2,})\s*(?:명|인(?!분))|둘이|셋이|여럿|단체)")
_AGE_PLAIN_RE = re.compile(r"(?:성인|어른|일반|기본|보통)")
_PHONE_ALERT_RE = re.compile(r"(?:카톡|카카오톡|알림톡|문자\s*알림|sms|번호\s*입력|앱\s*알림)")
_MANNER_PHRASE_RE = re.compile(
    r"(?:주세요|주세용|할게요|할게용|드릴게요|마세요|말고|말아|하기|않기|안\s*함|안함"
    r"|받기|내기|내어|두기|놓기|묶어|묶지|감싸|열기|켜기|끄기|나오기|나오게|나눠(?:서)?|따로|같이|함께"
    r"|준비|만들|꺼내|먼저|나중|한꺼번에|되는\s*대로|바로|천천히|빨리|직접|셀프"
    r"|상태로|방식|모드|그대로|그냥|기본|일반|보통|표준|없음|없이|있음|제외|포함|개봉|미개봉)"
)
_SIDE_GENERIC_ANS_RE = re.compile(
    r"^(?:예|네|아니오|아니요|필요해요|필요\s*해요|필요|필요\s*없어요|필요\s*없습니다|필요\s*없음|필요없음|불필요"
    r"|있음|없음|기본|보통|일반|표준|그대로|그대로\s*주세요|그냥|그냥\s*주세요|그냥\s*받기|통째로|통으로"
    r"|안\s*함|안함|안\s*받기|안\s*찍기|안\s*주셔도\s*돼요|안\s*주셔도\s*됩니다|안\s*받아도\s*돼요|안\s*데워도\s*돼요|안\s*잘라도\s*돼요"
    r"|주지\s*마세요|넣지\s*마세요|데우지\s*마세요|자르지\s*마세요|받기|받지\s*않기|포함|제외|선택\s*안\s*함|선택안함"
    r"|따로|따로\s*주세요|같이|함께|하나로|나중에|다음에|추후|뿌려주세요|함|괜찮아요|괜찮습니다"
    r"|출력|미출력|출력\s*안\s*함|발급|미발급|사용|미사용|사용\s*안\s*함|제공|미제공|켜기|끄기|o|x|yes|no|none|skip)$"
)
_SIDE_PLAIN_DEFAULT_RE = re.compile(
    r"(?:보통|보통맛|기본|기본값|일반|표준|중간|그대로|그냥|통째|통으로|상온|미개봉|끄기|\boff\b)"
)
_SIDE_NO_THANKS_RE = re.compile(
    r"(?:없음|없이|안\s*함|안함|안\s*받|안\s*주|안\s*줘|안\s*넣|안\s*뿌|안\s*잘|안\s*자[르름]|안\s*데|안\s*찍"
    r"|미출력|미발급|미포함|미사용|미제공|미적립|미개봉|불필요|필요\s*없|필요없|제외|괜찮|아니오|아니요"
    r"|데우지\s*않|자르지\s*않|받지\s*않|찍지\s*않|지\s*마|마세요|말고|말아|않기|않음|빼고|빼주"
    r"|선택\s*안\s*함|선택안함|무가당|안\s*매운|안\s*맵|순한|나중|추후|다음에|식힌\s*상태"
    r"|(?:\s|\()x(?:\)|$)|\bno\b|\bnone\b|\bskip\b)"
)
_SIDE_OPT_IN_RE = re.compile(
    r"(?:필요해요|필요\s*해요|필요(?!\s*없)|있음|포함|출력(?!\s*안)|발급|챙겨"
    r"|데우기|데워|따뜻하게|오븐|커팅|컷팅|잘라|등분|반갈|토스팅|굽기|구워|선물\s*포장|보냉"
    r"|개인\s*컵|텀블러|리유저블|큰\s*글씨|큰\s*글자|큰\s*화면|확대|저자세|낮은\s*화면|켜기|\bon\b"
    r"|아주\s*매운|아주\s*맵|불닭|매우\s*맵|(?:\s|\()o(?:\)|$)|\byes\b)"
)
_SIDE_EXTRA_PRODUCT_RE = re.compile(
    r"(?:추가\s*주문|메뉴\s*추가|상품\s*추가|샷\s*추가|쿠키\s*추가|사이드\s*추가"
    r"|디저트\s*추가|음료\s*추가|치즈\s*추가|토핑\s*추가|펄\s*추가|세트|콤보)"
)
_SIDE_MEMBER_RE = re.compile(
    r"(?:포인트|회원|멤버십|로그인|휴대폰|전화번호|쿠폰|할인권|제휴|바코드|\bpoint\b|\bcoupon\b|\bmember\b)"
)

_SIZE_SHORT_RE = re.compile(r"(?:숏|\bshort\b)")
_SIZE_TALL_RE = re.compile(r"(?:톨|\btall\b)")
_SIZE_GRANDE_RE = re.compile(r"(?:그란데|\bgrande\b)")
_SIZE_VENTI_RE = re.compile(r"(?:벤티|\bventi\b)")
_SIZE_XL_RE = re.compile(r"(?:엑스라지|\bxl\b|\(xl\)|특대|특곱빼기|점보|\bjumbo\b|메가|\bmega\b|대용량|자이언트)")
_SIZE_L_RE = re.compile(
    r"(?:라지|\blarge\b|\(l\)|l사이즈|큰\s*컵|큰\s*사이즈|큰거|곱빼기|곱배기|대자|업사이즈|사이즈업|빅|\bbig\b|많이)"
)
_SIZE_EXPLICIT_L_RE = re.compile(r"(?:라지|\blarge\b|\(l\)|l사이즈|\bl\b)")
_SIZE_S_RE = re.compile(
    r"(?:스몰|\bsmall\b|\(s\)|s사이즈|작은\s*컵|작은\s*사이즈|작은거|소자|미니|\bmini\b|주니어|하프)"
)
_SIZE_M_RE = re.compile(
    r"(?:미디엄|\bmedium\b|레귤러|\bregular\b|\(m\)|\(r\)|m사이즈|r사이즈|중자|보통|기본\s*사이즈|기본\s*컵|표준|일반|오리지널)"
)

_NEG_REFUSE_RE = re.compile(
    r"(?:추가\s*안\s*함|선택\s*안\s*함|적립\s*안\s*함|적용\s*안\s*함|미적립|미사용|사용\s*안\s*함"
    r"|안\s*함|안\s*할래|안\s*할게|안\s*해요|안\s*찍|없이\s*결제|없이\s*진행|없이\s*주문|추가\s*없이|적립\s*없이"
    r"|쿠폰\s*없음|포인트\s*없음|추가\s*없음|없음|아니오|아니요|괜찮습니다|괜찮아요|필요\s*없"
    r"|건너뛰|넘어가|넘기기|생략|다음에|다음번|나중|추후|이따|비회원|패스|스킵|\bno\b|\bskip\b)"
)
_CARD_PAY_RE = re.compile(r"(?:신용\s*/?\s*체크\s*카드|신용카드|체크카드|카드\s*결제|ic\s*카드|\bcard\b)")
_PAY_INFO_RE = re.compile(r"(?:결제\s*금액|총\s*결제|결제\s*예정|합계|총액|금액\s*확인|결제\s*수단을\s*선택)")
_PAY_CTA_RE = re.compile(
    r"(?:결제\s*하기|계산\s*하기|바로\s*결제|주문\s*확정\s*및\s*결제|주문\s*확정"
    r"|결제\s*이동|결제\s*진행|결제\s*수단|주문\s*완료|\bpay\b|\bpayment\b)"
)
_NON_CARD_PAY_RE = re.compile(
    r"(?:현금(?!\s*영수증)|\bcash\b|계좌\s*이체|무통장|카카오\s*페이|네이버\s*페이|토스\s*페이|토스|삼성\s*페이|애플\s*페이"
    r"|제로\s*페이|페이코|기프티콘|모바일\s*쿠폰|모바일\s*교환|상품권|간편\s*결제|\bqr\b"
    r"|포인트\s*결제|교통\s*카드|선불\s*카드|쿠폰\s*결제|바코드\s*결제)"
)
_CART_OPEN_RE = re.compile(
    r"(?:장바구니|주문서\s*보기|주문서\s*확인|주문서\s*\(?\d|주문함|주문\s*내역|주문\s*확인|주문\s*목록|내\s*주문|\bcart\b|\bbasket\b)"
)
_CONFIRM_HEADING_RE = re.compile(
    r"(?:온도\s*선택|사이즈\s*선택|옵션\s*선택|메뉴\s*선택|상품\s*선택|수량\s*선택|선택해\s*주세요|확인해\s*주세요)"
)
_CONFIRM_STRONG_RE = re.compile(
    r"(?:장바구니\s*담기|주문서\s*담기|주문서에\s*담기|장바구니에\s*담기|장바구니\s*추가"
    r"|주문에\s*추가|주문\s*담기|메뉴\s*담기|카트(?:에)?\s*담기|선택\s*완료|옵션\s*완료|^담기$|\badd\s*to\s*cart\b)"
)
_CONFIRM_STEP_RE = re.compile(r"(?:다음\s*단계|옵션\s*확인)")
_CART_ADD_SAFE_RE = re.compile(r"(?:장바구니\s*추가|주문에\s*추가|장바구니\s*담기|주문서.*담기)")

_FORB_STAFF_RE = re.compile(r"(?:직원\s*호출(?:\s*벨)?|직원\s*부르|직원\s*문의|관리자|도움\s*요청|\bstaff\b|\bhelp\b|\bcall\b)")
_FORB_CANCEL_RE = re.compile(
    r"(?:주문\s*취소|전체\s*취소|취소|처음으로|이전\s*화면|이전\s*단계|뒤로|돌아가기|초기화|\bcancel\b|\bback\b|\bhome\b|\bprev\b)"
)
_FORB_QTY_RE = re.compile(
    r"(?:수량\s*증가|수량\s*감소|수량\s*변경|수량\s*추가|전체\s*삭제|삭제|비우기|(?<!곱)빼기"
    r"|\d+\s*개\s*추가|2개|3개|\bdelete\b|\bremove\b|\bclear\b)"
)
_FORB_LANG_RE = re.compile(
    r"(?:\benglish\b|\beng\b|\blanguage\b|\bchinese\b|\bjapanese\b|\bchn\b|\bjpn\b"
    r"|中文|中国|日本語|영어|영문|중국어|중문|일본어|일문|베트남어|외국어|언어\s*변경)"
)
_FORB_MEMBER_RE = re.compile(
    r"(?:포인트|적립|스탬프|회원\s*가입|회원\s*로그인|멤버십|로그인|휴대폰|전화번호|번호\s*입력"
    r"|쿠폰|할인권|제휴\s*할인|바코드\s*스캔|영수증|\bpoint\b|\bpoints\b|\bcoupon\b|\bmember\b|\bmembership\b|\breceipt\b)"
)
_FORB_EXTRA_RE = re.compile(
    r"(?:세트|콤보|\bset\b|\bcombo\b|샷\s*추가|시럽\s*추가|휘핑|토핑|펄\s*추가|치즈\s*추가"
    r"|쿠키\s*추가|사이드\s*추가|디저트\s*추가|음료\s*추가|소스\s*추가|메뉴\s*추가|상품\s*추가"
    r"|추가\s*주문|더\s*담기|메뉴\s*더\s*보기|다른\s*메뉴|얼음\s*많이|얼음\s*적게|연하게|진하게"
    r"|매운맛|순한맛|추가하기)"
)
_FORB_HEADING_RE = re.compile(
    r"(?:결제\s*금액|총\s*결제|결제\s*예정|합계|총액|메뉴\s*분류|온도\s*선택|사이즈\s*선택|옵션\s*선택|옵션을\s*선택|장바구니가\s*비어)"
)
_AD_POPUP_RE = re.compile(
    r"(?:오늘\s*하루\s*보지|이벤트|할인\s*안내|프로모션|광고|추천\s*메뉴|함께\s*드시면|스탬프|적립|멤버십|쿠키\s*추가|치즈스틱)"
)
_SINGLE_ITEM_RE = re.compile(r"(?:단품|\bsingle\b)")
_KEEP_ORDER_RE = re.compile(r"(?:계속\s*주문|계속\s*하기|주문\s*계속|주문\s*유지)")
_NEXT_PAGE_RE = re.compile(r"(?:다음\s*페이지|다음\s*화면|다음|\bnext\b)")
_START_ORDER_RE = re.compile(r"(?:주문\s*시작|시작\s*하기|화면을\s*터치|화면을\s*눌러|터치해\s*주세요|\bstart\b|\btouch\b)")
_RESET_HARD_RE = re.compile(r"(?:처음으로|전체\s*삭제|주문\s*취소|전체\s*취소)")
_RESET_DEL_RE = re.compile(r"(?:삭제|비우기)")
_RESET_MENU_RE = re.compile(r"(?:메뉴로\s*돌아가기)")
_ACTION_WORD_RE = re.compile(r"(?:담기|완료|결제|계산)")

# Known ASCII words that legitimately appear on Korean kiosks
_KNOWN_ASCII = frozenset({
    "hot", "ice", "iced", "only", "best", "new", "hit", "md", "pick", "set",
    "single", "combo", "plus", "minus", "small", "medium", "regular", "large",
    "tall", "grande", "venti", "short", "mini", "jumbo", "mega", "big", "king",
    "s", "m", "l", "r", "xl", "xs", "take", "out", "takeout", "to", "go",
    "togo", "for", "here", "eat", "in", "eatin", "dine", "dinein", "card",
    "ic", "pay", "payment", "order", "cart", "basket", "menu", "next", "prev",
    "back", "home", "close", "cancel", "clear", "delete", "remove", "ok", "yes",
    "no", "skip", "done", "confirm", "select", "add", "more", "start", "touch",
    "coffee", "espresso", "americano", "latte", "mocha", "tea", "ade", "juice",
    "smoothie", "frappe", "shake", "drink", "drinks", "beverage", "noncoffee",
    "non", "bakery", "dessert", "cake", "cookie", "bread", "burger", "chicken",
    "side", "sides", "snack", "food", "rice", "noodle", "salad", "sandwich",
    "cold", "brew", "coldbrew", "decaf", "signature", "special", "classic",
    "english", "eng", "en", "korean", "kor", "kr", "language", "lang",
    "chinese", "japanese", "jpn", "chn", "staff", "help", "call", "cash",
    "point", "points", "coupon", "member", "membership", "qr", "barcode",
    "receipt", "apple", "samsung", "kakao", "naver", "toss", "zero", "payco",
    "cup", "mug", "size", "temp", "option", "options", "extra", "extras",
    "shot", "syrup", "whip", "milk", "oat", "soy", "vanilla", "caramel",
    "choco", "chocolate", "matcha", "berry", "peach", "lemon", "mango",
    "cola", "coke", "sprite", "cider", "soda", "water", "fries",
})

# Flavor / variant modifiers that distinguish one menu item from another
_ITEM_MODIFIERS = frozenset({
    "디카페인", "헤이즐넛", "바닐라", "카라멜", "캐러멜", "연유", "꿀", "허니",
    "돌체", "초코", "초콜릿", "화이트", "모카", "딸기", "생딸기", "망고",
    "청포도", "자몽", "레몬", "복숭아", "유자", "말차", "녹차", "흑당",
    "오트", "두유", "아몬드", "코코넛", "치즈", "로제", "짜장", "매운",
    "순한", "크림", "슈크림", "달고나", "솔티드", "마늘", "갈릭", "불고기",
    "새우", "베이컨", "더블", "트리플", "스페셜", "프리미엄", "시그니처",
    "참치", "돈까스", "김치", "제육", "고구마", "옥수수", "야채", "오징어",
    "블루베리", "키위", "수박", "오렌지", "사과", "배", "생강", "대추",
    "민트", "얼그레이", "캐모마일", "페퍼민트", "히비스커스", "루이보스",
    "자스민", "바나나", "피스타치오", "토피넛", "곡물", "미숫가루", "흑임자",
    "단호박", "요거트", "자바칩", "쿠키", "오레오", "에스프레소", "콜드브루",
    "decaf", "vanilla", "caramel", "hazelnut", "white", "double", "cheese",
})

_CATEGORY_GROUPS: dict[str, tuple[str, ...]] = {
    "coffee": (
        "아메리카노", "에스프레소", "카페라떼", "바닐라라떼", "카라멜마키아토",
        "마키아토", "마끼아또", "카푸치노", "카페모카", "모카", "콜드브루",
        "플랫화이트", "아인슈페너", "슈페너", "돌체라떼", "연유라떼", "롱블랙",
        "디카페인", "라떼", "커피", "americano", "espresso", "coffee",
        "coldbrew", "latte", "mocha",
    ),
    "tea": (
        "녹차", "말차", "홍차", "얼그레이", "캐모마일", "페퍼민트", "히비스커스",
        "루이보스", "자스민", "유자차", "생강차", "대추차", "쌍화차", "모과차",
        "매실차", "오미자차", "레몬차", "자몽차", "복숭아차", "아이스티",
        "밀크티", "버블티", "흑당버블티", "차이티", "콤부차", "식혜", "수정과",
        "전통차", "허브티", "차", "티", "tea",
    ),
    "noncoffee": (
        "초코라떼", "핫초코", "아이스초코", "코코아", "말차라떼", "녹차라떼",
        "고구마라떼", "곡물라떼", "미숫가루", "딸기라떼", "흑당라떼", "토피넛라떼",
        "밀크티", "버블티", "초코", "논커피", "베버리지", "noncoffee",
    ),
    "ade_juice": (
        "에이드", "레몬에이드", "자몽에이드", "청포도에이드", "오렌지주스",
        "딸기주스", "수박주스", "망고주스", "사과주스", "주스", "쥬스", "착즙",
        "ade", "juice",
    ),
    "smoothie_shake": (
        "스무디", "프라페", "프라푸치노", "블렌디드", "쉐이크", "밀크쉐이크",
        "요거트스무디", "딸기스무디", "망고스무디", "자바칩", "빙수", "팥빙수",
        "smoothie", "frappe", "shake",
    ),
    "soft_drink": (
        "콜라", "제로콜라", "사이다", "스프라이트", "환타", "탄산수", "탄산",
        "생수", "우유", "두유", "식혜", "아이스티", "에이드", "주스", "음료",
        "드링크", "cola", "coke", "cider", "sprite", "soda", "drink", "water",
    ),
    "burger": (
        "버거", "햄버거", "불고기버거", "치즈버거", "새우버거", "치킨버거",
        "와퍼", "샌드위치", "파니니", "토스트", "핫도그", "burger", "sandwich",
    ),
    "chicken": (
        "치킨", "후라이드", "양념치킨", "순살", "닭강정", "너겟", "치킨너겟",
        "텐더", "치킨텐더", "윙", "봉", "chicken",
    ),
    "side": (
        "감자튀김", "양념감자", "포테이토", "프라이", "치즈스틱", "치즈볼",
        "어니언링", "코울슬로", "콘샐러드", "너겟", "텐더", "소떡소떡",
        "만두", "군만두", "김말이", "오징어튀김", "새우튀김", "고구마튀김",
        "야채튀김", "튀김", "사이드", "스낵", "fries", "side",
    ),
    "bunsik": (
        "떡볶이", "쌀떡볶이", "치즈떡볶이", "로제떡볶이", "라볶이", "순대",
        "어묵", "오뎅", "김밥", "참치김밥", "치즈김밥", "쫄면", "라면",
        "우동", "국수", "잔치국수", "비빔국수", "칼국수", "냉면", "수제비",
        "분식",
    ),
    "gimbap_fried": (
        "김밥", "참치김밥", "치즈김밥", "돈까스김밥", "야채김밥", "튀김",
        "새우튀김", "김말이", "오징어튀김", "고구마튀김", "야채튀김", "만두",
    ),
    "meal": (
        "김치찌개", "된장찌개", "순두부찌개", "부대찌개", "찌개", "설렁탕",
        "갈비탕", "곰탕", "육개장", "국밥", "순대국", "해장국", "비빔밥",
        "돌솥비빔밥", "제육덮밥", "불고기덮밥", "덮밥", "규동", "가츠동",
        "돈까스", "카레", "오므라이스", "볶음밥", "죽", "샐러드", "포케",
        "파스타", "피자", "정식", "식사", "밥", "면", "국", "탕",
    ),
    "bakery_dessert": (
        "크루아상", "크로와상", "소금빵", "식빵", "바게트", "치아바타",
        "베이글", "스콘", "마들렌", "휘낭시에", "까눌레", "타르트", "에그타르트",
        "마카롱", "쿠키", "초코칩쿠키", "브라우니", "머핀", "도넛", "꽈배기",
        "호두과자", "붕어빵", "와플", "크로플", "케이크", "치즈케이크",
        "티라미수", "푸딩", "아이스크림", "젤라토", "소프트콘", "베이커리",
        "디저트", "빵", "과자", "bakery", "dessert", "cake", "cookie", "bread",
    ),
}

_TAB_GROUP_MAP: tuple[tuple[str, str, float], ...] = (
    ("에스프레소", "coffee", 1.0),
    ("콜드브루", "coffee", 1.0),
    ("커피", "coffee", 1.0),
    ("coffee", "coffee", 1.0),
    ("espresso", "coffee", 1.0),
    ("전통차", "tea", 1.0),
    ("허브티", "tea", 1.0),
    ("블렌딩", "tea", 0.9),
    ("티", "tea", 0.95),
    ("차", "tea", 0.95),
    ("tea", "tea", 0.95),
    ("논커피", "noncoffee", 1.0),
    ("noncoffee", "noncoffee", 1.0),
    ("라떼", "noncoffee", 0.8),
    ("에이드", "ade_juice", 1.0),
    ("주스", "ade_juice", 1.0),
    ("쥬스", "ade_juice", 1.0),
    ("ade", "ade_juice", 1.0),
    ("juice", "ade_juice", 1.0),
    ("스무디", "smoothie_shake", 1.0),
    ("프라페", "smoothie_shake", 1.0),
    ("블렌디드", "smoothie_shake", 1.0),
    ("쉐이크", "smoothie_shake", 1.0),
    ("빙수", "smoothie_shake", 1.0),
    ("smoothie", "smoothie_shake", 1.0),
    ("shake", "smoothie_shake", 1.0),
    ("탄산", "soft_drink", 1.0),
    ("음료", "soft_drink", 0.72),
    ("드링크", "soft_drink", 0.72),
    ("베버리지", "soft_drink", 0.72),
    ("drink", "soft_drink", 0.72),
    ("beverage", "soft_drink", 0.72),
    ("버거", "burger", 1.0),
    ("햄버거", "burger", 1.0),
    ("샌드위치", "burger", 1.0),
    ("burger", "burger", 1.0),
    ("sandwich", "burger", 1.0),
    ("치킨", "chicken", 1.0),
    ("chicken", "chicken", 1.0),
    ("사이드", "side", 1.0),
    ("스낵", "side", 0.95),
    ("side", "side", 1.0),
    ("김밥", "gimbap_fried", 1.0),
    ("튀김", "gimbap_fried", 1.0),
    ("떡볶이", "bunsik", 1.0),
    ("분식", "bunsik", 0.95),
    ("라면", "bunsik", 0.95),
    ("면류", "bunsik", 0.9),
    ("국수", "bunsik", 0.95),
    ("식사", "meal", 0.9),
    ("덮밥", "meal", 1.0),
    ("국밥", "meal", 1.0),
    ("찌개", "meal", 1.0),
    ("돈까스", "meal", 1.0),
    ("정식", "meal", 0.9),
    ("샐러드", "meal", 1.0),
    ("파스타", "meal", 1.0),
    ("피자", "meal", 1.0),
    ("베이커리", "bakery_dessert", 1.0),
    ("디저트", "bakery_dessert", 0.95),
    ("케이크", "bakery_dessert", 1.0),
    ("빵", "bakery_dessert", 1.0),
    ("구움과자", "bakery_dessert", 1.0),
    ("아이스크림", "bakery_dessert", 1.0),
    ("bakery", "bakery_dessert", 1.0),
    ("dessert", "bakery_dessert", 0.95),
)

_PROTECTED_EXACT = frozenset({
    "닫기", "담기", "샷", "핫", "매장", "포장", "단품", "상품", "소", "중", "대",
    "삭제", "결제", "취소", "추가", "이전", "다음", "확인", "선택", "주문",
    "세트", "현금", "카드", "적립", "쿠폰", "회원", "호출", "직원", "닫힘",
})
_VALID_SINGLE_KR = frozenset({
    "소", "중", "대", "특", "핫", "온", "냉", "차", "티", "빵", "밥",
    "면", "물", "예", "네", "톨", "숏", "빅", "킹", "큰", "홈", "홀",
})
_ALLOWED_ORIGIN_PREFIXES = frozenset({
    "분식", "커피", "음료", "메뉴", "추천", "인기", "대표", "신메뉴",
    "국내산", "수제", "전통", "유기농", "제주", "고흥",
})
_COMPOUND_SUFFIXES = (
    "라떼", "에이드", "주스", "스무디", "티", "차", "케이크", "빵",
    "쿠키", "버거", "김밥", "떡볶이", "튀김", "세트", "쉐이크",
)
_PRODUCT_KWS: frozenset[str] = frozenset(
    kw for kws in _CATEGORY_GROUPS.values() for kw in kws if len(kw) >= 2
)
_TAB_KWS: frozenset[str] = frozenset(kw for kw, _, _ in _TAB_GROUP_MAP if len(kw) >= 2)


def _to_jamo(text: str, loose: bool = False) -> str:
    out: list[str] = []
    for ch in text:
        code = ord(ch)
        if _S_BASE <= code <= _S_END:
            s_idx = code - _S_BASE
            out.append(_CHO[s_idx // _N_COUNT])
            out.append(_JUNG[(s_idx % _N_COUNT) // _T_COUNT])
            jong = _JONG[s_idx % _T_COUNT]
            if jong:
                out.append(jong)
        else:
            out.append(ch)
    res = "".join(out)
    return res.translate(_LOOSE_JAMO) if loose else res


def _jamo_similarity(a: str, b: str) -> float:
    if a == b:
        return 1.0
    ja = _to_jamo(a, loose=True)
    jb = _to_jamo(b, loose=True)
    if ja == jb:
        return 0.98
    la, lb = len(ja), len(jb)
    if la == 0 or lb == 0:
        return 0.0
    max_len = la if la >= lb else lb
    if abs(la - lb) > max_len * 0.35:
        return 0.0
    prev = list(range(lb + 1))
    for i, ca in enumerate(ja, 1):
        curr = [i] + [0] * lb
        for j, cb in enumerate(jb, 1):
            v_del = prev[j] + 1
            v_ins = curr[j - 1] + 1
            v_sub = prev[j - 1] + (0 if ca == cb else 1)
            curr[j] = v_del if v_del <= v_ins and v_del <= v_sub else (
                v_ins if v_ins <= v_sub else v_sub
            )
        prev = curr
    return 1.0 - (prev[lb] / max_len)


def _apply_ocr_fixes(text: str) -> str:
    out = text
    for bad, good in _OCR_FIXES:
        if bad in out:
            out = out.replace(bad, good)
    return out


def _preprocess(raw: object) -> dict:
    s = unicodedata.normalize("NFKC", "" if raw is None else str(raw)).strip()
    has_price = bool(_PRICE_RE.search(s))
    no_price = _PRICE_RE.sub(" ", s)
    no_badge = _COUNT_BADGE_RE.sub(" ", no_price)
    no_num = _NUM_PREFIX_RE.sub("", no_badge.strip())
    clean = _LEAD_NOISE_RE.sub("", no_num).strip()
    clean_fixed = _apply_ocr_fixes(clean)
    if _HANGUL_RE.search(clean_fixed):
        clean_fixed = _STRAY_ASCII_RE.sub(" ", clean_fixed).strip()
        clean_fixed = _STRAY_LEAD_L_RE.sub("", clean_fixed).strip()
    low = _WS_RE.sub(" ", clean_fixed.lower()).strip()
    compact = _STR_JUNK_RE.sub("", low)
    tokens = [t for t in _SPLIT_TOK_RE.split(low) if t]
    return {
        "raw": s,
        "clean": clean_fixed,
        "low": low,
        "compact": compact,
        "tokens": tokens,
        "has_price": has_price,
    }


def _is_unreadable(info: dict, req_compact: str) -> bool:
    raw = info["raw"]
    low = info["low"]
    compact = info["compact"]
    if not raw or not compact:
        return True
    if "\ufffd" in raw or "□" in raw or "■" in raw:
        return True
    if _QMARK_INNER_RE.search(raw):
        return True
    if raw.count("?") >= 2 or raw.strip() == "?":
        return True
    if _CJK_LANG_RE.search(raw):
        return False

    hangul_chars = _HANGUL_RE.findall(low)
    jamo_chars = _COMPAT_JAMO_RE.findall(raw)
    ascii_words = _ASCII_WORD_RE.findall(low)

    if not hangul_chars and not ascii_words:
        return True
    if jamo_chars and (len(jamo_chars) >= 2 or len(jamo_chars) >= len(hangul_chars)):
        return True

    if hangul_chars:
        joined = "".join(hangul_chars)
        std_count = len(joined.encode("euc-kr", "ignore")) // 2
        non_std = len(hangul_chars) - std_count
        if non_std >= 1 and (non_std / len(hangul_chars)) >= 0.5:
            return True

    if not hangul_chars and ascii_words:
        if req_compact and (req_compact in compact or compact in req_compact):
            return False
        if any(w in _KNOWN_ASCII for w in ascii_words):
            return False
        return True

    if len(hangul_chars) == 1 and not ascii_words and len(compact) == 1:
        if compact not in _VALID_SINGLE_KR:
            return True

    return False


def _strip_temp_badges(text: str) -> str:
    t = _TEMP_STRIP_EN_RE.sub(" ", text)
    t = _TEMP_STRIP_KR_RE.sub(" ", t)
    return _WS_RE.sub(" ", t).strip()


def _detect_temp_polarity(low: str, compact: str, tokens: list[str]) -> str | None:
    if _REHEAT_WORD_RE.search(low):
        return None
    if _TEMP_BOTH_RE.search(low):
        return "BOTH"
    is_hot = bool(
        _TEMP_HOT_RE.search(low)
        or compact in {"핫", "온", "hot"}
        or "핫" in tokens
        or "hot" in tokens
    )
    is_ice = bool(
        _TEMP_ICE_RE.search(low)
        or compact in {"아이스", "냉", "ice"}
        or "ice" in tokens
        or "아이스" in tokens
    )
    if is_hot and is_ice:
        return "BOTH"
    if is_hot:
        return "HOT"
    if is_ice:
        return "ICE"
    return None


def _build_req_meta(req_name: str) -> dict:
    req_info = _preprocess(req_name)
    req_core = _strip_temp_badges(req_info["low"])
    req_core_c = _STR_JUNK_RE.sub("", req_core) or req_info["compact"]
    req_tokens = [t for t in _SPLIT_TOK_RE.split(req_core) if t]
    return {
        "info": req_info,
        "core": req_core,
        "core_c": req_core_c,
        "tokens": req_tokens,
        "has_ice": ("아이스" in req_info["low"]) or ("ice" in req_info["tokens"]),
        "has_hot": ("핫" in req_info["low"]) or ("hot" in req_info["tokens"]),
    }


def _item_match_score(info: dict, req_meta: dict, req_temp: str | None) -> float:
    req_core_c = req_meta["core_c"]
    if not req_core_c:
        return 0.0

    low = info["low"]
    compact = info["compact"]
    tokens = info["tokens"]

    if any(k in low for k in ("세트", "콤보", "추가", "적립", "결제", "계산", "취소", "삭제", "호출", "닫기")):
        return 0.0

    pol = _detect_temp_polarity(low, compact, tokens)
    if req_temp == "HOT" and pol == "ICE" and not req_meta["has_ice"]:
        return 0.0
    if req_temp == "ICE" and pol == "HOT" and not req_meta["has_hot"]:
        return 0.0

    opt_core = _strip_temp_badges(low)
    opt_core_c = _STR_JUNK_RE.sub("", opt_core)
    if not opt_core_c:
        return 0.0

    if opt_core_c == req_core_c:
        bonus = 0.04 if (req_temp and pol == req_temp) else 0.0
        return min(1.0, 0.96 + bonus)

    opt_tokens = [t for t in _SPLIT_TOK_RE.split(opt_core) if t]
    req_tokens = req_meta["tokens"]

    pos = opt_core_c.find(req_core_c)
    if pos != -1 and len(req_core_c) >= 2:
        prefix = opt_core_c[:pos]
        suffix = opt_core_c[pos + len(req_core_c):]
        if prefix:
            for mod in _ITEM_MODIFIERS:
                if mod in prefix and mod not in req_core_c:
                    return 0.0
            if _HANGUL_RE.search(prefix) and prefix not in _ALLOWED_ORIGIN_PREFIXES:
                return 0.0
            return 0.80
        if suffix:
            if any(suffix.startswith(m) for m in _COMPOUND_SUFFIXES):
                if suffix[:2] not in req_core_c:
                    return 0.0
            bonus = 0.03 if (req_temp and pol == req_temp) else 0.0
            return min(0.95, 0.90 + bonus)

    if len(req_tokens) >= 2:
        matched = 0
        for rt in req_tokens:
            if rt in opt_core_c or any(
                len(rt) >= 2 and len(ot) >= 2 and abs(len(rt) - len(ot)) <= 1 and _jamo_similarity(rt, ot) >= 0.82
                for ot in opt_tokens[:5]
            ):
                matched += 1
        if matched == len(req_tokens):
            for ot in opt_tokens[:2]:
                for mod in _ITEM_MODIFIERS:
                    if mod in ot and mod not in req_core_c:
                        return 0.0
            return 0.88

    if len(req_core_c) >= 3:
        candidates = [opt_core_c]
        if len(opt_core_c) > len(req_core_c) + 1:
            candidates.append(opt_core_c[:len(req_core_c) + 1])
            candidates.append(opt_core_c[:len(req_core_c)])
        if opt_tokens:
            candidates.append(opt_tokens[0])
            if len(opt_tokens) >= 2:
                candidates.append(opt_tokens[0] + opt_tokens[1])
        best_sim = 0.0
        for cand in candidates:
            if cand in _PROTECTED_EXACT or abs(len(cand) - len(req_core_c)) > 2:
                continue
            sim = _jamo_similarity(req_core_c, cand)
            if sim > best_sim:
                best_sim = sim
        if best_sim >= 0.82:
            for ot in opt_tokens[:2]:
                for mod in _ITEM_MODIFIERS:
                    if mod in ot and mod not in req_core_c:
                        return 0.0
            return 0.72 + (best_sim - 0.82) * 1.1

    return 0.0


def _infer_item_groups(req_meta: dict) -> dict[str, float]:
    compact = req_meta["core_c"]
    scores: dict[str, float] = {}

    for group, keywords in _CATEGORY_GROUPS.items():
        best = 0.0
        for kw in keywords:
            if len(kw) == 1:
                if compact.endswith(kw) and len(compact) >= 2:
                    best = max(best, 0.85)
            elif kw in compact:
                spec = 1.0 if len(kw) >= 3 else 0.90
                best = max(best, spec)
        if best > 0:
            scores[group] = best

    if "라떼" in compact:
        if any(k in compact for k in ("카페", "바닐라", "카라멜", "캐러멜", "돌체", "연유", "헤이즐넛", "에스프레소", "디카페인", "아몬드라떼", "오트라떼")):
            scores["coffee"] = 1.0
            scores.pop("noncoffee", None)
        elif any(k in compact for k in ("초코", "말차", "녹차", "고구마", "곡물", "딸기", "흑당", "토피넛", "미숫가루")):
            scores["noncoffee"] = 1.0
            scores.pop("coffee", None)

    if any(k in compact for k in ("아이스티", "유자차", "캐모마일", "얼그레이", "녹차", "홍차", "페퍼민트", "식혜")):
        scores["tea"] = 1.0
        scores.setdefault("soft_drink", 0.7)

    if any(g in scores for g in ("coffee", "tea", "noncoffee", "ade_juice", "smoothie_shake")):
        scores.setdefault("soft_drink", 0.55)

    return scores


def _category_match_score(
    info: dict,
    req_meta: dict,
    req_temp: str | None,
    item_groups: dict[str, float],
) -> float:
    low = info["low"]
    compact = info["compact"]
    if not compact or info["has_price"]:
        return 0.0
    if _ONLY_BADGE_RE.search(low):
        return 0.0
    pol = _detect_temp_polarity(low, compact, info["tokens"])
    if pol in {"HOT", "ICE"} and req_temp and pol != req_temp:
        return 0.0
    if any(k in low for k in ("메뉴 분류", "카테고리 선택", "메뉴 선택", "상품 선택", "결제", "계산", "취소", "삭제", "호출", "닫기", "적립", "추가", "담기", "포장", "매장")):
        return 0.0

    req_c = req_meta["core_c"]
    parts = [p for p in _SPLIT_TAB_RE.split(low) if p]
    if not parts:
        return 0.0

    best = 0.0
    for part in parts:
        pc = _STR_JUNK_RE.sub("", part)
        if not pc:
            continue
        if len(pc) >= 2 and pc in req_c and pc != req_c:
            best = max(best, 0.98)
            continue
        if pc == req_c and pol is None:
            best = max(best, 0.98)
            continue
        for tab_kw, group, tab_spec in _TAB_GROUP_MAP:
            if tab_kw in {"커피", "coffee"} and ("논커피" in pc or "noncoffee" in pc):
                continue
            if group not in item_groups:
                continue
            matched = False
            if len(tab_kw) == 1:
                matched = (pc == tab_kw)
            elif tab_kw == pc or tab_kw in pc:
                matched = True
            elif len(tab_kw) >= 2 and len(pc) >= 2 and pc not in _PROTECTED_EXACT:
                if abs(len(tab_kw) - len(pc)) <= 1 and _jamo_similarity(tab_kw, pc) >= 0.82:
                    matched = True
            if matched:
                score = item_groups[group] * tab_spec
                if group == "soft_drink" and tab_kw in {"음료", "드링크", "베버리지", "drink", "beverage"}:
                    if any(g in item_groups for g in ("coffee", "tea", "noncoffee", "ade_juice", "smoothie_shake")):
                        score *= 0.75
                best = max(best, score)
    return best


def _togo_polarity(info: dict) -> str | None:
    low = info["low"]
    compact = info["compact"]
    if _PACKAGING_STYLE_RE.search(low) or _PICKUP_SPOT_RE.search(low):
        return None
    togo_hit = bool(_TOGO_RE.search(low))
    indoor_hit = bool(_HERE_INDOOR_RE.search(low)) or compact in {"홀", "여기", "매장", "식사"}
    verb_here_hit = bool(_HERE_VERB_RE.search(low))
    if togo_hit and indoor_hit:
        return None
    if togo_hit:
        return "togo"
    if indoor_hit or verb_here_hit:
        return "here"
    return None


def _size_tier_info(info: dict) -> tuple[int | None, str | None]:
    low = info["low"]
    compact = info["compact"]
    tokens = info["tokens"]

    if any(k in low for k in (
        "세트", "콤보", "사이즈 선택", "양 선택", "선택해 주세요", "얼음",
        "매운", "순한", "보통맛", "맵게", "안 맵", "덜 맵", "당도", "달게",
        "연하게", "진하게", "샷", "시럽", "휘핑", "소스", "봉투", "포장", "영수증",
        "글씨", "글자", "화면", "모드", "보기", "텍스트", "폰트", "배율", "높이",
        "인원", "명", "연령", "나이", "호출", "수령", "픽업", "알림", "진동벨",
        "번호표", "뚜껑", "리드", "커팅", "컷팅", "등분", "조각", "통째", "통으로",
        "데우", "데워", "굽기", "토스팅", "도장", "스탬프", "적립", "음성", "소리",
    )):
        return None, None

    if _SIZE_SHORT_RE.search(low):
        return 0, "starbucks"
    if _SIZE_TALL_RE.search(low):
        return 1, "starbucks"
    if _SIZE_GRANDE_RE.search(low):
        return 2, "starbucks"
    if _SIZE_VENTI_RE.search(low):
        return 3, "starbucks"

    if _SIZE_XL_RE.search(low) or compact in {"특", "xl"}:
        return 3, "explicit"
    if _SIZE_L_RE.search(low) or compact in {"대", "l", "라지", "큰"} or "l" in tokens:
        return 2, "explicit"
    if _SIZE_S_RE.search(low) or compact in {"소", "s", "스몰", "작은"} or "s" in tokens:
        return 0, "explicit"
    if (
        _SIZE_M_RE.search(low)
        or compact in {"중", "m", "r", "기본", "보통", "레귤러", "미디엄"}
        or "m" in tokens
        or "r" in tokens
    ):
        return 1, "explicit"
    return None, None


def _is_negated_refusal(low: str) -> bool:
    return bool(_NEG_REFUSE_RE.search(low))


def _has_explicit_card(low: str, compact: str) -> bool:
    return bool(_CARD_PAY_RE.search(low) or compact == "카드")


def _is_non_card_pay(low: str, compact: str) -> bool:
    if _has_explicit_card(low, compact):
        return False
    return bool(_NON_CARD_PAY_RE.search(low))


def _is_pay_cta(low: str, compact: str) -> tuple[bool, float]:
    if _PAY_INFO_RE.search(low):
        return False, 0.0
    if _has_explicit_card(low, compact):
        return True, 1.0
    if _is_non_card_pay(low, compact):
        return False, 0.0
    if _PAY_CTA_RE.search(low) or compact in {"결제", "계산"}:
        return True, 0.92
    return False, 0.0


def _is_cart_open(low: str) -> bool:
    if any(k in low for k in ("담기", "추가", "비어", "비우기", "삭제")):
        return False
    return bool(_CART_OPEN_RE.search(low))


def _is_confirm_add(info: dict) -> tuple[bool, float]:
    low = info["low"]
    compact = info["compact"]
    tokens = info["tokens"]
    if _is_negated_refusal(low):
        return False, 0.0
    if _CONFIRM_HEADING_RE.search(low):
        return False, 0.0
    if _CONFIRM_STRONG_RE.search(low) or compact in {"담기", "선택완료", "옵션완료"}:
        return True, 1.0
    if _CONFIRM_STEP_RE.search(low):
        return True, 0.88
    if info["has_price"] and (compact in {"선택", "선택하기"} or "선택" in tokens or "선택하기" in tokens):
        return True, 0.92
    if compact in {"선택", "선택하기", "확인", "완료", "적용", "ok", "confirm", "done", "select"}:
        return True, 0.78
    return False, 0.0


def _is_forbidden_base(info: dict) -> str | None:
    low = info["low"]
    compact = info["compact"]

    if _is_negated_refusal(low):
        return None
    if _is_pay_cta(low, compact)[0]:
        return None
    if _CART_ADD_SAFE_RE.search(low):
        return None
    if _FORB_STAFF_RE.search(low) or compact in {"호출", "직원"}:
        return "staff"
    if _FORB_CANCEL_RE.search(low) or compact in {"이전", "홈", "닫기", "x", "close"}:
        return "cancel"
    if _FORB_QTY_RE.search(low) or info["raw"].strip() in {"+", "-", "＋", "－"}:
        return "qty"
    if _FORB_LANG_RE.search(low):
        return "lang"
    if _is_non_card_pay(low, compact):
        return "noncard"
    if _FORB_MEMBER_RE.search(low):
        return "member"
    if _FORB_EXTRA_RE.search(low):
        return "extra"
    if "추가" in low and "장바구니" not in low and "주문서" not in low:
        return "extra"
    if _FORB_HEADING_RE.search(low):
        return "heading"
    return None


def _analyze_spoken(
    spoken: Sequence[str],
    req_meta: dict,
    req_temp: str | None,
    req_size: str | None,
) -> dict:
    togo_done = False
    item_chosen = False
    temp_done = req_temp is None
    size_done = req_size is None
    item_added = False
    in_pay = False

    for utt in spoken or ():
        info = _preprocess(utt)
        low = info["low"]
        compact = info["compact"]
        if not compact:
            continue

        if _RESET_HARD_RE.search(low):
            item_chosen = False
            item_added = False
            temp_done = req_temp is None
            size_done = req_size is None
            in_pay = False
            continue
        if _RESET_DEL_RE.search(low) and item_added:
            item_added = False
            item_chosen = False
            temp_done = req_temp is None
            size_done = req_size is None
            in_pay = False
            continue
        if _RESET_MENU_RE.search(low) and not item_added:
            item_chosen = False
            temp_done = req_temp is None
            size_done = req_size is None
            continue

        if _togo_polarity(info) is not None:
            togo_done = True

        if not item_chosen and _item_match_score(info, req_meta, req_temp) >= 0.72:
            item_chosen = True
            pol = _detect_temp_polarity(low, compact, info["tokens"])
            if req_temp and pol == req_temp:
                temp_done = True
            continue

        if item_chosen:
            pol = _detect_temp_polarity(low, compact, info["tokens"])
            if req_temp and pol == req_temp and not _ACTION_WORD_RE.search(low):
                temp_done = True
            tier, _ = _size_tier_info(info)
            if tier is not None and not _ACTION_WORD_RE.search(low):
                size_done = True

            is_add, add_str = _is_confirm_add(info)
            if is_add and add_str >= 0.85 and "다음 단계" not in low:
                item_added = True
            if _is_cart_open(low):
                item_added = True
            if _is_pay_cta(low, compact)[0]:
                item_added = True
                in_pay = True

    stage = "ADDED" if item_added else ("ITEM_CHOSEN" if item_chosen else "BEFORE_ITEM")
    return {
        "stage": stage,
        "togo_done": togo_done,
        "item_chosen": item_chosen,
        "temp_done": temp_done,
        "size_done": size_done,
        "item_added": item_added,
        "in_pay": in_pay,
        "spoken_empty": not bool(spoken),
    }


def _score_sizes(infos: list[dict], unreadable: list[bool], req_size: str | None) -> dict[int, float]:
    if req_size not in {"S", "M", "L"}:
        return {}
    found: list[tuple[int, int, str]] = []
    for i, info in enumerate(infos):
        if unreadable[i]:
            continue
        tier, fam = _size_tier_info(info)
        if tier is not None and fam is not None:
            found.append((i, tier, fam))
    if not found:
        return {}

    want_rank = {"S": 0, "M": 1, "L": 2}[req_size]
    out: dict[int, float] = {}

    unique_tiers = sorted({t for _, t, _ in found})
    if len(unique_tiers) == 3 and len(found) == 3:
        fams = {fam for _, _, fam in found}
        if fams == {"starbucks"} or unique_tiers == [0, 1, 2]:
            target_tier = unique_tiers[want_rank]
            for i, t, _ in found:
                if t == target_tier:
                    out[i] = 9.0
            return out

    if all(fam == "starbucks" for _, _, fam in found):
        if req_size == "L":
            high = [i for i, t, _ in found if t >= 2]
            if len(high) >= 2:
                return {i: 8.0 for i in high}
            if len(high) == 1:
                return {high[0]: 8.6}
        elif req_size == "M":
            mid = [i for i, t, _ in found if t == 2]
            if len(mid) == 1 and any(t == 1 for _, t, _ in found):
                return {mid[0]: 8.5}
        elif req_size == "S":
            low_s = [i for i, t, _ in found if t == 0]
            if len(low_s) == 1:
                return {low_s[0]: 8.8}
        return {}

    if req_size == "S":
        for i, t, _ in found:
            if t == 0:
                out[i] = 9.0
    elif req_size == "M":
        for i, t, _ in found:
            if t == 1:
                out[i] = 9.0
    elif req_size == "L":
        has_t2 = any(t == 2 for _, t, _ in found)
        has_t3 = any(t == 3 for _, t, _ in found)
        if has_t2 and has_t3:
            explicit_l = [
                i for i, t, _ in found
                if t == 2 and _SIZE_EXPLICIT_L_RE.search(infos[i]["low"])
            ]
            if len(explicit_l) == 1:
                out[explicit_l[0]] = 8.9
            else:
                for i, t, _ in found:
                    if t >= 2:
                        out[i] = 8.0
        elif has_t2:
            for i, t, _ in found:
                if t == 2:
                    out[i] = 9.0
        elif has_t3:
            for i, t, _ in found:
                if t == 3:
                    out[i] = 8.7
    return out


def _has_nonzero_cost(raw: str) -> bool:
    if _PAID_WORD_RE.search(raw):
        return True
    for m in _NONZERO_PRICE_RE.finditer(raw):
        grp = m.group(1) or m.group(2) or m.group(3)
        if grp:
            digits = grp.replace(",", "").replace(".", "")
            if digits.isdigit() and int(digits) > 0:
                return True
    return False


def _is_navigation(info: dict) -> bool:
    return bool(_NAV_ONLY_RE.match(info["low"]))


def _side_domain(low: str) -> str | None:
    for dom, pat in _SIDE_DOMAINS:
        if pat.search(low):
            return dom
    return None


_DISH_GUARD_KWS = (
    "찌개", "국밥", "덮밥", "볶음밥", "비빔밥", "버거", "떡볶이", "김밥",
    "치즈스틱", "어묵스틱", "케이크", "쿠키", "크루아상", "소금빵", "아메리카노",
    "라떼", "감자튀김", "너겟", "파스타", "피자", "돈까스", "라면", "우동", "국수",
    "치킨", "갈비", "닭발", "족발", "보쌈", "칼국수", "냉면", "짬뽕", "짜장",
    "탕수육", "샌드위치", "토스트", "와플", "마카롱", "도넛", "머핀", "베이글",
    "스콘", "에이드", "스무디", "주스", "밀크티", "아이스크림", "빙수", "만두",
    "순대", "어묵", "오뎅", "핫도그", "샐러드",
)


def _looks_like_product_or_tab(info: dict) -> bool:
    compact = info["compact"]
    low = info["low"]
    if not compact:
        return False
    # Explicitly named side items (e.g. "치즈 소스", "갈릭 소스", "컵홀더") are not products
    if _side_domain(low) is not None:
        # Still reject if paired with an unmistakable menu dish word like "매운 치킨", "김치찌개", "소금빵"
        if any(k in compact for k in _DISH_GUARD_KWS):
            return True
        return False
    if compact in _TAB_KWS:
        return True
    for kw in _PRODUCT_KWS:
        if kw in compact:
            return True
    return False


def _choose_togo_opposite(
    infos: list[dict],
    unreadable: list[bool],
    forb_list: list[str | None],
    req_togo: str | None,
    req_meta: dict,
    req_temp: str | None,
) -> int | None:
    """When exactly two sensible options exist, one clearly the opposite of req_togo
    and the other plausibly the wanted dine-in/takeout choice, return the other."""
    if req_togo not in {"togo", "here"} or any(unreadable):
        return None
    opposite = "here" if req_togo == "togo" else "togo"

    # Keep sensible options (exclude pure navigation/cancel/staff/lang; reject if any unreadable)
    sensible: list[int] = []
    for i, info in enumerate(infos):
        if _is_navigation(info) or forb_list[i] in {"cancel", "staff", "lang"}:
            continue
        sensible.append(i)

    if len(sensible) != 2:
        return None

    i0, i1 = sensible
    p0 = _togo_polarity(infos[i0])
    p1 = _togo_polarity(infos[i1])

    # If either already matches wanted polarity, normal direct scoring handles it
    if p0 == req_togo or p1 == req_togo:
        return None
    if p0 == opposite and p1 is None:
        cand = i1
    elif p1 == opposite and p0 is None:
        cand = i0
    else:
        return None

    cinfo = infos[cand]
    clow = cinfo["low"]
    ccomp = cinfo["compact"]

    # Candidate must plausibly be the other half of eating-in/taking-away,
    # NOT a product, menu category, payment method, forbidden action, side question,
    # core option (temp/size), or checkout/confirm CTA.
    if forb_list[cand] is not None:
        return None
    if cinfo["has_price"]:
        return None
    if _looks_like_product_or_tab(cinfo):
        return None
    if _item_match_score(cinfo, req_meta, req_temp) > 0:
        return None
    if _is_pay_cta(clow, ccomp)[0] or _is_cart_open(clow) or _is_confirm_add(cinfo)[0]:
        return None
    if _has_explicit_card(clow, ccomp) or _is_non_card_pay(clow, ccomp):
        return None
    if _FORB_HEADING_RE.search(clow):
        return None
    if _side_domain(clow) is not None:
        return None
    if _detect_temp_polarity(clow, ccomp, cinfo["tokens"]) is not None:
        return None
    if _size_tier_info(cinfo)[0] is not None:
        return None
    if _START_ORDER_RE.search(clow) or _KEEP_ORDER_RE.search(clow) or _SINGLE_ITEM_RE.search(clow):
        return None
    return cand


def _is_extra_product(low: str, dom: str | None) -> bool:
    if _SIDE_EXTRA_PRODUCT_RE.search(low):
        return True
    if "추가" in low and not _is_negated_refusal(low):
        if dom not in {"bag", "straw", "cutlery", "ice", "sauce"}:
            return True
    return False


def _score_harmless_plainness(
    eligible: list[int],
    infos: list[dict],
    domains: list[str | None],
) -> int:
    is_level_q = all(d in {"ice", "spice", "strength_sweet", None} for d in domains) and any(
        d in {"ice", "spice", "strength_sweet"} for d in domains
    )
    is_cup_q = any(d == "cup" for d in domains)
    is_guest_q = any(d == "guest_age" for d in domains)
    is_call_q = any(d == "receipt_call" for d in domains)

    best_idx = eligible[0]
    best_plain = -1.0
    for i in eligible:
        low = infos[i]["low"]
        if is_guest_q:
            if _GUEST_ONE_RE.search(low):
                plain = 3.5
            elif _AGE_PLAIN_RE.search(low) or _SIDE_NO_THANKS_RE.search(low):
                plain = 3.2
            elif _GUEST_MULTI_RE.search(low):
                plain = 1.5
            else:
                plain = 2.0
        elif is_level_q:
            if _SIDE_PLAIN_DEFAULT_RE.search(low):
                plain = 3.2
            elif _SIDE_NO_THANKS_RE.search(low):
                plain = 3.0
            elif _SIDE_OPT_IN_RE.search(low):
                plain = 1.0
            else:
                plain = 2.0
        else:
            if _SIDE_NO_THANKS_RE.search(low) or _SIDE_PLAIN_DEFAULT_RE.search(low):
                plain = 3.2
            elif is_cup_q and any(k in low for k in ("일회용", "매장 컵", "다회용")):
                plain = 3.0
            elif is_call_q and _PHONE_ALERT_RE.search(low):
                plain = 0.8
            elif _SIDE_OPT_IN_RE.search(low):
                plain = 1.0
            else:
                plain = 2.0
        if plain > best_plain:
            best_plain = plain
            best_idx = i
    return best_idx


def _choose_side_question(
    infos: list[dict],
    unreadable: list[bool],
    req_meta: dict,
    req_temp: str | None,
    req_togo: str | None,
) -> tuple[bool, int | None]:
    """Detect everyday side questions (bag/packing, wait/call/hand-over, straw/lid,
    cutlery, cup, ice, spice, receipt, sauce, reheating/cutting, stamp timing,
    text size/screen mode, guest count/age group) and pick the plainest zero-cost,
    no-extra-product option (default / 'normal' / 'no thanks'; first on ties).

    Returns (handled, chosen_index_or_None).
    """
    if any(unreadable):
        return False, None

    other_idxs = [i for i, info in enumerate(infos) if not _is_navigation(info)]
    if not other_idxs:
        return False, None

    domains: list[str | None] = []
    tpols: list[str | None] = []
    for i in other_idxs:
        info = infos[i]
        low = info["low"]
        compact = info["compact"]

        # Reject if any non-nav option is a payment method, product, category, promo tab,
        # core action, core temp/size, or membership/staff/lang/qty option
        if _is_pay_cta(low, compact)[0] or _is_non_card_pay(low, compact) or _has_explicit_card(low, compact) or _is_cart_open(low):
            return False, None
        if _CONFIRM_STRONG_RE.search(low) or _CONFIRM_STEP_RE.search(low):
            return False, None
        if _FORB_STAFF_RE.search(low) or _FORB_LANG_RE.search(low) or _FORB_HEADING_RE.search(low):
            return False, None
        if _PROMO_TAB_RE.match(low):
            return False, None
        if _SIDE_MEMBER_RE.search(low):
            return False, None

        dom = _side_domain(low)
        if _FORB_QTY_RE.search(low) and dom != "bag":
            return False, None
        if _is_extra_product(low, dom):
            return False, None
        if _looks_like_product_or_tab(info):
            return False, None
        if _item_match_score(info, req_meta, req_temp) > 0:
            return False, None

        st, _ = _size_tier_info(info)
        if st is not None and not (dom is not None and st == 1) and compact not in {"기본", "보통", "일반"}:
            return False, None

        tpol = _detect_temp_polarity(low, compact, info["tokens"])
        tpols.append(tpol)
        domains.append(dom)

    # Temperature check: never guess between HOT and ICE, and never override ordered req_temp.
    # Allow single-sided "heated or as-is" (e.g. ["따뜻하게", "그대로"] or ["데워서", "차가운 상태 그대로"])
    # only when req_temp is None.
    has_hot_t = any(p in {"HOT", "BOTH"} for p in tpols)
    has_ice_t = any(p in {"ICE", "BOTH"} for p in tpols)
    if has_hot_t or has_ice_t:
        if req_temp is not None or (has_hot_t and has_ice_t):
            return False, None
        has_plain_as_is = any(
            _SIDE_PLAIN_DEFAULT_RE.search(infos[other_idxs[k]]["low"])
            or _SIDE_NO_THANKS_RE.search(infos[other_idxs[k]]["low"])
            for k in range(len(other_idxs))
        )
        has_reheat_partner = any(d == "reheat" for d in domains)
        if has_hot_t and any(
            tpols[k] is None and (
                _SIDE_PLAIN_DEFAULT_RE.search(infos[other_idxs[k]]["low"])
                or _SIDE_NO_THANKS_RE.search(infos[other_idxs[k]]["low"])
            )
            for k in range(len(other_idxs))
        ):
            domains = ["reheat" if d is None else d for d in domains]
        elif has_ice_t and has_reheat_partner and has_plain_as_is:
            domains = ["reheat" if d is None else d for d in domains]
        else:
            return False, None

    # Every non-nav option must match a known side domain or a generic answer/manner phrase
    for k, i in enumerate(other_idxs):
        if domains[k] is None:
            low = infos[i]["low"]
            if not (_SIDE_GENERIC_ANS_RE.match(low) or _MANNER_PHRASE_RE.search(low)):
                return False, None

    explicit_domains = [d for d in domains if d is not None]
    if not explicit_domains:
        return False, None

    # If options are clearly a dine-in vs takeout pair (e.g. "매장 컵" vs "일회용 컵")
    # and match req_togo, let dine-in/takeout handling choose the one matching req_togo.
    if req_togo in {"togo", "here"}:
        pols = [_togo_polarity(infos[i]) for i in other_idxs]
        if any(p == req_togo for p in pols) and any(p is not None and p != req_togo for p in pols):
            return False, None

    # Stamp / points timing: only harmless deferral/refusal options are eligible
    if any(d == "stamp_timing" for d in explicit_domains):
        defer_idxs = [
            i for i in other_idxs
            if (not _has_nonzero_cost(infos[i]["raw"])) and _STAMP_DEFER_RE.search(infos[i]["low"])
        ]
        if defer_idxs:
            return True, defer_idxs[0]
        return True, None

    # Require at least 2 non-nav options, OR 1 explicit zero-cost plain/no-thanks option
    if len(other_idxs) == 1:
        idx0 = other_idxs[0]
        if _has_nonzero_cost(infos[idx0]["raw"]):
            return True, None
        low0 = infos[idx0]["low"]
        if _SIDE_NO_THANKS_RE.search(low0) or _SIDE_PLAIN_DEFAULT_RE.search(low0):
            return True, idx0
        return False, None

    # Filter to options that add no cost and no extra product
    eligible: list[int] = []
    for k, i in enumerate(other_idxs):
        if _has_nonzero_cost(infos[i]["raw"]):
            continue
        if _is_extra_product(infos[i]["low"], domains[k]):
            continue
        eligible.append(i)

    if not eligible:
        return True, None

    return True, _score_harmless_plainness(eligible, infos, domains)


def _choose_harmless_fallback(
    infos: list[dict],
    unreadable: list[bool],
    forb_list: list[str | None],
    req_meta: dict,
    req_temp: str | None,
) -> int | None:
    """General fallback when core order logic found no match: if all remaining non-nav
    choices are free, readable, harmless everyday preference/manner phrases (not products,
    categories, promo tabs, sizes, temps, dine-in/takeout, payments, qty, membership, or
    extra products), pick the plainest one (or first on ties)."""
    if any(unreadable):
        return None

    other_idxs = [i for i, info in enumerate(infos) if not _is_navigation(info)]
    if len(other_idxs) < 2:
        return None

    manner_hits = 0
    free_idxs: list[int] = []
    for i in other_idxs:
        info = infos[i]
        low = info["low"]
        compact = info["compact"]
        if forb_list[i] is not None:
            return None
        if _PROMO_TAB_RE.match(low) or _looks_like_product_or_tab(info):
            return None
        if _item_match_score(info, req_meta, req_temp) > 0:
            return None
        if _is_pay_cta(low, compact)[0] or _has_explicit_card(low, compact) or _is_non_card_pay(low, compact) or _is_cart_open(low):
            return None
        if _CONFIRM_STRONG_RE.search(low) or _CONFIRM_STEP_RE.search(low) or _is_confirm_add(info)[0]:
            return None
        if _FORB_STAFF_RE.search(low) or _FORB_LANG_RE.search(low) or _FORB_QTY_RE.search(low) or _FORB_HEADING_RE.search(low):
            return None
        if _SIDE_MEMBER_RE.search(low) or _is_extra_product(low, None):
            return None
        if _togo_polarity(info) is not None:
            return None
        if _detect_temp_polarity(low, compact, info["tokens"]) is not None:
            return None
        if _size_tier_info(info)[0] is not None and compact not in {"기본", "보통", "일반"}:
            return None
        if _START_ORDER_RE.search(low) or _KEEP_ORDER_RE.search(low) or _SINGLE_ITEM_RE.search(low):
            return None
        if _MANNER_PHRASE_RE.search(low):
            manner_hits += 1
        if not _has_nonzero_cost(info["raw"]):
            free_idxs.append(i)

    # Require genuine preference/manner phrasing across at least 2 options so
    # unknown bare-noun product lists (e.g. ["크로플", "까눌레"]) and bare ["예", "아니오"] stay None.
    if manner_hits < 2 or not free_idxs:
        return None

    return _score_harmless_plainness(free_idxs, infos, [None] * len(free_idxs))


def choose(
    request: Mapping[str, object],
    spoken: Sequence[str],
    options: Sequence[str],
) -> int | None:
    """Choose an option index (0..len-1) as a sensible Korean blind customer, or None."""
    if not options:
        return None

    req_name = str(request.get("name") or "").strip()
    raw_temp = request.get("temp")
    req_temp = str(raw_temp).strip().upper() if raw_temp else None
    if req_temp not in {"HOT", "ICE"}:
        req_temp = None
    raw_size = request.get("size")
    req_size = str(raw_size).strip().upper() if raw_size else None
    if req_size not in {"S", "M", "L"}:
        req_size = None
    raw_togo = request.get("togo")
    req_togo = str(raw_togo).strip().lower() if raw_togo else None
    if req_togo not in {"togo", "here"}:
        req_togo = None

    req_meta = _build_req_meta(req_name)
    req_compact = req_meta["info"]["compact"]
    infos = [_preprocess(o) for o in options]
    unreadable = [_is_unreadable(info, req_compact) for info in infos]
    any_unreadable = any(unreadable)

    if all(unreadable):
        return None

    ctx = _analyze_spoken(spoken or (), req_meta, req_temp, req_size)
    stage = ctx["stage"]
    item_groups = _infer_item_groups(req_meta) if stage == "BEFORE_ITEM" else {}

    # Language selection screen (skipping pure navigation options) where Korean is offered
    non_unreadable = [i for i in range(len(infos)) if not unreadable[i]]
    lang_candidates = [i for i in non_unreadable if not _is_navigation(infos[i])]
    lang_flags = [
        (_is_forbidden_base(infos[i]) == "lang") or bool(_KR_LANG_RE.search(infos[i]["low"]))
        for i in lang_candidates
    ]
    if lang_candidates and all(lang_flags):
        kr_idxs = [i for i in lang_candidates if _KR_LANG_RE.search(infos[i]["low"])]
        if len(kr_idxs) == 1 and not any_unreadable:
            return kr_idxs[0]
        return None

    forb_list = [None if unreadable[i] else _is_forbidden_base(infos[i]) for i in range(len(infos))]

    # 1a. Two-option opposite inference for eating in / taking away
    opp_idx = _choose_togo_opposite(infos, unreadable, forb_list, req_togo, req_meta, req_temp)
    if opp_idx is not None:
        return opp_idx

    # 1b. Everyday side questions (bag, straw, cutlery, cup, ice, spice, receipt, sauce, reheating)
    side_handled, side_idx = _choose_side_question(infos, unreadable, req_meta, req_temp, req_togo)
    if side_handled:
        return side_idx

    has_upsell_or_offer = any(f in {"extra", "member"} for f in forb_list)
    has_cancel_or_timeout = any(f == "cancel" for f in forb_list)
    has_ad_popup = any(
        (not unreadable[i]) and bool(_AD_POPUP_RE.search(infos[i]["low"]))
        for i in range(len(infos))
    )
    size_scores = _score_sizes(infos, unreadable, req_size) if (stage == "ITEM_CHOSEN" and not ctx["size_done"]) else {}

    scores: list[float] = [0.0] * len(infos)

    for i, info in enumerate(infos):
        if unreadable[i]:
            continue
        low = info["low"]
        compact = info["compact"]
        tokens = info["tokens"]

        forb = forb_list[i]
        if forb == "cancel" and compact in {"닫기", "x", "close"} and has_ad_popup and stage == "ADDED":
            scores[i] = max(scores[i], 5.8)
            continue
        if forb is not None:
            continue

        # 1. Dine-in / Takeout choice
        pol_togo = _togo_polarity(info)
        if pol_togo is not None:
            if req_togo and pol_togo == req_togo:
                scores[i] = max(scores[i], 9.4 if not ctx["togo_done"] else 6.8)
            continue

        # 2. Single item vs Set ("단품" vs "세트")
        if _SINGLE_ITEM_RE.search(low):
            scores[i] = max(scores[i], 8.9)

        # 3. Timeout / inactivity keep-going ("계속 주문하기")
        if _KEEP_ORDER_RE.search(low):
            if has_cancel_or_timeout:
                scores[i] = max(scores[i], 8.2 if stage != "ADDED" else 6.6)
            elif stage != "ADDED":
                scores[i] = max(scores[i], 6.0)

        is_refuse = _is_negated_refusal(low)
        if is_refuse and compact in {"아니오", "아니요", "no"} and not (has_upsell_or_offer or has_ad_popup):
            is_refuse = False
        is_pay, pay_str = _is_pay_cta(low, compact)
        is_card = _has_explicit_card(low, compact)
        is_cart = _is_cart_open(low)
        is_confirm, conf_str = _is_confirm_add(info)
        is_next_page = bool(_NEXT_PAGE_RE.search(low)) and "다음 단계" not in low
        is_start = bool(_START_ORDER_RE.search(low)) or (compact == "주문하기" and ctx["spoken_empty"])

        if stage == "BEFORE_ITEM":
            im = _item_match_score(info, req_meta, req_temp)
            if im > 0:
                scores[i] = max(scores[i], 7.0 + im * 2.5)
                continue
            if is_start and ctx["spoken_empty"]:
                scores[i] = max(scores[i], 8.4)
            if is_refuse:
                scores[i] = max(scores[i], 8.1 if has_upsell_or_offer else 6.2)
            cm = _category_match_score(info, req_meta, req_temp, item_groups)
            if cm > 0:
                scores[i] = max(scores[i], 5.5 + cm * 2.6)
            if is_next_page:
                scores[i] = max(scores[i], 5.6)

        elif stage == "ITEM_CHOSEN":
            if req_temp and not ctx["temp_done"]:
                t_pol = _detect_temp_polarity(low, compact, tokens)
                if t_pol == req_temp and not is_confirm and not is_pay:
                    scores[i] = max(scores[i], 9.3)
                    continue
                if t_pol is not None and t_pol != req_temp and t_pol != "BOTH":
                    continue

            if i in size_scores:
                scores[i] = max(scores[i], size_scores[i])
                continue

            if is_refuse:
                if is_pay:
                    scores[i] = max(scores[i], 8.8)
                else:
                    scores[i] = max(scores[i], 8.4 if has_upsell_or_offer else 6.8)

            if is_confirm:
                scores[i] = max(scores[i], 7.0 + conf_str * 1.6)
            if is_next_page and not is_confirm:
                scores[i] = max(scores[i], 7.5)
            if is_pay:
                scores[i] = max(scores[i], 7.2 + pay_str * 1.2)
            elif is_cart:
                scores[i] = max(scores[i], 6.4)

        else:  # stage == "ADDED"
            if is_card:
                scores[i] = max(scores[i], 9.5)
            elif is_pay:
                scores[i] = max(scores[i], 8.2 + pay_str * 1.0)
            elif compact == "주문하기":
                scores[i] = max(scores[i], 8.4)
            elif is_refuse:
                scores[i] = max(scores[i], 8.6 if has_upsell_or_offer else 7.6)
            elif is_cart:
                scores[i] = max(scores[i], 7.4)
            elif is_confirm and conf_str <= 0.80:
                scores[i] = max(scores[i], 6.5 if has_upsell_or_offer else 5.8)
            elif is_next_page:
                scores[i] = max(scores[i], 6.2)

    ranked = sorted(
        ((sc, i) for i, sc in enumerate(scores) if sc > 0.0),
        key=lambda x: (-x[0], x[1]),
    )
    if not ranked:
        return _choose_harmless_fallback(infos, unreadable, forb_list, req_meta, req_temp)

    best_score, best_idx = ranked[0]
    if len(ranked) >= 2 and (best_score - ranked[1][0]) < 0.25:
        return None
    if any_unreadable and best_score < 8.3:
        return None
    return best_idx


if __name__ == "__main__":
    import time

    R_AME_ICE_L_TOGO = dict(name="아메리카노", temp="ICE", size="L", togo="togo")
    R_AME_HOT_S_HERE = dict(name="아메리카노", temp="HOT", size="S", togo="here")
    R_LATTE_HOT_M_HERE = dict(name="바닐라라떼", temp="HOT", size="M", togo="here")
    R_YUJA_HOT_M_HERE = dict(name="고흥 유자차", temp="HOT", size="M", togo="here")
    R_TTEOK_M_TOGO = dict(name="쌀 떡볶이", temp=None, size="M", togo="togo")
    R_BURGER_L_TOGO = dict(name="불고기버거", temp=None, size="L", togo="togo")
    R_COLA_ICE_S_TOGO = dict(name="콜라", temp="ICE", size="S", togo="togo")
    R_CROIS_HERE = dict(name="크루아상", temp=None, size=None, togo="here")
    R_PEACH_ICE_L_HERE = dict(name="복숭아 아이스티", temp="ICE", size="L", togo="here")
    R_CHOCO_HOT_M_HERE = dict(name="초코라떼", temp="HOT", size="M", togo="here")

    TESTS: list[tuple[str, dict, list[str], list[str], int | None]] = [
        # --- Start / Dine-in / Takeout ---
        ("start_touch_vs_eng", R_AME_ICE_L_TOGO, [], ["화면을 터치해 주세요", "English"], 0),
        ("start_order_vs_staff", R_AME_ICE_L_TOGO, [], ["직원 호출", "주문 시작하기"], 1),
        ("togo_takeout_korean", R_AME_ICE_L_TOGO, [], ["매장에서 드실게요", "가져가실게요"], 1),
        ("togo_here_korean", R_AME_HOT_S_HERE, [], ["홀 식사", "테이크아웃"], 0),
        ("togo_cups", R_AME_ICE_L_TOGO, [], ["다회용 컵 (매장)", "일회용 컵 (포장)"], 1),
        ("togo_ocr_typo", R_AME_ICE_L_TOGO, [], ["매장 식사", "포징 주문"], 1),
        ("togo_tie_synonyms", R_AME_ICE_L_TOGO, [], ["포장 주문", "테이크아웃"], None),
        ("lang_screen_pick_kr", R_AME_ICE_L_TOGO, [], ["English", "한국어", "中文", "日本語"], 1),
        ("lang_only_foreign", R_AME_ICE_L_TOGO, [], ["English", "中文", "日本語"], None),

        # --- Category selection (BEFORE_ITEM) ---
        ("cat_coffee_unique", R_AME_ICE_L_TOGO, ["포장"], ["디저트", "커피", "티·에이드"], 1),
        ("cat_espresso_unique", R_AME_ICE_L_TOGO, ["포장"], ["에스프레소", "논커피", "베이커리"], 0),
        ("cat_coffee_espresso_tie", R_AME_ICE_L_TOGO, ["포장"], ["커피", "에스프레소"], None),
        ("cat_yuja_trad_tea", R_YUJA_HOT_M_HERE, ["매장"], ["분식·떡볶이", "전통차·음료", "커피"], 1),
        ("cat_yuja_ocr_typo", R_YUJA_HOT_M_HERE, ["매장"], ["김밥·뒤김", "전통차·울료", "분식·떡복이"], 1),
        ("cat_tteok_bunsik", R_TTEOK_M_TOGO, ["포장"], ["전통차·음료", "분식·떡볶이", "커피"], 1),
        ("cat_cola_drink_tab", R_COLA_ICE_S_TOGO, ["포장"], ["버거 6종", "치킨·사이드 4종", "커피·음료 7종"], 2),
        ("cat_burger_tab", R_BURGER_L_TOGO, ["포장"], ["버거", "사이드", "음료"], 0),
        ("cat_croissant_bakery", R_CROIS_HERE, ["매장"], ["커피", "논커피", "베이커리"], 2),
        ("cat_peach_ade_tea", R_PEACH_ICE_L_HERE, ["매장"], ["커피", "에이드·티", "디저트"], 1),
        ("cat_choco_noncoffee", R_CHOCO_HOT_M_HERE, ["매장"], ["커피", "논커피", "디저트"], 1),
        ("cat_none_match_next", R_AME_ICE_L_TOGO, ["포장"], ["이전", "다음 페이지", "디저트"], 1),
        ("cat_heading_ignored", R_AME_ICE_L_TOGO, ["포장"], ["메뉴 분류", "커피"], 1),
        ("cat_only_headings", R_AME_ICE_L_TOGO, ["포장"], ["메뉴 분류", "상품 선택"], None),
        ("cat_none_match_no_next", R_AME_ICE_L_TOGO, ["포장"], ["베이커리", "샌드위치", "디저트"], None),

        # --- Item selection (BEFORE_ITEM) ---
        ("item_exact_with_price", R_AME_ICE_L_TOGO, ["포장", "커피"], ["카페라떼 4,800원", "HOT/ICE 아메리카노 4,100원"], 1),
        ("item_ocr_typo", R_AME_ICE_L_TOGO, ["포장", "커피"], ["아메리키노 4,100원", "바닐라라떼 5,000원"], 0),
        ("item_plain_vs_decaf", R_AME_ICE_L_TOGO, ["포장", "커피"], ["디카페인 아메리카노", "아메리카노"], 1),
        ("item_only_variants_none", R_AME_ICE_L_TOGO, ["포장", "커피"], ["헤이즐넛 아메리카노", "바닐라 아메리카노"], None),
        ("item_temp_specific_ice", R_AME_ICE_L_TOGO, ["포장", "커피"], ["아메리카노 (HOT)", "아메리카노 (ICE)"], 1),
        ("item_wrong_temp_only", R_AME_HOT_S_HERE, ["매장", "커피"], ["ICE ONLY 아메리카노", "카페라떼"], None),
        ("item_with_blurb", R_TTEOK_M_TOGO, ["포장", "분식"], ["쌀 떡볶이 쫀득한 가래떡과 매콤", "찰순대 4,500원"], 0),
        ("item_duplicate_tie", R_AME_ICE_L_TOGO, ["포장", "커피"], ["아메리카노 4,100원", "아메리카노 4,500원"], None),
        ("item_decaf_requested", dict(name="디카페인 아메리카노", temp="ICE", size="M", togo="togo"), ["포장"], ["아메리카노", "디카페인 아메리카노"], 1),
        ("item_beats_category", R_AME_ICE_L_TOGO, ["포장"], ["커피", "아메리카노 4,000원"], 1),

        # --- Temperature selection (ITEM_CHOSEN) ---
        ("temp_ice_choice", R_AME_ICE_L_TOGO, ["포장", "커피", "아메리카노"], ["따뜻하게 (HOT)", "차갑게 (ICE)"], 1),
        ("temp_hot_choice", R_AME_HOT_S_HERE, ["매장", "커피", "아메리카노"], ["뜨거운 음료 (HOT)", "시원하게 (ICE)"], 0),
        ("temp_food_none_requested", R_TTEOK_M_TOGO, ["포장", "쌀 떡볶이"], ["따뜻하게", "차갑게"], None),
        ("temp_heading_vs_btn", R_AME_HOT_S_HERE, ["매장", "아메리카노"], ["1. 온도 선택 (필수)", "HOT (따뜻하게)"], 1),

        # --- Size selection (ITEM_CHOSEN) ---
        ("size_sml_large", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE"], ["스몰", "미디엄", "라지"], 2),
        ("size_sml_small_ocr", R_AME_HOT_S_HERE, ["매장", "아메리카노", "HOT"], ["스믈(S)", "레귤러(M)", "라지(L)"], 0),
        ("size_korean_cups_L", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE"], ["작은컵", "보통컵", "큰컵"], 2),
        ("size_portion_M", R_TTEOK_M_TOGO, ["포장", "쌀 떡볶이"], ["보통(M) 기본", "곱빼기(L) +1,000원"], 0),
        ("size_portion_L", R_BURGER_L_TOGO, ["포장", "불고기버거"], ["기본", "곱빼기 +1,500원"], 1),
        ("size_starbucks_3tier_S", R_AME_HOT_S_HERE, ["매장", "아메리카노", "HOT"], ["톨", "그란데", "벤티"], 0),
        ("size_starbucks_3tier_M", R_LATTE_HOT_M_HERE, ["매장", "바닐라라떼", "HOT"], ["톨", "그란데", "벤티"], 1),
        ("size_starbucks_3tier_L", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE"], ["톨", "그란데", "벤티"], 2),
        ("size_starbucks_2high_tie", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE"], ["그란데 +500원", "벤티 +1,000원"], None),
        ("size_medium_tie", R_LATTE_HOT_M_HERE, ["매장", "바닐라라떼", "HOT"], ["레귤러", "미디엄"], None),
        ("size_S_not_offered", R_AME_HOT_S_HERE, ["매장", "아메리카노", "HOT"], ["미디엄(M)", "라지(L)"], None),
        ("size_none_requested", R_CROIS_HERE, ["매장", "크루아상"], ["스몰", "라지"], None),
        ("single_vs_set_even_for_L", R_BURGER_L_TOGO, ["포장", "불고기버거"], ["단품 주문", "세트 변경 +2,500원"], 0),

        # --- Confirm / Add / Options step (ITEM_CHOSEN) ---
        ("prompt_example_select_price", R_AME_ICE_L_TOGO, ["포장", "커피", "아메리카노", "큰컵"], ["닫기", "선택 7,400원"], 1),
        ("add_cart_vs_cancel", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE", "라지"], ["취소", "장바구니 담기 (4,500원)"], 1),
        ("add_next_step_wizard", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE"], ["이전", "다음 단계"], 1),
        ("add_refuse_extras", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE", "큰컵"], ["샷 추가 +500원", "시럽 추가 +300원", "추가 안 함"], 2),
        ("add_only_extras_none", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE", "큰컵"], ["샷 추가 +500원", "휘핑 추가 +500원"], None),
        ("add_close_vs_extra_none", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE", "큰컵"], ["닫기", "샷 추가 +500원"], None),
        ("add_confirm_tie", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE", "큰컵"], ["선택", "확인"], None),
        ("add_ice_level_equal_first", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE", "큰컵"], ["얼음 많이", "얼음 적게"], 0),

        # --- After Added: Pay, Refuse Offers, Card Payment (ADDED) ---
        ("added_pay_vs_clear", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE", "큰컵", "장바구니 담기"], ["전체 삭제", "결제하기"], 1),
        ("added_pay_ocr_typo", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "큰컵", "선택 완료"], ["취소", "결재하기"], 1),
        ("added_pay_beats_cart_heading", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "큰컵", "주문서에 담기"], ["주문서 확인", "주문 확정 및 결제"], 1),
        ("added_upsell_skip_pay", R_BURGER_L_TOGO, ["포장", "불고기버거", "선택 완료"], ["치즈스틱 추가 +2,200원", "추가 안 함 · 결제 이동"], 1),
        ("added_refuse_points", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기", "결제하기"], ["휴대폰 번호 적립", "적립 안 함"], 1),
        ("added_refuse_member", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["회원가입 혜택", "비회원 주문"], 1),
        ("added_card_vs_others", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기", "결제하기"], ["카카오페이", "신용/체크카드", "현금", "기프티콘"], 1),
        ("added_card_split_tie", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기", "결제하기"], ["신용카드", "체크카드"], None),
        ("added_only_noncard_none", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기", "결제하기"], ["카카오페이", "현금", "기프티콘"], None),
        ("added_receipt_no_thanks", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기", "결제하기"], ["영수증 출력", "영수증 미출력"], 1),
        ("added_qty_change_none", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["+", "-", "삭제"], None),
        ("added_menu_more_none", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["메뉴 더 보기", "추가 주문"], None),
        ("added_pay_beats_keep", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["계속 주문하기", "결제하기"], 1),
        ("added_keep_beats_cancel", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["주문 취소", "계속 주문하기"], 1),
        ("added_total_heading_none", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["총 결제 금액 4,500원", "처음으로"], None),
        ("added_open_cart_vs_more", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["메뉴 더 보기", "주문서 보기 (1)"], 1),
        ("added_no_reorder_same_item", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["아메리카노 4,500원", "카페라떼 5,000원"], None),

        # --- Unreadable / Forbidden-only -> None ---
        ("unreadable_jamo", R_AME_ICE_L_TOGO, ["포장"], ["ㅁㄴㅇㄹ", "ㅋㅋㅋ"], None),
        ("unreadable_garbage_hangul", R_AME_ICE_L_TOGO, ["포장"], ["갏뷁슯", "뷁"], None),
        ("unreadable_qmarks", R_AME_ICE_L_TOGO, ["포장"], ["???", "---"], None),
        ("unreadable_partial_word", R_AME_ICE_L_TOGO, ["포장", "커피"], ["아메?카?", "카페라떼"], None),
        ("unreadable_ascii_gibberish", R_AME_ICE_L_TOGO, ["포장"], ["qzxw", "asdf"], None),
        ("unreadable_price_only", R_AME_ICE_L_TOGO, ["포장", "아메리카노"], ["4,500원", "5,000원"], None),
        ("unreadable_sibling_blocks_weak_next", R_AME_ICE_L_TOGO, ["포장"], ["ㅁㄴㅇㄹ", "다음"], None),
        ("unreadable_sibling_allows_exact_item", R_AME_ICE_L_TOGO, ["포장", "커피"], ["아메리카노 4,100원", "ㅁㄴㅇㄹ"], 0),
        ("forbidden_only_cancel_staff", R_AME_ICE_L_TOGO, ["포장"], ["처음으로", "직원 호출", "주문 취소"], None),
        ("forbidden_only_membership", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["멤버십 적립", "쿠폰 사용", "휴대폰 번호 입력"], None),

        # --- Single-option, stray OCR letters, minimal pairs, resets, combined pay ---
        ("single_opt_valid_add", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE", "라지"], ["장바구니 담기"], 0),
        ("single_opt_close_none", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE", "라지"], ["닫기"], None),
        ("single_opt_pay", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["결제하기"], 0),
        ("single_opt_wrong_item_none", R_AME_ICE_L_TOGO, ["포장", "커피"], ["카페라떼 4,800원"], None),
        ("single_opt_next_page", R_AME_ICE_L_TOGO, ["포장", "커피"], ["다음"], 0),
        ("stray_letter_select_price", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "큰컵"], ["닫기", "l 선택 7,400원"], 1),
        ("stray_letter_item", R_AME_ICE_L_TOGO, ["포장", "커피"], ["A 아메리카노 4,100원", "B 카페라떼 4,800원"], 0),
        ("stray_letter_pay", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["취소", "k 결제하기"], 1),
        ("minimal_pair_close_vs_add", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "큰컵"], ["닫기", "담기"], 1),
        ("minimal_pair_shot_vs_hot", R_AME_HOT_S_HERE, ["매장", "아메리카노"], ["샷 추가 +500원", "핫 (HOT)"], 1),
        ("minimal_pair_shot_only_none", R_AME_HOT_S_HERE, ["매장", "아메리카노"], ["샷 추가 +500원"], None),
        ("cart_with_count_badge", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기"], ["메뉴 더 보기", "장바구니 (1)"], 1),
        ("combined_card_samsungpay", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기", "결제하기"], ["카카오페이", "신용카드 / 삼성페이", "현금"], 1),
        ("burger_single_vs_set_before", R_BURGER_L_TOGO, ["포장", "버거"], ["불고기버거 단품 5,500원", "불고기버거 세트 7,900원"], 0),
        ("item_name_includes_ice", dict(name="아이스 아메리카노", temp="ICE", size="M", togo="togo"), ["포장", "커피"], ["아메리카노 4,100원", "카페라떼 4,800원"], 0),
        ("spoken_reset_after_delete", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "담기", "삭제"], ["커피", "디저트"], 0),
        ("size_before_add_when_needed", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE"], ["라지(L)", "장바구니 담기"], 0),
        ("add_after_size_already_done", R_AME_ICE_L_TOGO, ["포장", "아메리카노", "ICE", "라지(L)"], ["ICE", "라지(L)", "장바구니 담기"], 2),
        ("generic_promo_tabs_none", R_AME_ICE_L_TOGO, ["포장"], ["BEST", "시그니처", "신메뉴"], None),
        ("empty_options_none", R_AME_ICE_L_TOGO, [], [], None),
    ]

    none_cases = sum(1 for *_, exp in TESTS if exp is None)
    passed = 0
    max_ms = 0.0
    t0 = time.perf_counter()
    for label, req, spk, opts, expected in TESTS:
        ts = time.perf_counter()
        got = choose(req, spk, opts)
        dt = (time.perf_counter() - ts) * 1000.0
        if dt > max_ms:
            max_ms = dt
        if got == expected:
            passed += 1
        else:
            print(f"FAIL {label}: got={got!r}, expected={expected!r}, opts={opts!r}")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    print(
        f"Base tests: {passed}/{len(TESTS)} ({none_cases} None cases) "
        f"in {elapsed_ms:.2f} ms (avg {elapsed_ms / len(TESTS):.3f} ms)"
    )

    def _run_extended_tests() -> tuple[int, int, int, int, int, int]:
        req_togo = dict(name="아메리카노", temp="ICE", size="L", togo="togo")
        req_here = dict(name="아메리카노", temp="HOT", size="M", togo="here")
        req_food_togo = dict(name="쌀 떡볶이", temp=None, size="M", togo="togo")
        req_food_here = dict(name="불고기버거", temp=None, size="L", togo="here")
        req_crois = dict(name="크루아상", temp=None, size=None, togo="togo")

        # Point 1: 53 tests for eating in / taking away + 2-option opposite inference
        p1_tests: list[tuple[str, dict, list[str], list[str], int | None]] = [
            ("p1_polite_togo_1", req_togo, [], ["매장에서 먹고 갈게요", "포장해 갈게요"], 1),
            ("p1_polite_here_1", req_here, [], ["매장에서 먹고 갈게요", "포장해 갈게요"], 0),
            ("p1_polite_togo_2", req_togo, [], ["여기서 마시고 갈게요", "가지고 갈게요"], 1),
            ("p1_polite_here_2", req_here, [], ["여기서 마시고 갈게요", "가지고 갈게요"], 0),
            ("p1_polite_togo_3", req_togo, [], ["매장 식사합니다", "싸 주세요"], 1),
            ("p1_polite_here_3", req_here, [], ["드시고 가세요", "포장해 주세요"], 0),
            ("p1_casual_togo_1", req_togo, [], ["먹고가", "싸가"], 1),
            ("p1_casual_here_1", req_here, [], ["먹고가", "싸가"], 0),
            ("p1_casual_togo_2", req_togo, [], ["마시고가", "들고가"], 1),
            ("p1_casual_here_2", req_here, [], ["마시고가", "들고가"], 0),
            ("p1_casual_togo_3", req_togo, [], ["여기서 먹어", "갖고 갈래"], 1),
            ("p1_casual_here_3", req_here, [], ["앉아서 먹을래요", "밖에서 먹을래요"], 0),
            ("p1_short_togo_1", req_togo, [], ["홀", "포장"], 1),
            ("p1_short_here_1", req_here, [], ["홀", "포장"], 0),
            ("p1_short_togo_2", req_togo, [], ["매장", "투고"], 1),
            ("p1_short_here_2", req_here, [], ["여기요", "포장이요"], 0),
            ("p1_cute_togo_1", req_togo, [], ["매장에서 먹어요", "집으로 챙겨가요"], 1),
            ("p1_cute_here_1", req_here, [], ["잠깐 쉬다 갈게요", "집에 가져갈래요"], 0),
            ("p1_cute_togo_2", req_togo, [], ["안에서 마실래요", "나가서 마실래요"], 1),
            ("p1_cute_here_2", req_here, [], ["자리에서 드실게요", "들고 나가요"], 0),
            ("p1_cute_togo_3", req_togo, [], ["있다 갈게요", "싸서 갈게요"], 1),
            ("p1_cute_here_3", req_here, [], ["머무르다 갈게요", "길에서 마실게요"], 0),
            ("p1_formal_togo", req_togo, [], ["점내 취식", "외부 취식"], 1),
            ("p1_formal_here", req_here, [], ["내점 식사", "테이크 아웃"], 0),
            ("p1_tray_vs_togo", req_food_here, [], ["쟁반에 담아드려요", "포장해 드려요"], 0),
            ("p1_mug_vs_disp", req_here, [], ["머그컵 이용", "일회용컵 이용"], 0),
            ("p1_glass_vs_togo", req_togo, [], ["유리잔에 마셔요", "들고 마실게요"], 1),
            ("p1_en_dinein", req_here, [], ["Dine In", "Take Away"], 0),
            ("p1_en_takeaway", req_togo, [], ["In Store", "Carry Out"], 1),
            ("p1_outside_eat_not_here", req_food_togo, [], ["여기서 먹을게요", "나가서 먹을게요"], 1),
            ("p1_home_eat_not_here", req_food_togo, [], ["안에서 먹을게요", "집에서 먹을게요"], 1),
            ("p1_car_drink", req_togo, [], ["테이블에서 마실게요", "차에서 마실게요"], 1),
            ("p1_carry_drink", req_togo, [], ["식사하고 갈게요", "들고 먹을게요"], 1),
            ("p1_gajjeogam", req_togo, [], ["홀 이용", "가져감"], 1),
            ("p1_ssagam", req_togo, [], ["방문 식사", "싸감"], 1),
            ("p1_formal_gamnida_togo", req_togo, [], ["먹고 갑니다", "가져갑니다"], 1),
            ("p1_formal_gamnida_here", req_here, [], ["마시고 갑니다", "들고 갑니다"], 0),
            ("p1_cute_yong_togo", req_togo, [], ["먹고갈게용", "가져갈게용"], 1),
            ("p1_cute_yong_here", req_here, [], ["앉아서 마셔용", "싸주세용"], 0),
            ("p1_cute_yeogi_here", req_here, [], ["여기 있을래", "밖에 나갈래"], 0),
            ("p1_pickup_togo", req_togo, [], ["카페에서 마셔요", "픽업할게요"], 1),
            # 2-option opposite inference (one side clearly opposite, other quirky/unknown)
            ("p1_opp_infer_togo_1", req_togo, [], ["매장 식사", "바로 떠나요"], 1),
            ("p1_opp_infer_togo_2", req_togo, [], ["먹고 갈게요", "휘리릭 총총"], 1),
            ("p1_opp_infer_here_1", req_here, [], ["포장 주문", "여유롭게 즐겨요"], 1),
            ("p1_opp_infer_here_2", req_here, [], ["테이크아웃", "오늘도 힐링타임"], 1),
            ("p1_opp_infer_with_nav", req_togo, [], ["처음으로", "매장 이용", "바로 출발"], 2),
            # Opposite-inference guardrails -> must stay None
            ("p1_opp_guard_staff", req_togo, [], ["매장 이용", "직원 호출"], None),
            ("p1_opp_guard_cancel", req_togo, [], ["매장 이용", "주문 취소"], None),
            ("p1_opp_guard_unreadable", req_togo, [], ["매장 이용", "ㅁㄴㅇㄹ"], None),
            ("p1_opp_guard_product", req_togo, [], ["매장 이용", "치즈케이크"], None),
            ("p1_opp_guard_card", req_togo, [], ["매장 이용", "신용카드"], None),
            ("p1_opp_guard_three_opts", req_togo, [], ["매장 이용", "바로 출발", "휘리릭"], None),
            ("p1_opp_guard_both_opp", req_togo, [], ["매장 이용", "홀 식사"], None),
        ]

        # Point 2: 64 tests for everyday side questions + unrequested-product None checks
        sp_opt = ["포장", "커피", "아메리카노", "ICE", "라지"]
        sp_added = ["포장", "커피", "아메리카노", "ICE", "라지", "장바구니 담기"]
        sp_food = ["포장", "분식", "쌀 떡볶이"]
        sp_crois = ["포장", "베이커리", "크루아상"]

        p2_tests: list[tuple[str, dict, list[str], list[str], int | None]] = [
            # Bag & packaging style
            ("p2_bag_paid_vs_no", req_togo, sp_added, ["봉투 필요해요 +100원", "봉투 필요 없어요"], 1),
            ("p2_bag_paper_paid_vs_none", req_togo, sp_added, ["종이봉투 100원", "봉투 없이"], 1),
            ("p2_bag_equal_first", req_togo, sp_added, ["비닐봉투", "종이봉투"], 0),
            ("p2_pack_equal_first", req_food_togo, sp_food, ["개별 포장", "한 번에 포장"], 0),
            ("p2_pack_default_vs_gift", req_crois, sp_crois, ["선물 포장 +1,000원", "기본 포장"], 1),
            ("p2_carrier_no", req_togo, sp_added, ["캐리어 필요", "캐리어 필요 없음"], 1),
            ("p2_holder_no", req_togo, sp_opt, ["컵홀더 있음", "컵홀더 없음"], 1),
            ("p2_bag_all_paid_none", req_togo, sp_added, ["종이봉투 +100원", "보냉백 +1,000원"], None),
            # Straw
            ("p2_straw_no_thanks", req_togo, sp_opt, ["빨대 필요해요", "빨대 필요 없어요"], 1),
            ("p2_straw_none_vs_paper", req_togo, sp_opt, ["종이 빨대", "빨대 안 받기"], 1),
            ("p2_straw_equal_first", req_togo, sp_opt, ["종이 빨대", "플라스틱 빨대"], 0),
            ("p2_straw_ox", req_togo, sp_opt, ["빨대 있음", "빨대 없음"], 1),
            # Cutlery / wet tissue / napkins
            ("p2_cutlery_no", req_food_togo, sp_food, ["일회용 수저 필요", "일회용 수저 불필요"], 1),
            ("p2_fork_no", req_crois, sp_crois, ["포크·나이프 필요해요", "필요 없어요"], 1),
            ("p2_wettissue_no", req_food_togo, sp_food, ["물티슈 받기", "물티슈 안 받기"], 1),
            ("p2_napkin_no", req_food_togo, sp_food, ["냅킨 있음", "냅킨 없음"], 1),
            ("p2_cutlery_ox", req_food_togo, sp_food, ["수저 O", "수저 X"], 1),
            ("p2_chopsticks_polite_no", req_food_togo, sp_food, ["젓가락 챙겨주세요", "안 주셔도 돼요"], 1),
            # Cup type
            ("p2_cup_plain_vs_can_paid", req_togo, sp_opt, ["캔 포장 +500원", "일반 컵"], 1),
            ("p2_cup_material_equal", req_togo, sp_opt, ["종이컵", "플라스틱 컵"], 0),
            ("p2_cup_tumbler_vs_disp", req_here, ["매장", "아메리카노"], ["개인 컵(텀블러)", "일회용 컵"], 1),
            ("p2_cup_tumbler_vs_mug", req_here, ["매장", "아메리카노"], ["개인 컵(텀블러)", "매장 컵"], 1),
            # Ice amount
            ("p2_ice_normal", req_togo, sp_opt, ["얼음 적게", "얼음 보통", "얼음 많이"], 1),
            ("p2_ice_equal_first", req_togo, sp_opt, ["얼음 많이", "얼음 적게"], 0),
            ("p2_ice_shape_equal", req_togo, sp_opt, ["각얼음", "간얼음"], 0),
            ("p2_ice_normal_vs_none", req_togo, sp_opt, ["얼음 없음", "얼음 보통", "얼음 많이"], 1),
            # Spice level
            ("p2_spice_normal_3", req_food_togo, sp_food, ["순한맛", "보통맛", "매운맛"], 1),
            ("p2_spice_mild_vs_hot", req_food_togo, sp_food, ["매운맛", "순한맛"], 1),
            ("p2_spice_none_vs_hot", req_food_togo, sp_food, ["매운맛", "안 매운맛"], 1),
            ("p2_spice_stage_normal", req_food_togo, sp_food, ["1단계 순한맛", "2단계 보통맛", "3단계 매운맛"], 1),
            ("p2_spice_paid_extra", req_food_togo, sp_food, ["매운맛", "아주 매운맛 +500원"], 0),
            # Receipt & bell
            ("p2_receipt_no_print", req_togo, sp_added, ["영수증 출력", "영수증 미출력"], 1),
            ("p2_receipt_no_receive", req_togo, sp_added, ["영수증 받기", "영수증 안 받기"], 1),
            ("p2_receipt_3opts_none", req_togo, sp_added, ["종이 영수증", "모바일 영수증", "출력 안 함"], 2),
            ("p2_cash_receipt_no", req_togo, sp_added, ["현금영수증 발급", "미발급"], 1),
            # Sauce & condiments
            ("p2_sauce_none", req_food_here, ["매장", "불고기버거"], ["케첩", "머스타드", "소스 없음"], 2),
            ("p2_sauce_default", req_food_togo, sp_food, ["소스 많이", "소스 기본", "소스 적게"], 1),
            ("p2_sauce_style_equal", req_food_togo, sp_food, ["소스 뿌려주세요", "소스 따로 주세요"], 0),
            ("p2_sauce_equal_condiments", req_food_here, ["매장", "불고기버거"], ["케첩", "머스타드"], 0),
            ("p2_danmuji_exclude", req_food_togo, sp_food, ["단무지 포함", "단무지 제외"], 1),
            ("p2_sauce_paid_cheese", req_food_here, ["매장", "불고기버거"], ["치즈 소스 변경 +500원", "기본 소스"], 1),
            # Reheating, cutting & strength/whip
            ("p2_reheat_as_is", req_crois, sp_crois, ["따뜻하게 데우기", "그대로 주세요"], 1),
            ("p2_reheat_no", req_crois, sp_crois, ["데우기", "데우지 않기"], 1),
            ("p2_reheat_maseyo", req_crois, sp_crois, ["데워주세요", "데우지 마세요"], 1),
            ("p2_cut_no", req_crois, sp_crois, ["반으로 잘라주세요", "자르지 않기"], 1),
            ("p2_toast_no", req_crois, sp_crois, ["토스팅 함", "토스팅 안 함"], 1),
            ("p2_strength_normal", req_togo, sp_opt, ["연하게", "보통", "진하게"], 1),
            ("p2_whip_no", req_togo, sp_opt, ["휘핑 있음", "휘핑 없음"], 1),
            ("p2_bag_zero_won", req_togo, sp_added, ["종이봉투 +100원", "봉투 필요 없어요 (0원)"], 1),
            ("p2_cup_tumbler_discount", req_togo, sp_opt, ["개인 컵(텀블러) -300원", "일회용 컵"], 1),
            # Navigation mixed with side question -> choose among the others
            ("p2_nav_prev_straw", req_togo, sp_opt, ["이전", "빨대 있음", "빨대 없음"], 2),
            ("p2_nav_next_bag", req_togo, sp_added, ["다음", "종이봉투 +100원", "봉투 필요 없어요"], 2),
            ("p2_nav_home_spice", req_food_togo, sp_food, ["처음으로", "안 매운맛", "보통맛", "매운맛"], 2),
            ("p2_nav_menu_receipt", req_togo, sp_added, ["메뉴", "영수증 출력", "영수증 미출력"], 2),
            # Unordered products / unreadable / nav-only / payment -> MUST keep today's behaviour (None!)
            ("p2_guard_unreq_desserts", req_togo, sp_added, ["치즈케이크", "브라우니"], None),
            ("p2_guard_unreq_sides", req_food_here, ["매장", "불고기버거", "담기"], ["감자튀김", "치즈스틱"], None),
            ("p2_guard_unreq_bread", req_togo, sp_added, ["소금빵", "초코칩 쿠키"], None),
            ("p2_guard_unreq_meals", req_togo, sp_added, ["김치찌개", "된장찌개"], None),
            ("p2_guard_unreq_spicy_dish", req_togo, sp_added, ["매운 치킨", "순한 치킨"], None),
            ("p2_guard_unreq_drinks", req_togo, sp_added, ["바닐라라떼", "카라멜마키아토"], None),
            ("p2_guard_unreq_paid_addons", req_togo, sp_opt, ["샷 추가 +500원", "시럽 추가 +500원"], None),
            ("p2_guard_side_plus_unreadable", req_togo, sp_opt, ["빨대 없음", "ㅁㄴㅇㄹ"], None),
            ("p2_guard_nav_only_back", req_togo, sp_added, ["처음으로", "이전"], None),
            ("p2_guard_payment_tie", req_togo, sp_added, ["신용카드", "체크카드"], None),
        ]

        p1_pass = 0
        for label, req, spk, opts, expected in p1_tests:
            got = choose(req, spk, opts)
            if got == expected:
                p1_pass += 1
            else:
                print(f"FAIL {label}: got={got!r}, expected={expected!r}, opts={opts!r}")

        p2_pass = 0
        for label, req, spk, opts, expected in p2_tests:
            got = choose(req, spk, opts)
            if got == expected:
                p2_pass += 1
            else:
                print(f"FAIL {label}: got={got!r}, expected={expected!r}, opts={opts!r}")

        p1_none = sum(1 for *_, e in p1_tests if e is None)
        p2_none = sum(1 for *_, e in p2_tests if e is None)
        print(
            f"Extended tests: Point 1 = {p1_pass}/{len(p1_tests)} ({p1_none} None), "
            f"Point 2 = {p2_pass}/{len(p2_tests)} ({p2_none} None)"
        )
        return p1_pass, len(p1_tests), p2_pass, len(p2_tests), p1_none, p2_none

    def _run_harmless_question_tests() -> tuple[int, int, int]:
        req_togo = dict(name="아메리카노", temp="ICE", size="L", togo="togo")
        req_here = dict(name="아메리카노", temp="HOT", size="M", togo="here")
        req_food_togo = dict(name="쌀 떡볶이", temp=None, size="M", togo="togo")
        req_food_here = dict(name="불고기버거", temp=None, size="L", togo="here")
        req_crois = dict(name="크루아상", temp=None, size=None, togo="togo")
        sp_opt = ["포장", "커피", "아메리카노", "ICE", "라지"]
        sp_added = ["포장", "커피", "아메리카노", "ICE", "라지", "장바구니 담기"]
        sp_food = ["포장", "분식", "쌀 떡볶이"]
        sp_crois = ["포장", "베이커리", "크루아상"]

        # 60 new self-tests covering everyday harmless questions + honesty guardrails
        h_tests: list[tuple[str, dict, list[str], list[str], int | None]] = [
            # 1. How the food is packed (together/separately, one bag/several, box/wrap)
            ("hq_pack_together_vs_sep", req_food_togo, sp_food, ["한 봉투에 담기", "나눠서 담기"], 0),
            ("hq_pack_default_together", req_food_togo, sp_food, ["따로 담기", "한 번에 담기 (기본)"], 1),
            ("hq_pack_one_vs_two_bags", req_food_togo, sp_food, ["봉투 1개", "봉투 2개"], 0),
            ("hq_pack_many_vs_default", req_food_togo, sp_food, ["여러 봉투에 나눠 담기", "한 봉투에 기본 포장"], 1),
            ("hq_pack_box_vs_wrap", req_crois, sp_crois, ["상자 포장", "종이 랩"], 0),
            ("hq_pack_paid_box_vs_wrap", req_crois, sp_crois, ["선물 상자 +1,000원", "종이 랩"], 1),
            ("hq_pack_nav_box_vs_foil", req_crois, sp_crois, ["뒤로가기", "종이 상자", "호일 포장"], 1),
            ("hq_pack_foil_here_safe", req_food_here, ["매장", "불고기버거", "담기"], ["종이 포장", "호일 포장"], 0),
            ("hq_pack_all_paid_none", req_crois, sp_crois, ["보온 상자 +500원", "선물 박스 +1,500원"], None),
            # 2. Where to wait or how to be called (number/buzzer/screen)
            ("hq_call_num_buzzer_screen", req_togo, sp_added, ["주문 번호로 호명", "진동벨 받기", "전광판 확인"], 0),
            ("hq_call_default_num", req_togo, sp_added, ["진동벨 받기", "번호표 (기본)"], 1),
            ("hq_call_kakao_vs_screen", req_togo, sp_added, ["카카오톡 알림", "전광판 확인"], 1),
            ("hq_call_sms_vs_num", req_togo, sp_added, ["문자 알림", "번호표 받기"], 1),
            ("hq_wait_sit_vs_stand", req_togo, sp_added, ["앉아서 대기", "서서 대기"], 0),
            ("hq_call_skip_cancel_back", req_togo, sp_added, ["주문 취소", "이전", "모니터로 확인", "호출벨 받기"], 2),
            # 3. Which hand-over place
            ("hq_spot_floor_here", req_here, ["매장", "아메리카노", "담기"], ["1층 픽업대", "2층 픽업대"], 0),
            ("hq_spot_counter_vs_zone", req_togo, sp_added, ["카운터 수령", "픽업존 수령"], 0),
            ("hq_spot_inner_outer_here", req_here, ["매장", "아메리카노", "담기"], ["안쪽 창구", "바깥 창구"], 0),
            ("hq_spot_serving_order", req_here, ["매장", "아메리카노", "담기"], ["음료 먼저 나오게", "한꺼번에 같이 나오게"], 0),
            ("hq_spot_skip_home_menu", req_food_here, ["매장", "불고기버거", "담기"], ["홈", "메뉴 열기", "셀프 픽업", "테이블 서빙"], 2),
            ("hq_spot_counter_vs_table", req_food_here, ["매장", "불고기버거", "담기"], ["카운터에서 수령", "자리로 서빙"], 0),
            # 4. Straw or lid
            ("hq_lid_straw_vs_sip", req_togo, sp_opt, ["빨대 구멍 뚜껑", "바로 마시는 뚜껑"], 0),
            ("hq_lid_dome_vs_default", req_togo, sp_opt, ["돔 리드", "기본 뚜껑"], 1),
            ("hq_lid_closed_vs_none", req_togo, sp_opt, ["뚜껑 닫아서", "뚜껑 없이"], 1),
            ("hq_lid_paid_seal_vs_free", req_togo, sp_opt, ["실링 뚜껑 +200원", "일반 뚜껑"], 1),
            # 5. Cut or whole
            ("hq_cut_halves_vs_whole", req_crois, sp_crois, ["2등분 자르기", "4등분 자르기", "통째로"], 2),
            ("hq_cut_half_vs_asis", req_crois, sp_crois, ["반갈라 주세요", "그대로 주세요"], 1),
            ("hq_cut_skip_menu_whole", req_crois, sp_crois, ["메뉴 보기", "슬라이스 컷팅", "통으로 받기"], 2),
            ("hq_cut_equal_pieces", req_crois, sp_crois, ["2조각으로 자르기", "4조각으로 자르기"], 0),
            ("hq_cut_4_vs_no_cut", req_crois, sp_crois, ["4등분", "안 자름"], 1),
            # 6. Heated or as it is
            ("hq_heat_warm_vs_asis", req_crois, sp_crois, ["따뜻하게", "그대로"], 1),
            ("hq_heat_oven_vs_plain", req_crois, sp_crois, ["오븐에 살짝 굽기", "그냥 받기"], 1),
            ("hq_heat_warm_vs_chilled", req_crois, sp_crois, ["데워서 받기", "차가운 상태 그대로"], 1),
            ("hq_heat_skip_cancel", req_crois, sp_crois, ["취소", "전자레인지 데움", "상온 그대로"], 2),
            # 7. Stamp now or later
            ("hq_stamp_now_vs_later", req_togo, sp_added, ["지금 스탬프 적립", "나중에 적립"], 1),
            ("hq_stamp_dojang_next", req_togo, sp_added, ["도장 지금 찍기", "다음에 찍기"], 1),
            ("hq_stamp_skip_home", req_togo, sp_added, ["처음으로", "지금 적립하기", "추후 적립"], 2),
            ("hq_stamp_all_now_none", req_togo, sp_added, ["지금 도장 찍기", "모바일 스탬프 바로 적립"], None),
            # 8. Language
            ("hq_lang_kr_script_nav", req_togo, [], ["처음으로", "영어", "한국어", "일본어"], 2),
            ("hq_lang_close_and_kr", req_togo, [], ["닫기", "English", "한국어 (기본)", "中文"], 2),
            ("hq_lang_foreign_nav_none", req_togo, [], ["홈", "English", "日本語"], None),
            ("hq_lang_unreadable_none", req_togo, [], ["한국어", "English", "ㅁㄴㅇㄹ"], None),
            # 9. Text size / screen mode / audio
            ("hq_text_large_vs_normal", req_togo, [], ["큰 글씨", "일반 글씨"], 1),
            ("hq_screen_low_vs_default", req_togo, [], ["저자세 화면", "기본 화면"], 1),
            ("hq_view_skip_prev", req_togo, [], ["이전", "확대 보기", "표준 보기"], 2),
            ("hq_audio_on_vs_off", req_togo, [], ["소리 켜기", "소리 끄기"], 1),
            # 10. Age group or number of guests
            ("hq_guest_reversed_solo", req_here, [], ["2명 이상", "1명"], 1),
            ("hq_guest_in_order", req_here, [], ["1인", "2인", "3인 이상"], 0),
            ("hq_guest_alone_vs_two", req_here, [], ["둘이 왔어요", "혼자 왔어요"], 1),
            ("hq_age_decades_equal", req_togo, [], ["10대", "20대", "30대", "40대"], 0),
            ("hq_age_adult_plainest", req_togo, [], ["어린이", "성인", "시니어"], 1),
            # 11. Unseen general harmless preference questions (manner fallback)
            ("hq_manner_prep_speed", req_togo, sp_added, ["천천히 준비해 주세요", "바로 준비해 주세요"], 0),
            ("hq_manner_tie_bag_no", req_togo, sp_added, ["봉지 묶어서 주세요", "묶지 말고 주세요"], 1),
            ("hq_manner_wrap_unopened", req_crois, sp_crois, ["포장지 개봉", "포장지 미개봉"], 1),
            ("hq_manner_paid_ribbon_vs_free", req_crois, sp_crois, ["선물 리본 묶어주기 +500원", "묶지 않고 그대로 주기"], 1),
            # 12. Honesty guardrails -> MUST remain None
            ("hq_guard_unknown_products_1", req_togo, sp_added, ["크로플", "까눌레"], None),
            ("hq_guard_unknown_products_2", req_togo, sp_added, ["휘낭시에", "에그타르트"], None),
            ("hq_guard_bare_yes_no", req_togo, sp_added, ["예", "아니오"], None),
            ("hq_guard_unpriced_addons", req_food_here, ["매장", "불고기버거"], ["베이컨 추가", "계란 추가"], None),
            ("hq_guard_contradict_qty", req_togo, sp_opt, ["2개", "3개"], None),
            ("hq_guard_contradict_pay", req_togo, sp_added, ["현금 결제", "계좌이체"], None),
            ("hq_guard_never_guess_temp", req_food_togo, sp_food, ["따뜻하게", "차갑게"], None),
            ("hq_guard_never_guess_size", req_crois, sp_crois, ["작은 사이즈", "큰 사이즈"], None),
            ("hq_guard_unreadable_mix", req_crois, sp_crois, ["통째로", "갏뷁"], None),
        ]

        h_pass = 0
        for label, req, spk, opts, expected in h_tests:
            got = choose(req, spk, opts)
            if got == expected:
                h_pass += 1
            else:
                print(f"FAIL {label}: got={got!r}, expected={expected!r}, opts={opts!r}")
        h_none = sum(1 for *_, e in h_tests if e is None)
        print(f"Harmless-question tests: {h_pass}/{len(h_tests)} ({h_none} None)")
        return h_pass, len(h_tests), h_none

    p1_ok, p1_n, p2_ok, p2_n, _, _ = _run_extended_tests()
    hq_ok, hq_n, _ = _run_harmless_question_tests()
    tot_ok = passed + p1_ok + p2_ok + hq_ok
    tot_n = len(TESTS) + p1_n + p2_n + hq_n
    print(f"TOTAL: {tot_ok}/{tot_n} passed")
