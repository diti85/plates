"""Reads a plates.toml and builds what it describes."""
from __future__ import annotations

import importlib.util
import tomllib
from dataclasses import dataclass
from html import escape
from pathlib import Path

from . import themes
from .faces import MissingGlyph
from .layouts import KINDS, PlateError

TOP_KEYS = {"out", "theme", "plugins", "plate", "readme_base"}


@dataclass
class Built:
    name: str        # the plate's name in the config
    variant: str     # "", "dark" or "light"
    phone: bool
    path: Path
    svg: str
    title: str
    desc: str


@dataclass
class Config:
    path: Path
    base: Path
    out: Path
    readme_base: str
    theme: object
    plates: list


def load(path: str | Path) -> Config:
    path = Path(path)
    if not path.is_file():
        raise PlateError(f"No config at {path}. Make one with `plates init`.")
    try:
        raw = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as e:
        raise PlateError(f"{path}: {e}") from e
    unknown = set(raw) - TOP_KEYS
    if unknown:
        raise PlateError(f"{path}: unknown setting(s) {', '.join(sorted(unknown))}. Known: {', '.join(sorted(TOP_KEYS))}.")
    base = path.resolve().parent
    plates = raw.get("plate") or []
    if not plates:
        raise PlateError(f"{path}: no [[plate]] in it.")
    seen = set()
    for i, p in enumerate(plates, 1):
        name = str(p.get("name", "")).strip()
        if not name or not all(c.isalnum() or c in "-_" for c in name):
            raise PlateError(f"{path}: plate {i} needs a name made of letters, digits, - or _ (it becomes the file name).")
        if name in seen:
            raise PlateError(f"{path}: two plates are named {name!r}.")
        seen.add(name)
        if p.get("kind") not in KINDS:
            raise PlateError(f"{path}: plate {name!r} has kind {p.get('kind')!r}. Kinds: {', '.join(KINDS)}.")
    for plugin in raw.get("plugins", []):
        file = base / plugin
        if not file.is_file():
            raise PlateError(f"{path}: plugin {plugin!r} not found beside the config.")
        spec = importlib.util.spec_from_file_location(f"plates_plugin_{file.stem}", file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    out = str(raw.get("out", "assets"))
    return Config(path, base, base / out, str(raw.get("readme_base", out)).strip("/"), raw.get("theme", "lacquer"), plates)


def _variants(spec, base: Path) -> list[tuple[str, themes.Theme]]:
    """[("", theme)] for one theme, or [("dark", ...), ("light", ...)] for a pair."""
    try:
        if isinstance(spec, dict) and "dark" in spec and "light" in spec and not isinstance(spec["dark"], bool):
            return [("dark", themes.get(spec["dark"], base)), ("light", themes.get(spec["light"], base))]
        return [("", themes.get(spec, base))]
    except (ValueError, FileNotFoundError) as e:
        raise PlateError(f"theme: {e}") from e


def build(config: Config, out: Path | None = None) -> list[Built]:
    """Every plate, in every theme variant, wide and tall. Nothing is written; see `write`."""
    out = Path(out) if out else config.out
    built = []
    for spec in config.plates:
        for variant, theme in _variants(spec.get("theme", config.theme), config.base):
            for phone in (False, True):
                try:
                    doc = KINDS[spec["kind"]](spec, theme, phone, config.base)
                    svg = doc.render()
                except (MissingGlyph, FileNotFoundError) as e:
                    raise PlateError(f"plate {spec['name']!r}: {e}") from e
                stem = "-".join(x for x in (spec["name"], variant, "m" if phone else "") if x)
                built.append(Built(spec["name"], variant, phone, out / f"{stem}.svg", svg, doc.title, doc.desc))
    return built


def write(built: list[Built]) -> None:
    for b in built:
        b.path.parent.mkdir(parents=True, exist_ok=True)
        b.path.write_text(b.svg)


def stale(built: list[Built]) -> list[Path]:
    """The files on disk that differ from what the config builds now."""
    return [b.path for b in built if not b.path.is_file() or b.path.read_text() != b.svg]


def snippet(config: Config, built: list[Built]) -> str:
    """The <picture> markup to paste into a README. GitHub keeps <picture>, <source media> and width."""
    blocks = []
    for spec in config.plates:
        mine = {(b.variant, b.phone): b for b in built if b.name == spec["name"]}
        if not mine:
            continue
        any_one = next(iter(mine.values()))

        def src(variant, phone):
            return f"{config.readme_base}/{mine[(variant, phone)].path.name}"

        alt = escape(f"{any_one.title}. {any_one.desc}".strip().rstrip(".") + ".", quote=True)
        if ("dark", False) in mine:
            sources = [
                f'<source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="{src("dark", True)}">',
                f'<source media="(prefers-color-scheme: dark)" srcset="{src("dark", False)}">',
                f'<source media="(max-width: 600px)" srcset="{src("light", True)}">',
                f'<img src="{src("light", False)}" width="100%" alt="{alt}">',
            ]
        else:
            sources = [
                f'<source media="(max-width: 600px)" srcset="{src("", True)}">',
                f'<img src="{src("", False)}" width="100%" alt="{alt}">',
            ]
        picture = "<picture>\n" + "".join(f"  {s}\n" for s in sources) + "</picture>"
        link = str(spec.get("link", "")).strip()
        if link:
            picture = f'<a href="{escape(link, quote=True)}">\n' + "".join(f"  {s}\n" for s in picture.splitlines()) + "</a>"
        blocks.append(f"<p>\n{picture}\n</p>")
    return "\n\n".join(blocks) + "\n"
