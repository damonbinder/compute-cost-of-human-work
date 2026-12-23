# Task input size: GAIA rows

*Created 2026-11-25 14:36.*

`input_bits` counts what reached the models from outside, at one bit per character of text, and for images at the size the receiving model was given after its fixed resize, at 24 bits per pixel. For the GAIA rows the input is read from HAL's published agent traces ([agent-evals/hal_traces](https://huggingface.co/datasets/agent-evals/hal_traces), ungated, encrypted with the password HAL publishes; see [gaia.md](../gaia.md#hal-traces)). `gaia_input.py` produces every number below. It writes one line per question and run, with every part in its own column, and the row means. `input_type` is `variable` for all 57 rows: the agent's searches, page reads and file reads set how much it receives. Each row's mean is over the same questions as its tokens, the level's questions with logged usage, and the script checks the count against `ai_attempts`.

All 24 runs behind the rows are counted: 8.1 GB of uploads, decrypted and parsed as a stream, about 50 s for the largest and under 1.6 GB of memory.

## What the traces hold

Each upload's `raw_logging_results` holds every traced LLM span. The leaf span of each call carries the full `messages` list sent to the provider, with the provider's usage block. Tool results are present in full as user-role messages beginning `Call id:` or `Observation:`, holding the code interpreter's output or the tool's return: search results, page text, file text and errors. In the o3-mini high run the message text matches the billed prompt tokens at a median of 4.37 characters per token over its 777 calls, and 4.16 to 4.75 from the 10th to the 99th percentile. The six calls below 2.5 are the five image-helper calls, whose images are billed as tokens, and one file-inspector call. The only `(truncated)` markers are in the system prompt's own few-shot examples. Calls that ended in an exception carry no usage and are not counted, as on the token side.

Images sent to the image helper are inline base64 in the April 2025 harness. In the August 2025 harness (the Claude Haiku 4.5, Opus 4.1, Sonnet 4.5 and GPT-5 Generalist runs) Weave stored each image as a content object outside the trace, and the trace holds only a 43-character digest. The digests identify which images were sent and how often, but not their size.

## What is counted

Both scaffolds are smolagents agents. The script tells calls apart by their first message:

- **Agent calls** of the code agent (the HAL Generalist Agent, or the Open Deep Research manager). These carry the system prompt with the tool list inside it, the question (`New task:`), then alternating assistant steps and tool results. Each call re-sends the whole history, and only messages after the longest prefix shared with an earlier agent call are new.
- **Search sub-agent calls** (Open Deep Research only), a tool-calling agent with its own system prompt and a task the manager writes.
- **Planning calls**, the initial plan and the periodic updates, of either agent. smolagents merges the latest tool result into the update prompt, so for these calls only text not already seen is counted.
- **Final-answer calls**, smolagents' prompt when an agent hits its step limit.
- **File-inspector calls**, where `inspect_file_as_text` with a question sends a file's text to the same model.
- **Image-helper calls** to GPT-4o, with an image and a prompt the agent wrote (HAL Generalist Agent only).

`input_bits` is the sum of the following:

- the main agent's system prompt, question, tool results, harness follow-ups (`Now go on and execute this plan.`, code-parsing errors) and planning and final-answer prompts;
- the file inspector's file text and its fixed instruction;
- each distinct image sent to the image helper, once per question, at the size GPT-4o was given (below) and 24 bits per pixel;
- the search sub-agent's tool results (web pages and search results), each counted once even where the same text reaches the manager.

Text the main model wrote for a helper or sub-agent is recorded and not counted: the inspector's question, the image-helper prompt, and the task the manager writes for the sub-agent. Assistant messages, which include the tool-call code, never count.

The sub-agent's report to the manager arrives as one of the manager's tool results. It holds the sub-agent's final answer and then a summary of its work, in which its tool results reappear as Python string reprs. Those reprs are matched against the sub-agent's own tool results, and the matched characters (`report_echo_outside_chars`) are subtracted from the manager's count, because the same outside text is already counted on the sub-agent.

## Images at GPT-4o's input size

The image helper sends each image as a data URL with no `detail` field, so the API default `auto` applies. OpenAI's [image guide](https://developers.openai.com/api/docs/guides/images-vision) documents the two levels `auto` chooses between but not how it chooses. High detail fits the image within 2048 × 2048 and then scales the short side down to 768, never enlarging, and is billed at 85 tokens plus 170 per 512-pixel tile. Low detail is a 512 × 512 version billed at 85 tokens. The resize is the same rule `perception_input.py` applies to the OmniDocBench GPT-4o row.

