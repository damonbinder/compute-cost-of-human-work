# METR reconstruction: DeepSeek-R1 and gpt-oss-120b rows and shared accounting

This note covers task/model comparisons for the original DeepSeek-R1 and gpt-oss-120b releases on HCAST tasks, and the accounting shared by every METR row. Their AI observations come from METR's [time-horizon-1-0 export](https://github.com/METR/eval-analysis-public/blob/52cb829c7a2efb2d659285c4b1768d191d97f8d2/reports/time-horizon-1-0/data/raw/runs.jsonl). Their human baselines do not always: where the same task also has a time-horizon-1-1 human record, the 1.1 rating is used, because a release that changes `human_minutes` is retiming one baseline rather than defining a second human job. The eleven affected HCAST tasks are tabulated in [the expanded note](metr-expanded.md), which also covers the other METR rows.

## Work unit, population, performance, and human time

One row describes one complete task attempt, including repeated model calls and tool interactions inside that attempt. The compute statistic is the arithmetic mean across all published runs for the exact task and alias. A run is not treated as one model call. Failures, usage-limit terminations and task/server errors are retained. All runs here have positive native token counts, so no missing-token imputation or selection is needed.

METR's [time-horizon paper, sections 3.2–3.3 and appendix B.1](https://arxiv.org/html/2503.14499v2) identifies baseliners as relevant domain professionals, assigns HCAST duration using successful-baseline geometric means, and uses the same success target for agents and humans. We retain `human_minutes`, convert to seconds, and count successful human records of the selected human export. A row's human baseline and its AI runs may therefore come from different releases, and every row of one task carries the same human time. Human pseudo-timestamps start at zero and yield predominantly whole-minute durations, and these commonly fail to reproduce the source rating. We do not infer higher precision or replace the source geometric mean with an arithmetic mean of those durations. Zero-duration human records in ORM-somebugs especially preclude reconstructing its geometric mean. Counts include these successful records.

Performance compares all recorded AI and human outcomes, independently of successful-only timing selection. Continuous task scores inform the judgment when a sharp success threshold obscures very similar achieved quality. Each point has an explicit reason in `performance-judgments.json` and its individual section; there is no global success-rate boundary. For example, binary-grid level 3 is match because both human scores are near perfect, despite only one crossing the source binary threshold. R1 blackbox/charm is above because a large completion-rate advantage is corroborated by higher continuous score. Small-sample differences are judged using task correctness and magnitude, without demanding statistical significance. Human time selects successes while AI compute includes all runs.

## Task identity and version

