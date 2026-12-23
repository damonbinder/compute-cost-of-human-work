# Vals AI Terminal-Bench-Science board, November 2026

*Created 2026-11-25 17:40.*

## Summary

407 rows from the Vals AI Terminal-Bench-Science 0.1 board, updated
2026-11-19: 403 per-task rows across 35 board entries (34 model records) and 4
collection rows for entries Vals publishes only as averages. Vals now publishes
**per-task** tokens, cost and pass/fail for 42 of its 49 entries in the public
trajectory index the board page loads, with a downloadable trajectory per task.
So the new data matches the per-task recipe of
`research/terminal-bench-science/terminal-bench-science.md`, not the
collection-average recipe of `agen-tbsci-gpt6astra-valsai`. Each per-task row
is one task the model resolved, against that task's author expert estimate,
`match`. The 2,485 task-and-model cells the model did not resolve are not rows.

Compute rests on measured token counts for every row. 272 rows read their
cache reads and call count straight from the task's own trajectory; 131 solve
the cache split from the task's billed cost at prices fitted exactly to the
run's per-call costs (both described under Compute). Human time is the task
author's estimate, as on the official board's rows, so it is established on
every row. The four rows on `fireworks-ember-1` take their compute from the model
record described under Model records.

| Vals entry | model_id | Board accuracy (%) | Rows | Cache split from trajectory | Median counted tokens | Median attended context | Median FLOPs |
|---|---|---:|---:|---:|---:|---:|---:|
| openai/gpt-6-astra | gpt-6-astra | 62.857 | 43 | 43 | 231,008 | 71,481 | 2.13e+17 |
| openai/gpt-6.1-sol | gpt-6-1-sol | 52.857 | 37 | 37 | 272,560 | 69,902 | 1.14e+17 |
| anthropic/claude-sonnet-5-5 | claude-sonnet-5-5 | 47.143 | 33 | 33 | 1,161,455 | 200,000 | 5.45e+17 |
| anthropic/claude-opus-5-5 | claude-opus-5-5 | 47.143 | 33 | 1 | 1,088,014 | 200,000 | 6.03e+17 |
| google/gemini-4-argon | gemini-4-argon | 44.286 | 31 | 31 | 3,653,323 | 147,753 | 1.44e+18 |
| anthropic/claude-fable-5-1 | claude-fable-5-1 | 40.0 | 28 | 1 | 1,526,852 | 172,214 | 1.08e+18 |
| meta/muse-wonder-full | muse-wonder-full | 37.143 | 26 | 26 | 859,536 | 200,000 | 1.27e+18 |
| openai/gpt-6-sol | gpt-6-sol | 30.0 | 21 | 21 | 294,837 | 97,296 | 1.22e+17 |
| anthropic/claude-opus-5 | claude-opus-5-max | 27.143 | 19 | 1 | 708,764 | 200,000 | 4.54e+17 |
| meta/muse-wonder | muse-wonder | 22.857 | 16 | 16 | 728,967 | 200,000 | 4.14e+17 |
| openai/gpt-5.6-sol | gpt-5-6-sol | 20.0 | 14 | 14 | 209,830 | 85,879 | 1.11e+17 |
| anthropic/claude-fable-5 | claude-fable-5 | 15.714 | 11 | 11 | 592,524 | 156,014 | 4.78e+17 |
| alibaba/qwen3.8-max | qwen3.8-2.4t-a95b | 12.857 | 9 | 1 | 785,099 | 200,000 | 4.94e+17 |
| grok/grok-4.6 | grok-4-6 | 11.429 | 8 | 1 | 333,026 | 56,769 | 1.38e+17 |
| openai/gpt-5.6-terra | gpt-5-6-terra | 10.0 | 7 | 7 | 307,807 | 82,965 | 3.53e+16 |
| meta/muse_spark_1_3_max | muse-spark-1-3 | 10.0 | 7 | 1 | 433,425 | 133,271 | 2.04e+17 |
| grok/grok-4.7 | grok-4-7 | 10.0 | 7 | 7 | 1,687,840 | 124,050 | 1.18e+18 |
| google/gemini-3.8-flash | gemini-3-8-flash | 8.571 | 6 | 1 | 1,073,723 | 95,124 | 1.39e+17 |
| google/gemini-3.7-flash | gemini-3-7-flash | 7.143 | 5 | 1 | 2,888,005 | 72,656 | 2.69e+17 |
| anthropic/claude-sonnet-5 | claude-sonnet-5 | 5.714 | 4 | 1 | 858,058 | 200,000 | 5.65e+17 |
| fireworks/ember-1 | fireworks-ember-1 | 5.714 | 4 | 1 | 1,338,085 | 187,667 | 6.66e+17 |
| google/gemini-3.5-flash | gemini-3.5-flash | 5.714 | 4 | 1 | 525,190 | 75,400 | 6.42e+16 |
| google/gemini-3.6-flash | gemini-3-6-flash | 4.286 | 3 | 1 | 768,279 | 52,602 | 8.56e+16 |
| meta/muse_spark_1_3 | muse-spark-1-3 | 4.286 | 3 | 1 | 353,377 | 84,656 | 1.47e+17 |
| deepseek/deepseek-v4-flash-0731 | deepseek-v4-flash-0731 | 4.286 | 3 | 1 | 294,151 | 147,076 | 3.25e+16 |
| deepseek/deepseek-v4-pro-0813 | deepseek-v4-pro-0813 | 4.286 | 3 | 1 | 376,309 | 103,073 | 9.19e+16 |
| xiaomi/mimo-v2.6-flash | mimo-v2-6-flash | 4.286 | 3 | 1 | 622,240 | 115,532 | 4.93e+16 |
| anthropic/claude-opus-4-8 | claude-opus-4-8 | 4.286 | 3 | 1 | 599,422 | 167,245 | 3.95e+17 |
| openai/gpt-6-luna | gpt-6-luna | 4.286 | 3 | 3 | 348,557 | 111,224 | 2.04e+16 |
| xiaomi/mimo-v2.6-pro | mimo-v2-6-pro | 2.857 | 2 | 1 | 747,358 | 135,519 | 1.45e+17 |
| stepfun/step-5-preview | step-5-preview | 2.857 | 2 | 1 | 787,698 | 200,000 | 2.21e+17 |
| zai/glm-5.3-flash | glm-5.3-flash | 2.857 | 2 | 1 | 742,756 | 130,067 | 9.81e+16 |
| google/gemini-3.1-pro-preview | gemini-3.1-pro-preview | 1.429 | 1 | 1 | 1,141,256 | 35,934 | 2.62e+17 |
| kimi/kimi-k3 | kimi-k3 | 1.429 | 1 | 1 | 343,721 | 118,784 | 1.32e+17 |
| reflection/Beam-1.0 | beam-1-0 | 1.429 | 1 | 1 | 247,867 | 51,704 | 1.42e+16 |

