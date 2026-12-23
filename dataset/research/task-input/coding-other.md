# Input bits: remaining coding rows

*Created 2026-11-25 17:20.*

This note covers the 119 coding rows not handled by another task-input note: ALE-Bench and Sakana's ALE-Agent, the Terminal-Bench 2.1 official board and the Artificial Analysis Terminal-Bench v2.1 and v4.0 boards, MirrorCode, AI Village, three Lyptus offensive-cybersecurity tasks, AlphaCode, MLE-bench (Operand), CUPS (Copilot) and Paper2Env. Text counts at 1 bit per character of the text sent to a model, each thing once. Model output is not counted: assistant text, reasoning, tool-call arguments, and compaction summaries the model wrote. Sixty-one rows are filled and 58 are blank. `research/task-input/coding_other_input.py` produces every number, reading the public files in memory.

## MirrorCode

Each run's full transcript is published as `messages.txt` in [epoch-research/MirrorCode-data](https://github.com/epoch-research/MirrorCode-data) (Git LFS, about 11 MB for the ten runs in scope). It is a plain-text rendering of the Inspect message list: one header per message (`=== SYSTEM ===`, `--- USER ---`, `--- ASSISTANT ---`, `--- TOOL (bash) ---`), then the message text. The message counts agree with the run records in `research/mirrorcode.md`. The script counts the following:

- the system message and the task prompt (the first user message), once each;
- every tool result (bash, text_editor, evaluate_testcases, submit), in full as rendered;
- the harness's budget notices (`[usage] Tokens used so far: …`);
- the fixed wrapper around each compaction summary (`[CONTEXT COMPACTION SUMMARY] … Please continue working on this task from where you left off.`), 179 characters each. The summary inside the wrapper is Opus's own text and is excluded.

The exporter's blank lines around each message are stripped. There were no other user messages, such as ReAct "please proceed" nudges. The agent reads the documentation, `cases.jsonl` and its own source files through tools, so all of that is inside the tool results. A tool result can echo a file the agent wrote itself, such as `cat` of its own code. That is environment output and counts, though much of its content is the model's own earlier output. Tool definitions are not in the export or in `info.json`, so they are left out. They are bash, text_editor, a custom evaluate_testcases and submit, at most a few thousand characters. The gotree Opus 4.5 row is the mean of its three episodes, as the row's compute is.

| Point | System | Prompt | Tool results | Wrappers and notices | Input characters |
|---|---:|---:|---:|---:|---:|
| agen-mirrorcode-gotree-py-opus46 | 159 | 2221 | 2327213 | 3034 | 2332627 |
| agen-mirrorcode-gotree-py-opus45, ep001 | 159 | 2221 | 439339 | 290 | 442009 |
| agen-mirrorcode-gotree-py-opus45, ep002 | 159 | 2221 | 400504 | 290 | 403174 |
| agen-mirrorcode-gotree-py-opus45, ep003 | 159 | 2221 | 902399 | 824 | 905603 |
| agen-mirrorcode-gotree-py-opus45, row (mean) | | | | | 583595.3 |
| agen-mirrorcode-cal-c-opus46 | 159 | 2102 | 273143 | 236 | 275640 |
| agen-mirrorcode-cal-py-opus46 | 159 | 2076 | 318604 | 236 | 321075 |
| agen-mirrorcode-cal-rust-opus46 | 159 | 2103 | 498270 | 415 | 500947 |
| agen-mirrorcode-choose-c-opus46 | 159 | 1946 | 165934 | 0 | 168039 |
| agen-mirrorcode-choose-py-opus46 | 159 | 1914 | 192705 | 179 | 194957 |
| agen-mirrorcode-choose-rust-opus46 | 159 | 1941 | 126766 | 0 | 128866 |

`input_evidence` is `exact`.

## ALE-Bench

At self-refine x1 the harness makes 15 independent calls with the same system and user prompt and picks the median-scoring sample (`research/ale-bench.md`). The local test results go to the selector, not to a model, so the input is one prompt, counted once, and `input_type` is `fixed`.

