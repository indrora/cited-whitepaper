#!/usr/bin/env python3
"""Build a standalone cited whitepaper.

    python build.py <workdir> [-o paper.html] [--theme NAME] [--check]
    python build.py --list-themes

<workdir> holds:
    paper.md       the paper (front matter + fixed top-level headings, [^id] citation markers)
    sources.json   one entry per source: what it is, why it matters, the material taken from it, where to find it
    evidence/      images and files that paper.md / sources.json refer to by relative path
    captures/      (recommended) the text of each source as you read it, for checking quotations

The result is ONE .html file with everything inside it: text, styles, fonts, script, images and
attached documents. Nothing is fetched when it is opened.

The script checks the paper before writing. ERRORs stop the build; WARNINGs do not, but each
one is something a reader would notice. Standard library only (pdftotext is used if present,
to read PDF captures).
"""
from __future__ import annotations

import argparse
import base64
import html as htmllib
import json
import mimetypes
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS = SKILL_DIR / "assets"
THEMES_DIR = ASSETS / "themes"
FONT_DIR = ASSETS / "fonts"
DEFAULT_THEME = "business"

CITE_RE = re.compile(r"\[\^([A-Za-z0-9][A-Za-z0-9_.-]*)\]")
FOOTNOTE_DEF_RE = re.compile(r"^\[\^[^\]]+\]:", re.M)
MD_IMG_RE = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(\s+\"[^\"]*\")?\s*\)")
HTML_IMG_RE = re.compile(r"(<img\b[^>]*?\bsrc\s*=\s*)([\"'])(.*?)\2", re.I)
FENCE_RE = re.compile(r"^(```|~~~).*?^\1\s*$", re.M | re.S)
FIGURE_RE = re.compile(r"^:::\s*figure[^\n]*\n.*?\n:::[ \t]*$", re.M | re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
COLOR_RE = re.compile(r"^(#[0-9a-fA-F]{3,8}|(rgb|hsl|oklch|oklab)a?\([^;{}]*\))$")

FIXED = {"research task": "task", "background": "background", "overview": "overview",
         "key takeaways": "takeaways", "further research": "further"}
EVIDENCE_TYPES = {"quote", "note", "table", "image", "file"}
TEXT_CAPTURE_EXT = {".txt", ".md", ".csv", ".tsv", ".json", ".html", ".htm", ".xml", ".pdf"}

IMG_WARN_BYTES = 1_500_000
FILE_MAX_BYTES = 10_000_000
TOTAL_WARN_BYTES = 25_000_000
QUOTE_WARN_WORDS = 30          # for published (non-user) sources
DEFAULT_TARGET_WORDS = 1500
WORDS_LOW = 600


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


# ── helpers ──────────────────────────────────────────────────────────────────

def strip_code(text: str) -> str:
    """Remove fenced and inline code so markers inside code are not counted."""
    return INLINE_CODE_RE.sub("", FENCE_RE.sub("", text))


def word_count(md: str) -> int:
    """Prose words: excludes code, tables, figure blocks, images, markers and markup."""
    text = strip_code(md)
    text = FIGURE_RE.sub("", text)
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("|"))
    text = CITE_RE.sub("", text)
    text = MD_IMG_RE.sub("", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[#*_>`\-]+", " ", text)
    return len(re.findall(r"\b[\w'’-]+\b", text))


def data_uri(path: Path, mime: str | None = None) -> str:
    mime = mime or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def resolve(workdir: Path, ref: str, rep: Report, what: str) -> Path | None:
    p = (workdir / ref).resolve() if not Path(ref).is_absolute() else Path(ref)
    if not p.is_file():
        rep.error(f"{what}: file not found: {ref}")
        return None
    return p


# ── themes ───────────────────────────────────────────────────────────────────

def list_themes() -> list[dict]:
    out = []
    for d in sorted(THEMES_DIR.iterdir()) if THEMES_DIR.is_dir() else []:
        meta = d / "theme.json"
        if d.is_dir() and meta.is_file() and (d / "theme.css").is_file():
            info = json.loads(meta.read_text(encoding="utf-8"))
            info.setdefault("name", d.name)
            info["dir"] = d
            out.append(info)
    return out


def load_theme(name: str, rep: Report) -> tuple[str, str, str]:
    """Return (theme name, font-face CSS, theme CSS)."""
    themes = {t["dir"].name: t for t in list_themes()}
    if name not in themes:
        rep.error(f"theme '{name}' not found; available: {', '.join(sorted(themes)) or 'none'}")
        return name, "", ""
    t = themes[name]
    faces = []
    for f in t.get("fonts", []):
        p = next((c for c in (t["dir"] / "fonts" / f["file"], FONT_DIR / f["file"]) if c.is_file()), None)
        if not p:
            rep.warn(f"theme '{name}': font file {f['file']} missing; the fallback font stack will be used")
            continue
        fmt = {".woff2": "woff2", ".woff": "woff", ".ttf": "truetype", ".otf": "opentype"}.get(p.suffix.lower(), "woff2")
        mime = {"woff2": "font/woff2", "woff": "font/woff", "truetype": "font/ttf", "opentype": "font/otf"}[fmt]
        faces.append(f'@font-face{{font-family:"{f["family"]}";font-weight:{f.get("weight", 400)};font-style:{f.get("style", "normal")};'
                     f'font-display:swap;src:url({data_uri(p, mime)}) format("{fmt}")}}')
    return name, "\n".join(faces), (t["dir"] / "theme.css").read_text(encoding="utf-8")


def accent_overrides(meta: dict, rep: Report) -> str:
    rules = []
    for key, var in (("accent", "--light-accent"), ("accent_dark", "--dark-accent")):
        v = meta.get(key, "").strip()
        if not v:
            continue
        if not COLOR_RE.match(v):
            rep.error(f"paper.md: {key} must be a colour like #1F4B7A or oklch(...); got {v!r}")
            continue
        rules.append(f"{var}: {v};")
    if meta.get("accent") and not meta.get("accent_dark"):
        # Lighten the accent for dark backgrounds unless a dark value was given.
        rules.append(f"--dark-accent: color-mix(in oklab, {meta['accent'].strip()} 55%, white);")
    return f":root {{ {' '.join(rules)} }}" if rules else ""


# ── source captures (for checking quotations) ────────────────────────────────

_capture_cache: dict[Path, str | None] = {}


def norm_text(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).replace("­", "")
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-"), ("−", "-"), ("…", "...")):
        s = s.replace(a, b)
    s = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", s)          # re-join words hyphenated across lines
    return re.sub(r"\s+", " ", s).strip().casefold()


def alnum(s: str) -> str:
    return re.sub(r"[\W_]+", "", s)


def read_capture(path: Path, rep: Report, where: str) -> str | None:
    if path in _capture_cache:
        return _capture_cache[path]
    text: str | None = None
    if path.suffix.lower() == ".pdf":
        if shutil.which("pdftotext"):
            # Reading order and content-stream order break multi-column pages in different places; check against both.
            text = "\n".join(subprocess.run(["pdftotext", *mode, str(path), "-"], capture_output=True, text=True).stdout
                             for mode in ([], ["-raw"]))
        else:
            rep.warn(f"{where}: pdftotext not installed, so quotes against {path.name} were not checked "
                     "(save the extracted text as a .txt capture instead)")
    else:
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix.lower() in (".html", ".htm", ".xml"):
            text = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", text)
            text = htmllib.unescape(re.sub(r"<[^>]+>", " ", text))
    _capture_cache[path] = norm_text(text) if text else None
    return _capture_cache[path]


def quote_found(quote: str, hay: str) -> bool:
    parts = [p for p in re.split(r"\.\.\.|\[…\]|\[\.\.\.\]", norm_text(quote)) if len(p.split()) >= 1 and p.strip(" .")]
    if not parts:
        return True
    hay_a = None
    for p in parts:
        p = p.strip()
        if p in hay:
            continue
        hay_a = hay_a if hay_a is not None else alnum(hay)
        if alnum(p) and alnum(p) in hay_a:
            continue
        return False
    return True


# ── paper.md ─────────────────────────────────────────────────────────────────

def parse_front_matter(text: str, rep: Report) -> tuple[dict, str]:
    meta: dict[str, str] = {}
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end == -1:
            rep.error("paper.md: front matter starts with --- but never closes")
            return meta, text
        for line in text[3:end].strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip().strip('"').strip("'")
        text = text[end + 4:]
    return meta, text.lstrip("\n")


def split_h1(body: str) -> list[tuple[str, str]]:
    """Split on top-level '# ' headings, ignoring anything inside code fences."""
    parts: list[tuple[str, list[str]]] = []
    fence = None
    preamble: list[str] = []
    for line in body.splitlines():
        m = re.match(r"^(```|~~~)", line)
        if m:
            fence = None if fence == m.group(1) else (fence or m.group(1))
        h = None if fence else re.match(r"^#\s+(.+?)\s*#*\s*$", line)
        if h:
            parts.append((h.group(1).strip(), []))
        elif parts:
            parts[-1][1].append(line)
        else:
            preamble.append(line)
    if "".join(preamble).strip():
        parts.insert(0, ("", preamble))
    return [(t, "\n".join(lines).strip()) for t, lines in parts]


def inline_svg(p: Path, alt: str) -> str:
    """Inline an SVG so the page's theme tokens reach it; strip anything active."""
    s = p.read_text(encoding="utf-8")
    s = re.sub(r"<\?xml[^>]*\?>|<!DOCTYPE[^>]*>|<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"(?is)<(script|foreignObject)\b.*?</\1>", "", s)
    s = re.sub(r"(?i)\son\w+\s*=\s*(\"[^\"]*\"|'[^']*')", "", s)
    s = re.sub(r"(?i)(href\s*=\s*[\"'])\s*(javascript:|https?:)[^\"']*", r"\1#", s)
    if alt and "aria-label" not in s[:400]:
        s = re.sub(r"<svg\b", f'<svg role="img" aria-label="{htmllib.escape(alt)}"', s, count=1)
    return " ".join(s.split())          # one line, so Markdown keeps it as a single HTML block


def embed_body_images(md: str, workdir: Path, rep: Report, where: str) -> str:
    def local(src: str) -> str | None:
        if src.startswith("data:"):
            return src
        if re.match(r"^[a-z]+://", src, re.I) or src.startswith("//"):
            rep.error(f"{where}: remote image {src} would be fetched when the paper is opened. "
                      "Save a copy under evidence/ if it is yours or freely licensed, otherwise describe it and link to it.")
            return None
        p = resolve(workdir, src, rep, f"{where}: image")
        if not p:
            return None
        if p.stat().st_size > IMG_WARN_BYTES:
            rep.warn(f"{where}: image {src} is {p.stat().st_size / 1e6:.1f} MB; downscale it to keep the paper light")
        return data_uri(p)

    def md_sub(m: re.Match) -> str:
        src = m.group(2)
        if src.lower().endswith(".svg") and not re.match(r"^[a-z]+:", src, re.I):
            p = resolve(workdir, src, rep, f"{where}: figure")
            return inline_svg(p, m.group(1)) if p else m.group(0)
        uri = local(src)
        return f"![{m.group(1)}]({uri}{m.group(3) or ''})" if uri else m.group(0)

    def html_sub(m: re.Match) -> str:
        uri = local(m.group(3))
        return f"{m.group(1)}{m.group(2)}{uri}{m.group(2)}" if uri else m.group(0)

    return HTML_IMG_RE.sub(html_sub, MD_IMG_RE.sub(md_sub, md))


def parse_paper(workdir: Path, rep: Report) -> dict:
    path = workdir / "paper.md"
    if not path.is_file():
        rep.error(f"missing {path}")
        return {}
    meta, body = parse_front_matter(path.read_text(encoding="utf-8"), rep)
    if not meta.get("title"):
        rep.error("paper.md: front matter needs a title")
    if FOOTNOTE_DEF_RE.search(strip_code(body)):
        rep.error("paper.md: found footnote definitions like '[^id]: ...'. Markers in the text are enough; "
                  "everything about a source lives in sources.json.")

    parts = split_h1(body)
    if parts and parts[0][0] == "":
        rep.error("paper.md: text before the first '# ' heading. Start with '# Research task'.")
        parts = parts[1:]

    out: dict = {"meta": meta, "sections": [], "further": ""}
    order = [FIXED.get(t.lower(), "section") for t, _ in parts]
    if order[:3] != ["task", "background", "overview"]:
        rep.error("paper.md: the first three top-level headings must be '# Research task', '# Background', '# Overview', in that order. "
                  f"Found: {[t for t, _ in parts[:3]]}")
    if "takeaways" not in order:
        rep.error("paper.md: missing '# Key takeaways'")
    for key in ("task", "background", "overview", "takeaways", "further"):
        if order.count(key) > 1:
            rep.error(f"paper.md: more than one '{key}' heading")
    if "takeaways" in order and order[order.index("takeaways") + 1:] not in ([], ["further"]):
        rep.error("paper.md: only '# Further research' may follow '# Key takeaways'")

    for (title, md), kind in zip(parts, order):
        where = f"paper.md § {title}"
        md = embed_body_images(md, workdir, rep, where)
        if not md.strip():
            rep.error(f"{where}: section is empty")
        if kind == "section":
            out["sections"].append({"title": title, "md": md})
        else:
            out[kind] = md

    n = len(out["sections"])
    if n < 2:
        rep.error(f"paper.md: the body needs at least two sections between Overview and Key takeaways (found {n})")
    elif n > 6:
        rep.warn(f"paper.md: {n} body sections is a lot for a short paper; merge related ones")
    return out


# ── sources.json ─────────────────────────────────────────────────────────────

def load_sources(workdir: Path, rep: Report) -> list[dict]:
    path = workdir / "sources.json"
    if not path.is_file():
        rep.error(f"missing {path}")
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        rep.error(f"sources.json is not valid JSON: {e}")
        return []
    if isinstance(raw, dict):
        raw = raw.get("sources", [])
    if not isinstance(raw, list):
        rep.error("sources.json must be a list of source entries")
        return []

    seen: set[str] = set()
    out: list[dict] = []
    for i, s in enumerate(raw):
        sid = str(s.get("id", "")).strip()
        where = f"sources.json [{sid or i}]"
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", sid):
            rep.error(f"{where}: needs an id made of letters, digits, '-', '_' or '.'")
            continue
        if sid in seen:
            rep.error(f"{where}: duplicate id")
            continue
        seen.add(sid)

        user = str(s.get("origin", "web")).lower() == "user"
        for field in ("title", "relevance"):
            if not str(s.get(field, "")).strip():
                rep.error(f"{where}: missing {field}")
        rel = str(s.get("relevance", "")).strip()
        if rel and len(rel.split()) < 6:
            rep.warn(f"{where}: relevance is very thin; say what this source establishes and how much weight it deserves")
        url = str(s.get("url") or "").strip()
        if url and not re.match(r"^https?://", url, re.I):
            rep.error(f"{where}: url must start with http:// or https:// (for a file with no web address, leave url out and set origin to \"user\")")
        if not url and not user:
            rep.error(f"{where}: needs a url the reader can follow (or origin \"user\" for material supplied with the request)")

        # Captures: the text of the source as read, used to check quotations. Not embedded.
        cap_refs = s.get("capture") or []
        cap_refs = [cap_refs] if isinstance(cap_refs, str) else list(cap_refs)
        captures: list[str] = []
        for ref in cap_refs:
            p = resolve(workdir, str(ref), rep, f"{where} capture")
            if p:
                t = read_capture(p, rep, where)
                if t:
                    captures.append(t)

        ev_in = s.get("evidence")
        if not isinstance(ev_in, list) or not ev_in:
            rep.error(f"{where}: needs at least one evidence item (the material actually taken from the source)")
            ev_in = []
        ev_out = []
        quotes: list[tuple[str, dict]] = []
        embedded = False
        for j, e in enumerate(ev_in):
            ew = f"{where} evidence[{j}]"
            t = e.get("type")
            if t not in EVIDENCE_TYPES:
                rep.error(f"{ew}: type must be one of {sorted(EVIDENCE_TYPES)}")
                continue
            item = {"type": t}
            for k in ("locator", "caption", "credit", "alt", "label", "translation", "lang"):
                if e.get(k):
                    item[k] = str(e[k])
            if e.get("url"):
                eu = str(e["url"]).strip()
                if re.match(r"^https?://", eu, re.I):
                    item["url"] = eu
                else:
                    rep.error(f"{ew}: url must start with http:// or https://")
            if t in ("quote", "note"):
                text = str(e.get("text", "")).strip()
                if not text:
                    rep.error(f"{ew}: empty text")
                    continue
                if t == "quote":
                    text = text.strip("\"“”")
                    quotes.append((ew, e))
                    n = len(text.split())
                    if not user and n > QUOTE_WARN_WORDS:
                        rep.warn(f"{ew}: {n}-word quotation from a published source. Keep the one phrase or sentence that carries "
                                 "the point and put the rest in a 'note' in your own words.")
                item["text"] = text
            elif t == "table":
                mdt = str(e.get("markdown", "")).strip()
                if "|" not in mdt:
                    rep.error(f"{ew}: table needs 'markdown' holding a pipe table")
                    continue
                item["markdown"] = mdt
            else:  # image / file
                ref = e.get("file") or e.get("src")
                if not ref:
                    rep.error(f"{ew}: needs 'file' (a path relative to the work folder)")
                    continue
                p = resolve(workdir, str(ref), rep, ew)
                if not p:
                    continue
                size = p.stat().st_size
                if t == "image":
                    mime = mimetypes.guess_type(p.name)[0] or ""
                    if not mime.startswith("image/"):
                        rep.error(f"{ew}: {ref} is not an image")
                        continue
                    if size > IMG_WARN_BYTES:
                        rep.warn(f"{ew}: image is {size / 1e6:.1f} MB; downscale it (about 1600 px wide is plenty)")
                    if not item.get("alt"):
                        rep.warn(f"{ew}: image has no alt text")
                    if not user and not item.get("credit"):
                        rep.warn(f"{ew}: image from a published source has no credit/licence line. Embed third-party images only when "
                                 "their licence allows it; otherwise replace this with a 'note' describing the image, and link to it.")
                else:
                    if size > FILE_MAX_BYTES:
                        rep.error(f"{ew}: {ref} is {size / 1e6:.1f} MB, too large to embed. Embed the relevant page as an image instead.")
                        continue
                    if not user:
                        rep.warn(f"{ew}: embedding a whole document from a published source. Link to it instead, unless the user supplied it.")
                    item["name"] = p.name
                    item["bytes"] = size
                    if user and not cap_refs and p.suffix.lower() in TEXT_CAPTURE_EXT:
                        cap = read_capture(p, rep, where)       # the user's own file doubles as the capture
                        if cap:
                            captures.append(cap)
                item["data"] = data_uri(p)
                embedded = True
            ev_out.append(item)

        published_quotes = [q for q in quotes if not user]
        if published_quotes and len(published_quotes) > 1:
            rep.warn(f"{where}: {len(published_quotes)} quotations from one published source. Keep the strongest one; "
                     "give the others as 'note' items with a locator.")
        # Check quotations against what was captured from the source.
        if quotes:
            if captures:
                hay = "\n".join(captures)
                for ew, e in quotes:
                    if e.get("checked") is True:
                        continue
                    if not quote_found(str(e.get("text", "")), hay):
                        rep.error(f"{ew}: quotation not found in the captured text of this source. Copy it again from the capture; "
                                  "if the capture's layout breaks the passage up (columns, a figure mid-sentence) and you have checked "
                                  "it by eye, add \"checked\": true to the item.")
            elif not user or not embedded:
                rep.warn(f"{where}: quotations not verified: no capture of the source text. Save what you read to captures/{sid}.txt "
                         "(or .html / .pdf) and point 'capture' at it.")
        if user and not url and not embedded and not s.get("found_at"):
            rep.warn(f"{where}: user-supplied source with no url and nothing embedded. Embed the relevant page/image or the file itself "
                     "so the reader can see the material, or say where it lives in 'found_at'.")

        entry = {"id": sid, "title": str(s.get("title", "")).strip(), "relevance": rel,
                 "evidence": ev_out, "origin": "user" if user else "web"}
        for k in ("author", "publisher", "date", "kind", "found_at", "accessed"):
            if s.get(k):
                entry[k] = str(s[k])
        if url:
            entry["url"] = url
        out.append(entry)
    return out


# ── cross-checks ─────────────────────────────────────────────────────────────

def cross_check(paper: dict, sources: list[dict], rep: Report) -> list[dict]:
    ids = {s["id"] for s in sources}
    reading_order = [("Research task", paper.get("task", "")), ("Background", paper.get("background", "")),
                     ("Overview", paper.get("overview", ""))]
    reading_order += [(s["title"], s["md"]) for s in paper.get("sections", [])]
    reading_order += [("Key takeaways", paper.get("takeaways", "")), ("Further research", paper.get("further", ""))]

    first_seen: list[str] = []
    for title, md in reading_order:
        for sid in CITE_RE.findall(strip_code(md)):
            if sid not in ids:
                rep.error(f"paper.md § {title}: marker [^{sid}] has no entry in sources.json")
            elif sid not in first_seen:
                first_seen.append(sid)

    for s in sources:
        if s["id"] not in first_seen:
            rep.error(f"sources.json [{s['id']}]: never cited in the paper. Cite it where it supports a claim, "
                      "or move it to Further research as a plain link and delete the entry.")

    if not CITE_RE.search(strip_code(paper.get("background", ""))):
        rep.warn("paper.md § Background: no citations. Context the reader has to take on trust weakens everything built on it.")
    for sec in paper.get("sections", []):
        text = strip_code(sec["md"])
        if not CITE_RE.search(text):
            rep.error(f"paper.md § {sec['title']}: body section has no citations")
            continue
        bare = []
        for para in re.split(r"\n\s*\n", FIGURE_RE.sub("", text)):
            p = para.strip()
            if not p or p.startswith(("#", "|", "!", "<", ">", ":")) or re.match(r"^([-*+]|\d+\.)\s", p):
                continue
            if len(p.split()) >= 30 and not CITE_RE.search(p):
                bare.append(" ".join(p.split()[:7]) + "…")
        if bare:
            rep.warn(f"paper.md § {sec['title']}: paragraph(s) with no citation: " + " | ".join(bare) +
                     "  (fine if they are your own reasoning from cited facts and worded that way; otherwise cite)")

    rank = {sid: i for i, sid in enumerate(first_seen)}
    return sorted(sources, key=lambda s: rank.get(s["id"], len(rank)))


# ── style ────────────────────────────────────────────────────────────────────

ANNOUNCE_RE = re.compile(
    r"\b(in this (?:white)?paper|this (?:white)?paper(?:'s)?\b|the present paper|"
    r"this section|the (?:next|following|previous|preceding) sections?|as (?:mentioned|noted|discussed|stated) (?:above|earlier|before)|"
    r"the body\b|we will (?:now )?(?:examine|explore|look|discuss|review|consider|show|see)|"
    r"it is (?:important|worth|interesting) (?:to note|noting)|in conclusion|needless to say)", re.I)
LABEL_RE = re.compile(r"(?m)^\s*(?:In scope|Out of scope|Scope|Purpose|Aim|Objective)s?\s*:")
FIRST_SINGULAR_RE = re.compile(r"(?<![\w.-])(?:I|I'm|I've|I'd|I'll|me|my|mine|myself)(?![\w-])")
ROMAN_CONTEXT_RE = re.compile(r"(?:Table|Phase|Type|Class|Part|Figure|Appendix|Level|Grade|Mark|Stage|Tier|Category|Chapter|Volume|Series|Gen)\s+$", re.I)
PASSIVE_RE = re.compile(
    r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?(?:\w+ed|known|shown|given|made|taken|seen|found|built|done|written|"
    r"held|run|set|put|drawn|kept|left|cut|paid|told|meant|chosen|driven|grown|thrown|begun|brought|bought|caught|sent|spent|"
    r"sold|said|read|led|fed|met|lost|won|hidden|broken|spoken|stolen|frozen|worn|torn|sworn)\b", re.I)


def prose_only(md: str) -> str:
    """The authors' own words: drop code, tables, figure media, quotations, images, markers and HTML."""
    t = strip_code(md)
    t = FIGURE_RE.sub("", t)
    t = "\n".join(l for l in t.splitlines() if not l.lstrip().startswith(("|", ">", "<", "!")))
    t = CITE_RE.sub("", t)
    t = re.sub(r"\"[^\"\n]{0,400}\"|“[^”\n]{0,400}”", "\"…\"", t)   # quoted words are someone else's
    return t


def sentences(text: str) -> list[str]:
    flat = re.sub(r"\s+", " ", text)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"“(])", flat) if len(s.split()) >= 4]


def style_check(paper: dict, rep: Report) -> None:
    parts = [("Research task", paper.get("task", "")), ("Background", paper.get("background", "")),
             ("Overview", paper.get("overview", ""))]
    parts += [(s["title"], s["md"]) for s in paper.get("sections", [])]
    parts += [("Key takeaways", paper.get("takeaways", "")), ("Further research", paper.get("further", ""))]
    openings: dict[str, list[str]] = {}
    for title, md in parts:
        where = f"paper.md § {title}"
        text = prose_only(md)
        hits = sorted({m.group(0).lower() for m in ANNOUNCE_RE.finditer(text)})
        if hits:
            rep.warn(f"{where}: narrates the document instead of saying the thing: {', '.join(repr(h) for h in hits)}")
        if LABEL_RE.search(text):
            rep.warn(f"{where}: label-style line ('Scope:' etc.); write it as a sentence")
        singular = [m for m in FIRST_SINGULAR_RE.finditer(text)
                    if not ROMAN_CONTEXT_RE.search(text[max(0, m.start() - 14):m.start()])]
        if singular:
            ctx = text[max(0, singular[0].start() - 30):singular[0].end() + 30].replace("\n", " ")
            rep.warn(f"{where}: first person singular ({len(singular)}×, e.g. …{ctx.strip()}…); the authors speak as 'we'")
        sents = [s for s in sentences(text) if not re.match(r"^([-*+]|\d+\.)\s", s)]
        passive = [s for s in sents if PASSIVE_RE.search(s)]
        if len(passive) >= 3 and len(passive) / max(1, len(sents)) > 0.2:
            eg = " | ".join(" ".join(s.split()[:9]) + "…" for s in passive[:3])
            rep.warn(f"{where}: {len(passive)} of {len(sents)} sentences are passive; name who does what. e.g. {eg}")
        for para in re.split(r"\n\s*\n", text):
            words = re.findall(r"[A-Za-z']+", para.strip())
            if len(words) >= 8 and not re.match(r"^\s*([-*+]|\d+\.)\s", para):
                openings.setdefault(" ".join(words[:2]).lower(), []).append(title)
    # Visuals: comparisons and number-heavy passages should be shown, not only told.
    def visuals(md: str) -> int:
        return len(re.findall(r"(?m)^:::\s*figure|<svg\b|!\[[^\]]*\]\(|^\s*\|?\s*:?-{3,}", strip_code(md)))
    COMPARE_RE = re.compile(r"\b(versus|vs\.?|compared (?:with|to)|whereas|unlike|by contrast|in contrast|instead of|"
                            r"rather than|differs?|difference|trade-?offs?|alternatives?)\b", re.I)
    NUM_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s?(?:%|°C|°F|[kMG]?Hz|[mµk]?[AVW]|ms|µs|ns|s|min|h|kg|g|mm|cm|m|dB|Ω|x|×)(?![\w])")
    body = paper.get("sections", [])
    if body and not any(visuals(s["md"]) for s in body):
        rep.warn("paper.md: no figures or tables in the body. Where the paper compares processes or options, or leans on "
                 "numbers, show it: a compare or sequence diagram, a chart, or a table (scripts/figures.py).")
    for sec in body:
        text = prose_only(sec["md"])
        if visuals(sec["md"]):
            continue
        n_cmp, n_num = len(COMPARE_RE.findall(text)), len(NUM_RE.findall(text))
        if n_cmp >= 3:
            rep.warn(f"paper.md § {sec['title']}: compares things ({n_cmp} comparison words) with no figure or table; "
                     "a side-by-side (figures.py compare), a chart or a table would let the reader see the difference")
        elif n_num >= 8:
            rep.warn(f"paper.md § {sec['title']}: {n_num} figures with units in the prose and no table or chart to hold them")

    repeats = {k: v for k, v in openings.items() if len(v) >= 3}
    for k, v in repeats.items():
        rep.warn(f"paper.md: {len(v)} paragraphs open with '{k}…' ({', '.join(dict.fromkeys(v))}); vary the openings")


# ── output ───────────────────────────────────────────────────────────────────

def render(fields: dict[str, str]) -> str:
    """Single pass over the template, so text from the paper can never be read as a placeholder."""
    tpl = (ASSETS / "template.html").read_text(encoding="utf-8")
    return re.sub(r"__(TITLE|LANG|THEME_NAME|DATA|MARKED|APP)__|/\*__(FONTS|THEME|OVERRIDES|BASE)__\*/",
                  lambda m: fields[m.group(1) or m.group(2)], tpl)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workdir", type=Path, nargs="?")
    ap.add_argument("-o", "--output", type=Path, help="output .html (default: <workdir>/<slug-of-title>.html)")
    ap.add_argument("--theme", help=f"theme pack (default: front matter 'theme', else {DEFAULT_THEME})")
    ap.add_argument("--check", action="store_true", help="validate only; write nothing")
    ap.add_argument("--list-themes", action="store_true", help="list available theme packs and exit")
    args = ap.parse_args()

    if args.list_themes:
        for t in list_themes():
            print(f"{t['dir'].name:12} {t.get('description', '')}")
        return 0
    if not args.workdir:
        ap.error("workdir is required")

    rep = Report()
    workdir = args.workdir.resolve()
    paper = parse_paper(workdir, rep)
    sources = load_sources(workdir, rep)
    if paper and sources:
        sources = cross_check(paper, sources, rep)
    if paper:
        style_check(paper, rep)

    meta = paper.get("meta", {}) if paper else {}
    theme_name, font_css, theme_css = load_theme(args.theme or meta.get("theme") or DEFAULT_THEME, rep)
    overrides = accent_overrides(meta, rep)

    counts: list[tuple[str, int]] = []
    if paper:
        for label, key in (("Research task", "task"), ("Background", "background"), ("Overview", "overview")):
            counts.append((label, word_count(paper.get(key, ""))))
        counts += [(f"§{i + 1:02d} {s['title'][:48]}", word_count(s["md"])) for i, s in enumerate(paper.get("sections", []))]
        counts += [("Key takeaways", word_count(paper.get("takeaways", ""))), ("Further research", word_count(paper.get("further", "")))]
    words = sum(c for _, c in counts)
    try:
        target = int(meta.get("target_words", DEFAULT_TARGET_WORDS))
    except ValueError:
        rep.error("paper.md: target_words must be a number")
        target = DEFAULT_TARGET_WORDS
    if words > target * 1.1:
        rep.warn(f"paper is {words} prose words against a target of {target}. Cut the longest sections (see counts above), "
                 "or set target_words in the front matter if the user asked for a longer paper.")
    elif paper and words < WORDS_LOW and not rep.errors:
        rep.warn(f"paper is only {words} words; check that each section actually develops its point")

    if counts:
        print("Prose words by part (tables and figures excluded):")
        for label, c in counts:
            if c:
                print(f"  {c:5d}  {label}")
        print(f"  {words:5d}  total (target {target})\n")
    for w in rep.warnings:
        print(f"WARNING  {w}")
    for e in rep.errors:
        print(f"ERROR    {e}")
    if rep.errors:
        print(f"\n{len(rep.errors)} error(s), {len(rep.warnings)} warning(s). Nothing written.")
        return 1
    if args.check:
        print(f"\nOK: {words} words, {len(paper['sections'])} body sections, {len(sources)} sources, theme {theme_name}, "
              f"{len(rep.warnings)} warning(s).")
        return 0

    data = {
        "meta": {k: meta[k] for k in ("title", "subtitle", "date", "author", "kicker") if meta.get(k)},
        "task": paper["task"], "background": paper["background"], "overview": paper["overview"],
        "sections": paper["sections"], "takeaways": paper["takeaways"], "further": paper.get("further", ""),
        "sources": sources,
        "stats": {"words": words, "minutes": max(1, round(words / 230))},
    }
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    html = render({
        "TITLE": esc(meta.get("title", "White paper")),
        "LANG": esc(meta.get("lang", "en")),
        "THEME_NAME": esc(theme_name),
        "FONTS": font_css,
        "THEME": theme_css,
        "OVERRIDES": overrides,
        "BASE": (ASSETS / "base.css").read_text(encoding="utf-8"),
        "MARKED": (ASSETS / "vendor" / "marked.umd.js").read_text(encoding="utf-8").replace("</script", "<\\/script"),
        "APP": (ASSETS / "app.js").read_text(encoding="utf-8").replace("</script", "<\\/script"),
        "DATA": payload,
    })

    slug = re.sub(r"[^a-z0-9]+", "-", meta.get("title", "whitepaper").lower()).strip("-")[:60] or "whitepaper"
    out = args.output or (workdir / f"{slug}.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    size = out.stat().st_size
    if size > TOTAL_WARN_BYTES:
        print(f"WARNING  output is {size / 1e6:.1f} MB; downscale images or drop embedded files")
    print(f"\nWrote {out}  ({size / 1024:.0f} KB)")
    print(f"{words} words · {len(paper['sections'])} body sections · {len(sources)} sources · theme {theme_name} · "
          f"{len(rep.warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
