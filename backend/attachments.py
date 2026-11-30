"""Read bounded excerpts from official attachments without following redirects."""

import io
import re
import zipfile
from urllib.parse import urlsplit
from xml.etree import ElementTree

import httpx
import pymupdf


def read_sections(data, name):
    if data.startswith(b"%PDF-"):
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            return [
                (f"p.{n + 1}", pdf[n].get_text()[:5000])
                for n in range(min(32, len(pdf)))
            ]
    if data.startswith(b"PK"):
        parts = []
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            sections = sorted(
                (
                    n
                    for n in z.namelist()
                    if re.fullmatch(r"Contents/section\d+\.xml", n)
                ),
                key=lambda n: int(re.search(r"\d+", n)[0]),
            )
            if sum(z.getinfo(n).file_size for n in sections) > 12_000_000:
                return []
            for n in sections[:32]:
                xml = z.read(n)
                if b"<!DOCTYPE" in xml.upper():
                    return []
                root = ElementTree.fromstring(xml)
                lines = [
                    "".join(p.itertext()) for p in root.iter() if p.tag.endswith("}t")
                ]
                parts.append((n, "\n".join(lines)[:160000]))
        return parts
    if name.lower().endswith((".txt", ".csv")):
        return [("text", data.decode("utf-8-sig")[:160000])]
    return []


def official_sections(url, name):
    host = urlsplit(url)
    if (
        host.scheme != "https"
        or host.hostname not in {"www.g2b.go.kr", "www.bizinfo.go.kr"}
        or host.port not in (443, None)
    ):
        return []
    with httpx.stream("GET", url, timeout=12, follow_redirects=False) as r:
        if r.status_code != 200:
            return []
        data = bytearray()
        for block in r.iter_bytes(65536):
            data.extend(block)
            if len(data) > 3_000_000:
                return []
    return read_sections(bytes(data), name)
