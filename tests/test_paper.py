"""The numbers of the paper, typed from its text and tables, against the recorded outcomes."""

import pytest

from rapport.reproduce.records import BACKBONES, QWEN, runs
from rapport.reproduce.results import RESULTS
from rapport.reproduce.stats import Gain


def table(name):
    """{first cells of a row that are text: numbers}"""
    rows = {}
    for row in RESULTS[name]().rows:
        n = next(i for i, x in enumerate(row) if not isinstance(x, str))
        key = row[:n] if n > 1 else row[0]
        rows[key] = [x.value if isinstance(x, Gain) else x for x in row[n:]]
    return rows


near = lambda values: pytest.approx(values, abs=0.0051)  # noqa: E731
bounds = lambda values: pytest.approx(values, abs=0.02)  # of an interval: the paper used other random draws  # noqa: E731


def test_the_data():
    r = runs("qwen3-vl-4b")
    assert (len(r.user), len(set(r.user)), r.steps.sum()) == (775, 82, 7915)
    assert len(runs("qwen3-vl-4b", split="validation").user) == 1553


def test_cold_start_gap():
    rows = table("cold-start")
    paper = {"2B": ([67.14, 44.34], [39.58, 31.55]), "4B": ([75.17, 48.94], [47.67, 35.63]), "8B": ([75.05, 48.96], [44.50, 34.42])}
    for size, (full, short) in paper.items():
        assert rows[f"Qwen3-VL-{size}", "full", "never"] == near([0, *full])
        assert rows[f"Qwen3-VL-{size}", "3 episodes", "never"] == near([0, *short])


def test_keeping_the_answers_helps_every_trigger():
    found = RESULTS["evolution"]().rows
    pairs, pooled = [row for row in found if row[1] != "all"], {row[0]: row for row in found if row[1] == "all"}
    assert len(pairs) == 12 and all(row[2].value > 0 and row[2].significant for row in pairs)
    everything = pooled["All, pooled"][2]
    assert everything.value == near(3.11) and [everything.low, everything.high] == bounds([2.38, 3.89])
    assert everything.better == 70 and everything.p < 0.001
    assert pooled["Rapport, pooled"][2].value == near(3.44) and pooled["LLM triggers, pooled"][2].value == near(3.01)


def test_self_ask_needs_fewer_questions():
    points = [row[2] for row in table("self-ask-evolution").values()]
    assert points == near([-17.42, -16.52, -14.97])


def test_what_a_rule_does():
    rows = table("mechanism")
    assert rows["Only stops the repeated question"] == near([3.13]) and rows["Only shown to the agent"] == near([3.20])


def test_what_is_kept():
    kept, again = table("what-is-kept"), table("repeats")
    assert [row[3] for row in kept.values()] == [near(x) for x in (1.47, 2.96, 3.34, 3.44)]
    assert [row[-1] for row in again.values()] == [pytest.approx(x, abs=0.051) for x in (56.0, 16.5, 16.1, 14.7, 6.9)]


def test_main_table():
    rows = table("main")
    assert rows["Self-ask"] == near([26.84, 53.01, 2.63, 27.48, 56.17, 1.34, 30.45, 56.54, 1.38])
    assert rows["P(True)"][1::3] == near([54.47, 57.03, 56.61]) and rows["P(True)"][2::3] == near([1.16, 0.48, 1.31])
    assert rows["KnowNo"][1::3] == near([54.85, 56.96, 57.27]) and rows["KnowNo"][2::3] == near([0.78, 0.55, 0.65])
    assert rows["HIM-Agent"][2::3] == near([10.67, 6.48, 6.18]) and rows["AWM"][2::3] == near([18.48, 15.61, 16.52])
    assert rows["Random asking"][2::3] == near([5.42, 3.90, 4.44]) and rows["CLAM"][2] is None
    ours = RESULTS["main"]().rows
    budget50 = next(row for row in ours if row[0] == "Rapport, budget 50%")
    assert [budget50[i] for i in (1, 2, 4, 5, 7, 8)] == near([34.58, 56.27, 33.03, 58.11, 32.13, 58.20])


def test_rapport_against_every_method():
    rows = {row[0]: row for row in RESULTS["rapport-vs-self-ask"]().rows}
    assert [rows[BACKBONES[b]][1].value for b in QWEN] == near([2.63, 1.34, 1.38])
    pooled = rows["All, pooled over users"][1]
    assert pooled.value == near(1.78) and [pooled.low, pooled.high] == bounds([0.69, 2.88]) and pooled.p < 0.002
    everyone = RESULTS["against-all"]().rows
    asking = [row[2] for row in everyone if row[1] == "asks"]
    assert len(asking) == 13 and all(g.value > 0 for g in asking) and sum(g.significant for g in asking) == 7
    assert [everyone[0][0], everyone[1][0]] == ["KnowNo", "P(True)"] and [g.value for g in asking[:2]] == near([0.66, 0.98])


def test_cost():
    rows = table("cost")
    assert [rows["Rapport"][i] for i in (2, 4)] == [3016, 3401]
    others = [rows[name] for name in ("Self-ask", "P(True)", "KnowNo")]
    saved = [100 * (1 - rows["Rapport"][i] / other[i]) for other in others for i in (2, 4)]
    assert min(saved) == pytest.approx(24, abs=0.5) and max(saved) == pytest.approx(28, abs=0.5)


def test_budgets():
    rows = {k: v for k, v in table("budget").items() if k[0] == "Qwen3-VL-4B"}
    curve = [(row[0], row[1]) for row in rows.values()]
    paper = [(0, 50.31), (7.87, 53.19), (15.48, 55.84), (24.77, 57.22), (33.03, 58.11), (46.06, 59.14), (58.32, 59.46)]
    assert curve == [near(point) for point in paper]


def test_oracle_and_simple_predictors():
    share = [row[2] for (_, history), row in table("oracle").items() if history == "full"]
    assert share == pytest.approx([62.9, 67.9, 73.5], abs=0.08)
    rows = table("without-llm")
    assert rows["Nearest past episode"] == near([63.10, 43.78, 30.57, 28.93]) and rows["Rapport, never asks"][0] == near(77.74)


def test_second_dataset():
    rows = [row for row in RESULTS["second-dataset"]().rows if row[0] != "Random asking"]
    pairs = [g for row in rows for g in row[1:4] if g]
    assert len(pairs) == 23 and all(g.value > 0 for g in pairs) and sum(g.significant for g in pairs) == 20
    pooled = {row[0]: row[4].value for row in rows}
    assert pooled["P(True)"] == near(6.86) and min(pooled.values()) == near(6.43) and max(pooled.values()) == near(21.50)


@pytest.mark.parametrize("name", RESULTS)
def test_every_result_has_a_table(name):
    found = RESULTS[name]()
    assert found.rows and found.title and all(len(row) == len(found.columns) for row in found.rows)
    assert str(found).count("\n") >= len(found.rows) and found.markdown().startswith("### ")


def test_all_sizes_have_the_same_ablations():
    for name in ("cold3/rapport.no-rules@40", "cold3/rapport.frozen@40", "rapport.no-agent-features@0"):
        assert all(name in runs(b) for b in QWEN)


def test_the_registered_questions_on_the_second_dataset():
    rows = {row[0]: row[1:] for row in RESULTS["second-dataset-registered"]().rows}
    kept, first = rows["Keeping the answers, all triggers"], rows["Rapport over self-ask, full history"]
    assert kept[0] is None and round(kept[3].value, 2) == 3.23 and kept[3].significant
    assert round(first[3].value, 2) == 3.24 and first[3].significant
