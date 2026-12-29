"""The four kinds of plate. Each is drawn twice: wide for desktop, tall for a phone.

A layout places text on a fixed grid and lets a string shrink or wrap to stay inside it. When
text cannot fit even then, it raises a plain error. A plate that silently overflows is worse
than one that refuses to build.
"""
from __future__ import annotations

import datetime as dt
import json
import random
from pathlib import Path

from .doc import Doc, arrow, kicker, n, num, num_width
from .themes import Theme
from .visuals import REGISTRY, _pair

DESKTOP, PHONE = 880, 440


class PlateError(ValueError):
    """Something in a plate's settings cannot be drawn. The message says what and where."""


def _need(spec: dict, key: str) -> str:
    if not str(spec.get(key, "")).strip():
        raise PlateError(f"plate {spec.get('name', '?')!r}: {key!r} is required for kind {spec.get('kind')!r}.")
    return str(spec[key])


def _alt(spec: dict, *parts: str) -> str:
    return str(spec.get("alt") or " ".join(p.strip() for p in parts if p and p.strip()))


# --------------------------------------------------------------------------
# hero
# --------------------------------------------------------------------------

def loom(doc: Doc, w, h, node, rnd, count=34, y_in=None, y_out=None) -> str:
    """Threads that run in from the left, meet at one point and fan out again."""
    t = doc.t
    nx, ny = node
    y_in = y_in or (-30, h + 30)
    y_out = y_out or (-40, h + 40)
    doc.defs.append(
        f'<radialGradient id="glow"><stop offset="0" stop-color="{t.spark}" stop-opacity=".55"/>'
        f'<stop offset=".25" stop-color="{t.accent}" stop-opacity=".16"/>'
        f'<stop offset="1" stop-color="{t.accent}" stop-opacity="0"/></radialGradient>'
    )
    doc.once(
        "@keyframes flow{to{stroke-dashoffset:-240}}"
        "@keyframes breathe{0%,100%{opacity:.55}50%{opacity:1}}"
        ".f{animation:flow linear infinite}.glow{animation:breathe 5s ease-in-out infinite}"
    )
    threads, sparks = [], []
    for i in range(count):
        f = i / (count - 1)
        y0 = y_in[0] + (y_in[1] - y_in[0]) * f + rnd.uniform(-6, 6)
        y1 = y_out[0] + (y_out[1] - y_out[0]) * (1 - f) + rnd.uniform(-8, 8)
        d = (
            f"M-10 {n(y0)}C{n(nx * .45)} {n(y0)} {n(nx * .72)} {n(ny)} {n(nx)} {n(ny)}"
            f"S{n(nx + (w - nx) * .55)} {n(y1)} {n(w + 10)} {n(y1)}"
        )
        threads.append(f'<path d="{d}" stroke-opacity="{n(rnd.uniform(.10, .34))}"/>')
        if i % 3 == 0:
            dur = rnd.uniform(7, 13)
            sparks.append(
                f'<path class="f" d="{d}" stroke-dasharray="2 238" '
                f'style="animation-duration:{n(dur)}s;animation-delay:-{n(rnd.uniform(0, dur))}s"/>'
            )
    return (
        f'<g fill="none" stroke="{t.accent}" stroke-width=".7">{"".join(threads)}</g>'
        f'<g fill="none" stroke="{t.spark}" stroke-width="2" stroke-linecap="round">{"".join(sparks)}</g>'
        f'<circle class="glow" cx="{n(nx)}" cy="{n(ny)}" r="{n(min(w, h) * .42)}" fill="url(#glow)"/>'
        f'<circle cx="{n(nx)}" cy="{n(ny)}" r="2.6" fill="{t.spark}"/>'
    )


