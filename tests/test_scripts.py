"""Tests for split_code.py and search_code.py on a synthetic code (not real law text).

Run: python -m unittest discover -s tests
"""
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "kz-labor-explainer" / "scripts"

SAMPLE = """ТЕСТОВЫЙ КОДЕКС
РАЗДЕЛ 1. ОБЩИЕ ПОЛОЖЕНИЯ
Глава 1. ОСНОВНЫЕ ПОЛОЖЕНИЯ
Статья 1. Основные понятия
1. Работник – физическое лицо в трудовых отношениях с работодателем.
Статья 2. Цели кодекса
Кодекс регулирует трудовые отношения.
РАЗДЕЛ 2. ТРУДОВЫЕ ОТНОШЕНИЯ
Глава 2.
ТРУДОВОЙ ДОГОВОР
Статья 25-1. Расторжение трудового договора по инициативе работодателя
Не допускается увольнение работника в период временной нетрудоспособности.
Статья 26. Ежегодный оплачиваемый трудовой отпуск
Работнику предоставляется ежегодный отпуск продолжительностью двадцать четыре календарных дня.
"""


def run(*args):
    return subprocess.run([sys.executable, "-I", *map(str, args)], capture_output=True, text=True, check=True).stdout


def make_docx(path: Path, text: str) -> None:
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    paras = "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in text.splitlines())
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f'<?xml version="1.0"?><w:document {ns}><w:body>{paras}</w:body></w:document>')


class ScriptsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.out = self.tmp / "code"

    def split(self, source):
        return run(SCRIPTS / "split_code.py", source, self.out, "--edition", "тест 01.01.2027")

    def test_split_txt(self):
        src = self.tmp / "code.txt"
        src.write_text(SAMPLE, encoding="utf-8")
        self.assertIn("chapters=2 articles=4", self.split(src))
        index = (self.out / "index.md").read_text(encoding="utf-8")
        self.assertIn("Редакция: тест 01.01.2027", index)
        self.assertIn("[Глава 2. Трудовой договор](chapter-02.md)", index)
        ch2 = (self.out / "chapter-02.md").read_text(encoding="utf-8")
        self.assertIn("### Статья 25-1. Расторжение трудового договора", ch2)
        self.assertIn("_Раздел 2. Трудовые отношения_", ch2)

    def test_split_cp1251_and_docx(self):
        src = self.tmp / "code.txt"
        src.write_bytes(SAMPLE.encode("cp1251"))
        self.assertIn("articles=4", self.split(src))
        docx = self.tmp / "code.docx"
        make_docx(docx, SAMPLE)
        self.assertIn("articles=4", self.split(docx))

    def test_search(self):
        src = self.tmp / "code.txt"
        src.write_text(SAMPLE, encoding="utf-8")
        self.split(src)
        out = run(SCRIPTS / "search_code.py", "увольнение нетрудоспособность", "--dir", self.out)
        self.assertTrue(out.startswith("Статья 25-1."), out)
        out = run(SCRIPTS / "search_code.py", "отпуск", "--dir", self.out)
        self.assertTrue(out.startswith("Статья 26."), out)
        out = run(SCRIPTS / "search_code.py", "--article", "25-1", "--dir", self.out)
        self.assertIn("временной нетрудоспособности", out)


class UnwrapTest(unittest.TestCase):
    def test_pdf_lines(self):
        sys.path.insert(0, str(SCRIPTS))
        from split_code import unwrap_pdf_lines
        lines = [
            "Глава 2. ГОСУДАРСТВЕННОЕ РЕГУЛИРОВАНИЕ В ОБЛАСТИ ТРУДОВЫХ", "ОТНОШЕНИЙ",
            "Статья 12. Порядок учета мнения представителей работников при издании", "актов работодателя",
            "Работодатель учитывает мнение", "представителей работников.", "3 / 175",
            "1. Первый пункт текста;", "2. Второй пункт", "продолжается здесь.",
            "Статья 13. Короткая", "Текст статьи начинается с заглавной.",
        ]
        self.assertEqual(unwrap_pdf_lines(lines), [
            "Глава 2. ГОСУДАРСТВЕННОЕ РЕГУЛИРОВАНИЕ В ОБЛАСТИ ТРУДОВЫХ ОТНОШЕНИЙ",
            "Статья 12. Порядок учета мнения представителей работников при издании актов работодателя",
            "Работодатель учитывает мнение представителей работников.",
            "1. Первый пункт текста;", "2. Второй пункт продолжается здесь.",
            "Статья 13. Короткая", "Текст статьи начинается с заглавной.",
        ])


class NotesToneTest(unittest.TestCase):
    def test_note_examples_follow_tone(self):
        skill = ROOT / "skills" / "kz-labor-explainer"
        notes = (skill / "references" / "recrutoman-notes.md").read_text(encoding="utf-8")
        rows = [l.split("|")[3] for l in notes.splitlines() if l.startswith("| ") and "recrutoman.kz" in l]
        examples = [l for p in (skill / "examples").glob("*.md")
                    for l in p.read_text(encoding="utf-8").splitlines() if l.startswith("_Recrutoman")]
        self.assertGreaterEqual(len(rows), 5)
        for text in rows + examples:
            self.assertNotIn("—", text)
            self.assertNotIn("мы рады", text.lower())
            self.assertNotIn("!", text)
            self.assertIn("recrutoman.kz", text)


class SkillFileTest(unittest.TestCase):
    def test_frontmatter(self):
        text = (ROOT / "skills" / "kz-labor-explainer" / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        front = text.split("---\n")[1]
        self.assertIn("name: kz-labor-explainer\n", front)
        desc = [l for l in front.splitlines() if l.startswith("description:")][0]
        self.assertLessEqual(len(desc) - len("description: "), 1024)


if __name__ == "__main__":
    unittest.main()
