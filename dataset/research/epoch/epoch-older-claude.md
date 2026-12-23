# Epoch older Claude inference observations

Original output-table observations for older Claude models, using the benchmark work units and human recipes of the linked benchmark notes. The note derives seven Claude model records. All inputs here are text. No vision positions or encoder passes are mixed into the decoder counts.

## Parameter assumptions

Every coefficient is estimated. No cited Anthropic announcement discloses these parameter counts. The central choices are rounded architectural priors; they are not inferred from API prices, performance percentages or response length.

**Claude 2.0, Claude 2.1 and Claude 3 Sonnet: 100B active, 200B FLOPs/token.** We transfer the existing later-Sonnet 100B scale backward to these broad general-purpose Claude models. The original [Epoch Sonnet analysis](https://epoch.ai/gradient-updates/frontier-language-models-have-become-much-smaller) estimates 400B total for Sonnet 3.5. The explicitly transferred quarter-active convention from [Epoch's energy analysis](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use) gives 100B. The newer [model-specific bandwidth analysis](https://unexcitedneurons.substack.com/p/estimating-the-size-of-claude-opus) independently suggests approximately 100B active for Sonnet 4.5 under FP8 and calibrated serving-bandwidth assumptions. Neither establishes the older models' architecture, but together they make a transparent same-family 100B prior reasonable.

Alan Thompson's original [July 2023 note](https://lifearchitect.substack.com/p/the-memo-17jul2023), which estimates Claude 2 at 130B, and [March 2024 note](https://lifearchitect.substack.com/p/the-memo-special-edition-claude-3), which estimates Sonnet 3 at 70B. Neither provides a reproducible architectural or serving calculation. They are weak corroboration of the order of magnitude, not a reason to manufacture a precise 130B-to-70B change. Adopt 100B for both, with a wide 50–200B-active sensitivity. Anthropic's original [Claude 3 launch](https://www.anthropic.com/news/claude-3-family) says Sonnet is faster than Claude 2; without fixed serving hardware/batching, that supports caution about equality but not a numerical FLOP ratio. The equal central coefficients express unresolved differences, not asserted identical weights or architectures.

**Claude 3.5 Sonnet June: 100B active, 200B FLOPs/token.** This uses the same 400B-total/quarter-active derivation as the October snapshot. No independent architecture change between those snapshots is assumed. The 50–200B sensitivity applies.

**Claude 3 Opus: 180B active, 360B FLOPs/token.** Prefer a transfer from the better-supported Opus 4/4.1 active estimate over the unexplained 2T-total guess in Thompson's March note. The [original bandwidth analysis](https://unexcitedneurons.substack.com/p/estimating-the-size-of-claude-opus) calibrates 4–4.5 TB/s on open models and divides by 23/24 tokens per second for Opus 4/4.1, yielding approximately 174–196B/167–188B under FP8. The rounded 180B is explicitly transferred to Opus 3. This is not a measured Opus 3 throughput or an assumption that versions share weights. Anthropic says Opus 3 has similar speed to Claude 2/2.1, offering no clear support for a several-fold active-size jump. We therefore reject 2T × one-quarter = 500B as the central estimate: both the starting size and the activation transfer would be weak. A wide 90–500B-active scenario covers materially different architectures, including that alternative; it is not a confidence interval or hard bound. The newer calibration can fail across hardware, precision, batching, attention and speculative decoding, so transfer uncertainty is genuine.

**Claude 3 and 3.5 Haiku: 20B active, 40B FLOPs/token.** The original Claude 3 model family places Haiku at the smallest end, and the [Haiku launch](https://www.anthropic.com/news/claude-3-haiku) emphasizes fast ingestion/generation. Thompson's March note proposes 20B without explaining a measurement. We use 20B as a weak size prior, consistent with the small-model scale ([Epoch's o4-mini range is 10–30B](https://epoch.ai/data-insights/ai-capabilities-progress-has-sped-up); source table row `o4-mini-2025-04-16_medium`), rather than treat it as a disclosure or calculate size from latency. This cross-family check is only an order-of-magnitude plausibility check. Transfer to Haiku 3.5 is assumed; higher task accuracy does not establish a larger parameter count. A 10–40B scenario represents factor-two uncertainty. Dense execution is assumed at this scale; a different hosted sparse architecture could change the active count.

## Public availability and identity

Official launch pages establish July 11, 2023 for Claude 2, November 21 for 2.1, March 4, 2024 for Opus/Sonnet 3, March 13 for Haiku 3. The contemporaneous [AWS availability notice](https://aws.amazon.com/about-aws/whats-new/2024/06/anthropic-claude-3-5-sonnet-model-bedrock/) establishes June 20 for Sonnet 3.5; the Anthropic launch page currently displays June 21. The [AWS launch update](https://aws.amazon.com/blogs/aws/upgraded-claude-3-5-sonnet-from-anthropic-available-now-computer-use-public-beta-and-claude-3-5-haiku-coming-soon-in-amazon-bedrock/) explicitly corrects its October announcement: Haiku 3.5 became available November 4. The internal suffixes February 29, March 7 and October 22 are therefore not substituted for public release dates.

## Text input reconstruction

The original Anthropic tokenizer [implementation](https://github.com/anthropics/anthropic-tokenizer-typescript/blob/4d75e64d32fe5cd2b5a24d954242f9fab12e8b4b/index.ts) applies NFKC normalization before tokenization with its published [token data](https://github.com/anthropics/anthropic-tokenizer-typescript/blob/4d75e64d32fe5cd2b5a24d954242f9fab12e8b4b/claude.json). The [provider's README](https://github.com/anthropics/anthropic-tokenizer-typescript/blob/4d75e64d32fe5cd2b5a24d954242f9fab12e8b4b/README.md) says it supports older Claude models but is only a rough approximation for Claude 3 onward. We therefore use it directly for Claude 2/2.1 and explicitly as a same-provider proxy for Claude 3/3.5. The historical wrappers remain assumptions: 12 positions after the full GPQA question/choices/instruction, and 50 after each full Level-5 MATH problem. Exact historical prompts are not claimed.

Counts use the original NFKC normalization and the pinned tokenizer file. GPQA mean input is 270.025252525 tokens across 198 questions; MATH mean is 136.999244713 across 1,324 problems. A ±50% input scenario is reported per point, separately from the wider parameter uncertainty.

All rows use the matching original output-table means and scores, with no added reasoning budget. Human assumptions and measurements are set out in the linked benchmark notes.

## Model: claude-2.0

Active parameters: 1e+11; coefficient 2P = 2e+11 FLOPs/token. [original source 1](https://epoch.ai/gradient-updates/frontier-language-models-have-become-much-smaller); [original source 2](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use); [parameter assumptions](#parameter-assumptions); release 2023-07-11 supported by [release source](https://www.anthropic.com/news/claude-2). Input estimate uses the original older-Claude tokenizer plus assumed wrappers.

## Model: claude-2.1

Active parameters: 1e+11; coefficient 2P = 2e+11 FLOPs/token. [original source 1](https://epoch.ai/gradient-updates/frontier-language-models-have-become-much-smaller); [original source 2](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use); [parameter assumptions](#parameter-assumptions); release 2023-11-21 supported by [release source](https://www.anthropic.com/news/claude-2-1). Input estimate uses the original older-Claude tokenizer plus assumed wrappers.

## Model: claude-3-haiku-20240307

Active parameters: 2e+10; coefficient 2P = 4e+10 FLOPs/token. [original source 1](https://lifearchitect.substack.com/p/the-memo-special-edition-claude-3); [parameter assumptions](#parameter-assumptions); release 2024-03-13 supported by [release source](https://www.anthropic.com/news/claude-3-haiku). Input estimate uses Anthropic’s older tokenizer as an explicit rough proxy; Claude 3 tokenization differs.

## Model: claude-3-5-haiku-20241022

Active parameters: 2e+10; coefficient 2P = 4e+10 FLOPs/token. [original source 1](https://lifearchitect.substack.com/p/the-memo-special-edition-claude-3); [parameter assumptions](#parameter-assumptions); release 2024-11-04 supported by [release source](https://aws.amazon.com/blogs/aws/upgraded-claude-3-5-sonnet-from-anthropic-available-now-computer-use-public-beta-and-claude-3-5-haiku-coming-soon-in-amazon-bedrock/). Input estimate uses Anthropic’s older tokenizer as an explicit rough proxy; Claude 3 tokenization differs.

## reas-epoch-mathl5-haiku35

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `claude-3-5-haiku-20241022`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.4635574018; classification below versus human target 0.9. Mean output 427.484138973; input 136.999244713 (claude_legacy); total 564.483383686 tokens/question × 40000000000 FLOPs/token = 2.25793353474e+13 FLOPs/question. A ±50% input estimate changes total compute by ±12.1%. The model coefficient and its sources appear above.

## Model: claude-3-opus-20240229

Active parameters: 1.8e+11; coefficient 2P = 3.6e+11 FLOPs/token. [original source 1](https://unexcitedneurons.substack.com/p/estimating-the-size-of-claude-opus); [parameter assumptions](#parameter-assumptions); release 2024-03-04 supported by [release source](https://www.anthropic.com/news/claude-3-family). Input estimate uses Anthropic’s older tokenizer as an explicit rough proxy; Claude 3 tokenization differs.

## Model: claude-3-sonnet-20240229

Active parameters: 1e+11; coefficient 2P = 2e+11 FLOPs/token. [original source 1](https://epoch.ai/gradient-updates/frontier-language-models-have-become-much-smaller); [original source 2](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use); [parameter assumptions](#parameter-assumptions); release 2024-03-04 supported by [release source](https://www.anthropic.com/news/claude-3-family). Input estimate uses Anthropic’s older tokenizer as an explicit rough proxy; Claude 3 tokenization differs.

## Model: claude-3-5-sonnet-20240620

Active parameters: 1e+11; coefficient 2P = 2e+11 FLOPs/token. [original source 1](https://epoch.ai/gradient-updates/frontier-language-models-have-become-much-smaller); [original source 2](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use); [parameter assumptions](#parameter-assumptions); release 2024-06-20 supported by [release source](https://aws.amazon.com/about-aws/whats-new/2024/06/anthropic-claude-3-5-sonnet-model-bedrock/). Input estimate uses Anthropic’s older tokenizer as an explicit rough proxy; Claude 3 tokenization differs.

## reas-epoch-gpqa-sonnet35-0620

Work unit and human baseline: [gpqa](gpqa.md). Source row: Identifier `claude-3-5-sonnet-20240620`, Benchmark `GPQA diamond` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.5404040404; classification below versus the 81.31% second-expert baseline. Mean output 420.545454545; input 270.025252525 (claude_legacy); total 690.570707071 tokens/question × 200000000000 FLOPs/token = 1.38114141414e+14 FLOPs/question. A ±50% input estimate changes total compute by ±19.6%. The model coefficient and its sources appear above.

## reas-epoch-mathl5-sonnet35-0620

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `claude-3-5-sonnet-20240620`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.516805136; classification below versus human target 0.9. Mean output 439.615558912; input 136.999244713 (claude_legacy); total 576.614803625 tokens/question × 200000000000 FLOPs/token = 1.15322960725e+14 FLOPs/question. A ±50% input estimate changes total compute by ±11.9%. The model coefficient and its sources appear above.
