# Capturing evidence

The Sources tab should let a reader judge a claim without leaving the file, and go deeper in
one click when they want to. Everything below serves that.

## Captures

A capture is the source's text as you read it, saved under `captures/`: the downloaded PDF or
HTML itself, or a `.txt` of what you extracted. Point the entry's `capture` at it. The build
checks every `quote` against it (ignoring line breaks, hyphenation, curly quotes and case) and
refuses to build if a quotation isn't there. Captures are not embedded in the paper.

- PDFs: keep the file. The build reads it with `pdftotext` in two modes, which copes with most
  multi-column layouts. A figure or sidebar landing mid-sentence can still split a passage;
  check that one by eye and mark it `"checked": true`.
- Web pages: save the downloaded HTML, or paste the article text into a `.txt`.
- Nothing downloadable (only a tool's summary of the page): you have no capture, so use `note`
  items for that source, not quotes.
- The user's own files need no separate capture; text files and PDFs they attached are checked
  directly when embedded as `file` items.

## How much to quote

Quote the smallest span that carries the claim: the phrase or the single sentence, not the
paragraph around it. A tight quotation is better evidence, because the reader can see exactly
which words you rely on, and it keeps the paper from turning into a copy of other people's work.

- **Published material (web, books, papers, standards):** one short quotation per source, a
  sentence at most and preferably a phrase. If the source supports several claims, quote the
  strongest passage and give the rest as `note` items in your own words, each with a locator.
  Numbers, dates, part numbers and measured values are facts, not prose: give them in a `note`
  or a small `table`. A note may contain a two- or three-word verbatim term in quotation marks
  ("Internally limited") where the exact term matters.
- **The user's own material:** quote as much as is useful; whole paragraphs are fine, and line
  breaks are preserved. A list of values reads better as a `table`.
- Never quote from memory or from a search snippet. Copy from the capture.
- Song lyrics, poems and similar complete creative works are not quoted at all; describe them.

## Figures, photos and charts

An image is evidence when the claim is about what it shows: a scope trace, a board photo, a
chart's shape, a diagram's topology.

- **Embed** (`image` item) when the image is the user's, when you made it (a chart plotted from
  cited data, a diagram you drew), or when its licence plainly allows reuse (public domain,
  Creative Commons, an explicit permission statement). Put the creator and licence in `credit`.
- **Describe and link** (`note` with `"label": "Image described, not reproduced"`) for other
  third-party images. Say concretely what it shows ("Figure 7: efficiency falls from 91 % at
  1 A to 78 % at 3 A") and give the item a `url` pointing straight at it. A chart you redraw
  from the source's published numbers, cited in the caption, is often the best of both.
- Always write `alt` text. Keep embedded images around 1,600 px on the long side.

## Tables and data

Transcribe only the rows and columns the paper uses (`table` item), with a caption saying where
they came from ("Rows 3–5 of Table 2"). When you compute something from the user's data (fits,
step averages, a derived quantity), say how in a `note` labelled
`"Method (computed for this paper)"` so the reader can redo it.

## PDFs and long documents

- Give each item its own page link when it is on a different page from the source's main URL:
  `"url": "https://…/file.pdf#page=14"`, and repeat the page in `locator`.
- When layout matters (a datasheet graph, an awkward table, handwriting) and the document is
  the user's or freely licensed, capture the page as an image:
  `pdftoppm -r 110 -f 14 -l 14 -png -singlefile file.pdf evidence/file-p14`, then embed it.
- Embed a whole document (`file` item) only when the user supplied it. For published documents
  the link is the way to give the reader the rest.

## The user's own files

Give each file its own entry with `"origin": "user"`. There is usually no URL, so the entry
carries the material: quote the relevant lines, embed the relevant page or picture, and, unless
the file is large or the user indicated it is sensitive, embed the file so the paper is
complete on its own. If the files live somewhere addressable (a repo, a shared link the user
gave), put that in `url` or `found_at`.

Keep to what the user's files and your sources say. If you know something relevant from
elsewhere (an earlier conversation, general knowledge), either find a citable source for it or
say plainly in the text that it is unverified and where it came from.

## Non-English sources

Quote the original in `text`, give your translation in `translation`, and set `lang` (for
example `"zh"`, `"de"`). The quote is checked against the capture in the original language.
Paraphrase in the paper's language as usual.

## Paywalled, abstract-only and unreachable sources

- Abstract free, paper paywalled: cite the abstract page as what you read. Say in `relevance`
  that only the abstract was available, and in `found_at` that the full text is paywalled.
  Don't attribute details that appear only in the full text.
- Blocked or offline entirely: don't cite it on the strength of someone else's summary. Cite
  the source you actually read and say in its relevance that it reports the original
  second-hand. If the original matters, list it under Further research.

## Video, audio, interactive pages

Give a timestamp or the exact control path as the locator, quote at most a sentence of speech,
and describe what is shown in a `note`.

## Writing the relevance line

Answer two questions: *what does this source establish here?* and *how far should the reader
trust it for that?* Useful things to mention: primary or secondary; who published it and
whether they have a stake; how recent; sample size or test conditions; whether other sources
agree. Don't describe the source in general ("A comprehensive guide to…").

Weak: "Datasheet for the HUSB238."
Better: "Manufacturer's datasheet, so authoritative for register behaviour; used for the
voltage-request sequence. Its efficiency figures are typical values, not guarantees."
