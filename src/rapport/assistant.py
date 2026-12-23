"""Put Rapport around any agent that can name an app: decide, ask when unsure, keep the answer."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .features import candidates
from .memory import Episode, Memory, Rule, as_time
from .ranker import Ranker


@dataclass
class Turn:
    """One request and what to do about it."""

    request: str
    app: str  # the app to open
    risk: float  # 1 - probability that it is the right one
    ask: bool  # True: ask the user first
    rule: Rule | None = None  # the earlier answer that this request repeats
    options: list[tuple[str, float]] = field(default_factory=list)  # candidate apps with their probabilities, best first
    time: datetime | None = None
    place: str = ""


class Assistant:
    """
    >>> me = Assistant(Memory(), budget=0.3)
    >>> prompt = me.evidence("call a car")                      # 1. show this to your agent
    >>> turn = me.decide("call a car", "Ride A", 0.55)          # 2. its app and confidence go in
    >>> if turn.ask: me.answer(turn, "Ride B")                  # 3. the answer becomes a rule
    >>> me.finish(turn, ["open_app('Ride B')", "tap('Home')"])  # 4. the finished task joins the memory
    """

    def __init__(self, memory: Memory | None = None, ranker: Ranker | str | Path = "qwen3-vl-4b", budget: float = 0.3) -> None:
        """budget: share of requests the user is willing to be asked about, 0 to never ask.

        The thresholds of the paper hold for a long history; a new user is asked more often. To keep the budget from the
        first day on, pass ``Ranker.load("qwen3-vl-4b", budgets="cold3")``.
        """
        self.memory = memory or Memory()
        self.ranker = ranker if isinstance(ranker, Ranker) else Ranker.load(ranker)
        self.budget = budget

    def evidence(self, request: str) -> str:
        """Similar episodes, app skill cards and confirmed choices, as text for the agent's prompt."""
        return self.memory.evidence(request)

    def decide(
        self, request: str, guess: str | None, confidence: float = 0.75, time: datetime | str | None = None, place: str = ""
    ) -> Turn:
        """Combine the agent's guess with the memory. No model call: one logistic model over 22 features."""
        time = as_time(time)
        found = candidates(self.memory, request, guess, confidence, time, place)
        choice = self.ranker.choose(found, guess)
        rule = next(iter(self.memory.confirmed(request, 1)), None)
        if rule and self.memory.same_app(guess, rule.app):  # the agent follows what the user confirmed before
            app, ask = guess, False
        else:
            app, ask = choice.app, choice.risk > self.ranker.threshold(self.budget)
        options = sorted(zip(map(self.memory.name, found.apps), choice.scores.tolist(), strict=True), key=lambda o: -o[1])
        return Turn(request, self.memory.name(app), choice.risk, ask, rule, options, time, place)

    def answer(self, turn: Turn, app: str) -> Rule:
        """The user named the app: open it now, and keep the answer for similar requests."""
        turn.app = app
        return self.memory.confirm(turn.request, app, turn.time)

    def finish(self, turn: Turn, actions: list[str] | tuple[str, ...] = (), note: str = "") -> Episode:
        """Remember the finished task."""
        episode = Episode(turn.app, turn.request, actions, turn.time, turn.place, note)
        self.memory.add(episode)
        return episode
