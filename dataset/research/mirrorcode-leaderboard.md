# MirrorCode leaderboard — whole-program reimplementation, December 2026

862 rows from Epoch's MirrorCode leaderboard cells, on 46 models and 11 target programs, at **2.8e16 to 9.7e19 FLOPs** against **39 to 1,191 hours** of estimated expert time. 658 are `match`: every attempt in the cell reached at least 99% of the target's visible and hidden tests. 204 are `below`: 118 where two of three attempts did, and 86 where one of three did. Compute is converted from Epoch's published median dollar cost per attempt, at each model's own prices, through the per-call token mix of MirrorCode's measured runs; no token counter is published for any leaderboard run, and the run logs could not be reached.

## Shared evidence

### Sources

| What | Where |
|---|---|
| Leaderboard cells | `https://epoch.ai/data/mirrorcode_cells.csv`, fetched 2026-12-22; the data file behind the per-target heatmap on `https://epoch.ai/MirrorCode`, named in that page's chart script `/generated/mirrorcode-solve-grid.js` |
| Leaderboard rows | `mirrorcode.csv` inside `https://epoch.ai/data/benchmark_data.zip`, file dated 2026-12-22 |
| Benchmark page | `https://epoch.ai/MirrorCode`, fetched 2026-12-22 |
| Paper | Adamczewski et al., `https://arxiv.org/abs/2606.30182`, v2 of 2026-07-17, still the latest version |
| Pricing | `research/cost/list-prices.csv`, and for every other model `mirrorcode-leaderboard/prices.csv`: one sheet per model, the page, its capture date and the run date it covers |
| Donor run records | the 19 MirrorCode preliminary records behind `research/mirrorcode.md`, from `https://github.com/epoch-research/MirrorCode-data` (no commit since 2026-04-06) |
| Paper cost figures | Tables 8 and 9 of the paper: mean dollars and model calls per attempt on the released scaffold |
| Arithmetic | `mirrorcode-leaderboard/build_rows.py`; the leaderboard-to-registry map is `mirrorcode-leaderboard/model-map.csv` |

**The logs are not reachable.** 27 of the 58 leaderboard rows link an Inspect `.eval` log. The `production-public` S3 bucket returns AccessDenied on every one, the `staging-public` bucket that served the Epoch SWE-bench logs returns 403 on all 27 IDs, and `logs.epoch.ai` answers with a WAF captcha. No per-run token counts are therefore available, which is why compute goes through dollars.

### What the leaderboard measures

Epoch's headline metric is "MirrorCode (ML, +Private, 2L)": the 15 target programs of the Medium and Large buckets, each in two implementation languages (Go and Ada, except gotree in Ada and Python and cprepro in Go and Python, per the cells file), 30 tasks, each run three times at "a budget of 10 billion tokens and 7 days per attempt, using high reasoning effort where the API supports it" (page footnote 2). The task, sandbox and completion criterion are those of `research/mirrorcode.md#the-work-unit`: execute-only access to the reference program, its docs and visible tests, no internet, and byte-identical output on visible and hidden tests.

The cells file has one line per model, target and language: `n` attempts scored, `solved_100` and `solved_99` (attempts at 100% and at 99% or more of all tests), `median_cost` per attempt in USD, and Epoch's run ID. Its solve counts reconcile with the leaderboard's `mean_score`, which is `solved_100 / n` summed over the 30 cells: 50 of the 51 models match exactly, and `gpt-5.6-sol_high` gives 18/88 against 0.2, i.e. Epoch scores its two missing attempts as failures. Seven leaderboard rows (`_high` effort runs from August and September) have no cells and produce nothing here.

The file gives no per-attempt pass fraction and no per-attempt cost, only the cell's median.

### Work unit and statistic

One leaderboard cell: one model reimplementing one target in one language, three attempts. `compute_statistic` is `median`, Epoch's statistic, over all attempts (`compute_subset = all`, `ai_attempts = 3`).

<a id="cost-to-tokens"></a>
### Cost to tokens

The dataset counts fresh input, cache writes and output, and excludes cache reads. A dollar figure mixes all four at different prices, so converting it needs the run's token mix per model call. The MirrorCode runs whose counters are public are the preliminary records, and ten of them are on Opus 4.6. Pooled over those ten runs (29,711 calls), a call averages a prefix of P = 96,900 tokens, of which u = 1,216 are new input, and returns o = 301 output tokens; 52.7% of the new input is written to cache. That is 98.7% of input read from cache, and output is 0.31% of all tokens.

