"""Fonts as outlines.

A README image cannot load a font, so nothing here ever writes a <text> element. A Face is one
static instance of a font file. It shapes a string with HarfBuzz (kerning and ligatures included)
and hands back glyph outlines, which the document stores once and reuses.
"""
from __future__ import annotations

import io
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONT_DIR = Path(__file__).resolve().parent / "fonts"
_cache: dict[tuple, "Face"] = {}


class MissingGlyph(ValueError):
    """The font has no outline for a character in the text."""


def find_font(name: str, base: Path | None = None) -> Path:
    """A bundled font by name ("fraunces"), or a path to any .ttf, .otf, .woff or .woff2 file."""
    bundled = FONT_DIR / f"{name}.woff2"
    if bundled.exists():
        return bundled
    for candidate in ([base / name] if base else []) + [Path(name)]:
        if candidate.expanduser().is_file():
            return candidate.expanduser().resolve()
    known = ", ".join(sorted(p.stem for p in FONT_DIR.glob("*.woff2")))
    raise FileNotFoundError(f"No font named or located at {name!r}. Bundled fonts: {known}.")


def load(path: Path, **axes) -> "Face":
    key = (str(path), tuple(sorted(axes.items())))
    if key not in _cache:
        _cache[key] = Face(path, **axes)
    return _cache[key]


class Face:
    def __init__(self, path: Path, **axes):
        self.name = Path(path).stem
        font = TTFont(path)
        if "fvar" in font:
            # Only the axes this font has, each held inside its range.
            pinned = {}
            for axis in font["fvar"].axes:
                want = axes.get(axis.axisTag, axis.defaultValue)
                pinned[axis.axisTag] = min(max(want, axis.minValue), axis.maxValue)
            font = instancer.instantiateVariableFont(font, pinned, inplace=False)
        font.flavor = None
        buf = io.BytesIO()
        font.save(buf)
        data = buf.getvalue()
        self.tt = TTFont(io.BytesIO(data))
        self.upem = self.tt["head"].unitsPerEm
        self.glyphset = self.tt.getGlyphSet()
        self.hb = hb.Font(hb.Face(data))
        self._paths: dict[int, str] = {}

    def path(self, gid: int) -> str:
        if gid not in self._paths:
            pen = SVGPathPen(self.glyphset, ntos=lambda v: str(int(round(v))))
            self.glyphset[self.tt.getGlyphName(gid)].draw(pen)
            self._paths[gid] = pen.getCommands()
        return self._paths[gid]

    def shape(self, text: str, tracking: float = 0.0):
        """([(glyph id, x, y)], advance), all in font units."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": True})
        extra = tracking * self.upem
        run, x = [], 0.0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if info.codepoint == 0:
                ch = text[info.cluster] if info.cluster < len(text) else "?"
                if not ch.isspace():
                    raise MissingGlyph(
                        f"The font {self.name!r} has no glyph for {ch!r} (U+{ord(ch):04X}) in {text!r}. "
                        "The bundled fonts cover Latin text only. Point the theme at a font file that has it."
                    )
            run.append((info.codepoint, x + pos.x_offset, pos.y_offset))
            x += pos.x_advance + extra
        return run, max(0.0, x - extra)

    def width(self, text: str, size: float, tracking: float = 0.0) -> float:
        return self.shape(text, tracking)[1] * size / self.upem

    def wrap(self, text: str, size: float, max_width: float) -> list[str]:
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if line and self.width(trial, size) > max_width:
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
        return lines

    def fit(self, text: str, size: float, max_width: float, floor: float | None = None, tracking: float = 0.0) -> float:
        """The largest size up to `size` at which the text fits in `max_width`, never below `floor`."""
        w = self.width(text, size, tracking)
        if w <= max_width:
            return size
        return max(floor if floor is not None else size * 0.5, size * max_width / w)
