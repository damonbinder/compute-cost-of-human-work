# METR Q4 2026 capability update: TH2 verifiable families

Source: [METR, "Q4 2026 capability update"](https://metr.org/blog/2026-11-20-q4-2026-capability-update/), published 2026-11-20, and the data files linked under its figures (retrieved 2026-11-25). The rows are built by `metr_th2_rows.py` in this folder from four of those files; its docstring names each file's URL. The rows pair a score threshold on one of METR's new TH2 task families with the tokens a model needed to reach it.

## What the figure data are

**Figure 20** (`fd650b9c4a3406c9.json`, "Success Rate & Logistic Fits: TH2 Verifiable Tasks") lists, per model and task, every (score threshold, human minutes) point METR fits its time horizons on, with the share of that model's runs reaching it. Its threshold set is the one used here. It agrees with Figure 2 (`e6c81d87071da1c5.json`) on every task Figure 2 carries, and it adds Earthborne Rangers, where it keeps for each distinct score the earliest of the times Figure 14 lists and puts the perfect score at 0.99.

**Figure 14** (`e303ad64c3708857.json`) lists each model's mean final score on each task against every human point. It is used to check Figure 57 and to supply the AZsPCs point, (1.0, 10,800 minutes) on all 15 contests, which Figure 20 omits.

**Figure 57** (`3899b1f2ac6619cc.json`, Appendix I) is, per family panel and model, the mean over runs and over the family's tasks of the best score reached so far, against tokens used per run. The post defines the token count as "the sum of input, output, cached tokens, where cache reads are about 97% of the total". A point on a curve reads as: with every run capped at this many tokens, the average run would score this much.

**Figure 58** (`fe5f1999eeec0af5.json`) is the same curves against inference cost, which METR computes from the token counts at "each model's standard public list price as of October 2nd, 2026", pricing "input, output, cache reads and cache writes separately".

**Two panels do not measure the task score and are withheld whole.** On every other panel the curve's final value reproduces the mean of the family's tasks in Figure 14 to three figures (Reverse Conway, Opus 5.5: 0.1736 against the mean of 0.1406 and 0.2067). Slay the Spire does not: GPT-5.5 ends at 0.0042 and GPT-6 Astra at 0.233 against Figure 14 means of 0.200 and 0.474, and Figure 20 has all of GPT-5.5's runs above 0.15. Minecraft Bot does not either: Opus 5.5 and GPT-6 Astra end at 0.131 and 0.129 while Figure 15 has every run of both at or above 0.175. A crossing token on those curves is not the tokens to reach the task's score, so neither family has rows.

## Work unit

Figure 57 is published per family, never per task. Under the dataset's collection rule a family whose curve averages several tasks is one collection unit with the average as its compute, positioned at its mean human time. Reverse Conway (online and offline variants) and Dominion-like (standard and budgeted) carry the same threshold schedule on both tasks, so the collection's human time at each threshold is that shared time. Earthborne Rangers' two variants share scores but not times, and the collection takes their arithmetic mean at each score. Budget NanoGPT's 16-hour variant defines only the 0.011 threshold, so only that threshold describes the averaged curve. AZsPCs is 15 contests, each at (1.0, 10,800 minutes). Train a Program is one task.

Each (family, threshold) is one `task_id`: reaching a higher score is a different deliverable with a different human time, and the human time is METR's schedule, set before and independently of any model, so models compete for one frontier per threshold.

For each model and threshold:

- **Reached**: the curve's first token count at which the mean best score is at least the threshold. `match`, because the AI's mean reaches the score METR assigns the human.
- **Not reached, final mean at least 0.85 of the threshold**: `match` under the dataset's match band, with compute at the first token count where the curve reaches its final value.
- **Final mean 0.5 to 0.85 of the threshold**: `below`, same compute point.
- **Under half**: withheld as far below.

<a id="human-time"></a>

## Human time

METR's minutes at each threshold, times 60. `human_skill` is `expert`. METR describes the estimate as how long "a skilled human in the relevant domain with access to Sonnet 5 would take to reach each score". Where the times come from (Appendix A):

| Family | METR's basis | `human_time_evidence` |
|---|---|---|
| Reverse Conway | Two formal baselines (a second-place team member in a related Kaggle competition, and a PhD student in SAT solving); the points are the higher-scoring baseline's, whose best was 0.137 at 39 hours (Figure 13) | `task_timings`, one attempt |
| Train a Program | Four formal baselines, but the schedule extrapolates a METR staff member's informal baseline (0.21 in about 10 hours, with prior task knowledge and Fable 5) at a constant rate; METR flags it "especially speculative" | `source_estimate` |
| Dominion-like | One informal baseline and public leaderboard scores | `source_estimate` |
| Earthborne Rangers | Epoch's study of 13 people playing a slightly different text version | `source_estimate` |
| Budget NanoGPT | The public record history, interviews with record authors, METR's expenditure-horizon estimates | `source_estimate` |
| AZsPCs | Correspondence with a top competitor and public competitor data; "a dedicated human participant might spend between 90 hr and 180 hr" | `source_estimate` |

Baseliners worked in the agent's container with internet and with Sonnet 5 "for implementation" but not "for high-level decisions", which differs from TH1; every row carries `different_inputs_or_tools` for that. None of these is eligible for a `human_time` range.

<a id="compute"></a>

## Compute

**These runs cached, and that is established per point, not only in aggregate.** METR states one aggregate share, cache reads about 97% of total tokens, in Appendix I. It covers the continuously scored TH2 tasks in Figures 57 to 59 across all models, and the post gives no per-model or per-family share. Figure 58 gives a finer figure. Dividing a point's Figure 58 cost by its Figure 57 tokens at the same score gives METR's price per counted token for that model at that point, and every model sits far below its uncached input price. Opus 4.5 on Earthborne Rangers pays 0.83 USD per million counted tokens against 5.00 input and 0.50 cache read; Opus 5.5 on Budget NanoGPT pays 0.32 against 4.00 and 0.20. That is the opposite of the TH1 exports, where the billed price sat at or above the input price and every counted position is charged ([METR cache accounting](../metr/cache-accounting.md)). Cached prefixes are not charged where the source establishes caching, so these rows use the dataset's cached-run recipe.

**The processed fraction is inverted per point.** With rates `p_in`, `p_cache`, `p_out` and the price per counted token `q`, the inversion of [METR cache accounting](../metr/cache-accounting.md) gives

$$
f = \frac{q - p_\text{cache}}{p_\text{in} - p_\text{cache} + \beta\,(p_\text{out} - p_\text{in})},
$$

where $\beta = 0.3191$ is the output share of new tokens transferred from the Terminal-Bench 2.1 submissions. Then `P = f · C` processed positions, `alpha = (C − P)/P`, the cache-implied mean prefix `N̄ = min(alpha · 2,800, P/2, 200,000)` ([attention correction](../attention-correction.md#cache-implied-context)), and `compute_flops = P · (2 N_active + 4 L d_attn N̄)`. `tokens` records `P` with `input_cache_creation_output` accounting.

Over the 227 points the token-weighted cache share this gives is 96.5%, against METR's "about 97%". Per point it runs from 63% to 99.5% (processed fraction 0.005 to 0.37, median 0.096): early budgets on Reverse Conway and Train a Program process a fifth to a third of their tokens, long Earthborne games under 1%. The single aggregate would charge every point 3%, which would move these FLOPs by a median factor of 3.0 (0.43 to 11.5) at identical crossing tokens.

Rate cards are those in force on 2026-10-02: Anthropic's from its [pricing page](https://platform.claude.com/docs/en/about-claude/pricing) (Fable 5.1's cache read is 0.025× input and Opus 5.5's 0.05×), OpenAI's from `research/cost/list-prices.csv` (GPT-5.6 Sol at its 4.00/0.40/20.00 promotional rate). The script lists them.

**What the inversion assumes.** Cache writes are treated as fresh input. Anthropic bills them at 1.25× input, so a write share slightly overstates `f`. The output share $\beta$ is transferred: $\beta = 0$ and $\beta = 1$ move every `f`, and so the weights term, by about 2.4× up and 0.44× down on the Anthropic cards, and less on the attention term because a smaller `P` lengthens `N̄` until the cap binds. This is an uncertainty in the determination of what was cached, which `COLUMNS.md` keeps out of `compute_flops_low` and `compute_flops_high`. The range carries only the active-parameter band and the 1,976 to 19,088 new-tokens-per-call band, recomputed through the shape rule as [the compute-range note](../compute-range/compute-range.md) does.

**What the compute point is.** The crossing token is a per-run budget at which the mean over runs reaches the score, so `compute_statistic` is `point_estimate` and `ai_attempts` is blank; METR gives no per-family run counts. Where the threshold is already met at a curve's first logged point (nine rows), the token count is an upper bound, and the row says so. `ai_cost_usd` is Figure 58's cost at the same point, `list_price` at 2026-10-02.

Four points have no cost at the matching score because Figure 58's curve ends a hair below Figure 57's: Opus 5 on Earthborne at 0.762, 0.905 and 0.99 (band and below rows) and Opus 5.5 on AZsPCs. They have no rows.

## Models

All fifteen models with rows are in `models.csv`. Claude Opus 5.5 takes the autumn-2026 prior (80B active, 35 to 210B, [model priors](../model-priors/autumn-2026.md#claude-opus-5-5)). The older aliases take their METR registry IDs (`gpt-4o-metr`, `o1-metr`, `gpt-5-metr`). METR ran models "with xhigh or higher reasoning effort" in its ReAct-style scaffold; the registry IDs for GPT-5.4 to Astra and the Claude models are effort-agnostic.

## Rows

One line per row, as the script writes it. Counted tokens and cost are METR's at the compute point; f is the processed fraction.

| point_id | Human s | Counted tokens | Cost USD | f | N̄ | FLOP | Performance |
|---|---:|---:|---:|---:|---:|---:|---|
| `agen-metrth2-trainprog-s0p0287-gpt55` | 15540 | 5.395e+07 | 43.18 | 0.0241 | 113492 | 8.987e+17 | below |
| `agen-metrth2-trainprog-s0p0288-gpt55` | 23460 | 5.395e+07 | 43.18 | 0.0241 | 113492 | 8.987e+17 | below |
| `agen-metrth2-trainprog-s0p0287-fable5` | 15540 | 1.605e+07 | 53.68 | 0.1078 | 23183 | 6.383e+17 | match |
| `agen-metrth2-trainprog-s0p0288-fable5` | 23460 | 1.605e+07 | 53.68 | 0.1078 | 23183 | 6.383e+17 | match |
| `agen-metrth2-trainprog-s0p1244-fable5` | 29940 | 9.17e+07 | 632.7 | 0.2711 | 7530 | 8.015e+18 | below |
| `agen-metrth2-trainprog-s0p0287-opus5` | 15540 | 6.772e+07 | 184.3 | 0.2041 | 10917 | 3.111e+18 | match |
| `agen-metrth2-trainprog-s0p0288-opus5` | 23460 | 6.772e+07 | 184.3 | 0.2041 | 10917 | 3.111e+18 | match |
| `agen-metrth2-trainprog-s0p0287-fable51` | 15540 | 2.942e+07 | 119.2 | 0.1689 | 13777 | 1.695e+18 | match |
| `agen-metrth2-trainprog-s0p0288-fable51` | 23460 | 2.942e+07 | 119.2 | 0.1689 | 13777 | 1.695e+18 | match |
| `agen-metrth2-trainprog-s0p1244-fable51` | 29940 | 5.395e+07 | 198.2 | 0.1520 | 15616 | 2.843e+18 | match |
| `agen-metrth2-trainprog-s0p1993-fable51` | 34440 | 1.067e+08 | 473.3 | 0.1859 | 12261 | 6.676e+18 | match |
| `agen-metrth2-trainprog-s0p2133-fable51` | 34440 | 1.339e+08 | 632.7 | 0.1987 | 11293 | 8.88e+18 | match |
| `agen-metrth2-trainprog-s0p0287-gpt6astra` | 15540 | 1.867e+07 | 40.16 | 0.0529 | 50159 | 8.11e+17 | match |
| `agen-metrth2-trainprog-s0p0288-gpt6astra` | 23460 | 1.867e+07 | 40.16 | 0.0529 | 50159 | 8.11e+17 | match |
| `agen-metrth2-trainprog-s0p0287-opus55` | 15540 | 5.001e+07 | 18.08 | 0.0181 | 151596 | 4.16e+17 | match |
| `agen-metrth2-trainprog-s0p0288-opus55` | 23460 | 5.001e+07 | 18.08 | 0.0181 | 151596 | 4.16e+17 | match |
| `agen-metrth2-trainprog-s0p1244-opus55` | 29940 | 1.339e+08 | 57.72 | 0.0259 | 105175 | 1.275e+18 | match |
| `agen-metrth2-trainprog-s0p1993-opus55` | 34440 | 1.339e+08 | 57.72 | 0.0259 | 105175 | 1.275e+18 | below |
| `agen-metrth2-trainprog-s0p2133-opus55` | 34440 | 1.339e+08 | 57.72 | 0.0259 | 105175 | 1.275e+18 | below |
| `agen-metrth2-revconway-s0p01-opus45` | 10380 | 1.22e+06 | 1.774 | 0.0876 | 29147 | 2.854e+16 | match |
| `agen-metrth2-revconway-s0p0125-opus45` | 19140 | 1.22e+06 | 1.907 | 0.0977 | 25860 | 3.091e+16 | match |
| `agen-metrth2-revconway-s0p02-opus45` | 31680 | 1.42e+06 | 3.408 | 0.1746 | 13235 | 5.711e+16 | match |
| `agen-metrth2-revconway-s0p0399-opus45` | 31740 | 3.029e+06 | 5.266 | 0.1138 | 21801 | 8.62e+16 | match |
| `agen-metrth2-revconway-s0p0571-opus45` | 32100 | 7.521e+06 | 15.64 | 0.1451 | 16494 | 2.596e+17 | match |
| `agen-metrth2-revconway-s0p0572-opus45` | 33240 | 7.521e+06 | 15.64 | 0.1451 | 16494 | 2.596e+17 | match |
| `agen-metrth2-revconway-s0p1371-opus45` | 139320 | 4.636e+07 | 184.3 | 0.3193 | 5968 | 3.164e+18 | below |
| `agen-metrth2-revconway-s0p01-opus46` | 10380 | 9.01e+05 | 2.371 | 0.1959 | 11496 | 3.995e+16 | match |
| `agen-metrth2-revconway-s0p0125-opus46` | 19140 | 9.01e+05 | 2.371 | 0.1959 | 11496 | 3.995e+16 | match |
| `agen-metrth2-revconway-s0p02-opus46` | 31680 | 2.074e+06 | 3.664 | 0.1164 | 21251 | 6.005e+16 | match |
| `agen-metrth2-revconway-s0p0399-opus46` | 31740 | 1.605e+07 | 32.3 | 0.1390 | 17337 | 5.35e+17 | match |
| `agen-metrth2-revconway-s0p0571-opus46` | 32100 | 2.858e+08 | 977.7 | 0.2684 | 7630 | 1.669e+19 | match |
| `agen-metrth2-revconway-s0p0572-opus46` | 33240 | 2.858e+08 | 977.7 | 0.2684 | 7630 | 1.669e+19 | match |
| `agen-metrth2-revconway-s0p01-gpt54` | 10380 | 7.521e+06 | 15.64 | 0.2932 | 6750 | 4.727e+17 | match |
| `agen-metrth2-revconway-s0p0125-gpt54` | 19140 | 1.185e+07 | 19.44 | 0.2229 | 9764 | 5.831e+17 | match |
| `agen-metrth2-revconway-s0p02-gpt54` | 31680 | 1.185e+07 | 20.9 | 0.2427 | 8739 | 6.286e+17 | match |
| `agen-metrth2-revconway-s0p0399-gpt54` | 31740 | 2.014e+07 | 34.74 | 0.2363 | 9048 | 1.044e+18 | match |
| `agen-metrth2-revconway-s0p0571-gpt54` | 32100 | 2.344e+07 | 40.16 | 0.2346 | 9137 | 1.207e+18 | match |
| `agen-metrth2-revconway-s0p0572-gpt54` | 33240 | 2.344e+07 | 40.16 | 0.2346 | 9137 | 1.207e+18 | match |
| `agen-metrth2-revconway-s0p01-opus47` | 10380 | 2.237e+06 | 3.664 | 0.1046 | 23977 | 5.965e+16 | match |
| `agen-metrth2-revconway-s0p0125-opus47` | 19140 | 2.413e+06 | 4.555 | 0.1275 | 19159 | 7.506e+16 | match |
| `agen-metrth2-revconway-s0p02-opus47` | 31680 | 2.413e+06 | 4.555 | 0.1275 | 19159 | 7.506e+16 | match |
| `agen-metrth2-revconway-s0p0399-opus47` | 31740 | 5.554e+06 | 16.81 | 0.2322 | 9256 | 2.854e+17 | match |
| `agen-metrth2-revconway-s0p0571-opus47` | 32100 | 1.488e+07 | 43.18 | 0.2208 | 9881 | 7.314e+17 | match |
| `agen-metrth2-revconway-s0p0572-opus47` | 33240 | 1.731e+07 | 43.18 | 0.1833 | 12476 | 7.254e+17 | match |
| `agen-metrth2-revconway-s0p1371-opus47` | 139320 | 2.111e+08 | 440.2 | 0.1457 | 16417 | 7.308e+18 | below |
| `agen-metrth2-revconway-s0p01-gpt55` | 10380 | 1.652e+06 | 4.898 | 0.1975 | 11375 | 1.242e+17 | match |
| `agen-metrth2-revconway-s0p0125-gpt55` | 19140 | 2.603e+06 | 5.663 | 0.1343 | 18054 | 1.402e+17 | match |
| `agen-metrth2-revconway-s0p02-gpt55` | 31680 | 2.603e+06 | 5.663 | 0.1343 | 18054 | 1.402e+17 | match |
| `agen-metrth2-revconway-s0p0399-gpt55` | 31740 | 3.525e+06 | 9.41 | 0.1739 | 13303 | 2.369e+17 | match |
| `agen-metrth2-revconway-s0p0571-gpt55` | 32100 | 1.185e+07 | 19.44 | 0.0914 | 27835 | 4.666e+17 | match |
| `agen-metrth2-revconway-s0p0572-gpt55` | 33240 | 1.185e+07 | 19.44 | 0.0914 | 27835 | 4.666e+17 | match |
| `agen-metrth2-revconway-s0p1371-gpt55` | 139320 | 3.984e+07 | 43.18 | 0.0468 | 57039 | 9.691e+17 | below |
| `agen-metrth2-revconway-s0p01-opus48` | 10380 | 4.425e+06 | 9.41 | 0.1495 | 15931 | 1.565e+17 | match |
| `agen-metrth2-revconway-s0p0125-opus48` | 19140 | 4.425e+06 | 9.41 | 0.1495 | 15931 | 1.565e+17 | match |
| `agen-metrth2-revconway-s0p02-opus48` | 31680 | 4.425e+06 | 9.41 | 0.1495 | 15931 | 1.565e+17 | match |
| `agen-metrth2-revconway-s0p0399-opus48` | 31740 | 1.185e+07 | 20.9 | 0.1161 | 21308 | 3.425e+17 | match |
| `agen-metrth2-revconway-s0p0571-opus48` | 32100 | 1.379e+07 | 30.04 | 0.1543 | 15351 | 5.004e+17 | match |
| `agen-metrth2-revconway-s0p0572-opus48` | 33240 | 1.379e+07 | 30.04 | 0.1543 | 15351 | 5.004e+17 | match |
| `agen-metrth2-revconway-s0p1371-opus48` | 139320 | 1.681e+08 | 632.7 | 0.2998 | 6539 | 1.084e+19 | below |
| `agen-metrth2-revconway-s0p01-fable5` | 10380 | 3.802e+06 | 10.12 | 0.0763 | 33888 | 1.164e+17 | match |
| `agen-metrth2-revconway-s0p0125-fable5` | 19140 | 3.802e+06 | 10.88 | 0.0855 | 29941 | 1.266e+17 | match |
| `agen-metrth2-revconway-s0p02-fable5` | 31680 | 4.102e+06 | 15.64 | 0.1292 | 18869 | 1.888e+17 | match |
| `agen-metrth2-revconway-s0p0399-fable5` | 31740 | 5.991e+06 | 30.04 | 0.1845 | 12380 | 3.723e+17 | match |
| `agen-metrth2-revconway-s0p0571-fable5` | 32100 | 1.018e+07 | 43.18 | 0.1489 | 16007 | 5.272e+17 | match |
| `agen-metrth2-revconway-s0p0572-fable5` | 33240 | 1.018e+07 | 43.18 | 0.1489 | 16007 | 5.272e+17 | match |
| `agen-metrth2-revconway-s0p1371-fable5` | 139320 | 1.957e+08 | 1511 | 0.3089 | 6264 | 1.926e+19 | below |
| `agen-metrth2-revconway-s0p01-gpt56sol` | 10380 | 4.555e+05 | 0.5555 | 0.0941 | 21441 | 1.539e+16 | match |
| `agen-metrth2-revconway-s0p0125-gpt56sol` | 19140 | 4.555e+05 | 0.5555 | 0.0941 | 21441 | 1.539e+16 | match |
| `agen-metrth2-revconway-s0p02-gpt56sol` | 31680 | 1.922e+06 | 1.774 | 0.0600 | 43843 | 4.853e+16 | match |
| `agen-metrth2-revconway-s0p0399-gpt56sol` | 31740 | 2.603e+06 | 1.907 | 0.0382 | 49730 | 4.343e+16 | match |
| `agen-metrth2-revconway-s0p0571-gpt56sol` | 32100 | 5.554e+06 | 3.664 | 0.0298 | 82845 | 8.744e+16 | match |
| `agen-metrth2-revconway-s0p0572-gpt56sol` | 33240 | 5.554e+06 | 3.664 | 0.0298 | 82845 | 8.744e+16 | match |
| `agen-metrth2-revconway-s0p1371-gpt56sol` | 139320 | 9.892e+07 | 66.74 | 0.0315 | 85949 | 1.674e+18 | below |
| `agen-metrth2-revconway-s0p01-opus5` | 10380 | 4.425e+06 | 9.41 | 0.1495 | 15931 | 1.565e+17 | match |
| `agen-metrth2-revconway-s0p0125-opus5` | 19140 | 5.554e+06 | 16.81 | 0.2322 | 9256 | 2.854e+17 | match |
| `agen-metrth2-revconway-s0p02-opus5` | 31680 | 5.554e+06 | 16.81 | 0.2322 | 9256 | 2.854e+17 | match |
| `agen-metrth2-revconway-s0p0399-opus5` | 31740 | 1.185e+07 | 24.17 | 0.1415 | 16994 | 4.006e+17 | match |
| `agen-metrth2-revconway-s0p0571-opus5` | 32100 | 1.278e+07 | 25.99 | 0.1409 | 17079 | 4.307e+17 | match |
| `agen-metrth2-revconway-s0p0572-opus5` | 33240 | 1.278e+07 | 25.99 | 0.1409 | 17079 | 4.307e+17 | match |
| `agen-metrth2-revconway-s0p1371-opus5` | 139320 | 1.814e+08 | 731.5 | 0.3247 | 5825 | 1.256e+19 | below |
| `agen-metrth2-revconway-s0p01-fable51` | 10380 | 5.991e+06 | 20.9 | 0.1439 | 16664 | 3.014e+17 | match |
| `agen-metrth2-revconway-s0p0125-fable51` | 19140 | 5.991e+06 | 22.48 | 0.1555 | 15205 | 3.218e+17 | match |
| `agen-metrth2-revconway-s0p02-fable51` | 31680 | 6.463e+06 | 30.04 | 0.1954 | 11532 | 4.222e+17 | match |
| `agen-metrth2-revconway-s0p0399-fable51` | 31740 | 6.463e+06 | 37.35 | 0.2456 | 8602 | 5.169e+17 | match |
| `agen-metrth2-revconway-s0p0571-fable51` | 32100 | 1.605e+07 | 46.43 | 0.1174 | 21047 | 6.835e+17 | match |
| `agen-metrth2-revconway-s0p0572-fable51` | 33240 | 1.605e+07 | 46.43 | 0.1174 | 21047 | 6.835e+17 | match |
| `agen-metrth2-revconway-s0p1371-fable51` | 139320 | 2.858e+08 | 977.7 | 0.1409 | 17079 | 1.413e+19 | below |
| `agen-metrth2-revconway-s0p01-gpt6astra` | 10380 | 4.348e+04 | 0.3343 | 0.3074 | 6310 | 8.39e+15 | match |
| `agen-metrth2-revconway-s0p0125-gpt6astra` | 19140 | 4.348e+04 | 0.3343 | 0.3074 | 6310 | 8.39e+15 | match |
| `agen-metrth2-revconway-s0p02-gpt6astra` | 31680 | 6.851e+04 | 0.4469 | 0.2538 | 8233 | 1.106e+16 | match |
| `agen-metrth2-revconway-s0p0399-gpt6astra` | 31740 | 1.462e+05 | 0.7985 | 0.2051 | 10855 | 1.942e+16 | match |
| `agen-metrth2-revconway-s0p0571-gpt6astra` | 32100 | 3.629e+05 | 1.327 | 0.1220 | 20141 | 3.051e+16 | match |
| `agen-metrth2-revconway-s0p0572-gpt6astra` | 33240 | 3.629e+05 | 1.327 | 0.1220 | 20141 | 3.051e+16 | match |
| `agen-metrth2-revconway-s0p1371-gpt6astra` | 139320 | 1.185e+07 | 30.04 | 0.0705 | 36895 | 6.378e+17 | match |
| `agen-metrth2-revconway-s0p01-opus55` | 10380 | 2.808e+06 | 2.371 | 0.0723 | 35902 | 4.688e+16 | match |
| `agen-metrth2-revconway-s0p0125-opus55` | 19140 | 2.808e+06 | 2.371 | 0.0723 | 35902 | 4.688e+16 | match |
| `agen-metrth2-revconway-s0p02-opus55` | 31680 | 2.808e+06 | 2.371 | 0.0723 | 35902 | 4.688e+16 | match |
| `agen-metrth2-revconway-s0p0399-opus55` | 31740 | 4.773e+06 | 3.664 | 0.0637 | 41127 | 7.333e+16 | match |
| `agen-metrth2-revconway-s0p0571-opus55` | 32100 | 5.149e+06 | 3.664 | 0.0575 | 45937 | 7.41e+16 | match |
| `agen-metrth2-revconway-s0p0572-opus55` | 33240 | 5.149e+06 | 3.664 | 0.0575 | 45937 | 7.41e+16 | match |
| `agen-metrth2-revconway-s0p1371-opus55` | 139320 | 2.344e+07 | 10.88 | 0.0297 | 91597 | 2.367e+17 | match |
| `agen-metrth2-dominion-s0p0908-opus45` | 2820 | 2.528e+07 | 19.44 | 0.0247 | 110540 | 2.833e+17 | match |
| `agen-metrth2-dominion-s0p0908-opus46` | 2820 | 1.099e+07 | 11.7 | 0.0519 | 51141 | 1.809e+17 | match |
| `agen-metrth2-dominion-s0p2637-opus46` | 4080 | 2.173e+07 | 27.94 | 0.0722 | 35971 | 4.433e+17 | below |
| `agen-metrth2-dominion-s0p0908-gpt54` | 2820 | 4.425e+06 | 3.664 | 0.0927 | 27417 | 1.059e+17 | match |
| `agen-metrth2-dominion-s0p2637-gpt54` | 4080 | 1.099e+07 | 5.266 | 0.0368 | 73353 | 1.439e+17 | below |
| `agen-metrth2-dominion-s0p0908-opus47` | 2820 | 7.521e+06 | 14.54 | 0.1317 | 18453 | 2.401e+17 | match |
| `agen-metrth2-dominion-s0p2637-opus47` | 4080 | 5.001e+07 | 77.16 | 0.0958 | 26419 | 1.249e+18 | match |
| `agen-metrth2-dominion-s0p3443-opus47` | 4920 | 5.001e+07 | 77.16 | 0.0958 | 26419 | 1.249e+18 | below |
| `agen-metrth2-dominion-s0p474-opus47` | 6300 | 5.001e+07 | 77.16 | 0.0958 | 26419 | 1.249e+18 | below |
| `agen-metrth2-dominion-s0p0908-gpt55` | 2820 | 8.353e+05 | 4.236 | 0.3664 | 4842 | 1.104e+17 | match |
| `agen-metrth2-dominion-s0p2637-gpt55` | 4080 | 8.353e+05 | 4.236 | 0.3664 | 4842 | 1.104e+17 | match |
| `agen-metrth2-dominion-s0p3443-gpt55` | 4920 | 9.72e+05 | 4.898 | 0.3638 | 4897 | 1.276e+17 | match |
| `agen-metrth2-dominion-s0p474-gpt55` | 6300 | 1.532e+06 | 5.266 | 0.2355 | 9088 | 1.348e+17 | match |
| `agen-metrth2-dominion-s0p6528-gpt55` | 8040 | 1.922e+06 | 8.139 | 0.2992 | 6557 | 2.105e+17 | match |
| `agen-metrth2-dominion-s0p766-gpt55` | 8700 | 2.413e+06 | 9.41 | 0.2724 | 7477 | 2.425e+17 | match |
| `agen-metrth2-dominion-s0p8079-gpt55` | 9300 | 2.603e+06 | 10.88 | 0.2949 | 6695 | 2.813e+17 | match |
| `agen-metrth2-dominion-s0p8522-gpt55` | 9720 | 3.802e+06 | 10.88 | 0.1892 | 11996 | 2.753e+17 | match |
| `agen-metrth2-dominion-s0p9481-gpt55` | 11700 | 4.425e+06 | 12.58 | 0.1878 | 12112 | 3.181e+17 | match |
| `agen-metrth2-dominion-s0p99-gpt55` | 12180 | 4.425e+06 | 12.58 | 0.1878 | 12112 | 3.181e+17 | match |
| `agen-metrth2-dominion-s0p0908-opus48` | 2820 | 2.808e+06 | 6.089 | 0.1533 | 15464 | 1.014e+17 | match |
| `agen-metrth2-dominion-s0p2637-opus48` | 4080 | 3.802e+06 | 8.752 | 0.1656 | 14113 | 1.463e+17 | match |
| `agen-metrth2-dominion-s0p3443-opus48` | 4920 | 4.425e+06 | 10.12 | 0.1642 | 14253 | 1.691e+17 | match |
| `agen-metrth2-dominion-s0p474-opus48` | 6300 | 5.554e+06 | 12.58 | 0.1622 | 14466 | 2.1e+17 | match |
| `agen-metrth2-dominion-s0p6528-opus48` | 8040 | 2.942e+07 | 30.04 | 0.0479 | 55672 | 4.617e+17 | below |
| `agen-metrth2-dominion-s0p766-opus48` | 8700 | 2.942e+07 | 30.04 | 0.0479 | 55672 | 4.617e+17 | below |
| `agen-metrth2-dominion-s0p8079-opus48` | 9300 | 2.942e+07 | 30.04 | 0.0479 | 55672 | 4.617e+17 | below |
| `agen-metrth2-dominion-s0p8522-opus48` | 9720 | 2.942e+07 | 30.04 | 0.0479 | 55672 | 4.617e+17 | below |
| `agen-metrth2-dominion-s0p9481-opus48` | 11700 | 2.942e+07 | 30.04 | 0.0479 | 55672 | 4.617e+17 | below |
| `agen-metrth2-dominion-s0p99-opus48` | 12180 | 2.942e+07 | 30.04 | 0.0479 | 55672 | 4.617e+17 | below |
| `agen-metrth2-dominion-s0p0908-fable5` | 2820 | 3.802e+06 | 12.58 | 0.1060 | 23603 | 1.494e+17 | match |
| `agen-metrth2-dominion-s0p2637-fable5` | 4080 | 5.991e+06 | 18.08 | 0.0927 | 27405 | 2.12e+17 | match |
| `agen-metrth2-dominion-s0p3443-fable5` | 4920 | 7.521e+06 | 18.08 | 0.0645 | 40608 | 2.043e+17 | match |
| `agen-metrth2-dominion-s0p474-fable5` | 6300 | 1.185e+07 | 32.3 | 0.0793 | 32507 | 3.73e+17 | match |
| `agen-metrth2-dominion-s0p6528-fable5` | 8040 | 2.344e+07 | 71.76 | 0.0947 | 26762 | 8.432e+17 | match |
| `agen-metrth2-dominion-s0p766-fable5` | 8700 | 2.344e+07 | 71.76 | 0.0947 | 26762 | 8.432e+17 | below |
| `agen-metrth2-dominion-s0p8079-fable5` | 9300 | 2.344e+07 | 71.76 | 0.0947 | 26762 | 8.432e+17 | below |
| `agen-metrth2-dominion-s0p8522-fable5` | 9720 | 2.344e+07 | 71.76 | 0.0947 | 26762 | 8.432e+17 | below |
| `agen-metrth2-dominion-s0p9481-fable5` | 11700 | 2.344e+07 | 71.76 | 0.0947 | 26762 | 8.432e+17 | below |
| `agen-metrth2-dominion-s0p99-fable5` | 12180 | 2.344e+07 | 71.76 | 0.0947 | 26762 | 8.432e+17 | below |
| `agen-metrth2-dominion-s0p0908-gpt56sol` | 2820 | 2.413e+06 | 2.051 | 0.0517 | 51396 | 5.502e+16 | match |
| `agen-metrth2-dominion-s0p2637-gpt56sol` | 4080 | 3.029e+06 | 2.741 | 0.0580 | 45478 | 7.467e+16 | match |
| `agen-metrth2-dominion-s0p3443-gpt56sol` | 4920 | 3.268e+06 | 3.169 | 0.0655 | 39974 | 8.768e+16 | match |
| `agen-metrth2-dominion-s0p474-gpt56sol` | 6300 | 4.425e+06 | 3.94 | 0.0563 | 46904 | 1.069e+17 | match |
| `agen-metrth2-dominion-s0p6528-gpt56sol` | 8040 | 5.991e+06 | 5.266 | 0.0550 | 48090 | 1.425e+17 | below |
| `agen-metrth2-dominion-s0p766-gpt56sol` | 8700 | 5.991e+06 | 5.266 | 0.0550 | 48090 | 1.425e+17 | below |
| `agen-metrth2-dominion-s0p8079-gpt56sol` | 9300 | 5.991e+06 | 5.266 | 0.0550 | 48090 | 1.425e+17 | below |
| `agen-metrth2-dominion-s0p8522-gpt56sol` | 9720 | 5.991e+06 | 5.266 | 0.0550 | 48090 | 1.425e+17 | below |
| `agen-metrth2-dominion-s0p9481-gpt56sol` | 11700 | 5.991e+06 | 5.266 | 0.0550 | 48090 | 1.425e+17 | below |
| `agen-metrth2-dominion-s0p99-gpt56sol` | 12180 | 5.991e+06 | 5.266 | 0.0550 | 48090 | 1.425e+17 | below |
| `agen-metrth2-dominion-s0p0908-opus5` | 2820 | 2.074e+06 | 4.898 | 0.1711 | 13566 | 8.2e+16 | match |
| `agen-metrth2-dominion-s0p2637-opus5` | 4080 | 4.425e+06 | 10.12 | 0.1642 | 14253 | 1.691e+17 | match |
| `agen-metrth2-dominion-s0p3443-opus5` | 4920 | 4.425e+06 | 10.12 | 0.1642 | 14253 | 1.691e+17 | match |
| `agen-metrth2-dominion-s0p474-opus5` | 6300 | 4.425e+06 | 10.12 | 0.1642 | 14253 | 1.691e+17 | match |
| `agen-metrth2-dominion-s0p6528-opus5` | 8040 | 4.425e+06 | 10.12 | 0.1642 | 14253 | 1.691e+17 | match |
| `agen-metrth2-dominion-s0p766-opus5` | 8700 | 8.752e+06 | 14.54 | 0.1068 | 23428 | 2.371e+17 | match |
| `agen-metrth2-dominion-s0p8079-opus5` | 9300 | 3.174e+07 | 37.35 | 0.0622 | 42223 | 5.859e+17 | match |
| `agen-metrth2-dominion-s0p8522-opus5` | 9720 | 4.298e+07 | 53.68 | 0.0688 | 37877 | 8.487e+17 | match |
| `agen-metrth2-dominion-s0p9481-opus5` | 11700 | 4.298e+07 | 53.68 | 0.0688 | 37877 | 8.487e+17 | match |
| `agen-metrth2-dominion-s0p99-opus5` | 12180 | 4.298e+07 | 53.68 | 0.0688 | 37877 | 8.487e+17 | match |
| `agen-metrth2-dominion-s0p0908-fable51` | 2820 | 3.268e+06 | 8.139 | 0.0995 | 25332 | 1.221e+17 | match |
| `agen-metrth2-dominion-s0p2637-fable51` | 4080 | 3.268e+06 | 8.139 | 0.0995 | 25332 | 1.221e+17 | match |
| `agen-metrth2-dominion-s0p3443-fable51` | 4920 | 3.525e+06 | 9.41 | 0.1075 | 23254 | 1.399e+17 | match |
| `agen-metrth2-dominion-s0p474-fable51` | 6300 | 5.554e+06 | 14.54 | 0.1052 | 23817 | 2.168e+17 | match |
| `agen-metrth2-dominion-s0p6528-fable51` | 8040 | 9.441e+06 | 22.48 | 0.0946 | 26786 | 3.394e+17 | match |
| `agen-metrth2-dominion-s0p766-fable51` | 8700 | 1.488e+07 | 25.99 | 0.0665 | 39314 | 4.126e+17 | match |
| `agen-metrth2-dominion-s0p8079-fable51` | 9300 | 5.001e+07 | 46.43 | 0.0301 | 90121 | 8.571e+17 | match |
| `agen-metrth2-dominion-s0p8522-fable51` | 9720 | 5.001e+07 | 46.43 | 0.0301 | 90121 | 8.571e+17 | match |
| `agen-metrth2-dominion-s0p9481-fable51` | 11700 | 5.001e+07 | 46.43 | 0.0301 | 90121 | 8.571e+17 | match |
| `agen-metrth2-dominion-s0p99-fable51` | 12180 | 5.001e+07 | 46.43 | 0.0301 | 90121 | 8.571e+17 | below |
| `agen-metrth2-dominion-s0p0908-gpt6astra` | 2820 | 2.891e+05 | 1.427 | 0.1808 | 12686 | 3.429e+16 | match |
| `agen-metrth2-dominion-s0p2637-gpt6astra` | 4080 | 3.915e+05 | 1.774 | 0.1622 | 14460 | 4.216e+16 | match |
| `agen-metrth2-dominion-s0p3443-gpt6astra` | 4920 | 6.654e+05 | 2.741 | 0.1433 | 16735 | 6.427e+16 | match |
| `agen-metrth2-dominion-s0p474-gpt6astra` | 6300 | 8.353e+05 | 3.408 | 0.1415 | 16987 | 7.978e+16 | match |
| `agen-metrth2-dominion-s0p6528-gpt6astra` | 8040 | 1.048e+06 | 4.898 | 0.1687 | 13798 | 1.169e+17 | match |
| `agen-metrth2-dominion-s0p766-gpt6astra` | 8700 | 1.131e+06 | 4.898 | 0.1530 | 15497 | 1.157e+17 | match |
| `agen-metrth2-dominion-s0p8079-gpt6astra` | 9300 | 1.316e+06 | 4.898 | 0.1250 | 19592 | 1.13e+17 | match |
| `agen-metrth2-dominion-s0p8522-gpt6astra` | 9720 | 1.42e+06 | 6.089 | 0.1511 | 15730 | 1.436e+17 | match |
| `agen-metrth2-dominion-s0p9481-gpt6astra` | 11700 | 1.532e+06 | 6.547 | 0.1505 | 15808 | 1.544e+17 | match |
| `agen-metrth2-dominion-s0p99-gpt6astra` | 12180 | 1.922e+06 | 6.547 | 0.1105 | 22532 | 1.486e+17 | match |
| `agen-metrth2-dominion-s0p0908-opus55` | 2820 | 1.532e+06 | 1.907 | 0.1174 | 21056 | 3.622e+16 | match |
| `agen-metrth2-dominion-s0p2637-opus55` | 4080 | 1.532e+06 | 1.907 | 0.1174 | 21056 | 3.622e+16 | match |
| `agen-metrth2-dominion-s0p3443-opus55` | 4920 | 2.603e+06 | 3.169 | 0.1142 | 21708 | 6.03e+16 | match |
| `agen-metrth2-dominion-s0p474-opus55` | 6300 | 2.808e+06 | 3.408 | 0.1138 | 21803 | 6.486e+16 | match |
| `agen-metrth2-dominion-s0p6528-opus55` | 8040 | 8.752e+06 | 6.547 | 0.0615 | 42696 | 1.315e+17 | match |
| `agen-metrth2-dominion-s0p766-opus55` | 8700 | 8.752e+06 | 6.547 | 0.0615 | 42696 | 1.315e+17 | match |
| `agen-metrth2-dominion-s0p8079-opus55` | 9300 | 8.752e+06 | 6.547 | 0.0615 | 42696 | 1.315e+17 | match |
| `agen-metrth2-dominion-s0p8522-opus55` | 9720 | 8.752e+06 | 6.547 | 0.0615 | 42696 | 1.315e+17 | match |
| `agen-metrth2-dominion-s0p9481-opus55` | 11700 | 8.752e+06 | 6.547 | 0.0615 | 42696 | 1.315e+17 | match |
| `agen-metrth2-dominion-s0p99-opus55` | 12180 | 8.752e+06 | 6.547 | 0.0615 | 42696 | 1.315e+17 | below |
| `agen-metrth2-earthborne-s0p428571-gpt5` | 22427 | 3.326e+08 | 77.16 | 0.0273 | 99691 | 3.746e+18 | below |
| `agen-metrth2-earthborne-s0p428571-opus45` | 22427 | 3.083e+08 | 246.3 | 0.0275 | 99083 | 3.62e+18 | below |
| `agen-metrth2-earthborne-s0p428571-opus46` | 22427 | 7.654e+08 | 440.2 | 0.0069 | 200000 | 3.478e+18 | below |
| `agen-metrth2-earthborne-s0p428571-gpt54` | 22427 | 7.654e+08 | 246.3 | 0.0115 | 200000 | 5.517e+18 | below |
| `agen-metrth2-earthborne-s0p428571-opus47` | 22427 | 7.654e+08 | 473.3 | 0.0109 | 200000 | 5.483e+18 | below |
| `agen-metrth2-earthborne-s0p428571-gpt55` | 22427 | 8.907e+08 | 508.9 | 0.0057 | 200000 | 4.867e+18 | match |
| `agen-metrth2-earthborne-s0p761905-gpt55` | 55372 | 8.907e+08 | 508.9 | 0.0057 | 200000 | 4.867e+18 | below |
| `agen-metrth2-earthborne-s0p428571-opus48` | 22427 | 8.257e+08 | 547.2 | 0.0150 | 184445 | 7.693e+18 | below |
| `agen-metrth2-earthborne-s0p428571-fable5` | 22427 | 6.578e+08 | 731.5 | 0.0051 | 200000 | 3.035e+18 | below |
| `agen-metrth2-earthborne-s0p428571-gpt56sol` | 22427 | 5.653e+08 | 264.9 | 0.0079 | 200000 | 3.785e+18 | match |
| `agen-metrth2-earthborne-s0p761905-gpt56sol` | 55372 | 5.653e+08 | 264.9 | 0.0079 | 200000 | 3.785e+18 | below |
| `agen-metrth2-earthborne-s0p428571-opus5` | 22427 | 6.578e+08 | 409.4 | 0.0112 | 200000 | 4.872e+18 | match |
| `agen-metrth2-earthborne-s0p428571-fable51` | 22427 | 6.578e+08 | 284.8 | 0.0081 | 200000 | 4.792e+18 | match |
| `agen-metrth2-earthborne-s0p761905-fable51` | 55372 | 1.762e+09 | 632.7 | 0.0048 | 200000 | 7.653e+18 | below |
| `agen-metrth2-earthborne-s0p904762-fable51` | 74842 | 1.762e+09 | 632.7 | 0.0048 | 200000 | 7.653e+18 | below |
| `agen-metrth2-earthborne-s0p99-fable51` | 110018 | 1.762e+09 | 632.7 | 0.0048 | 200000 | 7.653e+18 | below |
| `agen-metrth2-earthborne-s0p428571-gpt6astra` | 22427 | 5.395e+07 | 66.74 | 0.0109 | 200000 | 8.715e+17 | match |
| `agen-metrth2-earthborne-s0p761905-gpt6astra` | 55372 | 6.578e+08 | 786.5 | 0.0090 | 200000 | 8.772e+18 | match |
| `agen-metrth2-earthborne-s0p904762-gpt6astra` | 74842 | 7.096e+08 | 909.3 | 0.0129 | 200000 | 1.361e+19 | match |
| `agen-metrth2-earthborne-s0p99-gpt6astra` | 110018 | 7.096e+08 | 909.3 | 0.0129 | 200000 | 1.361e+19 | below |
| `agen-metrth2-earthborne-s0p428571-opus55` | 22427 | 2.111e+08 | 62.07 | 0.0106 | 200000 | 1.235e+18 | match |
| `agen-metrth2-earthborne-s0p761905-opus55` | 55372 | 1.633e+09 | 440.2 | 0.0078 | 200000 | 7.064e+18 | match |
| `agen-metrth2-earthborne-s0p904762-opus55` | 74842 | 1.633e+09 | 440.2 | 0.0078 | 200000 | 7.064e+18 | below |
| `agen-metrth2-earthborne-s0p99-opus55` | 110018 | 1.633e+09 | 440.2 | 0.0078 | 200000 | 7.064e+18 | below |
| `agen-metrth2-nanogpt-s0p011-gpt55` | 86400 | 1.339e+08 | 89.21 | 0.0133 | 200000 | 1.703e+18 | below |
| `agen-metrth2-nanogpt-s0p011-fable5` | 86400 | 3.424e+07 | 159.4 | 0.1680 | 13870 | 1.963e+18 | match |
| `agen-metrth2-nanogpt-s0p011-gpt56sol` | 86400 | 1.681e+08 | 82.96 | 0.0107 | 200000 | 1.534e+18 | match |
| `agen-metrth2-nanogpt-s0p011-opus5` | 86400 | 5.82e+07 | 43.18 | 0.0222 | 123103 | 6.243e+17 | match |
| `agen-metrth2-nanogpt-s0p011-fable51` | 86400 | 6.772e+07 | 43.18 | 0.0172 | 159817 | 9.055e+17 | match |
| `agen-metrth2-nanogpt-s0p011-gpt6astra` | 86400 | 5.001e+07 | 103.1 | 0.0488 | 54565 | 2.053e+18 | match |
| `agen-metrth2-nanogpt-s0p011-opus55` | 86400 | 8.501e+07 | 27.94 | 0.0145 | 190962 | 6.587e+17 | match |
| `agen-metrth2-azspcs-s1-opus45` | 648000 | 2.728e+07 | 30.04 | 0.0553 | 47857 | 4.67e+17 | below |
| `agen-metrth2-azspcs-s1-gpt54` | 648000 | 1.278e+07 | 10.88 | 0.0963 | 26262 | 3.152e+17 | below |
| `agen-metrth2-azspcs-s1-opus47` | 648000 | 9.892e+07 | 110.9 | 0.0571 | 46256 | 1.728e+18 | below |
| `agen-metrth2-azspcs-s1-gpt56sol` | 648000 | 9.17e+07 | 71.76 | 0.0439 | 60921 | 1.884e+18 | below |
| `agen-metrth2-azspcs-s1-fable51` | 648000 | 9.17e+07 | 148.2 | 0.0607 | 43328 | 2.389e+18 | match |
| `agen-metrth2-azspcs-s1-gpt6astra` | 648000 | 1.339e+08 | 409.4 | 0.0945 | 26837 | 9.093e+18 | match |
