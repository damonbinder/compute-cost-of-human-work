# Vals Time Horizon Index: KSP, October 2026

Six rows from the Vals AI Time Horizon Index: KSP board, updated 2026-10-07,
one per model that completed at least one mission and is not covered by the
earlier KSP note. They follow `research/vals-ksp/vals-ksp.md`: the work unit is the
first N missions of the ladder, N the rungs the model completed; human time is
Vals's own conversion at exactly N rungs; compute is the campaign's counted
tokens prorated to the day the model completed rung N.

## Summary

| point_id | Model | Rungs | Rung day / 5 | Campaign tokens | Prorated tokens | Human time (s) | compute_flops |
|---|---|---:|---:|---:|---:|---:|---:|
| game-ksp-ladder27-opus55max | Claude Opus 5.5 (max) | 27 | 3.5833 | 46,160,645 | 33,081,488 | 305,251 | 1.691e19 |
| game-ksp-ladder27-gpt6astra | GPT-6 Astra (max) | 27 | 2.8750 | 126,840,195 | 72,933,112 | 305,251 | 5.095e19 |
| game-ksp-ladder19-fable51max | Claude Fable 5.1 (max) | 19 | 4.8333 | 348,680,415 | 337,055,410 | 207,366 | 1.076e20 |
| game-ksp-ladder15-gem4argon | Gemini 4 Argon (high) | 15 | 2.9167 | 139,104,247 | 81,145,071 | 147,138 | 2.002e19 |
| game-ksp-ladder5-gem38flash | Gemini 3.8 Flash (high) | 5 | 2.2917 | 191,066,513 | 87,573,426 | 32,580 | 7.931e18 |
| game-ksp-ladder3-kimik3 | Kimi K3 (max) | 3 | 1.0417 | 33,625,779 | 7,005,595 | 16,980 | 1.750e18 |

All six are `match` on completion. Three rows rest on the campaign's own
measured token split, one on gross tokens split at verified billed rates, and
two (Astra and Argon) on a cost inversion, as in the earlier KSP note.

The arithmetic is `research/vals-ksp-2026-10/compute_vals_ksp_2026_10.py`. The
progress series is `research/vals-ksp-2026-10/ksp-series-2026-10-07.json`,
transcribed from the board bundle `_astro/timeHorizon.By88J3gp.js`; the task
texts are `task-descriptions.csv`. Reproduce with

```
python3 dataset/research/vals-ksp-2026-10/compute_vals_ksp_2026_10.py \
    --models dataset/models.csv \
    --candidate-models dataset/models.csv \
    --points dataset/points.csv --out NEW_OUTPUT.csv
```

Claude Opus 5.5 and Gemini 4 Argon use the model records derived in
`research/model-priors/autumn-2026.md`.

<a id="what-changed-on-the-board"></a>

## What changed on the board

The board now carries 13 models. Vals states that "the September results
replace the earlier Opus 5, GPT-5.6 Sol, and Kimi K3 campaigns", rerun from
fresh starts after a fix to a 20-second control-call timeout that could
interrupt long time-warps, and that Gemini 3.8 Flash was also rerun fresh.
Claude Opus 5 now scores 18.83% at $1,348.77 (it was 13.67% at $1,308.94) and
GPT-5.6 Sol 23.83% at $2,027.20 (it was 13.00% at $668.09). Those two models
have rows built on the earlier campaigns, `game-ksp-ladder4-opus5max` and
`game-ksp-ladder3-gpt56sol`, documented in the earlier KSP note. Opus 4.8, GPT-5.5,
Grok 4.5, Grok 4.6 and Muse Spark 1.1 keep their old campaigns.

The board now labels its dollar "Recorded API cost": requests that returned
cost metadata, excluding unavailable charges and hosting, "recorded subtotals,
not complete campaign bills". For seven models it also publishes the
campaign's token totals, with the cache split for six.

Muse Spark 1.1 (1.67%, half a rung) still completes no mission and gives no
row. Muse Spark 1.3 was stopped early and is not on the board.

<a id="human-time"></a>

## Human time