The board re-graded 23 entries on 2026-12-21 without new runs, raising their accuracy by one to seven tasks of 70. The accuracies in this note are the 2026-11-19 figures; the rows quote the re-graded ones, listed in `../vals-tbscience-2026-12/vals-tbscience-2026-12.md#board-changes`. The Muse Spark 1.3, Muse Wonder and Muse Wonder Full rows were recomputed on 2026-12-22 at 42B, 84B and 280B active (`../model-priors/december-2026.md#muse-spark-1-3` and `#muse-wonder-full`), and the median FLOPs above are at those sizes.

The 403 per-task rows cover 54 of the 70 tasks. Their expert estimates run
from 1.6 h to 600 h with a median of 8.5 h. Over the 399 rows with compute
the median is 1.07e13 FLOPs per human-second and 205 sit above 1e13.

Reproduced by, from the repository root:

```
python3 dataset/research/vals-tbscience-2026-11/extract_board.py \
    --view <saved benchmark_view_terminal_bench_science.JZd2cn_t.json> \
    --trajectories <saved public_trajectories.D5nJVP1w.json> \
    --traj-dir <folders of saved trajectory.json.gz artifacts> \
    --out dataset/research/vals-tbscience-2026-11
python3 dataset/research/vals-tbscience-2026-11/extract_model_metadata.py \
    --constants <saved constants.Cbeji6oy.js> --out dataset/research/vals-tbscience-2026-11
python3 dataset/research/vals-tbscience-2026-11/propose_models.py \
    --models dataset/models.csv \
    --meta dataset/research/vals-tbscience-2026-11/vals-model-metadata.csv \
    --out <proposed models CSV>
python3 dataset/research/vals-tbscience-2026-11/build_rows.py \
    --models dataset/models.csv \
    --candidate-models dataset/models.csv \
    --meta <Terminal-Bench-Science task metadata CSV> \
    --points <points.csv, first 42 columns> \
    --descriptions dataset/research/vals-tbscience-2026-11/new-task-descriptions.csv \
    --out <output dir>
```

