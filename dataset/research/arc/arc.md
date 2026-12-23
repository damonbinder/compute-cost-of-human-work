# ARC-AGI-2 matched human and AI test cases

## reas-arcagi-v2-gpt52-xhigh

One test grid with two independent GPT-5.2 xhigh responses. Select cases having both responses and human task views lasting more than five seconds, following the source protocol. There are 112 such task-test pairs and 849 human observations. Both successful and unsuccessful cases are included. This is a subset comparison, not the official full-benchmark score.

Original AI records: [ARC Prize GPT-5.2 xhigh release](https://huggingface.co/datasets/arcprize/arc_agi_v2_public_eval/tree/main/gpt-5-2-2025-12-11-thinking-xhigh). Original human records: [ARC Prize human testing](https://huggingface.co/datasets/arcprize/arc_agi_2_human_testing). Puzzle definitions: [ARC-AGI-2](https://github.com/arcprize/ARC-AGI-2/tree/main/data/evaluation).

## Matching and weighting

The work unit is a test grid, not a whole task file, which can contain multiple test inputs. Join on task ID and metadata pair_index. Some AI files omit an earlier test case, so array position is not a reliable index. Five responses in four files have shifted positions. The target input in every prompt matches the metadata-selected original puzzle, and all correct flags reproduce against that puzzle's expected output.

A comparison samples from the recorded human observations. Each test case's AI token cost and binary best-of-two result therefore receive weight equal to its human observation count. Human time and success are ordinary means across the 849 human observations. Using the same weights on both sides avoids comparing different mixtures of puzzle difficulty. It does not create 849 independent AI runs: only 224 responses contribute. AI attempts is not_applicable for this normalized benchmark statistic.

The standalone `recompute.py` verifies the exact test-input grid in each prompt, recomputes scores and derives these results. It writes `verified-pairs.json` (every available pair, its included calls, workload and human summary) and `summary.json` (the selected aggregate). It uses the Python standard library and takes the sources directory as its argument:

```sh
python3 -B recompute.py <sources dir>
```

Outputs go beside the script unless `--output-dir` is given.

## Human time

Use the source duration_seconds for views lasting **more than five seconds**, following the [technical report, section 4.3](https://arxiv.org/html/2505.11831v2#S4.SS3). Include unsuccessful sessions and sessions with no submitted answer. Among the selected cases, this removes two zero-duration records and nine additional views of at most five seconds; all eleven have no submission. No upper-duration trimming is applied. Over this row's 112 matched cases the mean is 240.2007502944641 seconds across 849 observations. Source successful-submission counts establish human success, not the fraction with any submission.

### Task-level human time

Every row of `solve-an-arc-agi-2-test-grid` records **255.2105217741936 seconds** across **1240** human views. One task carries one human time. The rows each pair the same work, one ARC-AGI-2 public-evaluation test grid, and a duration computed only over the cases a given model returned two complete responses for would move with the AI's response completeness rather than with the job: 240.20 s over 112 cases for GPT-5.2 xhigh, 252.79 over 153, 249.55 over 152, 249.70 over 139 and 255.21 over 161.

The figure is the view-weighted mean over every public-evaluation test case with human views longer than five seconds, dropping the response-completeness filter from the human side while keeping it on the AI side. Taking the union of the runs' `verified-pairs.json` records gives 161 such cases and 1,240 views, which is exactly the set the GPT-5.4 run covers — every other run's human-view cases are subsets of it — so the pooled mean is that run's 255.2105217741936 seconds. Each row's AI and human *success* percentages still run over that row's own matched cases, because those are the outcomes that were actually paired; only the duration is task-level.

`reas-arcagi-v2-gemini3dt` and `reas-arcagi-v2-grok420` use the same benchmark, case-mix construction, ARC-AGI-2 human study and five-second view filter, and carry this duration too; their derivation is in [arc-modern-remaining.md](../arc-modern/arc-modern-remaining.md).

These are source-recorded task times. Participants sometimes revisited earlier tasks, as described in [section 4.4](https://arxiv.org/html/2505.11831v2#S4.SS4); the released totals do not establish uninterrupted active intervals. Humans may carry an inferred rule between test inputs of the same puzzle, while AI requests start independently. No arbitrary inactivity subtraction is applied to the source timings.

The result concerns the tested ordinary participants using a visual grid editor. They may make several submissions; the source includes counts above two. The benchmark's statement that every retained task was solved by at least two people is not an individual human success rate. The [technical report](https://arcprize.org/blog/arc-agi-2-technical-report) explains that task-curation criterion. The human outcome rate here is calculated directly for the matched cases.

## Compute

Cache reads are not separated in the records. The recipe as first built treated each reported prompt as newly processed. A provider cache hit reduces that parameter-multiplication workload, and the row now credits one ([below](#caching-credited)).

<a id="caching-credited"></a>

**Caching credited.** A row's compute is what the task costs run sensibly, with caching where the provider offered it. Each task's two attempts send one identical prompt, so since 2026-12-22 the second prompt is read from cache and only the first is processed; all output is still counted. The arithmetic is [`recompute_cached.py`](../caching/recompute_cached.py), from this note's own second-prompt-cached sensitivity. The rows' values, with the full-input value in the last column:

| point_id | Processed tokens | compute_flops | Low | High | As run |
|---|---:|---:|---:|---:|---:|
| reas-arcagi-v2-gpt52-xhigh | 117,737 | 3.92e+16 | 1.79e+16 | 8.73e+16 | 4.16e+16 |


Each included case has two distinct response slots. Sum their prompt_tokens and completion_tokens; the latter already contains reasoning_tokens. Across every downloaded non-null response, total_tokens equals prompt plus completion. Reasoning is not added again. The metadata's choices are stored conversation messages, not additional model calls. The source summary's attempts field counts slots, including nulls, and is not a count of executed requests.

The observation-weighted mean is **124,982.54770318021 input-plus-output tokens**: 14,491.674911660777 input plus 110,490.87279151943 completion. The completion count already contains 107,943.59952885748 reasoning tokens. At the shared GPT-5.2 coefficient of 200B FLOPs/token, the parameter term is **2.499650954063604e16 FLOPs**. The coefficient remains an assumed family size, not a provider disclosure. The row's `compute_flops`, 4.163e16, adds the attention term of [the attention correction](../attention-correction.md), 0.6655 of the parameter term. Internal requests without retained usage are not measured by this token recipe.

The archive has 107 task files, 146 array entries and 260 responses. Cases lacking one response are omitted rather than assigning an unobserved second attempt a fabricated counter. Its completeness filter can alter the task mix. No source event logs establish additional failed-call work; the central count follows executed responses.

## Performance

On the common observation-weighted mixture, AI has at least one correct answer in **561/849 = 66.0777%** of weighted cases and humans succeed in **562/849 = 66.1955%** of timed sessions. Classify match. Humans have interactive feedback and potentially more submissions; AI uses two text-grid requests. This is approximate outcome parity under the two recorded protocols, not identical experimental conditions.
