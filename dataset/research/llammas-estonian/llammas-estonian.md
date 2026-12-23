# Llammas: Estonian reading acquisition

The human learning time for this row is derived in [skill-acquisition human learning time](../skill-acquisition-human-time.md#lang-xfer-et-llammas-base). This note holds the endpoint, the task inspection and the compute reconstruction.

## lang-xfer-et-llammas-base

One continued-pretraining run from Llama 2-7B to Llammas-base costs an estimated **2.74022797806535e20 FLOPs**. The endpoint is an improvement from roughly chance to 39.34% correct on comparable unseen four-option Estonian passage questions: partial reading comprehension, not general Estonian fluency.

### Endpoint and model identity

[The original 2025 evaluation](https://aclanthology.org/2025.nodalida-1.37/), Table 6, directly compares Llama 2-7B with Llammas-base: zero-shot Belebele 22.95%→39.34%. The author repository pin 1f1f501389b8c4159ee4e1af854e281be0e7bf26 contains 122 questions over 64 passages, consistent with 28→48 correct. Table 3 is the different five-shot 28.69%→36.89% setting. These are not mixed. The earlier 2024 paper's instruction-tuned evaluations are not the base model's endpoint.

Belebele is chosen because the task supplies all factual information in an inspectable passage and permits the same human reading/answering activity. Translation requires a separate output-quality scale, while XCOPA mixes language with commonsense reasoning. This choice does not allocate only a fraction of training to reading: all 5B-token continued training is counted. The target is performance on unseen questions of this kind, not memorizing the 122 released answers.

The original[training paper](https://arxiv.org/abs/2404.04042) and HF README identify Llammas-base as Llama 2-7B after 5B tokens,75% Estonian/25% English documents. No SFT or synthetic instruction creation is included. The initial public[model commit](https://huggingface.co/tartuNLP/Llammas-base/tree/90245dff3f07c09bd2e18bf0cbe26b6995964bee) on 2024-02-16 contains both full weight shards, not merely a README. Its architecture is 32 layers,d 4096,FF 11008,32 query/KV heads,vocabulary 32000 and untied embeddings. Exact architectural parameter count is 6,738,415,616. The operation calculation separates lookup embeddings, transformer matrices and output head, rather than using all parameters uniformly.

### Task inspection

`recompute.py` records 16 seeded source items. They include literal quantity discrimination (more than 1000 stamps versus exactly 1000), tracking who failed to hear speech, identifying a corpse's location among competing place names, causal explanations, event order and questions with negation. The passages average 59.48 words but use inflected forms and news vocabulary. For example, the stamp question still requires recognizing the question word for quantity and the difference between “over” and “nearly”; shared numerals alone do not settle it. The satellite question asks what remains uncertain despite numerical facts.

The public benchmark and its underlying news may overlap web pretraining. No released row-level contamination audit establishes otherwise. This limits how confidently the AI gain represents generalization to genuinely new text; no decontamination penalty is applied.

### Training and evaluation arithmetic

The pinned[training repository](https://github.com/TartuNLP/llammas/tree/3e94fe3c6db99a297014bca31cd1d8beab3bf20d) sets 19080 updates,8 processes,16 examples per device,2 accumulation steps and 1024-position packed sequences: **5,001,707,520 training positions**. The 75/25 mix is over documents, not an exact token-language fraction. Prior Llama 2 training and unrelated ablations are excluded.

The requirements point to taidopurason/transformers@LUMI. Its 33f3d7d5db6994bac3ae320ecf937d8aef4e1c95 commit predates training. The released loading call does not request FlashAttention, and its LlamaDecoderLayer uses dense LlamaAttention unless the Flash flag is set. QK and AV compute full square attention followed by masking. The trainer enables configured gradient checkpointing; modeling code checkpoints each entire decoder layer. Thus dense attention with full layer recomputation is the source-backed central choice, not an inference from generic Llama defaults.

Let M=L(4d²+3df). A length-S transformer forward uses 2SM+4LdS² matrix operations. Training counts four times this block forward (forward, two backward-equivalent matrix passes, one checkpoint recomputation), plus three output-head forwards 2SdV. The head lies outside the checkpointed layer. Adam bookkeeping is estimated 10 operations per parameter per update, a tiny addition. Embedding lookup, norms, activations, softmax and memory traffic are not exhaustively counted; this is dominant matrix-operation accounting, with optimizer work explicitly added, not hardware runtime conversion.

The source evaluates every 1272 steps, giving 15 checks including the final step. `valid_data.json` is not released. Central monitoring assumes 1024 sequences of 1024 positions per check. This is an estimate, not recovered validation data. Monitoring contributes 2.16285e17 FLOPs,0.079% of total;0 and 16384 sequences/check scenarios quantify its modest effect. No native validation-length claim is made. The final Belebele prompts are tokenized with the released model tokenizer; four independent one-letter likelihood scores and a full output head are conservatively counted. Their 1.9609e15 FLOPs are negligible. The later evaluation is used only to identify the capability endpoint; no other subsequent benchmark campaign is charged.

Main total 2.74023e20; no-checkpoint alternative 2.06555e20; triangular-attention alternative 2.68657e20; very large validation alternative 2.77267e20. The no-checkpoint alternative is diagnostic, contradicted by the released configuration. Token field includes training positions only, as defined by `training`; monitoring and endpoint evaluation are separately included in FLOPs. One complete run is the unit: compute statistic `total`, subset `all`, attempts 1.

### Reproduction

Run `python recompute.py --sources /path/to/sources/llammas-estonian --output /path/to/new-calculations.json` with sentencepiece installed. The calculator requires a new output outside the source directory, performs no model execution and records source hashes, exact inspected examples, formulas and scenario values. Use the pinned commits linked above, not later versions of their upstream repositories.
