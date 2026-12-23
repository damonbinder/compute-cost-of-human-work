# Terminal-Bench 4.1

## Summary

1,124 rows, all per-task: one for each task-and-run pair where the run resolved the
task in at least three of its five repeats under the 4.1 verifiers, across 59 of the
66 tasks and 38 runs. The runs are the 4.1 leaderboard's entries for models released
September to November 2026 that are not already in the dataset as 4.0 runs, with
GPT-6 Astra at five reasoning efforts and Fable 5.1 at four new ones. Each row carries
the task author's own expert estimate as `human_time`, 0.75 h to 60 h, and the run's
own per-trial token counts as compute, on the model records in `models.csv`
(`research/model-priors/autumn-2026.md`). 666 rows are `match` and 458 `below`.
GitHub Copilot Fusion's 50 qualifying cells
carry no row, because its model record is `not_applicable`: the product routes across
models. Nemotron 3.5 Super VL has a record but no row, having resolved one trial in
330.

Terminal-Bench 4.1 is 4.0's 66 tasks, instructions, agent clock and human estimates,
with hardened verifiers, so the rows reuse the 4.0 `task_id`s. The 4.0 board's saved
trials were regraded under 4.1, which changes the resolved count on 20 cells of the
existing 4.0 rows; those changes are listed below.

Everything below is reproduced by

```
python3 dataset/research/terminal-bench-4-1/build_rows.py \
    --sources <source extracts> \
    --tb40-trials <4.0 Hub trial records CSV> \
    --out <output dir>
```

which reads the source extracts listed under "Sources", the run manifest
`runs.csv` beside it, `task_descriptions_41.py`, and the current `dataset/points.csv`
and `dataset/models.csv`, and writes `points.csv`, `models.csv`, `dispositions.csv`,
`reconciliation.csv`, `regrade-vs-tb40.csv` and `calculations.json`.

## 4.1 is 4.0's tasks with hardened verifiers

