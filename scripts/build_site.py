"""Builds the gallery in site/: every example plate in every theme, and the page that shows them.

    uv run python scripts/build_site.py
"""
from __future__ import annotations

import re
import shutil
from html import escape
from pathlib import Path

import plates
from plates import config as cfg

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
GALLERY = ROOT / "examples" / "gallery.toml"
REPO = "https://github.com/diti85/plates"

DISPLAY = {"lacquer": "Bodoni Moda", "paper": "Fraunces", "midnight": "Space Grotesk", "carbon": "JetBrains Mono"}
TEXT = {"carbon": "JetBrains Mono"}
BLURB = {
    "lacquer": "Deep green and brass, high-contrast serif",
    "paper": "Warm paper and brick ink, the light one",
    "midnight": "Night blue and periwinkle, geometric sans",
    "carbon": "Near black and amber, all monospace",
}


def plate_sources() -> dict[str, str]:
    """Each [[plate]] block of the example config, as written, by plate name."""
    blocks = re.split(r"(?m)^(?=\[\[plate\]\])", GALLERY.read_text())[1:]
    return {re.search(r'(?m)^name = "([^"]+)"', b).group(1): b.strip() for b in blocks}


def label(spec: dict) -> str:
    if spec["kind"] != "card":
        return spec["kind"]
    v = spec.get("visual")
    return "card · " + (v["kind"] if isinstance(v, dict) else v or "ledger")


def main() -> None:
    config = cfg.load(GALLERY)
    out = SITE / "plates"
    if out.exists():
        shutil.rmtree(out)
    sizes = {}
    for theme in plates.THEMES:
        config.theme = theme
        built = cfg.build(config, out / theme)
        cfg.write(built)
        for b in built:
            m = re.search(r'width="([0-9.]+)" height="([0-9.]+)"', b.svg)
            sizes[(theme, b.name, b.phone)] = (float(m.group(1)), float(m.group(2)))
        alts = {b.name: f"{b.title}. {b.desc}" for b in built}
    fonts = SITE / "fonts"
    fonts.mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "src" / "plates" / "fonts").iterdir():
        shutil.copy(f, fonts / f.name)

    sources = plate_sources()
    figures = []
    for spec in config.plates:
        name = spec["name"]
        w, h = sizes[("lacquer", name, False)]
        figures.append(
            f'<figure class="plate" data-name="{name}">'
            f'<div class="frame"><img src="plates/lacquer/{name}.svg" alt="{escape(alts[name], quote=True)}" width="{w:g}" height="{h:g}"></div>'
            f'<figcaption><span class="what">{escape(label(spec))}</span>'
            f'<button type="button" class="cfg" aria-expanded="false" aria-controls="cfg-{name}">Show config</button></figcaption>'
            f'<div class="code" id="cfg-{name}" hidden><button type="button" class="copy">Copy</button>'
            f"<pre><code>{escape(sources[name])}</code></pre></div></figure>"
        )

    theme_css, buttons = [], []
    for name, t in plates.THEMES.items():
        theme_css.append(
            f'html[data-theme="{name}"]{{--bg:{t.bg2};--surface:{t.bg};--panel:{t.panel};--accent:{t.accent};'
            f"--bright:{t.bright};--text:{t.text};--soft:{t.soft};--muted:{t.muted};--ok:{t.ok};"
            f'--display:"{DISPLAY[name]}";--body:"{TEXT.get(name, "Hanken Grotesk")}";color-scheme:{"dark" if t.dark else "light"}}}'
        )
        buttons.append(
            f'<button type="button" class="theme" data-theme="{name}" aria-pressed="false" title="{escape(BLURB[name])}">'
            f'<span class="swatch" style="background:{t.bg};border-color:{t.accent}"><i style="background:{t.accent}"></i></span>'
            f"{name.capitalize()}</button>"
        )

    snippet = cfg.snippet(config, [b for b in cfg.build(config, out / "x") if b.name == "tidewater"]).strip()
    snippet = snippet.replace("out/", "assets/")
    page = (
        TEMPLATE.replace("/*THEMES*/", "".join(theme_css))
        .replace("<!--BUTTONS-->", "".join(buttons))
        .replace("<!--FIGURES-->", "\n".join(figures))
        .replace("<!--SNIPPET-->", escape(snippet))
        .replace("<!--COUNT-->", str(len(plates.REGISTRY)))
        .replace("REPO", REPO)
    )
    (SITE / "index.html").write_text(page)
    total = sum(f.stat().st_size for f in out.rglob("*.svg"))
    print(f"site/index.html, {len(list(out.rglob('*.svg')))} plates, {total / 1024:.0f} KB of SVG")


