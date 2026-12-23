import pytest

from rapport import Assistant, Episode, Memory


@pytest.fixture
def me():
    past = [Episode("WeChat", "Send Mom a photo of the lake"), Episode("Meituan", "Order the usual milk tea")]
    return Assistant(Memory(past), budget=0.3)


def test_asks_when_unsure_and_keeps_the_answer(me):
    first = me.decide("Like the number two on the hot list", "Weibo", 0.58)
    assert first.ask and first.rule is None
    me.answer(first, "Bilibili")
    me.finish(first, ["open_app('Bilibili')"])
    assert "the user chose Bilibili" in me.evidence("Like number two on the hot list")

    second = me.decide("Like number two on the hot list", "Bilibili", 0.9)  # the agent follows the choice it has read
    assert not second.ask and second.app == "Bilibili" and second.rule.app == "Bilibili"
    assert [e.app for e in me.memory.episodes] == ["WeChat", "Meituan", "Bilibili"]


def test_a_rule_does_not_silence_a_doubtful_other_choice(me):
    me.memory.confirm("Like the number two on the hot list", "Bilibili")
    turn = me.decide("Like the number two on the hot list", "Weibo", 0.3)
    assert turn.rule and turn.ask


def test_familiar_requests_are_not_asked(me):
    turn = me.decide("Order the usual milk tea", "Meituan", 0.95)
    assert not turn.ask and turn.app == "Meituan" and turn.risk < 0.2
    assert turn.options[0][0] == "Meituan"


@pytest.mark.parametrize(("budget", "ask"), [(0, False), (1, True)])
def test_the_budget_sets_the_limits(budget, ask):
    me = Assistant(budget=budget)
    assert me.decide("Do something new", "Weibo", 0.5).ask is ask


def test_an_agent_without_a_guess(me):
    turn = me.decide("Do something new", None)
    assert turn.ask and turn.app in ("", "WeChat", "Meituan")


def test_the_docstring_example():
    me = Assistant(Memory(), budget=0.3)
    assert me.evidence("call a car") == ""
    turn = me.decide("call a car", "Ride A", 0.55)
    assert turn.ask
    me.answer(turn, "Ride B")
    me.finish(turn, ["open_app('Ride B')", "tap('Home')"])
    assert me.memory.episodes[0].actions == ("open_app('Ride B')", "tap('Home')")
    assert not me.decide("call a car", "Ride B", 0.55).ask