The level applied is read off each helper call's billed prompt tokens. A level is taken when the tokens left after its image tokens are between zero and half the call's text characters plus 20. Every sized image in every run fits high detail and not low. For example, a 3072 × 4080 photograph becomes 768 × 1020, which is 4 tiles, 765 image tokens, and the call billed 781 prompt tokens for a 66-character prompt. `input_bits` takes each image at its high-detail size times 24 bits. The decoded original, at its own bit depth (32 for the one RGBA file), is kept in the CSV's `sensor_bits` column, which covers the image part only.

## Worked examples

HAL Generalist Agent, o3-mini high, question `a3fbeb63-0e8c-4a11-bff6-0e3b484c3e9c`, Level 1 ("How many slides in this PowerPoint presentation mention crustaceans?"). The run took 4 calls: one planning call and three agent calls.

| Part | Characters |
|---|---:|
| Planning prompt | 7463 |
| System prompt | 12164 |
| Question message | 1431 |
| Harness follow-up, `Now go on and execute this plan.` | 32 |
| Tool result 1, `ls *.pptx` output | 172 |
| Tool result 2, the presentation's text | 500 |
| Total | 21762 |

Open Deep Research, GPT-4.1, question `0bdb7c40-671d-4ad1-9ce3-986b159c0ddc`, Level 3. The run took 31 calls: 7 by the manager, 16 by the sub-agent over three invocations, and 8 planning calls.

| Part | Characters | Counted |
|---|---:|---|
| Manager system prompt | 10487 | yes |
| Question message | 1876 | yes |
| Manager follow-ups | 64 | yes |
| Manager planning prompts | 11940 | yes |
| Manager tool results | 35649 | yes |
| of which sub-agent tool results quoted back in its reports | 10390 | subtracted |
| Sub-agent tool results | 10097 | yes |
| Sub-agent system prompt | 6102 | no |
| Sub-agent task, manager-written part | 1034 | no |
| Sub-agent task, fixed template | 3402 | no |
| Sub-agent planning prompts | 37840 | no |
| Sub-agent follow-ups | 192 | no |
| Total counted | 59723 | |

## Per-row values

Means per question. `input_bits` is the counted characters plus image bits at GPT-4o's input size. `sensor_bits` is the same images as decoded from the files sent. Where any question in the row sent an image whose size the trace does not hold, `input_bits` is blank and `input_bits_low` holds the counted characters plus the images that do have a size. `helper_text_characters` and the other recorded parts are in the CSV and in the per-question file.

