# Active-parameter priors for the December 2026 models

This note covers the registry entries added for the December 2026 rows, the change to the Muse Spark 1.3 and Muse Wonder priors that Meta's Muse Spark Open release made possible, and the separate prior for Muse Wonder Full. The method is the one `autumn-2026.md` sets out. An open-weight count is the developer's statement, or is counted from the published config, and is `reported` with no range. A closed model is a transfer from a registry anchor: each line takes the price ratio as the high reading of the size ratio and the inverse decode-speed ratio as the low reading, its central is their geometric mean, and two lines combine by geometric mean. A move within 1.3x of the same-line predecessor holds the predecessor's value. Speeds are the median over the effort levels Artificial Analysis lists, read the same day for anchors and new models alike. Closed-model attention shapes follow the estimated rule in `../attention-correction.md#model-architectures`.

## Same-day readings, 2026-12-22

| Model | Input USD/Mtok | Output USD/Mtok | Blend 7:2:1 USD/Mtok | Median tok/s | Registry central |
|---|---:|---:|---:|---:|---:|
| GPT-6 Astra | 10 | 50 | 7.70 | 65.0 | 300B |
| GPT-6.2 Astra | 8 | 40 | 5.88 | 55.1 | 300B |
| GPT-6.3 Astra | 8 | 40 | 5.88 | 53.7 | 300B |
| Claude Fable 5.2 | 8 | 40 | 5.74 | 108.3 | 110B |
| Claude Opus 5.5 | 4 | 20 | 2.94 | 110.3 | 80B |
| Claude Opus 5.6 | 4 | 20 | 2.94 | 127.5 | 80B |
| Claude Sonnet 5.5 | 2 | 10 | 1.47 | 138.9 | 65B |
| Claude Sonnet 5.6 | 2 | 10 | 1.47 | 159.4 | 65B |
| Gemini 3.8 Flash (standard price) | 1.50 | 7.50 | 1.155 | 123.2 | 40B |
| Gemini 4 Hydrogen | 1.50 | 7.50 | 1.1025 | 198.9 | 40B |
| Gemini Helium | 1.50 | 7.50 | 1.1025 | 238.4 | 40B |
| Muse Spark 1.3 (xhigh) | 1.25 | 4.25 | 0.78 | 225.8 | 42B |
| Muse Spark Open (xhigh) | 1.25 | 4.25 | 0.78 | 192.1 | 42B |
| Qwen3.8-Max (0902) | 2 | 6 | 1.175 | 66.2 | 95B |
| Qwen4-Max | 1.50 | 4.50 | 0.8025 | 86.0 | 71B |

Gemini 3.8 Flash is listed at an introductory $0.75/$3.75 until 2027-01-01, so its blend is doubled to the standard price. Qwen4-Max against Qwen3.8-Max-0902 gives 69B by the method, against Alibaba's stated 71B.

## Closed models

<a id="gpt-6-3-astra"></a>
### GPT-6.3 Astra: 300B, 100-600B

