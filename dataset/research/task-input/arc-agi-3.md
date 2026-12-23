# Task input size: ARC-AGI-3 rows

*Created 2026-11-25 15:00.*

`input_bits` counts the text the model was sent from outside, each thing once, at one bit per character. For the nine GPT-6 Astra ARC-AGI-3 rows that text is measured on the 25 public-demo runs of the same configuration and carried over to the semi-private row, the same way the row's tokens are. `input_type` is `variable`, because the number of observations depends on how many actions the solver takes, and `input_evidence` is `transferred`, because the semi-private environments are not public. `arc3_input.py` produces every number below.

## What the model was sent

The replay recording of each public-demo run (`https://arcprize.org/api/recordings/<game_id>/<guid>`, NDJSON) has one line per environment step. A line holds the observation the environment returned after that step: `state`, `levels_completed`, `win_levels`, `available_actions`, the action that produced it (`action_input.id` and its x, y), and `frame`, the list of 64×64 animation grids. For steps chosen by the model, `action_input.reasoning` also carries the provider usage block of that call. The recording does not hold the rendered prompt, so the script renders each observation with the harness's own code ([arc-agi-3-benchmarking at eb6b8cd5](https://github.com/arcprize/arc-agi-3-benchmarking/blob/eb6b8cd5ca8ad001339bb0184fdb979e93031679/benchmarking/agent.py), `build_frame_content`), transcribed exactly:

- `State: <state>` and `Levels completed: <n>`;
- each animation frame as `Frame i:` and 64 lines of `  [c, c, ..., c]`, with more than seven frames subsampled to seven by the harness's `interpolate_frames`;
- `New Level:` before the last frame of the first observation after a level is completed;
- `Available actions:` and one line per action, with RESET added unless the previous action was RESET.

The parts are joined by blank lines into one user message. Both harnesses send that same message. The Standard harness keeps it in a client-side transcript that it trims from the front at 175,000 characters and re-sends in full each call. The Provider Adapter sends it as a new input item, and OpenAI compacts the history. The system prompt is 215 characters on the Standard harness and 114 on the Provider Adapter.

Line 0 is the RESET that starts the run. Every line except the last is rendered and sent once. A NOT_FINISHED observation goes with the next model call. A GAME_OVER observation gets a forced RESET with no call, and the harness buffers it into the next call. The last line follows the final action and is never sent. Retries resend the same message and are counted once. A per-environment figure is therefore the system prompt plus the sum of the rendered observations. The model's replies and reasoning, the history the Standard harness re-sends, and the Provider Adapter's compaction items are excluded. An observation identical to an earlier one is still a new observation and is counted.

## The rendering matches the provider's token counts

Three checks, on all 225 runs:

