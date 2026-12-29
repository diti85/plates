"""What every plate must be, whatever it shows."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import plates
from plates import config as cfg
from plates.cli import STARTER, main

ROOT = Path(__file__).resolve().parent.parent
GALLERY = ROOT / "examples" / "gallery.toml"
SVG = "{http://www.w3.org/2000/svg}"


def gallery(theme="lacquer"):
    c = cfg.load(GALLERY)
    c.theme = theme
    return c, cfg.build(c)


@pytest.fixture(scope="module")
def built():
    return {theme: gallery(theme)[1] for theme in plates.THEMES}


def test_every_kind_and_visual_is_in_the_gallery():
    c = cfg.load(GALLERY)
    assert {p["kind"] for p in c.plates} == set(plates.KINDS)
    used = {p["visual"]["kind"] for p in c.plates if isinstance(p.get("visual"), dict)} | {"ledger"}
    assert used == set(plates.REGISTRY)


def test_two_files_per_plate_per_theme(built):
    c = cfg.load(GALLERY)
    for theme, files in built.items():
        assert len(files) == 2 * len(c.plates), theme
        assert {b.path.name for b in files} == {f"{p['name']}{s}.svg" for p in c.plates for s in ("", "-m")}


def test_each_file_is_well_formed_and_self_contained(built):
    for theme, files in built.items():
        for b in files:
            root = ET.fromstring(b.svg)   # raises on malformed XML
            assert root.tag == f"{SVG}svg", b.path.name
            tags = {el.tag.replace(SVG, "") for el in root.iter()}
            # No live text (it would need a font), nothing scripted, nothing fetched.
            assert not tags & {"text", "tspan", "script", "image", "foreignObject", "a"}, (theme, b.path.name)
            assert not re.search(r"""(?:href|src)=["'](?:https?:)?//""", b.svg), b.path.name
            assert "@import" not in b.svg and "url(http" not in b.svg
            assert root.find(f"{SVG}title").text and root.find(f"{SVG}desc").text, b.path.name


def test_every_glyph_used_is_defined_once(built):
    for b in built["lacquer"]:
        ids = re.findall(r'<path id="([a-z]\d+)"', b.svg)
        assert len(ids) == len(set(ids))
        assert set(re.findall(r'<use href="#([a-z]\d+)"', b.svg)) == set(ids)


def test_width_matches_the_variant(built):
    for b in built["paper"]:
        root = ET.fromstring(b.svg)
        w, h = float(root.get("width")), float(root.get("height"))
        assert w == (440 if b.phone else 880)
        assert 100 < h < 900
        assert root.get("viewBox") == f"0 0 {root.get('width')} {root.get('height')}"


def test_motion_can_be_switched_off_and_nothing_starts_hidden(built):
    for theme, files in built.items():
        for b in files:
            assert "prefers-reduced-motion:reduce" in b.svg
            # A class that sets opacity:0 at rest must be the "pending" half of a pair that shows its other half.
            for cls in re.findall(r"\.([a-z]+)\{opacity:0;", b.svg):
                assert cls == "need", (theme, b.path.name, cls)


def test_building_twice_gives_the_same_bytes():
    first = [b.svg for b in gallery()[1]]
    second = [b.svg for b in gallery()[1]]
    assert first == second


def test_files_stay_small(built):
    for theme, files in built.items():
        for b in files:
            assert len(b.svg.encode()) < 120_000, (theme, b.path.name)


def test_themes_change_colors_not_geometry(built):
    def shape(svg):
        return re.sub(r"#[0-9a-fA-F]{3,8}\b", "#", svg)
    # lacquer and midnight share the text face, so the same plate differs only where the display face does.
    a = next(b for b in built["lacquer"] if b.path.name == "session.svg")
    b = next(b for b in built["midnight"] if b.path.name == "session.svg")
    assert a.svg != b.svg and shape(a.svg) == shape(b.svg)


def write_config(tmp_path, body, theme='"lacquer"'):
    path = tmp_path / "plates.toml"
    path.write_text(f"theme = {theme}\n{body}")
    return path


CARD = '[[plate]]\nname = "x"\nkind = "card"\ntitle = "T"\nstats = [["1", "one"]]\n'


