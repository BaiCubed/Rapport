"""A small SVG kit for the pictures of the README: outlined text, shapes, icons, and colours for light and dark pages.

Text is stored as outlines, each glyph once, so a picture looks the same on every device.
"""

from __future__ import annotations

import math
from functools import cache
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

FONTS = Path(__file__).parent / "fonts"
OUT = Path(__file__).parents[1]
WIDE, NARROW = 880, 380  # about the width of a README on a desktop and on a phone, in pixels

LIGHT = {
    "ink": "#26233B", "ink2": "#5F5C75", "ink3": "#85829A", "line": "#DAD8E4", "grid": "#ECEAF2", "page": "#FFFFFF", "card": "#FFFFFF",
    "pane": "#F6F5FB", "outline": "#26233B", "on": "#FFFFFF",
    "rapport": "#5B4BB7", "rapport2": "#8F80DA", "rapport3": "#D3CBF2", "rapport4": "#F1EEFB",
    "agent": "#2F6CBC", "agent2": "#8FB8E8", "agent4": "#EAF3FC",
    "user": "#A96606", "user2": "#E3B163", "user4": "#FFF3DC",
    "good": "#1F8A5B", "ours": "#5B4BB7", "others": "#9497A5",  # the last two: marks in charts
}  # fmt: skip
DARK = {
    "ink": "#F1EFFA", "ink2": "#B5B2C6", "ink3": "#8D8AA2", "line": "#3A3852", "grid": "#24253A", "page": "#0D1117", "card": "#151827",
    "pane": "#12141F", "outline": "#7E77B0", "on": "#FFFFFF",
    "rapport": "#A596F5", "rapport2": "#7F70D6", "rapport3": "#443C80", "rapport4": "#1F1C3A",
    "agent": "#79AFF2", "agent2": "#3F6EA8", "agent4": "#14263D",
    "user": "#EDB25A", "user2": "#9A6D26", "user4": "#4A3614",
    "good": "#4CC38A", "ours": "#937CF6", "others": "#6A6D7B",
}  # fmt: skip
FILLED = {"light": "#5B4BB7", "dark": "#6A59CF"}  # a purple area that carries white text


class Font:
    def __init__(self, name: str) -> None:
        font = TTFont(FONTS / f"{name}.ttf")
        self.units, self.map, self.glyphs = font["head"].unitsPerEm, font.getBestCmap(), font.getGlyphSet()
        self.advance = {name: width for name, (width, _) in font["hmtx"].metrics.items()}
        self.pairs = _kerning(font)

    def layout(self, text: str) -> tuple[list[tuple[str, float]], float]:
        """Glyph names with their x positions, and the width of the text, in font units."""
        names = [self.map[ord(c)] for c in text]
        placed, x = [], 0.0
        for i, name in enumerate(names):
            placed.append((name, x))
            x += self.advance[name] + (self.kern(name, names[i + 1]) if i + 1 < len(names) else 0)
        return placed, x

    def kern(self, a: str, b: str) -> float:
        return next((value for value in (pair(a, b) for pair in self.pairs) if value is not None), 0.0)

    def outline(self, name: str) -> str:
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.0f}")
        self.glyphs[name].draw(pen)
        return pen.getCommands()


def _kerning(font: TTFont) -> list:
    """Look-up functions for the font's pair kerning."""
    if "GPOS" not in font:
        return []
    gpos, functions = font["GPOS"].table, []
    wanted = {i for record in gpos.FeatureList.FeatureRecord if record.FeatureTag == "kern" for i in record.Feature.LookupListIndex}
    for i in sorted(wanted):
        for table in gpos.LookupList.Lookup[i].SubTable:
            table = getattr(table, "ExtSubTable", table)
            if getattr(table, "LookupType", 0) == 2:
                functions.append(_single_pairs(table) if table.Format == 1 else _class_pairs(table))
    return functions


def _single_pairs(table):
    pairs = {
        (first, record.SecondGlyph): record.Value1.XAdvance or 0
        for k, first in enumerate(table.Coverage.glyphs)
        for record in table.PairSet[k].PairValueRecord
        if record.Value1
    }
    return lambda a, b: pairs.get((a, b))


