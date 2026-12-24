# Results

Written by `rapport reproduce --markdown` from the records in [`artifacts/`](../artifacts).

- **CSR**: cumulative success rate in percent. Every step counts, early steps most.
- **First app right**: share of requests whose first app is the one the user wanted, by answer or by the method's own choice.
- **Gain**: Rapport minus the other method, or as stated, paired over users **at the same share of requests asked**.
- **\***: p < 0.05 in a two-sided sign-flip test over users, adjusted with Holm's method where the paper adjusts it.
- **@30**: a budget of 30%. **3 episodes**: the memory starts with the user's last three episodes, a new user.

## New users

### The cold-start gap, and what questions give back

| Backbone | History | Asks | Asked % | First app right % | CSR |
| --- | --- | --- | ---: | ---: | ---: |
| Qwen3-VL-2B | full | never | 0.00 | 67.14 | 44.34 |
| Qwen3-VL-2B | 3 episodes | never | 0.00 | 39.58 | 31.55 |
| Qwen3-VL-2B | 3 episodes | Rapport, budget 40% | 29.55 | 78.22 | 50.08 |
| Qwen3-VL-4B | full | never | 0.00 | 75.17 | 48.94 |
| Qwen3-VL-4B | 3 episodes | never | 0.00 | 47.67 | 35.63 |
| Qwen3-VL-4B | 3 episodes | Rapport, budget 40% | 27.35 | 82.72 | 52.65 |
| Qwen3-VL-8B | full | never | 0.00 | 75.05 | 48.96 |
| Qwen3-VL-8B | 3 episodes | never | 0.00 | 44.50 | 34.42 |
| Qwen3-VL-8B | 3 episodes | Rapport, budget 40% | 28.26 | 81.59 | 52.04 |

The budget is calibrated on histories of three episodes. An answered request counts as right.

### Keeping the answers: evolving minus frozen, new users with three past episodes

| Trigger | Backbone | CSR gain | 95% interval | p | Users better | Users worse |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| Rapport | Qwen3-VL-2B | +4.36* | [2.68, 6.28] | <0.001 | 35 | 10 |
| Rapport | Qwen3-VL-4B | +3.25* | [2.04, 4.63] | <0.001 | 39 | 8 |
| Rapport | Qwen3-VL-8B | +2.70* | [1.41, 4.28] | <0.001 | 31 | 14 |
| Confidence | Qwen3-VL-2B | +2.99* | [1.59, 4.53] | <0.001 | 41 | 16 |
| Confidence | Qwen3-VL-4B | +1.80* | [0.63, 3.07] | 0.003 | 37 | 16 |
| Confidence | Qwen3-VL-8B | +2.67* | [1.46, 3.95] | <0.001 | 39 | 12 |
| P(True) | Qwen3-VL-2B | +3.80* | [2.24, 5.56] | <0.001 | 50 | 9 |
| P(True) | Qwen3-VL-4B | +1.56* | [0.72, 2.49] | <0.001 | 33 | 12 |
| P(True) | Qwen3-VL-8B | +2.20* | [1.14, 3.43] | <0.001 | 34 | 8 |
| KnowNo | Qwen3-VL-2B | +4.00* | [2.52, 5.75] | <0.001 | 43 | 10 |
| KnowNo | Qwen3-VL-4B | +4.08* | [2.64, 5.72] | <0.001 | 43 | 6 |
| KnowNo | Qwen3-VL-8B | +3.96* | [2.38, 5.81] | <0.001 | 40 | 5 |
| Rapport, pooled | all | +3.44* | [2.22, 4.87] | <0.001 | 49 | 9 |
| Confidence, pooled | all | +2.49* | [1.64, 3.37] | <0.001 | 55 | 16 |
| P(True), pooled | all | +2.52* | [1.54, 3.65] | <0.001 | 52 | 12 |
| KnowNo, pooled | all | +4.01* | [2.97, 5.14] | <0.001 | 64 | 5 |
| LLM triggers, pooled | all | +3.01* | [2.27, 3.79] | <0.001 | 69 | 8 |
| All, pooled | all | +3.11* | [2.39, 3.89] | <0.001 | 70 | 8 |

Pooled rows average the pairs within each user first, then test over the 82 users.

### Keeping the answers under self-ask: fewer questions at about the same success

| Backbone | Asked %, evolving | Asked %, frozen | Points | CSR change |
| --- | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B | 62.19 | 79.61 | -17.42 | -0.24 |
| Qwen3-VL-4B | 55.48 | 72.00 | -16.52 | 0.29 |
| Qwen3-VL-8B | 61.03 | 76.00 | -14.97 | -0.60 |

### What is kept from the days before: gain over keeping nothing, new users with three past episodes

| Kept | Qwen3-VL-2B | Qwen3-VL-4B | Qwen3-VL-8B | Pooled | 95% interval |
| --- | ---: | ---: | ---: | ---: | --- |
| Answers, as rules | +1.75* | +1.43* | +1.24* | +1.47* | [0.98, 2.01] |
| Answers, as episodes in the memory | +3.86* | +2.81* | +2.21* | +2.96* | [1.91, 4.14] |
| All finished episodes, no rules | +4.28* | +3.13* | +2.59* | +3.34* | [2.16, 4.68] |
| Episodes and rules (Rapport) | +4.36* | +3.25* | +2.70* | +3.44* | [2.22, 4.87] |

At the ask rate of evolving self-ask. Pooled: averaged within each user over the three sizes, then tested over users. Unadjusted.

### Asked again: requests that repeat one of an earlier quarter, at the same overall ask rate (three past episodes)

| Kept | Asked again %, 2B | Asked again %, 4B | Asked again %, 8B | Mean |
| --- | ---: | ---: | ---: | ---: |
| Nothing (frozen) | 62.70 | 48.20 | 57.05 | 55.98 |
| Answers, as rules | 22.41 | 16.78 | 10.24 | 16.47 |
| Answers, as episodes in the memory | 18.52 | 14.21 | 15.55 | 16.09 |
| All finished episodes, no rules | 18.44 | 9.94 | 15.82 | 14.73 |
| Episodes and rules (Rapport) | 13.12 | 1.64 | 6.05 | 6.93 |