| Point | Questions | Evidence | Main agent, characters | File inspector, characters | Sub-agent tool results, characters | Image bits | input_bits | input_bits_low | Images without size | sensor_bits |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| agen-gaia-hal-sonnet37-l1 | 53 | exact | 56924 | 226 | 0 | 1131965 | 1189115 | — | 0 | 1466920 |
| agen-gaia-hal-sonnet37-l2 | 86 | exact | 73455 | 597 | 0 | 758661 | 832713 | — | 0 | 4006459 |
| agen-gaia-hal-sonnet37-l3 | 26 | exact | 87781 | 2498 | 0 | 4741278 | 4831557 | — | 0 | 18942425 |
| agen-gaia-hal-sonnet37high-l1 | 53 | exact | 41593 | 691 | 0 | 1786513 | 1828797 | — | 0 | 3751555 |
| agen-gaia-hal-sonnet37high-l2 | 86 | exact | 63956 | 2866 | 0 | 645358 | 712181 | — | 0 | 3893156 |
| agen-gaia-hal-sonnet37high-l3 | 26 | exact | 56874 | 1869 | 0 | 723102 | 781845 | — | 0 | 11569625 |
| agen-gaia-hal-haiku45-l1 | 50 | bounded | 74884 | 891 | 0 | 0 | — | 75774 | 2 | 0 |
| agen-gaia-hal-haiku45-l2 | 80 | bounded | 103856 | 1653 | 0 | 4664 | — | 110173 | 41 | 6219 |
| agen-gaia-hal-haiku45-l3 | 25 | bounded | 138919 | 5455 | 0 | 0 | — | 144374 | 1 | 0 |
| agen-gaia-hal-opus41high-l1 | 53 | bounded | 48170 | 1060 | 0 | 0 | — | 49230 | 2 | 0 |
| agen-gaia-hal-opus41high-l2 | 86 | bounded | 55414 | 2067 | 0 | 0 | — | 57481 | 9 | 0 |
| agen-gaia-hal-opus41high-l3 | 26 | bounded | 80783 | 5033 | 0 | 0 | — | 85816 | 1 | 0 |
| agen-gaia-hal-opus41-l1 | 53 | bounded | 47198 | 1534 | 0 | 0 | — | 48732 | 2 | 0 |
| agen-gaia-hal-opus41-l2 | 86 | bounded | 61726 | 3248 | 0 | 0 | — | 64974 | 13 | 0 |
| agen-gaia-hal-opus41-l3 | 26 | bounded | 79008 | 7176 | 0 | 0 | — | 86184 | 1 | 0 |
| agen-gaia-hal-opus4high-l1 | 53 | exact | 49088 | 1516 | 0 | 814486 | 865089 | — | 0 | 1149440 |
| agen-gaia-hal-opus4high-l2 | 85 | exact | 64407 | 2958 | 0 | 889566 | 956931 | — | 0 | 7248484 |
| agen-gaia-hal-opus4high-l3 | 26 | exact | 93175 | 5417 | 0 | 723102 | 821693 | — | 0 | 11569625 |
| agen-gaia-hal-sonnet45high-l1 | 53 | bounded | 53014 | 980 | 0 | 0 | — | 53994 | 2 | 0 |
| agen-gaia-hal-sonnet45high-l2 | 86 | bounded | 66970 | 2152 | 0 | 0 | — | 69121 | 37 | 0 |
| agen-gaia-hal-sonnet45high-l3 | 26 | bounded | 104703 | 9790 | 0 | 0 | — | 114493 | 2 | 0 |
| agen-gaia-hal-sonnet45-l1 | 53 | bounded | 47103 | 546 | 0 | 0 | — | 47649 | 2 | 0 |
| agen-gaia-hal-sonnet45-l2 | 86 | bounded | 70335 | 2534 | 0 | 0 | — | 72869 | 31 | 0 |
| agen-gaia-hal-sonnet45-l3 | 26 | bounded | 110097 | 11697 | 0 | 0 | — | 121794 | 2 | 0 |
| agen-gaia-hal-dsr1-l1 | 53 | exact | 32985 | 183 | 0 | 814486 | 847654 | — | 0 | 1149440 |
| agen-gaia-hal-dsv3-l1 | 53 | exact | 44092 | 83 | 0 | 814486 | 858661 | — | 0 | 1149440 |
| agen-gaia-hal-gemini20flash-l1 | 53 | exact | 55545 | 158 | 0 | 547396 | 603098 | — | 0 | 877459 |
| agen-gaia-hal-gpt41-l1 | 53 | exact | 43818 | 84 | 0 | 814486 | 858388 | — | 0 | 1149440 |
| agen-gaia-hal-gpt41-l2 | 86 | exact | 61250 | 717 | 0 | 645358 | 707325 | — | 0 | 3893156 |
| agen-gaia-hal-gpt5-l1 | 53 | bounded | 44792 | 469 | 0 | 0 | — | 45261 | 2 | 0 |
| agen-gaia-hal-gpt5-l2 | 86 | bounded | 46042 | 586 | 0 | 0 | — | 46628 | 8 | 0 |
| agen-gaia-hal-gpt5-l3 | 26 | bounded | 56637 | 897 | 0 | 0 | — | 57534 | 1 | 0 |
| agen-gaia-hal-o3minilow-l1 | 53 | exact | 32181 | 63 | 0 | 547396 | 579640 | — | 0 | 877459 |
| agen-gaia-hal-o3minihigh-l1 | 53 | exact | 25211 | 80 | 0 | 267090 | 292381 | — | 0 | 271981 |
| agen-gaia-hal-o3minihigh-l2 | 86 | exact | 25396 | 232 | 0 | 293425 | 319053 | — | 0 | 356613 |
| agen-gaia-hal-o4minihigh-l1 | 53 | exact | 38619 | 211 | 0 | 0 | 38829 | — | 0 | 0 |
| agen-gaia-hal-o4minihigh-l2 | 86 | exact | 36662 | 461 | 0 | 0 | 37123 | — | 0 | 0 |
| agen-gaia-hal-o4minihigh-l3 | 26 | exact | 37337 | 423 | 0 | 0 | 37760 | — | 0 | 0 |
| agen-gaia-hal-o4minilow-l1 | 53 | exact | 40985 | 149 | 0 | 0 | 41134 | — | 0 | 0 |
| agen-gaia-hal-o4minilow-l2 | 86 | exact | 42444 | 446 | 0 | 0 | 42889 | — | 0 | 0 |
| agen-gaia-hal-o4minilow-l3 | 26 | exact | 46442 | 348 | 0 | 0 | 46790 | — | 0 | 0 |
| agen-gaia-odr-sonnet37high-l1 | 53 | exact | 48495 | 313 | 0 | 0 | 48807 | — | 0 | 0 |
| agen-gaia-odr-opus41-l1 | 53 | exact | 20784 | 17478 | 37130 | 0 | 75392 | — | 0 | 0 |
| agen-gaia-odr-opus4-l1 | 53 | exact | 40062 | 10762 | 41101 | 0 | 91924 | — | 0 | 0 |
| agen-gaia-odr-opus4-l2 | 86 | exact | 53669 | 26899 | 83460 | 0 | 164028 | — | 0 | 0 |
| agen-gaia-odr-opus4-l3 | 26 | exact | 86211 | 77349 | 153597 | 0 | 317157 | — | 0 | 0 |
| agen-gaia-odr-gpt41-l1 | 52 | exact | 30146 | 6736 | 16028 | 0 | 52910 | — | 0 | 0 |
| agen-gaia-odr-gpt41-l2 | 86 | exact | 33238 | 7213 | 31060 | 0 | 71511 | — | 0 | 0 |
| agen-gaia-odr-gpt41-l3 | 26 | exact | 37783 | 8441 | 32850 | 0 | 79074 | — | 0 | 0 |
| agen-gaia-odr-gpt5-l1 | 53 | exact | 31954 | 8135 | 31741 | 0 | 71831 | — | 0 | 0 |
| agen-gaia-odr-gpt5-l2 | 86 | exact | 44714 | 27670 | 75678 | 0 | 148062 | — | 0 | 0 |
| agen-gaia-odr-gpt5-l3 | 26 | exact | 59528 | 49172 | 134304 | 0 | 243004 | — | 0 | 0 |
| agen-gaia-odr-o4minihigh-l1 | 53 | exact | 32172 | 10908 | 53191 | 0 | 96272 | — | 0 | 0 |
| agen-gaia-odr-o4minihigh-l2 | 86 | exact | 35632 | 55628 | 55894 | 0 | 147155 | — | 0 | 0 |
| agen-gaia-odr-o4minihigh-l3 | 26 | exact | 38524 | 49809 | 70188 | 0 | 158521 | — | 0 | 0 |
| agen-gaia-odr-o4minilow-l1 | 52 | exact | 32532 | 4099 | 27987 | 0 | 64618 | — | 0 | 0 |
| agen-gaia-odr-o4minilow-l2 | 86 | exact | 34104 | 8372 | 35409 | 0 | 77885 | — | 0 | 0 |

