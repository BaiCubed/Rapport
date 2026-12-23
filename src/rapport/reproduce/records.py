"""Read the recorded outcomes: for every method and episode, whether it asked and whether the first app was right.

A record holds numbers only. Users and episodes are running indices; there are no requests, app names, places or dates.

Method names read ``[setting/]method[.variant][@budget]``. For example ``cold3/rapport.frozen@40`` is Rapport for a user
with three past episodes, with nothing kept from the answers, and a budget of questions for 40% of the requests.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import cache
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

import numpy as np

from .stats import episode_weights

BACKBONES = {
    "qwen3-vl-2b": "Qwen3-VL-2B",
    "qwen3-vl-4b": "Qwen3-VL-4B",
    "qwen3-vl-8b": "Qwen3-VL-8B",
    "qwen3-vl-32b": "Qwen3-VL-32B",
    "internvl3-8b": "InternVL3-8B",
    "gemma-3-12b": "Gemma-3-12B",
}
QWEN = ("qwen3-vl-2b", "qwen3-vl-4b", "qwen3-vl-8b")


def folder() -> Path:
    """The artifacts folder: $RAPPORT_ARTIFACTS, ./artifacts, or the one of this checkout."""
    places = [Path("artifacts"), Path(__file__).resolve().parents[3] / "artifacts"]
    if "RAPPORT_ARTIFACTS" in os.environ:
        places.insert(0, Path(os.environ["RAPPORT_ARTIFACTS"]))
    for place in places:
        if (place / "episodes.npz").is_file():
            return place
    raise FileNotFoundError("no artifacts folder: run this in a clone of the repository or set RAPPORT_ARTIFACTS")


class Point(NamedTuple):
    """One method at one ask rate, per user."""

    csr: np.ndarray
    first_app: np.ndarray


@dataclass(frozen=True)
class Outcome:
    """One recorded method on one backbone."""

    name: str
    asked: np.ndarray  # per episode
    right: np.ndarray  # per episode: the first app is right, by answer or by own choice
    tokens: float  # prompt and completion tokens of the first step, mean per episode
    ask_rate: float  # percent of the episodes
    csr: np.ndarray  # per user
    first_app: np.ndarray  # per user, percent


class Runs:
    """Recorded methods of one backbone, on the same episodes."""

    def __init__(self, data: dict[str, np.ndarray], user: np.ndarray, chunk: np.ndarray, start: np.ndarray, success: np.ndarray) -> None:
        """
        data: one row per method: its name (policy), packed bits (asked, right, alone, rule) and tokens.
        user, chunk: per episode. start, success: the steps after the first one; episode i has success[start[i]:start[i + 1]].
        """
        self.data, self.user, self.chunk = data, user, chunk
        self.names = {str(name): i for i, name in enumerate(data["policy"])}
        self.steps = 1 + np.diff(start)
        weights = [episode_weights(n) for n in self.steps]
        self._first = np.array([w[0] for w in weights])
        self._later = np.array([w[1:] @ success[s : s + len(w) - 1] for w, s in zip(weights, start, strict=False)])

    def __contains__(self, name: str) -> bool:
        return name in self.names

    @cache  # noqa: B019  (a Runs object lives as long as the process)
    def __getitem__(self, name: str) -> Outcome:
        asked, right = self.bits("asked", name), self.bits("right", name)
        tokens = float(self.data["tokens"][self.names[name]].mean())
        return Outcome(name, asked, right, tokens, 100 * float(asked.mean()), self.csr(right), self.first_app(right))

    def bits(self, field: str, name: str) -> np.ndarray:
        return np.unpackbits(self.data[field][self.names[name]])[: len(self.user)].astype(bool)

    def csr(self, right: np.ndarray) -> np.ndarray:
        """Cumulative success rate per user, given which first apps are right."""
        return 100 * self._sum(self._first * right + self._later) / self._sum(self.steps)

    def first_app(self, right: np.ndarray) -> np.ndarray:
        return 100 * self._sum(right) / self._sum(np.ones(len(self.user)))

    def _sum(self, per_episode: np.ndarray) -> np.ndarray:
        return np.bincount(self.user, per_episode)

    def budgets(self, *methods: str, up_to: float = np.inf) -> list[str]:
        """The recorded budgets of the given methods."""
        found = (n.rsplit("@", 1) for n in self.names if "@" in n)
        return [f"{m}@{b}" for m, b in found if m in methods and float(b.lstrip("e")) <= up_to]

    def at(self, method: str | list[str], rate: float) -> Point | None:
        """A method at an ask rate. Methods with budgets are interpolated between the two budgets around the rate
        and give None if there are none; methods without a budget are taken as they are."""
        if isinstance(method, str) and method in self:
            return Point(self[method].csr, self[method].first_app)
        names = self.budgets(method) if isinstance(method, str) else method
        points = sorted((self[n].ask_rate, n) for n in names)
        for (low, a), (high, b) in pairwise(points):
            if low <= rate <= high and high > low:
                w, a, b = (rate - low) / (high - low), self[a], self[b]
                return Point(a.csr + w * (b.csr - a.csr), a.first_app + w * (b.first_app - a.first_app))
        return None

    def nearest(self, method: str | list[str], rate: float) -> Outcome:
        """The recorded budget whose ask rate is closest."""
        names = [method] if isinstance(method, str) else method
        return min((self[n] for n in names), key=lambda o: abs(o.ask_rate - rate))


@cache
def runs(backbone: str, condition: str = "", split: str = "test", later: str = "later") -> Runs:
    """The records of one backbone. condition: a robustness run such as ``wrong-20`` or ``chunks-2``."""
    main, short = _read(f"{split}/{backbone}.npz"), {"test": "test", "validation": "val"}[split]
    data = _read(f"robustness/{backbone}.{condition}.npz") if condition else main
    user, chunk = (episodes()[f"{short}_{key}"].astype(int) for key in ("user", "chunk"))
    return Runs(data, user, chunk, main[f"{later}_start"], np.unpackbits(main[later]).astype(float))


@cache
def second_dataset(backbone: str) -> Runs:
    """The records on ISTAS: mobile searches of 76 people, one step per episode."""
    data = _read(f"istas/{backbone}.npz")
    user = data["user"].astype(int)
    return Runs(data, user, data["chunk"].astype(int), np.zeros(len(user) + 1, int), np.zeros(0))


@cache
def episodes() -> dict[str, np.ndarray]:
    """What does not depend on a model: history sizes, repeated requests, and predictors without a model."""
    return _read("episodes.npz")


def _read(name: str) -> dict[str, np.ndarray]:
    with np.load(folder() / name) as z:
        return {key: z[key] for key in z}
