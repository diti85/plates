"""The `plates` command."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import __version__, config as cfg, themes
from .layouts import KINDS, PlateError
from .visuals import REGISTRY

STARTER = '''\
# plates.toml: the cards for a README. Build them with `plates build`,
# then paste what `plates snippet` prints into the README.

out = "assets"          # where the SVG files go, beside this file
theme = "lacquer"       # lacquer, paper, midnight or carbon. See `plates themes`.
# theme = { dark = "midnight", light = "paper" }   # one set for each GitHub color mode

[[plate]]
name = "hero"
kind = "hero"
title = "Your Name"
lead = "What you do."
tagline = "One more sentence about it."

[[plate]]
name = "project"
kind = "card"
kicker = "Open source"
title = "Project name"
summary = "Two or three lines on what it is and who it is for. Keep it short; the card has a fixed size."
stats = [["120+", "commits"], ["48", "tests"], ["3", "releases"]]
cta = "Read more"
link = "https://example.com"
visual = { kind = "lanes", lanes = 3, steps = ["build", "test", "ship"], caption = "3 branches, one main" }
'''

QUERY = (
    "query($login:String!){user(login:$login){contributionsCollection{restrictedContributionsCount "
    "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"
)


def _rel(path: Path) -> str:
    """The path as typed from here, when it is below the current folder."""
    try:
        return str(Path(path).resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def _build(args) -> int:
    config = cfg.load(args.config)
    built = cfg.build(config, args.out)
    if args.check:
        old = cfg.stale(built)
        for path in old:
            print(f"stale  {_rel(path)}")
        print(f"{len(built) - len(old)} of {len(built)} files match the config.")
        return 1 if old else 0
    cfg.write(built)
    for b in built:
        print(f"{_rel(b.path)}  {len(b.svg.encode()) / 1024:.0f} KB")
    print(f"Built {len(built)} files. Run `plates snippet {args.config}` for the README markup.")
    return 0


def _snippet(args) -> int:
    config = cfg.load(args.config)
    sys.stdout.write(cfg.snippet(config, cfg.build(config)))
    return 0


def _themes(args) -> int:
    for name, t in themes.THEMES.items():
        fonts = sorted({t.fonts[r][0] for r in ("hero", "body", "mono")})
        print(f"{name:<9} {'dark ' if t.dark else 'light'}  bg {t.bg}  accent {t.accent}  text {t.text}  fonts: {', '.join(fonts)}")
    return 0


def _visuals(args) -> int:
    for name in sorted(REGISTRY):
        print(f"{name:<8} {(REGISTRY[name].__doc__ or '').strip().splitlines()[0]}")
    return 0


def _init(args) -> int:
    path = Path(args.config)
    if path.exists():
        raise PlateError(f"{path} already exists. Nothing written.")
    path.write_text(STARTER)
    print(f"Wrote {path}. Next: plates build {path}")
    return 0


def _contributions(args) -> int:
    try:
        done = subprocess.run(
            ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"login={args.user}"],
            capture_output=True, text=True, check=False,
        )
    except FileNotFoundError:
        raise PlateError("This needs the GitHub CLI (`gh`), signed in. See https://cli.github.com.") from None
    if done.returncode != 0:
        raise PlateError(f"gh could not fetch the calendar: {done.stderr.strip() or done.stdout.strip()}")
    data = json.loads(done.stdout)
    if not (data.get("data") or {}).get("user"):
        raise PlateError(f"GitHub knows no user named {args.user!r}.")
    Path(args.output).write_text(json.dumps(data, separators=(",", ":")) + "\n")
    total = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    print(f"Wrote {args.output}: {total:,} contributions in the last year.")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="plates", description="Animated SVG cards for a README, with the text drawn as outlines.")
    parser.add_argument("--version", action="version", version=f"plates {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("build", help="build every plate in a config")
    p.add_argument("config", nargs="?", default="plates.toml")
    p.add_argument("-o", "--out", help="write here in place of the config's `out`")
    p.add_argument("--check", action="store_true", help="write nothing; exit 1 if the files on disk are out of date")
    p.set_defaults(run=_build)

    p = sub.add_parser("snippet", help="print the README markup for a config")
    p.add_argument("config", nargs="?", default="plates.toml")
    p.set_defaults(run=_snippet)

    p = sub.add_parser("init", help="write a starter plates.toml")
    p.add_argument("config", nargs="?", default="plates.toml")
    p.set_defaults(run=_init)

    p = sub.add_parser("contributions", help="save a GitHub user's contribution calendar for a heatmap (uses gh)")
    p.add_argument("user")
    p.add_argument("-o", "--output", default="contributions.json")
    p.set_defaults(run=_contributions)

    sub.add_parser("themes", help="list the themes").set_defaults(run=_themes)
    sub.add_parser("visuals", help="list the visuals a card can carry").set_defaults(run=_visuals)
    sub.add_parser("kinds", help="list the kinds of plate").set_defaults(
        run=lambda a: print("\n".join(f"{k:<9} {(v.__doc__ or '').strip().splitlines()[0]}" for k, v in KINDS.items())) or 0
    )

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except PlateError as e:
        print(f"plates: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