Percent of the 132 repeated requests, averaged over the 43 users who have some.

### How a rule helps: gain over the frozen agent (Qwen3-VL-4B, three past episodes)

| A rule ... | CSR gain |
| --- | ---: |
| Only stops the repeated question | +3.13* |
| Only shown to the agent | +3.20* |
| Both | +3.25* |

### The gain from keeping the answers by the number of past episodes

| Past episodes | Qwen3-VL-2B | 95% interval | Qwen3-VL-4B | 95% interval | Qwen3-VL-8B | 95% interval |
| --- | ---: | --- | ---: | --- | ---: | --- |
| 3 | +4.36* | [2.62, 6.45] | +3.25* | [2.04, 4.56] | +2.70* | [1.36, 4.29] |
| 5 | +2.84* | [1.50, 4.34] | +2.50* | [1.23, 3.93] | +1.99* | [0.88, 3.28] |
| 10 | +1.53* | [0.69, 2.53] | +1.32* | [0.43, 2.40] | +1.41* | [0.67, 2.30] |
| 20 | +0.72* | [0.04, 1.37] | +1.23* | [0.40, 2.13] | +0.54* | [-0.02, 1.01] |
| 40 | +0.53 | [-0.18, 1.32] | +0.70 | [-0.19, 1.67] | +0.37 | [-0.26, 0.93] |
| full | +0.26 | [-0.43, 0.90] | +0.31 | [-0.09, 0.72] | +0.33 | [-0.32, 0.95] |

### The gain from keeping the answers at every ask rate, new users with three past episodes

| Ask rate | Qwen3-VL-2B | Qwen3-VL-4B | Qwen3-VL-8B |
| --- | ---: | ---: | ---: |
| 10% | +4.65* | +4.98* | +5.75* |
| 20% | +5.61* | +5.04* | +6.17* |
| 30% | +6.32* | +5.37* | +5.27* |
| 40% | +5.59* | +4.75* | +5.01* |
| 50% | +4.49* | +3.41* | +4.28* |
| 60% | +4.56* | +3.12* | +2.83* |

### Questions per user until the first app is right as often as with a full history (three past episodes)

| Method | Qwen3-VL-2B | Qwen3-VL-4B | Qwen3-VL-8B |
| --- | ---: | ---: | ---: |
| Rapport, budget 30% | 0.91 | 0.90 | 1.26 |
| Rapport, budget 40% | 1.16 | 1.15 | 1.09 |
| Rapport, budget 50% | 1.34 | 1.45 | 1.38 |
| Self-ask | 2.06 | 1.90 | 2.02 |

Target: personal RAG with the full history, which never asks. It is checked after each quarter of the test period. An answered request counts as right. Most methods are above the target in the first quarter already, self-ask far above it. So a smaller number means fewer questions in that quarter, not faster learning.

### Share of requests that become questions, chunk by chunk (Qwen3-VL-4B, three past episodes, budget 40%)

| Rapport | Chunk 1 | Chunk 2 | Chunk 3 | Chunk 4 |
| --- | ---: | ---: | ---: | ---: |
| Answers kept | 82.35 | 66.12 | 52.45 | 44.91 |
| Frozen | 82.35 | 85.25 | 86.76 | 83.83 |

## Users with a long history

### All methods with the full history on the three Qwen3-VL sizes

| Method | Asked %, 2B | CSR | Gain | Asked %, 4B | CSR | Gain | Asked %, 8B | CSR | Gain |
| --- | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- |
| Generative Agents | 0.00 | 41.41 | +6.82* | 0.00 | 41.80 | +8.50* | 0.00 | 42.94 | +6.84* |
| MemoryBank | 0.00 | 41.00 | +7.23* | 0.00 | 46.18 | +4.12* | 0.00 | 45.62 | +4.16* |
| LLM user profile | 0.00 | 35.34 | +12.89* | 0.00 | 38.50 | +11.81* | 0.00 | 40.68 | +9.10* |
| HIM-Agent | 0.00 | 37.56 | +10.67* | 0.00 | 43.82 | +6.48* | 0.00 | 43.60 | +6.18* |
| Mobile-Agent-E | 0.00 | 43.75 | +4.49* | 0.00 | 46.67 | +3.63* | 0.00 | 46.80 | +2.98 |
| AWM | 0.00 | 29.75 | +18.48* | 0.00 | 34.70 | +15.61* | 0.00 | 33.26 | +16.52* |
| Personal RAG | 0.00 | 42.97 | +5.26* | 0.00 | 46.49 | +3.81* | 0.00 | 47.55 | +2.23 |
| Same memory, no ranker | 0.00 | 46.41 | +1.82 | 0.00 | 50.46 | -0.16 | 0.00 | 49.68 | +0.10 |
| LLM arbiter | 0.00 | 44.35 | +3.89* | 0.00 | 48.68 | +1.63 | 0.00 | 47.20 | +2.57 |
| Verbalized confidence | 26.84 | 53.51 | +2.13 | 27.48 | 57.44 | +0.07 | 30.45 | 55.67 | +2.25* |
| P(True) | 26.84 | 54.47 | +1.16 | 27.48 | 57.03 | +0.48 | 30.45 | 56.61 | +1.31 |
| Semantic entropy | 26.84 | 53.35 | +2.28 | 27.48 | 56.42 | +1.09 | 30.45 | 55.52 | +2.40* |
| KnowNo | 26.84 | 54.85 | +0.78 | 27.48 | 56.96 | +0.55 | 30.45 | 57.27 | +0.65 |
| Memory support only | n/a | n/a | n/a | 27.48 | 57.50 | +0.01 | n/a | n/a | n/a |
| Self-ask | 26.84 | 53.01 | +2.63* | 27.48 | 56.17 | +1.34 | 30.45 | 56.54 | +1.38* |
| Self-ask, shared memory | 31.74 | 53.95 | +2.09 | 29.03 | 56.19 | +1.49 | 32.39 | 56.81 | +1.40* |
| Confidence | 20.13 | 51.96 | +2.49 | 21.94 | 55.75 | +1.05 | 22.71 | 54.74 | +1.89 |
| Random asking | 24.65 | 49.91 | +5.42* | 24.39 | 53.26 | +3.90* | 24.77 | 52.52 | +4.44* |
| Two-path disagreement | 22.84 | 52.96 | +2.02 | 12.00 | 53.50 | +1.13 | 10.84 | 53.40 | +0.53 |
| InquireMobile | 0.00 | 44.68 | +3.55* | 0.00 | 49.48 | +0.83 | 9.81 | 51.11 | +2.37* |
| VeriOS | 38.58 | 53.21 | +3.90* | 2.19 | 50.63 | +0.48 | 4.13 | 49.62 | +1.62 |
| CLAM | 65.68 | 56.37 | n/a | 2.06 | 50.96 | +0.10 | 36.90 | 56.19 | +2.25* |
| ProCoT | 2.06 | 47.25 | +1.71 | 11.61 | 52.26 | +2.23 | 13.81 | 51.55 | +3.71* |
| Self-ask trigger, our ranker | 31.74 | 54.66 | +1.37 | 29.03 | 54.97 | +2.71* | 32.39 | 56.15 | +2.06* |
| Rapport, budget 0% | 0.00 | 48.23 |  | 0.00 | 50.31 |  | 0.00 | 49.78 |  |
| Rapport, budget 20% | 10.84 | 52.05 |  | 7.87 | 53.19 |  | 7.23 | 52.32 |  |
| Rapport, budget 30% | 15.74 | 53.60 |  | 15.48 | 55.84 |  | 14.32 | 55.49 |  |
| Rapport, budget 40% | 25.68 | 55.54 |  | 24.77 | 57.22 |  | 22.97 | 56.66 |  |
| Rapport, budget 50% | 34.58 | 56.27 |  | 33.03 | 58.11 |  | 32.13 | 58.20 |  |
| Rapport, budget 60% | 41.42 | 57.71 |  | 46.06 | 59.14 |  | 42.97 | 58.76 |  |
| Rapport, budget 70% | 56.77 | 58.57 |  | 58.32 | 59.46 |  | 56.77 | 59.06 |  |

