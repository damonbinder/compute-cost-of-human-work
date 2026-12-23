# The compute_flops range

`compute_flops_low` and `compute_flops_high` bracket `compute_flops` against two
named uncertainties, and a third where it applies: the model's active-parameter
range; the new-tokens-per-call constant, which sets the mean attended context on
the rows that took it from the cache-implied route and, inverted on the input
side, the processed count and context of the METR rows; and, where it has to be
estimated, the share of a run's input that the provider's caching would serve,
or on the METR rows the generated output. Both ends are recomputed through the
recipe of `research/attention-correction.md`, not applied as a multiplier,
because the attention shape of an `estimated` model is itself a function of the
active-parameter count and moves with it.

The script is `research/compute-range/compute_range.py`, with the per-row
cache-read multiples in `research/compute-range/cache-alpha.csv`. It writes the
per-row ranges and a run summary.

## The recipe at each end

A row's compute is a term in the weight matrices, a term in the attention
products, and on a few `operation_count` rows a remainder that is neither:

```
compute_flops = other  +  2 · N_active · P  +  4 · L · d_attn · N̄ · P
```

`P` is the processed positions, `N̄` the mean attended context, and `L` and
`d_attn` the attention shape. The low end takes the low parameter count with the
attention shape that goes with it and the low context; the high end takes all
three high:

```
low  = other + 2 · N_low  · P + 4 · L(N_low)  · d(N_low)  · N̄_low  · P
high = other + 2 · N_high · P + 4 · L(N_high) · d(N_high) · N̄_high · P
```

For `attention_basis = estimated` the shape at each end is
`L = share · (N / 196608)^(1/3)`, `d_attn = 128 · (N / 196608)^(1/3)` at the
model family's full-attention layer share, the rule of
`research/attention-correction.md#model-architectures` applied to that end's
parameter count rather than to the central. For `attention_basis = reported` the
shape is a fact about the model and is held fixed at both ends. The shape rule
is worth a factor of about 2 on the attention term across a 5× parameter band —
`L` and `d_attn` each scale as `N^(1/3)`, so `L · d_attn` scales as `N^(2/3)` —
and taking it at the central instead would understate the bar's asymmetry.

`P` is recovered from the row itself rather than from `tokens`. For a
`params_tokens` row, `compute_flops = 2 · N_active · P · (1 + r)` with `r` the
`attention_ratio` recomputed from the recorded context, so
`P = compute_flops / (2 · N_active · (1 + r))` and `other = 0`. That equals
`tokens` on 969 of the 988 rows where the two can be compared; on the other
nineteen — the Noy and Zhang, LUMEN, BALROG-VLM, ARTEMIS and patient-message
rows — the counted total covers a helper model as well, and `P` is the effective
processed-position count at the primary model's coefficient. For the sixteen
`operation_count` rows that apply the shared coefficient to a text backbone, `P`
is `tokens`, the parameter-proportional part is `2 · N_active · tokens`, and the
remainder — a vision or audio encoder — is held fixed at both ends. For the
three rows with a parameter range and no attention term at all, the architecture
op count is proportional to the parameter count throughout, so the whole figure
scales.

`P` is the same at both ends except on the METR rows, whose processed count
moves with the constant and the output (see the METR section below), and on the
rows whose bar carries a cached-share spread. On the `operation_count` rows it is fixed
at both ends.

<a id="the-constant"></a>

## The constant's percentiles

`research/attention-correction.md#cache-implied-context` sets a cache-implied
context as `N̄ = alpha · n`, with `alpha = C / P` the run's cache-read multiple
and `n` the new tokens per call, held at 2,800 everywhere. The sixteen official
Terminal-Bench 2.1 leaderboard submissions are the only agent runs in the
collection publishing `uncached_input_tokens`, `cached_input_tokens` and
`output_tokens` per trial, so they are what the constant rests on. Inverting the
same relation on each, `n = P² / (2·C_cache)` with `P` the uncached plus output
per trial and `C_cache` the cached reads alone — the same quantity
`alpha = C_cache / P` is defined against.

| Submission | n |
|---|---:|
| glm-5.1 max, Claude Code | 1758 |
| openai/gpt-5.6-terra max, Codex | 1928 |
| gpt-5.6-sol max, Codex | 2024 |
| cursor/grok-4.5, Cursor CLI | 2089 |
| openai/gpt-5.6-luna max, Codex | 2094 |
| anthropic/claude-sonnet-5 high, Claude Code | 2095 |
| anthropic/claude-opus-4-7 max, Terminus 2 | 2830 |
| anthropic/claude-opus-4-7 max, Claude Code | 3034 |
| anthropic/claude-opus-4-8 high, Claude Code | 3049 |
| anthropic/claude-fable-5 high, Terminus 2 | 4676 |
| anthropic/claude-fable-5 xhigh, Claude Code | 5980 |
| gemini/gemini-3.1-pro-preview high, Gemini CLI | 7962 |
| gemini/gemini-3-pro-preview high, Gemini CLI | 10279 |
| gemini/gemini-3-pro-preview high, Terminus 2 | 19054 |
| gemini/gemini-3.1-pro-preview high, Terminus 2 | 19121 |
| openai/gpt-5.5 xhigh, Codex | 336382 |

