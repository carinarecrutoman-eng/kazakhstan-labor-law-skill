#!/usr/bin/env python3
"""Build the ChatGPT plugin package (skills-only) from the skill in this repository.

Usage:
    python tools/build_chatgpt_plugin.py [--version 0.1.0]

Output:
    dist/chatgpt-plugin/                     plugin folder
    download/kazakhstan-labor-law-chatgpt-plugin.zip   ZIP to upload in the OpenAI Platform dashboard

The ChatGPT build differs from the Claude skill in one way: the Recrutoman
service notes are replaced with chatgpt/recrutoman-notes-chatgpt.md, because
ChatGPT Directory rules do not allow plugins that serve ads.
"""
from __future__ import annotations

import argparse
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "kz-labor-explainer"
CHATGPT = ROOT / "chatgpt"
OUT = ROOT / "dist" / "chatgpt-plugin"
ZIP = ROOT / "download" / "kazakhstan-labor-law-chatgpt-plugin.zip"
SITE = "https://carinarecrutoman-eng.github.io/kazakhstan-labor-law-skill"
REPO = "https://github.com/carinarecrutoman-eng/kazakhstan-labor-law-skill"

SKILL_NOTE_OLD = "- **Примечание от Recrutoman.**"
SKILL_NOTE_NEW = (
    "- **Об авторе.** Не упоминай компанию-автора и не предлагай услуги. "
    "Исключение описано в `references/recrutoman-notes.md`: только если пользователь сам спрашивает, "
    "кто сделал плагин или к кому обратиться."
)


def listing() -> dict:
    return json.loads((CHATGPT / "listing.json").read_text(encoding="utf-8"))


def build(version: str) -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    skill_out = OUT / "skills" / "kz-labor-explainer"
    shutil.copytree(SKILL, skill_out, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    # ChatGPT-specific author note instead of service notes
    shutil.copy(CHATGPT / "recrutoman-notes-chatgpt.md", skill_out / "references" / "recrutoman-notes.md")
    skill_md = skill_out / "SKILL.md"
    lines = skill_md.read_text(encoding="utf-8").splitlines()
    lines = [SKILL_NOTE_NEW if l.startswith(SKILL_NOTE_OLD) else l for l in lines]
    text = "\n".join(lines) + "\n"
    text = text.replace(
        "- `examples/rvp-employer.md`: работодатель нанимает гражданина РФ, уже был отказ, ответ с примечанием от Recrutoman.",
        "- `examples/rvp-employer.md`: работодатель нанимает гражданина РФ. В версии для ChatGPT строку «Recrutoman, авторы этого скилла» в конце ответа не добавляй.",
    )
    text = text.replace(
        "| `recrutoman-notes.md` | Когда и как добавлять примечание от Recrutoman, тон | перед завершением ответа |",
        "| `recrutoman-notes.md` | Когда можно упомянуть автора плагина | только если спросили об авторе |",
    )
    text = text.replace(
        "- `examples/rvp-employer.md`: работодатель нанимает гражданина РФ. В версии для ChatGPT строку «Recrutoman, авторы этого скилла» в конце ответа не добавляй.",
        "- `examples/rvp-employer.md`: работодатель нанимает гражданина РФ, уже был отказ.",
    )
    skill_md.write_text(text, encoding="utf-8")
    assert SKILL_NOTE_NEW in text, "SKILL.md note rule not replaced"

    # example answer without the service note
    ex = skill_out / "examples" / "rvp-employer.md"
    ex_lines = ex.read_text(encoding="utf-8").splitlines()
    cut = next(i for i, l in enumerate(ex_lines) if l.startswith("_Recrutoman, авторы этого скилла:_"))
    ex_lines = ex_lines[:cut]  # the note and the "why there is a note" section go
    ex_lines[0] = "# Пример: работодатель нанимает гражданина РФ"
    ex.write_text("\n".join(ex_lines).rstrip() + "\n", encoding="utf-8")
    leftovers = [p for p in skill_out.rglob("*.md") if "recrutoman.kz" in p.read_text(encoding="utf-8")
                 and p.name not in ("SKILL.md", "recrutoman-notes.md")]
    assert not leftovers, f"service mentions left in {leftovers}"

    shutil.copytree(CHATGPT / "assets", OUT / "assets")
    meta = listing()
    interface = {
        "displayName": meta["displayName"],
        "shortDescription": meta["shortDescription"],
        "longDescription": meta["longDescription"],
        "developerName": meta["developerName"],
        "category": meta["category"],
        "capabilities": meta["capabilities"],
        "websiteURL": f"{SITE}/",
        "supportURL": f"{REPO}/issues",
        "privacyPolicyURL": f"{SITE}/privacy.html",
        "termsOfServiceURL": f"{SITE}/terms.html",
        "defaultPrompt": meta["defaultPrompt"],
        "brandColor": meta["brandColor"],
        "composerIcon": "./assets/composer-icon.png",
        "logo": "./assets/logo.png",
        "logoDark": "./assets/logo-dark.png",
    }
    for key, limit in (("displayName", 30), ("shortDescription", 30), ("longDescription", 4000), ("developerName", 80)):
        assert len(interface[key]) <= limit, f"{key} longer than {limit}"
    assert len(interface["defaultPrompt"]) <= 3 and all(len(p) <= 128 for p in interface["defaultPrompt"])

    common = {
        "name": "kazakhstan-labor-law",
        "version": version,
        "description": meta["description"],
        "author": {"name": "Recrutoman", "url": "https://recrutoman.kz/"},
        "homepage": f"{SITE}/",
        "repository": REPO,
        "license": "SEE LICENSE IN LICENSE.md",
        "keywords": meta["keywords"],
    }
    manifest = {"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", **common,
                "extensions": {"com.openai": {"interface": interface}}}
    (OUT / "plugin.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / ".codex-plugin").mkdir()
    codex = {**common, "skills": "./skills/", "interface": interface}
    (OUT / ".codex-plugin" / "plugin.json").write_text(json.dumps(codex, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.copy(ROOT / "LICENSE.md", OUT / "LICENSE.md")
    (OUT / "README.md").write_text(
        f"# {meta['displayName']}\n\n{meta['description']}\n\nИсходники и полный справочник: {REPO}\n", encoding="utf-8")

    ZIP.parent.mkdir(exist_ok=True)
    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(OUT).as_posix())  # plugin.json at the ZIP root
    print(f"built {OUT} and {ZIP} ({ZIP.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="0.1.0")
    build(ap.parse_args().version)