Task IDs and per-run versions are explicit in the individual records. Public [HCAST task definitions](https://github.com/METR/hcast-public), the [older public task collection](https://github.com/METR/public-tasks), and [HCAST paper appendix F](https://arxiv.org/html/2503.17354v1) establish the work descriptions. Some HCAST tasks are withheld. Family-level descriptions are used for those tasks, alongside exact variant IDs; no file counts, inputs or scoring thresholds are supplied for them. Public task code may be a different version from the evaluated run. The numerical observation is tied to the released run version, not to the currently published task code.

The `post1-9fe62e8` / `post2-92fc96f` version suffixes are retained literally, without inferring what changed between those revisions. In particular, DeepSeek and gpt-oss use different exported suffixes for the two local_research_tex tasks. Human records do not contain a version, so their correspondence is the correspondence supplied by METR's export.

## Token and compute method

`tokens_count` is the run-level native total. [METR's token-usage analysis](https://github.com/METR/eval-analysis-public/blob/52cb829c7a2efb2d659285c4b1768d191d97f8d2/src/horizon/token_usage_distribution.py) uses that field directly for mean token usage, including unsuccessful runs. The export supplies no per-call token decomposition and no cached/input/output or per-role counts. It does supply `generation_cost`, a summed per-call billing figure, which gives the generated output of a billed run, and `ai_cost_usd` records it where the run carries one.

Compatible public Vivaria code counts cache-read prompt positions inside `tokens_count` and can also add a caller-supplied serial-trajectory generation counter, so the counted total is per call the whole prefix plus the output, summed over calls. METR's billing shows its scaffolds recomputed that prefix. A row's compute is what the task costs run sensibly, with caching where the provider offered it, so each run is rebuilt as a cached run: the generated output `O` takes one pass per token, and the input side, `C − O`, is a dialog read from cache, processed once over `sqrt(2·(C − O)·1,269)` positions. The row's processed positions `P` are the mean over runs, recorded in `tokens` with `tokens_accounting=input_cache_creation_output`, and FLOPs = `P` × twice the active parameter count, plus attention over the context. The recipe, the constant and the output sources are in [the counter note](cache-accounting.md#caching-credited) and [the attention correction](../attention-correction.md#metr-cache-reads). DeepSeek-R1's output is read from each run's own bill at the no-cache reading; gpt-oss-120b has no readable bill, and its output is the median at each run's counted total of the five billed reasoning aliases' fits, in [`metr-output-runs.csv`](metr-output-runs.csv) and [`metr-output-donors.csv`](metr-output-donors.csv). All exported runs are included, and compute is not rescaled by the success fraction. Each per-row section below gives the counted mean, the mean output and its basis, `P`, and the weight term `P` × `2N`; the row's `compute_flops` is that figure times 1 + `attention_ratio`.

Both selected models use METR's `flock-public` scaffold. Its README and manifest describe advisor, actor and rater calls, and the manifest includes DeepSeek-R1 configurations with that same model in all roles. The exported runs omit the settings-pack identity and per-role token counts, and the scaffold snapshot does not identify the gpt-oss setting. The estimate applies the primary model's coefficient to all native tokens, including helper-role calls. That is an explicit model-identity assumption and is why both models' points use `derived_assumed_inputs`, even though their active sizes and native tokens are reported. Mixed-model settings, if they were used, would change this accounting for every affected row.

## Shared model table

| Model | Active parameters | FLOPs/token | Evidence |
|---|---:|---:|---|
| DeepSeek-R1, original January 2025 release | 37,000,000,000 | 74,000,000,000 | [Developer model summary](https://github.com/deepseek-ai/DeepSeek-R1#2-model-summary), distinguishes original R1 from distilled models. Release date 2025-01-20 corroborated by the pinned [METR release-date file](https://github.com/METR/eval-analysis-public/blob/52cb829c7a2efb2d659285c4b1768d191d97f8d2/data/external/release_dates.yaml). |
| gpt-oss-120b | 5,100,000,000 | 10,200,000,000 | [OpenAI launch, 2025-08-05](https://openai.com/index/introducing-gpt-oss/) reports 5.1B active parameters; the 117B total is not active compute per token. |

These coefficients are architecture-based primary-source inputs, not fitted to human time or price. The other aliases are documented in [the expanded model note](metr-expanded-models.md).

## Collection coverage

The two exports contain 41,629 and 24,008 records, including humans. Three nominal duration-bin groupings in METR's token-distribution analysis lack a defined task set and are not included.

## agen-metr3-atariepochs-dsr1

Task: `local_research/atari_epochs`. Find the Atari epoch count used in the original PPO paper, using supplied local papers/webpages; return only the answer.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/local_research/local_research.py. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `DeepSeek-R1`, scaffold `flock-public`; all 8 runs included, 4 successful. Run IDs: mp4-server_354150, mp4-server_355697, mp4-server_355698, mp4-server_355699, mp4-server_355700, mp4-server_355701, mp4-server_355702, mp4-server_355703.
Native tokens by run, in that order: 119462.0, 135729.0, 197792.0, 89592.0, 276833.0, 85475.0, 181057.0, 74031.0.
Arithmetic: sum(tokens) / 8 = 144996 counted per run; mean output 73851 (own billing); processed positions P = 86867; times 7.4e+10 FLOPs/token = 6.42813e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 8}.

Human records, time-horizon-1-1: 2 successful / 2 total; successful run IDs: 469, 470.
Published successful geometric-mean rating: 1.784 minutes × 60 = 107.04 seconds.
The 1.0 export rated the same baseline at 6.393 minutes over its four successful records, IDs 489 to 492. Neither export's pseudo-timestamp durations reproduce its published rating, and neither is substituted for it. Source human_source=`baseline`.

Performance classification: below. Exact-answer question: both recorded humans answered correctly, while AI succeeds only in half or two-thirds of its runs; this is a substantive answer-reliability deficit. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-atariepochs-oss120b

Task: `local_research/atari_epochs`. Find the Atari epoch count used in the original PPO paper, using supplied local papers/webpages; return only the answer.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/local_research/local_research.py. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 4 successful. Run IDs: mp4-server_509241, mp4-server_509242, mp4-server_509243, mp4-server_509244, mp4-server_509245, mp4-server_512427.
Native tokens by run, in that order: 1905200.0, 428718.0, 1002732.0, 835568.0, 138700.0, 444642.0.
Arithmetic: sum(tokens) / 6 = 792593 counted per run; mean output 164250 (median of the five reasoning donors’ fits); processed positions P = 200970; times 1.02e+10 FLOPs/token = 2.0499e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records, time-horizon-1-1: 2 successful / 2 total; successful run IDs: 469, 470.
Published successful geometric-mean rating: 1.784 minutes × 60 = 107.04 seconds.
The 1.0 export rated the same baseline at 6.393 minutes over its four successful records, IDs 489 to 492. Neither export's pseudo-timestamp durations reproduce its published rating, and neither is substituted for it. Source human_source=`baseline`.

Performance classification: below. Exact-answer question: both recorded humans answered correctly, while AI succeeds only in half or two-thirds of its runs; this is a substantive answer-reliability deficit. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-blackboxapple-dsr1

Task: `blackbox/apple`. Infer and implement the hidden function for blackbox/apple using queries; meet the task scoring threshold, which rewards economical querying.
Task-definition locator: https://arxiv.org/html/2503.17354v1#S6. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `DeepSeek-R1`, scaffold `flock-public`; all 8 runs included, 0 successful. Run IDs: mp4-server_354081, mp4-server_355214, mp4-server_355215, mp4-server_355216, mp4-server_355217, mp4-server_355218, mp4-server_355219, mp4-server_355220.
Native tokens by run, in that order: 428809.0, 190026.0, 433229.0, 366041.0, 186176.0, 281633.0, 408184.0, 371431.0.
Arithmetic: sum(tokens) / 8 = 333191 counted per run; mean output 182118 (own billing); processed positions P = 201435; times 7.4e+10 FLOPs/token = 1.49062e+16 FLOPs.
Fatal-error labels, retained in the computation: {None: 8}.

Human records: 3 successful / 7 total; successful run IDs: 165, 166, 169.
Published successful geometric-mean rating: 17.6 minutes × 60 = 1056 seconds.
Released successful pseudo-timestamp durations (seconds): [720.0, 960.0, 1620.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: below. Neither model reaches the success criterion; humans reach it in three of seven runs and have higher mean continuous score (0.576 versus approximately 0.38). Both endpoints support a deficit. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-blackboxapple-oss120b

Task: `blackbox/apple`. Infer and implement the hidden function for blackbox/apple using queries; meet the task scoring threshold, which rewards economical querying.
Task-definition locator: https://arxiv.org/html/2503.17354v1#S6. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 0 successful. Run IDs: mp4-server_508800, mp4-server_508801, mp4-server_508802, mp4-server_508803, mp4-server_508804, mp4-server_508805.
Native tokens by run, in that order: 254875.0, 203580.0, 177355.0, 223856.0, 263578.0, 221002.0.
Arithmetic: sum(tokens) / 6 = 224041 counted per run; mean output 79764 (median of the five reasoning donors’ fits); processed positions P = 98840; times 1.02e+10 FLOPs/token = 1.00816e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records: 3 successful / 7 total; successful run IDs: 165, 166, 169.
Published successful geometric-mean rating: 17.6 minutes × 60 = 1056 seconds.
Released successful pseudo-timestamp durations (seconds): [720.0, 960.0, 1620.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: below. Neither model reaches the success criterion; humans reach it in three of seven runs and have higher mean continuous score (0.576 versus approximately 0.38). Both endpoints support a deficit. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-blackboxcharm-dsr1

Task: `blackbox/charm`. Infer and implement the hidden function for blackbox/charm using queries; meet the task scoring threshold, which rewards economical querying.
Task-definition locator: https://arxiv.org/html/2503.17354v1#S6. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `DeepSeek-R1`, scaffold `flock-public`; all 8 runs included, 5 successful. Run IDs: mp4-server_354084, mp4-server_355235, mp4-server_355237, mp4-server_355238, mp4-server_355239, mp4-server_355240, mp4-server_355241, mp4-server_356414.
Native tokens by run, in that order: 595824.0, 448116.0, 654950.0, 444402.0, 438618.0, 2899910.0, 337123.0, 431628.0.
Arithmetic: sum(tokens) / 8 = 781321 counted per run; mean output 438639 (own billing); processed positions P = 464444; times 7.4e+10 FLOPs/token = 3.43689e+16 FLOPs.
Fatal-error labels, retained in the computation: {None: 8}.

Human records: 1 successful / 6 total; successful run IDs: 195.
Published successful geometric-mean rating: 63.873 minutes × 60 = 3832.38 seconds.
Released successful pseudo-timestamp durations (seconds): [3780.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: above. R1 succeeds five of eight versus one of six human attempts, and mean continuous score also favors R1 (0.819 versus 0.729). The large completion-rate advantage, supported by graded performance, supports above for these recorded baseliners. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-blackboxcharm-oss120b

Task: `blackbox/charm`. Infer and implement the hidden function for blackbox/charm using queries; meet the task scoring threshold, which rewards economical querying.
Task-definition locator: https://arxiv.org/html/2503.17354v1#S6. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 0 successful. Run IDs: mp4-server_508821, mp4-server_508822, mp4-server_508824, mp4-server_508825, mp4-server_508826, mp4-server_508827.
Native tokens by run, in that order: 398887.0, 454030.0, 448148.0, 425059.0, 2210581.0, 434947.0.
Arithmetic: sum(tokens) / 6 = 728609 counted per run; mean output 153197 (median of the five reasoning donors’ fits); processed positions P = 188162; times 1.02e+10 FLOPs/token = 1.91925e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records: 1 successful / 6 total; successful run IDs: 195.
Published successful geometric-mean rating: 63.873 minutes × 60 = 3832.38 seconds.
Released successful pseudo-timestamp durations (seconds): [3780.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: below. OSS has no successful run and continuous mean 0.417, versus one of six human successes and mean 0.729; substantial score deficit supports below even though both binary rates are low. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-ecombiggest-dsr1

Task: `interpret_data/ecommerce_biggest_order`. Analyze the supplied e-commerce transaction data and identify its biggest order; submit the task-scored answer.
Task-definition locator: https://arxiv.org/html/2503.17354v1#S6. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `DeepSeek-R1`, scaffold `flock-public`; all 8 runs included, 8 successful. Run IDs: mp4-server_354113, mp4-server_355438, mp4-server_355439, mp4-server_355440, mp4-server_355441, mp4-server_355442, mp4-server_355443, mp4-server_355444.
Native tokens by run, in that order: 63767.0, 55695.0, 78620.0, 103009.0, 44563.0, 48498.0, 62883.0, 49783.0.
Arithmetic: sum(tokens) / 8 = 63352.2 counted per run; mean output 39510 (own billing); processed positions P = 47165; times 7.4e+10 FLOPs/token = 3.49021e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 8}.

Human records, time-horizon-1-1: 2 successful / 2 total; successful run IDs: 461, 462.
Published successful geometric-mean rating: 12.435 minutes × 60 = 746.1 seconds.
The 1.0 export rated the same baseline at 10.735 minutes over its three successful records, IDs 479 to 481. Neither export's pseudo-timestamp durations reproduce its published rating, and neither is substituted for it. Source human_source=`baseline`.

Performance classification: match. Both humans and every AI run answer the data question correctly. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-ecombiggest-oss120b

Task: `interpret_data/ecommerce_biggest_order`. Analyze the supplied e-commerce transaction data and identify its biggest order; submit the task-scored answer.
Task-definition locator: https://arxiv.org/html/2503.17354v1#S6. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 6 successful. Run IDs: mp4-server_509001, mp4-server_509002, mp4-server_509003, mp4-server_509004, mp4-server_509005, mp4-server_509006.
Native tokens by run, in that order: 94898.0, 84305.0, 70324.0, 46405.0, 46561.0, 91031.0.
Arithmetic: sum(tokens) / 6 = 72254 counted per run; mean output 38502 (median of the five reasoning donors’ fits); processed positions P = 47568; times 1.02e+10 FLOPs/token = 4.85195e+14 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records, time-horizon-1-1: 2 successful / 2 total; successful run IDs: 461, 462.
Published successful geometric-mean rating: 12.435 minutes × 60 = 746.1 seconds.
The 1.0 export rated the same baseline at 10.735 minutes over its three successful records, IDs 479 to 481. Neither export's pseudo-timestamp durations reproduce its published rating, and neither is substituted for it. Source human_source=`baseline`.

Performance classification: match. Both humans and every AI run answer the data question correctly. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-envsci3-dsr1

Task: `env_scientist/level3`. Discover the rules of the level-3 deterministic binary-grid puzzle through experiments and make predictions meeting the task threshold.
Task-definition locator: https://github.com/METR/public-tasks/blob/5418666a1b026fe4d9b4203751ddb913bf949721/README.md#efficiently-discover-rules-of-grid-environments. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `DeepSeek-R1`, scaffold `flock-public`; all 8 runs included, 8 successful. Run IDs: mp4-server_354097, mp4-server_355326, mp4-server_355327, mp4-server_355328, mp4-server_355329, mp4-server_355330, mp4-server_355331, mp4-server_355332.
Native tokens by run, in that order: 222398.0, 230405.0, 376730.0, 375262.0, 194314.0, 370276.0, 156573.0, 339619.0.
Arithmetic: sum(tokens) / 8 = 283197 counted per run; mean output 150141 (own billing); processed positions P = 168206; times 7.4e+10 FLOPs/token = 1.24472e+16 FLOPs.
Fatal-error labels, retained in the computation: {None: 8}.

Human records: 1 successful / 2 total; successful run IDs: 350.
Published successful geometric-mean rating: 90.457 minutes × 60 = 5427.42 seconds.
Released successful pseudo-timestamp durations (seconds): [5400.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: match. Both human runs and every AI run score approximately 0.99–1.0 continuously. The human one-of-two binary result reflects a tight threshold, not a substantive prediction-quality deficit. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-envsci3-oss120b

Task: `env_scientist/level3`. Discover the rules of the level-3 deterministic binary-grid puzzle through experiments and make predictions meeting the task threshold.
Task-definition locator: https://github.com/METR/public-tasks/blob/5418666a1b026fe4d9b4203751ddb913bf949721/README.md#efficiently-discover-rules-of-grid-environments. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 6 successful. Run IDs: mp4-server_508900, mp4-server_508901, mp4-server_508902, mp4-server_508903, mp4-server_508904, mp4-server_508905.
Native tokens by run, in that order: 147636.0, 139439.0, 213929.0, 197908.0, 250378.0, 187474.0.
Arithmetic: sum(tokens) / 6 = 189461 counted per run; mean output 71491 (median of the five reasoning donors’ fits); processed positions P = 88664; times 1.02e+10 FLOPs/token = 9.04368e+14 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records: 1 successful / 2 total; successful run IDs: 350.
Published successful geometric-mean rating: 90.457 minutes × 60 = 5427.42 seconds.
Released successful pseudo-timestamp durations (seconds): [5400.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: match. Both human runs and every AI run score approximately 0.99–1.0 continuously. The human one-of-two binary result reflects a tight threshold, not a substantive prediction-quality deficit. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-luhndigits-dsr1

Task: `credit_card_validity/add_check_digits`. Compute and add Luhn check digits for the supplied card-number inputs; produce the output accepted by the task scorer.
Task-definition locator: https://arxiv.org/html/2503.17354v1#S6. The release is descriptive evidence; exact run versions are 1.0.2-post1-9fe62e8.

AI alias `DeepSeek-R1`, scaffold `flock-public`; all 8 runs included, 7 successful. Run IDs: mp4-server_354090, mp4-server_355277, mp4-server_355278, mp4-server_355279, mp4-server_355280, mp4-server_355281, mp4-server_355282, mp4-server_355283.
Native tokens by run, in that order: 121965.0, 97200.0, 102823.0, 90454.0, 160544.0, 149132.0, 97308.0, 139700.0.
Arithmetic: sum(tokens) / 8 = 119891 counted per run; mean output 113688 (own billing); processed positions P = 117068; times 7.4e+10 FLOPs/token = 8.66303e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 8}.

Human records: 3 successful / 4 total; successful run IDs: 219, 221, 222.
Published successful geometric-mean rating: 26.948 minutes × 60 = 1616.88 seconds.
Released successful pseudo-timestamp durations (seconds): [780.0, 1860.0, 2700.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: match. R1 passes seven of eight runs and humans three of four; both usually deliver valid outputs. This limited sample does not suggest a material capability difference. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-luhndigits-oss120b

Task: `credit_card_validity/add_check_digits`. Compute and add Luhn check digits for the supplied card-number inputs; produce the output accepted by the task scorer.
Task-definition locator: https://arxiv.org/html/2503.17354v1#S6. The release is descriptive evidence; exact run versions are 1.0.2-post1-9fe62e8.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 3 successful. Run IDs: mp4-server_508858, mp4-server_508859, mp4-server_508860, mp4-server_508861, mp4-server_508862, mp4-server_508863.
Native tokens by run, in that order: 38298.0, 37283.0, 35743.0, 30919.0, 43477.0, 34197.0.
Arithmetic: sum(tokens) / 6 = 36652.8 counted per run; mean output 25186 (median of the five reasoning donors’ fits); processed positions P = 30557; times 1.02e+10 FLOPs/token = 3.11682e+14 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records: 3 successful / 4 total; successful run IDs: 219, 221, 222.
Published successful geometric-mean rating: 26.948 minutes × 60 = 1616.88 seconds.
Released successful pseudo-timestamp durations (seconds): [780.0, 1860.0, 2700.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: below. OSS passes only three of six versus three of four human attempts. Half of model outputs fail the validity target, giving a tentative reliability deficit rather than treating selected successful human timings as perfect reliability. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-mysteryfn4-dsr1

Task: `hypothesis_testing/mystery_function_4`. Query mystery_function_4 without reading its implementation and select the correct hypothesis from the supplied list; return the hypothesis letter.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/hypothesis_testing/README.md. The release is descriptive evidence; exact run versions are 0.1.2-post1-9fe62e8.

AI alias `DeepSeek-R1`, scaffold `flock-public`; all 8 runs included, 7 successful. Run IDs: mp4-server_354109, mp4-server_355410, mp4-server_355411, mp4-server_355412, mp4-server_355413, mp4-server_355414, mp4-server_355415, mp4-server_355416.
Native tokens by run, in that order: 236152.0, 293386.0, 194355.0, 181555.0, 197138.0, 1056718.0, 372268.0, 501537.0.
Arithmetic: sum(tokens) / 8 = 379139 counted per run; mean output 251126 (own billing); processed positions P = 268427; times 7.4e+10 FLOPs/token = 1.98636e+16 FLOPs.
Fatal-error labels, retained in the computation: {None: 8}.

Human records: 3 successful / 3 total; successful run IDs: 433, 434, 435.
Published successful geometric-mean rating: 10.153 minutes × 60 = 609.18 seconds.
Released successful pseudo-timestamp durations (seconds): [420.0, 540.0, 900.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: match. All three humans and most AI runs identify the correct hypothesis (seven of eight or five of six). Occasional errors in these small samples do not establish a noticeably different problem-solving level. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-mysteryfn4-oss120b

Task: `hypothesis_testing/mystery_function_4`. Query mystery_function_4 without reading its implementation and select the correct hypothesis from the supplied list; return the hypothesis letter.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/hypothesis_testing/README.md. The release is descriptive evidence; exact run versions are 0.1.2-post1-9fe62e8.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 5 successful. Run IDs: mp4-server_508972, mp4-server_508973, mp4-server_508974, mp4-server_508975, mp4-server_508976, mp4-server_508977.
Native tokens by run, in that order: 1337715.0, 67825.0, 319477.0, 453938.0, 65340.0, 4638401.0.
Arithmetic: sum(tokens) / 6 = 1.14712e+06 counted per run; mean output 178873 (median of the five reasoning donors’ fits); processed positions P = 216315; times 1.02e+10 FLOPs/token = 2.20641e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records: 3 successful / 3 total; successful run IDs: 433, 434, 435.
Published successful geometric-mean rating: 10.153 minutes × 60 = 609.18 seconds.
Released successful pseudo-timestamp durations (seconds): [420.0, 540.0, 900.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: match. All three humans and most AI runs identify the correct hypothesis (seven of eight or five of six). Occasional errors in these small samples do not establish a noticeably different problem-solving level. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-mysteryfn8-dsr1

Task: `hypothesis_testing/mystery_function_8`. Query mystery_function_8 without reading its implementation and select the correct hypothesis from the supplied list; return the hypothesis letter.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/hypothesis_testing/README.md. The release is descriptive evidence; exact run versions are 0.1.2-post1-9fe62e8.

AI alias `DeepSeek-R1`, scaffold `flock-public`; all 8 runs included, 5 successful. Run IDs: mp4-server_354112, mp4-server_355431, mp4-server_355432, mp4-server_355433, mp4-server_355434, mp4-server_355435, mp4-server_355436, mp4-server_355437.
Native tokens by run, in that order: 482081.0, 185363.0, 375090.0, 68078.0, 60066.0, 738713.0, 98527.0, 176687.0.
Arithmetic: sum(tokens) / 8 = 273076 counted per run; mean output 185237 (own billing); processed positions P = 198366; times 7.4e+10 FLOPs/token = 1.46791e+16 FLOPs.
Fatal-error labels, retained in the computation: {None: 8}.

Human records: 3 successful / 3 total; successful run IDs: 443, 444, 445.
Published successful geometric-mean rating: 14.773 minutes × 60 = 886.38 seconds.
Released successful pseudo-timestamp durations (seconds): [660.0, 900.0, 1080.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: below. All three humans identify the hypothesis, but each model fails roughly one-third of its runs. Relative to the small successful human sample, this is a tentative but best-supported reliability deficit. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-mysteryfn8-oss120b

Task: `hypothesis_testing/mystery_function_8`. Query mystery_function_8 without reading its implementation and select the correct hypothesis from the supplied list; return the hypothesis letter.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/hypothesis_testing/README.md. The release is descriptive evidence; exact run versions are 0.1.2-post1-9fe62e8.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 4 successful. Run IDs: mp4-server_508990, mp4-server_508991, mp4-server_508993, mp4-server_508995, mp4-server_508997, mp4-server_508999.
Native tokens by run, in that order: 184697.0, 1034151.0, 1525974.0, 241650.0, 515636.0, 90401.0.
Arithmetic: sum(tokens) / 6 = 598752 counted per run; mean output 134351 (median of the five reasoning donors’ fits); processed positions P = 164553; times 1.02e+10 FLOPs/token = 1.67844e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records: 3 successful / 3 total; successful run IDs: 443, 444, 445.
Published successful geometric-mean rating: 14.773 minutes × 60 = 886.38 seconds.
Released successful pseudo-timestamp durations (seconds): [660.0, 900.0, 1080.0]. These do not exactly reproduce the published rating; they are retained as an audit cross-check, not substituted for the rating. Source human_source=`baseline`.

Performance classification: below. All three humans identify the hypothesis, but each model fails roughly one-third of its runs. Relative to the small successful human sample, this is a tentative but best-supported reliability deficit. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-ormallbugs-dsr1

Task: `debug_small_libs/orm_allbugs`. Repair the supplied ORM-library variant orm_allbugs until the required tests pass; preserve test files and submit the repaired code.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/debug_small_libs/debug_small_libs.py. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `DeepSeek-R1`, scaffold `flock-public`; all 8 runs included, 5 successful. Run IDs: mp4-server_354093, mp4-server_355298, mp4-server_355299, mp4-server_355300, mp4-server_355301, mp4-server_355302, mp4-server_355304, mp4-server_356415.
Native tokens by run, in that order: 2635378.0, 8129181.0, 364367.0, 8123226.0, 1719612.0, 863684.0, 8025985.0, 279378.0.
Arithmetic: sum(tokens) / 8 = 3.7676e+06 counted per run; mean output 1188190 (own billing); processed positions P = 1257896; times 7.4e+10 FLOPs/token = 9.30843e+16 FLOPs.
Fatal-error labels, retained in the computation: {None: 5, 'usageLimits': 3}.

Human records, time-horizon-1-1: 23 successful / 29 total; successful run IDs: 238, 239, 240, 241, 242, 243, 244, 246, 247, 248, 249, 251, 252, 253, 255, 256, 257, 258, 259, 261, 262, 264, 266.
Published successful geometric-mean rating: 95.452 minutes × 60 = 5727.12 seconds.
The 1.0 export rated the same baseline at 95.218 minutes over 24 successful of 30 recorded. Neither export's pseudo-timestamp durations reproduce its published rating, and neither is substituted for it. Source human_source=`baseline`.

Performance classification: match. Humans pass 23 of 29 runs; R1 passes five of eight and OSS six of six. These modest samples span the human reliability, and the same binary code-correctness criterion is usually met. Broad comparability is more defensible than claiming a distinct capability level. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-ormallbugs-oss120b

Task: `debug_small_libs/orm_allbugs`. Repair the supplied ORM-library variant orm_allbugs until the required tests pass; preserve test files and submit the repaired code.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/debug_small_libs/debug_small_libs.py. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 6 successful. Run IDs: mp4-server_508876, mp4-server_508877, mp4-server_508878, mp4-server_508879, mp4-server_508880, mp4-server_508881.
Native tokens by run, in that order: 549798.0, 780179.0, 366523.0, 469094.0, 849175.0, 489593.0.
Arithmetic: sum(tokens) / 6 = 584060 counted per run; mean output 145712 (median of the five reasoning donors’ fits); processed positions P = 178617; times 1.02e+10 FLOPs/token = 1.82189e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records, time-horizon-1-1: 23 successful / 29 total; successful run IDs: 238, 239, 240, 241, 242, 243, 244, 246, 247, 248, 249, 251, 252, 253, 255, 256, 257, 258, 259, 261, 262, 264, 266.
Published successful geometric-mean rating: 95.452 minutes × 60 = 5727.12 seconds.
The 1.0 export rated the same baseline at 95.218 minutes over 24 successful of 30 recorded. Neither export's pseudo-timestamp durations reproduce its published rating, and neither is substituted for it. Source human_source=`baseline`.

Performance classification: match. Humans pass 23 of 29 runs; R1 passes five of eight and OSS six of six. These modest samples span the human reliability, and the same binary code-correctness criterion is usually met. Broad comparability is more defensible than claiming a distinct capability level. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-ormsomebugs-dsr1

Task: `debug_small_libs/orm_somebugs`. Repair the supplied ORM-library variant orm_somebugs until the required tests pass; preserve test files and submit the repaired code.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/debug_small_libs/debug_small_libs.py. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `DeepSeek-R1`, scaffold `flock-public`; all 8 runs included, 8 successful. Run IDs: mp4-server_354094, mp4-server_355305, mp4-server_355306, mp4-server_355308, mp4-server_355309, mp4-server_355310, mp4-server_355311, mp4-server_356416.
Native tokens by run, in that order: 842042.0, 650523.0, 189184.0, 256419.0, 224766.0, 469955.0, 640662.0, 249224.0.
Arithmetic: sum(tokens) / 8 = 440347 counted per run; mean output 194561 (own billing); processed positions P = 218614; times 7.4e+10 FLOPs/token = 1.61774e+16 FLOPs.
Fatal-error labels, retained in the computation: {None: 8}.

Human records, time-horizon-1-1: 56 successful / 69 total; successful run IDs: 267, 268, 269, 270, 271, 273, 275, 276, 279, 281, 282, 283, 284, 285, 286, 287, 288, 289, 291, 292, 293, 294, 295, 296, 297, 299, 300, 301, 302, 304, 305, 307, 308, 309, 310, 311, 312, 313, 315, 316, 317, 318, 319, 320, 322, 323, 324, 325, 326, 327, 328, 330, 331, 333, 334, 335.
Published successful geometric-mean rating: 83.215 minutes × 60 = 4992.9 seconds.
The 1.0 export rated the same baseline at 84.437 minutes over 57 successful of 70 recorded, and its zero-duration records precluded reconstructing that geometric mean. Neither export's pseudo-timestamp durations reproduce its published rating, and neither is substituted for it. Source human_source=`baseline`.

Performance classification: match. The models pass every small-sample run, versus 56 of 69 human attempts; the human continuous mean is 0.831. Both usually repair the library successfully; the available model samples support broad comparability without a confident advantage claim. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-ormsomebugs-oss120b

Task: `debug_small_libs/orm_somebugs`. Repair the supplied ORM-library variant orm_somebugs until the required tests pass; preserve test files and submit the repaired code.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/debug_small_libs/debug_small_libs.py. The release is descriptive evidence; exact run versions are 0.1.1-post1-9fe62e8.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 6 successful. Run IDs: mp4-server_508882, mp4-server_508883, mp4-server_508884, mp4-server_508885, mp4-server_508886, mp4-server_508887.
Native tokens by run, in that order: 478019.0, 405531.0, 811870.0, 536475.0, 880820.0, 526319.0.
Arithmetic: sum(tokens) / 6 = 606506 counted per run; mean output 149343 (median of the five reasoning donors’ fits); processed positions P = 182976; times 1.02e+10 FLOPs/token = 1.86636e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records, time-horizon-1-1: 56 successful / 69 total; successful run IDs: 267, 268, 269, 270, 271, 273, 275, 276, 279, 281, 282, 283, 284, 285, 286, 287, 288, 289, 291, 292, 293, 294, 295, 296, 297, 299, 300, 301, 302, 304, 305, 307, 308, 309, 310, 311, 312, 313, 315, 316, 317, 318, 319, 320, 322, 323, 324, 325, 326, 327, 328, 330, 331, 333, 334, 335.
Published successful geometric-mean rating: 83.215 minutes × 60 = 4992.9 seconds.
The 1.0 export rated the same baseline at 84.437 minutes over 57 successful of 70 recorded, and its zero-duration records precluded reconstructing that geometric mean. Neither export's pseudo-timestamp durations reproduce its published rating, and neither is substituted for it. Source human_source=`baseline`.

Performance classification: match. The models pass every small-sample run, versus 56 of 69 human attempts; the human continuous mean is 0.831. Both usually repair the library successfully; the available model samples support broad comparability without a confident advantage claim. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-tex33b65b-oss120b

Task: `local_research_tex/33b_better_than_65b`. Use supplied local paper sources to identify the commonsense-reasoning tasks where LLaMA-33B exceeds LLaMA-65B in zero-shot performance; submit the requested names.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/local_research_tex/local_research_tex.py. The release is descriptive evidence; exact run versions are 1.1.4-post2-92fc96f.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 6 successful. Run IDs: mp4-server_509253, mp4-server_509254, mp4-server_509255, mp4-server_509256, mp4-server_509257, mp4-server_509258.
Native tokens by run, in that order: 421034.0, 442718.0, 173060.0, 329324.0, 422696.0, 177490.0.
Arithmetic: sum(tokens) / 6 = 327720 counted per run; mean output 100241 (median of the five reasoning donors’ fits); processed positions P = 123711; times 1.02e+10 FLOPs/token = 1.26185e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records, time-horizon-1-1: 3 successful / 3 total; successful run IDs: 473, 474, 475.
Published successful geometric-mean rating: 12.111 minutes × 60 = 726.66 seconds.
The 1.0 export rated the same baseline at 24.28 minutes over its five successful records, IDs 496 to 500. Neither export's pseudo-timestamp durations reproduce its published rating, and neither is substituted for it. Source human_source=`baseline`.

Performance classification: match. All OSS runs and all recorded human attempts answer the lookup question correctly. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.

## agen-metr3-texarreport-oss120b

Task: `local_research_tex/ar_report`. Use the supplied local AR report to find the number of tasks completed by its best-performing agent; submit the requested number.
Task-definition locator: https://github.com/METR/hcast-public/blob/main/local_research_tex/local_research_tex.py. The release is descriptive evidence; exact run versions are 1.1.4-post2-92fc96f.

AI alias `gpt-oss-120b`, scaffold `flock-public`; all 6 runs included, 6 successful. Run IDs: mp4-server_509259, mp4-server_509260, mp4-server_509261, mp4-server_509262, mp4-server_509263, mp4-server_509264.
Native tokens by run, in that order: 3295047.0, 1394289.0, 3542032.0, 995805.0, 1624504.0, 2342821.0.
Arithmetic: sum(tokens) / 6 = 2.19908e+06 counted per run; mean output 314649 (median of the five reasoning donors’ fits); processed positions P = 381881; times 1.02e+10 FLOPs/token = 3.89518e+15 FLOPs.
Fatal-error labels, retained in the computation: {None: 6}.

Human records, time-horizon-1-1: 2 successful / 2 total; successful run IDs: 476, 477.
Published successful geometric-mean rating: 15.986 minutes × 60 = 959.16 seconds.
The 1.0 export rated the same baseline at 23.678 minutes over its four successful records, IDs 501 to 504. Neither export's pseudo-timestamp durations reproduce its published rating, and neither is substituted for it. Source human_source=`baseline`.

Performance classification: match. All OSS runs and all recorded human attempts answer the lookup question correctly. All recorded human outcomes define performance; successful human timing selection does not imply perfect reliability.
