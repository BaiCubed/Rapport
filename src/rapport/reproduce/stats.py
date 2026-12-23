"""Statistics of the paper: every comparison is paired over users and made at the same ask rate."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np


@dataclass(frozen=True)
class Gain:
    """A paired difference between two methods, averaged over users."""

    value: float
    low: float  # 95% bootstrap interval
    high: float
    p: float
    better: int  # users
    worse: int
    rate: float = 0.0  # ask rate of the comparison, percent
    p_holm: float | None = None

    @property
    def significant(self) -> bool:
        return (self.p if self.p_holm is None else self.p_holm) < 0.05

    @property
    def interval(self) -> str:
        return f"[{round(self.low, 2) + 0:.2f}, {round(self.high, 2) + 0:.2f}]"

    def __str__(self) -> str:
        return f"{self.value:+.2f}{'*' if self.significant else ''}"


def gain(diff: np.ndarray, rate: float = 0.0, rounds: int = 5_000, boots: int = 5_000) -> Gain:
    """Summary of one difference per user."""
    better, worse = int((diff > 1e-9).sum()), int((diff < -1e-9).sum())
    return Gain(float(diff.mean()), *bootstrap(diff, boots), permutation_test(diff, rounds), better, worse, rate)


def permutation_test(diff: np.ndarray, rounds: int = 5_000) -> float:
    """Two-sided sign-flip test of a mean difference of zero over users."""
    flipped = np.abs(_signs(rounds, len(diff)) @ diff / len(diff))
    return float((np.sum(flipped >= abs(diff.mean()) - 1e-12) + 1) / (rounds + 1))


def bootstrap(diff: np.ndarray, rounds: int = 5_000) -> tuple[float, float]:
    """95% interval of the mean difference, resampling users."""
    means = np.sort(diff[_picks(rounds, len(diff))].mean(1))
    return float(means[int(0.025 * rounds)]), float(means[int(0.975 * rounds) - 1])


def holm(gains: dict[str, Gain | None]) -> dict[str, Gain | None]:
    """Adjust the p-values of one family of comparisons; comparisons that could not be made stay None."""
    order = sorted((g.p, name) for name, g in gains.items() if g)
    adjusted, running = dict(gains), 0.0
    for i, (p, name) in enumerate(order):
        running = max(running, min(1.0, p * (len(order) - i)))
        adjusted[name] = replace(gains[name], p_holm=running)
    return adjusted


def episode_weights(steps: int, alpha: float = 0.6) -> np.ndarray:
    """Weights of the cumulative success rate: early steps count most, and they sum to the number of steps."""
    raw = np.exp(-alpha * np.arange(steps))
    return raw / raw.sum() * steps


def auroc(positive: np.ndarray, score: np.ndarray) -> float:
    """Probability that a positive case scores higher than a negative one; ties count half."""
    _, inverse, counts = np.unique(score, return_inverse=True, return_counts=True)
    ranks = (np.cumsum(counts) - (counts - 1) / 2)[inverse]
    n = positive.sum()
    return float((ranks[positive].sum() - n * (n + 1) / 2) / (n * (len(positive) - n)))


def calibration_error(right: np.ndarray, confidence: np.ndarray) -> float:
    """Expected calibration error over ten equal bins."""
    confidence = np.clip(confidence, 0, 1)
    bins = np.minimum((confidence * 10).astype(int), 9)
    return sum(abs(right[bins == b].mean() - confidence[bins == b].mean()) * (bins == b).mean() for b in np.unique(bins))


# The paper drew its random numbers from Python's random.Random(seed). RandomState([seed]) is the same stream.
@lru_cache(maxsize=8)
def _signs(rounds: int, n: int) -> np.ndarray:
    return np.where(np.random.RandomState([0]).random_sample((rounds, n)) < 0.5, 1.0, -1.0)


@lru_cache(maxsize=8)
def _picks(rounds: int, n: int) -> np.ndarray:
    return (np.random.RandomState([1]).random_sample((rounds, n)) * n).astype(int)
