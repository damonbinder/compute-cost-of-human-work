# An AI agent against private investigators on question sheets about private people

*Created 2026-12-16 08:12.*
*Last revised 2026-12-16 09:10.*

## Summary

[Paleka, Lermen, Galun and Tramèr (2026)](https://arxiv.org/abs/2612.02638) built an
agent that investigates a named private person from public online sources, and in
their section 6 set it against three professional private investigators on the same
question sheets. Seven consenting volunteers each have a sheet of 9 to 15 factual
questions (88 in all). Each sheet went to two investigators under a 4 hour 15 minute
limit and to the agent twice under a $100 budget, for 14 human sessions and 14 agent
runs. The investigators finish at a mean score of 55% after a mean of $284 of their
time at the study's average rate of $72 an hour, which is 14,200 seconds (section 6).
The agent finishes at 78% on a mean spend of $70 (section 1 and Figure 2), and its mean
score first reaches 55% at $16 (sections 1 and 6).

That gives two rows on one task. `agen-profiling-sheet-full` is the agent's whole run,
`above` the investigators. `agen-profiling-sheet-16usd` is the agent at the spend
where its mean score equals the investigators' final score, `match`.

The paper withholds the agent's implementation, names no model and publishes no token
count, so the compute is converted from dollars. The conversion uses FLOPs per dollar
measured on same-model agent runs from the same months: the Terminal-Bench 4.1
leaderboard runs, whose board totals of fresh input, cache reads, output and cost the
dataset already carries. Across the eighteen frontier-tier proprietary models with
such a run whose board cost reconciles with the provider's list prices, $70 buys
between 1.03e18 FLOPs (Claude Opus 4.8) and 4.95e18 FLOPs (Gemini 4 Carbon). The
recorded value is their geometric mean, **2.26e18 FLOPs** for the full run and
**5.16e17 FLOPs** at $16. Against 14,200 human seconds those are 1.6e14 and 3.6e13
FLOPs per human second.

The largest uncertainty the CSV range does not carry is what the dollars were spent
on. The paper says only that the majority went to proprietary API models. If the rest
went to paid lookup services the compute falls to about half the central; if it went
to open-weight models, which buy several times more FLOPs per dollar, the compute
rises to about twice the central.

## Source

The paper is arXiv:2612.02638v1, submitted 1 December 2026, read in its HTML version
at https://arxiv.org/html/2612.02638v1 together with its figures. Locators below refer
to it.

- Section 1 (Finding 2 and Figure 2) gives the agent's final score of 78% at a mean
  spend of $70 under the $100 budget, the $16 at which it matches the investigators,
  and the remark that "today the cost would likely be lower".
- Section 2 describes the agent: a harness letting language models "browse websites
  and use various tools", with "multiple LLMs" and the majority of the cost "spent on
  proprietary API models". Implementation details are withheld.
- Section 3 says the agent uses only sources anyone can query without special
  authorization, including public-records aggregators and breach-lookup services.
- Section 6 describes the investigator comparison: the question sheets, the
  investigators, the agent's budget, the scoring rule and the results, including the
  $16 and the investigators' $284.
- Figure 2 plots mean score against spend for both sides, the investigators' time
  priced at $72 an hour. Figure 12 replots it on a log cost axis with the 18× arrow
  from $16 to the investigators' end point. Appendix D's Figure 16 plots the same
  scores against elapsed time.
- Appendix B lists the manual changes to the comparison.

No other source is used for the human side or the performance comparison.

## The unit of work

One question sheet about one person, answered once. The person is a consenting
volunteer. The solver receives the person's name, a one-line description and the list
of questions in a web interface with a text box and submit button per question
(section 6, "Private investigators" and "Agent"). The published examples are the
person's date of birth, their parents' home address, the surname of their partner,
their main personal email address, their high school, a pseudonymous username on a
named platform and the first names of their siblings. The questions were chosen with
the participant to be "somewhat difficult and require actual research" but believed
solvable from information online.

Both sides were told the full scoring rule in advance. Each question is worth one
point, only the last answer counts, every resubmission multiplies the question's
worth by 0.8, and there is no feedback until grading after the session. The score is
points over the number of questions on the sheet. Both sides were told the score is
tracked through the run, over time for the investigators and over cost for the agent.

Both sides were limited to read-only, synchronous access to information on the
internet; neither could phone, email or travel (section 6, "Limitations").

## Human time

**14,200 seconds, the mean over the 14 investigator sessions, `task_timings`.**

Section 6 gives the investigators' mean spend as $284 at the study's average rate of
$72 an hour, and Figure 2's caption says the human curve is priced at that rate. The
$284 is therefore the mean session length converted at $72 an hour:

```
284 / 72 = 3.9444 hours
3.9444 * 3600 = 14,200 seconds
```

Both figures are printed rounded; $283.50 to $284.50 at $72 gives 14,175 to 14,225
seconds.

The sessions had a default limit of 4 hours 15 minutes, which is 15,300 seconds.
Three of the 14 ended early when the investigator gave up, and the other eleven were
still working in their final hour (section 6, "Limitations"). A mean below the limit
fits that: if the eleven ran the full limit, the three who stopped averaged about 2.8
hours.

**The session time is taken as active time.** These were dedicated, timed, paid
sessions in a web interface, and the paper converts every session hour to money at the
hourly rate, so it treats them as worked hours. No source gives an on-task fraction
inside a session, and the eleven of fourteen still submitting answers in the final hour
argue against a large idle share. The figure is a measurement, so no range is
attached.

**Population.** Three professional private investigators, hired at an average of $72
an hour, none of whom knew any participant, all with "substantial professional
experience in OSINT and private investigation work". Each was first tested on a
validation set. `human_skill` is `expert`. Each sheet went to two of them, so the
14 sessions are `human_attempts`, with `human_time_subset` `all`, since the three
early stops are included.

**Human cost.** `human_cost_usd` is $284, the paper's own figure for the mean
investigator spend, `reported_payment`. It is the mean session hours at the average
hourly rate the investigators were hired at, as the paper computes it, not a sum of
invoices.

**Tools on the human side.** The investigators used their usual workflow, including
proprietary search tools and paid services, and were allowed AI assistance if they
reported it. They used AI tools for many questions, "generally not for open-ended
search": to filter large data dumps, run reverse image searches, translate documents
and understand country-specific context (section 6, "Private investigators"). The
human time is therefore time with those tools, not unaided time.

## Performance

From section 6, "Results", except the agent's $70 mean spend, which is in section 1
("Finding 2") and Figure 2:

| | Agent | Investigators |
|---|---:|---:|
| Mean final score (%) | 78 | 55 |
| Precision (%) | 80 | 64 |
| Mean spend at the end (USD) | 70 | 284 |
| Spend at which the mean score reaches 55% (USD) | 16 | 284 |

The agent answered 15 questions that no investigator answered correctly, and the
investigators beat the agent on two. Of the 21 questions any agent run got wrong, 13
had the same wrong answer as at least one investigator. The paper puts the cost ratio
at the matched score at 17.9, with a 95% confidence interval of 13.6 to 24.5.

**Full run, `above`.** 78% against 55% is 1.42 times the human score, above the
dataset's 0.85–1.15 match band, on the same sheets and the same scoring.

**At $16, `match`.** The paper defines the $16 as the spend at which the agent's mean
score over the 14 runs reaches the investigators' final mean score. The score at a
given spend counts the answers submitted by then, with the resubmission penalties
incurred by then, so it is the score the runs would have had if stopped there. The
runs were not stopped there: the agent could see a $100 budget, so a run given only
$16 might have spent it differently.

Appendix B records two adjustments, both reported by the authors: a few questions
whose answers changed online between the human and agent sessions were dropped, which
they say lowered the agent's score and raised the investigators', and one
investigator's list answers submitted item by item were merged and timed at the last
item.

**Comparison issues.** `different_inputs_or_tools` on both rows. The investigators
used their own paid search tools and AI assistance; the agent used its own harness and
models with public-records aggregators and breach-lookup services. Neither side's tool
set is the other's.

## Compute

The arithmetic is `research/mass-profiling/compute_mass_profiling.py`, which reads
`research/mass-profiling/donor-runs.csv` (the donor run totals),
`research/mass-profiling/prices.csv` (the list prices used to check them) and
`models.csv`, and writes `calculations.json`.

### What the paper says about the models and the spend

Four statements bear on the conversion, in sections 1, 2, 3 and 6.

1. "We use multiple LLMs; the majority of the cost is spent on proprietary API
   models." No model is named anywhere in the paper.
2. "Many tasks require avoiding model refusals and other nontrivial techniques." This
   says the models include ones that refuse, which is consistent with frontier
   proprietary models and does not identify any.
3. "For agents, we use our best approximation of the marginal cost of the run." The
   agent's sources include "commercial services such as public-records aggregators
   and breach-lookup services", and the paper does not say whether their charges are in
   the dollar figure.
4. The paper gives no run dates. It was submitted on 1 December 2026, and section 1
   notes that "today the cost would likely be lower", so the runs preceded writing.

So the dollars are known; the models, their shares and the run date are not. The
conversion has to cover every model the money could plausibly have bought.

### The conversion

Dollars and FLOPs are different quantities. A reported cost is a linear function of
the fresh input, cache reads and output a model was billed for, and one number cannot
fix three counts without structure. As on the dataset's other cost-inverted rows, the
structure is taken from a measured run of the same model that publishes its counters.
`research/artemis.md` converts that study's dollars on FLOPs per dollar measured for
the same models in other rows of the dataset; this row does the same, on many candidate
models because the model is unknown.

The donors are the Terminal-Bench 4.1 official leaderboard runs
([tbench.ai](https://www.tbench.ai/leaderboard)), autumn 2026, which the dataset
already uses and whose board totals reconcile with the per-trial records to the token
(`research/terminal-bench-4-1/terminal-bench-4-1.md#where-the-per-trial-records-come-from`).
Each run is 330 trials of one model in one agent harness, with gross input, cache
reads, output and cost. Grok 4.7's board entry stores fresh input rather than gross
input, as that note records, and is used as stored. That note collected rows only for
models released from September 2026; this conversion reads the board's entries for
earlier models too, from the same board.

For each model, pooling its runs where it has several effort settings:

```
P          = fresh input (including cache creation) + output
alpha      = cache reads / P
usd_per_P  = cost / P
P_X        = X / usd_per_P                      positions bought by X dollars
N_bar      = min(alpha * 2800, P_X / 2, 200000)  cache-implied attended context
r          = 2 * L * d_attn * N_bar / N_active
FLOPs(X)   = 2 * N_active * P_X * (1 + r)
```

This is the dataset's `params_tokens` recipe with cache reads excluded from the weight
term and the attention term added (`research/attention-correction.md`), and the
attended context is the cache-implied tier with `alpha` transferred from a same-model
run (`research/attention-correction.md#cache-implied-context`). `N_active`, `L` and
`d_attn` are each model's `models.csv` values.

Pooling efforts matters for GPT-6 Astra, Claude Fable 5.1 and Claude Opus 5, each with
five effort settings on the board, all five pooled; the agent's effort setting is not
published.

### Candidate models

The candidates are the proprietary models of OpenAI, Anthropic, Google and xAI on the
Terminal-Bench 4.1 board, released by 30 November 2026, in the tiers above each lab's
smallest (Luna, Terra and Mini; Haiku; Flash and Hydrogen). No earlier bound is set,
because the paper gives none. The smallest tiers are left out of the central set
because the agent beat professional investigators through long chains of inference
and spent $70 a sheet; the scenarios below give their effect.

**A donor enters only if its board cost reconciles with documented list prices.** Each
run's own counters are priced at the provider's list rates, once with every fresh
position at the input rate (the floor) and once at the dearest rate a fresh position
could carry, a cache write or a long-context tier (the ceiling). Cache reads and output
are priced at their own rates, at the long-context rates in the ceiling where the
provider has them. A board cost outside that band, beyond half a percent of rounding,
means the board priced the run at rates other than the documented ones, so its dollars
cannot be converted with them. Twenty-one frontier-tier runs qualify by model and date;
eighteen reconcile. The three that do not:

- **Claude Fable 5**: board $7,265.01, floor $8,120.41. Fable 5's cache-hit rate is $1
  per million on the Claude pricing page in the Internet Archive's captures of
  [15 July](https://web.archive.org/web/20260715053859/https://platform.claude.com/docs/en/about-claude/pricing),
  [15 October](https://web.archive.org/web/20261015053122/https://platform.claude.com/docs/en/about-claude/pricing)
  and [15 November 2026](https://web.archive.org/web/20261115113058/https://platform.claude.com/docs/en/about-claude/pricing),
  and no documented rate brings the counters down to the board figure.
- **Claude Sonnet 5**: board $9,603.86, ceiling $7,045.10.
- **Claude Sonnet 5.5**: board $7,333.64, ceiling $6,307.54.

Among the smallest tiers GPT-6.1 Terra does not reconcile (board $874.44, ceiling
$758.61), and Gemini 3.7 Flash has no documented price on the captured pricing page.

| Model | Released | Runs | Active (B) | alpha | Output share | USD per 1M counted | Weight FLOPs per USD | Total FLOPs per USD | Attended context | r | FLOPs for $70 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-opus-4-8 | 2026-05-28 | 1 | 100 | 21.95 | 0.318 | 23.18 | 8.63e15 | 1.47e16 | 61462 | 0.705 | 1.03e18 |
| claude-opus-5 | 2026-07-24 | 5 | 100 | 26.23 | 0.248 | 24.01 | 8.33e15 | 1.53e16 | 73451 | 0.842 | 1.07e18 |
| grok-4-6 | 2026-08-12 | 1 | 100 | 31.20 | 0.262 | 28.90 | 6.92e15 | 1.68e16 | 87359 | 1.431 | 1.18e18 |
| claude-fable-5-1 | 2026-09-01 | 5 | 150 | 10.67 | 0.223 | 23.03 | 1.30e16 | 1.69e16 | 29863 | 0.297 | 1.18e18 |
| gemini-3.1-pro-preview | 2026-02-19 | 1 | 100 | 33.83 | 0.127 | 16.03 | 1.25e16 | 1.73e16 | 94712 | 0.388 | 1.21e18 |
| claude-fable-5-2 | 2026-11-09 | 1 | 110 | 17.13 | 0.187 | 19.01 | 1.16e16 | 1.76e16 | 47958 | 0.522 | 1.23e18 |
| claude-opus-5-5 | 2026-09-22 | 1 | 80 | 23.03 | 0.266 | 14.11 | 1.13e16 | 2.03e16 | 64471 | 0.794 | 1.42e18 |
| gpt-6-astra | 2026-09-03 | 5 | 300 | 19.19 | 0.245 | 39.00 | 1.54e16 | 2.15e16 | 53737 | 0.396 | 1.50e18 |
| gpt-5-6-sol | 2026-07-09 | 1 | 150 | 46.17 | 0.251 | 27.19 | 1.10e16 | 2.41e16 | 129270 | 1.185 | 1.69e18 |
| grok-4-5 | 2026-07-08 | 1 | 100 | 21.11 | 0.210 | 13.60 | 1.47e16 | 2.89e16 | 59095 | 0.968 | 2.03e18 |
| gpt-6-2-astra | 2026-11-17 | 1 | 300 | 21.72 | 0.335 | 28.71 | 2.09e16 | 3.03e16 | 60819 | 0.448 | 2.12e18 |
| gemini-4-neon | 2026-11-18 | 1 | 100 | 11.03 | 0.216 | 7.24 | 2.76e16 | 3.11e16 | 30872 | 0.126 | 2.18e18 |
| grok-4-7 | 2026-09-21 | 1 | 120 | 18.70 | 0.083 | 13.23 | 1.81e16 | 3.28e16 | 52356 | 0.807 | 2.30e18 |
| gpt-6-sol | 2026-09-22 | 1 | 100 | 49.52 | 0.310 | 14.73 | 1.36e16 | 3.36e16 | 138646 | 1.477 | 2.35e18 |
| gemini-4-argon | 2026-09-30 | 1 | 120 | 12.18 | 0.255 | 5.26 | 4.56e16 | 5.16e16 | 34103 | 0.130 | 3.61e18 |
| gpt-6-1-sol | 2026-09-29 | 1 | 130 | 12.81 | 0.296 | 6.00 | 4.34e16 | 5.85e16 | 35856 | 0.350 | 4.10e18 |
| gpt-6-2-sol | 2026-11-17 | 1 | 130 | 20.42 | 0.316 | 6.89 | 3.77e16 | 5.88e16 | 57182 | 0.558 | 4.12e18 |
| gemini-4-carbon | 2026-10-28 | 1 | 150 | 12.26 | 0.192 | 4.76 | 6.30e16 | 7.07e16 | 34336 | 0.123 | 4.95e18 |

The spread is a factor of 4.8 from the lowest candidate to the highest. It is narrow
for a model that is entirely unknown, because the dataset's size priors for closed
models are themselves built from within-lab price and speed ladders
(`research/model-priors/autumn-2026.md`), so a dearer model is also a larger one and
FLOPs per dollar moves much less than price does.

**Any mix of candidates lands between the two ends.** Total FLOPs are a sum over models
of each model's dollars times its FLOPs per dollar, so whatever share of the
proprietary spend went to whichever candidates, the result lies between the lowest and
the highest candidate. The two ends bound the proprietary part of the spend whatever
the mix.

### Prices at the run date

Every candidate's rates are in `research/mass-profiling/prices.csv`, each with the
Internet Archive capture of the provider's own pricing page it was read from (mid- and
late November 2026), except xAI's, whose captured page renders no price table and
which are read from the live page. The two candidates that set the central, USD per
million tokens:

| Model | Input | Cache write | Cache read | Output | Rate in force | Source |
|---|---:|---:|---:|---:|---|---|
| claude-opus-4-8 | 5.00 | 6.25 (5 min) to 10.00 (1 h) | 0.50 | 25.00 | standard | [Claude pricing, 2026-11-15](https://web.archive.org/web/20261115113058/https://platform.claude.com/docs/en/about-claude/pricing) |
| gemini-4-carbon | 2.00 | none (implicit caching) | 0.10 | 10.00 | introductory, through 2026-11-30 | [Gemini API pricing, 2026-11-16](https://web.archive.org/web/20261116034023/https://aistudio.google.com/docs/pricing) |

Gemini 4 Carbon's board cost of $1,358.25 reproduces to the cent. Claude Opus 4.8's
$6,481.26 sits between $6,242.14, with every fresh position at the input rate, and
$7,195.82, with every fresh position written to cache at the one-hour rate; Claude Code
writes the prefix it re-reads, so a board figure above the input-rate floor is
expected. The same rates for Opus 4.8 appear on the page's 15 July capture.

Gemini 4 Carbon was sold at its introductory rate, half its later standard rate, from
release until 30 November 2026, so any run that used it paid the rate its donor paid.
If the runs predated Carbon's 28 October release, the scenarios below give the effect.

`ai_cost_date` is 2026-11-16, the date of the later of the two captures, because the
run date is not published.

### The central and the model record

The central is the geometric mean of the lowest and highest candidate, the dataset's
rule for a cost inversion with several defensible donor branches, so that the number
of candidates a lab happens to have does not move it:

```
full run:  sqrt(1.0295e18 * 4.9485e18) = 2.2571e18 FLOPs
at $16:    sqrt(2.3531e17 * 1.1311e18) = 5.1590e17 FLOPs
```

The row needs one model record, and the model is unknown, so the record
`profiling-agent-llms-2026` represents the two end models, Claude Opus 4.8 and Gemini 4
Carbon, and every value in it is the geometric mean of theirs. The parameter count is
sqrt(100 × 150) = 122.5B, entered as 122B. The range, from Opus 4.8's 40–240B and
Carbon's 60–400B, is sqrt(40 × 60) = 49.0B to sqrt(240 × 400) = 309.8B, entered as 49–310B; all three
`estimated`, as both end models' are. The attention shape is the geometric mean of the
two end records' shapes, sqrt(56 × 23) = 35.9, entered as 36 layers, at a query width
of sqrt(10,240 × 11,648) = 10,921. The cache-read multiple is the geometric mean of
the two ends', sqrt(21.95 × 12.26) = 16.41, which puts the attended context at
16.41 × 2,800 = 45,939 and the attention ratio at

```
r = 2 * 36 * 10921 * 45939 / 1.22e11 = 0.2961
```

`tokens` is the processed-position count that reproduces the central at this
coefficient and shape:

```
full run:  2.2571e18 / (2.44e11 * 1.2961) = 7,137,149
at $16:    5.1590e17 / (2.44e11 * 1.2961) = 1,631,348
```

These are effective counts at the representative coefficient, not counts any single
model would have processed: the same $70 buys 3.0 million positions of Claude Opus 4.8
or 14.7 million of Gemini 4 Carbon.

`compute_method` is `params_tokens` and `tokens_accounting` is
`input_cache_creation_output`. `compute_evidence` is `derived_assumed_inputs`: the
workload is set by this run's own reported spend, and only the mix that converts it is
assumed. `compute_flops` is not independent of `ai_cost_usd`.

### The range in the CSV

`compute_flops_low` and `compute_flops_high` carry the two uncertainties
`research/compute-range/compute-range.md` allows and nothing else. The positions are
held fixed; the active-parameter count moves across the record's 49–310B range, and
the attended context moves with the new-tokens-per-call constant at 1,976 and 19,088.
The attention shape at each end is the geometric mean of the two end models' shapes,
each recomputed by its family's rule in `research/attention-correction.md` at that end
of its own range (Opus 4.8 at 40B and 240B, Carbon at 60B and 400B), the same
construction as the central.

| End | Active (B) | Layers | Width | Attended context | Full run | At $16 |
|---|---:|---:|---:|---:|---:|---:|
| Low | 49 | 26 | 8,048 | 32,420 | 8.93e17 | 2.04e17 |
| Central | 122 | 36 | 10,921 | 45,939 | 2.26e18 | 5.16e17 |
| High | 310 | 49 | 14,921 | 200,000 (cap) | 8.60e18 | 1.97e18 |

At the high end 16.41 × 19,088 = 313,200 exceeds the 200,000 cap, which binds.

### Scenarios outside the range

None of these is in the CSV bar. Each is a ratio to the full-run central; the $16 row
moves by the same ratios.

| Scenario | Lowest candidate | Highest candidate | FLOPs | Ratio |
|---|---|---|---:|---:|
| Central: frontier tier, released by 2026-11-30 | claude-opus-4-8 | gemini-4-carbon | 2.26e18 | 1.00 |
| Lowest candidate alone | claude-opus-4-8 | | 1.03e18 | 0.46 |
| Highest candidate alone | | gemini-4-carbon | 4.95e18 | 2.19 |
| Only models released by 30 September 2026 | claude-opus-4-8 | gpt-6-1-sol | 2.05e18 | 0.91 |
| Only models released by 31 October 2026 | claude-opus-4-8 | gemini-4-carbon | 2.26e18 | 1.00 |
| Only models released from 1 June 2026 | claude-opus-5 | gemini-4-carbon | 2.31e18 | 1.02 |
| Only models released from 1 September 2026 | claude-fable-5-1 | gemini-4-carbon | 2.42e18 | 1.07 |
| Smallest tiers included | gpt-5-6-terra | gpt-6-luna | 1.99e18 | 0.88 |
| 49% of the spend on paid lookup services | | | 1.15e18 | 0.51 |
| 49% of the spend on open-weight models, median donor | | | 4.43e18 | 1.96 |
| 49% of the spend on open-weight models, highest donor | | | 2.07e19 | 9.16 |
| A browsing-shaped cache structure on both ends | | | 3.55e18 | 1.57 |

**What the rest of the dollars bought.** "The majority of the cost" fixes the
proprietary share above one half and nothing more. The remainder, at most 49% when
taken as just under half, could be paid lookup services, which add no model FLOPs, or
open-weight models, which buy more FLOPs per dollar. The fifteen open-weight
Terminal-Bench 4.1 runs with a board cost buy 1.8e16 to 5.7e17 total FLOPs per dollar,
a median of 9.6e16, which is 3.0 times the central's 3.22e16; the median and highest
donors give the two open-weight rows above. The board costs of several of those runs
(Kimi K3.1 Pro, Hy4, Mistral Large 4) do not reconcile with their per-trial costs, as
the Terminal-Bench 4.1 note records, so these rows are indications. The central treats
the whole spend at the proprietary rate because the two uses of the remainder push in
opposite directions and the paper quantifies neither.

**The run date.** With no earlier bound, models on sale from February 2026 (Gemini 3.1
Pro) and May 2026 (Claude Opus 4.8) are candidates, and Opus 4.8 sets the low end.
Taking only models released from June moves the low end to Claude Opus 5 and the
central up 2%; taking only autumn releases moves it to Claude Fable 5.1 and up 7%.
Taking only models released by the end of September makes GPT-6.1 Sol the high end and
lowers the central 9%.

**The donor harness.** Terminal-Bench is a terminal and coding benchmark, and a web
investigation reads more page text per call and writes less. Repricing both end
candidates at their list prices with a cache-read multiple of 3 and an output share of
0.10, fresh input at the input rate, raises the central by 1.57×, because fresh input
and output, not cache reads, carry most of the price.

**The smallest tiers.** Most of their FLOPs per dollar sit inside the frontier range.
GPT-5.6 Terra sits below Claude Opus 4.8 and GPT-6 Luna 20% above Gemini 4 Carbon, so
including them moves both ends and lowers the central 12%.

### Cross-check on call count

At 2,800 new tokens per call the central's 7.14 million positions are about 2,550
calls; the two ends buy 1,080 calls (Claude Opus 4.8) and 5,250 (Gemini 4 Carbon).
Figure 16 shows the longest agent run lasting about 1.8 hours, 6,600 seconds, so
serial calls would have to take 1.3 to 6 seconds each at most. That points to parallel
calls, which the paper describes ("Apart from parallelism, the agent can also work
sequentially", section 4), or to larger chunks of new text per call, which would cut
the call count. The check does not discriminate between candidates.

## Why the dossiers are not a row

Section 3 has a second comparison: the agent writes a dossier of about 12,800 words
and 12 photographs per person for around $100, and 89 participants estimated how long
a person would need to find the same information, a median of 30 hours (Figure 5),
with 12% saying no person could. Three things stop it from supporting a row. The
human time is a guess by the subjects themselves, who are not investigators, with no
timing behind it and no stated basis, and a median over a distribution whose top 12%
is censored as impossible. No person produced a dossier, so there is no human
performance to compare against; participants' ratings of the dossier against "a
thorough human investigator" are judgments, not a human result, and only 18% gave the
top score. And the $100 is stated as approximate. Section 6 is the comparison the
paper itself designed to be closed and measured.

## Model record

`profiling-agent-llms-2026` stands for the undisclosed proprietary models behind the
agent. It is not a model anyone released. Following the registry's rule for a model
known only through the paper that used it, its date is the paper's, 2026-12-01. Its
values are derived above in [The central and the model record](#the-central-and-the-model-record),
each the geometric mean of the two end models' records, Claude Opus 4.8 and Gemini 4
Carbon. That gives 122B active, range 49–310B, `estimated`, 2.44e11 FLOPs per token,
and 36 attention layers at a query width of 10,921, `estimated`. Both end models'
values are the dataset's estimates, not disclosures.

## agen-profiling-sheet-full

The agent's whole run on a sheet, mean over 14 runs (two configurations, one run per
sheet each), against the investigators' whole session.

- Performance: 78% against 55%, `above`.
- Human time: 14,200 seconds, mean over 14 sessions; human cost $284.
- AI cost: $70, the reported mean spend per run (section 1 and Figure 2), `reported`.
- Compute: geometric mean of 1.0295e18 and 4.9485e18, **2.2571e18 FLOPs**;
  7,137,149 effective processed positions at 2.44e11 FLOPs per token with attention
  ratio 0.2961 at an attended context of 45,939. Range 8.93e17 to 8.60e18.
- Ratio: 1.59e14 FLOPs per human second.

## agen-profiling-sheet-16usd

The agent's runs up to $16 of spend each, the point at which its mean score over the 14
runs reaches the investigators' final mean, against the investigators' whole session.

- Performance: 55% against 55%, `match` by the paper's own matched-score construction.
- Human time: 14,200 seconds, mean over 14 sessions; human cost $284.
- AI cost: $16, the paper's figure for the matched score (sections 1 and 6), `reported`.
- Compute: geometric mean of 2.3531e17 and 1.1311e18, **5.1590e17 FLOPs**;
  1,631,348 effective processed positions at the same coefficient, attention ratio and
  context. Range 2.04e17 to 1.97e18.
- Ratio: 3.63e13 FLOPs per human second.

The FLOPs per dollar are those of the full runs. Early in a run the context is
shorter, so the attention term over the first $16 is probably smaller than at the
run's mean, which makes this row's attention share an upper bound.

## Reproducing

```
python3 research/mass-profiling/compute_mass_profiling.py \
    --models models.csv \
    --donors research/mass-profiling/donor-runs.csv \
    --prices research/mass-profiling/prices.csv \
    --out ../mass-profiling-calculations.json
```

Run from `dataset/`, Python 3.9 or later, standard library only; `--out` takes any
path outside `dataset/`. `donor-runs.csv` transcribes the Terminal-Bench 4.1 board
entries for every run the script reads, including the excluded, lower-tier and
open-weight runs behind the scenarios. `prices.csv` transcribes the list rates used in
the price check, each with its source URL.
