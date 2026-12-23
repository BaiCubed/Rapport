"""The evaluation loop on a tiny made-up benchmark, with a scripted model."""

import json
import re

import pytest

from rapport import HashEmbedder, Memory, Ranker
from rapport.bench import androidintent, istas
from rapport.bench.agent import EXAMPLES, Agent, read_action, succeeded
from rapport.bench.models import Reply
from rapport.bench.run import fit, method, run
from rapport.bench.session import Session, read, report

Image = pytest.importorskip("PIL.Image")

APPS = {"com.tencent.mm": "微信", "com.sankuai.meituan": "美团", "tv.danmaku.bili": "哔哩哔哩"}
PACKAGES = list(APPS)
WISH = {"com.tencent.mm": "给妈妈发一张照片", "com.sankuai.meituan": "点一杯奶茶", "tv.danmaku.bili": "看做饭节目的更新"}


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    """Two users with 25 logged episodes each, and four test episodes per user that the log also contains."""
    root, tips = tmp_path_factory.mktemp("personalalign"), tmp_path_factory.mktemp("fingertip")
    for folder in ("data/personal_execution", "samples", "src/eval_execution"):
        (root / folder).mkdir(parents=True)
    (root / "src/eval_execution/prompt.py").write_text(
        'QWEN3VL_SYSTEM_PROMPT = """You use a phone."""\n'
        'QWEN3_USER_PROMPT = """Note:\n## User Profile\n{user_profile}\n## User Historical Actions\n{history_actions}\n'
        "## User's query\n{instruction}\n\"\"\"\nraise SystemExit('never run')\n"
    )
    Image.new("RGB", (540, 1200)).save(root / "samples/desktop.jpg")
    rows, samples, steps = ["user_id,time,app,scenario,intentDescription"], [], []
    for user in ("7", "12"):
        for i in range(25):
            time, package = f"202504{i + 1:02d}_1{i % 10}0000", PACKAGES[i % 3]
            rows.append(f'{user},{time},{package},{"家" if i % 2 else "公司"},"打开{APPS[package]}，{WISH[package]}"')
            folder = tips / user / user / time
            (folder / f"Screenshots_{time}").mkdir(parents=True)
            for name in ("1.jpg", "2.jpg"):
                Image.new("RGB", (400, 800)).save(folder / f"Screenshots_{time}" / name)
            lines = [{"1.jpg": "click(coordinates=(200, 400), content='+')"}, {"2.jpg": "finished()"}, {"3.jpg": "wait()"}]
            (folder / "action.jsonl").write_text("\n".join(json.dumps(line) for line in lines))
            if i >= 21:
                samples.append({"user_id": int(user), "time": time, "app": package, "app_name": APPS[package], "scenario": "家"})
                shared = {"instruction": f"打开{APPS[package]}，{WISH[package]}", "ambiguous_instruction": WISH[package]}
                screens = ["samples/desktop.jpg"] + [f"/x/Fingertip/{user}/{user}/{time}/Screenshots_{time}/{k}.jpg" for k in (1, 2)]
                for k, answer in enumerate((f"open_app(app_name='{APPS[package]}')", "click(coordinates=(200, 400))", "finished()")):
                    steps.append({"id": f"{user}_{time}_{k}", "img_path": screens[k], "answer": answer} | shared)
    (root / "samples/total.csv").write_text("\ufeff" + "\n".join(rows), encoding="utf-8")
    (root / "data/personal_execution/personal_samples.json").write_text(json.dumps(samples))
    (root / "data/personal_execution/personal_execution.json").write_text(json.dumps(steps))
    return root, tips


class Scripted:
    """Always opens WeChat unless a confirmed choice is in the prompt; is asked by self-ask; doubts itself otherwise."""

    calls = 0

    def generate(self, prompts, max_tokens=256, temperature=0.0, seed=None, first=1):
        self.calls += 1
        return [Reply(self.answer(p), 100, 0.6, {"A": -1.2, "B": -0.4}) for p in prompts]

    def answer(self, prompt):
        if "PROCEED or ASK" in prompt.text:
            return "ASK"
        if not prompt.system:
            return "Confidence: 40"
        if "open_app" in prompt.text.split("## User Historical Actions")[1].split("\n")[1]:
            return '{"action": "click", "coordinate": [500, 500]}'
        chosen = re.search(r"the user chose (\S+) \(confirmed", prompt.text)
        app = chosen[1] if chosen else "微信"
        return f'<tool_call>\n{{"name": "mobile_use", "arguments": {{"action": "open_app", "app_name": "{app}"}}}}\n</tool_call>'


@pytest.fixture
def agent(files):
    return Agent(Scripted(), files[0])


