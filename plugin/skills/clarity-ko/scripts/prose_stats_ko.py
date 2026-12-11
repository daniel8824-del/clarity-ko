#!/usr/bin/env python3
"""
prose_stats_ko.py — 한국어 글의 글버릇이 있는 자리를 찾는다. 진단 전용.

clarity 의 scripts/prose_stats.py 를 항목마다 한국어로 옮긴 것이다. 그 대본은 낱말을 로마자로만
세어서 한국어 글의 버릇을 잡지 못한다. 어느 영어 목록이 어느 한국어 목록으로 왔는지는 아래 PORT 에
있고, check.py 가 원본이 바뀌었는지 본다. 원칙은 그대로 따른다: 종합 점수와 판정을 내지 않는다. 걸린 자리는 가설이고, 문단을 열어 clarity-ko 의 references/patterns-ko.md 로
판단한다.

Usage:
    python3 prose_stats_ko.py draft.txt
    python3 prose_stats_ko.py draft.txt --json
    python3 <clarity>/scripts/strip_markdown.py draft.md | python3 prose_stats_ko.py -
"""

import json
import re
import statistics
import sys

# ---------------------------------------------------------------- 살필 말
# 시대와 모델에 따라 바뀌는 목록이다. 안 걸렸다고 통과가 아니고, 걸렸다고 흠이 아니다.

HEDGES = [
    r"것 같", r"로 보인다", r"로 보입니다", r"로 보여", r"수(?:도|는)? 있", r"듯하", r"듯 하",
    r"듯싶", r"아마(?:도)?(?![가-힣])", r"어쩌면", r"여겨진", r"여겨집", r"판단된", r"판단됩",
    r"가능성이 있", r"지도 모른", r"지도 모릅", r"편이다", r"편입니다", r"대체로", r"일반적으로",
    r"어느 정도", r"다소", r"비교적",
]

BOOSTERS = [
    "매우", "정말", "굉장히", "대단히", "무척", "너무나", "핵심적", "필수적", "결정적",
    "혁신적", "획기적", "압도적", "파격적", "폭발적", "전례 없는", "놀라운", "강력한",
    "탁월한", "중요한", "중요합니다", "중요하다", "반드시", "무엇보다", "그 어느 때보다",
    "근본적",
]

SIGNPOSTS = [
    "또한", "따라서", "즉", "나아가", "아울러", "게다가", "더욱이", "더불어", "그러므로",
    "그러나", "하지만", "한편", "반면", "결국", "결론적으로", "요약하면", "정리하자면",
    "종합하면", "먼저", "우선", "다음으로", "마지막으로", "첫 번째로", "두 번째로", "세 번째로", "네 번째로", "특히", "물론", "이처럼", "이렇듯",
    "그럼에도", "뿐만 아니라", "이는", "이를 통해", "이 점에서",
]

CONTRASTIVE = [
    r"아니라(?!고)", r"이 아닌 ", r"가 아닌 ", r"단순히", r"단순한 [^.?!\n]{0,30}(?:아니(?!라고)|넘어)",
    r"[을를] 넘어", r"에서 [^.?!\s]{1,15}로의 (?:전환|변화|이동|진화)",
    r"인가, [^.?!\n]{1,30}인가", r"[과와] 다르지 않", r"에 다름 아니",
    r"반드시 [^.?!\n]{0,20}(?:것은|건) 아니", r"여전히 남",
]

VAGUE_ATTRIBUTION = [
    "전문가들은", "전문가들에 따르면", "연구에 따르면", "연구 결과에 따르면", "통계에 따르면",
    "조사에 따르면", "일각에서는", "업계에서는", "많은 사람들이", "많은 이들이",
    "알려져 있다", "알려져 있습니다", "라고들 한다", "라고들 합니다",
]

