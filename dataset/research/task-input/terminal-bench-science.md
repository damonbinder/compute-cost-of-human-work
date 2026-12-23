# Task input: Terminal-Bench-Science 0.1

*Created 2026-11-25 15:18.*

The 157 Terminal-Bench-Science rows read a median of 202,647 bits each, from 75,196 to 4.6 × 10⁹. Text counts at 1 bit per character, and images at 24 bits per pixel of the size the model was given. Images dominate wherever they occur: the 23 rows whose agents looked at images run from 2.3 × 10⁷ to 4.6 × 10⁹ bits, and the other 134 rows, text only, from 75,196 to 5.4 × 10⁶. The input is `variable`: the agent decides what to run and read, so the amount depends on the run. Each row's value is the mean over the same resolved trials as the row's `tokens` (see [the rows' note](../terminal-bench-science/terminal-bench-science.md#compute)), 249 trials in all. Every value is `bounded`: `input_bits_low` is the part counted exactly from the transcript, and `input_bits` adds an estimate of the harness's system prompt and tool definitions, which the transcripts do not contain. `input_characters` is the text part of `input_bits`, and `sensor_bits` is the image part at the images' decoded size.

Reproduced by

```
python3 -I -B research/task-input/tbscience_input.py read --harbor <harbor CLI> --scratch <dir>
python3 -I -B research/task-input/tbscience_input.py build
```

`read` downloads each trial's trajectory from Harbor Hub with `harbor trial download <trial_id> --trajectory`, counts it, and deletes it, writing per-trial counts. `build` averages them onto the rows. It also rebuilds each row's `tokens` from the same trials and asserts that they match, and every trajectory's own `total_prompt_tokens` equals the hub's `input_tokens` for its trial, so these are the trials the rows were built from.

## What is counted

The trajectories are ATIF-v1.7 JSON, one step per user message, system message or model call. Three agent harnesses ran these trials: Claude Code (162 trials: Opus 5, Opus 4.8, Fable 5, Kimi K3 and GLM 5.3), Codex (72: GPT-5.6 Sol, Terra and Luna) and Grok Build (15: Grok 4.6).

Counted exactly:

- every user and system message: the task instruction, the context messages Codex and Grok Build write before the first call, Grok Build's system prompt, and later harness messages (background-task notifications, image-size notes, "please continue" prompts);
- every tool result, as the text the model received, including the tool results of sub-agents (below);
- every image in a tool result (below).

Tool results need care, because Harbor's `content` field for a Claude Code tool result is not that text. It strips leading whitespace and appends blocks the model never saw: `[stdout]` followed by the output a second time, `[error] tool reported failure`, and `[metadata] {...}`, which for a file read repeats the whole file. Counting `content` would roughly triple the Claude Code tool-result count: in the worked example below Harbor's additions come to 339,816 characters against 191,923 the model received. The script counts `extra.tool_result_metadata.raw_tool_result.content` instead, the tool_result block Claude Code itself sent; every Claude Code result in the 249 trials has it. Codex stores each result as the text of a list of `input_text` parts, and the script sums their `text`. Grok Build's `content` is used as given.

**Sub-agents.** Seven Claude Code trials (four rows: `duan-thesis-glm53`, `onsager-ising-lean-fable5`, `regularized-game-proof-opus48`, `symbolic-regression-glm53`) used the Agent tool. What a sub-agent read from outside counts like the main agent's reads: its tool results, 1,648,337 characters across the seven trials, extracted the same way. The prompts the main agent wrote for sub-agents (252,324 characters), the sub-agents' reports back (26,447) and one message from a sub-agent to the main agent (5,808) are model-written and are not counted.

**Images.** 695 images reached the models through tool results, in 37 trials. Each is counted at 24 bits per pixel of the size its model is given, with dimensions decoded from the image header, the approach `perception_input.py` takes for GPT-4o. The documented handling is:

- Opus 5, Opus 4.8 and Fable 5 are on Anthropic's high-resolution tier ([Vision](https://platform.claude.com/docs/en/build-with-claude/vision#evaluate-image-size)): an image is downscaled to the largest aspect-preserving size whose sides are within 2,576 px and whose 28 × 28 patches number at most 4,784, using Anthropic's [reference implementation](https://platform.claude.com/docs/en/build-with-claude/vision-coordinates#resize-your-image-before-uploading). The 28-px padding carries no content and is not counted.
- GPT-5.6 Sol, Terra and Luna at `detail: high`, which every Codex image carries, fit the image within 2,048 × 2,048 and then within 2,500 patches of 32 × 32 px ([Images and vision](https://developers.openai.com/api/docs/guides/images-vision)).

No counted image exceeded its model's limits, so for all 648 the size received equals the decoded size, and `sensor_bits` equals the image part of `input_bits`. Claude Code had already downscaled some images before sending them: its notes such as "original 960x2160, displayed at 889x2000" show it, and the header gives the size sent, not the original file's. The 47 images sent to Kimi K3 and GLM 5.3, through those providers' Anthropic-compatible endpoints, are not counted, because their handling is not established here.

Not counted: the model's own messages, reasoning, and tool-call arguments. Per trial they average 9,672, 110,226 and 166,219 characters on Claude Code; 6,128, 0 and 220,303 on Codex; and 3,339, 29,666 and 132,151 on Grok Build. The per-trial counts record them.

## Harness estimate

Claude Code's and Codex's base system prompt and tool definitions are not in the trajectories. The first model call's `prompt_tokens` bounds what was sent before the agent acted. The estimate is

$$
\text{harness characters} = \max\left(0,\; 4.37 \times T_1 - C_\text{pre}\right),
$$

where $T_1$ is the first call's `prompt_tokens`, $C_\text{pre}$ is the characters of the user and system messages before that call (counted exactly above), and 4.37 characters per token is a ratio measured on another agent harness's logged prompts, used here as a stated conversion. $T_1$ runs from 18,702 to 24,293 tokens on Claude Code and from 10,376 to 15,050 on Codex, so the estimate is about 85,000 characters per Claude Code trial and 44,000 per Codex trial. Its median share of a row's `input_bits` is 32%.

Grok Build writes its system prompt into the trajectory (5,769 characters in the trial checked), so it is counted exactly, but its trajectories carry no per-call token counts, so its tool definitions have no estimate and Grok rows have `input_bits` equal to `input_bits_low`.

## Worked example

`agen-tbsci-reactor-safety-control-opus5` averages two resolved trials. Trial `9931f548-f61b-5bc5-9186-57c648d02ec4` (Claude Code 2.1.241, Opus 5):

| Part | Characters |
|---|---:|
| Instruction | 2,005 |
| 181 tool results | 191,923 |
| Transcript total (exact) | 193,928 |
| Harness estimate, 4.37 × 19,634 − 2,005 | 83,795.6 |
| Input | 277,723.6 |

The other trial, `36113626-7876-5462-880e-5d0b7aa5d2df`, has the same instruction and first call, 180 tool results of 193,775 characters, and an input of 279,575.6. The row is the mean: 278,649.6 bits, 194,854 of them exact.

## Left out and recorded separately

These are in the per-trial counts and in no row's value.

- **Compaction summaries.** Sixteen trials (twelve Kimi K3, one Opus 5, three Grok 4.6) contain the summary message written when the transcript is compacted, 266,427 characters in all. It is model-written. Codex compacts without writing a message; the script detects it as a call whose prompt falls below 60% of the previous one. That happens 108 times across 28 Codex and 15 Claude Code trials, in 32 rows, up to 13 times in one trial. It needs no adjustment, because each tool result is counted once, when it first arrived.
- **Images sent to Kimi K3 and GLM 5.3.** 47 images in five trials, 883,876,392 bits at their decoded size: `mendota-ice-phenology-kimik3` (14 images), `baseline-free-localization-kimik3` (12), `qsm-reconstruction-kimik3` (18), `qsm-reconstruction-glm53` (2) and `duan-thesis-glm53` (1). The per-trial counts give each trial's count and decoded size.
- **Redactions.** 19 numeric fields in seven Claude Code trials are the string `[REDACTED]` rather than a number in the hub's copy (token counts, never text that is counted), and one GLM 5.3 tool result has four `[REDACTED]` strings in place of digits, which changes its count by a few characters.

## Per-row values

Mean over the row's resolved trials. Sensor bits are the image part at the decoded size.

| Row | Trials | Text characters (central) | Input bits (low) | Input bits (central) | Sensor bits (images) |
|---|---:|---:|---:|---:|---:|
| `agen-tbsci-ambient-rna-correction-glm53` | 1 | 211564 | 128151 | 211564 | — |
| `agen-tbsci-ambient-rna-correction-grok46` | 2 | 110034 | 110034 | 110034 | — |
| `agen-tbsci-ambient-rna-correction-opus5` | 2 | 199941 | 113941 | 199941 | — |
| `agen-tbsci-amr-poisson-optimize-fable5` | 3 | 232350 | 143158 | 232350 | — |
| `agen-tbsci-amr-poisson-optimize-opus5` | 1 | 263660 | 176426 | 263660 | — |
| `agen-tbsci-animal-reid-gpt56terra` | 1 | 488529 | 901182919 | 901226577 | 900738048 |
| `agen-tbsci-baseline-free-localization-kimik3` | 1 | 139864 | 59303 | 139864 | — |
| `agen-tbsci-betalactam-multimodal-transfer-fable5` | 1 | 186516 | 100004 | 186516 | — |
| `agen-tbsci-betalactam-multimodal-transfer-glm53` | 1 | 250557 | 167685 | 250557 | — |
| `agen-tbsci-betalactam-multimodal-transfer-gpt56sol` | 1 | 168660 | 125047 | 168660 | — |
| `agen-tbsci-betalactam-multimodal-transfer-gpt56terra` | 1 | 202044 | 158431 | 202044 | — |
| `agen-tbsci-betalactam-multimodal-transfer-opus5` | 2 | 203544 | 118972 | 203544 | — |
| `agen-tbsci-certified-sparse-regression-fable5` | 2 | 119724 | 32269 | 119724 | — |
| `agen-tbsci-certified-sparse-regression-gpt56sol` | 1 | 562378 | 517781 | 562378 | — |
| `agen-tbsci-cilia-segmentation-fable5` | 1 | 112781 | 442460815 | 442547405 | 442434624 |
| `agen-tbsci-cilia-segmentation-opus5` | 2 | 133415 | 680841662 | 680926295 | 680792880 |
| `agen-tbsci-clinical-metadata-recovery-fable5` | 2 | 167779 | 81678 | 167779 | — |
| `agen-tbsci-clinical-metadata-recovery-glm53` | 1 | 192506 | 109708 | 192506 | — |
| `agen-tbsci-clinical-metadata-recovery-gpt56luna` | 1 | 1104953 | 1064943 | 1104953 | — |
| `agen-tbsci-clinical-metadata-recovery-opus48` | 1 | 113698 | 33343 | 113698 | — |
| `agen-tbsci-clinical-metadata-recovery-opus5` | 2 | 154624 | 70462 | 154624 | — |
| `agen-tbsci-diag-chipseq-gpt56sol` | 1 | 155115 | 111847 | 155115 | — |
| `agen-tbsci-dna-storage-codec-fable5` | 1 | 120302 | 34607 | 120302 | — |
| `agen-tbsci-dna-storage-codec-gpt56sol` | 1 | 75196 | 31681 | 75196 | — |
| `agen-tbsci-dna-storage-codec-opus5` | 3 | 135234 | 51496 | 135234 | — |
| `agen-tbsci-duan-thesis-glm53` | 1 | 1011901 | 929142 | 1011901 | — |
| `agen-tbsci-duan-thesis-opus5` | 1 | 221155 | 4586436579 | 4586520907 | 4586299752 |
| `agen-tbsci-eeg-erp-recovery-fable5` | 3 | 203823 | 97240603 | 97331023 | 97127200 |
| `agen-tbsci-eeg-erp-recovery-glm53` | 1 | 349675 | 267475 | 349675 | — |
| `agen-tbsci-eeg-erp-recovery-gpt56sol` | 3 | 186449 | 143471 | 186449 | — |
| `agen-tbsci-eeg-erp-recovery-kimik3` | 1 | 181207 | 101118 | 181207 | — |
| `agen-tbsci-eeg-erp-recovery-opus5` | 3 | 275116 | 186654 | 275116 | — |
| `agen-tbsci-energy-routing-gpt56sol` | 1 | 327632 | 283346 | 327632 | — |
| `agen-tbsci-energy-routing-opus5` | 2 | 182210 | 96274 | 182210 | — |
| `agen-tbsci-finite-free-stam-gpt56sol` | 3 | 4029117 | 3984953 | 4029117 | — |
| `agen-tbsci-foraging-cognitive-model-opus5` | 3 | 178827 | 94032 | 178827 | — |
| `agen-tbsci-frustrated-heisenberg-nqs-gpt56sol` | 1 | 496166 | 452160 | 496166 | — |
| `agen-tbsci-frustrated-heisenberg-nqs-kimik3` | 2 | 114048 | 32932 | 114048 | — |
| `agen-tbsci-frustrated-heisenberg-nqs-opus48` | 1 | 124166 | 42736 | 124166 | — |
| `agen-tbsci-frustrated-heisenberg-nqs-opus5` | 2 | 136507 | 51270 | 136507 | — |
| `agen-tbsci-gen-turan-paths-gpt56sol` | 1 | 1287169 | 1242861 | 1287169 | — |
| `agen-tbsci-genomic-model-ranking-gpt56sol` | 1 | 139987 | 96810 | 139987 | — |
| `agen-tbsci-genomic-model-ranking-opus5` | 1 | 182985 | 97754 | 182985 | — |
| `agen-tbsci-geometric-pharmacophore-alignment-fable5` | 3 | 187240 | 101423 | 187240 | — |
| `agen-tbsci-geometric-pharmacophore-alignment-glm53` | 3 | 250430 | 167457 | 250430 | — |
| `agen-tbsci-geometric-pharmacophore-alignment-kimik3` | 3 | 148024 | 67142 | 148024 | — |
| `agen-tbsci-geometric-pharmacophore-alignment-opus48` | 2 | 183524 | 103453 | 183524 | — |
| `agen-tbsci-geometric-pharmacophore-alignment-opus5` | 2 | 207178 | 123302 | 207178 | — |
| `agen-tbsci-guided-wave-localization-grok46` | 1 | 97976 | 97976 | 97976 | — |
| `agen-tbsci-hbv-calibration-1-fable5` | 1 | 136744 | 50849 | 136744 | — |
| `agen-tbsci-hbv-calibration-1-gpt56sol` | 1 | 165864 | 121925 | 165864 | — |
| `agen-tbsci-hbv-calibration-1-grok46` | 1 | 117485 | 117485 | 117485 | — |
| `agen-tbsci-hbv-calibration-1-kimik3` | 1 | 126168 | 45124 | 126168 | — |
| `agen-tbsci-hbv-calibration-1-opus5` | 2 | 177927 | 93990 | 177927 | — |
| `agen-tbsci-highdim-mediation-debiasing-gpt56sol` | 1 | 202647 | 158707 | 202647 | — |
| `agen-tbsci-highdim-mediation-debiasing-kimik3` | 1 | 187689 | 106668 | 187689 | — |
| `agen-tbsci-hysteretic-aquifer-control-fable5` | 2 | 242844 | 149006 | 242844 | — |
| `agen-tbsci-hysteretic-aquifer-control-opus5` | 2 | 253373 | 161492 | 253373 | — |
| `agen-tbsci-inelastic-constitutive-discovery-opus48` | 1 | 158063 | 244978139 | 245059055 | 244900992 |
| `agen-tbsci-inelastic-constitutive-discovery-opus5` | 2 | 211954 | 185452832 | 185537554 | 185325600 |
| `agen-tbsci-inverse-lithography-gpt56sol` | 1 | 208131 | 420911611 | 420955395 | 420747264 |
| `agen-tbsci-inverse-lithography-opus5` | 2 | 204037 | 121653356 | 121738357 | 121534320 |
| `agen-tbsci-inverse-waveguide-shape-gpt56sol` | 1 | 105350 | 60497 | 105350 | — |
| `agen-tbsci-inverse-waveguide-shape-gpt56terra` | 2 | 112927 | 68074 | 112927 | — |
| `agen-tbsci-inverse-waveguide-shape-opus48` | 1 | 192586 | 108573 | 192586 | — |
| `agen-tbsci-koopman-mfg-id-fable5` | 2 | 150849 | 63966 | 150849 | — |
| `agen-tbsci-koopman-mfg-id-opus5` | 1 | 174799 | 89875 | 174799 | — |
| `agen-tbsci-leaky-bloch-meep-fable5` | 3 | 182078 | 91201 | 182078 | — |
| `agen-tbsci-leaky-bloch-meep-gpt56sol` | 2 | 454762 | 31449800 | 31494250 | 31039488 |
| `agen-tbsci-leaky-bloch-meep-gpt56terra` | 2 | 1085214 | 1040764 | 1085214 | — |
| `agen-tbsci-leaky-bloch-meep-grok46` | 1 | 525562 | 525562 | 525562 | — |
| `agen-tbsci-leaky-bloch-meep-kimik3` | 1 | 202521 | 121023 | 202521 | — |
| `agen-tbsci-leaky-bloch-meep-opus48` | 3 | 187422 | 102309 | 187422 | — |
| `agen-tbsci-leaky-bloch-meep-opus5` | 3 | 217681 | 128763 | 217681 | — |
| `agen-tbsci-linked-cell-suppression-gpt56luna` | 1 | 369342 | 329160 | 369342 | — |
| `agen-tbsci-linked-cell-suppression-gpt56sol` | 1 | 164909 | 121181 | 164909 | — |
| `agen-tbsci-linked-cell-suppression-gpt56terra` | 1 | 166817 | 123089 | 166817 | — |
| `agen-tbsci-linked-cell-suppression-opus48` | 1 | 143929 | 61923 | 143929 | — |
| `agen-tbsci-localized-sspd-solver-opus5` | 1 | 416098 | 331585 | 416098 | — |
| `agen-tbsci-masked-spherical-remap-gpt56sol` | 1 | 213690 | 166517 | 213690 | — |
| `agen-tbsci-mendota-ice-phenology-gpt56sol` | 2 | 397970 | 90422290 | 90466046 | 90068076 |
| `agen-tbsci-mendota-ice-phenology-gpt56terra` | 2 | 277324 | 233568 | 277324 | — |
| `agen-tbsci-mendota-ice-phenology-kimik3` | 1 | 180784 | 99916 | 180784 | — |
| `agen-tbsci-mendota-ice-phenology-opus48` | 1 | 173867 | 92667 | 173867 | — |
| `agen-tbsci-mendota-ice-phenology-opus5` | 2 | 281372 | 41655646 | 41740652 | 41459280 |
| `agen-tbsci-microarch-modeling-fable5` | 2 | 297780 | 211392 | 297780 | — |
| `agen-tbsci-microarch-modeling-gpt56luna` | 1 | 240819 | 201178 | 240819 | — |
| `agen-tbsci-microarch-modeling-gpt56sol` | 3 | 511825 | 468638 | 511825 | — |
| `agen-tbsci-microarch-modeling-gpt56terra` | 2 | 184000 | 140813 | 184000 | — |
| `agen-tbsci-microarch-modeling-grok46` | 2 | 141834 | 141834 | 141834 | — |
| `agen-tbsci-microarch-modeling-opus5` | 1 | 283361 | 198931 | 283361 | — |
| `agen-tbsci-mri-harmonization-glm53` | 1 | 285963 | 203315 | 285963 | — |
| `agen-tbsci-mri-harmonization-gpt56terra` | 1 | 262450 | 219055 | 262450 | — |
| `agen-tbsci-mri-harmonization-kimik3` | 2 | 248998 | 168487 | 248998 | — |
| `agen-tbsci-navigation-sensor-calibration-opus5` | 2 | 266455 | 182237 | 266455 | — |
| `agen-tbsci-neo-orbit-determination-fable5` | 1 | 138452 | 52734 | 138452 | — |
| `agen-tbsci-neo-orbit-determination-opus48` | 1 | 131058 | 51104 | 131058 | — |
| `agen-tbsci-noisy-blackbox-optimization-gpt56sol` | 1 | 163888 | 120000 | 163888 | — |
| `agen-tbsci-ode-law-discovery-fable5` | 2 | 202871 | 115223 | 202871 | — |
| `agen-tbsci-onsager-ising-lean-fable5` | 2 | 633186 | 545960 | 633186 | — |
| `agen-tbsci-onsager-ising-lean-gpt56sol` | 2 | 5402294 | 5358208 | 5402294 | — |
| `agen-tbsci-protein-active-learning-gpt56sol` | 1 | 520619 | 477217 | 520619 | — |
| `agen-tbsci-protein-active-learning-grok46` | 1 | 158666 | 158666 | 158666 | — |
| `agen-tbsci-qsm-reconstruction-fable5` | 3 | 117713 | 451344992 | 451430945 | 451313232 |
| `agen-tbsci-qsm-reconstruction-glm53` | 1 | 195821 | 112988 | 195821 | — |
| `agen-tbsci-qsm-reconstruction-gpt56sol` | 2 | 403018 | 252912123 | 252955738 | 252552720 |
| `agen-tbsci-qsm-reconstruction-gpt56terra` | 1 | 199683 | 1355036708 | 1355080323 | 1354880640 |
| `agen-tbsci-qsm-reconstruction-kimik3` | 1 | 131068 | 50329 | 131068 | — |
| `agen-tbsci-qsm-reconstruction-opus48` | 3 | 125438 | 240891209 | 240971398 | 240845960 |
| `agen-tbsci-qsm-reconstruction-opus5` | 2 | 156827 | 331024648 | 331108643 | 330951816 |
| `agen-tbsci-rdkit-ic-constraints-gpt56sol` | 1 | 252897 | 209309 | 252897 | — |
| `agen-tbsci-rdkit-ic-constraints-opus5` | 1 | 302328 | 218933 | 302328 | — |
| `agen-tbsci-reactor-safety-control-glm53` | 2 | 255622 | 172980 | 255622 | — |
| `agen-tbsci-reactor-safety-control-grok46` | 1 | 91189 | 91189 | 91189 | — |
| `agen-tbsci-reactor-safety-control-opus48` | 1 | 192769 | 112780 | 192769 | — |
| `agen-tbsci-reactor-safety-control-opus5` | 2 | 278650 | 194854 | 278650 | — |
| `agen-tbsci-regularized-game-proof-fable5` | 3 | 133843 | 47944 | 133843 | — |
| `agen-tbsci-regularized-game-proof-gpt56luna` | 3 | 1343828 | 1303781 | 1343828 | — |
| `agen-tbsci-regularized-game-proof-gpt56sol` | 3 | 453558 | 409965 | 453558 | — |
| `agen-tbsci-regularized-game-proof-gpt56terra` | 3 | 663699 | 620106 | 663699 | — |
| `agen-tbsci-regularized-game-proof-grok46` | 3 | 284980 | 284980 | 284980 | — |
| `agen-tbsci-regularized-game-proof-opus48` | 3 | 260627 | 180492 | 260627 | — |
| `agen-tbsci-regularized-game-proof-opus5` | 3 | 147018 | 63077 | 147018 | — |
| `agen-tbsci-rolling-shutter-oma-fable5` | 1 | 200367 | 180532102 | 180620367 | 180420000 |
| `agen-tbsci-rolling-shutter-oma-gpt56luna` | 1 | 841629 | 22919199 | 22960029 | 22118400 |
| `agen-tbsci-rolling-shutter-oma-opus5` | 1 | 315364 | 33406656 | 33492964 | 33177600 |
| `agen-tbsci-rv-astrometry-fitting-fable5` | 2 | 133568 | 45312 | 133568 | — |
| `agen-tbsci-rv-astrometry-fitting-gpt56sol` | 2 | 126792 | 82474 | 126792 | — |
| `agen-tbsci-rv-astrometry-fitting-opus48` | 2 | 139952 | 57459 | 139952 | — |
| `agen-tbsci-rv-astrometry-fitting-opus5` | 1 | 203835 | 117536 | 203835 | — |
| `agen-tbsci-small-area-equivalence-gpt56sol` | 1 | 617736 | 574221 | 617736 | — |
| `agen-tbsci-small-area-equivalence-gpt56terra` | 1 | 706663 | 663148 | 706663 | — |
| `agen-tbsci-sparse-network-assimilation-fable5` | 1 | 160870 | 74019 | 160870 | — |
| `agen-tbsci-sparse-network-assimilation-kimik3` | 1 | 166380 | 85394 | 166380 | — |
| `agen-tbsci-sparse-network-assimilation-opus5` | 2 | 153849 | 68956 | 153849 | — |
| `agen-tbsci-spatial-cell-annotation-grok46` | 1 | 183942 | 183942 | 183942 | — |
| `agen-tbsci-spin-glass-groundstate-glm53` | 1 | 147422 | 64307 | 147422 | — |
| `agen-tbsci-spin-glass-groundstate-gpt56sol` | 1 | 134485 | 90586 | 134485 | — |
| `agen-tbsci-spin-glass-groundstate-grok46` | 1 | 263325 | 263325 | 263325 | — |
| `agen-tbsci-spin-glass-groundstate-opus48` | 1 | 147451 | 66936 | 147451 | — |
| `agen-tbsci-spin-glass-groundstate-opus5` | 1 | 156136 | 71815 | 156136 | — |
| `agen-tbsci-stacking-disorder-diffraction-glm53` | 1 | 244808 | 159884 | 244808 | — |
| `agen-tbsci-stacking-disorder-diffraction-gpt56sol` | 3 | 130636 | 84977 | 130636 | — |
| `agen-tbsci-stacking-disorder-diffraction-gpt56terra` | 1 | 141231 | 95572 | 141231 | — |
| `agen-tbsci-stacking-disorder-diffraction-grok46` | 1 | 115981 | 115981 | 115981 | — |
| `agen-tbsci-stacking-disorder-diffraction-opus5` | 2 | 191814 | 102319 | 191814 | — |
| `agen-tbsci-stereo-dem-icesat2-fable5` | 2 | 196255 | 46483956 | 46572343 | 46376088 |
| `agen-tbsci-stereo-dem-icesat2-gpt56sol` | 1 | 1309664 | 193704731 | 193749008 | 192439344 |
| `agen-tbsci-stereo-dem-icesat2-opus5` | 2 | 268717 | 182288 | 268717 | — |
| `agen-tbsci-symbolic-regression-fable5` | 1 | 107453 | 21700 | 107453 | — |
| `agen-tbsci-symbolic-regression-glm53` | 2 | 200802 | 117933 | 200802 | — |
| `agen-tbsci-symbolic-regression-opus5` | 1 | 104901 | 21106 | 104901 | — |
| `agen-tbsci-traffic-flux-inversion-fable5` | 1 | 225759 | 137514 | 225759 | — |
| `agen-tbsci-traffic-flux-inversion-glm53` | 1 | 258542 | 175156 | 258542 | — |
| `agen-tbsci-traffic-flux-inversion-opus5` | 1 | 276737 | 190450 | 276737 | — |
| `agen-tbsci-tumor-immune-interface-gpt56sol` | 1 | 279179 | 59218516 | 59261579 | 58982400 |
| `agen-tbsci-virtual-baseline-localization-gpt56sol` | 1 | 132322 | 88784 | 132322 | — |
