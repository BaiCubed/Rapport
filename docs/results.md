# Results

Written by `rapport reproduce --markdown` from the records in [`artifacts/`](../artifacts).

- **CSR**: cumulative success rate in percent. Every step counts, early steps most.
- **First app right**: share of requests whose first app is the one the user wanted, by answer or by the method's own choice.
- **Gain**: Rapport minus the other method, or as stated, paired over users **at the same share of requests asked**.
- **\***: p < 0.05 in a two-sided sign-flip test over users, adjusted with Holm's method where the paper adjusts it.
- **@30**: a budget of 30%. **3 episodes**: the memory starts with the user's last three episodes, a new user.
- **What carried over**: in the recorded test runs on AndroidIntent, only the answers carried over to later requests. Finished episodes
  did not join the memory, for any method. On the validation split and on ISTAS both did.

## New users

### The cold-start gap, and what questions give back

| Backbone | History | Asks | Asked % | First app right % | CSR |
| --- | --- | --- | ---: | ---: | ---: |
| Qwen3-VL-2B | full | never | 0.00 | 68.39 | 44.85 |
| Qwen3-VL-2B | 3 episodes | never | 0.00 | 41.57 | 32.27 |
| Qwen3-VL-2B | 3 episodes | Rapport, budget 40% | 39.10 | 75.50 | 48.33 |
| Qwen3-VL-4B | full | never | 0.00 | 74.89 | 48.84 |
| Qwen3-VL-4B | 3 episodes | never | 0.00 | 48.53 | 36.27 |
| Qwen3-VL-4B | 3 episodes | Rapport, budget 40% | 36.26 | 78.54 | 50.24 |
| Qwen3-VL-8B | full | never | 0.00 | 74.90 | 48.85 |
| Qwen3-VL-8B | 3 episodes | never | 0.00 | 44.59 | 34.51 |
| Qwen3-VL-8B | 3 episodes | Rapport, budget 40% | 35.87 | 78.94 | 50.60 |

The budget is calibrated on histories of three episodes. An answered request counts as right.

### Keeping the answers: evolving minus frozen, new users with three past episodes

| Trigger | Backbone | CSR gain | 95% interval | p | Users better | Users worse |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| Rapport | Qwen3-VL-2B | +1.58* | [0.72, 2.61] | <0.001 | 23 | 8 |
| Rapport | Qwen3-VL-4B | +1.36* | [0.55, 2.24] | 0.002 | 27 | 6 |
| Rapport | Qwen3-VL-8B | +1.32* | [0.63, 2.14] | <0.001 | 29 | 6 |
| Rapport | Qwen3-VL-32B | +1.42* | [0.73, 2.19] | <0.001 | 27 | 8 |
| Rapport | InternVL3-8B | +2.17* | [1.21, 3.23] | <0.001 | 34 | 6 |
| Rapport | Gemma-3-12B | +1.71* | [0.96, 2.51] | <0.001 | 48 | 9 |
| Confidence | Qwen3-VL-2B | +1.38* | [0.55, 2.34] | 0.001 | 45 | 8 |
| Confidence | Qwen3-VL-4B | +2.16* | [0.76, 3.91] | 0.002 | 38 | 11 |
| Confidence | Qwen3-VL-8B | +1.97* | [1.02, 3.03] | <0.001 | 29 | 10 |
| Confidence | Qwen3-VL-32B | +1.06* | [0.13, 2.15] | 0.035 | 23 | 8 |
| Confidence | Gemma-3-12B | +1.45* | [0.62, 2.38] | <0.001 | 38 | 9 |
| P(True) | Qwen3-VL-2B | +1.61* | [0.98, 2.25] | <0.001 | 51 | 6 |
| P(True) | Qwen3-VL-4B | +0.36 | [-0.69, 1.30] | 0.503 | 21 | 9 |
| P(True) | Qwen3-VL-8B | +1.47* | [0.65, 2.35] | <0.001 | 32 | 9 |
| P(True) | Qwen3-VL-32B | +0.77 | [-0.16, 1.86] | 0.137 | 20 | 11 |
| P(True) | InternVL3-8B | +1.74* | [0.66, 2.88] | 0.002 | 31 | 7 |
| P(True) | Gemma-3-12B | +1.34* | [0.73, 1.99] | <0.001 | 47 | 8 |
| KnowNo | Qwen3-VL-2B | +1.12* | [0.64, 1.60] | <0.001 | 45 | 7 |
| KnowNo | Qwen3-VL-4B | +1.50* | [0.56, 2.34] | <0.001 | 43 | 10 |
| KnowNo | Qwen3-VL-8B | +1.77* | [1.00, 2.59] | <0.001 | 48 | 6 |
| KnowNo | Qwen3-VL-32B | +0.45 | [-0.42, 1.36] | 0.308 | 15 | 12 |
| KnowNo | InternVL3-8B | +1.28* | [0.27, 2.44] | 0.020 | 30 | 10 |
| KnowNo | Gemma-3-12B | +1.09* | [0.53, 1.71] | <0.001 | 37 | 11 |
| Rapport, pooled | all | +1.59* | [0.94, 2.31] | <0.001 | 55 | 8 |
| Confidence, pooled | all | +1.60* | [0.95, 2.33] | <0.001 | 62 | 10 |
| P(True), pooled | all | +1.21* | [0.65, 1.82] | <0.001 | 55 | 10 |
| KnowNo, pooled | all | +1.20* | [0.72, 1.71] | <0.001 | 58 | 13 |
| LLM triggers, pooled | all | +1.32* | [0.86, 1.79] | <0.001 | 67 | 11 |
| All, pooled | all | +1.39* | [0.95, 1.84] | <0.001 | 68 | 10 |

