# Active-parameter priors for the autumn-2026 models

This note sets the registry entries for 37 models released in autumn 2026. The arithmetic is `autumn-2026/derive_priors.py`, which prints every line below. All prices and speeds were read on 2026-11-25.

Twelve are open-weight releases whose developers state the active count, and they take it as `reported` with the attention shape from the published configuration. Twenty are closed models, sized by the method of the other provider notes. Four more are open-weight or hosted models whose count needs an assumption (Kimi K3.1 Pro, Ember-1, Qwen3.8-Max-0902, DeepSeek V4.1 Flash) and are `estimated`. One, GitHub Copilot Fusion, is a router over several models and takes `not_applicable`. Nobody has published an active-parameter estimate for any of the closed models; Epoch lists parameters as unknown for every one it covers except Grok 4.7, where it records a 2.1T total.

## The method, as the existing notes define it

**Closed models.** No lab discloses a size, so a closed model's prior is a transfer from an anchor of known registry size, adjusted by within-lab serving evidence. The evidence ranks as `google-xai-others.md` sets it out: developer statements of size first, then within-provider price ladders at one date, then decode speed against bandwidth, then family transfer. Four rules apply.

1. Only within-lab ratios at one date carry information. Absolute prices sit 11x to 47x above modeled serving cost (`pricing-crosscheck.md`, section 3), and cross-lab and cross-year ratios are confounded by margin and by hardware.
2. Price and decode speed are read together. A model with more active parameters is dearer and slower; a model given serving priority is dearer and faster. The price ratio is the high reading of the size ratio, the inverse speed ratio the low reading, and the line's central is their geometric mean (`pricing-crosscheck.md`, section 6). Writing `P` for the Artificial Analysis 7:2:1 blended price and `v` for decode speed,

$$
N_{\text{model}} = N_{\text{anchor}} \times \sqrt{\frac{P_{\text{model}}}{P_{\text{anchor}}} \times \frac{v_{\text{anchor}}}{v_{\text{model}}}}
$$

3. Speed alone is a product decision. Anthropic sells fast mode at up to 2.5x on fixed weights, and OpenAI now sells an Ultrafast tier "up to 8x faster" on GPT-6.1 Sol. A lab statement that a price change is a serving change (the o3 precedent) discounts the price reading.
4. A derived move within about 1.3x of the same-line predecessor is below the evidence's resolution, and the predecessor's value stands (as for the Gemini 3 family, and Opus 4.8 held at 100B against a 0.7x throughput reading). A lab statement that serving compute changed overrides this.

Ranges scale the predecessor's argued range to the new central, widened where the two lines disagree.

**What changed for this generation, and how it is handled.** Three things do not transfer cleanly. First, decode speeds have moved on fixed weights since September: Artificial Analysis now reads GPT-5.6 Sol at 98-112 tok/s against 60 in September, and Opus 5 at 74-77 against 48-51. A September speed cannot be set against a November one, so every speed here, for anchors and new models alike, is read on 2026-11-25, which puts both through whatever fleet change happened. Second, introductory prices. Google's Gemini 4 Argon and Carbon launched at half their standard price and Gemini 3.6 and 3.8 Flash are introductory until January; every Google ratio uses standard prices. Third, two labs now have several anchors on one date (GPT-6 Astra beside its Sol and Luna; Opus 5.5 beside Fable 5.1), so most closed models get two lines, one against the predecessor in its tier and one against a same-day sibling. Their geometric mean is the central. Where the two lines disagree by more than 2x, that disagreement goes into the range and the note says so.

**Open-weight models.** The count is the developer's own statement on the model card or release page, `reported`, with no range. The attention shape is read from the published `config.json`, counting only layers whose cost grows with context (sliding-window, linear and Mamba layers are excluded), with width `n_q × (d_qk + d_v)/2` as `attention-correction.md#model-architectures` uses for DeepSeek's MLA. Layers that attend through a fixed top-k sparse selection are counted, as the registry counts DeepSeek V3.2, and the count is an upper bound. The DeepSeek V4 family keeps the registry's treatment of `deepseek-v4-pro-0813`: its compressed attention does not map onto the dense recipe, so its shape is the estimated rule.

**Attention for closed models.** `L = share × round((N/196608)^(1/3))` and `d = 128 × round((N/196608)^(1/3))`, with the family shares in `attention-correction.md#model-architectures` (OpenAI 0.65, Anthropic 0.70, Google 0.25, xAI 1.00, others 0.70).

## OpenAI