The leaderboard runs are on the released scaffold, which gates submission and runs at a 10-billion-token budget, while the donor runs used the paper's prototype scaffold at 1 billion. The paper's own cost figures fix the leaderboard's mix more closely than any transfer from another benchmark could. For Opus 4.7 it says "10 billion tokens cost roughly $6,000", $0.60 per million total tokens, and its largest Opus 4.7 run (4.9 billion tokens) cost at most $2,846 (Table 8), at most $0.58 per million. The vendor cache shares on Terminal-Bench 4.1 cannot reach these: at Opus prices the 17 Anthropic runs' mixes cost $0.73 to $1.47 per million, and a 96.9% read share costs more than $0.60 even with no output. The same sentence of the paper also says "output was typically only 2–3% of usage", which the cost figure contradicts (a 2.5% output share alone costs at least $0.99 per million at Opus 4.7 prices) and Table 8 does not support, so it is set aside. The rows barely depend on output per call: doubling it moves tokens by 1% to 15%.

Two readings of the mean prefix remain, both keeping the measured new input and output per call:

- **96,900**, measured on the ten donor records. At Opus 4.7 prices this mix costs $0.640 per million total tokens, 10% above the paper's ceiling.
- **130,100**, the prefix at which the same cadence reproduces the paper's Opus 4.7 cost per call on the released scaffold: $106 per attempt (Table 8) over 1,034 calls (Table 9), $0.1025 a call. The paper's dollars are per Opus 4.7 token, and Anthropic's pricing page says Claude 4.7 and later count about 30% more tokens for the same text, so the cadence is scaled by 1.3, which gives a prefix of 169,100 in Opus 4.7 tokens and 130,100 in the donor's. This mix costs $0.605 per million, matching the paper's rough figure.

The central is their geometric mean, **112,300**, and the bar takes each end. The paper's Gemini 3.1 Pro figures do not fit this geometry: its $162 per attempt over 3,118 calls implies a prefix of about 230,800 at the donor's cadence, but with Gemini's doubled rates above 200,000 the mix then costs more than its own ceiling of $0.27 per million. No single prefix fits both Gemini figures at the donor's cadence, and Gemini's own output per call is the likeliest difference, so they do not move the bar.

Per call, at the row model's sheet,

$$
c(P) = (P - u)\,p_{cr} + u\big((1-w)\,p_{in} + w\,p_{cw}\big) + o\,p_{out}
$$

$$
\text{tokens} = \text{median cost} \times \frac{u + o}{\overline{c}}
$$

where $\overline{c}$ is the mean of c over prefixes spread evenly on [0, 2P], since the context grows from near empty after each compaction. Where a sheet charges no cache write, uncached input bills at the input price. For Claude 4.7 and later (Opus 4.7, 4.8, 5 and 5.5, Sonnet 5 and 5.5, Haiku 5.5, Fable 5, 5.1 and 5.2), P, u and o are taken in the model's own tokens, 1.3 times the donor's; this leaves tokens per dollar unchanged and moves the attended context and Haiku's tier threshold, which are in the model's own tokens. Other vendors' tokenizers are not published, and their rows stay in donor units.

**Long-context tiers.** Where a sheet bills a whole request at higher rates once its prompt passes a threshold, the calls above it on the same spread pay those rates:

| Sheets | Threshold | Higher rates | Calls over, central | At 96,900 | At 130,100 |
|---|---:|---|---:|---:|---:|
| Haiku 5.5 | 100,000 own tokens | five times every rate | 66% | 60% | 70% |
| Grok 4.5, 4.6 and 4.7; Muse Ember; Gemini 3.1 Pro | 200,000 | the sheets' own | 11% | 0% | 23% |

OpenAI's 272,000 tier is never reached.

