"""Other personal memories from the literature, on the same episodes. They never ask; the agent reads their text instead.

Generative Agents (Park et al., 2023), an LLM user profile (Richardson et al., 2023) and MemoryBank (Zhong et al., 2024)
are written here from the papers. HIM-Agent, Mobile-Agent-E and Agent Workflow Memory were run from ports of the authors'
code; only their outcomes are in this repository.
"""

from __future__ import annotations

import hashlib
import math
import re
from datetime import datetime

import numpy as np

from ..memory import Episode, Memory, clock
from ..text import top
from .models import Prompt

SHOWN = 5


class GenerativeAgents:
    """Memory stream: recency, importance and relevance, each scaled to 0-1 and added."""

    title = "Retrieved Memories (memory stream)"
    max_tokens = 4

    def __init__(self) -> None:
        self.importance: dict[str, float] = {}
        self.read_at: dict[str, datetime] = {}

    def questions(self, memory: Memory) -> list[Prompt]:
        """The model rates every new memory once."""
        text = (
            "On the scale of 1 to 10, where 1 is purely mundane (e.g., brushing teeth, making bed) and 10 is extremely "
            "poignant (e.g., a break up, college acceptance), rate the likely poignancy of the following piece of memory.\n"
            "Memory: the user used {} to {}\nRating:"
        )
        return [Prompt(e.id, text.format(e.app, e.request)) for e in memory.episodes if e.id not in self.importance]

    def learn(self, prompt: Prompt, answer: str) -> None:
        number = re.search(r"\d+", answer)
        self.importance[prompt.id] = min(10.0, max(1.0, float(number[0]))) if number else 5.0

    def evidence(self, memory: Memory, request: str, now: datetime | None) -> str:
        if not memory.episodes:
            return ""
        hours = [24 * _days(now, self.read_at.get(e.id) or e.time, 1e4 / 24) for e in memory.episodes]
        recency = np.array([0.995**h for h in hours])
        importance = np.array([self.importance.get(e.id, 5.0) for e in memory.episodes])
        found = top(_scaled(recency) + _scaled(importance) + _scaled(memory.neighbours(request).cosine), SHOWN)
        for i in found:
            self.read_at[memory.episodes[i].id] = now
        return "\n".join(f"- ({clock(memory.episodes[i].time)}) {memory.episodes[i]}" for i in found)


class UserProfile:
    """A summary of the user's habits that the model rewrites before every time chunk."""

    title = "User Profile Summary"
    max_tokens = 200

    def __init__(self) -> None:
        self.profile = ""

    def questions(self, memory: Memory) -> list[Prompt]:
        tasks = "\n".join(f"- [{e.app}] {e.request}" for e in memory.episodes[-60:])
        text = (
            "Below are recent phone tasks of one user (app and task). Summarize this user's stable app preferences "
            "(which app they use for which kind of task), brands, and habits in at most 8 short bullet points.\n\n"
            f"{tasks}\n\nUser profile:"
        )
        return [Prompt("profile", text)] if tasks else []

    def learn(self, prompt: Prompt, answer: str) -> None:
        self.profile = answer.strip()

    def evidence(self, memory: Memory, request: str, now: datetime | None) -> str:
        return self.profile


class MemoryBank(UserProfile):
    """The profile plus memories that fade along the Ebbinghaus curve and grow stronger each time they are used."""

    title = "MemoryBank: user portrait and retained memories"

    def __init__(self) -> None:
        super().__init__()
        self.strength: dict[str, int] = {}
        self.used_at: dict[str, datetime] = {}

    def evidence(self, memory: Memory, request: str, now: datetime | None) -> str:
        kept = [i for i, e in enumerate(memory.episodes) if self._remembered(e, now)]
        lines = [f"User portrait: {self.profile}"] if self.profile else []
        if kept:
            lines.append("Memories:")
            for i in top(memory.neighbours(request).cosine[kept], SHOWN):
                episode = memory.episodes[kept[i]]
                self.strength[episode.id] = self.strength.get(episode.id, 1) + 1
                self.used_at[episode.id] = now
                lines.append(f"- {episode}")
        return "\n".join(lines)

    def _remembered(self, episode: Episode, now: datetime | None) -> bool:
        days = _days(now, self.used_at.get(episode.id) or episode.time, 365.0)
        draw = hashlib.md5(f"mb|{episode.id.split('_')[0]}|{episode.id}".encode()).hexdigest()[:8]
        return math.exp(-days / (5 * self.strength.get(episode.id, 1))) >= int(draw, 16) / 0xFFFFFFFF


MEMORIES = {"generative-agents": GenerativeAgents, "user-profile": UserProfile, "memorybank": MemoryBank}


def _days(now: datetime | None, then: datetime | None, unknown: float) -> float:
    if not now or not then:
        return unknown
    return max(0.0, (now.replace(second=0) - then.replace(second=0)).total_seconds() / 86400)


def _scaled(x: np.ndarray) -> np.ndarray:
    return (x - x.min()) / (x.max() - x.min()) if x.max() > x.min() else np.zeros(len(x))
