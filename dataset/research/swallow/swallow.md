# Swallow-70B: continued learning for Japanese commonsense questions

This note covers the endpoint, the task inspection and the compute reconstruction. The human
learning time is in [skill-acquisition human learning time](../skill-acquisition-human-time.md).

## lang-xfer-ja-swallow70b

The work is one complete 100-billion-token continued-pretraining run, from Llama 2-70B to vocabulary-expanded Swallow-70b-hf, evaluated on Japanese five-choice commonsense questions. JCommonsenseQA accuracy rises from 86.9% to 93.5%. All continued-training compute is charged; none is allocated away because other skills also improve.

JCommonsenseQA is chosen because it is an original, source-native Japanese comprehension/knowledge assessment with an interpretable correct-answer target and independent human results. The source's composite mixes accuracy, character F1, BLEU and ROUGE; its seven-point increase does not define a coherent human learning endpoint. JEMHopQA and NIILC additionally require retrieving particular facts. JCommonsenseQA still includes cultural knowledge, but ordinary adults can usually supply the underlying everyday concepts already. This point does not claim to summarize every consequence of Swallow training.

### Original evidence and inspected task

[Fujii et al., arXiv:2404.17790](https://arxiv.org/abs/2404.17790), Table 2: 1,119 development questions, four demonstrations, exact-match answer accuracy; Table 4: 86.9→93.5. Appendix D.4 reports approximately 5.0e22 training FLOPs, calculated with an adaptation of Narayanan's formula to Llama. Section 4.3 evaluates Japanese benchmarks at approximately 20B-token intervals. These are the base models, not the separately instruction-tuned or no-vocabulary-expansion variants.

Original [JGLUE v1.1.0 data](https://github.com/yahoojapan/JGLUE/tree/v1.1.0/datasets/jcommonsenseqa-v1.1) supply the validation set. Sixty questions were inspected, sampled with seed 70, not selected for ease. They include everyday nouns and actions, definitional descriptions, loanwords, written lexical distinctions, idioms and Japanese cultural associations. Examples:

- q9087 defines a shore using transported/deposited sand; answer 砂浜.
- q9090 asks what unrecoverable loan debt is called; answer 焦げ付き, a nonliteral usage.
- q9214 asks about a rakugo name; answer 古今亭, requiring cultural lexical recognition.
- q9407 distinguishes returning to one's hometown (帰郷) from home/other returns.
- q9757 asks for the homophone of an anchor; selecting 怒り requires pronunciation as well as character recognition.
- q9821 distinguishes a seam from a join or patch.

Many distractors are plainly unrelated. Some prompts are awkward or underspecified: q10057 offers several body-related things that could be used in experiments, while the gold answer is 人体. Targeting 93.5% does not require resolving every questionable item. Five-way guessing gives 20%, far below both endpoints. There are no released per-item starting/ending predictions here, so we cannot identify which errors improved or assume the six-point gain is exclusively vocabulary learning.

The [original JGLUE paper](https://aclanthology.org/2022.lrec-1.317/) Table 9 reports human development accuracy 98.6%, obtained by crowdsourcing (§4.2). It supports attainability by Japanese-proficient humans, not a measured score for L2 learners. Its raters are not timing donors. The human baseline in this row is expressly defined to reach the AI endpoint, hence `match`.

The benchmark was publicly released before the continued-pretraining corpus. The Swallow paper does not establish item-level decontamination. Consequently the observed gain may partly reflect prior exposure. Contamination is not demonstrated, so no difference is flagged for the possibility.

### Human comparison

The human time for this row, the active hours to reach the capability the run bought, is derived in
[skill-acquisition human learning time](../skill-acquisition-human-time.md#lang-xfer-ja-swallow70b).
Human targeted instruction, retrieval practice and feedback differ from the AI's next-token corpus
training, flagged as different inputs or tools. The AI's full continued-training cost is retained,
without allocating it to this single capability.

### Training and associated evaluation computation

The architecture is independently verified against release revision `edfae4884797a424a92d017a256f043e1694d693`: 80 layers, width 8,192, FF width 28,672, 64 query heads/8 KV heads, vocabulary 43,176, untied embedding/output. Current and release configurations differ only in the architecture class spelling (`LLaMAForCausalLM` versus `LlamaForCausalLM`), not dimensions. Direct count is 69,159,755,776 parameters, including both embedding matrices and norms, calculated from the published architecture.

For a cross-check, let D=8192, K=1024, F=28672, L=80, V=43176 and S=4096. Linear weight count used in each forward pass is L(2D²+2DK+3DF)+DV. Causal attention adds 2LD(S+1) FLOPs per token, in addition to twice that linear count. Forward cost is 142,979,497,984 FLOPs/token. Three/four forward equivalents over 100B tokens give 4.29e22/5.72e22 FLOPs. The source's 5.0e22 lies between these; its precise activation-recomputation recipe is not published. We retain the authors' explicit Llama-adjusted training computation rather than asserting either reconstructed extreme is a measurement. FlashAttention2 is explicitly reported. AdamW and scalar nonlinear overhead are not separately recovered; the rounded source figure is an approximate neural arithmetic budget, not hardware measurement.

Associated benchmark work is included separately. Original Japanese/English dataset counts are in Tables 2/3. The central estimate charges six Japanese evaluations (initial plus five trained checkpoints) and two English evaluations (initial/final), with explicit four-way branches for OpenBookQA/HellaSwag and two for XWinograd. Mean 2,048 processed positions per sequence is an assumption; native prompts and output counters were not recovered for all benchmarks. This gives 428,515,328 positions. It uses full-prefix matrix processing with no cache reduction; the attention allowance uses S=4096. As a small allowance for unreported loss validation, add 24 full global-batch equivalents (1024×4096 tokens), corresponding roughly to one per thousand of the approximately 23,842 updates. This is an accounting assumption, not a recovered configuration.

Associated work adds 7.57e19 FLOPs (0.151% of reported training). Charging all checkpoints in English, twice the evaluation length, and ten times the loss monitoring still adds under 0.9%. Rounded to the original two-significant-figure precision, the full estimate remains **5.0e22 FLOPs**. The 100B `tokens` field contains training tokens only. No unrelated 7B/13B models, initial Llama2 pretraining, no-vocabulary ablations or instruction tuning are included.

### Model identity and release

[Original AIST announcement, 19 December 2023](https://www.aist.go.jp/aist_j/press_release/pr2023/pr20231219/pr20231219.html) establishes public release. HF commit history contains November uploads, but upload dates do not establish that a then-private repository was public. Model ID `swallow-70b-base` distinguishes the base model from instruction-tuned variants. Company names follow the contemporary Tokyo Institute of Technology/AIST collaboration.

### Reproduction

Python standard library only:

```
python research/swallow/recompute.py --sources SOURCE_DIR --output NEW_OUTPUT.json
```

`SOURCE_DIR` holds the model's `config.json` at the release revision. The script rejects overwriting an output or writing beneath the source directory, and writes the parameter arithmetic and associated work. No model execution is required.