**Prices.** Every sheet is the model's own at the run's start date, from `research/cost/list-prices.csv` or `mirrorcode-leaderboard/prices.csv`, except three read later: Muse Wonder and Muse Ember from the live page on 2026-12-22, and Fable 5.2 from its launch sheet. Sonnet 5.5 is priced at its launch cache-hit rate of $0.20, in force when Epoch's run started. The Qwen3.8 Max models are priced on implicit caching at 20% of the input rate, because implicit caching is automatic and Alibaba publishes no explicit hit price for them. DeepSeek's off-peak discount is blended over a week, 1.208 times the off-peak rates. The leaderboard's Gemini 3.7 Flash entry calls the endpoint that served Gemini 3.8 Flash on the run date, so its rows are on `gemini-3-8-flash`, with point IDs ending `-3-7-endpoint`, at Gemini 3.8 Flash's 2026-10-21 sheet; the DeepSeek V4.1 Flash entry is on the 1017 weights it served on the run date.

**Compute.** `compute_flops = 2N × tokens + 4 L d × ctx × tokens`, with the attended context ctx = min(P, 200,000, tokens / 2): 112,300 at the central (96,900 and 130,100 at the ends), and 146,000 (126,000 and 169,100) for Claude 4.7 and later. The prefix is a per-source mean from call counts, which `COLUMNS.md` ranks above the cache-implied route.

**Range.** Each end is recomputed with its own tokens and its own context, at the model's `active_parameters_low` and `_high` and the attention shape the registry's rule gives there. A shorter prefix means more tokens but less attention per token, so the two prefix readings move compute by a few percent, and the parameter band sets most of the bar: the median bar spans a factor of 4.8, from 1.01 to 9.1. The bar does not cover differences in per-call cadence between models.

`ai_cost_usd` is Epoch's median and `ai_cost_basis` is `reported`. `ai_cost_date` is the leaderboard's `Started at` date for the model's run.

<a id="human-time"></a>
### Human time

The recipe is `research/mirrorcode.md#human-baseline`, unchanged: gotree takes the mean of four contributors' estimates, 8.25 weeks at 40 active hours, 330 hours (`source_estimate`, no range), and every other target transfers that at 19.52 active hours per 1,000 reference lines of code (`llm_estimate_judgment`). Reference LoC are paper Table 3's printed values, which are rounded (gotree keeps its exact 16,905 from the preliminary blog). Test counts are Table 4's visible plus hidden.

The range takes the extremes over the alternatives the existing note names: effort exponents 0.8 and 1.2 normalized at gotree, and the transfer by test count at 0.1649 hours per case. The existing note rejects the test-count proxy as a co-equal transfer because it makes pkl cheaper than gotree, and still uses it in cal's range. These rows apply one rule consistent with both uses: the test-count figure enters the range only where it is at or above Epoch's own soft lower bound of 20 hours per 2,000 LoC (paper footnote 7). It enters for cal and choose under that rule, as before.

| Target | LoC | Tests | Hours | Low | High | Soft lower bound | Test transfer | In range |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| ruff | 250000 | 822 | 4880.2 | 2847.4 | 8364.2 | 2500.0 | 135.6 | no |
| pkl | 61000 | 770 | 1190.8 | 921.2 | 1539.2 | 610.0 | 127.0 | no |
| giac_subset | 31000 | 237 | 605.1 | 536.0 | 683.2 | 310.0 | 39.1 | no |
| cprepro | 27000 | 1310 | 527.1 | 479.9 | 578.8 | 270.0 | 216.0 | no |
| texmacros | 18000 | 250 | 351.4 | 347.0 | 355.8 | 180.0 | 41.2 | no |
| gotree | 16905 | 2001 | 330.0 | — | — | 169.1 | 330.0 | — |
| mailauth | 16000 | 1553 | 312.3 | 256.1 | 315.8 | 160.0 | 256.1 | yes |
| brotlid | 13000 | 195 | 253.8 | 240.8 | 267.5 | 130.0 | 32.2 | no |
| wren_cli | 7800 | 1547 | 152.3 | 130.4 | 255.1 | 78.0 | 255.1 | yes |
| nonogrid | 5900 | 601 | 115.2 | 93.3 | 142.2 | 59.0 | 99.1 | yes |
| sed | 4100 | 794 | 80.0 | 60.3 | 130.9 | 41.0 | 130.9 | yes |
| tssql | 2100 | 258 | 41.0 | 27.0 | 62.2 | 21.0 | 42.6 | yes |
| bib2json | 2000 | 136 | 39.0 | 22.4 | 59.8 | 20.0 | 22.4 | yes |