FACES = "".join(
    f'@font-face{{font-family:"{family}";src:url(fonts/{file}.woff2) format("woff2");font-weight:{weights};font-display:swap}}'
    for family, file, weights in (
        ("Bodoni Moda", "bodoni-moda", "400 900"), ("Fraunces", "fraunces", "100 900"),
        ("Space Grotesk", "space-grotesk", "300 700"), ("JetBrains Mono", "jetbrains-mono", "100 800"),
        ("Hanken Grotesk", "hanken-grotesk", "100 900"),
    )
)

TEMPLATE = """<!doctype html>
<html lang="en" data-theme="lacquer" data-view="desktop">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Plates: README cards that render the same everywhere</title>
<meta name="description" content="Animated SVG cards for a GitHub README. Every letter is drawn as a shape, so your fonts show up on every screen.">
<meta property="og:title" content="Plates">
<meta property="og:description" content="Animated SVG cards for a GitHub README, with the text drawn as outlines.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230b1d18'/%3E%3Crect x='6.5' y='8.5' width='19' height='15' rx='3' fill='none' stroke='%23c8a56a' stroke-width='1.6'/%3E%3Ccircle cx='20' cy='16' r='2.4' fill='%23ebd29f'/%3E%3C/svg%3E">
<style>
""" + FACES + """
/*THEMES*/
*{box-sizing:border-box}
html{background:var(--bg);color:var(--text);font-family:var(--body),system-ui,sans-serif;font-size:17px;line-height:1.55;-webkit-text-size-adjust:100%;transition:background-color .35s ease,color .35s ease;scroll-behavior:smooth}
body{margin:0;min-height:100vh;background:radial-gradient(1200px 520px at 78% -8%,color-mix(in srgb,var(--accent) 13%,transparent),transparent 70%)}
a{color:var(--bright);text-decoration-color:color-mix(in srgb,var(--accent) 60%,transparent);text-underline-offset:.2em}
a:hover{text-decoration-color:var(--bright)}
:focus-visible{outline:2px solid var(--bright);outline-offset:3px;border-radius:6px}
.wrap{max-width:960px;margin:0 auto;padding:0 28px}
.top{display:flex;justify-content:space-between;align-items:center;padding:26px 0 0}
.mark{font-family:var(--display),serif;font-size:1.5rem;color:var(--text);text-decoration:none;letter-spacing:.01em}
.top nav a{font-size:.9rem;padding:9px 16px;border:1px solid color-mix(in srgb,var(--accent) 55%,transparent);border-radius:999px;text-decoration:none;color:var(--bright);transition:background-color .2s}
.top nav a:hover{background:color-mix(in srgb,var(--accent) 16%,transparent)}
.intro{padding:72px 0 34px}
.kicker{font-size:.74rem;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);margin:0 0 18px;font-weight:560}
h1{font-family:var(--display),serif;font-weight:440;font-size:clamp(2.3rem,6.2vw,4.3rem);line-height:1.04;margin:0 0 24px;letter-spacing:-.012em;max-width:16ch;text-wrap:balance}
html[data-theme="carbon"] h1{font-size:clamp(1.9rem,5vw,3.3rem);font-weight:650;letter-spacing:-.03em}
.lede{font-size:1.13rem;color:var(--soft);max-width:58ch;margin:0}
.bar{position:sticky;top:0;z-index:5;margin:34px -28px 0;padding:12px 28px;display:flex;flex-wrap:wrap;gap:12px 22px;align-items:center;justify-content:space-between;background:color-mix(in srgb,var(--bg) 86%,transparent);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-block:1px solid color-mix(in srgb,var(--accent) 22%,transparent)}
.group{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.group>span{font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin-right:4px}
button{font:inherit;color:inherit;cursor:pointer}
.theme,.view{display:inline-flex;align-items:center;gap:9px;min-height:40px;padding:6px 14px 6px 8px;border-radius:999px;border:1px solid color-mix(in srgb,var(--accent) 30%,transparent);background:transparent;font-size:.9rem;color:var(--soft);transition:border-color .2s,color .2s,background-color .2s}
.view{padding:6px 16px}
.theme:hover,.view:hover{color:var(--text);border-color:color-mix(in srgb,var(--accent) 70%,transparent)}
.theme[aria-pressed="true"],.view[aria-pressed="true"]{color:var(--text);border-color:var(--accent);background:color-mix(in srgb,var(--accent) 16%,transparent)}
.swatch{width:24px;height:24px;border-radius:50%;border:1.5px solid;display:grid;place-items:center}
.swatch i{width:9px;height:9px;border-radius:50%}
.gallery{display:grid;gap:34px;padding:40px 0 20px}
html[data-view="phone"] .gallery{grid-template-columns:repeat(auto-fill,minmax(300px,390px));justify-content:center;align-items:start;gap:30px 26px}
.plate{margin:0;min-width:0}
.frame{border-radius:17px;box-shadow:0 22px 50px -30px rgba(0,0,0,.55)}
.frame img{display:block;width:100%;height:auto;border-radius:16px}
figcaption{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:10px 4px 0;font-size:.8rem;color:var(--muted)}
.what{letter-spacing:.06em}
.cfg,.copy{border:0;background:none;color:var(--accent);font-size:.8rem;padding:8px 4px;min-height:36px;text-decoration:underline;text-decoration-color:color-mix(in srgb,var(--accent) 45%,transparent);text-underline-offset:.25em}
.cfg:hover,.copy:hover{color:var(--bright)}
.code{position:relative;margin-top:6px;background:var(--surface);border:1px solid color-mix(in srgb,var(--accent) 24%,transparent);border-radius:12px}
.code .copy{position:absolute;top:4px;right:12px}
pre{margin:0;padding:18px 20px;overflow-x:auto;font:13px/1.6 "JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--soft);tab-size:2}
.how{padding:64px 0 30px;border-top:1px solid color-mix(in srgb,var(--accent) 22%,transparent);margin-top:54px}
h2{font-family:var(--display),serif;font-weight:460;font-size:clamp(1.7rem,3.6vw,2.4rem);line-height:1.12;margin:0 0 30px;max-width:22ch}
html[data-theme="carbon"] h2{font-weight:650;font-size:clamp(1.4rem,3vw,1.9rem)}
.points{display:grid;grid-template-columns:repeat(3,1fr);gap:30px;margin:0 0 50px;padding:0;list-style:none}
.points li{border-top:1px solid var(--accent);padding-top:16px}
.points b{display:block;color:var(--text);font-weight:560;margin-bottom:6px}
.points span{color:var(--soft);font-size:.95rem}
.steps{display:grid;grid-template-columns:1fr 1fr;gap:26px;align-items:start}
.steps h3{font-size:.74rem;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);margin:0 0 12px;font-weight:560}
.steps .code{margin:0}
footer{padding:44px 0 56px;color:var(--muted);font-size:.88rem;display:flex;flex-wrap:wrap;gap:8px 24px;justify-content:space-between}
@media (max-width:760px){
  html{font-size:16px}.wrap{padding:0 18px}.intro{padding:46px 0 26px}
  .bar{margin-inline:-18px;padding-inline:18px;position:static}
  .points,.steps{grid-template-columns:1fr;gap:22px}
  .view-group{display:none}
  .theme{padding-right:12px}
}
@media (prefers-reduced-motion:reduce){html{transition:none;scroll-behavior:auto}}
</style>
</head>
<body>
<div class="wrap">
<header class="top">
  <a class="mark" href="./">Plates</a>
  <nav><a href="REPO">View on GitHub</a></nav>
</header>
<main>
<section class="intro">
  <p class="kicker">Cards for a GitHub README</p>
  <h1>Your fonts and your motion, on every screen.</h1>
  <p class="lede">GitHub shows README images with fonts and scripts switched off, so most cards fall back to whatever typeface the reader has. Plates draws every letter as a shape and animates with plain CSS. What you design is what shows up, on a desktop and on a phone.</p>
</section>
<div class="bar" role="toolbar" aria-label="Gallery settings">
  <div class="group"><span>Theme</span><!--BUTTONS--></div>
  <div class="group view-group"><span>Size</span><button type="button" class="view" data-view="desktop" aria-pressed="true">Desktop</button><button type="button" class="view" data-view="phone" aria-pressed="false">Phone</button></div>
</div>
<section class="gallery" aria-label="Example plates">
<!--FIGURES-->
</section>
<section class="how">
  <h2>One config file in, a set of images out.</h2>
  <ul class="points">
    <li><b>Text is drawn, not typed</b><span>Each letter is an outline shaped with HarfBuzz, kerning included. There is no font to load, so there is none to go missing.</span></li>
    <li><b>Two sizes of every card</b><span>A wide one and a tall one. The README picks with a picture element, which GitHub keeps.</span></li>
    <li><b>Motion without scripts</b><span>Every animation is CSS inside the file. Nothing starts hidden, and reduced-motion settings are respected.</span></li>
  </ul>
  <div class="steps">
    <div><h3>Build</h3><div class="code"><button type="button" class="copy">Copy</button><pre><code>pip install git+REPO
plates init
plates build
plates snippet</code></pre></div></div>
    <div><h3>What goes in the README</h3><div class="code"><button type="button" class="copy">Copy</button><pre><code><!--SNIPPET--></code></pre></div></div>
  </div>
</section>
</main>
<footer><span>Four kinds of plate, <!--COUNT--> visuals, four themes. MIT licensed, fonts under the SIL Open Font License.</span><span>Built by <a href="https://endritbasha.com">Endrit Basha</a> · <a href="REPO">Source</a></span></footer>
</div>
<script>
(function () {
  var root = document.documentElement, themes = [].slice.call(document.querySelectorAll('.theme')), views = [].slice.call(document.querySelectorAll('.view'));
  var names = themes.map(function (b) { return b.dataset.theme; });
  var small = window.matchMedia('(max-width: 760px)');
  var state = { theme: 'lacquer', view: small.matches ? 'phone' : 'desktop' };
  location.hash.slice(1).split('&').forEach(function (pair) {
    var kv = pair.split('=');
    if (kv[0] === 'theme' && names.indexOf(kv[1]) >= 0) state.theme = kv[1];
    if (kv[0] === 'view' && (kv[1] === 'phone' || kv[1] === 'desktop')) state.view = kv[1];
  });
  function apply(push) {
    root.dataset.theme = state.theme;
    root.dataset.view = state.view;
    themes.forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.theme === state.theme)); });
    views.forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.view === state.view)); });
    document.querySelectorAll('.plate').forEach(function (fig) {
      var img = fig.querySelector('img');
      var src = 'plates/' + state.theme + '/' + fig.dataset.name + (state.view === 'phone' ? '-m' : '') + '.svg';
      if (img.getAttribute('src') !== src) { img.removeAttribute('height'); img.removeAttribute('width'); img.src = src; }
    });
    if (push) history.replaceState(null, '', '#theme=' + state.theme + '&view=' + state.view);
  }
  themes.forEach(function (b) { b.addEventListener('click', function () { state.theme = b.dataset.theme; apply(true); }); });
  views.forEach(function (b) { b.addEventListener('click', function () { state.view = b.dataset.view; apply(true); }); });
  small.addEventListener('change', function (e) { state.view = e.matches ? 'phone' : 'desktop'; apply(false); });
  document.querySelectorAll('.cfg').forEach(function (b) {
    b.addEventListener('click', function () {
      var box = document.getElementById(b.getAttribute('aria-controls')), open = box.hidden;
      box.hidden = !open; b.setAttribute('aria-expanded', String(open)); b.textContent = open ? 'Hide config' : 'Show config';
    });
  });
  document.querySelectorAll('.copy').forEach(function (b) {
    b.addEventListener('click', function () {
      var text = b.parentNode.querySelector('code').textContent;
      (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(function () {
        b.textContent = 'Copied'; setTimeout(function () { b.textContent = 'Copy'; }, 1400);
      }, function () { b.textContent = 'Select and copy'; });
    });
  });
  apply(false);
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
