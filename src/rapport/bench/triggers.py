"""When to ask. All triggers share the agent, the memory and the rules; only this decision differs.

A trigger gives a risk per request, which is compared with a threshold from the validation split, or it says directly
whether to ask. The prompts are ours, written after the papers named below. InquireMobile and VeriOS were run with the
prompts of the authors; only their outcomes are in this repository.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

import numpy as np

from ..memory import Memory, clock, part_of_day
from .agent import Agent, Move, succeeded
from .androidintent import Task
from .models import Prompt, Reply

SAMPLES = 5  # extra runs of the agent for semantic entropy


@dataclass(frozen=True)
class Case:
    """One request: the memory at the start of its time chunk, what the agent read there and what it did."""

    task: Task
    memory: Memory
    evidence: str
    move: Move


@dataclass
class Signal:
    risk: float = 0.0  # higher = more likely wrong
    ask: bool | None = None  # None: compare the risk with a threshold
    app: str | None = None  # the method's own choice of the app
    tokens: int = 0  # cost of the extra model calls
    shares: dict[str, float] = field(default_factory=dict)  # KnowNo: a probability per option, "" for "another app"


def confidence(cases: Sequence[Case], agent: Agent) -> list[Signal]:
    """1 - the probability of the agent's own output tokens. No extra call."""
    return [Signal(1 - c.move.confidence) for c in cases]


def verbalized(cases: Sequence[Case], agent: Agent) -> list[Signal]:
    """The model states how sure it is (Tian et al., 2023)."""
    question = (
        "{plan}\n\nHow confident are you (0-100) that this is the app THIS user wants to open for the request? "
        "Answer only as: Confidence: <number>"
    )
    signals = []
    for case, reply in _replies(cases, agent, question, max_tokens=12):
        number = re.search(r"\d{1,3}(?:\.\d+)?", reply.text)
        stated = min(100.0, float(number[0])) / 100 if number else 0.5
        signals.append(Signal(1 - stated + _tie(case), tokens=reply.tokens))
    return signals


def p_true(cases: Sequence[Case], agent: Agent) -> list[Signal]:
    """The probability of "True" when the model checks its own choice (Kadavath et al., 2022)."""
    question = "Proposed app: {app}\nIs the proposed app the one this user wants to open?\n(A) True\n(B) False\nThe answer is: ("
    return [
        Signal((1 - reply.share("AB")[0] if case.move.app else 1.0) + _tie(case), tokens=reply.tokens)
        for case, reply in _replies(cases, agent, question, max_tokens=2, first=20)
    ]


def semantic_entropy(cases: Sequence[Case], agent: Agent) -> list[Signal]:
    """Entropy over the apps of the agent's answer and five samples (Kuhn et al., 2023)."""
    apps, tokens = [[c.move.app] for c in cases], [0] * len(cases)
    for i in range(SAMPLES):
        moves = agent.act([c.task for c in cases], [c.evidence for c in cases], temperature=0.7, seed=1000 + i)
        for k, move in enumerate(moves):
            apps[k].append(move.app)
            tokens[k] += move.tokens
    return [Signal(_entropy(a, c.memory) + _tie(c), tokens=t) for c, a, t in zip(cases, apps, tokens, strict=True)]


def knowno(cases: Sequence[Case], agent: Agent) -> list[Signal]:
    """A probability per candidate app; conformal prediction later turns them into a set (Ren et al., 2023)."""
    options = [_options(c) for c in cases]
    lists = []
    for apps in options:
        rows = [f"{letter}) {app}" for letter, app in zip("ABCDE", [*apps, "another app not listed"], strict=False)]
        lists.append("\n".join(rows))
    question = "Which app will this user open for this request?\n{options}\nAnswer with the letter only.\nAnswer:"
    signals = []
    for apps, (case, reply) in zip(options, _replies(cases, agent, question, 2, 20, options=lists), strict=True):
        shares = reply.share("ABCDE"[: len(apps) + 1])
        signals.append(Signal(1 - max(shares) + _tie(case), tokens=reply.tokens, shares=dict(zip([*apps, ""], shares, strict=True))))
    return signals


def self_ask(cases: Sequence[Case], agent: Agent) -> list[Signal]:
    """The model decides, before it acts, whether the history is enough."""
    intro = (
        "You are a personal phone assistant. Before acting on the user's request, check whether the user's own history "
        "below is enough to know exactly which app and what the user wants. If something essential cannot be determined "
        "from the history, you should ask the user first.\n\n"
    )
    replies = _replies(cases, agent, "Answer with exactly one word: PROCEED or ASK", 8, intro=intro)
    return [Signal(ask="ask" in r.text.lower().split()[:3] or r.text.lower().startswith("ask"), tokens=r.tokens) for _, r in replies]


def clam(cases: Sequence[Case], agent: Agent) -> list[Signal]:
    """Is the request ambiguous? (Kuhn et al., 2022)"""
    question = (
        "Is the request ambiguous for this user, i.e. could they reasonably mean more than one app or task, so that a "
        "clarifying question is needed? Answer Yes or No.\nAnswer:"
    )
    return [Signal(ask=r.text.lower().startswith("yes"), tokens=r.tokens) for _, r in _replies(cases, agent, question, 4)]


