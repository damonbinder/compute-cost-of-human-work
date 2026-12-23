# Task input size: single-prompt text rows

*Created 2026-11-25 14:40.*

`input_bits` counts the text the model was sent, at one bit per character: system prompt, instructions, few-shot examples, and the question or passage, each counted once. Chat role markers and special tokens (BOS, EOS, `<|im_start|>`, a provider's message framing) are not characters of the text and are left out, as are the model's output and any re-presentation of text it has already read. Every row here is one prompt, so `input_type` is `fixed` throughout. Each row averages over the same question set as its `tokens`. `single_prompt_input.py` produces every number below. It reads public files in memory at pinned revisions, and local copies of run files where the note says so.

Three evidence levels are used. `exact` means the logged prompt text was counted. `counted_from_task_files` means the prompt was rebuilt from public task files and a documented prompt format. `bounded` means the format is undocumented, so `input_bits_low` holds the question text alone and `input_bits` is blank.

## Cost-of-Pass

Each run record keeps the prompt it sent ([CostOfPass/benchmark](https://huggingface.co/datasets/CostOfPass/benchmark)). The client sends it as the only user message, with no system prompt ([litellm.py](https://github.com/mhamzaerol/Cost-of-Pass/blob/main/cost_of_pass/models/litellm.py)). The prompt is a fixed instruction block (answer-tag format and answer conventions) and then the question between `'''` fences. The script averages the character count of all 1,024 logged prompts of each row (128 questions × 8 runs), from local copies of the run records. Every model received identical text. As a cross-check, the records' native prompt-token counts give 3.0 to 4.3 characters per token, depending on the tokenizer.

## Natural Plan

The repository's `calendar_scheduling.json` ([at ca76db3](https://github.com/google-deepmind/natural-plan/blob/ca76db336072ff8931db43bc1ca8d381038cf073/data/calendar_scheduling.json)) stores the five-shot prompt (`prompt_5shot`) that produced each released Gemini 1.5 Pro prediction. The figure is the mean length of all 1,000 prompts. They range from 3,346 to 7,091 characters, because the five examples are task-specific, with one shared prefix per complexity cell.

## SQuAD

BERT reads the question and its paragraph, plus special positions and padding. The figure is question plus paragraph over all 10,570 [dev-v1.1](https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json) questions: 60.0 + 779.0 = 839.0 characters. Paragraphs longer than one 384-position window are read in overlapping windows, and the overlap is rereading, so it is not counted. No question exceeds the 64-wordpiece question cap. The ensemble row reads the same text seven times and gets the same figure. The count is of the raw text; the uncased model sees it lowercased and accent-stripped.

## Internalize CoT

The loader formats each input as `' {src} ' + EOS` ([src/data.py at c2e3891](https://github.com/da03/Internalize_CoT_Step_by_Step/blob/c2e3891d8d577beeaff03fa3b076d1e4db96cfe8/src/data.py)), where `src` is the two numbers written as space-separated reversed digits, for example `7 6 9 2 * 1 6 3 6`. All 1,000 inputs in each `test_bigbench.txt` have the same length, 4n + 3 characters for n-digit operands, plus one EOS token that is not counted.

## Minerva

Appendix D.2, Listing 2 of [Lewkowycz et al. (2022)](https://arxiv.org/abs/2206.14858v2) prints the fixed four-shot MATH prompt. It is reconstructed from the paper text exactly as the [minerva note](../minerva/minerva.md) does, giving 1,800 characters ending in `Problem:\n`. The script appends each of the 5,000 MATH test problems and `\n\nSolution:\n`. The mean is 2,003.1 characters. The prompt is the only documented source; PDF line breaks may differ slightly from the original string. Section 2.3 truncates inputs from the left at 1,024 tokens. Under the digit-split cl100k proxy, 51 of 5,000 prompts exceed that, and truncating them lowers the mean to 1,997.2 (0.3%). PaLM's own tokenizer is unreleased, so the CSV keeps the untruncated figure. The majority-of-256 row reads the same prompt once and gets the same figure.

## Qwen GSM8K

The evaluator ([eval_instruct.py at bf15b2d](https://github.com/DrEternity/gsm8k-post-training/blob/bf15b2dbbd2f493b65c855e41180082f7acfa353/scripts/eval_instruct.py)) sends a 100-character system prompt and the question as the user message through the Qwen chat template. Over the 1,319 [GSM8K test](https://github.com/openai/grade-school-math/blob/master/grade_school_math/data/test.jsonl) questions this is 100 + 239.9 = 339.9 characters. The template's role markers, 80 characters as rendered text, are not counted. The script reads local copies of both files.

## LRM Token Economy

The query script wraps each task as `Please answer the following question: {question}\nAnswer:` in one user message, with no system prompt in these configurations ([repository at 11c9a66](https://github.com/cpldcpu/LRMTokenEconomy/tree/11c9a66fb6c8745f765a176c3e2651e235c759b9)). That is 62 characters for `How much is 1+1?` and 306 for the bridge-and-torch question. The script reads the repository's `tasks.json` and query script.

## Strawberry

The notebook sends `How many times does the letter r appear in strawberry`, 53 characters, as a single user message with no system prompt ([llm_count_letters.ipynb at 9038b39](https://github.com/minimaxir/llm-blueberry/blob/9038b39cdb58772e3be0a1327e1314c902a47620/llm_count_letters.ipynb), cells 3–7). The exported native prompt counts are 10 to 18 tokens for the Claude, GPT-5 and Gemini rows, which is consistent with this text plus framing. Those seven rows take 53. The gpt-oss rows report about 78 prompt tokens and Kimi K2 about 28, varying between calls. The serving stack therefore added text that the notebook did not send: gpt-oss's chat template inserts a default system message, and the Kimi K2 providers evidently add one too. That text is not recorded, so these three rows are `bounded` with 53 as the low.

## BIG-bench known unknowns

The PaLM score file is a five-shot result from BIG-bench's own `JsonTask` path ([json_task.py at 092b196](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/api/json_task.py)). Each item is formatted as `\nQ: {question}\n  choice: …\n  choice: …\nA: `, the five shots are other items with their correct answer appended, and the separator is `\n`. The [task](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/benchmark_tasks/known_unknowns/task.json) sets no prefix overrides. Shot selection uses `numpy.random.RandomState(42)` by default, and the script replicates that draw, giving 692.4 characters over the 46 items. Uniform shot selection would give an expected 680.6. The seed-42 figure assumes Google ran the default seed. The two answer strings scored for likelihood already appear in the prompt as choices, so they are not counted again.

## USMLE

Nori et al. ([2023](https://arxiv.org/abs/2303.13375)), Appendix C, give the GPT-4 chat template: the system message `You are a helpful assistant that answers multiple choice questions about medical knowledge.`, a user message `**Question:** {question} {answer_choices}`, and an assistant prefill `**Answer:**(`. Zero-shot leaves the few-shot slot empty. Appendix A names the [Step 1 sample PDF](https://www.usmle.org/sites/default/files/2021-10/Step_1_Sample_Items.pdf). That URL now serves a 2026 booklet, so the script reads the [Wayback capture of 16 May 2023](https://web.archive.org/web/20230516103113id_/https://www.usmle.org/sites/default/files/2021-10/Step_1_Sample_Items.pdf). That capture is the booklet "updated June 2022", the only version served between June 2022 and January 2024, which covers the March 2023 paper. All 119 items are counted, because Nori et al. keep the items that reference images (13% across the three sample exams) and send them without the images. Each item's stem and options average 755.8 characters with whitespace normalized, and the template adds 117, for 872.8. The laboratory-values tables in the booklet are not part of any item and are not counted.

## MMLU

Both rows are five-shot, but neither source documents the prompt. The [GPT-4 report](https://arxiv.org/abs/2303.08774), Table 2, gives only "5-shot", and Meta's [evaluation details](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/eval_details.md) describe the instruct model's five-shot run without the template. Meta's per-prompt evaluation files are gated behind a Hugging Face login and were not read. `input_bits_low` is therefore each question and its four options alone, without labels or separators, over the 14,042 test questions of [cais/mmlu at c30699e](https://huggingface.co/datasets/cais/mmlu/tree/c30699e8356da336a370243923dbaf21066bb9fe/all). The GPT-4 row is question-weighted, 442.1 characters. The Llama row is subject-macro-averaged like its reported score, 364.9. The five demonstrations certainly reached the model, so the true input is several times larger.

## TriviaQA

Meta's [evaluation details](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/eval_details.md) give five shots on the Wiki validation set, but not the wrapper or how the demonstrations were chosen. `input_bits_low` is the question text alone, 80.1 characters over the 7,993 validation questions of the [pinned mirror](https://huggingface.co/datasets/mandarjoshi/trivia_qa/tree/0f7faf33a3908546c6fd5b73a660e0f8ff173c2f/rc.wikipedia.nocontext).

## SWAA

The 56 rows cover seven SWAA tasks (alert triage 1 and 10, arithmetic 1 and 10, config-file and image-file selection, request routing 10) across eight models. METR has not published the SWAA question texts or the `metr_tasks_swaa` prompt. The [paper](https://arxiv.org/html/2503.14499v2#A1) shows two example questions from other families and describes a "simple prompting scaffold" with a few-shot prompt, and the run export gives only one combined token total per run. The rows are blank.

## GRE verbal

The GPT-4 report evaluated a purchased GRE test with unreleased few-shot examples, and the questions are not public. The existing compute estimate transfers question length from ETS's practice test, which is not the evaluated text. The row is blank.

## MBE

The two prompt templates are public in the [study repository](https://github.com/mjbommar/gpt4-passes-the-bar/tree/90997f740c7197f3f300b013e4345e2ad5621f96), but the 200 NCBE questions were purchased and are not released. The row is blank.

## VCT

The VCT question set is not public, and the paper's public examples are deliberately outside the evaluated set ([Götting et al. (2025)](https://arxiv.org/html/2504.16137v1), Appendix A8). No prompt format is published. The row is blank.

## Patient questions

Ayers et al. pasted each original question into a fresh ChatGPT session. The 195 questions were not released, and the published examples are edited summaries. The paper reports a mean of 180 words, but no character count. ChatGPT's own system prompt also reached the model and is not documented. The row is blank.

## Epoch GPQA

The four rows from Epoch's [output-length data](https://epoch.ai/data-insights/output-length) (DeepSeek-R1, DeepSeek-V3, R1-Distill-Llama-70B and o1 high) are the same benchmark and template as the historical GPQA rows in [epoch-qa.md](epoch-qa.md#historical-rows-counted-from-the-task-files). Each is a mean over the same 198 GPQA Diamond questions, and each has a matching run in Epoch's [benchmark index](https://epoch.ai/data/benchmark_data.zip) under the same model version. Those runs started between 27 January and 26 May 2025, and their logs sit on the production bucket that returns AccessDenied. Epoch's [GPQA gist](https://gist.github.com/tadamcz/a61515465e34a3c66f3a78673502bc3f) sends one user message, the instruction plus the question and four lettered choices, with no system message. Its first revision is dated 3 February 2025. The V3 run started on 27 January, a week before that revision, so for it the template is assumed. The script reads the shared figure from the `epoch_qa_input.py` output, 841.66 characters, and checks that all 22 historical GPQA rows there carry it.

## 16x Eval

The public export ([at b124402](https://github.com/paradite/eval-data/blob/b1244027edc2d745bc88f14f81e5683a7b31a438/model-eval-results/latest/evals-Clean_markdown__Medium_-2025-07-24.json)) keeps each run's `fullPrompt`. That is the 464-character task statement followed by three supplied files (the test script, a sample input and the expected output). For both Claude runs it is 2,475 characters, the same as for every other model in the export. The native count is 687 prompt tokens.

## HumanEval

The GPT-4o EvalPerf rows use EvalPlus's source-era OpenAI chat path ([at 886a88f](https://github.com/evalplus/evalplus/tree/886a88f43988e3ff3546b2361e67f938e1add769)). It sends the system message `You are a helpful assistant good at coding.` and a user message made of the self-contained-script instruction followed by the stripped HumanEval prompt in a Python fence. That gives 447, 366 and 802 characters for HumanEval/26, /59 and /119. The brief result filename carries no perf-instruct or CoT suffix, so the default instruction applies, as the [humaneval-functions note](../humaneval-functions/humaneval-functions.md) establishes. The 32 API choices share one request, and the prompt is counted once. The Qwen PartialOrderEval row uses the repository's `SYSTEM_MESSAGE` and `PROMPT_FORMAT` ([generate_python.py](https://github.com/nuprl/partialordereval/tree/b11c1837cc33846355a02d38dc07a62202f7a780)) around the identical HumanEval/119 prompt: 998 characters. All prompts come from the HumanEval+ v0.1.10 release, which matches the original HumanEval prompts byte for byte.

## News summaries

The text-davinci-002 newsletter rows use the paper's template ([Zhang et al. (2023)](https://arxiv.org/abs/2301.13848), Section 4), `Article: {article}\nSummarize the article in 25 words.\nSummary:`, around each of the 76 distinct articles in `pairwise_evaluation_results.json` ([at 4e87890](https://github.com/Tiiiger/benchmark_llm_summarization/tree/4e87890ed070c7db3dd5c1125adb5bde0ccd2eb1)). The mean is 4,369.7 characters. The whitespace between the template lines is reconstructed, which can move each prompt by a character or two.

## PEGASUS XSum

PEGASUS reads the article and nothing else. The 120 XSum articles of `task_id=1` in the Lai et al. release ([summaries_and_ratings.p at e4e147e](https://github.com/vivlai/post-editing-effectiveness-summarization/tree/e4e147ed9203f3bee90211a425cb044157a32ecf)) average 1,322.8 characters. The file is read with the symbolic pickle reader in `research/news-summarization/`, which never unpickles. No article exceeds the 512-position limit.

## GEC on PEET

GECToR reads the learner sentence, with a `$START` token that is not text. The rows use the same timed `_S` records the [gec-peet note](../gec-peet/gec-peet.md) uses (`use250=1`, 3–50 words; [PEET data](https://github.com/ankitvad/PEET_Scorer/tree/7d2330909212f0bdc0d29b2a1ccc4d120a6d7a21)). The 1,219 CoNLL-14 sentences average 115.2 characters and the 4,209 BEA-19 sentences 94.2. Later iterations reread the model's own output and are not counted.

## ChatGPT GEC

Wu et al. ([2023](https://arxiv.org/abs/2303.13648)) "query ChatGPT with this prompt for each test sample", the prompt being `Do grammatical error correction on all the following sentences I type in the conversation.` The instruction (90 characters) and the sentence (140, identical to PEET's `C14_17_S`) both reached the model, so 230 is the low. ChatGPT's own system prompt is undocumented, and so is whether the sentence went in the same message or a later turn. The row is `bounded`.

## DivEMT

mBART-50 reads the English source sentence between a language tag and EOS, both tokens. The 413 items left after the 17-item timing exclusion ([GroNLP/divemt](https://huggingface.co/datasets/GroNLP/divemt), Parquet conversion) are the same English sentences for all six target languages. They average 128.9 characters. The script checks the item set against the DivEMT study's pairing file.

## Microsoft Combo-6

All nine generators and the rerankers read the same Chinese source sentence. The source is counted once, and the candidates the rerankers score are the system's own outputs. The 1,000 originally Chinese sentences of newstest2017 ([release](https://github.com/MicrosoftTranslator/Translator-HumanParityData/tree/52e67aefc6a703d589cbe468f4935ac350d264fa); the selection the [microsoft-translation note](../microsoft-translation/microsoft-translation.md) uses) average 44.5 characters. Each Chinese character counts as one character, as the conversion rule states.

## NLLB chat

The WMT2024 baseline is sentence-level with no conversation context. The 389 rated English-source turns ([results repository](https://github.com/WMT-Chat-task/chat-task-2024-results/tree/394632f24291d1edcad035636b922c3e3d4dfb01), as selected in the [nllb note](../nllb/nllb.md)) average 65.5 characters.

## RULER

The [ruler note](../ruler/ruler.md) reconstructs all 500 prompts per setting from the historical generator and the Llama 3.1 wrapper printed in Appendix D, Table 6. The count keeps the instruction, the repeated filler (150 or 5,450 passages), the needle sentence, the question and the assistant prefill (`The special magic number for … mentioned in the provided text is`). It strips the header tokens. Only the key and the seven-digit value vary between prompts. The means are 13,860.0 characters at 4K and 490,860.4 at 128K.

## Name cloze

The released script ([openai_predict_name_cloze.py at ef7b1a6](https://github.com/bamman-group/gpt4-books/tree/ef7b1a6c2c0810527a21024a01138ff7f323f11f)) sends one user message, a 492-character instruction with two examples around the passage, and no system message. Over the 9,057 released passages in the 91 public-domain books the mean is 712.4 characters.

## DeepSeek-Prover-V2

Each of the 32 samples is an independent whole-proof generation from the same prompt. Lean checks the proofs afterwards and returns nothing to the model, so this is a single prompt read once. The prompt is the README's CoT template ([at e598a57](https://github.com/deepseek-ai/DeepSeek-Prover-V2/tree/e598a57ea3284997d4a2a168a069fdd5064afbc8)), 337 characters, around the Lean statement with `sorry`. The statement comes from the released V2 proof file for 217 test theorems and from the V1.5 MiniF2F file for the other 27, as in the [prover note](../deepseek-prover-v2/deepseek-prover-v2.md). V2 adopted the Kimina corrections and made one further test correction, so some of those 27 may differ slightly from what V2 was sent; they are the same theorems, not stand-ins. The mean over 244 theorems is 759.0 characters.

## ASAP essay

R2BERT reads the essay alone. The ASAP Prompt 2 essays are distributed through Kaggle behind a login and were not read. The row is blank.

## Contract review

The procurement contracts and checklists were not published. The row is blank.

## Needle in a haystack

Meta's needle prompts and haystack texts are not released, and the existing row uses Kamradt's classic task as a stand-in. The row is blank.

## Codeforces

The early o3 in [El-Kishky et al. (2025)](https://arxiv.org/html/2502.06807v1) "writes and executes code to validate its solutions against public test cases" and refines its approach from the results. The row's work unit is also 1,162 sampled candidates with learned ranking. That is a tool loop, not a single prompt, so the row is blank.

## Per-row values

Characters equal bits throughout.

| Point | Questions | Characters | Low bound | Evidence |
|---|---:|---:|---:|---|
| lang-bbq-sonnet35 | 1024 | 579.6 | — | exact |
| lang-bbq-gpt4o | 1024 | 579.6 | — | exact |
| lang-bbq-gpt4omini | 1024 | 579.6 | — | exact |
| lang-bbq-o1 | 1024 | 579.6 | — | exact |
| lang-bbq-o1mini | 1024 | 579.6 | — | exact |
| lang-bbq-o3mini | 1024 | 579.6 | — | exact |
| lang-bbq-r1 | 1024 | 579.6 | — | exact |
| lang-bbq-llama33-70b | 1024 | 579.6 | — | exact |
| lang-bbq-llama31-405b | 1024 | 579.6 | — | exact |
| reas-gsm8k-cop-sonnet35 | 1024 | 599.5 | — | exact |
| reas-gsm8k-cop-gpt4o | 1024 | 599.5 | — | exact |
| reas-gsm8k-cop-gpt4omini | 1024 | 599.5 | — | exact |
| reas-gsm8k-cop-o1 | 1024 | 599.5 | — | exact |
| reas-gsm8k-cop-o1mini | 1024 | 599.5 | — | exact |
| reas-gsm8k-cop-o3mini | 1024 | 599.5 | — | exact |
| reas-gsm8k-cop-r1 | 1024 | 599.5 | — | exact |
| reas-gsm8k-cop-llama33-70b | 1024 | 599.5 | — | exact |
| reas-gsm8k-cop-llama31-405b | 1024 | 599.5 | — | exact |
| reas-gsm8k-cop-llama31-8b | 1024 | 599.5 | — | exact |
| extr-2digitadd-sonnet35 | 1024 | 367.8 | — | exact |
| extr-2digitadd-gpt4o | 1024 | 367.8 | — | exact |
| extr-2digitadd-gpt4omini | 1024 | 367.8 | — | exact |
| extr-2digitadd-o1 | 1024 | 367.8 | — | exact |
| extr-2digitadd-o1mini | 1024 | 367.8 | — | exact |
| extr-2digitadd-o3mini | 1024 | 367.8 | — | exact |
| extr-2digitadd-r1 | 1024 | 367.8 | — | exact |
| extr-2digitadd-llama33-70b | 1024 | 367.8 | — | exact |
| extr-2digitadd-llama31-405b | 1024 | 367.8 | — | exact |
| extr-2digitadd-llama31-8b | 1024 | 367.8 | — | exact |
| reas-work-calendar-naturalplan-gemini15pro-5shot | 1000 | 5158.5 | — | counted_from_task_files |
| lang-rc-squad-bert-base | 10570 | 839.0 | — | counted_from_task_files |
| lang-rc-squad-bert-large-single | 10570 | 839.0 | — | counted_from_task_files |
| lang-rc-squad-bert | 10570 | 839.0 | — | counted_from_task_files |
| reas-implicit-cot-mult4 | 1000 | 19 | — | counted_from_task_files |
| reas-implicit-cot-mult5 | 1000 | 23 | — | counted_from_task_files |
| reas-implicit-cot-mult7 | 1000 | 31 | — | counted_from_task_files |
| reas-implicit-cot-mult9 | 1000 | 39 | — | counted_from_task_files |
| reas-implicit-cot-mult11 | 1000 | 47 | — | counted_from_task_files |
| reas-math-minerva62b-greedy | 5000 | 2003.1 | — | counted_from_task_files |
| reas-math-minerva62b-majority256 | 5000 | 2003.1 | — | counted_from_task_files |
| reas-gsm8k-qwen25math15b-batched | 1319 | 339.9 | — | counted_from_task_files |
| short-one-plus-one-gpt-5 | 1 | 62 | — | counted_from_task_files |
| short-one-plus-one-o3-mini-high | 1 | 62 | — | counted_from_task_files |
| short-bridge-torch-easy-10m-gpt-5 | 1 | 306 | — | counted_from_task_files |
| short-bridge-torch-easy-10m-o3-mini-high | 1 | 306 | — | counted_from_task_files |
| reas-strawberry-opus41 | 1 | 53 | — | counted_from_task_files |
| reas-strawberry-sonnet4 | 1 | 53 | — | counted_from_task_files |
| reas-strawberry-gpt5-chat | 1 | 53 | — | counted_from_task_files |
| reas-strawberry-gpt5-mini | 1 | 53 | — | counted_from_task_files |
| reas-strawberry-gpt5-nano | 1 | 53 | — | counted_from_task_files |
| reas-strawberry-gemini25-flash | 1 | 53 | — | counted_from_task_files |
| reas-strawberry-gemini25-pro | 1 | 53 | — | counted_from_task_files |
| reas-strawberry-kimi-k2 | 1 | — | 53 | bounded |
| reas-strawberry-gpt-oss120b | 1 | — | 53 | bounded |
| reas-strawberry-gpt-oss20b | 1 | — | 53 | bounded |
| lang-bigbench-parity-palm | 46 | 692.4 | — | counted_from_task_files |
| lang-exam-usmle-gpt4 | 119 | 872.8 | — | counted_from_task_files |
| lang-exam-mmlu-gpt4 | 14042 | — | 442.1 | bounded |
| lang-mmlu-parity-expert | 14042 | — | 364.9 | bounded |
| lang-trivia-question-llm | 7993 | — | 80.1 | bounded |
| lang-exam-gre-verbal-gpt4 | — | — | — | — |
| lang-exam-mbe-gpt4 | — | — | — | — |
| sci-virology-vct-o3 | — | — | — | — |
| lang-patient-message-chatgpt2022 | — | — | — | — |
| agen-metr3-swaa-alert1-* (8 rows) | — | — | — | — |
| agen-metr3-swaa-alert10-* (8 rows) | — | — | — | — |
| agen-metr3-swaa-arith1-* (8 rows) | — | — | — | — |
| agen-metr3-swaa-arith10-* (8 rows) | — | — | — | — |
| agen-metr3-swaa-findconfig-* (8 rows) | — | — | — | — |
| agen-metr3-swaa-findimage-* (8 rows) | — | — | — | — |
| agen-metr3-swaa-route10-* (8 rows) | — | — | — | — |
| reas-epoch-gpqa-r1 | 198 | 841.7 | — | counted_from_task_files |
| reas-epoch-gpqa-v3 | 198 | 841.7 | — | counted_from_task_files |
| reas-epoch-gpqa-r1distill70b | 198 | 841.7 | — | counted_from_task_files |
| reas-epoch-gpqa-o1high | 198 | 841.7 | — | counted_from_task_files |
| 16x-clean-markdown-sonnet4 | 1 | 2475 | — | exact |
| 16x-clean-markdown-opus4 | 1 | 2475 | — | exact |
| code-function-duplicate-filter-gpt4o | 1 | 447 | — | counted_from_task_files |
| code-function-prime-factor-gpt4o | 1 | 366 | — | counted_from_task_files |
| code-function-parentheses-gpt4o | 1 | 802 | — | counted_from_task_files |
| code-function-parentheses-qwen25coder7b | 1 | 998 | — | counted_from_task_files |
| writing-news-summary-textdavinci002 | 76 | 4369.7 | — | counted_from_task_files |
| lang-summarize-xsum-pegasus-humanstudy | 120 | 1322.8 | — | counted_from_task_files |
| writing-gec-peet-conll14 | 1219 | 115.2 | — | counted_from_task_files |
| writing-gec-peet-bea19 | 4209 | 94.2 | — | counted_from_task_files |
| writing-chatgpt-gec-conll14-17 | 1 | — | 230 | bounded |
| divemt-mbart50-en-ara | 413 | 128.9 | — | counted_from_task_files |
| divemt-mbart50-en-ita | 413 | 128.9 | — | counted_from_task_files |
| divemt-mbart50-en-nld | 413 | 128.9 | — | counted_from_task_files |
| divemt-mbart50-en-tur | 413 | 128.9 | — | counted_from_task_files |
| divemt-mbart50-en-ukr | 413 | 128.9 | — | counted_from_task_files |
| divemt-mbart50-en-vie | 413 | 128.9 | — | counted_from_task_files |
| lang-translate-zhen-microsoft-combo6 | 1000 | 44.5 | — | counted_from_task_files |
| lang-translate-chat-nllb33b-en-nl | 389 | 65.5 | — | counted_from_task_files |
| memo-ruler-passkey-4096-llama31-8b | 500 | 13860.0 | — | counted_from_task_files |
| memo-ruler-passkey-131072-llama31-8b | 500 | 490860.4 | — | counted_from_task_files |
| memo-book-name-cloze-gpt4 | 9057 | 712.4 | — | counted_from_task_files |
| reas-lean-minif2f-deepseekprov2-cot32 | 244 | 759.0 | — | counted_from_task_files |
| lang-essay-grade-bert | — | — | — | — |
| lang-work-contract-review-gpt4-1106 | — | — | — | — |
| memo-book-needle-llama-128k | — | — | — | — |
| reas-cf-o3 | — | — | — | — |
