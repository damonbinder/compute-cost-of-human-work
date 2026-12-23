# Human learning time for the Latxa score transitions

The human learning time for the Latxa rows is the active hours to reach the capability
the run bought, read off a published hours-to-proficiency table; the figures, method and
arithmetic are in [skill-acquisition human learning time](../../skill-acquisition-human-time.md).
This note defines the human target, inspects the questions and collects the learning evidence.

## Defined human target

The learner is an ordinary literate Spanish-speaking adult with negligible Basque, initially near the four-choice guessing baseline. This population makes the local Basque curriculum a relevant planning reference; it is not a universal estimate for every first language. The learner uses ordinary instruction, dictionaries and practice without AI. Practice teaches language and comparable question forms, not the answers to the held-out benchmark. At evaluation, the learner gets the same written questions, four options and five worked examples, without lookup or corrective feedback. The target is average accuracy across this question distribution, not passing every question, producing extended Basque prose, or obtaining C1 certification. Active learning includes instruction, study and formative practice; it excludes calendar gaps and a separate final benchmark sitting.

The native results are **25.9044% → 45.0184%** for Llama 2 13B → Latxa 13B v1.1 and **24.1633% → 60.6113%** for the corresponding 70B models. Both starting scores are effectively at the 25% guessing floor, so no different prerequisite human learning is assigned to those small baseline fluctuations. Prior Spanish literacy is already present, analogous to comparing additional model training from an existing base rather than charging all human childhood learning.

## What the questions require

The [original dataset card](https://huggingface.co/datasets/HiTZ/EusProficiency) identifies 5,169 questions from 1998–2008 EGA initial tests. Each question has four choices. `question-inspection.json` holds a seeded random sample of 60, chosen without looking at model successes: 19 primarily morphosyntax, 19 idiom/pragmatic replies, nine vocabulary/collocation, seven sentence meaning/paraphrase, and six orthography/standard forms. These are dominant demands assigned on inspection, not official labels; some overlap.

Examples illustrate why a single grammar rule count would be misleading. Items 25 and 2858 test number/date forms; 1007 tests a common verb construction; 666 and 1554 require subordinating or relative structures. Items 1794 and 3603 distinguish concrete vocabulary, while 2778 and 4342 concern nonliteral expressions. Items 782 and 1050 require abstract paraphrases, and 4631 combines quantification and negation. The higher score needs broader coverage, but the lower score does not require mastery of all these topics.

For scale only, an idealized learner who knows some answers and guesses uniformly on everything else needs 26.7% known-answer equivalents to score 45.0%, or 47.5% to score 60.6%: `(accuracy−0.25)/0.75`. Real learners partly eliminate distractors, make mistakes and generalize across items, so these are **not mastery estimates, a CEFR conversion, or a score-to-hours formula**. They show why demanding full C1 competence would overstate the target.

The [original 2008 rules](https://www.euskadi.eus/bopv2/datos/2008/01/0800180a.pdf), Article 2, specify 100 initial-test items, of which 12–18 test listening with three options. Remaining items have four options and wrong answers incur no penalty. The nominal qualifying threshold was 75, adjustable to admit about half the candidates. Written and oral phases follow separately. Thus neither the full exam threshold nor the later 65-item format is a direct threshold on the collected written-only questions. The two target percentages do not establish a qualification.

## Learning evidence

[HABE's curriculum](https://www.habe.euskadi.eus/curriculo-basico-de-ensenanza-de-euskera-a-personas-adultas-heoc/webhabe00-edukiak/es/) supplies planning hours for instruction plus personal learning. Its increments through A1/A2/B1/B2/C1 are 200/300/400/600/750 hours, giving cumulative 200/500/900/1,500/2,250 hours. They cover all four language skills and depend on starting level. The 2015 Spanish curriculum, printed page 13, shows both components. Its language-content tables put common vocabulary and frequent synonyms at A2/B1 (printed 89/118), with broader general vocabulary and numerous synonyms at B2 (152). These are useful content and scale references; they do not say what score a student obtains on EusProficiency.

[Perales and Cenoz 2002](https://www.researchgate.net/publication/249025395_The_Effect_of_Individual_and_Contextual_Factors_in_Adult_Second-language_Acquisition_in_the_Basque_Country), “The Study,” pp. 4–5, report 411 adult learners in nine schools, described as lower-intermediate/B1. Instruction-dominant learners had received 300 classroom hours; the current course contributed about 80. Other learners entered that level with more prior exposure and fewer lessons. The relevant subgroup size and personal-study totals are unspecified. Outcomes are interviews, writing and teacher/self assessments, not this MC test. The author's [companion original paper](https://ojs.ehu.eus/index.php/psicodidactica/article/download/134/130/0), p.36, confirms the cohort/level and describes a strong oral-communication component. This evidence makes lower-hour routes plausible, but does not establish 300 total active hours to B1 or to either target score. It is a contextual check, not a numerical calibration used in the main recipe.

## Reproduction

Use Python 3, standard library only:

```
python recompute-human.py <source folder> <new output folder>
```

Keep the assumptions and question-inspection files beside the script. It verifies the source hashes, sample identities and native scores, then recomputes the hour sums, unit conversions and separate guessing diagnostic. It does not run a model.
