<p align="center">
  <a href="https://recrutoman.kz/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/recrutoman-logo-dark.png">
      <img src="assets/recrutoman-logo.png" alt="Recrutoman — HR компания" width="480">
    </picture>
  </a>
</p>

<h1 align="center">Kazakhstan Labor Law in Plain Language</h1>

<p align="center">Free, open AI skills for employers and HR in Kazakhstan.<br>By <a href="https://recrutoman.kz/">Recrutoman</a> — recruitment and HR records outsourcing since 2018.</p>

<p align="center"><a href="https://carinarecrutoman-eng.github.io/kazakhstan-labor-law-skill/">Reference site</a> · <a href="README.md">Русский</a></p>

---

## kz-labor-explainer — Kazakhstan labor law in plain language

Paste an order, an amendment or a Ministry of Labor clarification and get:

- **what changed**, in 1–2 sentences;
- **who it applies to** and **from when** (and whether it is a draft or adopted law);
- **what to do** — a short checklist;
- **legal basis** — articles of the Labor Code of Kazakhstan and a link to the official source.

Or ask a question: "Can I dismiss an employee on sick leave?", "How many vacation days are required?" The skill answers with article references.

Official texts with their edition dates are included, split by chapter, with a search script: the Labor Code, the Social Code, the payroll chapters of the Tax Code (personal income tax, social tax), the labor and migration chapters of the Code of Administrative Offences, the Qualification Handbook of positions (315 job profiles), the ESUTD employment-contract registry rules, the official list of document retention periods (788 document types), the Law on Migration, the rules on work permits for foreign workers and on the disability hiring quota, the laws on mandatory accident insurance of employees and on mandatory social health insurance, the Digital Code, and the laws on archives and on personal data. Answers come in the user's language: Russian, Kazakh or English.

Useful for foreign companies hiring in Kazakhstan.

## Install

**Any agent that supports Agent Skills** (Claude Code, Codex, Cursor, etc.):

```bash
npx skills add carinarecrutoman-eng/kazakhstan-labor-law-skill
```

**Claude Code, manually:** copy `skills/kz-labor-explainer` to `~/.claude/skills/`.

**Codex, manually:** copy `skills/kz-labor-explainer` to `.agents/skills/` in your project.

**Claude (web and apps):** download [kz-labor-explainer.zip](https://github.com/carinarecrutoman-eng/kazakhstan-labor-law-skill/raw/main/download/kz-labor-explainer.zip), then in Claude open **Customize → Skills**, click **+ → Create skill → Upload a skill** and choose the archive.

## Important

- This is an explanation, not legal advice. Always check the official source at [adilet.zan.kz](https://adilet.zan.kz/).
- Every figure and the Labor Code edition carry a verification date.
- If your question matches what Recrutoman does (hiring foreign staff and their residence permits, restoring HR records, labour inspections, recruitment) and you are an employer, the answer ends with one line signed "Recrutoman, authors of this skill". Other answers have no such line.
- The skill collects no data.

## About

[Recrutoman](https://recrutoman.kz/) is an HR and recruitment company from Kazakhstan: recruitment in Kazakhstan and worldwide, HR records outsourcing, HR audits. Services, pricing, cases and team: [Kazakhstan HR Handbook](https://github.com/carinarecrutoman-eng/kazakhstan-hr-handbook).

## License

See [LICENSE.md](LICENSE.md).
