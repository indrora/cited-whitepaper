# Figures with figures.py

```bash
python $CWP/scripts/figures.py spec.json -o evidence/name.svg
```

Each spec is a small JSON file. The output is an SVG sized to the paper's text column that
uses the page's theme tokens, so it follows the theme and light/dark once inlined. Put it in a
figure block and cite the data in the caption:

```markdown
:::figure
![Short alt text](evidence/name.svg)

What the figure shows and where its numbers come from [^source-id].
:::
```

Every spec accepts `alt` (read aloud by screen readers; say what the figure shows, not what it
is). Keep labels short: the figure is 660 px wide.

## compare: two processes side by side, step by step

The default for "A versus B" when A and B are ways of doing something. Each lane is a flow:
numbered steps joined by arrows, read top to bottom. Stages line up across the lanes, so the
reader can follow either route on its own or compare them stage by stage. Each step names who
does it; steps done by a `highlight` actor are outlined in the accent colour, which is how the
figure answers "what do I take on if I choose this route?". Shared stages span both lanes.

```json
{
  "type": "compare",
  "alt": "Firmware sink and standalone controller as step-by-step flows",
  "lanes": ["FUSB302B + MCU firmware", "Standalone controller"],
  "highlight": ["Your firmware"],
  "highlight_label": "steps your firmware has to perform",
  "stages": [
    {"label": "Attach", "same": true, "actor": "Source and sink", "text": "Sink presents Rd on CC; source applies 5 V"},
    {"label": "Choose", "cells": [
        {"actor": "Your firmware", "text": "Parses the PDO list and finds the 20 V entry"},
        {"actor": "Controller", "text": "Matches its stored PDO or VSET strap"}]},
    {"label": "Request", "cells": [
        {"actor": "Your firmware", "text": "Builds the Request; the PHY sends it", "time": "within tSenderResponse"},
        {"actor": "Controller", "text": "Sends the Request", "time": "within tSenderResponse"}]},
    {"label": "Log", "cells": [{"actor": "Your firmware", "text": "Writes the contract to flash"}, null]}
  ]
}
```

- `stages` in order. `label` (optional) names the stage in the left margin.
- Shared stage: `same: true` with `text` and optional `actor`.
- Per-lane stage: `cells: [a, b]`, each `{actor, text, time, highlight}` or a plain string;
  `null` means that route has no such step (the arrow runs past it, dashed).
- `time` prints beside the arrow leading into that step.
- `highlight`: actors whose steps are the point; `highlight: true` on a single cell also works.

Compare outcomes (numbers) with `bar` or a table instead; `compare` is for how things are done.

## sequence: exchanges between parties

```json
{
  "type": "sequence",
  "alt": "USB PD exchange from attach to 20 V, with VBUS alongside",
  "actors": [{"name": "Source", "sub": "charger, Rp on CC"}, {"name": "Sink", "sub": "your device"}],
  "track": {"name": "VBUS", "unit": " V", "min": 0, "max": 20, "ticks": [5, 20], "start": 5},
  "legend": {"accent": "the one message the sink composes", "message": "source message", "reply": "acknowledgement"},
  "steps": [
    {"from": "Source", "to": "Sink", "label": "Source_Capabilities", "left": "within 250 ms of 5 V"},
    {"from": "Sink", "to": "Source", "label": "GoodCRC", "reply": true, "right": "starts within 195 µs"},
    {"from": "Sink", "to": "Source", "label": "Request (20 V)", "accent": true, "right": "respond within 15 ms"},
    {"note": "Source ramps VBUS from 5 V to 20 V", "over": ["Source"], "track": 20, "ramp": true}
  ]
}
```

- 2–4 `actors`, as names or `{name, sub}` (a one-line subtitle under the name).
- Message steps: `from`, `to`, `label`; `reply` (dashed), `accent` (the step the paper is
  about); `left` and `right` put timing or behaviour notes beside the sender's and receiver's
  side (`time` is an alias for `right`).
- Notes: `note` text spanning the actors in `over`.
- `track` adds a signal column on the right (a voltage, a state, a buffer level) that moves in
  step with the messages: give a step a `track` value to change it there, with `ramp: true` to
  slope through that step instead of jumping; `track_note` labels it.
- `legend` keys: `accent`, `message`, `reply`; include only those you use.

To compare two protocols, draw two sequences with the same actors, one after the other, and
say in the second caption what changed. Values keep their units on one line automatically.

## line: values over time or against a variable

```json
{
  "type": "line",
  "alt": "Case temperature rising with each load step toward the 125 °C limit",
  "x_label": "time (min)", "y_label": "case temperature (°C)",
  "y_min": 20, "y_max": 130,
  "series": [
    {"name": "Measured", "points": [[0, 24], [5, 38], [10, 52]], "markers": false},
    {"name": "Model", "points": [[0, 24], [5, 40], [10, 55]]}
  ],
  "hlines": [{"y": 125, "label": "Junction limit 125 °C"}],
  "vbands": [{"x0": 15, "x1": 25, "label": "2.0 A"}],
  "annotations": [{"x": 25, "y": 96.5, "text": "96.5 °C, still rising", "left": true}]
}
```

Up to three series (accent solid, ink dashed, grey dotted, so they stay distinct in print and
for colour-blind readers). With more than one series each line is labelled at its end. `hlines`
draw limits and thresholds; `vbands` shade a range (a test phase, a load step); `annotations`
mark a point. Axes default to the data; set `x_min`/`x_max`/`y_min`/`y_max` to fix them, and
start a magnitude axis at zero unless the change is the point.

## bar: magnitudes across items

```json
{
  "type": "bar",
  "alt": "Weekly hours before and during three trials",
  "unit": " h",
  "categories": ["UK pilot 2022", "Germany 2024", "Iceland 2015–19"],
  "series": [
    {"name": "Before", "values": [38, 39.5, 40]},
    {"name": "During trial", "values": [34, 35.6, 35.5]}
  ],
  "x_label": "average weekly hours"
}
```

Horizontal bars with values printed at the ends. Up to three series; `null` prints "n/a".
Bars always start at zero. Order categories by the point you are making (largest first, or
before/after pairs), not alphabetically.

## Other figures

A photo, a scope capture or a page from the user's files goes in as an ordinary image. For a
diagram none of these types fit, write a small SVG by hand using the same classes (`.box`,
`.s1`/`.f1` for accent, `.mute`, `.grid`); see the `<style>` block at the top of any
`figures.py` output. The build inlines local SVGs and strips scripts and external links.