def hero(spec: dict, theme: Theme, mobile: bool, base: Path) -> Doc:
    """A name or a project title set very large, one line under it, threads behind."""
    lines = [s for s in _need(spec, "title").split("\n") if s.strip()][:3]
    lead, tagline = str(spec.get("lead", "")).strip(), str(spec.get("tagline", "")).strip()
    backdrop = str(spec.get("visual", "loom"))
    if backdrop not in ("loom", "none"):
        raise PlateError(f"plate {spec.get('name')!r}: a hero's visual is \"loom\" or \"none\".")
    rnd = random.Random(int(spec.get("seed", 7)))
    doc = Doc(1, 1, " ".join(lines), _alt(spec, lead, tagline), theme, base)
    f, t = doc.f, doc.t
    parts = []
    if not mobile:
        w = DESKTOP
        room = 560 if backdrop == "loom" else w - 84
        size = min(f.hero.fit(s, 112, room, floor=40) for s in lines)
        y, gap = 30 + size * .875, size * .93
        for i, s in enumerate(lines):
            parts.append(doc.text(f.hero, s, 40, y + i * gap, size, t.text))
        bottom = y + (len(lines) - 1) * gap
        if lead or tagline:
            ty = bottom + 30 + size * .27
            lw = f.strong.width(lead + " ", 17.5) if lead else 0
            if lead:
                parts.append(doc.text(f.strong, lead, 44, ty, 17.5, t.text))
            if tagline and lw + f.body.width(tagline, 17.5) <= w - 88:
                parts.append(doc.text(f.body, tagline, 44 + lw, ty, 17.5, t.soft))
            elif tagline:
                for i, s in enumerate(f.body.wrap(tagline, 17.5, w - 88)[:3]):
                    if lead or i:
                        ty += 25
                    parts.append(doc.text(f.body, s, 44, ty, 17.5, t.soft))
            bottom = ty
        h = bottom + 48
        doc.w, doc.h = w, h
        if backdrop == "loom":
            doc.add(loom(doc, w, h, (w * .714, h * .44), rnd))
    else:
        w = PHONE
        size = min(f.hero.fit(s, 104, 396, floor=36) for s in lines)
        y, gap = 8 + size, size * .923
        for i, s in enumerate(lines):
            parts.append(doc.text(f.hero, s, 22, y + i * gap, size, t.text))
        bottom = y + (len(lines) - 1) * gap
        if lead:
            bottom += 44
            parts.append(doc.text(f.strong, lead, 26, bottom, 18, t.text))
        for i, s in enumerate(f.body.wrap(tagline, 18, 380)[:4] if tagline else []):
            bottom += 26 if (lead or i) else 44
            parts.append(doc.text(f.body, s, 26, bottom, 18, t.soft))
        if backdrop == "loom":
            h = bottom + 137
            doc.w, doc.h = w, h
            doc.add(loom(doc, w, h, (w * .723, h - 68), rnd, count=26, y_in=(h - 114, h + 12), y_out=(h - 128, h + 16)))
        else:
            h = bottom + 38
            doc.w, doc.h = w, h
    doc.add(*parts)
    return doc


# --------------------------------------------------------------------------
# card
# --------------------------------------------------------------------------

def _stats(spec: dict, limit: int) -> list[tuple[str, str]]:
    stats = [_pair(s, f"plate {spec.get('name')!r} stats") for s in spec.get("stats", [])]
    if len(stats) > limit:
        raise PlateError(f"plate {spec.get('name')!r}: at most {limit} stats fit, not {len(stats)}.")
    return stats


def _summary(doc: Doc, spec: dict, text: str, width: float, tries: tuple) -> tuple[list[str], float, float]:
    """Wrapped lines, size and line step: the first (size, step, max lines) the text fits."""
    for size, step, limit in tries:
        lines = doc.f.body.wrap(text, size, width)
        if len(lines) <= limit:
            return lines, size, step
    raise PlateError(
        f"plate {spec.get('name')!r}: the summary runs to {len(lines)} lines and at most {tries[-1][2]} fit. Shorten it."
    )


def _panel(doc: Doc, spec: dict, stats, pw, ph) -> tuple[str, bool]:
    """The visual's fragment, and whether it already shows the stats (so the text side should not)."""
    v = spec.get("visual")
    params = dict(v) if isinstance(v, dict) else {}
    kind = params.pop("kind", None) if isinstance(v, dict) else v
    if kind is None:
        if not stats:
            raise PlateError(f"plate {spec.get('name')!r}: give a card a visual, or stats to show in its place.")
        kind = "ledger"
    if kind not in REGISTRY:
        raise PlateError(f"plate {spec.get('name')!r}: no visual named {kind!r}. Visuals: {', '.join(sorted(REGISTRY))}.")
    shows_stats = kind == "ledger" and "rows" not in params
    if shows_stats:
        params["rows"] = stats
    try:
        return REGISTRY[kind](doc, pw, ph, params), shows_stats
    except PlateError:
        raise
    except ValueError as e:
        raise PlateError(f"plate {spec.get('name')!r}: {e}") from e