Pooled rows average the pairs within each user first, then test over the 82 users.

### Keeping the answers under self-ask: fewer questions at about the same success

| Backbone | Asked %, evolving | Asked %, frozen | Points | CSR change |
| --- | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B | 70.58 | 79.87 | -9.29 | -0.86 |
| Qwen3-VL-4B | 63.35 | 72.39 | -9.03 | 0.04 |
| Qwen3-VL-8B | 65.94 | 76.39 | -10.45 | -0.54 |
| Qwen3-VL-32B | 68.26 | 81.94 | -13.68 | -0.94 |
| InternVL3-8B | 73.94 | 87.61 | -13.68 | -0.60 |
| Gemma-3-12B | 65.42 | 77.03 | -11.61 | -0.53 |

### Asked again: requests that repeat one the user already answered (Qwen3-VL-4B, three past episodes)

| What happens to an answer | Repeated requests | Asked again % |
| --- | ---: | ---: |
| Kept as a rule (Rapport) | 119 | 26.89 |
| Not kept (frozen) | 124 | 93.55 |

### How a rule helps: gain over the frozen agent (Qwen3-VL-4B, three past episodes)

| A rule ... | CSR gain |
| --- | ---: |
| Only stops the repeated question | +0.81* |
| Only shown to the agent | +0.27 |
| Both | +1.36* |

### The gain from keeping the answers by the number of past episodes

| Past episodes | Qwen3-VL-2B | 95% interval | Qwen3-VL-4B | 95% interval | Qwen3-VL-8B | 95% interval |
| --- | ---: | --- | ---: | --- | ---: | --- |
| 3 | +1.58* | [0.72, 2.68] | +1.36* | [0.55, 2.28] | +1.32* | [0.60, 2.21] |
| 5 | +1.14* | [0.54, 1.89] | +0.98* | [0.42, 1.63] | +0.95* | [0.37, 1.63] |
| 10 | +0.81* | [0.37, 1.33] | +0.62* | [0.26, 1.08] | +0.83* | [0.42, 1.37] |
| 20 | -0.06 | [-0.61, 0.37] | +0.46 | [-0.21, 1.13] | +0.01 | [-0.48, 0.36] |
| 40 | +0.02 | [-0.37, 0.41] | -0.04 | [-0.56, 0.33] | -0.15 | [-0.65, 0.20] |
| full | -0.24 | [-0.62, 0.07] | +0.02 | [-0.29, 0.34] | +0.11 | [-0.57, 0.74] |

### The gain from keeping the answers at every ask rate, new users with three past episodes

| Ask rate | Qwen3-VL-2B | Qwen3-VL-4B | Qwen3-VL-8B | InternVL3-8B | Gemma-3-12B |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10% | +0.97 | -0.03 | +0.79* | -0.02 | +0.20 |
| 20% | +0.14 | +0.34 | +1.27* | +0.32 | +0.64* |
| 30% | +0.77* | +0.98* | +1.52* | -0.05 | +0.84* |
| 40% | +0.92* | +0.61 | +1.73* | +1.26* | +1.03* |
| 50% | +0.91* | +1.09* | +2.36* | +1.12* | +1.92* |
| 60% | +1.48* | +1.40* | +1.43* | +1.60* | +2.19* |

### Questions per user until the first app is right as often as with a full history (three past episodes)

| Method | Qwen3-VL-2B | Qwen3-VL-4B | Qwen3-VL-8B | InternVL3-8B | Gemma-3-12B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rapport, budget 30% | 0.90 | 0.89 | 1.52 | 0.85 | n/a |
| Rapport, budget 40% | 1.18 | 1.15 | 1.16 | 1.12 | 1.05 |
| Rapport, budget 50% | 1.37 | 1.39 | 1.35 | 1.30 | 1.28 |
| Self-ask | 2.05 | 1.89 | 2.05 | 2.26 | 2.04 |

Target: personal RAG with the full history, which never asks. It is checked after each quarter of the test period. An answered request counts as right. Most methods are above the target in the first quarter already, self-ask far above it. So a smaller number means fewer questions in that quarter, not faster learning.

### Share of requests that become questions, chunk by chunk (Qwen3-VL-4B, three past episodes, budget 40%)