def test_text_is_escaped_in_title_and_alt(tmp_path):
    path = write_config(tmp_path, '[[plate]]\nname = "x"\nkind = "card"\ntitle = "R&D <fast>"\nsummary = "a & b"\nstats = [["1", "one"]]\n')
    c = cfg.load(path)
    built = cfg.build(c)
    for b in built:
        assert ET.fromstring(b.svg).find(f"{SVG}title").text == "R&D <fast>"
    assert 'alt="R&amp;D &lt;fast&gt;. a &amp; b' in cfg.snippet(c, built)


def test_a_character_the_font_lacks_is_named(tmp_path):
    path = write_config(tmp_path, '[[plate]]\nname = "x"\nkind = "hero"\ntitle = "Привет"\n')
    with pytest.raises(plates.PlateError, match="no glyph for 'П'"):
        cfg.build(cfg.load(path))


def test_a_summary_that_cannot_fit_is_refused(tmp_path):
    long = "word " * 120
    path = write_config(tmp_path, f'[[plate]]\nname = "x"\nkind = "card"\ntitle = "T"\nsummary = "{long}"\nstats = [["1", "one"]]\n')
    with pytest.raises(plates.PlateError, match="summary runs to"):
        cfg.build(cfg.load(path))


def test_a_long_title_shrinks_to_fit(tmp_path):
    path = write_config(tmp_path, '[[plate]]\nname = "x"\nkind = "hero"\ntitle = "An unusually long project name here"\n')
    svg = cfg.build(cfg.load(path))[0].svg
    scales = [float(s) for s in re.findall(r"scale\(([0-9.]+) -", svg)]
    assert max(scales) < 112 / 1000   # smaller than the largest size a short title gets


@pytest.mark.parametrize("body, message", [
    ('[[plate]]\nname = "x"\nkind = "poster"\ntitle = "T"\n', "kind 'poster'"),
    ('[[plate]]\nname = "bad name"\nkind = "hero"\ntitle = "T"\n', "needs a name"),
    (CARD + CARD, "two plates are named"),
    ('[[plate]]\nname = "x"\nkind = "card"\ntitle = "T"\n', "give a card a visual"),
    ('[[plate]]\nname = "x"\nkind = "card"\ntitle = "T"\nvisual = "spiral"\n', "no visual named 'spiral'"),
    ('[[plate]]\nname = "x"\nkind = "card"\ntitle = "T"\nvisual = { kind = "lanes", lanes = 40 }\n', "between 2 and 6"),
    ('[[plate]]\nname = "x"\nkind = "heatmap"\ntitle = "{nope}"\ndata = "d.json"\n', "no fact named"),
    ('bogus = 1\n' + CARD, "unknown setting"),
])
def test_mistakes_are_explained(tmp_path, body, message):
    (tmp_path / "d.json").write_text('[{"date": "2026-01-04", "count": 1}, {"date": "2026-01-20", "count": 2}]')
    with pytest.raises(plates.PlateError, match=message):
        cfg.build(cfg.load(write_config(tmp_path, body)))


def test_unknown_theme_is_explained(tmp_path):
    with pytest.raises(plates.PlateError, match="No theme named 'neon'"):
        cfg.build(cfg.load(write_config(tmp_path, CARD, theme='"neon"')))


def test_a_theme_can_be_adjusted(tmp_path):
    path = write_config(tmp_path, CARD, theme='{ base = "paper", accent = "#0a7d55", fonts = { display = "space-grotesk" } }')
    svg = cfg.build(cfg.load(path))[0].svg
    assert "#0a7d55" in svg and "#b4472b" not in svg


def test_a_dark_and_light_pair_builds_four_files_and_one_picture(tmp_path):
    path = write_config(tmp_path, CARD, theme='{ dark = "midnight", light = "paper" }')
    c = cfg.load(path)
    built = cfg.build(c)
    assert sorted(b.path.name for b in built) == ["x-dark-m.svg", "x-dark.svg", "x-light-m.svg", "x-light.svg"]
    html = cfg.snippet(c, built)
    assert html.count("<source") == 3 and html.count("<img") == 1
    assert '(prefers-color-scheme: dark) and (max-width: 600px)" srcset="assets/x-dark-m.svg"' in html
    assert '<img src="assets/x-light.svg"' in html


