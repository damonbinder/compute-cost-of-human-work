# AceGPT 13B: additional Arabic academic study

This note covers the endpoints, the task inspection and the compute reconstruction. The human side of the row is the active hours to reach the capability the run bought, read off a published hours-to-proficiency table; the method and arithmetic are in [skill-acquisition human learning time](../skill-acquisition-human-time.md).

## lang-xfer-ar-acegpt13b-base

One 10B-token continued-pretraining run costs an estimated **8.22890e20 FLOPs**. It improves the source-weighted Arabic MMLU score from approximately **33.76% to 40.45%**. This is an explicitly noisy benchmark endpoint, not a claim of general Arabic fluency.

## Endpoint and source identity

The original [AceGPT paper](https://arxiv.org/abs/2309.12053), Table 8, identifies Llama2-13B and AceGPT-13B-base. The author repository's 13B few-shot metrics reproduce **40.454615%** with the original nested averaging code. The body paragraph's 37.26% is inconsistent with both that table and the released metrics. The [shared 7B study](../acegpt-learning/acegpt-learning.md) explains the common benchmark construction and aggregation; this point uses its own model workload.

The baseline is less securely reconstructed. No Llama2-13B metrics or answer archive exists in the pinned repository tree. Table 8 directly reports 33.76%, but averaging its displayed domain numbers gives 33.9825%. The explicitly reported overall baseline is used, with 33.98% as a sensitivity. The final raw score is directly reconstructed.

The first September 15 HF upload was a sequence classifier: its original index contains `score.weight` and no `lm_head.weight`. The September 22 causal upload contains the full language-model head and all six weight shards, with index total 52,063,457,280 bytes. Therefore **2023-09-22** is the supported first public causal-model family date. December replacement weights exist, and evaluation records do not pin a particular HF revision. The date is not an assertion of byte-identical weights throughout this history. The configs and indexes establish the distinction without downloading model weights.

The architecture is 40 layers, width 5120, FF width 13824, 40 query/KV heads and a 32000-entry vocabulary, with untied embeddings. It has **13,015,864,320 parameters**; four bytes per parameter exactly reproduces the original causal index's total size. The model is the base, not the chat/RLAIF system.

## Actual task and defective questions

An inspection of 24 seeded native final-model questions across six subjects, kept in the calculation, shows they require mathematics, biology, anatomy, reasoning and institutional knowledge, not just translation. Examples include PAC fundraising, federal versus state authority, subtracting business losses from profits, and relations between blood flow and anatomy. The model both succeeds and fails on elementary items; an English-readable equation is not a reliable proxy for Arabic academic comprehension.

The source data is also substantially corrupted. The separate [audit](corruption-review.md) identifies **1,489 repeated IP-spoofing-family questions** across 50 subjects, occupying **9.50184% of the source's nested score weight**. Options are effectively repeated but keys differ. The model records exactly match the original CSVs, so this is not a join error. A biology question about nineteenth-century "Soviet" Lysenko and malformed mathematical items illustrate other translation/content defects; the duplicate audit is not exhaustive.

The capability target is the aggregate score earned through meaningful questions, with the benchmark's defective scoring component retained; it does not include memorizing wrong keys. If the defective family yields an illustrative 25% expected score, the reported transition corresponds to about **34.68% to 42.08%** on the remaining weighted material. This is only a composition sensitivity, not a regraded model result.

## Full compute reconstruction

Paper §2.2.1 specifies **10B continued-training tokens** for 13B, comprising 6B Arabic and 4B English. Appendix E.1 supplies sequence length 2048, global batch 3072 and AdamW on 24 A100 80GB GPUs. Prior Llama2 training, SFT and RLAIF are not included. No fraction of base training is allocated away because the chosen endpoint is only MMLU.

For M=L(4d²+3df), the dominant forward costs are 2SM+4LdS² for transformer matrices and dense attention, plus 2SdV for the output head. Forward and backward use three equivalents. The central dense/no-checkpoint choice is an explicit assumption because original training code is not released; it is not inferred from the evaluation config. Small per-device microbatches and sharded optimizer state can make this feasible. Full-layer recomputation is a material alternative, increasing total to **1.09342e21**; triangular attention gives **7.97737e20**. Adam bookkeeping uses ten scalar operations per parameter per estimated update. Elementwise functions and memory operations are not exhaustively counted.

The approximately 1,590 optimizer steps come from the rounded token budget, not native logs. Monitoring assumes a check about every 100 updates plus endpoint: 16 checks, each 1024 sequences of length 2048. Its **9.18752e17 FLOPs** are about 0.112% of total; zero and tenfold alternatives are kept. This unknown schedule is not presented as reported.

One final evaluation is estimated from actual native prompt and visible-response lengths for 1,279 questions in six subjects, scaled to the source's 14,042 total. The final-model subset is independently downloaded and Git-verified. The native lengths are scored with the original unchanged Llama tokenizer; no output cap is treated as actual usage. Full untruncated prompt counting and six-subject workload transfer are explicit assumptions. Evaluation contributes **5.43192e17 FLOPs**, about 0.066% of total.

The point counts one complete run: `total`, `all`, one AI attempt. Its token field holds only the 10B weight-update positions; monitoring and evaluation FLOPs are added separately.

## Reproduction

Run `recompute.py --sources <sources dir> --output <new JSON>` with sentencepiece installed. It reads the original sources and writes a new file outside them. No model or original evaluator is executed. The corruption audit has a separate `--shared-sources` argument pointing to the [7B study's](../acegpt-learning/acegpt-learning.md) source package and does not modify it.
