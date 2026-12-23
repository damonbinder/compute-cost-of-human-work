# Task input size: Epoch question-benchmark rows

*Created 2026-11-25 14:40.*

`input_bits` counts the text the model was sent, at one bit per character. These 109 rows are Epoch AI's runs on SimpleQA Verified, GPQA Diamond, MATH Level 5 and the OTIS Mock AIME 2024–2025. Each is one prompt in and one answer out, with no tools, so every row is `fixed`. `epoch_qa_input.py` produces every number below, including per-question counts.

## What the solver is sent

Every sample in every public log holds exactly one user message and no system or tool message. The user message is Epoch's template with the question substituted in. SimpleQA has no template, so the prompt is the bare question.

| Benchmark | Template characters outside the question | Mean question characters | Mean prompt characters | Questions |
|---|---:|---:|---:|---:|
| SimpleQA Verified | 0 | 97.831 | 97.831 | 1000 |
| GPQA Diamond | 235 | 606.662 | 841.662 | 198 |
| MATH Level 5 | 372 | 248.407 | 620.407 | 1324 |
| OTIS Mock AIME | 208 | 383.933 | 591.933 | 45 |

GPQA's 235 fixed characters are the 216-character instruction ending in `Think step by step before answering.`, its two newlines, the two newlines before the choices, four `A) ` labels and three newlines between choices. The question and the four answer texts fill the rest. Choice order is reshuffled each epoch, which changes no character count. The OTIS template is 107 characters before the problem and 101 after it. The MATH template is 180 before and 192 after.

Not counted: the scorer's grader-model calls on SimpleQA and OTIS (Gemini 2.0 Flash reading the answer), which the solver never sees; assistant messages, including reasoning; and any provider-side chat wrapper. The three OTIS problems that come with a figure carry its Asymptote or TikZ code in the text and no image.

## Logged rows: counted from the run logs

The 24 rows whose `source_record` names a public `.eval` log on Epoch's staging bucket are read in full. All 17,320 sample members of those 24 logs were range-read in memory. The row value is the mean prompt length over the run's completed samples, the same denominator its `tokens` divide by. Each epoch of a question carries its own copy of the same prompt, so a question counts once per completed attempt. Completed samples (scored, no error) match each header's `completed_samples` in every run.

