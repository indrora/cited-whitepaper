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

## compare: two processes side by side

The default for "A versus B". One lane per process; one row per step. Shared steps span both
lanes in a dashed box; steps that differ get an accent outline, so the reader sees at a glance
where the two ways part.

```json
{
  "type": "compare",
  "alt": "Firmware sink versus standalone controller, step by step",
  "lanes": ["Firmware sink (MCU + PHY)", "Standalone controller"],
  "rows": [
    {"label": "Attach",  "same": true, "text": "Present Rd on CC; source applies 5 V"},
    {"label": "Listen",  "cells": ["Firmware decodes BMC and answers GoodCRC", "Done in silicon"]},
    {"label": "Choose",  "cells": ["Code picks the 20 V PDO", "A resistor selects the voltage"]},
    {"label": "Extra",   "cells": ["Logs every contract to flash", null]}
  ]
}
```

- `label` (optional): row name in the left margin.
- `same: true` + `text`: a step both share. `cells: [a, b]`: what each does; `null` shows a dash
  (the step doesn't exist on that side). Add `"diff": false` to a row whose cells differ only in
  wording.
- `legend: false` hides the key under the figure.

Compare outcomes (numbers) with `bar` or a table instead; `compare` is for how things are done.

## sequence: exchanges between parties

```json
{
  "type": "sequence",
  "alt": "USB PD message sequence from attach to 20 V",
  "actors": ["Source", "Sink"],
  "steps": [
    {"from": "Source", "to": "Sink", "label": "Source_Capabilities"},
    {"from": "Sink", "to": "Source", "label": "GoodCRC", "reply": true},
    {"note": "Sink must reply within tSenderResponse", "over": ["Source", "Sink"]},
    {"from": "Sink", "to": "Source", "label": "Request (20 V)", "accent": true, "time": "≤ 30 ms"}
  ]
}
```

2–4 actors. Message fields: `reply` (dashed), `accent` (highlighted, for the step the paper is
about), `time` (right-margin annotation). Notes span the actors listed in `over`. To compare
two protocols, draw two sequences with the same actors, one after the other, and say in the
second caption what changed.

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
