from datetime import datetime

import pytest

from rapport import Episode, Memory, Rule, exact_app, same_app
from rapport.memory import as_time, part_of_day
from rapport.text import BM25, tokenize

DAY = "2025-04-07 19:05"


def test_tokens_cover_both_languages():
    assert tokenize("Open Taobao 3C") == ["open", "taobao", "3c"]
    assert tokenize("看动态") == ["看", "动", "态", "看动", "动态"]
    assert tokenize("") == []


def test_bm25_ranks_shared_words_first():
    index = BM25(["order milk tea", "send a photo to mom", "order a taxi"])
    scores = index.scores("order tea")
    assert scores.argmax() == 0
    assert scores[1] == 0 < scores[2]
    assert BM25([]).scores("x").size == 0


@pytest.mark.parametrize(("a", "b", "loose", "strict"), [
    ("Bilibili", "bilibili HD", True, False), ("Google", "Google Maps", True, False), ("Weibo App", "weibo", True, True),
    ("WeChat", "Weibo", False, False), (None, "Weibo", False, False), ("", "", False, False),
])  # fmt: skip
def test_app_names(a, b, loose, strict):
    assert same_app(a, b) is loose
    assert exact_app(a, b) is strict


def test_times():
    assert as_time("20250414_193005") == datetime(2025, 4, 14, 19, 30, 5)
    assert as_time("2025-04-14T19:30") == datetime(2025, 4, 14, 19, 30)
    assert as_time("") is None and as_time("soon") is None
    assert [part_of_day(datetime(2025, 1, 1, h)) for h in (0, 6, 12, 18)] == ["night", "morning", "afternoon", "evening"]


@pytest.fixture
def memory():
    return Memory([
        Episode("WeChat", "Send Mom a photo of the lake", ["tap(1, 2)"], DAY, "home"),
        Episode("Meituan", "Order the usual milk tea", (), "2025-04-08 15:20", "office"),
        Episode("Bilibili", "Watch the new episode of the cooking show", (), "2025-04-09 20:41", "home"),
    ])  # fmt: skip


def test_recall_and_skills(memory):
    assert memory.recall("Order my usual milk tea", 1)[0].app == "Meituan"
    assert [card.app for card in memory.skills("photo for Mom")] == ["wechat"]
    assert Memory().recall("anything") == [] and Memory().skills("anything") == []


def test_evidence_shows_episodes_cards_and_choices(memory):
    memory.confirm("Book a table", "Dianping", DAY)
    text = memory.evidence("Book a table")
    assert "Retrieved Historical Episodes:" in text
    assert "the user chose Dianping (confirmed 2025-04-07 19:05)" in text
    assert "Dianping" not in memory.evidence("Book a table", rules=False)
    assert "### Personal App Skill Cards" in memory.evidence("milk tea")
    assert "### Personal App Skill Cards" not in memory.evidence("milk tea", skills=False)
    assert Memory().evidence("anything") == ""


def test_a_rule_matches_similar_requests_only(memory):
    memory.confirm("Like the number two on the hot list", "Bilibili")
    assert memory.confirmed("Like the number two on the hot list!")[0].app == "Bilibili"
    assert memory.confirmed("Pay the electricity bill") == []


def test_the_newest_of_equal_rules_comes_first(memory):
    memory.confirm("Get a ride", "Ride A")
    memory.confirm("Get a ride", "Ride B")
    assert [r.app for r in memory.confirmed("Get a ride")] == ["Ride B", "Ride A"]


def test_safeguards_against_wrong_answers():
    careful = Memory(newest_wins=True, min_count=2)
    careful.confirm("Get a ride", "Ride A")
    assert careful.confirmed("Get a ride") == []  # needs two equal answers
    careful.confirm("Get a ride", "Ride A")
    assert careful.confirmed("Get a ride")[0].count == 2
    careful.confirm("Get a ride", "Ride B")  # a contradiction starts over
    assert careful.rules == [Rule("Get a ride", "Ride B")]


def test_growing_and_forgetting(memory):
    before = memory.recall("Call a taxi to the airport")
    taxi = Episode("DiDi", "Call a taxi to the airport")
    memory.add(taxi)
    assert memory.recall("Call a taxi to the airport", 1) == [taxi]
    memory.forget(taxi)
    assert memory.recall("Call a taxi to the airport") == before
    assert "didi" not in memory.cards
    rule = memory.confirm("Call a taxi", "DiDi")
    memory.forget(rule)
    assert memory.rules == []


def test_a_new_user_starts_with_the_last_episodes(memory):
    memory.confirm("x", "y")
    new = memory.last(1)
    assert [e.app for e in new.episodes] == ["Bilibili"] and new.rules == memory.rules
    new.confirm("z", "y")
    assert len(memory.rules) == 1  # the copy is independent


def test_save_and_load(memory, tmp_path):
    memory.aliases["wx"] = "wechat"
    memory.confirm("Book a table", "Dianping", DAY)
    memory.save(tmp_path / "memory.json")
    again = Memory.load(tmp_path / "memory.json")
    assert again.episodes == memory.episodes and again.rules == memory.rules
    assert again.canonical("WX") == "wechat" and again.name("wx") == "WeChat"
    assert again.evidence("Book a table") == memory.evidence("Book a table")
