"""The moving pictures a card can carry.

Each visual draws into a panel of (w, h) with its origin at the panel's top left and returns an
SVG fragment. Motion is plain CSS. Nothing starts hidden: a renderer that does not animate still
shows a complete picture.

Register your own with @visual("name"); a config can load the file through `plugins`.
"""
from __future__ import annotations

import random

from .doc import Doc, n, num, num_width

REGISTRY: dict = {}


def visual(name: str):
    def register(fn):
        REGISTRY[name] = fn
        return fn
    return register


def _pair(item, what: str) -> tuple[str, str]:
    """A (value, label) pair from ["12", "alerts"] or {value = "12", label = "alerts"}."""
    if isinstance(item, dict):
        return str(item.get("value", "")), str(item.get("label", ""))
    if isinstance(item, (list, tuple)) and len(item) == 2:
        return str(item[0]), str(item[1])
    raise ValueError(f"{what}: each entry is [value, label] or {{value = ..., label = ...}}.")


def _between(value, low, high, what):
    if not low <= value <= high:
        raise ValueError(f"{what} must be between {low} and {high}, not {value}.")
    return value


def _fit_text(doc, face, s, x, y, size, fill, max_width, anchor="start", floor=7.5):
    return doc.text(face, s, x, y, face.fit(s, size, max_width, floor=floor), fill, anchor=anchor)


@visual("inbox")
def inbox(doc: Doc, w, h, p):
    """Steps along the top with a token walking them, and rows whose status flips when it passes."""
    t = doc.t
    steps = [str(s) for s in p.get("steps", ["Ask", "Draft", "Approve", "Done"])]
    rows = [str(r) for r in p.get("rows", ["First item", "Second item", "Third item"])]
    pending, done = str(p.get("pending", "Needs approval")), str(p.get("done", "Approved"))
    k = _between(len(steps), 2, 5, "inbox.steps")
    _between(len(rows), 1, 4, "inbox.rows")
    pad, y = 22, 36
    xs = [pad + 16 + i * (w - 2 * pad - 32) / (k - 1) for i in range(k)]
    d = xs[1] - xs[0]
    period = 94 / k
    frames = [f"0%,{n(period * .34)}%{{transform:translateX(0)}}"]
    for i in range(1, k):
        arrive, leave = i * period - 1.5, (94 if i == k - 1 else i * period - 1.5 + period * .5)
        tail = ";opacity:1" if i == k - 1 else ""
        frames.append(f"{n(arrive)}%,{n(leave)}%{{transform:translateX({n(i * d)}px){tail}}}")
    frames.append(f"100%{{transform:translateX({n((k - 1) * d)}px);opacity:0}}")
    flip = max(1, k - 2) * period - 1.5
    doc.once(
        f"@keyframes walk{{{''.join(frames)}}}.walk{{animation:walk 9s ease-in-out infinite}}"
        f"@keyframes need{{0%,{n(flip)}%{{opacity:1}}{n(flip + 6)}%,100%{{opacity:0}}}}"
        f"@keyframes done{{0%,{n(flip)}%{{opacity:0}}{n(flip + 6)}%,100%{{opacity:1}}}}"
        ".need{opacity:0;animation:need 9s linear infinite}.done{animation:done 9s linear infinite}"
    )
    out = [f'<line x1="{n(xs[0])}" y1="{y}" x2="{n(xs[-1])}" y2="{y}" stroke="{t.accent}" stroke-opacity=".4"/>']
    for i, (x, label) in enumerate(zip(xs, steps)):
        out.append(f'<circle cx="{n(x)}" cy="{y}" r="3.5" fill="{t.panel}" stroke="{t.accent}"/>')
        anchor = "start" if i == 0 else "end" if i == k - 1 else "middle"
        lx = x - 16 if i == 0 else x + 16 if i == k - 1 else x
        out.append(_fit_text(doc, doc.f.body, label, lx, y + 22, 12, t.soft, d - 8, anchor=anchor))
    out.append(f'<circle class="walk" cx="{n(xs[0])}" cy="{y}" r="5" fill="{t.spark}"/>')
    top, gap = 78, 9
    ch = min(52, (h - top - pad + 4 - (len(rows) - 1) * gap) / len(rows))
    psize = 10.5
    pw = max(doc.f.strong.width(pending, psize), doc.f.strong.width(done, psize)) + 26
    for i, label in enumerate(rows):
        cy = top + i * (ch + gap)
        px, py = w - pad - 12 - pw, cy + ch / 2 - 11
        delay = f' style="animation-delay:{n(i * 1.1)}s"'
        out.append(
            f'<rect x="{pad}" y="{n(cy)}" width="{n(w - 2 * pad)}" height="{n(ch)}" rx="9" fill="{t.bg}" '
            f'stroke="{t.accent}" stroke-opacity=".22"/>'
        )
        out.append(_fit_text(doc, doc.f.body, label, pad + 14, cy + ch / 2 + 4.3, 12.5, t.text, px - pad - 26))
        out.append(
            f'<g class="need"{delay}><rect x="{n(px)}" y="{n(py)}" width="{n(pw)}" height="22" rx="11" fill="none" '
            f'stroke="{t.accent}" stroke-opacity=".8"/>'
            + doc.text(doc.f.strong, pending, px + pw / 2, py + 15, psize, t.accent, anchor="middle") + "</g>"
        )
        out.append(
            f'<g class="done"{delay}><rect x="{n(px)}" y="{n(py)}" width="{n(pw)}" height="22" rx="11" fill="{t.ok}" '
            f'fill-opacity=".14" stroke="{t.ok}" stroke-opacity=".8"/>'
            + doc.text(doc.f.strong, done, px + pw / 2, py + 15, psize, t.ok, anchor="middle") + "</g>"
        )
    return "".join(out)


