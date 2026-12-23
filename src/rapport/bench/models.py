"""Model calls. `VLLM` runs the open models of the paper; anything with the same `generate` can take its place."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Prompt:
    id: str  # the episode it belongs to
    text: str
    system: str = ""
    screen: str = ""  # path of a screenshot


@dataclass(frozen=True)
class Reply:
    text: str
    tokens: int = 0  # prompt and answer
    confidence: float = 0.75  # geometric mean of the probabilities of the written tokens
    first: dict[str, float] = field(default_factory=dict)  # log-probabilities of the likeliest first tokens

    def share(self, options: str) -> list[float]:
        """Probabilities of one-letter answers, normalised over the given letters."""
        best = [max((lp for t, lp in self.first.items() if t.strip("()[]. :").upper() == o), default=-math.inf) for o in options]
        total = sum(map(math.exp, best))
        return [math.exp(lp) / total if total else 1 / len(options) for lp in best]


class Model(Protocol):
    def generate(
        self, prompts: Sequence[Prompt], max_tokens: int = 256, temperature: float = 0.0, seed: int | None = None, first: int = 1
    ) -> list[Reply]:
        """first: how many of the likeliest first tokens to report."""
        ...


class VLLM:
    """Local inference with vLLM (``pip install -e ".[bench]"``)."""

    def __init__(self, name: str, memory: float = 0.85, length: int = 8192) -> None:
        from transformers import AutoProcessor
        from vllm import LLM

        self.name = name
        self.processor = AutoProcessor.from_pretrained(name, trust_remote_code=True)
        self.llm = LLM(
            name, trust_remote_code=True, gpu_memory_utilization=memory, max_model_len=length, limit_mm_per_prompt={"image": 1, "video": 0}
        )

    def generate(
        self, prompts: Sequence[Prompt], max_tokens: int = 256, temperature: float = 0.0, seed: int | None = None, first: int = 1
    ) -> list[Reply]:
        from vllm import SamplingParams

        nucleus = {"top_p": 0.95, "seed": seed} if temperature else {}
        params = SamplingParams(temperature=temperature, max_tokens=max_tokens, logprobs=first, **nucleus)
        replies = []
        for start in range(0, len(prompts), 256):  # screenshots stay in memory for one batch only
            inputs = []
            for p in prompts[start : start + 256]:
                picture = {"multi_modal_data": {"image": open_screen(p.screen)}} if p.screen else {}
                inputs.append({"prompt": chat(self.processor, p, one_string="internvl" in self.name.lower())} | picture)
            replies += map(_reply, self.llm.generate(inputs, params))
        return replies


def chat(processor, prompt: Prompt, one_string: bool = False) -> str:
    """The prompt in the model's own chat template. InternVL's template wants one string with a mark for the image."""
    if one_string:
        user, system = ("<image>\n" if prompt.screen else "") + prompt.text, prompt.system
        processor = getattr(processor, "tokenizer", processor)
    else:
        user = [{"type": "image"}] * bool(prompt.screen) + [{"type": "text", "text": prompt.text}]
        system = [{"type": "text", "text": prompt.system}]
    messages = [{"role": "system", "content": system}] * bool(prompt.system) + [{"role": "user", "content": user}]
    return processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def open_screen(path: str, unit: int = 28, least: int = 200_704, most: int = 1_048_576):
    """A screenshot with sides that are multiples of 28 pixels and about a megapixel at most, as in PersonalAlign."""
    from PIL import Image

    image = Image.open(path).convert("RGB")
    size = [max(unit, round(side / unit) * unit) for side in image.size]
    scale, snap = 1.0, round
    if math.prod(size) > most:
        scale, snap = math.sqrt(most / math.prod(image.size)), math.floor
    elif math.prod(size) < least:
        scale, snap = math.sqrt(least / math.prod(image.size)), math.ceil
    if snap is not round:
        size = [max(unit, snap(side * scale / unit) * unit) for side in image.size]
    return image if tuple(size) == image.size else image.resize(size, Image.Resampling.BICUBIC)


def _reply(output) -> Reply:
    answer = output.outputs[0]
    count, total = len(answer.token_ids), answer.cumulative_logprob
    confidence = 0.75 if total is None else round(math.exp(max(-20.0, min(0.0, total / max(1, count)))), 4)
    first: dict[str, float] = {}
    for token in (answer.logprobs or [{}])[0].values():
        text = (token.decoded_token or "").strip()
        first[text] = max(token.logprob, first.get(text, -math.inf))
    return Reply(answer.text.strip(), len(output.prompt_token_ids) + count, confidence, first)
