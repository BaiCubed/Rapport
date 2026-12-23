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


def test_the_data():
    r = runs("qwen3-vl-4b")
    assert (len(r.user), len(set(r.user)), r.steps.sum()) == (775, 82, 7915)
    assert len(runs("qwen3-vl-4b", split="validation").user) == 1553


def test_cold_start_gap():
    rows = table("cold-start")
    paper = {"2B": ([68.39, 44.85], [41.57, 32.27]), "4B": ([74.89, 48.84], [48.53, 36.27]), "8B": ([74.90, 48.85], [44.59, 34.51])}
    for size, (full, short) in paper.items():
        assert rows[f"Qwen3-VL-{size}", "full", "never"] == near([0, *full])
        assert rows[f"Qwen3-VL-{size}", "3 episodes", "never"] == near([0, *short])


def test_keeping_the_answers_helps_every_trigger():
    found = RESULTS["evolution"]().rows
    pairs, pooled = [row for row in found if row[1] != "all"], {row[0]: row for row in found if row[1] == "all"}
    assert len(pairs) == 23 and all(row[2].value > 0 for row in pairs)
    everything = pooled["All, pooled"][2]
    assert [everything.value, everything.low, everything.high] == near([1.39, 0.95, 1.84])
    assert everything.better == 68 and everything.p < 0.001
    assert pooled["Rapport, pooled"][2].value == near(1.59) and pooled["LLM triggers, pooled"][2].value == near(1.32)


def test_self_ask_needs_fewer_questions():
    points = [row[2] for row in table("self-ask-evolution").values()]
    assert len(points) == 6 and max(points) == near(-9.03) and min(points) == near(-13.68)


def test_what_a_rule_does():
    rows = table("mechanism")
    assert rows["Only stops the repeated question"] == near([0.81]) and rows["Only shown to the agent"] == near([0.27])


def test_main_table():
    rows = table("main")
    assert rows["Self-ask"] == near([29.16, 52.89, 2.90, 27.35, 55.99, 1.08, 30.58, 56.60, 1.09])
    assert rows["P(True)"][1::3] == near([54.86, 56.85, 56.68]) and rows["P(True)"][2::3] == near([0.92, 0.22, 1.01])
    assert rows["KnowNo"][1::3] == near([55.20, 56.79, 57.19]) and rows["KnowNo"][2::3] == near([0.58, 0.29, 0.50])
    assert rows["HIM-Agent"][2::3] == near([11.73, 5.90, 5.84]) and rows["AWM"][2::3] == near([18.13, 15.23, 16.61])
    assert rows["Random asking"][2::3] == near([6.68, 4.74, 5.09]) and rows["CLAM"][2] is None
    ours = RESULTS["main"]().rows
    budget50 = next(row for row in ours if row[0] == "Rapport, budget 50%")
    assert [budget50[i] for i in (1, 2, 4, 5, 7, 8)] == near([34.97, 56.17, 32.90, 57.80, 32.39, 57.96])


def test_rapport_against_self_ask():
    rows = {row[0]: row for row in RESULTS["rapport-vs-self-ask"]().rows}
    assert [rows[name][1].value for name in BACKBONES.values()] == near([2.90, 1.08, 1.09, 0.38, 1.53, 1.11])
    pooled = rows["All, pooled over users"][1]
    assert [pooled.value, pooled.low, pooled.high] == near([1.35, 0.53, 2.16]) and pooled.p == pytest.approx(0.001, abs=5e-4)


def test_cost():
    rows = table("cost")
    assert [rows["Rapport"][i] for i in (2, 4)] == [2835, 3432]
    others = [rows[name] for name in ("Self-ask", "P(True)", "KnowNo")]
    saved = [100 * (1 - rows["Rapport"][i] / other[i]) for other in others for i in (2, 4)]
    assert min(saved) == pytest.approx(21, abs=0.5) and max(saved) == pytest.approx(29, abs=0.5)


def test_budgets():
    rows = {k: v for k, v in table("budget").items() if k[0] == "Qwen3-VL-4B"}
    curve = [(row[0], row[1]) for row in rows.values()]
    paper = [(0, 50.07), (8.77, 53.05), (15.61, 55.59), (24.52, 56.70), (32.90, 57.80), (46.71, 58.91), (57.94, 59.23)]
    assert curve == [near(point) for point in paper]


def test_oracle_and_questions():
    share = [row[2] for (_, history), row in table("oracle").items() if history == "full"]
    assert share == near([64.85, 64.58, 71.32])
    rows = table("new-user-questions")
    assert max(rows["Rapport, budget 40%"] + rows["Rapport, budget 50%"]) < 1.4 < 1.8 < min(rows["Self-ask"])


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
