"""Rapport: a personal GUI agent that asks when it is unsure and remembers the answer."""

from .assistant import Assistant, Turn
from .embed import HashEmbedder, QwenEmbedder
from .features import candidates
from .memory import Episode, Memory, Rule, SkillCard
from .ranker import Example, Ranker
from .text import exact_app, same_app

__version__ = "1.0.0"
__all__ = [
    "Assistant", "Episode", "Example", "HashEmbedder", "Memory", "QwenEmbedder", "Ranker", "Rule", "SkillCard", "Turn", "candidates",
    "exact_app", "same_app",
]  # fmt: skip