`input_evidence` is `exact` where every counted part is in the trace. It is `bounded` on the 18 August-harness Generalist rows, where images were sent whose size the trace does not record.

## Limitations

- **August-harness images.** In the six August-harness runs, 159 images (each counted once per question) have only a Weave digest, and every one of the 18 rows has at least one. Where sizes are present, a distinct image averages 1.25e7 bits at GPT-4o's input size and 6.08e7 bits as a file (82 images). Each call's billed prompt tokens would still give the high-detail tile count for these images, which bounds their input size; that bound is not computed. The digest looks like a SHA-256, which would let the GAIA attachment files be matched, but the GAIA dataset is gated behind a login.
- **Images dominate where they occur.** At GPT-4o's high-detail size one image is at most 768 × 2048 pixels, 3.8e7 bits, against 10^4 to 10^5 characters of text per question. The text-only figure is `input_characters` in the CSV.
- **Open Deep Research's image tool is not traced.** Its `visualizer` posts to the OpenAI API outside the traced client ([gaia.md](../gaia.md#helper-models)), so any images it sent are missing from the 16 Open Deep Research rows.
- **Sub-agent harness text** (its system prompt, the task template, planning prompts and follow-ups) is recorded and not counted, because only the web pages and search results it read are outside input. Its planning prompts alone are often larger than the manager's whole input: 37,840 characters in the worked example.
- **The sub-agent's report.** The manager's tool result also carries the sub-agent's own written answer and its tool-call text (`report_other_chars`), and the manager-written task quoted back (`report_echo_task_chars`). Both are counted, as part of a tool result. In the worked example they are 19,234 and 4,493 characters.
- **Sub-agent tool definitions.** The sub-agent is a tool-calling agent whose tool schemas go in the request's `tools` field, outside the message list, so they are left out, as in [swebench.md](swebench.md). The code agent's tool list sits inside its system prompt and is counted.
- **Planning prompts repeat the question and the tool list.** In the o3-mini example, 4018 of the planning prompt's 7463 characters match the system prompt and question in runs of 40 characters or more. They are counted.
- **Failed calls.** Calls that ended in an exception are not counted, matching the tokens. In the Open Deep Research Claude 3.7 Sonnet high run, 9059 calls failed, including every action step of the sub-agent, so that row's sub-agent read nothing from outside.
- **Context rewrites.** A few agent calls do not extend an earlier call's history (at most 77,273 characters over a whole run, in Open Deep Research o4-mini high). Their messages are counted again.
- **Whitespace padding.** HAL's question template pads lines with spaces. 884 of the o3-mini example's 1431 question characters are spaces. They were sent, so they are counted.