@visual("sieve")
def sieve(doc: Doc, w, h, p):
    """A wide field of dots narrowing through two gates into a few bright ones."""
    t = doc.t
    stages = [_pair(s, "sieve.stages") for s in p.get("stages", [["10K", "rows read"], ["420", "candidates"], ["12", "alerts"]])]
    if len(stages) != 3:
        raise ValueError("sieve.stages needs exactly three entries: the field, the middle, the result.")
    rnd = random.Random(int(p.get("seed", 11)))
    cy = h * .40
    x0, x1 = 18, w - 18
    g1, g2 = w * .40, w * .72

    def half(x):
        return h * .30 + (h * .075 - h * .30) * (x - x0) / (x1 - x0)

    doc.once(
        "@keyframes tw{0%,100%{opacity:.25}50%{opacity:.9}}.tw{animation:tw 4s ease-in-out infinite}"
        "@keyframes ping{0%{transform:scale(1);opacity:.9}100%{transform:scale(4.2);opacity:0}}"
        ".ping{transform-box:fill-box;transform-origin:center;animation:ping 3s ease-out infinite}"
        f"@keyframes ta{{0%{{transform:translateX(0);opacity:0}}8%{{opacity:1}}"
        f"88%{{opacity:1}}100%{{transform:translateX({n(g1 - x0 - 6)}px);opacity:0}}}}"
        f"@keyframes tb{{0%{{transform:translateX(0);opacity:0}}6%{{opacity:1}}"
        f"92%{{opacity:1}}100%{{transform:translateX({n(g2 - x0 - 6)}px);opacity:0}}}}"
        f"@keyframes tc{{0%{{transform:translateX(0);opacity:0}}5%{{opacity:1}}"
        f"94%{{opacity:1}}100%{{transform:translateX({n(x1 - x0 - 10)}px);opacity:0}}}}"
    )
    out = [
        f'<path d="M{x0} {n(cy - half(x0))}L{n(x1)} {n(cy - half(x1))}M{x0} {n(cy + half(x0))}L{n(x1)} {n(cy + half(x1))}" '
        f'stroke="{t.accent}" stroke-opacity=".35" fill="none"/>'
    ]
    for g in (g1, g2):
        out.append(
            f'<line x1="{n(g)}" y1="{n(cy - half(g) - 8)}" x2="{n(g)}" y2="{n(cy + half(g) + 8)}" '
            f'stroke="{t.accent}" stroke-opacity=".6" stroke-dasharray="2 4"/>'
        )

    def field(count, xa, xb, r, color, op):
        dots = []
        for _ in range(count):
            x = rnd.uniform(xa, xb)
            y = cy + rnd.uniform(-1, 1) * (half(x) - 5)
            cls = f' class="tw" style="animation-delay:-{n(rnd.uniform(0, 4))}s"' if rnd.random() < .3 else ""
            dots.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(rnd.uniform(*r))}" fill-opacity="{op}"{cls}/>')
        return f'<g fill="{color}">{"".join(dots)}</g>'

    out.append(field(170, x0 + 6, g1 - 7, (.9, 1.5), t.muted, ".6"))
    out.append(field(44, g1 + 8, g2 - 8, (1.3, 1.8), t.accent, ".85"))
    for i in range(6):
        x = g2 + 14 + i * (x1 - g2 - 30) / 5
        y = cy + rnd.uniform(-1, 1) * (half(x) - 7)
        out.append(f'<circle class="ping" cx="{n(x)}" cy="{n(y)}" r="2.6" fill="none" stroke="{t.spark}" '
                   f'style="animation-delay:-{n(rnd.uniform(0, 3))}s"/>')
        out.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="2.6" fill="{t.spark}"/>')
    for kind, count, dur in (("ta", 6, 4.0), ("tb", 3, 6.0), ("tc", 2, 8.0)):
        for _ in range(count):
            y = cy + rnd.uniform(-1, 1) * (half(x1) - 4)
            out.append(
                f'<circle cx="{x0 + 4}" cy="{n(y)}" r="1.9" fill="{t.spark}" '
                f'style="animation:{kind} {dur}s linear infinite;animation-delay:-{n(rnd.uniform(0, dur))}s"/>'
            )
    places = [((x0 + g1) / 2, "middle", g1 - x0 - 12), ((g1 + g2) / 2, "middle", g2 - g1 - 8), (x1, "end", x1 - g2 - 4)]
    for (x, anchor, room), (value, label) in zip(places, stages):
        out.append(_fit_text(doc, doc.f.num, value, x, h - 42, 23, t.bright, room, anchor=anchor, floor=13))
        out.append(_fit_text(doc, doc.f.body, label, x, h - 23, 10.8, t.muted, room + 8, anchor=anchor))
    return "".join(out)


