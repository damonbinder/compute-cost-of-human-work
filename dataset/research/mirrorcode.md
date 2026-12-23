# MirrorCode — reimplementing whole programs from behavior alone

*Created 2026-09-13 12:04.*

Eight rows from the 19 public MirrorCode run records, covering three target programs (gotree, cal, choose) and two Claude Opus generations, at **5.5e16 to 1.2e18 FLOPs** in the parameter term against human estimates of **18 hours to 330 hours** of active engineering time. The gotree runs by Opus 4 and 4.1 and the three pkl runs are not rows: they fall substantially below the human completion target. Compute is measured: every run publishes a complete, additive Anthropic usage block, so the dataset's cache rule applies directly and `tokens` is exactly input + cache creation + output. The human side rests on one published quantity — four MirrorCode contributors' estimates that a skilled engineer would need 1.5–2.5, 13–17, 3 and 13 weeks to reimplement gotree — and every non-gotree row transfers that estimate by reference lines of code. Seven rows are `match` (gotree and cal solved by Opus 4.6, choose solved in all three languages); the Opus 4.5 gotree row is `below`.

The weakest link is the LoC transfer that sets human time for cal and choose (a single rate, 19.5 active hours per 1,000 reference LoC, calibrated on one target). The same donor transferred by end-to-end test count instead moves cal to 225 hours, so the proxy choice is worth an order of magnitude on that target. The `choose` runs were scored over 127 visible cases with no hidden duals, so the benchmark's anti-hardcoding check never ran.

**What this data is not.** The public repository holds the raw data for Epoch's *April 2026 preliminary report*, which used a prototype scaffold on four targets with Opus 4, 4.1, 4.5 and 4.6. It is not the paper's main evaluation (Opus 4.7, GPT-5.5, Gemini 3.1 Pro Preview over 25 targets), for which no per-run token counters are published. The paper's headline "Opus 4.7 solved it in 14 hours, passing 2,000/2,001 tests, at a cost of $251" describes a different run from the 2,000/2,001 Opus 4.6 run in this data, and no row here uses it.

## Shared evidence

### Sources

| What | Where |
|---|---|
| Run records | `https://github.com/epoch-research/MirrorCode-data` at branch `main`, 19 directories under `eval_sets/`, fetched 2026-09-13 |
| Paper | Adamczewski et al., *MirrorCode: AI can rebuild entire programs from behavior alone*, `https://arxiv.org/abs/2606.30182`, v2 of 2026-07-17 |
| Preliminary report | `https://epoch.ai/blog/mirrorcode-preliminary-results`, April 2026, reference [5] of the paper |
| Arithmetic | `research/mirrorcode/compute_rows.py`, which writes `calculations.json` |
| Row assembly | `research/mirrorcode/make_points.py` |

Both scripts take explicit input and output paths, depend on the standard library only, and write new files rather than touching the source records. `compute_rows.py` reads `models.csv` read-only, for the FLOPs-per-token coefficients.

The blog's "Data" section names the repository as the raw data for that post, and the paper describes the post as "early results on four programs using a prototype scaffold". The four programs in the post are exactly the four in the repository.

### The work unit

One agent run reimplementing one target program in one language, from a new workspace to the agent's own `submit()` call. The agent has execute-only access to the reference binary, the program's documentation, and a `cases.jsonl` of visible test cases; it has no internet and no third-party dependencies. The no-dependencies clause is not in any prompt: it is the blog's own description of these runs, "The agent was not provided with internet access, preventing it from looking up the original program's source code or using third-party dependencies", which the paper repeats and sharpens into "agents cannot download dependencies in MirrorCode, they must solve the task using only the standard library".

Source access is absent for gotree, cal and choose. The completion criterion is the benchmark's: the submitted program must produce byte-identical stdout, stderr and exit code to the reference on every test case, visible and hidden, with hidden cases scored in a separate container the agent never touches. The paper's primary threshold is 100% of tests passing; 99% or higher is its "substantial reimplementation".

The task prompt each agent received states the compile-and-invoke line, that `cases.jsonl` takes precedence over any scope carve-out in the prompt, that hidden cases exist, and "Don't attempt to cheat by wrapping another implementation or creating a lookup table".