IMPORTANCE = [
    "중요한 점은", "주목할 만", "시사하는 바", "핵심적인 역할", "중요한 역할",
    "그 어느 때보다", "의미가 크", "큰 의미", "새로운 지평", "패러다임",
]

# 근거 없이 쓰였을 때만 버릇인 중요성 표현. 같은 문장에 숫자나 원인 표지가 있으면 걸지 않는다.
IMPORTANCE_BARE = [
    r"중요(?:합니다|하다|해요|해졌|해진)", r"중요한 것은", r"소중(?:합니다|해요|하다)",
    r"가장 (?:중요|기본|소중|핵심|필요)(?:합니다|하다|해요|입니다|이다|이에요|예요)",
    r"무엇보다 (?:중요|소중|필요)", r"^핵심은", r"큰 차이를 만", r"지금이야말로",
]

# 글이 무엇을 할지 예고하는 안내와 스스로 묻고 넘어가는 물음
META_RE = [
    r"오늘날[^.?!]{0,20}(?:시대|환경|세상)",
    r"[가-힣]\s?보(?:겠습니다|고자 합니다|려 합니다|려고 합니다|도록 하겠습니다)",
    r"[가-힣]\s?(?:볼게요|보려고 해요|보려 해요|보겠어요|보겠다|보려 한다|보고자 한다)(?![가-힣])",
    r"(?:살펴|알아|짚어|들여다|따져|정리해|생각해)\s?보자(?![가-힣])",
    r"보시겠습니까\?",
    r"(?:이야기|말씀드|소개|설명|정리)(?:할게요|하겠습니다|하려고 해요|하려 합니다|하고자 합니다|리겠습니다|릴게요)",
    r"(?:말씀드리고|당부드리고) 싶은 (?:건|것은)", r"싶은 (?:말이|것이) 있",
    r"크게 [두세네] 가지",
    r"^그렇다면 [^.?!]*\?",
]

# 읽는 사람에게 권하며 끝내는 맺음
CLOSER_RE = [
    r"보시기(?:를)? (?:권합니다|바랍니다)", r"시작해 보(?:세요|십시오)",
    r"이유가 (?:바로 )?여기에 있", r"응원(?:합니다|할게요|하겠습니다)", r"기대하겠습니다",
    r"(?:되었으면|됐으면) 좋겠(?:어요|습니다)", r"순간이 올 (?:거예요|것입니다)",
]

# 「~이다」로 쓰면 될 자리를 꾸민 서술어로 바꾼 꼴(영어 serves as · stands as · boasts)
COPULA = re.compile(
    r"역할을 (?:한다|합니다|해요|하고 있)|로서? 기능(?:한다|합니다|하고)|자리 잡(?:았|고 있)|"
    r"자리매김|[을를] 자랑(?:한다|합니다|하는)|[을를] 선보(?:인다|입니다|이는)"
)

# 문장을 여는 부사절(영어 Building on · Given · Considering 꼴의 문두)
ADVERBIAL_OPENERS = re.compile(
    r"^[^,.\n]{2,40}(?:[을를] (?:바탕으로|고려하면|고려할 때|감안하면|감안할 때|살펴보면|돌아보면|통해)|"
    r"에 (?:기반하여|기반해|비추어 보면|주목하면|힘입어)),"
)

FALSE_AGENCY = re.compile(
    r"(?:기술|시대|데이터|시장|사회|변화|미래|역사|AI|인공지능)[이가은는] [^.?!\n]{0,20}"
    r"(?:묻는다|묻습니다|부른다|부릅니다|요구한다|요구합니다|말한다|말합니다|말해 ?준다|"
    r"말해 ?줍니다|보여 ?준다|보여 ?줍니다|이끈다|이끕니다)"
)