Two targets' printed LoC cover more than MirrorCode tests. ruff's 250k is the whole tool while "only the linter is tested", and giac_subset was moved from L to M "because we only test two difficult subsets rather than the whole program" (paper, Table 3 and the bucket list under it). Their transferred hours overstate the task. bib2json's 2.0k is the authors' own selection of the relevant pandoc code.

private_M and private_L publish no LoC, language or description, so no human time can be transferred.

`human_skill` is `expert`, `human_time_subset` and `human_attempts` are `not_applicable`, as on the existing rows.

### Performance labels

The human target is a complete pass. The leaderboard publishes, per cell, how many of the three attempts reached 99% of all tests. A cell where every attempt did is `match`, whichever of them reached 100%; one cell has a single attempt, which did, and is `match` with its note saying so. A cell where two of three did is `below`: its solve ratio of 0.67 sits under the 0.85 match edge and within one standard error (0.27) of it, which its note says. A cell where one of three did is `below` under the close-call rule, at 0.33 within one standard error of the 0.5 exclusion line, which its note also says. Cells where none reached 99% have no row: without a pass fraction there is no evidence that the job was basically done.

`comparison_issues` is `none_identified`, as on the existing gotree and cal rows: the hidden tests ran on every target in this set.

### Cells without rows

Of Epoch's 1,530 cells, 394 had no attempt at 99% and 169 are on the private targets, which publish no size or description, so no human time can be transferred. GPT-6.2 Astra's 25 cells carry a cost of zero (it was run before launch) and Hunyuan's 21 carry none, so neither has a dollar figure to convert. GPT-Ada has no published price. ruff's reference size is the whole tool while "only the linter is tested", and giac_subset tests two subsets of the whole program, so their line-count human times overstate the task and they have no rows.

### Tasks

Rows join the task of their target, `reimplement-<target>-from-its-behavior-alone`, and take its text. gotree's cells are in Python and Ada, so its text names no language.

| Target | Rows | match | below | Frontier row | FLOPs |
|---|---:|---:|---:|---|---:|
| bib2json | 92 | 84 | 8 | `agen-mirrorcode-lb-bib2json-go-muse-ember` | 9.08e+16 |
| brotlid | 85 | 49 | 36 | `agen-mirrorcode-lb-brotlid-ada-grok-4-6` | 5.80e+16 |
| cprepro | 86 | 74 | 12 | `agen-mirrorcode-lb-cprepro-python-gpt-6-astra` | 4.32e+17 |
| gotree | 87 | 68 | 19 | `agen-mirrorcode-lb-gotree-python-gpt-6-luna` | 1.50e+17 |
| mailauth | 60 | 40 | 20 | `agen-mirrorcode-lb-mailauth-go-gemini-4-neon` | 2.30e+17 |
| nonogrid | 90 | 61 | 29 | `agen-mirrorcode-lb-nonogrid-ada-claude-haiku-5-5` | 3.66e+16 |
| pkl | 42 | 11 | 31 | `agen-mirrorcode-lb-pkl-go-gpt-6-1-terra` | 3.27e+18 |
| sed | 61 | 37 | 24 | `agen-mirrorcode-lb-sed-go-claude-haiku-5-5` | 1.13e+17 |
| texmacros | 80 | 73 | 7 | `agen-mirrorcode-lb-texmacros-go-gpt-6-2-sol` | 1.53e+17 |
| tssql | 95 | 86 | 9 | `agen-mirrorcode-lb-tssql-go-gpt-5-6-luna` | 4.64e+16 |
| wren_cli | 84 | 75 | 9 | `agen-mirrorcode-lb-wren-cli-go-gpt-6-luna` | 1.41e+17 |

Two of these frontiers rest on the central prefix: at the 96,900 end bib2json goes to GPT-6 Luna and brotlid to Haiku 5.5, and at the 130,100 end bib2json goes to Grok 4.5. The other nine hold at both ends.

### Model records

`qwen3.8-max` is the August launch of the model the registry carries as `qwen3.8-max-0902`, and copies that record (`model-priors/december-2026.md#qwen3.8-max`). The DeepSeek V4.1 Flash 1017 rows use the record's 10B, which fits these calls' input share of about 80%.
