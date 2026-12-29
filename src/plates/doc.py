"""One SVG document: glyph outlines stored once, a background, a clipped body, a hairline border."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from xml.sax.saxutils import escape

from . import faces
from .themes import ROLES, Theme

RADIUS = 16


def n(v) -> str:
    """A short number for SVG attributes."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


class Doc:
    def __init__(self, w: float, h: float, title: str, desc: str, theme: Theme, base_dir: Path | None = None):
        self.w, self.h, self.title, self.desc, self.t = w, h, title, desc, theme
        self.glyphs: dict[str, str] = {}
        self.defs: list[str] = []
        self.css: list[str] = []
        self.body: list[str] = []
        self._keys: dict[int, str] = {}
        self.f = SimpleNamespace(**{
            role: faces.load(faces.find_font(theme.fonts[role][0], base_dir), **theme.fonts[role][1]) for role in ROLES
        })

    def _key(self, face) -> str:
        if id(face) not in self._keys:
            self._keys[id(face)] = chr(ord("a") + len(self._keys))
        return self._keys[id(face)]

    def text(self, face, s, x, y, size, fill, anchor="start", tracking=0.0, attrs="") -> str:
        """The string as glyph outlines, baseline at (x, y)."""
        run, adv = face.shape(str(s), tracking)
        k = size / face.upem
        width = adv * k
        if anchor == "middle":
            x -= width / 2
        elif anchor == "end":
            x -= width
        key, uses = self._key(face), []
        for gid, gx, gy in run:
            d = face.path(gid)
            if not d:
                continue
            ref = f"{key}{gid}"
            self.glyphs[ref] = d
            uses.append(f'<use href="#{ref}" x="{n(gx)}"' + (f' y="{n(gy)}"' if gy else "") + "/>")
        return (
            f'<g transform="translate({n(x)} {n(y)}) scale({k:.5f} {-k:.5f})" fill="{fill}"{attrs}>'
            + "".join(uses) + "</g>"
        )

    def add(self, *parts: str) -> None:
        self.body.extend(parts)

    def once(self, css: str) -> None:
        """Adds a block of CSS unless the same block is already there."""
        if css not in self.css:
            self.css.append(css)

    def render(self) -> str:
        w, h, t = self.w, self.h, self.t
        glyphs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.glyphs.items())
        css = "".join(self.css) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n(w)} {n(h)}" width="{n(w)}" height="{n(h)}" '
            f'role="img" aria-labelledby="t d"><title id="t">{escape(self.title)}</title>'
            f'<desc id="d">{escape(self.desc)}</desc>'
            f"<style>{css}</style><defs>"
            f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t.bg}"/>'
            f'<stop offset="1" stop-color="{t.bg2}"/></linearGradient>'
            f'<clipPath id="clip"><rect width="{n(w)}" height="{n(h)}" rx="{RADIUS}"/></clipPath>'
            + "".join(self.defs) + glyphs
            + f'</defs><g clip-path="url(#clip)"><rect width="{n(w)}" height="{n(h)}" fill="url(#bg)"/>'
            + "".join(self.body) + "</g>"
            f'<rect x=".5" y=".5" width="{n(w - 1)}" height="{n(h - 1)}" rx="{RADIUS - .5}" fill="none" '
            f'stroke="{t.accent}" stroke-opacity=".28"/></svg>'
        )


def num(doc: Doc, value: str, x, y, size, anchor="start", fill=None) -> str:
    """A numeral in the display face. A trailing plus is drawn in the text face, which survives small sizes."""
    fill = fill or doc.t.bright
    value = str(value)
    plus = value.endswith("+") and len(value) > 1
    core = value[:-1] if plus else value
    cw = doc.f.num.width(core, size)
    pw = doc.f.body.width("+", size * .7) + size * .04 if plus else 0
    if anchor == "middle":
        x -= (cw + pw) / 2
    elif anchor == "end":
        x -= cw + pw
    out = doc.text(doc.f.num, core, x, y, size, fill)
    if plus:
        out += doc.text(doc.f.body, "+", x + cw + size * .04, y - size * .16, size * .7, fill)
    return out


def num_width(doc: Doc, value: str, size) -> float:
    value = str(value)
    plus = value.endswith("+") and len(value) > 1
    core = value[:-1] if plus else value
    return doc.f.num.width(core, size) + (doc.f.body.width("+", size * .7) + size * .04 if plus else 0)


def kicker(doc: Doc, s: str, x, y, size=11.5, max_width=None) -> str:
    s = str(s).upper()
    if max_width:
        size = doc.f.strong.fit(s, size, max_width, floor=8, tracking=0.14)
    return doc.text(doc.f.strong, s, x, y, size, doc.t.accent, tracking=0.14)


def arrow(x, y, color, size=5.0) -> str:
    """A small right arrow whose shaft ends at (x, y)."""
    return (
        f'<path d="M{n(x - 16)} {n(y)}H{n(x)}M{n(x - size)} {n(y - size)}L{n(x)} {n(y)}L{n(x - size)} {n(y + size)}" '
        f'fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'
    )
