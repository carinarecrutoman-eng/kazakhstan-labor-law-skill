#!/usr/bin/env python3
"""Search the Labor Code of Kazakhstan stored in references/labor-code/.

Usage:
    python search_code.py "увольнение больничный"      # top matching articles
    python search_code.py --article 87                 # full text of an article
    python search_code.py --article 127-3 --dir PATH   # another reference folder
    python search_code.py "менеджер по персоналу" --dir references/qualification-handbook

Standard library only. Matching is by word stems (first 6 letters), so
"увольнения", "уволить" and "увольнение" are treated as close.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEFAULT_DIR = Path(__file__).resolve().parent.parent / "references" / "labor-code"
ARTICLE_HEAD = re.compile(r"^### (Статья|Параграф) (\d+(?:-\d+)?)\. (.*)$", re.M)
WORD = re.compile(r"[a-zа-яёәғқңөұүһі0-9]+", re.I)
STOP = {"и", "в", "на", "по", "с", "о", "об", "для", "к", "от", "из", "или", "не", "что", "как", "ли", "при", "за", "до"}


# Everyday words -> words the Code uses.
SYNONYMS = {
    "уволит": ["растор", "прекра"], "увольн": ["растор", "прекра"], "уволен": ["растор", "прекра"],
    "больни": ["нетруд"], "декрет": ["беремен", "ребенк"], "зарпла": ["заработ", "оплата"],
    "оклад": ["заработ"], "сверху": ["сверху"], "перера": ["перерыв"], "выходн": ["выходн"],
    "сокращ": ["сокращ", "числен"], "штат": ["числен", "штатн"], "иностр": ["иностр"],
    "вахта": ["вахтов"], "вахтов": ["вахтов"], "дистан": ["дистан"], "удален": ["дистан"],
}


def stem(word: str) -> str:
    w = word.lower().replace("ё", "е")
    return w[:6] if len(w) > 6 else w


def load(folder: Path) -> list[dict]:
    if not folder.is_dir():
        sys.exit(f"Folder not found: {folder}")
    articles = []
    for f in sorted(p for p in folder.glob("*.md") if p.name != "index.md"):
        text = f.read_text(encoding="utf-8")
        chapter_title = text.splitlines()[0].lstrip("# ").strip() if text else f.stem
        heads = list(ARTICLE_HEAD.finditer(text))
        for i, m in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            articles.append({
                "kind": m.group(1),
                "number": m.group(2),
                "title": m.group(3).strip(),
                "body": text[m.end():end].strip(),
                "file": f.name,
                "chapter": chapter_title,
            })
    if not articles:
        sys.exit(f"No articles in {folder}. Run split_code.py first.")
    return articles


def term_groups(query: str) -> list[set[str]]:
    groups = []
    for w in WORD.findall(query):
        if w.lower() in STOP:
            continue
        t = stem(w)
        groups.append({t, *SYNONYMS.get(t, [])})
    return groups


def search(articles: list[dict], query: str, top: int) -> list[tuple[float, dict]]:
    terms = term_groups(query)
    if not terms:
        return []
    results = []
    for a in articles:
        title = {stem(w) for w in WORD.findall(a["title"])}
        body = [stem(w) for w in WORD.findall(a["body"])]
        body_set = set(body)
        score = 0.0
        matched = 0
        for group in terms:
            hit = False
            if group & title:
                score += 5
                hit = True
            in_body = group & body_set
            if in_body:
                score += 1 + min(sum(body.count(t) for t in in_body), 5) * 0.2
                hit = True
            matched += hit
        if matched:
            score *= matched / len(terms)  # favour articles that match all terms
            results.append((score, a))
    results.sort(key=lambda x: -x[0])
    return results[:top]


def snippet(body: str, query: str, width: int = 300) -> str:
    terms = [t for g in term_groups(query) for t in g]
    low = body.lower().replace("ё", "е")
    pos = min((low.find(t) for t in terms if low.find(t) >= 0), default=0)
    start = max(0, pos - 80)
    s = re.sub(r"\s+", " ", body[start:start + width]).strip()
    return ("…" if start else "") + s + ("…" if start + width < len(body) else "")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", nargs="?", help="words to search for")
    ap.add_argument("--article", help="print the full text of this article, e.g. 87 or 127-3")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    args = ap.parse_args()
    articles = load(args.dir)

    if args.article:
        for a in articles:
            if a["number"] == args.article:
                print(f"{a['kind']} {a['number']}. {a['title']}\n({a['chapter']}, {a['file']})\n\n{a['body']}")
                return
        sys.exit(f"Article {args.article} not found")
    if not args.query:
        ap.error("give a query or --article")

    found = search(articles, args.query, args.top)
    if not found:
        print("Ничего не найдено. Попробуйте другие слова или откройте index.md.")
        return
    for score, a in found:
        print(f"{a['kind']} {a['number']}. {a['title']}  [{a['file']}]")
        print(f"  {snippet(a['body'], args.query)}\n")


if __name__ == "__main__":
    main()
