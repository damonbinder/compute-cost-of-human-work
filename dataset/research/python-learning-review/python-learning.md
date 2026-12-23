# Learning to write short Python functions

This note defines the human endpoints for the five Python skill-acquisition rows and records the task inspection and learning evidence behind them. The hours charged for those rows are derived in [skill-acquisition human learning time](../skill-acquisition-human-time.md).

## Quantity being estimated

The human is an ordinary adult with adequate English reading, ordinary numeracy and routine computer use. The three Codex comparisons start with no programming knowledge. The Code Llama comparisons start with existing Python function-writing ability at the specified initial score; they do not charge for acquiring that initial ability.

The target is the original 164-problem HumanEval distribution, with one first submitted function per unseen problem. The learner receives the original function signature, docstring, examples and any supplied helper code, then writes a solution without generative-AI assistance or executing it before submission. Success requires passing the original tests. A learner can inspect and revise their own draft before submitting. The target is an aggregate rate, not the same individual correct answers as the model, mastery of all problems, or general professional software competence.

During learning, the person can read instruction and ordinary Python documentation, trace worked examples, execute and debug practice programs, and receive human or deterministic feedback. Practice uses other problems and variations, not memorized HumanEval answers. Active reading, implementation, unsuccessful attempts and error review are included. Breaks, elapsed calendar time, earlier learning and a separate final assessment are excluded. These different learning inputs justify `different_inputs_or_tools` relative to next-token corpus training. The assumed endpoint uses the same assessment; the existence of other assessments in contextual studies does not by itself justify `different_assessment`.

## Verified model endpoints

| Point | Starting model result | Ending result | Original locator |
|---|---:|---:|---|
| Codex 300M | Near zero | 13.17% | Chen et al., Table 1 and §3.4 |
| Codex 2.5B | Near zero | 21.36% | Chen et al., Table 1 and §3.4 |
| Codex 12B | Near zero | 28.81% | Chen et al., Table 1 and §3.4 |
| Code Llama 7B | Llama 2 7B: 12.2% | 33.5% | Rozière et al., Table 2 |
| Code Llama 34B | Llama 2 34B: 22.6% | 48.8% | Rozière et al., Table 2 |

The [Codex paper](https://arxiv.org/abs/2107.03374v2) reports single-sample pass@1; its selected temperature is 0.2. The near-zero starting result is the paper's GPT baseline characterization, not an invented exact zero at each size. The [original Code Llama paper](https://arxiv.org/abs/2308.12950v1) uses greedy decoding for Table 2 pass@1; its p. 6 table agrees with the later HTML version. The latter rows concern base Code Llama after code and long-context training, not Code Llama–Python or Instruct. These model scores define assumed human targets; they are not observations of humans after the proposed hours.

## What the tasks require

The complete prompt inventory was inspected, followed by the full prompt, canonical solution and tests of 29 tasks, listed in `assumptions.json` and extracted by `recompute.py`. Selection combines a spread through the numbered set with examples of particular prerequisite skills; it is not a randomly weighted estimate of task difficulty or human accuracy.

| Examples | Learning requirement relevant to the budget |
|---|---|
| 2, 35, 52 | Arithmetic or a basic built-in; translating strict versus non-strict conditions. |
| 8, 14, 24 | Accumulators, list construction, slices and loop boundaries. Empty input and equality cases matter. |
| 0, 20, 43 | Pair search and distinguishing two positions; a nested-loop solution is sufficient. |
| 72, 104, 112, 128, 136, 144 | Composing familiar operations while preserving all conditions, return types, signs and empty cases. |
| 1, 10, 63, 80, 96 | State tracking, repeated search, recurrence, windows and elementary number operations. |
| 32, 129 | More substantial algorithm selection. The lower targets do not require this entire tail. |

Short reference code is not a reliable measure of learning difficulty: task 115 compresses a word problem into a short expression, while task 120 contains an important zero-length exception. Task 79 benefits from knowing a built-in conversion. The relevant learning work is recognizing operations, translating specifications and checking boundaries, not reproducing the reference program's syntax. Original tests remain the endpoint; no stronger production-quality test suite is substituted.

## Learning evidence and its limits

**Beginner instruction can produce some independent code within a few hours.** [Prat et al. (2020)](https://www.nature.com/articles/s41598-020-60661-8), Methods and Results, studied 36 analyzed adults without programming experience after ten 45-minute Python sessions. The later Rock–Paper–Scissors task was partially decomposed, permitted execution, and received stepwise credit out of 51. Mean credit was 57%, with large individual variation. This supports a short initial foundation, but 57% is not a HumanEval pass rate. The assessment followed instruction; its time is not included in the learning exposure. The source does not establish which HumanEval endpoint is reached in 7.5 hours.

**Writing practice is a substantial component of an introductory course.** [Python Grids (2018)](https://link.springer.com/article/10.1186/s41039-018-0085-9), “Course context” and “Collected data,” reports a 46.6-hour sum of per-exercise median self-reported effort for students with no previous programming. The course covered procedural Python, lists, files and elementary objects, with mostly 1–100-line exercises across nine rounds. This is neither a median student's complete course time nor a recorded HumanEval learning duration. It checks the scale of practice allowances; lectures, reading and voluntary activities are not all included in that number.

**The available HumanEval student experiment does not supply a fresh-learning curve.** [Gardella et al. (2026)](https://juholeinonen.com/assets/pdf/gardella2026fast.pdf), §§3.1–3.3, recruited mostly students beyond CS1. Initial tasks used either a partner or AI; the later solo assessment repeated the same eight selected tasks. Its prior-study estimate of roughly 25 solo minutes for four selected tasks is task-performance context, not training time. The full text of the 2024 study it cites was not accessible, so its results are not used.

**The larger unaided control group is mainly experienced.** The original [RealHumanEval data](https://github.com/clinicalml/realhumaneval) at commit `29de154c63003532bc8c26437b509b7b3e481790` contains 243 participants, including 39 `nomodel` controls. Of those controls, 3 described themselves as beginning Python users, 22 intermediate and 14 advanced. Its 17 selected tasks mix HumanEval-related functions with editing and data manipulation. The [paper](https://arxiv.org/html/2404.02806v2) permits testing during the session and provides no accumulated learning hours. It cannot identify the five transitions here. The README's older participant count is not used. [StudentEval](https://arxiv.org/abs/2306.04556) assesses students prompting a model, not unaided code writing.

## Reproduction

`assumptions.json` contains the endpoint definitions, the inspected task IDs and the route budgets. `recompute.py` requires only Python's standard library. It checks the original 164-task file and the unaided-control count, extracts the inspected tasks and sums the route budgets. It does not execute source programs or estimate AI compute. `--source-dir` takes a directory holding the original HumanEval file and the RealHumanEval data; `--output-dir` must not already exist:

```sh
python3 research/python-learning-review/recompute.py --source-dir <source-dir> --config research/python-learning-review/assumptions.json --output-dir <new-output-dir>
```