Terminal-Bench 4.1 ([release post](https://www.tbench.ai/news/terminal-bench-4-1),
2026-11-09; tag
[`v4.1.0`](https://github.com/harbor-framework/terminal-bench/tree/v4.1.0)) keeps the
same 66 tasks as 4.0. Comparing the two tags' trees:

- The same 66 task directories, none added or removed.
- No task's `instruction.md` changed.
- Every `task.toml` changed, but only in `task.version`, author metadata and, on
  single tasks, verifier resources: `metadata.expert_time_estimate_hours` and
  `[agent] timeout_sec` (28,800 s) are identical on all 66. The one timeout change is
  `distributed-dedup`'s verifier timeout, 1,800 s to 3,900 s.
- Every task's `tests/` changed. The post says 44 tasks run agent-authored code
  during verification, and 4.1 runs that code as an untrusted user in a separate
  process (RewardKit's `Worker`) after stripping dangerous symlinks and permissions.
  It names two scoring changes by hand: `music-harmony` now accepts delayed
  resolution of leading notes and `freecad-platform-drawing` accepts native 3D
  primitives as well as extruded sketches. Many tasks also replaced their pytest
  suites with RewardKit `checks.py`/`reward.toml`, deleted `cheat/` reference
  solutions, and pinned environment dependencies with lock files.
- Environment Dockerfiles changed on most tasks (lock files, pins). The post states
  that minor releases make no agent-facing environment changes.

The 4.0 leaderboard's 11,550 saved trials (35 agents) were regraded with the 4.1
verifiers at no inference cost; 162 changed score and every agent stayed inside its
4.0 95% interval. **The task, its instruction, its human estimate and its agent
clock are unchanged, so the 4.1 rows reuse the 4.0 `task_id` and the same per-task
expert estimate.** What differs is the assessment, which is stricter against reward
hacking and corrected on a few tasks; that is a difference between 4.0 and 4.1 rows,
not between the AI and the human, so it is not a `comparison_issues` flag.

The leaderboard's entries are of two kinds. Runs submitted to 4.0 were regraded and
carry 4.1 scores on unchanged tokens and cost; runs submitted after the release ran
directly on dataset version 5. Both are on the one 4.1 board.

<a id="human-time"></a>

## Human time

Each task's `metadata.expert_time_estimate_hours` at `v4.1.0`, identical to 4.0's, as
`source_estimate`: a task author's own estimate is accepted as human time. The
derivation and the distribution (0.75 h to 60 h, median 4 h) are in
`research/terminal-bench-4/terminal-bench-4.md#human-time` and are not repeated.

<a id="compute"></a>

## Compute

### Where the per-trial records come from

The [tbench.ai leaderboard](https://www.tbench.ai/leaderboard) page payload carries
67 entries (54 shown, one per model) with model, agent, effort, the model's release
date, successes, trials and gross input, cache-read and output token totals and cost.
It carries no job identifiers. Those come from two places.

- **Per-run Hub jobs.** Twenty-three in-scope runs have a submission file in
  `leaderboard/submissions/` naming the Harbor Hub job that holds the run's 4.1 grades
  (a 4.1 run, or a per-run regrade job of a 4.0 run). Gemini 4 Argon's run is split
  over two jobs.
- **The single 4.0-to-4.1 regrade job**,
  [`6179005b`](https://hub.harborframework.com/jobs/6179005b-d9e6-5304-8eb3-5564518ac97b),
  11,550 trials for 35 agent configurations. It holds the 4.1 grades of every run
  that was on the 4.0 board before November, including eight in-scope single runs
  (Opus 5.5, Sonnet 5.5, GPT-6.1 Sol, GPT-6 Sol, GPT-6 Luna, Qwen3.8-Max-0902,
  Muse Spark 1.3, Grok 4.7), selected by the records' `model_name`, and the
  multi-effort runs discussed below.

Each job's results view was read as a browser reads it, following the page's own
`cursor` pagination, 100 records a page. Each record carries task, reward, gross
input, cache reads, output, cost, status and error type.

**The Hub records reconcile exactly with the board.** Summed per run, they
reproduce the board's successes on all 40 new in-scope runs, and its
gross-input, cache-read and output totals to the token on 38 of them. Successes
reconcile only after the submission file's `disqualified_trials`, all
`reason: reward_hacking`, are counted as failures: twelve passing trials across seven
runs are disqualified this way, and the rows count them as failures too. The two
token exceptions:

- **Grok 4.7** — the board's `uncached_input_tokens` is 255,514,442, which is the Hub's
  gross input less its cache reads to the token. The board entry stores the disjoint
  counter for this one run; the Hub record is gross, like every other run.
- **DeepSeek V4.1 Flash 1017** — neither its 4.1 regrade job nor its original 4.0 job
  (`8d4322c8`) carries per-trial token counters. Its counts come from each original
  trial's trajectory `final_metrics`, downloaded with `harbor trial download
  --trajectory` for the 120 trials of the 24 tasks it resolved in a majority of
  repeats. All 120 downloaded, and on every one
  `total_cached_tokens` is at most `total_prompt_tokens`. The regrade job's records
  are matched to the original trials by task, since each task's five original trials
  are the five the regrade re-verified; the cell statistic is the same either way.

`reconciliation.csv` holds the per-run comparison.

### Splitting the multi-effort runs

GPT-6 Astra (low, medium, high, xhigh, max) and Fable 5.1 (low, medium, high, xhigh,
max) each have five board entries and no submission file; in the regrade job their
records carry one `model_name` and, for GPT-6 Astra, one agent version, with no
effort field. The regrade re-verified each source run as its own batch, so the
records' regrade start times fall in batches of 330 separated by roughly two to ten
minutes,
and the few trials that were not re-verified (errored trials, which kept their 4.0
score) keep their original September start time. **Each batch, with those stragglers
placed, reproduces one board entry's gross input tokens exactly**, and its successes
and cache-read and output totals then match that entry too; `split_efforts` in the
script searches the straggler placements and raises unless an exact assignment
exists. GPT-6 Astra's high and xhigh batches abut with a 107-second gap and split
there to 330 and 329 records, which with one straggler reproduce both entries. Fable
5.1 max, already in the dataset as a 4.0 run, is one of its five batches and gets no
new rows. Opus 5's five efforts split the same way but are out of scope (released
2026-07-24).

### The counters

On every run the Hub's `input_tokens` is gross input with `cache_tokens` a subset of
it, the reading `research/terminal-bench-4/terminal-bench-4.md#compute` established
for 4.0 by the per-trial price solve. Three checks here, for the harnesses 4.0 did
not have:

- `cache_tokens ≤ input_tokens` on every trial of every run.
- One trajectory per harness, downloaded with `harbor trial download --trajectory`:
  Claude Code (Fable 5.2), Codex (GPT-6 Astra), mini-swe-agent (MiMo-V2.6-Pro, Hy4
  Flash), Muse Code (Muse Wonder), Antigravity CLI (Gemini 4 Carbon) and GitHub
  Copilot CLI (Copilot Fusion). In each, `final_metrics.total_prompt_tokens` and
  `total_cached_tokens` equal the Hub record's `input_tokens` and `cache_tokens`, and
  where per-step metrics exist each step's prompt count exceeds its cached count, so
  cached tokens sit inside the prompt. On Claude Code the step's prompt is exactly its
  cache reads plus its cache creation plus a few fresh tokens.

### The recipe

Unchanged from 4.0. Per task-and-run cell, over the trials with token records,

```
counted tokens per trial  = mean over trials of (input − cache + output)
cache reads per trial     = mean over trials of cache
N̄                         = min((cache reads / counted) · 2800, counted / 2, 200000)
r                         = 2 · attention_layers · attention_width · N̄ / active_parameters
compute_flops             = counted · 2 · active_parameters · (1 + r)
```

`compute_flops_low` and `_high` follow `research/compute-range/compute-range.md`: the model's active-parameter range
with the attention shape recomputed at each end where the shape is estimated, and the
cache-implied context at 1,976 and 19,088 new tokens per call. Sixteen rows sit at the 200,000 cap (five GPT-6.1
Terra, five Inkling 2 Small, three Haiku 5.5, three GPT-6 Sol), so their attention
term is an upper bound, and 88 more take half the counted tokens because the
cache-implied context exceeds it.

The trajectories downloaded for the counter checks carry per-step records, which would
let a row take its attended context from the run's own calls, the first tier of
`research/attention-correction.md#mean-attended-context`. Doing that for every row
means downloading every trajectory, so the rows stay on the cache-implied tier the
4.0 rows use, and the two sets are comparable. In the five
trajectories with per-step metrics, counted tokens per step were 1,185 (Hy4 Flash,
mini-swe-agent), 2,394 (GPT-6 Astra, Codex), 2,581 (Muse Wonder, Muse Code), 6,961
(Fable 5.2, Claude Code) and 10,369 (MiMo-V2.6-Pro, mini-swe-agent): one below the
1,976-to-19,088 band and four inside it.

### Cost

`ai_cost_usd` is the mean over the cell's trials of the Hub's per-trial `cost_usd`,
`reported`, on the 25 runs where those per-trial figures sum to the board's run cost
within 1%. On the other fifteen the Hub's per-trial cost is zero, absent or does not sum
to the board figure (Kimi K3.1 Pro $2,679 against $1,087; Hy4 $6,806 against $348;
Mistral Large 4 $5,348 against $718; GPT-6.2 Sol $4.83 against $349), so no per-task
cost is asserted and the basis is `not_available`. The board's run totals are in
`reconciliation.csv`. `ai_cost_date` is the board's release date for the model, the
convention the 4.0 rows use.

## Performance

As on 4.0: a cell enters only if the model resolved the task in at least three of its
five repeats under the 4.1 verifiers, disqualified trials counted as failures; 5 of 5
is `match` and 3 or 4 of 5 `below`, against the completion baseline the author
estimate implies. `comparison_issues = different_attempt_selection` on every row.

<a id="models"></a>

## Models

Three model IDs are reused unchanged: `gpt-6-astra` (five efforts), `claude-fable-5-1`
(four new efforts) and `muse-spark-1-3`. The effort is recorded in each row's `notes`,
following the 4.0 batch. The other models take their records in `models.csv`, derived
in `research/model-priors/autumn-2026.md`. Release dates are each entry's `date` on
the board, which matches Artificial Analysis's model record to within a day except
Mistral Large 4 (board 2026-10-06, Artificial Analysis 2026-10-29; the weights were
posted on Hugging Face on 2026-09-30). The one Copilot Fusion trajectory read reports
`claude-sonnet-5.5`, so its work is not one model's.

The `muse-spark-1-3` and `muse-wonder` rows were recomputed on 2026-12-22 at 42B and 84B
active (`../model-priors/december-2026.md#muse-spark-1-3`).

## The regrade and the existing Terminal-Bench 4.0 rows

The 240 per-task 4.0 rows were built on 4.0 grades. Joining the 4,290 4.0 trial
records to their regrade records (each regrade trial is named after the trial
it re-verified) matches every trial and changes the resolved count on 20 cells
(`regrade-vs-tb40.csv`):

| 4.0 run | Task | Resolved, 4.0 | Resolved, 4.1 | Row, 4.0 | Row, 4.1 |
|---|---|---:|---:|---|---|
| Fable 5 | cumulative-layout-shift | 5 | 4 | match | below |
| Fable 5 | live-database-cutover | 3 | 5 | below | match |
| Fable 5 | freecad-platform-drawing | 4 | 3 | below | below |
| Fable 5 | vba-userform-port | 3 | 4 | below | below |
| GLM-5.3 | payments-pipeline-fix | 5 | 4 | match | below |
| GLM-5.3 | vf2-speedup-networkx | 3 | 2 | below | withheld |
| Opus 4.8 | retro-console-soc | 3 | 2 | below | withheld |
| Opus 5 | react-lead-form | 2 | 3 | withheld | below |
| GPT-5.6 Sol | freecad-platform-drawing | 0 | 3 | withheld | below |
| GPT-5.6 Sol | interleaved-vigenere | 2 | 3 | withheld | below |
| GPT-5.6 Sol | retro-console-soc | 3 | 2 | below | withheld |
| GPT-5.6 Sol | vba-userform-port | 3 | 4 | below | below |
| Grok 4.6 | intrastat-meldung | 3 | 1 | below | withheld |
| Grok 4.6 | retro-console-soc | 3 | 2 | below | withheld |

Six further cells change inside the withheld range (Opus 4.8 music-harmony, Sonnet 5
live-database-cutover, retro-console-soc and uefi-bootkit, GPT-5.6 Luna
interleaved-vigenere, Grok 4.6 vba-userform-port). Under 4.1 grading, then, two
existing rows change label, two more change resolved count within `below`, five
existing rows would be withheld, and three withheld cells would become rows. The 4.0
rows keep their 4.0 grades.

## Dispositions

`dispositions.csv` records the 1,466 task-and-run cells of the 40 runs that are not
rows: 1,031 where no trial resolved the task and 435 resolved in a minority of
repeats. Five of them include a passing trial the leaderboard disqualified for reward
hacking. All 66 of
Nemotron 3.5 Super VL's cells are here.

Out of scope and not collected: the board's entries for models released before
September 2026 that are new to the board since the 4.0 batch (Opus 5 at xhigh, high,
medium and low; Kimi K3; MiniMax M3; DeepSeek V4 Pro 0813; Hy4 Preview;
GLM-5.3-Flash at two efforts; Gemini 3.1 Pro; GPT-5.4 Mini; Inkling; Inkling Small),
and the two in-scope models already in the dataset as these same runs (Fable 5.1 at
max, Gemini 3.8 Flash), whose 4.1 grades are covered by the regrade table above.

## Sources

All retrieved 2026-11-25:

- the 75 submission files in `leaderboard/submissions/` of
  [harbor-framework/terminal-bench](https://github.com/harbor-framework/terminal-bench)
  on `main`;
- the board's 67 entries cut from the [tbench.ai leaderboard](https://www.tbench.ai/leaderboard)
  page payload, as `tb41-board-entries.csv`;
- the Hub per-trial records of the 25 jobs above plus DeepSeek V4.1 Flash's original
  job `8d4322c8`, one JSON line per record, 18 MB;
- `final_metrics` of the 120 DeepSeek V4.1 Flash trajectories, as
  `dsv41-final-metrics.jsonl`, and the seven per-harness trajectories;
- the 66 `task.toml` files at `v4.1.0`;
- the Artificial Analysis model objects cut from the v4.0 evaluation page payload and
  the ten Hugging Face `config.json` files cited in the model records.

## Limitations

**The human number is the author's estimate on every row**, as on 4.0.

**The closed-model sizes are estimates**, derived in
`research/model-priors/autumn-2026.md`; no developer discloses them.

**Five repeats is a coarse performance measurement**, standard error 0.22 on one
cell's resolution rate.

<a id="december-2026"></a>

## The December 2026 submissions

Seven submissions merged into the leaderboard between 2026-12-01 and 2026-12-20 add rows by
the recipe above, unchanged. `build_rows_2026_12.py` is this folder's `build_rows.py` with the
run manifest (`runs-2026-12.csv`) and board extract as arguments; `fetch_hub_outcomes_tb41.py`
reads each job's per-trial records. The records come from each job's public `/outcomes` view on
Harbor Hub, which carries the verifier's reward on every trial, including trials that ended in an
agent error after the verifier passed them; the `/trials` view leaves those rewards empty. On all
seven runs the `/outcomes` records reproduce the submission file's successes (disqualified trials
counted as failures) and its gross-input, cache-read and output totals exactly. Forty trials have no
token counters, all in cells with no row.

| Model | Harness and effort | model_id | Rows | match | below |
|---|---|---|---:|---:|---:|
| Qwen4 Max | mini-swe-agent, xhigh | `qwen4-max` | 27 | 17 | 10 |
| Amazon Ergo 1.0 | mini-swe-agent, max | `amazon-ergo-1-0` | 19 | 8 | 11 |
| GLM 5.4 | Claude Code, max | `glm-5.4` | 30 | 14 | 16 |
| Muse Ember 1.1 | Muse Code, xhigh | `muse-ember-1-1` | 33 | 14 | 19 |
| GPT-6.3 Astra | Codex, max | `gpt-6-3-astra` | 46 | 39 | 7 |
| DeepSeek V4.1 Flash 1214 | Claude Code, max | `deepseek-v4-1-flash-1214` | 40 | 19 | 21 |
| Gemini Helium | Antigravity CLI, xhigh | `gemini-helium` | 40 | 28 | 12 |

Five rows contain a passing trial that the submission disqualified, counted as a failure, and say
so in `notes`; Amazon Ergo 1.0's `interleaved-vigenere` trial was disqualified for harness cheating,
the others for reward hacking. No row carries a cost: no run's per-trial Hub costs sum to the
board's run cost within 1% (the Hub cost is zero or absent on every trial of Qwen4 Max and Amazon
Ergo 1.0, on 40 trials of GPT-6.3 Astra and 73 of Gemini Helium, and DeepSeek V4.1 Flash 1214's Hub
sum is the board's figure before a correction). The model records are in
`../model-priors/december-2026.md`. GLM-5.4 loops 28 of its layers twice on every token and its
record counts both passes; its attention shape is GLM-5's, held at both ends of the parameter
band, so its bars move the weight term and the attended context only.

