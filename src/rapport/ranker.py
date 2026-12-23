"""The agent-memory ranker: a logistic model over 22 features that picks the app and says how risky the pick is."""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import numpy as np

from .features import NAMES, Candidates

GATE = 40  # with fewer episodes than this, use the model that also saw truncated histories


@dataclass(frozen=True)
class Logistic:
    """Standardised logistic regression."""

    mean: np.ndarray
    scale: np.ndarray
    coef: np.ndarray
    bias: float

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return 1 / (1 + np.exp(-((x - self.mean) / self.scale @ self.coef + self.bias)))

    @classmethod
    def fit(cls, x: np.ndarray, y: np.ndarray, c: float = 0.5, steps: int = 100) -> Logistic:
        """L2-regularised maximum likelihood with Newton's method (`c` as in scikit-learn)."""
        mean, scale = x.mean(0), x.std(0)
        scale = np.where(scale > 1e-12, scale, 1.0)
        z = np.column_stack([(x - mean) / scale, np.ones(len(x))])
        ridge = np.append(np.ones(x.shape[1]), 0.0)
        w = np.zeros(z.shape[1])
        for _ in range(steps):
            p = 1 / (1 + np.exp(-(z @ w)))
            slope = ridge * w + c * z.T @ (p - y)
            curve = np.diag(ridge) + c * (z * (p * (1 - p))[:, None]).T @ z
            step = np.linalg.solve(curve, slope)
            w -= step
            if np.abs(step).max() < 1e-10:
                break
        return cls(mean, scale, w[:-1], float(w[-1]))


@dataclass(frozen=True)
class Choice:
    app: str | None
    risk: float  # 1 - probability that the app is right
    scores: np.ndarray  # one probability per candidate


@dataclass(frozen=True)
class Example:
    """One past decision, to train a ranker."""

    user: str
    found: Candidates
    right: Sequence[bool]  # per candidate: it is the app that the user wanted
    last: int = 0  # the history was cut to this many episodes, as for a new user; 0 = not cut


class Ranker:
    """Two logistic models behind one gate, and the risk threshold for every ask budget."""

    def __init__(
        self, long: Logistic, short: Logistic, thresholds: dict[str, Sequence[float]], gate: float = GATE, budgets: str = "full"
    ) -> None:
        """thresholds[budgets][i] is the risk above which i + 1 percent of past decisions would have been asked."""
        self.long, self.short, self.gate, self.budgets = long, short, gate, budgets
        self.thresholds = {name: np.asarray(limits, float) for name, limits in thresholds.items()}
        self.folds: list[Ranker] = []  # after `fit`: one ranker per fold of users, trained without that fold

    def choose(self, found: Candidates, guess: str | None = None) -> Choice:
        """The most likely candidate and the risk of taking it without asking."""
        if not len(found):
            return Choice(guess, 1.0, np.zeros(0))
        episodes = np.expm1(found.x[0, NAMES.index("log_memory")])
        scores = (self.short if episodes < self.gate else self.long)(found.x)
        best = int(np.argmax(scores))
        app = guess if found.x[best, NAMES.index("agent_pick")] else found.apps[best]
        return Choice(app, float(1 - scores[best]), scores)

    def threshold(self, budget: float) -> float:
        """Ask when the risk is above this value. budget: share of decisions the user may be asked about."""
        if not 0 < budget < 1:
            return float("inf") if budget <= 0 else -1.0
        limits = self.thresholds[self.budgets]
        return float(np.interp(100 * budget, np.arange(1, len(limits) + 1), limits))

    # -- train -------------------------------------------------------------------------------------------------
    @classmethod
    def fit(cls, examples: Iterable[Example], folds: int = 5, gate: float = GATE) -> Ranker:
        """Train on decisions of many users. Thresholds come from users the scoring model has not seen."""
        examples = list(examples)
        users = {u: i % folds for i, u in enumerate(sorted({e.user for e in examples}))}
        everyone = cls(*(_fit(part) for part in _parts(examples)), {}, gate)
        risks: dict[str, list[float]] = {}
        for k in range(folds):
            seen, unseen = [], []
            for e in examples:
                (unseen if users[e.user] == k else seen).append(e)
            if seen and unseen:
                held_out = cls(*(_fit(part) for part in _parts(seen)), {}, gate)
                for e in unseen:
                    if len(e.found):
                        risks.setdefault(f"cold{e.last}" if e.last else "full", []).append(held_out.choose(e.found).risk)
                everyone.folds.append(held_out)
        everyone.thresholds = {name: budget_thresholds(found) for name, found in risks.items()}
        return everyone

    # -- keep --------------------------------------------------------------------------------------------------
    @classmethod
    def load(cls, name: str | Path = "qwen3-vl-4b", fold: int | None = None, budgets: str = "full") -> Ranker:
        """A ranker of the paper by backbone name, or your own file.

        fold: for the paper's users only, the model that never saw users of this fold.
        budgets: how the thresholds were calibrated: "full" on whole histories, "cold3" / "cold10" on the last 3 / 10 episodes.
            With "full" a new user is asked more often than the budget says; with "cold3" the budget holds.
        """
        path = Path(name)
        if path.suffix != ".json":
            path = resources.files("rapport") / "weights" / f"{name}.json"
            if not path.is_file():
                raise FileNotFoundError(f"no ranker named {name!r}; available: {', '.join(available())}")
        data = json.loads(path.read_text(encoding="utf-8"))
        if tuple(data["features"]) != NAMES:
            raise ValueError(f"{path} was trained with other features")
        if budgets not in data["thresholds"]:
            raise ValueError(f"{path} has no thresholds for {budgets!r}, only for {', '.join(data['thresholds'])}")
        pick = lambda part: _unpack(part["all"] if fold is None else part["folds"][fold])  # noqa: E731
        return cls(pick(data["long"]), pick(data["short"]), data["thresholds"], data["gate"], budgets)

    def save(self, path: str | Path) -> None:
        data = {
            "features": NAMES,
            "gate": self.gate,
            "long": {"all": _pack(self.long), "folds": [_pack(r.long) for r in self.folds]},
            "short": {"all": _pack(self.short), "folds": [_pack(r.short) for r in self.folds]},
            "thresholds": {name: limits.tolist() for name, limits in self.thresholds.items()},
        }
        Path(path).write_text(json.dumps(data, indent=1), encoding="utf-8")


def available() -> list[str]:
    """Backbones with a trained ranker in this package."""
    return sorted(p.name[:-5] for p in (resources.files("rapport") / "weights").iterdir() if p.name.endswith(".json"))


def budget_thresholds(risks: Sequence[float]) -> np.ndarray:
    """The risk at which 1, 2, ..., 100 percent of the given decisions would be asked."""
    ordered = np.sort(np.asarray(risks, float))[::-1]
    return np.array([ordered[min(len(ordered) - 1, round(b / 100 * len(ordered)))] for b in range(1, 101)])


def _parts(examples: list[Example]) -> tuple[list[Example], list[Example]]:
    return [e for e in examples if not e.last] or examples, examples


def _fit(examples: list[Example]) -> Logistic:
    examples = [e for e in examples if len(e.found)]
    x = np.concatenate([e.found.x for e in examples])
    y = np.concatenate([np.asarray(e.right, float) for e in examples])
    return Logistic.fit(x, y)


def _pack(model: Logistic) -> dict:
    return {k: np.asarray(getattr(model, k)).tolist() for k in ("mean", "scale", "coef", "bias")}


def _unpack(data: dict) -> Logistic:
    return Logistic(*(np.array(data[k]) for k in ("mean", "scale", "coef")), data["bias"])