@visual("funnel")
def funnel(doc: Doc, w, h, p):
    """A funnel whose stages light in turn, each with a note beside it."""
    t = doc.t
    default = [["Visit", "what brings them in"], ["Sign up", "what they give you"],
               ["Trial", "what they try"], ["Customer", "what they pay for"]]
    stages = [_pair(s, "funnel.stages") for s in p.get("stages", default)]
    k = _between(len(stages), 2, 5, "funnel.stages")
    top, bottom, gap = 22, h - 22, 7
    lh = (bottom - top - (k - 1) * gap) / k
    fx, tw = w * .26, w * .46
    widths = [1.0 - i * (0.56 / k) for i in range(k + 1)]
    note_x = fx + tw / 2 + 22
    loop = 1.3 * k
    doc.once(
        "@keyframes lit{0%,100%{fill-opacity:var(--o)}12%{fill-opacity:.7}30%{fill-opacity:var(--o)}}"
        f".lit{{animation:lit {n(loop)}s ease-in-out infinite}}"
        f"@keyframes drop{{0%{{transform:translateY(0);opacity:0}}6%{{opacity:1}}90%{{opacity:1}}"
        f"100%{{transform:translateY({n(bottom - top)}px);opacity:0}}}}"
        f".drop{{animation:drop {n(loop)}s linear infinite}}"
    )
    out = []
    for i, (name, note) in enumerate(stages):
        y = top + i * (lh + gap)
        a, b = widths[i] * tw / 2, widths[i + 1] * tw / 2
        op = .18 + i * (.27 / max(1, k - 1))
        out.append(
            f'<path class="lit" d="M{n(fx - a)} {n(y)}H{n(fx + a)}L{n(fx + b)} {n(y + lh)}H{n(fx - b)}Z" '
            f'fill="{t.accent}" fill-opacity="{n(op)}" stroke="{t.accent}" stroke-opacity=".55" '
            f'style="--o:{n(op)};animation-delay:{n(i * loop / k * .88)}s"/>'
        )
        out.append(_fit_text(doc, doc.f.strong, name, fx, y + lh / 2 + 4.4, 12.5, t.text, 2 * b - 10, anchor="middle"))
        mid, edge = y + lh / 2, fx + (a + b) / 2
        out.append(
            f'<path d="M{n(edge + 4)} {n(mid)}H{n(note_x - 8)}" stroke="{t.accent}" stroke-opacity=".4" stroke-dasharray="1.5 3"/>'
        )
        lines = doc.f.body.wrap(note, 11.2, w - note_x - 12)[:3]
        for j, line in enumerate(lines):
            out.append(doc.text(doc.f.body, line, note_x, mid + 4 - (len(lines) - 1) * 7 + j * 14, 11.2, t.soft))
    out.append(f'<circle class="drop" cx="{n(fx)}" cy="{top}" r="3" fill="{t.spark}"/>')
    return "".join(out)


