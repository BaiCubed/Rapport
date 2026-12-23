"""`week`: what `rapport demo` prints, as a picture. Every number and decision comes from running the demo."""

from __future__ import annotations

from kit import NARROW, WIDE, Picture, width, wrap

from rapport.demo import PAST, Moment, week

SLOT = 2.6  # seconds that the highlight stays on one card
ALT = (
    "Five requests in one week. On Thursday Rapport asks which app the user means, because the risk is 0.96, and keeps the answer. "
    "On Sunday the same wish comes in other words, and it opens the right app without a question."
)


def draw(theme: str) -> None:
    limit, moments = week()
    if theme == "auto":
        narrow(limit, moments)
    else:
        wide(limit, moments, theme)


def wide(limit: float, moments: list[Moment], theme: str) -> None:
    w, h, gap, top = 164.0, 306.0, 14.5, 34.0
    p = Picture(WIDE, top + h + 64, theme, ALT)
    highlight(p, len(moments))
    p.text(1, 16, [(f"The phone knows {len(PAST)} past tasks. ", "ink2", None), ("Then a week goes by.", "ink", "figtree-600")], 14.5)
    long = p.text(WIDE - 1, 16, "above this mark, it asks", 13.5, "ink2", anchor="end")
    p.rect(WIDE - long - 10, 3, 2, 16, 1, "ink")
    left = [1 + i * (w + gap) for i in range(len(moments))]
    middle = [x + w / 2 for x in left]
    for x, m in zip(left, moments, strict=True):
        i, turn = moments.index(m), m.turn
        p.rect(x, top, w, h, 14, "card", "line", 1.2)
        p.text(x + 14, top + 25, f"{turn.time:%a}", 15.5, "ink", "figtree-700")
        p.text(x + w - 14, top + 25, f"{turn.time:%H:%M}", 13, "ink3", anchor="end")
        request(p, x + 10, top + 37, w - 20, 72, turn.request, 14.2, 18.5)
        p.robot(x + 24, top + 135, 26, "ask" if turn.ask else "happy")
        p.text(x + 43, top + 132, m.guess, 14.5, "agent", "figtree-600")
        p.text(x + 43, top + 148, f"{m.sure:.0%} sure", 12.5, "ink2")
        p.text(x + 14, top + 178, "risk", 13, "ink2")
        p.text(x + w - 14, top + 178, f"{turn.risk:.2f}", 14.5, "ink", "figtree-700", "end")
        gauge(p, x + 14, top + 187, w - 28, turn.risk, limit)
        y = top + 212
        if turn.ask:
            p.bubble(x + 10, y, 98, 30, "left", "filled")
            p.text(x + 59, y + 20, "Which app?", 14, "on", "figtree-600", "middle")
            long = width(m.wanted, 14, "figtree-700") + 26
            p.bubble(x + w - 10 - long, y + 37, long, 30, "right", "user4")
            p.text(x + w - 10 - long / 2, y + 57, m.wanted, 14, "ink", "figtree-700", "middle")
        else:
            p.check(x + 24, y + 17, 10)
            p.text(x + 41, y + 22, "opens", 14, "ink2")
            p.text(x + 14, y + 47, m.turn.app, 16.5, "ink", "figtree-700")
            p.text(x + 14, y + 65, reason(moments, i), 12.5, "ink2")
        frame(p, x, top, w, h, 14, i, len(moments))
    base = top + h
    for i, j, depth in ((0, 3, 78), (2, 4, 58)):  # the answer that decided the later request
        assert moments[j].turn.rule.app == moments[i].wanted
        d = f"M{middle[i]} {base + 12}C{middle[i]} {base + depth} {middle[j]} {base + depth} {middle[j]} {base + 11}"
        p.path(d, None, "rapport2", 2, "1 6.5", 'class="flow"')
        p.head(middle[j], base + 4, -90, "rapport2", 6.5)
    p.text((middle[0] + middle[3]) / 2, base + 50, "remembered", 13, "rapport", "figtree-600", "middle")
    for i in (0, 2):
        kept(p, middle[i], base)
    p.style += ["@keyframes flow{to{stroke-dashoffset:-15}}", ".flow{animation:flow 1.1s linear infinite}"]
    p.save("week")


