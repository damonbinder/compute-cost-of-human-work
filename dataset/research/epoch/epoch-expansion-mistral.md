# Epoch Mistral-family observations

Original source output-table means and exact source accuracy are paired with the MATH Level 5 human recipe of [mathl5.md](mathl5.md). Full-question input reconstruction uses original Mistral v0.3 and NeMo tokenizer files where exact, and stated family proxies for other models; historical wrappers add 12 (GPQA) or 50 (MATH) positions. Input sensitivity appears per point. The note also derives the Mistral-family model records.

All model counts are provider-reported rounded values. Mistral Large 2407/2411 are dense 123B models. Small 2501/2503 use reported 24B; these are text-input workloads and no separate image-processing work is added. Ministral uses reported 3B/8B, NeMo 12B, Mistral v0.3 7B. Mixtral uses **active** parameters, 12.9B for 8x7B (more precise original launch announcement; paper abstract rounds to 13B) and 39B for 8x22B (official model table), rather than all experts.

Release dates describe instructed/API availability: Mixtral 8x7B December 11, 2023 and 8x22B April 17, 2024. Earlier base-weight releases are not used for the instructed benchmark configuration. Mistral v0.3 official lifecycle page gives May 22, 2024; the original weight upload and public Hugging Face staff discussion corroborate same-day availability. Mistral Large 2411 uses the dated November 18 official API changelog. Other dates use original announcements.

