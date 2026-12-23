"""Run methods one by one and keep their records in a folder, so that a long evaluation can stop and go on."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..embed import Embedder
from ..reproduce.records import Runs
from ..reproduce.results import Table, versus
from .agent import Agent
from .androidintent import User
from .run import Record, later_steps, run


class Session:
    """
    folder/
      test/rapport@30.jsonl            one record per episode
      test/later.json                  success of the steps after the first one
      validation/p-true.never-ask.jsonl  scores that set the thresholds of other triggers
    """

    def __init__(self, load: Callable[[str], list[User]], agent: Agent, embedder: Embedder, folder: str | Path, **options) -> None:
        """load: returns the users of a split. options: passed on to `run`, e.g. ranker or answers_only."""
        self.users, self.agent, self.embedder = lru_cache(load), agent, embedder
        self.folder, self.options = Path(folder), options

    def records(self, name: str, split: str = "test") -> list[Record]:
        path = self.folder / split / f"{name.replace('/', '_')}.jsonl"
        if path.is_file():
            return [Record(**json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines()]
        options = self.options | ({"answers_only": False} if split == "validation" else {})  # it never applied to this split
        done = run(self.users(split), name, self.agent, self.embedder, validation=lambda n: self.records(n, "validation"), **options)
        _write(path, "".join(json.dumps(asdict(r)) + "\n" for r in done))
        return done

    def later(self) -> dict[str, list[bool]]:
        path = self.folder / "test/later.json"
        if not path.is_file():
            _write(path, json.dumps(later_steps(self.users("test"), self.agent)))
        return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, text: str) -> None:
    """All or nothing: a file exists only if it is complete."""
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_suffix(".part")
    draft.write_text(text, encoding="utf-8")
    draft.replace(path)


def read(folder: str | Path) -> Runs:
    """The test records of a folder in the same form as the paper's records, for the same statistics."""
    folder = Path(folder) / "test"
    methods = {}
    for path in sorted(folder.glob("*.jsonl")):
        rows = sorted((json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()), key=lambda r: (r["user"], r["episode"]))
        name = path.stem.replace("_", "/", 1) if path.stem.startswith("cold") else path.stem
        methods[name] = rows
    if not methods:
        raise FileNotFoundError(f"no records in {folder}")
    first = next(iter(methods.values()))
    ids = [r["episode"] for r in first]
    if any([r["episode"] for r in rows] != ids for rows in methods.values()):
        raise ValueError(f"the files in {folder} do not cover the same episodes")
    later = json.loads((folder / "later.json").read_text(encoding="utf-8")) if (folder / "later.json").is_file() else {}
    steps = [later.get(i, []) for i in ids]
    users = np.unique([r["user"] for r in first], return_inverse=True)[1]
    column = lambda key: np.array([[r[key] for r in rows] for rows in methods.values()])  # noqa: E731
    data = {key: np.packbits(column(key).astype(bool), axis=1) for key in ("asked", "right", "alone", "rule")}
    data |= {"policy": np.array(list(methods)), "tokens": column("tokens")}
    success = np.array([ok for row in steps for ok in row], float)
    return Runs(data, users, np.array([r["chunk"] for r in first]), np.cumsum([0, *map(len, steps)]), success)


def report(runs: Runs, against: str = "rapport") -> list[Table]:
    """How each method did, and the gain of Rapport over every other method at the ask rate of that method."""
    rows = [(n, o.ask_rate, float(o.first_app.mean()), float(o.csr.mean()), o.tokens) for n in runs.names for o in [runs[n]]]
    tables = [Table(("Method", "Asked %", "First app right %", "CSR", "Tokens"), rows, name="methods", title="Methods")]
    rows = []
    for name in runs.names:
        setting, _, base = name.rpartition("/")
        ours = f"{setting}/{against}" if setting else against
        if not base.startswith(against) and (g := versus(runs, ours, name, name)):
            rows.append((name, g.rate, g, g.interval, g.p, g.better, g.worse))
    if rows:
        columns = ("Other method", "Asked %", "CSR gain", "95% interval", "p", "Users better", "Users worse")
        tables.append(Table(columns, rows, name="gains", title=f"{against.capitalize()} minus the other method, at its ask rate"))
    return tables


def summary(records: Sequence[Record]) -> str:
    asked, right = (100 * np.mean([getattr(r, key) for r in records]) for key in ("asked", "right"))
    return f"{len(records)} episodes, {asked:.1f}% asked, first app right {right:.1f}%"
