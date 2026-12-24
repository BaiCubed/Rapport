"""The evaluation loop of the paper.

A user's episodes come in time order, in four chunks. All decisions of a chunk start from the memory at its beginning.
After the chunk, answers become rules and finished episodes join the memory. Methods differ only in the first step, the
choice of the app; the later steps start from the recorded screens and are run once per backbone.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from ..embed import Embedder
from ..features import candidates
from ..memory import Memory
from ..ranker import Example, Ranker, budget_thresholds
from .agent import Agent, Move, succeeded
from .androidintent import CHUNKS, Task, User
from .memories import MEMORIES
from .triggers import TRIGGERS, Case, Signal, conformal_level

SCORES = ("rapport", "confidence", "verbalized", "p-true", "semantic-entropy", "knowno")  # triggers that need a budget


@dataclass(frozen=True)
class Method:
    """The parts of a method. The defaults are Rapport."""

    trigger: str = "rapport"  # when to ask; "" = never
    level: float | None = None  # percent of the requests that may be asked, or the error level of KnowNo
    last: int = 0  # the user starts with this many episodes; 0 = with all
    by_meaning: bool = True  # search the memory by words and meaning, or by words only
    skills: bool = True  # the agent reads skill cards
    grow: str = "all"  # finished episodes that join the memory: all, answered (only those with an answer), or none
    rules: bool = True  # answers are kept as rules
    show: bool = True  # the agent reads matching rules
    mute: bool = True  # no question if the agent follows a matching rule
    own_budget: bool = False  # Rapport's budget is calibrated on histories as short as this user's
    other_memory: str = ""  # a memory from the literature takes the place of ours


_BY_WORDS = {"by_meaning": False}
_SILENT = {"trigger": "", "rules": False}
METHODS: dict[str, dict] = {
    "rapport": {},
    "agent": _SILENT | _BY_WORDS,
    "personal-rag": _SILENT | _BY_WORDS | {"grow": "none", "skills": False},
    **{name: _SILENT | {"other_memory": name} for name in MEMORIES},
    **{name: {"trigger": name} for name in ("confidence", "verbalized", "p-true", "semantic-entropy", "knowno", "clam", "procot")},
    **{name: {"trigger": name} | _BY_WORDS for name in ("self-ask", "two-path", "random", "always-ask")},
}
VARIANTS: dict[str, dict] = {
    "frozen": {"grow": "none", "rules": False},
    "no-growth": {"grow": "none"},
    "no-rules": {"rules": False},
    "answers-in-memory": {"grow": "answered", "rules": False},
    "only-mute": {"show": False},
    "only-show": {"mute": False},
    "fixed-memory": {"grow": "none"},
    "shared-memory": {"by_meaning": True},
    "never-ask": {"rules": False, "level": 0},
    "cold-budget": {"own_budget": True},
}


def method(name: str) -> Method:
    """Read a name: ``rapport@30``, ``cold3/rapport.frozen@40``, ``p-true@20``, ``knowno@e10``, ``self-ask``, ``agent``."""
    setting, _, rest = name.rpartition("/")
    rest, _, level = rest.partition("@")
    base, *variants = rest.split(".")
    if base not in METHODS or not set(variants) <= set(VARIANTS):
        raise ValueError(f"unknown method {name!r}\nmethods: {', '.join(METHODS)}\nvariants: {', '.join(VARIANTS)}")
    parts = dict(METHODS[base])
    if setting:
        parts |= {"last": int(setting.removeprefix("cold")), "by_meaning": True}
    for variant in variants:
        parts |= VARIANTS[variant]
    if level:
        parts["level"] = float(level.removeprefix("e"))
    if parts.get("trigger", "rapport") in SCORES and "level" not in parts:
        raise ValueError(f"{name!r} needs a level: {name}@{'e10' if base == 'knowno' else '30'}")
    return Method(**parts)


@dataclass(frozen=True)
class Record:
    """The outcome of one episode. No text of the user is kept."""

    user: str
    episode: str
    chunk: int
    asked: bool
    right: bool  # the first app is the one the user wanted, by answer or by the method's own choice
    alone: bool  # the agent's own first app was right
    rule: bool  # a confirmed rule matched the request
    tokens: int  # prompt and answer tokens of all model calls for the first step
    confidence: float
    risk: float  # of the trigger; 0 if it has none
    true_share: float | None = None  # KnowNo: the probability it gave to the right option


def run(
    users: Sequence[User],
    name: str,
    agent: Agent,
    embedder: Embedder,
    ranker: str | Path = "qwen3-vl-4b",
    validation: Callable[[str], Sequence[Record]] | None = None,
    answers_only: bool = False,
    wrong: float = 0.0,
    unanswered: float = 0.0,
    seed: int = 0,
) -> list[Record]:
    """Run one method over all users.

    ranker: backbone name or file of the agent-memory ranker (for Rapport).
    validation: returns the validation records of a method that never asks; thresholds of the other scores need them.
    answers_only: keep the answers but do not add finished episodes to the memory, as in the first,
        superseded runs on the AndroidIntent test split.
    wrong, unanswered: shares of the questions to which the simulated user gives a wrong app or no answer.
    """
    plan, rng = method(name), random.Random(f"{name}-{seed}")
    memories = {u.id: Memory(u.history[-plan.last :], embedder, u.aliases, hybrid=plan.by_meaning, same_app=u.same_app) for u in users}
    budgets = f"cold{plan.last}" if plan.own_budget else "full"
    rankers = {u.id: Ranker.load(ranker, u.fold, budgets) for u in users} if plan.trigger == "rapport" else {}
    others = {u.id: MEMORIES[plan.other_memory]() for u in users} if plan.other_memory else {}
    limit = _limit(plan, rankers, validation)
    records = []
    for chunk in range(CHUNKS):
        now = [(user, task) for user in users for task in user.tasks if task.chunk == chunk]
        _prepare(others, memories, agent)
        evidence = [_evidence(plan, memories[user.id], others.get(user.id), task) for user, task in now]
        moves = agent.act([task for _, task in now], evidence)
        cases = [Case(task, memories[user.id], text, move) for (user, task), text, move in zip(now, evidence, moves, strict=True)]
        if plan.trigger == "rapport":
            signals = [_rapport(case, rankers[user.id]) for (user, _), case in zip(now, cases, strict=True)]
        elif plan.trigger in TRIGGERS:
            signals = TRIGGERS[plan.trigger](cases, agent)
        else:
            signals = [Signal(ask={"random": rng.random() < 0.3, "always-ask": True}.get(plan.trigger, False)) for _ in cases]
        decisions = [_decide(plan, case, signal, limit) for case, signal in zip(cases, signals, strict=True)]

        for (user, task), case, signal, (ask, app, rule) in zip(now, cases, signals, decisions, strict=True):
            memory, episode = case.memory, task.episode
            alone = opens(user, task, case.move.action)
            answer = None
            if ask:
                answer = task.app if rng.random() >= wrong else _wrong_answer(case)
                answer = answer if rng.random() >= unanswered else None
            if ask and answer:
                right = user.same_app(answer, task.app)
            else:
                right = opens(user, task, {"type": "open_app", "app": app}) if app else alone
            records.append(
                Record(
                    user.id, episode.id, chunk, ask, right, alone, rule, case.move.tokens + signal.tokens,
                    case.move.confidence, signal.risk, _true_share(signal, case),
                )
            )  # fmt: skip
            if not answers_only and (plan.grow == "all" or (plan.grow == "answered" and answer)):
                memory.add(episode)
            if plan.rules and answer:
                memory.confirm(task.request, answer, episode.time)
    return records


def opens(user: User, task: Task, action: dict) -> bool:
    """The action opens the app that the user wanted."""
    return succeeded(action, task.steps[0].action, user.same_app if user.strict else None)


def _rapport(case: Case, ranker: Ranker) -> Signal:
    task, guess = case.task, case.move.app
    found = candidates(case.memory, task.request, guess, case.move.confidence, task.episode.time, task.episode.place)
    choice = ranker.choose(found, guess)
    return Signal(choice.risk, app=choice.app)


def _decide(plan: Method, case: Case, signal: Signal, limit: float) -> tuple[bool, str | None, bool]:
    """Ask? Which app instead of the agent's, if any? Did a rule match?"""
    guess, same_app = case.move.app, case.memory.same_app
    rule = next(iter(case.memory.confirmed(case.task.request, 1)), None)
    ask, app = signal.ask, signal.app
    if plan.trigger == "knowno":
        likely = [option for option, share in signal.shares.items() if share >= limit]
        ask, app = len(likely) != 1, likely[0] if len(likely) == 1 else None
    if ask is None or plan.level == 0:
        ask = signal.risk > limit
    if rule and same_app(guess, rule.app):  # the agent follows what the user confirmed before
        return ask and not plan.mute, None, True
    return ask, app if app and not same_app(app, guess) else None, bool(rule)