### Rapport minus every other method, pooled over the three model sizes, full history, same ask rate

| Method | Kind | CSR gain | 95% interval | p |
| --- | --- | ---: | --- | ---: |
| KnowNo | asks | +0.66 | [-0.30, 1.78] | 0.227 |
| P(True) | asks | +0.98 | [0.11, 1.91] | 0.131 |
| CLAM | asks | +1.18 | [-0.03, 2.36] | 0.173 |
| Two-path disagreement | asks | +1.23 | [0.00, 2.44] | 0.173 |
| Verbalized confidence | asks | +1.48 | [0.41, 2.65] | 0.052 |
| Self-ask, shared memory | asks | +1.66* | [0.76, 2.60] | 0.010 |
| Self-ask | asks | +1.78* | [0.69, 2.87] | 0.015 |
| Confidence | asks | +1.81 | [0.37, 3.15] | 0.059 |
| Semantic entropy | asks | +1.93* | [0.66, 3.33] | 0.033 |
| VeriOS | asks | +2.00* | [0.60, 3.30] | 0.038 |
| InquireMobile | asks | +2.25* | [0.57, 3.75] | 0.038 |
| ProCoT | asks | +2.55* | [1.02, 4.13] | 0.015 |
| Random asking | asks | +4.59* | [2.45, 6.72] | <0.001 |
| Mobile-Agent-E | never asks | +3.70* | [1.10, 6.24] | 0.004 |
| Personal RAG | never asks | +3.77* | [1.71, 5.60] | <0.001 |
| MemoryBank | never asks | +5.17* | [2.73, 7.68] | <0.001 |
| Generative Agents | never asks | +7.39* | [5.13, 9.45] | <0.001 |
| HIM-Agent | never asks | +7.78* | [5.21, 10.22] | <0.001 |
| LLM user profile | never asks | +11.27* | [8.81, 13.70] | <0.001 |
| AWM | never asks | +16.87* | [13.78, 19.79] | <0.001 |

CLAM on 2B asks more often than any budget of Rapport and is left out there. Holm's method within each kind.

### Rapport by ask budget, full history

| Backbone | Budget | Asked % | CSR | First app right % | CSR per point | Tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B | 0% | 0.00 | 48.23 | 75.68 | n/a | 3,408 |
| Qwen3-VL-2B | 20% | 10.84 | 52.05 | 83.22 | 0.35 | 3,410 |
| Qwen3-VL-2B | 30% | 15.74 | 53.60 | 86.24 | 0.32 | 3,411 |
| Qwen3-VL-2B | 40% | 25.68 | 55.54 | 90.43 | 0.20 | 3,412 |
| Qwen3-VL-2B | 50% | 34.58 | 56.27 | 91.96 | 0.08 | 3,414 |
| Qwen3-VL-2B | 60% | 41.42 | 57.71 | 95.16 | 0.21 | 3,414 |
| Qwen3-VL-2B | 70% | 56.77 | 58.57 | 97.19 | 0.06 | 3,417 |
| Qwen3-VL-4B | 0% | 0.00 | 50.31 | 77.74 | n/a | 3,397 |
| Qwen3-VL-4B | 20% | 7.87 | 53.19 | 83.42 | 0.37 | 3,398 |
| Qwen3-VL-4B | 30% | 15.48 | 55.84 | 89.03 | 0.35 | 3,399 |
| Qwen3-VL-4B | 40% | 24.77 | 57.22 | 91.83 | 0.15 | 3,401 |
| Qwen3-VL-4B | 50% | 33.03 | 58.11 | 94.00 | 0.11 | 3,403 |
| Qwen3-VL-4B | 60% | 46.06 | 59.14 | 96.32 | 0.08 | 3,405 |
| Qwen3-VL-4B | 70% | 58.32 | 59.46 | 97.03 | 0.03 | 3,407 |
| Qwen3-VL-8B | 0% | 0.00 | 49.78 | 76.95 | n/a | 3,404 |
| Qwen3-VL-8B | 20% | 7.23 | 52.32 | 82.04 | 0.35 | 3,405 |
| Qwen3-VL-8B | 30% | 14.32 | 55.49 | 88.56 | 0.45 | 3,406 |
| Qwen3-VL-8B | 40% | 22.97 | 56.66 | 91.32 | 0.13 | 3,408 |
| Qwen3-VL-8B | 50% | 32.13 | 58.20 | 94.44 | 0.17 | 3,410 |
| Qwen3-VL-8B | 60% | 42.97 | 58.76 | 95.89 | 0.05 | 3,411 |
| Qwen3-VL-8B | 70% | 56.77 | 59.06 | 96.35 | 0.02 | 3,413 |

