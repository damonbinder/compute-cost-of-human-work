# Japanese continual pretraining

The human learning time for this row is derived in [skill-acquisition human learning time](../skill-acquisition-human-time.md#lang-xfer-ja-swallow7b). This note holds the endpoint, the task inspection and the compute reconstruction.

## lang-xfer-ja-swallow7b

### Work and endpoint

The [original Swallow paper](https://arxiv.org/abs/2404.17790), Tables 1–4 and Section 4.3, describes Llama 2 7B continued for 100 billion tokens, with 90% Japanese and 10% English sampling. Vocabulary expands from 32,000 to 43,176. The selected endpoint is **JCommonsenseQA (JCQA), 38.5% → 48.1%**, evaluated on 1,119 questions with four demonstrations. Each question has five choices: random guessing is 20%, not 25%.

The human work is additional study by ordinary adult learners who already read kana, know some common kanji and basic grammar, and score approximately 38.5% on comparable unseen JCQA items. Their target is approximately 48.1% without a dictionary or AI during assessment. Prior acquisition of that starting ability is excluded. This is not a claim that 38.5% denotes A1, that 48.1% denotes A2, or that either score measures overall Japanese proficiency. The model’s other gains are not individually matched.

The historical [JGLUE v1.1 validation file](https://github.com/yahoojapan/JGLUE/blob/d176ea9f6bb1e4f3250c18aaa7720572d7548bcc/datasets/jcommonsenseqa-v1.1/valid-v1.1.json) is used, not today's v1.3. Item inspection establishes a mixture of everyday vocabulary, short syntactic descriptions, written word distinctions and some cultural knowledge:

| Original ID | What must be understood | Why it matters |
|---|---|---|
| 8939 | Identify a motherboard as an electronic circuit board, among superficially similar choices | Technical noun recognition plus a short definition; ordinary computing knowledge helps. |
| 8940 | Name a landscape of rice fields | Everyday landscape vocabulary and a written compound. |
| 8941 | Distinguish an expression describing crouching/sitting from other actions | Exact lexical usage matters, not just recognizing a topic. |
| 8942 | Identify what is turned to release water | Basic description and household vocabulary. |
| 9039 | Identify a musical instrument among five nouns | A learner can succeed with partial vocabulary knowledge. |
| 9040 | Identify a traditional protective bow/charm | Japanese cultural vocabulary can remain difficult even with sound basic grammar. |

The target score leaves more than half the questions wrong. It does not require mastery of all rare cultural vocabulary. Conversely, knowing kana or using translated answer choices alone is not the target; questions and choices remain in their original Japanese.

### Compute

The original model configuration gives 32 layers, hidden width 4,096, intermediate width 11,008, 32 attention heads/KV heads and vocabulary 43,176. Parameters are reconstructed from those dimensions. Input embeddings are lookups, so the linear-operation count uses attention/MLP matrices and the output head, rather than charging a dense input embedding multiplication.

For hidden width h, intermediate width i, layer count L and vocabulary V:

- Linear weights used in forward matrix products: `W = L × (4h² + 3hi) + Vh`.
- Parameter count: `W + Vh + (2L+1)h`, including input embeddings and RMSNorm weights.
- Linear training arithmetic: `6 × W × 100B` (forward plus both gradients).
- Causal attention training estimate: `7 × L × (4096+1) × h × 100B`. This accounts approximately for triangular QK/AV forward/backward products plus score recomputation in FlashAttention, which the paper reports using. The exact kernel packing is not measured.

Section 4.3 reports Japanese evaluations approximately every 20B tokens. The estimate includes six Japanese checkpoints, counting the diagnostic starting checkpoint, plus starting/final English evaluations. Japanese item counts come from Table 2. English multiple-choice alternatives are counted separately using Table 3 (four for OpenBookQA/HellaSwag, two for XWinograd). Each scored sequence is conservatively allotted 4,096 processed positions, including its prompt/output. These are assumed evaluation lengths, not source token counters.

Routine loss monitoring is not logged publicly. A separate **1% of training tokens in forward-only monitoring** allowance is assumed. Its sensitivity is 0–5%. There is no rollout or reward-model stage in this base checkpoint. Chat fine-tuning, separate hyperparameter/ablation runs and prior Llama training are excluded. Additional full-layer activation recomputation is not reported and is omitted centrally; the calculator gives an extra-forward scenario. Elementwise normalization/softmax and optimizer arithmetic are omitted; they are small relative to the matrix products.

`recompute.py --source-dir SOURCE_DIR --output NEW_JSON` reports the training, benchmark-evaluation and monitoring components separately, where the source directory holds the model configuration and JCQA file linked above. It does not run training or model evaluation and refuses to overwrite its inputs. The Swallow arithmetic uses standard Python; sentencepiece is needed only for an optional AceGPT audit in the same script.

### Model identity and release

The [original project release](https://swallow-llm.github.io/swallow-llama.en.html) and [AIST announcement](https://www.aist.go.jp/aist_j/press_release/pr2023/pr20231219/pr20231219.html) establish 19 December 2023 availability. This is the base Swallow-7b-hf model, not later instruction-tuned or Llama 3-derived Swallow releases. Developer organizations: Tokyo Institute of Technology and AIST.
