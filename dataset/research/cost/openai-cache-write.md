# OpenAI's cache-write charge — when it started, who it touches, and what it is worth

## TL;DR

**OpenAI charges 1.25x the uncached input rate for a cache write on GPT-5.6 and later, and on
nothing else.** The Cache writes column reached `developers.openai.com/api/docs/pricing` on
**2026-07-09**, GPT-5.6 launch day: the 2026-07-07 capture has no such column anywhere on the
page, and the 07-09 capture carries it in every tier table with a rate on the three GPT-5.6 rows
and `-` on gpt-5.5, gpt-5.5-pro, the whole 5.4 line and every older model. The prompt-caching
guide states the same split as a rule — "For GPT-5.6 and later, cache writes cost 1.25x the
standard, uncached input-token rate" against "No additional cache-write charge" for GPT-5.5 and
for "Other earlier models". GPT-4o, o1, o3, GPT-4.1 and the whole GPT-5 through GPT-5.5 ladder
never carried it.

**Writes are reported.** On GPT-5.6 and later there is a counter,
`usage.input_tokens_details.cache_write_tokens`, and `input_tokens` partitions into three
disjoint buckets — ordinary, cached-read and written — each billed at its own rate. The charge is
not additive. **But no harness or leaderboard behind any row in this dataset records that
counter**, so in practice writes sit invisibly inside each row's uncached-input residual and
**no row can be repriced exactly; every one can only be bounded.**

**The bound is 25% of each exposed row's input-rate term.** [list-prices.csv](list-prices.csv)
carries a `cache_write_usd_per_m` on seven rows (the six GPT-5.6 windows and GPT-6 Astra) and is
blank on the other 53 OpenAI rows, where blank means the page prints `-`. Eleven rows priced at
list rates are on a GPT-5.6 or GPT-6 endpoint dated after the charge began. Their bound is at
most 7.68% of `ai_cost_usd` and at most $0.074.

## What OpenAI charges, and since when

| Window | Cache writes column on the pricing page | Models carrying a rate | Multiple | Evidence |
|---|---|---|---|---|
| to 2026-07-07 | absent | — | — | Wayback capture of the pricing page, 2026-07-07 |
| 2026-07-09 onward | present in Standard, Batch, Flex and Fast mode | GPT-5.6 Sol, Terra, Luna | 1.25 | Wayback capture, 2026-07-09 |
| 2026-08-07 onward | same | + GPT-5.6 Cyber | 1.25 | Wayback capture, 2026-08-22, Cyber table: $12.50 / $1.25 / $15.625 / $75.00 |
| 2026-09-03 onward | same | + GPT-6 Astra | 1.25 | live page, read 2026-09-13 |

Six captures of the same URL fix the boundary and the scope:

- **2026-06-05** and **2026-07-07**: the Flagship table is Model / Input / Cached input / Output.
  There is no Cache writes column anywhere on the page, in any tier tab.
- **2026-07-09**, the day the GPT-5.6 family was released: Model / Input / Cached input / **Cache
  writes** / Output, in the Standard, Batch, Flex and Priority tabs alike. `gpt-5.6-sol` $5.00 /
  $0.50 / **$6.25** / $30.00, `gpt-5.6-terra` $2.50 / $0.25 / **$3.125** / $15.00, `gpt-5.6-luna`
  $1.00 / $0.10 / **$1.25** / $6.00. On the same table, `gpt-5.5`, `gpt-5.5-pro`, `gpt-5.4`,
  `gpt-5.4-mini`, `gpt-5.4-nano` and `gpt-5.4-pro` print `-` in that column.
- **2026-07-29**, **2026-08-21**, **2026-08-22**: the column persists and tracks the two GPT-5.6
  repricings at 1.25x throughout — Terra $3.125 to $2.50, Luna $1.25 to $0.25, Sol $6.25 to $5.00
  when the promotion landed. Long context is 2x on writes as on input; Batch and Flex are half,
  Fast mode double.