The last but one column: CSR gained per percentage point of requests asked, from one budget to the next.

### Rapport minus self-ask at the same ask rate, full history, three model sizes

| Backbone | CSR gain | 95% interval | p |
| --- | ---: | --- | ---: |
| Qwen3-VL-2B | +2.63* | [1.14, 4.15] | 0.002 |
| Qwen3-VL-4B | +1.34 | [-0.35, 2.81] | 0.096 |
| Qwen3-VL-8B | +1.38* | [0.36, 2.50] | 0.007 |
| All, pooled over users | +1.78* | [0.69, 2.87] | 0.001 |

Unadjusted p-values.

### Cost of the first step at the same ask rate (Qwen3-VL-4B)

| Trigger | Extra LLM calls | CSR, 3 episodes | Tokens, 3 episodes | CSR, full | Tokens, full |
| --- | ---: | ---: | ---: | ---: | ---: |
| Self-ask | 0 | 56.98 | 3,958 | 56.17 | 4,732 |
| P(True) | 1 | 57.92 | 3,945 | 57.03 | 4,724 |
| KnowNo | 1 | 57.47 | 3,961 | 56.96 | 4,739 |
| Verbalized confidence | 1 | n/a | n/a | 57.44 | 4,741 |
| Semantic entropy | 5 | n/a | n/a | 56.42 | 20,420 |
| Rapport | 0 | 58.20 | 3,016 | 57.51 | 3,401 |

## What matters

### What each part of Rapport adds

| Gain of Rapport over | Qwen3-VL-2B | Qwen3-VL-4B | Qwen3-VL-8B |
| --- | ---: | ---: | ---: |
| No evolution (frozen) | +4.36* | +3.25* | +2.70* |
| No rules | +0.07 | +0.12 | +0.11 |
| No memory growth | +2.61* | +1.82* | +1.46* |
| No agent features, never ask | +0.67 | +1.60* | +1.14 |
| No memory features, never ask | +0.78 | +0.37 | +0.79 |
| No context features, never ask | +0.14 | +0.23 | +0.03 |
| No agent features, asking | +0.87 | +1.63* | +1.39 |
| No memory features, asking | +0.91 | +0.46 | +0.71 |
| No context features, asking | +0.09 | -0.19 | +0.30 |

The first three rows: new users with three past episodes.

### Predicting the first app without asking (Qwen3-VL-4B)

| Predictor | First app right %, full | CSR, full | First app right %, 3 episodes | CSR, 3 episodes |
| --- | ---: | ---: | ---: | ---: |
| Most used app | 22.52 | 24.75 | 17.60 | 22.50 |
| Last used app | 18.07 | 23.13 | 18.07 | 23.13 |
| Nearest past episode | 63.10 | 43.78 | 30.57 | 28.93 |
| Ranker without the agent | 74.21 | 48.71 | n/a | n/a |
| Agent, plain retrieval | 69.31 | 46.49 | n/a | n/a |
| Agent, our memory, fixed | 75.17 | 48.94 | 47.67 | 35.63 |
| Agent, our memory, growing | 78.24 | 50.46 | 56.69 | 40.07 |
| Rapport, never asks | 77.74 | 50.31 | 56.19 | 39.93 |

### How much of a perfect trigger's gain is reached at the ask rate of self-ask

| Backbone | History | Ask rate % | CSR, oracle | Rapport reaches % | Self-ask reaches % |
| --- | --- | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B | full | 26.84 | 60.00 | 62.92 | 40.59 |
| Qwen3-VL-2B | 3 episodes | 62.19 | 60.00 | 89.29 | 77.67 |
| Qwen3-VL-4B | full | 27.48 | 60.92 | 67.93 | 55.30 |
| Qwen3-VL-4B | 3 episodes | 55.48 | 60.92 | 87.05 | 81.24 |
| Qwen3-VL-8B | full | 30.45 | 60.86 | 73.43 | 60.98 |
| Qwen3-VL-8B | 3 episodes | 61.03 | 60.86 | 89.57 | 83.06 |

### Every pre-registered comparison (Holm-adjusted p)

