# What was fixed before the tests

We wrote down method, hypotheses and tests before the test split was used, and every later addition before it was run. This page is a summary.

## The plan (30 November 2026)

**Fixed:** the agent and its prompts, the memory, the 22 features, the ranker and its training on other people's validation data, the budgets, the rule threshold of 0.75, four time chunks, CSR averaged over 82 people.

| Hypothesis | 2B | 4B | 8B |
| --- | ---: | ---: | ---: |
| **H1.** With the full history, Rapport succeeds more often than self-ask at self-ask's ask rate. *Holds for one of three models.* | +2.90 | +1.08 | +1.09 |
| p | 0.006 | 0.210 | 0.089 |
| **H2.** For new users with three past episodes, keeping the answers beats keeping nothing. *Holds for all three.* | +1.58 | +1.36 | +1.32 |
| p | <0.001 | 0.002 | <0.001 |

Gains are points of success (CSR). The p values come from a sign-flip test over people and are adjusted with Holm's method over the three models. All planned secondary comparisons are in [the results](results.md#every-pre-registered-comparison-holm-adjusted-p), also those without a clear outcome.

## Added later

These parts use the test split again. They are exploratory, except for the hypotheses on ISTAS, which were written down before any model saw that dataset.

| | Date | Content |
| --- | --- | --- |
| 1 | 30&nbsp;Nov | baselines from the literature, two more model families, ablations, sensitivity, wrong and missing answers |
| 2 | 1&nbsp;Dec | more seeds for wrong answers, robustness on 2B and 8B, two safeguards for rules, Qwen3-VL-32B |
| 3 | 9&nbsp;Dec | keeping the answers with other triggers, budgets for new users, simple predictors, pooled tests |
| 4 | 16&nbsp;Dec | how a rule helps, cost at equal success |
| 5 | 16&nbsp;Dec | Rapport+, a variant with one extra LLM call |
| 6 | 22&nbsp;Dec | ISTAS as a second dataset, with two hypotheses of its own |
| 7 | 23&nbsp;Dec | budgets of 80 and 90% on ISTAS, because self-ask asks more often there |
| 8 | 23&nbsp;Dec | the baselines of the main table on ISTAS |

**ISTAS.** Keeping the answers helps new users: +3.23 points of first-app accuracy [1.88, 4.63]. Rapport is ahead of self-ask with the full history: +3.24 [1.04, 5.29]. Both read at the ask rate of self-ask and averaged over the models that reach it. The second one needs the budgets of addition 7. [All questions](results.md#istas-the-questions-registered-beforehand-in-points-of-first-app-accuracy).

## A decision rule that changed the story

Addition 3 said in advance: if other triggers gain as much from kept answers as Rapport does, the gain is not Rapport's own. They do. That is why we say that keeping answers helps *every* trigger, and that the ranker's own merit is to decide without an extra LLM call.

## A correction

On 23 December 2026 we found that in the recorded test runs on AndroidIntent finished episodes had never joined the memory, against the plan. This holds for all methods, so comparisons between them are fair, but the runs cannot show what a growing memory adds. The runs on the validation split and on ISTAS are not affected.
