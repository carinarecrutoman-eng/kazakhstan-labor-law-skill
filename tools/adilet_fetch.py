#!/usr/bin/env python3
"""Download the current Russian text of a legal act from adilet.zan.kz as plain text.

Usage:
    python tools/adilet_fetch.py NGR OUT.txt [--cacert BUNDLE]

NGR is the document code from the adilet URL, e.g. K1500000414 for
https://adilet.zan.kz/rus/docs/K1500000414

The output is one paragraph per line, with a header block (title, status,
adilet URL, download date). Feed it to skills/kz-labor-explainer/scripts/split_code.py
to split a code into chapter files.

Note: adilet.zan.kz serves an incomplete certificate chain. If verification
fails, pass --cacert with a bundle that also contains the intermediate
"GoGetSSL G2 TLS RSA4096 SHA256 2022 CA-1" (http://cacerts.digicert.com/GoGetSSLG2TLSRSA4096SHA2562022CA-1.crt).
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import ssl
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

API = "https://adilet.zan.kz/api/documents/by-ngr/{ngr}?language=rus"
BLOCK_TAGS = {"p", "br", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr", "article", "table"}


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in BLOCK_TAGS:
            self.parts.append("\n")
        elif tag in ("td", "th"):
            self.parts.append(" | ")

    def handle_endtag(self, tag):
        if tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)

    def text(self) -> str:
        raw = "".join(self.parts).replace(" ", " ")
        lines = [re.sub(r"[ \t]+", " ", l).strip() for l in raw.splitlines()]
        return "\n".join(l for l in lines if l)


def fetch(ngr: str, cacert: str | None) -> dict:
    ctx = ssl.create_default_context(cafile=cacert) if cacert else ssl.create_default_context()
    req = urllib.request.Request(API.format(ngr=ngr), headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, context=ctx, timeout=120) as r:
        return json.load(r)["document"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ngr")
    ap.add_argument("out", type=Path)
    ap.add_argument("--cacert")
    ap.add_argument("--json", type=Path, help="use a saved API response instead of downloading")
    args = ap.parse_args()
    if args.json:
        doc = json.loads(args.json.read_text(encoding="utf-8"))["document"]
    else:
        doc = fetch(args.ngr, args.cacert)
    if not doc.get("has_content"):
        sys.exit(f"{args.ngr}: no text content")
    p = TextExtractor()
    p.feed(doc["text_content"])
    body = html.unescape(p.text())
    header = [
        doc.get("title_ru", "").strip(),
        (doc.get("extended_metadata") or {}).get("voa", "").strip(),
        f"Статус: {'действующий' if doc.get('is_actual') else 'недействующий'} ({doc.get('status', '')})",
        f"Источник: https://adilet.zan.kz/rus/docs/{args.ngr}",
        f"Загружено: {dt.date.today():%d.%m.%Y}",
    ]
    args.out.write_text("\n".join(h for h in header if h) + "\n\n" + body + "\n", encoding="utf-8")
    print(f"{args.ngr}: {len(body)} chars -> {args.out}")


if __name__ == "__main__":
    main()