The [launch post](https://openai.com/index/introducing-gpt-6-3-astra/) says API prices "are unchanged from GPT-6.2 Astra" ($8 input, $0.40 cached, $40 output) and that OpenAI is "increasing the speeds at which we serve both standard and fast modes by 25%". It gives no size or architecture. Against GPT-6.2 Astra the line gives 304B, and against GPT-6 Astra 288B. Their mean, 296B, is a 1.01x move, so 300B and its range stand. The speed increase is a serving choice, which the method discounts.

<a id="claude-opus-5-6"></a>
### Claude Opus 5.6: 80B, 35-210B

The [announcement](https://www.anthropic.com/news/claude-opus-5-6-and-sonnet-5-6) (2026-12-21) says both models "are priced the same as their predecessors", Opus 5.6 at $4/$20, and says nothing about size. At the same price and 1.16x Opus 5.5's speed the line gives 74B, and against Fable 5.2 it gives 73B. The mean, 73.5B, is a 1.09x move, so Opus 5.5's 80B stands.

<a id="claude-sonnet-5-6"></a>
### Claude Sonnet 5.6: 65B, 30-160B

Sonnet 5.6 is $2/$10, Sonnet 5.5's price. Against Sonnet 5.5, at 1.15x its speed, the line gives 61B. Against Opus 5.6 at 80B, at half its price and 1.25x its speed, it gives 51B. The mean, 55B, is a 1.17x move, so 65B stands.

<a id="gemini-helium"></a>
### Gemini Helium: 40B, 15-90B

The [Helium post](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) (2026-12-18) prices it at $1.50/$7.50, Hydrogen's price, makes it the default model for the new Gemini agent, and offers it to free users through auto selection. Google calls it a model for workloads "too slow or costly on a larger model" and discloses no size. Against Hydrogen at 1.2x its speed the line gives 36B, and against Gemini 3.8 Flash at standard price 28B. The mean, 32B, is a 1.25x move, so the 40B Flash-tier prior stands.

## Meta

<a id="muse-spark-open"></a>
**Muse Spark Open: 42B, reported.** Meta's [Muse Spark Open post](https://research.meta.ai/blog/muse-spark-open) (2026-10-15) calls it "the open-weight version of Muse Spark" at "816B total parameters (42B active)", and the release coverage ([SiliconANGLE](https://siliconangle.com/2026/10/15/meta-releases-816b-parameter-muse-spark-open-for-coding-and-agent-work/)) says "The starting point was Muse Spark 1.2, shipped in August, and Meta then added safety post-training". The config is gated behind a login, so the attention shape is the estimated rule. It lists at Muse Spark 1.3's price.

<a id="muse-spark-1-3"></a>
### Muse Spark 1.3: 42B, 34-50B

The earlier prior of 100B was a price transfer from Muse Glimmer. Muse Spark Open now discloses 42B for the open-weight version of Muse Spark, built from Muse Spark 1.2, at Spark 1.3's price, and the same-day line from Spark 1.3 against Spark Open gives 39B. Meta's statement of size outranks a price ladder, so Spark 1.3 takes 42B, on the band the registry uses for a hosted model tied to released weights (`qwen3.8-max-0902`: 0.8-1.2x), 34-50B. The attention shape is the estimated rule at 42B, 42 layers of width 7,680.

<a id="muse-wonder"></a>
### Muse Wonder: 84B, 34-210B

Wonder's prior is a price transfer from Spark 1.3: $4/$20 against $1.25/$4.25 is 3.8x on the blend at 0.9x its speed (96.5 against 109 tok/s at max effort), which gave 206B on Spark 1.3's 100B, entered as 200B. With Spark 1.3 at 42B the same transfer gives 84B, and the range keeps its earlier multiples of the central, 34-210B. Meta's [research post](https://research.meta.ai/blog/muse-wonder) says both Wonder models "build on larger, stronger base models". The attention shape is the estimated rule at 84B, 52 layers of width 9,600.

<a id="muse-wonder-full"></a>
### Muse Wonder Full: 280B, 84-700B

Muse Wonder Full is a separate model from Muse Wonder, not Wonder run harder. Meta's [model card](https://research.meta.ai/static/muse-wonder-model-card) names "Muse Wonder and Muse Wonder Full" and calls Full "our most capable variant". It has its own model ID, `muse-wonder-full-1.0` on the [Meta developer page](https://dev.meta.ai/models/muse-wonder), and is sold only inside Muse Code subscriptions, with no token price. Effort does not separate the two: the card says "Muse Wonder and Muse Wonder Full results are generated with max reasoning effort", and Artificial Analysis ([article](https://artificialanalysis.ai/articles/muse-wonder)) scores Full 56 against Wonder's 52 at max effort with "around 54k output tokens per Intelligence Index task" each. Whether Full is a larger set of weights or Wonder's weights in a heavier inference system is not published; both mean more compute per output token than Wonder.

The size comes from decode speed. On the [Vals Terminal-Bench-Science board](https://www.vals.ai/benchmarks/terminal-bench-science) the two ran the same 70 tasks in the same harness (Mini-SWE-agent), both at max effort and both served by Meta. They spend almost the same output tokens, 17.1M against 17.8M, but Full takes 54.4 s per model call against Wonder's 13.5 s, which is 1,272 output tokens at 23.4 tok/s against 1,068 at 79.1 tok/s, 3.38 times slower per token. Time to first token is 52.5 of Full's 54.4 s and 12.3 of Wonder's 13.5 s, so the per-call time is generation, hidden reasoning included. Prefill does not explain the gap: uncached input is about 10,000 tokens per call for Full and 2,000 for Wonder. The method takes the inverse speed ratio as the low reading of the size ratio and, with no price, there is no high reading, so the speed reading is the estimate: 84B × 3.38 = 284B, entered as 280B. Two effects pull in opposite directions. Larger models are served on more chips, so speed falls more slowly than size, which pushes the size up; subscription-only serving may run at lower priority than the API, which pushes it down. The low end is parity with Wonder, 84B, the case where the whole slowdown is serving; the high end is 2.5 times the central, Wonder's own upper multiple, 700B. The attention shape is the estimated rule at 280B, 79 layers of width 14,464.

## Looped models

<a id="glm-5.4"></a>
### GLM-5.4: 54B, 43-65B

Z.ai's [documentation](https://docs.z.ai/guides/llm/glm-5.4) says GLM-5.4 "loops 28 layers of the GLM-5 base model for two iterations". The count is fixed: Z.ai describes per-token iteration counts as future work ("exploring how to achieve adaptive compute so harder tokens dynamically get more iterations"). It is billed per token, at GLM-5.3's $1.40 input, $0.26 cached and $4.40 output per million ([price page](https://docs.z.ai/guides/overview/pricing)), with nothing per iteration. Every token therefore passes through the loop twice, so the compute per token is the stored active weights plus the looped layers once more, and counting tokens counts loop passes. Prices do not show the loop: GLM-5.4 costs what GLM-5.3 costs and decodes at about the same speed (89 against 87 tok/s on Artificial Analysis), because decoding is limited by reading weights and a second pass over loaded layers adds arithmetic but little memory traffic.

Raschka's [architecture sheet](https://sebastianraschka.com/llm-architecture-gallery/models/glm-5-4/) puts the loop at layers 27-54 of 78, all mixture-of-experts layers. From GLM-5's [config](https://huggingface.co/zai-org/GLM-5/blob/main/config.json), one such layer activates 515.7M weights: attention with the sparse-attention indexer (174.4M), 8 routed and 1 shared expert of 3 × 6,144 × 2,048, and the router. A dense layer activates 400.9M. Three dense and 75 mixture-of-experts layers give 39.9B stored, the registry's 40B for GLM-5, and the second pass over 28 layers adds 14.4B, for 54.3B per token, entered as 54B. The weights are unreleased and the base is Z.ai's description, so the count is `estimated` with the 0.8-1.2x band of a hosted model tied to a published base, 43-65B.

The attention shape is GLM-5's, 41 layers of width 7,552. Z.ai says "the second loop reuses the sparse KV selected in the first pass" with a local sliding window, and that it "directly reuses the attention indices generated by the first loop's indexer". The second pass runs no indexer and attends to a fixed selection, so its cost does not grow with the context, and only the first pass's layers count. Because the shape is the base model's and not derived from 54B, it is held at both ends of the band. Release date is the launch, 2026-11-23 ([The Decoder](https://the-decoder.com/z-ai-follows-openai-into-loop-transformer-territory-with-its-new-750b-flagship-model/)).

<a id="inkling-2-mini"></a>
### Inkling 2 Mini: 3.98B, reported

The [model card](https://huggingface.co/thinkingmachines/Inkling-2-Mini) says "the middle 12 layers run three times with shared weights, giving 48 layer applications per token from 24 layers of weights", and the [config](https://huggingface.co/thinkingmachines/Inkling-2-Mini/blob/main/config.json) sets `loop_config` to `core_start` 6 and `core_end` 18 (layers 6-17) with `num_passes` 3 and `is_varloop` false, so the pass count is fixed. It is open-weight and sold per token by about ten providers on [OpenRouter](https://openrouter.ai/thinkingmachines/inkling-2-mini). Counted from the config without embeddings and output head, the registry's convention, one layer application is 82.9M: 18.9M of attention (24 query and 8 key-value heads of 128 at width 2,304), 63.7M for 8 of 128 experts of 3 × 2,304 × 1,152, and the router. Twenty-four layers store 1.99B and 48 applications give 3.98B. The card's own figures fit: its 3.4B active includes the embeddings, head, vision encoder and multi-token-prediction head, and its "about 1.0B" per extra pass matches 0.99B. Global attention sits on layers 5, 11, 17 and 23, the rest on a 1,024-token window; 11 and 17 are inside the loop, so a token makes 8 global applications at 24 heads of 128. Release date 2026-11-20, from the card.

## Other December models

<a id="muse-ember-1-1"></a>
### Muse Ember 1.1: 12B, 4-30B

Ember 1.1 holds Muse Ember's prior. Meta's [post](https://research.meta.ai/blog/muse-ember-1-1) cuts the price by 30% and plots relative serving cost per token, "estimated from measured serving throughput per GPU", at 32K to 1M context. Fitting a line through the 32K-256K points and reading it at zero context, where attention costs nothing, gives prefill intercepts of 0.83 for Ember 1.1 against 0.64 for Ember 1.0 and decode intercepts of 0.70 against 0.57, while the slope per 32K falls from 0.36 to 0.02 (prefill) and 0.40 to 0.06 (decode). The whole saving is in the context-dependent part, as Meta says ("Longer contexts now add much less to our cost per new token"), so the weights did not shrink. The same-day lines give 9.3B (10.5B against Ember, 8.2B against Muse Glimmer), a 1.3x move that the price cut overstates and that sits at the method's resolution, so 12B and Ember's 4-30B range stand. The attention shape is the estimated rule at 12B, 27 layers of width 4,992, an upper bound now that Meta reports a cheaper long-context mechanism.

<a id="mercury-3"></a>
### Mercury 3: 11B, 5-25B

Inception gives no size. Its [launch post](https://www.inceptionlabs.ai/blog/introducing-mercury-3) says only that it scaled Mercury "more than 40x in total parameters" from Mercury 1, whose size was never published, gives no denoising step count, and lists $0.20 input and $0.70 output per million at standard rates. No Inception model of known size exists, so no within-lab line can be drawn, and the estimate reads the price against the first-party list prices of eleven models with published active counts (MiniMax-M3 and M4, Amazon Ergo 1.0, ERNIE 5.5 Flash, Ling 3.1 Flash, Inkling 2 Small, Qwen4-35B-A3B, Mistral 5 Flash, Qwen4-Max, GLM-5.3, Muse Spark Open). Their geometric means are 57B of active parameters per dollar of input price and 16.2B per dollar of output price, so Mercury 3's prices give 11.4B on both, entered as 11B. The anchors scatter by a factor of 1.5-1.6, and 1.5 log standard deviations either side gives 5-25B.

A cross-lab price line is otherwise avoided by the method, because margins differ between labs. It is used here because nothing else exists, and it checks against the registry's own small-tier priors: at $0.10/$0.50 the same line reads Claude Haiku 5.5 (10B) and GPT-6 Luna (8B) both at 8.1B, and Inception prices Mercury 3 above both and says it outperforms them. It does not hold for every lab (it reads Google's Flash tier at 121B against the registry's 40B), so the check covers small-tier models only. A diffusion model's work per output token is its weights times the denoising passes per committed token, which Inception does not publish; the price prices that work directly, so 11B is a per-token equivalent and not a weight count. The attention shape is the estimated rule at 11B, 27 layers of width 4,864. Release date 2026-10-19.

<a id="claude-mythos-glasswing"></a>
### Claude Mythos Glasswing: 150B, 60-400B

AISI's cyber-range paper ([Folkerts et al. (2026)](https://arxiv.org/abs/2603.11214)) reports "the later release checkpoint ('Mythos Glasswing')" of Claude Mythos Preview, the model Anthropic released through [Project Glasswing](https://www.anthropic.com/glasswing) on 2026-04-07 at "$25/$125 per million input/output tokens". The record is that checkpoint. Anthropic's [Fable 5 and Mythos 5 announcement](https://www.anthropic.com/news/claude-fable-5-mythos-5) says Mythos 5 is "the same underlying model as Fable 5" and was deployed "as an upgrade to Claude Mythos Preview", "comparable to, or somewhat stronger than, Mythos Preview in most cases", at $10/$50. The record takes Fable 5's prior: 150B, its 60-400B range and its attention shape, 64 layers of width 11,648. Mythos 5's lower price is not read as a smaller model, because a price change between releases is weak evidence of size.

## Published counts and copies

<a id="qwen4-max"></a>
**Qwen4-Max: 71B, reported.** Alibaba's [press release](https://www.alibabacloud.com/press-room/alibaba-unveils-qwen4-max) (2026-11-16) says it "activates only 71 billion per token" of 2.4T, "25% fewer activated parameters compared to Qwen3.8-Max". It is API only, so the attention shape is the estimated rule.

<a id="amazon-ergo-1-0"></a>
**Amazon Ergo 1.0: 55B, reported.** The [model card](https://huggingface.co/Amazon-FMR/Ergo) gives "1.1T total, 55B active per token" and "December 1, 2026". The config has global attention on every fourth of 64 layers and a 512-token local window elsewhere, with 64 heads of 128, so 16 × 8,192.

<a id="deepseek-v4-1-flash-1214"></a>
<a id="deepseek-v4-1-flash"></a>
**DeepSeek V4.1 Flash 1214 and the 0909 launch weights: 10B, 8-16B, estimated.** The `config.json` files of `DeepSeek-V4.1-Flash`, `-1017` and `-1214` are byte-identical, and the Hugging Face API lists 763,205,315,794 parameters for each of the three repositories. Both records therefore copy `deepseek-v4-1-flash-1017`: 8B active per prompt position and 16B per generated position, 10B at three processed input positions per output, with the two published counts as the range.

<a id="mistral-5-flash-preview"></a>
<a id="mistral-5-nano-preview"></a>
**Mistral 5 Flash Preview: 24.1B; Mistral 5 Nano Preview: 6.7B.** The model cards ([Flash](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview), [Nano](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview)) give 422.1B/24.1B and 95.2B/6.7B, both released 2026-12-17. In each `params.json` `hybrid_layer_pattern`, `*` marks a sparse-attention sublayer (top-2,048) and `M` a linear-attention sublayer. Flash has 12 `*` and 32 heads of 256; Nano has 8 `*` and 16 heads of 256. The sparse count is an upper bound on the context-growing layers. The ALE-Bench endpoints `mistral-5-flash` and `mistral-5-nano` serve these weights.

<a id="ernie-5.5-flash-preview"></a>
**ERNIE 5.5 Flash Preview: 14B, reported.** The [model card](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview) gives "280B total parameters, 14B of them active per token". Of its 43 layers, 37 use heavily compressed attention, which caches one entry per 128 tokens, and the other 6 use top-2,048 sparse attention at 64 heads of 256. Compressed attention does not map onto the dense recipe, so the shape is the estimated rule, as for DeepSeek V4.

<a id="ling-3.1-flash-1019"></a>
**Ling 3.1 Flash 1019: 25B, reported.** The [model card](https://huggingface.co/inclusionAI/Ling-3.1-flash-1019) gives "Total 560B, Activated 25B" and "63 KDA + 9 Gated MLA". The config has 64 heads at query-key dimension 192 and value dimension 128, so 9 × 10,240.

<a id="qwen3.8-max"></a>
**Qwen3.8-Max: 95B, 76-114B, estimated.** The August launch of the hosted model the registry carries as `qwen3.8-max-0902`, and it copies that record. Alibaba states that Qwen3.8-Max activates 95B of 2.4T, and its [Qwen4-Max release](https://www.alibabacloud.com/press-room/alibaba-unveils-qwen4-max) gives 71B as "25% fewer activated parameters compared to Qwen3.8-Max", which works back to 94.7B. It is estimated only because the hosted model cannot be tied to released weights, with the 0.8-1.2x identity-gap band and the attention shape of the 0902 record, 55 layers of width 9,984.
