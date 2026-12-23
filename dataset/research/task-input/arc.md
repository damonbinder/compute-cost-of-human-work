# Task input size: ARC rows

*Created 2026-11-25 14:12.*

`input_bits` counts the text the model was sent, at one bit per character. For ARC-AGI-1 and ARC-AGI-2 that text is a single prompt per call, rebuilt from the public puzzle grids and checked against the prompts actually sent. Each row uses the same test grids and the same human-session weights as its own human time and tokens. `arc_input.py` produces every number below.

## What is counted

The ARC Prize benchmarking harness sends one user message per call. It has three instruction sentences, then each training pair as `--Example i--` with `INPUT:` and `OUTPUT:` and the grid written as a Python-style list of lists (`[[0, 0, 8], ...]`), then the test input between `--Test Input--` and `--End of Test Input--`, then `Your response:`. The script rebuilds this string for every test input of the 400 [ARC-AGI-1 evaluation puzzles](https://github.com/fchollet/ARC-AGI/tree/399030444e0ab0cc8b4e199870fb20b863846f34/data/evaluation) and the 120 [ARC-AGI-2 evaluation puzzles](https://github.com/arcprize/ARC-AGI-2/tree/f3283f727488ad98fe575ea6a5ac981e4a188e49/data/evaluation). Both repositories are read in memory at those commits.

The reconstruction was checked in two ways:

- **Full text.** 997 ARC-AGI-2 prompts from the GLM-5, DeepSeek-V3.2 and Kimi K2.5 run files match the rebuilt string character for character, each for exactly one test input.
- **SHA256.** For ARC-AGI-1 the comparison is against each response's recorded prompt hash. Every response in every dataset row's included set matches: 9,420 ARC-AGI-1 responses across the 12 rows and 600 ARC-AGI-2 responses for the Deep Think and Grok 4.20 rows. The four other ARC-AGI-2 rows have no recorded prompt hashes. They come from the same harness and their per-row prompt-token means are close to the matched runs, but their text is not individually verified.

The QwQ-32B run (not a dataset row) used an earlier harness version and its hashes do not match. Every row in the dataset used the later template.

Each row's work unit is two independent calls with an identical prompt. The figure below is one prompt, which is the information the solver receives; the solver physically receives it twice.

## Weights

ARC-AGI-1 rows use the H-ARC timed sessions per puzzle (first test input only), restricted to the puzzles with a complete AI pair in that row, exactly as in each row's source note. The script checks that the weights sum to the row's `human_attempts`. Over all 400 puzzles the prompt averages 5,642 characters unweighted and 5,409 weighted by sessions. Puzzles with more sessions are smaller on average, which explains the gap.

ARC-AGI-2 rows record a task-level human time over 161 test cases and 1,240 views (see [arc.md](../arc/arc.md#task-level-human-time)), while their tokens use each row's own completed cases. The CSV uses the task-level set, weighted by views. Each row's own-case figure is given alongside.

## Per-row values

| Point | Test grids | Human weights | Characters per prompt | Own-case characters |
|---|---:|---:|---:|---:|
| reas-arcagi-v1-dsv32 | 374 | 3826 | 5432.5 | — |
| reas-arcagi-v1-sonnet45-32k | 400 | 4091 | 5409.3 | — |
| reas-arcagi-v1-gpt52-high | 400 | 4091 | 5409.3 | — |
| reas-arcagi-v1-gemini3pro | 399 | 4082 | 5410.3 | — |
| reas-arcagi-v1-gpt54-high | 400 | 4091 | 5409.3 | — |
| reas-arcagi-v1-kimi-k25 | 395 | 4041 | 5396.9 | — |
| reas-arcagi-v1-opus46-max | 400 | 4091 | 5409.3 | — |
| reas-arcagi-v1-opus46-low | 398 | 4071 | 5407.9 | — |
| reas-arcagi-v1-opus48-max | 383 | 3945 | 5199.6 | — |
| reas-arcagi-v1-gpt52-xhigh | 379 | 3901 | 5314.9 | — |
| reas-arcagi-v1-grok420 | 400 | 4091 | 5409.3 | — |
| reas-arcagi-v1-gemini3dt | 382 | 3923 | — | — |
| reas-arcagi-v2-gpt52-xhigh | 161 | 1240 | 8285.6 | 8016.8 |
| reas-arcagi-v2-gpt52-high | 161 | 1240 | 8285.6 | 8189.1 |
| reas-arcagi-v2-opus46-max | 161 | 1240 | 8285.6 | 8352.7 |
| reas-arcagi-v2-gpt54-high | 161 | 1240 | 8285.6 | 8285.6 |
| reas-arcagi-v2-grok420 | 161 | 1240 | 8285.6 | 8285.6 |
| reas-arcagi-v2-gemini3dt | 161 | 1240 | — | — |

`input_bits` equals the character count. `input_evidence` is `exact` because the counted text is the text that was sent, verified as above.

The two Gemini 3 Deep Think rows are blank. These requests enabled `code_execution`, so code output went back to the model, and those transcripts were not exported. Their prompt alone is 5147.3 characters (v1, own 382 puzzles) and 8285.6 (v2 task-level; 8186.2 over its own 139 cases).

## ARC-AGI-3

The ARC-AGI-3 rows are counted from the streamed public-demo recordings in [arc-agi-3.md](arc-agi-3.md); the ARC-AGI-3 lines `arc_input.py` writes are blank.