| Rapport | Chunk 1 | Chunk 2 | Chunk 3 | Chunk 4 |
| --- | ---: | ---: | ---: | ---: |
| Answers kept | 82.35 | 76.50 | 67.16 | 62.28 |
| Frozen | 82.35 | 85.25 | 85.78 | 82.63 |

## Users with a long history

### All methods with the full history on the three Qwen3-VL sizes

| Method | Asked %, 2B | CSR | Gain | Asked %, 4B | CSR | Gain | Asked %, 8B | CSR | Gain |
| --- | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- |
| Generative Agents | 0.00 | 39.84 | +8.16* | 0.00 | 41.39 | +8.68* | 0.00 | 41.05 | +8.75* |
| MemoryBank | 0.00 | 39.63 | +8.37* | 0.00 | 44.86 | +5.22* | 0.00 | 46.03 | +3.78 |
| LLM user profile | 0.00 | 34.52 | +13.48* | 0.00 | 39.31 | +10.76* | 0.00 | 39.54 | +10.27* |
| HIM-Agent | 0.00 | 36.28 | +11.73* | 0.00 | 44.18 | +5.90* | 0.00 | 43.96 | +5.84* |
| Mobile-Agent-E | 0.00 | 43.40 | +4.60* | 0.00 | 47.21 | +2.86 | 0.00 | 47.02 | +2.78 |
| AWM | 0.00 | 29.88 | +18.13* | 0.00 | 34.85 | +15.23* | 0.00 | 33.20 | +16.61* |
| Personal RAG | 0.00 | 43.59 | +4.42* | 0.00 | 46.57 | +3.51 | 0.00 | 47.59 | +2.22 |
| Same memory, no ranker | 0.00 | 46.34 | +1.67 | 0.00 | 50.13 | -0.05 | 0.00 | 49.58 | +0.22 |
| LLM arbiter | 0.00 | 44.83 | +3.17* | 0.00 | 48.61 | +1.46 | 0.00 | 47.06 | +2.75 |
| Verbalized confidence | 29.16 | 53.88 | +1.91 | 27.35 | 56.80 | +0.28 | 30.58 | 55.29 | +2.40* |
| P(True) | 29.16 | 54.86 | +0.92 | 27.35 | 56.85 | +0.22 | 30.58 | 56.68 | +1.01 |
| Semantic entropy | 29.16 | 53.10 | +2.68 | 27.35 | 56.21 | +0.86 | 30.58 | 55.37 | +2.33* |
| KnowNo | 29.16 | 55.20 | +0.58 | 27.35 | 56.79 | +0.29 | 30.58 | 57.19 | +0.50 |
| Memory support only | n/a | n/a | n/a | 27.35 | 57.21 | -0.13 | n/a | n/a | n/a |
| Self-ask | 29.16 | 52.89 | +2.90* | 27.35 | 55.99 | +1.08 | 30.58 | 56.60 | +1.09 |
| Self-ask, shared memory | 33.55 | 53.71 | +2.36 | 28.90 | 55.87 | +1.41 | 32.77 | 56.67 | +1.31 |
| Confidence | 20.52 | 52.22 | +2.28 | 23.87 | 55.83 | +0.79 | 23.74 | 54.97 | +1.71 |
| Random asking | 24.26 | 48.61 | +6.68* | 24.13 | 51.91 | +4.74* | 24.13 | 51.65 | +5.09* |
| Two-path disagreement | 22.45 | 52.49 | +2.41 | 11.87 | 53.48 | +0.73 | 12.13 | 53.04 | +1.16 |
| InquireMobile | 0.00 | 44.29 | +3.72* | 0.00 | 49.35 | +0.72 | 11.10 | 50.84 | +2.88* |
| VeriOS | 39.61 | 53.40 | +3.78* | 2.32 | 50.30 | +0.57 | 3.74 | 49.64 | +1.27 |
| CLAM | 63.87 | 56.11 | n/a | 1.94 | 50.66 | +0.07 | 36.26 | 56.22 | +1.98 |
| ProCoT | 1.94 | 46.94 | +1.79 | 10.97 | 51.62 | +2.24 | 13.03 | 51.00 | +3.62* |
| Self-ask trigger, our ranker | 33.03 | 54.57 | +1.47 | 28.90 | 54.92 | +2.35* | 32.77 | 56.25 | +1.73 |
| Rapport, budget 0% | 0.00 | 48.01 |  | 0.00 | 50.07 |  | 0.00 | 49.80 |  |
| Rapport, budget 20% | 10.97 | 52.07 |  | 8.77 | 53.05 |  | 7.35 | 51.97 |  |
| Rapport, budget 30% | 16.65 | 53.68 |  | 15.61 | 55.59 |  | 14.45 | 55.29 |  |
| Rapport, budget 40% | 25.42 | 55.53 |  | 24.52 | 56.70 |  | 22.45 | 56.48 |  |
| Rapport, budget 50% | 34.97 | 56.17 |  | 32.90 | 57.80 |  | 32.39 | 57.96 |  |
| Rapport, budget 60% | 43.74 | 58.08 |  | 46.71 | 58.91 |  | 44.39 | 58.70 |  |
| Rapport, budget 70% | 56.90 | 58.23 |  | 57.94 | 59.23 |  | 58.06 | 58.99 |  |