def test_the_split(files):
    users = androidintent.load(*files)
    assert [u.id for u in users] == ["7", "12"] and [u.fold for u in users] == [1, 0]
    user = users[0]
    assert len(user.history) == 18 and len(user.tasks) == 4  # 20 of 25 episodes, minus two for validation
    assert user.history[0].app == "微信" and user.history[0].actions == ('open_app("微信")', "click(500, 500)", "finish()")
    assert user.tasks[0].request == WISH[user.tasks[0].episode.app and PACKAGES[0]] and [t.chunk for t in user.tasks] == [0, 1, 2, 3]
    assert user.tasks[0].steps[0].size == (540, 1200) and len(user.tasks[0].steps) == 3
    assert all(t.episode.request == t.request for t in user.tasks)  # the memory keeps the user's words
    past = {e.id for e in user.history}
    recent = androidintent.load(*files, split="validation", users={"7"})[0].tasks
    assert len(recent) == 2 and not past & {t.episode.id for t in recent + user.tasks}
    assert recent[0].request in WISH.values()  # the app's name is removed


def test_rewritten_requests_replace_the_log(files, tmp_path):
    first = androidintent.load(*files)[0].history[0]
    (tmp_path / "clean.jsonl").write_text(json.dumps({"id": first.id, "request": "发照片", "note": "with a caption"}) + "\n")
    again = androidintent.load(*files, rewrites=tmp_path / "clean.jsonl")[0].history[0]
    assert (again.request, again.note) == ("发照片", "with a caption")


def test_the_prompt(files, agent):
    task = androidintent.load(*files)[0].tasks[0]
    prompt = agent.prompt(task, evidence="### Past\n- something")
    assert prompt.system == "You use a phone." + EXAMPLES and prompt.screen.endswith("desktop.jpg")
    assert prompt.text.index("### Past") < prompt.text.index("## User's query") < prompt.text.index(task.request)
    assert "click(start_box='<|box_start|>(200,400)<|box_end|>')" in agent.prompt(task, 2).text


def test_the_loop_learns(files, agent):
    users = androidintent.load(*files)
    asked = run(users, "always-ask.shared-memory", agent, HashEmbedder())
    assert len(asked) == 8 and all(r.right for r in asked)
    assert [r.rule for r in asked] == [False] * 6 + [True] * 2  # the last request of each user repeats the first one
    assert [r.asked for r in asked] == [True] * 6 + [False] * 2
    alone = run(users, "agent", agent, HashEmbedder())
    assert not any(r.asked for r in alone) and [r.right for r in alone] == [r.alone for r in alone]
    silent = run(users, "always-ask.shared-memory", agent, HashEmbedder(), unanswered=1.0)
    assert [r.right for r in silent] == [r.alone for r in alone] and not any(r.rule for r in silent)
    misled = run(users, "always-ask.shared-memory", agent, HashEmbedder(), wrong=1.0)
    assert not any(r.right for r in misled if not r.alone)


@pytest.mark.parametrize(
    ("name", "joins"),
    [
        ("cold3/random", lambda r: True),
        ("cold3/random.no-rules", lambda r: True),
        ("cold3/random.no-growth", lambda r: False),
        ("cold3/random.frozen", lambda r: False),
        ("cold3/random.answers-in-memory", lambda r: r.asked),
    ],
)
def test_what_joins_the_memory(name, joins, files, agent, monkeypatch):
    added, add = [], Memory.add
    monkeypatch.setattr(Memory, "add", lambda memory, episode: (added.append(episode.id), add(memory, episode)))
    records = run(androidintent.load(*files), name, agent, HashEmbedder(), seed=5)
    assert {r.asked for r in records} == {True, False}
    tested = {r.episode for r in records}
    assert [i for i in added if i in tested] == [r.episode for r in records if joins(r)]
    added.clear()
    run(androidintent.load(*files), name, agent, HashEmbedder(), answers_only=True)
    assert not tested & set(added)


def test_a_grown_memory_reaches_the_agent(files):
    seen = []

    class Spy(Scripted):
        def answer(self, prompt):
            seen.append(prompt.text)
            return super().answer(prompt)

    users, agent = androidintent.load(*files, users={"7"}), Agent(Spy(), files[0])
    run(users, "cold3/agent", agent, HashEmbedder())
    grown, seen[:] = list(seen), []
    run(users, "cold3/agent.fixed-memory", agent, HashEmbedder())
    assert len(grown[-1]) > len(seen[-1]) and grown[0] == seen[0]


@pytest.mark.parametrize("name", [
    "rapport@30", "cold3/rapport.frozen@40", "cold3/rapport.cold-budget@30", "confidence@30", "verbalized@30", "p-true@30",
    "semantic-entropy@30", "knowno@e10", "clam",
    "procot", "self-ask.shared-memory", "two-path", "random", "personal-rag", "generative-agents", "user-profile", "memorybank",
])  # fmt: skip
def test_every_method_runs(name, files, agent, tmp_path):
    session = Session(lambda split: androidintent.load(*files, split=split), agent, HashEmbedder(), tmp_path)
    records = session.records(name)
    assert len(records) == 8 and {r.chunk for r in records} == {0, 1, 2, 3}
    assert all(r.tokens >= 100 for r in records)


