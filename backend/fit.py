"""Conservative, source-only screening for a solo computing founder."""

import re

SKIP_TITLE = re.compile(
    r"감리|운영가이드|교육생|참가자 모집|위탁운반|청소용역|시설물관리 용역|시설장비 통합 운영|이용자 정기모집|교육콘텐츠|정보화전략계획|구조변경|교류협력플랫폼|컨설팅 용역"
)
SUPPLY = re.compile(r"구매|구입|납품|임차|라이선스|라이센스|사용권")
ACTION = r"(?:개발|구축|고도화|연동|구현|기능\s*개선|자동화)"
RULES = [
    (
        "AI 융합",
        r"(?:인공지능|(?<![A-Za-z])AI(?![A-Za-z])|RAG|LLM|머신러닝|딥러닝|컴퓨터\s*비전|생성형\s*AI).{0,32}(?:개발|구축|실증|고도화|예측|탐지|분석|자동화|검증)",
    ),
    (
        "AI 융합 후보",
        r"(?:영상|센서|진동|음향|시계열|운전\s*로그).{0,45}(?:탐지|분류|예측|검출|인식|이상.{0,8}(?:찾|판별)|시간.{0,6}집계)",
    ),
    (
        "임베디드",
        r"(?:펌웨어|임베디드|마이크로컨트롤러|IoT|제어기|엣지\s*(?:AI|기기)|센서\s*모듈).{0,26}(?:개발|구현|연동|설계|시제품|제작)",
    ),
    (
        "소프트웨어",
        rf"(?:소프트웨어|시스템|플랫폼|누리집|홈페이지|웹사이트|모바일\s*앱|솔루션|데이터베이스|대시보드|API).{{0,28}}{ACTION}|(?:기록|문서|로그|데이터).{{0,24}}(?:자동\s*(?:집계|분류|추출|분석)|검색할 수 있어야)",
    ),
]
RULES = [(label, re.compile(pattern, re.I)) for label, pattern in RULES]


def fit(doc):
    title = doc["title"]
    if SKIP_TITLE.search(title):
        return None
    for segment in [title, *re.split(r"[\n。.!?]", doc["description"])]:
        if re.search(r"(?:개발|구축|구현|연동).{0,5}(?:제외|불필요|않음)", segment):
            continue
        if re.search(
            r"사업자등록|입찰참가자격|소프트웨어사업자|업종코드|연구제조센터 구축사업",
            segment,
        ):
            continue
        if doc["source"] == "biz" and not re.search(
            r"공정|불량|산업안전|검출|진단|의료기기|예측|예지|물류|제조AI|자동화",
            segment,
        ):
            continue
        for label, pattern in RULES:
            m = pattern.search(segment)
            if not m:
                continue
            if SUPPLY.search(title) and not re.search(r"개발|구현|연동", m.group()):
                continue
            if doc["source"] == "biz" and label not in ("AI 융합", "AI 융합 후보"):
                continue
            return {"track": label, "quote": m.group()}
    return None
