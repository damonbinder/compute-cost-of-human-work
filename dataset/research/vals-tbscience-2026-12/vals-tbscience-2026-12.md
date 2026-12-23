# Vals AI Terminal-Bench-Science board, December 2026

The board at https://www.vals.ai/benchmarks/terminal-bench-science says "Updated 12/21/2026", and its payload (`/_astro/benchmark_view_terminal_bench_science.CtTywgJ7.json`, metadata `updated: 2026-12-21`) lists 54 entries against the 49 of the 2026-11-19 extract (`../vals-tbscience-2026-11/board-overall.csv`). Six are new runs, none with public per-task records: GPT-6.3 Astra, Claude Opus 5.6, Claude Sonnet 5.6, MiniMax-M4 and two Ergo 1.0 runs. The first three give collection rows under the November recipe; the other three fall more than one standard error below half of the tasks and give none. The board also re-graded 23 existing entries, which moved the board figures that 290 existing rows quote.

The public per-task index (`/_astro/public_trajectories.DM3AZzUA.json`, 41 entries) is unchanged for every entry still on it: the same tasks, pass flags, token counts and trajectory sha256. `build_rows.py` writes the rows and `compare_boards.py` the board comparison.

<a id="board-changes"></a>

## What changed on the board

New keys: `openai/gpt-6.3-astra` (81.429%), `anthropic/claude-opus-5-6` (71.429%), `anthropic/claude-sonnet-5-6` (55.714%), `minimax/MiniMax-M4` (40.000%), `amazon/ergo-1.0` (15.714%), `amazon/ergo-1.0-2026-12-11` (14.286%), `google/gemini-4-neon` and `thinkingmachines/inkling-2-mini`. Two of these are earlier runs under new names: `google/gemini-4-neon` has the same token totals, cost and turns as the November `google/cobalt-c-high-1p00` (input 2,423,786,107 tokens, $13.741423 per test), and `thinkingmachines/inkling-2-mini` the same totals as the November `inkling-mini-1117`, still at 0%. Gone: `tencent/hy4-preview` (1.43% in November, no rows) and the two old keys.

Twenty-two existing entries rose, plus Gemini 4 Neon under its new key, by one to seven tasks of 70, and none fell. Examples: GPT-6.2 Astra 71.429 to 81.429, GPT-6.2 Sol 58.571 to 67.143, GPT-6 Astra 62.857 to 68.571, Gemini 4 Neon 62.857 to 68.571, Claude Fable 5.2 55.714 to 60.000, Claude Opus 5.5 and Sonnet 5.5 47.143 to 50.000, Kimi K3.1 Pro 31.429 to 34.286, Claude Haiku 5.5 10.000 to 11.429. On every changed entry `input_tokens`, `output_tokens`, `cache_read_tokens`, `cost_per_test`, `latency` and `avg_turns` equal the November values; only `accuracy` and `stderr` moved, so this is a re-grade of the same runs. Vals gives no reason. The upstream repository merged verifier fixes to several v0.1 tasks between 2026-11-28 and 2026-12-11.

The added passes cannot be placed on tasks. On the eighteen changed entries with a per-task index, the gains total 30 tasks; in every domain the gain is smaller than the number of tasks it could fall on, and the board counts no fewer passes than the index anywhere. So no per-task row is added or removed, and no existing label changes. The existing rows quote the re-graded board: the per-task rows' closing sentence on the run's overall rate, and the four collection rows' accuracy and standard error, now give the 2026-12-21 figures, and their `source_record` names that board.

<a id="collection-rows"></a>

## Collection rows

The November recipe (`../vals-tbscience-2026-11/vals-tbscience-2026-11.md#collection-rows`), unchanged: tokens per task are the board's measured run totals over 70, `input_tokens - cache_read_tokens + output_tokens`; the attended context is `cache_read_tokens / (70 × avg_turns)`, held at the 200,000 cap and at half the counted tokens; `performance_vs_human = below` under the 0.85 band against completion, with `different_attempt_selection`; cost is the board's `cost_per_test`.

| point_id | Vals entry | Accuracy (%) | SE (pp) | Counted tokens per task | Attended context | compute_flops | Cost per test (USD) |
|---|---|---:|---:|---:|---:|---:|---:|
| agen-tbsci-collection-valsgpt63astra | openai/gpt-6.3-astra | 81.429 | 4.682 | 298,361 | 149,181 | 3.756e17 | 15.185 |
| agen-tbsci-collection-valsopus56 | anthropic/claude-opus-5-6 | 71.429 | 5.438 | 1,352,314 | 200,000 | 7.492e17 | 19.149 |
| agen-tbsci-collection-valssonnet56 | anthropic/claude-sonnet-5-6 | 55.714 | 5.980 | 2,483,939 | 200,000 | 1.165e18 | 15.081 |

Board inputs, from the view payload: GPT-6.3 Astra input 1,184,394,979, cache reads 1,168,974,057, output 5,464,375, 105.3 turns, effort max; Opus 5.6 input 2,904,340,418, cache reads 2,827,670,624, output 17,992,176, 122.3 turns; Sonnet 5.6 input 4,735,950,264, cache reads 4,583,759,642, output 21,685,135, 187.3 turns. The two Anthropic entries carry no reasoning effort in the payload. Worked check for GPT-6.3 Astra: (1,184,394,979 − 1,168,974,057 + 5,464,375) / 70 = 298,361 counted tokens; 1,168,974,057 / (70 × 105.3) = 158,591 cache reads per call, above half the counted tokens, so the context is 149,181. Compute is at the registry records of `../model-priors/december-2026.md`.

GPT-6.3 Astra and, after the re-grade, GPT-6.2 Astra both sit at 81.43%, within one standard error (4.68 pp) of the 85% match edge. Sonnet 5.6 at 55.71% (SE 5.98) is within one standard error of the half-of-human line, as the November Fable 5.2 row was at the same figures.

<a id="human-time"></a>

## Human time

As in November: the 70-task mean of the authors' `expert_time_estimate_hours` at commit `ff55a1b0810a5cc2ebac3ebb007cbe6a26aa2e3b`, 22.187 h or 79,873.71 s, `source_estimate`. The board says it scores "all 70 tasks from upstream v0.1.0".

## Entries without rows

MiniMax-M4 at 40.00% (SE 5.90) is 1.7 standard errors below half the tasks, and Ergo 1.0 at 15.71% and Ergo 1.0 (12/11/26) at 14.29% are further below; Inkling 2 Mini is at 0%. Kimi K3.1 Pro rose to 34.29% (SE 5.71) and is still 2.7 standard errors below. DeepSeek V4.1 Flash is credited 1.43% on the board with no resolved task in its index.