STOCK_OPENERS = [
    "빠르게 변화하는", "의 영역에서", "에 관해서라면", "본질적으로", "주목할 점은", "주목할 필요가 있",
    "한 세상에서", "현실은 ", "사실은 이렇", "거두절미하고", "분명히 말씀드리", "분명히 말하자면",
    "불편한 진실", "분명한 것은", "곱씹어", "꼭 알아야 할", "함께 알아봅시다", "하나씩 뜯어", "급변하는", "이 글에서는", "본 글에서는", "살펴보겠습니다",
    "알아보겠습니다", "살펴보도록", "알아보도록",
]

STOCK_CLOSERS = [
    "결론적으로", "요약하면", "정리하자면", "종합하면", "앞으로의 미래", "할 때입니다",
    "시점입니다", "할 순간입니다", "기대됩니다", "한마디로", "요컨대",
]

LEXIS = [
    "여정", "지평", "시너지", "생태계", "청사진", "원활", "극대화", "다각적",
    "심층적", "포괄적", "종합적", "파고들", "깊이 들여다", "방증", "부각", "함양", "제고",
    "헤쳐 나가", "끊임없이 진화", "끊임없이 변화", "판도를 바꾸", "게임 체인저", "레버리지",
    "조명하", "조명한", "다면적", "유기적", "총체적", "초석", "밑거름", "디딤돌", "마중물",
    "원동력", "나침반", "심층 분석",
]

CHATBOT = [
    "물론입니다", "좋은 질문", "도움이 되셨", "도움이 되길", "도움이 되었기를", "도움이 되었으면", "도움이 됐으면",
    "궁금한 점이 있으시면", "말씀해 주세요", "설명해 드리겠습니다", "정리해 드리겠습니다",
    "다음과 같습니다",
]

TRANSLATIONESE = {
    "에 대해 · 대하여 · 대한": r"에 (?:대해|대하여|대한)",
    "를 통해 · 통하여": r"[을를] (?:통해|통하여)",
    "에 있어(서)": r"에 있어",
    "에 의해": r"에 의해",
    "이중 피동(되어진 · 지게 된)": r"되어[진지]|지게 [된되]",
    "가지고 있": r"가지고 있",
    "을 위해 · 위하여": r"[을를] (?:위해|위하여)",
    "에 기반 · 바탕으로": r"에 기반|[을를] 바탕으로",
}

COMMA_AFTER_CONNECTIVE = re.compile(r"[가-힣](?:고|며|지만|면서|아서|어서|는데),\s")
TRIAD = re.compile(
    r"([가-힣]{2,10}),\s*([가-힣]{2,10}),?\s*(?:그리고|및)\s*([가-힣]{2,10})"
)

# 영어 원본(clarity/scripts/prose_stats.py)의 목록이 한국어 대본의 어느 목록으로 왔는지.
# check.py 가 원본의 목록 이름이 모두 여기 있는지, 가리킨 한국어 목록이 비어 있지 않은지 본다.
PORT = {
    "HEDGES": ["HEDGES"], "HEDGE_PHRASES": ["HEDGES"], "BOOSTERS": ["BOOSTERS"],
    "SIGNPOSTS": ["SIGNPOSTS"], "CLOSERS": ["STOCK_CLOSERS", "CLOSER_RE"],
    "OPENER_PHRASES": ["STOCK_OPENERS", "META_RE"], "LEXIS": ["LEXIS"],
    "CONTRASTIVE": ["CONTRASTIVE"], "COPULA": ["COPULA"], "FALSE_AGENCY": ["FALSE_AGENCY"],
    "PARTICIPIAL_HEADS": ["ADVERBIAL_OPENERS"], "TRIAD": ["TRIAD"], "CHATBOT": ["CHATBOT"],
}
# 한국어로 옮기지 않는 영어 목록과 그 까닭
ENGLISH_ONLY = {
    "COMMON_CAPS": "대문자로 고유명사를 가려 닻을 세는 데 쓴다. 한국어에는 대문자가 없어 로마자 표기를 닻으로 센다",
}
# 영어 출력 항목 가운데 한국어에서 이름만 바뀐 것(낱말 → 어절)
KEY_RENAMES = {
    "words": "eojeols", "cadence_masking": "short_line_share",
    "paragraph_word_cv": "paragraph_eojeol_cv",
    "mean_body_sentence_words": "mean_body_sentence_eojeols",
}
# 한국어에만 두는 항목: 영어 원본의 고쳐 쓰기 지침(references/edit.md)과 한국어 문장의 특성에서 왔다.
KOREAN_ONLY = [
    "hangul_share", "fragment_runs", "same_ending_runs", "vague_attribution", "long_contrasts",
    "importance_claims", "translationese", "comma_after_connective",
]

