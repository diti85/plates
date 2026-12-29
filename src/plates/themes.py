"""Themes: nine colors and six type roles.

A theme never hard-codes a layout. Layouts and visuals ask it for a role ("head", "muted") and
get a face or a color back, so any plate can be drawn in any theme.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

COLOR_KEYS = ("bg", "bg2", "panel", "accent", "bright", "spark", "text", "soft", "muted", "ok")
ROLES = ("hero", "head", "num", "body", "strong", "mono")
# Which font family a role draws from when a config swaps one in.
FAMILY_OF = {"hero": "display", "head": "display", "num": "display", "body": "sans", "strong": "sans", "mono": "mono"}


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str        # background, top left
    bg2: str       # background, bottom right
    panel: str     # the inset panel a visual sits in
    accent: str    # hairlines, kickers, outlines
    bright: str    # numerals and highlights
    spark: str     # the moving parts
    text: str      # titles
    soft: str      # body copy
    muted: str     # captions
    ok: str        # success
    heat: tuple    # five steps for a contribution grid, empty to full
    fonts: dict = field(default_factory=dict)   # role -> (font name or path, axes)
    dark: bool = True

    def with_overrides(self, table: dict, base_dir: Path | None = None) -> "Theme":
        """A copy with colors and font families replaced from a config table."""
        colors = {k: str(table[k]) for k in COLOR_KEYS if k in table}
        if "accent" in colors and "spark" not in colors and self.spark == self.accent:
            colors["spark"] = colors["accent"]   # where the moving parts wore the accent, they follow it
        heat = tuple(table["heat"]) if "heat" in table else self.heat
        if len(heat) != 5:
            raise ValueError("theme.heat needs exactly five colors, from empty to full.")
        fonts = dict(self.fonts)
        for family, font in (table.get("fonts") or {}).items():
            if family not in ("display", "sans", "mono"):
                raise ValueError(f"theme.fonts.{family}: use display, sans or mono.")
            if base_dir and (base_dir / font).is_file():
                font = str((base_dir / font).resolve())
            for role in ROLES:
                if FAMILY_OF[role] == family:
                    fonts[role] = (font, fonts[role][1])
        unknown = set(table) - set(COLOR_KEYS) - {"base", "heat", "fonts", "dark", "name"}
        if unknown:
            raise ValueError(f"Unknown theme setting(s): {', '.join(sorted(unknown))}.")
        return replace(self, **colors, heat=heat, fonts=fonts, dark=bool(table.get("dark", self.dark)),
                       name=str(table.get("name", self.name)))


def _fonts(display, sans, mono="jetbrains-mono", hero=None, head=None, num=None, body=None, strong=None):
    return {
        "hero": (display, hero or {}),
        "head": (display, head or {}),
        "num": (display, num or {}),
        "body": (sans, body or {"wght": 400}),
        "strong": (sans, strong or {"wght": 560}),
        "mono": (mono, {"wght": 400}),
    }


THEMES = {
    # Deep green lacquer and brass. High-contrast serif numerals.
    "lacquer": Theme(
        "lacquer", bg="#0b1d18", bg2="#071310", panel="#10271f", accent="#c8a56a", bright="#ebd29f",
        spark="#ebd29f", text="#eee7d8", soft="#a9b3a8", muted="#7f8f85", ok="#8fd1b0",
        heat=("#12281f", "#3d4330", "#6d6443", "#a58c5a", "#ebd29f"),
        fonts=_fonts("bodoni-moda", "hanken-grotesk", hero={"wght": 400, "opsz": 96},
                     head={"wght": 480, "opsz": 28}, num={"wght": 500, "opsz": 24}),
    ),
    # Warm paper and brick ink. The light one.
    "paper": Theme(
        "paper", bg="#f7f2e8", bg2="#efe7d7", panel="#fcf9f2", accent="#b4472b", bright="#1f1b16",
        spark="#b4472b", text="#1f1b16", soft="#51493e", muted="#8b8171", ok="#2f7d57",
        heat=("#e9e0cf", "#e6c8a8", "#dba07a", "#c96a45", "#a53c20"),
        fonts=_fonts("fraunces", "hanken-grotesk", hero={"wght": 430, "opsz": 144},
                     head={"wght": 520, "opsz": 60}, num={"wght": 560, "opsz": 36}),
        dark=False,
    ),
    # Night blue and periwinkle. A clean geometric sans.
    "midnight": Theme(
        "midnight", bg="#0c1124", bg2="#060913", panel="#121a35", accent="#7f9bff", bright="#dfe6ff",
        spark="#b9c7ff", text="#eef1fb", soft="#a8b3cf", muted="#74809f", ok="#6fe0b5",
        heat=("#131c38", "#24356c", "#3a55a9", "#6283ea", "#c3cfff"),
        fonts=_fonts("space-grotesk", "hanken-grotesk", hero={"wght": 500}, head={"wght": 560}, num={"wght": 560}),
    ),
    # Near black and amber, all monospace.
    "carbon": Theme(
        "carbon", bg="#121211", bg2="#0a0a09", panel="#191918", accent="#e0a458", bright="#ffd9a0",
        spark="#ffd9a0", text="#ece8e1", soft="#b5aea3", muted="#7e786e", ok="#a3d977",
        heat=("#1b1b19", "#4a3a22", "#80592a", "#c98a3c", "#ffd9a0"),
        fonts=_fonts("jetbrains-mono", "jetbrains-mono", hero={"wght": 700}, head={"wght": 650},
                     num={"wght": 650}, body={"wght": 400}, strong={"wght": 650}),
    ),
}


def get(spec, base_dir: Path | None = None) -> Theme:
    """A theme from its name, or from a table like {base = "paper", accent = "#0a5"}."""
    if isinstance(spec, Theme):
        return spec
    if isinstance(spec, str):
        if spec not in THEMES:
            raise ValueError(f"No theme named {spec!r}. Themes: {', '.join(THEMES)}.")
        return THEMES[spec]
    if isinstance(spec, dict):
        return get(str(spec.get("base", "lacquer"))).with_overrides(spec, base_dir)
    raise ValueError("theme must be a name or a table.")
