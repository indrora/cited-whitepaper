# Themes

The page is split into parts that change independently:

| File | Holds | Changes when |
|---|---|---|
| `assets/template.html` | Page skeleton: bar, tabs, panels, placeholders | Rarely |
| `assets/base.css` | Layout and components, written only in tokens | The structure changes |
| `assets/app.js` | Rendering, tabs, markers, hover previews, light/dark switch | Behaviour changes |
| `assets/themes/<name>/` | `theme.json` + `theme.css`: colours, fonts, type settings | You want a different look |
| `assets/fonts/` | Shared font files and their licences | A theme needs a new face |

The build inlines the chosen theme, its fonts and the shared files into the one HTML file.

## How light and dark work

A theme defines each colour twice, as `--light-*` and `--dark-*`. `base.css` maps them onto the
working tokens (`--bg`, `--ink`, …):

- By default the page follows the reader's system setting and switches live when it changes.
- The bar's Auto / Light / Dark switch overrides that and is remembered in the browser.
- Printing always uses the light colours.

Derived colours are computed from the theme's, so they follow every change of scheme or accent:
`--rule-2` (hairlines), `--mark` (highlight flash), `--tint` (quote background).

## Tokens a theme sets

```css
:root {
  /* type */
  --font-body:    "IBM Plex Sans", Arial, sans-serif;   /* running text */
  --font-label:   var(--font-body);                     /* small caps labels, metadata, markers */
  --font-display: "Slabo 27px", Georgia, serif;         /* title, section and source headings, numerals */
  --font-code:    ui-monospace, Menlo, monospace;       /* code spans only */
  --display-weight: 400;      /* weight of display headings */
  --display-tracking: 0;      /* letter-spacing of display headings */
  --heading-weight: 600;      /* h3, bold, table-of-contents titles */
  --label-weight: 600;        /* labels and markers */
  /* --body-size: 16px;          optional */

  /* colours, light */
  --light-bg: #FFFFFF;  --light-surface: #F5F6F7;  --light-ink: #1B1D21;  --light-mute: #5F646D;
  --light-rule: #D3D6DB; --light-accent: #1F4B7A;  --light-on-accent: #FFFFFF;
  /* colours, dark */
  --dark-bg: #15171A;   --dark-surface: #1D2024;   --dark-ink: #E7E9EC;   --dark-mute: #9AA0A9;
  --dark-rule: #3A3F46; --dark-accent: #8AB4E8;    --dark-on-accent: #0F1114;
}
```

| Colour | Used for |
|---|---|
| `bg` | Page background |
| `surface` | Pop-ups, code blocks, quote boxes (tinted toward the accent) |
| `ink` | Text and heavy rules |
| `mute` | Secondary text, labels, captions |
| `rule` | Borders and hairlines |
| `accent` | Citation markers, active tab, links' hover, quote bar, takeaway letters |
| `on-accent` | Text on a filled accent (hovered marker) |

Keep `mute` at 4.5:1 contrast against `bg` or better, and `accent` at 3:1 or better, in both
schemes.

## Per-paper accent

Front matter `accent: "#0B6E4F"` replaces the light accent and derives a lighter one for dark
mode; `accent_dark:` sets that explicitly. Any CSS colour works (`#hex`, `rgb()`, `oklch()`).

## Adding a theme

1. Copy `assets/themes/business/` to `assets/themes/<name>/`.
2. Edit `theme.css` (all the tokens above) and `theme.json`:
   ```json
   {
     "name": "<name>",
     "description": "One line, shown by --list-themes.",
     "fonts": [
       {"family": "IBM Plex Sans", "weight": 400, "style": "normal", "file": "ibm-plex-sans-latin-400-normal.woff2"}
     ]
   }
   ```
   Font files are looked up in the theme's own `fonts/` folder first, then `assets/fonts/`.
3. `python scripts/build.py work/ --theme <name>` and check both schemes with `render.py`.

Fonts are embedded in every paper, so use only fonts whose licence allows embedding and
redistribution (the SIL Open Font License does), keep the licence file next to the font, and
include only the weights the theme uses: each one adds about 25 KB. The `@fontsource/*` npm
packages are a convenient source of `.woff2` files with licences.

Themes change appearance only. Structure, citation behaviour and the Sources tab are the same
in every theme, so a paper built with one theme can be rebuilt with another without edits.
