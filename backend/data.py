import hashlib
import html
import json
import re
from datetime import UTC, datetime, timedelta
from urllib.parse import urljoin, urlsplit

from .store import db


def now():
    return datetime.now(UTC).isoformat()


def safe_url(u):
    try:
        return (
            u
            if u and urlsplit(u).scheme in ("http", "https") and urlsplit(u).hostname
            else None
        )
    except ValueError:
        return None


def windows(start, end):
    while start <= end:
        last = min(start + timedelta(days=6), end)
        yield start, last
        start = last + timedelta(days=1)


def normalize(src, r):
    def val(*keys):
        return next((str(r[k]).strip() for k in keys if r.get(k)), "")

    title = val("bidNtceNm", "prdctClsfcNoNm", "pblancNm", "title")
    org = val(
        "dminsttNm", "rlDminsttNm", "jrsdInsttNm", "ntceInsttNm", "orderInsttNm", "org"
    )
    ident = val("bidNtceNo", "bfSpecRgstNo", "pblancId", "id")
    if src == "bid" and r.get("bidNtceOrd"):
        ident += "-" + r["bidNtceOrd"]
    url = val("bidNtceDtlUrl", "bidNtceUrl", "pblancUrl", "url")
    if src == "biz" and url:
        url = urljoin("https://www.bizinfo.go.kr", url)
    description = html.unescape(
        re.sub("<[^>]+>", " ", val("bsnsSumryCn", "description"))
    ).strip()
    if src == "company" and url:
        u = urlsplit(url)
        url = u._replace(
            scheme=u.scheme.lower(), netloc=u.netloc.lower(), fragment=""
        ).geturl()
    published = val("bidNtceDt", "rcptDt", "creatPnttm", "published") or None
    ident = (
        ident
        or hashlib.sha256(
            (url or "|".join([title, org, published or ""])).encode()
        ).hexdigest()
    )
    if not title:
        raise ValueError("제목 누락")
    attachments = [
        {
            "url": safe_url(v),
            "name": r.get("ntceSpecFileNm" + k.removeprefix("ntceSpecDocUrl"))
            or "규격 문서",
        }
        for k, v in r.items()
        if k.startswith(("specDocFileUrl", "ntceSpecDocUrl")) and safe_url(v)
    ]
    region_text = val("site") or (val("hashtags") if src == "biz" else title)
    org_regions = [
        n
        for n, p in [
            ("부산", "부산"),
            ("울산", "울산"),
            ("경남", "경남|경상남도|창원|거제|김해"),
        ]
        if re.search(p, org)
    ]
    regions = [
        n
        for n, pat in [
            ("부산", "부산"),
            ("울산", "울산"),
            ("경남", "경남|경상남도|창원|김해|거제|진주|양산|통영|사천"),
        ]
        if re.search(pat, region_text)
    ]
    industry = next(
        (
            i
            for i, p in [
                ("항만·물류", "항만|물류|하역"),
                ("조선·해양", "조선|선박|해양"),
                ("제조·설비", "제조|설비|공정|기계|자동차"),
                ("안전", "안전|재난"),
                ("데이터·IT", "데이터|정보|시스템|AI"),
            ]
            if re.search(p, title + " " + description)
        ),
        "기타",
    )
    return dict(
        id=src + "-" + ident,
        title=title,
        org=org,
        source=src,
        url=safe_url(url),
        description=description,
        published=published,
        deadline=val("bidClseDt", "opninRgstClseDt") or None,
        budget=val("asignBdgtAmt") or None,
        attachments=attachments,
        regions=regions,
        region_basis="명시한 현장"
        if val("site")
        else "지원 대상 태그"
        if src == "biz"
        else "사업명 지역 언급",
        org_regions=org_regions,
        industry=industry,
        customer="B2B" if src == "company" else "정책 신호" if src == "biz" else "B2G",
        strength="INFERRED"
        if src == "biz"
        else "DIRECT"
        if src == "company" and description
        else "INSUFFICIENT",
        location="사용자 등록 발췌"
        if src == "company"
        else "사업 개요"
        if description
        else "사업명",
    )


def save_doc(d, raw):
    body = json.dumps(d, ensure_ascii=False, sort_keys=True)
    h = hashlib.sha256(body.encode()).hexdigest()
    with db() as q:
        return q(
            "INSERT INTO documents VALUES (:id,:b,:r,:h,:t) ON CONFLICT(id) DO UPDATE SET body=excluded.body,raw_payload=excluded.raw_payload,content_hash=excluded.content_hash,updated=excluded.updated WHERE documents.content_hash<>excluded.content_hash",
            id=d["id"],
            b=body,
            r=json.dumps(raw, ensure_ascii=False),
            h=h,
            t=now(),
        ).rowcount


def fixtures():
    for src, id, title, org, desc, site in [
        (
            "company",
            "yard",
            "하역 차량의 대기시간 집계",
            "가상 부산 물류센터",
            "입출차 영상에서 차량별 대기시간을 집계해야 한다.",
            "부산",
        ),
        (
            "company",
            "motor",
            "설비 진동 로그의 이상 구간 탐지",
            "가상 창원 부품공장",
            "설비 점검자가 진동 로그에서 이상 구간을 찾아야 한다.",
            "경남",
        ),
        (
            "bid",
            "port",
            "울산 선박 점검 기록 검색",
            "가상 해양기관",
            "점검자가 선박별 과거 점검 기록을 검색할 수 있어야 한다.",
            "울산",
        ),
        (
            "biz",
            "grant",
            "부산 제조 데이터 활용 지원",
            "가상 산업지원기관",
            "부산 제조기업의 데이터 활용 실증을 지원한다.",
            "부산",
        ),
    ]:
        raw = dict(id=id, title=title, org=org, description=desc, site=site)
        d = normalize(src, raw)
        if src == "bid":
            d["strength"] = "DIRECT"
        save_doc(d, raw)
