# Attention in compute_flops

`compute_flops` is the best estimate of total FLOPs, so it carries the attention
term rather than leaving it alongside. This note holds the recipe, the attention
shape assumed for every model, the mean attended context assumed for every
row that carries the term, and the separate treatment of the METR rows, whose
token counter is inclusive of cache reads and whose own billing says none were
served.

The script is `research/attention-correction/apply_attention.py`, with the
architecture table in `research/attention-correction/architectures.py`; it
writes the per-row corrections.

## The recipe

A decoder-only transformer with `L` layers, `n_q` query heads of width `d_head`,
and `d_attn = n_q · d_head` spends, per query position attending over `N_ctx`
keys and per layer, one length-`d_head` dot product per head per key in `QK^T`
and the same count again in `A·V`. At two FLOPs per multiply-add,

```
attention FLOPs per processed position = 4 · L · d_attn · N_ctx
parameter FLOPs per processed position = 2 · N_active
attention_ratio  r                     = 2 · L · d_attn · N_ctx / N_active
```

This is the forward third of PaLM's `12·L·H·Q·T`
([Chowdhery et al. (2022)](https://arxiv.org/pdf/2204.02311), §2).
[Kaplan et al. (2020)](https://ar5iv.labs.arxiv.org/html/2001.08361) Table 1
gives `2·n_layer·n_ctx·d_attn`, which counts one of the two matmuls and so
halves the term; PaLM's is the one used here. For a dense transformer with the
standard 4× MLP, non-embedding parameters are about `12·L·d_model²` and
`d_attn = d_model`, which collapses the ratio to `r ≈ N_ctx / (6 · d_model)`.

Three things follow.

**The width is the query width, not the model width.** `d_attn` is `n_q · d_head`.
It equals `d_model` for Llama-style models and does not in general: `gpt-oss-120b`
is 2,880 wide with 64 heads of 64, so `d_attn = 4096`, and DeepSeek-V3's MLA
carries 128 heads of 192-wide query/key and 128-wide value against a 7,168-wide
model, an effective 20,480.

**An MoE model keeps its full `L · d_attn` while `N_active` is small.** The ratio
has `N_active` in the denominator and the attention shape in the numerator, and
mixture-of-experts routing cuts the first without touching the second. On the
2024 to mid-2025 full-attention MoEs a dense bracket sized to the active count
understates `r` by 1.6–3.0×. It does not follow that a 2026 model is in that
mode, and the shapes section below sets out why not.

**A cache read contributes attention but not a weights pass.** Cached prefix
tokens are keys, not queries: they raise the context that every position
appended after them attends over, and they take no forward pass through the
weights. So the correct accounting counts attention for cached-prefix positions
that were attended over, and counts the parameter term only on positions that
were actually processed.

Writing `P` for processed positions and `N̄` for their mean attended context, a
row's compute is

```
compute_flops = 2 · N_active · P  +  4 · L · d_attn · N̄ · P
```

For a `params_tokens` row the counted tokens are the processed positions, so
this is the parameter-only value `2 · N_active · P` times `(1 + r)`. For a row whose counted total
includes cache reads, `P` is rebuilt as the positions a run using the provider's
caching would process; see the METR section.

`attention_context` records `N̄` and `attention_ratio` records `r`, so any reader
can divide the term back out.

The term is applied to every `params_tokens` row and to the `operation_count`
rows whose recipe applies the shared coefficient to a text backbone and leaves
the attention term out. Every other `operation_count` row either counts its
attention products from the architecture already — the encoder and
encoder-decoder recipes, the RULER rows, the 405B needle row — or runs no
language backbone at all.

<a id="model-architectures"></a>

## Model architectures

`models.csv` carries `attention_layers` (`L`), `attention_width` (`d_attn`) and
`attention_basis`. `L` counts only layers whose attention cost grows with
context: sliding-window, banded and linear-attention layers are excluded,
because their per-position cost is bounded by the window or by the recurrent
state.

**`attention_basis = reported`** covers 88 models whose configuration is public.
The parameter counts for these already cite the configuration or model card that
fixes the shape; the values are read from the same place. The cases where the
shape is not simply `L` full layers at `d_model` wide:

| Model | L | d_attn | Why |
|---|---:|---:|---|
| DeepSeek-V3, -V3-0324, -V3.2, R1, R1-0528, Prover-V2 | 61 | 20480 | MLA: 128 heads of 192-wide query/key and 128-wide value, against `d_model` 7168 |
| Kimi K2, K2.5, K2.6 | 61 | 10240 | MLA: 64 heads at the same latent shape |
| Kimi K3 | 24 | 15360 | MLA: 96 heads of 192-wide query/key and 128-wide value, as Kimi K3.1 Pro; 69 of 93 layers are KDA linear attention, per `research/apex-agents.md` |
| gpt-oss-120b | 18 | 4096 | half of 36 layers run a 128-token banded window; 64 heads of 64 |
| gpt-oss-20b | 12 | 4096 | half of 24 layers banded; same head shape |
| Gemma 2 9B, 2 27B | 21, 23 | 4096 | alternating local and global attention, global layers only |
| Gemma 3 27B | 10 | 4096 | 5:1 local-to-global interleave over 62 layers |
| Llama 4 Scout, Maverick | 12 | 5120 | chunked attention on three layers in four |
| PaLM 540B, Minerva 62B | 118, 64 | 12288, 8192 | multi-query attention, `n_q · d_head` |

DeepSeek-V3.2's sparse attention reads a fixed 2,048 selected tokens rather than
the whole prefix, so its three rows are an upper bound. The MLA figures are the
prefill form; the absorbed decode form is more expensive still.

**`attention_basis = estimated`** covers every model whose architecture is not
disclosed, which is all of the closed frontier models and so most of the rows.
The shape has to be consistent with the active-parameter prior that
`active_parameters` already carries, and there is no total-parameter estimate in
the file to bracket against. A dense decoder has about `12 · L · d²`
non-embedding parameters, and large models sit near an aspect ratio
`d = 128 · L` — GPT-3 at 96/12288, Llama 3.1 70B at 80/8192, Llama 3.1 405B at
126/16384. Solving the two together gives a dense layer count

```
L_dense = (N_active / 196608)^(1/3)          d_attn = 128 · L_dense
```

which at 1e11 active returns 80 layers and 10,240 wide.

**That dense count is an upper bound for a 2026 frontier model, not a central
estimate.** Tested against the 88 models whose configuration is public, the rule
reproduces dense decoders to within 3% — it was fitted to them — and on
mixture-of-experts models it is bimodal. The 2024 to mid-2025 full-attention MoEs
exceed it by 1.6 to 3.0×: DeepSeek V3, Kimi K2, Qwen3-235B, GLM-4.7. Every
frontier-scale architecture disclosed since March 2025 falls below it, because
each moves some layers to a local window or a linear state: Gemma 3 at 0.12× on a
5:1 local-to-global interleave, Llama 4 at 0.25× on chunked attention in three
layers of four, gpt-oss at 0.66× and 0.55× on a 128-token banded window over
alternating layers, DeepSeek V3.2 on a fixed 2,048-token sparse selection, and
Kimi K3 at 0.44× with 69 of 93 layers on KDA linear attention. Nothing disclosed
after mid-2025 sits in the upper mode, and the largest-total disclosed model in
the collection, Kimi K3 at 2.78T, sits in the lower one.

**So the estimated shape takes a per-family share of the dense layer count.** The
share multiplies `L` and not `d_attn`, because removing layers from the
context-growing count is the mechanism every disclosed reduction uses; the query
width is untouched. `attention_basis` stays `estimated`, because none of this is
a disclosure.

| Family | Models | Share of `L_dense` | The evidence it rests on |
|---|---:|---:|---|
| OpenAI | 54 | 0.65 | gpt-oss, OpenAI's only architectural disclosure: a 128-token banded window on half the layers, 64 heads of 64 against a 2,880-wide model, at 0.66× and 0.55× the dense rule |
| Anthropic | 25 | 0.70 | Nothing disclosed — no parameter count, layer count or hidden dimension has ever been published. The share is the midpoint of the disclosed 2026 designs, held slightly above OpenAI's because there is no own-family evidence to move it further |
| Google | 26 | 0.25 | Gemma 2 at a 1:1 local-to-global interleave and Gemma 3 at 5:1 with a 1,024-token window are the Gemini-derived open releases, and a served 1M-token window is hard to reconcile with full attention on every layer |
| xAI | 7 | 1.00 | Grok-2's released `config.json` is 64 layers at 8,192 against 115B active, which is the dense rule to within 1%. No Grok 3 or later disclosure, so the share stays at the rule |
| Other closed | 23 | 0.70 | GLM, Qwen-Max, Kimi, MiniMax, Muse and the rest have sibling open weights showing the same bimodality — GLM-4.7 2.96×, Kimi K2 1.64×, Qwen3-235B 2.59×, Kimi K3 0.44× — resolving downward through 2026 |

The small dense research models in the registry — the BabyLM and BabyBERTa runs,
the FAIR negotiator, Pegasus, RetroDFMR — keep the plain rule, because the rule
is accurate on dense architectures and the frontier argument does not reach them.

The argument on the other side is real and is not quantified here. A closed model
at 100B active is presumed to be a large MoE, and its attention stack belongs to a
multi-trillion-parameter model rather than to a 100B dense one, which the
disclosed full-attention MoEs put at 1.6–3.0×. It is outweighed by the
local-attention evidence, which every 2026 disclosure supports and which reaches
the same models. In the same direction as the shares above,
[MInference 1.0 (2024)](https://arxiv.org/pdf/2407.02490) removes 95% of
long-context prefill attention at comparable accuracy, so the dense recipe is in
any case an upper bound on what a tuned serving stack spends. The script that
applies the shares is `research/attention-correction/apply_audit.py`.

Providers charge cached input at 5–10% of fresh input while the arithmetic here
puts a cached token's marginal compute well under 1% of a fresh token's. That
gap is memory bandwidth, not FLOPs, so cache prices cannot be inverted into a
FLOP correction.

<a id="mean-attended-context"></a>

## The mean attended context

`attention_context` is `N̄`, the mean context the processed positions attended
over. It is set in order of precedence, and a lower tier is used only where no
higher one is available.

1. **The run's own per-call or per-turn records**, where the source publishes
   them.
2. **A cache-implied mean prefix**, `N̄ = alpha · n`, from a cached against
   uncached token split — the run's own where it publishes one, otherwise a
   same-model run in a comparable agentic harness that does.
3. **Half the counted tokens**.

The 200,000 cap applies to the result of every tier, including a measured one.

**A transferred estimate is preferred to falling straight to the cap.** Where a
row would otherwise have no context at all, a tier-2 figure rests on a same-model
run's measured cache structure and the bare cap rests on nothing. The transfer
carries its own error and the tables below name what was transferred from where,
so a reader can see how far each value travelled. The cap still binds the
result.

**From the run's own records, where one measures or derives a context.** These
are the per-point values. `reas-navier-stokes-openai` is the one that exceeds the
cap and keeps its value, because it is a single published reasoning dialog rather
than a compacting agent harness.

| Row | N̄ | Basis |
|---|---:|---|
| `game-factorio-gpt6astra`, `game-portal-gpt6astra` | 130000 | measured mean prefix in both Astra runs |
| `reas-navier-stokes-openai` | 247500 | dialog geometry in `research/navier-stokes-openai.md` |
| `reas-lean-textbook-algcomb-opus45` | 45615 | the cached run credited on 2026-12-22: geometric mean of half the final dialog per agent on Appendix A's geometry (49,647) and of the METR recipe's per-agent dialog (41,911), `research/meta-textbook.md`; 33,410 as run, over 1,645,274 full-prefix calls |
| `reas-flt-lean-anthropic-internal` | 100000 | the note's central for a Claude Code agent session |
| `reas-zeta-zeros-anthropic-internal` | 100000 | transferred from the Fermat row's central, the same Claude Code agent harness |
| `agen-lumen-d1…d5-gemini31pro` | 1984–6943 | each phase's mean input length per call, from `research/lumen.md` |
| `reas-cf-o3` | 9000 | 1,162 generated candidates share the counted total |
| `lang-lait-novel-opening-gpt54` | 9000 | 1,449 agent jobs over 15 runs |
| `lang-book-coherence-gpt4-inc`, `-hier` | 1382, 982 | 98 annotation records share the counted total |
| `agen-ahc058-ale-agent` | 9000 | ALE-Bench measured one-shot per-call cadence |
| `reas-lean-minif2f-deepseekprov2-cot32` | 3495 | 32 independent proof samples |
| `reas-math-minerva62b-majority256` | 155 | 256 sampled solutions |

The last six are work units that are `k` independent sub-runs rather than one
trajectory. Half the counted tokens is not a context for those: the counted
total is `k` trajectories, and the context is half the per-sub-run share.

**From a per-source mean, where the source gives turn or call counts but not
per-row logs.**

| source_dataset | N̄ | Basis |
|---|---:|---|
| GDPval, GDPval / GDPval-AA v2, GDPval gold subset | 108500 | 1.443e9 gross input over 220 tasks at Artificial Analysis's 60.47 mean turns; transferred to the invoice-derived original GDPval rows |
| GAIA, HAL agent traces | 12000 | measured per-call prefixes of 3.6k–29.7k |
| ALE-Bench leaderboard | 9000 | 2,727 input plus about 12k output, one-shot |
| BALROG | 3000 | bounded history window on a 424-token shared prefix |
| ARC-AGI-3 Semi-Private leaderboard | 135000 | 300 session records, 125k–146k per call |
| APEX-Agents | 90731 | input tokens per run over 40 calls |
| BankerToolBench | 118004 | measured 39.5k and 14.2k prefixes with the donor cadence |
| TextQuests | 45000 | the prefix re-read on each of ~12,500 calls averages 40k–51k |
| ARTEMIS | 50000 | the note brackets the mean prefix at 20k–100k |

<a id="cache-implied-context"></a>

### The cache-implied mean prefix

Cache reads are the sum of the per-call prefixes. On call `i` an append-only
harness re-reads `prefix_i` tokens from cache and processes `n_i` new ones, so
the run's cache-read total is `C = Σ prefix_i` while its counted total, which
excludes cache reads, is `P = Σ n_i`. With the new tokens per call roughly
constant at `n`, the call count is `P / n` and

```
N̄ = C / (P / n) = alpha · n            alpha = C / P
```

`alpha` is the cache-read multiple the split gives, and `n` is 2,800 throughout
— the median over the sixteen Terminal-Bench 2.1 official submissions, inverted
with output included. The METR rows, which hold output out, use the same
submissions inverted on the input side alone, 1,269 ([below](#metr-cache-reads)). Inverting the relation consistently on
those sixteen gives `n` from 1,758 to 19,121, with 336,382 on the degenerate
`gpt-5.5` Codex run. `N̄` is then held at `P / 2` where the cache-implied figure
exceeds it, since a prefix cannot average more than half a dialog processed
once, and at 200,000 as below.

**What the tier actually imposes.** The derivation above is not the only reading
of the same split. Under the linear growth it assumes, cache reads are
`C = n·k(k−1)/2` over `k` calls and the counted total is `P = n·k`, so

```
alpha = C / P = (k − 1) / 2
```

and the split alone fixes the call count, with no `n` needed. Substituting that
`k` back returns `N̄ = C / k = P / 2` — the half-the-counted-tokens fallback this
tier was written to replace. So the tier is not a second, independent route to
`N̄`. It imposes an assumed call count, `k = P / n`, over the `k = 2·alpha + 1`
the split itself implies, and what it returns is the fallback scaled by
`n / n_row`, where `n_row = P / (2·alpha + 1)` is the row's own implied new
tokens per call. On the Terminal-Bench 4.0 Claude Code block `n_row` is about
13,000, so the tier cuts those contexts several-fold below what the row's own
split implies.

**The reconciliation is re-prefill after cache expiry.** A share of the counted
tokens is not new positions at all: it is prefix re-processed after the cache
entry expired — Anthropic's five-minute TTL against an agent that spends minutes
inside a single tool call. Re-prefill inflates `P` and so deflates `alpha`, which
is exactly the direction needed, and SWE-Marathon's measured Claude Code turn
counts, 119 at the median against the 41 that `2·alpha + 1` would imply for a run
of Terminal-Bench 4.0's size, say the deflation is large. Re-prefilled positions
also attend over their own partial prefix rather than the full one, so the true
`N̄` on that share is lower again. That is why the tier lands in the right place.

The tier has two forms. Where the run publishes its own split the alpha is
measured on the row itself and only `n` is transferred. Where it does not, the
alpha comes from a run of the same model in a comparable agentic harness that
does — the donor method, whose worked example is `research/vals-ksp/vals-ksp.md`:
the six KSP rows have no token counters at all, so each takes the alpha of a
Terminal-Bench run of its own model, giving contexts of 21,498 to 62,037, and the
two independent donors available for GPT-5.6 Sol agree to 6%. A donor's harness is not the row's
harness and its cache structure is a property of both, which is the error this
form carries and the cap does not.

| Source | Rows | Median N̄ | alpha from |
|---|---:|---:|---|
| Terminal-Bench 4.0 official leaderboard | 240 | 62130 | the cell's own Harbor Hub per-trial cache reads |
| Terminal-Bench-Science 0.1 official leaderboard | 157 | 84800 | the trial's own Harbor Hub cache reads |
| Artificial Analysis Terminal-Bench v4.0 board | 4 | 18819 | the board's own `cacheableInput` against its counted total |
| Vals AI Time Horizon Index: KSP | 6 | 33806 | transferred, one Terminal-Bench donor run per model |
| Epoch AI SWE-bench Verified bins | 92 | 20103 | each bin's own per-instance cache reads |
| `agen-omegause-officeval-minimaxm3` | 1 | 77924 | the row's own inverted cache structure, `alpha` 27.83 |

The OmegaUse row is the one place where this tier and the row's note disagree.
`research/omegause-officeval.md` reconstructs the context the other way, fixing
the call count from the served share alone and reading the mean prefix as half a
547,222-token final context; that returns 273,611, above the cap and above any
context window MiniMax M3 serves. Fixing the call count from `n` instead returns
77,924 over 196 calls, and that is the value the row carries.

**Otherwise, half the counted tokens.** An append-only agent dialog processed
once grows its prefix linearly to the counted total, so the length-weighted mean
prefix is half of it. This is exact for a single call and a mild overestimate
for a multi-call row whose prefix is re-read in full, where the position-weighted
mean is nearer a third of the final length.

**The 200,000 cap.** Wherever `N̄` would exceed 200,000 it is held there. The
rule is about the attended context, not about how the figure was obtained. The justification is compaction: an agent harness that
would otherwise grow past a model's window compacts instead, and the attended
context resets with it. Compaction does not care whether `N̄` came from half the
counted tokens, from a cache split, or from a measured turn count.

The 213 SWE-Marathon rows take `N̄` as gross tokens over the rollout's own
measured turn count, which ran to 575,020 on one row. That figure is measured as
gross-over-turns, which is not an attended context once the harness compacts, and
`research/swe-marathon/swe-marathon.md` flags 29 rows whose implied trajectory
exceeds the model's own context window, which is direct evidence that those runs
compacted. Fifty-five of the 213 would exceed 200,000 and are held there.

One row keeps a context above the cap: `reas-navier-stokes-openai` at 247,500.
It is a single reasoning dialog whose geometry the source publishes, not a
compacting agent harness, so the argument for the cap does not reach it.

A hundred rows are held by the cap, and on those the correction is
an upper bound: the cap is doing the work that a call count would otherwise do.
Fifty-five are the SWE-Marathon rows above. Thirty-one reach it through the tier
above rather than through half the counted tokens — 21 Terminal-Bench-Science
rows and 10 Terminal-Bench 4.0 rows whose own cache reads imply a prefix past
200,000 — and those are the best-founded of the capped set.

The remaining fourteen have no usable split, for one of two reasons.

| Rows | Why no cache-implied context |
|---|---|
| The two ARC-AGI Deep Think rows | `tokens_accounting` is `input_output`: the counted total already charges re-read prefix as newly processed, so `P` is not `Σ n_i` and `alpha · n` does not describe these runs. Taking `P` as the counted total and the context from the trajectory geometry, as the METR section below does, is what these need |
| AI Village (5), MirrorCode (6) | No same-model run in the collection publishes a split: Claude 3.7 Sonnet, Opus 4.1, Sonnet 4.5, GPT-5, Gemini 2.5 Pro, Opus 4.5 and Opus 4.6 are all absent from the Terminal-Bench boards |
| `agen-tbench21-gpt55-codex` | The run publishes its own split and the split is degenerate. Its alpha of 1.145 returns a 3,206-token prefix for a run whose counted tokens `research/terminal-bench.md` establishes are largely repeated re-prefill rather than a cached dialog, so `n = 2,800` is the assumption that fails, not the alpha |

The eight RE-Bench rows were held by the cap until caching was credited on
2026-12-22. The Modular rows now take the METR recipe's context and the AIDE rows
one from an estimated per-call prompt ([rebench.md](rebench.md#caching-credited)).

Six rows left the cap when caching was credited on their sources in a second pass on
2026-12-22 (`research/caching/recompute_remaining.py`): the four Vending-Bench 2
rows take the trim cycle's mean context, 35,200 to 35,900
([vending-bench.md](vending-bench/vending-bench.md)); `game-pokemon-crystal-gemini3pro-red`
takes its per-turn prompt less half the uncached tail, 73,065
([pokemon-crystal.md](pokemon-agents/pokemon-crystal.md)); and `agen-village-gpt5-first-site`
takes the growth-weighted midpoint of its five sessions' contexts, 27,296
([gpt5-first-site.md](village-gpt5-first-site/gpt5-first-site.md)). In the same pass
`coding-paper2env-apt-sonnet37` moved from 6,062 to 13,833 and
`agen-mlebench-operand-insults` from 69,205.5 to 32,959, each from half its
cached dialog ([paper2env.md](paper2env.md), [mlebench.md](mlebench/mlebench.md)).

The 92 Epoch SWE-bench rows would carry a median `attention_context` of 64,464
from half the counted tokens, while two independent routes put their mean prefix
near 17k–20k: the bins' own transcript-length bracket, median 17,282, and their
own cache reads, median 20,103. The cache-implied value is the one applied, and where the two disagree by
more than 2× — 27 of the 92 — the row's `notes` states the bracket figure.
`research/epoch-swebench-bins.md#cached-context-attention` carries the comparison.

<a id="training-rows"></a>

## The training rows

Forty-six rows are `operation_count` at a training scope. Most price attention
from the architecture in their own notes — Latxa, the BabyLM and BabyBERTa runs,
Swallow, Llammas, AceGPT, searchless chess and Cicero all carry an explicit
`S`-dependent term, and the Gulordava LSTM has no attention to price. Ten rows
approximate a weight update as `6ND` and a monitoring forward as `2ND`, which
omits training attention exactly as `2N` omits inference attention; this section
adds it.

**The multiplier is three.** PaLM's training cost is `6N + 12·L·H·Q·T` per
token, so the attention term is three times the forward count `4·L·d_attn·N_ctx`
— the same 3× that takes `2N` to `6N`, since backward costs twice forward and
attention is recomputed alongside the weight matrices. A forward-only monitoring
position keeps the 1× form. Either way a component's attention is its
weight-matrix term times

```
r = 2 · L · d_attn · N_ctx / N_active
```

so `attention_ratio` means the same thing on a training row as on an inference
one, and no separate training ratio is needed.

**The context is the mean attended context, not the sequence length.** A causal
pass over a packed length-`S` sequence gives position `i` a prefix of `i`, so
the length-weighted mean is `(S+1)/2`. That is the same quantity
`attention_context` already records on the inference rows, and it is what the
notes that already price attention use: Swallow's `2LD(S+1)` per token is
`4·L·d_attn·(S+1)/2`. Writing `S` itself would be the dense non-causal count and
would double the term.

**Where components differ, the row takes the weight-FLOP-weighted mean.** A row
that trains at one length and monitors at another, or that runs a helper model,
gets one `attention_context`: the mean over the positions its own
`model_id` processes, weighted by each component's weight-matrix FLOPs. The
identity `r = 2·L·d_attn·attention_context / N_active` then holds exactly on the
row. Helper models are priced at their own shape and their own context inside
`compute_flops`, and do not enter `attention_context`.

The script is `research/attention-correction/training_attention.py`; it writes
the per-component figures.

### Sequence lengths

| Rows | Sequence length | Source |
|---|---|---|
| Codex 300M, 2.5B, 12B | 2048 | [Brown et al. (2020)](https://arxiv.org/abs/2005.14165) Table 2.1: the GPT-3 family trains at `n_ctx = 2048`. [Chen et al. (2021)](https://arxiv.org/abs/2107.03374) §3.2 fine-tunes from that family at the same learning rate and states no change |
| Code Llama 7B, 34B | 4096, then 16384 | [Rozière et al. (2023)](https://arxiv.org/html/2308.12950v3) §2.4 and Appendix: 500B code tokens at 4,096, long-context fine-tuning at 16,384 over 6B tokens for 7B and 11B for 34B |
| Kotlin Kexer | 512 | The [model card](https://huggingface.co/JetBrains/CodeLlama-7B-Kexer) gives a 256-example batch at about 130K tokens per step, which is 256 × 512 |
| MultiPL-T OCaml 1B, OCaml 15B, Racket 15B | 2048 | `max_seq_length=2048` in the authors' [`training_starcoder1b/demo.py`](https://github.com/nuprl/MultiPL-T/blob/main/training_starcoder1b/demo.py), packed |
| Llama-2-13B binary memorization | 1032 training, 1024 evaluation | `research/memorization-leads/memorization.md#operation-count`: a 1,025-token string padded by the collator to a multiple of eight, and metric callbacks that trim the last position |

Code Llama's two stages give a length-weighted mean attended context of 2,121
for 7B and 2,181 for 34B. Kexer's 512 is inferred from the card's tokens-per-step
figure rather than stated; at the unpadded 233-token mean example length the
term would be about half as large, which moves the row by 0.5%. The Codex length
is the family default rather than a reported one — the later deployed
`code-davinci` product served 4,096, which would double these three rows'
attention term. Neither uncertainty gets a `compute_flops_low`/`high` bar,
because that range carries exactly the parameter band and the cache-implied
context and none of these ten models has a parameter band.

### The ten rows

`Before` is the weight-matrix-only figure and `After` includes attention.

| Row | N̄ | r | Before | After | Factor |
|---|---:|---:|---:|---:|---:|
| `agen-codexfer-codex300m` | 1024.5 | 0.0839 | 1.81e20 | 1.95e20 | 1.084 |
| `agen-codexfer-codex2p5b` | 1024.5 | 0.0362 | 1.50e21 | 1.56e21 | 1.037 |
| `agen-codexfer-codex12b` | 1024.5 | 0.0213 | 7.22e21 | 7.37e21 | 1.021 |
| `agen-codexfer-codellama7b` | 2121.4 | 0.0794 | 2.13e22 | 2.30e22 | 1.079 |
| `agen-codexfer-codellama34b` | 2180.8 | 0.0504 | 1.05e23 | 1.10e23 | 1.050 |
| `agen-codexfer-kotlin7b` | 256.5 | 0.0096 | 8.25e17 | 8.33e17 | 1.009 |
| `agen-codexfer-mplt-ocaml1b` | 964.2 | 0.0833 | 1.37e20 | 1.38e20 | 1.005 |
| `agen-codexfer-mplt-ocaml15b` | 963.4 | 0.0305 | 1.43e20 | 1.44e20 | 1.006 |
| `agen-codexfer-mplt-racket15b` | 945.4 | 0.0299 | 7.94e19 | 7.99e19 | 1.006 |
| `memo-binary-1024-llama2-13b` | 514.0 | 0.0162 | 9.40e16 | 9.56e16 | 1.016 |

The median factor is 1.021, against 1.26 on the inference rows. The three Codex
rows' shape is the OpenAI family's 0.65 share of the dense layer bracket. Training
contexts are short — a packed 2,048-token sequence against a model sized to
process it — where the agentic inference rows carry tens of thousands of tokens
of re-read prefix against a comparable parameter count. The three MultiPL-T rows
barely move because synthetic-curriculum generation, not the fine-tune, is
99% of each row.

The StarCoderBase shapes behind the MultiPL-T rows are their released
configurations: 24 layers at 2,048 for the 1B and 40 at 6,144 for the 15B, both
multi-query, so `d_attn = n_q · d_head` equals `d_model`.

<a id="metr-cache-reads"></a>

## The METR rows: a cached run rebuilt from the counted total

The 283 METR time-horizon rows come from METR's two exports. Vivaria's
prompt totals include cache reads and writes
(`research/metr/cache-accounting.md`), so the counted total `C` is, per call,
the whole prefix plus the output, summed over calls. METR's own billing shows
its scaffolds recomputed the prefix. A row's compute is what the task costs run
sensibly, so the 277 rows whose provider offered caching are rebuilt as cached
runs; the six `GPT-4 0314` rows, for which no cached tier existed, keep `P = C`
and the September geometry below.

Per run, with `O` the generated output, reasoning included:

```
D = min(C − O, sqrt(2 · (C − O) · n))     P = D + O     N̄ = min(D / 2, 200,000)
```

averaged over runs with each run's `N̄` weighted by its `P`, at `n = 1,269`. The
input side is a dialog whose prefix grows linearly over `k = D/n` calls, so the
cache-inclusive input is `C − O ≈ D·k/2` and `sqrt(2·(C − O)·n) = D`. Every
position of that dialog is processed once, at a mean context of `D/2`, and every
generated token takes one pass. `n` is the Terminal-Bench 2.1 constant inverted
on input alone, and `O` comes from the run's own billing or a billed donor's fit.
Both, with their ends, are in
[the METR counter note](metr/cache-accounting.md#caching-credited), and the
arithmetic is `research/metr/metr_caching.py`.

On the six `GPT-4 0314` rows every counted position took a weights pass, `P = C`,
and the context is read off the trajectory `T = min(C, sqrt(2·C·n))` at
`n = 2,800`:

```
N̄ = T · ((P − T) / 3 + T / 2) / P
```

A call at fraction `s` of the way through has prefix `T·s`; it processes its `n`
new tokens at a mean context of `T·s`, and the prefix positions it re-processes
sit at a mean context of `T·s/2`. Integrating and dividing by `P` gives the
expression above, which returns `T/2` when nothing is re-processed and tends to
`T/3` when the whole prefix is recomputed on a run long enough that `C ≫ T`.

51 of the 277 cached rows are single-call runs, where `P = C`, so `tokens` is
unchanged and only the context moves, from `C/2` to `(C − O)/2`.