Vals has replaced the five-rung table with a conversion for all 28 planetary
rungs. Transcribed from the bundle: each destination's landing rung takes the
marathon's timestamped landing leg (Mun 120, Minmus 31, Duna 216 as Ike plus
Duna, Ike 180, Gilly 113, Dres 100, Eeloo 190, Moho 418, Vall 68, Bop 388,
Pol 53, Laythe 300, Tylo 111, Eve 315 minutes), and the return rung adds an
explicit return leg where the marathon has one (Mun 12, Minmus 13, Gilly 60,
Moho 120, Dres 160, Laythe 95, Eve 60). Up to rung 5 the hours are those
minutes summed, the old table unchanged. Beyond rung 5 Vals scales the
remaining legs so that rung 28 reaches its reference total, 90 h 42 min on the
marathon-based reference or 120 h 23 min on the survey-based one:

```
hours(N) = h5 + share(N) × (H_ref − h5)
```

where h5 is the first five rungs' 9.05 h and share(N) is the fraction of the
later rungs' leg minutes completed by rung N.

Every row takes the faster reference, which is what the board plots. The
script reproduces the board's own figures: 4 h 43 min at 10%, 87 h 9 min for
Opus 5.5, 85 h 41 min for Astra, 57 h 36 min for Fable 5.1, 47 h 14 min for
Argon, 11 h 16 min for Gemini 3.8 Flash. At whole rungs the slower reference
gives 404,381 s at N = 27, 270,910 s at 19 and 188,786 s at 15; each row's
`notes` states its figure. Rows at five rungs or fewer are unaffected.

The caveats in `research/vals-ksp/vals-ksp.md#human-time` carry
over, and beyond rung 5 a further one: the per-rung minutes are no longer
recorded legs but Vals's interpolation of the marathon's remaining time.

<a id="compute"></a>

## Compute

**Proration.** As in the earlier note, `f = day(rung N) / 5` on the board's hourly
progress series, the first sample at or after the rung was reached, so each day
is high by up to one hour.

**Measured splits (Opus 5.5, Fable 5.1, Gemini 3.8 Flash).** The board's
campaign totals give counted tokens directly, input less cache reads plus
output, and the cache-read multiple `alpha = C / B` is the run's own.

**Kimi K3.** The board gives gross input (374,582,733) and output (1,078,246)
but no split. Vals is billed 3.00 / 0.30 / 15.00 per million for Kimi K3 with
cache writes at the input rate, fitted exactly to the per-call costs of its
Terminal-Bench-Science run (`research/vals-tbscience-2026-11/billed-prices.csv`),
so the $216.43 recorded cost fixes the non-cached input at 32,547,533 and the
counted total at 33,625,779.

**Cost inversion (GPT-6 Astra, Gemini 4 Argon).** The board gives only the
recorded dollar. As on the earlier rows, it is inverted to counted tokens on a
same-model donor's cache structure:

| Model | Donor | alpha | Campaign tokens |
|---|---|---:|---:|
| GPT-6 Astra | Artificial Analysis Terminal-Bench 2.1, max (`research/terminal-bench.md`) | 4.962 | 144,953,496 |
| GPT-6 Astra | Vals Terminal-Bench-Science, max, Mini-SWE-agent | 12.985 | 110,990,321 |
| Gemini 4 Argon | Vals Terminal-Bench-Science, high, Mini-SWE-agent | 2.650 | 139,104,247 |

Astra's central is the geometric mean of its two donors, 126,840,195, under the
two-transfer rule; Argon has one donor. Prices are the rates Vals is billed,
fitted to per-call or per-task costs on its Terminal-Bench-Science runs: Astra
10.00 / 1.00 / 50.00 per million and Argon 4.00 / 0.20 / 20.00, which is twice
Google's listed 2.00 / 0.10 / 10.00 and fits all 31 of Argon's per-task costs to
4e-8. Fresh input is priced at the input rate, not Astra's 12.50 cache-write
rate, as the earlier rows do.

**Argon's dollar is a lower bound.** Vals states that the subtotal "omits 108
successful requests and 22 failed or unresolved attempts without returned
charges". Its row is low by that share, which is not quantified.

**Attention.** `attention_context = alpha × 2,783`, the earlier rows' rule,
below the 200,000 cap and half the prorated tokens. The range takes the
1,976 and 19,088 ends of the constant and the model's parameter range.