def test_snippet_links_and_picks_the_phone_file(tmp_path):
    path = write_config(tmp_path, CARD.replace('title = "T"', 'title = "T"\nlink = "https://example.com/?a=1&b=2"'))
    c = cfg.load(path)
    html = cfg.snippet(c, cfg.build(c))
    assert '<a href="https://example.com/?a=1&amp;b=2">' in html
    assert '<source media="(max-width: 600px)" srcset="assets/x-m.svg">' in html


def test_a_plain_list_of_days_works_as_heatmap_data(tmp_path):
    (tmp_path / "d.json").write_text(
        "[" + ",".join(f'{{"date": "2026-{m:02d}-{d:02d}", "count": {(m * d) % 5}}}' for m in range(1, 7) for d in range(1, 29)) + "]"
    )
    path = write_config(tmp_path, '[[plate]]\nname = "y"\nkind = "heatmap"\ntitle = "{total} commits"\ndata = "d.json"\nstats = [["{days_active}", "active days"]]\n')
    built = cfg.build(cfg.load(path))
    assert built[0].title == f"{sum((m * d) % 5 for m in range(1, 7) for d in range(1, 29))} commits"
    assert built[0].svg.count("<rect") > 150


def test_days_missing_from_a_list_count_as_empty(tmp_path):
    (tmp_path / "d.json").write_text('[{"date": "2026-01-04", "count": 1}, {"date": "2026-03-20", "count": 2}]')
    path = write_config(tmp_path, '[[plate]]\nname = "y"\nkind = "heatmap"\ntitle = "T"\ndata = "d.json"\n')
    cells = re.findall(r'<rect x="[0-9.]+" y="[0-9.]+" width="[0-9.]+" height="[0-9.]+" rx="[0-9.]+" fill="(#[0-9a-f]+)"/>', cfg.build(cfg.load(path))[0].svg)
    assert len(cells) == 76 and len([c for c in cells if c != plates.THEMES["lacquer"].heat[0]]) == 2


def test_a_plugin_can_add_a_visual(tmp_path):
    (tmp_path / "mine.py").write_text(
        "from plates import visual\n\n@visual('dot')\ndef dot(doc, w, h, p):\n"
        "    return f'<circle cx=\"{w / 2}\" cy=\"{h / 2}\" r=\"{p.get(\"r\", 9)}\" fill=\"{doc.t.spark}\"/>'\n"
    )
    path = write_config(tmp_path, 'plugins = ["mine.py"]\n[[plate]]\nname = "x"\nkind = "card"\ntitle = "T"\nvisual = { kind = "dot", r = 31 }\n')
    try:
        assert 'r="31"' in cfg.build(cfg.load(path))[0].svg
    finally:
        plates.REGISTRY.pop("dot", None)


def test_cli_init_build_check_and_snippet(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["init"]) == 0
    assert (tmp_path / "plates.toml").read_text() == STARTER
    assert main(["init"]) == 2                      # never overwrites
    assert main(["build", "--check"]) == 1          # nothing built yet
    assert main(["build"]) == 0
    assert sorted(p.name for p in (tmp_path / "assets").iterdir()) == ["hero-m.svg", "hero.svg", "project-m.svg", "project.svg"]
    assert main(["build", "--check"]) == 0
    (tmp_path / "assets" / "hero.svg").write_text("old")
    assert main(["build", "--check"]) == 1
    capsys.readouterr()
    assert main(["snippet"]) == 0
    assert capsys.readouterr().out.count("<picture>") == 2
    assert main(["themes"]) == 0 and main(["visuals"]) == 0 and main(["kinds"]) == 0


def test_terminal_wraps_at_a_space_and_dims_a_label(tmp_path):
    long = "worker 2 | ok " + "word " * 30
    path = write_config(tmp_path, f'[[plate]]\nname = "t"\nkind = "terminal"\nlines = ["{long.strip()}", "$ run"]\n')
    desk, phone = cfg.build(cfg.load(path))
    theme = plates.THEMES["lacquer"]
    assert f'fill="{theme.muted}"' in desk.svg and f'fill="{theme.ok}"' in desk.svg
    assert float(ET.fromstring(phone.svg).get("height")) > float(ET.fromstring(desk.svg).get("height"))   # wrapped to more rows