| Rapport minus | Gain, 2B | p | Users +/- | Gain, 4B | p | Users +/- | Gain, 8B | p | Users +/- |
| --- | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- |
| H1: self-ask | +2.63* | 0.004 | 37/16 | +1.34 | 0.100 | 28/9 | +1.38* | 0.019 | 23/14 |
| H2: 3 episodes, frozen | +4.80* | <0.001 | 67/10 | +4.41* | <0.001 | 68/8 | +2.70* | <0.001 | 31/14 |
| Self-ask (first app right) | +5.06* | 0.015 | 36/14 | +1.99 | 1.000 | 26/9 | +2.74 | 0.070 | 23/13 |
| Self-ask, shared memory | +2.09 | 0.082 | 30/16 | +1.49 | 0.121 | 24/13 | n/a | n/a | n/a |
| Confidence | +2.49 | 0.082 | 38/20 | +1.05 | 1.000 | 29/16 | +1.89 | 0.260 | 34/14 |
| Random asking | +5.42* | 0.003 | 49/15 | +3.90* | 0.005 | 40/10 | +4.44* | 0.001 | 47/8 |
| Two-path disagreement | +2.02 | 0.405 | 32/18 | +1.13 | 1.000 | 27/20 | +0.53 | 1.000 | 28/22 |
| VeriOS | n/a | n/a | n/a | +0.48 | 1.000 | 34/18 | +1.62 | 0.511 | 35/17 |
| InquireMobile | +3.55* | 0.029 | 44/15 | +0.83 | 1.000 | 29/16 | +2.37* | 0.044 | 34/18 |
| Memory support only | n/a | n/a | n/a | +0.01 | 1.000 | 22/12 | n/a | n/a | n/a |
| Frozen | +0.26 | 0.665 | 29/8 | +0.31 | 1.000 | 12/8 | +0.33 | 1.000 | 20/7 |
| No rules | -0.25 | 0.665 | 13/5 | n/a | n/a | n/a | n/a | n/a | n/a |
| Self-ask trigger, our ranker | +1.37 | 0.403 | 22/18 | +2.71* | 0.003 | 29/11 | n/a | n/a | n/a |
| Never ask: same memory, no ranker | +1.82 | 0.405 | 30/15 | -0.16 | 1.000 | 17/17 | +0.10 | 1.000 | 17/12 |
| Never ask: personal RAG | +5.26* | 0.001 | 50/12 | +3.81* | 0.022 | 44/14 | +2.23 | 0.511 | 41/15 |
| Never ask: LLM arbiter | +3.89* | <0.001 | 41/13 | +1.63 | 1.000 | 35/14 | +2.57 | 0.094 | 38/13 |
| 3 episodes: self-ask | +2.66* | 0.007 | 28/17 | +1.22 | 0.461 | 22/17 | +1.34 | 0.511 | 17/26 |
| 10 episodes: frozen | +1.53* | 0.003 | 28/9 | +1.40* | 0.010 | 26/10 | +1.41* | <0.001 | 31/8 |
| 10 episodes: self-ask | +2.05 | 0.063 | 26/9 | +0.87 | 1.000 | 18/21 | +0.61 | 1.000 | 14/12 |
| 3 episodes, never ask: growing memory | +2.21* | 0.008 | 24/8 | -0.14 | 1.000 | 11/6 | +0.76 | 1.000 | 17/3 |
| 3 episodes, never ask: growing minus fixed memory | +3.36* | <0.001 | 41/9 | +4.44* | <0.001 | 41/4 | +5.08* | <0.001 | 47/7 |

n/a: the ask rates cannot be matched within the registered budgets.

### Comparisons and ablations added after the pre-registered run (Holm-adjusted p)

| Rapport minus | Gain, 2B | p | Gain, 4B | p | Gain, 8B | p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Self-ask | +2.63* | 0.020 | +1.34 | 1.000 | +1.38 | 0.052 |
| Self-ask, shared memory | +2.09 | 0.114 | +1.49 | 0.118 | +1.40* | 0.037 |
| Confidence | +2.49 | 0.111 | +1.05 | 1.000 | +1.89 | 0.110 |
| Random asking | +5.42* | 0.005 | +3.90* | 0.004 | +4.44* | 0.001 |
| Two-path disagreement | +2.02 | 0.419 | +1.13 | 1.000 | +0.53 | 0.502 |
| InquireMobile | +3.55* | 0.031 | +0.83 | 1.000 | +2.37* | 0.031 |
| VeriOS | +3.90* | 0.003 | +0.48 | 1.000 | +1.62 | 0.200 |
| CLAM | n/a | n/a | +0.10 | 1.000 | +2.25* | 0.004 |
| ProCoT | +1.71 | 0.419 | +2.23 | 0.084 | +3.71* | 0.001 |
| Self-ask trigger, our ranker | +1.37 | 0.419 | +2.71* | 0.003 | +2.06* | 0.004 |
| Verbalized confidence | +2.13 | 0.193 | +0.07 | 1.000 | +2.25* | 0.037 |
| P(True) | +1.16 | 0.419 | +0.48 | 1.000 | +1.31 | 0.052 |
| Semantic entropy | +2.28 | 0.193 | +1.09 | 1.000 | +2.40* | 0.004 |
| KnowNo | +0.78 | 0.419 | +0.55 | 1.000 | +0.65 | 0.328 |
| Memory support only | n/a | n/a | +0.01 | 1.000 | n/a | n/a |
| Generative Agents (never asks) | +6.82* | <0.001 | +8.50* | <0.001 | +6.84* | <0.001 |
| MemoryBank (never asks) | +7.23* | <0.001 | +4.12* | 0.021 | +4.16* | 0.045 |
| LLM user profile (never asks) | +12.89* | <0.001 | +11.81* | <0.001 | +9.10* | <0.001 |
| HIM-Agent (never asks) | +10.67* | <0.001 | +6.48* | <0.001 | +6.18* | <0.001 |
| Mobile-Agent-E (never asks) | +4.49* | 0.005 | +3.63* | 0.031 | +2.98 | 0.085 |
| AWM (never asks) | +18.48* | <0.001 | +15.61* | <0.001 | +16.52* | <0.001 |
| Personal RAG (never asks) | +5.26* | <0.001 | +3.81* | 0.008 | +2.23 | 0.129 |
| Same memory, no ranker (never asks) | +1.82 | 0.118 | -0.16 | 0.885 | +0.10 | 0.913 |
| LLM arbiter (never asks) | +3.89* | <0.001 | +1.63 | 0.258 | +2.57* | 0.045 |
| Rapport, frozen | +0.26 | 1.000 | +0.31 | 0.874 | +0.33 | 1.000 |
| Rapport, without rules | -0.25 | 1.000 | n/a | n/a | n/a | n/a |
| Rapport, without growth | +0.26 | 1.000 | +0.30 | 0.231 | +0.27 | 0.083 |
| Rapport, rules only stop the question | -0.22 | 1.000 | -0.06 | 1.000 | +0.09 | 1.000 |
| Rapport, rules only shown to the agent | -0.19 | 1.000 | -0.02 | 1.000 | +0.01 | 1.000 |
| Rapport, without agent features | +0.87 | 1.000 | +1.63* | 0.015 | +1.39 | 0.051 |
| Rapport, without context features | +0.09 | 1.000 | -0.19 | 1.000 | +0.30 | 1.000 |
| Rapport, without memory features | +0.91 | 0.939 | +0.46 | 0.874 | +0.71 | 0.498 |
| Rapport, without agent features, never ask | +0.67 | 0.539 | +1.60* | 0.005 | +1.14 | 0.299 |
| Rapport, without context features, never ask | +0.14 | 1.000 | +0.23 | 0.523 | +0.03 | 1.000 |
| Rapport, without memory features, never ask | +0.78 | 1.000 | +0.37 | 1.000 | +0.79 | 0.881 |
| 3 episodes: Rapport, frozen | +4.36* | 0.001 | +3.25* | 0.001 | +2.70* | 0.001 |
| 3 episodes: Rapport, without rules | +0.07 | 1.000 | +0.12 | 0.874 | +0.11 | 1.000 |
| 3 episodes: Rapport, without growth | +2.61* | 0.004 | +1.82* | 0.005 | +1.46* | 0.004 |