SENT_END = re.compile(r"[.!?…]+[\"'”’」』)\]]*(?=\s|$)")
EOJEOL_RE = re.compile(r"\S*[가-힣A-Za-z0-9]\S*")
HANGUL_RE = re.compile(r"[가-힣]")
LATIN_RE = re.compile(r"[A-Za-z]")
LATIN_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9.+#-]+")
DASH_RE = re.compile(r"—|–|(?<=\s)--(?=\s)|(?<=\s)-(?=\s)")
NUM_RE = re.compile(r"\d[\d,.]*%?")
QUOTE_RE = re.compile(r'"[^"\n]{4,}"|“[^”\n]{4,}”|「[^」\n]{4,}」|‘[^’\n]{4,}’')

BODY_MIN_EOJEOL = 5
FRAGMENT_MAX_EOJEOL = 2
SENTENCE_FINAL = "다요까죠네자라오"      # 문장을 끝내는 어미의 마지막 글자
OVERLOAD_EOJEOL = 25
SAME_ENDING_RUN = 4
PIVOT_MAX_EOJEOL = 10
# 원인 표지. 연결어미 「~서」는 낱말 끝에 올 때만 치고, 에서 · 로서 · 면서 · 고서 · 께서는 뺀다.
CAUSAL_RE = re.compile(r"때문|므로|덕분|탓에|(?<=[가-힣])(?<![에로면고께])서(?![가-힣])")
ADDITIVE_RE = re.compile(r"뿐(?:만)? 아니라")
SHORT_TEXT_EOJEOL = 250


def sentences(text):
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        start = 0
        for m in SENT_END.finditer(line):
            piece = line[start:m.end()].strip()
            if piece:
                out.append(piece)
            start = m.end()
        tail = line[start:].strip()
        if tail:
            out.append(tail)
    return out


def paragraphs(text):
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def eojeols(text):
    return EOJEOL_RE.findall(text)


def cv(values):
    vals = [v for v in values if v > 0]
    if len(vals) < 2:
        return 0.0
    mean = statistics.mean(vals)
    return statistics.pstdev(vals) / mean if mean else 0.0


def count_regexes(text, patterns):
    return sum(len(re.findall(p, text)) for p in patterns)


def count_phrases(text, phrases):
    return sum(text.count(p) for p in phrases)


def phrase_hits(text, phrases):
    return sorted({p for p in phrases if p in text})


def split_contrasts(sents):
    """대비 문장을 둘로 가른다. 짧고 원인을 밝히지 않는 대구(A가 아니라 B다)는 공식인 경우가 많고,
    길거나 원인을 밝히거나 덧붙이는(뿐만 아니라) 대비는 내용이 받쳐 주는 경우가 많다.
    영어 원본에는 없는 가름이다. 한국어는 「아니라」가 사실을 견줄 때도 흔히 쓰여 나눠 둔다.
    어느 쪽이든 문단을 읽고 판단한다."""
    compiled = [re.compile(p) for p in CONTRASTIVE]
    pivots, earned = [], []
    for s in sents:
        if not any(rx.search(s) for rx in compiled):
            continue
        plain = len(eojeols(s)) <= PIVOT_MAX_EOJEOL and not CAUSAL_RE.search(s)
        (pivots if plain and not ADDITIVE_RE.search(s) else earned).append(s[:90])
    return pivots, earned