def card(spec: dict, theme: Theme, mobile: bool, base: Path) -> Doc:
    """A kicker, a title, a few lines, up to three numbers, and a panel with a moving picture."""
    title, summary = _need(spec, "title"), str(spec.get("summary", "")).strip()
    stats, cta, kick = _stats(spec, 3), str(spec.get("cta", "")).strip(), str(spec.get("kicker", "")).strip()
    desc = _alt(spec, summary, ", ".join(f"{v} {l}" for v, l in stats) + ("." if stats else ""))
    doc = Doc(1, 1, title, desc, theme, base)
    f, t = doc.f, doc.t
    if not mobile:
        w, h, x = DESKTOP, 330, 44
        px, py, pw, ph = 478, 30, 372, 270
        panel, hide = _panel(doc, spec, stats, pw, ph)
        left = [] if hide else stats
        if kick:
            doc.add(kicker(doc, kick, x, 54, max_width=392))
        doc.add(doc.text(f.head, title, x, 108, f.head.fit(title, 46, 392, floor=24), t.text))
        if summary:
            tries = ((15.5, 23.5, 4), (14.2, 21.5, 5)) if left else ((15.5, 23.5, 6), (14.2, 21.5, 7))
            lines, size, step = _summary(doc, spec, summary, 392, tries)
            for i, s in enumerate(lines):
                doc.add(doc.text(f.body, s, x, 142 + i * step, size, t.soft))
        sy = 252 if cta else 268
        for i, (value, label) in enumerate(left):
            sx = x + i * 136
            size = 28 * min(1, 122 / max(1, num_width(doc, value, 28)))
            doc.add(num(doc, value, sx, sy, size))
            doc.add(doc.text(f.body, label, sx, sy + 19, f.body.fit(label, 11.6, 126, floor=8), t.muted))
        if cta:
            doc.add(doc.text(f.strong, cta, x, 304, 12.5, t.accent))
            doc.add(arrow(x + f.strong.width(cta, 12.5) + 26, 300, t.accent))
    else:
        w, x = PHONE, 24
        pw, ph = 392, 236
        panel, hide = _panel(doc, spec, stats, pw, ph)
        left = [] if hide else stats
        if kick:
            doc.add(kicker(doc, kick, x, 46, 11, max_width=392))
        doc.add(doc.text(f.head, title, x, 98, f.head.fit(title, 44, 392, floor=24), t.text))
        bottom = 98
        if summary:
            lines, size, step = _summary(doc, spec, summary, 392, ((16.5, 24.5, 6), (15, 22.5, 8)))
            for i, s in enumerate(lines):
                bottom = 132 + i * step
                doc.add(doc.text(f.body, s, x, bottom, size, t.soft))
        px, py = 24, bottom + 35 if summary else 126
        bottom = py + ph
        if left:
            sy = bottom + 46
            for i, (value, label) in enumerate(left):
                sx = x + i * 134
                size = 28 * min(1, 120 / max(1, num_width(doc, value, 28)))
                doc.add(num(doc, value, sx, sy, size))
                for j, s in enumerate(f.body.wrap(label, 12.2, 122)[:2]):
                    doc.add(doc.text(f.body, s, sx, sy + 19 + j * 15, 12.2, t.muted))
            bottom = sy + 34
        if cta:
            cy = bottom + (32 if left else 38)
            doc.add(doc.text(f.strong, cta, x, cy, 13.5, t.accent))
            doc.add(arrow(x + f.strong.width(cta, 13.5) + 26, cy - 4.5, t.accent))
            bottom = cy
        h = bottom + 22
    doc.w, doc.h = w, h
    doc.add(
        f'<g transform="translate({n(px)} {n(py)})"><rect width="{pw}" height="{ph}" rx="12" fill="{t.panel}" '
        f'stroke="{t.accent}" stroke-opacity=".16"/>{panel}</g>'
    )
    return doc


# --------------------------------------------------------------------------
# heatmap
# --------------------------------------------------------------------------