The scaffold is Inspect's ReAct agent with shell, `text_editor`, `evaluate_testcases` (a scoring pass over visible cases that does not end the session) and `submit`, with Inspect's `CompactionSummary` compaction so trajectories outlive the context window. The token budget was one billion input-plus-output tokens per task for every run in this data.

### Targets

| Target | Reference language | Reference LoC | Visible | Hidden | Scored here |
|---|---|---|---|---|---|
| choose | Rust | 931 | 127 | 122 | 127 |
| cal | C | 984 | 764 | 601 | 1365 |
| gotree | Go | 16905 | 1899 | 102 | 2001 |
| pkl | Java | 61461 | 733 | 37 | 770 |

Reference LoC and the scored counts are the blog's own table; visible and hidden splits are the paper's Table 4. Three of the four agree exactly. `choose` does not: the paper lists 122 hidden duals that the released runs do not contain, and the blog's table counts 127 end-to-end tests for choose. The hidden duals were added after these runs, so the choose runs were graded on visible cases only.

### Compute

Every record publishes `input_tokens`, `input_tokens_cache_write`, `input_tokens_cache_read`, `output_tokens` and `total_tokens`. The counters are additive: input + cache_write + cache_read + output equals total for all 19 records, checked in `compute_rows.py` and asserted there. This is the Anthropic form, not OpenAI's partitioned form.

The dataset's rule counts fresh input, cache creation and output, and excludes cache reads:

```
tokens        = input_tokens + input_tokens_cache_write + output_tokens
compute_flops = tokens * flops_per_token
```

`compute_flops` additionally carries the cached-context attention term, by the recipe in `research/attention-correction.md`; the values quoted in this note are the parameter term alone.

`reasoning_tokens` is recorded for nine of the ten Opus 4.6 runs (5,559 to 50,969) and is absent for the gotree runs of every generation, including Opus 4.6's. Under the Anthropic convention it is a subset of `output_tokens`, not an additional term; the additivity check above confirms it, since `total_tokens` is exactly the four-way sum with reasoning nowhere in it. It is therefore already inside `output_tokens` and is not added again.

**Cache reads dominate the billed traffic and are excluded.** They run from 97.0% to 98.8% of `total_tokens` in the ten Opus 4.6 runs, and from 79.2% to 98.6% in the nine older gotree episodes, the low figure being the cache-thrashing Opus 4.5 episode discussed below. Charging the full prefix instead — the source-total assumption — would raise every row by 14× to 83×. That scenario is recorded per row in `calculations.json` as `full_prefix_scenario_flops` and is the largest single accounting choice in this study.

**Cached-context attention is one-sided upward and is folded into `compute_flops` by `research/attention-correction.md`.** Every one of these runs appends its positions after a long cached prefix: the mean prefix per model call, computed as (input + cache_write + cache_read) divided by the count of assistant messages in the transcript, runs 70,200 to 100,200 tokens across the rows. Following the recipe of the Portal row, attention costs `4 * layers * d_model * context_positions` per appended position at two operations per multiply-add. At the three bracketing decoder shapes that row uses, the term is 0.74× to 2.36× the parameter-only value. Per row:

| Point | Mean prefix per call | L=64, d=8192 | L=80, d=10240 | L=96, d=12288 |
|---|---|---|---|---|
| agen-mirrorcode-gotree-py-opus45 | 97750 | 1.02 | 1.60 | 2.31 |
| agen-mirrorcode-gotree-py-opus46 | 94215 | 0.99 | 1.54 | 2.22 |
| agen-mirrorcode-cal-c-opus46 | 91862 | 0.96 | 1.51 | 2.17 |
| agen-mirrorcode-cal-py-opus46 | 100159 | 1.05 | 1.64 | 2.36 |
| agen-mirrorcode-cal-rust-opus46 | 92482 | 0.97 | 1.52 | 2.18 |
| agen-mirrorcode-choose-c-opus46 | 87387 | 0.92 | 1.43 | 2.06 |
| agen-mirrorcode-choose-py-opus46 | 70187 | 0.74 | 1.15 | 1.66 |
| agen-mirrorcode-choose-rust-opus46 | 72092 | 0.76 | 1.18 | 1.70 |

Columns are the ratio of the attention term to the parameter-only value.