def narrow(limit: float, moments: list[Moment]) -> None:
    w, h, gap, top = NARROW - 2.0, 178.0, 12.0, 54.0
    p = Picture(NARROW, top + len(moments) * (h + gap) - gap + 1, "auto", ALT)
    highlight(p, len(moments))
    p.text(1, 16, [(f"The phone knows {len(PAST)} past tasks. ", "ink2", None), ("Then a week goes by.", "ink", "figtree-600")], 14.5)
    p.rect(2, 26, 2, 16, 1, "ink")
    p.text(11, 39, "above this mark, it asks", 13.5, "ink2")
    for i, m in enumerate(moments):
        x, y, turn = 1.0, top + i * (h + gap), m.turn
        p.rect(x, y, w, h, 14, "card", "line", 1.2)
        p.text(x + 14, y + 30, f"{turn.time:%a}", 16, "ink", "figtree-700")
        p.text(x + 14, y + 49, f"{turn.time:%H:%M}", 13.5, "ink3")
        request(p, x + 66, y + 10, w - 78, 50, turn.request, 15, 19)
        p.robot(x + 27, y + 84, 30, "ask" if turn.ask else "happy")
        p.text(x + 50, y + 81, m.guess, 15, "agent", "figtree-600")
        p.text(x + 50, y + 98, f"{m.sure:.0%} sure", 13, "ink2")
        p.text(x + 176, y + 81, "risk", 13.5, "ink2")
        p.text(x + w - 14, y + 81, f"{turn.risk:.2f}", 15, "ink", "figtree-700", "end")
        gauge(p, x + 176, y + 90, w - 190, turn.risk, limit)
        p.line(x + 14, y + 118, x + w - 14, y + 118, "grid")
        if turn.ask:
            p.bubble(x + 12, y + 132, 104, 32, "left", "filled")
            p.text(x + 64, y + 153, "Which app?", 14.5, "on", "figtree-600", "middle")
            long = width(m.wanted, 14.5, "figtree-700") + 28
            p.bubble(x + 128, y + 132, long, 32, "right", "user4")
            p.text(x + 128 + long / 2, y + 153, m.wanted, 14.5, "ink", "figtree-700", "middle")
            kept(p, x + w - 74, y + 148)
        else:
            p.check(x + 27, y + 148, 11)
            wide_ = p.text(x + 50, y + 153, [("opens ", "ink2", None), (turn.app, "ink", "figtree-700")], 15.5)
            p.text(x + 60 + wide_, y + 153, reason(moments, i), 13.5, "ink2")
        frame(p, x, y, w, h, 14, i, len(moments))
    p.save("week")


def request(p: Picture, x, y, w, h, text, size, leading) -> None:
    p.bubble(x, y, w, h, "right", "user4")
    lines = wrap(text, size, "figtree-600", w - 22)
    first = y + h / 2 - (len(lines) - 1) * leading / 2 + size * 0.35
    for i, line in enumerate(lines):
        p.text(x + 12, first + i * leading, line, size, "ink", "figtree-600")


def gauge(p: Picture, x, y, w, risk, limit) -> None:
    """The risk as a bar, and a mark at the limit above which Rapport asks."""
    p.rect(x, y, w, 8, 4, "rapport4")
    p.rect(x, y, max(8, w * risk), 8, 4, "rapport2" if risk <= limit else "rapport")
    p.rect(x + w * limit - 1, y - 4, 2, 16, 1, "ink")


def kept(p: Picture, x, y) -> None:
    p.rect(x - 61, y - 13, 122, 26, 13, "card", "rapport2", 1.6)
    p.bookmark(x - 45, y, 15)
    p.text(x + 9, y + 4.6, "kept as a rule", 13, "rapport", "figtree-600", "middle")


def reason(moments: list[Moment], i: int) -> str:
    rule = moments[i].turn.rule
    if rule is None:
        return "as in your history"
    told = next(m for m in moments if m.turn.ask and m.wanted == rule.app)
    return f"you said so on {told.turn.time:%A}"


def highlight(p: Picture, count: int) -> None:
    share = 100 / count
    p.style += [f"@keyframes on{{0%,{share:.0f}%{{opacity:1}}{share + 3:.0f}%,97%{{opacity:0}}100%{{opacity:1}}}}", ".on{opacity:0}"]
    p.style += [f".on{{animation:on {SLOT * count:.1f}s linear infinite}}"]


def frame(p: Picture, x, y, w, h, r, i, count) -> None:
    delay = (i - count) * SLOT - 0.6  # negative: the loop is already running when the picture appears
    p.rect(x, y, w, h, r, None, "rapport", 2.4, f'class="on" style="animation-delay:{delay:.1f}s"')