Ministral date conflict: the [contemporaneous announcement](https://mistral.ai/news/ministraux/) is dated October 16, 2024 and states both models become available that day, whereas the [official changelog](https://docs.mistral.ai/resources/changelogs) places them under October 9. October 16 is used as the clearer contemporaneous public-availability evidence.

Tokenizer provenance: the Mistral v0.3 tokenizer is the [original immutable repository file](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/resolve/c170c708c41dac9275d15a8fff4eca08d52bab71/tokenizer.json); revision `c170c708c41dac9275d15a8fff4eca08d52bab71`, SHA-256 `e553af6fff7d7ad76e830608b218c5c0b0822998d5a1a96099a74cd3c1cb1a49`. This does not claim that every historical hosted model used this tokenizer.

Tokenizer provenance: the NeMo tokenizer is the [original immutable repository file](https://huggingface.co/mistralai/Mistral-Nemo-Instruct-2407/resolve/04d8a90549d23fc6bd7f642064003592df51e9b3/tokenizer.json); revision `04d8a90549d23fc6bd7f642064003592df51e9b3`, SHA-256 `e11c71726323d33da7b8d6f6f269f1988931c0a52b7122bcdd8c05042974e0db`. This does not claim that every historical hosted model used this tokenizer.

## Model: mistral-large-2407

Reported active parameters: 1.23e+11; coefficient 2P = 2.46e+11 FLOPs/token. [Architecture/model card](https://huggingface.co/mistralai/Mistral-Large-Instruct-2407); release 2024-07-24 supported by [release source](https://mistral.ai/news/mistral-large-2407/). Input tokenizer is the original Mistral 7B v0.3 vocabulary used as an explicit family proxy; historical provider vocabulary/wrapper accounting is not claimed identical.

## reas-epoch-mathl5-mistrallarge2407

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `mistral-large-2407`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.448168429; classification below versus human target 0.9. Mean output 567.497734139; input 143.9418429 (mistral3); total 711.439577039 tokens/question × 246000000000 FLOPs/token = 1.75014135952e+14 FLOPs/question. A ±50% input estimate changes total compute by ±10.1%. The model coefficient and its sources appear above.

## Model: mistral-large-2411

Reported active parameters: 1.23e+11; coefficient 2P = 2.46e+11 FLOPs/token. [Architecture/model card](https://huggingface.co/mistralai/Mistral-Large-Instruct-2411); release 2024-11-18 supported by [release source](https://docs.mistral.ai/resources/changelogs). Input tokenizer is the original Mistral 7B v0.3 vocabulary used as an explicit family proxy; historical provider vocabulary/wrapper accounting is not claimed identical.

## reas-epoch-mathl5-mistrallarge2411

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `mistral-large-2411`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.5028323263; classification below versus human target 0.9. Mean output 651.968277946; input 143.9418429 (mistral3); total 795.910120846 tokens/question × 246000000000 FLOPs/token = 1.95793889728e+14 FLOPs/question. A ±50% input estimate changes total compute by ±9.04%. The model coefficient and its sources appear above.

## Model: mistral-small-2501

Reported active parameters: 2.4e+10; coefficient 2P = 4.8e+10 FLOPs/token. [Architecture/model card](https://mistral.ai/news/mistral-small-3/); release 2025-01-30 supported by [release source](https://mistral.ai/news/mistral-small-3/). Input tokenizer is the original Mistral NeMo vocabulary used as an explicit family proxy; historical provider vocabulary/wrapper accounting is not claimed identical.

## reas-epoch-mathl5-mistralsmall2501

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `mistral-small-2501`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.448168429; classification below versus human target 0.9. Mean output 619.927492447; input 136.972054381 (nemo); total 756.899546828 tokens/question × 48000000000 FLOPs/token = 3.63311782477e+13 FLOPs/question. A ±50% input estimate changes total compute by ±9.05%. The model coefficient and its sources appear above.

## Model: mistral-small-2503

Reported active parameters: 2.4e+10; coefficient 2P = 4.8e+10 FLOPs/token. [Architecture/model card](https://huggingface.co/mistralai/Mistral-Small-3.1-24B-Instruct-2503); release 2025-03-17 supported by [release source](https://mistral.ai/news/mistral-small-3-1/). Input tokenizer is the original Mistral NeMo vocabulary used as an explicit family proxy; historical provider vocabulary/wrapper accounting is not claimed identical.

## reas-epoch-mathl5-mistralsmall2503

Work unit and human baseline: [mathl5](mathl5.md). Source row: Identifier `mistral-small-2503`, Benchmark `MATH level 5` in [Epoch source](https://epoch.ai/data-insights/output-length). AI accuracy 0.4677114804; classification below versus human target 0.9. Mean output 659.287009063; input 136.972054381 (nemo); total 796.259063444 tokens/question × 48000000000 FLOPs/token = 3.82204350453e+13 FLOPs/question. A ±50% input estimate changes total compute by ±8.6%. The model coefficient and its sources appear above.

## Model: ministral-3b-2410

Reported active parameters: 3e+09; coefficient 2P = 6e+09 FLOPs/token. [Architecture/model card](https://mistral.ai/news/ministraux/); release 2024-10-16 supported by [release source](https://mistral.ai/news/ministraux/). Input tokenizer is the original Mistral NeMo vocabulary used as an explicit family proxy; historical provider vocabulary/wrapper accounting is not claimed identical.

## Model: ministral-8b-2410

Reported active parameters: 8e+09; coefficient 2P = 1.6e+10 FLOPs/token. [Architecture/model card](https://mistral.ai/news/ministraux/); release 2024-10-16 supported by [release source](https://mistral.ai/news/ministraux/). Input tokenizer is the original Mistral NeMo vocabulary used as an explicit family proxy; historical provider vocabulary/wrapper accounting is not claimed identical.

## Model: mistral-nemo-2407

Reported active parameters: 1.2e+10; coefficient 2P = 2.4e+10 FLOPs/token. [Architecture/model card](https://mistral.ai/news/mistral-nemo/); release 2024-07-18 supported by [release source](https://mistral.ai/news/mistral-nemo/). Input tokenizer is the original Mistral NeMo vocabulary; historical provider wrapper positions remain assumed.

## Model: mistral-7b-instruct-v0.3

Reported active parameters: 7e+09; coefficient 2P = 1.4e+10 FLOPs/token. [Architecture/model card](https://docs.mistral.ai/models/mistral-7b-0-3); release 2024-05-22 supported by [release source](https://docs.mistral.ai/models/mistral-7b-0-3). Input tokenizer is the original Mistral 7B v0.3 vocabulary; historical provider wrapper positions remain assumed.

## Model: mixtral-8x7b-instruct-v0.1

Reported active parameters: 1.29e+10; coefficient 2P = 2.58e+10 FLOPs/token. [Architecture/model card](https://mistral.ai/news/mixtral-of-experts/); release 2023-12-11 supported by [release source](https://mistral.ai/news/mixtral-of-experts/). Input uses the named Mixtral v0.1 repository vocabulary; the historical serving wrapper remains assumed.

## Model: mixtral-8x22b-instruct-v0.1

Reported active parameters: 3.9e+10; coefficient 2P = 7.8e+10 FLOPs/token. [Architecture/model card](https://docs.mistral.ai/models/mixtral-8x22b-0-1-0-3); release 2024-04-17 supported by [release source](https://docs.mistral.ai/models/mixtral-8x22b-0-1-0-3). Input uses the named Mixtral v0.1 repository vocabulary; the historical serving wrapper remains assumed.