| Statistic | n |
|---|---:|
| 10th percentile | 1976 |
| median | 3041 |
| 90th percentile | 19088 |

Percentiles interpolate linearly between order statistics. **The central is
2,800.** The median of 3,041 is within the rounding the figure carries, and three independent
sources that count calls rather than inferring them bracket 2,800 from both
sides: GAIA's 57 measured per-run call counts give 1,415, SWE-Marathon's 2,129
measured rollout turn counts give 1,475, and GDPval's 60.47 measured mean turns
give 3,588. The bar is therefore 0.71× to 6.8× the central.

The distribution is bimodal, and the split is by model rather than by harness:
every value above 7,000 is a Gemini model, under Gemini CLI and under Terminus 2
alike, while Anthropic models under Terminus 2 give 2,830 and 4,676. No row in
the affected set is a Gemini model under either of those harnesses, so the upper
mode widens the bar without any row sitting in it. The `gpt-5.5` Codex outlier at
336,382 sits above the 90th percentile and does not set it; its own note records
that its counted tokens are largely repeated re-prefill rather than a cached
dialog, so it is the assumption `n = 2,800` that fails on that run, not the
arithmetic.

**The input-side inversion.** The METR rows hold the generated output out of the
cached dialog, so they need the constant without output. Inverting each
submission as `n = U²/(2·(U + R))`, with `U` the uncached input and `R` the cache
reads per trial, matches `sqrt(2·(C − O)·n)` and gives a median of 1,269 and 10th
and 90th percentiles of 857.5 and 6,826.2. The 2,800 above is the same inversion
with output included, 2,783 before rounding.

Each row's `alpha` is a property of the run. Holding `alpha` fixed and varying
`n` is therefore the right shape for the bar: it asks what the row's own measured
cache structure implies if the per-call cadence is at the edge of the range the
sixteen runs show, rather than re-deriving the cache structure.

<a id="the-context-band"></a>

## Which rows get a context band

The 505 rows whose `attention_context` came from the cache-implied route, and no
others. At each end,

```
N̄_low  = min( alpha · 1976,  counted tokens / 2,  200000 )
N̄_high = min( alpha · 19088, counted tokens / 2,  200000 )
```

with the same two bounds the central respects. `research/compute-range/cache-alpha.csv`
carries each row's `alpha` and where it came from.

| Rows | alpha from |
|---:|---|
| 240 | Terminal-Bench 4.0, the cell's own Harbor Hub per-trial cache reads |
| 157 | Terminal-Bench-Science 0.1, the trial's own Harbor Hub cache reads |
| 92 | Epoch AI SWE-bench bins, each bin's own per-instance cache reads |
| 6 | Vals AI KSP, one transferred Terminal-Bench donor run per model |
| 4 | Artificial Analysis Terminal-Bench v4.0, the board's own `cacheableInput` |
| 1 | `agen-omegause-officeval-minimaxm3`, the row's own inverted cache structure, alpha 27.83 |
| 5 | FrontierMath Erdős, each problem's own pooled cache reads over its published resolutions |

Reproducing `min(alpha · 2800, counted / 2, 200000)` returns the recorded
`attention_context` on all 505 to within the six significant figures the column
carries. The six Vals KSP rows used 2,783 rather than 2,800, a
0.6% difference that sits well inside the band.

On 57 of the 505 both ends are held by the same bound — the half-counted-tokens
value on most, the 200,000 cap on the rest — so the band collapses; 48 of those
keep a parameter range and 9 end up with no bar. Of the 59 rows at the cap, the
31 that reach it through the cache-implied tier take `high = 200000`, and 23 of
them get a low end below the cap from the cache-implied value at the low
constant; the 28 with no donor take no context band at all, because there is no
cache structure to vary.

Rows whose context came from the run's own per-call or per-turn records, from a
per-source mean over published turn counts, or from half the counted tokens
carry no context band. None of those three moves with the constant. Their bar is
the parameter range alone.

## What the range does not cover

Everything in this file is a sensitivity range on two inputs. It is not a
confidence interval on a row's FLOPs, and the largest identified errors in the
collection are outside it.

