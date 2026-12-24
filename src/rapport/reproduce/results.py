"""The results of the paper, one function each. Everything is computed from the records in ``artifacts/``.

CSR is the cumulative success rate, in percent. A gain is Rapport minus the other method, paired over 82 users and taken
at the same ask rate. A star means p < 0.05, adjusted with Holm's method where the paper adjusts it.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache, lru_cache
from itertools import pairwise

import numpy as np

from ..features import NAMES
from ..ranker import Logistic
from .records import BACKBONES, QWEN, Runs, episodes, folder, runs, second_dataset
from .stats import Gain, auroc, calibration_error, gain, holm

RESULTS: dict[str, Callable[[], Table]] = {}
PARTS = {  # headings of the page, by the first result below them
    "cold-start": "New users",
    "main": "Users with a long history",
    "ablation": "What matters",
    "robustness": "Robustness",
    "second-dataset": "Second dataset",
    "detection": "The ranker",
}
COLD, COLD10 = "cold3/self-ask", "cold10/self-ask"  # their ask rates are the matched rates for new users
KNOWN = "rapport@0"


@dataclass(frozen=True)
class Table:
    columns: tuple[str, ...]
    rows: list[tuple]
    note: str = ""
    name: str = field(default="", compare=False)
    title: str = field(default="", compare=False)

    def cells(self) -> list[list[str]]:
        return [[_text(v, column) for v, column in zip(row, self.columns, strict=True)] for row in self.rows]

    def numeric(self) -> list[bool]:
        """Which columns hold numbers, to be aligned on the right."""
        return [all(not isinstance(row[i], str) for row in self.rows) for i in range(len(self.columns))]

    def __str__(self) -> str:
        cells, numeric = self.cells(), self.numeric()
        width = [max(len(c) for c in column) for column in zip(self.columns, *cells, strict=True)]
        line = lambda row: "  ".join(c.rjust(w) if n else c.ljust(w) for c, w, n in zip(row, width, numeric, strict=True))  # noqa: E731
        lines = [line(self.columns), line(["-" * w for w in width]), *map(line, cells)]
        return "\n".join([self.title, "", *(x.rstrip() for x in lines), *(["", self.note] if self.note else [])])

    def markdown(self) -> str:
        rows = [self.columns, ["---:" if number else "---" for number in self.numeric()], *self.cells()]
        lines = ["| " + " | ".join(row) + " |" for row in rows]
        return "\n".join([f"### {self.title}", "", *lines, *(["", self.note] if self.note else [])])


def _text(value: object, column: str = "") -> str:
    if value is None:
        return "n/a"
    if not isinstance(value, float):
        return f"{value:,}" if isinstance(value, int) else str(value)
    if column == "p" and value < 0.001:
        return "<0.001"
    if column == "p" and value < 0.05 <= round(value, 3):
        return f"{value:.4f}"
    text = f"{value:.{3 if column == 'p' or column.startswith(('AUROC', 'ECE', 'Slope')) else 2}f}"
    return text.lstrip("-") if float(text) == 0 else text


def result(name: str, title: str) -> Callable:
    def register(function: Callable[[], Table]) -> Callable[[], Table]:
        @lru_cache(maxsize=1)
        def run() -> Table:
            table = function()
            return Table(table.columns, table.rows, table.note, name, title)

        run.__doc__, run.title = function.__doc__, title
        RESULTS[name] = run
        return run

    return register


def versus(r: Runs, ours: str | list[str], other: str | list[str], at: str | float, metric: str = "csr", **rounds) -> Gain | None:
    """ours - other at the ask rate of a recorded method (or at a given rate); None if a budget range does not cover it."""
    if isinstance(at, str) and at not in r:
        return None
    rate = at if isinstance(at, float) else r[at].ask_rate
    diff = _difference(r, ours, other, rate, metric)
    return None if diff is None else gain(diff, rate, **rounds)


def _difference(r: Runs, ours: str | list[str], other: str | list[str], rate: float, metric: str) -> np.ndarray | None:
    """Per user. For new users, the budgets calibrated on short histories count too."""
    wide = lambda m: r.budgets(m, f"{m}.cold-budget") if isinstance(m, str) and f"{m}.cold-budget@40" in r else m  # noqa: E731
    a, b = r.at(wide(ours), rate), r.at(wide(other), rate)
    return getattr(a, metric) - getattr(b, metric) if a and b else None


# -- cold start and evolution ----------------------------------------------------------------------------------
@result("cold-start", "The cold-start gap, and what questions give back")
def cold_start() -> Table:
    kinds = (
        ("full", "never", "agent.fixed-memory"),
        ("3 episodes", "never", "cold3/agent.fixed-memory"),
        ("3 episodes", "Rapport, budget 40%", "cold3/rapport.cold-budget@40"),
    )
    rows = []
    for b in QWEN:
        for history, asks, method in kinds:
            o = runs(b)[method]
            rows.append((BACKBONES[b], history, asks, o.ask_rate, float(o.first_app.mean()), float(o.csr.mean())))
    note = "The budget is calibrated on histories of three episodes. An answered request counts as right."
    return Table(("Backbone", "History", "Asks", "Asked %", "First app right %", "CSR"), rows, note)


TRIGGERS = {"Rapport": "rapport", "Confidence": "confidence", "P(True)": "p-true", "KnowNo": "knowno"}


def _evolving(r: Runs, trigger: str, start: int = 3) -> tuple[list[str], list[str]]:
    """Budgets of one trigger for new users: keeping the answers, and with everything frozen."""
    method = f"cold{start}/{TRIGGERS[trigger]}"
    return (
        r.budgets(method, f"{method}.cold-budget"),
        r.budgets(f"{method}.frozen", f"{method}.frozen.cold-budget"),
    )


@lru_cache(maxsize=1)
def evolution_cells() -> dict[tuple[str, str], np.ndarray]:
    """Per-user gain from keeping the answers, for every trigger and backbone whose ask rates can be matched."""
    cells = {}
    for trigger in TRIGGERS:
        for b in QWEN:
            r, rate = runs(b), runs(b)[COLD].ask_rate
            kept, frozen = (r.at(m, rate) for m in _evolving(r, trigger))
            if kept and frozen:
                cells[trigger, b] = kept.csr - frozen.csr
    return cells


@result("evolution", "Keeping the answers: evolving minus frozen, new users with three past episodes")
def evolution() -> Table:
    """The forest plot: 12 trigger-backbone pairs and the estimates pooled over users."""
    cells = evolution_cells()
    row = lambda name, model, g: (name, model, g, g.interval, g.p, g.better, g.worse)  # noqa: E731
    rows = [row(t, BACKBONES[b], gain(d, runs(b)[COLD].ask_rate)) for (t, b), d in cells.items()]
    pool = lambda ts: gain(np.mean([d for (t, _), d in cells.items() if t in ts], axis=0), 0.0, 20_000, 10_000)  # noqa: E731
    rows += [row(f"{t}, pooled", "all", pool([t])) for t in TRIGGERS]
    rows += [row("LLM triggers, pooled", "all", pool(list(TRIGGERS)[1:])), row("All, pooled", "all", pool(TRIGGERS))]
    note = "Pooled rows average the pairs within each user first, then test over the 82 users."
    return Table(("Trigger", "Backbone", "CSR gain", "95% interval", "p", "Users better", "Users worse"), rows, note)


@result("self-ask-evolution", "Keeping the answers under self-ask: fewer questions at about the same success")
def self_ask_evolution() -> Table:
    rows = []
    for b in QWEN:
        kept, frozen = runs(b)[COLD], runs(b)[f"{COLD}.frozen"]
        csr = float(kept.csr.mean() - frozen.csr.mean())
        rows.append((BACKBONES[b], kept.ask_rate, frozen.ask_rate, kept.ask_rate - frozen.ask_rate, csr))
    return Table(("Backbone", "Asked %, evolving", "Asked %, frozen", "Points", "CSR change"), rows)


KEPT = {
    "Nothing (frozen)": "frozen", "Answers, as rules": "no-growth", "Answers, as episodes in the memory": "answers-in-memory",
    "All finished episodes, no rules": "no-rules", "Episodes and rules (Rapport)": "",
}  # fmt: skip


def _keeping(r: Runs, variant: str) -> list[str]:
    method = "cold3/rapport"
    return _evolving(r, "Rapport")[variant == "frozen"] if variant in ("", "frozen") else r.budgets(f"{method}.{variant}")


@result("what-is-kept", "What is kept from the days before: gain over keeping nothing, new users with three past episodes")
def what_is_kept() -> Table:
    rows = []
    for label, variant in list(KEPT.items())[1:]:
        diffs = [_difference(runs(b), _keeping(runs(b), variant), _keeping(runs(b), "frozen"), runs(b)[COLD].ask_rate, "csr") for b in QWEN]
        pooled = gain(np.mean(diffs, axis=0), 0.0, 20_000, 10_000)
        rows.append((label, *(gain(d) for d in diffs), pooled, pooled.interval))
    note = (
        "At the ask rate of evolving self-ask. Pooled: averaged within each user over the three sizes, then tested over users. Unadjusted."
    )
    return Table(("Kept", *(BACKBONES[b] for b in QWEN), "Pooled", "95% interval"), rows, note)


@lru_cache(maxsize=1)
def repeated() -> np.ndarray:
    """Test episodes whose wish came up in an earlier quarter of the test period: same user, same app, cosine of at least 0.75."""
    later, earlier = episodes()["repeats"].astype(int).T
    chunk = episodes()["test_chunk"].astype(int)
    return np.isin(np.arange(len(chunk)), later[chunk[earlier] < chunk[later]])


def _asked_again(r: Runs, names: list[str], which: np.ndarray, rate: float) -> np.ndarray:
    """Per user with such requests: percent of them asked, between the two budgets around the ask rate."""
    count = lambda episodes: np.bincount(r.user[episodes], minlength=len(r[names[0]].csr))  # noqa: E731
    some = count(which) > 0
    share = lambda name: 100 * count(which & r[name].asked)[some] / count(which)[some]  # noqa: E731
    points = sorted((r[n].ask_rate, n) for n in names)
    low, high = next((a, b) for a, b in pairwise(points) if a[0] <= rate <= b[0] and a[0] < b[0])
    w = (rate - low[0]) / (high[0] - low[0])
    return (1 - w) * share(low[1]) + w * share(high[1])


@result("repeats", "Asked again: requests that repeat one of an earlier quarter, at the same overall ask rate (three past episodes)")
def repeats() -> Table:
    rows = []
    for label, variant in KEPT.items():
        found = [_asked_again(runs(b), _keeping(runs(b), variant), repeated(), runs(b)[COLD].ask_rate) for b in QWEN]
        rows.append((label, *(float(x.mean()) for x in found), float(np.mean(found))))
    note = f"Percent of the {repeated().sum()} repeated requests, averaged over the {len(found[0])} users who have some."
    return Table(("Kept", *(f"Asked again %, {b[9:].upper()}" for b in QWEN), "Mean"), rows, note)


@result("mechanism", "How a rule helps: gain over the frozen agent (Qwen3-VL-4B, three past episodes)")
def mechanism() -> Table:
    r = runs("qwen3-vl-4b")
    kept, frozen = _evolving(r, "Rapport")
    kinds = {
        "Only stops the repeated question": "cold3/rapport.only-mute",
        "Only shown to the agent": "cold3/rapport.only-show",
        "Both": kept,
    }
    return Table(("A rule ...", "CSR gain"), [(k, versus(r, v, frozen, COLD)) for k, v in kinds.items()])


@result("history-length", "The gain from keeping the answers by the number of past episodes")
def history_length() -> Table:
    rows = []
    for n in (3, 5, 10, 20, 40, None):
        prefix = f"cold{n}/" if n else ""
        g = [versus(runs(b), f"{prefix}rapport", f"{prefix}rapport.frozen", f"{prefix}self-ask", rounds=10_000, boots=2_000) for b in QWEN]
        rows.append((str(n or "full"), *(x for each in g for x in (each, each.interval))))
    columns = [x for b in QWEN for x in (BACKBONES[b], "95% interval")]
    return Table(("Past episodes", *columns), rows)


@result("low-ask-rates", "The gain from keeping the answers at every ask rate, new users with three past episodes")
def low_ask_rates() -> Table:
    rows = [(f"{rate}%", *(versus(runs(b), *_evolving(runs(b), "Rapport"), float(rate)) for b in QWEN)) for rate in range(10, 70, 10)]
    return Table(("Ask rate", *(BACKBONES[b] for b in QWEN)), rows)


@result("new-user-questions", "Questions per user until the first app is right as often as with a full history (three past episodes)")
def new_user_questions() -> Table:
    rows = []
    kinds = {f"Rapport, budget {x}%": f"cold3/rapport.cold-budget@{x}" for x in (30, 40, 50)} | {"Self-ask": COLD}
    for label, name in kinds.items():
        needed = []
        for b in QWEN:
            r = runs(b)
            target, asked = r["personal-rag"].first_app.mean(), 0
            for chunk in range(4):
                now = r.chunk == chunk
                asked += r[name].asked[now].sum()
                if 100 * r[name].right[now].mean() >= target:
                    needed.append(float(asked / len(r[name].csr)))
                    break
            else:
                needed.append(None)
        rows.append((label, *needed))
    note = (
        "Target: personal RAG with the full history, which never asks. It is checked after each quarter of the test period. "
        "An answered request counts as right. Most methods are above the target in the first quarter already, self-ask far above it. "
        "So a smaller number means fewer questions in that quarter, not faster learning."
    )
    return Table(("Method", *(BACKBONES[b] for b in QWEN)), rows, note)


@result("over-time", "Share of requests that become questions, chunk by chunk (Qwen3-VL-4B, three past episodes, budget 40%)")
def over_time() -> Table:
    r, rows = runs("qwen3-vl-4b"), []
    for label, name in {"Answers kept": "cold3/rapport@40", "Frozen": "cold3/rapport.frozen@40"}.items():
        rows.append((label, *(100 * float(r[name].asked[r.chunk == c].mean()) for c in range(4))))
    return Table(("Rapport", "Chunk 1", "Chunk 2", "Chunk 3", "Chunk 4"), rows)


# -- full history ----------------------------------------------------------------------------------------------
POINTS = {  # asking baselines without a budget
    "self-ask": "Self-ask", "self-ask.shared-memory": "Self-ask, shared memory", "confidence": "Confidence", "random": "Random asking",
    "two-path": "Two-path disagreement", "inquire-mobile": "InquireMobile", "verios": "VeriOS", "clam": "CLAM", "procot": "ProCoT",
    "self-ask.ranker-choice": "Self-ask trigger, our ranker",
}  # fmt: skip
SCORES = {"verbalized": "Verbalized confidence", "p-true": "P(True)", "semantic-entropy": "Semantic entropy", "knowno": "KnowNo",
          "memory-support": "Memory support only"}  # fmt: skip
MEMORIES = {
    "generative-agents": "Generative Agents", "memorybank": "MemoryBank", "user-profile": "LLM user profile", "him-agent": "HIM-Agent",
    "mobile-agent-e": "Mobile-Agent-E", "awm": "AWM", "personal-rag": "Personal RAG", "agent.shared-memory": "Same memory, no ranker",
    "llm-arbiter": "LLM arbiter",
}  # fmt: skip
WITHOUT = ("frozen", "no-rules", "no-growth", "only-mute", "only-show", "no-agent-features", "no-context-features", "no-memory-features")


def _registered(method: str) -> list[str]:
    """The budgets of the pre-registration for new users. 5, 10 and 15% were added with the corrected runs."""
    return [f"{method}@{x}" for x in (0, 20, 40, 60, 80)]


@lru_cache(maxsize=1)
def primary() -> dict[str, dict[str, Gain | None]]:
    """The two pre-registered hypotheses, adjusted over the three model sizes."""
    ours = [f"rapport@{x}" for x in (0, 20, 30, 40, 50)]
    first = {b: versus(runs(b), ours, "self-ask", "self-ask", rounds=20_000) for b in QWEN}
    second = {b: versus(runs(b), _registered("cold3/rapport"), _registered("cold3/rapport.frozen"), COLD, rounds=20_000) for b in QWEN}
    return {"H1": holm(first), "H2": holm(second)}


@cache
def secondary(backbone: str) -> dict[str, Gain | None]:
    """The other pre-registered comparisons, adjusted within one model size."""
    r, ours = runs(backbone), [f"rapport@{x}" for x in (0, 20, 30, 40, 50)]
    v = lambda a, b, at, metric="csr": versus(r, a, b, at, metric, rounds=20_000)  # noqa: E731
    points = ("self-ask.shared-memory", "confidence", "random", "two-path", "verios", "inquire-mobile")
    return holm(
        {"self-ask, first app": v(ours, "self-ask", "self-ask", "first_app")}
        | {p: v(ours, p, p) for p in points}
        | {p: v(ours, p, "self-ask") for p in ("memory-support", "rapport.frozen", "rapport.no-rules")}
        | {"self-ask.ranker-choice": v(ours, "self-ask.ranker-choice", "self-ask.ranker-choice")}
        | {p: v(KNOWN, p, 0.0) for p in ("agent.shared-memory", "personal-rag", "llm-arbiter")}
        | {
            COLD: v(_registered("cold3/rapport"), COLD, COLD),
            "cold10/rapport.frozen": v(_registered("cold10/rapport"), _registered("cold10/rapport.frozen"), COLD10),
            COLD10: v(_registered("cold10/rapport"), COLD10, COLD10),
            "cold3/agent": v("cold3/rapport@0", "cold3/agent", 0.0),
            "cold3/agent.fixed-memory": v("cold3/agent", "cold3/agent.fixed-memory", 0.0),
        }
    )


@cache
def exploratory(backbone: str) -> dict[str, Gain | None]:
    """The comparisons added after the pre-registered run, adjusted within each block and model."""
    r = runs(backbone)
    v = lambda a, b, at: versus(r, a, b, at, rounds=10_000, boots=2_000)  # noqa: E731
    asking = {p: v("rapport", p, p) for p in POINTS} | {p: v("rapport", p, "self-ask") for p in SCORES}
    memory = {p: v(KNOWN, p, 0.0) for p in MEMORIES if p in r}
    ablation = {f"rapport.{w}": v("rapport", f"rapport.{w}", "self-ask") for w in WITHOUT}
    ablation |= {f"cold3/rapport.{w}": v("cold3/rapport", f"cold3/rapport.{w}", COLD) for w in WITHOUT[:3]}
    ablation |= {f"rapport.{w}@0": v(KNOWN, f"rapport.{w}@0", 0.0) for w in WITHOUT[5:] if f"rapport.{w}@0" in r}
    return holm(asking) | holm(memory) | holm(ablation)


@result("main", "All methods with the full history on the three Qwen3-VL sizes")
def main() -> Table:
    """Baselines with a budget are read at the ask rate of self-ask. `Gain`: Rapport at the same ask rate."""
    rows = []
    for name, label in (MEMORIES | SCORES | POINTS).items():
        cells = []
        for b in QWEN:
            r = runs(b)
            rate = r[name if name in r else "self-ask"].ask_rate
            point = r.at(name, rate)
            difference = primary()["H1"][b] if name == "self-ask" else secondary(b).get(name) or exploratory(b)[name]
            cells += [rate if point else None, float(point.csr.mean()) if point else None, difference]
        rows.append((label, *cells))
    for budget in (0, 20, 30, 40, 50, 60, 70):
        found = [runs(b)[f"rapport@{budget}"] for b in QWEN]
        rows.append((f"Rapport, budget {budget}%", *(x for o in found for x in (o.ask_rate, float(o.csr.mean()), ""))))
    columns = [x for b in QWEN for x in (f"Asked %, {b[9:].upper()}", "CSR", "Gain")]
    return Table(("Method", *columns), rows)


@result("against-all", "Rapport minus every other method, pooled over the three model sizes, full history, same ask rate")
def against_all() -> Table:
    groups, rows = [{k: v for k, v in (POINTS | SCORES).items() if k not in ("self-ask.ranker-choice", "memory-support")}], []
    groups.append({k: v for k, v in MEMORIES.items() if k not in ("agent.shared-memory", "llm-arbiter")})
    for kind, names in zip(("asks", "never asks"), groups, strict=True):
        found = {}
        for name in names:
            ours = KNOWN if kind == "never asks" else "rapport"
            diffs = [_difference(runs(b), ours, name, runs(b)[name if name in runs(b) else "self-ask"].ask_rate, "csr") for b in QWEN]
            found[name] = gain(np.mean([d for d in diffs if d is not None], axis=0), 0.0, 20_000, 10_000)
        rows += [(names[n], kind, g, g.interval, g.p_holm) for n, g in sorted(holm(found).items(), key=lambda x: x[1].value)]
    note = "CLAM on 2B asks more often than any budget of Rapport and is left out there. Holm's method within each kind."
    return Table(("Method", "Kind", "CSR gain", "95% interval", "p"), rows, note)


@result("budget", "Rapport by ask budget, full history")
def budget() -> Table:
    rows = []
    for b in QWEN:
        before = None
        for x in (0, 20, 30, 40, 50, 60, 70):
            o = runs(b)[f"rapport@{x}"]
            csr = float(o.csr.mean())
            worth = (csr - before[1]) / (o.ask_rate - before[0]) if before else None
            rows.append((BACKBONES[b], f"{x}%", o.ask_rate, csr, float(o.first_app.mean()), worth, round(o.tokens)))
            before = o.ask_rate, csr
    note = "The last but one column: CSR gained per percentage point of requests asked, from one budget to the next."
    return Table(("Backbone", "Budget", "Asked %", "CSR", "First app right %", "CSR per point", "Tokens"), rows, note)


@result("rapport-vs-self-ask", "Rapport minus self-ask at the same ask rate, full history, three model sizes")
def rapport_vs_self_ask() -> Table:
    diffs = {b: runs(b).at("rapport", runs(b)["self-ask"].ask_rate).csr - runs(b)["self-ask"].csr for b in QWEN}
    found = {BACKBONES[b]: gain(d, runs(b)["self-ask"].ask_rate, 5_000, 5_000) for b, d in diffs.items()}
    found["All, pooled over users"] = gain(np.mean(list(diffs.values()), axis=0), 0.0, 20_000, 10_000)
    return Table(("Backbone", "CSR gain", "95% interval", "p"), [(k, g, g.interval, g.p) for k, g in found.items()], "Unadjusted p-values.")


@result("cost", "Cost of the first step at the same ask rate (Qwen3-VL-4B)")
def cost() -> Table:
    r, rows = runs("qwen3-vl-4b"), []
    calls = {"Self-ask": 0, "P(True)": 1, "KnowNo": 1, "Verbalized confidence": 1, "Semantic entropy": 5, "Rapport": 0}
    names = {"Self-ask": "self-ask"} | {v: k for k, v in SCORES.items()} | {"Rapport": "rapport"}
    for label, extra in calls.items():
        cells = []
        for prefix, rate in (("cold3/", r[COLD].ask_rate), ("", r["self-ask"].ask_rate)):
            name = prefix + names[label]
            budgets = _evolving(r, label)[0] if prefix and label in TRIGGERS else r.budgets(name)
            point = r.at(name if name in r else budgets, rate)
            cells += [float(point.csr.mean()), round(r.nearest(name if name in r else budgets, rate).tokens)] if point else [None, None]
        rows.append((label, extra, *cells))
    return Table(("Trigger", "Extra LLM calls", "CSR, 3 episodes", "Tokens, 3 episodes", "CSR, full", "Tokens, full"), rows)


@result("ablation", "What each part of Rapport adds")
def ablation() -> Table:
    rows = []
    kinds = {
        "No evolution (frozen)": "cold3/rapport.frozen",
        "No rules": "cold3/rapport.no-rules",
        "No memory growth": "cold3/rapport.no-growth",
    } | {f"No {x} features, never ask": f"rapport.no-{x}-features@0" for x in ("agent", "memory", "context")}
    for label, name in kinds.items():
        rows.append((label, *(exploratory(b)[name] for b in QWEN)))
    kinds = {f"No {x} features, asking": f"rapport.no-{x}-features" for x in ("agent", "memory", "context")}
    rows += [(label, *(exploratory(b)[name] for b in QWEN)) for label, name in kinds.items()]
    note = "The first three rows: new users with three past episodes."
    return Table(("Gain of Rapport over", *(BACKBONES[b] for b in QWEN)), rows, note)


@result("without-llm", "Predicting the first app without asking (Qwen3-VL-4B)")
def without_llm() -> Table:
    r, rows = runs("qwen3-vl-4b"), []
    simple = dict(zip(episodes()["simple"], np.unpackbits(episodes()["simple_right"], axis=1), strict=True))
    for name, label in {
        "most-used-app": "Most used app",
        "last-used-app": "Last used app",
        "nearest-episode": "Nearest past episode",
    }.items():
        cells = []
        for prefix in ("", "cold3/"):
            right = simple[prefix + name][: len(r.user)].astype(bool)
            cells += [float(r.first_app(right).mean()), float(r.csr(right).mean())]
        rows.append((label, *cells))
    models = {
        "Ranker without the agent": ("rapport.no-agent-features@0", None), "Agent, plain retrieval": ("personal-rag", None),
        "Agent, our memory, fixed": ("agent.fixed-memory", "cold3/agent.fixed-memory"),
        "Agent, our memory, growing": ("agent.shared-memory", "cold3/agent"), "Rapport, never asks": (KNOWN, "cold3/rapport@0"),
    }  # fmt: skip
    for label, names in models.items():
        rows.append((label, *(x for n in names for x in ((float(r[n].first_app.mean()), float(r[n].csr.mean())) if n else (None, None)))))
    columns = ("Predictor", "First app right %, full", "CSR, full", "First app right %, 3 episodes", "CSR, 3 episodes")
    return Table(columns, rows)


@result("oracle", "How much of a perfect trigger's gain is reached at the ask rate of self-ask")
def oracle() -> Table:
    """The oracle asks only where the first app is wrong; which of those it picks is averaged out."""
    rows = []
    for b in QWEN:
        r = runs(b)
        for label, prefix in (("full", ""), ("3 episodes", "cold3/")):
            start, rate = r[f"{prefix}rapport@0"], r[f"{prefix}self-ask"].ask_rate
            share = min(1.0, rate / 100 / (1 - start.right.mean()))
            base = start.csr.mean()
            best = base + share * (r.csr(np.ones(len(r.user))).mean() - base)
            reached = [100 * (r.at(m, rate).csr.mean() - base) / (best - base) for m in (f"{prefix}rapport", f"{prefix}self-ask")]
            rows.append((BACKBONES[b], label, rate, float(best), *map(float, reached)))
    return Table(("Backbone", "History", "Ask rate %", "CSR, oracle", "Rapport reaches %", "Self-ask reaches %"), rows)


# -- all registered and added comparisons ------------------------------------------------------------------------
@result("preregistered", "Every pre-registered comparison (Holm-adjusted p)")
def preregistered() -> Table:
    labels = {
        "self-ask, first app": "Self-ask (first app right)",
        **{k: (POINTS | SCORES)[k] for k in ("self-ask.shared-memory", "confidence", "random", "two-path", "verios", "inquire-mobile")},
        "memory-support": "Memory support only", "rapport.frozen": "Frozen", "rapport.no-rules": "No rules",
        "self-ask.ranker-choice": "Self-ask trigger, our ranker", "agent.shared-memory": "Never ask: same memory, no ranker",
        "personal-rag": "Never ask: personal RAG", "llm-arbiter": "Never ask: LLM arbiter", COLD: "3 episodes: self-ask",
        "cold10/rapport.frozen": "10 episodes: frozen", COLD10: "10 episodes: self-ask",
        "cold3/agent": "3 episodes, never ask: growing memory",
        "cold3/agent.fixed-memory": "3 episodes, never ask: growing minus fixed memory",
    }  # fmt: skip
    cells = lambda g: (g, g.p_holm, f"{g.better}/{g.worse}") if g else (None, None, None)  # noqa: E731
    row = lambda label, found: (label, *(x for g in found for x in cells(g)))  # noqa: E731
    rows = [row("H1: self-ask", primary()["H1"].values()), row("H2: 3 episodes, frozen", primary()["H2"].values())]
    rows += [row(label, [secondary(b)[name] for b in QWEN]) for name, label in labels.items()]
    columns = [x for b in QWEN for x in (f"Gain, {b[9:].upper()}", "p", "Users +/-")]
    return Table(("Rapport minus", *columns), rows, "n/a: the ask rates cannot be matched within the registered budgets.")


@result("added-comparisons", "Comparisons and ablations added after the pre-registered run (Holm-adjusted p)")
def added_comparisons() -> Table:
    labels = POINTS | SCORES | {k: f"{v} (never asks)" for k, v in MEMORIES.items()}
    part = {w: w.replace("no-", "without ").replace("-", " ") for w in WITHOUT}
    part |= {"only-mute": "rules only stop the question", "only-show": "rules only shown to the agent"}
    labels |= {f"rapport.{w}": f"Rapport, {part[w]}" for w in WITHOUT}
    labels |= {f"rapport.{w}@0": f"Rapport, {part[w]}, never ask" for w in WITHOUT[5:]}
    labels |= {f"cold3/rapport.{w}": f"3 episodes: Rapport, {part[w]}" for w in WITHOUT[:3]}
    rows = []
    for name, label in labels.items():
        found = [exploratory(b).get(name) for b in QWEN]
        rows.append((label, *(x for g in found for x in ((g, g.p_holm) if g else (None, None)))))
    return Table(("Rapport minus", *(x for b in QWEN for x in (f"Gain, {b[9:].upper()}", "p"))), rows)


@result("triggers-cold-start", "Evolving Rapport minus other evolving triggers for new users")
def triggers_cold_start() -> Table:
    rows = [(f"{n} episodes", BACKBONES[b], *_cold_pairs(b, n)) for n in (3, 10) for b in QWEN if f"cold{n}/self-ask" in runs(b)]
    rows = [row for row in rows if any(row[2:])]
    return Table(("History", "Backbone", "Self-ask", "Confidence", "P(True)", "KnowNo"), rows)


def _cold_pairs(backbone: str, start: int) -> list[Gain | None]:
    r, at = runs(backbone), f"cold{start}/self-ask"
    ours = _evolving(r, "Rapport", start)[0]
    if f"cold{start}/p-true@40" not in r:
        return [None] * 4
    found = {f"{t}, frozen": versus(r, *_evolving(r, t, start), at) for t in TRIGGERS}
    found["Self-ask, frozen"] = gain(r[at].csr - r[f"{at}.frozen"].csr)
    others = {"Self-ask": at} | {t: _evolving(r, t, start)[0] for t in list(TRIGGERS)[1:]}
    found |= {t: versus(r, ours, method, at) for t, method in others.items()}
    adjusted = holm(found)
    return [adjusted[t] for t in others]


# -- robustness and sensitivity --------------------------------------------------------------------------------
CONDITIONS = {
    "": "Clean", "chunks-2": "2 time chunks", "chunks-8": "8 time chunks", "wrong-10": "10% wrong answers", "wrong-20": "20% wrong answers",
    "wrong-30": "30% wrong answers", "unanswered-20": "20% unanswered",
}  # fmt: skip


@result("robustness", "Other time splits, wrong answers and missing answers")
def robustness() -> Table:
    rows = []
    for condition, label in CONDITIONS.items():
        found = [runs(b, condition) for b in QWEN]
        first = [versus(r, "rapport", "self-ask", "self-ask") for r in found]
        rows.append((label, *first, *(versus(r, "cold3/rapport", "cold3/rapport.frozen", COLD) for r in found)))
    sizes = [b[9:].upper() for b in QWEN]
    note = "First three columns: Rapport minus self-ask, full history. Last three: evolving minus frozen, three past episodes."
    return Table(("Condition", *(f"vs self-ask, {s}" for s in sizes), *(f"vs frozen, {s}" for s in sizes)), rows, note + " Unadjusted.")


@result("noise-seeds", "Wrong and missing answers, averaged over three seeds (Qwen3-VL-4B)")
def noise_seeds() -> Table:
    pairs = {
        "Rapport minus self-ask": ("rapport", "self-ask", "self-ask"),
        "3 episodes: evolving minus frozen": ("cold3/rapport", "cold3/rapport.frozen", COLD),
        "3 episodes: replace contradicted rules": ("cold3/rapport.replace-rules", "cold3/rapport", COLD),
        "3 episodes: need two equal answers": ("cold3/rapport.confirm-twice", "cold3/rapport", COLD),
    }
    rows = []
    for condition in ("", *list(CONDITIONS)[3:]):
        cells = []
        for ours, other, at in pairs.values():
            diffs = []
            for seed in ("",) if not condition else ("", ".seed1", ".seed2"):
                r = runs("qwen3-vl-4b", condition + seed)
                found = _difference(r, ours, other, r[at].ask_rate, "csr")
                diffs += [] if found is None else [found]
            g = gain(np.mean(diffs, axis=0))
            cells += [g, g.interval]
        rows.append((CONDITIONS[condition], *cells))
    return Table(("Condition", *(x for p in pairs for x in (p, "95% interval"))), rows, "Unadjusted.")


@result("sensitivity", "One setting at a time (Qwen3-VL-4B): CSR and, in brackets, the share asked")
def sensitivity() -> Table:
    r, rows = runs("qwen3-vl-4b"), []
    groups = {"Gate (episodes)": ("gate", ("0", "10", "20", "40", "80", "inf"), "40"),
              "Rule match (cosine)": ("match", ("0.65", "0.70", "0.75", "0.80", "0.85"), "0.75"),
              "Recalled episodes": ("recall", ("3", "5", "10"), "5")}  # fmt: skip
    for label, (key, values, default) in groups.items():
        for value in values:
            suffix = "" if value == default else f".{key}-{value}"
            names = [f"{prefix}rapport{suffix}@{b}" for prefix, b in (("", 30), ("cold3/", 40), ("cold10/", 40))]
            found = [f"{r[n].csr.mean():.2f} ({r[n].ask_rate:.1f}%)" if n in r else None for n in names]
            rows.append((label, value + (" (default)" if value == default else ""), *found))
    return Table(("Setting", "Value", "Full history", "3 episodes", "10 episodes"), rows)


@result("rapport-plus", "Rapport+: one extra LLM call for self-evaluation")
def rapport_plus() -> Table:
    rows = []
    for b in QWEN:
        r = runs(b)
        for label, prefix, at in (("full", "", "self-ask"), ("3 episodes", "cold3/", COLD)):
            ours, rate = r.budgets(f"{prefix}rapport-plus"), r[at].ask_rate
            plain = r.budgets("rapport") if not prefix else _evolving(r, "Rapport")[0]
            others = {"P(True)": f"{prefix}p-true", "Rapport": plain, "Self-ask": at}
            found = holm({k: versus(r, ours, v, rate) for k, v in others.items()})
            tokens = [round(r.nearest(x, rate).tokens) for x in (ours, plain)]
            rows.append((BACKBONES[b], label, rate, found["Rapport"], found["P(True)"], found["Self-ask"], *tokens))
    columns = ("Backbone", "History", "Ask rate %", "vs Rapport", "vs P(True)", "vs self-ask", "Tokens, Rapport+", "Tokens, Rapport")
    return Table(columns, rows)


@result("units", "What one more point of first-app accuracy is worth in CSR")
def units() -> Table:
    """Slope of CSR on first-app accuracy over all methods with the full history."""
    rows, skip = [], ("cold", *(m for m in MEMORIES if m not in ("personal-rag", "agent.shared-memory", "llm-arbiter")))
    for b in QWEN:
        names = [n for n in runs(b).names if not n.startswith(skip) and not any(k in n for k in (".gate-", ".match-", ".recall-"))]
        x, y = (np.array([getattr(runs(b)[n], k).mean() for n in names]) for k in ("first_app", "csr"))
        rows.append((BACKBONES[b], len(names), float(np.polyfit(x, y, 1)[0])))
    return Table(("Backbone", "Methods", "Slope"), rows)


@result("who-benefits", "Gain over self-ask by how often the agent is wrong for a user")
def who_benefits() -> Table:
    rows, pooled = [], []
    for b in QWEN:
        r = runs(b)
        g = r.at("rapport", r["self-ask"].ask_rate).csr - r["self-ask"].csr
        errors = 100 - r.first_app(r.bits("alone", "self-ask"))
        thirds = np.split(np.argsort(errors, kind="stable"), [27, 54])
        rows.append((BACKBONES[b], *(float(g[t].mean()) for t in thirds), *_spearman(errors, g)))
        pooled.append((errors, g))
    rows.append(("Pooled", None, None, None, *_spearman(*map(np.concatenate, zip(*pooled, strict=True)))))
    return Table(("Backbone", "Fewest errors", "Middle", "Most errors", "Spearman", "p"), rows)


def _spearman(x: np.ndarray, y: np.ndarray, rounds: int = 5_000) -> tuple[float, float]:
    rank = lambda v: (np.searchsorted(np.sort(v), v) + np.searchsorted(np.sort(v), v, "right") - 1) / 2  # noqa: E731
    a, b = ((s - s.mean()) / s.std() for s in (rank(x), rank(y)))
    rho, order, rng, extreme = float(a @ b / len(a)), list(range(len(b))), random.Random(0), 0
    for _ in range(rounds):
        shuffled = order.copy()
        rng.shuffle(shuffled)
        extreme += abs(a @ b[shuffled] / len(a)) >= abs(rho) - 1e-12
    return rho, (extreme + 1) / (rounds + 1)


# -- second dataset ---------------------------------------------------------------------------------------------
OTHERS = {
    "personal-rag": "Personal RAG", "him-agent": "HIM-Agent", "mobile-agent-e": "Mobile-Agent-E", "confidence": "Confidence",
    "p-true": "P(True)", "knowno": "KnowNo", "inquire-mobile": "InquireMobile", "clam": "CLAM", "random": "Random asking",
}  # fmt: skip


@result("second-dataset", "ISTAS (76 people, 1,658 searches): gain of Rapport in first-app accuracy at the same ask rate")
def second_dataset_gains() -> Table:
    """Confidence, P(True) and KnowNo are read at a 30% ask rate, the other methods at their own."""
    diffs = {}
    for b in QWEN:
        r = second_dataset(b)
        for name in OTHERS:
            rate = 30.0 if name in SCORES or name == "confidence" else r[name].ask_rate
            others = r.budgets(name) if name in SCORES or name == "confidence" else name
            ours = r.at("rapport", rate) if rate else r[KNOWN]
            if ours:
                diffs[b, name] = ours.first_app - r.at(others, rate).first_app
    found = {b: holm({n: gain(d, 0.0, 20_000) for (x, n), d in diffs.items() if x == b}) for b in QWEN}
    pooled = {n: gain(np.mean([d for (_, x), d in diffs.items() if x == n], axis=0), 0.0, 20_000) for n in OTHERS}
    rows = [(label, *(found[b].get(n) for b in QWEN), pooled[n], pooled[n].interval) for n, label in OTHERS.items()]
    note = "n/a: asks more often than Rapport's largest budget. Pooled: average of the three sizes per user."
    return Table(("Gain over", *(BACKBONES[b] for b in QWEN), "Pooled", "95% interval"), rows, note)


@result("second-dataset-registered", "ISTAS: the questions registered beforehand, in points of first-app accuracy")
def second_dataset_registered() -> Table:
    """New users know three past searches. Every row is read at the ask rate of self-ask or at 30%."""
    new, rows = "cold3/rapport", []

    def row(label: str, pairs: Callable[[Runs], list[tuple]]) -> None:
        """pairs: for one model, the pairs of methods and the ask rate; a cell is the mean over its pairs."""
        cells = []
        for r in map(second_dataset, QWEN):
            found = [_difference(r, *pair, "first_app") for pair in pairs(r)]
            cells.append([d for d in found if d is not None])
        pooled = gain(np.mean([d for found in cells for d in found], axis=0), 0.0, 20_000)
        each = (gain(np.mean(found, axis=0)) if found else None for found in cells)
        rows.append((label, *each, pooled, pooled.interval, pooled.p))

    asks = lambda r, name=COLD: r[name].ask_rate  # noqa: E731
    kept = "Keeping the answers"
    row(f"{kept}, all triggers", lambda r: [(*_evolving(r, t), asks(r)) for t in TRIGGERS])
    for trigger in TRIGGERS:
        row(f"{kept}, {trigger}", lambda r, t=trigger: [(*_evolving(r, t), asks(r))])
    row("Rapport over self-ask, full history", lambda r: [("rapport", "self-ask", asks(r, "self-ask"))])
    row("Rapport over self-ask, new users", lambda r: [(new, COLD, asks(r))])
    row(f"{kept}, all triggers, at 30%", lambda r: [(*_evolving(r, t), 30.0) for t in TRIGGERS])
    row("New users at 30%: growing memory without rules, over frozen", lambda r: [(f"{new}.no-rules", f"{new}.frozen", 30.0)])
    row("New users at 30%: rules on top of the growing memory", lambda r: [(new, f"{new}.no-rules", 30.0)])
    note = (
        "n/a: self-ask asks more often than the largest budget. Here every finished search joined the memory, so most of the gain "
        "comes from the memory itself. The first and the sixth row are the primary questions; budgets above 70% were added later."
    )
    return Table(("Gain", *(BACKBONES[b] for b in QWEN), "Pooled", "95% interval", "p"), rows, note)


@result("second-dataset-accuracy", "ISTAS: share asked and first-app accuracy of every method")
def second_dataset_accuracy() -> Table:
    rows = []
    methods = OTHERS | {f"rapport@{x}": f"Rapport, budget {x}%" for x in (0, 20, 30, 40, 50, 60, 70, 80, 90)}
    for name, label in methods.items():
        cells = []
        for b in QWEN:
            r = second_dataset(b)
            fixed = name in SCORES or name == "confidence"
            rate = 30.0 if fixed else r[name].ask_rate
            cells += [rate, float(r.at(r.budgets(name) if fixed else name, rate).first_app.mean())]
        rows.append((label, *cells))
    return Table(("Method", *(x for b in QWEN for x in (f"Asked %, {b[9:].upper()}", "Right %"))), rows)


# -- validation split ------------------------------------------------------------------------------------------
@result("detection", "Predicting that the first app is wrong (validation split, users the ranker has not seen)")
def detection() -> Table:
    names = {"rapport": "Rapport", "p-true": "P(True)", "knowno": "KnowNo", "semantic-entropy": "Semantic entropy",
             "verbalized": "Verbalized confidence", "confidence": "Confidence"}  # fmt: skip
    rows = []
    for name, label in names.items():
        cells = []
        for b in QWEN:
            data = runs(b, split="validation").data
            right = np.unpackbits(data[f"signal_right_{name}"])[: len(data[f"signal_{name}"])].astype(bool)
            risk = data[f"signal_{name}"].astype(float)
            cells += [auroc(~right, risk), float(calibration_error(right, 1 - risk))]
        rows.append((label, *cells))
    return Table(("Signal", *(x for b in QWEN for x in (f"AUROC, {b[9:].upper()}", "ECE"))), rows)


@result("validation", "Rapport minus self-ask at the same ask rate on the validation split")
def validation() -> Table:
    found = [runs(b, split="validation") for b in QWEN]
    kinds = {"Rapport": "rapport", "Without the gate": "rapport.no-gate"}
    rows = [(label, *(versus(r, name, "self-ask", "self-ask") for r in found)) for label, name in kinds.items()]
    return Table(("Gain", *(BACKBONES[b] for b in QWEN)), rows, "Used to choose the design, before any run on the test split.")


@result("ranker-data", "How many users the ranker needs (validation split, tested on users it has not seen)")
def ranker_data() -> Table:
    backbones = [b for b in BACKBONES if b != "qwen3-vl-32b"]
    rows = [(BACKBONES[b], f"{100 * share:.0f}%", *_unseen_users(b, b, share)) for b in backbones for share in (0.1, 0.25, 0.5, 1.0)]
    return Table(("Backbone", "Users", "First app right %, never ask", "... 20% asked", "AUROC"), rows)


@result("ranker-transfer", "A ranker trained on the records of one backbone and used on another")
def ranker_transfer() -> Table:
    pairs = [(a, b) for group in (QWEN, ("internvl3-8b", "gemma-3-12b")) for a in group for b in group]
    rows = [(BACKBONES[a], BACKBONES[b], *_unseen_users(a, b)) for a, b in pairs]
    return Table(("Trained on", "Used on", "First app right %, never ask", "... 20% asked", "AUROC"), rows)


@cache
def _decisions(backbone: str) -> tuple[np.ndarray, ...]:
    """Every validation decision: features and labels of all candidates, their owner, and whether the agent was right."""
    with np.load(folder() / "ranker" / f"{backbone}.npz") as z:
        x, right, size, user, agent_right = (z[f"full_{k}"] for k in ("x", "right", "size", "user", "agent_right"))
        return x.astype(float), right, np.append(0, np.cumsum(size.astype(int))), user, agent_right, z["fold"]


def _unseen_users(train: str, test: str, share: float = 1.0) -> tuple[float, float, float]:
    """Fit the ranker on a share of the users of four folds and use it on the fifth."""
    x, y, start, owner, _, fold = _decisions(train)
    x2, y2, start2, owner2, agent_right, _ = _decisions(test)
    right, risk = agent_right.copy(), np.ones(len(owner2))
    for k in range(5):
        users = [u for u in range(len(fold)) if fold[u] != k]
        random.Random(k).shuffle(users)
        seen = np.repeat(np.isin(owner, users[: max(2, round(share * len(users)))]), np.diff(start))
        model = Logistic.fit(x[seen], y[seen])
        for i in np.flatnonzero((fold[owner2] == k) & (np.diff(start2) > 0)):
            rows = x2[start2[i] : start2[i + 1]]
            scores = model(rows)
            best = int(np.argmax(scores))
            risk[i] = 1 - scores[best]
            if not rows[best, NAMES.index("agent_pick")]:
                right[i] = y2[start2[i] + best]
    asked = np.isin(np.arange(len(risk)), np.argsort(-risk, kind="stable")[: round(0.2 * len(risk))])
    return 100 * float(right.mean()), 100 * float((right | asked).mean()), auroc(~right, risk)


def page(names: list[str]) -> str:
    """All given results as one Markdown page."""
    lines, part = ["# Results", "", _INTRO], ""
    for name in RESULTS:
        part = PARTS.get(name, part)
        if name in names:
            if f"## {part}" not in lines:
                lines += ["", f"## {part}"]
            lines += ["", RESULTS[name]().markdown()]
    return "\n".join(lines)


_INTRO = """Written by `rapport reproduce --markdown` from the records in [`artifacts/`](../artifacts).

- **CSR**: cumulative success rate in percent. Every step counts, early steps most.
- **First app right**: share of requests whose first app is the one the user wanted, by answer or by the method's own choice.
- **Gain**: Rapport minus the other method, or as stated, paired over users **at the same share of requests asked**.
- **\\***: p < 0.05 in a two-sided sign-flip test over users, adjusted with Holm's method where the paper adjusts it.
- **@30**: a budget of 30%. **3 episodes**: the memory starts with the user's last three episodes, a new user."""
