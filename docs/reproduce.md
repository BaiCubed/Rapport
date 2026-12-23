# Reproduce the paper

There are two ways. The first takes seconds and needs no GPU.

## From the recorded outcomes

```bash
pip install -e .
rapport reproduce                    # every table
rapport reproduce --list             # their names
rapport reproduce main evolution     # only these two
rapport reproduce --markdown         # the page docs/results.md
python assets/src/draw.py            # the pictures of the README; needs pip install -e ".[figures]"
```

Every number is computed from `artifacts/`: success, ask rates, intervals and tests. The tests in `tests/test_paper.py` compare them with the paper.

## From scratch

You need the [datasets](data.md) and a GPU for [vLLM](https://github.com/vllm-project/vllm).

```bash
pip install -e ".[bench]"

rapport run rapport@30 rapport@40 self-ask p-true@30 personal-rag \
    --personalalign data/PersonalAlign --fingertip data/FingerTip-20K --out runs/qwen3-vl-4b

rapport report runs/qwen3-vl-4b
```

A run can be stopped and started again; finished methods are kept. For another model, add `--model` and `--ranker`:

```bash
rapport run rapport@30 self-ask --model Qwen/Qwen3-VL-8B-Instruct --ranker qwen3-vl-8b ...
```

For ISTAS, replace `--fingertip …` by `--istas data/istas.json` and train the ranker on its validation split first:

```bash
rapport fit --istas data/istas.json --personalalign data/PersonalAlign --out runs/istas/ranker.json
rapport run rapport@30 personal-rag --istas data/istas.json --personalalign data/PersonalAlign \
    --ranker runs/istas/ranker.json --out runs/istas/qwen3-vl-4b
```

### Names of methods

`[cold<n>/]method[.variant][@budget]`, for example `rapport@30`, `cold3/rapport.frozen@40`, `self-ask`.

| Kind | Methods |
| --- | --- |
| **Ours** | `rapport` |
| **Never ask** | `agent` · `personal-rag` · `generative-agents` · `user-profile` · `memorybank` |
| **Ask, with a budget** | `confidence` · `verbalized` · `p-true` · `semantic-entropy` · `knowno` (error level instead of a budget: `knowno@e10`) |
| **Ask, without a budget** | `self-ask` · `clam` · `procot` · `two-path` · `random` · `always-ask` |
| **Setting** | `cold3/`, `cold10/` …: the person starts with the last 3, 10 … episodes |

| Variant | What changes |
| --- | --- |
| `frozen` | nothing is kept: no rules, no new episodes |
| `no-growth` | answers become rules, new episodes do not join the memory |
| `no-rules` | new episodes join the memory, answers do not become rules |
| `answers-in-memory` | only answered episodes join the memory, no rules |
| `only-show`, `only-mute` | a rule is only shown to the agent, or only stops the question |
| `cold-budget` | the budget is calibrated on histories as short as this person's |
| `fixed-memory` | new episodes do not join the memory, for methods without rules |
| `shared-memory` | the method also searches by meaning, like Rapport; the baselines search by words only |
| `never-ask` | the trigger only gives its score, to set thresholds on the validation split |

`--wrong 0.2` and `--unanswered 0.2` make the simulated user err or stay silent.

### Only as records

InquireMobile, VeriOS, HIM-Agent, Mobile-Agent-E and Agent Workflow Memory were run from the authors' prompts or from ports of their code. Their outcomes are in `artifacts/`, their code is not here. The same holds for side experiments such as Rapport+, the LLM arbiter and the runs with other settings.

## A new run will not give identical numbers

- **What carried over.** In the recorded test runs on AndroidIntent, finished episodes did not join the memory; only the answers carried over, for all methods alike. `rapport run --answers-only` does the same. Without the switch, finished episodes join as described in the paper.
- **Wording of past requests.** Most were [rewritten](data.md#rewritten-requests) in the recorded runs.
- **Examples in the prompt.** The recorded runs used three format examples from the prompt of another paper. Here are three neutral ones of our own; `--examples FILE` replaces them.
- **Software.** The recorded runs used Python 3.10, vLLM 0.31.0, PyTorch 2.13.0, Transformers 5.17.0 and Sentence Transformers 6.3.0 on NVIDIA A40 GPUs.

The code was tidied up for this release. We replayed the recorded model outputs through it: prompts, screenshots, features, questions and results are the same as before. The vLLM part itself was not run again after that.