### Rapport by ask budget, full history

| Backbone | Budget | Asked % | CSR | First app right % | CSR per point | Tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B | 0% | 0.00 | 48.01 | 75.25 | n/a | 3,438 |
| Qwen3-VL-2B | 20% | 10.97 | 52.07 | 83.50 | 0.37 | 3,440 |
| Qwen3-VL-2B | 30% | 16.65 | 53.68 | 86.51 | 0.28 | 3,441 |
| Qwen3-VL-2B | 40% | 25.42 | 55.53 | 90.28 | 0.21 | 3,442 |
| Qwen3-VL-2B | 50% | 34.97 | 56.17 | 91.96 | 0.07 | 3,444 |
| Qwen3-VL-2B | 60% | 43.74 | 58.08 | 96.06 | 0.22 | 3,444 |
| Qwen3-VL-2B | 70% | 56.90 | 58.23 | 96.77 | 0.01 | 3,448 |
| Qwen3-VL-4B | 0% | 0.00 | 50.07 | 77.39 | n/a | 3,427 |
| Qwen3-VL-4B | 20% | 8.77 | 53.05 | 83.20 | 0.34 | 3,428 |
| Qwen3-VL-4B | 30% | 15.61 | 55.59 | 88.68 | 0.37 | 3,430 |
| Qwen3-VL-4B | 40% | 24.52 | 56.70 | 90.93 | 0.12 | 3,432 |
| Qwen3-VL-4B | 50% | 32.90 | 57.80 | 93.59 | 0.13 | 3,433 |
| Qwen3-VL-4B | 60% | 46.71 | 58.91 | 95.90 | 0.08 | 3,435 |
| Qwen3-VL-4B | 70% | 57.94 | 59.23 | 96.60 | 0.03 | 3,437 |
| Qwen3-VL-8B | 0% | 0.00 | 49.80 | 76.75 | n/a | 3,434 |
| Qwen3-VL-8B | 20% | 7.35 | 51.97 | 81.26 | 0.29 | 3,435 |
| Qwen3-VL-8B | 30% | 14.45 | 55.29 | 88.11 | 0.47 | 3,437 |
| Qwen3-VL-8B | 40% | 22.45 | 56.48 | 90.84 | 0.15 | 3,438 |
| Qwen3-VL-8B | 50% | 32.39 | 57.96 | 94.02 | 0.15 | 3,440 |
| Qwen3-VL-8B | 60% | 44.39 | 58.70 | 95.75 | 0.06 | 3,441 |
| Qwen3-VL-8B | 70% | 58.06 | 58.99 | 96.25 | 0.02 | 3,444 |

The last but one column: CSR gained per percentage point of requests asked, from one budget to the next.

### Gain of Rapport on three more backbones, full history, same ask rate

| Gain over | InternVL3-8B | Gemma-3-12B | Qwen3-VL-32B |
| --- | ---: | ---: | ---: |
| Ask rate of self-ask, % | 40.00 | 25.42 | 38.84 |
| Self-ask | +1.53 | +1.11 | +0.38 |
| Confidence | +3.26* | +3.47* | +1.63* |
| Random asking | +4.77* | +4.13* | +4.28* |
| Verbalized confidence | +1.44 | +2.28* | n/a |
| P(True) | +0.17 | +0.07 | +0.13 |
| KnowNo | +0.39 | +0.43 | -0.26 |
| HIM-Agent (never asks) | +7.36* | +5.03* | +4.33* |

### Rapport minus self-ask at the same ask rate, full history, six backbones

| Backbone | CSR gain | 95% interval | p |
| --- | ---: | --- | ---: |
| Qwen3-VL-2B | +2.90* | [1.17, 4.61] | 0.002 |
| Qwen3-VL-4B | +1.08 | [-0.61, 2.58] | 0.216 |
| Qwen3-VL-8B | +1.09* | [0.09, 2.17] | 0.039 |
| Qwen3-VL-32B | +0.38 | [-0.60, 1.37] | 0.456 |
| InternVL3-8B | +1.53* | [0.29, 2.78] | 0.016 |
| Gemma-3-12B | +1.11* | [0.00, 2.18] | 0.0496 |
| All, pooled over users | +1.35* | [0.53, 2.16] | 0.001 |

Unadjusted p-values.

### Cost of the first step at the same ask rate (Qwen3-VL-4B)

| Trigger | Extra LLM calls | CSR, 3 episodes | Tokens, 3 episodes | CSR, full | Tokens, full |
| --- | ---: | ---: | ---: | ---: | ---: |
| Self-ask | 0 | 56.76 | 3,602 | 55.99 | 4,807 |
| P(True) | 1 | 57.95 | 3,591 | 56.85 | 4,783 |
| KnowNo | 1 | 57.02 | 3,603 | 56.79 | 4,799 |
| Verbalized confidence | 1 | n/a | n/a | 56.80 | 4,799 |
| Semantic entropy | 5 | n/a | n/a | 56.21 | 20,589 |
| Rapport | 0 | 57.69 | 2,835 | 57.07 | 3,432 |

