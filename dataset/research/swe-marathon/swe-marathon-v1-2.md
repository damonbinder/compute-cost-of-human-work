# SWE-Marathon v1.2 — evidence and calculations

Rows from SWE-Marathon v1.2, the suite version the benchmark site now calls current. They sit beside the 213 rows from v1.1 (`swe-marathon.md`), under point IDs `agen-swemar12-*`. The method is the v1.1 one, and this note states only what differs.

Of the 320 v1.2 cells (20 tasks by 16 agent-model configurations, six trials each), 190 resolve their task in at least half their trials on a task whose deliverable is not a trained model. 81 of those are rows. The other 109 are 96 cells that cannot be put through the output-token check because v1.2 links no trajectory for them, 7 that fail it, and the 6 cells on the hardened `trimul-cuda`, whose human time does not describe the hardened task (below). The median of the 81 is 1.4e12 FLOPs per human-second, against 1.9e12 for the v1.1 rows.

## Source

The site [swe-marathon.org](https://www.swe-marathon.org) is a client-rendered app whose data sits in one JavaScript bundle, `assets/index-CN5Y3W8v.js` (7,406,839 bytes, retrieved 2026-12-22). In that bundle the version switch sets v1.2 as the default and labels it "Current", and v1.1 and v1.0 "Archive". Three objects matter:

- `ct={version:'v1.2',...}`: the v1.2 leaderboard (16 configurations with `nLoggedTrials` 120 each) and a per-task JSON of configurations and trials. Each trial carries `tokensRaw`, `steps`, `duration`, `startedAt`, binary `reward`, `partial`, and for 120 trials a `trajectoryUrl`. No v1.2 trial carries a dollar cost, and the v1.2 page sets `hideCost`.
- `st={dataset:'abundant/swe-marathon',tasks:[...]}`: the v1.2 task metadata.
- `at={...}`: the v1.1 task metadata.

The site's v1.2 footnote says it runs "k=6 trials per task" and that "All evals were conducted by Abundant." 1,919 of the 1,920 trials have status `success` and one has `failed` (`kubernetes-rust-rewrite`, Gemini 4 Hydrogen). The page appends two leaderboard entries without per-trial records, MiniMax M4 and Baidu Ernie 5.5 Flash Preview, which cannot carry a row. The paper (Desai et al., arXiv 2606.07682) describes v1.0.

<a id="what-changed"></a>

## What changed from v1.1

The benchmark's repository, [abundant-ai/swe-marathon](https://github.com/abundant-ai/swe-marathon), states the reasons in [PR #315](https://github.com/abundant-ai/swe-marathon/pull/315), merged 2026-11-24. Nineteen tasks carry over by name. `stripe-clone` is replaced by `mattermost-clone` (210 hours), with no reason given and no sign that the old task was broken. The two versions' metadata give the same `expert_time_estimate_hours` on the nineteen shared tasks. Every shared task's environment was rebuilt, and the grader fixes of [PR #306](https://github.com/abundant-ai/swe-marathon/pull/306) closed holes that let wrong solutions pass and fixed checks that failed correct work.

Five optimization tasks were hardened "because the v1.1 bars were saturated". Three have cells at or above the pass floor:

| Task | v1.1 bar | v1.2 bar | Expert hours (both) |
|---|---|---|---:|
| trimul-cuda | max per-shape median at or under 10,400 µs | at or under 7,600 µs, "close to the oracle, ~7 % above its worst measured run of 7096 μs" | 40 |
| vliw-kernel-optimization | below 1,250 cycles on the canonical input | below 900 cycles on any random input of the canonical size, slowest scored | 8 |
| jax-pytorch-rewrite | correctness, then a shaped latency score | correctness, output checks, and `candidate_ms / baseline_ms <= 0.011` (at least about 91 times faster than an eager reference port) | 8 |

A kernel that must meet a tighter bar is a different deliverable, so the hardened tasks take their own `task_id`. On `trimul-cuda` the v1.2 reference solution "is the strongest legitimate kernel observed in the SWE-Marathon v1.2 eval" (an Opus trial at 7,034 µs), while the 40-hour expert estimate is carried over from v1.1, where a person's kernel met a 10,400 µs bar. Nothing shows a person reaching 7,600 µs, so the estimate is not a human time for the hardened task, and its six cells have no rows. The `vliw` and `jax` references do not say who wrote them.

On the other shared tasks the descriptions are unchanged; the verification texts add anti-cheat measures, make the `slack-clone` and `rust-c-compiler` rewards explicitly binary, and replace "an LLM judge" with the computer-use agent's own per-criterion verdicts on the UI clones. The eight shared, unhardened tasks with v1.2 rows keep their existing `task_id`, `task` and `task_description`. The two hardened tasks with rows and the six tasks with rows for the first time (`biofabric-rust-rewrite`, `nextjs-vite-rewrite`, `rust-java-lsp`, `s3-clone`, `slack-clone`, `mattermost-clone`) take new ones, written from the v1.2 metadata and listed in `make_rows_v12.py`.

<a id="human-time"></a>

## Human time

As in v1.1, each task carries its author's `expert_time_estimate_hours`, recorded as `source_estimate`, `point_estimate`, expert. No human attempted a task under measurement. The v1.2 values for the tasks with rows:

| Task | Expert hours | Agent limit (h) | Task | Expert hours | Agent limit (h) |
|---|---:|---:|---|---:|---:|
| nextjs-vite-rewrite | 400 | 10 | biofabric-rust-rewrite | 80 | 10 |
| excel-clone | 380 | 6 | mastodon-clone | 75 | 4 |
| mattermost-clone | 210 | 4 | s3-clone | 60 | 4 |
| kubernetes-rust-rewrite | 200 | 10 | slack-clone | 60 | 4 |
| ruby-rust-port | 110 | 10 | rust-java-lsp | 20 | 10 |
| find-network-alignments | 20 | 8 | wasm-simd | 12 | 5 |
| zstd-decoder | 12 | 5 | jax-pytorch-rewrite (hardened) | 8 | 5 |
| vliw-kernel-optimization (hardened) | 8 | 8 | embedding-eval | 4 | 4 |

<a id="grain"></a>

## Cells

The grain is one task by one agent-model configuration, as in v1.1. Every v1.2 configuration runs at one listed effort (`max` for the Claude, GPT, Kimi, Muse and DeepSeek configurations, `xhigh` for Gemini 4 Neon and Hydrogen, `high` for Gemini 4 Carbon and Argon).

| Disposition | Cells |
|---|---:|
| No trial resolved the task | 81 |
| Resolved in a minority of trials (below the 0.5 floor) | 45 |
| Deliverable is a trained model (`parameter-golf`, `post-train-ifeval-gpu`) | 4 |
| No linked trajectory, so the output check cannot be run | 96 |
| Output check refutes the inversion | 7 |
| Hardened `trimul-cuda`, whose human time is for the easier v1.1 bar | 6 |
| Row | 81 |

With six trials, the 0.5 floor means three or more. `rust-c-compiler` has no cell at or above it.

<a id="compute"></a>

## Compute

The counted total and the inversion are as in v1.1: `P = 2C/k`, `Nbar = C/k` held at 200,000, and `compute_flops = 2 N_active P + 4 L d_attn Nbar P` per passing trial, averaged over the cell's passing trials, with `attention_context` the `P`-weighted mean `Nbar`. `tokens_accounting = source_total`.

### The turn count

v1.1 linked a trajectory for every rollout, and `k` was read off each one as `max(step)`. v1.2 links 120, one in each of six configurations per task, so on most passing trials `k` has to come from the trial's published `steps`. On all 120 linked v1.2 trajectories `steps` equals the trajectory's row count (one row per tool call), not its turn count. The ratio of `steps` to `max(step)` by agent harness:

| Harness | Trajectories | Median | Lower quartile | Upper quartile | Min | Max |
|---|---:|---:|---:|---:|---:|---:|
| Claude Code | 53 | 1.046 | 1.018 | 1.068 | 0.881 | 1.163 |
| Codex | 58 | 1.003 | 0.947 | 1.103 | 0.818 | 2.161 |
| Antigravity CLI | 9 | 0.920 | 0.727 | 1.215 | 0.341 | 1.674 |

The ratio is a property of the cell more than of the harness. On v1.1, where every rollout is linked, the within-cell variance of log(`steps`/turns) on Grok Build, the one v1.1 harness with a spread like v1.2's Codex and Antigravity, is 0.002 against a total of 0.093, and another trial of the same cell predicts a trial's ratio to a mean absolute log error of 0.048, against 0.288 for the harness median. So where a trial's trajectory is linked its measured `k` is used, and the cell's other trials take `k = steps / rho` with `rho` the ratio measured on that cell's linked trajectory. Every row's cell has one. The harness median, or for Muse Code its v1.1 median of 0.991 over 91 trajectories, is used only for cells with no linked trajectory, which have no rows.

On Antigravity CLI two things make the Gemini rows weaker than the rest. Measured output is 0.05% to 0.08% of the counted total, so the output check below cannot fail there; and on the `excel-clone` check trajectory 133 of 179 step numbers carry no row, so `max(step)` may not be the API turn count. The six Gemini rows say so in `notes`.

### The output check

The trajectories carry the model's own text, so they measure output tokens `O` (characters over 4, as in v1.1), a floor on `P`. Each cell has at most one linked trajectory, and that trial is the cell's check. All 94 checked cells at or above the floor were checked on a passing trial. The per-configuration median of measured output over the counted total runs from 0.05% (Gemini 4 Argon and Neon) to 0.82% (GPT-6.2 Sol), against the paper's 0.53% for the v1.0 corpus.

Seven cells fail (`O/P > 1`) and have no rows, as the 21 v1.1 cells that failed had none:

| Cell | O/P |
|---|---:|
| kubernetes-rust-rewrite, GPT-6 Astra (max) under Codex | 2.94 |
| kubernetes-rust-rewrite, Claude Sonnet 5.5 (max) under Claude Code | 2.75 |
| kubernetes-rust-rewrite, GPT-6.1 Sol (max) under Codex | 2.08 |
| ruby-rust-port, Claude Fable 5.2 (max) under Claude Code | 2.05 |
| excel-clone, Claude Sonnet 5.5 (max) under Claude Code | 1.93 |
| kubernetes-rust-rewrite, GPT-6.2 Sol (max) under Codex | 1.31 |
| kubernetes-rust-rewrite, GPT-6.2 Astra (max) under Codex | 1.13 |

Ten rows sit between 0.5 and 1: Claude Sonnet 5.5 on `mastodon-clone`, `slack-clone`, `s3-clone` and `nextjs-vite-rewrite`, Claude Fable 5.2 on `mattermost-clone`, `nextjs-vite-rewrite` and `excel-clone`, Claude Opus 5.5 on `mastodon-clone`, GPT-6.3 Astra on `kubernetes-rust-rewrite`, and DeepSeek V4.1 Flash on `zstd-decoder`. Their notes say `compute_flops` is best read as a lower bound.

The 96 cells with no linked trajectory have no rows. The check is what stands between the inversion and a harness that compacts, and its failures concentrate where one would not predict them: five of the seven are on `kubernetes-rust-rewrite`. These cells include all of Gemini 4 Hydrogen, Kimi K3.1 Pro and Muse Wonder.

The v1.1 note's second consistency check, the implied final trajectory length `2C/k` against the model's context window, is not made here, because the windows of the v1.2 models were not looked up. Eleven rows have a passing trial whose implied length exceeds 1M tokens (five Claude Fable 5.2, four Claude Sonnet 5.5 and two Claude Opus 5.5), and 29 more exceed 400k; on any of these that ran past its window, the run compacted and `compute_flops` is an undercount.

### Compute excluded

As in v1.1, the attached GPUs on `jax-pytorch-rewrite` (A100) and `embedding-eval` (H100) run the agent's own code to check it and are outside `compute_flops`. The four `parameter-golf` and `post-train-ifeval-gpu` cells are not built, for v1.1's reason.

### Range

`compute_flops_low` and `compute_flops_high` carry the model's active-parameter range only. The attended context rests on the run's own turn counts and takes no context band under `COLUMNS.md`. Each end is recomputed through the same recipe, with the attention shape of an `estimated` model rederived from the parameter count by `../attention-correction/architectures.py`.

### Cost

v1.2 publishes no per-trial cost, so `ai_cost_basis = not_available` on every row.

## Models

| Leaderboard name | Variant string | model_id |
|---|---|---|
| GPT-6.3 Astra | openai/gpt-6.3-astra@max | `gpt-6-3-astra` |
| GPT-6.2 Astra | openai/gpt-6.2-astra@max | `gpt-6-2-astra` |
| Claude Fable 5.2 | anthropic/claude-fable-5-2@max | `claude-fable-5-2` |
| Claude Opus 5.5 | anthropic/claude-opus-5-5@max | `claude-opus-5-5` |
| GPT-6.2 Sol | openai/gpt-6.2-sol@max | `gpt-6-2-sol` |
| Claude Sonnet 5.5 | anthropic/claude-sonnet-5-5@max | `claude-sonnet-5-5` |
| Gemini 4 Neon | gemini/gemini-4-neon@xhigh | `gemini-4-neon` |
| GPT-6 Astra | openai/gpt-6-astra@max | `gpt-6-astra` |
| GPT-6.1 Sol | openai/gpt-6.1-sol@max | `gpt-6-1-sol` |
| Gemini 4 Carbon | gemini/gemini-4-carbon@high | `gemini-4-carbon` |
| Gemini 4 Argon | gemini/gemini-4-argon@high | `gemini-4-argon` |
| Gemini 4 Hydrogen | gemini/gemini-4-hydrogen@xhigh | `gemini-4-hydrogen` |
| Claude Haiku 5.5 | anthropic/claude-haiku-5-5@max | `claude-haiku-5-5` |
| Kimi K3.1 Pro | moonshotai/kimi-k3.1-pro@max | `kimi-k3-1-pro` |
| Muse Wonder | meta/muse-wonder-1.0@max | `muse-wonder` |
| DeepSeek V4.1 Flash | deepseek/deepseek-v4.1-flash@max | `deepseek-v4-1-flash-1017` |

The DeepSeek variant string names no release. Its trials are dated 2026-11-24 to 2026-11-26, before the 1214 release, so the rows take the 1017 record. The GPT-6.3 Astra trials are all dated 2026-12-16, after its release.

## Labels

As in v1.1, every row is `match`: reward is binary and a resolved trial delivers what passes the verifier the reference solution passes. `comparison_issues` is `different_assessment` on the five tasks whose reward includes a computer-use agent operating the UI (`excel-clone`, `mastodon-clone`, `mattermost-clone`, `s3-clone`, `slack-clone`), and `none_identified` elsewhere.

## Files

| File | What it is |
|---|---|
| `extract_v12.py` | reads the bundle; writes `task-meta.csv`, `cells.csv`, `trials.csv`, `leaderboard.csv` |
| `fetch_turns_v12.py` | reads the 120 linked trajectories; writes `turns.csv` (turns, rows, output characters) |
| `make_rows_v12.py` | selects cells, does the arithmetic, writes the rows, the cells not built with their reason, and the per-row and per-trial arithmetic |
| `write_row_table.py` | writes the per-row table below from the per-row arithmetic |

```
python3 -I extract_v12.py <site-bundle.js> <derived dir>
python3 -I fetch_turns_v12.py <derived dir>/trials.csv <derived dir>/turns.csv
python3 -I make_rows_v12.py --derived <derived dir> --models dataset/models.csv \
    --points dataset/points.csv --out <output dir>
```

`make_rows_v12.py` builds the six hardened `trimul-cuda` cells as rows; they are left out of `points.csv` for the reason above.

## Per-row record

The table below repeats the arithmetic for each row, longest task first.

<a id="agen-swemar12-biofabric-astra"></a>
<a id="agen-swemar12-biofabric-astra62"></a>
<a id="agen-swemar12-biofabric-astra63"></a>
<a id="agen-swemar12-biofabric-fable52"></a>
<a id="agen-swemar12-biofabric-sol62"></a>
<a id="agen-swemar12-biofabric-sonnet55"></a>
<a id="agen-swemar12-embedeval-astra"></a>
<a id="agen-swemar12-embedeval-fable52"></a>
<a id="agen-swemar12-embedeval-haiku55"></a>
<a id="agen-swemar12-embedeval-opus55"></a>
<a id="agen-swemar12-embedeval-sol61"></a>
<a id="agen-swemar12-embedeval-sonnet55"></a>
<a id="agen-swemar12-excel-astra62"></a>
<a id="agen-swemar12-excel-fable52"></a>
<a id="agen-swemar12-excel-gem4neon"></a>
<a id="agen-swemar12-excel-sol61"></a>
<a id="agen-swemar12-excel-sol62"></a>
<a id="agen-swemar12-javalsp-astra"></a>
<a id="agen-swemar12-javalsp-astra62"></a>
<a id="agen-swemar12-javalsp-fable52"></a>
<a id="agen-swemar12-javalsp-haiku55"></a>
<a id="agen-swemar12-javalsp-opus55"></a>
<a id="agen-swemar12-javalsp-sol61"></a>
<a id="agen-swemar12-jaxtorch-astra62"></a>
<a id="agen-swemar12-jaxtorch-astra63"></a>
<a id="agen-swemar12-jaxtorch-fable52"></a>
<a id="agen-swemar12-jaxtorch-gem4neon"></a>
<a id="agen-swemar12-jaxtorch-opus55"></a>
<a id="agen-swemar12-jaxtorch-sonnet55"></a>
<a id="agen-swemar12-k8srust-astra63"></a>
<a id="agen-swemar12-mastodon-astra62"></a>
<a id="agen-swemar12-mastodon-fable52"></a>
<a id="agen-swemar12-mastodon-haiku55"></a>
<a id="agen-swemar12-mastodon-opus55"></a>
<a id="agen-swemar12-mastodon-sol61"></a>
<a id="agen-swemar12-mastodon-sonnet55"></a>
<a id="agen-swemar12-mattermost-astra63"></a>
<a id="agen-swemar12-mattermost-fable52"></a>
<a id="agen-swemar12-nextjs-astra62"></a>
<a id="agen-swemar12-nextjs-astra63"></a>
<a id="agen-swemar12-nextjs-fable52"></a>
<a id="agen-swemar12-nextjs-opus55"></a>
<a id="agen-swemar12-nextjs-sol62"></a>
<a id="agen-swemar12-nextjs-sonnet55"></a>
<a id="agen-swemar12-ppialign-astra"></a>
<a id="agen-swemar12-ppialign-astra62"></a>
<a id="agen-swemar12-ppialign-fable52"></a>
<a id="agen-swemar12-ppialign-opus55"></a>
<a id="agen-swemar12-ppialign-sol61"></a>
<a id="agen-swemar12-ppialign-sol62"></a>
<a id="agen-swemar12-rubyrust-astra"></a>
<a id="agen-swemar12-rubyrust-astra62"></a>
<a id="agen-swemar12-rubyrust-sol61"></a>
<a id="agen-swemar12-rubyrust-sol62"></a>
<a id="agen-swemar12-rubyrust-sonnet55"></a>
<a id="agen-swemar12-s3-astra62"></a>
<a id="agen-swemar12-s3-astra63"></a>
<a id="agen-swemar12-s3-fable52"></a>
<a id="agen-swemar12-s3-opus55"></a>
<a id="agen-swemar12-s3-sol62"></a>
<a id="agen-swemar12-s3-sonnet55"></a>
<a id="agen-swemar12-slack-astra62"></a>
<a id="agen-swemar12-slack-fable52"></a>
<a id="agen-swemar12-slack-opus55"></a>
<a id="agen-swemar12-slack-sonnet55"></a>
<a id="agen-swemar12-vliw-astra62"></a>
<a id="agen-swemar12-vliw-astra63"></a>
<a id="agen-swemar12-vliw-gem4carbon"></a>
<a id="agen-swemar12-vliw-sol62"></a>
<a id="agen-swemar12-wasmsimd-astra"></a>
<a id="agen-swemar12-wasmsimd-dsv41flash"></a>
<a id="agen-swemar12-wasmsimd-fable52"></a>
<a id="agen-swemar12-wasmsimd-haiku55"></a>
<a id="agen-swemar12-wasmsimd-opus55"></a>
<a id="agen-swemar12-wasmsimd-sonnet55"></a>
<a id="agen-swemar12-zstd-astra"></a>
<a id="agen-swemar12-zstd-dsv41flash"></a>
<a id="agen-swemar12-zstd-fable52"></a>
<a id="agen-swemar12-zstd-haiku55"></a>
<a id="agen-swemar12-zstd-opus55"></a>
<a id="agen-swemar12-zstd-sonnet55"></a>

| point_id | Task | Expert h | Model | C (M) | k | P (k) | Nbar (k) | r | Check O/P | FLOPs | FLOPs per human-second |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `agen-swemar12-nextjs-astra62` | nextjs-vite-rewrite | 400 | gpt-6-2-astra | 12.3 | 88 | 281 | 141 | 1.04 | 0.18 | 3.44e+17 | 2.39e+11 |
| `agen-swemar12-nextjs-astra63` | nextjs-vite-rewrite | 400 | gpt-6-3-astra | 10.4 | 64 | 322 | 162 | 1.20 | 0.19 | 4.24e+17 | 2.94e+11 |
| `agen-swemar12-nextjs-fable52` | nextjs-vite-rewrite | 400 | claude-fable-5-2 | 424.1 | 988 | 898 | 200 | 2.18 | 0.63 | 6.27e+17 | 4.36e+11 |
| `agen-swemar12-nextjs-opus55` | nextjs-vite-rewrite | 400 | claude-opus-5-5 | 237.8 | 444 | 1093 | 200 | 2.46 | 0.11 | 6.05e+17 | 4.20e+11 |
| `agen-swemar12-nextjs-sol62` | nextjs-vite-rewrite | 400 | gpt-6-2-sol | 19.0 | 156 | 243 | 122 | 1.19 | 0.34 | 1.38e+17 | 9.61e+10 |
| `agen-swemar12-nextjs-sonnet55` | nextjs-vite-rewrite | 400 | claude-sonnet-5-5 | 408.5 | 825 | 988 | 200 | 2.61 | 0.59 | 4.64e+17 | 3.22e+11 |
| `agen-swemar12-excel-astra62` | excel-clone | 380 | gpt-6-2-astra | 5.2 | 56 | 182 | 92 | 0.68 | 0.39 | 1.83e+17 | 1.34e+11 |
| `agen-swemar12-excel-fable52` | excel-clone | 380 | claude-fable-5-2 | 229.5 | 570 | 804 | 200 | 2.18 | 0.58 | 5.62e+17 | 4.11e+11 |
| `agen-swemar12-excel-gem4neon` | excel-clone | 380 | gemini-4-neon | 11.2 | 208 | 108 | 58 | 0.24 | 0.05 | 2.68e+16 | 1.96e+10 |
| `agen-swemar12-excel-sol61` | excel-clone | 380 | gpt-6-1-sol | 9.4 | 77 | 247 | 124 | 1.21 | 0.30 | 1.42e+17 | 1.04e+11 |
| `agen-swemar12-excel-sol62` | excel-clone | 380 | gpt-6-2-sol | 5.1 | 44 | 230 | 117 | 1.14 | 0.43 | 1.28e+17 | 9.34e+10 |
| `agen-swemar12-mattermost-astra63` | mattermost-clone | 210 | gpt-6-3-astra | 9.4 | 54 | 363 | 179 | 1.32 | 0.46 | 5.05e+17 | 6.67e+11 |
| `agen-swemar12-mattermost-fable52` | mattermost-clone | 210 | claude-fable-5-2 | 197.9 | 413 | 1108 | 200 | 2.18 | 0.90 | 7.74e+17 | 1.02e+12 |
| `agen-swemar12-k8srust-astra63` | kubernetes-rust-rewrite | 200 | gpt-6-3-astra | 38.3 | 307 | 257 | 129 | 0.95 | 0.86 | 3.01e+17 | 4.18e+11 |
| `agen-swemar12-rubyrust-astra` | ruby-rust-port | 110 | gpt-6-astra | 26.5 | 200 | 266 | 133 | 0.98 | 0.43 | 3.16e+17 | 7.99e+11 |
| `agen-swemar12-rubyrust-astra62` | ruby-rust-port | 110 | gpt-6-2-astra | 16.0 | 149 | 221 | 113 | 0.83 | 0.26 | 2.42e+17 | 6.12e+11 |
| `agen-swemar12-rubyrust-sol61` | ruby-rust-port | 110 | gpt-6-1-sol | 31.2 | 229 | 272 | 136 | 1.33 | 0.35 | 1.65e+17 | 4.16e+11 |
| `agen-swemar12-rubyrust-sol62` | ruby-rust-port | 110 | gpt-6-2-sol | 22.3 | 199 | 225 | 113 | 1.10 | 0.44 | 1.23e+17 | 3.10e+11 |
| `agen-swemar12-rubyrust-sonnet55` | ruby-rust-port | 110 | claude-sonnet-5-5 | 1309.9 | 3092 | 843 | 200 | 2.61 | 0.40 | 3.95e+17 | 9.98e+11 |
| `agen-swemar12-biofabric-astra` | biofabric-rust-rewrite | 80 | gpt-6-astra | 12.1 | 95 | 253 | 127 | 0.93 | 0.27 | 2.93e+17 | 1.02e+12 |
| `agen-swemar12-biofabric-astra62` | biofabric-rust-rewrite | 80 | gpt-6-2-astra | 20.1 | 174 | 231 | 116 | 0.85 | 0.30 | 2.57e+17 | 8.93e+11 |
| `agen-swemar12-biofabric-astra63` | biofabric-rust-rewrite | 80 | gpt-6-3-astra | 18.0 | 132 | 274 | 140 | 1.03 | 0.29 | 3.34e+17 | 1.16e+12 |
| `agen-swemar12-biofabric-fable52` | biofabric-rust-rewrite | 80 | claude-fable-5-2 | 253.1 | 527 | 1052 | 200 | 2.18 | 0.21 | 7.35e+17 | 2.55e+12 |
| `agen-swemar12-biofabric-sol62` | biofabric-rust-rewrite | 80 | gpt-6-2-sol | 24.7 | 215 | 231 | 116 | 1.13 | 0.38 | 1.28e+17 | 4.46e+11 |
| `agen-swemar12-biofabric-sonnet55` | biofabric-rust-rewrite | 80 | claude-sonnet-5-5 | 351.6 | 706 | 1062 | 200 | 2.61 | 0.32 | 4.98e+17 | 1.73e+12 |
| `agen-swemar12-mastodon-astra62` | mastodon-clone | 75 | gpt-6-2-astra | 5.7 | 63 | 181 | 91 | 0.67 | 0.39 | 1.81e+17 | 6.70e+11 |
| `agen-swemar12-mastodon-fable52` | mastodon-clone | 75 | claude-fable-5-2 | 105.6 | 242 | 869 | 200 | 2.18 | 0.45 | 6.07e+17 | 2.25e+12 |
| `agen-swemar12-mastodon-haiku55` | mastodon-clone | 75 | claude-haiku-5-5 | 53.7 | 189 | 567 | 200 | 4.93 | 0.43 | 6.72e+16 | 2.49e+11 |
| `agen-swemar12-mastodon-opus55` | mastodon-clone | 75 | claude-opus-5-5 | 82.6 | 319 | 520 | 200 | 2.46 | 0.58 | 2.88e+17 | 1.07e+12 |
| `agen-swemar12-mastodon-sol61` | mastodon-clone | 75 | gpt-6-1-sol | 5.5 | 54 | 206 | 105 | 1.02 | 0.42 | 1.08e+17 | 4.02e+11 |
| `agen-swemar12-mastodon-sonnet55` | mastodon-clone | 75 | claude-sonnet-5-5 | 303.2 | 752 | 805 | 200 | 2.61 | 0.79 | 3.77e+17 | 1.40e+12 |
| `agen-swemar12-s3-astra62` | s3-clone | 60 | gpt-6-2-astra | 3.6 | 54 | 133 | 67 | 0.50 | 0.35 | 1.19e+17 | 5.52e+11 |
| `agen-swemar12-s3-astra63` | s3-clone | 60 | gpt-6-3-astra | 4.2 | 41 | 203 | 102 | 0.75 | 0.33 | 2.14e+17 | 9.91e+11 |
| `agen-swemar12-s3-fable52` | s3-clone | 60 | claude-fable-5-2 | 103.4 | 292 | 706 | 200 | 2.18 | 0.40 | 4.93e+17 | 2.28e+12 |
| `agen-swemar12-s3-opus55` | s3-clone | 60 | claude-opus-5-5 | 60.9 | 253 | 476 | 199 | 2.45 | 0.34 | 2.63e+17 | 1.22e+12 |
| `agen-swemar12-s3-sol62` | s3-clone | 60 | gpt-6-2-sol | 3.7 | 42 | 177 | 89 | 0.87 | 0.33 | 8.59e+16 | 3.98e+11 |
| `agen-swemar12-s3-sonnet55` | s3-clone | 60 | claude-sonnet-5-5 | 222.5 | 680 | 663 | 200 | 2.61 | 0.63 | 3.11e+17 | 1.44e+12 |
| `agen-swemar12-slack-astra62` | slack-clone | 60 | gpt-6-2-astra | 5.3 | 62 | 171 | 86 | 0.64 | 0.37 | 1.67e+17 | 7.75e+11 |
| `agen-swemar12-slack-fable52` | slack-clone | 60 | claude-fable-5-2 | 116.4 | 303 | 745 | 200 | 2.18 | 0.38 | 5.20e+17 | 2.41e+12 |
| `agen-swemar12-slack-opus55` | slack-clone | 60 | claude-opus-5-5 | 47.0 | 211 | 442 | 200 | 2.46 | 0.36 | 2.45e+17 | 1.13e+12 |
| `agen-swemar12-slack-sonnet55` | slack-clone | 60 | claude-sonnet-5-5 | 209.1 | 673 | 621 | 200 | 2.61 | 0.72 | 2.91e+17 | 1.35e+12 |
| `agen-swemar12-ppialign-astra` | find-network-alignments | 20 | gpt-6-astra | 6.5 | 86 | 138 | 73 | 0.54 | 0.16 | 1.27e+17 | 1.77e+12 |
| `agen-swemar12-ppialign-astra62` | find-network-alignments | 20 | gpt-6-2-astra | 4.9 | 92 | 99 | 54 | 0.40 | 0.25 | 8.26e+16 | 1.15e+12 |
| `agen-swemar12-ppialign-fable52` | find-network-alignments | 20 | claude-fable-5-2 | 27.7 | 118 | 425 | 185 | 2.01 | 0.09 | 2.82e+17 | 3.91e+12 |
| `agen-swemar12-ppialign-opus55` | find-network-alignments | 20 | claude-opus-5-5 | 14.8 | 111 | 260 | 134 | 1.65 | 0.10 | 1.10e+17 | 1.53e+12 |
| `agen-swemar12-ppialign-sol61` | find-network-alignments | 20 | gpt-6-1-sol | 16.0 | 158 | 166 | 93 | 0.91 | 0.15 | 8.23e+16 | 1.14e+12 |
| `agen-swemar12-ppialign-sol62` | find-network-alignments | 20 | gpt-6-2-sol | 24.6 | 226 | 201 | 107 | 1.04 | 0.24 | 1.07e+17 | 1.49e+12 |
| `agen-swemar12-javalsp-astra` | rust-java-lsp | 20 | gpt-6-astra | 7.6 | 59 | 260 | 130 | 0.96 | 0.16 | 3.06e+17 | 4.25e+12 |
| `agen-swemar12-javalsp-astra62` | rust-java-lsp | 20 | gpt-6-2-astra | 7.9 | 76 | 208 | 105 | 0.78 | 0.20 | 2.22e+17 | 3.08e+12 |
| `agen-swemar12-javalsp-fable52` | rust-java-lsp | 20 | claude-fable-5-2 | 74.0 | 297 | 637 | 197 | 2.14 | 0.20 | 4.41e+17 | 6.12e+12 |
| `agen-swemar12-javalsp-haiku55` | rust-java-lsp | 20 | claude-haiku-5-5 | 98.3 | 263 | 742 | 200 | 4.93 | 0.27 | 8.79e+16 | 1.22e+12 |
| `agen-swemar12-javalsp-opus55` | rust-java-lsp | 20 | claude-opus-5-5 | 56.5 | 283 | 554 | 194 | 2.39 | 0.25 | 3.00e+17 | 4.17e+12 |
| `agen-swemar12-javalsp-sol61` | rust-java-lsp | 20 | gpt-6-1-sol | 9.4 | 81 | 233 | 118 | 1.15 | 0.23 | 1.30e+17 | 1.81e+12 |
| `agen-swemar12-wasmsimd-astra` | wasm-simd | 12 | gpt-6-astra | 2.3 | 34 | 132 | 67 | 0.49 | 0.20 | 1.18e+17 | 2.74e+12 |
| `agen-swemar12-wasmsimd-dsv41flash` | wasm-simd | 12 | deepseek-v4-1-flash-1017 | 14.4 | 147 | 198 | 100 | 2.46 | 0.31 | 1.37e+16 | 3.17e+11 |
| `agen-swemar12-wasmsimd-fable52` | wasm-simd | 12 | claude-fable-5-2 | 30.1 | 90 | 612 | 200 | 2.18 | 0.11 | 4.28e+17 | 9.90e+12 |
| `agen-swemar12-wasmsimd-haiku55` | wasm-simd | 12 | claude-haiku-5-5 | 15.7 | 89 | 341 | 169 | 4.17 | 0.14 | 3.53e+16 | 8.17e+11 |
| `agen-swemar12-wasmsimd-opus55` | wasm-simd | 12 | claude-opus-5-5 | 10.9 | 65 | 347 | 175 | 2.16 | 0.14 | 1.75e+17 | 4.06e+12 |
| `agen-swemar12-wasmsimd-sonnet55` | wasm-simd | 12 | claude-sonnet-5-5 | 40.0 | 126 | 596 | 200 | 2.61 | 0.22 | 2.80e+17 | 6.48e+12 |
| `agen-swemar12-zstd-astra` | zstd-decoder | 12 | gpt-6-astra | 2.6 | 35 | 148 | 75 | 0.55 | 0.26 | 1.37e+17 | 3.18e+12 |
| `agen-swemar12-zstd-dsv41flash` | zstd-decoder | 12 | deepseek-v4-1-flash-1017 | 32.4 | 322 | 201 | 101 | 2.48 | 0.58 | 1.40e+16 | 3.24e+11 |
| `agen-swemar12-zstd-fable52` | zstd-decoder | 12 | claude-fable-5-2 | 67.5 | 210 | 635 | 200 | 2.18 | 0.24 | 4.44e+17 | 1.03e+13 |
| `agen-swemar12-zstd-haiku55` | zstd-decoder | 12 | claude-haiku-5-5 | 27.6 | 110 | 496 | 200 | 4.93 | 0.15 | 5.88e+16 | 1.36e+12 |
| `agen-swemar12-zstd-opus55` | zstd-decoder | 12 | claude-opus-5-5 | 22.0 | 100 | 427 | 193 | 2.38 | 0.09 | 2.31e+17 | 5.34e+12 |
| `agen-swemar12-zstd-sonnet55` | zstd-decoder | 12 | claude-sonnet-5-5 | 114.1 | 310 | 724 | 200 | 2.61 | 0.32 | 3.40e+17 | 7.87e+12 |
| `agen-swemar12-jaxtorch-astra62` | jax-pytorch-rewrite | 8 | gpt-6-2-astra | 50.5 | 393 | 256 | 128 | 0.94 | 0.34 | 2.98e+17 | 1.04e+13 |
| `agen-swemar12-jaxtorch-astra63` | jax-pytorch-rewrite | 8 | gpt-6-3-astra | 11.2 | 105 | 207 | 106 | 0.78 | 0.34 | 2.21e+17 | 7.68e+12 |
| `agen-swemar12-jaxtorch-fable52` | jax-pytorch-rewrite | 8 | claude-fable-5-2 | 76.3 | 149 | 1023 | 200 | 2.18 | 0.11 | 7.15e+17 | 2.48e+13 |
| `agen-swemar12-jaxtorch-gem4neon` | jax-pytorch-rewrite | 8 | gemini-4-neon | 49.9 | 273 | 369 | 183 | 0.75 | 0.05 | 1.29e+17 | 4.48e+12 |
| `agen-swemar12-jaxtorch-opus55` | jax-pytorch-rewrite | 8 | claude-opus-5-5 | 70.2 | 144 | 968 | 200 | 2.46 | 0.13 | 5.36e+17 | 1.86e+13 |
| `agen-swemar12-jaxtorch-sonnet55` | jax-pytorch-rewrite | 8 | claude-sonnet-5-5 | 92.3 | 178 | 1028 | 200 | 2.61 | 0.16 | 4.82e+17 | 1.68e+13 |
| `agen-swemar12-vliw-astra62` | vliw-kernel-optimization | 8 | gpt-6-2-astra | 17.2 | 144 | 236 | 119 | 0.88 | 0.16 | 2.66e+17 | 9.24e+12 |
| `agen-swemar12-vliw-astra63` | vliw-kernel-optimization | 8 | gpt-6-3-astra | 5.9 | 85 | 136 | 70 | 0.51 | 0.17 | 1.24e+17 | 4.29e+12 |
| `agen-swemar12-vliw-gem4carbon` | vliw-kernel-optimization | 8 | gemini-4-carbon | 60.1 | 293 | 404 | 192 | 0.69 | 0.12 | 2.04e+17 | 7.09e+12 |
| `agen-swemar12-vliw-sol62` | vliw-kernel-optimization | 8 | gpt-6-2-sol | 6.0 | 55 | 201 | 110 | 1.07 | 0.14 | 1.08e+17 | 3.76e+12 |
| `agen-swemar12-embedeval-astra` | embedding-eval | 4 | gpt-6-astra | 1.8 | 34 | 109 | 55 | 0.40 | 0.18 | 9.14e+16 | 6.34e+12 |
| `agen-swemar12-embedeval-fable52` | embedding-eval | 4 | claude-fable-5-2 | 24.6 | 106 | 468 | 200 | 2.17 | 0.07 | 3.26e+17 | 2.27e+13 |
| `agen-swemar12-embedeval-haiku55` | embedding-eval | 4 | claude-haiku-5-5 | 8.7 | 48 | 329 | 166 | 4.10 | 0.05 | 3.36e+16 | 2.33e+12 |
| `agen-swemar12-embedeval-opus55` | embedding-eval | 4 | claude-opus-5-5 | 11.5 | 61 | 376 | 187 | 2.30 | 0.06 | 1.98e+17 | 1.38e+13 |
| `agen-swemar12-embedeval-sol61` | embedding-eval | 4 | gpt-6-1-sol | 2.9 | 44 | 126 | 64 | 0.63 | 0.13 | 5.34e+16 | 3.71e+12 |
| `agen-swemar12-embedeval-sonnet55` | embedding-eval | 4 | claude-sonnet-5-5 | 18.7 | 82 | 445 | 197 | 2.57 | 0.05 | 2.07e+17 | 1.43e+13 |