@visual("lanes")
def lanes(doc: Doc, w, h, p):
    """Parallel lanes merging through a row of gates into one live point."""
    t = doc.t
    count = _between(int(p.get("lanes", 4)), 2, 6, "lanes.lanes")
    steps = [str(s) for s in p.get("steps", ["rebase", "check", "push", "verify"])]
    k = _between(len(steps), 1, 5, "lanes.steps")
    caption = str(p.get("caption", f"{count} branches"))
    end = str(p.get("end", "live"))
    cy = h * .45
    mx, x_end = w * .44, w - 30
    loop = 2.5 + .9 * k
    dist = n(x_end - mx)
    doc.once(
        "@keyframes lane{to{stroke-dashoffset:-34}}.lane{animation:lane 1.5s linear infinite}"
        f"@keyframes pass{{0%,100%{{fill:{t.panel}}}6%,30%{{fill:{t.spark}}}}}"
        f".pass{{animation:pass {n(loop)}s linear infinite}}"
        "@keyframes chip{0%,100%{opacity:.45}6%,30%{opacity:1}}"
        f".chip{{opacity:.45;animation:chip {n(loop)}s linear infinite}}"
        "@keyframes live{0%,70%{transform:scale(1);opacity:0}74%{opacity:.9}100%{transform:scale(3.4);opacity:0}}"
        f".live{{transform-box:fill-box;transform-origin:center;animation:live {n(loop)}s ease-out infinite}}"
        f"@keyframes run{{0%{{transform:translateX(0);opacity:0}}3%{{opacity:1}}"
        f"72%{{transform:translateX({dist}px);opacity:1}}78%,100%{{transform:translateX({dist}px);opacity:0}}}}"
        f".run{{animation:run {n(loop)}s linear infinite}}"
    )
    out = [_fit_text(doc, doc.f.body, caption, 20, 26, 11.2, t.muted, w - 40)]
    spread = min(33, (h * .5) / count)
    for i in range(count):
        y = cy + (i - (count - 1) / 2) * spread
        d = f"M22 {n(y)}H{n(mx - 62)}C{n(mx - 30)} {n(y)} {n(mx - 34)} {n(cy)} {n(mx)} {n(cy)}"
        out.append(f'<path d="{d}" fill="none" stroke="{t.accent}" stroke-opacity=".45" stroke-width="1.1"/>')
        out.append(
            f'<path class="lane" d="{d}" fill="none" stroke="{t.spark}" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-dasharray="3 31" style="animation-delay:-{n(i * .37)}s"/>'
        )
        out.append(f'<rect x="17" y="{n(y - 3.5)}" width="7" height="7" rx="1.5" fill="{t.spark}"/>')
    out.append(f'<path d="M{n(mx)} {n(cy)}H{n(x_end)}" stroke="{t.accent}" stroke-opacity=".7" stroke-width="1.2"/>')
    span = x_end - mx - 44
    chip_gap = 6
    cw = min(96, (w - 40 - (k - 1) * chip_gap) / k)
    chip_y = h - 52
    for i, name in enumerate(steps):
        x = mx + 22 + (i * span / (k - 1) if k > 1 else span / 2)
        delay = f"animation-delay:{n(.6 + i * .9)}s"
        out.append(f'<circle class="pass" cx="{n(x)}" cy="{n(cy)}" r="5.5" fill="{t.panel}" stroke="{t.accent}" style="{delay}"/>')
        cx = 20 + i * (cw + chip_gap)
        out.append(
            f'<g class="chip" style="{delay}"><rect x="{n(cx)}" y="{n(chip_y)}" width="{n(cw)}" height="26" rx="13" '
            f'fill="{t.bg}" stroke="{t.accent}" stroke-opacity=".5"/>'
            + _fit_text(doc, doc.f.strong, name, cx + cw / 2, chip_y + 17, 11, t.bright, cw - 12, anchor="middle") + "</g>"
        )
    out.append(f'<circle class="live" cx="{n(x_end)}" cy="{n(cy)}" r="5" fill="none" stroke="{t.ok}"/>')
    out.append(f'<circle cx="{n(x_end)}" cy="{n(cy)}" r="5" fill="{t.ok}"/>')
    out.append(doc.text(doc.f.strong, end, x_end + 6, cy - 14, 11, t.ok, anchor="end"))
    out.append(f'<circle class="run" cx="{n(mx)}" cy="{n(cy)}" r="3" fill="{t.text}"/>')
    return "".join(out)