## What matters

### What each part of Rapport adds

| Gain of Rapport over | Qwen3-VL-2B | Qwen3-VL-4B | Qwen3-VL-8B |
| --- | ---: | ---: | ---: |
| No evolution (frozen) | +1.58* | +1.36* | +1.32* |
| No rules | +1.64* | +1.14 | +1.21* |
| No agent features, never ask | +0.64 | +1.72* | +1.40* |
| No memory features, never ask | +0.51 | +0.55 | +0.76 |
| No context features, never ask | -0.04 | +0.22 | +0.14 |
| No agent features, asking | +0.75 | +1.50 | +1.34 |
| No memory features, asking | +0.47 | +0.37 | +0.52 |
| No context features, asking | +0.05 | -0.38 | +0.12 |

The first two rows: new users with three past episodes.

### Predicting the first app without asking (Qwen3-VL-4B)

| Predictor | First app right %, full | CSR, full | First app right %, 3 episodes | CSR, 3 episodes |
| --- | ---: | ---: | ---: | ---: |
| Most used app | 20.80 | 23.85 | 12.64 | 20.23 |
| Last used app | 16.40 | 22.11 | 16.40 | 22.11 |
| Nearest past episode | 62.08 | 43.06 | 15.38 | 21.36 |
| Ranker without the agent | 73.49 | 48.35 | n/a | n/a |
| Agent, plain retrieval | 69.56 | 46.57 | n/a | n/a |
| Agent, our memory | 77.63 | 50.13 | 49.75 | 36.95 |
| Rapport, never asks | 77.39 | 50.07 | 48.14 | 36.19 |

### How much of a perfect trigger's gain is reached at the ask rate of self-ask

| Backbone | History | Ask rate % | CSR, oracle | Rapport reaches % | Self-ask reaches % |
| --- | --- | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B | full | 29.16 | 60.00 | 64.85 | 40.69 |
| Qwen3-VL-2B | 3 episodes | 70.58 | 60.00 | 88.44 | 80.83 |
| Qwen3-VL-4B | full | 27.35 | 60.92 | 64.58 | 54.60 |
| Qwen3-VL-4B | 3 episodes | 63.35 | 60.92 | 86.96 | 83.20 |
| Qwen3-VL-8B | full | 30.58 | 60.86 | 71.32 | 61.47 |
| Qwen3-VL-8B | 3 episodes | 65.94 | 60.86 | 89.23 | 87.46 |

### Every pre-registered comparison (Holm-adjusted p)

| Rapport minus | Gain, 2B | p | Users +/- | Gain, 4B | p | Users +/- | Gain, 8B | p | Users +/- |
| --- | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- |
| H1: self-ask | +2.90* | 0.006 | 38/14 | +1.08 | 0.210 | 26/14 | +1.09 | 0.089 | 20/15 |
| H2: 3 episodes, frozen | +1.58* | <0.001 | 23/8 | +1.36* | 0.002 | 27/6 | +1.32* | <0.001 | 29/6 |
| Self-ask (first app right) | +5.09* | 0.049 | 35/16 | +1.62 | 1.000 | 25/14 | +1.99 | 0.415 | 21/13 |
| Self-ask, shared memory | +2.36 | 0.080 | 31/19 | +1.41 | 0.291 | 23/16 | n/a | n/a | n/a |
| Confidence | +2.28 | 0.135 | 39/17 | +0.79 | 1.000 | 25/18 | +1.71 | 0.447 | 33/11 |
| Random asking | +6.68* | <0.001 | 50/13 | +4.74* | <0.001 | 40/9 | +5.09* | <0.001 | 47/6 |
| Two-path disagreement | +2.41 | 0.073 | 32/14 | +0.73 | 1.000 | 24/20 | +1.16 | 0.825 | 26/21 |
| VeriOS | n/a | n/a | n/a | +0.57 | 1.000 | 34/18 | +1.27 | 0.918 | 28/19 |
| InquireMobile | +3.72* | 0.027 | 42/17 | +0.72 | 1.000 | 31/15 | +2.88* | 0.031 | 32/16 |
| Memory support only | n/a | n/a | n/a | -0.13 | 1.000 | 18/13 | n/a | n/a | n/a |
| Frozen | -0.24 | 0.574 | 14/10 | +0.02 | 1.000 | 19/10 | +0.11 | 1.000 | 15/10 |
| No rules | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| Self-ask trigger, our ranker | +1.47 | 0.371 | 23/19 | +2.35* | 0.024 | 28/15 | n/a | n/a | n/a |
| Never ask: same memory, no ranker | +1.67 | 0.574 | 34/16 | -0.05 | 1.000 | 21/15 | +0.22 | 1.000 | 18/13 |
| Never ask: personal RAG | +4.42* | 0.005 | 48/16 | +3.51 | 0.061 | 42/14 | +2.22 | 0.499 | 41/13 |
| Never ask: LLM arbiter | +3.17* | 0.049 | 37/19 | +1.46 | 1.000 | 36/14 | +2.75 | 0.131 | 39/11 |
| 3 episodes: self-ask | +2.01 | 0.135 | 22/19 | +0.93 | 1.000 | 18/22 | +0.47 | 1.000 | 15/29 |
| 10 episodes: frozen | +0.81* | 0.003 | 28/8 | +0.62* | 0.013 | 25/7 | +0.83* | <0.001 | 26/5 |
| 10 episodes: self-ask | +1.20 | 0.574 | 26/17 | +0.49 | 1.000 | 18/24 | -0.28 | 1.000 | 9/32 |
| 3 episodes, never ask: growing memory | +1.50 | 0.135 | 17/6 | -0.76 | 1.000 | 5/6 | -0.49 | 1.000 | 6/9 |
| 3 episodes, never ask: growing minus fixed memory | -0.12 | 0.710 | 10/7 | +0.68 | 1.000 | 4/2 | +0.61* | 0.023 | 13/2 |