**Borrowed token counts.** A row whose `compute_evidence` is
`transferred_workload` takes its workload from a different work unit, and the
transfer error is not represented here. So is the donor structure behind the six
Vals KSP rows: their `alpha` comes from a Terminal-Bench run of the same model
in a different harness, and the bar varies `n` while holding that borrowed
`alpha` fixed.

**Resolved-trials-only averaging.** Where a benchmark aggregate divides a run
total by resolved trials rather than by attempts, the grain of the resulting
per-task figure is a modelling choice, not a measured quantity, and it does not
move across the bar.

**The attention-shape rule.** `research/attention-correction.md` takes a
per-family share of the dense layer count for an `estimated` model, on the
evidence that every frontier architecture disclosed since March 2025 moves layers
to a local window or a linear state. The share itself is an assumption worth
about 0.4× to 1.5× on the attention term and it is not in the bar: the shape
moves across the bar only through the parameter count, never through the rule.

**The cap and the fallback.** The 200,000 cap and half the counted tokens are
bounds with no run behind them on the rows they hold. They bound both ends here
rather than being varied.

**Whether the provider offered caching.** A row's compute is what the task costs
run sensibly, with caching where the provider offered it. Whether it was offered
is decided per row and not banded; the six METR `GPT-4 0314` rows, for which no
cached tier existed, are charged as run. The bars of the rows whose caching is
credited in `research/caching/recompute_cached.py` and
`research/caching/recompute_remaining.py` are set by those scripts, at each
defensible caching reading and the ends of the parameter band, or on the
Vending-Bench 2 rows at the ends of the new-tokens-per-call constant through the
trim-cycle geometry; this note's script does not reproduce them.

**Everything on the human side.** `human_time`, its statistic, its subset and
the performance comparison are untouched. A ratio of FLOPs to human seconds
carries this bar on the numerator only.

<a id="the-metr-rebuild"></a>

## The METR rows: the constant and the output move the processed count

The 277 METR rows whose provider offered caching are rebuilt per run as cached
runs (`research/metr/cache-accounting.md#caching-credited`):

```
D = min(C − O, sqrt(2 · (C − O) · n))     P = D + O     N̄ = min(D / 2, 200,000)
```

at the input-side constant, 1,269 at the central. Both `n` and the generated
output `O` carry ends. `n` takes 857.5 and 6,826.2. `O` takes the 25th and 75th
percentile residuals of the billed donor fit it is transferred from, or the
25th and 75th percentiles of the five reasoning donors' fits on the three aliases
with no billed donor; on the eighteen `DeepSeek-R1` rows it is read from each
run's own bill and has no band. Each end reruns the per-run geometry, so `P` and
`N̄` both move:

```
low  = min over (n, O) ends of  2 · N_low  · P(n, O) + 4 · L(N_low)  · d(N_low)  · N̄(n, O) · P(n, O)
high = max over (n, O) ends of  2 · N_high · P(n, O) + 4 · L(N_high) · d(N_high) · N̄(n, O) · P(n, O)
```

The extremes are taken over the four combinations, with the central, because a
single-call run's `D` saturates at `C − O` and the mapping is then flat in `n`.
The 200,000 cap applies, as it does on every tier, and binds no central.

All 277 rows carry a bar. Its median spans 10.9 from low to high and the widest
15.8, on `agen-metr3-filerecovery-o1`. The six `GPT-4 0314` rows keep the
September treatment, `P = C` with the constant moving only the trajectory length
the context is read off, at the ends 1,976 and 19,088.

## Coverage and what the bar looks like

1,414 of the 1,684 rows carry a bar. Rows combining both uncertainties,
parameter-only rows and context-only rows — an open-weight model with a reported
parameter count on a cache-implied or METR row — all appear.

| Rows without a bar | Why |
|---:|---|
| 106 | An attention term on a reported parameter count, with no context band: neither uncertainty applies |
| 131 | No attention term and no parameter range |
| 9 | A cache-implied row with a reported parameter count whose context band collapsed onto a bound |
| 5 | `compute_method = reported`: the FLOPs do not derive from a parameter count |

The median row spans a factor of 5.4 from low to high and the widest 14.1. (After
the 2026-12-22 merges the median over the 4,606 rows with a bar is 5.5 and the
widest 19.3, on Terminal-Bench 4.1 cells; the METR rows reach 15.8.) The
floor is the parameter band's own shape — the median `active_parameters` range
spans 5.0 — widened where a second band applies and by the shape rule that makes
the attention term move as `N^(2/3)` on top of it. The widest row in the file is
`media-blender-cabin-gpt-5-6-terra-ultra` at 14.1, and the next five are
Terminal-Bench 4.0 and Terminal-Bench-Science cells at 12.5 to 13.2, where a
cache-implied context band sits on top of a wide parameter prior; `reas-epoch-mathl5-qwenturbo24` at 8.9 is the widest
carried by a parameter prior alone.
