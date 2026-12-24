# Data

This repository contains no logs of people. For `rapport run` and `rapport fit`, download the public datasets yourself and follow their terms. PersonalAlign asks its users to protect the privacy of the people in the logs.

## AndroidIntent

Two parts are needed:

| | Source | What is used |
| --- | --- | --- |
| **PersonalAlign** | [github.com/JiuTian-VL/PersonalAlign](https://github.com/JiuTian-VL/PersonalAlign) ([paper](https://arxiv.org/abs/2601.09636)) | test episodes, logs of the users, prompts of the agent |
| **FingerTip-20K** | [Kaggle](https://www.kaggle.com/datasets/qinglongyang/fingertip-20k) ([paper](https://arxiv.org/abs/2507.21071)) | screenshots and recorded actions |

```
data/
├── PersonalAlign/                      a clone of the repository
│   ├── data/personal_execution/        personal_execution.json, personal_samples.json
│   ├── samples/                        total.csv, desktop.jpg
│   └── src/eval_execution/prompt.py
└── FingerTip-20K/
    └── <user>/<user>/<time>/           action.jsonl, Screenshots_<time>/
```

The loader ([`androidintent.py`](../src/rapport/bench/androidintent.py)) turns this into one timeline per person:

| Split | Episodes | Used for |
| --- | ---: | --- |
| history | 13,975 | the memory at the start |
| validation | 1,553 | the ranker, all thresholds, every design choice |
| test | 775 | the results |

- 82 people, 7,915 steps in the test split. History and validation are the first 80% of a person's log, without test episodes and without episodes that have no screenshots. The last tenth of them is the validation split.
- The first step of every episode starts on the home screen and opens an app.
- Requests of the validation split do not name the app. The loader removes the name; the test requests come without it.

### Rewritten requests

In the recorded runs, a local language model (Qwen3-VL-32B) had rewritten most finished requests before they entered the memory, and had added short notes on preferences. Of the 15,528 episodes in history and validation, 2,716 kept the user's words, and 189 of the 775 in the test split. The rewritten texts come from the logs of real people, so they are not included here. Without them the memory holds the original requests, and results will differ a little.

To use your own, pass `--rewrites FILE` with one JSON object per line:

```json
{"id": "<user>_<time>", "request": "cleaned wording", "note": "short preference, may be empty"}
```

## ISTAS

[github.com/aliannejadi/istas](https://github.com/aliannejadi/istas) holds mobile searches in English, each with the app it was typed into. Only `istas.json` is needed.

- People with at least 20 searches are kept: 76 people, 5,521 searches.
- In time order, the first 50% of a person's searches are the history, the next 20% the validation split and the last 30% the test split (1,658 searches).
- An answer is right only if it is the same app. Spelling variants are merged with a fixed list in [`istas.py`](../src/rapport/bench/istas.py).
- There is no place, so features that use it are constant. There are no screenshots; the agent sees the home screen of PersonalAlign.

## What `artifacts/` holds

The outcomes of 2,138 runs as numbers: per episode whether the method asked, whether the first app was right, whether a rule matched, and how many tokens it used. People and episodes are running numbers. There are no requests, app names, places or dates. Runs that are no longer used are in [`superseded`](../artifacts/superseded). [`records.py`](../src/rapport/reproduce/records.py) reads them.

The week of `rapport demo` is made up. Only its first request comes from AndroidIntent: it is the translated example of the paper.
