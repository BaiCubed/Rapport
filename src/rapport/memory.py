"""What the agent knows about one user: past episodes, app skill cards and confirmed rules."""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
from pathlib import Path

import numpy as np

from .embed import Cached, Embedder, HashEmbedder
from .text import BM25, app_key, same_app, top

NEIGHBOURS = 10  # similar episodes that may propose an app


def as_time(value: str | datetime | None) -> datetime | None:
    """Accepts a datetime, an ISO string or the benchmark's ``20250414_193000``."""
    if not value or isinstance(value, datetime):
        return value or None
    digits = re.sub(r"\D", "", value)[:14]
    return datetime.strptime(digits.ljust(14, "0"), "%Y%m%d%H%M%S") if len(digits) >= 8 else None


def clock(time: datetime | None) -> str:
    return time.strftime("%Y-%m-%d %H:%M") if time else ""


def part_of_day(time: datetime | None) -> str:
    return ("night", "morning", "afternoon", "evening")[time.hour // 6] if time else ""


@dataclass(frozen=True)
class Episode:
    """One finished task: the request, the app it was done in and the steps taken there."""

    app: str
    request: str
    actions: tuple[str, ...] = ()
    time: datetime | None = None
    place: str = ""
    note: str = ""
    id: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "time", as_time(self.time))
        object.__setattr__(self, "actions", tuple(self.actions))

    def __str__(self) -> str:
        note = f" | pref={self.note}" if self.note else ""
        return f"[{self.app}] task={self.request!r} -> actions={' -> '.join(self.actions)}{note}"


@dataclass
class SkillCard:
    """How this user uses one app."""

    app: str
    uses: int = 0
    last: datetime | None = None
    places: Counter = field(default_factory=Counter)
    times: Counter = field(default_factory=Counter)
    requests: list[str] = field(default_factory=list)

    def add(self, episode: Episode) -> None:
        self.uses += 1
        self.last = episode.time or self.last
        self.places[episode.place] += 1
        self.times[part_of_day(episode.time)] += 1
        if episode.request and episode.request not in self.requests:
            self.requests.append(episode.request)

    @property
    def text(self) -> str:
        return f"{self.app} {' '.join(self.requests[-12:])}"

    def __str__(self) -> str:
        usual = [", ".join(x for x, _ in c.most_common(2) if x) or "-" for c in (self.places, self.times)]
        return (
            f"[{self.app}] used {self.uses}x, last {clock(self.last)}, usual place: {usual[0]}, "
            f"usual time: {usual[1]}; e.g. {'; '.join(self.requests[-4:])}"
        )


@dataclass(frozen=True)
class Rule:
    """An answer the user gave: for requests like this one, use this app."""

    request: str
    app: str
    time: datetime | None = None
    count: int = 1

    def __str__(self) -> str:
        when = f" {clock(self.time)}" if self.time else ""
        return f"For a request like '{self.request}' the user chose {self.app} (confirmed{when})"


@dataclass(frozen=True)
class Neighbours:
    """Similarity of one request to every past episode, and the most similar ones."""

    bm25: np.ndarray
    cosine: np.ndarray
    by_words: list[int]
    by_meaning: list[int]