def test_a_session_continues_and_reports(files, tmp_path):
    model = Scripted()
    load = lambda split: androidintent.load(*files, split=split)  # noqa: E731
    session = Session(load, Agent(model, files[0]), HashEmbedder(), tmp_path, answers_only=True)
    names = ["rapport@0", "rapport@100", "self-ask", "cold3/rapport@40"]
    first = [session.records(n) for n in names]
    session.later()
    calls = model.calls
    assert [session.records(n) for n in names] == first and session.later() and model.calls == calls
    runs = read(tmp_path)
    assert set(runs.names) == set(names) and runs.steps.tolist() == [3] * 8
    methods, *gains = report(runs)
    assert len(methods.rows) == 4 and gains[0].rows[0][0] == "self-ask"
    (tmp_path / "test/broken.jsonl").write_text((tmp_path / "test/self-ask.jsonl").read_text().split("\n")[0])
    with pytest.raises(ValueError, match="same episodes"):
        read(tmp_path)


def test_a_new_ranker_from_validation(files, agent):
    ranker = fit(androidintent.load(*files, split="validation"), agent, HashEmbedder())
    assert isinstance(ranker, Ranker) and set(ranker.thresholds) == {"full", "cold3", "cold10"}


def test_istas(tmp_path):
    n, apps = 30, ["google_chrome", "You Tube", "Google Maps"]
    columns = {
        "timestamp": {str(i): 1_500_000_000_000 + i * 3_600_000 for i in range(n)}, "UserID": {str(i): 5 for i in range(n)},
        "Query": {str(i): f" weather  {i}" for i in range(n)}, "App": {str(i): apps[i % 3] for i in range(n)}, "AppUsages": {},
    }  # fmt: skip
    (tmp_path / "istas.json").write_text(json.dumps(columns))
    user = istas.load(tmp_path / "istas.json", screen="home.jpg")[0]
    assert (len(user.history), len(user.tasks)) == (15, 9) and user.strict
    assert user.history[0].app == "Google Chrome" and user.history[0].request == "weather 0"
    assert istas.same_app("Chrome", "google chrome browser") is False and istas.same_app("Chrome", "Google Chrome")
    assert not istas.same_app("Google", "Google Maps")
    assert len(istas.load(tmp_path / "istas.json", "validation")[0].tasks) == 6


@pytest.mark.parametrize(("text", "action"), [
    ('<tool_call>\n{"arguments": {"action": "open_app", "app_name": "微信"}}\n</tool_call>', {"type": "open_app", "app": "微信"}),
    ('{"action": "click", "coordinate": [999, 0]}', {"type": "click", "x": 1000, "y": 0}),
    ('{"action": "swipe", "coordinate": [500, 800], "coordinate2": [500, 200]}', {"type": "swipe", "direction": "up"}),
    ('{"action": "type", "text": "tea"}', {"type": "type", "text": "tea"}),
    ('I will open_app(app_name="微信")', {"type": "open_app", "app": "微信"}),
    ('{"action": "terminate"}', {"type": "finish"}), ("no idea", {"type": "wait"}), ('{"action": "click"}', {"type": "wait"}),
])  # fmt: skip
def test_reading_actions(text, action):
    assert read_action(text) == action


def test_the_step_check():
    click = {"type": "click", "x": 500, "y": 500}
    assert succeeded(click | {"x": 600}, click) and not succeeded(click | {"x": 650}, click)
    assert succeeded({"type": "open_app", "app": "Bilibili HD"}, {"type": "open_app", "app": "bilibili"})
    assert not succeeded({"type": "open_app", "app": "Google Maps"}, {"type": "open_app", "app": "Google"}, istas.same_app)
    assert succeeded({"type": "type", "text": "milk teas"}, {"type": "type", "text": "milk tea"})
    assert not succeeded({"type": "wait"}, click)


@pytest.mark.parametrize(("text", "action"), [
    ("click(coordinates=(540, 1200), content='+')", {"type": "click", "x": 500, "y": 500}),
    ("scroll(direction='down')", {"type": "swipe", "direction": "down"}), ("type(content='a, b')", {"type": "type", "text": "a, b"}),
    ("press_back()", {"type": "back"}), ('```json\n{"action": "open_app", "text": "微信"}\n```', {"type": "open_app", "app": "微信"}),
])  # fmt: skip
def test_reading_the_log(text, action):
    assert androidintent.parse_action(text, 1080, 2400) == action


@pytest.mark.parametrize(("request_", "app", "left"), [
    ("打开微信，看看动态", "微信", "看看动态"), ("请帮我打开美团App点奶茶", "美团", "点奶茶"),
    ("在哔哩哔哩里搜索做饭", "哔哩哔哩", "搜索做饭"),
    ("看看天气", "天气", "看看天气"), ("打开微信", "微信", "打开微信"),
])  # fmt: skip
def test_the_app_is_removed_from_requests(request_, app, left):
    assert androidintent.without_app(request_, app) == left


def test_method_names():
    plan = method("cold3/rapport.frozen@40")
    assert (plan.last, plan.level, plan.grow, plan.rules, plan.trigger) == (3, 40, "none", False, "rapport")
    assert method("knowno@e10").level == 10 and method("self-ask").by_meaning is False
    for wrong in ("nobody", "rapport", "rapport.nothing@30"):
        with pytest.raises(ValueError, match=r"unknown method|needs a level"):
            method(wrong)
