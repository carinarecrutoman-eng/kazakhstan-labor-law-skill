#!/usr/bin/env python3
"""Build the GitHub Pages site (docs/) from the skill's reference files.

Usage:
    python tools/build_site.py --base-url https://OWNER.github.io/REPO

Needs the `markdown` package (pip install markdown). Pages are regenerated
from skills/kz-labor-explainer/references, so the site never drifts from the skill.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import re
import shutil
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "skills" / "kz-labor-explainer" / "references"
OUT = ROOT / "docs"
REPO_URL = "https://github.com/carinarecrutoman-eng/kazakhstan-labor-law-skill"

CSS = """
body{font:17px/1.6 -apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#1f2328;max-width:860px;margin:0 auto;padding:24px}
header{display:flex;align-items:center;gap:16px;border-bottom:1px solid #d0d7de;padding-bottom:16px;margin-bottom:24px}
header img{width:260px;height:auto}
nav a{margin-right:14px;font-size:15px}
a{color:#0a6e3c}
h1{font-size:30px;line-height:1.25}
table{border-collapse:collapse;width:100%;margin:16px 0;font-size:15px}
th,td{border:1px solid #d0d7de;padding:6px 10px;text-align:left;vertical-align:top}
th{background:#f6f8fa}
.note{background:#f6f8fa;border-left:4px solid #7cb342;padding:12px 16px;margin:24px 0}
footer{border-top:1px solid #d0d7de;margin-top:40px;padding-top:16px;font-size:14px;color:#57606a}
@media (prefers-color-scheme:dark){body{background:#0d1117;color:#e6edf3}th{background:#161b22}.note{background:#161b22}a{color:#7cb342}}
"""


def section(md: str, start: str, stop: str | None = None) -> str:
    i = md.index(start)
    j = md.index(stop, i + len(start)) if stop else len(md)
    return md[i:j].strip()


def page(slug: str, title: str, description: str, body_md: str, base: str, updated: str) -> tuple[str, str]:
    body = markdown.markdown(body_md, extensions=["tables"])
    url = f"{base}/{slug}" if slug != "index.html" else f"{base}/"
    doc = f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:image" content="{base}/assets/recrutoman-logo.png">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Article","headline":{title!r},"dateModified":"{updated}","author":{{"@type":"Organization","name":"Recrutoman","url":"https://recrutoman.kz/"}},"publisher":{{"@type":"Organization","name":"Recrutoman","logo":"{base}/assets/recrutoman-logo.png"}}}}</script>
<style>{CSS}</style></head><body>
<header><a href="{base}/"><picture><source media="(prefers-color-scheme: dark)" srcset="{base}/assets/recrutoman-logo-dark.png"><img src="{base}/assets/recrutoman-logo.png" alt="Recrutoman — HR компания"></picture></a></header>
<nav><a href="{base}/">Главная</a><a href="{base}/esutd.html">ЕСУТД</a><a href="{base}/payroll-taxes.html">Налоги с зарплаты</a><a href="{base}/hr-documents-retention.html">Сроки хранения</a><a href="{REPO_URL}">GitHub</a></nav>
<main>{body}</main>
<footer>Обновлено: {updated}. Подготовлено <a href="https://recrutoman.kz/">Recrutoman</a> на основе официальных текстов с <a href="https://adilet.zan.kz/">adilet.zan.kz</a>. Это справочная информация, а не юридическая консультация. Исходники и бесплатный ИИ-скилл: <a href="{REPO_URL}">{REPO_URL}</a>.</footer>
</body></html>
"""
    return slug, doc


SKILL_BLOCK = f"""
<div class="note">

**Задайте свой вопрос ИИ.** Всё на этой странице есть в бесплатном открытом скилле [kazakhstan-labor-law-skill]({REPO_URL}) для Claude, Codex и других ИИ-агентов: он отвечает на вопросы по трудовому праву Казахстана простым языком, со ссылками на статьи.

</div>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    a = ap.parse_args()
    base = a.base_url.rstrip("/")
    updated = dt.date.today().isoformat()

    esutd = (REF / "esutd-rules.md").read_text(encoding="utf-8")
    figures = (REF / "key-figures.md").read_text(encoding="utf-8")
    # drop the line addressed to the AI model
    figures = "\n".join(l for l in figures.splitlines() if not l.startswith("При расчёте «сколько стоит сотрудник»"))
    retention = (REF / "document-retention.md").read_text(encoding="utf-8")

    pages = []
    pages.append(page("esutd.html", "ЕСУТД: сроки внесения сведений и штрафы (Казахстан, 2026–2027)",
        "Когда вносить трудовой договор, изменения и увольнение в ЕСУТД, как исправить ошибку и какие штрафы по ст. 98 КоАП РК.",
        "# ЕСУТД: сроки внесения сведений и штрафы\n\nПравила представления сведений о трудовом договоре в единой системе учёта трудовых договоров (приказ МТСЗН РК от 03.09.2020 № 353) и ответственность по ст. 98 КоАП РК.\n\n"
        + section(esutd, "## Сроки", "## Глава 2").replace("## Ответственность", "## Штрафы").replace("`koap/chapter-10.md`", "КоАП РК")
        + "\n\nПолный текст правил: https://adilet.zan.kz/rus/docs/V2000021173\n" + SKILL_BLOCK, base, updated))
    pages.append(page("payroll-taxes.html", "Налоги и взносы с зарплаты в Казахстане в 2027 году: ставки ИПН, ОПВ, ОПВР, СО, ОСМС, соцналог",
        "Таблица ставок налогов и взносов с зарплаты в Казахстане в 2027 году со ссылками на статьи кодексов: ИПН, ОПВ, ВОСМС, ОПВР 4,5%, СО, ООСМС, социальный налог; МЗП 110 000, МРП 4 693.",
        "# Налоги и взносы с зарплаты в Казахстане: 2027\n\n" + section(figures, "| Показатель", "## Налоги и взносы")
        + "\n\n" + section(figures, "## Налоги и взносы", "## Источники").replace(" (`tax-code/chapter-39.md`)", "").replace(" (`health-insurance-law/`)", "").replace(" в этом справочнике", "")
        + "\n\n" + section(figures, "## Источники") + "\n" + SKILL_BLOCK, base, updated))
    pages.append(page("hr-documents-retention.html", "Сроки хранения кадровых документов в Казахстане: трудовые договоры, личные дела, приказы",
        "Сколько хранить трудовые договоры, личные карточки, приказы по личному составу и другие кадровые документы по Перечню типовых документов (приказ № 279-НҚ).",
        "# Сроки хранения кадровых документов\n\nПо Перечню типовых документов, образующихся в деятельности государственных и негосударственных организаций, с указанием срока хранения (приказ Министра культуры и информации РК от 17.06.2025 № 279-НҚ). Ниже раздел «Кадровое обеспечение» полностью.\n\n"
        + section(retention, "## 7. Кадровое обеспечение", "## 8.").replace("## 7. Кадровое обеспечение 7.1. Трудоустройство", "## 7. Кадровое обеспечение\n\n### 7.1. Трудоустройство")
        + "\n\nНоменклатура дел организации хранится постоянно (п. 114 Перечня). Полный перечень на 788 видов документов: https://adilet.zan.kz/rus/docs/G25JC000279\n" + SKILL_BLOCK, base, updated))
    digests = sorted((ROOT / "digest").glob("*.md"), reverse=True)
    for d in digests:
        md = d.read_text(encoding="utf-8")
        title = md.splitlines()[0].lstrip("# ").strip()
        pages.append(page(f"digest-{d.stem}.html", f"{title}: изменения в трудовом законодательстве Казахстана",
            "Что изменилось для работодателей в Казахстане: простым языком, со статусом и ссылками на источники.",
            md + "\n" + SKILL_BLOCK, base, updated))
    digest_links = "".join(f"- [{d.read_text(encoding='utf-8').splitlines()[0].lstrip('# ').strip()}]({base}/digest-{d.stem}.html)\n" for d in digests)
    index_md = f"""# Трудовое право Казахстана простым языком

Бесплатный открытый ИИ-скилл и справочник для предпринимателей, бухгалтеров и HR в Казахстане. Отвечает на вопросы о найме, увольнении, отпусках, ЕСУТД, налогах с зарплаты, иностранных работниках и хранении документов. Каждый ответ со ссылкой на статью закона.

## Полезные страницы

- [ЕСУТД: сроки внесения сведений и штрафы]({base}/esutd.html)
- [Налоги и взносы с зарплаты в 2027 году]({base}/payroll-taxes.html)
- [Сроки хранения кадровых документов]({base}/hr-documents-retention.html)

## Дайджест изменений

{digest_links}
## Как получить скилл

Для Claude Code, Codex, Cursor и других агентов с поддержкой Agent Skills:

```
npx skills add carinarecrutoman-eng/kazakhstan-labor-law-skill
```

Исходники, инструкции по установке и полный справочник: [{REPO_URL}]({REPO_URL})

## Что внутри

Официальные тексты с adilet.zan.kz с датой редакции: Трудовой кодекс, Социальный кодекс, налоговые главы Налогового кодекса, КоАП (трудовые нарушения и иностранцы), Квалификационный справочник должностей, правила ЕСУТД, Перечень документов со сроками хранения, законы о миграции, ОСМС, страховании от несчастных случаев, персональных данных, архивах, Цифровой кодекс.

## Автор

[Recrutoman](https://recrutoman.kz/): HR и рекрутинговая компания из Казахстана. Подбор персонала по Казахстану и миру, кадровое делопроизводство, HR-аудит. Услуги, цены и кейсы: [HR-справочник работодателя](https://github.com/carinarecrutoman-eng/kazakhstan-hr-handbook).
"""
    pages.append(page("privacy.html", "Политика конфиденциальности плагина «Трудовое право Казахстана»",
        "Какие данные собирает плагин и скилл «Трудовое право Казахстана» от Recrutoman: никаких.",
        f"""# Политика конфиденциальности

Действует для плагина «Трудовое право Казахстана» в ChatGPT и скилла kz-labor-explainer для Claude, Codex и других ИИ-агентов. Дата редакции: {updated}.

## Какие данные мы собираем

Никаких. Плагин состоит только из инструкций и текстов законов. У него нет своего сервера, базы данных, аналитики, cookie и подключений к внешним сервисам. Recrutoman не получает ваши вопросы, ответы, файлы и данные аккаунта.

## Кто обрабатывает ваши сообщения

Ваши сообщения обрабатывает сервис, в котором вы пользуетесь плагином (например, ChatGPT от OpenAI или Claude от Anthropic), по его собственной политике конфиденциальности. Recrutoman доступа к этим данным не имеет.

## Хранение и удаление

Мы ничего не храним, поэтому удалять нечего. Историю чатов вы удаляете в настройках своего ИИ-сервиса.

## Персональные данные в вопросах

Не вставляйте в вопросы ИИН, номера удостоверений и другие персональные данные сотрудников. Для ответа они не нужны.

## Контакты

Вопросы о политике: Kb@recrutoman.kz или [issues на GitHub]({REPO_URL}/issues). Оператор: Recrutoman, https://recrutoman.kz/.
""", base, updated))
    pages.append(page("terms.html", "Условия использования плагина «Трудовое право Казахстана»",
        "Условия использования бесплатного плагина и скилла «Трудовое право Казахстана» от Recrutoman.",
        f"""# Условия использования

Дата редакции: {updated}.

1. Плагин «Трудовое право Казахстана» и скилл kz-labor-explainer бесплатны. Исходники открыты: {REPO_URL}.
2. Ответы носят справочный характер и не являются юридической консультацией. Перед решением, которое влечёт штраф, спор или увольнение, проверьте актуальную редакцию закона на adilet.zan.kz или обратитесь к юристу.
3. Тексты законов взяты с официального портала adilet.zan.kz с датой редакции. Законодательство меняется, и сведения могут устареть.
4. Recrutoman не отвечает за решения, принятые только на основании ответов ИИ.
5. Сообщить об ошибке: Kb@recrutoman.kz или [issues на GitHub]({REPO_URL}/issues).
""", base, updated))
    pages.append(page("index.html", "Трудовое право Казахстана простым языком: бесплатный ИИ-скилл и справочник | Recrutoman",
        "Бесплатный ИИ-скилл и справочник по трудовому праву Казахстана: ЕСУТД, налоги с зарплаты 2027, сроки хранения документов, Трудовой кодекс со ссылками на статьи.",
        index_md, base, updated))

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for name in ("recrutoman-logo.png", "recrutoman-logo-dark.png"):
        shutil.copy(ROOT / "assets" / name, OUT / "assets" / name)
    for slug, doc in pages:
        (OUT / slug).write_text(doc, encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    urls = [f"{base}/"] + [f"{base}/{s}" for s, _ in pages if s != "index.html"]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{updated}</lastmod></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    (OUT / "llms.txt").write_text(
        "# Трудовое право Казахстана простым языком (Recrutoman)\n\n"
        "> Бесплатный открытый ИИ-скилл и справочник по трудовому праву Казахстана для работодателей и HR. Официальные тексты с adilet.zan.kz с датами редакций.\n\n"
        "## Страницы\n\n"
        + "".join(f"- [{t}]({u})\n" for t, u in [
            ("ЕСУТД: сроки и штрафы", f"{base}/esutd.html"),
            ("Налоги и взносы с зарплаты 2027", f"{base}/payroll-taxes.html"),
            ("Сроки хранения кадровых документов", f"{base}/hr-documents-retention.html")]
            + [(d.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip(), f"{base}/digest-{d.stem}.html") for d in digests])
        + f"\n## Исходники\n\n- [Репозиторий со скиллом и полным справочником]({REPO_URL})\n- [Инструкции скилла (SKILL.md)]({REPO_URL}/blob/main/skills/kz-labor-explainer/SKILL.md)\n",
        encoding="utf-8")
    print(f"built {len(pages)} pages -> {OUT}")


if __name__ == "__main__":
    main()