The prompt comes from [SakanaAI/ALE-Bench](https://github.com/SakanaAI/ALE-Bench) `src/ale_bench_eval/prompts/texts.py` and `builder.py` at commit `3da9b12`, the commit the configs are pinned to. The English cpp20 constants are unchanged since the first eval-script commit, `343c94bc17`. `scripts/run_eval.sh` fixes judge 202301, cpp20 and English, and `use_statement_image` defaults to False, so the prompt is text only. The system prompt is 205 characters. The user message is a consideration paragraph, the C++20 implementation paragraph with its library list, `[Problem statement]` with the time and memory limits from the problem's `data.json`, and `statement_en.md`. The statements are range-read from each problem zip of the [Hugging Face dataset](https://huggingface.co/datasets/SakanaAI/ALE-Bench) at revision `0f42617`, which is ungated.

| Problem | Statement | System + user prompt |
|---|---:|---:|
| ahc002 | 4508 | 5244 |
| ahc004 | 4810 | 5546 |
| ahc005 | 5847 | 6583 |
| ahc006 | 4461 | 5197 |
| ahc007 | 7104 | 7840 |
| ahc009 | 6622 | 7358 |
| ahc010 | 18995 | 19731 |
| ahc012 | 11083 | 11819 |
| ahc015 | 7301 | 8037 |
| ahc020 | 9678 | 10414 |
| ahc021 | 4556 | 5292 |
| toyota2023summer-final | 7473 | 8209 |
| ahc024 | 6062 | 6798 |
| ahc026 | 5552 | 6288 |
| ahc028 | 5899 | 6635 |
| ahc032 | 4673 | 5409 |
| ahc034 | 6164 | 6900 |
| ahc035 | 11945 | 12681 |
| ahc039 | 6440 | 7176 |
| ahc041 | 5281 | 6017 |
| ahc042 | 7277 | 8013 |
| ahc044 | 4593 | 5329 |
| ahc046 | 4728 | 5464 |

The rows are per-problem means over these 23 problems, so every one of the 48 leaderboard rows gets **7738.3 characters**, with `counted_from_task_files`. The configs differ only in model and API settings, not in prompt.

## ALE-Agent (AHC058)

Sakana publishes the submission log and call counts but no transcripts or prompts. The row is blank, and `input_type` is `variable`.

## Terminal-Bench 2.1 and Artificial Analysis boards

All 48 rows are blank, and `input_type` is `variable`. `research/terminal-bench-4/terminal-bench-4.md`, under "What Terminal-Bench 2.1 cannot do retroactively", records that the 2.1 submissions' `source_jobs` return 404 on the Harbor Hub, so the per-trial records are not public. Artificial Analysis's v2.1 and v4.0 boards publish only collection totals.

## AI Village

All seven rows are blank, and `input_type` is `variable`. The Village's [data card](https://huggingface.co/datasets/aidigestorg/ai-village) says the scaffold code and the exact-prompt logs are not public (`research/village-gpt5-first-site/gpt5-first-site.md`). The system prompt, memory and history framing that every call carries are therefore unknown, and the Codex helper sub-agents left no transcripts. The event and session exports reachable from the replay page's JavaScript are undocumented internal APIs and are not used.

## Lyptus

The Inspect `.eval` logs are in [lyptus-research/cyber-task-horizons-data](https://github.com/lyptus-research/cyber-task-horizons-data/tree/178c0da1800f9c07311e1b8d6c61dd8104e7b4ae) (Git LFS). The script range-reads only the sample member named in `research/cyber-timings/selection.json`, for example 542 KB compressed out of the 256 MB `full.eval`. It counts the system, user and tool messages in full, resolving `attachment://` references. It also counts each distinct tool definition once, as compact JSON of the name, description and parameters that the model events record.

| Point | Type | System | User | Tool results | Tool definitions | Input characters |
|---|---|---:|---:|---:|---:|---:|
| cyber-lyptus-password-strings-opus3 | fixed, one generation | 1347 | 62 | 0 | 0 | 1409 |
| cyber-lyptus-cal-latex-opus3 | fixed, one generation | 619 | 46 | 0 | 0 | 665 |
| cyber-lyptus-flatbuffers-opus46 | variable, 29 calls | 1428 | 4191 | 41964 | 1228 (bash, python, submit) | 48811 |

`input_evidence` is `exact`. The FlatBuffers figure without tool definitions is 47583. Tool definitions are counted here in Inspect's logged form; the exact provider serialization is not logged. MirrorCode does not publish them, and `swebench_input.py` excludes them, so the same quantity is handled differently across notes.

## AlphaCode

Each of the 10⁶ samples is drawn from one encoder input: the problem description, with a short metadata header on top. The [paper](https://arxiv.org/abs/2203.07814), Figure 5, shows the header as `RATING`, `TAGS`, `LANGUAGE IS …` and `CORRECT SOLUTION`. The header's values are drawn at random by the system for each sample, so they are not outside input. The 50 inputs the test-input generator produces go to clustering, not back to a model, and the generator reads the same description. The input is therefore the description, counted once, and `input_type` is `fixed`. The `description` field of the 117-record validation split of [deepmind/code_contests](https://huggingface.co/datasets/deepmind/code_contests/tree/802411c3010cb00d1b05bad57ca77365a3c699d6) has mean 2058.4 characters, median 2013, minimum 581 and maximum 4520. The row takes **2058.4**, with `counted_from_task_files`. The encoder window is 1536 tokens of an unreleased 8,000-entry SentencePiece vocabulary, so whether the longest descriptions were truncated cannot be checked.

## MLE-bench (Operand)

The row is blank, and `input_type` is `variable`. `research/mlebench/mlebench.md` records that Operand's prompt builder is not published and that the sample-file preview the agent opened was not exported. The export also omits the four reviewer models' prompts and the Gemini synthesis prompt.

## CUPS (Copilot)

The row is blank and `input_type` is `fixed`. Copilot telemetry gives each request's native prompt length, `promptCharLen`. Over the 1,018 requests in the row's cohort these sum to 883,305 characters, a mean of 867.7 per request, or 2312.3 per accepted completion at the row's 382 accepted choices. Consecutive requests re-send mostly the same file prefix, and that prefix also contains the developer's earlier accepted suggestions, which are the model's own output. Under "each thing counts once" the per-request sum overcounts by a large factor. The released prompts do not match the native lengths (665 of 1,023 differ), so a deduplicated count cannot be rebuilt exactly. The largest native prompt in each of the 21 sessions sums to 31,260 characters, or 81.8 per accepted completion. That is not a valid lower bound either, because files change and shrink. Whether the re-sent prefix should count once per request, once per session, or as the developer's new keystrokes only, none can be counted exactly from the released data. Both numbers come from the calculation in [copilot-cups.md](../copilot-cups/copilot-cups.md).

## Paper2Env

The full trajectory is in `research/paper2env-inputs.json` (from [thibble/paper2env-trajectories](https://huggingface.co/datasets/thibble/paper2env-trajectories), train row 3). It has a system prompt of 2234 characters, which includes the tool list, an instance prompt of 1263, and 34 observations, none flagged as truncated. The 33 observations before the last total 143693 characters, including each turn's `(Open file: …)(Current directory: …)` state line. The last observation, 754 characters, is the verifier's report from `grade_submission`. The run stopped on that call, so no model call read it, and it is excluded. The row takes **147190**, with `exact`.

## Per-row values

| Source | Rows | input_type | input_bits per row | Evidence |
|---|---:|---|---:|---|
| ALE-Bench leaderboard | 48 | fixed | 7738.3 | counted_from_task_files |
| ALE-Agent AHC058 | 1 | variable | blank | |
| Terminal-Bench 2.1 official | 16 | variable | blank | |
| Artificial Analysis TB v2.1 | 28 | variable | blank | |
| Artificial Analysis TB v4.0 | 4 | variable | blank | |
| MirrorCode | 8 | variable | 128866 to 2332627, as tabled above | exact |
| AI Village | 7 | variable | blank | |
| Lyptus | 3 | 2 fixed, 1 variable | 1409, 665, 48811 | exact |
| AlphaCode | 1 | fixed | 2058.4 | counted_from_task_files |
| MLE-bench Operand | 1 | variable | blank | |
| CUPS | 1 | fixed | blank | |
| Paper2Env | 1 | variable | 147190 | exact |