- **2026-09-13 live**: the full All-models table carries the column for every model on the page
  and a rate for exactly five — `gpt-6-astra`, the three `gpt-5.6` models and `gpt-5.6-cyber`.
  `gpt-5.5-cyber`, `gpt-5.2`, `gpt-5.1`, `gpt-5`, `gpt-5-mini`, `gpt-5-nano`, `gpt-4.1` and its
  mini and nano, `gpt-4o`, `gpt-4o-2024-05-13`, `gpt-4o-mini`, `o1`, `o1-pro`, `o3`, `o3-pro`,
  `o4-mini`, `o3-mini`, `gpt-4-turbo`, `gpt-4-0613`, the 3.5-turbo line, `davinci-002` and
  `babbage-002` all print `-`. The Multimodal, Image, Specialized and Finetuning tables have no
  such column at all.

The prompt-caching guide (read 2026-09-13) states it as a model-generation rule rather than a
per-model fact, which is what makes the 2024-2025 models safe to leave blank without a capture
of every historical sheet: its model-comparison table gives "Cache write charge — 1.25x the
uncached input-token rate" for "GPT-5.6 and later" against "No additional cache-write charge" for
both "GPT-5.5 and GPT-5.5 Pro" and "Other earlier models".

**Artificial Analysis corroborates the scope independently.** Its model records carry a
`cacheWritePrice` field. Its Terminal-Bench 2.1 records give $12.50 for `gpt-6-astra` and its
high and medium variants, $5.00 for `gpt-5-6-sol` and `gpt-5-6-sol-xhigh`, $2.50 for
`gpt-5-6-terra` and $0.25 for `gpt-5-6-luna` — 1.25x each model's input rate. Its APEX-Agents
records give the same $2.50 and $0.25 for Terra and Luna and **null for `gpt-5-5` and
`gpt-5-4`**. That is a second party reading the same sheet the same way, boundary included.

## How a written token is reported

The guide's own cost snippet is the specification:

```
input_tokens        = usage.input_tokens
cached_tokens       = usage.input_tokens_details.cached_tokens
cache_write_tokens  = usage.input_tokens_details.cache_write_tokens
ordinary_input      = input_tokens - cached_tokens - cache_write_tokens
```

Three consequences matter for pricing a row.

1. **A counter exists.** `cache_write_tokens` is a real field on GPT-5.6 and later, so a harness
   that wanted to price exactly could.
2. **The buckets are disjoint and the charge is not additive** — "input tokens use the
   uncached-input, cached-input, or cache-write rate". A written token is billed once, at 1.25x,
   instead of once at 1.0x. The delta a naive pricing misses is therefore **0.25x the input rate
   on the written tokens only**, never 1.25x.
3. **A harness that records only `input_tokens` and `cached_tokens` hides its writes inside its
   uncached residual.** That is the situation for every row in this dataset. Artificial Analysis
   publishes `input`, `cacheableInput`, `answer` and `reasoning` and no write counter; the
   ALE-Bench leaderboard publishes input, output and a billed cost and no cache counters at all;
   the ARC-AGI-3 recordings carry `cached_tokens` in a reporting-only field with no write
   counter. **So no exact repricing is available for any row, only the bound.**

Two structural facts cut the other way, and they make the bound loose rather than a likely
value. Writes are capped at **four per request**, and a reused prefix refreshes its lifetime
**without another write charge** — so in a long agent rollout with a stable prefix, the written
fraction of uncached input falls as the rollout goes on. A cache hit rate of 0.993, which is what
AA reports for the GPT-5.6 and Astra runs here, is exactly the regime where writes are a small
and shrinking share.

## Method for the bound

