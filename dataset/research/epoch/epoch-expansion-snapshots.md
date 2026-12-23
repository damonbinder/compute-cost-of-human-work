# Epoch GPT snapshots and text-only Llama3.2

Original Epoch output-table means and exact source accuracy are paired with the MATH Level 5 human recipe of [mathl5.md](mathl5.md). Every source Identifier is kept; configurations are distinct model snapshots. Inputs use full-question tokenization plus assumed wrappers. The note also derives the GPT-4, GPT-4o and Llama 3.2 model records.

## Parameter assumptions

Numerical provenance: [Epoch’s original MoE inference analysis](https://epoch.ai/gradient-updates/moe-vs-dense-models-inference), section “Estimating the MoE inference edge,” estimates GPT-4 arithmetic as equivalent to a dense 275B-parameter model, giving 2 × 275B = 550B FLOPs/token. [Epoch’s energy analysis](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use), “Estimating the energy cost of a query,” gives a central GPT-4o total size estimate of 200B and assumes one quarter active. We adopt 200B ÷ 4 = 50B active, or 100B FLOPs/token; the article instead uses its pessimistic 400B endpoint for its own energy calculation. Both are external architectural estimates, not OpenAI disclosures.

The official OpenAI releases do not disclose active parameter counts. GPT-4 June and the three Turbo snapshots use the GPT-4-family assumption of 275B active parameters (550B FLOPs/token); GPT-4o May/November use the 50B active assumption (100B FLOPs/token). These are model-family transfers, not reported sizes or values derived from API prices. Using the same count within each family avoids inventing unsupported architecture differences between snapshots. Turbo may in fact differ from the original GPT-4; a half-to-double coefficient sensitivity is 137.5–550B active for GPT-4/Turbo and 25–100B for GPT-4o, scaling resulting FLOPs directly. These intervals are scenarios, not confidence bounds. Parameter evidence is estimated for all six OpenAI records. Official sources establish identity/date, not the numerical assumption.

Llama3.2 90B adds vision encoding and adapter cross-attention to the Llama3.1 70B language backbone. Meta states the language-model parameters remain unchanged; original code skips cross-attention blocks when text_only_inference=True. These benchmark inputs contain text only, so we use the reported 70B language backbone, 140B FLOPs/token, with visual components not used. Source code: https://github.com/meta-llama/llama-models/blob/88e9f6aadc0067cb7a4724cc5e46eca384c11a91/models/llama3/multimodal/model.py#L1188. This is an execution-path coefficient for text-only use, not the model total. Extra image-token embeddings and setup overhead are negligible within reported rounded70B.

Dates are public availability: June13 GPT-4 function-calling update, Nov6 GPT-4 Turbo launch, Jan25 updated Turbo preview, Apr9 Turbo general availability, May13 GPT-4o launch, Nov20 GPT-4o update, Sep25 Llama3.2 launch. Official announcement/changelog sources appear per model; snapshot suffixes alone were not used as evidence.

Tokenizer sources: [official tiktoken model mapping](https://github.com/openai/tiktoken/blob/main/tiktoken/model.py) maps GPT-4 to cl100k_base and GPT-4o to o200k_base. Llama3.2 uses the explicitly disclosed original Tulu Llama3.1 family proxy, [immutable tokenizer](https://huggingface.co/allenai/Llama-3.1-Tulu-3-70B-DPO/resolve/2dab5183da9252bedf6039a0b09c86b9ca4d0ba9/tokenizer.json), since the gated original checkpoint was not accessible. This is not a claim of exact historical wrapper/tokenizer identity.

## Model: gpt-4-0613

Active parameters: 2.75e+11; coefficient 2P = 5.5e+11 FLOPs/token. [original source 1](https://epoch.ai/gradient-updates/moe-vs-dense-models-inference); [parameter assumptions](#parameter-assumptions); release 2023-06-13 supported by [release source](https://openai.com/index/function-calling-and-other-api-updates/). Input estimate uses the provider tiktoken cl100k_base mapping plus assumed wrapper.

## Model: gpt-4-1106-preview

Active parameters: 2.75e+11; coefficient 2P = 5.5e+11 FLOPs/token. [original source 1](https://epoch.ai/gradient-updates/moe-vs-dense-models-inference); [parameter assumptions](#parameter-assumptions); release 2023-11-06 supported by [release source](https://openai.com/index/new-models-and-developer-products-announced-at-devday/). Input estimate uses the provider tiktoken cl100k_base mapping plus assumed wrapper.

## Model: gpt-4-0125-preview

Active parameters: 2.75e+11; coefficient 2P = 5.5e+11 FLOPs/token. [original source 1](https://epoch.ai/gradient-updates/moe-vs-dense-models-inference); [parameter assumptions](#parameter-assumptions); release 2024-01-25 supported by [release source](https://openai.com/index/new-embedding-models-and-api-updates/). Input estimate uses the provider tiktoken cl100k_base mapping plus assumed wrapper.

## Model: gpt-4-turbo-2024-04-09

Active parameters: 2.75e+11; coefficient 2P = 5.5e+11 FLOPs/token. [original source 1](https://epoch.ai/gradient-updates/moe-vs-dense-models-inference); [parameter assumptions](#parameter-assumptions); release 2024-04-09 supported by [release source](https://developers.openai.com/api/docs/changelog). Input estimate uses the provider tiktoken cl100k_base mapping plus assumed wrapper.

## reas-epoch-mathl5-gpt4turbo

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `gpt-4-turbo-2024-04-09`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.4673338369; classification below versus human target 0.9. Mean output 614.728096677; input 135.99244713 (cl100k); total 750.720543807 tokens/question × 550000000000 FLOPs/token = 4.12896299094e+14 FLOPs/question. A ±50% input estimate changes total compute by ±9.06%. The model coefficient and its sources appear above.

## Model: gpt-4o-2024-05-13

Active parameters: 5e+10; coefficient 2P = 1e+11 FLOPs/token. [original source 1](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use); [parameter assumptions](#parameter-assumptions); release 2024-05-13 supported by [release source](https://openai.com/index/hello-gpt-4o/). Input estimate uses the provider tiktoken o200k_base mapping plus assumed wrapper.

## reas-epoch-mathl5-gpt4o-0513

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `gpt-4o-2024-05-13`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.5104796073; classification below versus human target 0.9. Mean output 671.021903323; input 135.910120846 (o200k); total 806.932024169 tokens/question × 100000000000 FLOPs/token = 8.06932024169e+13 FLOPs/question. A ±50% input estimate changes total compute by ±8.42%. The model coefficient and its sources appear above.

## Model: gpt-4o-2024-11-20

Active parameters: 5e+10; coefficient 2P = 1e+11 FLOPs/token. [original source 1](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use); [parameter assumptions](#parameter-assumptions); release 2024-11-20 supported by [release source](https://developers.openai.com/api/docs/changelog). Input estimate uses the provider tiktoken o200k_base mapping plus assumed wrapper.

## reas-epoch-mathl5-gpt4o-1120

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `gpt-4o-2024-11-20`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.497734139; classification below versus human target 0.9. Mean output 791.101963746; input 135.910120846 (o200k); total 927.012084592 tokens/question × 100000000000 FLOPs/token = 9.27012084592e+13 FLOPs/question. A ±50% input estimate changes total compute by ±7.33%. The model coefficient and its sources appear above.

## Model: llama-3.2-90b-vision-instruct

Active parameters: 7e+10; coefficient 2P = 1.4e+11 FLOPs/token. [original source 1](https://ai.meta.com/blog/llama-3-2-connect-2024-vision-edge-mobile-devices/); [original source 2](https://github.com/meta-llama/llama-models/blob/88e9f6aadc0067cb7a4724cc5e46eca384c11a91/models/llama3/multimodal/model.py#L1188); release 2024-09-25 supported by [release source](https://ai.meta.com/blog/llama-3-2-connect-2024-vision-edge-mobile-devices/). Input estimate uses the original Tulu Llama3.1 tokenizer as a family proxy plus assumed wrapper.
