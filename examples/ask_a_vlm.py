"""Rapport around a vision-language model behind an OpenAI-compatible server, for example a local vLLM:

    vllm serve Qwen/Qwen3-VL-4B-Instruct
    python examples/ask_a_vlm.py "Order the usual milk tea" --screen home.png --memory me.json

The model proposes an app, Rapport decides whether to ask you, and your answer is kept in the memory file.
"""

import argparse
import base64
import json
import math
import urllib.request
from datetime import datetime
from pathlib import Path

from rapport import Assistant, Memory

PROMPT = """You are a personal phone assistant. Decide which app THIS user wants to open for the request.

{evidence}

Request: {request}
Answer with the name of the app only."""


def ask_model(url: str, model: str, text: str, screen: Path | None) -> tuple[str, float]:
    """The app and the geometric mean of its token probabilities, the confidence that the shipped rankers expect."""
    content: list[dict] = [{"type": "text", "text": text}]
    if screen:
        picture = base64.b64encode(screen.read_bytes()).decode()
        content.insert(0, {"type": "image_url", "image_url": {"url": f"data:image/{screen.suffix[1:]};base64,{picture}"}})
    body = {"model": model, "messages": [{"role": "user", "content": content}], "temperature": 0, "max_tokens": 16, "logprobs": True}
    request = urllib.request.Request(f"{url}/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as answer:
        choice = json.load(answer)["choices"][0]
    tokens = [token["logprob"] for token in choice["logprobs"]["content"]]
    return choice["message"]["content"].strip().strip('."'), math.exp(sum(tokens) / max(1, len(tokens)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("request")
    parser.add_argument("--url", default="http://localhost:8000/v1")
    parser.add_argument("--model", default="Qwen/Qwen3-VL-4B-Instruct")
    parser.add_argument("--screen", type=Path, help="screenshot of the phone")
    parser.add_argument("--memory", type=Path, default=Path("me.json"))
    parser.add_argument("--place", default="")
    parser.add_argument("--budget", type=float, default=0.3)
    args = parser.parse_args()

    me = Assistant(Memory.load(args.memory) if args.memory.exists() else Memory(), budget=args.budget)
    prompt = PROMPT.format(evidence=me.evidence(args.request) or "Nothing is known about this user yet.", request=args.request)
    app, confidence = ask_model(args.url, args.model, prompt, args.screen)
    turn = me.decide(args.request, app, confidence, datetime.now(), args.place)
    if turn.ask:
        print(f"The model says {app} ({confidence:.0%} sure), risk {turn.risk:.2f}.")
        me.answer(turn, input("Which app do you use for that? ").strip() or turn.app)
    print(f"Open {turn.app}.")  # hand over to your phone automation here
    me.finish(turn, [f"open_app({turn.app!r})"])
    me.memory.save(args.memory)


if __name__ == "__main__":
    main()
