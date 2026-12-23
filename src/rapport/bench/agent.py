"""The phone agent of the paper: a vision-language model with the prompts of PersonalAlign, used without training."""

from __future__ import annotations

import ast
import contextlib
import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

from .androidintent import KINDS, Task
from .models import Model, Prompt, Reply

QUERY = "## User's query"
WINDOW = 2  # earlier actions that the agent sees
EXAMPLES = """
# Examples of the format (they say nothing about the user)

On the home screen, before any app is open:
Thought: The phone shows the home screen, so the first step is to open the calculator.
Action: Open the calculator app.
<tool_call>
{"name": "mobile_use", "arguments": {"action": "open_app", "app_name": "计算器"}}
</tool_call>

Inside an app, with coordinates from 0 to 999:
Thought: The settings icon is in the top left corner, so I will tap it.
Action: Tap the settings icon.
<tool_call>
{"name": "mobile_use", "arguments": {"action": "click", "coordinate": [72, 95]}}
</tool_call>

When the task is done:
Thought: The page that the user asked for is open, so nothing is left to do.
Action: End the task.
<tool_call>
{"name": "mobile_use", "arguments": {"action": "terminate"}}
</tool_call>
"""


@dataclass(frozen=True)
class Move:
    """What the agent did on one screen."""

    action: dict
    confidence: float
    tokens: int

    @property
    def app(self) -> str | None:
        return self.action.get("app")


class Agent:
    def __init__(self, model: Model, personalalign: str | Path, examples: str = EXAMPLES) -> None:
        """personalalign: a clone of the benchmark's repository, for its prompts. examples: text added to the system prompt."""
        prompts = _constants(Path(personalalign) / "src/eval_execution/prompt.py")
        self.model, self.system, self.user = model, prompts["QWEN3VL_SYSTEM_PROMPT"] + examples, prompts["QWEN3_USER_PROMPT"]

    def act(self, tasks: Sequence[Task], evidence: Sequence[str], **sampling) -> list[Move]:
        """The first step of every task: which app to open, after reading what the memory found."""
        prompts = [self.prompt(task, evidence=text) for task, text in zip(tasks, evidence, strict=True)]
        return [_move(reply) for reply in self.model.generate(prompts, **sampling)]

    def act_later(self, tasks: Sequence[Task]) -> list[list[Move]]:
        """All steps after the first. Each one starts from the recorded screen, so they do not depend on the first step."""
        prompts = [self.prompt(task, i) for task in tasks for i in range(1, len(task.steps))]
        moves = map(_move, self.model.generate(prompts))
        return [[next(moves) for _ in task.steps[1:]] for task in tasks]

    def prompt(self, task: Task, step: int = 0, evidence: str = "") -> Prompt:
        done = [_past(s.action, *task.steps[step].size) for s in task.steps[max(0, step - WINDOW) : step]]
        text = self.user.format(user_profile="None", history_actions=done, instruction=task.request)
        if evidence:
            before, after = text.rsplit(QUERY, 1)
            text = f"{before}{evidence}\n{QUERY}{after}"
        return Prompt(task.episode.id, text, self.system, task.steps[step].screen)


def _move(reply: Reply) -> Move:
    return Move(read_action(reply.text), reply.confidence, reply.tokens)


def _past(action: dict, width: int, height: int) -> str:
    """An earlier action as PersonalAlign writes it: in pixels of the current screen."""
    kind = action["type"]
    if kind in ("click", "long_press"):
        x, y = round(action["x"] / 1000 * width), round(action["y"] / 1000 * height)
        return f"{'click' if kind == 'click' else 'long_click'}(start_box='<|box_start|>({x},{y})<|box_end|>')"
    if kind == "swipe":
        return f"scroll(direction='{action['direction']}')"
    if kind == "open_app":
        return f"open_app(app_name='{action['app']}')"
    if kind == "type":
        return f"type(text='{action['text']}')"
    return {"back": "press_back()", "home": "press_home()", "finish": "finished()"}.get(kind, f"{kind}()")


def read_action(text: str) -> dict:
    """The first tool call in a reply. A reply without one counts as waiting."""
    decoder = json.JSONDecoder()
    for brace in re.finditer(r"\{", text):
        with contextlib.suppress(ValueError, TypeError, AttributeError, IndexError, KeyError):
            call, _ = decoder.raw_decode(text, brace.start())
            return _from_call(call["arguments"] if isinstance(call.get("arguments"), dict) else call)
    if named := re.search(r"open(?:_app)?\s*\(\s*(?:app_name\s*=\s*)?(['\"])(.+?)\1", text):
        return {"type": "open_app", "app": named[2].strip()}
    return {"type": "finish" if re.search(r"finished\(|terminate", text) else "wait"}


def _from_call(call: dict) -> dict:
    kind = str(call.get("action") or call["action_type"]).lower().removesuffix("()")
    kind = {"open": "open_app", "tap": "click", "type_text": "type", "done": "finish", "complete": "finish"}.get(kind, kind)
    kind = KINDS.get(kind, kind)
    if kind == "open_app":
        if name := str(call.get("app_name") or call.get("text") or "").strip():
            return {"type": kind, "app": name}
    elif kind in ("click", "long_press"):
        x, y = (min(1000, max(0, round(float(v) / 999 * 1000))) for v in call["coordinate"][:2])
        return {"type": kind, "x": x, "y": y}
    elif kind == "swipe":
        return {"type": kind, "direction": call.get("direction") or _direction(call.get("coordinate"), call.get("coordinate2"))}
    elif kind == "type":
        return {"type": kind, "text": str(call.get("text") or "").strip() or " "}
    elif kind in ("wait", "back", "home", "finish"):
        return {"type": kind}
    raise ValueError(f"not an action: {call}")


def _direction(start: Sequence[float] | None, end: Sequence[float] | None) -> str:
    if not start or not end:
        return "up"
    x, y = (float(b) - float(a) for a, b in zip(start, end, strict=True))
    if abs(x) > abs(y):
        return "right" if x > 0 else "left"
    return "down" if y > 0 else "up"


def succeeded(action: dict, truth: dict, same_app=None) -> bool:
    """The benchmark's check of one step. same_app: a stricter rule for app names (ISTAS)."""
    kind = truth["type"]
    if kind in ("click", "long_press"):
        near = action["type"] in ("click", "long_press")
        return near and (action["x"] - truth["x"]) ** 2 + (action["y"] - truth["y"]) ** 2 < 140**2
    if action["type"] != kind:
        return False
    if kind == "open_app":
        if same_app:
            return same_app(action["app"], truth["app"])
        a, b = (x["app"].strip().lower() for x in (action, truth))
        return bool(a and b) and (a in b or b in a)
    if kind == "swipe":
        return action["direction"] == truth["direction"]
    if kind == "type":
        return SequenceMatcher(None, f"type(text='{action['text']}')", f"type(text='{truth['text']}')").ratio() >= 0.7
    return True


def _constants(path: Path) -> dict[str, str]:
    """The string constants of a Python file, read without running it."""
    found = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            found[node.targets[0].id] = node.value.value
    return found
