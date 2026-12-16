#!/usr/bin/env python3
"""Split the Qualification Handbook (Квалификационный справочник, adilet V2000022003)
into Markdown files, one per section, with positions as "### Параграф N. Name".

Usage:
    python tools/split_qualification_handbook.py SOURCE.txt OUT_DIR --edition "..."

SOURCE.txt is the output of tools/adilet_fetch.py. Annex tables (alphabetical index
etc.) after "Глава 4" are dropped.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

URL = "https://adilet.zan.kz/rus/docs/V2000022003"
CHAPTER = re.compile(r"^Глава (\d+)\. (.*)$")
SECTION = re.compile(r"^Раздел (\d+)\. (.*)$")
POSITION = re.compile(r"^Параграф (\d+)\. (.*)$")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--edition", required=True)
    a = ap.parse_args()
    lines = a.source.read_text(encoding="utf-8").splitlines()
    a.out.mkdir(parents=True, exist_ok=True)

    files: dict[str, dict] = {}
    chapter = section = None
    cur = None
    intro: list[str] = []
    started = False
    for line in lines:
        line = line.strip()
        if not line or line == "|":
            continue
        m = CHAPTER.match(line)
        if m:
            if m.group(1) == "1":
                started = True
            if m.group(1) == "4":
                break  # alphabetical index and annexes
            chapter = (m.group(1), m.group(2))
            section = None
            continue
        if not started:
            continue
        m = SECTION.match(line)
        if m and chapter:
            section = (m.group(1), m.group(2))
            key = f"ks-{chapter[0]}-{section[0]}"
            cur = files.setdefault(key, {"chapter": chapter, "section": section, "body": []})
            continue
        m = POSITION.match(line)
        if m and cur is not None:
            cur["body"] += ["", f"### Параграф {m.group(1)}. {m.group(2)}", ""]
            continue
        if cur is None:
            intro.append(line)
        else:
            cur["body"].append(line)

    head = f"_Квалификационный справочник должностей руководителей, специалистов и иных служащих (приказ МТСЗН РК от 30.12.2020 № 553), редакция: {a.edition}. Источник: {URL}_"
    toc = [
        "# Квалификационный справочник должностей руководителей, специалистов и иных служащих",
        "",
        "Приказ Министра труда и социальной защиты населения РК от 30 декабря 2020 года № 553.",
        f"Редакция: {a.edition}.",
        f"Первоисточник: {URL}",
        "",
        "Для каждой должности: должностные обязанности, что должен знать, требования к квалификации. Основа для должностной инструкции.",
        "Нумерация параграфов начинается заново в каждом разделе — ищите должность по названию.",
        "",
        "Введение (глава 1): см. [ks-intro.md](ks-intro.md)",
        "",
    ]
    (a.out / "ks-intro.md").write_text("# Глава 1. Введение\n\n" + head + "\n\n" + "\n\n".join(intro) + "\n", encoding="utf-8")
    total = 0
    for key, f in files.items():
        ch, sec = f["chapter"], f["section"]
        title = f"Глава {ch[0]}, раздел {sec[0]}. {sec[1]}"
        body = [f"# {title}", "", f"_{ch[1]}_", "", head] + f["body"]
        (a.out / f"{key}.md").write_text("\n".join(body) + "\n", encoding="utf-8")
        positions = [l[4:] for l in f["body"] if l.startswith("### Параграф")]
        total += len(positions)
        toc += [f"## [{title}]({key}.md)", "", f"_{ch[1]}_", ""] + [f"- {p}" for p in positions] + [""]
    toc.append(f"Должностей: {total}.")
    (a.out / "index.md").write_text("\n".join(toc) + "\n", encoding="utf-8")
    print(f"files={len(files)} positions={total} -> {a.out}")


if __name__ == "__main__":
    main()
