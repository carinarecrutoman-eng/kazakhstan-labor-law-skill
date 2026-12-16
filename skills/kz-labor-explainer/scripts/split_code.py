#!/usr/bin/env python3
"""Split the Labor Code of the Republic of Kazakhstan into Markdown files, one per chapter.

Usage:
    python split_code.py SOURCE OUT_DIR --edition "по состоянию на 01.01.2027" [--url URL]

SOURCE is a .pdf, .txt or .docx export of the official text from https://adilet.zan.kz/.
(PDF needs pdftotext from poppler-utils. Convert .rtf/.doc to .docx first.)

Output:
    OUT_DIR/index.md            table of contents, edition date, source
    OUT_DIR/chapter-NN.md       chapter text, articles as "### Статья N. Title"

Standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

SECTION_RE = re.compile(r"^\s*(РАЗДЕЛ|Раздел)\s+(\d+)\.?\s*(.*)$")
CHAPTER_RE = re.compile(r"^\s*(ГЛАВА|Глава)\s+(\d+(?:-\d+)?)\.?\s*(.*)$")
ARTICLE_RE = re.compile(r"^\s*Статья\s+(\d+(?:-\d+)?)\.\s*(.*)$")


def read_docx(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    lines = []
    for p in root.iter(f"{W_NS}p"):
        text = "".join(t.text or "" for t in p.iter(f"{W_NS}t"))
        lines.append(text)
    return lines


PAGE_FOOTER_RE = re.compile(r"^\s*\d+\s*/\s*\d+\s*$")
PARA_START_RE = re.compile(
    r"^(\d+(?:-\d+)?[.)]\s|Статья\s+\d|Глава\s+\d|ГЛАВА\s+\d|РАЗДЕЛ\s+\d|Раздел\s+\d|"
    r"Сноска|Примечание|ОБЩАЯ ЧАСТЬ|ОСОБЕННАЯ ЧАСТЬ|\"\d|«\d)"
)


def unwrap_pdf_lines(lines: list[str]) -> list[str]:
    """Rejoin lines that a PDF wrapped, drop page footers like '12 / 175'."""
    out: list[str] = []
    kind = None  # type of the current logical line: heading-chapter, heading-article, text
    for raw in lines:
        line = clean(raw)
        if not line or PAGE_FOOTER_RE.match(line):
            continue
        new_para = True
        if out:
            prev = out[-1]
            if PARA_START_RE.match(line):
                new_para = True
            elif kind == "article":
                new_para = not line[:1].islower()
            elif kind in ("chapter", "section"):
                new_para = not (line.isupper() or line[:1].islower())
            else:
                new_para = prev[-1:] in ".;:!?»\"" and not line[:1].islower()
        if new_para:
            out.append(line)
            if ARTICLE_RE.match(line):
                kind = "article"
            elif CHAPTER_RE.match(line):
                kind = "chapter"
            elif SECTION_RE.match(line):
                kind = "section"
            else:
                kind = "text"
        else:
            out[-1] = f"{out[-1]} {line}"
    return out


def read_pdf(path: Path) -> list[str]:
    import shutil
    import subprocess

    if not shutil.which("pdftotext"):
        sys.exit("pdftotext (poppler-utils) is required to read PDF")
    text = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout
    return unwrap_pdf_lines(text.replace("\f", "\n").splitlines())


def read_source(path: Path) -> list[str]:
    if path.suffix.lower() == ".docx":
        return read_docx(path)
    if path.suffix.lower() == ".pdf":
        return read_pdf(path)
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1251"):
        try:
            return raw.decode(enc).splitlines()
        except UnicodeDecodeError:
            continue
    sys.exit(f"Cannot decode {path}; save it as UTF-8 text or .docx")


@dataclass
class Article:
    number: str
    title: str
    body: list[str] = field(default_factory=list)


@dataclass
class Chapter:
    number: str
    title: str
    section: str
    intro: list[str] = field(default_factory=list)
    articles: list[Article] = field(default_factory=list)


def clean(line: str) -> str:
    return re.sub(r"[ \t ]+", " ", line).strip()


def parse(lines: list[str]) -> list[Chapter]:
    chapters: list[Chapter] = []
    section = ""
    chapter: Chapter | None = None
    article: Article | None = None
    pending_title = None  # chapter heading may continue on the next line
    cont: Chapter | None = None  # chapter whose capitalised title may wrap

    for raw in lines:
        line = clean(raw)
        if not line or line in ("ОБЩАЯ ЧАСТЬ", "ОСОБЕННАЯ ЧАСТЬ"):
            continue
        m = SECTION_RE.match(line)
        if m:
            section = f"Раздел {m.group(2)}. {title_case(m.group(3).strip())}".strip()
            article = None
            continue
        m = CHAPTER_RE.match(line)
        if m:
            chapter = Chapter(m.group(2), m.group(3).strip(), section)
            chapters.append(chapter)
            article = None
            pending_title = chapter if not chapter.title else None
            cont = chapter if chapter.title.isupper() else None
            continue
        m = ARTICLE_RE.match(line)
        if m and chapter is None:  # acts without chapters: one file for all articles
            chapter = Chapter("1", "Текст закона", section)
            chapters.append(chapter)
        if m and chapter is not None:
            article = Article(m.group(1), m.group(2).strip())
            chapter.articles.append(article)
            pending_title = None
            continue
        if pending_title is not None:
            pending_title.title = line
            pending_title = None
            continue
        if cont is not None and line.isupper():
            cont.title = f"{cont.title} {line}"  # heading wrapped onto the next line
            continue
        cont = None
        if article is not None:
            article.body.append(line)
        elif chapter is not None:
            chapter.intro.append(line)
    return chapters


def chapter_slug(number: str) -> str:
    main, _, sub = number.partition("-")
    return f"chapter-{int(main):02d}" + (f"-{sub}" if sub else "")


PROPER_NAMES = ("Республики Казахстан", "Республика Казахстан", "Республике Казахстан", "Казахстан")


def title_case(s: str) -> str:
    # Adilet prints chapter titles in capitals; make them readable (sentence case).
    if not s.isupper():
        return s
    parts = re.split(r"(\.\s+)", s.lower())
    s = "".join(p[:1].upper() + p[1:] if i % 2 == 0 else p for i, p in enumerate(parts))
    for name in PROPER_NAMES:
        s = re.sub(name, name, s, flags=re.I)
    return s


def write(chapters: list[Chapter], out: Path, edition: str, url: str,
          title: str = "Трудовой кодекс Республики Казахстан",
          act: str = "Кодекс РК от 23 ноября 2015 года № 414-V.") -> None:
    out.mkdir(parents=True, exist_ok=True)
    toc = [
        f"# {title}",
        "",
        act,
        f"Редакция: {edition}.",
        f"Первоисточник: {url}",
        "",
        "Официальный текст нормативного правового акта. Перед применением проверьте, нет ли более новой редакции.",
        "",
    ]
    total = 0
    last_section = None
    for ch in chapters:
        slug = chapter_slug(ch.number)
        if ch.section and ch.section != last_section:
            toc += [f"## {title_case(ch.section)}", ""]
            last_section = ch.section
        toc.append(f"- [Глава {ch.number}. {title_case(ch.title)}]({slug}.md)")
        for a in ch.articles:
            toc.append(f"  - Статья {a.number}. {a.title}")
        body = [f"# Глава {ch.number}. {title_case(ch.title)}", ""]
        if ch.section:
            body += [f"_{title_case(ch.section)}_", ""]
        body += [f"_{title}, редакция: {edition}. Источник: {url}_", ""]
        body += ch.intro + ([""] if ch.intro else [])
        for a in ch.articles:
            body += [f"### Статья {a.number}. {a.title}", ""]
            body += [p + "\n" for p in a.body]
        (out / f"{slug}.md").write_text("\n".join(body).rstrip() + "\n", encoding="utf-8")
        total += len(ch.articles)
    toc += ["", f"Глав: {len(chapters)}. Статей: {total}."]
    (out / "index.md").write_text("\n".join(toc) + "\n", encoding="utf-8")
    print(f"chapters={len(chapters)} articles={total} -> {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--edition", required=True, help='e.g. "по состоянию на 01.01.2027"')
    ap.add_argument("--url", default="https://adilet.zan.kz/rus/docs/K1500000414")
    ap.add_argument("--title", default="Трудовой кодекс Республики Казахстан")
    ap.add_argument("--act", default="Кодекс РК от 23 ноября 2015 года № 414-V.")
    args = ap.parse_args()
    chapters = parse(read_source(args.source))
    if not chapters:
        sys.exit("No chapters found: check that the file is the text of a code")
    write(chapters, args.out_dir, args.edition, args.url, args.title, args.act)


if __name__ == "__main__":
    main()
