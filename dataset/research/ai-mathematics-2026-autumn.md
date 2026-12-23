# AI research mathematics, September to November 2026 — GPT-6 Astra disproves the Köthe conjecture

## Summary

One row, `reas-koethe-astra`: a pre-release GPT-6 Astra, run by Epoch AI in its
LeanOpenProblems harness, disproved Krempa's matrix form of the Köthe conjecture (1930) in Lean 4,
with no human steering. The compute is built from the attempt's own published token counters on
the recipe of the FrontierMath Erdős rows, which priced the same model in the same harness; the
script reproduces `reas-erdos548-astra`'s published compute to machine precision before computing
this row. The human side is the standing research-mathematics calibration.

| Row | compute_flops | low | high | Counted tokens | $ | Human hours | Low | High | FLOPs per human second |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `reas-koethe-astra` | 1.0865e19 | 3.627e18 | 2.867e19 | 16790000 | 432 | 407.5 | 236.6 | 962.2 | 7.41e12 |

The arithmetic is in `ai-mathematics-2026-autumn/compute_koethe_astra.py`, beside this note.

<a id="work-unit"></a>

## What the run did, and what one unit of work is

Sources: the repository [tadamcz/koethe](https://github.com/tadamcz/koethe) at commit `2463511`
(README, `formalization.yaml`, the Lean module), and
[Adamczewski, Böhmler and Marczinzik (2026)](https://arxiv.org/abs/2609.07996), 21 pages, v1
submitted 7 September 2026.

- **The run.** Epoch's evaluation run `wikipedia-vega-1000usd` (September 2026), in which a
  pre-release GPT-6 Astra attempted "autonomously and once each" all 222 research-open statements
  of Formal Conjectures' Wikipedia collection, under $1,000 and 96 hours of working time per
  statement. The agent was Inspect's `deepagent` in a network-isolated container with Lean 4
  v4.27.0 and Mathlib, SageMath, Python with sympy/mpmath/numpy/pantograph, subagents, persistent
  memory and a todo list. Unlike the FrontierMath Erdős runs, `formalization.yaml` says there was
  **no literature snapshot**. The prompt was the harness's fixed task prompt with no
  problem-specific hints. "No human saw or steered the proof search."
- **What the model received.** The Formal Conjectures statement
  `Koethe.KotherConjecture.variants.general_matrix` with a `.disproof` negation appended, and was
  asked to fill exactly one `sorry`.
- **What the Lean proves.** The negation of the matrix form: there is a ring R (a unital algebra
  over the algebraic closure of F₂), a nil two-sided ideal I and a 2 × 2 matrix over I that is not
  nilpotent. Krempa (1972) showed this form equivalent to Köthe's. **The implication to Köthe's
  original statement is not formalized.** The README states it as a short standard argument (M_n(I)
  is the sum of its n column left ideals, each nil when I is). The module is the model's final
  `Spec.lean` with mechanical edits only (import line, removal of the conjecture's `sorry` stub,
  explicit restatement of the compared theorem), listed with a diff and SHA-256 in the repository's `provenance/`.
- **Who wrote what.** The Lean proof is the model's. The README's proof account was
  machine-generated from the Lean and is unreviewed. The paper is human-written. Its contribution
  statement says Adamczewski only ran the experiment, and Böhmler and Marczinzik "are responsible
  for the mathematical development and exposition", with ChatGPT assisting on "selected aspects of
  the technical development", literature searches, consistency checks and LaTeX. The paper
  presents **a modified construction** over an arbitrary countable field, refutes the conjecture
  as originally stated, and in Section 6 answers a 1989 question of Rowen. The compute covers none
  of the paper.

**One unit of work is settling the matrix form of the Köthe conjecture, with a Lean 4 proof, to
Comparator's standard.** That is the AI deliverable, and the human side prices the same
deliverable: the written mathematics of the counterexample plus its formalization.

### The tokens are this statement's alone, and the other 221 attempts do not enter

The README attaches the counters to "the attempt", one of 222 single attempts each with its own
budget, and `formalization.yaml` repeats them as this attempt's cost. They are not a share of a
run total. The other 221 statements are different tasks. Human time on an AI-solved open problem
is the solver's own time conditional on success, so failed attempts on other statements do not
bear on this row, as on the FrontierMath Erdős rows. On this statement there was exactly one
attempt and it succeeded, so attempt selection does not differ. The run's overall hit rate over
the 222 is not published.

<a id="verification"></a>

## Verification

Comparator checked the submission in the harness against the trusted statement, permitting only
`propext`, `Quot.sound` and `Classical.choice`, and the repository's CI re-runs it with lean4export
and the NanoDa kernel. `formalization.yaml`: "no human mathematical review yet" of the AI proof.
The statement's fidelity rests on Formal Conjectures' formalization, taken as is. The human paper
was "independently reviewed and checked by the second and third authors" and is not refereed.

<a id="compute"></a>

## Compute

| Quantity | Value | Source |
|---|---:|---|
| Input tokens | 190000 | README "Cost and time" |
| Output tokens | 4200000 | same |
| Cache-read tokens | 64000000 | same |
| Cache-write tokens | 12400000 | same |
| Reported cost, USD | 432 | same, at Astra's 2026-09-03 rates |
| Priced from counters, USD | 430.9 | $10 / $50 / $1 / $12.50 per million |
| Working hours | 26.1 | same, harness working_time |

The counters and the dollars agree to 0.3%, so neither is assumed. Counted positions under the
`params_tokens` rule are input plus cache write plus output, **16.79M**, with the 64M cache reads
excluded from the weights term. The cache-read multiple is α = 64 / 16.79 = 3.81, lower than any
of the Erdős rows (4.4 to 11.3), and the cache-implied mean attended context is
α × 2,800 = **10,673**, below half the counted tokens and the 200,000 cap.

    compute_flops = 2 × 3e11 × 1.679e7 × (1 + 2 × 75 × 14720 × 10673 / 3e11)
                  = 1.0074e19 × 1.0786 = 1.0865e19

| Scenario | FLOPs | Ratio to central |
|---|---:|---:|
| Central | 1.0865e19 | 1.00 |
| Parameter term only | 1.0074e19 | 0.93 |
| Output tokens only (floor) | 2.52e18 | 0.23 |
| Astra at 100B active, central context | 3.74e18 | 0.34 |
| Astra at 600B active, central context | 2.14e19 | 1.97 |
| Cache reads charged a weights pass (counterfactual) | 5.23e19 | 4.81 |

The range combines the two uncertainties in the conversion: 100B to 600B active with the attention
shape each end implies ((52, 10240) and (94, 18560)), and the new-tokens-per-call constant at
1,976 and 19,088, giving contexts of 7,532 and 72,759: **3.627e18 to 2.867e19**.

Unpriced, as on the Erdős rows: Lean, SageMath and Python runs are conventional computation, and
any recurrent-depth decoding in the pre-release checkpoint would scale the coefficient. The
pre-release model is recorded as `gpt-6-astra`, following the FrontierMath Erdős rows; the run
name's "vega" matches the `vega-alpha` name Epoch's FrontierMath Erdős logs give the pre-release
Astra.

<a id="human-time"></a>

## Human time

The quantity is the summed active time of an expert who does settle the matrix form, from sitting
down with it to a written proof, plus the formalization, priced by
[math-human-time.md](math-human-time/math-human-time.md).

**Step 2, size.** A paper exists, so the method sizes the mathematics from it. Sections 1–5,
which construct the counterexample and refute the conjecture, occupy **pages 1–18**; Section 6
(Rowen's question, pages 19–20) answers a question the AI was never set and is excluded, as are
the contribution statement and references. The paper's construction is over any countable field
rather than the algebraic closure of F₂, and it adds the short step to the original statement;
both are small against the eighteen pages and are not adjusted for.

**Step 3, class.** Ring theory, a construction, 18 pages: medium. The calibration's tables have
no algebra rows, so its own gaps section applies: the class rates are untested in algebra.

**Step 4, direct record.** There is no record of anyone's time solving this problem. There is a
dated record of two people writing the paper from the AI's construction, which is the same shape
as Riordan and Scott on Erdős #548, the record that row took as its solve term. It is reported
below as a scenario and not used for the central, for two reasons. It measures writing up a
construction already in hand rather than finding one, and the authors used ChatGPT for parts of
the technical development; the calibration flags AI-assisted records as biased low.

**Step 5 and 6, the numbers.**

    solve = 18 pages × 8.3 h/page                  = 149.4 h
    Lean  = 3,252 measured lines / 12.6 lines/h    = 258.1 h
    total                                          = 407.5 h = 1,466,983 s

The Lean count is `wc -l` of `Koethe/Resolutions/Koethe.lean` at `2463511`. It is machine-written,
so the Lean term is an upper bound, as on the Erdős rows.

**Range, from the tables' own dispersion.** Low: 18 × 1.1 + 3,252 / 15.0 = 236.6 h. High:
18 × 20.0 + 3,252 / 5.4 = 962.2 h.

| Scenario | Solve h | Lean h | Total h |
|---|---:|---:|---:|
| **Central: 18 paper pages, medium class** | **149.4** | **258.1** | **407.5** |
| All 21 paper pages | 174.3 | 258.1 | 432.4 |
| Pages from the Lean at 417 lines per page (7.8 pp, short class) | 62.4 | 258.1 | 320.5 |
| Write-up record as solve term: 2 × 4 d × 8 h × 0.50 × 1.2 | 38.4 | 258.1 | 296.5 |

The write-up window runs from the repository's packaging on 3 September (first commit, 22:49 UTC)
to v1's submission on 7 September; the paper is dated 5 September. The start is the earliest date
the construction is on record outside the harness, and the 0.50 is the ladder's intensive
collaborative burst out of term. Its elapsed bound is 64 hours. The Lean artifact runs 181 lines
per paper page, near the bottom of the calibration's 162 to 1,187, which is why the Lean-sized
route reads the mathematics two and a half times smaller than the paper does.

The calibration behind these rates rests on 38 records: 30 solves and 8 formalization projects.

## Performance and comparison

Match by construction: the human estimate prices the same deliverable at comparable quality, and
no human result exists. Two comparison issues are flagged, as on the Erdős rows:

- Different inputs or tools: the agent had Lean with Mathlib, SageMath, Python, subagents and
  persistent memory, against an unassisted human; it had no literature access, which runs the
  other way.
- Different assessment: the AI result is kernel-checked and unread by any human expert; a human
  result would be refereed.

Attempt selection is not flagged: one attempt, successful, against a human time conditional on
success.

## Reproducing

```
python3 ai-mathematics-2026-autumn/compute_koethe_astra.py --out NEW_OUTPUT.json
```

Python 3.9+, standard library only. The script reads nothing; every input is a named constant
with its source beside it, and it exits with an error if it does not reproduce
`reas-erdos548-astra`'s compute. To re-measure the artifact:

```
git clone https://github.com/tadamcz/koethe && cd koethe && git checkout 2463511
wc -l Koethe/Resolutions/Koethe.lean
```
