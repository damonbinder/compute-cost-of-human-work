# Task input size: Terminal-Bench 4.0 rows

*Created 2026-11-25 15:25.*

`input_bits` counts what reached the model: text at one bit per character, and images at 24 bits per pixel of the size the model was given. For the 240 per-task Terminal-Bench 4.0 rows it is read from the Harbor trajectory of every trial the row averages: the row's run on the row's task, the trials with token records, the same trials whose tokens build the row ([terminal-bench-4.md](../terminal-bench-4/terminal-bench-4.md#compute)). That is 1,199 trials, five per row except one row with four. `tb4_input.py` produces every number below. `input_type` is `variable` on every row: the agent's reads set how much it receives. The eight Artificial Analysis collection rows have no trajectories and are not covered.

Each trajectory's `final_metrics.total_prompt_tokens` equals the Hub record's `input_tokens` on all 1,199 trials, and the trials reproduce every row's `tokens` exactly, so the trajectories are the row's trials and are complete.

## What is counted

The extraction is the Terminal-Bench-Science one, imported from `tbscience_input.py`, so both benchmarks are counted identically ([terminal-bench-science.md](terminal-bench-science.md)). Counted exactly: every user and system step (the instruction, plus whatever context and system messages the harness wrote into the trajectory), and every tool result as the model received it. Estimated: the harness's system prompt and tool definitions where the trajectory does not hold them, as the first model call's `prompt_tokens` × 4.37 characters per token minus the user and system characters before that call, floored at zero. The 4.37 is the ratio measured on the HAL GAIA harness's logged prompts ([gaia.md](gaia.md)), used here as a stated conversion. `input_characters` is the text part, exact plus the estimate. `input_bits_low` is the exact text plus the counted images, and `input_bits` adds the estimate. `sensor_bits` is the image part at the images' decoded size. The model's own text, reasoning and tool-call arguments are recorded per trial and never counted.

A sub-agent's tool results count, while the prompts the main agent writes for it, its reports back and messages between agents do not; compaction summaries do not count and their size is recorded; images the model was shown count at the size it was given after any automatic preprocessing, at 24 bits per pixel.

The four harnesses differ in what the trajectory holds.

| Harness | Runs | System prompt in trajectory | Tool results | First-call `prompt_tokens` |
|---|---|---|---|---|
| Claude Code | Opus 5, Opus 4.8, Fable 5, Fable 5.1, Sonnet 5, GLM-5.3 | no | `extra.tool_result_metadata.raw_tool_result.content` | yes |
| Codex | GPT-5.6 Sol, Terra, Luna | developer and environment messages only | `input_text` parts of the result | yes |
| Grok Build | Grok 4.5, Grok 4.6 | yes, with a rules message | as given | no |
| mini-swe-agent | Gemini 3.8 Flash, Gemini 3.7 Flash | yes (62 characters) | as given, the rendered JSON observation | yes |

**Claude Code.** Harbor's `observation.results[].content` is not what the model received. It appends a `[stdout]` copy of Bash output, an `[error]` line on failed calls and a `[metadata]` block, which on a file read repeats the whole file. The `raw_tool_result` block is the tool result Claude Code itself sent, and it is present for every Claude Code result here. Across the Claude Code runs Harbor's field is 4 to 21 times the raw text. PDFs read under Claude Code are treated below.

**Codex.** Each result is the Python repr of a list of parts; the `text` of the `input_text` parts is summed. Codex writes its developer messages and environment context before the first call, about 5,600 to 8,200 characters, and these are counted exactly and subtracted from the first-call estimate. Codex compaction leaves no message; it shows as a call whose prompt falls below 60% of the previous call's, recorded in `prompt_token_drops`.

**Grok Build.** The system prompt (about 5,800 characters) and a rules message are in the trajectory and counted exactly. The trajectories carry no per-call token counts, so there is no estimate for tool definitions and `input_bits` equals `input_bits_low` on these rows.

**mini-swe-agent.** The system prompt is one sentence and the instance template wraps the instruction; both are in the trajectory. A result is the JSON observation the template renders (`returncode` and `output`, or a head and tail with an elision warning when long), taken as given. The first call is about 1,000 to 1,100 tokens, so the estimate for the one bash tool definition is under 900 characters.

**Images.** 5,298 images reached the models through tool results, in 202 trials, all on the Claude Code and Codex runs. Each is counted with the Terminal-Bench-Science rules, imported from `tbscience_input.py` (`image_rule`, `claude_resized`, `gpt56_resized`), with dimensions decoded from the image header:

- Opus 5, Opus 4.8, Fable 5, Fable 5.1 and Sonnet 5 are on Anthropic's high-resolution tier ([Vision](https://platform.claude.com/docs/en/build-with-claude/vision#evaluate-image-size)): an image is downscaled to the largest aspect-preserving size within 2,576 px per side and 4,784 patches of 28 × 28 px, by Anthropic's [reference implementation](https://platform.claude.com/docs/en/build-with-claude/vision-coordinates#resize-your-image-before-uploading).
- GPT-5.6 Sol, Terra and Luna follow OpenAI's documented handling ([Images and vision](https://developers.openai.com/api/docs/guides/images-vision)): `detail: high`, which 50 trials' images carry, fits the image within 2,048 × 2,048 and then 2,500 patches of 32 × 32 px; 11 trials' images carry `detail: original`, which only caps each side at 65,535 px.

No counted image exceeded its model's limits, so for all 5,247 the size received equals the decoded size and `sensor_bits` equals the image part of `input_bits`. Claude Code had already downscaled some images before sending them, as its notes such as "original 1280x2478, displayed at 1033x2000" show, and the header gives the size sent. The 51 images sent to GLM-5.3, in 15 trials, are not counted because its handling is not established here.

**PDFs.** A Read of a PDF under Claude Code arrives as a user message holding a base64 `document` block: 96 of them, all one-page PDFs on `intrastat-meldung`, 370,788 base64 characters in all. The base64 is not counted. Anthropic's PDF support sends each page to the model as extracted text plus a rendered image of the page, so what the model received is the 73,598 characters of text that pypdf extracts from the 96 pages, plus 96 page images at a rendering size that is not documented. That would add 13,841 characters to `agen-tb40-intrastat-meldung-opus48` and 879 to `agen-tb40-intrastat-meldung-fable5` on the text side. Neither text nor page images are in `input_bits`.

## Worked example

Trial `99ce2c98-d1f8-53cc-bce8-ea011c68f784`, GLM-5.3 under Claude Code on `embedding-drift-monitor`: 38 steps, 37 model calls, 54 tool results.

| Part | Characters |
|---|---:|
| Instruction | 744 |
| Tool results, `raw_tool_result` | 54,076 |
| Exact part | 54,820 |
| Harness estimate, 19,111 × 4.37 − 744 | 82,771 |
| Total | 137,591 |

Harbor's `content` field holds 269,446 characters for the same results, and 73,397 with only the `[metadata]` block cut, so Harbor's additions are 215,370 characters. The trial has no images. The row this trial belongs to, `agen-tb40-embedding-drift-monitor-glm53`, averages 69,820 exact and 152,591 total over its five trials.

## Results

Text only, in characters per trial:

| Run | Trials | First-call tokens, median | Harness estimate, median | Tool results, median | Exact, median | Total, median |
|---|---:|---:|---:|---:|---:|---:|
| Opus 5 / Claude Code | 175 | 2,205 | 7,825 | 109,772 | 111,925 | 119,696 |
| Opus 4.8 / Claude Code | 75 | 2,275 | 7,915 | 97,535 | 100,243 | 108,566 |
| Fable 5 / Claude Code | 150 | 2,129 | 7,807 | 88,243 | 90,070 | 98,429 |
| Fable 5.1 / Claude Code | 200 | 17,218 | 73,700 | 94,225 | 101,183 | 176,272 |
| Sonnet 5 / Claude Code | 25 | 2,212 | 8,007 | 284,400 | 284,817 | 292,122 |
| GLM-5.3 / Claude Code | 139 | 19,363 | 82,910 | 126,792 | 128,989 | 211,583 |
| GPT-5.6 Sol / Codex | 135 | 11,673 | 43,619 | 163,768 | 173,399 | 216,842 |
| GPT-5.6 Terra / Codex | 60 | 11,914 | 43,775 | 233,914 | 241,624 | 285,335 |
| GPT-5.6 Luna / Codex | 55 | 10,312 | 39,705 | 464,458 | 470,092 | 509,924 |
| Grok 4.5 / Grok Build | 30 | — | — | 133,886 | 145,420 | 145,420 |
| Grok 4.6 / Grok Build | 70 | — | — | 147,148 | 157,061 | 157,061 |
| Gemini 3.8 Flash / mini-swe-agent | 55 | 1,051 | 828 | 234,172 | 240,547 | 242,003 |
| Gemini 3.7 Flash / mini-swe-agent | 30 | 1,104 | 848 | 198,612 | 207,910 | 211,123 |

Across the 240 rows `input_bits` runs from 18,280 (`freecad-spring-clip`, Fable 5) to 2.8 × 10⁹ (`legacy-utility-triage`, Fable 5.1), median 204,152; `input_bits_low` has median 157,983. Images dominate wherever they are counted. The 44 rows with counted images run from 3.2 × 10⁶ to 2.8 × 10⁹ bits, and the 196 text-only rows from 18,280 to 3,146,808 (`uefi-bootkit`, GPT-5.6 Luna). Counted image bits by run:

| Run | Images | Trials with images | Image bits |
|---|---:|---:|---:|
| Fable 5.1 | 1034 | 46 | 23490306768 |
| Opus 5 | 1228 | 39 | 17769238752 |
| GPT-5.6 Sol | 663 | 35 | 17127765744 |
| Fable 5 | 486 | 30 | 11711192736 |
| GPT-5.6 Luna | 461 | 10 | 5604551544 |
| Sonnet 5 | 757 | 5 | 3344251536 |
| Opus 4.8 | 396 | 11 | 2638392312 |
| GPT-5.6 Terra | 222 | 11 | 2620603992 |
| GLM-5.3, not counted | 51 | 15 | — |

## Recorded and not counted

- **Images sent to GLM-5.3.** 51 images in 15 trials, 1,022,575,464 bits at their decoded size: `cumulative-layout-shift` (33 images), `layout-config-recreation2` (10), `retro-console-soc` (7) and `wdm-design` (1).
- **Sub-agent reads.** Four Fable 5.1 trials on `takens-embedding-lean` carry their sub-agents' tool results as sidechain steps, 120,000 to 656,000 characters each, and these are counted. Twenty-seven GLM-5.3 trials call sub-agents whose trajectories hold only the prompt, so what those sub-agents read is not in the data.
- **Compaction summaries.** Seven trials, 141,182 characters in all (Sonnet 5 on `coq-block-bound` and `sglang-qwen-burst`, Opus 4.8 and Grok 4.5 on `shadow-relay`, Grok 4.5 on `wdm-design`). Prompt drops below 60% of the previous call, the sign of compaction that leaves no message, number 243 in 84 Codex trials and 22 in 21 Claude Code trials; the tokens a post-drop call carries beyond the first call's prompt are in `post_drop_excess_tokens`, not counted.
- **PDF attachments.** 96 one-page PDFs on `intrastat-meldung` (Opus 4.8 and Fable 5), above.

## Per-row values

Means over the row's trials. Characters for the text columns and bits for the rest. "Pre-call text" is the user and system messages before the first model call. "Images not counted" is the mean count per trial of images sent to GLM-5.3, and "Their decoded bits" their mean decoded size.

| Point | Trials | Pre-call text | Later user text | Tool results | Sub-agent tool results | Harness estimate | input_characters | Image bits | input_bits_low | input_bits | Images not counted | Their decoded bits |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| agen-tb40-atrx-vep-crispr-fable5 | 5 | 3897 | 0 | 59704 | 0 | 9536 | 73137 | — | 63601 | 73137 | — | — |
| agen-tb40-atrx-vep-crispr-glm53 | 5 | 3897 | 0 | 75876 | 0 | 83014 | 162786 | — | 79773 | 162786 | — | — |
| agen-tb40-atrx-vep-crispr-gpt56luna | 5 | 7312 | 0 | 328915 | 0 | 39705 | 375932 | — | 336227 | 375932 | — | — |
| agen-tb40-atrx-vep-crispr-grok46 | 5 | 11677 | 0 | 135347 | 0 | — | 147024 | — | 147024 | 147024 | — | — |
| agen-tb40-atrx-vep-crispr-opus48 | 5 | 3897 | 0 | 71662 | 0 | 9554 | 85113 | — | 75559 | 85113 | — | — |
| agen-tb40-batched-eval-parity-fable5 | 5 | 3681 | 0 | 121452 | 0 | 9167 | 134300 | — | 125133 | 134300 | — | — |
| agen-tb40-batched-eval-parity-fable51 | 5 | 3681 | 0 | 118922 | 0 | 75018 | 197622 | — | 122603 | 197622 | — | — |
| agen-tb40-batched-eval-parity-glm53 | 5 | 3681 | 0 | 150911 | 0 | 82640 | 237232 | — | 154592 | 237232 | — | — |
| agen-tb40-batched-eval-parity-gpt56sol | 5 | 9631 | 0 | 194237 | 0 | 43443 | 247311 | — | 203868 | 247311 | — | — |
| agen-tb40-batched-eval-parity-opus48 | 5 | 3681 | 0 | 120758 | 0 | 9167 | 133606 | — | 124439 | 133606 | — | — |
| agen-tb40-biped-contact-dynamics-gpt56sol | 5 | 11298 | 0 | 63274 | 0 | 43541 | 118113 | — | 74572 | 118113 | — | — |
| agen-tb40-biped-contact-dynamics-gpt56terra | 5 | 11298 | 0 | 113012 | 0 | 43541 | 167851 | — | 124310 | 167851 | — | — |
| agen-tb40-cad-model-fable5 | 5 | 253 | 0 | 30497 | 0 | 6962 | 37712 | 240613670 | 240644420 | 240651382 | — | — |
| agen-tb40-cad-model-fable51 | 5 | 253 | 0 | 17715 | 0 | 72813 | 90781 | 174258216 | 174276184 | 174348997 | — | — |
| agen-tb40-cad-model-opus5 | 5 | 253 | 21 | 38605 | 0 | 6944 | 45823 | 467085005 | 467123884 | 467130828 | — | — |
| agen-tb40-coq-block-bound-fable51 | 5 | 856 | 0 | 6113 | 0 | 73377 | 80346 | — | 6969 | 80346 | — | — |
| agen-tb40-coq-block-bound-gemini37flash | 5 | 3765 | 0 | 258246 | 0 | 828 | 262839 | — | 262011 | 262839 | — | — |
| agen-tb40-coq-block-bound-gemini38flash | 5 | 3765 | 0 | 319501 | 0 | 828 | 324094 | — | 323266 | 324094 | — | — |
| agen-tb40-coq-block-bound-glm53 | 5 | 856 | 0 | 42094 | 0 | 82965 | 125915 | — | 42950 | 125915 | — | — |
| agen-tb40-coq-block-bound-gpt56luna | 5 | 4271 | 0 | 370816 | 0 | 39722 | 414809 | — | 375087 | 414809 | — | — |
| agen-tb40-coq-block-bound-gpt56sol | 5 | 6806 | 0 | 87862 | 0 | 43772 | 138440 | — | 94668 | 138440 | — | — |
| agen-tb40-coq-block-bound-gpt56terra | 5 | 6806 | 0 | 231843 | 0 | 43772 | 282421 | — | 238649 | 282421 | — | — |
| agen-tb40-coq-block-bound-opus48 | 5 | 856 | 0 | 22409 | 0 | 7526 | 30790 | — | 23265 | 30790 | — | — |
| agen-tb40-coq-block-bound-opus5 | 5 | 856 | 0 | 15965 | 0 | 7508 | 24329 | — | 16821 | 24329 | — | — |
| agen-tb40-coq-block-bound-sonnet5 | 5 | 856 | 0 | 198135 | 0 | 7805 | 206796 | — | 198991 | 206796 | — | — |
| agen-tb40-ctr-optimization-fable51 | 5 | 1258 | 0 | 153943 | 0 | 73181 | 228381 | — | 155201 | 228381 | — | — |
| agen-tb40-cumulative-layout-shift-fable5 | 5 | 442 | 191 | 334026 | 0 | 7026 | 341685 | 117448560 | 117783219 | 117790245 | — | — |
| agen-tb40-cumulative-layout-shift-fable51 | 5 | 442 | 64 | 352879 | 0 | 74281 | 427666 | 64066229 | 64419614 | 64493895 | — | — |
| agen-tb40-cumulative-layout-shift-gemini38flash | 5 | 3345 | 0 | 330540 | 0 | 623 | 334508 | — | 333885 | 334508 | — | — |
| agen-tb40-cumulative-layout-shift-glm53 | 5 | 442 | 444 | 417460 | 0 | 83676 | 502022 | — | 418346 | 502022 | 6.6 | 163304270 |
| agen-tb40-cumulative-layout-shift-gpt56luna | 5 | 4852 | 0 | 881322 | 0 | 39517 | 925691 | 9338880 | 10225054 | 10264571 | — | — |
| agen-tb40-cumulative-layout-shift-gpt56sol | 5 | 7387 | 0 | 508050 | 0 | 43567 | 559004 | 114209587 | 114725024 | 114768591 | — | — |
| agen-tb40-cumulative-layout-shift-grok46 | 5 | 8789 | 0 | 212280 | 0 | — | 221069 | — | 221069 | 221069 | — | — |
| agen-tb40-cumulative-layout-shift-opus48 | 5 | 442 | 0 | 220451 | 0 | 7026 | 227920 | 125051904 | 125272797 | 125279824 | — | — |
| agen-tb40-cumulative-layout-shift-opus5 | 5 | 442 | 128 | 337968 | 0 | 7009 | 345547 | 145379011 | 145717549 | 145724558 | — | — |
| agen-tb40-distributed-dedup-fable5 | 5 | 2371 | 0 | 65943 | 0 | 8672 | 76986 | — | 68314 | 76986 | — | — |
| agen-tb40-distributed-dedup-fable51 | 5 | 2371 | 0 | 145727 | 0 | 74524 | 222622 | — | 148098 | 222622 | — | — |
| agen-tb40-distributed-dedup-glm53 | 5 | 2371 | 0 | 157213 | 0 | 83106 | 242690 | — | 159584 | 242690 | — | — |
| agen-tb40-distributed-dedup-opus5 | 5 | 2371 | 0 | 178890 | 0 | 8654 | 189916 | — | 181261 | 189916 | — | — |
| agen-tb40-embedding-drift-monitor-fable51 | 5 | 744 | 0 | 64697 | 0 | 73017 | 138458 | — | 65441 | 138458 | — | — |
| agen-tb40-embedding-drift-monitor-glm53 | 5 | 744 | 0 | 69076 | 0 | 82771 | 152591 | — | 69820 | 152591 | — | — |
| agen-tb40-embedding-drift-monitor-opus5 | 5 | 744 | 0 | 78262 | 0 | 7148 | 86154 | — | 79006 | 86154 | — | — |
| agen-tb40-fin-saccr-rwa-fable51 | 5 | 3466 | 0 | 50698 | 0 | 75316 | 129481 | — | 54164 | 129481 | — | — |
| agen-tb40-fin-saccr-rwa-gemini37flash | 5 | 6375 | 0 | 43016 | 0 | 1456 | 50847 | — | 49391 | 50847 | — | — |
| agen-tb40-fin-saccr-rwa-gemini38flash | 5 | 6375 | 0 | 178996 | 0 | 1456 | 186827 | — | 185371 | 186827 | — | — |
| agen-tb40-fin-saccr-rwa-glm53 | 5 | 3466 | 0 | 56387 | 0 | 83217 | 143070 | — | 59853 | 143070 | — | — |
| agen-tb40-fin-saccr-rwa-gpt56sol | 5 | 9416 | 0 | 172461 | 0 | 43981 | 225858 | — | 181877 | 225858 | — | — |
| agen-tb40-fin-saccr-rwa-gpt56terra | 5 | 9416 | 0 | 215489 | 0 | 43981 | 268886 | 8802403 | 9027308 | 9071289 | — | — |
| agen-tb40-fin-saccr-rwa-grok45 | 5 | 11246 | 0 | 31545 | 0 | — | 42791 | — | 42791 | 42791 | — | — |
| agen-tb40-fin-saccr-rwa-grok46 | 5 | 11246 | 0 | 48048 | 0 | — | 59294 | — | 59294 | 59294 | — | — |
| agen-tb40-fin-saccr-rwa-opus5 | 5 | 3466 | 0 | 53926 | 0 | 9447 | 66839 | — | 57392 | 66839 | — | — |
| agen-tb40-formal-crypto-fable5 | 5 | 1470 | 0 | 233486 | 0 | 7488 | 242444 | — | 234956 | 242444 | — | — |
| agen-tb40-formal-crypto-fable51 | 5 | 1470 | 0 | 279493 | 0 | 73353 | 354316 | — | 280963 | 354316 | — | — |
| agen-tb40-formal-crypto-glm53 | 5 | 1470 | 0 | 324302 | 0 | 82714 | 408486 | — | 325772 | 408486 | — | — |
| agen-tb40-fp8-rmsnorm-gemm-fable5 | 5 | 2262 | 0 | 118583 | 0 | 9257 | 130102 | — | 120845 | 130102 | — | — |
| agen-tb40-fp8-rmsnorm-gemm-fable51 | 5 | 2262 | 0 | 102783 | 0 | 75109 | 180154 | — | 105045 | 180154 | — | — |
| agen-tb40-fp8-rmsnorm-gemm-gpt56sol | 5 | 8212 | 0 | 969320 | 0 | 44547 | 1022079 | 180708922 | 181686453 | 181731000 | — | — |
| agen-tb40-fp8-rmsnorm-gemm-gpt56terra | 5 | 8212 | 0 | 2338118 | 0 | 44547 | 2390877 | 95658245 | 98004574 | 98049121 | — | — |
| agen-tb40-fp8-rmsnorm-gemm-opus48 | 5 | 2262 | 0 | 84596 | 0 | 9257 | 96115 | — | 86858 | 96115 | — | — |
| agen-tb40-fp8-rmsnorm-gemm-opus5 | 5 | 2262 | 0 | 123652 | 0 | 9240 | 135154 | — | 125914 | 135154 | — | — |
| agen-tb40-freecad-platform-drawing-fable5 | 5 | 692 | 0 | 21689 | 0 | 7156 | 29538 | 232553976 | 232576357 | 232583514 | — | — |
| agen-tb40-freecad-platform-drawing-fable51 | 5 | 692 | 0 | 25003 | 0 | 73008 | 98703 | 264036739 | 264062434 | 264135442 | — | — |
| agen-tb40-freecad-platform-drawing-opus5 | 5 | 692 | 42 | 64110 | 0 | 7139 | 71983 | 500719862 | 500784706 | 500791845 | — | — |
| agen-tb40-freecad-spring-clip-fable5 | 5 | 2606 | 0 | 6944 | 0 | 8730 | 18280 | — | 9550 | 18280 | — | — |
| agen-tb40-freecad-spring-clip-fable51 | 5 | 2606 | 0 | 12621 | 0 | 74581 | 89808 | 30240000 | 30255227 | 30329808 | — | — |
| agen-tb40-freecad-spring-clip-gemini38flash | 5 | 5515 | 0 | 91470 | 0 | 1350 | 98336 | — | 96985 | 98336 | — | — |
| agen-tb40-freecad-spring-clip-glm53 | 5 | 2606 | 0 | 88918 | 0 | 83090 | 174614 | — | 91524 | 174614 | — | — |
| agen-tb40-freecad-spring-clip-opus5 | 5 | 2606 | 0 | 46176 | 0 | 8712 | 57494 | 22144320 | 22193102 | 22201814 | — | — |
| agen-tb40-gsea-proteomics-fable51 | 5 | 2722 | 0 | 64765 | 0 | 74321 | 141808 | — | 67487 | 141808 | — | — |
| agen-tb40-gsea-proteomics-opus5 | 5 | 2722 | 0 | 48475 | 0 | 8452 | 59649 | — | 51197 | 59649 | — | — |
| agen-tb40-heat-pump-warranty-fable5 | 5 | 508 | 0 | 135554 | 0 | 7087 | 143149 | 1049130816 | 1049266878 | 1049273965 | — | — |
| agen-tb40-heat-pump-warranty-fable51 | 5 | 508 | 0 | 155089 | 0 | 72930 | 228527 | 1049130816 | 1049286413 | 1049359343 | — | — |
| agen-tb40-heat-pump-warranty-gpt56sol | 5 | 6470 | 0 | 176817 | 0 | 43619 | 226906 | 989915520 | 990098807 | 990142426 | — | — |
| agen-tb40-hof-topology-interpenetration-fable5 | 5 | 3312 | 0 | 68906 | 0 | 8579 | 80797 | — | 72218 | 80797 | — | — |
| agen-tb40-hof-topology-interpenetration-fable51 | 5 | 3312 | 0 | 93750 | 0 | 74430 | 171493 | — | 97062 | 171493 | — | — |
| agen-tb40-hof-topology-interpenetration-glm53 | 5 | 3312 | 0 | 132719 | 0 | 82978 | 219009 | — | 136031 | 219009 | — | — |
| agen-tb40-hof-topology-interpenetration-opus48 | 5 | 3312 | 0 | 91430 | 0 | 8579 | 103321 | — | 94742 | 103321 | — | — |
| agen-tb40-hof-topology-interpenetration-opus5 | 5 | 3312 | 0 | 121301 | 0 | 8561 | 133174 | — | 124613 | 133174 | — | — |
| agen-tb40-html-js-filter-glm53 | 5 | 849 | 0 | 117152 | 0 | 82740 | 200741 | — | 118001 | 200741 | — | — |
| agen-tb40-html-js-filter-gpt56sol | 5 | 6799 | 0 | 66654 | 0 | 43565 | 117018 | — | 73453 | 117018 | — | — |
| agen-tb40-html-js-filter-opus5 | 5 | 849 | 0 | 121103 | 0 | 7179 | 129130 | — | 121952 | 129130 | — | — |
| agen-tb40-interleaved-vigenere-fable5 | 5 | 2153 | 0 | 73927 | 0 | 7771 | 83851 | — | 76080 | 83851 | — | — |
| agen-tb40-interleaved-vigenere-fable51 | 5 | 2153 | 0 | 39371 | 0 | 73640 | 115165 | — | 41524 | 115165 | — | — |
| agen-tb40-interleaved-vigenere-glm53 | 5 | 2153 | 0 | 60056 | 0 | 82555 | 144764 | — | 62209 | 144764 | — | — |
| agen-tb40-interleaved-vigenere-opus48 | 5 | 2153 | 0 | 29902 | 0 | 7789 | 39844 | — | 32055 | 39844 | — | — |
| agen-tb40-interleaved-vigenere-opus5 | 5 | 2153 | 0 | 95679 | 0 | 7771 | 105604 | — | 97832 | 105604 | — | — |
| agen-tb40-intrastat-meldung-fable5 | 5 | 1644 | 0 | 210764 | 0 | 7520 | 219928 | — | 212408 | 219928 | — | — |
| agen-tb40-intrastat-meldung-glm53 | 5 | 1644 | 0 | 282663 | 0 | 82645 | 366951 | — | 284307 | 366951 | — | — |
| agen-tb40-intrastat-meldung-gpt56sol | 5 | 7606 | 0 | 337616 | 0 | 43458 | 388680 | — | 345222 | 388680 | — | — |
| agen-tb40-intrastat-meldung-grok45 | 5 | 9430 | 0 | 240800 | 0 | — | 250230 | — | 250230 | 250230 | — | — |
| agen-tb40-intrastat-meldung-grok46 | 5 | 9430 | 0 | 255094 | 0 | — | 264524 | — | 264524 | 264524 | — | — |
| agen-tb40-intrastat-meldung-opus48 | 5 | 1644 | 0 | 214644 | 0 | 7520 | 223808 | — | 216288 | 223808 | — | — |
| agen-tb40-jax-speedrun-gpu-fable51 | 5 | 1493 | 0 | 78143 | 0 | 73758 | 153395 | — | 79636 | 153395 | — | — |
| agen-tb40-ks-solver-cpp-fable51 | 5 | 3091 | 0 | 66647 | 0 | 75726 | 145464 | — | 69738 | 145464 | — | — |
| agen-tb40-ks-solver-cpp-opus5 | 5 | 3091 | 0 | 85883 | 0 | 9857 | 98832 | — | 88974 | 98832 | — | — |
| agen-tb40-kv-live-surgery-fable5 | 5 | 1117 | 0 | 144221 | 0 | 7125 | 152463 | — | 145338 | 152463 | — | — |
| agen-tb40-kv-live-surgery-fable51 | 5 | 1117 | 0 | 114050 | 0 | 72959 | 188126 | — | 115167 | 188126 | — | — |
| agen-tb40-kv-live-surgery-opus5 | 5 | 1117 | 0 | 138153 | 0 | 7107 | 146377 | — | 139270 | 146377 | — | — |
| agen-tb40-layout-config-recreation2-fable5 | 5 | 2219 | 0 | 45874 | 0 | 8129 | 56222 | 220582277 | 220630370 | 220638499 | — | — |
| agen-tb40-layout-config-recreation2-fable51 | 5 | 2219 | 0 | 64670 | 0 | 73981 | 140870 | 164314522 | 164381410 | 164455391 | — | — |
| agen-tb40-layout-config-recreation2-glm53 | 4 | 2219 | 0 | 443258 | 0 | 83062 | 528539 | — | 445477 | 528539 | 2.5 | 42673008 |
| agen-tb40-layout-config-recreation2-gpt56luna | 5 | 5634 | 0 | 507702 | 0 | 39832 | 553168 | 1058079595 | 1058592931 | 1058632763 | — | — |
| agen-tb40-layout-config-recreation2-gpt56sol | 5 | 8169 | 0 | 104532 | 0 | 43882 | 156583 | 107736110 | 107848811 | 107892693 | — | — |
| agen-tb40-layout-config-recreation2-gpt56terra | 5 | 8169 | 0 | 229064 | 0 | 43882 | 281116 | 411946517 | 412183750 | 412227632 | — | — |
| agen-tb40-layout-config-recreation2-opus48 | 5 | 2219 | 0 | 62579 | 0 | 8129 | 72927 | 399528600 | 399593398 | 399601527 | — | — |
| agen-tb40-layout-config-recreation2-opus5 | 5 | 2219 | 0 | 53538 | 0 | 8112 | 63868 | 261641659 | 261697416 | 261705528 | — | — |
| agen-tb40-layout-config-recreation2-sonnet5 | 5 | 2219 | 41 | 169085 | 0 | 8409 | 179754 | 668850307 | 669021652 | 669030061 | — | — |
| agen-tb40-legacy-utility-triage-fable51 | 5 | 500 | 0 | 26810 | 0 | 72932 | 100242 | 2812228997 | 2812256307 | 2812329239 | — | — |
| agen-tb40-legacy-utility-triage-gpt56sol | 5 | 6462 | 0 | 109493 | 0 | 43623 | 159577 | 1462250914 | 1462366868 | 1462410491 | — | — |
| agen-tb40-legacy-utility-triage-opus5 | 5 | 500 | 125 | 28784 | 0 | 7073 | 36483 | 1524596213 | 1524625622 | 1524632696 | — | — |
| agen-tb40-live-database-cutover-fable5 | 5 | 951 | 0 | 87618 | 0 | 7164 | 95734 | — | 88569 | 95734 | — | — |
| agen-tb40-live-database-cutover-fable51 | 5 | 951 | 0 | 167428 | 0 | 72998 | 241377 | — | 168379 | 241377 | — | — |
| agen-tb40-live-database-cutover-gpt56sol | 5 | 6901 | 0 | 213027 | 0 | 43572 | 263501 | — | 219928 | 263501 | — | — |
| agen-tb40-math-eval-grader-opus5 | 5 | 1607 | 0 | 112263 | 0 | 8029 | 121899 | — | 113870 | 121899 | — | — |
| agen-tb40-mp-checkpoint-consolidation-fable5 | 5 | 1301 | 0 | 97632 | 0 | 7544 | 106477 | — | 98933 | 106477 | — | — |
| agen-tb40-mp-checkpoint-consolidation-fable51 | 5 | 1301 | 0 | 111487 | 0 | 73395 | 186183 | — | 112788 | 186183 | — | — |
| agen-tb40-mp-checkpoint-consolidation-glm53 | 5 | 1301 | 72 | 120889 | 0 | 82738 | 205001 | — | 122262 | 205001 | — | — |
| agen-tb40-mp-checkpoint-consolidation-gpt56luna | 5 | 4716 | 116 | 2067280 | 0 | 39491 | 2111603 | — | 2072112 | 2111603 | — | — |
| agen-tb40-mp-checkpoint-consolidation-gpt56sol | 5 | 7251 | 0 | 169841 | 0 | 43542 | 220633 | — | 177092 | 220633 | — | — |
| agen-tb40-mp-checkpoint-consolidation-gpt56terra | 5 | 7251 | 0 | 284015 | 0 | 43542 | 334808 | — | 291266 | 334808 | — | — |
| agen-tb40-mp-checkpoint-consolidation-grok46 | 5 | 9081 | 0 | 156338 | 0 | — | 165419 | — | 165419 | 165419 | — | — |
| agen-tb40-mp-checkpoint-consolidation-opus48 | 5 | 1301 | 0 | 103034 | 0 | 7544 | 111879 | — | 104335 | 111879 | — | — |
| agen-tb40-mp-checkpoint-consolidation-opus5 | 5 | 1301 | 0 | 89282 | 0 | 7526 | 98110 | — | 90583 | 98110 | — | — |
| agen-tb40-mvcc-lsm-compaction-fable5 | 5 | 780 | 0 | 32622 | 0 | 7235 | 40637 | — | 33402 | 40637 | — | — |
| agen-tb40-mvcc-lsm-compaction-fable51 | 5 | 780 | 0 | 31801 | 0 | 73086 | 105667 | — | 32581 | 105667 | — | — |
| agen-tb40-mvcc-lsm-compaction-glm53 | 5 | 780 | 0 | 36058 | 0 | 82818 | 119656 | — | 36838 | 119656 | — | — |
| agen-tb40-mvcc-lsm-compaction-opus5 | 5 | 780 | 0 | 40302 | 0 | 7217 | 48300 | — | 41082 | 48300 | — | — |
| agen-tb40-nextjs-performance-fable51 | 5 | 1002 | 0 | 120540 | 0 | 73139 | 194681 | — | 121542 | 194681 | — | — |
| agen-tb40-nextjs-performance-gpt56sol | 5 | 6952 | 0 | 126449 | 0 | 43513 | 176914 | — | 133401 | 176914 | — | — |
| agen-tb40-payments-pipeline-fix-fable5 | 5 | 417 | 0 | 109343 | 0 | 7025 | 116785 | — | 109760 | 116785 | — | — |
| agen-tb40-payments-pipeline-fix-fable51 | 5 | 417 | 0 | 141932 | 0 | 72859 | 215209 | — | 142349 | 215209 | — | — |
| agen-tb40-payments-pipeline-fix-glm53 | 5 | 417 | 0 | 237020 | 0 | 82775 | 320212 | — | 237437 | 320212 | — | — |
| agen-tb40-payments-pipeline-fix-grok46 | 5 | 8197 | 0 | 132079 | 0 | — | 140276 | — | 140276 | 140276 | — | — |
| agen-tb40-payments-pipeline-fix-opus5 | 5 | 417 | 0 | 231264 | 0 | 7008 | 238689 | — | 231681 | 238689 | — | — |
| agen-tb40-payments-pipeline-fix-sonnet5 | 5 | 417 | 0 | 258203 | 0 | 7305 | 265925 | — | 258620 | 265925 | — | — |
| agen-tb40-photonic-waveguide-routing-gpt56luna | 5 | 5386 | 0 | 297437 | 0 | 39677 | 342500 | — | 302823 | 342500 | — | — |
| agen-tb40-photonic-waveguide-routing-gpt56sol | 5 | 7921 | 0 | 84963 | 0 | 43728 | 136612 | — | 92884 | 136612 | — | — |
| agen-tb40-pretrain-shard-corruption-fable51 | 5 | 1744 | 0 | 159616 | 0 | 74386 | 235746 | — | 161360 | 235746 | — | — |
| agen-tb40-pretrain-shard-corruption-opus5 | 5 | 1744 | 0 | 138786 | 0 | 8517 | 149047 | — | 140530 | 149047 | — | — |
| agen-tb40-production-planning-fable51 | 5 | 2844 | 0 | 82430 | 0 | 74234 | 159508 | — | 85274 | 159508 | — | — |
| agen-tb40-production-planning-opus5 | 5 | 2844 | 0 | 108430 | 0 | 8365 | 119639 | — | 111274 | 119639 | — | — |
| agen-tb40-protein-autointerp-disulfide-glm53 | 5 | 991 | 0 | 74111 | 0 | 82751 | 157854 | — | 75102 | 157854 | — | — |
| agen-tb40-react-lead-form-glm53 | 5 | 3405 | 0 | 90392 | 0 | 82496 | 176293 | — | 93797 | 176293 | — | — |
| agen-tb40-react-lead-form-gpt56luna | 5 | 6820 | 0 | 125006 | 0 | 39266 | 171092 | — | 131826 | 171092 | — | — |
| agen-tb40-react-lead-form-gpt56sol | 5 | 9355 | 0 | 76470 | 0 | 43317 | 129142 | — | 85825 | 129142 | — | — |
| agen-tb40-react-lead-form-gpt56terra | 5 | 9355 | 0 | 90186 | 0 | 43317 | 142858 | — | 99541 | 142858 | — | — |
| agen-tb40-react-lead-form-grok46 | 5 | 11185 | 0 | 73586 | 0 | — | 84771 | — | 84771 | 84771 | — | — |
| agen-tb40-retro-console-soc-fable5 | 5 | 2045 | 0 | 54341 | 0 | 8281 | 64667 | — | 56386 | 64667 | — | — |
| agen-tb40-retro-console-soc-fable51 | 5 | 2045 | 0 | 60067 | 0 | 74133 | 136245 | 17134387 | 17196499 | 17270632 | — | — |
| agen-tb40-retro-console-soc-glm53 | 5 | 2045 | 0 | 219023 | 0 | 83131 | 304199 | — | 221068 | 304199 | 1.4 | 5308416 |
| agen-tb40-retro-console-soc-gpt56sol | 5 | 7995 | 0 | 175171 | 0 | 43947 | 227113 | 4128768 | 4311934 | 4355881 | — | — |
| agen-tb40-retro-console-soc-grok46 | 5 | 9825 | 586 | 163670 | 0 | — | 174080 | — | 174080 | 174080 | — | — |
| agen-tb40-retro-console-soc-opus48 | 5 | 2045 | 0 | 131902 | 0 | 8281 | 142228 | — | 133947 | 142228 | — | — |
| agen-tb40-retro-console-soc-opus5 | 5 | 2045 | 0 | 128559 | 0 | 8264 | 138868 | 52494336 | 52624940 | 52633204 | — | — |
| agen-tb40-risk-scorer-replay-fable5 | 5 | 2197 | 0 | 84059 | 0 | 7902 | 94158 | — | 86256 | 94158 | — | — |
| agen-tb40-risk-scorer-replay-fable51 | 5 | 2197 | 0 | 144450 | 0 | 73754 | 220400 | — | 146647 | 220400 | — | — |
| agen-tb40-risk-scorer-replay-glm53 | 5 | 2197 | 0 | 131260 | 0 | 82594 | 216051 | — | 133457 | 216051 | — | — |
| agen-tb40-risk-scorer-replay-gpt56sol | 5 | 8147 | 0 | 103117 | 0 | 43410 | 154675 | — | 111264 | 154675 | — | — |
| agen-tb40-risk-scorer-replay-gpt56terra | 5 | 8147 | 0 | 138791 | 0 | 43410 | 190348 | — | 146938 | 190348 | — | — |
| agen-tb40-risk-scorer-replay-grok45 | 5 | 9977 | 2780 | 134126 | 0 | — | 146883 | — | 146883 | 146883 | — | — |
| agen-tb40-risk-scorer-replay-grok46 | 5 | 9977 | 0 | 174371 | 0 | — | 184348 | — | 184348 | 184348 | — | — |
| agen-tb40-risk-scorer-replay-opus5 | 5 | 2197 | 0 | 119796 | 0 | 7885 | 129878 | — | 121993 | 129878 | — | — |
| agen-tb40-roy-polymorph-cn-grok46 | 5 | 9324 | 0 | 37015 | 0 | — | 46339 | — | 46339 | 46339 | — | — |
| agen-tb40-rs-archive-clone-fable51 | 5 | 2243 | 0 | 207516 | 0 | 73681 | 283440 | — | 209759 | 283440 | — | — |
| agen-tb40-rs-archive-clone-gpt56luna | 5 | 5658 | 0 | 657368 | 0 | 39401 | 702427 | — | 663026 | 702427 | — | — |
| agen-tb40-rs-archive-clone-opus5 | 5 | 2243 | 0 | 221600 | 0 | 7812 | 231656 | — | 223843 | 231656 | — | — |
| agen-tb40-satb-audio-transcription-fable5 | 5 | 2113 | 0 | 91971 | 0 | 8004 | 102088 | — | 94084 | 102088 | — | — |
| agen-tb40-satb-audio-transcription-fable51 | 5 | 2113 | 21 | 157511 | 0 | 73855 | 233500 | 111279072 | 111438717 | 111512572 | — | — |
| agen-tb40-satb-audio-transcription-glm53 | 5 | 2113 | 0 | 179027 | 0 | 82966 | 264106 | — | 181140 | 264106 | — | — |
| agen-tb40-satb-audio-transcription-opus5 | 5 | 2113 | 0 | 149301 | 0 | 7986 | 159400 | — | 151414 | 159400 | — | — |
| agen-tb40-session-window-debug-gemini38flash | 5 | 3846 | 0 | 59423 | 0 | 594 | 63862 | — | 63269 | 63862 | — | — |
| agen-tb40-session-window-debug-gpt56sol | 5 | 6887 | 0 | 38726 | 0 | 43525 | 89138 | — | 45613 | 89138 | — | — |
| agen-tb40-sglang-qwen-burst-fable5 | 5 | 827 | 0 | 419694 | 0 | 8700 | 429221 | — | 420521 | 429221 | — | — |
| agen-tb40-sglang-qwen-burst-sonnet5 | 5 | 827 | 0 | 1006201 | 0 | 8979 | 1016007 | — | 1007028 | 1016007 | — | — |
| agen-tb40-shadow-relay-fable5 | 5 | 694 | 0 | 55682 | 0 | 7596 | 63972 | — | 56376 | 63972 | — | — |
| agen-tb40-shadow-relay-fable51 | 5 | 694 | 0 | 60323 | 0 | 73465 | 134482 | — | 61017 | 134482 | — | — |
| agen-tb40-shadow-relay-gemini37flash | 5 | 3603 | 0 | 152779 | 0 | 662 | 157044 | — | 156382 | 157044 | — | — |
| agen-tb40-shadow-relay-gemini38flash | 5 | 3603 | 0 | 84047 | 0 | 662 | 88312 | — | 87650 | 88312 | — | — |
| agen-tb40-shadow-relay-glm53 | 5 | 694 | 0 | 51442 | 0 | 83101 | 135237 | — | 52136 | 135237 | — | — |
| agen-tb40-shadow-relay-gpt56sol | 5 | 6644 | 58 | 412451 | 0 | 43620 | 462773 | — | 419153 | 462773 | — | — |
| agen-tb40-shadow-relay-gpt56terra | 5 | 6644 | 116 | 1637905 | 0 | 43620 | 1688285 | — | 1644665 | 1688285 | — | — |
| agen-tb40-shadow-relay-grok45 | 5 | 8474 | 2325 | 174163 | 0 | — | 184962 | — | 184962 | 184962 | — | — |
| agen-tb40-shadow-relay-grok46 | 5 | 8474 | 330 | 247427 | 0 | — | 256232 | — | 256232 | 256232 | — | — |
| agen-tb40-shadow-relay-opus48 | 5 | 694 | 0 | 93213 | 0 | 7613 | 101520 | — | 93907 | 101520 | — | — |
| agen-tb40-shadow-relay-opus5 | 5 | 694 | 0 | 39590 | 0 | 7596 | 47880 | — | 40284 | 47880 | — | — |
| agen-tb40-sound-change-cascade-fable5 | 5 | 1706 | 0 | 54447 | 0 | 7842 | 63996 | — | 56153 | 63996 | — | — |
| agen-tb40-sound-change-cascade-fable51 | 5 | 1706 | 0 | 48403 | 0 | 73694 | 123803 | — | 50109 | 123803 | — | — |
| agen-tb40-sound-change-cascade-glm53 | 5 | 1706 | 0 | 56122 | 0 | 82910 | 140738 | — | 57828 | 140738 | — | — |
| agen-tb40-sound-change-cascade-gpt56sol | 5 | 7656 | 0 | 136490 | 0 | 43753 | 187898 | — | 144146 | 187898 | — | — |
| agen-tb40-sound-change-cascade-opus5 | 5 | 1706 | 0 | 70412 | 0 | 7825 | 79943 | — | 72118 | 79943 | — | — |
| agen-tb40-takens-embedding-lean-fable5 | 5 | 1078 | 0 | 129409 | 0 | 7854 | 138342 | — | 130487 | 138342 | — | — |
| agen-tb40-takens-embedding-lean-fable51 | 5 | 1078 | 5844 | 137575 | 328530 | 73706 | 546734 | — | 473028 | 546734 | — | — |
| agen-tb40-takens-embedding-lean-gpt56sol | 5 | 7030 | 0 | 2498079 | 0 | 43867 | 2548976 | — | 2505109 | 2548976 | — | — |
| agen-tb40-telecom-entity-resolution-fable5 | 5 | 1659 | 0 | 143378 | 0 | 7728 | 152765 | — | 145037 | 152765 | — | — |
| agen-tb40-telecom-entity-resolution-fable51 | 5 | 1659 | 0 | 265045 | 0 | 73579 | 340283 | — | 266704 | 340283 | — | — |
| agen-tb40-telecom-entity-resolution-glm53 | 5 | 1659 | 0 | 256903 | 0 | 82896 | 341458 | — | 258562 | 341458 | — | — |
| agen-tb40-telecom-entity-resolution-gpt56sol | 5 | 7609 | 0 | 360101 | 0 | 43699 | 411410 | — | 367710 | 411410 | — | — |
| agen-tb40-telecom-entity-resolution-grok46 | 5 | 9439 | 0 | 189783 | 0 | — | 199222 | — | 199222 | 199222 | — | — |
| agen-tb40-telecom-entity-resolution-opus48 | 5 | 1659 | 0 | 117227 | 0 | 7728 | 126614 | — | 118886 | 126614 | — | — |
| agen-tb40-telecom-entity-resolution-opus5 | 5 | 1659 | 0 | 264529 | 0 | 7710 | 273898 | — | 266188 | 273898 | — | — |
| agen-tb40-telecom-entity-resolution-sonnet5 | 5 | 1659 | 0 | 436366 | 0 | 8007 | 446033 | — | 438025 | 446033 | — | — |
| agen-tb40-uefi-bootkit-fable5 | 5 | 1284 | 0 | 153820 | 0 | 7916 | 163020 | — | 155104 | 163020 | — | — |
| agen-tb40-uefi-bootkit-fable51 | 5 | 1284 | 0 | 176515 | 0 | 73766 | 251566 | — | 177799 | 251566 | — | — |
| agen-tb40-uefi-bootkit-gemini37flash | 5 | 4193 | 0 | 807070 | 0 | 868 | 812131 | — | 811263 | 812131 | — | — |
| agen-tb40-uefi-bootkit-gemini38flash | 5 | 4193 | 0 | 547277 | 0 | 868 | 552337 | — | 551470 | 552337 | — | — |
| agen-tb40-uefi-bootkit-glm53 | 5 | 1284 | 0 | 214747 | 0 | 82943 | 298974 | — | 216031 | 298974 | — | — |
| agen-tb40-uefi-bootkit-gpt56luna | 5 | 4699 | 0 | 3102383 | 0 | 39726 | 3146808 | — | 3107082 | 3146808 | — | — |
| agen-tb40-uefi-bootkit-gpt56sol | 5 | 7234 | 0 | 686520 | 0 | 43777 | 737531 | — | 693754 | 737531 | — | — |
| agen-tb40-uefi-bootkit-gpt56terra | 5 | 7234 | 0 | 959246 | 0 | 43777 | 1010257 | — | 966480 | 1010257 | — | — |
| agen-tb40-uefi-bootkit-opus48 | 5 | 1284 | 0 | 213463 | 0 | 7915 | 222662 | — | 214747 | 222662 | — | — |
| agen-tb40-uefi-bootkit-opus5 | 5 | 1284 | 0 | 165977 | 0 | 7897 | 175158 | — | 167261 | 175158 | — | — |
| agen-tb40-vba-userform-port-fable5 | 5 | 991 | 621 | 115536 | 0 | 7399 | 124547 | 481909248 | 482026396 | 482033795 | — | — |
| agen-tb40-vba-userform-port-gpt56sol | 5 | 6953 | 0 | 237701 | 0 | 43569 | 288223 | 544998144 | 545242798 | 545286367 | — | — |
| agen-tb40-vba-userform-port-opus5 | 5 | 991 | 642 | 188015 | 0 | 7382 | 197030 | 538817184 | 539006832 | 539014214 | — | — |
| agen-tb40-vf2-speedup-networkx-fable51 | 5 | 2142 | 0 | 72988 | 0 | 74521 | 149651 | — | 75130 | 149651 | — | — |
| agen-tb40-vf2-speedup-networkx-glm53 | 5 | 2142 | 0 | 161441 | 0 | 83169 | 246752 | — | 163583 | 246752 | — | — |
| agen-tb40-vf2-speedup-networkx-gpt56terra | 5 | 8092 | 0 | 79972 | 0 | 43985 | 132050 | — | 88064 | 132050 | — | — |
| agen-tb40-vf2-speedup-networkx-opus5 | 5 | 2142 | 0 | 143577 | 0 | 8652 | 154370 | — | 145719 | 154370 | — | — |
| agen-tb40-vllm-deepseek-streaming-gemini38flash | 5 | 3318 | 0 | 508128 | 0 | 637 | 512083 | — | 511446 | 512083 | — | — |
| agen-tb40-vpp-loss-divergence-fable51 | 5 | 873 | 0 | 265609 | 0 | 73133 | 339615 | — | 266482 | 339615 | — | — |
| agen-tb40-vpp-loss-divergence-gemini37flash | 5 | 3782 | 0 | 477307 | 0 | 645 | 481734 | — | 481089 | 481734 | — | — |
| agen-tb40-vpp-loss-divergence-gemini38flash | 5 | 3782 | 0 | 614918 | 0 | 645 | 619345 | — | 618700 | 619345 | — | — |
| agen-tb40-vpp-loss-divergence-gpt56sol | 5 | 6823 | 0 | 477013 | 0 | 43585 | 527421 | — | 483836 | 527421 | — | — |
| agen-tb40-vpp-loss-divergence-opus5 | 5 | 873 | 0 | 297468 | 0 | 7264 | 305605 | — | 298341 | 305605 | — | — |
| agen-tb40-wal-recovery-ordering-gemini38flash | 5 | 6188 | 0 | 53556 | 0 | 922 | 60666 | — | 59744 | 60666 | — | — |
| agen-tb40-wal-recovery-ordering-gpt56luna | 5 | 6694 | 0 | 77500 | 0 | 40379 | 124572 | — | 84194 | 124572 | — | — |
| agen-tb40-wal-recovery-ordering-grok45 | 5 | 11059 | 0 | 29349 | 0 | — | 40408 | — | 40408 | 40408 | — | — |
| agen-tb40-wal-recovery-ordering-grok46 | 5 | 11059 | 0 | 53005 | 0 | — | 64064 | — | 64064 | 64064 | — | — |
| agen-tb40-wdm-design-fable5 | 5 | 6389 | 0 | 44251 | 0 | 12865 | 63505 | — | 50640 | 63505 | — | — |
| agen-tb40-wdm-design-fable51 | 5 | 6389 | 0 | 101968 | 0 | 78717 | 187074 | 11372376 | 11480733 | 11559450 | — | — |
| agen-tb40-wdm-design-gemini37flash | 5 | 9298 | 0 | 190792 | 0 | 3213 | 203303 | — | 200090 | 203303 | — | — |
| agen-tb40-wdm-design-gemini38flash | 5 | 9298 | 0 | 681766 | 0 | 3213 | 694277 | — | 691064 | 694277 | — | — |
| agen-tb40-wdm-design-glm53 | 5 | 6389 | 0 | 126662 | 0 | 84918 | 217969 | — | 133051 | 217969 | 0.2 | 1764000 |
| agen-tb40-wdm-design-gpt56luna | 5 | 9804 | 58 | 1125046 | 0 | 41683 | 1176592 | 53491834 | 54626742 | 54668425 | — | — |
| agen-tb40-wdm-design-gpt56sol | 5 | 12339 | 58 | 630926 | 0 | 45734 | 689057 | 21605184 | 22248507 | 22294241 | — | — |
| agen-tb40-wdm-design-gpt56terra | 5 | 12339 | 0 | 1089892 | 0 | 45734 | 1147965 | 7713634 | 8815865 | 8861599 | — | — |
| agen-tb40-wdm-design-grok45 | 5 | 14169 | 407 | 391048 | 0 | — | 405624 | — | 405624 | 405624 | — | — |
| agen-tb40-wdm-design-grok46 | 5 | 14169 | 266 | 315463 | 0 | — | 329898 | — | 329898 | 329898 | — | — |
| agen-tb40-wdm-design-opus48 | 5 | 6389 | 0 | 78667 | 0 | 12865 | 97922 | 3097958 | 3183015 | 3195880 | — | — |
| agen-tb40-wdm-design-opus5 | 5 | 6389 | 0 | 112678 | 0 | 12848 | 131915 | 40970160 | 41089227 | 41102075 | — | — |