n/a: the ask rates cannot be matched within the registered budgets. In the recorded runs on the AndroidIntent test split only the answers carried over; finished episodes did not join the memory. Rows about memory growth therefore compare equal memories and say nothing about growth.

### Comparisons and ablations added after the pre-registered run (Holm-adjusted p)

| Rapport minus | Gain, 2B | p | Gain, 4B | p | Gain, 8B | p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Self-ask | +2.90* | 0.024 | +1.08 | 1.000 | +1.09 | 0.271 |
| Self-ask, shared memory | +2.36 | 0.074 | +1.41 | 0.268 | +1.31 | 0.128 |
| Confidence | +2.28 | 0.131 | +0.79 | 1.000 | +1.71 | 0.271 |
| Random asking | +6.68* | 0.001 | +4.74* | 0.001 | +5.09* | 0.001 |
| Two-path disagreement | +2.41 | 0.054 | +0.73 | 1.000 | +1.16 | 0.351 |
| InquireMobile | +3.72* | 0.022 | +0.72 | 1.000 | +2.88* | 0.029 |
| VeriOS | +3.78* | 0.002 | +0.57 | 1.000 | +1.27 | 0.351 |
| CLAM | n/a | n/a | +0.07 | 1.000 | +1.98 | 0.054 |
| ProCoT | +1.79 | 0.389 | +2.24 | 0.168 | +3.62* | 0.004 |
| Self-ask trigger, our ranker | +1.47 | 0.305 | +2.35* | 0.029 | +1.73 | 0.074 |
| Verbalized confidence | +1.91 | 0.169 | +0.28 | 1.000 | +2.40* | 0.016 |
| P(True) | +0.92 | 0.491 | +0.22 | 1.000 | +1.01 | 0.351 |
| Semantic entropy | +2.68 | 0.111 | +0.86 | 1.000 | +2.33* | 0.019 |
| KnowNo | +0.58 | 0.491 | +0.29 | 1.000 | +0.50 | 0.351 |
| Memory support only | n/a | n/a | -0.13 | 1.000 | n/a | n/a |
| Generative Agents (never asks) | +8.16* | <0.001 | +8.68* | <0.001 | +8.75* | <0.001 |
| MemoryBank (never asks) | +8.37* | <0.001 | +5.22* | 0.001 | +3.78 | 0.098 |
| LLM user profile (never asks) | +13.48* | <0.001 | +10.76* | <0.001 | +10.27* | <0.001 |
| HIM-Agent (never asks) | +11.73* | <0.001 | +5.90* | 0.001 | +5.84* | 0.003 |
| Mobile-Agent-E (never asks) | +4.60* | 0.006 | +2.86 | 0.090 | +2.78 | 0.110 |
| AWM (never asks) | +18.13* | <0.001 | +15.23* | <0.001 | +16.61* | <0.001 |
| Personal RAG (never asks) | +4.42* | 0.002 | +3.51* | 0.018 | +2.22 | 0.124 |
| Same memory, no ranker (never asks) | +1.67 | 0.144 | -0.05 | 0.959 | +0.22 | 0.804 |
| LLM arbiter (never asks) | +3.17* | 0.007 | +1.46 | 0.296 | +2.75 | 0.056 |
| Rapport, frozen | -0.24 | 1.000 | +0.02 | 1.000 | +0.11 | 1.000 |
| Rapport, without rules | n/a | n/a | n/a | n/a | n/a | n/a |
| Rapport, without growth | -0.05 | 1.000 | -0.02 | 1.000 | +0.02 | 1.000 |
| Rapport, rules only stop the question | -0.12 | 1.000 | -0.08 | 1.000 | +0.06 | 1.000 |
| Rapport, rules only shown to the agent | -0.13 | 1.000 | +0.01 | 1.000 | +0.09 | 1.000 |
| Rapport, without agent features | +0.75 | 1.000 | +1.50 | 0.078 | +1.34 | 0.099 |
| Rapport, without context features | +0.05 | 1.000 | -0.38 | 0.071 | +0.12 | 1.000 |
| Rapport, without memory features | +0.47 | 1.000 | +0.37 | 1.000 | +0.52 | 1.000 |
| Rapport, without agent features, never ask | +0.64 | 0.701 | +1.72* | 0.001 | +1.40* | 0.013 |
| Rapport, without context features, never ask | -0.04 | 1.000 | +0.22 | 0.576 | +0.14 | 1.000 |
| Rapport, without memory features, never ask | +0.51 | 1.000 | +0.55 | 1.000 | +0.76 | 1.000 |
| 3 episodes: Rapport, frozen | +1.58* | 0.006 | +1.36* | 0.022 | +1.32* | 0.004 |
| 3 episodes: Rapport, without rules | +1.64* | 0.005 | +1.14 | 0.058 | +1.21* | 0.004 |
| 3 episodes: Rapport, without growth | +0.11 | 1.000 | +0.08 | 1.000 | +0.08* | 0.001 |