### Evolving Rapport minus other evolving triggers for new users

| History | Backbone | Self-ask | Confidence | P(True) | KnowNo |
| --- | --- | ---: | ---: | ---: | ---: |
| 3 episodes | Qwen3-VL-2B | +2.66* | +1.54 | +0.83 | -0.69 |
| 3 episodes | Qwen3-VL-4B | +1.22 | +1.42 | +0.28 | +0.73 |
| 3 episodes | Qwen3-VL-8B | +1.34 | +1.12 | -0.32 | -1.10* |
| 10 episodes | Qwen3-VL-2B | +2.05 | +1.15 | +1.52 | -0.74 |
| 10 episodes | Qwen3-VL-4B | +0.86 | +2.28* | -0.38 | -0.09 |
| 10 episodes | Qwen3-VL-8B | +0.61 | +0.59 | -0.04 | -1.36* |

## Robustness

### Other time splits, wrong answers and missing answers

| Condition | vs self-ask, 2B | vs self-ask, 4B | vs self-ask, 8B | vs frozen, 2B | vs frozen, 4B | vs frozen, 8B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Clean | +2.63* | +1.34 | +1.38* | +4.36* | +3.25* | +2.70* |
| 2 time chunks | +3.17* | +1.61 | +1.73* | +3.32* | +2.50* | +2.24* |
| 8 time chunks | +2.67* | +1.09 | +1.41* | +4.70* | +3.89* | +3.30* |
| 10% wrong answers | +3.62* | +2.73* | +2.74* | +3.60* | +4.03* | +2.67* |
| 20% wrong answers | +4.04* | +2.17* | +2.83* | +3.65* | +3.04* | +2.63 |
| 30% wrong answers | +4.13* | +2.63* | +1.95 | +3.87* | +2.33* | +2.73 |
| 20% unanswered | +2.97* | +3.03* | +0.51 | +3.84* | +3.76* | +3.68* |

First three columns: Rapport minus self-ask, full history. Last three: evolving minus frozen, three past episodes. Unadjusted.

### Wrong and missing answers, averaged over three seeds (Qwen3-VL-4B)

| Condition | Rapport minus self-ask | 95% interval | 3 episodes: evolving minus frozen | 95% interval | 3 episodes: replace contradicted rules | 95% interval | 3 episodes: need two equal answers | 95% interval |
| --- | ---: | --- | ---: | --- | ---: | --- | ---: | --- |
| Clean | +1.34 | [-0.35, 2.81] | +3.25* | [2.04, 4.63] | +0.01 | [-0.07, 0.11] | -0.12 | [-0.29, 0.05] |
| 10% wrong answers | +1.98* | [0.54, 3.35] | +3.23* | [2.00, 4.55] | +0.06 | [-0.63, 0.72] | -0.67 | [-1.60, 0.22] |
| 20% wrong answers | +1.83* | [0.53, 3.17] | +3.33* | [1.92, 4.85] | +0.11 | [-0.92, 1.07] | -0.78 | [-1.85, 0.23] |
| 30% wrong answers | +1.45* | [0.15, 2.76] | +3.18* | [1.71, 4.60] | -0.21 | [-1.74, 1.31] | -0.78 | [-2.06, 0.43] |
| 20% unanswered | +2.26* | [0.96, 3.60] | +4.08* | [2.72, 5.51] | +0.05 | [-0.86, 0.90] | -0.61 | [-1.58, 0.32] |

Unadjusted.

### One setting at a time (Qwen3-VL-4B): CSR and, in brackets, the share asked

| Setting | Value | Full history | 3 episodes | 10 episodes |
| --- | --- | --- | --- | --- |
| Gate (episodes) | 0 | 55.84 (15.6%) | 57.86 (60.5%) | 57.58 (53.3%) |
| Gate (episodes) | 10 | 55.84 (15.6%) | 59.20 (63.0%) | 57.58 (53.3%) |
| Gate (episodes) | 20 | 55.84 (15.6%) | 59.22 (62.3%) | 58.47 (52.6%) |
| Gate (episodes) | 40 (default) | 55.84 (15.5%) | 59.27 (62.6%) | 58.50 (52.4%) |
| Gate (episodes) | 80 | 55.84 (15.9%) | 59.27 (62.6%) | 58.50 (52.4%) |
| Gate (episodes) | inf | 55.92 (15.0%) | 59.20 (61.3%) | 58.44 (50.8%) |
| Rule match (cosine) | 0.65 | 55.68 (15.2%) | 59.13 (61.0%) | n/a |
| Rule match (cosine) | 0.70 | 55.72 (15.2%) | 59.09 (61.3%) | n/a |
| Rule match (cosine) | 0.75 (default) | 55.84 (15.5%) | 59.27 (62.6%) | 58.50 (52.4%) |
| Rule match (cosine) | 0.80 | 55.84 (15.7%) | 59.38 (63.2%) | n/a |
| Rule match (cosine) | 0.85 | 55.82 (15.6%) | 59.39 (63.6%) | n/a |
| Recalled episodes | 3 | 55.81 (16.4%) | 59.33 (63.1%) | n/a |
| Recalled episodes | 5 (default) | 55.84 (15.5%) | 59.27 (62.6%) | 58.50 (52.4%) |
| Recalled episodes | 10 | 55.71 (14.7%) | 59.28 (63.0%) | n/a |