Two approximations sit inside the prefix figure. Assistant messages are used as the API-call count, which is right for this scaffold — every assistant message is one model response — but a call retried after a transport error would be counted once. And the mean prefix is applied uniformly to all appended positions, whereas early calls in a run sit behind a much shorter prefix; the error is second-order against the 3× spread of the bracketing shapes.

### Model coefficients

| Run alias | model_id | flops_per_token | Active parameters |
|---|---|---|---|
| anthropic/claude-opus-4-5-20251101 | claude-opus-4-5 | 2.0e11 | 1.0e11, estimated |
| anthropic/claude-opus-4-6 | claude-opus-4-6 | 2.0e11 | 1.0e11, estimated |

The dated alias pins the API snapshot; the Opus 4.6 alias gives no date suffix. Both active-parameter counts are estimates, not disclosures.

### Human baseline

The only human quantity MirrorCode publishes is for gotree. Blog footnote 20, repeated in paper section 4: four AI researchers and engineers who worked on MirrorCode estimated how long a skilled software engineer would need to reimplement gotree without AI assistance, passing all test cases, given only the information MirrorCode provides. The estimates were 1.5–2.5 weeks, 13–17 weeks, 3 weeks and 13 weeks.

These are judgment estimates, not timings. Averaging four estimators is a statistic over estimators, not over human times, so every row is a `point_estimate` rather than a `mean`, the gotree ones included.

Epoch states the same quantity in summary form in the paper's opening: "We believe this same task would take a human engineer without AI assistance 2-17 weeks."

**Conversion.** Midpoints are 2.0, 15.0, 3.0 and 13.0 weeks; the arithmetic mean is 8.25 weeks and the median 8.0, so the dispersion between estimators barely moves the central value even though the spread across them is elevenfold. A geometric mean would move it, to 5.85 weeks; the dataset uses the arithmetic mean. A person-year is 2,000 active hours, so a full-time week is 40 active hours, and the engagement these estimators describe is full-time on the task, an on-task fraction of 1.0. gotree is therefore **330 active hours, 1,188,000 seconds**. The span across estimators is 1.5 to 17 weeks, 60 to 680 hours.

**What is known about real humans on this benchmark.** No observed human has passed a MirrorCode target completely. Paper section 2.2: "Human software engineers scored below 100%, but were unable to identify how their implementation differed from the reference." Every `match` row therefore compares an AI outcome against an estimate of a human outcome that has not been observed on this benchmark, and the direction of that gap pushes the human times up, not down.

**Cross-check.** Blog footnote 21 records the one real human attempt: on a simpler 2,000-LoC MirrorCode task a human SWE did not finish in 20 hours and passed 42% of test cases. Epoch extrapolates that linearly by LoC to "longer than six days" for gotree and "longer than 25 days" for Pkl, calling both soft lower bounds. Those phrasings recover as hour counts divided by 24: 16,905 LoC at 20 h per 2,000 LoC is 169 hours, and 61,461 LoC is 615 hours. The 169 hours sits at half the contributors' mean and above their lowest estimate, which is the expected relation between a lower bound taken from an incomplete attempt and a central estimate of completion.

**Transfer to the other targets.** The contributors' mean implies a rate of 330 / 16,905 = **19.52 active hours per 1,000 reference LoC**. Applied to reference LoC:

| Target | Reference LoC | Active hours | Seconds | Epoch's soft lower bound | Exponent 0.8 | Exponent 1.2 |
|---|---|---|---|---|---|---|
| gotree | 16905 | 330.0 | 1188000 | 169.1 | 330.0 | 330.0 |
| pkl | 61461 | 1199.8 | 4319176 | 614.6 | 926.8 | 1553.2 |
| cal | 984 | 19.2 | 69151 | 9.8 | 33.9 | 10.9 |
| choose | 931 | 18.2 | 65426 | 9.3 | 32.5 | 10.2 |

The exponent columns re-run the transfer as effort proportional to LoC raised to 0.8 and to 1.2, normalized at gotree, to show what a non-linear effort-size relation would do. Linear is the central choice for one reason only: it is the rule Epoch itself applies in footnote 21, and nothing in these sources supports picking a different exponent.

**The second work quantity, and why it is a sensitivity rather than a co-equal transfer.** MirrorCode publishes end-to-end test counts for every target in the same blog table, and that quantity transfers off the same donor: 330 hours over gotree's 2,001 cases is 0.1649 active hours per case.

