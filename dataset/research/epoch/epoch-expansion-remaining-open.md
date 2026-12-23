# Epoch Gemma, Tulu and Yi observations

Original Epoch output-table means and source accuracy are paired with the MATH Level 5 human recipe of [mathl5.md](mathl5.md). These are inference observations, not training-compute estimates. Inputs use full source questions plus assumed wrappers. The note also derives the Gemma, Tulu and Yi model records.

Gemma 2 Table 2 reports embedding/nonembedding counts: 9B = 917,962,752 + 8,324,201,984 = 9,242,164,736; 27B = 1,180,237,824 + 26,047,480,320 = 27,227,718,144. Gemma 3 Table 1 reports 1,416M + 25,600M = 27,016M language-model parameters; its separate 417M vision encoder is not used on these text-only questions. Counts include the embedding matrix consistently with the registry 2P convention. Original reports are linked per model.

The Tulu source Identifier explicitly names the 70B DPO checkpoint. Its model card distinguishes that stage from the final RLVR model; the record keeps the exact checkpoint identity. The November 21 release announcement makes the training recipe and intermediate models public. Yi dates use the original repository news: May 13, 2024 for Yi-1.5 and November 23, 2023 for public chat models; earlier invited tests and base releases are not substituted.

Original tokenizer: [allenai/Llama-3.1-Tulu-3-70B-DPO](https://huggingface.co/allenai/Llama-3.1-Tulu-3-70B-DPO/resolve/2dab5183da9252bedf6039a0b09c86b9ca4d0ba9/tokenizer.json), immutable revision `2dab5183da9252bedf6039a0b09c86b9ca4d0ba9`.

Original tokenizer: [01-ai/Yi-1.5-34B-Chat](https://huggingface.co/01-ai/Yi-1.5-34B-Chat/resolve/fa4ffba162f20948bf77c2a30eca952bf0812b7f/tokenizer.json), immutable revision `fa4ffba162f20948bf77c2a30eca952bf0812b7f`.

Original tokenizer: [01-ai/Yi-34B-Chat](https://huggingface.co/01-ai/Yi-34B-Chat/resolve/cf02cb50f2a03dead2fe205766a1c5598a90bf80/tokenizer.json), immutable revision `cf02cb50f2a03dead2fe205766a1c5598a90bf80`.

Gemma 2 inputs use the original Google vocabulary, shared with Gemma 1 by the Gemma 2 paper. Gemma 3 uses the NeMo tokenizer as a stated proxy, which does not establish its vocabulary. Gemma 2 counts and provenance are in [the tokenizer reconstruction](../tokenizer-family-correction/tokenizer-family-correction.md).

## Model: gemma-2-9b-it

Reported active parameters: 9.24216e+09; coefficient 2P = 1.84843e+10 FLOPs/token. [Architecture/model card](https://arxiv.org/html/2408.00118v1#S2); release 2024-06-27 supported by [release source](https://blog.google/innovation-and-ai/technology/developers-tools/google-gemma-2/). Input uses the original shared Gemma 1/2 vocabulary; historical chat wrappers remain assumed.

## Model: gemma-2-27b-it

Reported active parameters: 2.72277e+10; coefficient 2P = 5.44554e+10 FLOPs/token. [Architecture/model card](https://arxiv.org/html/2408.00118v1#S2); release 2024-06-27 supported by [release source](https://blog.google/innovation-and-ai/technology/developers-tools/google-gemma-2/). Input uses the original shared Gemma 1/2 vocabulary; historical chat wrappers remain assumed.

## Model: gemma-3-27b-it

Reported active parameters: 2.7016e+10; coefficient 2P = 5.4032e+10 FLOPs/token. [Architecture/model card](https://arxiv.org/html/2503.19786v1#S2); release 2025-03-12 supported by [release source](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-3/). Input estimate uses the NeMo tokenizer as an explicit cross-family proxy because original Gemma tokenizer files require authentication; this is not a claim of identical tokenization.

## reas-epoch-mathl5-gemma3-27b

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `gemma-3-27b-it`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.7403700906; classification below versus human target 0.9. Mean output 1226.90861027; input 136.972054381 (nemo); total 1363.88066465 tokens/question × 54032000000 FLOPs/token = 7.36932000725e+13 FLOPs/question. A ±50% input estimate changes total compute by ±5.02%. The model coefficient and its sources appear above.

## Model: llama-3.1-tulu-3-70b-dpo

Reported active parameters: 7e+10; coefficient 2P = 1.4e+11 FLOPs/token. [Architecture/model card](https://huggingface.co/allenai/Llama-3.1-Tulu-3-70B-DPO); release 2024-11-21 supported by [release source](https://allenai.org/blog/tulu-3-technical). Input estimate uses the original checkpoint tokenizer plus the stated wrapper allowance.

## reas-epoch-mathl5-tulu3-70b

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `Llama-3.1-Tulu-3-70B-DPO`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.4266427492; classification below versus human target 0.9. Mean output 753.571752266; input 135.979607251 (tulu3); total 889.551359517 tokens/question × 140000000000 FLOPs/token = 1.24537190332e+14 FLOPs/question. A ±50% input estimate changes total compute by ±7.64%. The model coefficient and its sources appear above.

## Model: yi-1.5-34b-chat

Reported active parameters: 3.4e+10; coefficient 2P = 6.8e+10 FLOPs/token. [Architecture/model card](https://huggingface.co/01-ai/Yi-1.5-34B-Chat); release 2024-05-13 supported by [release source](https://github.com/01-ai/Yi#news). Input estimate uses the original checkpoint tokenizer plus the stated wrapper allowance.

## Model: yi-34b-chat

Reported active parameters: 3.4e+10; coefficient 2P = 6.8e+10 FLOPs/token. [Architecture/model card](https://huggingface.co/01-ai/Yi-34B-Chat); release 2023-11-23 supported by [release source](https://github.com/01-ai/Yi#news). Input estimate uses the original checkpoint tokenizer plus the stated wrapper allowance.
