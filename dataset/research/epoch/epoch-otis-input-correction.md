# OTIS: reconstructed input

OTIS output-table points count input from the original 45 question texts. Full source extraction and Google tokenizer evidence are described in [the Gemini table reconstruction](epoch-gemini-table.md#input-reconstruction).

Each input is the original question plus the short instruction to work step by step and end with an integer answer, recovered from a later original Epoch run, plus 12 assumed chat positions. The historical runs may have used a different wrapper. This is a reconstruction of the same task content, not a claim of recovered historical usage. Every question contributes once to an equal-question mean.

Each model uses the tokenizer or explicit proxy of its GPQA/MATH reconstruction: OpenAI cl100k/o200k, the model's own tokenizer, or the stated Mistral/Claude/Gemini proxies. Anthropic’s legacy tokenizer uses its original NFKC normalization. The choice of proxy is not evidence of the hosted model’s vocabulary.

Formula: tokens = source mean output + reconstructed input mean; FLOPs = tokens × the shared coefficient. Source outputs are checked against exact identifier/benchmark pairs in the original scatter_data.csv.

`recompute_otis_inputs.py` reproduces the per-question counts for every tokenizer. Gemma 2 uses the original shared Google vocabulary, mean input 194.6 tokens; [the tokenizer reconstruction](../tokenizer-family-correction/tokenizer-family-correction.md) gives that count.

## Input means

| Tokenizer or proxy | Reconstructed input mean |
|---|---:|
| cl100k | 187.2 |
| deepseek | 184.311111111 |
| hermes70 | 187.155555556 |
| llama | 187.155555556 |
| llama31 | 187.155555556 |
| mistral3 | 207.822222222 |
| nemo | 194.533333333 |
| o200k | 186.6 |
| phi4 | 187.2 |
| qwen | 195.288888889 |
| r1distill | 187.155555556 |
| tulu3 | 187.155555556 |
| three_tokenizer_mean | 193.874074074 |
| claude_legacy | 189.088888889 |

## reas-epoch-otis-v3-0324

Original Epoch table: Identifier `DeepSeek-V3-0324`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 3179. Input under `deepseek` = 184.311111111. Total = 3363.31111111 text tokens × 74000000000 FLOPs/token = **2.48885022222e+14 FLOPs**.

## reas-epoch-otis-r1distill70b

Original Epoch table: Identifier `DeepSeek-R1-Distill-Llama-70B`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 16154.7333333. Input under `r1distill` = 187.155555556. Total = 16341.8888889 text tokens × 140000000000 FLOPs/token = **2.28786444444e+15 FLOPs**.

## reas-epoch-otis-sonnet37-64k

Original Epoch table: Identifier `claude-3-7-sonnet-20250219_64K`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 26990.1333333. Input under `cl100k` = 187.2. Total = 27177.3333333 text tokens × 200000000000 FLOPs/token = **5.43546666667e+15 FLOPs**.

## reas-epoch-otis-gpt41

Original Epoch table: Identifier `gpt-4.1-2025-04-14`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 3812.11111111. Input under `o200k` = 186.6. Total = 3998.71111111 text tokens × 100000000000 FLOPs/token = **3.99871111111e+14 FLOPs**.

## reas-epoch-otis-o1med

Original Epoch table: Identifier `o1-2024-12-17_medium`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 10844.8666667. Input under `o200k` = 186.6. Total = 11031.4666667 text tokens × 100000000000 FLOPs/token = **1.10314666667e+15 FLOPs**.

## reas-epoch-otis-o1prev

Original Epoch table: Identifier `o1-preview-2024-09-12`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 8307.64444444. Input under `o200k` = 186.6. Total = 8494.24444444 text tokens × 100000000000 FLOPs/token = **8.49424444444e+14 FLOPs**.

## reas-epoch-otis-o1mini

Original Epoch table: Identifier `o1-mini-2024-09-12_high`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 8013.35555556. Input under `o200k` = 186.6. Total = 8199.95555556 text tokens × 40000000000 FLOPs/token = **3.27998222222e+14 FLOPs**.

## reas-epoch-otis-o3mini

Original Epoch table: Identifier `o3-mini-2025-01-31_high`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 12818.8. Input under `o200k` = 186.6. Total = 13005.4 text tokens × 40000000000 FLOPs/token = **5.20216e+14 FLOPs**.

## reas-epoch-otis-o4mini

Original Epoch table: Identifier `o4-mini-2025-04-16_high`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 14084.2. Input under `o200k` = 186.6. Total = 14270.8 text tokens × 40000000000 FLOPs/token = **5.70832e+14 FLOPs**.

## reas-epoch-otis-gpt41mini

Original Epoch table: Identifier `gpt-4.1-mini-2025-04-14`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 5239.13333333. Input under `o200k` = 186.6. Total = 5425.73333333 text tokens × 48000000000 FLOPs/token = **2.604352e+14 FLOPs**.

## reas-epoch-otis-gpt41nano

Original Epoch table: Identifier `gpt-4.1-nano-2025-04-14`, Benchmark `OTIS Mock AIME 2024-2025`. Original output = 3399.26666667. Input under `o200k` = 186.6. Total = 3585.86666667 text tokens × 16000000000 FLOPs/token = **5.73738666667e+13 FLOPs**.
