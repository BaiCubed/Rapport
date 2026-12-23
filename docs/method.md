# The method

For every request, the phone agent names an app. Rapport finds out how risky that guess is, opens or asks, and keeps the answer. It changes only the first step of a task, the choice of the app.

## 1. Memory

Each person has a memory of their own ([`memory.py`](../src/rapport/memory.py)):

| | Holds | Search |
| --- | --- | --- |
| **Episodes** | finished tasks: request, app, actions, time, place | words (BM25) and meaning (embeddings) |
| **Skill cards** | one per app: how often, when and where it is used, some requests | words |
| **Rules** | answers: "for a request like this one, use this app" | meaning, cosine ≥ 0.75 |

Before the agent chooses, it reads the five best episodes, up to three skill cards and up to two rules. The two episode lists are merged by reciprocal rank:

```math
\frac{1}{10 + \mathrm{rank}_\text{words}} + \frac{1}{10 + \mathrm{rank}_\text{meaning}}
```

## 2. Candidates

The agent proposes one app. The memory adds the apps of the ten most similar episodes by words, of the ten most similar by meaning, and of the three best skill cards. Each candidate is described by 22 numbers ([`features.py`](../src/rapport/features.py)):

| Group | Features |
| --- | --- |
| Agent (4) | it chose this app; the same times its confidence; the same times its doubt; it chose an app this person never used |
| Memory (14) | share of similar episodes in this app: by words, by meaning, both; best match by words, by meaning; highest BM25 score, highest cosine; best skill card, among the best three; share of all episodes; never used; how long ago; number of candidates; size of the memory |
| Context (4) | share at the same place; at the same time of day; among the last 30 episodes; among similar episodes at the same place |

## 3. Risk

A logistic model gives every candidate $a$ the probability to be the right app ([`ranker.py`](../src/rapport/ranker.py)). There are two of them. One is for memories of 40 episodes and more. The other also saw histories cut to the last 3 and 10 episodes and is used for shorter memories. Both were trained on decisions of other people. In our tests a person is always scored by a model that never saw this person.

The best candidate is the choice, and its risk is the chance of being wrong:

```math
p(a) = \sigma(w^\top x_a + b), \qquad \hat a = \arg\max_a p(a), \qquad r = 1 - p(\hat a)
```

## 4. Open or ask

Rapport asks if $r > \tau_b$. The limit $\tau_b$ belongs to the budget $b$: with it, $b$ percent of the requests in the validation split would have been asked. Below the limit it opens $\hat a$, which may differ from the agent's guess.

## 5. Remember

An answer becomes a rule and works in two ways at the next request that means the same:

- the agent reads "For a request like '…' the user chose Bilibili (confirmed …)";
- if the agent then chooses that app, it is opened without a question.

If the agent does not follow the rule, the risk decides as usual, so a question can still come up a second time.

## Settings

All of them were fixed before the test data was used. Changed [one at a time](results.md#one-setting-at-a-time-qwen3-vl-4b-csr-and-in-brackets-the-share-asked), they matter little. The exception is the second model: new users do worse without it.

| Setting | Value | Where |
| --- | --- | --- |
| Episodes the agent reads | 5 | `Memory(recall=5)` |
| A request repeats a rule from | cosine 0.75 | `Memory(match=0.75)` |
| Model for short memories below | 40 episodes | `ranker.GATE` |
| Embeddings | Qwen3-Embedding-0.6B | `QwenEmbedder` |
| Regularisation of the ranker | C = 0.5 | `Logistic.fit` |