def _class_pairs(table):
    covered, first, second = set(table.Coverage.glyphs), table.ClassDef1.classDefs, table.ClassDef2.classDefs

    def value(a, b):
        if a not in covered:
            return None
        found = table.Class1Record[first.get(a, 0)].Class2Record[second.get(b, 0)].Value1
        return getattr(found, "XAdvance", 0) or 0

    return value


@cache
def font(name: str) -> Font:
    return Font(name)


def width(text: str, size: float, face: str = "figtree-500") -> float:
    return font(face).layout(text)[1] * size / font(face).units


def wrap(text: str, size: float, face: str, limit: float) -> list[str]:
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and width(longer, size, face) > limit:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


def n(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".") or "0"


class Picture:
    """theme: light, dark, or auto (one file that follows the colour scheme of the reader's device)"""

    def __init__(self, width: float, height: float, theme: str, title: str) -> None:
        self.w, self.h, self.theme, self.title = width, height, theme, title
        self.colors = DARK if theme == "dark" else LIGHT
        self.body: list[str] = []
        self.defs: list[str] = []
        self.style: list[str] = []
        self.used: set[str] = set()
        self.ids: dict[tuple[str, str], str] = {}
        if theme == "auto":  # the page around it may follow another setting than the device
            self.rect(0, 0, width, height, 6, "page")

    def add(self, *parts: str) -> None:
        self.body += parts

    def color(self, name: str | None) -> str:
        if name is None:
            return "none"
        if name not in LIGHT and name != "filled":
            return name
        if self.theme == "auto":
            self.used.add(name)
            return f"var(--{name})"
        return FILLED[self.theme] if name == "filled" else self.colors[name]

    # -- shapes ------------------------------------------------------------------------------------------------
    def _paint(self, fill: str | None, stroke: str | None, sw: float) -> str:
        return f'fill="{self.color(fill)}"' + (f' stroke="{self.color(stroke)}" stroke-width="{n(sw)}"' if stroke else "")

    def rect(self, x, y, w, h, r=0.0, fill="ink", stroke=None, sw=1.0, more="") -> None:
        self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}" {self._paint(fill, stroke, sw)} {more}/>')

    def circle(self, x, y, r, fill="ink", stroke=None, sw=1.0, more="") -> None:
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" {self._paint(fill, stroke, sw)} {more}/>')

    def path(self, d, fill=None, stroke=None, sw=1.0, dash=None, more="") -> None:
        ends = ' stroke-linecap="round" stroke-linejoin="round"' if stroke else ""
        self.add(f'<path d="{d}" {self._paint(fill, stroke, sw)}{ends}' + (f' stroke-dasharray="{dash}"' if dash else "") + f" {more}/>")

    def line(self, x0, y0, x1, y1, stroke="line", sw=1.0, dash=None, more="") -> None:
        self.path(f"M{n(x0)} {n(y0)}L{n(x1)} {n(y1)}", None, stroke, sw, dash, more)

    def bubble(self, x, y, w, h, side="left", fill="card", stroke=None, sw=1.2, r=12.0) -> None:
        """A speech bubble: three round corners and a tight one on the speaker's side."""
        left, right = (3, r) if side == "left" else (r, 3)
        arc = lambda q, dx, dy: f"a{n(q)} {n(q)} 0 0 1 {n(dx)} {n(dy)}"  # noqa: E731
        d = f"M{n(x + r)} {n(y)}h{n(w - 2 * r)}{arc(r, r, r)}v{n(h - r - right)}{arc(right, -right, right)}h{n(left + right - w)}"
        self.path(f"{d}{arc(left, -left, -left)}v{n(r + left - h)}{arc(r, r, -r)}z", fill, stroke, sw)

    def arrow(self, points, stroke="ink3", sw=1.8, r=9.0, head=6.0, dash=None, more="") -> None:
        """A line through the points with rounded corners and a solid head."""
        points = [tuple(map(float, p)) for p in points]
        (ax, ay), (bx, by) = points[-2:]
        angle = math.atan2(by - ay, bx - ax)
        points[-1] = (bx - head * 0.8 * math.cos(angle), by - head * 0.8 * math.sin(angle))
        d = f"M{n(points[0][0])} {n(points[0][1])}"
        for (x0, y0), (x1, y1), (x2, y2) in zip(points, points[1:], points[2:], strict=False):
            before, after = math.hypot(x0 - x1, y0 - y1), math.hypot(x2 - x1, y2 - y1)
            q = min(r, before / 2, after / 2)
            d += f"L{n(x1 + (x0 - x1) / before * q)} {n(y1 + (y0 - y1) / before * q)}"
            d += f"Q{n(x1)} {n(y1)} {n(x1 + (x2 - x1) / after * q)} {n(y1 + (y2 - y1) / after * q)}"
        self.path(d + f"L{n(points[-1][0])} {n(points[-1][1])}", None, stroke, sw, dash, more)
        self.head(bx, by, math.degrees(angle), stroke, head)

    def head(self, x, y, degrees, fill="ink3", size=6.0) -> None:
        d = f"M0 0L{n(-size * 1.45)} {n(size * 0.78)}L{n(-size * 1.05)} 0L{n(-size * 1.45)} {n(-size * 0.78)}Z"
        self.path(d, fill, fill, 1, more=f'transform="translate({n(x)} {n(y)})rotate({n(degrees)})"')

    # -- text --------------------------------------------------------------------------------------------------
    def text(self, x, y, text, size=14.0, fill="ink", face="figtree-500", anchor="start", more="") -> float:
        """Baseline at y. `text` may be a list of (text, fill, face), with None for the defaults. Returns the width."""
        runs = [(text, fill, face)] if isinstance(text, str) else [(t, f or fill, w or face) for t, f, w in text]
        total = sum(width(t, size, w) for t, _, w in runs)
        x -= {"start": 0, "middle": total / 2, "end": total}[anchor]
        for part, color, name in runs:
            placed, length = font(name).layout(part)
            scale = size / font(name).units
            used = ((self._glyph(name, g), gx) for g, gx in placed)
            glyphs = "".join(f'<use href="#{i}"' + (f' x="{n(gx)}"' if gx else "") + "/>" for i, gx in used if i)
            if glyphs:
                place = f"translate({n(x)} {n(y)})scale({scale:.4f} {-scale:.4f})"
                self.add(f'<g transform="{place}" fill="{self.color(color)}" {more}>{glyphs}</g>')
            x += length * scale
        return total

    def _glyph(self, face: str, name: str) -> str:
        if (face, name) not in self.ids:
            outline = font(face).outline(name)
            self.ids[face, name] = f"g{len(self.ids):x}" if outline else ""
            if outline:
                self.defs.append(f'<path id="{self.ids[face, name]}" d="{outline}"/>')
        return self.ids[face, name]

    # -- icons, drawn in a box of 100 x 100 or 24 x 24 -----------------------------------------------------------
    def _icon(self, x, y, size, box, draw) -> None:
        self.add(f'<g transform="translate({n(x - size / 2)} {n(y - size / 2)})scale({size / box:.4f})">')
        draw()
        self.add("</g>")

    def robot(self, x, y, size=26.0, mood="happy") -> None:
        def draw():
            self.path("M50 18V11", None, "outline", 3.4)
            self.circle(50, 8, 5.6, "rapport2", "outline", 2.6)
            self.rect(4.5, 37, 13, 25, 5.5, "rapport2", "outline", 3)
            self.rect(82.5, 37, 13, 25, 5.5, "rapport2", "outline", 3)
            self.rect(12, 18, 76, 62, 28, "#FFFFFF", "outline", 3.2)
            self.path("M20.5 62C27 73 38 77.6 50 77.6S73 73 79.5 62C74 69 63 72 50 72S26 69 20.5 62Z", "#EFEBFB")
            self.rect(22, 29, 56, 38, 16, "#2A2646")
            if mood == "happy":
                self.path("M33.5 48.5C35 43.5 41 43.5 42.5 48.5M57.5 48.5C59 43.5 65 43.5 66.5 48.5", None, "#CDBEFF", 4)
                self.path("M45.5 55.5C47.5 58.6 52.5 58.6 54.5 55.5", None, "#CDBEFF", 3.2)
            else:
                self.add('<path d="M38 40v12M62 40v12" stroke="#CDBEFF" stroke-width="8" stroke-linecap="round"/>')
                self.circle(50, 58.5, 2.9, "#CDBEFF")

        self._icon(x, y, size, 100, draw)

    def boy(self, x, y, size=44.0) -> None:
        def draw():
            self.path("M12 101C12 86 26 79 50 79C74 79 88 86 88 101", "#F6EEDF", "outline", 3)
            self.path("M66 85L76 83L80 100L69 100Z", "#C93A36", "outline", 2.4)
            self.path("M25 73C32 82 68 82 75 73C80 77 80 84 76 87C64 95 36 95 24 87C20 84 20 77 25 73Z", "#DE4A44", "outline", 3)
            self.circle(17.5, 50, 6.5, "#FFDCC4", "outline", 3)
            self.circle(82.5, 50, 6.5, "#FFDCC4", "outline", 3)
            self.path("M18.5 46C18.5 24 32 15 50 15S81.5 24 81.5 46C81.5 66 68 78.5 50 78.5S18.5 66 18.5 46Z", "#FFDCC4", "outline", 3)
            hair = "M17 47C10 20 28 5 49 5C50 1.5 55 0 59 1C57 2.6 57 4.2 57.6 5.6C78 7 90 23 83 47C81 42 79 37.5 75.5 34.5"
            self.path(hair + "C69 38.5 61 38.6 54 34C48 39.5 39 40.4 31.5 35.5C24 38 19.5 42 17 47Z", "#6B4A3A", "outline", 3)
            for x in (29.5, 70.5):
                self.add(f'<ellipse cx="{x}" cy="61.5" rx="5.6" ry="3.2" fill="#F9B3A2"/>')
            for x in (38, 62):
                self.add(f'<ellipse cx="{x}" cy="52" rx="3.6" ry="5" fill="#26233B"/>')
                self.circle(x + 1.2, 50, 1.4, "#FFFFFF")
            self.path("M43 63.5C45.5 68.4 54.5 68.4 57 63.5", None, "#26233B", 3)

        self._icon(x, y, size, 100, draw)

    def check(self, x, y, r=9.0, fill="good") -> None:
        self.circle(x, y, r, fill)
        d = f"M{n(x - r * 0.42)} {n(y + r * 0.04)}L{n(x - r * 0.08)} {n(y + r * 0.36)}L{n(x + r * 0.46)} {n(y - r * 0.32)}"
        self.path(d, None, "page" if self.theme != "light" else "on", r * 0.26)

    def bookmark(self, x, y, size=16.0, stroke="rapport", fill=None) -> None:
        def draw():
            self.path("M6 3.2H18C18.9 3.2 19.4 3.8 19.4 4.6V21L12 16.6L4.6 21V4.6C4.6 3.8 5.1 3.2 6 3.2Z", fill, stroke, 2)
            self.path("M8.6 9.6L11 12L15.6 7.2", None, stroke, 2)

        self._icon(x, y, size, 24, draw)

    def store(self, x, y, size=18.0, stroke="user") -> None:
        def draw():
            self.path("M4 6V18C4 20 7.6 21.4 12 21.4S20 20 20 18V6M4 12C4 14 7.6 15.4 12 15.4S20 14 20 12", None, stroke, 2)
            self.path("M4 6C4 4 7.6 2.6 12 2.6S20 4 20 6S16.4 9.4 12 9.4S4 8 4 6Z", None, stroke, 2)

        self._icon(x, y, size, 24, draw)

    # -- write -------------------------------------------------------------------------------------------------
    def svg(self) -> str:
        style = "".join(self.style)
        if self.theme == "auto":
            light, dark = (
                "".join(f"--{c}:{FILLED[kind] if c == 'filled' else colors[c]};" for c in sorted(self.used))
                for kind, colors in (("light", LIGHT), ("dark", DARK))
            )
            style = f":root{{{light}}}@media(prefers-color-scheme:dark){{:root{{{dark}}}}}{style}"
        if self.style:
            style += "@media(prefers-reduced-motion:reduce){*{animation:none!important}.still{display:none}}"
        size = f'viewBox="0 0 {n(self.w)} {n(self.h)}" width="{n(self.w)}" height="{n(self.h)}"'
        head = f'<svg xmlns="http://www.w3.org/2000/svg" {size} role="img"><title>{self.title}</title>'
        body = f"{f'<style>{style}</style>' if style else ''}<defs>{''.join(self.defs)}</defs>{''.join(self.body)}"
        return f"{head}{body}</svg>\n".replace(" />", "/>").replace(" >", ">")

    def save(self, name: str) -> Path:
        path = OUT / f"{name}-{'narrow' if self.theme == 'auto' else self.theme}.svg"
        path.write_text(self.svg(), encoding="utf-8")
        return path
