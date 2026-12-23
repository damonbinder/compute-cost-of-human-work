# Learning the contrasts in filtered BLiMP

No row in `points.csv` rests on this note: a general language model's training run buys all of its capabilities, and no principled share of it can be attributed to one grammar test. The note documents the architecture and full-pretraining operation count of Llama 2 70B, which the `llama-2-70b` model record cites. The assessment it was built around is the vocabulary-filtered BLiMP set released by [BabyLM 2023](https://arxiv.org/abs/2504.08165), whose findings (§5.4) identify the fully pretrained Llama 2 70B as a skyline model.

## lang-lacq-blimp-llama70b

Train the **base Llama 2 70B**, not Chat, from random initialization through the [original report's](https://arxiv.org/abs/2307.09288) two trillion pretraining tokens. The source skyline is the fully pretrained model; no SFT/RLHF or MSGS fine-tuning is necessary for its zero-shot BLiMP score and none is included. [Meta's July 18, 2023 announcement](https://about.fb.com/news/2023/07/llama-2/) establishes family availability.

Dimensions are 80 layers, width 8,192, SwiGLU inner width 28,672, 64 query heads and eight KV heads of width 128, vocabulary 32,000 and untied input/output embeddings. Unique parameters: **68,976,648,192**. The [public NousResearch HF conversion configuration](https://huggingface.co/NousResearch/Llama-2-70b-hf/blob/main/config.json) supplies the exact dimensions; the original Meta code implements that architecture and the paper reports its rounded 70B size. Meta's gated configuration is not publicly readable, and the paper does not enumerate every hidden dimension. This is a published-configuration calculation, not an independent measurement of the weights.

For sequence length S, training forward operations are L(4Sd² + 4Sd·dKV + 6SdF + 2S(S+1)d) + 2SdV. The original [Llama 1 report](https://arxiv.org/abs/2302.13971), §2.4, explicitly skips masked causal QK scores, uses FlashAttention backward, and saves expensive linear outputs for selective recomputation. Llama 2 §2.2 adopts most Llama 1 pretraining settings. This implementation is transferred as the central estimate: S=4,096, three forward-equivalents plus one additional triangular QK recomputation per backward (L·S(S+1)d per sequence), and a small optimizer allowance of 14P per update. This is a source-informed implementation transfer, not a measured Llama 2 kernel counter. Monitoring uses the same triangular forward; final Hugging Face BLiMP scoring keeps dense attention. Dense training attention and one full extra forward are explicit scenarios; the central recipe does not assume every linear layer is recomputed.

Causal final scoring uses one teacher-forced pass per sentence. Empty context gets a start token and prediction of the final continuation position leaves the processed length equal to the encoded sentence length. The filtered strings are tokenized with the Llama 2 SentencePiece model.

## Monitoring, scope and replay

The original training report does not export its periodic held-out validation counter. The central recipe includes an **explicit accounting allowance of one billion validation token positions**: five hundred checks of two million positions. This schedule is assumed, not attributed to the paper. One hundred times that allowance and zero periodic validation are scenarios. Central monitoring adds under 0.02% to the total.

Broader architecture search, training other model sizes, and downstream fine-tuning evaluations are outside the single-checkpoint work unit. Scalar operations and the actual distributed kernel schedule are not individually profiled. This is an analytic dominant-operation estimate, not measured FLOPs.

`recompute.py --sources SOURCE_DIR --output NEW_JSON` needs Python, tokenizers and sentencepiece and makes no model calls. It reads the source archives, tokenizes the native sentences and calculates the formulas. Output must be new and outside the sources directory. It records source hashes, token lengths, component arithmetic and scenarios.
