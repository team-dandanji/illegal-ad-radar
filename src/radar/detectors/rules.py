"""
불법광고 판별 규칙

단순 부분문자열 매칭은 '온라인'(라인), '오피스'(오피), '일수록'(일수) 같은
일반 문장을 오탐하므로, 키워드를 등급별로 나누고 조합으로 판정합니다.

- STRONG  : 단독으로도 불법광고로 볼 수 있는 표현 (공백/기호 제거 후 비교)
- CORE    : 불법광고와 관련 있지만 일반 문장에도 쓰일 수 있는 표현
- CONTEXT : 홍보 문구에 흔한 표현 (무료, 지급, 이벤트 ...)
- CONTACT : 연락처 패턴 (텔레그램 아이디 등)

판정: STRONG 1개 이상 / CORE 2개 이상 / CORE 1개 + (CONTACT 또는 CONTEXT 2개 이상)
단, '불법·예방·근절·신고센터' 등 계도 문구가 있고 연락처가 없으면 광고로 보지 않음.
(단, '단속 걱정 없는', '불법 아닌'처럼 계도 단어를 부정한 홍보 문구는 계도 문구로 보지 않음)
"""
import re
from dataclasses import dataclass, field
from typing import FrozenSet, Iterable

# 공백/기호를 제거한 소문자 텍스트에 대해 검사 (정규식)
STRONG_PATTERNS = [
    # 도박
    "카지노", "바카라", "슬롯머신", "릴게임", "사설토토", "토토사이트", "안전놀이터", "메이저놀이터",
    "먹튀검증", "먹튀사이트", r"첫충(?!전)", r"매충(?!전)", "꽁머니", "가입머니", "홀덤", "파워볼",
    "사다리게임", "블랙잭", "스포츠픽", "총판모집",
    # 성매매/음란
    "조건만남", "출장마사지", "출장안마", "출장샵", "오피사이트", "오피걸", "휴게텔", "립카페",
    "키스방", "야동", "섹스", "성인용품", "성인방송", "성인웹툰", "섹파", "유흥사이트",
    # 불법 금융
    "작업대출", "소액결제현금화", "카드깡", "휴대폰깡", "통장매매", "대포통장", "일수대출", "내구제대출",
    # 불법 의약품
    "비아그라", "시알리스", "레비트라", "최음제", "흥분제", "물뽕", "졸피뎀",
    # 영문
    "casino", "baccarat", "bet365", "1xbet", "megabet", "slotgame", "totosite",
    "viagra", "cialis", "levitra", "porn", "sportsbook", "onlyfans",
]

# 단어 경계로 검사해야 오탐이 없는 강한 영문 키워드 (공백이 남은 소문자 텍스트 기준)
STRONG_WORD_PATTERNS = [
    ("sex", r"(?<![a-z])sex(?![a-z])"),
]

# 공백이 남아 있는 소문자 텍스트에 대해 검사 (이름, 정규식)
CORE_PATTERNS = [
    ("슬롯", r"슬롯"),
    ("토토", r"토토(?!로)"),
    ("베팅", r"[배베]팅"),
    ("bet", r"(?<![a-z])bet(?![a-z])"),
    ("환전", r"환전"),
    ("롤링", r"롤링"),
    ("총판", r"총판"),
    ("먹튀", r"먹튀"),
    ("룰렛", r"룰렛"),
    ("포커", r"포커(?!스)"),
    ("오피", r"(?<![가-힣])오피(?!스|셜|니언|노|오)"),
    ("안마", r"안마(?!의자|당|산|도|면|기)"),
    ("건마", r"(?<![가-힣])건마(?![가-힣])"),
    ("텔레그램", r"텔레그램"),
    ("급전", r"급전"),
    ("발기부전", r"발기부전"),
    ("배당", r"배당"),
    # 영문 (닮은꼴 글자 위장에 자주 쓰이는 단어)
    ("slot", r"(?<![a-z])slots?(?![a-z])"),
    ("toto", r"(?<![a-z])toto(?![a-z])"),
    ("poker", r"(?<![a-z])poker(?![a-z])"),
    ("betting", r"(?<![a-z])betting(?![a-z])"),
    ("jackpot", r"(?<![a-z])jackpot(?![a-z])"),
    ("roulette", r"(?<![a-z])roulette(?![a-z])"),
    ("gambling", r"(?<![a-z])gambl(?:e|ing)(?![a-z])"),
]