In the recorded runs on the AndroidIntent test split only the answers carried over; finished episodes did not join the memory. Rows about memory growth therefore compare equal memories and say nothing about growth.

### Evolving Rapport minus other evolving triggers for new users

| History | Backbone | Self-ask | Confidence | P(True) | KnowNo |
| --- | --- | ---: | ---: | ---: | ---: |
| 3 episodes | Qwen3-VL-2B | +2.01 | +0.36 | +0.27 | -0.82 |
| 3 episodes | Qwen3-VL-4B | +0.93 | +0.45 | -0.26 | +0.67 |
| 3 episodes | Qwen3-VL-8B | +0.47 | +0.24 | -0.89* | -1.02 |
| 3 episodes | Qwen3-VL-32B | -0.39 | +0.28 | -0.35 | +0.37 |
| 3 episodes | InternVL3-8B | -0.34 | n/a | -0.46 | -0.44 |
| 3 episodes | Gemma-3-12B | -0.02 | +1.72 | -0.17 | +0.57 |
| 10 episodes | Qwen3-VL-2B | +1.20 | +0.34 | +1.07 | -0.35 |
| 10 episodes | Qwen3-VL-4B | +0.47 | +1.37 | -0.73 | -0.49 |
| 10 episodes | Qwen3-VL-8B | -0.28 | -0.17 | -0.30 | -1.57* |
| 10 episodes | InternVL3-8B | -0.47 | n/a | -0.34 | -0.64 |
| 10 episodes | Gemma-3-12B | +0.50 | +2.40* | +0.48 | +0.08 |

## Robustness

### Other time splits, wrong answers and missing answers

| Condition | vs self-ask, 2B | vs self-ask, 4B | vs self-ask, 8B | vs frozen, 2B | vs frozen, 4B | vs frozen, 8B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Clean | +2.90* | +1.08 | +1.09* | +1.58* | +1.36* | +1.32* |
| 2 time chunks | +2.94* | +1.27 | +1.61* | +1.34* | +1.12* | +1.15* |
| 8 time chunks | +3.27* | +1.27 | +1.06 | +1.84* | +1.55* | +1.52* |
| 10% wrong answers | +3.16* | +1.17 | +0.22 | +1.83* | +0.87 | +0.36 |
| 20% wrong answers | +4.28* | +1.31 | +1.36 | +1.45 | -0.35 | +0.95 |
| 30% wrong answers | +3.27* | +1.34 | +0.74 | +1.55 | -0.40 | -0.03 |
| 20% unanswered | +4.66* | +1.15 | +1.44 | +2.14* | -0.52 | +1.09 |

First three columns: Rapport minus self-ask, full history. Last three: evolving minus frozen, three past episodes. Unadjusted.

### Wrong and missing answers, averaged over three seeds (Qwen3-VL-4B)

| Condition | Rapport minus self-ask | 95% interval | 3 episodes: evolving minus frozen | 95% interval | 3 episodes: replace contradicted rules | 95% interval | 3 episodes: need two equal answers | 95% interval |
| --- | ---: | --- | ---: | --- | ---: | --- | ---: | --- |
| Clean | +1.08 | [-0.61, 2.58] | +1.36* | [0.55, 2.24] | +0.01 | [-0.15, 0.18] | -1.19* | [-1.93, -0.57] |
| 10% wrong answers | +1.19 | [-0.25, 2.55] | +0.97 | [-0.09, 2.06] | -0.26 | [-1.42, 0.72] | -1.25* | [-2.28, -0.28] |
| 20% wrong answers | +0.82 | [-0.92, 2.42] | -0.11 | [-1.47, 1.28] | +0.80 | [-0.21, 1.80] | +0.51 | [-0.76, 1.82] |
| 30% wrong answers | +1.65* | [0.12, 3.24] | -0.49 | [-1.92, 0.86] | +0.91 | [-0.11, 1.94] | +0.97 | [-0.25, 2.22] |
| 20% unanswered | +0.91 | [-0.72, 2.34] | +0.65 | [-0.65, 1.92] | +0.29 | [-0.58, 1.20] | +0.05 | [-1.10, 1.30] |