For each affected row: **bound = 0.25 x (the row's input-rate term)**, where the input-rate term
is the part of `ai_cost_usd` that prices tokens at the gross input rate. Every row's stored
`ai_cost_usd` reproduces to floating-point exactness from its token counters and the rates in
`list-prices.csv` for the window its `ai_cost_date` selects, so the term being scaled is the term
actually inside the row.

The two families of row differ only in how the uncached-input count is recovered:

- **ALE-Bench (4 rows).** Per-sample input from the leaderboard, minus the cache reads inverted
  from the gap between gross list price and billed cost (see [ale-bench.md](../ale-bench.md)),
  times the 15 samples that make the row's work unit.
- **Terminal-Bench (7 rows).** AA's `input_tokens` minus `cacheable_input_tokens`, divided by 267
  trials.

Rows on OpenAI endpoints that predate 2026-07-09, or whose model is GPT-5.5 or older, have a
bound of exactly zero. [openai-cache-write.csv](openai-cache-write.csv) carries the per-row
bounds, with the zero-bound rows and their reason.

## The exposed rows

Every figure is USD for the row's own work unit. The max understatement is the ceiling if every
uncached input token had been a cache write.

| point_id | model | ai_cost (USD) | input-rate term (USD) | max understatement (USD) | share of cost (%) |
|---|---|---|---|---|---|
| agen-alebench-short-luna56max | gpt-5-6-luna | 1.04010 | 0.090866 | 0.022716 | 2.18 |
| agen-alebench-short-sol56max | gpt-5-6-sol | 15.02566 | 0.297830 | 0.074458 | 0.50 |
| agen-alebench-short-terra56max | gpt-5-6-terra | 14.45109 | 0.015110 | 0.003777 | 0.03 |
| agen-alebench-short-astra6max | gpt-6-astra | 42.25162 | 0.085108 | 0.021277 | 0.05 |
| agen-tbench21-aa-gpt56luna | gpt-5-6-luna | 0.01689 | 0.001172 | 0.000293 | 1.74 |
| agen-tbench21-aa-gpt56sol | gpt-5-6-sol | 0.17060 | 0.028923 | 0.007231 | 4.24 |
| agen-tbench21-aa-gpt56sol-xhigh | gpt-5-6-sol-xhigh | 0.11992 | 0.021807 | 0.005452 | 4.55 |
| agen-tbench21-aa-gpt56terra | gpt-5-6-terra | 0.18120 | 0.023168 | 0.005792 | 3.20 |
| agen-tbench21-aa-gpt6astra | gpt-6-astra | 0.37415 | 0.083615 | 0.020904 | 5.59 |
| agen-tbench21-aa-gpt6astra-high | gpt-6-astra-high | 0.19766 | 0.055373 | 0.013843 | 7.00 |
| agen-tbench21-aa-gpt6astra-medium | gpt-6-astra-medium | 0.13705 | 0.042080 | 0.010520 | 7.68 |

## What this does not cover

**Rows whose cost basis is `reported` on GPT-5.6 or GPT-6 endpoints are not bounded here, but
the same arithmetic reaches some of them.** They include nine ARC-AGI-3 Astra rows, Portal and
Factorio. A `reported` figure that an operator read off an invoice is unaffected by definition.
A `reported` figure that a harness computed from its own token counters and its own price table
is a list-price reconstruction under a different label, and it understates by the same
25%-of-the-input-term ceiling if that price table has no write key. ARC's cost model has exactly
three keys — `date`, `input`, `output` — so the nine ARC rows are in the second category. Their
exposure is small for the same reason the ALE-Bench Astra row's is: their input share is a few
percent of a reasoning-dominated bill.

**Long-context output.** In `list-prices.csv`, the `gpt-6-astra` row's `long_context_rule` says
"long context input 20.00 / output 100.00 above the short-context window". The live page's
long-context Astra output is **$75.00**, not $100.00 — 1.5x, not 2x, and OpenAI's own Astra price
statement reads "2x input and cache rates and 1.5x output". Input, cached input and cache writes
are 2x; output is 1.5x on every model that has a long-context tier (Sol $20.00 to $30.00, Terra
$12.00 to $18.00, Luna $1.20 to $1.80, Astra $50.00 to $75.00). Nothing in this dataset prices an
Astra long-context request, so no row moves.

## Reproducing

`list-prices.csv` is regenerated by [build_list_prices.py](build_list_prices.py), which carries
the seven cache-write values inline with a comment recording the 2026-07-09 boundary:

```
python3 cost/build_list_prices.py MODELS_CSV MODELS_CSV cost/list-prices.csv
```
