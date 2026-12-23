# Frontier language models driving robot arms, autumn 2026

Fourteen rows from two sources. Thirteen come from Agent as Policy
([Jia et al. (2026)](https://arxiv.org/html/2609.12541v4), v4 of 2026-11-18): a
coding agent (Codex or Claude Code) drives a real I2RT YAM arm by writing and
running its own Python against a robot command-line interface. One is a
collection row from [AA-Robotics v0.1](https://artificialanalysis.ai/articles/aa-robotics)
(Artificial Analysis, 2026-10-14).

The authors' public repository,
[agent-as-policy-2026/agent-as-policy](https://github.com/agent-as-policy-2026/agent-as-policy),
logs every trial with its duration, its token counters split into fresh input,
cached input and output, and the human verdict, and its metrics tables add the
per-trial request count. Their
[Hugging Face dataset](https://huggingface.co/datasets/Agent-as-Policy/agent-as-policy)
holds the human demonstration videos the agent was given, which supply measured
human times for the two assembly tasks.

The arithmetic is `research/robots-2026-autumn/robots_calc.py`, reading the
per-trial table `research/robots-2026-autumn/agp_trials.csv` (transcribed from
the repository's `agp/paper_runs/*/results.csv`, `table1_metrics.csv`,
`table2_metrics.csv` and `snapshots/b01/labels.csv`, source per row) and the
output of `research/robots-2026-autumn/demo_activity.py`.

## Rows

| point_id | Model | Success | Human s | FLOPs | Label |
|---|---|---|---:|---:|---|
| robo-agp-pyramid-gpt6astra-high | GPT-6 Astra high | 10/10 | 22.9 | 2.04e17 | match |
| robo-agp-two-towers-gpt6astra-high | GPT-6 Astra high | 10/10 | 19.6 | 1.54e17 | match |
| robo-agp-six-tower-gpt6astra-high | GPT-6 Astra high | 9/10 | 19.6 | 3.34e17 | match |
| robo-agp-dice-gpt6astra-high | GPT-6 Astra high | 10/10 | 22.2 | 3.91e17 | match |
| robo-agp-throw-gpt6astra-high | GPT-6 Astra high | 9/10 | 4 | 1.81e17 | match |
| robo-agp-four-pair-assembly-gpt6astra-high | GPT-6 Astra high | 8/10 | 24.9 | 4.82e17 | below |
| robo-agp-two-pair-assembly-gpt6astra-low | GPT-6 Astra low | 5/5 | 11.1 | 7.38e16 | match |
| robo-agp-two-pair-assembly-gpt6astra-medium | GPT-6 Astra medium | 5/5 | 11.1 | 7.30e16 | match |
| robo-agp-two-pair-assembly-gpt6astra-high | GPT-6 Astra high | 5/5 | 11.1 | 7.70e16 | match |
| robo-agp-two-pair-assembly-gpt56sol-high | GPT-5.6 Sol high | 5/5 | 11.1 | 1.02e17 | match |
| robo-agp-two-pair-assembly-opus5-high | Claude Opus 5 high | 5/5 | 11.1 | 1.17e17 | match |
| robo-agp-two-pair-assembly-fable51-high | Claude Fable 5.1 high | 3/5 | 11.1 | 2.20e17 | below |
| robo-agp-pyramid-gpt56sol-high | GPT-5.6 Sol high | 7/10 | 22.9 | 2.70e17 | below |
| robo-aa-robotics-v01-collection-gpt6astra | GPT-6 Astra high | 69.4/100 | 20 | 2.98e17 | below |

<a id="compute"></a>

## Compute

### What the counters are

The paper's Table 1 caption says tokens "count input and output usage, including
reasoning tokens and retries", and the repository's metrics scripts say how:
`agp/tools/paper_table2_metrics.py` sums the per-request `token_count` events of
each Codex rollout, where OpenAI's `input_tokens` includes the cached part, and
for Claude Code takes `result.modelUsage`, which covers every model in the
session including Claude Code's Haiku helper calls. The repository's per-trial
`results.csv` files give fresh input, cached input and output for every trial
with a token record. So every row has its own cached-against-uncached split, and
nothing about caching needs to be assumed. The paper's means reproduce from these
files: the pyramid's ten trials give 9.24M tokens and $11.69, the two-pair Astra
high cell 3.30M and $4.47, Opus 5 12.40M, Fable 5.1 9.27M.

Processed positions per trial are fresh input plus output, with cache reads
excluded, as on the dataset's other Astra rows (`input_cache_creation_output`).
For the Codex runs that is `input − cached + output`. The `table2_metrics.csv`
Claude rows fold cache reads and cache writes into `tokens_input`, so the same
formula gives fresh input plus cache writes plus output. The Fable 5.1 rows come
from `results.csv`, whose Claude `tokens_input` already excludes cache reads, so
there positions are `tokens_input + output`.

Images are inside the input counters at billed units. The dataset's Portal row
converts Astra's billed image units to patch positions at 1.2 units per patch.
The agent's image views are not logged in the released Codex event stream, so
that conversion cannot be done here, and the rows count billed units as
positions. The bias is one-sided and at most a sixth of the image share of fresh
input.

### Failed attempts

The rows follow the Physical Intelligence rows: compute is the total over every
trial of a cell, failures included, divided by the successes
(`total_per_completed_sample`, `compute_subset = all`). Three departures:

- **Four-pair assembly.** Trials 03 and 05 timed out at 5,411 s with no token
  record; the released event streams end in reconnection errors with no usage
  line. Each is charged the cell's own fresh-input, cached and output tokens per
  session-second over the eight logged trials, times 5,411 s. Their released event streams
  are about twice the length of trial 01's, which logged 12.8M tokens, so the
  estimate is not out of line.
- **Throwing.** The paper reports 9/10. The repository's `throw_tools1/results.csv`
  marks all ten successful, two of them after operator review, and the batch
  postdates the b01 label freeze. The paper's count is used, which charges the
  ten logged trials to nine successes.
- **Fable 5.1.** The paper reports 3/5. The fifth trial is an unreleased session
  without a `results.csv` row, so compute is the four logged trials over three
  successes, which understates per-success compute by roughly a quarter.

GPT-5.6 Sol on the pyramid (paper Appendix C, Table 8) publishes only means over
its seven successful sessions: 18.86M tokens and $9.22. Its cached share,
0.9735, and its per-call context are transferred from the same model's five
two-pair trials in the same Codex harness. That row is a mean over successful
sessions, `compute_subset = successful`.

### Attended context

Where `table1_metrics.csv` or `table2_metrics.csv` gives the trial's request
count, the trial's context is its gross input over its requests: the mean prompt
a request carried, which is the first tier in
`research/attention-correction.md#mean-attended-context`. That covers the
pyramid, the two towers, the six-block tower's first five trials, the first two
dice trials, and every Codex two-pair trial. The others take the run's own
cache-implied mean prefix, `cached / processed × 2,800`, held at half the
processed count where it exceeds it. On the trials that have both, the two agree
to within about a fifth: pyramid trial 01 has 65,449 tokens per request against a
cache-implied 68,517 after the half-count hold. A row's context is the trials'
contexts weighted by their processed positions. The Claude rows have no request
counts and take the cache-implied tier throughout.

The compute range follows `research/compute-range/compute-range.md`: each end
reruns every trial at the model's `active_parameters_low` or `_high` with the
attention shape the estimated-shape rule gives there, and the trials on the
cache-implied tier, below the half-count hold, also take the 1,976 and 19,088
new-tokens-per-call ends.

### Cost

`ai_cost_usd` is per completed task on the same statistic as the FLOPs. It is
`reported` where the repository's metrics tables give every trial's
standard-rate cost (pyramid, two towers, the two-pair Codex and Opus cells; the
pyramid ran on the fast tier, which billed twice this) and `list_price` from the
counters at $10 / $1 / $50 per million otherwise. Fable 5.1 is `not_available`:
its cache writes are not split out and the fifth trial is missing.

<a id="human-time"></a>

## Human time

### Measured: the two assembly tasks

The agent was given a video of a person doing each assembly task by hand, and
those videos are in the Hugging Face dataset under `reference/`. The robot's
joint log recorded during the two-pair and towel demonstrations is flat, so the
arm only held the camera and the person worked with their own hand. A contact
sheet of each video shows one hand picking up each blue part and seating it on
its white counterpart.

`demo_activity.py` decodes each video at 64×36 grayscale, smooths the
frame-to-frame difference over half a second, and takes the active span from the
first to the last frame above a quarter of the way from the quiet level to the
busy level. The span moves by under 0.3 s between thresholds of 0.15 and 0.40.

| Task | Recording s | Active s |
|---|---:|---:|
| Two-pair assembly (`reference/20260910_v3_twopairs/demo_top.mp4`) | 13.93 | 11.07 |
| Four-pair assembly (`reference/20260907_assembly/demo_wrist.mp4`) | 56.47 | 24.87 |
| Towel, sequential (held) | 20.80 | 16.07 |
| Towel, simultaneous (held) | 22.47 | 17.13 |

The four-pair video is still for its first 20 s and its last 12 s. These are one
attempt by one person who set up the task and knew the pairings, so the rows are
one timed attempt with no range. The agent had to infer the pairings
from the video; `different_inputs_or_tools` covers that along with the gripper.

### Estimated: blocks, dice, throwing

No source times a person on these. The block rows follow
`research/openvla/openvla.md`: a placement is the reach and the transport
measured by [Choi et al. (2023)](https://www.frontiersin.org/journals/neurology/articles/10.3389/fneur.2023.1225425/full),
Table 2, 1.00 s and 1.32 s for healthy adults moving a glass 30 cm, plus an
allowance to align the cube flush and let go. A reading of the goal photo is
added. The donor is Choi et al.'s 60 timed attempts.

| Task | Goal photo s | Placements | Per placement s | Human s |
|---|---:|---:|---:|---:|
| Pyramid, central | 3 | 6 | 2.32 + 1.0 | 22.9 |
| Pyramid, low | 2 | 5 | 2.32 + 0.5 | 16.1 |
| Pyramid, high | 5 | 6 | 5.53 | 38.2 |
| Two towers, central | 3 | 5 | 2.32 + 1.0 | 19.6 |
| Two towers, low | 2 | 4 | 2.32 + 0.5 | 13.3 |
| Two towers, high | 5 | 6 | 5.53 | 38.2 |
| Six-block tower, central | 3 | 5 | 2.32 + 1.0 | 19.6 |
| Six-block tower, low | 2 | 5 | 2.32 + 0.5 | 16.1 |
| Six-block tower, high | 5 | 5 | 5.53 | 32.7 |

The cubes start scattered, and where the structure stands is the builder's
choice. A pyramid needs every cube placed, since the bottom row must be lined up
flush. Two towers of three need four moves if each base stays where it lies and
five if the towers stand side by side touching, as the central assumes. A
six-high tower needs five. The high end uses the measured pace of the two-pair
demonstration, 11.07 s for two pick-and-insert moves, as a per-placement time.
An insertion is harder than setting a cube down, so that is a high bound.

The dice and throwing rows are judgments, because turning a die to
a given face in the fingers and tossing a toy have no measured donor here.

- **Dice.** The paper's protocol balances distinct initial and target faces, so
  all six dice need turning. Each is a 1.0 s reach, a turn in the fingers to the
  target face, 1.5 s (0.8 to 3.0), and a 0.7 s set-down (0.5 to 1.0). Adding the
  3 s goal photo (2 to 5) gives 22.2 s, 15.8 s low and 35 s high.
- **Throwing.** The person picks up the toy, 1.5 s, squares up to the bowl,
  1.0 s, and tosses it underhand, 1.5 s, for 4 s. The low is 3 s. The high is
  8 s, which covers one miss, retrieving the toy and a second toss. The robot's
  prompt (`agp/PROMPT_throw_left.md`) requires a single-joint swing with a timed
  release and a rising-then-falling arc, which a person does not face, so the row
  also carries `different_task`.

### Cross-check

AA-Robotics reports a "human average of 20 seconds" over its eight tabletop
tasks, which are of the same kind. The estimates here sit at 4 to 25 s.

## Performance labels

A person is assumed to complete each task reliably. On the dataset's practice,
where the π0.6 family puts 85.5% and above at `match`, 62.5% to 74% at `below`,
and withholds ACT's 2/5 shrimp task and π0.6's 15% box task, the labels are:
10/10 and 9/10 are `match`, and 8/10 (four-pair assembly), 7/10 (Sol pyramid) and
3/5 (Fable two-pair) are `below`. The 8/10 is the borderline case. Both of its
failures were time-outs, and a person assembling four parts with about a
millimeter of clearance would not fail one in five, so it is `below`.

## Carried-over helpers

The main block, dice, throwing and assembly batches each inherited one to four
small helper scripts (`tools_inherited`, for example a 25-line camera-ray
geometry script) written in earlier sessions of the same task. Their compute is
not in the rows; they are minor.

<a id="aa-robotics"></a>

## AA-Robotics v0.1

The page gives per-task scores but no tokens, no per-task cost or time, and no
attempt count. It states an average of $16.36 and about 30 minutes per task for
GPT-6 Astra (high effort, in Codex), and "a human average of 20 seconds" with no
method. A per-collection average makes one row for the collection at its mean
human time, which is AA's own estimate, and AA's 69.4 average score makes the
row `below`.

The $16.36 is converted to FLOPs at 1.82e16 FLOP per list-price dollar: total
FLOPs over total list-price cost across all 63 logged GPT-6 Astra high zero-shot
trials above. That donor is the same model in the same harness on a robot arm
through a command-line interface. AA's statement that "70% of the spend goes on
context", made for all models together, would put 30% of the dollars on output
and give 3.08e17 instead of 2.98e17. The donor spends about 94% on input, so the
two readings differ in mix but land within 4%.