The first two steps transcribe the public files into the four input tables in
this folder (`board-overall.csv`, `task-records.csv`, `billed-prices.csv`,
`vals-model-metadata.csv`). The raw downloads are not kept. Every trajectory used is
identified by the sha256 in `task-records.csv` and can be fetched again from the URL
the public index gives. `build_rows.py` also writes `vals-tbscience-2026-11-calculations.csv`
and `vals-tbscience-2026-11-reconciliation.csv` to its output directory.

<a id="what-the-board-publishes"></a>

## What the board publishes

The board page loads three public data files. `benchmark_view_terminal_bench_science.JZd2cn_t.json`
carries, for each of the 49 entries, accuracy over the 70 tasks with its
standard error, `cost_per_test`, `latency`, the run's total `input_tokens`
(gross, including cache reads), `output_tokens` (including reasoning),
`cache_read_tokens` and `cache_write_tokens`, and `turn_metrics.avg_turns`.
Its metadata names the harness, **Mini-SWE-agent**, for every entry. The
September board behind `agen-tbsci-gpt6astra-valsai` ran Terminus 2, so the whole
board has been rerun in a different harness. GPT-6 Astra's figures moved from 65.71%
at $15.80 per task to 62.86% at $20.80.

`public_trajectories.D5nJVP1w.json` carries, for 42 of the 49 entries, one
record per task with `pass_percentage` (0 or 100: one graded run per task),
`input_tokens`, `output_tokens`, `cost`, `latency`, and a link to a sanitized
ATIF trajectory. It covers 69 of the 70 tasks (`inverse-lithography` is
missing) and 64 to 69 of them per entry. Summed over its tasks it reproduces
each entry's board-level tokens, cost and accuracy to within the one or two
missing tasks, so it is the same run.

Each trajectory's `final_metrics` gives `total_prompt_tokens` (equal to the
index's `input_tokens` on every one checked), `total_cached_tokens` and
`total_completion_tokens`, and each agent step gives its own `prompt_tokens`,
`cached_tokens`, `cache_write_tokens`, `completion_tokens` and `cost_usd`.

Three entries disagree between the board and the index: the board credits
Claude Haiku 5.5 with 10.0%, GLM-5.3 with 5.71% and HY4 Preview with 1.43%,
while the index marks none of their tasks resolved. Nothing in the public data
says which tasks those were, so they have no rows.

