"""`loop`: how Rapport decides, with the first request of `rapport demo` as the example."""

from __future__ import annotations

import math

from kit import NARROW, WIDE, Picture, n, width, wrap

from rapport.demo import week

ALT = (
    "How Rapport works. 1, guess: the phone agent names an app, and the memory of the user is searched for similar tasks. "
    "2, weigh: a small logistic model turns both into the risk of opening the wrong app, without another model call. "
    "3, open or ask: below the limit it opens the app, above the limit it asks which app the user means. "
    "4, remember: the answer becomes a rule. The agent sees it next time, and the question is skipped if the agent agrees."
)


def draw(theme: str) -> None:
    limit, moments = week()
    first = moments[0]
    (narrow if theme == "auto" else wide)(limit, first, theme)


def wide(limit, first, theme) -> None:
    p = Picture(WIDE, 372, theme, ALT)
    top, h = 1, 252
    p.boy(60, 41, 76)
    words(p, 2, 88, 118, 78, first.turn.request)
    panel(p, 148, top, 254, h, 1, "Guess")
    agent(p, 160, top + 42, 230, 94, first)
    memory(p, 160, top + 146, 230, 94)
    panel(p, 430, top, 202, h, 2, "Weigh")
    dial(p, 531, top + 134, 68, first.turn.risk, limit)
    p.text(531, top + 158, "risk of the wrong app", 13, "ink2", anchor="middle")
    p.text(531, top + 198, "logistic model, 22 signals", 13, "ink2", anchor="middle")
    free(p, 531, top + 226)
    panel(p, 660, top, 218, h, 3, "Open or ask")
    choices(p, 672, top + 42, 194, first)
    p.text(769, top + 226, "your ask budget sets the limit", 13, "ink2", anchor="middle")
    p.rect(148, 288, 730, 82, 16, "rapport4", "rapport3", 1.2)
    badge(p, 170, 312, 4, "Remember", "rapport")
    p.text(159, 345, "the answer", 13, "ink2")
    p.text(159, 361, "becomes a rule", 13, "ink2")
    rule(p, 290, 301, 286, 56, first)
    effects(p, 596, 324, 24)
    flow = 'class="flow"'
    p.arrow([(122, 127), (146, 127)], "ink3")
    p.arrow([(404, 127), (428, 127)], "ink3")
    p.arrow([(634, 127), (658, 127)], "ink3")
    p.arrow([(826, 254), (826, 286)], "rapport", 2, dash="5 5", more=flow)
    p.text(815, 275, "answer", 13, "rapport", "figtree-600", "end")
    p.arrow([(275, 286), (275, 255)], "rapport", 2, dash="5 5", more=flow)
    p.text(287, 275, "next time", 13, "rapport", "figtree-600")
    moving(p)
    p.save("loop")


def narrow(limit, first, theme) -> None:
    p = Picture(NARROW, 835, theme, ALT)
    w, middle = NARROW - 2, NARROW / 2
    p.boy(29, 30, 56)
    words(p, 66, 8, w - 66, 44, first.turn.request)
    y = 82
    panel(p, 1, y, w, 154, 1, "Guess")
    agent(p, 12, y + 42, 173, 100, first)
    memory(p, 195, y + 42, 173, 100)
    y += 182
    panel(p, 1, y, w, 142, 2, "Weigh")
    for i, line in enumerate(("risk of the wrong app,", "from a logistic model", "over 22 signals")):
        p.text(14, y + 58 + i * 18, line, 14, "ink2")
    free(p, 87, y + 122)
    dial(p, 292, y + 112, 64, first.turn.risk, limit)
    y += 170
    panel(p, 1, y, w, 192, 3, "Open or ask")
    choices(p, 12, y + 42, w - 22, first)
    p.text(14, y + 178, "your ask budget sets the limit", 13.5, "ink2")
    y += 220
    p.rect(1, y, w, 180, 16, "rapport4", "rapport3", 1.2)
    badge(p, 23, y + 24, 4, "Remember", "rapport")
    p.text(139, y + 29, "the answer becomes a rule", 13.5, "ink2")
    rule(p, 12, y + 44, w - 22, 58, first)
    effects(p, 16, y + 132, 28, 14.5)
    for at in (56, 238, 408, 628):
        p.arrow([(middle, at), (middle, at + 23)], "rapport" if at == 628 else "ink3", 2)
    moving(p)
    p.save("loop")


# -- the parts --------------------------------------------------------------------------------------------------
def panel(p: Picture, x, y, w, h, number, title) -> None:
    p.rect(x, y, w, h, 16, "pane", "grid", 1.2)
    badge(p, x + 22, y + 23, number, title)


def badge(p: Picture, x, y, number, title, fill="ink") -> None:
    p.circle(x, y, 10.5, fill)
    p.text(x, y + 4.9, str(number), 14, "page", "outfit-700", "middle")
    p.text(x + 18, y + 6, title, 17.5, "ink", "outfit-600")