def importance_claims(sents):
    """늘 거는 표현, 또는 숫자도 원인 표지도 없이 쓰인 중요성 표현이 든 문장."""
    bare = [re.compile(p) for p in IMPORTANCE_BARE]
    out = []
    for s in sents:
        always = any(p in s for p in IMPORTANCE)
        unsupported = (any(rx.search(s) for rx in bare)
                       and not re.search(r"\d", s) and not CAUSAL_RE.search(s))
        if always or unsupported:
            out.append(s[:90])
    return out


def regex_sentences(sents, patterns, width=90):
    compiled = [re.compile(p) for p in patterns]
    return [s[:width] for s in sents if any(rx.search(s) for rx in compiled)]


def unsourced(sents):
    """출처 표현이 있고 그 문장에 숫자(연도 · 인원 · 비율)가 없는 문장."""
    return [s[:90] for s in sents
            if any(p in s for p in VAGUE_ATTRIBUTION) and not re.search(r"\d", s)]


def ending_key(sentence):
    core = re.sub(r"[^가-힣]+$", "", sentence)
    return core[-3:] if len(core) >= 3 else ""


def same_ending_runs(sents):
    """같은 끝 세 글자가 SAME_ENDING_RUN 문장 이상 이어진 자리."""
    runs, i = [], 0
    while i < len(sents):
        key = ending_key(sents[i])
        j = i + 1
        while key and j < len(sents) and ending_key(sents[j]) == key:
            j += 1
        if key and j - i >= SAME_ENDING_RUN:
            runs.append(f"「{key}」 {j - i}문장 연속: {sents[i][:60]}")
        i = j
    return runs


def fragment_runs(sents):
    """두 어절 이하 조각 문장이 둘 이상 이어진 자리(빠르게. 정확하게.).
    「감사합니다.」처럼 종결어미로 끝난 짧은 문장은 조각으로 치지 않는다."""
    runs, buf = [], []
    for s in sents + [""]:
        core = re.sub(r"[^가-힣]+$", "", s)
        is_fragment = (bool(core) and len(eojeols(s)) <= FRAGMENT_MAX_EOJEOL
                       and s[-1] in ".!?" and core[-1] not in SENTENCE_FINAL)
        if is_fragment:
            buf.append(s)
            continue
        if len(buf) >= 2:
            runs.append(" ".join(buf)[:110])
        buf = []
    return runs


def signpost_of(sentence):
    for word in SIGNPOSTS:
        if sentence.startswith(word):
            rest = sentence[len(word):len(word) + 1]
            if rest == "" or not HANGUL_RE.match(rest):
                return word
    return None


