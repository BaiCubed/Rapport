"""The whole loop: decide, ask when unsure, keep the answer. It needs no model and no download."""

from rapport import Assistant, Episode, Memory

memory = Memory([
    Episode("WeChat", "Send Mom a photo of the lake", time="2025-04-07 19:05", place="home"),
    Episode("Meituan", "Order the usual milk tea", time="2025-04-08 15:20", place="office"),
    Episode("Bilibili", "Watch the new episode of the cooking show", time="2025-04-09 20:41", place="home"),
])  # fmt: skip
me = Assistant(memory, budget=0.3)  # the user accepts a question for about 30% of the requests


def your_agent(request: str, evidence: str) -> tuple[str, float]:
    """Put your agent here. It reads the evidence and returns an app and how sure it is."""
    return ("Bilibili", 0.91) if "the user chose Bilibili" in evidence else ("Weibo", 0.58)


for request in ("Like the number two on the hot list", "Like number two on the hot list"):
    app, confidence = your_agent(request, me.evidence(request))
    turn = me.decide(request, app, confidence)
    if turn.ask:
        print(f"{request!r}: the agent says {app}, risk {turn.risk:.2f} -> ask the user")
        me.answer(turn, "Bilibili")  # what the user said; it is kept as a rule
    else:
        print(f"{request!r}: open {turn.app}, risk {turn.risk:.2f}, because of: {turn.rule}")
    me.finish(turn, [f"open_app({turn.app!r})"])  # the finished task joins the memory

memory.save("memory.json")  # plain JSON: the user can read it and delete entries
