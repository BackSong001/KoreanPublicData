"""Evidence packets shared by local agents and the idea analyzer."""

import argparse
import hashlib
import json
import os
import re
from tempfile import NamedTemporaryFile

from .attachments import official_sections
from .fit import fit
from .store import MOCK, ROOT, db

PAGE = re.compile(r"^\[p\.(\d+)\] ")
REQUIREMENT = re.compile(
    r"요구사항|과업내용|하여야|해야 한다|SFR[-‐]\d+|기능 요구|구현|연동", re.I
)


def packet(doc, mock):
    field = "description" if doc["description"].strip() else "title"
    text = doc[field]
    passages = []
    page = None
    extracted = next(
        (a for a in doc["attachments"] if a.get("status") == "추출 완료"), None
    )
    for line in re.finditer(r"[^\r\n]+", text):
        start = line.start()
        marker = PAGE.match(line.group()) if extracted else None
        if marker:
            page = int(marker[1])
            start += marker.end()
        # Split long table rows too. Offsets always refer to the stored field.
        while start < line.end():
            end = min(start + 700, line.end())
            if end < line.end():
                space = text.rfind(" ", start + 350, end)
                if space != -1:
                    end = space
            raw = text[start:end]
            quote = raw.strip()
            if quote:
                offset = start + len(raw) - len(raw.lstrip())
                previous = passages[-1] if passages else None
                if (
                    previous
                    and previous["page"] == page
                    and not marker
                    and offset + len(quote) - previous["start"] <= 700
                    and not text[previous["end"] : offset].strip()
                ):
                    previous["end"] = offset + len(quote)
                    previous["text"] = text[previous["start"] : previous["end"]]
                    start = end
                    continue
                passages.append(
                    dict(
                        id=len(passages) + 1,
                        field=field,
                        start=offset,
                        end=offset + len(quote),
                        page=page,
                        text=quote,
                    )
                )
            start = end
    return {
        "schema_version": 1,
        "mock": mock,
        "notice": {
            k: doc[k]
            for k in (
                "id",
                "source",
                "title",
                "org",
                "url",
                "published",
                "deadline",
                "budget",
            )
        },
        "basis": "title_only" if field == "title" else "stored_excerpt",
        "attachments": doc["attachments"],
        "passages": passages,
    }


def model_input(record):
    # Prioritize requirement language even when it occurs late in a document.
    ranked = sorted(record["passages"], key=lambda p: not REQUIREMENT.search(p["text"]))
    remaining = 14000
    selected = []
    for p in ranked:
        if len(p["text"]) <= remaining and len(selected) < 160:
            selected.append(p)
            remaining -= len(p["text"])
    return {**record, "passages": sorted(selected, key=lambda p: p["id"])}


def with_attachment(record, doc, offline=False):
    candidates = sorted(
        doc["attachments"],
        key=lambda a: not re.search("과업|제안요청|규격설명", a["name"]),
    )
    for a in candidates:
        try:
            key = hashlib.sha256(a["url"].encode()).hexdigest()
            cache = ROOT / ".runtime" / "attachment-text" / (key + ".json")
            if cache.exists():
                sections = json.loads(cache.read_text(encoding="utf-8"))
            elif offline:
                continue
            else:
                sections = official_sections(a["url"], a["name"])
                if sections:
                    cache.parent.mkdir(exist_ok=True)
                    with NamedTemporaryFile(
                        mode="w", encoding="utf-8", dir=cache.parent, delete=False
                    ) as tmp:
                        json.dump(sections, tmp, ensure_ascii=False)
                    os.replace(tmp.name, cache)

        except Exception:
            continue
        added = []
        for section, text in sections:
            if not text.strip():
                continue
            part = packet(
                {**doc, "description": text, "attachments": []}, record["mock"]
            )
            for p in part["passages"]:
                p.update(
                    id=len(record["passages"]) + len(added) + 1,
                    field="attachment",
                    section=section,
                    url=a["url"],
                )
                if section.startswith("p."):
                    p["page"] = int(section[2:])
                added.append(p)
        if added:
            record["passages"].extend(added)
            record["basis"] = "attachment_excerpt"
            break
    return record


def export(attachments=False, offline=False):
    target = (
        ROOT / ".runtime" / ("notices.mock.jsonl" if MOCK else "notices.live.jsonl")
    )
    count = 0
    with NamedTemporaryFile(
        mode="w", dir=target.parent, encoding="utf-8", delete=False
    ) as out:
        try:
            with db() as query:
                rows = query("SELECT body FROM documents ORDER BY id").all()
            for (body,) in rows:
                doc = json.loads(body)
                if fit(doc):
                    record = packet(doc, MOCK)
                    if attachments and not MOCK:
                        with_attachment(record, doc, offline)
                    out.write(json.dumps(record, ensure_ascii=False) + "\n")
                    count += 1
            out.close()
            os.replace(out.name, target)
        finally:
            if os.path.exists(out.name):
                os.unlink(out.name)
    print(f"{target} ({count}건)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--attachments", action="store_true", help="공식 첨부 원문 발췌 포함"
    )
    parser.add_argument("--offline", action="store_true", help="로컬 첨부 발췌만 사용")
    args = parser.parse_args()
    export(args.attachments or args.offline, args.offline)