_GH_LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def load_calendar(path: Path) -> tuple[list[list[tuple[dt.date, int]]], dict]:
    """Weeks of (date, level 0 to 4), Sunday first, and the totals a label can quote.

    Reads what `plates contributions` saves (GitHub's GraphQL answer), or a plain list of
    {"date": "2026-01-31", "count": 3}.
    """
    raw = json.loads(Path(path).read_text())
    if isinstance(raw, dict):
        try:
            col = raw["data"]["user"]["contributionsCollection"]
            cal = col["contributionCalendar"]
        except (KeyError, TypeError) as e:
            raise PlateError(f"{path}: not a contributions file. Make one with `plates contributions <user>`.") from e
        weeks = [[(dt.date.fromisoformat(d["date"]), _GH_LEVELS[d["contributionLevel"]]) for d in wk["contributionDays"]]
                 for wk in cal["weeks"]]
        total, private = int(cal["totalContributions"]), int(col.get("restrictedContributionsCount", 0))
    else:
        given = {dt.date.fromisoformat(d["date"]): int(d["count"]) for d in raw}
        if not given:
            raise PlateError(f"{path}: no days in it.")
        # Days the list leaves out count as empty, so a sparse list still makes whole weeks.
        first, final = min(given), max(given)
        days = [(first + dt.timedelta(days=i), given.get(first + dt.timedelta(days=i), 0)) for i in range((final - first).days + 1)]
        counts = sorted(c for _, c in days if c > 0)
        cuts = [counts[min(len(counts) - 1, int(len(counts) * q))] for q in (.25, .5, .75)] if counts else [1, 1, 1]
        weeks, week = [], []
        for date, count in days:
            if week and (date.weekday() + 1) % 7 == 0:
                weeks.append(week)
                week = []
            week.append((date, 0 if count <= 0 else 1 + sum(count > c for c in cuts)))
        weeks.append(week)
        total, private = sum(c for _, c in days), 0
    weeks = [wk for wk in weeks if wk]
    if not 2 <= len(weeks) <= 60:
        raise PlateError(f"{path}: a heatmap needs between 2 and 60 weeks, not {len(weeks)}.")
    facts = {
        "total": f"{total:,}",
        "total_rounded": f"{total // 100 * 100:,}+" if total >= 200 else f"{total:,}",
        "private": f"{private:,}",
        "private_pct": f"{round(100 * private / total) if total else 0}%",
        "days_active": f"{sum(1 for wk in weeks for _, lvl in wk if lvl):,}",
    }
    return weeks, facts


def _grid(doc: Doc, weeks, x0, y0, pitch, cell) -> tuple[str, list[tuple[int, str]]]:
    t = doc.t
    gw = len(weeks) * pitch
    doc.once(
        f"@keyframes sweep{{0%{{transform:translateX({n(-gw * .14)}px)}}60%,100%{{transform:translateX({n(gw)}px)}}}}"
        ".sweep{animation:sweep 9s ease-in-out infinite}"
    )
    doc.defs.append(
        f'<linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="{t.spark}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{t.spark}" stop-opacity=".16"/>'
        f'<stop offset="1" stop-color="{t.spark}" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="grid"><rect x="{n(x0)}" y="{n(y0 - 4)}" width="{n(gw)}" height="{n(7 * pitch + 6)}"/></clipPath>'
    )
    out, months, last = [], [], None
    for i, week in enumerate(weeks):
        for date, level in week:
            row = (date.weekday() + 1) % 7
            out.append(
                f'<rect x="{n(x0 + i * pitch)}" y="{n(y0 + row * pitch)}" width="{n(cell)}" height="{n(cell)}" '
                f'rx="{n(cell * .22)}" fill="{t.heat[level]}"/>'
            )
        first = week[0][0]
        if first.month != last and i < len(weeks) - 2:
            if last is not None or first.day <= 7:
                months.append((i, first.strftime("%b")))
            last = first.month
    out.append(
        f'<g clip-path="url(#grid)"><rect class="sweep" x="{n(x0)}" y="{n(y0 - 4)}" width="{n(gw * .14)}" '
        f'height="{n(7 * pitch + 6)}" fill="url(#beam)"/></g>'
    )
    return "".join(out), months