**Two contexts are held down by cache rewrites.** Fable 5.1's campaign wrote
346,156,269 tokens to cache against 808,050,420 reads, so its alpha is 2.317
and its context 6,449 tokens for a five-day session. Argon's donor, with
Google's implicit caching, gives 2.650 and 7,376. Both read like the GPT-5.5
case in the earlier note, where re-prefill rather than a growing dialog drives
the count. The alternative is the same model's mean cached prefix per call on
Vals's Terminal-Bench-Science run, board cache reads over 70 × turns: 172,210
for Fable 5.1 and the 200,000 cap for Argon. That would give 2.742e20 and
3.431e19, 2.5x and 1.7x the rows. The rows follow the rule.

<a id="game-ksp-ladder27-opus55max"></a>

## game-ksp-ladder27-opus55max

Claude Opus 5.5 at compute effort max. Score 91.333%: Vals states the campaign
"verified all 27 missions through the Eve landing, earned 40% credit on Eve
return". Rung 27 at day 3.5833, f = 0.71666. Measured split: 46,160,645 counted
tokens over the campaign, alpha 64.05; prorated 33,081,488. Context 178,259,
`attention_ratio` 2.195 at the registry's 80B; **1.691e19** FLOPs, range
7.00e18 to 3.84e19. Human time 305,251 s (84.8 h). The cheapest of the six per
human-second, at 5.5e13.

<a id="game-ksp-ladder27-gpt6astra"></a>

## game-ksp-ladder27-gpt6astra

GPT-6 Astra at reasoning effort max. Score 90.500%: 27 rungs plus partial
credit on Eve return. Rung 27 at day 2.8750, f = 0.575. The $4,206.59 recorded
cost inverts to 126,840,195 counted tokens (two donors, 31% apart); prorated
72,933,112. Context 22,339 at alpha 8.027, `attention_ratio` 0.1644;
**5.095e19** FLOPs, range 1.71e19 to 1.66e20. Human time 305,251 s, the same
work unit as Opus 5.5's row.

<a id="game-ksp-ladder19-fable51max"></a>

## game-ksp-ladder19-fable51max

Claude Fable 5.1 at compute effort max. Score 63.333%, exactly 19 rungs
through the Bop landing. Rung 19 at day 4.8333, f = 0.96666, so the row carries
almost the whole campaign. Measured split: 348,680,415 counted tokens, most of
them cache writes; prorated 337,055,410. Context 6,449, `attention_ratio`
0.0641; **1.076e20** FLOPs, range 4.29e19 to 3.56e20. Human time 207,366 s
(57.6 h).

<a id="game-ksp-ladder15-gem4argon"></a>

## game-ksp-ladder15-gem4argon

Gemini 4 Argon at reasoning effort high. Score 52.500%: 15 rungs through the
Moho landing plus 0.75 of the Moho return. Rung 15 at day 2.9167, f = 0.58334.
The $708.63 recorded subtotal inverts to 139,104,247 counted tokens; prorated
81,145,071. Context 7,376, `attention_ratio` 0.0281 at the registry's 120B;
**2.002e19** FLOPs, range 8.33e18 to 5.94e19, a lower bound on the dollar.
Human time 147,138 s (40.9 h).

<a id="game-ksp-ladder5-gem38flash"></a>

## game-ksp-ladder5-gem38flash

Gemini 3.8 Flash at reasoning effort high, rerun fresh. Score 18.833%: 5 rungs
through the Duna landing plus 0.65 of the Duna return. Rung 5 at day 2.2917,
f = 0.45834. Measured split: 191,066,513 counted tokens, alpha 8.375; prorated
87,573,426. Context 23,309, `attention_ratio` 0.1320; **7.931e18** FLOPs, range
2.94e18 to 2.63e19. Human time 32,580 s, the last rung of the original table.

<a id="game-ksp-ladder3-kimik3"></a>

## game-ksp-ladder3-kimik3

Kimi K3 at reasoning effort max, rerun fresh. Score 10.500%: 3 rungs plus 0.15
of the Minmus return. Rung 3 at day 1.0417,
f = 0.20834. Counted tokens 33,625,779 from the cost split above, alpha 10.17;
prorated 7,005,595. Context 28,308, `attention_ratio` 0.2007 on the registry's
reported shape (24 full-attention layers at query width 15,360);
7,005,595 × 2.08e11 × 1.2007 = **1.750e18** FLOPs, range 1.40e18 to 4.32e18. Human time
16,980 s, the same work unit as the two other three-rung rows.