### Rapport+: one extra LLM call for self-evaluation

| Backbone | History | Ask rate % | vs Rapport | vs P(True) | vs self-ask | Tokens, Rapport+ | Tokens, Rapport |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B | full | 26.84 | +0.01 | +1.18 | +2.64* | 4,733 | 3,412 |
| Qwen3-VL-2B | 3 episodes | 62.19 | +0.04 | +0.87 | +2.69* | 3,957 | 3,027 |
| Qwen3-VL-4B | full | 27.48 | +0.41 | +0.89 | +1.75 | 4,723 | 3,401 |
| Qwen3-VL-4B | 3 episodes | 55.48 | +0.11 | +0.39 | +1.33* | 3,946 | 3,016 |
| Qwen3-VL-8B | full | 30.45 | -0.26 | +1.06* | +1.12 | 4,729 | 3,410 |
| Qwen3-VL-8B | 3 episodes | 61.03 | +0.02 | -0.30 | +1.36 | 3,954 | 3,024 |

### What one more point of first-app accuracy is worth in CSR

| Backbone | Methods | Slope |
| --- | ---: | ---: |
| Qwen3-VL-2B | 87 | 0.473 |
| Qwen3-VL-4B | 97 | 0.477 |
| Qwen3-VL-8B | 87 | 0.476 |

### Gain over self-ask by how often the agent is wrong for a user

| Backbone | Fewest errors | Middle | Most errors | Spearman | p |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B | -0.33 | 2.06 | 6.03 | 0.33 | 0.003 |
| Qwen3-VL-4B | 0.05 | 0.62 | 3.28 | 0.38 | <0.001 |
| Qwen3-VL-8B | 0.08 | 1.35 | 2.66 | 0.16 | 0.157 |
| Pooled | n/a | n/a | n/a | 0.30 | <0.001 |

## Second dataset

### ISTAS (76 people, 1,658 searches): gain of Rapport in first-app accuracy at the same ask rate

| Gain over | Qwen3-VL-2B | Qwen3-VL-4B | Qwen3-VL-8B | Pooled | 95% interval |
| --- | ---: | ---: | ---: | ---: | --- |
| Personal RAG | +24.34* | +12.97* | +12.43* | +16.58* | [13.21, 20.25] |
| HIM-Agent | +21.81* | +23.58* | +19.10* | +21.50* | [17.59, 25.35] |
| Mobile-Agent-E | +26.57* | +10.91* | +8.68* | +15.39* | [12.43, 18.41] |
| Confidence | +16.85* | +9.37* | +7.55* | +11.26* | [7.48, 14.96] |
| P(True) | +12.04* | +3.60 | +4.94* | +6.86* | [3.21, 10.45] |
| KnowNo | +9.83* | +5.39 | +4.06 | +6.43* | [2.34, 10.50] |
| InquireMobile | +20.77* | +9.50* | +3.84* | +11.37* | [8.90, 13.73] |
| CLAM | n/a | +6.16* | +9.48* | +7.82* | [3.50, 12.13] |
| Random asking | +20.91* | +12.44* | +12.35* | +15.23* | [10.30, 20.31] |

n/a: asks more often than Rapport's largest budget. Pooled: average of the three sizes per user.

### ISTAS: the questions registered beforehand, in points of first-app accuracy

| Gain | Qwen3-VL-2B | Qwen3-VL-4B | Qwen3-VL-8B | Pooled | 95% interval | p |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| Keeping the answers, all triggers | n/a | +3.40* | +3.07* | +3.23* | [1.88, 4.63] | <0.001 |
| Keeping the answers, Rapport | n/a | +2.43* | +1.62 | +2.02 | [0.14, 4.06] | 0.052 |
| Keeping the answers, Confidence | n/a | +2.76* | +2.29* | +2.53* | [1.06, 4.00] | 0.001 |
| Keeping the answers, P(True) | n/a | +3.72* | +3.84* | +3.78* | [1.77, 5.97] | <0.001 |
| Keeping the answers, KnowNo | n/a | +4.68* | +4.53* | +4.60* | [2.73, 6.73] | <0.001 |
| Rapport over self-ask, full history | +2.15* | +3.86* | +3.72* | +3.24* | [1.04, 5.29] | 0.004 |
| Rapport over self-ask, new users | n/a | +2.43* | +3.24* | +2.84* | [1.37, 4.29] | <0.001 |
| Keeping the answers, all triggers, at 30% | +7.67* | +8.38* | +7.78* | +7.92* | [5.75, 10.25] | <0.001 |
| New users at 30%: growing memory without rules, over frozen | +8.77* | +9.12* | +9.44* | +9.11* | [5.01, 13.51] | <0.001 |
| New users at 30%: rules on top of the growing memory | +0.19 | +0.27 | +0.26 | +0.24 | [-0.11, 0.54] | 0.159 |

n/a: self-ask asks more often than the largest budget. Here every finished search joined the memory, so most of the gain comes from the memory itself. The first and the sixth row are the primary questions; budgets above 70% were added later.

### ISTAS: share asked and first-app accuracy of every method