def _limit(plan: Method, rankers: dict[str, Ranker], validation: Callable[[str], Sequence[Record]] | None) -> float:
    """The risk above which the user is asked (KnowNo: the probability from which an option counts as likely)."""
    if not plan.level:
        return float("inf")
    if plan.trigger == "rapport":
        return next(iter(rankers.values())).threshold(plan.level / 100)
    if plan.trigger not in SCORES:
        return float("inf")
    if validation is None:
        raise ValueError(f"the threshold of {plan.trigger} comes from the validation split: run {plan.trigger}.never-ask there first")
    past = validation("agent" if plan.trigger == "confidence" else f"{plan.trigger}.never-ask")
    if plan.trigger == "knowno":
        return conformal_level([r.true_share for r in past], plan.level / 100)
    risks = [1 - r.confidence if plan.trigger == "confidence" else r.risk for r in past]
    return float(budget_thresholds(risks)[round(plan.level) - 1])


def _prepare(others: dict, memories: dict[str, Memory], agent: Agent) -> None:
    """Memories from the literature may question the model before a chunk: ratings of new episodes, a new profile."""
    pending = [(user, prompt) for user, other in others.items() for prompt in other.questions(memories[user])]
    if pending:
        replies = agent.model.generate([prompt for _, prompt in pending], max_tokens=others[pending[0][0]].max_tokens)
        for (user, prompt), reply in zip(pending, replies, strict=True):
            others[user].learn(prompt, reply.text)


