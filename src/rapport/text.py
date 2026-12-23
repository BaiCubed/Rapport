"""Text helpers: a bilingual tokenizer, Okapi BM25 and app-name matching."""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence

import numpy as np

_LATIN = re.compile(r"[A-Za-z0-9]+")
_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")
_APP_SUFFIX = re.compile(r"(app|应用)$")


def tokenize(text: str) -> list[str]:
    """Lower-case Latin words, plus Chinese characters and pairs of neighbouring characters."""
    tokens = [word.lower() for word in _LATIN.findall(text or "")]
    for run in _CJK.findall(text or ""):
        tokens += run
        tokens += [run[i : i + 2] for i in range(len(run) - 1)]
    return tokens


class BM25:
    """Okapi BM25 with a positive IDF, so an app that a user opens every day still counts."""

    def __init__(self, documents: Sequence[str], k1: float = 1.5, b: float = 0.75) -> None:
        counts = [Counter(tokenize(doc)) for doc in documents]
        lengths = np.array([sum(c.values()) for c in counts], float)
        self.size, self.k1 = len(counts), k1
        self.norm = k1 * (1 - b + b * lengths / (lengths.mean() if self.size and lengths.any() else 1.0))
        postings: dict[str, tuple[list[int], list[int]]] = {}
        for i, count in enumerate(counts):
            for token, n in count.items():
                rows, freqs = postings.setdefault(token, ([], []))
                rows.append(i)
                freqs.append(n)
        self.postings = {
            t: (np.array(rows), np.array(freqs, float), math.log(1 + (self.size - len(rows) + 0.5) / (len(rows) + 0.5)))
            for t, (rows, freqs) in postings.items()
        }

    def scores(self, query: str) -> np.ndarray:
        """One score per document; 0 means that no token is shared."""
        out = np.zeros(self.size)
        for token in tokenize(query):
            if token in self.postings:
                rows, tf, idf = self.postings[token]
                out[rows] += idf * (tf * (self.k1 + 1) / (tf + self.norm[rows]))
        return out


def app_key(name: str | None) -> str:
    """Normalised app name: lower case, no spaces, no trailing "app"."""
    key = (name or "").lower().replace(" ", "")
    return _APP_SUFFIX.sub("", key) or key


def same_app(a: str | None, b: str | None) -> bool:
    """True if one name contains the other, e.g. "Bilibili" and "bilibili HD"."""
    a, b = app_key(a), app_key(b)
    return bool(a and b and (a in b or b in a))


def exact_app(a: str | None, b: str | None) -> bool:
    """True if the names are equal after normalisation. Use it when names are common words: "Google" is not "Google Maps"."""
    return bool(app_key(a)) and app_key(a) == app_key(b)


def top(scores: np.ndarray, k: int) -> list[int]:
    """Indices of the k largest scores; ties keep their order."""
    return np.argsort(-scores, kind="stable")[:k].tolist()
