# Use Rapport with your own agent

Rapport needs two things from your agent: the app it would open and how sure it is. Everything else happens around it.

```python
from rapport import Assistant, Memory, QwenEmbedder, Ranker

me = Assistant(
    Memory(embedder=QwenEmbedder()),                 # search by meaning, as in the paper
    ranker=Ranker.load("qwen3-vl-4b", budgets="cold3"),  # a new user
    budget=0.3,
)
turn = me.decide(request, app, sure, time="2025-04-13 21:30", place="home")
```

`time` and `place` are optional. `turn` holds the app to open, the risk, whether to ask, the matching rule and all options with their probabilities.

## How sure is the agent?

The shipped rankers expect the geometric mean of the token probabilities of the agent's reply, `exp(mean(logprobs))`. [`examples/ask_a_vlm.py`](../examples/ask_a_vlm.py) reads it from an OpenAI-compatible server. Without probabilities, leave the argument out; Rapport then assumes 0.75 and relies more on the memory.

## Which ranker?

| Your agent | Ranker |
| --- | --- |
| Qwen3-VL 2B, 4B, 8B, 32B | `qwen3-vl-2b`, `qwen3-vl-4b`, `qwen3-vl-8b`, `qwen3-vl-32b` |
| InternVL3-8B, Gemma-3-12B | `internvl3-8b`, `gemma-3-12b` |
| another one | start with `qwen3-vl-4b` |

A ranker made for one model works on another: for people it has not seen, it tells right from wrong first apps with an AUROC of 0.76 to 0.79 either way ([table](results.md#a-ranker-trained-on-the-records-of-one-backbone-and-used-on-another)).

To train your own, collect decisions whose right app you know:

```python
from rapport import Example, Ranker, candidates

examples = []
for d in decisions:                      # memory: as it was before the request
    found = candidates(d.memory, d.request, d.app, d.sure, d.time, d.place)
    right = [d.memory.same_app(app, d.wanted) for app in found.apps]
    examples.append(Example(d.user, found, right))
    # for new users, add the same request with d.memory.last(3) and Example(..., last=3)

Ranker.fit(examples).save("mine.json")   # Assistant(..., ranker="mine.json")
```

Few people are enough. Trained on 10% of them, a ranker loses 0.4 to 1.7 points of first-app accuracy when 20% of the requests are asked ([table](results.md#how-many-users-the-ranker-needs-validation-split-tested-on-users-it-has-not-seen)).

## How often may it ask?

`budget` is a share of requests. It is turned into a risk limit with the decisions of other people. What the 4B agent really asked:

| Budget | Long history | 3 past tasks | 3 past tasks, `budgets="cold3"` |
| --- | --- | --- | --- |
| 20% | 8% | 42% | 13% |
| 40% | 25% | 63% | 27% |

So load `budgets="cold3"` for a new user, `"cold10"` after about ten tasks and the default after about forty.

## App names

Two names mean the same app if one contains the other, as in "Bilibili" and "bilibili HD". If your names are common words ("Google", "Google Maps"), ask for equal names:

```python
from rapport import exact_app

# aliases: another name -> the usual one, both in lower case
Memory(same_app=exact_app, aliases={"b站": "bilibili"})
```

## Search by meaning

The default embedder compares characters and needs no download. It finds similar wording, not synonyms. For real use take `QwenEmbedder` (`pip install -e ".[embed]"`), the model of the paper, or any function that maps texts to vectors of length 1. An answer counts for a new request from a cosine of 0.75 on; with another embedder, check this value (`Memory(match=...)`).

## When answers may be wrong

A wrong answer is kept like a right one. In our tests with the 4B agent and 10 to 30% wrong answers, new users still gained about 3 points, because finished tasks join the memory with the app that was really used. A wrong rule stays until it is deleted. Two switches exist, `Memory(newest_wins=True)` and `Memory(min_count=2)`. Neither helped reliably ([table](results.md#wrong-and-missing-answers-averaged-over-three-seeds-qwen3-vl-4b)). It is better to let people see and delete rules.

## The memory file

```python
me.memory.save("me.json")
me = Assistant(Memory.load("me.json", embedder=QwenEmbedder()))

for rule in me.memory.rules:
    print(rule)
    # For a request like 'Navigate to the airport' the user chose Amap (confirmed ...)
me.memory.forget(rule)  # also works for an episode
```

The file holds what a person asked for, when and where. Treat it as private data.
