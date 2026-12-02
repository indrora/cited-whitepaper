#!/usr/bin/env python3
"""Draw a theme-aware figure (SVG) from a small JSON spec.

    python figures.py spec.json -o evidence/figure.svg

The SVG uses the page's colour and font tokens, so once the build inlines it, it follows the
theme and switches with light/dark. Opened on its own it falls back to neutral colours.

Spec types (full reference: references/visuals.md):

  line      numbers over time or against a variable; optional limit lines and shaded bands
  bar       magnitudes across a handful of items; horizontal by default, 1-3 series
  compare   two processes side by side, step by step; shared steps span both lanes,
            steps that differ are marked
  sequence  messages between 2-4 parties over time (protocols, handshakes, workflows)

Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

W = 660                     # matches the paper's text measure
FONT = 12                   # px
CHAR = 0.56 * FONT          # average glyph width estimate for IBM Plex Sans

STYLE = """<style>
.cwp-fig{font-family:var(--font-body,"IBM Plex Sans",Arial,sans-serif)}
.cwp-fig text{fill:var(--ink,#1B1D21);font-size:12px}
.cwp-fig .mute{fill:var(--mute,#5F646D)}
.cwp-fig .small{font-size:11px}
.cwp-fig .strong{font-weight:600}
.cwp-fig .axis{stroke:var(--rule,#D3D6DB);fill:none}
.cwp-fig .grid{stroke:var(--rule-2,#E8EAED);fill:none}
.cwp-fig .s1{stroke:var(--accent,#1F4B7A);fill:none}
.cwp-fig .s2{stroke:var(--ink,#1B1D21);fill:none}
.cwp-fig .s3{stroke:var(--mute,#5F646D);fill:none}
.cwp-fig .f1{fill:var(--accent,#1F4B7A)}
.cwp-fig .f2{fill:var(--ink,#1B1D21)}
.cwp-fig .f3{fill:var(--mute,#5F646D)}
.cwp-fig .limit{stroke:var(--accent,#1F4B7A);stroke-dasharray:6 4;fill:none}
.cwp-fig .band{fill:var(--mark,#DCE8F5)}
.cwp-fig .box{fill:var(--surface,#F5F6F7);stroke:var(--rule,#D3D6DB)}
.cwp-fig .box.diff{stroke:var(--accent,#1F4B7A);stroke-width:1.5}
.cwp-fig .box.shared{fill:none;stroke:var(--rule,#D3D6DB);stroke-dasharray:3 3}
.cwp-fig .life{stroke:var(--rule,#D3D6DB);stroke-dasharray:2 4}
.cwp-fig .msg{stroke:var(--ink,#1B1D21);fill:none}
.cwp-fig .msg.reply{stroke-dasharray:5 4}
.cwp-fig .msg.accent{stroke:var(--accent,#1F4B7A)}
.cwp-fig .head{fill:var(--ink,#1B1D21)}
.cwp-fig .head.accent{fill:var(--accent,#1F4B7A)}
.cwp-fig .accentfill{fill:var(--accent,#1F4B7A)}
</style>"""

SERIES_STYLE = [("s1", "f1", ""), ("s2", "f2", "6 4"), ("s3", "f3", "2 3")]


def t(x, y, s, cls="", anchor="start", extra=""):
    c = f' class="{cls}"' if cls else ""
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:.1f}" y="{y:.1f}"{c}{a}{extra}>{escape(str(s))}</text>'


UNIT_RE = re.compile(r"^(?:[kMGmµun]?(?:V|A|W|Hz|s|Ω|F|H|B|b|bps)|%|°C|°F|ms|µs|ns|min|h|dB|mm|cm|m|kg|g|x|×)[.,;:)]*$")


def _tokens(text: str) -> list[str]:
    """Words, with signs and units glued to their numbers so a value never splits across lines."""
    out: list[str] = []
    for w in str(text).split():
        if out and (out[-1] in ("≤", "≥", "±", "<", ">", "~", "≈") or
                    (UNIT_RE.match(w) and re.search(r"\d[\d.,–-]*$", out[-1]))):
            out[-1] += "\u00a0" + w
        else:
            out.append(w)
    return out


def wrap(text: str, width_px: float, size: float = FONT) -> list[str]:
    per = max(6, int(width_px / (CHAR * size / FONT)))
    lines, cur = [], ""
    for w in _tokens(text):
        if cur and len(cur) + 1 + len(w) > per:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines or [""]


def nice_ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    if hi == lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    start = math.floor(lo / step) * step
    ticks, v = [], start
    while v <= hi + step * 0.001:
        ticks.append(round(v, 10))
        v += step
    return ticks


def fmt(v: float) -> str:
    return f"{v:g}" if abs(v) < 1e5 else f"{v:.3g}"


def svg(height: float, body: list[str], spec: dict, uid: str) -> str:
    label = spec.get("alt") or spec.get("title") or "Figure"
    return (f'<svg class="cwp-fig" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height:.0f}" width="{W}" '
            f'height="{height:.0f}" role="img" aria-label="{escape(label, {chr(34): "&quot;"})}" data-fig="{uid}">'
            f"{STYLE}{''.join(body)}</svg>")


def legend(series: list[dict], x: float, y: float, kind: str) -> tuple[list[str], float]:
    if len(series) < 2:
        return [], 0
    out, cx = [], x
    for i, s in enumerate(series):
        sc, fc, dash = SERIES_STYLE[i % 3]
        if kind == "line":
            d = f' stroke-dasharray="{dash}"' if dash else ""
            out.append(f'<line x1="{cx}" y1="{y - 4}" x2="{cx + 22}" y2="{y - 4}" class="{sc}" stroke-width="2"{d}/>')
            cx += 28
        else:
            out.append(f'<rect x="{cx}" y="{y - 10}" width="12" height="10" class="{fc}"/>')
            cx += 18
        out.append(t(cx, y, s.get("name", f"Series {i + 1}"), "mute small"))
        cx += len(str(s.get("name", ""))) * CHAR + 22
    return out, 22


# ── line ─────────────────────────────────────────────────────────────────────

def line(spec: dict, uid: str) -> str:
    series = spec["series"]
    xs = [p[0] for s in series for p in s["points"]]
    ys = [p[1] for s in series for p in s["points"]]
    ys += [h["y"] for h in spec.get("hlines", [])]
    xs += [v for b in spec.get("vbands", []) for v in (b["x0"], b["x1"])]
    ylo = spec.get("y_min", min(ys)); yhi = spec.get("y_max", max(ys))
    pad = (yhi - ylo) * 0.06 or 1
    yticks = nice_ticks(ylo - (0 if "y_min" in spec else pad), yhi + (0 if "y_max" in spec else pad))
    xticks = nice_ticks(spec.get("x_min", min(xs)), spec.get("x_max", max(xs)), 6)
    x0v, x1v, y0v, y1v = xticks[0], xticks[-1], yticks[0], yticks[-1]
    leg, lh = legend(series, 56, 16, "line")
    top = 14 + lh
    L, R, B = 56, W - 16, top + spec.get("height", 240)
    X = lambda v: L + (v - x0v) / (x1v - x0v) * (R - L)
    Y = lambda v: B - (v - y0v) / (y1v - y0v) * (B - top)
    out = leg[:]
    for b in spec.get("vbands", []):
        out.append(f'<rect x="{X(b["x0"]):.1f}" y="{top}" width="{X(b["x1"]) - X(b["x0"]):.1f}" height="{B - top}" class="band"/>')
        if b.get("label"):
            out.append(t((X(b["x0"]) + X(b["x1"])) / 2, B - 8, b["label"], "mute small strong", "middle"))
    for v in yticks:
        out.append(f'<line x1="{L}" y1="{Y(v):.1f}" x2="{R}" y2="{Y(v):.1f}" class="grid"/>')
        out.append(t(L - 8, Y(v) + 4, fmt(v), "mute small", "end"))
    for v in xticks:
        out.append(t(X(v), B + 17, fmt(v), "mute small", "middle"))
    out.append(f'<line x1="{L}" y1="{B}" x2="{R}" y2="{B}" class="axis"/>')
    for h in spec.get("hlines", []):
        out.append(f'<line x1="{L}" y1="{Y(h["y"]):.1f}" x2="{R}" y2="{Y(h["y"]):.1f}" class="limit" stroke-width="1.5"/>')
        if h.get("label"):
            out.append(t(R - 4, Y(h["y"]) - 6, h["label"], "small strong", "end"))
    for i, s in enumerate(series):
        sc, fc, dash = SERIES_STYLE[i % 3]
        d = f' stroke-dasharray="{dash}"' if dash else ""
        pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in s["points"])
        out.append(f'<polyline points="{pts}" class="{sc}" stroke-width="2" stroke-linejoin="round"{d}/>')
        if s.get("markers"):
            out += [f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="3" class="{fc}"/>' for x, y in s["points"]]
        if s.get("label_end", len(series) > 1):
            lx, ly = s["points"][-1]
            out.append(t(min(X(lx) + 6, R - 2), Y(ly) - 6, s.get("name", ""), "small", "end" if X(lx) > R - 60 else "start"))
    for p in spec.get("annotations", []):
        out.append(f'<circle cx="{X(p["x"]):.1f}" cy="{Y(p["y"]):.1f}" r="3.5" class="f1"/>')
        out.append(t(X(p["x"]) + (-8 if p.get("left") else 8), Y(p["y"]) - 8, p["text"], "small", "end" if p.get("left") else "start"))
    if spec.get("x_label"):
        out.append(t((L + R) / 2, B + 36, spec["x_label"], "mute small", "middle"))
    if spec.get("y_label"):
        out.append(t(14, (top + B) / 2, spec["y_label"], "mute small", "middle", f' transform="rotate(-90 14 {(top + B) / 2:.1f})"'))
    return svg(B + (44 if spec.get("x_label") else 26), out, spec, uid)


# ── bar ──────────────────────────────────────────────────────────────────────

def bar(spec: dict, uid: str) -> str:
    cats, series = spec["categories"], spec["series"]
    unit = spec.get("unit", "")
    vals = [v for s in series for v in s["values"] if v is not None]
    lo = min(0, min(vals)); hi = max(0, max(vals))
    ticks = nice_ticks(lo, hi, 5)
    lh = 22 if len(series) > 1 else 0
    label_w = min(220, max(len(str(c)) for c in cats) * CHAR + 12)
    L, R = label_w, W - 56
    X = lambda v: L + (v - ticks[0]) / (ticks[-1] - ticks[0]) * (R - L)
    bar_h, gap = 14, 4
    group = len(series) * (bar_h + gap) + 14
    top = 10 + lh
    out = []
    lx = L
    if len(series) > 1:
        for i, s in enumerate(series):
            out.append(f'<rect x="{lx}" y="{6}" width="12" height="10" class="{SERIES_STYLE[i % 3][1]}"/>')
            out.append(t(lx + 18, 15, s.get("name", ""), "mute small"))
            lx += 18 + len(str(s.get("name", ""))) * CHAR + 22
    B = top + group * len(cats)
    for v in ticks:
        out.append(f'<line x1="{X(v):.1f}" y1="{top - 4}" x2="{X(v):.1f}" y2="{B}" class="grid"/>')
        out.append(t(X(v), B + 16, fmt(v) + unit, "mute small", "middle"))
    out.append(f'<line x1="{X(0):.1f}" y1="{top - 4}" x2="{X(0):.1f}" y2="{B}" class="axis"/>')
    for ci, c in enumerate(cats):
        gy = top + ci * group
        out.append(t(L - 10, gy + (len(series) * (bar_h + gap)) / 2 + 2, c, "", "end"))
        for si, s in enumerate(series):
            v = s["values"][ci]
            y = gy + si * (bar_h + gap)
            if v is None:
                out.append(t(X(0) + 6, y + bar_h - 3, "n/a", "mute small"))
                continue
            x_a, x_b = sorted((X(0), X(v)))
            out.append(f'<rect x="{x_a:.1f}" y="{y}" width="{max(1, x_b - x_a):.1f}" height="{bar_h}" class="{SERIES_STYLE[si % 3][1]}"/>')
            out.append(t(x_b + 6 if v >= 0 else x_a - 6, y + bar_h - 3, fmt(v) + unit, "small", "start" if v >= 0 else "end"))
    if spec.get("x_label"):
        out.append(t((L + R) / 2, B + 34, spec["x_label"], "mute small", "middle"))
    return svg(B + (42 if spec.get("x_label") else 24), out, spec, uid)


# ── compare ──────────────────────────────────────────────────────────────────

def _cell(c):
    if c is None:
        return None
    return {"text": c} if isinstance(c, str) else dict(c)


def compare(spec: dict, uid: str) -> str:
    """Two processes as parallel step-by-step flows, stages aligned across the lanes."""
    lanes = spec["lanes"]
    if len(lanes) != 2:
        raise SystemExit("compare: give exactly two lanes")
    stages = spec.get("stages") or spec.get("rows")
    focus = set(spec.get("highlight", []))                 # actors whose steps are the point (e.g. your firmware)
    has_labels = any(st.get("label") for st in stages)
    LW = 92 if has_labels else 0
    gap = 26
    colw = (W - LW - gap) / 2
    xs = [LW, LW + colw + gap]
    cx = [x + colw / 2 for x in xs]
    lh = 15
    out = [f'<defs><marker id="fa{uid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
           f'<path d="M0,0 L10,5 L0,10 z" class="head"/></marker></defs>']
    for i, name in enumerate(lanes):
        out.append(t(xs[i] + 2, 16, name, "strong"))
        out.append(f'<line x1="{xs[i]}" y1="24" x2="{xs[i] + colw}" y2="24" class="s2" stroke-width="1.5"/>')
    y = 40
    prev_bottom = [None, None]
    num = [0, 0]

    def badge(x, yy, n, hot):
        return (f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="9" class="{"f1" if hot else "f2"}"/>'
                f'<text x="{x:.1f}" y="{yy + 4:.1f}" text-anchor="middle" class="small strong" style="fill:var(--bg,#fff)">{n}</text>')

    def arrow(i, y_to, dashed=False, label=None):
        if prev_bottom[i] is None:
            return []
        d = ' stroke-dasharray="3 3"' if dashed else ""
        r = [f'<line x1="{cx[i]:.1f}" y1="{prev_bottom[i]:.1f}" x2="{cx[i]:.1f}" y2="{y_to - 2:.1f}" class="s3" stroke-width="1.3"{d} marker-end="url(#fa{uid})"/>']
        if label:
            r.append(t(cx[i] + 8, (prev_bottom[i] + y_to) / 2 + 4, label, "mute small"))
        return r

    for st in stages:
        shared = st.get("same") or (st.get("cells") is not None and len(st["cells"]) == 1)
        gap_y = 30 if any(c and (_cell(c) or {}).get("time") for c in (st.get("cells") or [])) or st.get("time") else 22
        y += gap_y if prev_bottom[0] is not None else 0
        if shared:
            c = _cell(st.get("cells", [None])[0]) if st.get("cells") else {"text": st.get("text", ""), "actor": st.get("actor")}
            c = c or {"text": st.get("text", "")}
            lines = wrap(c["text"], W - LW - 120)
            tagged = bool(c.get("actor"))
            h = max(len(lines) * lh + (28 if tagged else 16), 34)
            for i in (0, 1):
                out += arrow(i, y, label=st.get("time") if i == 0 else None)
            out.append(f'<rect x="{LW}" y="{y}" width="{W - LW}" height="{h}" rx="3" class="box shared"/>')
            tx = LW + 30
            ty = y + 18
            if tagged:
                out.append(t(tx, ty, c["actor"].upper(), "mute small strong", "start", ' letter-spacing="0.06em"'))
                ty += 15
            out += [t(tx, ty + k * lh, ln) for k, ln in enumerate(lines)]
            num = [num[0] + 1, num[1] + 1]
            out.append(badge(LW + 14, y + 14, num[0], False))
            if num[1] != num[0]:
                out.append(badge(W - 14, y + 14, num[1], False))
            prev_bottom = [y + h, y + h]
        else:
            cells = [_cell(c) for c in st["cells"]]
            wrapped = [wrap(c["text"], colw - 46) if c else [] for c in cells]
            h = max(34, max((len(w) * lh + (28 if c and c.get("actor") else 16)) for w, c in zip(wrapped, cells)))
            for i, (c, w) in enumerate(zip(cells, wrapped)):
                if c is None:
                    out += arrow(i, y + h + 2, dashed=True)
                    out.append(t(cx[i] + 8, y + h / 2 + 4, "no such step", "mute small"))
                    prev_bottom[i] = y + h + 2 if prev_bottom[i] is not None else None
                    continue
                out += arrow(i, y, label=c.get("time"))
                hot = c.get("actor") in focus or c.get("highlight")
                out.append(f'<rect x="{xs[i]}" y="{y}" width="{colw}" height="{h}" rx="3" class="box{" diff" if hot else ""}"/>')
                num[i] += 1
                out.append(badge(xs[i] + 14, y + 14, num[i], hot))
                ty = y + 18
                if c.get("actor"):
                    out.append(t(xs[i] + 30, ty, c["actor"].upper(), ("small strong" if hot else "mute small strong"), "start",
                                 ' letter-spacing="0.06em"' + (' style="fill:var(--accent,#1F4B7A)"' if hot else "")))
                    ty += 15
                out += [t(xs[i] + 30, ty + k * lh, ln) for k, ln in enumerate(w)]
                prev_bottom[i] = y + h
        if st.get("label"):
            out += [t(0, y + 18 + k * lh, ln, "mute small strong") for k, ln in enumerate(wrap(st["label"], LW - 10, 11))]
        y += h
    if focus and spec.get("legend", True):
        y += 18
        out.append(f'<rect x="{LW}" y="{y}" width="14" height="10" rx="2" class="box diff"/>')
        out.append(t(LW + 20, y + 9, spec.get("highlight_label", "steps done by " + ", ".join(sorted(focus))), "mute small"))
        out.append(f'<rect x="{LW + 300}" y="{y}" width="14" height="10" rx="2" class="box shared"/>')
        out.append(t(LW + 320, y + 9, "same in both", "mute small"))
        y += 12
    return svg(y + 8, out, spec, uid)


# ── sequence ─────────────────────────────────────────────────────────────────

def sequence(spec: dict, uid: str) -> str:
    """Messages between 2-4 parties over time, with optional side notes and a signal track."""
    actors = [a if isinstance(a, dict) else {"name": a} for a in spec["actors"]]
    names = [a["name"] for a in actors]
    n = len(actors)
    if not 2 <= n <= 4:
        raise SystemExit("sequence: 2 to 4 actors")
    steps = spec["steps"]
    track = spec.get("track")
    has_left = any(s.get("left") for s in steps)
    has_right = any(s.get("right") for s in steps)
    has_time = any(s.get("time") for s in steps)
    TW = 84 if track else 0
    LM = 128 if has_left else 60
    RM = (146 if (has_right or has_time) else 60) + TW
    xs = [LM + i * (W - LM - RM) / (n - 1) for i in range(n)]
    pos = dict(zip(names, xs))
    out = []
    head = f"ah{uid}"
    out.append(f'<defs><marker id="{head}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
               f'<path d="M0,0 L10,5 L0,10 z" class="head"/></marker>'
               f'<marker id="{head}a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
               f'<path d="M0,0 L10,5 L0,10 z" class="head accent"/></marker></defs>')
    top_h = 42 if any(a.get("sub") for a in actors) else 28
    for a in actors:
        sub = a.get("sub", "")
        bw = max(92, len(a["name"]) * CHAR + 24, len(sub) * CHAR * 0.85 + 16)
        out.append(f'<rect x="{pos[a["name"]] - bw / 2:.1f}" y="4" width="{bw:.1f}" height="{top_h}" rx="3" class="box"/>')
        out.append(t(pos[a["name"]], 21, a["name"], "strong", "middle"))
        if sub:
            out.append(t(pos[a["name"]], 36, sub, "mute small", "middle"))
    y = top_h + 30
    body = []
    rows = []                                   # (y_top, y_bottom, step) for the track
    side_w_l, side_w_r = LM - 22, RM - TW - 22
    for s in steps:
        y_top = y - 14
        if "note" in s:
            over = s.get("over", names)
            xa, xb = min(pos[o] for o in over), max(pos[o] for o in over)
            w = max(150, xb - xa + 60)
            w = min(w, xs[-1] - xs[0] + 100)
            lines = wrap(s["note"], w - 16, 11)
            h = len(lines) * 14 + 10
            c = min(max((xa + xb) / 2, xs[0] - 50 + w / 2), xs[-1] + 50 - w / 2)
            body.append(f'<rect x="{c - w / 2:.1f}" y="{y - 6}" width="{w:.1f}" height="{h}" rx="3" class="band"/>')
            body += [t(c, y + 8 + k * 14, ln, "small", "middle") for k, ln in enumerate(lines)]
            y += h + 14
        else:
            a, b = pos[s["from"]], pos[s["to"]]
            cls = "msg" + (" reply" if s.get("reply") else "") + (" accent" if s.get("accent") else "")
            mk = f"{head}a" if s.get("accent") else head
            lines = wrap(s.get("label", ""), abs(b - a) - 12, 11)
            body += [t((a + b) / 2, y + k * 14, ln, "small" + (" strong" if (s.get("accent") or not s.get("reply")) else " mute"), "middle")
                     for k, ln in enumerate(lines)]
            y += (len(lines) - 1) * 14 + 7
            body.append(f'<line x1="{a:.1f}" y1="{y}" x2="{b + (-3 if b > a else 3):.1f}" y2="{y}" class="{cls}" stroke-width="1.6" marker-end="url(#{mk})"/>')
            side_lines = 0
            if s.get("left"):
                ls = wrap(s["left"], side_w_l, 11)
                body += [t(xs[0] - 14, y - 6 + k * 13, ln, "mute small", "end") for k, ln in enumerate(ls)]
                side_lines = max(side_lines, len(ls))
            right = s.get("right") or s.get("time")
            if right:
                ls = wrap(right, side_w_r, 11)
                body += [t(xs[-1] + 14, y - 6 + k * 13, ln, "mute small" + (" accentfill" if s.get("accent") else "")) for k, ln in enumerate(ls)]
                side_lines = max(side_lines, len(ls))
            y += 30 + max(0, side_lines - 2) * 13
        rows.append((y_top, y - 14, s))
    for xa in xs:
        out.append(f'<line x1="{xa:.1f}" y1="{4 + top_h}" x2="{xa:.1f}" y2="{y - 10}" class="life"/>')
    if track:
        lo, hi = track.get("min", 0), track.get("max")
        vals = [s.get("track") for s in steps]
        known = [v for v in vals if v is not None]
        hi = hi if hi is not None else max(known)
        x0, x1 = W - TW + 16, W - 22
        X = lambda v: x0 + (v - lo) / ((hi - lo) or 1) * (x1 - x0)
        body.append(t((x0 + x1) / 2, 18, track.get("name", "Signal"), "strong", "middle"))
        for tk in track.get("ticks", [lo, hi]):
            body.append(f'<line x1="{X(tk):.1f}" y1="{top_h - 2}" x2="{X(tk):.1f}" y2="{y - 10}" class="grid"/>')
            body.append(t(X(tk), top_h - 6, f'{fmt(tk)}{track.get("unit", "")}', "mute small", "middle"))
        cur = track.get("start", known[0] if known else lo)
        pts = [(X(cur), top_h + 6)]
        for (yt, yb, s), v in zip(rows, vals):
            if v is None:
                continue
            if s.get("ramp"):
                pts += [(X(cur), yt), (X(v), yb)]
            else:
                pts += [(X(cur), yt), (X(v), yt)]
            cur = v
        pts.append((X(cur), y - 10))
        body.append(f'<polyline points="{" ".join(f"{px:.1f},{py:.1f}" for px, py in pts)}" class="s1" stroke-width="2.2" stroke-linejoin="round"/>')
        for (yt, yb, s) in rows:
            if s.get("track_note"):
                body.append(t(x0 - 4, (yt + yb) / 2 + 4, s["track_note"], "mute small", "end"))
    lg = spec.get("legend")
    if lg:
        y += 6
        lx = 0
        items = [("accent", f"{head}a", "msg accent"), ("message", head, "msg"), ("reply", head, "msg reply")]
        for key, mk, cls in items:
            if key in lg:
                out.append(f'<line x1="{lx}" y1="{y}" x2="{lx + 30}" y2="{y}" class="{cls}" stroke-width="1.6" marker-end="url(#{mk})"/>')
                out.append(t(lx + 38, y + 4, lg[key], "mute small"))
                lx += 38 + len(lg[key]) * CHAR * 0.92 + 26
        y += 16
    return svg(y, out + body, spec, uid)


KINDS = {"line": line, "bar": bar, "compare": compare, "sequence": sequence}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path, help="JSON spec (see references/visuals.md)")
    ap.add_argument("-o", "--output", type=Path, help="output .svg (default: spec name with .svg)")
    a = ap.parse_args()
    spec = json.loads(a.spec.read_text(encoding="utf-8"))
    kind = spec.get("type")
    if kind not in KINDS:
        print(f"type must be one of {sorted(KINDS)}")
        return 1
    uid = hashlib.sha1(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:8]
    out = a.output or a.spec.with_suffix(".svg")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(KINDS[kind](spec, uid), encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