Anchors: GPT-6 Astra 300B, GPT-5.6 Sol 150B, GPT-5.6 Terra 20B, GPT-5.6 Luna 8B. Prices from the [OpenAI pricing page](https://developers.openai.com/api/docs/pricing); speeds and blends from each model's Artificial Analysis page.

| Model | Blend USD/Mtok | Median tok/s |
|---|---:|---:|
| GPT-6 Astra | 7.70 | 47 |
| GPT-6.2 Astra | 5.88 | 46 |
| GPT-5.6 Sol | 3.08 | 104 |
| GPT-6 Sol | 1.54 | 107 |
| GPT-6.1 Sol | 1.47 | 52 |
| GPT-6.2 Sol | 1.47 | 65 |
| GPT-5.6 Terra | 1.74 | 94.5 |
| GPT-6.1 Terra | 0.73 | 65 |
| GPT-5.6 Luna | 0.17 | 102 |
| GPT-6 Luna | 0.077 | 111 |

OpenAI discloses no size, architecture or training relationship for any of these. The [GPT-6 Sol and Luna post](https://openai.com/index/introducing-gpt-6-sol-and-luna) says only that they were "trained with similar methods as GPT‑6 Astra" and that "improvements in caching and inference" fund the 50% price cut from GPT-5.6. The [GPT-6.2 system card](https://deploymentsafety.openai.com/gpt-6-2-astra-sol) says nothing on architecture or size.

<a id="gpt-6-sol"></a>
### GPT-6 Sol: 100B, 40-270B

Against GPT-6 Astra on the same day, one fifth the blended price at 2.3x the speed gives 89B. Against GPT-5.6 Sol, half the price at the same speed gives 105B. The geometric mean is 96B, entered as 100B. The second line's price reading is the weaker one, because OpenAI attributes the cut to inference improvements, the o3 situation. Dropping it would leave the line at its speed reading of 146B and the central near 115B, inside the range. Range: GPT-5.6 Sol's 0.4x-2.7x on 100B.

<a id="gpt-6-1-sol"></a>
### GPT-6.1 Sol: 130B, 50-350B

OpenAI calls it "an upgrade to GPT-6 Sol" with "near-Astra intelligence for a fifth of the price". It costs the same as GPT-6 Sol and runs at half its speed (52 against 107 tok/s). Against GPT-6 Astra it gives 125B, against GPT-6 Sol 140B, mean 132B. The halved speed at an unchanged price is the costlier-per-token signature; the 8x Ultrafast tier shows OpenAI also chose where to put standard speed, which is why the speed reading alone (206B) is not taken.

<a id="gpt-6-2-astra"></a>
### GPT-6.2 Astra: 300B, 100-600B

0.76x GPT-6 Astra's blended price at the same speed gives 265B, a 1.13x move below the evidence's resolution, so 300B stands. OpenAI attributes the per-task cost fall to "better token efficiency" and the 20% list cut is not explained. GPT-6 Astra's reported recurrent depth would be absorbed by the serving ladder in the same way here.

<a id="gpt-6-2-sol"></a>
### GPT-6.2 Sol: 130B, 50-350B

Same price as GPT-6.1 Sol and 1.25x its speed gives 116B; against GPT-6.2 Astra, a quarter of its price at 1.4x its speed gives 126B. Mean 121B, within resolution of GPT-6.1 Sol's 130B, which stands.

<a id="gpt-6-1-terra"></a>
### GPT-6.1 Terra: 20B, 8-80B

The two lines disagree by 5x. Against GPT-5.6 Terra, 0.42x its price at 0.69x its speed gives 16B. Against GPT-6.1 Sol, half its price at 1.25x its speed gives 82B, because OpenAI's Sol-to-Terra price step is only 2x. The registry already met this on GPT-5.6 Terra (a 1.8x Sol-to-Terra price step against a 7.5x size step) and resolved it by OpenAI's statement that Terra "roughly corresponds to the mini model tier", with the ladder noted and not applied. I follow that. The high bound is widened to 80B to carry the Sol line.

<a id="gpt-6-luna"></a>
### GPT-6 Luna: 8B, 3-20B

Half GPT-5.6 Luna's price at the same speed gives 5B; one twentieth of GPT-6 Sol's price at the same speed gives 22B. Mean 11B, within resolution of 8B. Speed carries little at this size, where kernel and scheduler floors dominate.

<a id="gpt-5-4-mini"></a>
### GPT-5.4 mini: 20B, 8-60B

Not an autumn release (2026-03-17), included because it is on the Terminal-Bench 4.1 board and not in the registry. It takes the registry's mini-tier prior (o4-mini, gpt-5-mini) and its range. No line was run.

## Anthropic

Anchors: Opus 5 100B, Fable 5.1 150B, Sonnet 5 100B, Haiku 4.5 40B. Prices from the [Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing).

| Model | Blend USD/Mtok | Median tok/s |
|---|---:|---:|
| Fable 5.1 | 7.17 | 84 |
| Fable 5.2 | 5.74 | 111 |
| Opus 5 | 3.85 | 76 |
| Opus 5.5 | 2.94 | 109 |
| Sonnet 5 | 1.54 | 99 |
| Sonnet 5.5 | 1.47 | 141 |
| Haiku 4.5 | 0.77 | 100.5 |
| Haiku 5.5 | 0.077 | 228 |

<a id="claude-opus-5-5"></a>
### Claude Opus 5.5: 80B, 35-210B

The one model in this set with a lab statement bearing directly on size. The [Opus 5.5 announcement](https://www.anthropic.com/news/claude-opus-5-5) says "Opus 5.5 requires less compute to serve than Opus 5, and its pricing reflects that", at $4/$20 against $5/$25, and that it "generates output more than 30% faster". Against Opus 5 the line gives 73B (price reading 76B, speed reading 70B); against Fable 5.1, 84B. Mean 78B, entered as 80B. The resolution rule would hold 100B, but Anthropic's statement says serving compute fell, and serving compute is what the coefficient measures. Precision or attention changes could also cut serving compute without fewer parameters; the low reading of 70B is already inside a range that reaches 35B.

<a id="claude-sonnet-5-5"></a>
### Claude Sonnet 5.5: 65B, 30-160B

Same $2/$10 as Sonnet 5 at 1.4x its speed gives 82B; half Opus 5.5's price at 1.3x its speed gives 50B. Mean 64B. This is the first Sonnet the method moves off 100B. The Sonnet tier's 100B was always a held transfer, and the cross-check recorded that a 2.5x Opus-to-Sonnet price step did not fit two models of equal size; it set that aside because Sonnet 5's price was then introductory. The $2/$10 is now standard and the same-day Opus 5.5 line is clean, so the method moves.

<a id="claude-haiku-5-5"></a>
### Claude Haiku 5.5: 10B, 4-30B

Price moved by more than 2x, which the Anthropic report requires before price counts. Short prompts cost a tenth of Haiku 4.5 ($0.10/$0.50 against $1/$5) at 2.3x its speed, giving 8B; against Sonnet 5.5, 12B. Mean 10B. Prompts over 100k tokens pay $0.50/$2.50, five times the short rate; Anthropic says short prompts "make up around 90% of requests", and weighting the tiers 90/10 raises the central to 12B. The [announcement](https://www.anthropic.com/news/claude-haiku-5-5) gives the effective average cost fall as about 75%, which includes the newer tokenizer's extra tokens.

<a id="claude-fable-5-2"></a>
### Claude Fable 5.2: 110B, 45-300B

0.8x Fable 5.1's price at 1.3x its speed gives 117B, the same pattern Anthropic attributed to lower serving compute on Opus 5.5 two months earlier. Twice Opus 5.5's price at the same speed gives 111B. Mean 114B, a 1.32x move from 150B, just past the resolution threshold. The [Fable 5.2 announcement](https://www.anthropic.com/news/claude-fable-and-mythos-5-2) says outputs are "up to 30% faster" and that "Claude Fable and Claude Mythos are the same underlying model", and gives no reason for the lower price.

## Google

Anchors: Gemini 3.1 Pro 100B (the Gemini 3 family prior) and the 3.x Flash prior of 40B. Standard prices from the [Gemini API pricing page](https://aistudio.google.com/docs/pricing): Argon and Carbon $4/$20 after 2026-11-30, Neon $3/$15, Hydrogen $1.50/$7.50, and Gemini 3.6 and 3.8 Flash $1.50/$7.50 from 2027-01-01.

| Model | Blend USD/Mtok (standard) | Median tok/s |
|---|---:|---:|
| Gemini 3.1 Pro | 1.74 | 112 |
| Gemini 4 Argon | 2.94 | 76 |
| Gemini 4 Carbon | 2.94 | 52 |
| Gemini 4 Neon | 2.21 | 96 |
| Gemini 4 Hydrogen | 1.10 | 166 |
| Gemini 3.8 Flash | 1.16 | 102 |

Google assigns no Pro or Flash tier to the Gemini 4 names. The pricing page calls Argon "our efficient Gemini 4 frontier reasoning model", Carbon "our most capable reasoning model", Neon a model with "frontier-level intelligence with fast end-to-end task completion", and Hydrogen the one that "brings cutting-edge intelligence to everyone". Artificial Analysis lists Hydrogen as the replacement for Gemini 3.8 Flash. The [Argon post](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-argon/) discloses no architecture.

The Gemini 4 generation has no anchor of its own. The Google report warned that Gemini prices across generations track capability as much as cost (Gemini 3.5 Flash was priced above Gemini 2.5 Pro). So each Gemini 4 model gets two lines: a cross-generation line against Gemini 3.1 Pro, which overstates size if Google prices capability, and a within-generation line against Hydrogen held at the Flash prior, which inherits the Flash prior's error. The two lines bracket, and their mean is the central.

<a id="gemini-4-hydrogen"></a>
### Gemini 4 Hydrogen: 40B, 15-90B

At Gemini 3.8 Flash's standard price and 1.6x its speed the line gives 31B, within resolution of the 40B Flash prior.

<a id="gemini-4-argon"></a>
### Gemini 4 Argon: 120B, 50-320B

158B against Gemini 3.1 Pro, 97B against Hydrogen. Mean 124B. Release date is the 2026-09-30 announcement, when access opened to vetted cyber defenders; general API access followed on 2026-10-13.

<a id="gemini-4-carbon"></a>
### Gemini 4 Carbon: 150B, 60-400B

191B against Gemini 3.1 Pro, 117B against Hydrogen. Mean 149B. Carbon is priced identically to Argon and runs 1.5x slower, the only signal separating them.

<a id="gemini-4-neon"></a>
### Gemini 4 Neon: 100B, 40-260B

122B against Gemini 3.1 Pro, 75B against Hydrogen. Mean 95B.

<a id="gemini-3-6-flash"></a>
### Gemini 3.6 Flash: 40B, 15-90B

A July release that the registry skipped. It carries Gemini 3.8 Flash's price exactly and takes the 3.x Flash prior.

## xAI

<a id="grok-4-7"></a>
### Grok 4.7: 120B, 50-250B

Two lines. [Epoch](https://epoch.ai/models/grok-4-7) lists 2.1e12 total parameters with no stated basis, and launch coverage ([Decrypt, 2026-09-21](https://decrypt.co/378824/xai-launches-grok-4-7)) gives "2.1 trillion parameters, up 40% from the 1.5 trillion in Grok 4.6" without attribution. At the ruled Grok 4 sparsity of 15x that is 140B. Against Grok 4.6 the serving line gives 97B: xAI says Grok 4.7 is an improvement "at the same price and speed", and Artificial Analysis reads $2/$6 for both at 77 against 70.5 tok/s. Mean 116B, entered as 120B. The 2.1T traces to no xAI document, so the total line is the weaker of the two.

## Meta

Anchors: Muse Glimmer 30B and Muse Spark 1.3 100B, the latter itself a price transfer from Glimmer.

On 2026-12-22 Muse Spark 1.3 moved to 42B, tied to Meta's published Muse Spark Open, and Muse Wonder moved with it to 84B; see `december-2026.md#muse-spark-1-3`. The figures below are those of 2026-11-25.

<a id="muse-wonder"></a>
### Muse Wonder: 200B, 80-500B

$4/$20 against Spark 1.3's $1.25/$4.25 is 3.8x on the blend at 0.9x its speed (96.5 against 109 tok/s at max effort), giving 206B. Meta's [research post](https://research.meta.ai/blog/muse-wonder) says both Wonder models "build on larger, stronger base models" and calls the release "the next step on our scaling ladder". The chain is two price transfers long, so the range is wide.

<a id="muse-wonder-full"></a>
### Muse Wonder Full

Its prior, 280B (84-700B), is read from its decode speed against Muse Wonder and is set out in `december-2026.md#muse-wonder-full`.

<a id="muse-ember"></a>
### Muse Ember: 12B, 4-30B

0.35x Glimmer's blended price at 4.4x its speed gives 8B; against Spark 1.3, 16B. Mean 12B.

## Hosted aliases of open models

<a id="qwen3.8-max-0902"></a>
### Qwen3.8-Max-0902: 95B, 76-114B

[Alibaba](https://home.alibabagroup.com/document-2021044032125272064) says Qwen3.8-Max activates 95B of 2.4T, and the hosted model is built on the open Qwen3.8-2.4T-A95B. The 0902 snapshot cannot be tied to a weight release, so the basis is `estimated` with the registry's 0.8-1.2x identity-gap band, and the attention shape copies the registry's `qwen3.8-2.4t-a95b`.

<a id="kimi-k3-1-pro"></a>
### Kimi K3.1 Pro: 104B, 85-165B

Open weights whose [config](https://huggingface.co/moonshotai/Kimi-K3.1-Pro) matches Kimi K3's (93 layers, 896 experts of which 16 are routed per token, 2 shared, 96 MLA heads) with a 2,048-token sparse indexer added on the full-attention layers. Moonshot states no active count; 104B is the aggregator figure the registry already carries for K3, with K3's range. Attention is 24 full layers at 96 × (192+128)/2 = 15,360, an upper bound under the indexer. K3's own config has the same 96 heads, so K3 and K3.1 Pro share this shape, and the registry's `kimi-k3` record carries the same 24 layers at 15,360.

<a id="fireworks-ember-1"></a>
### Ember-1: 104B, 85-165B

Fireworks describes it as built on Kimi K3, at 2.78T parameters with shorter reasoning traces. It takes K3's count, range and attention shape.

## Open-weight models

Every count here is the developer's statement, so none carries a range.

<a id="deepseek-v4-flash-0731"></a>
**DeepSeek V4 Flash 0731: 13B.** 284B total, 13B active, the V4-Flash architecture re-post-trained ([release coverage](https://huggingface.co/blog/ResterChed/deepseek-v4-flash-official-release); DeepSeek's [V4 page](https://deepseek.com/en/news/v4-preview/) is the registry's existing citation for the V4 counts). Attention by the estimated rule, as for V4 Pro.

<a id="deepseek-v4-1-flash-1017"></a>
**DeepSeek V4.1 Flash 1017: 10B, 8-16B, estimated.** The [vLLM recipe](https://recipes.vllm.ai/deepseek-ai/DeepSeek-V4.1-Flash) describes a causal encoder-decoder with "552B backbone parameters plus 196B of Engram memory, 8B active per prompt token and 16B per output token": prefill runs only the 20-layer encoder half. No single coefficient is right for every row. At three processed input positions per output position, typical of agentic runs, the average is 10B; at 1:1 it is 12B. The basis is `estimated` because the mix is assumed, and the range is the two published counts. Every layer runs a 128-token window and reads a shared compressed cache through a 512-latent indexer, so the attention shape follows the V4 estimated rule. The 1017 checkpoint changes weights only.

<a id="mimo-v2-6-pro"></a>
**MiMo-V2.6-Pro: 42B.** [Model card](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL): "1.02T total / 42B activated". Layers "70 / 60 / 10" (total, SWA, global), window 128; 128 heads at q/k 192 and v 128, so 10 × 20,480.

<a id="mimo-v2-6-flash"></a>
**MiMo-V2.6-Flash: 15B.** [Model card](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Flash-RL): 309B total, 15B activated; layers "48 / 39 / 9"; 64 heads at 192 and 128, so 9 × 10,240.

<a id="step-5-preview"></a>
**Step 5 Preview: 27B.** [Model card](https://huggingface.co/stepfun-ai/Step-5-Preview): "600B total parameters and 27B active parameters". The config runs full attention on every fourth of 92 layers with a top-512 sparse selection, the rest a 512-token window; 64 heads of 192. 23 × 12,288, an upper bound.

<a id="mistral-large-4"></a>
**Mistral Large 4: 49B.** [Model card](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B): "49 billion active parameters per token (52 billion including embeddings and output layers)". The entry takes 49B, the convention the registry uses for gpt-oss, which excludes embeddings. 72 MLA layers with a 2,048-token indexer, 64 heads of 128 for q/k and v: 72 × 8,192, an upper bound. Public API preview 2026-10-06; weights later in October.

<a id="hy4"></a>
**Hy4: 49B.** Tencent's figures are 770B total and 49B activated ([Hy4 preview card](https://huggingface.co/tencent/Hy4-preview); the 2026-11-04 launch coverage gives the same); Artificial Analysis lists 774B and 50.2B, which probably adds the 0.7B MTP layer and embeddings. Shape from the preview config: 78 layers of DeepSeek-style sparse attention at top-2,048, 64 heads at q/k 256 and v 256, so 78 × 16,384, an upper bound. I did not read a separate config for the final release.

<a id="hy4-preview"></a>
**Hy4 Preview: 49B.** As above; released 2026-08-28, on the Terminal-Bench 4.1 board.

<a id="hy4-flash"></a>
**Hy4 Flash: 11.3B.** [Model card](https://huggingface.co/tencent/Hy4-flash): 11.3B activated text parameters (rounded to 12B in its introduction), 155.5B excluding 63.5B of Engram tables. 12 sparse-attention layers of 42 at 32 heads of 256; the rest a 512-token window.

<a id="inkling-2-small"></a>
**Inkling 2 Small: 17B.** [Model card](https://huggingface.co/thinkingmachines/Inkling-2-Small): "594B total, 17B active". 8 of 48 layers are full attention, the rest a 1,024-token window; 48 heads of 128.

<a id="inkling-small"></a>
**Inkling Small: 12B.** [Model card](https://huggingface.co/thinkingmachines/Inkling-Small): "276B total, 12B active". 7 of 42 layers full, 32 heads of 128. Released 2026-07-30, on the Terminal-Bench 4.1 board.

<a id="nvidia-nemotron-3-5-super-vl-120b-a12b"></a>
**Nemotron 3.5 Super VL: 12B.** 120B total, 12B active, named in the release ([weights](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16)). Of 79 blocks, 7 are attention, 36 Mamba and 36 MoE; 32 heads of 128.

<a id="beam-1-0"></a>
**Beam 1.0: 23B.** "501B total parameters and 23B active parameters per token" ([vLLM recipe](https://recipes.vllm.ai/reflection/Beam-1.0-501B-A23B); repository `reflection/Beam-1.0-501B-A23B`). 9 of 52 layers are full NoPE attention, the rest a 512-token window; 48 heads of 128.

<a id="copilot-fusion"></a>
## GitHub Copilot Fusion: not applicable

Fusion routes each task across several models; GitHub's [2026-11-17 changelog](https://github.blog/changelog/2026-11-17-github-copilot-fusion-updates-more-availability-benchmarks-and-models) adds Claude Sonnet 5.5 to its Max tier and GPT-6.1 Terra to High. No single per-token coefficient applies, and a row on it needs token counts per underlying model, which the Terminal-Bench 4.1 board does not give.

## Independent published estimates

| Model | Published figure | Source | Date |
|---|---|---|---|
| Grok 4.7 | 2.1T total, no basis stated | [Epoch model page](https://epoch.ai/models/grok-4-7) | read 2026-11-25 |
| Grok 4.7 | 2.1T total, "up 40% from the 1.5 trillion in Grok 4.6", unattributed | [Decrypt](https://decrypt.co/378824/xai-launches-grok-4-7) | 2026-09-21 |
| Claude Opus 5.5 | Parameters unknown | [Epoch](https://epoch.ai/models/claude-opus-5-5) | read 2026-11-25 |
| Claude Opus 5.5 | Declines to estimate; says price and speed cannot separate size from serving | [BeevR](https://beevr.ai/blog/claude-opus-5-5-parameters) | 2026-11-24 |
| GPT-6.2 Astra | Parameters unknown | [Epoch](https://epoch.ai/models/gpt-6-2-astra) | read 2026-11-25 |
| Gemini 4 Carbon | Parameters unknown | [Epoch](https://epoch.ai/models/gemini-4-carbon) | read 2026-11-25 |
| Muse Wonder | Parameters unknown | [Epoch](https://epoch.ai/models/muse-wonder) | read 2026-11-25 |
| Opus and Sonnet tiers (previous generation) | Musk on X: Grok 4.20's 0.5T is "half the size of Sonnet and 1/10th the size of Opus", that is about 1T and 5T total | [NextBigFuture](https://www.nextbigfuture.com/2026/04/anthropic-and-xai-model-parameter-counts.html) | 2026-04-09 |
| GPT-5.5, Opus 4.7 (previous generation) | IKP refit gives about 1.5T and 1.1T total, 90% intervals spanning 30x; the authors call closed-model IKP results "very suspect" | [LessWrong](https://www.lesswrong.com/posts/veFMEzDDyWaer2Sms/sanity-checking-incompressible-knowledge-probes) | 2026-05-01 |

Artificial Analysis states "not disclosed" for every closed model here. Nothing published gives an active count for any closed autumn model, so none of these checks the entries directly. The previous-generation totals at the 15-30x sparsity of the 2026 open frontier give 33-67B active for a 1T Sonnet and 170-330B for a 5T Opus, which puts the Opus tier above the registry's 100B and the Sonnet tier below it. The Sonnet reading runs the same direction the Sonnet 5.5 derivation moved.
