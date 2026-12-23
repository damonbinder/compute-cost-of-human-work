# Remaining GPQA source-table records

This note reconstructs GPQA Diamond keys from the Epoch output-length table. Of the 21 keys reconstructed here, only o1 at high effort clears the `below` floor set out below; the tokenizer and model evidence covers all 21 configurations.

## Human baseline

The baseline is the **second expert validator**: a contractor holding or pursuing a PhD in the question's own scientific domain, hired by the [original GPQA paper](https://arxiv.org/abs/2311.12022) (§2.1, §2.3, §3.1, Appendix A.5.2) to answer the revised question after the writer acted on the first expert's feedback. Experts may use Google provided they declare it, must write an explanation, and after seeing the correct answer must give feedback and suggest revisions; on Diamond they reported sufficient expertise on 97.0% of validations. The revised question is the text the AI is scored on, so this expert is doing the AI's task, plus the explanation and feedback work.

From the [Diamond CSV](https://openaipublic.blob.core.windows.net/simple-evals/gpqa_diamond.csv), `Validator Answered Correctly_EV_2` gives **161/198 = 81.3131%**, reproducing the paper's Table 2 Diamond figure of 81.3%, and `Self-reported time (minutes)_EV_2` over the same 198 attempts gives a mean of **1,560.909090909091 seconds** (26.02 minutes; median 1,200 seconds; range 2 to 360 minutes; 48 reports under 15 minutes, which are kept). No filter on correctness or speed. The times are self-reported and cover explanation and feedback as well as answering, so they bound time-to-answer from above. 32 distinct people supplied the 198 second validations, and the same 198 observations are reused across every model row rather than being independent human samples per row.

Diamond admits a question only when the first expert validator answered it correctly, so `Validator Answered Correctly_EV_1` is 1 on all 198 records and the pooled two-expert figure of 359/396 = 90.66% measures the selection rule. The second expert's 81.31% is the only expert number the selection does not force, and the paper (§3.2) places true expert accuracy on Diamond between the unselected extended-set 64.8% and this 81.3%.

Labelling follows `../COLUMNS.md`. The expert is 56.31 points above the 25% chance floor, so half of that puts the `below` floor at **53.16%**; rows under it are withheld from the dataset. `far_above` would require the AI more than 112.6 points above chance and is unreachable on a four-choice benchmark. Above the floor, a score within five percentage points of 81.31% is `match` (76.31-86.31%), below that band `below`, above it `above`.

## Compute recipe

The [original Epoch table](https://epoch.ai/data-insights/output-length) supplies mean output tokens, including reasoning tokens, and mean accuracy. It supplies no native prompts, input/cache decomposition or failed-call usage. We use the [author's evaluator](https://gist.github.com/tadamcz/a61515465e34a3c66f3a78673502bc3f), all 198 actual questions and four answer choices, plus 12 assumed chat-wrapper positions. The gist revision used is `69ce610eab3ffc263ade42676e29c478087dd658`. It supports a prompt reconstruction, not proof of the exact prompt served in each historical run. Answer order is fixed only to count input tokens; reordering the four choices has a negligible effect on length.

The central workload is reconstructed mean input plus reported mean output, multiplied by the model's shared FLOPs-per-token coefficient. Output reasoning is already included. There is no benchmark-size or repeated-epoch multiplier: this work unit is one normalized question, and the source does not establish an attempt count. No unlogged retries or helper calls are invented. Full fresh input is assumed because native cache data are absent; cached-context attention, if present, is not separately measured. All points therefore use `derived_assumed_inputs`, even when the model size is reported. The coefficient's usual context-dependent attention omission also applies; `compute_flops` carries that term separately (`research/attention-correction.md`).

The calculator's JSON output holds all 198 input counts per configuration, the exact source row, arithmetic, source hashes, and two scenarios: ±20 wrapper positions and ±50% reconstructed input. These scenarios are sensitivity checks, not confidence intervals. For the closed OpenAI models, the shared parameter priors are estimated and scale the whole point proportionally.

## Tokenizers and model evidence

Original immutable repositories provide DeepSeek LLM, Qwen 1.5, Yi, Phi-3, Mistral v0.1/v0.3, Mixtral v0.1, NeMo and Ministral 8B tokenizers. The published 8B Ministral vocabulary is an explicit same-release-family proxy for the closed 3B model. The unresolved `open-mistral-7b` API alias uses the original v0.1 vocabulary as a family proxy; its model date stays blank.

Meta's model cards are original evidence for Llama identities, sizes and release dates. Their tokenizer downloads require access, so the reconstruction uses public NousResearch mirrors for Llama 2, Llama 3 and Llama 3.1.

The [Gemma 2 paper](https://arxiv.org/html/2408.00118v1), section 3.1, explicitly shares the Gemma 1 tokenizer. We use Google's public `gemma_pytorch` SentencePiece file at commit `33b652c465537c6158f9a472ea5700e5e770ad3f`. Table 2 reports 917,962,752 embedding plus 8,324,201,984 other parameters, matching the shared 9,242,164,736 count. This is a supported vocabulary identity, not an unrelated tokenizer proxy.

OpenAI's [tiktoken model mapping](https://github.com/openai/tiktoken/blob/0.14.0/tiktoken/model.py) maps GPT-3.5/GPT-4 to cl100k_base and o1 to o200k_base. Reconstruction uses the original BPE files and regex definitions offline. GPT-3.5's 7B conditional estimate comes from the [original output-rank experiment](https://arxiv.org/html/2403.09539v2#S4), with the same estimate transferred to 1106. The experiment does not disclose routing or layer depth. GPT-4-0613 and o1 use their shared assumed architecture priors, not reported sizes; the model CSV links their derivations. These rows do not infer parameters from scores or price.

The original DeepSeek card supplies 67B; original Meta cards supply dense Llama 2 70B and Llama 3/3.1 8B; original Yi cards/configs supply both 34B revisions; Microsoft's card supplies dense Phi-3-medium 14B. Mistral's [Ministraux release](https://mistral.ai/news/ministraux/) identifies 3B and 8B and public availability on October 16, 2024. Release dates come from the model records rather than the source table's dates, which differ notably for GPT-3.5-0125, Gemma 2, Mistral v0.3, Yi-34B and Phi-3.

## Qwen models

The original [Qwen1.5-32B announcement](https://qwenlm.github.io/blog/qwen1.5-32b/) is dated **2024-04-02** and announces both the base and chat weights, one day before Epoch's table date. The [Qwen1.5 announcement](https://qwenlm.github.io/blog/qwen1.5/) establishes **2024-02-04** availability for 72B. The Qwen1.5 page has since added later sizes; its conclusion still describes the original six sizes including 72B, so its updated size list does not backdate 32B.

Both are dense transformer decoders. Original configs give 32B: 64 layers, hidden width 5,120, FFN width 27,392, 40 query heads and 8 KV heads; 72B: 80 layers, hidden width 8,192, FFN width 24,576, 64 query/KV heads. Both use vocabulary 152,064 with untied embeddings. Their shared coefficients use the rounded published **32B** and **72B** counts, or **64B** and **144B FLOPs/token**. A direct tensor-dimension check, including QKV biases, RMS norms and embeddings/output head, gives 32,512,218,112 and 72,287,920,128 parameters. Using those exact totals instead changes compute by 1.60% and 0.40%. Tokenizers downloaded from the two original immutable repositories are byte-identical.

## Reproduction

Use Python 3.10 or later with `tokenizers`, `sentencepiece` and `tiktoken` installed. The output JSON records the library versions. No network, inference service, API key or special working directory is needed.

```sh
python research/epoch-source-gaps-2/recompute.py SOURCE_DIRECTORY --selection research/epoch-source-gaps-2/selection.json --models models.csv --output NEW_JSON
```

The output must be new and outside the source directory. `research/epoch-source-gaps-2/source-manifest.json` lists the source files' hashes and original locators.

## reas-epoch-gpqa-o1high

Original table key: `o1-2024-12-17_high` × `GPQA diamond`. AI score **76.767677%**, classified **match** against the 81.31% expert baseline. Mean input **265.626262626**, reported output **6357.838383838**, total **6623.464646465** text tokens; coefficient **100000000000** gives **6.62346464646e+14 FLOPs**. Official tokenizer family mapping; high reasoning effort. Shared active-size prior is estimated, not provider-reported. Changing the input estimate by ±50% changes total FLOPs by ±2.01%; ±20 wrapper positions changes it by ±0.30%.

