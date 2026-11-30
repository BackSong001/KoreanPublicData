import json
import os
from datetime import date

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

os.environ["MOCK_MODE"] = "true"
from backend import app as api
from backend import pipeline, store
from backend.data import normalize, save_doc, windows


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        store, "engine", create_engine("sqlite:///" + str(tmp_path / "test.db"))
    )
    with TestClient(api.app, base_url="http://localhost") as c:
        yield c


def test_split():
    assert list(windows(date(2026, 1, 1), date(2026, 1, 9))) == [
        (date(2026, 1, 1), date(2026, 1, 7)),
        (date(2026, 1, 8), date(2026, 1, 9)),
    ]


def test_region_and_missing(client):
    r = {
        "bidNtceNo": "1",
        "bidNtceOrd": "01",
        "bidNtceNm": "부산항 물류 시스템 개발",
        "dminsttNm": "서울 기관",
        "jntcontrctDutyRgnNm1": "울산",
    }
    d = normalize("bid", r)
    assert d["regions"] == ["부산"] and d["budget"] is None and d["deadline"] is None
    assert save_doc(d, r) == 1 and save_doc(d, r) == 0
    items = client.get(
        "/documents", params={"region": "부산", "customer": "B2G", "org": "서울"}
    ).json()["items"]
    assert [x["id"] for x in items] == ["bid-1-01"]


def test_analysis_cache_and_save(client):
    id = "company-yard"
    client.post("/jobs", json={"kind": "idea", "doc_id": id})
    doc = client.get("/documents/" + id).json()
    assert doc["idea"]["quote"] in doc["description"]
    assert client.post("/jobs", json={"kind": "idea", "doc_id": id}).json()["cached"]
    client.put("/saved/" + id, json={"note": "비공개"})
    api.app.dependency_overrides[api.owner] = lambda: "other"
    try:
        assert client.get("/documents?sort=saved").json()["total"] == 0
    finally:
        api.app.dependency_overrides.clear()


def test_local_access(client):
    assert client.get("/jobs").status_code == 200
    assert client.get("/jobs", headers={"host": "outside.example"}).status_code == 403
    assert (
        client.post(
            "/jobs", headers={"origin": "https://outside.example"}, json={"kind": "bid"}
        ).status_code
        == 403
    )


def test_quota_retry(monkeypatch):
    attempts = []

    def get(*a, **kw):
        attempts.append(1)
        return httpx.Response(
            429 if len(attempts) < 3 else 200,
            json={"ok": True},
            request=httpx.Request("GET", "https://example.org"),
        )

    monkeypatch.setattr(httpx, "get", get)
    monkeypatch.setattr(pipeline.time, "sleep", lambda _: None)
    assert pipeline.fetch("https://example.org", {})["ok"] and len(attempts) == 3


def test_bad_quote_and_schema(client, monkeypatch):
    d, h = api.document("company-yard")
    idea = pipeline.analyze(d, h)
    monkeypatch.setattr(pipeline, "MOCK", False)
    monkeypatch.setenv("LLM_MODEL", "test")
    monkeypatch.setenv("LLM_API_KEY", "test")
    for change in [{"quote": "없는 문장"}, {"difficulty": 9}]:
        fake = {"choices": [{"message": {"content": json.dumps({**idea, **change})}}]}
        monkeypatch.setattr(
            httpx,
            "post",
            lambda *a, **kw: httpx.Response(
                200, json=fake, request=httpx.Request("POST", "https://example.org")
            ),
        )
        with pytest.raises(ValueError):
            pipeline.analyze(d, h)


def test_previous_owner_saved_list(client, monkeypatch):
    monkeypatch.setattr(api, "MOCK", False)
    with store.db() as q:
        q("INSERT INTO owner_account VALUES(1,'original')")
        q("INSERT INTO saved VALUES('original','company-yard','기존 메모','발견')")
    assert client.get("/documents/company-yard").json()["saved"] == [
        "기존 메모",
        "발견",
    ]


@pytest.mark.parametrize(
    "title,expected",
    [
        ("부산 AI 연구용 워크스테이션 구매", None),
        ("AI 기반 공간정보 플랫폼 고도화 감리", None),
        ("지역 중소기업 사업화 지원금", None),
        ("하역 영상에서 대기시간을 집계", "AI 융합 후보"),
        ("모터 제어기 펌웨어 개발", "임베디드"),
        ("업무 플랫폼 고도화", "소프트웨어"),
        ("울산 제조 인공지능 불량 탐지 실증", "AI 융합"),
    ],
)
def test_technical_fit(title, expected):
    from backend.fit import fit

    result = fit(dict(title=title, description="", source="bid"))
    assert (result and result["track"]) == expected


def test_irrelevant_archived_doc_hidden_everywhere(client):
    raw = {
        "id": "chair",
        "title": "AI 연구실 의자 구매",
        "org": "부산 연구소",
        "description": "사무용 가구 납품",
    }
    d = normalize("company", raw)
    save_doc(d, raw)
    assert not client.get("/documents?search=의자").json()["items"]
    assert client.get("/documents/" + d["id"]).status_code == 404
    assert (
        client.post("/jobs", json={"kind": "idea", "doc_id": d["id"]}).status_code
        == 404
    )
    assert (
        client.post(
            "/documents", json={**raw, "url": "https://example.org/chair"}
        ).status_code
        == 422
    )


def test_agent_packet_preserves_offsets_and_late_requirements(client):
    from backend.ai_input import model_input, packet

    doc, _ = api.document("company-yard")
    doc["description"] = ("앞부분 " * 250 + "\n") * 35 + "센서 데이터를 연동해야 한다."
    record = packet(doc, True)
    assert record["mock"] and "saved" not in record
    for p in record["passages"]:
        assert p["text"] == doc[p["field"]][p["start"] : p["end"]]
    subset = model_input(record)["passages"]
    assert subset[-1]["text"].endswith("센서 데이터를 연동해야 한다.")
    assert sum(len(p["text"]) for p in subset) <= 14000
    assert packet({**doc, "description": ""}, True)["basis"] == "title_only"


def test_hwpx_agent_evidence(client, monkeypatch):
    import io
    import zipfile

    from backend import ai_input
    from backend.attachments import read_sections

    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w") as archive:
        archive.writestr(
            "Contents/section1.xml", '<p xmlns="urn:test"><t>센서 연결</t></p>'
        )
    sections = read_sections(raw.getvalue(), "규격 문서")
    assert sections == [("Contents/section1.xml", "센서 연결")]
    monkeypatch.setattr(ai_input, "official_sections", lambda *_: sections)
    doc, _ = api.document("company-yard")
    doc.update(
        description="",
        attachments=[{"name": "규격 문서", "url": "https://www.g2b.go.kr/example"}],
    )
    record = ai_input.with_attachment(ai_input.packet(doc, False), doc)
    assert record["basis"] == "attachment_excerpt"
    p = record["passages"][-1]
    assert (p["id"], p["section"], p["text"], p["url"]) == (
        2,
        sections[0][0],
        sections[0][1],
        doc["attachments"][0]["url"],
    )
