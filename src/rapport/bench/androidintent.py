"""AndroidIntent as a timeline per user, built from the public files.

Two downloads are needed (see docs/data.md):

- PersonalAlign, https://github.com/JiuTian-VL/PersonalAlign: the test episodes, the user logs and the agent prompts
- FingerTip-20K, https://www.kaggle.com/datasets/qinglongyang/fingertip-20k: screenshots and recorded actions

Each user's log is split by time: the first 80% is history, the last tenth of that is the validation split, and the
test split is the set of 775 episodes that the benchmark defines.
"""

from __future__ import annotations

import contextlib
import csv
import json
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Collection, Iterable, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path

from ..memory import Episode
from ..text import app_key, same_app

CHUNKS = 4
FOLDS = 5
USUAL_NAMES = {"com.alibaba.android.rimet": "钉钉", "com.baidu.BaiduMap": "百度地图", "me.ele": "饿了么"}  # not in the test split
GENERIC = {"launcher", "android", "app", "view", "activity"}  # says nothing about the app


@dataclass(frozen=True)
class Step:
    """One recorded step: the screen the user saw and what they did."""

    action: dict  # {"type": "click", "x": 500, "y": 300} with coordinates from 0 to 1000, {"type": "open_app", "app": ..}, ...
    screen: str  # path of the screenshot
    size: tuple[int, int] = (1080, 2400)  # its width and height in pixels


@dataclass(frozen=True)
class Task:
    """An episode the agent is tested on. The memory receives `episode` only after its time chunk is over."""

    request: str  # does not name the app
    episode: Episode
    steps: tuple[Step, ...]
    chunk: int = 0

    @property
    def app(self) -> str:
        return self.steps[0].action["app"]


@dataclass
class User:
    id: str
    history: list[Episode]
    tasks: list[Task]
    aliases: dict[str, str] = field(default_factory=dict)  # several names of one app -> one key
    same_app: Callable[[str | None, str | None], bool] = same_app
    strict: bool = False  # an answer is right only if `same_app` says so (ISTAS)
    fold: int = 0  # the ranker that scores this user was trained without this fold of users


