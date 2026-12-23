# ARC-AGI-2: GPT-5.2 inference budgets

Cache reads are not separated in the source records. The recipe as first built treated each reported prompt as newly processed. A provider cache hit reduces that parameter-multiplication workload, and the GPT-5.2 high row now credits one ([below](#caching-credited)).

<a id="caching-credited"></a>

**Caching credited.** A row's compute is what the task costs run sensibly, with caching where the provider offered it. Each task's two attempts send one identical prompt, so since 2026-12-22 the second prompt is read from cache and only the first is processed; all output is still counted. The arithmetic is [`recompute_cached.py`](../caching/recompute_cached.py), from this note's own second-prompt-cached sensitivity. The rows' values, with the full-input value in the last column:

| point_id | Processed tokens | compute_flops | Low | High | As run |
|---|---:|---:|---:|---:|---:|
| reas-arcagi-v2-gpt52-high | 83,689 | 2.49e+16 | 1.11e+16 | 5.66e+16 | 2.71e+16 |


One new output grid, with two independent responses at high reasoning effort. The record uses the same joining, duration filter and weighting procedure as the [xhigh record](../arc/arc.md#reas-arcagi-v2-gpt52-xhigh). It includes all its own complete-response cases with human observations, so its case set differs from the xhigh row's.

Original human records: https://huggingface.co/datasets/arcprize/arc_agi_2_human_testing ; original puzzles: https://github.com/arcprize/ARC-AGI-2/tree/main/data/evaluation . The AI run folder is linked below.

Human time is the arithmetic mean of source duration_seconds for Public Eval task views >5 seconds, following https://arxiv.org/html/2505.11831v2#S4.SS3 . Include failures and no-submission views above that threshold; apply no upper trimming. The source allows revisits and rule reuse across test inputs, so these recorded task durations need not be uninterrupted work. Humans use a visual editor with feedback and can submit more than two answers. Human skill is typical, not expert by virtue of eventual puzzle success.

Join each non-null AI response by metadata.task_id and pair_index. Parse the actual test grid in the prompt and assert equality with the original puzzle input; recompute correctness from output grids. Require both distinct response slots for each included case. Count prompt_tokens plus completion_tokens once; reasoning is already inside completion. The metadata choices array stores messages, not extra calls. Native totals and reasoning decomposition agree on every response. Missing response slots exclude the corresponding case.

Each case receives weight equal to its included human-view count. This common weighting is applied to AI cost and AI best-of-two success; the human axes/outcome use ordinary observation means. A normalized benchmark observation does not imply an independently observed AI-attempt count equal to the human sample size: ai_attempts is not_applicable. FLOPs equal the mean tokens times the GPT-5.2 coefficient of 200B FLOPs/token. The parameter count is an undisclosed-size prior, and the attention shape behind `research/attention-correction.md` is assumed.

To reproduce from the dataset directory: `python3 research/arc-settings/recompute.py SOURCE_DIR --effort high --output-dir NEW_OUTPUT_DIR`, where the source directory holds the human records, puzzles and run folder above. Only the Python standard library is required. The script writes `summary.json` and `verified-pairs.json` with the complete derivation.

## reas-arcagi-v2-gpt52-high

Original run: https://huggingface.co/datasets/arcprize/arc_agi_v2_public_eval/tree/main/gpt-5-2-2025-12-11-thinking-high . 119 task files contain 322 non-null responses and 8 null slots. No metadata/array-index mismatches found; all actual prompt grids and outcome flags checked.

Selected 153 cases, 306 AI responses and 1178 human views; the mean over those views is 252.788669779 seconds, 19 brief/zero views excluded. The row records the task-level 255.2105217741936 seconds over 1240 views instead, per [arc.md](../arc/arc.md#task-level-human-time); the success percentages below stay on these 153 cases. Input 14939.918505942 + completion 76219.089134126 = 91159.007640068 tokens; completion contains 73650.281833616 reasoning tokens. FLOPs 1.8231801528e+16.

AI weighted successes 442/1178 (37.52%); human 735/1178 (62.39%). Classify below.
