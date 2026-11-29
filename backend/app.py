import fcntl
import hashlib
import json
import os
from contextlib import asynccontextmanager
from datetime import date, timedelta
from typing import Literal
from uuid import uuid4

import httpx
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, HttpUrl

from .data import fixtures, normalize, now, save_doc
from .fit import fit
from .pipeline import PROMPT_VERSION, analyze, collect
from .store import MOCK, ROOT, db, migrate


@asynccontextmanager
async def lifespan(app):
    migrate()
    if MOCK:
        fixtures()
    try:
        startup_lock = acquire()
    except HTTPException:
        startup_lock = None
    if startup_lock:
        with startup_lock, db() as q:
            q(
                "UPDATE jobs SET status='실패',finished=:t WHERE status='진행 중'",
                t=now(),
            )
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/config")
def config():
    return {"mock": MOCK}


def owner():
    if MOCK:
        return "mock-owner"
    with db() as q:
        return (
            q("SELECT user_id FROM owner_account WHERE singleton=1").scalar()
            or "local-owner"
        )


@app.middleware("http")
async def local_only(request: Request, call_next):
    import re

    from starlette.responses import PlainTextResponse

    host = request.headers.get("host", "")
    origin = request.headers.get("origin")
    local = r"(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]+)?"
    if not re.fullmatch(local, host) or (
        origin and not re.fullmatch("http://" + local, origin)
    ):
        return PlainTextResponse("Local access only", status_code=403)
    return await call_next(request)


def document(id):
    with db() as q:
        row = q("SELECT body,content_hash FROM documents WHERE id=:id", id=id).first()
    if not row:
        raise HTTPException(404, "자료 없음")
    d = json.loads(row[0])
    d["fit"] = fit(d)
    if not d["fit"]:
        raise HTTPException(404, "기술 요구 범위 밖의 자료입니다")
    return d, row[1]


@app.get("/documents")
def listing(
    search: str = "",
    region: str = "",
    customer: str = "",
    industry: str = "",
    strength: str = "",
    org: str = "",
    tech: str = "",
    max_weeks: int = 0,
    min_budget: int = 0,
    max_budget: int = 0,
    page: int = 1,
    sort: str = "fit",
    user=Depends(owner),
):
    with db() as q:
        rows = q(
            "SELECT body,updated,content_hash FROM documents ORDER BY updated DESC"
        ).all()
        ideas = {k: json.loads(b) for k, b in q("SELECT cache_key,body FROM ideas")}
        saved = {
            i: (n, s)
            for i, n, s in q(
                "SELECT doc_id,note,status FROM saved WHERE owner=:u", u=user
            )
        }
    arr = []
    for b, t, h in rows:
        d = json.loads(b)
        d["fit"] = fit(d)
        if not d["fit"]:
            continue
        model = "demo" if MOCK else os.getenv("LLM_MODEL", "")
        idea = ideas.get(
            hashlib.sha256((d["id"] + h + model + PROMPT_VERSION).encode()).hexdigest()
        )
        if idea:
            d["strength"] = idea["strength"]
        d.update(updated=t, saved=saved.get(d["id"]), idea=idea)
        if (
            search.lower() not in (d["title"] + d["org"] + d["description"]).lower()
            or region
            and region not in d["regions"]
            or org not in d["org"]
        ):
            continue
        if any(
            v and d[k] != v
            for k, v in [
                ("customer", customer),
                ("industry", industry),
                ("strength", strength),
            ]
        ):
            continue
        if (
            tech.lower() not in (idea or {}).get("stack", "").lower()
            or max_weeks
            and not (idea and idea["weeks"] <= max_weeks)
        ):
            continue
        if min_budget or max_budget:
            try:
                amount = float(d["budget"])
            except (TypeError, ValueError):
                continue
            if amount < min_budget or max_budget and amount > max_budget:
                continue
        arr.append(d)
    if sort == "fit":
        arr.sort(
            key=lambda d: (
                d["source"] != "biz",
                bool(d["regions"] or d.get("org_regions")),
                {"DIRECT": 2, "INFERRED": 1}.get(d["strength"], 0),
                bool(d["regions"]),
                bool(d["idea"] and d["idea"]["weeks"] <= 2),
                d["industry"] != "기타",
                d["published"] or "",
            ),
            reverse=True,
        )
    else:
        arr.sort(key=lambda d: d["published"] or d["updated"], reverse=True)
    if sort == "saved":
        arr = [d for d in arr if d["saved"]]
    offset = max(0, page - 1) * 20
    return dict(
        items=arr[offset : offset + 20],
        total=len(arr),
        updated=max((d["updated"] for d in arr), default=None),
        industries={
            k: sum(d["industry"] == k for d in arr)
            for k in sorted({d["industry"] for d in arr})
        },
    )