- **Calls and tokens.** Model calls, lines and gross input tokens match the recorded usage counters for every run, with zero mismatches. Model calls per configuration (6,481 to 15,807) match the donor table in [arc-agi-3.md](../arc-agi-3.md#the-donor-measured-per-call-usage-on-the-public-demo-set).
- **First call.** The first call carries the system prompt and one rendered observation. Where that observation is one frame it measures 12,421 to 12,447 tokens, against the 12,424 to 12,468 the study note reports. Where it is two frames it measures 24,791 to 24,820.
- **Per-turn growth.** On the 19,183 calls that extend the previous call's cached prompt by one to seven new frames, without trimming or compaction, input grows by a median of 12,363 to 12,443 tokens per rendered frame. The growth tracks the number of frames the script renders after subsampling, so the harness's frame count per turn is reproduced. A Standard call that follows a GAME_OVER carries 9 new frames (the 7-frame GAME_OVER animation, then the 2-frame RESET). The trimmer usually cuts the history to those two messages, and 163 of the 192 such calls measure 111,000 to 113,000 tokens, which is 9 frames. The rest are larger because some history survived.

A frame block is 12,488 characters when every cell is a single digit. Each colour 10 to 15 adds one character but no token, so the block length varies by environment: the 12,608 in the study note is one example, and the mean over all sent frames is 12,925 to 13,438 per configuration. Token counts barely move with this, so the characters-to-tokens ratio of a one-frame turn runs from 0.74 to 0.98.

## One environment, turn by turn

FT09 under the Provider Adapter at max effort, won in 75 actions over 6 levels:

| Step | Content | Characters |
|---|---|---:|
| System prompt | sent once | 114 |
| Line 0, after the starting RESET | header, 1 frame, `- ACTION6 x y ...` | 12662 |
| Lines 1 to 74, 69 one-frame turns | header, 1 frame, RESET and ACTION6 | 12670 to 13766 each |
| 5 level-completion turns | header, 2 frames (the solved board, then `New Level:` and the new board), actions | 25261 to 27085 each |
| Line 75, after the winning action | not sent | 0 |
| Total | 75 observations, 80 frames | 1054015 |

The one-frame turns grow from 12,670 to 13,766 characters over the run because later levels use more colours 10 to 15. Over the same run the provider counted 9,161,878 gross input tokens, because each call re-reads the whole growing history.

## Per configuration, on the public demo

Turns are observations sent (model calls plus GAME_OVER observations). Frames per turn are after the harness's seven-frame subsampling.

| Configuration | Model calls | GAME_OVER observations | Turns/env, mean | Turns/env, median | Turns/env, min | Turns/env, max | Frames/turn, mean | Turns with 1 frame, share | Turns with 2–6 frames, share | Turns with 7 frames, share | New characters/env, mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Provider Adapter high | 7078 | 7 | 283.4 | 228 | 75 | 770 | 2.503 | 0.622 | 0.197 | 0.181 | 9555669 |
| Provider Adapter max | 6481 | 4 | 259.4 | 217 | 75 | 738 | 2.490 | 0.622 | 0.200 | 0.178 | 8716065 |
| Provider Adapter xhigh | 6810 | 7 | 272.7 | 208 | 75 | 716 | 2.481 | 0.618 | 0.206 | 0.176 | 9117584 |
| Provider Adapter medium | 7014 | 7 | 280.8 | 236 | 75 | 737 | 2.471 | 0.622 | 0.204 | 0.174 | 9340765 |
| Provider Adapter low | 7587 | 8 | 303.8 | 234 | 77 | 809 | 2.479 | 0.619 | 0.206 | 0.175 | 10151450 |
| Provider Adapter none | 8184 | 13 | 327.9 | 226 | 89 | 1314 | 2.368 | 0.599 | 0.243 | 0.157 | 10398821 |
| Standard max | 10816 | 88 | 436.2 | 293 | 75 | 1032 | 2.099 | 0.729 | 0.138 | 0.133 | 11950301 |
| Standard xhigh | 15807 | 111 | 636.7 | 296 | 75 | 1944 | 2.003 | 0.760 | 0.116 | 0.124 | 16578564 |
| Standard high | 14034 | 107 | 565.6 | 357 | 75 | 1624 | 2.095 | 0.718 | 0.147 | 0.135 | 15423656 |

Seven-frame turns are concentrated in a few animation-heavy environments. At Provider Adapter max, G50T and TU93 send seven frames on all but two or three turns, and BP35 and LF52 send no one-frame turns. Frames per turn therefore vary far more between environments than between configurations.

## Carry-over to the semi-private rows

Each row's tokens are its published semi-private cost converted to gross input tokens with ratios measured on the public-demo runs of the same configuration, pooled over the 25 runs ([arc-agi-3.md](../arc-agi-3.md#the-inversion)). The input figure follows the same route. The pooled ratio of new characters to gross input tokens on the public demo multiplies the row's semi-private gross input per environment from that inversion:

| Point | New characters per gross input token, public demo | Semi-private gross input tokens/env | input_characters = input_bits | Public-demo mean, for comparison |
|---|---:|---:|---:|---:|
| game-arcagi3-astra-pa-high | 0.26510 | 34054888 | 9027950 | 9555669 |
| game-arcagi3-astra-pa-max | 0.26806 | 31341787 | 8401561 | 8716065 |
| game-arcagi3-astra-pa-xhigh | 0.26431 | 32886966 | 8692477 | 9117584 |
| game-arcagi3-astra-pa-medium | 0.26226 | 34063396 | 8933352 | 9340765 |
| game-arcagi3-astra-pa-low | 0.26146 | 37770520 | 9875365 | 10151450 |
| game-arcagi3-astra-pa-none | 0.24739 | 41171264 | 10185162 | 10398821 |
| game-arcagi3-astra-std-max | 0.19343 | 46544297 | 9003168 | 11950301 |
| game-arcagi3-astra-std-xhigh | 0.18114 | 66367159 | 12021563 | 16578564 |
| game-arcagi3-astra-std-high | 0.19131 | 73065478 | 13978217 | 15423656 |

The ratio is stable for the same reason the cached share is. Gross input per call is set by the harness's context cap, and new characters per call are set by frames per turn. On the Provider Adapter rows the two routes agree within 5%. On the Standard rows the transferred figure is 9% to 27% below the public-demo mean, because the inversion finds less work per semi-private environment than per public one (the cost cross-check in [arc-agi-3.md](../arc-agi-3.md#cross-checks)).

`input_bits_low` and `input_bits_high` are blank. The public-demo figures are exact counts of rendered text. The row figures carry the same donor-mix transfer as the row's tokens, and no bounded range was argued for it.

## Reproduction

```
python3 -B research/task-input/arc3_input.py stream
python3 -B research/task-input/arc3_input.py summarize
```

`stream` reads `research/arc-agi-3/astra-public-demo-runs.csv`, streams the 225 recordings of the nine configurations (3.7 GB, three at a time, nothing saved), and writes per-run counts. `summarize` reads those counts and the inversion and writes the per-row values.

## Carry-over to the 2026-11 rows

The 41 further ARC-AGI-3 rows in `research/arc-agi-3-2026-11.md` take their input the same way. Their per-run counts come from the same `stream_run`, called by `research/arc-agi-3-2026-11/stream_runs.py` over the 25 public-demo runs of each of the 41 configurations. Per configuration the pooled ratio of new characters (system prompt included) to gross input tokens multiplies the row's semi-private gross input per environment from that note's cost inversion. The inversion writes counted tokens, gross input × (1 − cached share + output per gross input), so `arc3_2026_11_input.py` recovers gross input from the row's `tokens` and the same 25 runs' counters. `input_type` is `variable` and `input_evidence` `transferred`, as for the nine rows above. The Sonnet 5.5 Provider Adapter xhigh row uses the sessions tagged `-a-xhigh`, as its compute does.

| Point | New characters per gross input token, public demo | Semi-private gross input tokens/env | input_bits | Public-demo mean, for comparison |
|---|---:|---:|---:|---:|
| game-arcagi3-sonnet55-pa-xhigh | 0.22263 | 63554530 | 14149223 | 14224373 |
| game-arcagi3-gpt61sol-pa-high | 0.25952 | 48920882 | 12695823 | 10147926 |
| game-arcagi3-gpt61sol-pa-low | 0.24007 | 59398569 | 14260035 | 11566326 |
| game-arcagi3-gpt61sol-std-max | 0.18506 | 64697603 | 11972824 | 10675774 |
| game-arcagi3-gpt61sol-pa-max | 0.26976 | 34379638 | 9274377 | 10074146 |
| game-arcagi3-gpt61sol-pa-medium | 0.24833 | 52413505 | 13015679 | 10281057 |
| game-arcagi3-gpt61sol-pa-xhigh | 0.26797 | 39456191 | 10572961 | 10509520 |
| game-arcagi3-gemini4argon-pa-high | 0.23151 | 40135955 | 9291895 | 8744827 |
| game-arcagi3-gemini4argon-std-low | 0.18772 | 50707194 | 9518731 | 10166383 |
| game-arcagi3-gemini4argon-pa-low | 0.23183 | 41979292 | 9731957 | 10133153 |
| game-arcagi3-gemini4argon-std-medium | 0.19653 | 54033302 | 10619221 | 8862365 |
| game-arcagi3-gemini4argon-pa-medium | 0.24040 | 43831306 | 10537229 | 11210474 |
| game-arcagi3-fable52-std-high | 0.23098 | 52917774 | 12222888 | 8290567 |
| game-arcagi3-fable52-pa-high | 0.24667 | 40961477 | 10103914 | 9814629 |
| game-arcagi3-fable52-std-low | 0.18415 | 77211715 | 14218176 | 15704139 |
| game-arcagi3-fable52-pa-low | 0.25432 | 61146618 | 15550523 | 12639284 |
| game-arcagi3-fable52-std-max | 0.21625 | 26352350 | 5698586 | 5532023 |
| game-arcagi3-fable52-pa-max | 0.23467 | 36281185 | 8513956 | 8371783 |
| game-arcagi3-fable52-std-medium | 0.19372 | 63004541 | 12205412 | 8657191 |
| game-arcagi3-fable52-pa-medium | 0.24055 | 48100727 | 11570791 | 10758318 |
| game-arcagi3-fable52-std-xhigh | 0.21917 | 45524354 | 9977701 | 7559257 |
| game-arcagi3-fable52-pa-xhigh | 0.24202 | 39812216 | 9635409 | 9162101 |
| game-arcagi3-gemini4carbon-pa-high | 0.23155 | 36825967 | 8527100 | 9173607 |
| game-arcagi3-gemini4carbon-std-low | 0.18009 | 62731992 | 11297359 | 11792687 |
| game-arcagi3-gemini4carbon-pa-low | 0.22551 | 38311993 | 8639560 | 7759913 |
| game-arcagi3-gemini4carbon-std-medium | 0.19091 | 62365090 | 11906388 | 10362339 |
| game-arcagi3-gemini4carbon-pa-medium | 0.23668 | 39947509 | 9454623 | 9280452 |
| game-arcagi3-gpt62astra-std-high | 0.18331 | 84723732 | 15530409 | 15412980 |
| game-arcagi3-gpt62astra-pa-high | 0.26810 | 31743711 | 8510619 | 9032418 |
| game-arcagi3-gpt62astra-pa-low | 0.26279 | 55735872 | 14646787 | 12216750 |
| game-arcagi3-gpt62astra-std-max | 0.22233 | 64813517 | 14409929 | 15025504 |
| game-arcagi3-gpt62astra-pa-max | 0.26838 | 29407366 | 7892224 | 8398337 |
| game-arcagi3-gpt62astra-pa-medium | 0.25083 | 38190305 | 9579394 | 8650954 |
| game-arcagi3-gpt62astra-std-xhigh | 0.17500 | 79504187 | 13913294 | 14674343 |
| game-arcagi3-gpt62astra-pa-xhigh | 0.26851 | 30251351 | 8122717 | 8718921 |
| game-arcagi3-gpt62sol-pa-high | 0.26792 | 51221743 | 13723173 | 12463102 |
| game-arcagi3-gpt62sol-pa-low | 0.19561 | 69916069 | 13676165 | 13546219 |
| game-arcagi3-gpt62sol-std-max | 0.19728 | 55087094 | 10867425 | 10452063 |
| game-arcagi3-gpt62sol-pa-max | 0.26592 | 41151867 | 10942904 | 9765282 |
| game-arcagi3-gpt62sol-pa-medium | 0.27780 | 63255383 | 17572315 | 15534082 |
| game-arcagi3-gpt62sol-pa-xhigh | 0.27341 | 42583643 | 11642942 | 11223674 |

The GPT-6.2 rows above, and `game-arcagi3-astra-std-max` in the first table, are at the costs of ARC's 2026-12-21 payload (`../arc-agi-3-2026-12.md#gpt-6-2-repricing`).

Reproduce with `python3 -B research/task-input/arc3_2026_11_input.py points.csv <per-run counts CSV from stream_runs.py> <out.csv>`.