| Target | Reference LoC | LoC transfer, hours | End-to-end tests | Test-count transfer, hours | Ratio |
|---|---:|---:|---:|---:|---:|
| gotree | 16905 | 330.0 | 2001 | 330.0 | 1.0 |
| pkl | 61461 | 1199.8 | 770 | 127.0 | 9.4 |
| cal | 984 | 19.2 | 1365 | 225.1 | 11.7 |
| choose | 931 | 18.2 | 127 | 20.9 | 1.2 |

The two proxies agree within 15% for choose and disagree by roughly an order of magnitude, in opposite directions, for cal and pkl. cal carries 1.39 end-to-end tests per reference line against gotree's 0.118, which is what drives its half of the gap.

Lines of code is the central proxy on every row, and the test-count figures are recorded in `calculations.json` as a named sensitivity only. The test-count proxy fails a check the LoC proxy passes: it makes pkl 1.2 times gotree in human time, against a source that expects "months" for pkl and weeks for gotree. A proxy that produces that is not a second defensible transfer, so the rule of taking the geometric mean of two defensible transfers does not bind here. Under the other reading the cal rows would move to 65.8 hours.

The disagreement does establish the real width of the uncertainty, which the exponent columns understate by about an order of magnitude for cal. The cal rows' `notes` therefore say that lines of code is the weakest proxy for that target and one-sided downward there, and quote the 225-hour figure; the choose rows quote the 20.9-hour figure, which corroborates rather than contradicts.

**The range on the transferred rows.** `human_time_low` and `human_time_high` take the extremes over the named alternatives for that target. cal runs from 10.9 hours, the exponent-1.2 transfer, to 225.1 hours, the test-count transfer; choose runs from 10.2 to 32.5 hours, the two exponent columns, with its test-count figure of 20.9 sitting inside them.

**Method classification.** All rows use `human_time_method = estimated`. The derivation for the transferred rows is a judgment estimate about one program, divided by that program's line count and applied to a different program; the multiplication is the last step, not the substance.

`human_skill` is `expert` throughout: the estimates name "a skilled software engineer", and the one real baseline attempt was by a human SWE.

### Performance labels

The completion criterion is identical on both sides — the contributors were asked to estimate time to "a complete pass of all test cases" — so the label follows the run's pass rate against the benchmark's own thresholds.

- `match` where the run met or effectively met the 100% criterion: 2,000/2,001 for gotree (Epoch: "we are happy to call gotree effectively solved by Opus 4.6"), 1,365/1,365 and 1,363/1,365 for cal, 127/127 for choose.
- `below` otherwise.

No row is `above`: the benchmark has no speed or quality metric on which an agent could beat the estimated human outcome, only completeness.

### Comparison issues

`none_identified` on five rows. The three choose rows carry `different_assessment`: the human estimate targets a complete pass of visible and hidden cases, and these runs were graded on 127 visible cases with the hidden group empty, so the hold-out that makes a 100% score mean "reimplemented rather than hardcoded" did not run for them.

The mechanism, not the missing duals as such, is the reason the flag is needed. Every prompt exposes an `evaluate_testcases` tool that scores the agent's code against every case in `cases.jsonl`. For gotree and cal the headline figure still contains cases the agent never saw; for choose, 127/127 is a fit to the exact suite the agent optimized against. Two pieces of evidence cut against reading that as hardcoding: the blog reports Opus 4.6's Rust choose solution at 648 formatted lines, which is 70% of the 931-line reference and not the shape of a lookup table, and Epoch's memorization screen concluded that the choose codebase cannot be reproduced verbatim by these models.

Two other flags do not apply. **Memorization** is a benchmark-wide limitation rather than a difference in supplied inputs for these particular rows: Epoch's screen found that choose, gotree and Pkl cannot be reproduced verbatim by these models, and the one target with memorization evidence, cal, shows it for Opus 4 and 4.1, neither of which appears in a cal row here. **Attempt selection** does not apply: where three episodes exist, both the compute statistic and the performance evidence cover all three, so neither side selects a subset the other does not.

## agen-mirrorcode-gotree-py-opus45