| Method | Asked %, 2B | Right % | Asked %, 4B | Right % | Asked %, 8B | Right % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Personal RAG | 0.00 | 31.39 | 0.00 | 42.89 | 0.00 | 42.36 |
| HIM-Agent | 0.00 | 33.91 | 0.00 | 32.28 | 0.00 | 35.70 |
| Mobile-Agent-E | 0.00 | 29.16 | 0.00 | 44.94 | 0.00 | 46.11 |
| Confidence | 30.00 | 60.91 | 30.00 | 67.78 | 30.00 | 69.09 |
| P(True) | 30.00 | 65.71 | 30.00 | 73.56 | 30.00 | 71.71 |
| KnowNo | 30.00 | 67.92 | 30.00 | 71.77 | 30.00 | 72.59 |
| InquireMobile | 11.70 | 43.70 | 0.00 | 46.36 | 70.33 | 91.04 |
| CLAM | 83.11 | 92.71 | 22.14 | 66.18 | 42.64 | 75.50 |
| Random asking | 25.75 | 54.31 | 25.51 | 61.95 | 25.57 | 61.42 |
| Rapport, budget 0% | 0.00 | 55.73 | 0.00 | 55.86 | 0.00 | 54.79 |
| Rapport, budget 20% | 18.88 | 69.83 | 18.34 | 70.04 | 19.06 | 69.17 |
| Rapport, budget 30% | 27.14 | 76.30 | 25.57 | 74.43 | 27.74 | 75.29 |
| Rapport, budget 40% | 37.39 | 81.53 | 35.10 | 80.29 | 35.71 | 80.08 |
| Rapport, budget 50% | 45.48 | 85.61 | 42.58 | 85.34 | 43.43 | 85.54 |
| Rapport, budget 60% | 52.11 | 88.07 | 51.33 | 88.89 | 51.45 | 88.87 |
| Rapport, budget 70% | 61.40 | 91.93 | 58.56 | 91.79 | 60.01 | 92.36 |
| Rapport, budget 80% | 71.59 | 95.29 | 68.46 | 94.79 | 69.48 | 94.71 |
| Rapport, budget 90% | 81.79 | 96.91 | 81.30 | 97.00 | 81.60 | 97.16 |

## The ranker

### Predicting that the first app is wrong (validation split, users the ranker has not seen)

| Signal | AUROC, 2B | ECE | AUROC, 4B | ECE | AUROC, 8B | ECE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rapport | 0.779 | 0.024 | 0.753 | 0.050 | 0.763 | 0.042 |
| P(True) | 0.773 | 0.247 | 0.742 | 0.287 | 0.745 | 0.266 |
| KnowNo | 0.709 | 0.385 | 0.718 | 0.334 | 0.719 | 0.330 |
| Semantic entropy | 0.663 | 0.220 | 0.702 | 0.236 | 0.675 | 0.239 |
| Verbalized confidence | 0.678 | 0.330 | 0.697 | 0.263 | 0.667 | 0.274 |
| Confidence | 0.634 | 0.365 | 0.645 | 0.335 | 0.647 | 0.333 |

### Rapport minus self-ask at the same ask rate on the validation split

| Gain | Qwen3-VL-2B | Qwen3-VL-4B | Qwen3-VL-8B |
| --- | ---: | ---: | ---: |
| Rapport | +3.62* | +1.35* | +1.87* |
| Without the gate | +3.81* | +1.35* | +1.88* |

Used to choose the design, before any run on the test split.

### How many users the ranker needs (validation split, tested on users it has not seen)

| Backbone | Users | First app right %, never ask | ... 20% asked | AUROC |
| --- | --- | ---: | ---: | ---: |
| Qwen3-VL-2B | 10% | 65.55 | 79.59 | 0.749 |
| Qwen3-VL-2B | 25% | 65.10 | 80.23 | 0.788 |
| Qwen3-VL-2B | 50% | 65.81 | 80.17 | 0.786 |
| Qwen3-VL-2B | 100% | 65.68 | 80.62 | 0.786 |
| Qwen3-VL-4B | 10% | 67.48 | 80.94 | 0.748 |
| Qwen3-VL-4B | 25% | 67.61 | 81.13 | 0.770 |
| Qwen3-VL-4B | 50% | 68.06 | 81.46 | 0.770 |
| Qwen3-VL-4B | 100% | 68.19 | 81.33 | 0.763 |
| Qwen3-VL-8B | 10% | 66.19 | 80.42 | 0.745 |
| Qwen3-VL-8B | 25% | 67.10 | 80.75 | 0.767 |
| Qwen3-VL-8B | 50% | 67.29 | 81.46 | 0.770 |
| Qwen3-VL-8B | 100% | 67.22 | 81.39 | 0.769 |
| InternVL3-8B | 10% | 65.74 | 79.72 | 0.750 |
| InternVL3-8B | 25% | 66.39 | 80.62 | 0.779 |
| InternVL3-8B | 50% | 66.84 | 81.07 | 0.778 |
| InternVL3-8B | 100% | 66.84 | 81.46 | 0.776 |
| Gemma-3-12B | 10% | 66.58 | 79.97 | 0.733 |
| Gemma-3-12B | 25% | 66.52 | 79.72 | 0.762 |
| Gemma-3-12B | 50% | 67.10 | 80.55 | 0.761 |
| Gemma-3-12B | 100% | 67.61 | 81.07 | 0.757 |

### A ranker trained on the records of one backbone and used on another

| Trained on | Used on | First app right %, never ask | ... 20% asked | AUROC |
| --- | --- | ---: | ---: | ---: |
| Qwen3-VL-2B | Qwen3-VL-2B | 65.68 | 80.62 | 0.786 |
| Qwen3-VL-2B | Qwen3-VL-4B | 66.65 | 81.13 | 0.789 |
| Qwen3-VL-2B | Qwen3-VL-8B | 66.26 | 80.81 | 0.788 |
| Qwen3-VL-4B | Qwen3-VL-2B | 65.74 | 80.49 | 0.766 |
| Qwen3-VL-4B | Qwen3-VL-4B | 68.19 | 81.33 | 0.763 |
| Qwen3-VL-4B | Qwen3-VL-8B | 67.16 | 81.20 | 0.768 |
| Qwen3-VL-8B | Qwen3-VL-2B | 66.13 | 80.55 | 0.761 |
| Qwen3-VL-8B | Qwen3-VL-4B | 67.74 | 81.58 | 0.770 |
| Qwen3-VL-8B | Qwen3-VL-8B | 67.22 | 81.39 | 0.769 |
| InternVL3-8B | InternVL3-8B | 66.84 | 81.46 | 0.776 |
| InternVL3-8B | Gemma-3-12B | 67.42 | 81.00 | 0.764 |
| Gemma-3-12B | InternVL3-8B | 66.45 | 81.20 | 0.771 |
| Gemma-3-12B | Gemma-3-12B | 67.61 | 81.07 | 0.757 |
