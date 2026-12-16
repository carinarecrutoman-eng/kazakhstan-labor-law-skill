#!/usr/bin/env python3
"""Convert the Перечень типовых документов со сроками хранения (adilet G25JC000279),
fetched with tools/adilet_fetch.py, into a readable Markdown list.

Usage:
    python tools/convert_retention_list.py SOURCE.txt OUT.md --edition "..."
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

URL = "https://adilet.zan.kz/rus/docs/G25JC000279"
HEADING = re.compile(r"^\d+(?:\.\d+)*\.\s+\S")
NUMBER = re.compile(r"^\d+(?:-\d+)?$")


def cells(lines: list[str]) -> list[str]:
    out, cur = [], []
    for line in lines:
        if line.strip() == "|":
            if cur:
                out.append(" ".join(cur))
            cur = []
        else:
            cur.append(line.strip())
    if cur:
        out.append(" ".join(cur))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--edition", required=True)
    a = ap.parse_args()
    lines = a.source.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("1. Организация системы управления"))
    end = next((i for i, l in enumerate(lines) if l.strip() == "ОГЛАВЛЕНИЕ" and i > start), len(lines))
    tail = next((i for i, l in enumerate(lines) if "Примечания:" in l and start < i < end), end)
    notes = [l.strip() for l in lines[tail + 1:end] if l.strip() and l.strip() != "|"]
    out = [
        "# Перечень типовых документов со сроками хранения",
        "",
        "Перечень типовых документов, образующихся в деятельности государственных и негосударственных организаций, с указанием срока хранения. Приказ Министра культуры и информации РК от 17 июня 2025 года № 279-НҚ.",
        f"Редакция: {a.edition}.",
        f"Первоисточник: {URL}",
        "",
        "Формат строки: **№.** Вид документа — срок хранения — примечание. «ЭПК» — часть документов может иметь научно-историческое значение и проходит экспертизу. Номенклатура дел организации составляется на основе этого перечня.",
        "",
    ]
    rows = 0
    row: list[str] | None = None

    def flush():
        nonlocal row, rows
        if row:
            out.append("- **" + row[0] + ".** " + " — ".join(row[1:]))
            rows += 1
        row = None

    for c in cells(lines[start:tail]):
        if NUMBER.match(c):
            flush()
            row = [c]
        elif HEADING.match(c) and (row is None or len(row) >= 3):
            flush()
            level = "##" if re.match(r"^\d+\.\s", c) else "###"
            out += ["", f"{level} {c}", ""]
        elif row is not None:
            row.append(c)
        else:
            out.append(c)
    flush()
    if notes:
        out += ["", "## Примечания", ""] + notes
    a.out.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"rows={rows} -> {a.out}")


if __name__ == "__main__":
    main()
