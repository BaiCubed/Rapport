# What was fixed before the tests

We wrote down method, hypotheses and tests before the test split was used, and every later addition before it was run. This page is a summary.

## The plan (30 November 2026)

**Fixed:** the agent and its prompts, the memory, the 22 features, the ranker and its training on other people's validation data, the budgets, the rule threshold of 0.75, four time chunks, CSR averaged over 82 people.

| Hypothesis | 2B | 4B | 8B |
| --- | ---: | ---: | ---: |
| **H1.** With the full history, Rapport succeeds more often than self-ask at self-ask's ask rate. *Holds for two of three models.* | +2.63 | +1.34 | +1.38 |
| p | 0.004 | 0.100 | 0.019 |
| **H2.** For new users with three past episodes, keeping the answers beats keeping nothing. *Holds for all three.* | +4.80 | +4.41 | +2.70 |
| p | <0.001 | <0.001 | <0.001 |

Gains are points of success (CSR). The numbers are from the [corrected runs](#a-correction), with the registered budgets. The p values come from a sign-flip test over people and are adjusted with Holm's method over the three models. All planned secondary comparisons are in [the results](results.md#every-pre-registered-comparison-holm-adjusted-p), also those without a clear outcome.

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
| 9 | 23&nbsp;Dec | the corrected runs on AndroidIntent, and what a growing memory and rules add to each other |

**ISTAS.** Keeping the answers helps new users: +3.23 points of first-app accuracy [1.88, 4.63]. Rapport is ahead of self-ask with the full history: +3.24 [1.04, 5.29]. Both read at the ask rate of self-ask and averaged over the models that reach it. The second one needs the budgets of addition 7. [All questions](results.md#istas-the-questions-registered-beforehand-in-points-of-first-app-accuracy).

## A decision rule that changed the story

Addition 3 said in advance: if other triggers gain as much from kept answers as Rapport does, the gain is not Rapport's own. They do. That is why we say that keeping answers helps *every* trigger, and that the ranker's own merit is to decide without an extra LLM call.

## A correction

On 23 December 2026 we found that in the test runs on AndroidIntent finished episodes had never joined the memory, against the plan. Answers were kept as rules as intended. We fixed the error and ran everything again on Qwen3-VL 2B, 4B and 8B, with the same method, prompts, thresholds and rankers. Addition 9 fixed these runs and their analysis before they started. The validation split and ISTAS were not affected.

- **Both hypotheses keep their direction.** Before, H1 was +2.90, +1.08 and +1.09, and H2 was +1.58, +1.36 and +1.32.
- **The explanation changed.** The first runs credited rules alone. Now most of the gain comes from a growing memory, and rules mainly [prevent repeated questions](results.md#asked-again-requests-that-repeat-one-of-an-earlier-quarter-at-the-same-overall-ask-rate-three-past-episodes).
- **More budgets for new users.** After the first corrected results we added budgets of 5, 10 and 15%. Without them, no frozen run lies between 0% and about 60% asked, and drawing a line over that gap makes H2 look larger than it is. With them, the gain is +4.36, +3.25 and +2.70. All tables except the registered comparisons use them.
- **Three models are missing.** InternVL3-8B, Gemma-3-12B and Qwen3-VL-32B have not been run again. Their old records are in [`artifacts/superseded`](../artifacts/superseded) and no table uses them.
