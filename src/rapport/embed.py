"""Sentence embeddings for requests and past episodes.

Anything callable as ``embedder(texts, query=bool) -> array`` with unit-length rows works. The paper uses
Qwen3-Embedding-0.6B; `HashEmbedder` needs no download and is meant for demos and tests.
"""

from __future__ import annotations

import zlib
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

import numpy as np


class Embedder(Protocol):
    def __call__(self, texts: Sequence[str], query: bool = False) -> np.ndarray: ...


class HashEmbedder:
    """Hashed character n-grams. Similar wording gives a high cosine; synonyms do not."""

    def __init__(self, dim: int = 2048, sizes: Sequence[int] = (2, 3, 4)) -> None:
        self.dim, self.sizes = dim, tuple(sizes)

    def __call__(self, texts: Sequence[str], query: bool = False) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), np.float32)
        for row, text in zip(out, texts, strict=True):
            padded = f" {text.lower().strip()} "
            for n in self.sizes:
                for i in range(len(padded) - n + 1):
                    row[zlib.crc32(padded[i : i + n].encode()) % self.dim] += 1
        return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


class QwenEmbedder:
    """Qwen3-Embedding through sentence-transformers (``pip install -e ".[embed]"``)."""

    def __init__(self, model: str = "Qwen/Qwen3-Embedding-0.6B", device: str | None = None) -> None:
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model, device=device)

    def __call__(self, texts: Sequence[str], query: bool = False) -> np.ndarray:
        prompt = {"prompt_name": "query"} if query else {}
        return self.model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False, **prompt)


class Cached:
    """Remembers every vector, in memory and optionally in one ``.npz`` file."""

    def __init__(self, embedder: Embedder, path: str | Path | None = None) -> None:
        self.embedder, self.path = embedder, Path(path) if path else None
        self.vectors: dict[tuple[bool, str], np.ndarray] = {}
        if self.path and self.path.is_file():
            with np.load(self.path) as z:
                for name in ("query", "record"):
                    if name in z:
                        self.vectors |= {(name == "query", str(t)): v for t, v in zip(z[name], z[f"{name}_vectors"], strict=True)}

    def __call__(self, texts: Sequence[str], query: bool = False) -> np.ndarray:
        new = [t for t in dict.fromkeys(texts) if (query, t) not in self.vectors]
        if new:
            self.vectors |= {(query, t): v for t, v in zip(new, self.embedder(new, query=query), strict=True)}
        return np.stack([self.vectors[query, t] for t in texts])

    def save(self) -> None:
        if self.path:
            out = {}
            for name, flag in (("query", True), ("record", False)):
                rows = {t: v for (q, t), v in self.vectors.items() if q is flag}
                if rows:
                    out |= {name: np.array(list(rows)), f"{name}_vectors": np.stack(list(rows.values()))}
            np.savez_compressed(self.path, **out)
