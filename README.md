# Plates

[![CI](https://github.com/diti85/plates/actions/workflows/ci.yml/badge.svg)](https://github.com/diti85/plates/actions/workflows/ci.yml)

Plates makes animated cards for a GitHub README. Every letter is drawn as a shape, so your fonts show up on every screen, and the motion is plain CSS.

<p>
<a href="https://readme-plates.vercel.app">
  <picture>
    <source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="docs/img/banner-dark-m.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/banner-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/img/banner-light-m.svg">
    <img src="docs/img/banner-light.svg" width="100%" alt="Plates. README cards that render the same everywhere. Text drawn as outlines. Motion in plain CSS.">
  </picture>
</a>
</p>

**[Open the gallery](https://readme-plates.vercel.app)** to see every plate in four themes, at desktop and phone size, with the config that made it.

## Why

GitHub shows README images with scripts and font loading switched off. A card that asks for a font gets whatever the reader's device falls back to, so the design you made is not the design people see.

Plates shapes each line of text with HarfBuzz, kerning and ligatures included, and writes the glyph outlines into the file once. There is no font left to load. Animation is CSS inside the SVG, nothing starts hidden, and a reader who asked for reduced motion gets a still picture.

Each plate is built twice, a wide one and a tall one, because a card that is readable at 880 pixels is not readable at 390. The README picks between them with a `<picture>` element, which GitHub keeps.

<p>
<picture>
  <source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="docs/img/card-dark-m.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/card-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/img/card-light-m.svg">
  <img src="docs/img/card-light.svg" width="100%" alt="An example card: Tidewater. A job queue for Postgres that survives restarts, retries with backoff and never runs a job twice. 2,300+ commits, 1,900+ tests, 41 releases.">
</picture>
</p>

The images on this page are a dark set and a light set from one config. Switch your GitHub theme and they follow.

## Quick start

You need Python 3.11 or later.

```sh
pip install git+https://github.com/diti85/plates
plates init        # writes a starter plates.toml
plates build       # writes assets/*.svg, a wide and a tall file for each plate
plates snippet     # prints the markup to paste into your README
```

<p>
<picture>
  <source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="docs/img/terminal-dark-m.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/terminal-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/img/terminal-light-m.svg">
  <img src="docs/img/terminal-light.svg" width="100%" alt="A terminal session: plates init writes plates.toml, plates build writes four SVG files of 17 to 31 KB, plates build --check reports that 4 of 4 files match the config.">
</picture>
</p>

`plates build --check` writes nothing and exits 1 when the files on disk are out of date, so a CI job can catch a config that was edited and not rebuilt.

## The config

One `plates.toml` describes every plate.

```toml
out = "assets"        # where the SVG files go, beside this file
theme = "lacquer"     # lacquer, paper, midnight or carbon

[[plate]]
name = "tidewater"    # becomes tidewater.svg and tidewater-m.svg
kind = "card"
kicker = "Open source · since 2024"
title = "Tidewater"
summary = "A job queue for Postgres that survives restarts, retries with backoff and never runs a job twice."
stats = [["2,300+", "commits"], ["1,900+", "tests"], ["41", "releases"]]
cta = "Read the docs"
link = "https://example.com/tidewater"     # the snippet wraps the picture in this link
visual = { kind = "lanes", lanes = 4, steps = ["claim", "run", "retry", "ack"], caption = "4 workers, one queue", end = "done" }
```

Text shrinks or wraps to stay inside its box. When it cannot fit, the build stops and says which plate and why. It never overflows quietly.

### Kinds of plate

| Kind | What it is | Settings |
| --- | --- | --- |
| `hero` | A name or title set very large, one line under it, threads behind. | `title` (a line break makes two lines), `lead`, `tagline`, `visual` (`"loom"` or `"none"`), `seed` |
| `card` | Kicker, title, a few lines, up to three numbers, and a panel with a moving picture. | `title`, `kicker`, `summary`, `stats`, `cta`, `link`, `visual` |
| `heatmap` | A year of activity as a grid, with up to four numbers under it. | `title`, `kicker`, `summary`, `data`, `stats` |
| `terminal` | A terminal window. `$ ` starts a command, `# ` a comment, and a first word such as `ok` or `FAIL` is colored. A label before ` \| ` is dimmed. Long lines wrap at a space. | `title`, `lines` or `text` |

Every kind also takes `name`, `alt` (the text a screen reader gets; one is written from the plate's own words if you leave it out) and `theme`, to give one plate a different theme from the rest.

<p>
<picture>
  <source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="docs/img/heatmap-dark-m.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/heatmap-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/img/heatmap-light-m.svg">
  <img src="docs/img/heatmap-light.svg" width="100%" alt="An example heatmap plate: a year of small, steady commits, with 1,600+ contributions and 256 days with a commit. The data is invented.">
</picture>
</p>

For a heatmap of your own activity, save the calendar with the GitHub CLI and point `data` at the file:

```sh
plates contributions your-login -o contributions.json
```

A heatmap's text can quote the data: `{total}`, `{total_rounded}`, `{private}`, `{private_pct}` and `{days_active}`. `data` can also be a plain list such as `[{"date": "2026-01-31", "count": 3}]`, from any source.

### Visuals for a card

| Visual | Shows | Settings |
| --- | --- | --- |
| `lanes` | Parallel lanes merging through gates into one live point. | `lanes` (2 to 6), `steps` (up to 5), `caption`, `end` |
| `sieve` | A wide field of dots narrowing into a few bright ones. | `stages`: three `[value, label]` pairs, `seed` |
| `funnel` | Stages that light in turn, a note beside each. | `stages`: two to five `[name, note]` pairs |
| `inbox` | Steps with a token walking them, and rows whose status flips as it passes. | `steps` (2 to 5), `rows` (up to 4), `pending`, `done` |
| `fanin` | Many sources into one node, out to a few stores. | `sources` (3 to 60), `sinks` (up to 3), `left`, `center` |
| `bars` | One bar per value, the tallest or the last one marked. | `values`, `labels`, `caption`, `mark` (`last`, `max`, `none`) |
| `specimen` | A few letters of the display face as outlines, on a type designer's guide lines. | `text` (1 to 6 characters), `caption`, `note` |
| `ledger` | The card's own stats, set large. Used when no visual is named. | `rows` |

`plates visuals`, `plates kinds` and `plates themes` list what is installed.

### Themes

| Theme | Look |
| --- | --- |
| `lacquer` | Deep green and brass, a high-contrast serif (Bodoni Moda) |
| `paper` | Warm paper and brick ink, the light one (Fraunces) |
| `midnight` | Night blue and periwinkle, a geometric sans (Space Grotesk) |
| `carbon` | Near black and amber, all monospace (JetBrains Mono) |

<p>
<picture>
  <source media="(max-width: 600px)" srcset="docs/img/midnight-m.svg">
  <img src="docs/img/midnight.svg" width="100%" alt="The midnight theme on a card with the sieve visual.">
</picture>
</p>

<p>
<picture>
  <source media="(max-width: 600px)" srcset="docs/img/carbon-m.svg">
  <img src="docs/img/carbon.svg" width="100%" alt="The carbon theme on a card with the bars visual.">
</picture>
</p>

Change a theme by starting from one and replacing what you want. Colors are `bg`, `bg2`, `panel`, `accent`, `bright`, `spark`, `text`, `soft`, `muted` and `ok`. Fonts are `display`, `sans` and `mono`, each a bundled name or the path of any `.ttf`, `.otf`, `.woff` or `.woff2` file beside the config.

```toml
theme = { base = "paper", accent = "#0a7d55", fonts = { display = "MyDisplay.ttf" } }
```

For one set of images in each GitHub color mode, name two themes. `plates snippet` then writes a `<picture>` with a dark and a light source at each size.

```toml
theme = { dark = "midnight", light = "paper" }
```

### Your own visual

A visual is a function that draws into a panel and returns an SVG fragment. Put it in a file beside the config and list the file under `plugins`.

```python
# my_visuals.py
from plates import visual

@visual("pulse")
def pulse(doc, w, h, p):
    """A dot that breathes."""
    doc.once("@keyframes pulse{50%{opacity:.4}}.pulse{animation:pulse 2s ease-in-out infinite}")
    label = doc.text(doc.f.body, p.get("label", "live"), w / 2, h / 2 + 34, 12, doc.t.muted, anchor="middle")
    return f'<circle class="pulse" cx="{w / 2}" cy="{h / 2}" r="12" fill="{doc.t.spark}"/>' + label
```

```toml
plugins = ["my_visuals.py"]

[[plate]]
name = "status"
kind = "card"
title = "Status"
visual = { kind = "pulse", label = "all systems live" }
```

`doc.t` is the theme (its colors), `doc.f` the faces (`hero`, `head`, `num`, `body`, `strong`, `mono`), `doc.text(...)` returns a string as outlines, and `doc.once(css)` adds CSS a single time.

## Limits

- The bundled fonts cover Latin text. A character a font lacks stops the build and names the character; point the theme at a font file that has it.
- Plate sizes are fixed: 880 wide for desktop, 440 for a phone. A card holds a title, a short paragraph and three numbers, not an essay.
- Outlines are not selectable text. Each file carries a title and a description, and the snippet writes alt text, so a screen reader still gets the words.
- A plate is usually 15 to 60 KB.
- It was checked on github.com in a desktop browser and at phone width. It was not checked in the GitHub mobile app.

## Development

```sh
uv run --group dev pytest -q          # 30 tests
uv run plates build examples/gallery.toml
uv run python scripts/build_site.py   # rebuilds the gallery in site/
```

The tests build every example in every theme and check that each file is well-formed XML with no `<text>`, no script and no outside reference, that building twice gives the same bytes, that nothing starts hidden, and that each mistake in a config is explained.

## Where this comes from

It began as the script that draws the cards on [my own GitHub profile](https://github.com/diti85). I wanted my portfolio's typefaces and motion there, and a README image cannot load a font. This is that script with the layouts, themes and visuals pulled apart so anyone can use them.

MIT license for the code. The bundled fonts (Bodoni Moda, Fraunces, Hanken Grotesk, JetBrains Mono, Space Grotesk) are under the SIL Open Font License; each license is in [`src/plates/fonts`](src/plates/fonts).