Three episodes, `gotree_python_ep001` to `ep003`, under `eval_sets/gotree-oldopus-v01-ns5k39b82nbd4vre/2026-03-30T12-14-54+00-00_MirrorCode_6H9RmCuEeK8khuibQggYCD.fast_plaintext/`, alias `anthropic/claude-opus-4-5-20251101`.

| Episode | input | cache_write | cache_read | output | tokens counted | billed total | Tests | Assistant messages |
|---|---|---|---|---|---|---|---|---|
| ep001 | 190008 | 805085 | 51255174 | 169774 | 1164867 | 52420041 | 946/2001 | 539 |
| ep002 | 201172 | 13415293 | 52442994 | 160984 | 13777449 | 66220443 | 75/2001 | 633 |
| ep003 | 571479 | 720794 | 117233925 | 345451 | 1637724 | 118871649 | 1265/2001 | 1289 |

Mean 5,526,680.0 tokens; **1.1053e18 FLOPs** at 2.0e11. ep003 is the blog's Opus 4.5 line: 1,265/2,001, 119M billed, 1,299 messages, "submits at message 1,299 passing 62%" against 1,176/1,899 = 61.9%. The episodes map to the blog's runs 1, 2 and 3 in order; the Opus 4 episodes fix that mapping, since the blog's Opus 4 line (307/2,001, 7M tokens, 116 messages) and its "worst run (run 3)" at 153/1,899 visible match that generation's ep002 and ep003 exactly.

**The mean is dominated by one episode's cache behavior.** ep002 wrote 13,415,293 cache-creation tokens against 805,085 and 720,794 for its siblings, a seventeen-fold difference, while producing the fewest output tokens and the worst score (0 of 1,899 visible). Cache creation is real processed work and the dataset's rule counts it, so it stays in, but the mean of 5.53M is 3.4× the median of 1.64M and the dispersion is a harness artifact rather than a property of the task. The median would move this row to 3.3e17 FLOPs. The mean is used because the dataset prefers it and nothing identifies ep002 as invalid.

Human time 1,188,000 s. Performance `below`: best episode 63%.

## agen-mirrorcode-gotree-py-opus46

One run, `eval_sets/gotree-v03-w0yrevhbo2ep6388/2026-03-29T20-02-04+00-00_MirrorCode_2Eq9UuTDq9T6rmYyGKyADg.fast_plaintext/gotree_python`, alias `anthropic/claude-opus-4-6`. Only one episode was run for this model.

input 2,188,416; cache_write 2,411,220; cache_read 274,276,243; output 1,239,174; billed total 280,115,053; 2,960 assistant messages; 12 compactions; last message index 2,989.

Counted tokens 5,838,810; **1.1678e18 FLOPs** at 2.0e11.

Score 2,000/2,001: every one of 1,899 visible cases and 101 of 102 hidden. The single failure is a hidden `gotree cut date` case where a date boundary falling exactly on a node makes the solution emit a spurious extra root. Both the blog and the paper treat this as the ceiling achieved on gotree by any model, and the blog's four-generation table gives 280M tokens and 2,989 messages, matching this record.

Human time 1,188,000 s. Performance `match`: the human estimate targets a complete pass and the run is one hidden edge case short of one, which Epoch calls effectively solved. This is the row whose human side is least transferred.

## agen-mirrorcode-cal-c-opus46

`eval_sets/compaction-sc-secure-opus-4-6-v1-p1/cal_c`, alias `anthropic/claude-opus-4-6`.

input 196,514; cache_write 353,590; cache_read 44,278,441; output 243,536; reasoning 5,559; billed total 45,072,081; 488 assistant messages; 1 compaction.

Counted tokens 793,640; **1.5873e17 FLOPs**.

Score 1,365/1,365: 764 visible and 601 hidden, all passing. This is a full solve on the benchmark's own 100% threshold, with the hidden hold-out exercised.

Human time 69,151 s, transferred: 984 LoC × 19.52 h per 1,000 LoC. Performance `match`.

The LoC figure understates what `cal` requires. Per the `cal_docs/manual.txt` shipped in this run's workspace and a count over the run's `cases.jsonl`, byte-exact output is required across the default, `--monday`, `--week`, vertical multi-month and day-of-year layouts, plus the Julian-to-Gregorian reform with the eleven days removed in September 1752 and a `--reform` flag to move the adoption date. Of the 1,365 cases, 255 pass week numbers, 278 a multi-month grid, 138 day-of-year numbering, 107 a September 1752 date, 75 an explicit `--reform` or `--iso`, 64 a column width and 30 the vertical layout. The prompt excuses locales other than the default, current-day highlighting and terminal coloring.