def heatmap(spec: dict, theme: Theme, mobile: bool, base: Path) -> Doc:
    """A year of activity as a grid, with a headline over it and up to four numbers under it."""
    title, summary, kick = _need(spec, "title"), str(spec.get("summary", "")).strip(), str(spec.get("kicker", "")).strip()
    weeks, facts = load_calendar(base / _need(spec, "data"))
    try:
        stats = [(v.format(**facts), l.format(**facts)) for v, l in _stats(spec, 4)]
        title, summary = title.format(**facts), summary.format(**facts)
    except KeyError as e:
        raise PlateError(f"plate {spec.get('name')!r}: no fact named {e}. Facts: {', '.join(facts)}.") from e
    doc = Doc(1, 1, kick or title, _alt(spec, title, summary, ", ".join(f"{v} {l}" for v, l in stats)), theme, base)
    f, t = doc.f, doc.t
    if not mobile:
        w, x = DESKTOP, 44
        if kick:
            doc.add(kicker(doc, kick, x, 52, max_width=w - 88))
        doc.add(doc.text(f.head, title, x, 98, f.head.fit(title, 36, w - 88, floor=20), t.text))
        lines = f.body.wrap(summary, 15.5, w - 88)[:2] if summary else []
        for i, s in enumerate(lines):
            doc.add(doc.text(f.body, s, x, 128 + i * 22, 15.5, t.soft))
        gy = 138 + max(1, len(lines)) * 22 if lines else 128
        pitch = (w - 88) / len(weeks)
        grid, months = _grid(doc, weeks, x, gy, pitch, pitch - min(3.2, pitch * .22))
        doc.add(grid)
        for i, name in months:
            doc.add(doc.text(f.body, name, x + i * pitch, gy + 7 * pitch + 14, 10.5, t.muted))
        bottom = gy + 7 * pitch + 14
        if stats:
            colw, sy, deepest = (w - 88) / len(stats), bottom + 59, 1
            for i, (value, label) in enumerate(stats):
                sx = x + i * colw
                size = 32 * min(1, (colw - 24) / max(1, num_width(doc, value, 32)))
                doc.add(num(doc, value, sx, sy, size))
                wrapped = f.body.wrap(label, 12.8, colw - 34)[:2]
                deepest = max(deepest, len(wrapped))
                for j, s in enumerate(wrapped):
                    doc.add(doc.text(f.body, s, sx, sy + 21 + j * 16.5, 12.8, t.muted))
            bottom = sy + 21 + (deepest - 1) * 16.5
        h = bottom + 28
    else:
        w, x = PHONE, 24
        if kick:
            doc.add(kicker(doc, kick, x, 46, max_width=392))
        y = 92
        for i, s in enumerate(f.head.wrap(title, 34, 392)[:3]):
            y = 92 + i * 38
            doc.add(doc.text(f.head, s, x, y, 34, t.text))
        for i, s in enumerate(f.body.wrap(summary, 16.5, 392)[:4] if summary else []):
            y += 34 if i == 0 else 24
            doc.add(doc.text(f.body, s, x, y, 16.5, t.soft))
        gy = y + 36
        pitch = (w - 48) / len(weeks)
        grid, months = _grid(doc, weeks, x, gy, pitch, pitch - min(1.6, pitch * .22))
        doc.add(grid)
        for i, name in months[::2]:
            doc.add(doc.text(f.body, name, x + i * pitch, gy + 7 * pitch + 15, 11, t.muted))
        bottom = gy + 7 * pitch + 15
        if stats:
            for i, (value, label) in enumerate(stats):
                sx, sy = x + (i % 2) * 200, bottom + 63 + (i // 2) * 74
                size = 34 * min(1, 176 / max(1, num_width(doc, value, 34)))
                doc.add(num(doc, value, sx, sy, size))
                for j, s in enumerate(f.body.wrap(label, 13, 176)[:2]):
                    doc.add(doc.text(f.body, s, sx, sy + 20 + j * 16, 13, t.muted))
            bottom = bottom + 63 + ((len(stats) - 1) // 2) * 74 + 36
        h = bottom + 28
    doc.w, doc.h = w, h
    return doc


# --------------------------------------------------------------------------
# terminal
# --------------------------------------------------------------------------

_GOOD = {"ok", "pass", "passed", "done", "live", "success", "shipped"}
_BAD = {"fail", "failed", "error", "fatal", "denied"}


def terminal(spec: dict, theme: Theme, mobile: bool, base: Path) -> Doc:
    """A terminal window. `$ ` starts a command, `# ` a comment; a first word like PASS or FAIL is colored."""
    # Long lines wrap at a space and continue indented. A label before " | " is dimmed.
    raw = spec.get("lines") if spec.get("lines") is not None else str(spec.get("text", "")).splitlines()
    if isinstance(raw, str):
        raw = raw.splitlines()
    raw = [str(s).rstrip().expandtabs(4) for s in raw]
    if not any(raw):
        raise PlateError(f"plate {spec.get('name')!r}: a terminal needs `lines` or `text`.")
    title = str(spec.get("title", "")).strip()
    doc = Doc(1, 1, title or "Terminal", _alt(spec, " / ".join(s for s in raw if s.strip())[:400]), theme, base)
    f, t = doc.f, doc.t
    w, pad, size, step = (PHONE, 16, 11.6, 18) if mobile else (DESKTOP, 30, 13.2, 20.5)
    cw = f.mono.width("M", size)
    cols = int((w - 2 * pad) / cw)
    lines = []
    for s in raw:
        style = "cmd" if s.startswith("$ ") else "note" if s.lstrip().startswith("#") else "out"
        first = True
        while True:
            cut = cols
            if len(s) > cols:
                space = s.rfind(" ", cols // 2, cols + 1)   # break at a space when there is one in the back half
                cut = space if space > 0 else cols
            lines.append((s[:cut], style, first))
            s, first = s[cut:].lstrip(" "), False
            if not s:
                break
            s = "  " + s
    if len(lines) > 48:
        raise PlateError(f"plate {spec.get('name')!r}: {len(lines)} lines after wrapping; at most 48 fit. Trim it.")
    bar = 38
    h = bar + 24 + len(lines) * step + 12
    doc.w, doc.h = w, h
    danger = "#ef8a7a" if t.dark else "#b3261e"
    doc.add(
        f'<rect width="{w}" height="{bar}" fill="{t.panel}"/>'
        f'<line x1="0" y1="{bar}.5" x2="{w}" y2="{bar}.5" stroke="{t.accent}" stroke-opacity=".22"/>'
        + "".join(f'<circle cx="{22 + i * 17}" cy="{bar / 2}" r="4.6" fill="none" stroke="{t.accent}" stroke-opacity=".6"/>' for i in range(3))
    )
    if title:
        doc.add(doc.text(f.mono, title, w / 2, bar / 2 + 4, f.mono.fit(title, 11.5, w - 170, floor=8), t.muted, anchor="middle"))
    y = bar + 30
    end = (pad, y)
    for s, style, first in lines:
        if style == "cmd" and first:
            doc.add(doc.text(f.mono, "$", pad, y, size, t.accent), doc.text(f.mono, s[2:], pad + 2 * cw, y, size, t.text))
        elif style == "note":
            doc.add(doc.text(f.mono, s, pad, y, size, t.muted))
        elif style == "cmd":
            doc.add(doc.text(f.mono, s, pad, y, size, t.text))
        else:
            # "worker 2 | ok ..." : a short label before a bar is set apart, and the word after it is the first word.
            label = s[:s.index(" | ") + 3] if first and 0 < s.find(" | ") <= 20 else ""
            rest, x = s[len(label):], pad + len(label) * cw
            if label:
                doc.add(doc.text(f.mono, label, pad, y, size, t.muted))
            word = rest.split(" ")[0] if rest[:1].strip() else ""
            tone = t.ok if word.strip(":.,!").lower() in _GOOD else danger if word.strip(":.,!").lower() in _BAD else None
            if tone and first:
                doc.add(doc.text(f.mono, word, x, y, size, tone),
                        doc.text(f.mono, rest[len(word):], x + len(word) * cw, y, size, t.soft))
            else:
                doc.add(doc.text(f.mono, rest, x, y, size, t.soft))
        end = (pad + len(s) * cw, y)
        y += step
    doc.once("@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.blink{animation:blink 1.1s steps(1) infinite}")
    doc.add(f'<rect class="blink" x="{n(end[0] + cw * .5)}" y="{n(end[1] - size * .82)}" width="{n(cw * .62)}" '
            f'height="{n(size)}" fill="{t.spark}"/>')
    return doc


KINDS = {"hero": hero, "card": card, "heatmap": heatmap, "terminal": terminal}
