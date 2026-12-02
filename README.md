# cited-whitepaper

A Claude skill that researches a subject and presents it as a short whitepaper in one
standalone HTML file, with the paper on one tab and its evidence on another. Every citation
marker opens a source entry showing what the source is, why it is relevant, the exact material
taken from it (quotation, figure, table, page image or embedded file) and a link to the rest.

- `SKILL.md`: the skill's instructions.
- `scripts/build.py`: builds and validates a paper from `paper.md` + `sources.json`; checks
  quotations against captured source text. Standard library only.
- `scripts/render.py`: optional screenshots of both tabs in light and dark (Playwright).
- `assets/`: page skeleton, layout CSS, page script, theme packs (`business`, `graphite`), fonts.
- `references/`: evidence-capture guidance and the theme guide.
- `evals/`: test prompts used while developing the skill.

```bash
python scripts/build.py --list-themes
python scripts/build.py path/to/work -o paper.html [--theme graphite]
```

## Licence

The skill's own files (instructions, scripts, stylesheets, page script, theme packs, references
and test cases) are dedicated to the public domain under CC0 1.0 Universal; see `LICENSE`.

Bundled third-party files keep their own licences:

- IBM Plex Sans and Slabo 27px fonts: SIL Open Font License 1.1 (`assets/fonts/*.OFL.txt`).
- marked (Markdown renderer): MIT (`assets/vendor/marked.LICENSE`).