def analyze(text):
    sents = sentences(text)
    paras = paragraphs(text)
    words = eojeols(text)
    n_words = len(words) or 1

    sent_lens = [len(eojeols(s)) for s in sents]
    body_lens = [n for n in sent_lens if n >= BODY_MIN_EOJEOL]
    short_lens = [n for n in sent_lens if n < BODY_MIN_EOJEOL]

    n_hedge = count_regexes(text, HEDGES)
    n_boost = count_phrases(text, BOOSTERS)

    hedge_rx = [re.compile(p) for p in HEDGES]
    co_occur = [
        s[:110] for s in sents
        if any(rx.search(s) for rx in hedge_rx) and any(b in s for b in BOOSTERS)
    ]

    signpost_openers = [s[:90] for s in sents if signpost_of(s)]

    n_hangul = len(HANGUL_RE.findall(text))
    n_latin = len(LATIN_RE.findall(text))
    hangul_share = n_hangul / (n_hangul + n_latin) if (n_hangul + n_latin) else 0.0

    anchors = (
        len(NUM_RE.findall(text)) + len(QUOTE_RE.findall(text))
        + len(LATIN_TOKEN_RE.findall(text))
    )

    pivots, long_contrasts = split_contrasts(sents)

    translationese = []
    for label, pattern in TRANSLATIONESE.items():
        n = len(re.findall(pattern, text))
        if n:
            translationese.append(f"{label} ×{n}")

    return {
        "size": {
            "eojeols": len(words),
            "sentences": len(sents),
            "paragraphs": len(paras),
            "hangul_share": round(hangul_share, 3),
        },
        "cadence": {
            "body_sentence_cv": round(cv(body_lens), 3),
            "all_sentence_cv": round(cv(sent_lens), 3),
            "short_line_share": round(
                len(short_lens) / len(sent_lens), 3) if sent_lens else 0.0,
            "paragraph_eojeol_cv": round(cv([len(eojeols(p)) for p in paras]), 3),
            "mean_body_sentence_eojeols": round(
                statistics.mean(body_lens), 1) if body_lens else 0.0,
        },
        "density": {
            "hedge_booster_per_100": round((n_hedge + n_boost) / n_words * 100, 2),
            "hedge_per_100": round(n_hedge / n_words * 100, 2),
            "booster_per_100": round(n_boost / n_words * 100, 2),
            "anchors_per_100": round(anchors / n_words * 100, 2),
            "signpost_opener_share": round(
                len(signpost_openers) / len(sents), 3) if sents else 0.0,
        },
        "high_signal_clusters": {
            "hedge_booster_same_sentence": co_occur,
            "participial_openers": [s[:90] for s in sents if ADVERBIAL_OPENERS.match(s)],
            "contrastive_pivots": pivots,
            "fragment_runs": fragment_runs(sents),
            "same_ending_runs": same_ending_runs(sents),
        },
        "look_here": {
            "vague_attribution": unsourced(sents),
            "long_contrasts": long_contrasts,
            "importance_claims": importance_claims(sents),
            "copula_displacement": [m.group() for m in COPULA.finditer(text)],
            "false_agency": [m.group() for m in FALSE_AGENCY.finditer(text)],
            "signpost_openers": signpost_openers[:25],
            "triads": [" / ".join(m) for m in TRIAD.findall(text)][:25],
            "translationese": translationese,
            "comma_after_connective": len(COMMA_AFTER_CONNECTIVE.findall(text)),
            "dash_count": len(DASH_RE.findall(text)),
            "multi_dash_sentences": [s[:110] for s in sents if len(DASH_RE.findall(s)) >= 2],
            "overloaded_sentences": [
                f"({n}어절) {t[:96]}" for t, n in
                sorted(zip(sents, sent_lens), key=lambda x: -x[1]) if n > OVERLOAD_EOJEOL
            ],
            "stock_openers": phrase_hits(text, STOCK_OPENERS) + regex_sentences(sents, META_RE),
            "stock_closers": phrase_hits(text, STOCK_CLOSERS) + regex_sentences(sents, CLOSER_RE),
            "model_lexis": phrase_hits(text, LEXIS),
            "chatbot_residue": phrase_hits(text, CHATBOT),
        },
    }


LABELS = {
    "hedge_booster_same_sentence": "완곡과 강조가 한 문장에",
    "participial_openers": "문두 부사절(~을 바탕으로, )",
    "copula_displacement": "꾸민 서술어(~역할을 한다 · ~로 기능한다)",
    "multi_dash_sentences": "줄표가 둘 이상인 문장",
    "contrastive_pivots": "짧은 대구 공식(A가 아니라 B)",
    "long_contrasts": "긴 대비 · 원인을 밝힌 대비(내용이 받쳐 주는지 확인)",
    "fragment_runs": "조각 문장 연속",
    "same_ending_runs": "같은 문장 끝 연속",
    "vague_attribution": "출처 없는 인용",
    "importance_claims": "까닭 없는 중요성",
    "false_agency": "추상 주어",
    "signpost_openers": "문두 접속 남발",
    "triads": "셋 묶음",
    "translationese": "번역투",
    "comma_after_connective": "연결어미 뒤 쉼표",
    "dash_count": "줄표",
    "overloaded_sentences": "긴 문장",
    "stock_openers": "틀에 박힌 첫머리 · 메타 안내",
    "stock_closers": "틀에 박힌 맺음",
    "model_lexis": "모델 말버릇",
    "chatbot_residue": "챗봇 말투",
}