class Memory:
    """The personal memory of one user. It never mixes users and can be saved, inspected and edited."""

    def __init__(
        self,
        episodes: Iterable[Episode] = (),
        embedder: Embedder | None = None,
        aliases: dict[str, str] | None = None,
        match: float = 0.75,
        recall: int = 5,
        hybrid: bool = True,
        same_app: Callable[[str | None, str | None], bool] = same_app,
        newest_wins: bool = False,
        min_count: int = 1,
    ) -> None:
        """
        match: cosine from which a request counts as a repeat of a confirmed one.
        hybrid: search by words and meaning; False searches by words only (some baselines).
        same_app: when two names mean the same app; `rapport.exact_app` is stricter than the default.
        newest_wins, min_count: optional safeguards against wrong answers (a contradicting answer replaces the
        rule; a rule is used after this many equal answers). The defaults are the method of the paper.
        """
        self.embed = embedder if isinstance(embedder, Cached) else Cached(embedder or HashEmbedder())
        self.aliases = dict(aliases or {})
        self.match, self.recall_size, self.hybrid, self.same_app = match, recall, hybrid, same_app
        self.newest_wins, self.min_count = newest_wins, min_count
        self.episodes: list[Episode] = []
        self.cards: dict[str, SkillCard] = {}
        self.rules: list[Rule] = []
        for episode in episodes:
            self.add(episode)

    # -- grow --------------------------------------------------------------------------------------------------
    def add(self, episode: Episode) -> None:
        """Remember a finished episode."""
        self.episodes.append(episode)
        app = self.canonical(episode.app)
        self.cards.setdefault(app, SkillCard(app)).add(episode)
        self._index = self._last = None

    def confirm(self, request: str, app: str, time: datetime | str | None = None) -> Rule:
        """Keep the user's answer as a rule."""
        rule = Rule(request, app, as_time(time))
        old = self._closest_rule(request) if self.newest_wins else None
        if old is None:
            self.rules.append(rule)
        else:
            if self.same_app(self.rules[old].app, app):
                rule = replace(self.rules[old], time=rule.time, count=self.rules[old].count + 1)
            self.rules[old] = rule
        return rule

    def forget(self, item: Rule | Episode) -> None:
        """Delete one rule or one episode."""
        if isinstance(item, Rule):
            self.rules.remove(item)
            return
        kept = [e for e in self.episodes if e is not item]
        self.episodes, self.cards = [], {}
        for episode in kept:
            self.add(episode)
        self._index = self._last = None

    # -- search ------------------------------------------------------------------------------------------------
    _index: tuple | None = None
    _last: tuple | None = None

    def canonical(self, app: str | None) -> str:
        """One key per app, whatever name was used for it."""
        key = app_key(app)
        return self.aliases.get(key, key)

    def name(self, app: str | None) -> str:
        """The app's name as this user's episodes spell it."""
        key = self.canonical(app)
        return next((e.app for e in reversed(self.episodes) if self.canonical(e.app) == key), app or "")

    def neighbours(self, request: str) -> Neighbours:
        if self._last and self._last[0] == request:
            return self._last[1]
        if self._index is None:
            cards = list(self.cards.values())
            vectors = self.embed([e.request for e in self.episodes]) if self.hybrid and self.episodes else None
            self._index = BM25([str(e) for e in self.episodes]), vectors, BM25([c.text for c in cards]), cards
        words, vectors, *_ = self._index
        bm25 = words.scores(request)
        cosine = np.zeros(len(bm25))
        if vectors is not None:
            cosine = (vectors @ self.embed([request], query=True)[0]).astype(float)
        found = Neighbours(bm25, cosine, [i for i in top(bm25, NEIGHBOURS) if bm25[i] > 0], top(cosine, NEIGHBOURS) if self.hybrid else [])
        self._last = request, found
        return found

    def recall(self, request: str, k: int | None = None) -> list[Episode]:
        """The most similar past episodes: reciprocal-rank fusion of BM25 and embeddings."""
        if not self.episodes:
            return []
        k, near = k or self.recall_size, self.neighbours(request)
        if not self.hybrid:
            return [self.episodes[i] for i in top(near.bm25, k)]
        rank_words, rank_meaning = (np.argsort(top(s, len(s))) for s in (near.bm25, near.cosine))
        fused = 1 / (10 + rank_meaning) + np.where(near.bm25 > 0, 1 / (10 + rank_words), 0)
        return [self.episodes[i] for i in top(fused, k)]

    def skills(self, request: str, k: int = 3) -> list[SkillCard]:
        """Skill cards that share words with the request."""
        if not self.cards:
            return []
        self.neighbours(request)
        *_, index, cards = self._index
        scores = index.scores(request)
        return [cards[i] for i in top(scores, k) if scores[i] > 0]

    def confirmed(self, request: str, k: int = 2) -> list[Rule]:
        """Rules whose request means the same as this one, best match first."""
        if not self.rules:
            return []
        if self.hybrid:
            scores, least, rules = self._rule_cosines(request)[::-1], self.match, self.rules[::-1]  # ties: newest first
        else:
            newest = {(r.request, r.app): r for r in self.rules}
            scores, least = BM25([f"{r.request} {r.app}" for r in self.rules]).scores(request), 1e-12
            rules = [newest[r.request, r.app] for r in self.rules]
        return [rules[i] for i in top(scores, k) if scores[i] >= least and rules[i].count >= self.min_count]

    def _rule_cosines(self, request: str) -> np.ndarray:
        vectors = self.embed([r.request for r in self.rules] + [request], query=True)
        return np.round((vectors[:-1] @ vectors[-1]).astype(float), 6)

    def _closest_rule(self, request: str) -> int | None:
        if not self.rules:
            return None
        scores = self._rule_cosines(request)
        best = len(scores) - 1 - int(np.argmax(scores[::-1]))
        return best if scores[best] >= self.match else None

    # -- show --------------------------------------------------------------------------------------------------
    def recall_text(self, request: str) -> str:
        return _bullets("Retrieved Historical Episodes:", self.recall(request))

    def skill_text(self, request: str) -> str:
        return _bullets("User's app skill cards (from past usage):", self.skills(request))

    def rule_text(self, request: str) -> str:
        title = "User-confirmed choices (the user answered the assistant directly; follow them for similar requests):"
        return _bullets(title, self.confirmed(request))

    def evidence(self, request: str, skills: bool = True, rules: bool = True) -> str:
        """Everything the agent should read before it chooses an app."""
        blocks = [self.recall_text(request)]
        if skills and (cards := self.skill_text(request)):
            blocks.append(f"### Personal App Skill Cards\n{cards}")
        if rules and (choices := self.rule_text(request)):
            blocks.append(f"### User-Confirmed Choices\n{choices}")
        return "\n\n".join(b for b in blocks if b)

    # -- keep --------------------------------------------------------------------------------------------------
    def last(self, n: int) -> Memory:
        """A copy that only knows the last n episodes (a new user)."""
        return self.copy(self.episodes[-n:])

    def copy(self, episodes: Iterable[Episode] | None = None) -> Memory:
        new = Memory(
            self.episodes if episodes is None else episodes, self.embed, self.aliases, self.match, self.recall_size,
            self.hybrid, self.same_app, self.newest_wins, self.min_count,
        )  # fmt: skip
        new.rules = list(self.rules)
        return new

    def save(self, path: str | Path) -> None:
        """Write a readable JSON file; the user can check it and delete entries."""
        data = {k: [asdict(x) for x in getattr(self, k)] for k in ("episodes", "rules")} | {"aliases": self.aliases}
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path, **options) -> Memory:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        memory = cls([Episode(**row) for row in data["episodes"]], aliases=data["aliases"], **options)
        memory.rules = [Rule(**row | {"time": as_time(row["time"])}) for row in data["rules"]]
        return memory


def _bullets(title: str, items: Iterable[object]) -> str:
    lines = [f"- {item}" for item in items]
    return "\n".join([title, *lines]) if lines else ""
