"""Candidate apps for one request, each described by 22 numbers.

The agent proposes one app; the memory proposes the apps of similar past episodes and of matching skill cards.
Nothing here looks at the correct answer.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import numpy as np

from .memory import Memory, part_of_day

TEMPERATURE = 0.05  # softmax temperature over cosine similarities
RECENT = 30  # "recently used" means within this many episodes

FEATURES = {
    "agent": (
        "agent_pick",  # the agent chose this app
        "agent_sure",  # ... times its confidence
        "agent_unsure",  # ... times 1 - confidence
        "agent_new",  # the agent chose it and the user never used it
    ),
    "memory": (
        "words_share",  # share of BM25 weight of similar episodes that used this app
        "meaning_share",  # the same with embedding similarity
        "both_share",  # product of the two
        "words_top1",  # the best BM25 match used this app
        "meaning_top1",  # the best embedding match used this app
        "max_cosine",
        "max_bm25",
        "card_top1",  # its skill card matches best
        "card_top3",
        "use_share",  # share of all episodes in this app
        "never_used",
        "staleness",  # how long ago it was last used, in episodes
        "n_candidates",
        "log_memory",  # log(1 + number of episodes)
    ),
    "context": (
        "place_share",  # share of episodes at the same place
        "daytime_share",  # share of episodes at the same time of day
        "recent_share",  # share of the last 30 episodes
        "place_similar",  # similar episodes at the same place that used this app
    ),
}
NAMES = tuple(name for group in FEATURES.values() for name in group)


@dataclass(frozen=True)
class Candidates:
    apps: list[str]
    x: np.ndarray  # one row per app, one column per name in NAMES

    def __len__(self) -> int:
        return len(self.apps)


def candidates(
    memory: Memory, request: str, guess: str | None, confidence: float, time: datetime | None = None, place: str = ""
) -> Candidates:
    """The agent's guess and every app that the memory proposes, without duplicates."""
    near, episodes, n, same_app = memory.neighbours(request), memory.episodes, len(memory.episodes), memory.same_app
    words, meaning = near.by_words, near.by_meaning
    cards = [card.app for card in memory.skills(request, 3)]
    apps: list[str] = []
    for app in [guess, *(memory.canonical(episodes[i].app) for i in words + meaning), *cards]:
        if app and not any(same_app(app, other) for other in apps):
            apps.append(app)

    daytime = part_of_day(time)
    at_place = np.array([bool(place) and e.place == place for e in episodes], bool)
    at_daytime = np.array([part_of_day(e.time) == daytime for e in episodes], bool)
    recent = np.arange(n) >= n - RECENT
    weights = {
        "words": (words, near.bm25[words]),
        "meaning": (meaning, np.exp((near.cosine[meaning] - near.cosine[meaning[0]]) / TEMPERATURE) if meaning else np.zeros(0)),
        "place": (np.flatnonzero(at_place), np.exp((near.cosine[at_place] - 1) / TEMPERATURE)),
    }

    rows = []
    for app in apps:
        used = {e.app: same_app(app, e.app) or same_app(app, memory.canonical(e.app)) for e in {e.app: e for e in episodes}.values()}
        mine = np.array([used[e.app] for e in episodes], bool)

        def share(kind: str, mine: np.ndarray = mine) -> float:
            index, weight = weights[kind]
            total = weight.sum()
            return float(weight[mine[index]].sum() / total) if total > 0 else 0.0

        picked = float(same_app(app, guess))
        by_words, by_meaning = share("words"), share("meaning")
        row = {
            "agent_pick": picked,
            "agent_sure": picked * confidence,
            "agent_unsure": picked * (1 - confidence),
            "agent_new": picked * (not mine.any()),
            "words_share": by_words,
            "meaning_share": by_meaning,
            "both_share": by_words * by_meaning,
            "words_top1": bool(words) and mine[words[0]],
            "meaning_top1": bool(meaning) and mine[meaning[0]],
            "max_cosine": near.cosine[mine].max(initial=-1.0) if mine.any() else 0.0,
            "max_bm25": np.log1p(near.bm25[mine].max()) if mine.any() else 0.0,
            "card_top1": bool(cards) and same_app(app, cards[0]),
            "card_top3": any(same_app(app, card) for card in cards),
            "use_share": mine.sum() / max(1, n),
            "never_used": not mine.any(),
            "staleness": (n - 1 - np.flatnonzero(mine)[-1]) / max(1, n) if mine.any() else 1.0,
            "n_candidates": len(apps),
            "log_memory": np.log1p(n),
            "place_share": (mine & at_place).sum() / max(1, at_place.sum()),
            "daytime_share": (mine & at_daytime).sum() / max(1, at_daytime.sum()),
            "recent_share": (mine & recent).sum() / max(1, recent.sum()),
            "place_similar": share("place"),
        }
        rows.append([float(row[name]) for name in NAMES])
    return Candidates(apps, np.array(rows, float).reshape(-1, len(NAMES)))