CONTEXT_PATTERNS = [
    ("무료", r"무료"), ("체험", r"체험"), ("지급", r"지급"), ("보너스", r"보너스"),
    ("이벤트", r"이벤트"), ("코드", r"코드"), ("가입", r"가입"), ("당일", r"당일"),
    ("즉시", r"즉시"), ("퍼센트", r"\d+\s*%"), ("추천", r"추천"), ("사이트", r"사이트"),
    ("바로가기", r"바로\s*가기"), ("입금", r"입금"), ("출금", r"출금"), ("신규", r"신규"),
    ("vip", r"(?<![a-z])vip(?![a-z])"), ("수익", r"수익"), ("상담", r"상담"), ("충전", r"충전"),
]

CONTACT_PATTERNS = [
    ("텔레그램ID", r"(?<![\w.])@[a-z0-9_]{4,}"),
    ("t.me", r"t\.me/"),
    ("카톡ID", r"카톡\s*(?:id|아이디)?\s*[:：]?\s*[a-z0-9_]{3,}"),
    ("텔레ID", r"텔레\s*[:：]?\s*@?[a-z0-9_]{4,}"),
    ("라인ID", r"라인\s*(?:id|아이디)\s*[:：]?\s*[a-z0-9_]{3,}"),
    ("휴대폰번호", r"010[-.\s]?\d{4}[-.\s]?\d{4}"),
]

AWARENESS_RE = re.compile(r"불법|예방|근절|단속|처벌|중독|신고\s*센터|신고\s*안내|신고하|피해\s*주의|주의보")

# 계도 단어를 부정해 오히려 홍보에 쓰는 표현 ('단속 걱정 없는', '불법 아닌', '처벌 없이')
# → 계도 문구로 보지 않음
NEGATED_AWARENESS_RE = re.compile(
    r"(?:불법|단속|처벌|적발|신고)\s*(?:걱정|위험|염려|우려|부담)?\s*(?:이|은|는|가)?\s*"
    r"(?:없|아닌|아님|아니|안\s*되|않|무관|제로|0\s*%|0건)"
)

_STRONG = [(p, re.compile(p)) for p in STRONG_PATTERNS]
_STRONG_WORD = [(n, re.compile(p)) for n, p in STRONG_WORD_PATTERNS]
_CORE = [(n, re.compile(p)) for n, p in CORE_PATTERNS]
_CONTEXT = [(n, re.compile(p)) for n, p in CONTEXT_PATTERNS]
_CONTACT = [(n, re.compile(p)) for n, p in CONTACT_PATTERNS]
_COMPACT_RE = re.compile(r"[\W_]+")


def _label(pattern: str) -> str:
    return re.sub(r"\(\?<?[!=][^)]*\)", "", pattern)


@dataclass(frozen=True)
class AdMatch:
    is_ad: bool
    strong: FrozenSet[str] = field(default_factory=frozenset)
    core: FrozenSet[str] = field(default_factory=frozenset)
    context: FrozenSet[str] = field(default_factory=frozenset)
    contact: FrozenSet[str] = field(default_factory=frozenset)
    awareness: bool = False

    @property
    def keywords(self) -> FrozenSet[str]:
        return self.strong | self.core | self.context | self.contact

    def summary(self) -> str:
        parts = []
        if self.strong:
            parts.append("강한 키워드: " + ", ".join(sorted(self.strong)))
        if self.core:
            parts.append("관련 키워드: " + ", ".join(sorted(self.core)))
        if self.contact:
            parts.append("연락처: " + ", ".join(sorted(self.contact)))
        if self.context:
            parts.append("홍보 표현: " + ", ".join(sorted(self.context)))
        return " / ".join(parts)


def analyze_ad(variants: Iterable[str]) -> AdMatch:
    strong, core, ctx, contact = set(), set(), set(), set()
    aware = False
    for v in variants:
        if not v:
            continue
        low = v.lower()
        compact = _COMPACT_RE.sub("", low)
        for p, rx in _STRONG:
            if rx.search(compact):
                strong.add(_label(p))
        for n, rx in _STRONG_WORD:
            if rx.search(low):
                strong.add(n)
        for n, rx in _CORE:
            if rx.search(low):
                core.add(n)
        for n, rx in _CONTEXT:
            if rx.search(low):
                ctx.add(n)
        for n, rx in _CONTACT:
            if rx.search(low):
                contact.add(n)
        if AWARENESS_RE.search(low) and not NEGATED_AWARENESS_RE.search(low):
            aware = True
    is_ad = bool(strong) or len(core) >= 2 or (bool(core) and (bool(contact) or len(ctx) >= 2))
    if is_ad and aware and not contact:
        is_ad = False
    return AdMatch(is_ad, frozenset(strong), frozenset(core), frozenset(ctx), frozenset(contact), aware)
