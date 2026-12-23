# METR token-counter interpretation

## What the counter is

At [public Vivaria commit 20a6c290](https://github.com/METR/vivaria/tree/20a6c290c3c11f701af95a559d9d0c64dd6105d4), shared/src/types.ts defines prompt totals to include cache reads and writes. The OpenAI and Anthropic passthrough handlers implement this inclusive count. The August 2025 runs-view migration adds prompt, output and caller-supplied serial-action tokens without subtracting cache reads. The public API does not establish whether serial-action counts overlap other generations in these historical runs. The Inspect importer can discard cache components, so even a later zero cache field would require checking against the original provider usage.

So `tokens_count` is, per call, the whole prefix plus the output, summed over calls. Whether a position inside it took a pass through the weights depends on whether the provider served it from a cache, and the counter does not say.

## What the exports contain

The two released time-horizon exports carry 65,637 run records over 23 fields, and one of them answers the question the counter leaves open. **`generation_cost` is a summed per-call billing figure**, nonzero on 22,282 runs and dispersed run to run: on almost every alias the number of distinct values equals the number of runs. The exceptions are the aliases whose input and output prices are equal — `davinci-002`, `DeepSeek-V3`, `Qwen2-72B` — and on those the billed cost is exactly `tokens_count` times the single rate. That fixes the accounting: the billed components sum to the counted total, and nothing is billed that the counter does not also count.

Time Horizon 1.0 carries the field on every alias but `GPT-2` and `human`. Time Horizon 1.1 carries it on exactly two, `GPT-4 0314` and `o1-preview`, the two aliases that kept the old `modular-public` and `duet` scaffolds; all nineteen Inspect-scaffold aliases in 1.1 have none. The absence is a property of the Inspect export and is not evidence about those runs.

`generation_cost` is not a decomposition, but it constrains one.

## Reading the billing

Dividing `generation_cost` by `tokens_count` gives a billed price per counted token. A counted token is fresh input, a cache read or output, in shares `u`, `c` and `o` of the counted total summing to one, and the processed fraction is `f = u + o`, because a cached prefix position is a key and not a query. Then

```
q = u · p_in + c · p_cache + o · p_out
```

at the vendor's three rates in dollars per million tokens. Holding the output share of each call's *new* tokens at `β` gives `o = β · f` and closes the system:

```
f = (q − p_cache) / (p_in − p_cache + β · (p_out − p_in))
```

`β = 0.3191` is the median of `output / (uncached + output)` over the sixteen official Terminal-Bench 2.1 leaderboard submissions, the same donor set that supplies the new-tokens-per-call constant. `β = 0` gives the largest processed fraction the price admits and `β = 1` the smallest, so the expression is monotone in the one transferred quantity.

## What the billing says: the prefix was recomputed

On HCAST, the billed price sits **at or above the model's uncached input price** on every alias whose rate card is identified, at every token quintile. That is what a run costs when it recomputes its prefix on every call. A cache-read tier is priced at a large discount — 10% of input for Anthropic and for the GPT-5 era, 50% for o1 and GPT-4o — for the same reason a cache read is cheap to compute, so a substantial cache-read share drives the billed price below the input price and none of these aliases goes there.

Three aliases had no cached tier at any date, `GPT-4 0314`, `GPT-4 Turbo` and `gpt-3.5-turbo-instruct`, and they are the control: 1.01 to 1.06 times their input price, implying 1% to 6% output. The nine Anthropic aliases sit at 1.18 to 1.42 with 5% to 11% output, the same shape one notch up, and Anthropic caching is opt-in per request. The billed price falls toward the input price as the counted total grows on every alias, which is what a falling output share does and not what a fixed cache hit rate does.

Automatic caching was available on the OpenAI and Google aliases and did not fire here. o1 bills at 2.50 times its input price and Gemini 2.5 Pro Preview at 2.45, with 0.3% and 0.0% of HCAST runs below the input price. GPT-4o's billing is bimodal. About 80% of its HCAST runs bill at 5.1 to 6.1 USD per million counted tokens, which is the 5.00/15.00 card of `gpt-4o-2024-05-13`, and about 10% at 1.7 to 2.6, under the later 2.50/10.00 card with caching; 9.1% of its HCAST runs bill below that later card's input price. Where caching did fire it is visible: 79% of GPT-4o's RE-Bench runs bill below the 2.50 input price, and RE-Bench re-sends a long fixed prompt. Two aliases show a discount throughout, `Grok 4` at 0.735 of its input price and `gpt-oss-120b` at 0.457 of the only card published for it, which refutes the card rather than measuring a share.

So METR's scaffolds recomputed the prefix. That is a statement about how METR ran these models, and it no longer sets the rows: a row's compute is what the task costs run sensibly, with caching wherever the provider offered it, and the next section credits it. The billing still supplies the generated output that the recipe needs, at the no-cache reading `o = (q − p_in)/(p_out − p_in)`, which is the reading that applies to a run billed at or above its input price.

<a id="caching-credited"></a>

## Caching credited

The 277 rows whose provider offered caching are computed as cached runs. The six `GPT-4 0314` rows stay as run, because no cached tier ever existed for that model. `gpt-oss-120b` is included, since anyone serving an open-weight model can cache prefixes.

For each run `i` of a row, `C_i` is the counted, cache-inclusive total and `O_i` the generated output, reasoning included:

```
D_i = min(C_i − O_i, sqrt(2 · (C_i − O_i) · n))     input-side dialog under caching
T_i = D_i + O_i                                      every generated token takes one pass
N_i = min(D_i / 2, 200,000)                          attended context
P   = mean_i T_i          N̄ = Σ T_i · N_i / Σ T_i
compute_flops = 2 · N_active · P + 4 · L · d_attn · N̄ · P
tokens = P, tokens_accounting = input_cache_creation_output
```

Output is taken out before the dialog geometry is applied. Reasoning tokens are generated once, billed as output and dropped before the next call, so they add to `C` without lengthening the prompt, and every generated token takes a forward pass whatever the caching. Under this recipe `P ≥ O` on every row.

**The constant.** `sqrt(2 · (C − O) · n)` needs the new input tokens per call, without output. Inverting the sixteen Terminal-Bench 2.1 submissions ([compute-range.md](../compute-range/compute-range.md#the-constant)) on the input side, `n = U²/(2·(U + R))` with `U` the uncached input and `R` the cache reads, gives a median of 1,269 and 10th and 90th percentiles of 857.5 and 6,826.2, which are the bar's ends. The dataset's 2,800 is the same inversion with output included (2,783 before rounding), so applied to `C − O` it would count output twice. METR's own Time Horizon 2 points at the scale of these rows, 4e4 to 3e5 counted tokens, give 2,054 to 4,725 on the output-inclusive convention, which agrees with Terminal-Bench's 2,783.

**The output.** Three cases.

- **Own billing**, the 18 `DeepSeek-R1` rows (144 runs): `O = C · (q − p_in)/(p_out − p_in)` at 0.55/2.19 per run, with no band. The per-run values are in [`metr-output-runs.csv`](metr-output-runs.csv).
- **One billed donor**: a power law `O = A · C^b` fitted on the donor alias's billed HCAST runs at the no-cache reading, with the donor's 25th and 75th percentile residuals as the ends. `o1 (Inspect)` takes o1; `GPT-4o (Inspect)` takes GPT-4o, fitted on the runs billed at 4 USD per million or more and read at the 5.00/15.00 card; the two Claude 3.5 and 3.7 Inspect aliases take their Time Horizon 1.0 aliases; `Claude Opus 4.6 (Inspect)` takes Opus 4.5; `Gemini 3 Pro` takes Gemini 2.5 Pro Preview. The fits are in [`metr-output-donors.csv`](metr-output-donors.csv). A power law is used because every donor's output share falls with run length, with exponents from 0.43 to 0.85.
- **No billed donor**: `GPT-5 (Inspect)`, `GPT-5.3-Codex` and `gpt-oss-120b`, all reasoning models. The central is the median, at each run's `C`, of the five billed reasoning aliases' fits (o1, o1-preview, DeepSeek-R1, Gemini 2.5 Pro Preview and Kimi K2 Thinking), and the ends are those five fits' 25th and 75th percentiles.

**The bar** takes the extremes over the four combinations of the constant's ends and the output's ends, with the active-parameter band and the attention shape the shape rule derives from it. Its median width is 10.9 from low to high and its widest 15.8, on `agen-metr3-filerecovery-o1`.

Over the 277 rows `compute_flops` falls by a median factor of 0.504 against the counted total charged in full, and 0.419 on the 215 rows that move by more than 1%. The 51 single-call rows have `P = C`. The script is [`metr_caching.py`](metr_caching.py) beside this note.

## Trajectory length

The relation `T = min(C, sqrt(2·C·n))` gives the length of a dialog whose prefix grows linearly over `k = T/n` calls, since then `C ≈ T·k/2`. The September rebuild charged `P = C` and used `T` at `n = 2,800` only for the attended context. The recipe above applies the same geometry to the input side alone, `C − O`, where under caching it sets the processed count as well as the context.

The September per-alias determinations, and the billing table this note reads, are in [`metr_billing_rebuild.py`](metr_billing_rebuild.py), whose `--audit` mode reprints the table from the two exports.
