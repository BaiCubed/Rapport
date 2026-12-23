import numpy as np
import pytest

from rapport import Episode, Example, Memory, Ranker, candidates
from rapport.features import NAMES
from rapport.ranker import Logistic, available, budget_thresholds

HISTORY = [
    Episode("WeChat", "Send Mom a photo", time="2025-04-07 19:05", place="home"),
    Episode("Meituan", "Order milk tea", time="2025-04-08 15:20", place="office"),
    Episode("Meituan", "Order noodles", time="2025-04-09 12:10", place="office"),
]


def features(request="Order milk tea", guess="Eleme", confidence=0.6, history=HISTORY, **now):
    found = candidates(Memory(history), request, guess, confidence, **now)
    return found.apps, [dict(zip(NAMES, row, strict=True)) for row in found.x]


def test_the_agent_and_the_memory_propose_apps():
    apps, rows = features(place="office")
    assert apps == ["Eleme", "meituan", "wechat"]
    agent, memory, _ = rows
    assert len(NAMES) == 22
    assert (agent["agent_pick"], agent["agent_sure"], agent["agent_unsure"], agent["agent_new"]) == (1, 0.6, 0.4, 1)
    assert agent["never_used"] == 1 and memory["never_used"] == 0
    assert memory["agent_pick"] == 0 and memory["words_top1"] == memory["meaning_top1"] == memory["card_top1"] == 1
    assert memory["use_share"] == pytest.approx(2 / 3) and memory["place_share"] == 1 and memory["staleness"] == 0
    assert memory["log_memory"] == pytest.approx(np.log(4))


def test_the_same_app_is_proposed_once():
    apps, rows = features(guess="Meituan App")
    assert apps == ["Meituan App", "wechat"]
    assert rows[0]["agent_new"] == 0 and rows[0]["use_share"] == pytest.approx(2 / 3)


def test_without_guess_or_memory():
    assert features(guess=None)[0] == ["meituan", "wechat"]
    assert features(history=[])[0] == ["Eleme"]
    assert features(guess=None, history=[])[0] == []
    empty = candidates(Memory(), "x", None, 0.5)
    choice = Ranker.load().choose(empty)
    assert choice.app is None and choice.risk == 1


def test_logistic_reaches_the_optimum():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(400, 5)) * [1, 10, 0.1, 1, 0]
    y = (x[:, 0] - x[:, 1] / 10 + rng.logistic(size=400) > 0.3).astype(float)
    model = Logistic.fit(x, y)
    z = (x - model.mean) / model.scale
    slope = model.coef + 0.5 * z.T @ (model(x) - y)
    assert np.abs(slope).max() < 1e-6 and abs((model(x) - y).sum()) < 1e-6
    assert model.coef[0] > 0 > model.coef[1] and model.coef[4] == 0


def examples():
    """Users whose agent is right when it is sure and whose memory is right when it is not."""
    rng = np.random.default_rng(2)
    for user in range(12):
        for _ in range(30):
            sure = rng.random()
            found = candidates(Memory(HISTORY), "Order milk tea", "Eleme", sure)
            yield Example(f"u{user}", found, [sure > 0.5, sure <= 0.5, False], last=3 * (rng.random() < 0.3))


def test_fit_learns_whom_to_trust(tmp_path):
    ranker = Ranker.fit(examples())
    sure, unsure = (ranker.choose(candidates(Memory(HISTORY), "Order milk tea", "Eleme", c), "Eleme") for c in (0.95, 0.05))
    assert sure.app == "Eleme" and unsure.app == "meituan"
    doubt = ranker.choose(candidates(Memory(HISTORY), "Order milk tea", "Eleme", 0.5), "Eleme")
    assert doubt.risk > sure.risk
    assert len(ranker.folds) == 5

    ranker.save(tmp_path / "mine.json")
    again = Ranker.load(tmp_path / "mine.json")
    assert np.array_equal(again.long.coef, ranker.long.coef) and again.threshold(0.3) == ranker.threshold(0.3)
    assert set(again.thresholds) == {"full", "cold3"}
    with pytest.raises(ValueError, match="no thresholds for 'cold10', only for"):
        Ranker.load(tmp_path / "mine.json", budgets="cold10")
    held_out = Ranker.load(tmp_path / "mine.json", fold=2)
    assert np.array_equal(held_out.short.coef, ranker.folds[2].short.coef)


def test_budgets_become_thresholds():
    risks = np.linspace(0, 1, 201)
    limits = budget_thresholds(risks)
    for budget in (5, 30, 80):
        assert 100 * np.mean(risks > limits[budget - 1]) == pytest.approx(budget, abs=0.6)
    ranker = Ranker.load()
    assert ranker.threshold(0) == float("inf") and ranker.threshold(1) < 0
    assert np.all(np.diff([ranker.threshold(b / 100) for b in range(1, 100)]) <= 0)


def test_short_histories_use_their_own_model():
    ranker = Ranker.load()
    many = [Episode(e.app, e.request, (), e.time, e.place) for _ in range(14) for e in HISTORY]
    few_found, many_found = (candidates(Memory(h), "Order milk tea", "Eleme", 0.6) for h in (HISTORY, many))
    assert np.array_equal(ranker.choose(few_found).scores, ranker.short(few_found.x))
    assert np.array_equal(ranker.choose(many_found).scores, ranker.long(many_found.x))


@pytest.mark.parametrize("name", available())
def test_every_ranker_of_the_paper_loads(name):
    ranker = Ranker.load(name)
    for budgets in ("cold3", "cold10"):  # new users look riskier, so the same budget means a higher limit
        assert Ranker.load(name, budgets=budgets).threshold(0.3) > ranker.threshold(0.3)
    folds = [Ranker.load(name, fold=k) for k in range(5)]
    assert not np.array_equal(folds[0].long.coef, folds[1].long.coef)


def test_a_wrong_name_is_explained():
    with pytest.raises(FileNotFoundError, match="qwen3-vl-4b"):
        Ranker.load("gpt")