@visual("fanin")
def fanin(doc: Doc, w, h, p):
    """Many sources feeding one node, which writes to a few stores."""
    t = doc.t
    sources = _between(int(p.get("sources", 24)), 3, 60, "fanin.sources")
    sinks = [str(s) for s in p.get("sinks", ["Store", "Warehouse"])]
    _between(len(sinks), 1, 3, "fanin.sinks")
    left = _pair(p.get("left", [str(sources), "sources"]), "fanin.left")
    center = _pair(p.get("center", ["1", "service"]), "fanin.center")
    rnd = random.Random(int(p.get("seed", 5)))
    cy = h * .42
    nx, sx = w * .52, w - 56
    doc.once(
        "@keyframes feed{to{stroke-dashoffset:-120}}.feed{animation:feed linear infinite}"
        "@keyframes beat{0%,100%{transform:scale(1)}50%{transform:scale(1.4)}}"
        ".beat{transform-box:fill-box;transform-origin:center;animation:beat 2.4s ease-in-out infinite}"
    )
    lines, sparks = [], []
    for i in range(sources):
        y = 20 + i * (h - 92) / (sources - 1)
        d = f"M16 {n(y)}C{n(nx * .5)} {n(y)} {n(nx * .66)} {n(cy)} {n(nx)} {n(cy)}"
        lines.append(f'<path d="{d}"/>')
        if i % 2 == 0:
            dur = rnd.uniform(2.4, 4.4)
            sparks.append(
                f'<path class="feed" d="{d}" stroke-dasharray="2 118" '
                f'style="animation-duration:{n(dur)}s;animation-delay:-{n(rnd.uniform(0, dur))}s"/>'
            )
    out = [
        f'<g fill="none" stroke="{t.accent}" stroke-opacity=".3" stroke-width=".7">{"".join(lines)}</g>',
        f'<g fill="none" stroke="{t.spark}" stroke-width="1.8" stroke-linecap="round">{"".join(sparks)}</g>',
    ]
    offsets = {1: (0,), 2: (-46, 46), 3: (-66, 0, 66)}[len(sinks)]
    for k, (dy, name) in enumerate(zip(offsets, sinks)):
        d = f"M{n(nx)} {n(cy)}C{n(nx + 50)} {n(cy)} {n(sx - 60)} {n(cy + dy)} {n(sx - 20)} {n(cy + dy)}"
        out.append(f'<path d="{d}" fill="none" stroke="{t.accent}" stroke-opacity=".8" stroke-width="1.2"/>')
        out.append(
            f'<path class="feed" d="{d}" fill="none" stroke="{t.spark}" stroke-width="2.4" stroke-linecap="round" '
            f'stroke-dasharray="3 27" style="animation-duration:6s;animation-delay:-{n(k * 1.3)}s"/>'
        )
        y = cy + dy
        out.append(
            f'<g fill="{t.panel}" stroke="{t.bright}" stroke-width="1.1"><path d="M{n(sx - 16)} {n(y - 12)}V{n(y + 12)}'
            f'A16 6 0 0 0 {n(sx + 16)} {n(y + 12)}V{n(y - 12)}"/><ellipse cx="{n(sx)}" cy="{n(y - 12)}" rx="16" ry="6"/></g>'
        )
        out.append(_fit_text(doc, doc.f.body, name, sx, y + 34, 10.8, t.soft, 100, anchor="middle"))
    out.append(f'<circle class="beat" cx="{n(nx)}" cy="{n(cy)}" r="5" fill="{t.spark}"/>')
    out.append(_fit_text(doc, doc.f.num, left[0], 16, h - 40, 23, t.bright, nx - 70, floor=13))
    out.append(_fit_text(doc, doc.f.body, left[1], 16, h - 22, 10.8, t.muted, nx - 70))
    out.append(_fit_text(doc, doc.f.num, center[0], nx, h - 40, 23, t.bright, 110, anchor="middle", floor=13))
    out.append(_fit_text(doc, doc.f.body, center[1], nx, h - 22, 10.8, t.muted, 120, anchor="middle"))
    return "".join(out)