Two checks support the counts. In the eight GPQA runs that use the `ANSWER: $LETTER` template, rebuilding each prompt from the sample's own question and choices with the gist template reproduces the logged message character for character in all 7,722 samples. The Sonnet 4.6 and GPT-5.4 runs postdate Epoch's 2026-02-20 change to `ANSWER: LETTER`, and every one of their 198 questions is exactly one character shorter. The GPQA question and answer texts in the logs also match [OpenAI's public `gpqa_diamond.csv`](https://openaipublic.blob.core.windows.net/simple-evals/gpqa_diamond.csv) in length for all 198 questions.

## Historical rows: counted from the task files

The other 85 rows take their outputs from Epoch's [output-length data](https://epoch.ai/data-insights/output-length). Each matches one run in Epoch's [benchmark index](https://epoch.ai/data/benchmark_data.zip) on model version and score, except `reas-epoch-gpqa-sonnet37-64k` and `reas-epoch-gpqa-grok3mini`, which match none. None of those logs can be read: the index's `production-public` URLs return AccessDenied, the MATH Level 5 ones sit on a `production-private` bucket, and the log viewer is behind a human-verification page.

Epoch published its implementations as gists in February 2025: [GPQA](https://gist.github.com/tadamcz/a61515465e34a3c66f3a78673502bc3f), [MATH](https://gist.github.com/tadamcz/e639d7df0663a9c2e15ac7f97275b01b) and [OTIS](https://gist.github.com/tadamcz/faf4681e154be2e4c8a6579d67aca7d3). Each sends a single user message built from a template, with no system message. The GPQA gist's first revision (2025-02-03) carries the same template as its current one, and the public GPQA and OTIS logs from December 2025 onward use exactly the gist templates. The prompt for these rows is the gist template filled with each question, averaged with equal weight over the full question set, as the output means are:

- GPQA: the 198 questions with their choices, as the public logs carry them, which is 841.662 characters.
- MATH Level 5: the 1,324 Level 5 test problems from [EleutherAI's hendrycks_math](https://huggingface.co/datasets/EleutherAI/hendrycks_math) Parquets. The gist loads a mirror that is no longer public. All 1,324 problems appear verbatim in the public [qwedsacf/competition_math](https://huggingface.co/datasets/qwedsacf/competition_math) copy. With the template this is 620.407 characters.
- OTIS: the 45 problems as the public logs carry them. The dataset `EpochAI/otis-mock-aime-24-25` was last modified 2025-02-24, before any of these runs. With the template this is 591.933 characters.

These rows are `counted_from_task_files`. The prompt each historical run sent is Epoch's published implementation, not an observation of that run.

## Per-row values

| Row | Input (characters = bits) | Evidence | Questions included |
|---|---:|---|---|
| lang-epoch-simpleqa-gemini31pro | 97.831 | exact | 1000 completed samples of 1000 questions |
| lang-epoch-simpleqa-gpt54xhigh | 97.892 | exact | 997 completed samples of 1000 questions |
| lang-epoch-simpleqa-opus46-32k | 97.865 | exact | 996 completed samples of 1000 questions |
| lang-epoch-simpleqa-qwen3thinking | 97.854 | exact | 998 completed samples of 1000 questions |
| reas-epoch-gpqa-dsv32 | 841.838 | exact | 1578 completed samples of 198 questions |
| reas-epoch-gpqa-gemini31pro | 842.882 | exact | 1540 completed samples of 198 questions |
| reas-epoch-gpqa-glm47 | 842.157 | exact | 394 completed samples of 198 questions |
| reas-epoch-gpqa-glm5 | 841.335 | exact | 197 completed samples of 198 questions |
| reas-epoch-gpqa-gpt54xhigh | 838.837 | exact | 1541 completed samples of 198 questions |
| reas-epoch-gpqa-gptoss120b | 841.662 | exact | 396 completed samples of 198 questions |
| reas-epoch-gpqa-opus46-32k | 841.662 | exact | 1584 completed samples of 198 questions |
| reas-epoch-gpqa-opus46-64k | 841.248 | exact | 1582 completed samples of 198 questions |
| reas-epoch-gpqa-qwen3thinking | 841.662 | exact | 396 completed samples of 198 questions |
| reas-epoch-gpqa-sonnet46-32k | 840.662 | exact | 1584 completed samples of 198 questions |
| reas-epoch-otis-dsv32 | 592.079 | exact | 356 completed samples of 45 questions |
| reas-epoch-otis-gemini31pro | 552.896 | exact | 337 completed samples of 45 questions |
| reas-epoch-otis-glm47 | 593.644 | exact | 87 completed samples of 45 questions |
| reas-epoch-otis-glm5 | 596.395 | exact | 43 completed samples of 45 questions |
| reas-epoch-otis-gpt54xhigh | 563.511 | exact | 317 completed samples of 45 questions |
| reas-epoch-otis-gptoss120b | 591.933 | exact | 90 completed samples of 45 questions |
| reas-epoch-otis-opus46-32k | 591.933 | exact | 360 completed samples of 45 questions |
| reas-epoch-otis-opus46-64k | 591.933 | exact | 360 completed samples of 45 questions |
| reas-epoch-otis-qwen3thinking | 591.933 | exact | 45 completed samples of 45 questions |
| reas-epoch-otis-sonnet46-32k | 588.342 | exact | 357 completed samples of 45 questions |
| 22 historical GPQA rows | 841.662 | counted_from_task_files | all 198 questions, equal weight |
| 46 historical MATH Level 5 rows | 620.407 | counted_from_task_files | all 1324 questions, equal weight |
| 17 historical OTIS rows | 591.933 | counted_from_task_files | all 45 questions, equal weight |

The historical GPQA rows are gemini15pro2, gemini20flash, gemini20pro, gpt41, gpt41mini, gpt45, grok2, grok3, grok3mini, llama4-maverick, o1mini, o3high, o3mini, o4mini, phi4, qwenmax25, qwq32b, sonnet35-0620, sonnet35-1022, sonnet37, sonnet37-64k and v3-0324. The historical OTIS rows are gemini20flash, gpt41, gpt41mini, gpt41nano, gpt45, grok3, grok3mini, o1med, o1mini, o1prev, o3high, o3mini, o4mini, r1, r1distill70b, sonnet37-64k and v3-0324. Every remaining `reas-epoch-mathl5-*` row in the set is a historical MATH row.