def load(
    personalalign: str | Path,
    fingertip: str | Path,
    split: str = "test",
    users: Collection[str] = (),
    rewrites: str | Path | None = None,
) -> list[User]:
    """The users of the benchmark (all 82 by default), oldest episode first.

    rewrites: optional JSONL with ``{"id": .., "request": .., "note": ..}`` per episode. The paper stored a cleaned wording
    of each finished request and short preference notes in the memory. Without the file the memory keeps the user's words.
    """
    root, tips = Path(personalalign), Path(fingertip)
    clean = {row["id"]: row for row in _jsonl(rewrites)} if rewrites else {}
    samples = json.loads((root / "data/personal_execution/personal_samples.json").read_text(encoding="utf-8"))
    test_ids = {f"{s['user_id']}_{s['time']}" for s in samples}
    names: dict[str, Counter] = defaultdict(Counter)
    for sample in samples:
        names[sample["app"]][sample["app_name"]] += 1
    app_names = USUAL_NAMES | {package: c.most_common(1)[0][0] for package, c in names.items() if "launcher" not in package}

    recorded: dict[str, list[dict]] = defaultdict(list)
    if split == "test":
        for row in json.loads((root / "data/personal_execution/personal_execution.json").read_text(encoding="utf-8")):
            recorded[row["id"].rsplit("_", 1)[0]].append(row)
    log: dict[str, list[dict]] = defaultdict(list)
    with (root / "samples/total.csv").open(encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            log[row["user_id"].strip()].append(row)

    desktop = root / "samples/desktop.jpg"
    everyone = sorted({str(s["user_id"]) for s in samples})
    fold = {user: i % FOLDS for i, user in enumerate(everyone)}
    found = []
    for user in sorted(everyone, key=int):
        if users and user not in users:
            continue
        rows = sorted(log[user], key=lambda row: row["time"])
        episodes = []
        for row in rows[: int(0.8 * len(rows))]:
            steps = _recording(tips / user / user / row["time"])
            if steps and f"{user}_{row['time']}" not in test_ids:
                app = _app_of(row["intentDescription"], row["app"], app_names)
                steps = (Step({"type": "open_app", "app": app}, str(desktop), _size(desktop)), *steps)
                episodes.append((row, _episode(user, row, app, row["intentDescription"], steps, clean), steps))
        n = max(1, round(0.1 * len(episodes)))
        past, recent = episodes[:-n], episodes[-n:]
        if split == "test":
            tasks = [_test_task(user, s, recorded, tips, root, clean) for s in samples if str(s["user_id"]) == user]
            tasks.sort(key=lambda task: task.episode.id)
        else:
            tasks = [Task(without_app(row["intentDescription"], e.app), e, steps) for row, e, steps in recent]
        tasks = [replace(task, chunk=min(CHUNKS - 1, CHUNKS * i // len(tasks))) for i, task in enumerate(tasks)]
        found.append(User(user, [e for _, e, _ in past], tasks, _aliases(past), fold=fold[user]))
    return found


def _test_task(user: str, sample: dict, recorded: dict, tips: Path, root: Path, clean: dict) -> Task:
    steps, rows = [], sorted(recorded[f"{user}_{sample['time']}"], key=lambda row: int(row["id"].rsplit("_", 1)[1]))
    for row in rows:
        in_app = row["img_path"].split("Fingertip/", 1)[1:]
        screen = str(tips / in_app[0] if in_app else root / row["img_path"])
        size = _size(screen)
        steps.append(Step(parse_action(row["answer"], *size), screen, size))
    app, request = steps[0].action["app"], rows[0]["ambiguous_instruction"].strip()
    return Task(request, _episode(user, sample, app, request, steps, clean), tuple(steps))


def _episode(user: str, row: dict, app: str, request: str, steps: Iterable[Step], clean: dict) -> Episode:
    key = f"{user}_{row['time']}"
    text = clean.get(key, {})
    actions = tuple(compact(step.action) for step in steps)
    request, note = text.get("request", request).strip(), text.get("note", "")
    return Episode(app, request, actions, row["time"], row["scenario"] or "", note, key)


def _recording(folder: Path) -> tuple[Step, ...]:
    """The recorded steps inside the app. Steps without a screenshot or with an unreadable action are left out."""
    if not (folder / "action.jsonl").is_file():
        return ()
    steps = []
    for row in _jsonl(folder / "action.jsonl"):
        name, action = next(iter(row.items()))
        screen = folder / f"Screenshots_{folder.name}" / name
        if screen.is_file():
            size = _size(screen)
            with contextlib.suppress(ValueError, TypeError):
                steps.append(Step(parse_action(action, *size), str(screen), size))
    return tuple(steps)


def _size(screen: str | Path) -> tuple[int, int]:
    from PIL import Image  # reads the header only

    with Image.open(screen) as image:
        return image.size


KINDS = {"scroll": "swipe", "long_click": "long_press", "press_back": "back", "press_home": "home", "press_recent": "home",
         "finished": "finish", "terminate": "finish"}  # fmt: skip


def parse_action(text: str, width: int = 1000, height: int = 1000) -> dict:
    """Read a recorded action such as ``click(coordinates=(336, 1267), content='+')`` or ``scroll(direction='up')``."""
    if "```" in text or text.lstrip().startswith("{"):  # a few records hold JSON instead
        data = json.loads(re.search(r"\{.*\}", text, re.S)[0])
        data = data.get("arguments", data)
        kind = data.get("action") or data.get("action_type")
        point = data.get("coordinate") or data.get("coordinates") or (data.get("x"), data.get("y"))
        text = f"{kind}({tuple(point)})" if point[0] is not None else f"{kind}('{data.get('direction') or data.get('text') or ''}')"
    kind, _, rest = text.strip().partition("(")
    kind = KINDS.get(kind.lower(), kind.lower())
    if kind in ("click", "long_press"):
        x, y = (float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", rest)[:2])
        return {"type": kind, "x": _scale(x, width), "y": _scale(y, height)}
    if kind == "swipe":
        return {"type": kind, "direction": re.search(r"up|down|left|right", rest.lower())[0]}
    if kind in ("type", "open_app"):
        value = re.search(r"(?:text|content|app_name)\s*=\s*(['\"])(.*?)\1", rest, re.S)
        return {"type": kind, {"type": "text", "open_app": "app"}[kind]: value[2] if value else rest.rstrip(") ").strip("'\"") or " "}
    if kind not in ("wait", "back", "home", "finish"):
        raise ValueError(f"unknown action: {text}")
    return {"type": kind}


def _scale(value: float, extent: int) -> int:
    return min(1000, max(0, round(value / extent * 1000)))


def compact(action: dict) -> str:
    """The short form that the memory stores: ``click(500, 300)``, ``type("milk tea")``, ``back()``."""
    values = [v for k, v in action.items() if k != "type"]
    return f"{action['type']}({', '.join(json.dumps(v, ensure_ascii=False) for v in values)})"


def without_app(request: str, app: str) -> str:
    """Remove the app from a request, as in the requests of the test split ("打开微信，看看动态" -> "看看动态")."""
    text = request.strip()
    core = re.sub("(app|应用)$", "", app, flags=re.I).strip()
    pieces = (core[i : i + n] for n in range(len(core), 1, -1) for i in range(len(core) - n + 1))
    names = {app, core, next((piece for piece in pieces if piece in text), "")}
    names = sorted((name for name in names if len(name) > 1), key=len, reverse=True)
    for name in names:  # "open <app> and ..." at the start
        rest = _after(rf"(?:{POLITE})*\s*(?:{OPEN})?\s*", name, text)
        if rest is not None:
            text = rest
            break
    for name in names:  # "... in <app>" anywhere else; short names such as 天气 are also common words
        if len(name) > 2:
            text = re.sub(rf"(?:在|用|通过|去|到)\s*{re.escape(name)}{INSIDE}", "", text)
    return text.lstrip("，,、。；; ").strip() or request


POLITE = "请|帮我|麻烦|让|叫"
OPEN = "打开|启动|进入|使用|用|在|到|去|上"
INSIDE = r"\s*(?:app|App|APP|应用)?\s*(?:里面|里|中|上|内)?\s*的?\s*[，,、。；;\s]*"


def _after(lead: str, name: str, text: str) -> str | None:
    found = re.match(lead + re.escape(name) + INSIDE, text)
    return text[found.end() :] if found else None


VERBS = ("打开", "进入", "使用", "启动", "在", "去")
NAME_ENDS = ("App", "APP", "客户端", "软件", "小程序", "应用", "里", "中", "上", "内", "查看", "搜索", "点", "看", "发", "听",
             "买", "查", "设置", "，", ",", " ")  # fmt: skip


def named_app(request: str) -> str:
    """The app that an explicit request starts with ("打开微信，看看动态" -> "微信"), or an empty string."""
    text = request.strip()
    verb = next((v for v in VERBS if text.startswith(v)), None)
    if verb is None:
        return ""
    text = text[len(verb) :].lstrip()
    end = min((i for i in (text.find(word, 1) for word in NAME_ENDS) if i > 0), default=0)
    name = text[:end]
    whole = len(name) <= 16 and all((c.isascii() and (c.isalnum() or c in "-_")) or "\u4e00" <= c <= "\u9fff" or c == "·" for c in name)
    return name if whole and name not in ("手机", "桌面", "屏幕", "系统") else ""


def _app_of(request: str, package: str, app_names: dict[str, str]) -> str:
    """The app of a past episode: the one its request names, else the usual name of its Android package."""
    last = package.rsplit(".", 1)[-1]
    return named_app(request) or app_names.get(package) or (package if last.lower() in GENERIC else last)


def _aliases(past: list[tuple]) -> dict[str, str]:
    """Names that share an Android package are one app; the most frequent name becomes its key."""
    packages: dict[str, Counter] = defaultdict(Counter)
    for row, episode, _ in past:
        if not _is_launcher(row["app"]):
            packages[app_key(episode.app)][row["app"]] += 1
    names: dict[str, Counter] = defaultdict(Counter)
    for name, counts in packages.items():
        names[counts.most_common(1)[0][0]][name] += counts.total()
    return {name: group.most_common(1)[0][0] for group in names.values() for name in group}


def _is_launcher(package: str) -> bool:
    """The phone's home screen: recordings that started there do not tell which app was used."""
    return not package or "launcher" in package or package in ("com.miui.home", "com.android.systemui")


def _jsonl(path: str | Path) -> Iterator[dict]:
    with open(path, encoding="utf-8") as file:
        yield from (json.loads(line) for line in file if line.strip())
