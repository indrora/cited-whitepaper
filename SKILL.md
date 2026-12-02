---
name: cited-whitepaper
description: >
  Researches a subject and presents it as a short, evidence-backed whitepaper in one standalone
  HTML file with two tabs: the Paper (research task, background, overview, numbered body
  sections, key takeaways, optional further research) and a Sources tab where every citation
  shows the source, why it is relevant, the exact material taken from it (quoted sentence,
  figure, table, page image, embedded file) and a link to the rest. Use whenever the user wants
  something researched, investigated or written up AND wants to check where the claims come
  from: "whitepaper on X", "research brief", "writeup on X with sources", "look into X and cite
  everything", "what does the evidence say about X", "turn these datasheets/papers/files into a
  paper". Works from web research, attached files, or both. Prefer this over a plain report or
  document skill whenever sources, citations, evidence or verifiability matter, even if the
  user never says "whitepaper".
---

# Cited whitepaper

A short paper whose every claim can be checked without leaving the file. The reader gets two
tabs, **Paper** and **Sources**. Each numbered marker in the paper opens the matching source
entry, which shows the material itself, not just a reference to it.

The point of the format is trust through inspection. A reference list says "believe me, it's in
there somewhere". A source entry here says "this is the sentence / figure / table I relied on,
this is why I think it carries the claim, and this is where the rest lives". Write every entry
so a sceptical reader could disagree with you on the evidence alone.

## Setup: get the skill's files

The builder, themes and fonts live in a repository. If this SKILL.md sits next to
`scripts/build.py`, use that folder. Otherwise fetch them once per environment (they are
reused after that):

```bash
CWP="${CWP_HOME:-$HOME/.cache/cited-whitepaper}"
if [ -f "$CWP/scripts/build.py" ]; then git -C "$CWP" pull -q --ff-only 2>/dev/null || true
else git clone -q --depth 1 https://github.com/indrora/cited-whitepaper "$CWP"; fi
```

Below, `$CWP` means that folder (shell variables may not survive between commands, so use
the expanded path); `references/…` paths are inside it. If the clone fails
(no network to GitHub), say so and stop rather than hand-building the page.

## What you produce

One `.html` file, built by `scripts/build.py` from what you write in a work folder:

```
work/
├── paper.md        the paper, in Markdown, with [^id] citation markers
├── sources.json    one entry per source
├── captures/       the text of each source as you read it (used to check quotations; not shipped)
└── evidence/       images, page captures and files that paper.md or sources.json point to
```

The build inlines everything (styles, fonts, script, images, attached files), so the paper opens
offline and can be mailed or archived as a single file. It follows the reader's light/dark
setting, with a switch in the top bar. Don't hand-write the HTML or edit the skill's assets per
paper; look and feel come from a theme pack (see "Themes").

## Workflow

### 1. Scope it out

Before committing to a direction, take a quick first pass: a handful of searches and a skim of
any attached files, enough to see the shape of the topic. Look for what the main sources
actually say, where they disagree or run thin, terms the user used that the field uses
differently, and whether the question's premise holds. Capture as you go (step 3 says how),
since much of this material will end up cited. Keep it short: the point is to ask better
questions, not to write the paper twice.

### 2. Refine the question with the user

Show what the first pass found, then ask three to five questions, and keep going until it is
unambiguous what the user is trying to answer or achieve.

**Present first**, in a few lines: what the sources say so far (with links), where they
disagree or are thin, and anything that cuts against how the request was framed. The user
should be able to answer the questions from this summary alone.

**Then ask.** Each question should test an assumption, not collect preferences:

- **The premise.** "Your question assumes the trials found productivity held steady. Two of
  the four headline studies never measured output. Should we test the claim, or report what
  the trials did measure?"
- **The decision behind it.** What will the answer be used for: choosing a part, settling an
  argument, writing a spec? That sets what counts as an answer and how much certainty it needs.
- **Scope.** Which cases, versions, regions or years are in, and which nearby question the
  user does *not* want answered.
- **The standard of evidence.** Primary sources only, or practitioner reports too? Measured
  results, or is the specification's word enough?