@visual("bars")
def bars(doc: Doc, w, h, p):
    """A bar for each value, with a light that runs along them. The tallest or the last is marked."""
    t = doc.t
    values = [float(v) for v in p.get("values", [3, 5, 4, 7, 6, 9, 8, 12])]
    k = _between(len(values), 2, 40, "bars.values")
    if min(values) < 0:
        raise ValueError("bars.values must not be negative.")
    caption = str(p.get("caption", ""))
    labels = [str(s) for s in p.get("labels", [])]
    mark = str(p.get("mark", "last"))
    pick = {"last": k - 1, "max": values.index(max(values)), "none": -1}.get(mark)
    if pick is None:
        raise ValueError("bars.mark is last, max or none.")
    pad, top, base = 22, 46 if caption else 26, h - 44
    gap = 5 if k <= 20 else 3
    bw = (w - 2 * pad - (k - 1) * gap) / k
    peak = max(values) or 1
    loop = max(4.0, k * .28)
    doc.once(
        "@keyframes shine{0%,100%{fill-opacity:var(--o)}8%{fill-opacity:1}22%{fill-opacity:var(--o)}}"
        f".shine{{animation:shine {n(loop)}s ease-in-out infinite}}"
    )
    out = []
    if caption:
        out.append(_fit_text(doc, doc.f.body, caption, pad, 28, 11.2, t.muted, w - 2 * pad))
    out.append(f'<line x1="{pad}" y1="{n(base + .5)}" x2="{n(w - pad)}" y2="{n(base + .5)}" stroke="{t.accent}" stroke-opacity=".4"/>')
    for i, v in enumerate(values):
        bh = max(2, (base - top) * v / peak)
        x = pad + i * (bw + gap)
        marked = i == pick
        op = .95 if marked else .42
        out.append(
            f'<rect class="shine" x="{n(x)}" y="{n(base - bh)}" width="{n(bw)}" height="{n(bh)}" rx="{n(min(3, bw / 3))}" '
            f'fill="{t.spark if marked else t.accent}" fill-opacity="{op}" style="--o:{op};animation-delay:{n(i * loop / k * .7)}s"/>'
        )
    if labels:
        out.append(_fit_text(doc, doc.f.body, labels[0], pad, base + 20, 10.8, t.muted, w / 2 - pad))
        if len(labels) > 1:
            out.append(_fit_text(doc, doc.f.body, labels[-1], w - pad, base + 20, 10.8, t.muted, w / 2 - pad, anchor="end"))
    return "".join(out)