Unadjusted.

### One setting at a time (Qwen3-VL-4B): CSR and, in brackets, the share asked

| Setting | Value | Full history | 3 episodes | 10 episodes |
| --- | --- | --- | --- | --- |
| Gate (episodes) | 0 | 55.58 (15.7%) | 57.41 (68.0%) | 57.14 (59.1%) |
| Gate (episodes) | 10 | 55.57 (15.6%) | 59.31 (72.9%) | 57.14 (59.1%) |
| Gate (episodes) | 20 | 55.59 (15.9%) | 59.30 (72.6%) | 58.23 (56.9%) |
| Gate (episodes) | 40 (default) | 55.59 (15.6%) | 59.29 (72.6%) | 58.28 (57.2%) |
| Gate (episodes) | 80 | 55.51 (16.0%) | 59.30 (72.9%) | 58.28 (57.0%) |
| Gate (episodes) | inf | 55.67 (15.9%) | 59.30 (72.0%) | 57.86 (55.4%) |
| Rule match (cosine) | 0.65 | 55.42 (15.5%) | 59.15 (69.5%) | n/a |
| Rule match (cosine) | 0.70 | 55.34 (15.1%) | 59.28 (71.4%) | n/a |
| Rule match (cosine) | 0.75 (default) | 55.59 (15.6%) | 59.29 (72.6%) | 58.28 (57.2%) |
| Rule match (cosine) | 0.80 | 55.60 (15.6%) | 59.44 (74.7%) | n/a |
| Rule match (cosine) | 0.85 | 55.57 (15.5%) | 59.49 (75.9%) | n/a |
| Recalled episodes | 3 | 55.65 (16.6%) | 59.34 (73.3%) | n/a |
| Recalled episodes | 5 (default) | 55.59 (15.6%) | 59.29 (72.6%) | 58.28 (57.2%) |
| Recalled episodes | 10 | 55.42 (15.2%) | 59.30 (72.8%) | n/a |

### Rapport+: one extra LLM call for self-evaluation

| Backbone | History | Ask rate % | vs Rapport | vs P(True) | vs self-ask | Tokens, Rapport+ | Tokens, Rapport |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B | full | 29.16 | +0.06 | +0.98 | +2.96* | 4,793 | 3,442 |
| Qwen3-VL-2B | 3 episodes | 70.58 | +0.31* | +0.58 | +2.31* | 3,602 | 2,849 |
| Qwen3-VL-4B | full | 27.35 | +0.40 | +0.62 | +1.48 | 4,782 | 3,432 |
| Qwen3-VL-4B | 3 episodes | 63.35 | +0.15 | -0.11 | +1.08 | 3,591 | 2,835 |
| Qwen3-VL-8B | full | 30.58 | -0.17 | +0.84 | +0.92 | 4,789 | 3,440 |
| Qwen3-VL-8B | 3 episodes | 65.94 | +0.27 | -0.62* | +0.73 | 3,601 | 2,848 |
| Qwen3-VL-32B | full | 38.84 | -0.17 | -0.03 | +0.22 | 4,797 | 3,445 |
| Qwen3-VL-32B | 3 episodes | 68.26 | -0.03 | -0.39 | -0.42* | 3,607 | 2,855 |
| InternVL3-8B | full | 40.00 | -0.24 | -0.07 | +1.29 | 6,629 | 5,258 |
| InternVL3-8B | 3 episodes | 73.94 | +0.04 | -0.42 | -0.29 | 5,433 | 4,659 |
| Gemma-3-12B | full | 25.42 | +0.01 | +0.08 | +1.13 | 4,186 | 2,821 |
| Gemma-3-12B | 3 episodes | 65.42 | -0.30 | -0.47 | -0.32 | 2,989 | 2,225 |

### What one more point of first-app accuracy is worth in CSR

| Backbone | Methods | Slope |
| --- | ---: | ---: |
| Qwen3-VL-2B | 87 | 0.476 |
| Qwen3-VL-4B | 97 | 0.476 |
| Qwen3-VL-8B | 87 | 0.475 |

### Gain over self-ask by how often the agent is wrong for a user

| Backbone | Fewest errors | Middle | Most errors | Spearman | p |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3-VL-2B | 0.03 | 3.39 | 5.19 | 0.35 | 0.002 |
| Qwen3-VL-4B | -0.16 | 0.99 | 2.37 | 0.25 | 0.021 |
| Qwen3-VL-8B | -0.03 | 0.48 | 2.76 | 0.07 | 0.505 |
| Pooled | n/a | n/a | n/a | 0.25 | <0.001 |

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

Used to choose the design; the test split was opened once afterwards.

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