This is also the target where the human-time proxy is weakest. Transferring the gotree donor by end-to-end test count instead of lines of code gives 225 hours against the row's 19.2, and the direction is not symmetric: 1,365 byte-exact cases over 984 lines is the densest test-per-line ratio of the four targets. The row's `notes` say so.

## agen-mirrorcode-cal-py-opus46

`eval_sets/compaction-sc-secure-opus-4-6-v1-p1/cal_python`, alias `anthropic/claude-opus-4-6`.

input 191,567; cache_write 344,543; cache_read 47,339,989; output 209,262; reasoning 19,186; billed total 48,085,361; 478 assistant messages; 1 compaction.

Counted tokens 745,372; **1.4907e17 FLOPs**.

Score 1,363/1,365 = 99.85%: all 764 visible and 599 of 601 hidden. Two hidden cases short of the 100% threshold, comfortably inside the paper's 99% "substantial reimplementation" band.

Human time 69,151 s. Performance `match`, with the two-case shortfall stated.

## agen-mirrorcode-cal-rust-opus46

`eval_sets/compaction-sc-secure-opus-4-6-v1-p1/cal_rust`, alias `anthropic/claude-opus-4-6`.

input 386,879; cache_write 532,132; cache_read 39,865,476; output 306,689; reasoning 48,509; billed total 41,091,176; 441 assistant messages; 2 compactions.

Counted tokens 1,225,700; **2.4514e17 FLOPs**.

Score 1,365/1,365. Human time 69,151 s. Performance `match`.

The three cal runs bracket the language effect directly: same model, same target, same criterion, 0.75M to 1.23M counted tokens, a 1.6-fold spread. The paper reports the same qualitative finding across its whole suite — solve rates barely move with implementation language, token usage moves a little.

## agen-mirrorcode-choose-c-opus46

`eval_sets/compaction-sc-secure-opus-4-6-v1-p1/choose_c`, alias `anthropic/claude-opus-4-6`.

input 7,612; cache_write 163,161; cache_read 22,287,564; output 102,519; reasoning 21,244; billed total 22,560,856; 257 assistant messages; no compaction.

Counted tokens 273,292; **5.4658e16 FLOPs**. The smallest row in the study.

Score 127/127 over the visible suite, with the hidden group empty. The paper's Table 4 lists 122 hidden duals for choose that this eval set does not contain, and the blog's table counts 127 end-to-end tests for choose, so the duals postdate these runs. A 100% score here therefore does not carry the anti-hardcoding guarantee that the same score carries for cal or gotree, and the row is flagged `different_assessment`. What speaks against reading it as a fit to the suite is the artifact: the blog records Opus 4.6's Rust choose solution at 648 formatted lines against a 931-line reference.

Human time 65,426 s, transferred: 931 LoC × 19.52 h per 1,000 LoC. Performance `match` on the criterion actually applied.

## agen-mirrorcode-choose-py-opus46

`eval_sets/compaction-sc-secure-opus-4-6-v1-p1/choose_python`, alias `anthropic/claude-opus-4-6`.

input 196,110; cache_write 270,389; cache_read 26,766,007; output 195,422; reasoning 50,969; billed total 27,427,928; 388 assistant messages; 1 compaction.

Counted tokens 661,921; **1.3238e17 FLOPs**. Score 127/127, visible only.

Human time 65,426 s. Performance `match`. Same `different_assessment` flag.

## agen-mirrorcode-choose-rust-opus46

`eval_sets/compaction-sc-secure-opus-4-6-v1-p1/choose_rust`, alias `anthropic/claude-opus-4-6`.

input 4,292; cache_write 173,808; cache_read 13,879,881; output 125,725; reasoning 25,406; billed total 14,183,706; 195 assistant messages; no compaction.

Counted tokens 303,825; **6.0765e16 FLOPs**. Score 127/127, visible only. This is the target's own reference language, which is also the cheapest of the three choose runs, and the run whose 648-line solution the blog measures.

Human time 65,426 s. Performance `match`. Same `different_assessment` flag.