- **Terms.** Where the user's word and the field's meaning part ("productivity" as output per
  hour, or as a manager's rating).

Write the options from what the first pass found, not generic choices, and recommend one where
the evidence points that way. Use a question tool if one is available (if it takes fewer
questions per call than you need, ask the rest in a second round), otherwise ask in plain text.

Ask again only when the answers open a new ambiguity. Stop when you can write the research task
in two to four sentences the user would sign: the question, what the answer is for, and the
scope. That statement becomes the Research task section.

If the user has said to go ahead without questions, or nobody is there to answer (a scheduled
or unattended run), don't stall: take the most useful reading and state the assumptions you
made in the Research task, so the reader can see what was decided for them.

"Short" means about **900–1,500 words** of prose (tables and figures don't count), **3–5 body
sections**, and typically **6–15 sources**. When the user says "keep it short", aim for the low
end. Go longer only if asked, and then set `target_words` in the front matter.

### 3. Research in depth, capturing as you go

With the question settled, go deep. Read every attached file in full and use web search for the
rest. Favour primary sources
(standards, datasheets, papers, official statistics, the original report) over pages that
summarise them; when a secondary source is all you have, say so in its relevance.

**Capture each source when you read it.** Save the text you are reading to
`captures/<id>.txt` (or keep the downloaded `.pdf` / `.html` there), and write the
`sources.json` entry at that moment, copying the exact passage and its locator (page, section,
table number, timestamp) from the capture. The build checks every quotation against the
capture and refuses to build on a mismatch, because one misquote discredits the whole Sources
tab.

Where the text comes from matters:
- If the shell can download the page or PDF, do that: it gives you the real text to quote from
  and to capture.
- A fetch tool that returns a model's *summary* of a page is fine for finding facts but is not
  the source's wording. Material obtained only that way goes in as a `note` (your words, with a
  locator), not a `quote`.
- A search-result snippet is never enough to cite. Open the page or don't use it.

Read `$CWP/references/evidence.md` before capturing anything that is not plain text quotation
(figures, tables, PDF pages, the user's own files, data, non-English or paywalled sources) or
when unsure how much to quote.

### 4. Write `paper.md`

Front matter, then these top-level headings in this order. The three opening headings and
`# Key takeaways` are fixed names; the build depends on them.

```markdown
---
title: Sink-side USB Power Delivery negotiation
subtitle: What a device must do to obtain 20 V from a USB-C source.
date: 2026-12-01
author: Prepared for A. Reader
---

# Research task
A USB-C source will not raise VBUS above 5 V until the device asks, and asking takes a
protocol stack. We set out the least a sink-only device must implement to get 20 V, and when
a one-chip controller is the better trade. (Standard Power Range fixed supplies only.)

# Background
What the reader must know before the body makes sense: definitions, the state of play, why
the question is live. Cited like everything else [^usb-pd-spec].

# Overview
Two or three sentences tracing the argument: what each step establishes and why it comes
before the next. (A linked list of the sections is generated under this text.)

# A sink may only request what the source advertised
Body sections are every other top-level heading. Title them with the point they make, not a
label. Use ### for sub-headings.

# Second body section
...

# Key takeaways
- Three to six bullets a reader could act on, each standing on its own.

# Further research
- Optional. Open questions the paper could not settle and where one would look next.
```

Optional front-matter keys: `kicker` (small label above the title, default "White paper"),
`lang` (default `en`), `theme`, `accent`, `accent_dark` (see "Themes"), `target_words`.

How each part earns its place:

- **Research task** is what the reader measures the paper against: the question and its scope,
  in two to four sentences. Open with substance (the question, what is at stake, the fact that
  makes it worth asking), never by announcing the paper. No findings in it.
- **Background** is only what the body needs. If a paragraph could go without making a later
  section harder to follow, cut it.
- **Overview** traces the argument in terms of what it establishes ("Everything rests on the
  2 A log, so we start there; the datasheet then sets the limits it must meet…"). Results
  belong in the takeaways.
- **Body sections** each make one point and carry the evidence for it. Lead with the claim,
  then support it. Tables for comparisons; figures where a picture is the evidence.
- **Key takeaways** are conclusions, not a recap of section titles. No new claims; everything
  here must already be supported in the body.
- **Further research** only when real questions remain (conflicting sources, missing data,
  something out of scope that matters). Otherwise leave the heading out.

### Voice

Write like an engineer briefing a colleague, not like a school report.

- **We.** The authors speak as "we": "We read the log as…", "We found no trial that…". Never
  "I", and don't stand in for yourselves with "this paper", "this whitepaper" or "the author".
- **Active voice.** Name who does what: "The source advertises its capabilities", not
  "capabilities are advertised". Use the passive only when the actor is unknown or truly
  beside the point, and then sparingly.
- **No announcing.** Don't open the paper or a section with what it is about to do ("In this
  paper we will…", "This section examines…"), and don't narrate the document's structure
  ("the body starts with", "the next section", "as mentioned above"). Say the thing.
- **Vary the language.** Stock transitions and repeated sentence openings make a short paper
  read like a template. Read the first words of each paragraph in a row; if they rhyme,
  rewrite some.
- **Plain labels stay out of prose.** Write scope as a sentence, not "Scope: …".

The build flags first-person singular, announcing and structure-narrating phrases,
repeated paragraph openings and passive-heavy sections. Treat those flags like any other
warning.

Markers: put `[^id]` right after the claim it supports, before the full stop. Two sources:
`[^a][^b]`. Reuse markers freely. Don't write footnote definitions (`[^id]: ...`); everything
about a source lives in `sources.json`. Numbers are assigned in order of first appearance.

What to cite: every factual claim in Background and the body a reader could ask "says who?"
about: numbers, dates, specifications, findings, quotations, anyone's stated position. Your own
reasoning from cited facts needs no marker, but word it so the reader can tell inference from
evidence ("taken together, this suggests…"). Where sources disagree, cite both sides.

### Visuals

Show what the reader would otherwise have to picture. A short paper usually carries two to
four figures or tables, and every comparison of two processes, designs or methods should
have one:

- **Two processes side by side** → `compare`: each route as a numbered step-by-step flow,
  stages aligned across the two, each step tagged with who does it, and the steps the reader
  would take on highlighted. Use it whenever the paper weighs one way of doing something
  against another. A table of attributes is not a substitute: it hides the order of events.
- **Exchanges between parties** (protocols, handshakes, workflows) → `sequence`, with timing
  notes beside the arrows and, where a quantity changes as the messages go by (a bus voltage,
  a state), a signal track alongside.
- **Numbers over time or against a variable** → `line`, with limits and thresholds drawn in.
- **Magnitudes across a few items** → `bar`.
- **Many exact values** → a Markdown table.

Draw them with `python $CWP/scripts/figures.py spec.json -o evidence/name.svg` (spec format
in `$CWP/references/visuals.md`). The SVG takes the theme's colours and fonts and follows
light/dark. A figure carries claims like a sentence does: cite its data in the caption. Skip
decoration; a figure earns its place by showing in a glance what prose would need a paragraph
for. The build flags sections that compare things or pile up numbers without a figure or
table.

Figures go in a figure block, which numbers them and lets the caption carry markers:

```markdown
:::figure
![Case temperature rising with each load step](evidence/case-temp.png)

Case temperature against time at four loads; data from the bench log [^thermal-log].
:::
```

Image paths are local; the build inlines SVGs and embeds other images, and rejects remote
image URLs (they would break the standalone file).

### 5. Write `sources.json`

A list, one entry per source. A source used for several claims is still one entry holding each
piece of material taken from it.

```json
[
  {
    "id": "usb-pd-spec",
    "title": "USB Power Delivery Specification, Revision 3.2",
    "publisher": "USB-IF",
    "date": "2024-10",
    "kind": "Standard",
    "url": "https://www.usb.org/document-library/usb-power-delivery",
    "accessed": "2026-12-01",
    "capture": "captures/usb-pd-spec.pdf",
    "relevance": "The governing specification, so it settles what a compliant sink must do. Used for the message sequence and timing limits. Primary source.",
    "evidence": [
      { "type": "quote", "text": "The exact sentence, copied from the capture.", "locator": "§8.3.2, p. 412" },
      { "type": "note",  "text": "The timing table gives the response timeout as <min>–<max> ms.", "locator": "p. 301, Table 6-68",
        "url": "https://example.org/usb-pd-r3.2.pdf#page=301" }
    ]
  },
  {
    "id": "bench-notes",
    "title": "Bench notes, board rev B",
    "kind": "User file",
    "origin": "user",
    "date": "2026-11-12",
    "relevance": "First-hand measurements on the board in question. One board, one run, so indicative rather than general.",
    "evidence": [
      { "type": "image", "file": "evidence/bench-notes-p2.png", "alt": "Page 2: rail voltages under load", "caption": "Page 2, load table", "locator": "p. 2" },
      { "type": "file",  "file": "evidence/bench-notes.pdf", "label": "Full bench notes (PDF)" }
    ]
  }
]
```

Source fields:

| Field | Required | Shown as / used for |
|---|---|---|
| `id` | yes | Not shown. Short slug used in `[^id]`. |
| `title` | yes | Entry heading. The source's own title. |
| `author`, `publisher`, `date`, `kind` | when known | Byline (repeats are shown once). `kind`: Standard, Datasheet, Paper, Article, Dataset, Forum post, User file… |
| `relevance` | yes | **Relevance.** One to three sentences: what this source establishes for *this* paper and how much weight it deserves. Not a summary of the source. |
| `evidence` | yes, ≥ 1 | **Material.** What was actually relied on (types below). After three items the rest fold behind "+ N more". |
| `url` | for published sources | **Find it.** The most specific address: the page, a section anchor, a DOI. |
| `origin` | `"user"` for the user's material | URL becomes optional; the user's attached files double as captures. |
| `capture` | strongly recommended for published sources | Path (or list of paths) to the captured text. Never shipped in the paper. |
| `accessed`, `found_at` | optional | Shown under Find it. `found_at` for anything a link can't say ("Paywalled; abstract free"). |

Evidence items:

| `type` | Fields | Use for |
|---|---|---|
| `quote` | `text`, `locator`; optional `translation`, `lang`, `url`, `checked` | Words copied exactly. Mark omissions with `…`. Line breaks are kept. |
| `note` | `text` (Markdown), `locator`; optional `label`, `url` | Material in your own words: values read from a table, what a long passage says, a described image, your own computation from the user's data (`"label": "Method (computed for this paper)"`). Shown as "Summarised, not quoted" unless labelled. |
| `table` | `markdown`, `caption`, `locator` | A few rows transcribed from the source. |
| `image` | `file`, `alt`, `caption`, `credit`, `locator` | A figure, photo, chart, screenshot or PDF page. Embedded. |
| `file` | `file`, `label` | A whole document embedded for download. For the user's own files. |

Any item may carry its own `url` (for example `#page=14` on a long PDF) when it points
somewhere more specific than the source's. Quotes on HTML pages automatically get a "jump to
passage" link. `note` and `table` text is Markdown, so escape a literal `*` or `_` with `\`.

### 6. Build, then fix what it tells you

```bash
python $CWP/scripts/build.py work/ -o <output-dir>/<slug>.html
```

`--check` validates without writing; `--theme NAME` overrides the theme. Every run prints the
prose word count per part, so cut the longest parts first when over target. The build refuses
when the structure is wrong, a marker has no source, a source is never cited, a body section
has no citations, a file is missing, or a quotation is not in its capture. Fix errors at the
cause: an uncited source means a claim lacks its marker or the source did not earn its place;
a quotation mismatch means copy it again from the capture. Only when the capture's layout
splits the passage (columns, a figure mid-sentence) and you have checked it by eye, add
`"checked": true` to that item. Warnings each point at something a reader would notice; resolve
them or be able to say why not.

### 7. Check it the way a sceptic would

- Pick the three claims the paper leans on hardest. Open each one's source entry and confirm
  the material shown says what the sentence claims, at the strength it claims it.
- If a browser is available, run `python $CWP/scripts/render.py paper.html -o shots/`.
  It screenshots both tabs in light and dark and reports anything the page tried to fetch.
  Look for broken figures, overflowing tables and entries with nothing under Material.

### 8. Deliver

Hand over the single `.html` file by whatever route this environment uses for files (it also
works as a published page, having no external dependencies). In the reply, give the headline
finding in a sentence or two, mention anything the reader should know about the evidence
(thin areas, disagreements, sources you could not open), and stop. The paper is the
deliverable; don't repeat it in chat.

## Themes

A theme pack sets colours for light and dark, the fonts, and a few type settings. Layout is
shared, so every theme gets the same structure.

```bash
python $CWP/scripts/build.py --list-themes
```

- `business` (default): neutral white and grey, navy accent, IBM Plex Sans with Slabo 27px headlines.
- `graphite`: monochrome, IBM Plex Sans throughout.

Pick one with `theme:` in the front matter (or `--theme`). Use the default unless the user asks
for something else. A brand or subject colour is one line: `accent: "#0B6E4F"` (a lighter
variant is derived for dark mode; set `accent_dark` to choose it yourself). To add a theme or
change one, read `$CWP/references/themes.md`.

## Reference

- `references/evidence.md`: how much to quote; figures, tables, PDF pages; the user's own
  files; non-English, paywalled and abstract-only sources; writing the relevance line.
- `references/themes.md`: theme tokens, adding a theme pack, fonts and licences.
- `scripts/build.py`: builder and validator (standard library; uses `pdftotext` if present).
- `references/visuals.md`: figure specs for `figures.py` (line, bar, compare, sequence).
- `scripts/figures.py`: draws theme-aware SVG figures from a JSON spec (standard library).
- `scripts/render.py`: optional screenshot check (needs Playwright).
- `assets/`: `template.html` (skeleton), `base.css` (layout), `app.js` (page behaviour),
  `themes/`, `fonts/`, `vendor/marked.umd.js` (Markdown renderer, MIT).