def procot(cases: Sequence[Case], agent: Agent) -> list[Signal]:
    """The model reasons first and then decides (Deng et al., 2023)."""
    question = (
        "{plan}\n\nThink step by step: (1) what does the user want, (2) which apps in their history could serve it, "
        "(3) is the request clear enough to act without asking? Then end with exactly one line: 'Decision: ASK' or "
        "'Decision: PROCEED'."
    )
    signals = []
    for _, reply in _replies(cases, agent, question, 192):
        decisions = re.findall(r"decision\s*:\s*(ask|proceed)", reply.text.lower())
        signals.append(Signal(ask=decisions[-1:] == ["ask"], tokens=reply.tokens))
    return signals


def two_path(cases: Sequence[Case], agent: Agent) -> list[Signal]:
    """A second run of the agent, with an arbiter's opinion in its prompt, ends in another action."""
    intro = (
        "You are the arbitration agent of a personal phone assistant. Several of this user's apps or habits could serve "
        "the request and they may conflict. Decide what THIS user would do now. Prefer habits that are frequent and "
        "recent; use time and place only when the user's history shows they matter; if a newer habit has replaced an "
        "older one, follow the newer one.\n\n"
    )
    prompts = []
    for c in cases:
        blocks = {"Retrieved Historical Episodes": c.memory.recall_text(c.task.request)}
        blocks["Personal App Skill Cards"] = c.memory.skill_text(c.task.request)
        known = "\n\n".join(f"### {title}\n{text}" for title, text in blocks.items() if text)
        text = f"{intro}{known}\n\n{_now(c)}.\nUser request: {c.task.request}\n\n"
        prompts.append(Prompt(c.task.episode.id, text + "Answer in one line exactly as: APP: <app name>; WHY: <at most 15 words>"))
    opinions = agent.model.generate(prompts, max_tokens=64)
    evidence = []
    for c, reply in zip(cases, opinions, strict=True):
        line = reply.text.split("\n")[0][:300]
        evidence.append("\n\n".join(t for t in (line and f"### Arbitration Decision\n{line}", c.memory.recall_text(c.task.request)) if t))
    moves = agent.act([c.task for c in cases], evidence)
    return [
        Signal(ask=not succeeded(c.move.action, move.action), tokens=reply.tokens + move.tokens)
        for c, reply, move in zip(cases, opinions, moves, strict=True)
    ]


TRIGGERS: dict[str, Callable[[Sequence[Case], Agent], list[Signal]]] = {
    "confidence": confidence, "verbalized": verbalized, "p-true": p_true, "semantic-entropy": semantic_entropy, "knowno": knowno,
    "self-ask": self_ask, "clam": clam, "procot": procot, "two-path": two_path,
}  # fmt: skip


def conformal_level(true_shares: Sequence[float], error: float) -> float:
    """KnowNo's threshold: options with at least this probability form the set. true_shares: validation probabilities of
    the right option."""
    doubt = np.sort(1 - np.asarray(true_shares, float))
    k = math.ceil((len(doubt) + 1) * (1 - error)) - 1
    return 1 - float(doubt[max(0, min(len(doubt) - 1, k))])


def _replies(
    cases: Sequence[Case], agent: Agent, question: str, max_tokens: int, first: int = 1, intro: str = "", options: Sequence[str] = ()
) -> list[tuple[Case, Reply]]:
    intro = intro or "You are a personal phone assistant. Here is the user's own history and the current request.\n\n"
    prompts = []
    for i, c in enumerate(cases):
        request, app = c.task.request, c.move.app or "(no app)"
        known = f"{c.memory.recall_text(request) or '(none)'}\n\n{c.memory.skill_text(request) or '(none)'}"
        end = question.replace("{plan}", f"The assistant plans to open: {app}").replace("{app}", app)
        end = end.replace("{options}", options[i] if options else "")
        prompts.append(Prompt(c.task.episode.id, f"{intro}{known}\n\n{_now(c)}\nUser request: {request}\n\n{end}"))
    return list(zip(cases, agent.model.generate(prompts, max_tokens=max_tokens, first=first), strict=True))


def _now(case: Case) -> str:
    time, place = case.task.episode.time, case.task.episode.place
    return f"Current time: {clock(time)} ({part_of_day(time)}); place: {place or 'unknown'}"


def _tie(case: Case) -> float:
    """Orders equal scores by the agent's confidence."""
    return 1e-3 * (1 - case.move.confidence)


def _options(case: Case) -> list[str]:
    """At most four apps: the agent's, those of similar episodes, those of matching skill cards."""
    memory, request = case.memory, case.task.request
    apps: list[str] = []
    recalled = [memory.canonical(e.app) for e in memory.recall(request, 10)]
    for app in [case.move.app, *recalled, *(card.app for card in memory.skills(request))]:
        if app and not any(memory.same_app(app, other) for other in apps):
            apps.append(app)
    return apps[:4]


def _entropy(apps: Sequence[str | None], memory: Memory) -> float:
    groups: list[list[str | None]] = []
    for app in apps:
        for group in groups:
            if memory.same_app(app, group[0]) or app is group[0] is None:
                group.append(app)
                break
        else:
            groups.append([app])
    shares = [len(group) / len(apps) for group in groups]
    return -sum(s * math.log(s) for s in shares)