@visual("ledger")
def ledger(doc: Doc, w, h, p):
    """The card's own numbers, set large, one to a row. What a card shows when no visual is named."""
    t = doc.t
    rows = [_pair(s, "ledger.rows") for s in p.get("rows", [])]
    k = _between(len(rows), 1, 4, "ledger.rows")
    pad = 26
    rh = (h - 2 * pad) / k
    size = min(44, rh * .62)
    doc.once(
        "@keyframes tick{0%,100%{opacity:.35}50%{opacity:1}}.tick{animation:tick 3.6s ease-in-out infinite}"
    )
    widest = max(num_width(doc, v, size) for v, _ in rows)
    if widest > w * .5:
        size *= w * .5 / widest
    out = []
    for i, (value, label) in enumerate(rows):
        y = pad + i * rh
        mid = y + rh / 2
        if i:
            out.append(f'<line x1="{pad}" y1="{n(y)}" x2="{n(w - pad)}" y2="{n(y)}" stroke="{t.accent}" stroke-opacity=".22"/>')
        out.append(f'<rect class="tick" x="{pad}" y="{n(mid - size * .36)}" width="3" height="{n(size * .72)}" rx="1.5" '
                   f'fill="{t.spark}" style="animation-delay:-{n(i * .9)}s"/>')
        out.append(num(doc, value, pad + 16, mid + size * .34, size))
        lines = doc.f.body.wrap(label, 12.5, w * .38)[:2]
        for j, line in enumerate(lines):
            out.append(doc.text(doc.f.body, line, w - pad, mid + 4.5 - (len(lines) - 1) * 8 + j * 16, 12.5, t.soft, anchor="end"))
    return "".join(out)


@visual("specimen")
def specimen(doc: Doc, w, h, p):
    """A few letters of the theme's display face as outlines, with the lines a type designer draws."""
    t, face = doc.t, doc.f.hero
    text = str(p.get("text", "Aa"))
    if not 1 <= len(text) <= 6:
        raise ValueError("specimen.text is one to six characters.")
    caption, note = str(p.get("caption", "")), str(p.get("note", ""))
    size = min(h * .66, face.fit(text, h * .66, w * .7, floor=40))
    k = size / face.upem
    base = h * .64 if (caption or note) else h * .68
    os2 = face.tt["OS/2"] if "OS/2" in face.tt else None
    cap = (getattr(os2, "sCapHeight", 0) or face.upem * .7) * k
    xh = (getattr(os2, "sxHeight", 0) or face.upem * .5) * k
    doc.once("@keyframes ants{to{stroke-dashoffset:var(--d)}}.ants{animation:ants 1.6s linear infinite}")
    out = []
    for y, name in ((base - cap, "cap"), (base - xh, "x"), (base, "base")):
        out.append(f'<line x1="18" y1="{n(y)}" x2="{n(w - 18)}" y2="{n(y)}" stroke="{t.accent}" stroke-opacity=".3" stroke-dasharray="1.5 4"/>')
        out.append(doc.text(doc.f.body, name, w - 18, y - 4, 9.5, t.muted, anchor="end"))
    out.append(doc.text(face, text, w / 2, base, size, t.accent, anchor="middle", attrs=' fill-opacity=".13"'))
    out.append(doc.text(
        face, text, w / 2, base, size, "none", anchor="middle",
        attrs=f' class="ants" stroke="{t.spark}" stroke-width="{n(1.25 / k)}" stroke-linejoin="round" '
              f'stroke-dasharray="{n(7 / k)} {n(5 / k)}" style="--d:{n(-12 / k)}"',
    ))
    if caption:
        out.append(_fit_text(doc, doc.f.body, caption, 18, h - 20, 11.2, t.muted, w * .55))
    if note:
        out.append(_fit_text(doc, doc.f.strong, note, w - 18, h - 20, 11.2, t.bright, w * .4, anchor="end"))
    return "".join(out)
