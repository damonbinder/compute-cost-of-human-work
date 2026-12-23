# AceGPT base: Arabic academic-question learning

The human learning time for the row in this note is the active hours to reach the
capability the run bought, read off a published hours-to-proficiency table; the
figure, method and arithmetic are in [skill-acquisition human learning time](../skill-acquisition-human-time.md).
This note gives the endpoints, the task inspection and the compute reconstruction.

## lang-xfer-ar-acegpt7b-base

One complete 30B-token continued-pretraining run costs an estimated **1.28763e21 FLOPs**. The model improves from approximately 29.47% to 32.14% on Arabic academic questions.

### Exact endpoint and source arithmetic

[The original paper](https://arxiv.org/abs/2309.12053), Table 8, reports Llama2-7B 29.47% and AceGPT-7B-base 32.14% on Arabic MMLU. The verified [author repository](https://github.com/FreedomIntelligence/AceGPT/tree/061a656497168edd8f01ce6c03d6a4c7fa1d42d5) supplies all 57 test subjects, 14,042 questions, five-shot demonstrations and matching model metrics. The endpoint is base continued pretraining, not chat SFT or RLAIF.

The paper score is an unusual nested average. The original `eval/summary.py` averages subject accuracies within each subdiscipline, subdiscipline means within each of four domains, then the four domain means equally. Replaying that exact rule gives 29.468659% before and 32.135273% after. Averaging all 57 subjects directly instead gives 29.476543% and 31.552483%; question-weighted results also differ. Those alternatives are not substituted into the published transition. A human target must use the same nested weighting.

The four metric files verify against the pinned Git tree. The 13B file reconstructs 40.454615%, matching Table 8's 40.45%, rather than the body paragraph's 37.26%. Thus the body is inconsistent with both its table and released metrics, not evidence of a lower-scoring run. In this repository the 13B baseline is available only in the paper table.

### What the questions require

Original test questions and paired answers were inspected from six subjects: anatomy, business ethics, elementary mathematics, high-school biology, US government/politics and logical fallacies. The 1,279 paired records join on exact question and answer text. `recompute.py` writes 24 seeded changed-answer examples and all six subject transition counts to its output file. Examples include identifying protein-coated viruses, the function of fetal vessels, a circular trunk's circumference and a US congressional committee. These require knowledge as well as language; some translations are awkward. A biology distractor becomes “archaeological coins,” and literal translation of the Ways and Means Committee obscures a proper institutional name.

The change is not a uniform language improvement: elementary mathematics gains 83 formerly incorrect answers but loses 80 previously correct ones; biology gains 55 and loses 52. Anatomy has 40 gains versus 24 losses, and business ethics 24 versus 13. The 2.67-point aggregate gain is real under the stated scoring, but cannot isolate a causal amount of Arabic language knowledge. The human work unit therefore permits vocabulary clarification, reading practice and refreshing already familiar concepts. It does not claim to teach exactly the model's changed items or charge a separate degree in every subject.

ACVA was rejected as a human target. A six-item sample from it includes a statement calling a tarboosh a traditional Iraqi shoe with a “yes” key. That is a concrete labeling problem, not merely a demand for perfect evidence. Broad cultural generalizations and binary F1 further complicate its learning endpoint. The selected MMLU task at least supplies inspectable subject questions and before/after model answers.

### Human comparison

Two provider descriptions show the scale of focused Arabic reading courses. [Oxford Centre for Islamic Studies](https://www.oxcis.ac.uk/modern-standard-arabic) offers a 36-hour course directed toward academic-text comprehension for learners with specified prior Arabic study or placement-test readiness. [SOAS](https://www.soas.ac.uk/study/find-course/arabic-modern-standard-intermediate-course) describes 20-hour modules including 15 taught and at least five guided independent hours, with about 180 prior formal hours as an intermediate entry route. These are course prescriptions, not observed benchmark learning durations. Prior study is excluded because the comparison begins at the stated existing capability, just as the AI excludes Llama2 pretraining.

Human instruction, dictionaries during study and feedback differ from AI next-token corpus training. At endpoint testing both receive the question and five worked examples without translation tools. Public benchmark contamination and translation artifacts limit interpreting the measured gain as generalization; no unsupported contamination correction is applied.

### Model and release identity

The base family is FreedomIntelligence AceGPT-7B, initialized from Llama2-7B. Initial HF commit `5ddd685e9876c69ddab78a3fe652f937e18ab59c` on **2023-09-14** contains a causal-LM config and a full 26,953,717,956-byte weight file. This supports first public base-family availability. September 22 and November 29 weight replacements exist; released evaluation records do not pin a HF weight hash. The date is not proof that those first weights are byte-identical to the reported final model. The current architecture and initial architecture agree on 32 layers, width 4096, FF 11008, 32 attention/KV heads and vocabulary 32000: **6,738,415,616 parameters**, including untied embeddings.

The initial 13B upload on September 15 is labeled SequenceClassification, unlike its later September 22 causal-LM upload. It does not inherit the earlier date as a usable base generator.

### Compute recipe and assumptions

Paper §2.2.1 reports 30B training tokens for 7B: 19.2B Arabic and 10.8B English. Appendix E.1 gives 2048-token context, AdamW, total batch 3072, accumulation 128 and 24 A100 80GB GPUs. Full base continued training is counted; prior Llama2 training, chat SFT, reward training and synthetic chat-data generation are excluded. No portion of training is allocated away merely because MMLU is one endpoint.

The repository does not contain the advertised pretraining implementation. The central calculation therefore assumes ordinary dense attention and no activation recomputation; these are not claimed source-measured execution settings. One sequence per GPU per accumulation microstep is small, and parameter/optimizer sharding across the stated 24 GPUs can make training feasible without requiring a specific checkpoint policy. Full decoder-layer recomputation and triangular attention are explicit alternatives. The released HF config alone does not establish the training attention kernel.

For matrix parameters M=L(4d²+3df), a transformer block forward over S tokens uses 2SM+4LdS² FLOPs, plus output head 2SdV. Training counts three matrix-forward equivalents for forward and backward. Adam is approximated by ten scalar operations per parameter per update. There are approximately 4,769 updates, derived from the rounded reported token budget; this is not a recovered exact optimizer-step count. Norms, activations, softmax and embedding-index work are not exhaustively counted.

The monitoring schedule is unpublished. Central overhead assumes a check about every 100 updates plus endpoint, 48 checks of 1,024 sequences each; it adds about 0.112% to total compute. Zero monitoring and tenfold monitoring are alternatives. One final MMLU evaluation is estimated using actual native prompt/visible-response token lengths from the 1,279 paired-record subset, scaled to all 14,042 questions. The six-subject length transfer and full untruncated prompts are assumptions; this component contributes only about 0.022%. Token strings are counted with the original tokenizer. No generation cap is substituted for mean output length.

Total: **1.28763159381427e21 FLOPs**. Full-layer checkpointing raises it to **1.70840417109427e21**; triangular attention gives **1.23933680469427e21**. Source-specific absence of a training implementation makes these material assumptions, even though the model dimensions and 30B-token budget are reported. Tokens field is the 30B weight-update positions only; monitoring/evaluation work is included separately in FLOPs. One whole run is `total`, `all`, one AI attempt.

### Reproduction

Run `python recompute.py --sources <source folder> --output <new calculations file>` with sentencepiece installed. No model or original evaluator is executed. The calculator records all source hashes, reproduces the original nested score aggregation, joins paired response records and writes the formulas and scenarios. The source folder holds the benchmark data, small source code, metrics, selected paired answer records and model metadata from the pinned repository and model pages.


## Benchmark corruption

Original Arabic MMLU contains 1,489 repeated IP-spoofing-family items across 50 subjects (10.604% of questions; 9.50184% of the paper nested score weight), with inconsistent answer keys. This is source data corruption, not a response join failure. Among the 1,279 released paired answers, 51 belong to this family: correctness 16→18, compared with 342→391 on the other 1,228. Most gain in this subset survives exclusion, but the subset covers only 9.375% of full benchmark weight. The human target is the noisy source score, not clean language proficiency or memorization of wrong keys. Assuming 25% expected correctness on this defective family only as a diagnostic, the implied remaining-task scores are 29.94→32.88%. No full clean aggregate model score is claimed. The family audit is in [the corruption audit](../acegpt13b-learning/corruption-review.md) of the companion AceGPT-13B study.