def _evidence(plan: Method, memory: Memory, other, task: Task) -> str:
    """What the agent reads before it chooses the app."""
    if other:
        text = other.evidence(memory, task.request, task.episode.time)
        return text and f"### {other.title}\n{text}"
    return memory.evidence(task.request, skills=plan.skills, rules=plan.show)


def _wrong_answer(case: Case) -> str | None:
    """A plausible mistake: the agent's app or a similar episode's app, whichever comes first and is wrong."""
    memory, request = case.memory, case.task.request
    similar = [memory.episodes[i].app for i in memory.neighbours(request).by_words[:3]]
    return next((app for app in [case.move.app, *similar] if app and not memory.same_app(app, case.task.app)), None)


def _true_share(signal: Signal, case: Case) -> float | None:
    if not signal.shares:
        return None
    return next((share for app, share in signal.shares.items() if case.memory.same_app(app, case.task.app)), signal.shares[""])


def later_steps(users: Sequence[User], agent: Agent) -> dict[str, list[bool]]:
    """Success of every step after the first, per episode. It does not depend on the method."""
    tasks = [task for user in users for task in user.tasks]
    return {
        task.episode.id: [succeeded(move.action, step.action) for move, step in zip(moves, task.steps[1:], strict=True)]
        for task, moves in zip(tasks, agent.act_later(tasks), strict=True)
    }


def fit(users: Sequence[User], agent: Agent, embedder: Embedder) -> Ranker:
    """Train the agent-memory ranker for a new backbone on the validation split.

    The agent answers every request three times: with the full history, and with the last three and ten episodes only.
    """
    examples = []
    for name in ("agent.fixed-memory", "cold3/agent.fixed-memory", "cold10/agent.fixed-memory"):
        plan = method(name)
        now = [(user, task) for user in users for task in user.tasks]
        read = {u.id: Memory(u.history[-plan.last :], embedder, u.aliases, hybrid=plan.by_meaning, same_app=u.same_app) for u in users}
        full = {u.id: Memory(u.history[-plan.last :], embedder, u.aliases, same_app=u.same_app) for u in users}
        moves: list[Move] = agent.act([task for _, task in now], [_evidence(plan, read[user.id], None, task) for user, task in now])
        for (user, task), move in zip(now, moves, strict=True):
            time, place = task.episode.time, task.episode.place
            found = candidates(full[user.id], task.request, move.app, move.confidence, time, place)
            right = [opens(user, task, {"type": "open_app", "app": app}) for app in found.apps]
            examples.append(Example(user.id, found, right, plan.last))
    return Ranker.fit(examples)