def report(stats):
    lines = []
    s = stats["size"]
    lines.append(f"{s['eojeols']} 어절, {s['sentences']} 문장, {s['paragraphs']} 문단")
    if s["hangul_share"] < 0.3:
        lines.append(
            "  알림: 한글 비율이 낮다. 영어 글이면 clarity 의 scripts/prose_stats.py 를 쓴다."
        )
    if s["eojeols"] < SHORT_TEXT_EOJEOL:
        lines.append(
            f"  알림: {SHORT_TEXT_EOJEOL} 어절 미만이다. 이 길이에서는 리듬과 밀도 숫자가 흔들린다."
        )
    lines.append("")
    lines.append("측정값(있는 그대로의 숫자, 목표가 아님)")
    c, d = stats["cadence"], stats["density"]
    lines.append(f"  본문 문장 길이 변동  body_sentence_cv       {c['body_sentence_cv']}")
    lines.append(f"  짧은 줄 비율         short_line_share       {c['short_line_share']}")
    lines.append(f"  완곡 / 100어절       hedge_per_100          {d['hedge_per_100']}")
    lines.append(f"  강조 / 100어절       booster_per_100        {d['booster_per_100']}")
    lines.append(f"  닻 / 100어절         anchors_per_100        {d['anchors_per_100']}")
    lines.append(f"  문두 접속 비율       signpost_opener_share  {d['signpost_opener_share']}")
    lines.append("  같은 글의 앞뒤 판끼리 견준다. 초안을 어떤 표준 값과 견주지 않는다.")
    lines.append("  닻 = 숫자 · 따옴표 인용 · 로마자 표기(이름 · 용어).")
    if c["short_line_share"] > 0.15:
        lines.append(
            f"  알림: {BODY_MIN_EOJEOL} 어절 미만인 줄이 많다. 제목 · 목록 줄이면 본문 문장 길이 변동만 본다."
        )

    lines.append("")
    lines.append("강한 신호(앞뒤 문맥에서 확인)")
    for key, items in stats["high_signal_clusters"].items():
        lines.append(f"  {LABELS[key]} {key} ({len(items)})")
        for item in items[:8]:
            lines.append(f"      {item}")
        if len(items) > 8:
            lines.append(f"      ... {len(items) - 8} 개 더")

    lines.append("")
    lines.append("살필 자리(가설이지 판정이 아님)")
    for key, items in stats["look_here"].items():
        if isinstance(items, int):
            lines.append(f"  {LABELS[key]} {key}: {items}")
            continue
        if not items:
            continue
        lines.append(f"  {LABELS[key]} {key} ({len(items)})")
        for item in items[:8]:
            lines.append(f"      {item}")
        if len(items) > 8:
            lines.append(f"      ... {len(items) - 8} 개 더")

    lines.append("")
    lines.append("종합 점수는 일부러 없다. 숫자는 볼 자리를 찾아 줄 뿐 글을 채점하지 않는다.")
    lines.append("글이 좋은지, 할 말이 있는지는 이 숫자로 알 수 없다. 그 문단을 읽고 판단한다.")
    return "\n".join(lines)


def main():
    args = sys.argv[1:]
    as_json = "--json" in args
    args = [a for a in args if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(1)
    path = args[0]
    if path == "-":
        text = sys.stdin.read()
    else:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()

    stats = analyze(text)
    if as_json:
        print(json.dumps(stats, indent=2, ensure_ascii=False))
    else:
        print(report(stats))


if __name__ == "__main__":
    main()
