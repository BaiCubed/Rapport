"""The result charts of the README, computed from `artifacts/` by the same functions as the tables of the paper."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from kit import NARROW, WIDE, Picture, n, width

from rapport.reproduce import results
from rapport.reproduce.records import BACKBONES, runs
from rapport.reproduce.stats import Gain

FOUR = "qwen3-vl-4b"
BOLD = "figtree-600"


@dataclass
class Panel:
    """A plot area with a title above it and a horizontal scale from `low` to `high`."""

    p: Picture
    x: float
    y: float
    w: float
    title: str
    sub: str
    low: float
    high: float
    left: float = 104  # space for the row labels
    right: float = 14
    row: float = 30
    top: float = 74  # from the title to the first row

    def __post_init__(self) -> None:
        self.p.text(self.x, self.y + 14, self.title, 15.5, "ink", BOLD)
        self.p.text(self.x, self.y + 32, self.sub, 13, "ink2")

    def at(self, value: float) -> float:
        return self.x + self.left + (value - self.low) / (self.high - self.low) * (self.w - self.left - self.right)

    def line(self, i: float) -> float:
        """The middle of row i."""
        return self.y + self.top + i * self.row

    def label(self, i: float, text: str, bold: bool = False) -> None:
        self.p.text(self.x, self.line(i) + 4.6, text, 13.5, "ink", BOLD if bold else "figtree-500")

    def rule(self, i: float) -> None:
        self.p.line(self.x, self.line(i), self.x + self.w, self.line(i), "grid", 1)

    def pair(self, i: int, name: str, before: float, after: float, form: str, colors: tuple[str, str], heads: tuple[str, str]) -> None:
        """Two values of one row, joined by a line; `heads` names them above the first row."""
        p, y = self.p, self.line(i)
        self.label(i, name)
        a, b = self.at(before), self.at(after)
        p.line(a, y, b, y, "line", 3)
        for x, value, color, side in ((a, before, colors[0], -1 if a < b else 1), (b, after, colors[1], 1 if a < b else -1)):
            p.circle(x, y, 7, color)
            strong = color != "others"
            p.text(x + side * 13, y + 4.8, form.format(value), 13.5, "ink" if strong else "ink2", BOLD, "start" if side > 0 else "end")
            if i == 0:
                p.text(x, y - 15, heads[0 if x == a else 1], 12.5, "ink" if strong else "ink2", BOLD, "middle")


def interval(panel: Panel, i: float, g: Gain, color: str, sw: float = 3) -> None:
    y = panel.line(i)
    panel.p.line(panel.at(g.low), y, panel.at(g.high), y, color, sw)


def signed(value: float, digits: int = 1) -> str:
    return f"{value:+.{digits}f}".replace("-", "\N{MINUS SIGN}")


def span(values: Iterable[float], digits: int = 0) -> str:
    values = list(values)
    return f"{min(values):.{digits}f} to {max(values):.{digits}f}"


# -- new users --------------------------------------------------------------------------------------------------
def new_users() -> dict[str, list[float]]:
    """One value for each of the three Qwen3-VL sizes."""
    rows = results.cold_start().rows
    full, short, helped = rows[::3], rows[1::3], rows[2::3]
    first_app = {name: [row[4] for row in part] for name, part in {"short": short, "full": full, "helped": helped}.items()}
    return first_app | {"asked": [row[3] for row in helped], "names": [row[0] for row in full]}


def start(theme: str) -> None:
    p = Picture(NARROW if theme == "auto" else WIDE, 264 if theme == "auto" else 204, theme, start_words())
    wide, values = p.w > NARROW, new_users()
    asks = f"Rapport asks about {span(values.pop('asked'))}% of them"
    title, sub = "Questions close the gap for a new user", "first app right, % of requests"
    size = (104, 24, 44, 88) if wide else (4, 20, 58, 134)
    panel = Panel(p, 1, 0, p.w - 2, title, f"{sub}; {asks}" if wide else sub, 36, 86, *size)
    if not wide:
        p.text(1, 50, asks, 13, "ink2")
    names, colors = values.pop("names"), ("others", "ink", "ours")
    legend = "3 past tasks", "full history", "3 past tasks + Rapport" if wide else "3 tasks + Rapport"
    x, y = (p.w - 1 - sum(35 + width(text, 13, BOLD) for text in legend) + 18, 28) if wide else (1, 74)
    for text, color in zip(legend, colors, strict=True):
        p.circle(x + 6, y - 4.4, 5.5, color)
        x += 35 + p.text(x + 17, y, text, 13, "ink2" if color == "others" else "ink", BOLD)
    for i, name in enumerate(names):
        y, places = panel.line(i), [panel.at(v[i]) for v in values.values()]
        if wide:
            panel.label(i, name)
        else:
            p.text(1, y - 31, name, 13.5, "ink", "figtree-500")
        p.line(places[0], y, places[-1], y, "line", 3)
        for place, v, color in zip(places, values.values(), colors, strict=True):
            p.circle(place, y, 7, color, "page", 1.5)
            p.text(place, y - 13, f"{v[i]:.0f}", 13.5, "ink2" if color == "others" else "ink", BOLD, "middle")
    p.save("start")


# -- keeping the answers ----------------------------------------------------------------------------------------
def pairs(p: Picture, x, y, w) -> None:
    rows = results.evolution().rows
    title, sub = "Keeping the answers helps every way of asking", "gain in success (CSR) for new users, in points"
    panel = Panel(p, x, y, w, title, sub, -0.4, 5.3, 92, 60, 32, 82)
    top, bottom = panel.line(0) - 18, panel.line(len(results.TRIGGERS)) + 18
    p.line(panel.at(0), top, panel.at(0), bottom, "ink3", 1.4)
    p.text(panel.at(0), top - 6, "no gain", 12.5, "ink2", anchor="middle")
    names = [*results.TRIGGERS, "All"]
    for i, name in enumerate(names):
        pooled = next(row[2] for row in rows if row[0] == f"{name}, pooled")
        color, last = "ours" if name in ("Rapport", "All") else "others", name == "All"
        panel.label(i, f"all {len(results.evolution_cells())} pairs" if last else name, bold=color == "ours")
        for trigger, _, g, *_ in rows:
            if trigger == name:
                p.circle(panel.at(g.value), panel.line(i), 4.6, color, more='fill-opacity=".5"')
        interval(panel, i, pooled, color)
        diamond(p, panel.at(pooled.value), panel.line(i), 8, color)
        p.text(x + w, panel.line(i) + 5, signed(pooled.value, 2), 14, "ink", BOLD, "end")


def again(p: Picture, x, y, w) -> None:
    panel = Panel(p, x, y, w, "Fewer repeated questions", "similar requests asked about again, %", 0, 62, 132, 34, 32, 64)
    labels = "nothing kept", "answers as rules", "answered tasks", "all finished tasks", "tasks and rules"
    for i, (label, row) in enumerate(zip(labels, results.repeats().rows, strict=True)):
        ours, a, b = i == len(labels) - 1, panel.at(0), panel.at(row[-1])
        panel.label(i, label, bold=ours)
        p.rect(a, panel.line(i) - 8, b - a, 16, 3, "ours" if ours else "others")
        p.text(b + 8, panel.line(i) + 4.8, f"{row[-1]:.0f}", 13.5, "ink" if ours else "ink2", BOLD)


def diamond(p: Picture, x, y, r, color) -> None:
    p.path(f"M{n(x)} {n(y - r)}L{n(x + r)} {n(y)}L{n(x)} {n(y + r)}L{n(x - r)} {n(y)}Z", color, "page", 2)


# -- how often to ask -------------------------------------------------------------------------------------------
def curve(p: Picture, x, y, w, h=246) -> None:
    """Success against the share of requests asked, full history, Qwen3-VL-4B."""
    p.text(x, y + 14, "You choose how often it may ask", 15.5, "ink", BOLD)
    sub = "success (CSR, %) by share of requests asked, " + ("4B model" if w < NARROW else "full history, Qwen3-VL-4B")
    p.text(x, y + 32, sub, 13, "ink2")
    left, top, right, low, high, most = x + 26, y + 48, x + w - 12, 33, 60.5, 62
    ax = lambda v: left + 8 + v / most * (right - left - 8)  # noqa: E731
    ay = lambda v: top + (high - v) / (high - low) * h  # noqa: E731
    for v in (35, 40, 45, 50, 55, 60):
        p.line(left, ay(v), right, ay(v), "grid", 1)
        p.text(left - 7, ay(v) + 4.4, str(v), 12.5, "ink2", anchor="end")
    for v in (0, 20, 40, 60):
        p.text(ax(v), top + h + 17, f"{v}%", 12.5, "ink2", anchor="middle")
    r = runs(FOUR)
    silent = ("mobile-agent-e", "personal-rag", "memorybank", "him-agent", "generative-agents", "user-profile", "awm")
    asking = {"random": "random asking", "procot": "two-path check, ProCoT"}
    asking |= dict.fromkeys(("two-path", "confidence", "self-ask", "inquire-mobile", "verios", "clam"), "")
    for method in (*silent, *asking):
        a, b = ax(r[method].ask_rate), ay(r[method].csr.mean())
        p.circle(a, b, 5.5, "others", "page", 1.6)
        p.text(a + 11, b + (12 if method == "procot" else 4.6), asking.get(method, ""), 13, "ink2")
    rate = r["self-ask"].ask_rate
    for method in ("p-true", "knowno", "semantic-entropy", "verbalized"):
        p.circle(ax(rate), ay(r.at(method, rate).csr.mean()), 5.5, "others", "page", 1.6)
    p.text(ax(rate) + 11, ay(56.05) + 4.6, "asking the LLM about itself", 13, "ink2")
    p.text(ax(0) + 13, ay(43), "agents that never ask", 13, "ink2")
    points = [(ax(o.ask_rate), ay(o.csr.mean())) for o in sorted((r[m] for m in r.budgets("rapport")), key=lambda o: o.ask_rate)]
    p.path("M" + "L".join(f"{n(a)} {n(b)}" for a, b in points), None, "ours", 3)
    for a, b in points:
        p.circle(a, b, 6.5, "ours", "page", 2)
    p.text(points[1][0] - 8, points[2][1] - 6, "Rapport", 14.5, "rapport", "figtree-700", "middle")


def tokens(p: Picture, x, y, w) -> None:
    rows = sorted(results.cost().rows, key=lambda row: row[-1])
    panel = Panel(p, x, y, w, "No extra model call", "tokens for the first step, full history", 0, 21_000, 146, 46, 36)
    for i, (name, *_, used) in enumerate(rows):
        ours = name == "Rapport"
        panel.label(i - 0.4, name, bold=ours)
        a, b = panel.at(0), panel.at(used)
        p.rect(a, panel.line(i - 0.4) - 8, b - a, 16, 3, "ours" if ours else "others")
        p.text(b + 8, panel.line(i - 0.4) + 4.8, f"{used / 1000:.1f}k", 13.5, "ink" if ours else "ink2", BOLD)


# -- the second dataset -----------------------------------------------------------------------------------------
def second(p: Picture, x, y, w) -> None:
    table = results.second_dataset_gains()
    rows = sorted(table.rows, key=lambda row: -row[4].value)
    left, sub = 112, "first app right, points gained at the same ask rate"
    if w > NARROW:
        left, sub = 150, "gain in first-app accuracy at the same ask rate, in points; small dots: the three model sizes"
    panel = Panel(p, x, y, w, "Ahead of nine other methods on a second log", sub, 0, 28, left, 58, 28, 82)
    top, bottom = panel.line(0) - 17, panel.line(len(rows) - 1) + 17
    for v in (0, 10, 20):
        p.line(panel.at(v), top, panel.at(v), bottom, "ink3" if v == 0 else "grid", 1.4 if v == 0 else 1)
        p.text(panel.at(v), top - 6, "same" if v == 0 else f"+{v}", 12.5, "ink2", anchor="middle")
    for i, (name, *sizes, pooled, _) in enumerate(rows):
        panel.label(i, f"over {name}" if w > NARROW else name)
        for g in sizes:
            if g:
                p.circle(panel.at(g.value), panel.line(i), 4.2, "ours", more='fill-opacity=".5"')
        interval(panel, i, pooled, "ours")
        p.circle(panel.at(pooled.value), panel.line(i), 7, "ours", "page", 2)
        p.text(x + w, panel.line(i) + 4.8, signed(pooled.value), 14, "ink", BOLD, "end")


# -- pictures ---------------------------------------------------------------------------------------------------
def _two(name: str, alt: Callable[[], str], left: Callable, right: Callable, wide: tuple, narrow: tuple) -> Callable[[str], None]:
    """Two panels side by side, or one above the other on a phone. wide: width of the left panel, gap, height; narrow: the two heights."""

    def draw(theme: str) -> None:
        if theme == "auto":
            p = Picture(NARROW, sum(narrow) + 26, theme, alt())
            left(p, 1, 0, NARROW - 2)
            right(p, 1, narrow[0] + 26, NARROW - 2)
        else:
            w1, gap, height = wide
            p = Picture(WIDE, height, theme, alt())
            left(p, 1, 0, w1)
            right(p, w1 + gap, 0, WIDE - w1 - gap - 1)
        p.save(name)

    return draw


def istas(theme: str) -> None:
    p = Picture(NARROW if theme == "auto" else WIDE, 326, theme, istas_words())
    second(p, 1, 0, p.w - 2)
    p.save("istas")


# -- the same in words, for screen readers and for the README ---------------------------------------------------
def start_words() -> str:
    values = new_users()
    return (
        f"New users. The same agent opens the right app for {span(values['short'])} percent of the requests when it knows three past "
        f"tasks, and for {span(values['full'])} percent with the full history. With three past tasks and Rapport, which asks about "
        f"{span(values['asked'])} percent of the requests, it is {span(values['helped'])} percent."
    )


def keep_words() -> str:
    rows = results.evolution().rows
    gains = [row[2].value for row in rows if "pooled" not in row[0]]
    mean = next(row[2].value for row in rows if row[0] == "All, pooled")
    asked = [row[-1] for row in results.repeats().rows]
    return (
        f"Left: success is higher with kept answers in {sum(g > 0 for g in gains)} of {len(gains)} pairs of trigger and model, "
        f"by {mean:.2f} points on average. Right: an agent that keeps nothing asks again about {asked[0]:.0f} percent of the similar "
        f"requests, Rapport about {asked[-1]:.0f} percent."
    )


def ask_words() -> str:
    r = runs(FOUR)
    success = [r[name].csr.mean() for name in r.budgets("rapport")]
    used = {row[0]: row[-1] / 1000 for row in results.cost().rows}
    ours = used.pop("Rapport")
    return (
        f"Left: success of Rapport rises from {span(success, 1)} percent as it may ask more often. "
        "At the same ask rate it matches the methods that ask the LLM about itself. "
        f"Right: {ours:.1f} thousand tokens for the first step with Rapport, {span(used.values(), 1)} thousand with the others."
    )


def istas_words() -> str:
    gains = [row[4].value for row in results.second_dataset_gains().rows]
    return (
        "On ISTAS, a log of mobile searches, Rapport opens the right app more often than nine other methods "
        f"at the same ask rate, by {span(gains, 1)} points."
    )


keep = _two("keep", keep_words, pairs, again, (440, 40, 232), (232, 232))
ask = _two("ask", ask_words, curve, tokens, (506, 30, 318), (318, 266))

assert len(BACKBONES) == 6 and len(results.second_dataset_gains().rows) == 9
