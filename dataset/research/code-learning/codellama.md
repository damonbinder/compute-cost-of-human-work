# Llama2 to CodeLlama

[Rozière et al.](https://arxiv.org/html/2308.12950v3), sections 2.1, 2.6 and Table 2, reports 500 billion further code-heavy training tokens plus long-context fine-tuning. These are the base CodeLlama models, with neither the extra Python specialization nor instruction fine-tuning. [Meta's original release](https://about.fb.com/news/2023/08/code-llama-ai-for-coding/) establishes August 24, 2023 for both sizes.

The reported 7B and 34B nominal parameter counts give the shared coefficient 2P. Training uses 6PT; the shared inference coefficient is not multiplied directly by training tokens. For 7B, LCFT is 3,000 steps × 2 million tokens = 6 billion tokens; for 34B it is 11,000 × 1 million = 11 billion. Totals are 506 billion and 511 billion. The source rounds batch sizes to millions; these totals preserve its reporting precision. A monitoring allowance adds one forward token per 100 update tokens; it is assumed because monitoring counters are not reported. Sensitivity allows 0–10% monitoring-token volume and 0–30% extra training operations for attention/other omitted arithmetic. Prior Llama 2 training and unrelated ablations are excluded. See [calculate.py](calculate.py).

[Python learning estimates](../python-learning-review/python-learning.md) defines ordinary learners' initial skills; the human hours are derived in [skill-acquisition human learning time](../skill-acquisition-human-time.md). The human target is Python HumanEval only. AI training spans other languages, infilling and long contexts; the row does not price acquisition of all those capabilities by a human. The two starting Llama 2 models already solve some Python problems; counting a full beginner programming course again would overstate the marginal transition.

## agen-codexfer-codellama7b

HumanEval greedy pass@1 improves 12.2% → 33.5%. The corroborating 3-shot MBPP score improves 20.8% → 41.4%, but MBPP is not used to calibrate hours. The human endpoint runs from elementary Python at the stated starting score to more robust composed-function solving.

## agen-codexfer-codellama34b

HumanEval greedy pass@1 improves 22.6% → 48.8%; MBPP 33.8% → 55.0%. The human endpoint runs from common Python list/string operations at the stated starting score to wider algorithm patterns and robust multi-step specification handling. Neither score is labeled a novice-to-junior employment transition.