@app.get("/documents/{id}")
def detail(id: str, user=Depends(owner)):
    d, h = document(id)
    with db() as q:
        row = q(
            "SELECT note,status FROM saved WHERE owner=:u AND doc_id=:id", u=user, id=id
        ).first()
        model = "demo" if MOCK else os.getenv("LLM_MODEL", "")
        b = q(
            "SELECT body FROM ideas WHERE cache_key=:k",
            k=hashlib.sha256((id + h + model + PROMPT_VERSION).encode()).hexdigest(),
        ).scalar()
    return {
        **d,
        "saved": list(row) if row else None,
        "idea": json.loads(b) if b else None,
    }


class Rfp(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    org: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=8, max_length=20000)
    url: HttpUrl
    site: Literal["부산", "울산", "경남", "미확인"] = "미확인"


@app.post("/documents")
def register(r: Rfp, user=Depends(owner)):
    raw = r.model_dump(mode="json")
    d = normalize("company", raw)
    if not fit(d):
        raise HTTPException(
            422,
            "원문에 AI 융합·소프트웨어·임베디드로 수행할 기능이나 개발 요구가 필요합니다.",
        )
    save_doc(d, raw)
    return d


class Save(BaseModel):
    note: str = Field(default="", max_length=4000)
    status: Literal["발견", "인터뷰 예정", "실험 중", "보류"] = "발견"


@app.put("/saved/{id}")
def save(id: str, r: Save, user=Depends(owner)):
    document(id)
    with db() as q:
        q(
            "INSERT INTO saved VALUES (:u,:id,:n,:s) ON CONFLICT(owner,doc_id) DO UPDATE SET note=excluded.note,status=excluded.status",
            u=user,
            id=id,
            n=r.note,
            s=r.status,
        )
    return True


@app.delete("/saved/{id}")
def remove(id: str, user=Depends(owner)):
    with db() as q:
        q("DELETE FROM saved WHERE owner=:u AND doc_id=:id", u=user, id=id)
    return True


def acquire():
    file = (ROOT / ".runtime" / ("mock.lock" if MOCK else "live.lock")).open("a")
    try:
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        file.close()
        raise HTTPException(409, "작업 진행 중")
    return file


class Task(BaseModel):
    kind: Literal["bid", "pre", "biz", "idea"]
    doc_id: str = ""
    days: int = Field(default=1, ge=1, le=28)


def run(id, r, lock):
    try:
        if r.kind == "idea":
            result = analyze(*document(r.doc_id))
            result = {"문서": r.doc_id, "토큰": result["usage"]}
        elif MOCK:
            fixtures()
            result = {"테스트 자료": "갱신"}
        else:
            result = collect(
                r.kind, date.today() - timedelta(days=r.days - 1), date.today()
            )
        status = "완료"
    except Exception as e:
        result = {
            "오류": type(e).__name__,
            "HTTP": e.response.status_code
            if isinstance(e, httpx.HTTPStatusError)
            else None,
        }
        status = "실패"
    finally:
        try:
            with db() as q:
                q(
                    "UPDATE jobs SET status=:s,finished=:t,detail=:d WHERE id=:id",
                    s=status,
                    t=now(),
                    d=json.dumps(
                        {**r.model_dump(), "result": result}, ensure_ascii=False
                    ),
                    id=id,
                )
        finally:
            lock.close()


@app.post("/jobs")
def job(r: Task, bg: BackgroundTasks, user=Depends(owner)):
    if r.kind == "idea":
        document(r.doc_id)
        if detail(r.doc_id, user)["idea"]:
            return {"cached": True}
    flag = "AI_ANALYSIS_ENABLED" if r.kind == "idea" else "COLLECTION_ENABLED"
    if not MOCK and os.getenv(flag) != "true":
        raise HTTPException(409, flag + " 설정이 꺼져 있습니다")
    lock = acquire()
    try:
        with db() as q:
            if (
                not MOCK
                and r.kind == "idea"
                and q(
                    "SELECT count(*) FROM jobs WHERE kind='idea' AND started>=:t",
                    t=now()[:10],
                ).scalar()
                >= 20
            ):
                raise HTTPException(429, "일일 분석 한도 20건")
            id = str(uuid4())
            q(
                "INSERT INTO jobs VALUES (:id,:k,:t,NULL,'진행 중',:d)",
                id=id,
                k=r.kind,
                t=now(),
                d=r.model_dump_json(),
            )
    except Exception:
        lock.close()
        raise
    bg.add_task(run, id, r, lock)
    return {"id": id}


@app.get("/jobs")
def jobs(user=Depends(owner)):
    with db() as q:
        return [
            {**r, "detail": json.loads(r["detail"])}
            for r in q("SELECT * FROM jobs ORDER BY started DESC LIMIT 100").mappings()
        ]
