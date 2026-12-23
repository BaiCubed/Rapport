"""``rapport demo``: a week with a new user, in the terminal.

The memory, the embeddings, the ranker and every decision are real. The phone agent is a stand-in: it guesses an app from
a script unless its prompt holds a choice that the user confirmed, which it then follows.
"""

from __future__ import annotations

import re
import sys
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .assistant import Assistant, Turn
from .embed import Cached
from .memory import Episode, Memory

PAST = [
    Episode("WeChat", "Send Mom a photo of the lake", time="2025-04-07 19:05", place="home"),
    Episode("Meituan", "Order the usual milk tea", time="2025-04-08 15:20", place="office"),
    Episode("Bilibili", "Watch the new episode of the cooking show", time="2025-04-09 20:41", place="home"),
]
WEEK = [  # request, time, place, the stand-in agent's guess and confidence, the app the user has in mind
    ("Like the number two on the hot list", "2025-04-10 20:52", "home", "Weibo", 0.58, "Bilibili"),
    ("Order a milk tea like always", "2025-04-11 15:10", "office", "Meituan", 0.95, "Meituan"),
    ("Navigate to the airport", "2025-04-13 06:30", "home", "Google Maps", 0.72, "Amap"),
    ("Thumbs up for number two on today's hot list", "2025-04-13 21:30", "home", "Weibo", 0.61, "Bilibili"),
    ("How do I get to the airport", "2025-04-16 06:10", "home", "Google Maps", 0.70, "Amap"),
]
PURPLE, BLUE, AMBER, GREEN, GREY, BOLD = "38;5;98", "38;5;68", "38;5;172", "38;5;72", "38;5;245", "1"


def scripted_agent(prompt: str, guess: str, confidence: float) -> tuple[str, float]:
    """Stands in for the phone agent."""
    confirmed = re.search(r"the user chose (.+?) \(confirmed", prompt)
    return (confirmed[1], 0.91) if confirmed else (guess, confidence)


@dataclass(frozen=True)
class Moment:
    """One request of the week and what happened."""

    turn: Turn
    guess: str  # the agent's app
    sure: float  # and its confidence
    wanted: str  # what the user has in mind


def week(budget: float = 0.3) -> tuple[float, list[Moment]]:
    """Play the week. Returns the risk above which Rapport asks, and what happened at each request."""
    me = Assistant(Memory(PAST, Cached(_no_model, Path(__file__).with_name("demo.npz"))), budget=budget)
    moments = []
    for request, when, place, guess, confidence, wanted in WEEK:
        app, sure = scripted_agent(me.evidence(request), guess, confidence)
        turn = me.decide(request, app, sure, when, place)
        if turn.ask:
            me.answer(turn, wanted)
        me.finish(turn, [f"open_app({turn.app!r})"])
        moments.append(Moment(turn, app, sure, wanted))
    return me.ranker.threshold(budget), moments


def story(budget: float = 0.3) -> Iterator[list[tuple[str, str]]]:
    """The lines of the demo; a line is a list of (text, colour) pieces."""
    limit, moments = week(budget)
    yield [("Rapport", f"{BOLD};{PURPLE}"), (f"   a new user: the phone knows {len(PAST)} past tasks", GREY)]
    for moment in moments:
        turn = moment.turn
        yield []
        yield [(f"{turn.time:%a %H:%M}  ", GREY), (turn.request, BOLD)]
        yield [("           agent  ", GREY), (f"{moment.guess:<13}", BLUE), (f"{moment.sure:4.0%} sure", GREY)]
        bar = "━" * max(1, round(turn.risk * 20))
        yield [("           risk   ", GREY), (bar, PURPLE), ("─" * (20 - len(bar)), GREY), (f" {turn.risk:.2f}", "")]
        if turn.ask:
            yield [("           ask    ", PURPLE), (f"above {limit:.2f}: which app do you use for that?", "")]
            yield [("           you    ", AMBER), (moment.wanted, AMBER), ("   kept as a rule", GREY)]
        else:
            why = "you confirmed this before" if turn.rule else "your history agrees"
            yield [("           open   ", GREEN), (f"{turn.app:<13}", GREEN), (why, GREY)]
    yield []
    questions = sum(moment.turn.ask for moment in moments)
    yield [
        (f"{len(moments)} requests, {questions} questions.", BOLD),
        (" The guesses of the agent are scripted, the rest is computed.", GREY),
    ]


def show(pause: float = 0.35, colour: bool | None = None) -> None:
    colour = sys.stdout.isatty() if colour is None else colour
    for line in story():
        print("".join(f"\033[{style}m{text}\033[0m" if colour and style else text for text, style in line), flush=True)
        time.sleep(pause)


def _no_model(texts: Sequence[str], query: bool = False) -> np.ndarray:
    raise KeyError(f"the demo ships vectors for its own sentences only, not for {list(texts)}")
