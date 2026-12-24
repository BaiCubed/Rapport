<div align="center">

<p><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img src="assets/hero-light.svg" width="100%" alt="Rapport: From Stranger to Confidant. A boy and a small robot sit side by side on a pier and look over a lake.">
</picture></p>

<h3>A phone agent that asks when it is unsure, and remembers the answer.</h3>

<p>Code and results of the paper<br><i>From Stranger to Confidant: Self-Evolving Personal GUI Agents that Grow with Their Users</i></p>

<p>
  <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
  <a href="#how-it-works">How it works</a> &nbsp;·&nbsp;
  <a href="#results">Results</a> &nbsp;·&nbsp;
  <a href="docs/your-agent.md">Use it with your agent</a> &nbsp;·&nbsp;
  <a href="docs/reproduce.md">Reproduce the paper</a>
</p>

[![Tests](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-5B4BB7)
![Needs only NumPy](https://img.shields.io/badge/needs-only_NumPy-5B4BB7)
[![License: MIT](https://img.shields.io/badge/license-MIT-5B4BB7)](LICENSE)

</div>

Say *"like the number two on the hot list"* to your phone. One person means Bilibili, another means Weibo. Most agents open their best guess.

https://github.com/user-attachments/assets/f84dd867-c8d9-4be4-a412-8bdd9998858f

<sub>The film shows our first runs. The numbers below are from the [corrected runs](docs/preregistration.md#a-correction).</sub>

**Rapport weighs that guess against what it knows about you.** If the risk of a wrong app is high, it asks which one you mean. Your answer becomes a rule for similar requests.

<p><picture>
  <source media="(max-width: 600px)" srcset="assets/week-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/week-dark.svg">
  <img src="assets/week-light.svg" width="100%" alt="Five requests in one week. On Thursday Rapport asks which app the user means, because the risk is 0.96, and keeps the answer. On Sunday the same wish comes in other words, and it opens the right app without a question.">
</picture></p>

`rapport demo` plays this week in your terminal. The week is made up and the guesses of the phone agent are scripted. The memory, the risk and every decision are computed.

## Quick start

Clone this repository. The method needs only NumPy, no GPU and no download.

```bash
pip install -e .
rapport demo
```

Then put it around your own agent:

```python
from rapport import Assistant, Memory

me = Assistant(Memory(), budget=0.3)            # how often it may ask; 0 = never

evidence = me.evidence(request)                 # 1. show this text to your agent
app, sure = your_agent(request, evidence)       #    it names an app and how sure it is
turn = me.decide(request, app, sure)            # 2. weigh the guess against the memory
if turn.ask:
    me.answer(turn, ask_the_user(turn.options)) # 3. the answer becomes a rule
open_app(turn.app)
me.finish(turn)                                 # 4. the finished task joins the memory

me.memory.save("me.json")                       # plain JSON that you can read and edit
```

[`examples/quickstart.py`](examples/quickstart.py) runs as it is. [`examples/ask_a_vlm.py`](examples/ask_a_vlm.py) talks to a vision-language model on your own server. [Use it with your agent](docs/your-agent.md) explains confidence, budgets and training for another model.

## How it works

<p><picture>
  <source media="(max-width: 600px)" srcset="assets/loop-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/loop-dark.svg">
  <img src="assets/loop-light.svg" width="100%" alt="How Rapport works. 1, guess: the phone agent names an app, and the memory of the user is searched for similar tasks. 2, weigh: a small logistic model turns both into the risk of opening the wrong app, without another model call. 3, open or ask: below the limit it opens the app, above the limit it asks which app the user means. 4, remember: the answer becomes a rule. The agent sees it next time, and the question is skipped if the agent agrees.">
</picture></p>

- **It weighs, it does not ask the LLM again.** A logistic model over 22 signals compares the agent's guess with similar past tasks, app habits, place and time.
- **You set how often it may ask.** The budget moves the limit between opening and asking.
- **An answer does two things.** The agent reads it before the next similar request. If the agent then agrees, the question is skipped.

More in [docs/method.md](docs/method.md).

## Results

Real phone logs of 82 people from [AndroidIntent](https://github.com/JiuTian-VL/PersonalAlign), replayed offline. The people's answers are simulated from the logs. Methods are compared **at the same share of requests asked**. *Success* is the cumulative success rate over all steps (CSR).

### New users

<p><picture>
  <source media="(max-width: 600px)" srcset="assets/start-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/start-dark.svg">
  <img src="assets/start-light.svg" width="100%" alt="New users. The same agent opens the right app for 40 to 48 percent of the requests when it knows three past tasks, and for 67 to 75 percent with the full history. With three past tasks and Rapport, which asks about 27 to 30 percent of the requests, it is 78 to 83 percent.">
</picture></p>

With three past tasks, the agent opens the right app for 40 to 48% of the requests. With the full history it is 67 to 75%. Rapport, with a budget of 40%, asks a new user about 27 to 30% of the requests and gets 78 to 83% right. An answered request counts as right.

### Keeping the answers

<p><picture>
  <source media="(max-width: 600px)" srcset="assets/keep-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/keep-dark.svg">
  <img src="assets/keep-light.svg" width="100%" alt="Left: success is higher with kept answers in 12 of 12 pairs of trigger and model, by 3.11 points on average. Right: an agent that keeps nothing asks again about 56 percent of the similar requests, Rapport about 7 percent.">
</picture></p>

Keeping the answers and the finished tasks helps every trigger we tried, not only ours: +3.11 points of success for new users (95% interval 2.39 to 3.89), with a gain for 70 of 82 people. Most of it comes from the answers: writing only the answered tasks into the memory gives +2.96. The rules add little success on top, but they save the user repeated questions.

### Choosing when to ask

<p><picture>
  <source media="(max-width: 600px)" srcset="assets/ask-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/ask-dark.svg">
  <img src="assets/ask-light.svg" width="100%" alt="Left: success of Rapport rises from 50.3 to 59.5 percent as it may ask more often. At the same ask rate it matches the methods that ask the LLM about itself. Right: 3.4 thousand tokens for the first step with Rapport, 4.7 to 20.4 thousand with the others.">
</picture></p>

With the full history and over three model sizes, Rapport is 1.78 points ahead of self-ask (95% interval 0.69 to 2.87). It matches P(True) and KnowNo, which ask the LLM about its own answer, and saves that extra call.

### A second log

<p><picture>
  <source media="(max-width: 600px)" srcset="assets/istas-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/istas-dark.svg">
  <img src="assets/istas-light.svg" width="100%" alt="On ISTAS, a log of mobile searches, Rapport opens the right app more often than nine other methods at the same ask rate, by 6.4 to 21.5 points.">
</picture></p>

1,658 mobile searches of 76 people from [ISTAS](https://github.com/aliannejadi/istas), in English. Prompts and settings stay the same, only the ranker is fitted again, on other people's searches.

All 34 tables, with intervals and tests: [docs/results.md](docs/results.md).

## Reproduce

```bash
rapport reproduce                 # every table from the recorded outcomes, in seconds
rapport reproduce main evolution  # or only some; --list shows all names
```

`rapport run` repeats the experiments from scratch with a GPU and the public datasets: 17 methods, their variants and both logs. See [docs/reproduce.md](docs/reproduce.md) and [docs/data.md](docs/data.md).

## What is in the repository

- [`src/rapport`](src/rapport): the method, with memory, features, ranker and assistant
- [`src/rapport/bench`](src/rapport/bench): the benchmark, with both datasets, the phone agent and 17 methods
- [`src/rapport/reproduce`](src/rapport/reproduce): the statistics and every table
- [`artifacts`](artifacts): the outcomes of 2,138 recorded runs, as numbers
- [`assets/src`](assets/src): the code that draws the pictures of this page
- [`docs`](docs): [method](docs/method.md) · [your agent](docs/your-agent.md) · [data](docs/data.md) · [reproduce](docs/reproduce.md) · [results](docs/results.md) · [pre-registration](docs/preregistration.md)

## Good to know

- **It is a replay.** The logs are real, the answers are simulated, and nobody used the agent live.
- **Only the first step is personal.** Rapport chooses the app. The steps inside the app are the agent's own.
- **New users are asked more often than the budget says**, unless you load the [thresholds made for them](docs/your-agent.md#how-often-may-it-ask).
- **Three model sizes.** The results on AndroidIntent are for Qwen3-VL 2B, 4B and 8B. An error in the first runs was [corrected](docs/preregistration.md#a-correction) and these three were run again.
- **Your memory stays with you.** It is a file on your machine. The recorded outcomes in this repository are numbers only, without requests, app names, places or dates.

## Citation

```bibtex
@misc{rapport2026,
  title  = {From Stranger to Confidant: Self-Evolving Personal GUI Agents
            that Grow with Their Users},
  author = {Anonymous},
  year   = {2026},
  note   = {Under review}
}
```

## Thanks

The experiments stand on [PersonalAlign](https://github.com/JiuTian-VL/PersonalAlign), [FingerTip-20K](https://arxiv.org/abs/2507.21071), [ISTAS](https://github.com/aliannejadi/istas), Qwen3-VL, InternVL3, Gemma 3 and [vLLM](https://github.com/vllm-project/vllm). The phone agent follows the prompt format of another paper that is still under review; its code is not included.

The code is under the [MIT license](LICENSE). The fonts in `assets/src/fonts` are under the [SIL Open Font License](assets/src/fonts/OFL.txt).