def words(p: Picture, x, y, w, h, text) -> None:
    p.bubble(x, y, w, h, "left", "user4")
    lines = wrap(text, 14.2, "figtree-600", w - 22)
    for i, line in enumerate(lines):
        p.text(x + 12, y + h / 2 + 5 + (i - (len(lines) - 1) / 2) * 19, line, 14.2, "ink", "figtree-600")


def agent(p: Picture, x, y, w, h, first) -> None:
    p.rect(x, y, w, h, 12, "card", "agent2", 1.5)
    p.robot(x + 25, y + 27, 32, "ask")
    p.text(x + 47, y + 25, "phone agent", 14.5, "agent", "figtree-600")
    p.text(x + 47, y + 41, "sees the screen", 12.5, "ink2")
    p.text(x + 14, y + h - 26, first.guess, 16, "ink", "figtree-700")
    p.text(x + w - 14, y + h - 26, f"{first.sure:.0%} sure", 13, "ink2", anchor="end")
    p.rect(x + 14, y + h - 17, w - 28, 6, 3, "agent4")
    p.rect(x + 14, y + h - 17, (w - 28) * first.sure, 6, 3, "agent2")


def memory(p: Picture, x, y, w, h) -> None:
    p.rect(x, y, w, h, 12, "card", "user2", 1.5)
    p.store(x + 25, y + 27, 24)
    p.text(x + 47, y + 25, "your memory", 14.5, "user", "figtree-600")
    p.text(x + 47, y + 41, "tasks and rules", 12.5, "ink2")
    p.text(x + 14, y + h - 21, "nothing like it yet", 15, "ink", "figtree-600")


def dial(p: Picture, x, y, r, risk, limit) -> None:
    """Half a circle from 0 to 1, with a mark at the limit above which Rapport asks."""
    at = lambda v, q: (x - q * math.cos(math.pi * v), y - q * math.sin(math.pi * v))  # noqa: E731
    arc = lambda v: f"M{n(x - r)} {n(y)}A{n(r)} {n(r)} 0 0 1 {n(at(v, r)[0])} {n(at(v, r)[1])}"  # noqa: E731
    p.path(arc(1), None, "rapport3", 13, more='opacity=".55"')
    p.path(arc(risk), None, "rapport", 13)
    p.line(*at(limit, r - 12), *at(limit, r + 12), "ink", 2.2)
    p.text(at(limit, r + 19)[0], at(limit, r + 19)[1], "limit", 12, "ink2", anchor="end")
    p.text(x, y - 6, f"{risk:.2f}", 31, "ink", "outfit-600", "middle")


def free(p: Picture, x, y) -> None:
    long = width("no extra model call", 13.5, "figtree-600") + 22
    p.check(x - long / 2 + 8, y - 4.6, 8)
    p.text(x - long / 2 + 22, y, "no extra model call", 13.5, "good", "figtree-600")


def choices(p: Picture, x, y, w, first) -> None:
    p.text(x + 2, y + 8, "below the limit", 13, "ink2")
    p.rect(x, y + 17, w, 34, 10, "card", "line", 1.2)
    p.check(x + 19, y + 34, 8.5)
    p.text(x + 35, y + 39, "opens the app", 14.5, "ink", "figtree-600")
    p.text(x + 2, y + 74, "above the limit", 13, "ink2")
    p.robot(x + 13, y + 98, 27, "ask")
    p.bubble(x + 31, y + 83, 95, 31, "left", "filled")
    p.text(x + 78.5, y + 103.5, "Which app?", 14.5, "on", "figtree-600", "middle")
    long = width(first.wanted, 14.5, "figtree-700") + 26
    down = 84 if w > 250 else 121
    end = x + w - 32
    p.bubble(end - long, y + down, long, 31, "right", "user4")
    p.text(end - long / 2, y + down + 20.5, first.wanted, 14.5, "ink", "figtree-700", "middle")
    p.boy(x + w - 13, y + down + 14, 28)


def rule(p: Picture, x, y, w, h, first) -> None:
    p.rect(x, y, w, h, 12, "filled")
    p.bookmark(x + 25, y + h / 2, 24, "on")
    p.text(x + 47, y + h / 2 - 6, first.turn.request, 13.8, "on")
    p.arrow([(x + 48, y + h / 2 + 12), (x + 70, y + h / 2 + 12)], "on", 2, head=5.5)
    p.text(x + 78, y + h / 2 + 17.5, first.wanted, 16, "on", "figtree-700")


def effects(p: Picture, x, y, leading, size=13.8) -> None:
    for i, line in enumerate(("shown to the agent", "skips the question if the agent agrees")):
        p.check(x + 8, y + i * leading - 4.7, 7.5, "rapport")
        p.text(x + 23, y + i * leading, line, size, "ink", "figtree-600")


def moving(p: Picture) -> None:
    p.style += ["@keyframes flow{to{stroke-dashoffset:-20}}", ".flow{animation:flow 1.4s linear infinite}"]