The seven entries without an index record are GPT-6.2 Astra, GPT-6.2 Sol,
Claude Fable 5.2, Gemini 4 Neon (run under the key `google/cobalt-c-high-1p00`,
which Vals's own model table maps to the `gemini-4-neon` slug), Kimi K3.1 Pro,
Inkling 2 Small and Inkling Mini 1117.

<a id="compute"></a>

## Compute

The counted quantity is fresh input plus cache writes plus output,
`input_tokens - cache reads + output_tokens`, with
`tokens_accounting = input_cache_creation_output`. The index gives
`input_tokens` and `output_tokens` per task but not the cache reads, which are
96% to 99.9% of the input, so the split decides the row.

**Where the trajectory was downloaded, the cache reads are its own count.**
That is 272 of the 403 rows: every resolved task of GPT-6 Astra, GPT-6 Sol,
GPT-6.1 Sol, GPT-6 Luna, GPT-5.6 Sol, GPT-5.6 Terra, Claude Sonnet 5.5,
Claude Fable 5, Grok 4.7, Gemini 3.1 Pro, Gemini 4 Argon, Muse Wonder and Muse
Wonder Full, plus one sampled task on each other entry.

**Elsewhere the split is solved from the task's billed cost.** One smallest
resolved trajectory per entry was used to fit the run's price vector to its
per-call `cost_usd` by least squares on fresh, cache-write, cache-read and
output tokens. Every fit reproduces every call to a relative error below
3e-15, so these are the rates Vals was billed, recorded in
`billed-prices.csv`. With those rates the task's cost fixes its cache reads:

```
cost = p_N * N + p_C * (input - N) + p_O * output,    N = fresh input + cache writes
```

where `p_N` blends the fresh and cache-write rates at the run's own board-level
mix. On 30 of the 31 sampled trajectories the solve returns the trajectory's own
non-cached count to within 0.3%; the exception is Claude Sonnet 5.5, below.

**The solve fails where billing is tiered by context length, so those entries
were downloaded instead.** Summing the solved non-cached input over all of an
entry's tasks and comparing with the board's own total
(`vals-tbscience-2026-11-reconciliation.csv`) agrees to within 6% on every
entry the rows use the solve for. It overshoots by 1.4x to 4.2x on all six
OpenAI entries, Grok 4.7, Gemini 3.1 Pro and Claude Sonnet 5.5, and falls 20%
short on Fable 5. The cause is long-context pricing: those providers bill
calls above a context threshold at higher rates, which a single price vector
cannot represent. Every resolved task on those ten entries therefore reads
its split from its own trajectory. The 272 files downloaded are all resolved
tasks, so each feeds a row.

**Claude Sonnet 5.5's index cost differs from its trajectory cost.** On all
33 resolved tasks the index `cost` is 55% to 79% of the trajectory's summed
per-call `cost_usd`. The index matches the board's `cost_per_test`, so the rows
carry the board's figure as `reported`; tokens are unaffected.

**FLOPs.** `compute_flops = flops_per_token · P · (1 + attention_ratio)` on the
row's model record, the standard `params_tokens` recipe with the attention term
of `research/attention-correction.md`. `compute_evidence = derived_assumed_inputs`
throughout, because every model carries an estimated parameter count or an
estimated attention shape.

**The attended context comes from call counts, not the 2,800 constant.** On a
trajectory row it is the task's cache reads over its own number of model calls,
the mean cached prefix per call. On a solved row the call count is the task's
counted tokens over the run's own counted tokens per call,
`P_run / (70 × avg_turns)` from the board, so the context is
`(C / P) × P_run / (70 × avg_turns)`. That cadence runs from 1,081 to 77,938
counted tokens per call across the entries, against the 2,800 the official
board's rows assume, which is why this board's contexts sit higher. Both are
held at the 200,000 cap and at half the counted tokens. Because the context
rests on the run's own call counts rather than the cache-implied constant,
`compute_flops_low` and `compute_flops_high` carry only the parameter range.

**One graded run per task.** `compute_statistic = mean` over the one resolved
attempt, `compute_subset = successful`, `ai_attempts = 1`. A row is the
compute of that success, not the expected compute of reaching one.

**Cost.** `ai_cost_usd` is the index's per-task `cost`, `reported`, dated by
the run's first trajectory timestamp. Beam 1.0 has no cost and takes
`not_available`.

<a id="human-time"></a>

## Human time

Every per-task row's `human_time` is the task's own
`expert_time_estimate_hours` × 3,600 from the repository at commit
`ff55a1b0810a5cc2ebac3ebb007cbe6a26aa2e3b`, as on the official board's rows:
author estimates, `source_estimate`, `point_estimate`, `human_skill = expert`.
The collection rows take the 70-task mean, 22.187 h or 79,873.71 s, as
`agen-tbsci-gpt6astra-valsai` does. Vals does not say which repository commit
it ran; the 69 task names in its index all match the 70 at that commit.

Existing `task_id` values and descriptions are reused for the 50 tasks already
in the dataset. Four tasks appear for the first time (`dapi-he-alignment`,
`ont-tn-qc`, `supraglacial-lake-classification`, `xrd-multiphase-qpa`); their
one-sentence descriptions, written by hand from the task files, are in
`new-task-descriptions.csv`.

<a id="collection-rows"></a>

## Collection rows

The seven entries without per-task records give one collection row each where
the resolution rate clears the half-of-human guide:

| point_id | Model | Accuracy (%) | Counted tokens per task | Attended context | compute_flops | ai_cost_usd |
|---|---|---:|---:|---:|---:|---:|
| agen-tbsci-collection-valsgpt62astra | gpt-6-2-astra | 71.43 | 281,153 | 136,717 | 3.384e17 | 11.08 |
| agen-tbsci-collection-valsgem4neon | gemini-4-neon | 62.86 | 1,758,107 | 200,000 | 6.397e17 | 13.74 |
| agen-tbsci-collection-valsgpt62sol | gpt-6-2-sol | 58.57 | 293,752 | 129,576 | 1.730e17 | 2.53 |
| agen-tbsci-collection-valsfable52 | claude-fable-5-2 | 55.71 | 730,156 | 200,000 | 5.101e17 | 23.14 |

Tokens are the board's measured run totals over 70, input less cache reads
plus output; the attended context is cache reads over the board's turn count.
All four are `below` on the 0.85 match band against the completion baseline,
with `different_attempt_selection` as on the existing row. Kimi K3.1 Pro at
31.43% (3.3 standard errors under the guide) and the two Inkling entries at
2.86% and 0% are withheld.

On the board re-graded 2026-12-21 the four rows read GPT-6.2 Astra 81.43% (SE 4.68 pp), Gemini 4 Neon 68.57% (5.59), GPT-6.2 Sol 67.14% (5.65) and Claude Fable 5.2 60.00% (5.90), and Kimi K3.1 Pro 34.29%, still withheld; the labels are unchanged. GPT-6.2 Astra is now within one standard error of the 85% match edge.

<a id="model-records"></a>

## Model records

The rows' compute uses the model records in `models.csv` derived in
`research/model-priors/autumn-2026.md`, and the tables above carry the figures on those
records. Three records are reused under a different Vals name: `qwen3.8-max`
is `qwen3.8-2.4t-a95b` (Epoch records Qwen3.8-Max as the 2.4T-total, 95B-active
release, `research/model-priors/estimate-survey.md`), `muse_spark_1_3_max` is
`muse-spark-1-3` at max effort, and Claude Opus 5 at max effort takes
`claude-opus-5-max`, as on the official board's rows.

**Fireworks Ember-1.** Fireworks discloses nothing and has no earlier model in the
registry to anchor a price ratio. Its record takes Kimi K3's 104B active, since Fireworks
describes Ember-1 as built on Kimi K3
(`research/model-priors/autumn-2026.md#fireworks-ember-1`).

<a id="relation-to-existing-rows"></a>

## Relation to existing rows

`agen-tbsci-gpt6astra-valsai` is the September run of this board under
Terminus 2, which the board no longer shows. The new GPT-6 Astra rows are a
different run (Mini-SWE-agent) of the same model on the same tasks, and the old
collection row stays beside the 43 per-task rows on the same model.

These rows and the official board's 157 share `task_id` values and differ in
operator, harness and trial count, as the 2.1 boards already do in the dataset.
