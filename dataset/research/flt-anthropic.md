# Fermat's Last Theorem formalized in Lean — Anthropic, August 2026

## Summary

One row: `reas-flt-lean-anthropic-internal`. An unnamed Anthropic internal research model,
described only as "roughly comparable to Claude Fable 5.1", ran on a Claude Code harness over the
Prove2Me platform for 11 days from 7 August 2026 and produced the first complete machine-checked Lean 4
proof of Fermat's Last Theorem: 29,511 theorems, no `sorry`, resting on Lean's three standard axioms,
checked by the Lean kernel, by leanprover/comparator against a Mathlib-only statement of the theorem,
and by nanoda, a second Rust kernel, on a build Anthropic patched. Anthropic published one compute
number and one only: about six billion output tokens.

Recorded values: **compute_flops 6.25e21**, **tokens 3.13e10** (fresh input, cache creation and output),
**human_time 9.99288e7 seconds** (27,758 active expert hours, 13.9 person-years at the
2,000-hour convention), `performance_vs_human = match` by construction. That works out to
1.9e14 FLOPs per human-second.

Two estimates carry the row, and both are stated as ranges.

- **The input side of the compute.** The published figure is output-only, so it is a floor of 1.2e21
  FLOPs and nothing more. The central applies k = 1 + r with r = 4.21 appended tokens per output
  token, a per-turn composition ratio transferred from Meta FAIR's textbook formalization. Two bands:
  the donor's own append-profile band, 3.5 to 5.3, and a transfer band on whether the FLT harness's
  tool-result-to-output composition resembles Meta's at all, k = 3 to 10, giving 3.6e21 to 1.2e22. The
  appended basis is selected over the gross one only because the Claude Code harness cached, which is
  inferred from the harness description rather than observed, and is worth a factor of 28.6: the gross
  figure is 1.8e23.
- **The human side.** No timing sample exists, so the value estimates the active time a qualified
  human team would need for the same verified deliverable: 27,758 active hours central, 13.9
  person-years at 2,000 hours, with a range of 11,103 to 92,527 hours, built from the Imperial
  College FLT project's **observed commit record** — 727 distinct non-bot author-days — rather
  than from its funding.

The caching premise, the r = 4.21 transfer and the 0.55 fraction of the reduction delivered carry
the most weight. Everything else in the row is either reported by Anthropic or measured directly
from the artifact. The arithmetic is in `flt-anthropic/compute_flt_anthropic.py`, beside this note.

## Shared evidence

### What was published, and when

Anthropic's post of 4 September 2026 is the compute record. The accompanying report gives the timeline:
Day 1 is 7 August 2026, the run was launched overnight in the early hours of that day, and the
elementary FLT card read PROVED on Prove2Me at 02:00:57Z on 18 August. The repository was created
2026-09-04T14:21:04Z under Apache-2.0 and has not been pushed to since 2026-09-04T14:59:12Z.

The compute sentence, verbatim: "With Prove2Me and a Claude Code-based multi-agent harness, a team of
agents completed the proof in a little under two weeks, consuming about six billion output tokens from
a general-purpose internal research model roughly comparable to Claude Fable 5.1."

That is the whole of it. No input tokens, no cache counters, no dollars, no GPU-hours, no model size,
no agent count beyond "dozens of Claude agents".

### The work unit

`Theorems/Thm_fermat_last_theorem.lean` declares

    theorem fermat_last_theorem (n : ℕ) (hn : 3 ≤ n) (a b c : ℕ) (ha : 0 < a) (hb : 0 < b) (hc : 0 < c) :
      a ^ n + b ^ n ≠ c ^ n

and the default build target `FinalCheck.lean` carries a `#guard_msgs` assertion that
`#print axioms fermat_last_theorem` returns exactly `[propext, Classical.choice, Quot.sound]`, so the
build fails unless the proof rests on those three axioms alone, with no `sorry`, no added `axiom` and
no `native_decide`. `FinalCheck.lean` also derives Mathlib's own `FermatLastTheorem` from it.

The proof follows Darmon, Diamond and Taylor's 1995 exposition of the Wiles and Taylor–Wiles argument:
Mazur's torsion theorem in the case needed for the irreducibility of the Frey curve's mod p
representation, Langlands–Tunnell at the prime 3, Wiles's 3–5 switch, the modularity lifting step
(R = T), Ribet's level lowering down to level 2, the Eichler–Shimura congruence, and Fontaine theory for
flat deformations. Buzzard's independent reading is that the argument as formalized covers p ≥ 17, and
that the remaining exponents are already carried by flt-regular's theorem for regular primes, the
smallest irregular prime being 37. The published `fermat_last_theorem` is unconditional over ℕ, so both
pieces are inside the artifact.

Dependencies assumed rather than proved: Mathlib v4.33.0 on Lean 4.33.1, pinned by commit in
`lakefile.lean`. Nothing else. The kernel checks everything beneath the statement, so the trusted base
is the Lean kernel (or nanoda) plus the checking tools, and comparator establishes that every constant
the statement mentions is identical to stock Mathlib's.

Reuse matters for reading the run, though not for the compute arithmetic. `ATTRIBUTION.md` lists 106
files containing Lean text taken or adapted from the Imperial College London FLT project or flt-regular
(90 of them from ICL FLT; 54 under `Definitions/`, 52 under `P2M/Sol/`), and 23 files that reproduce
Mathlib text. Anthropic also reports that a number of earlier attempts failed before the switch to
Prove2Me, and that those failed efforts contributed about 7% of the non-boilerplate lines in the final
proof.

Human input inside the run was the one-line statement of the goal theorem plus occasional priority
nudges from Tianyi Peng, quoted in full in the report as "Jacobian as a scheme sounds high priority" and
"push [the] Mazur [theorem] to be done soon". The report states that humans "wrote no mathematics and no
Lean beyond the one-line statement of the goal theorem".

### How it was verified

Three checks are reported in the README.

- A from-scratch `lake build` on Lean 4.33.1 with Mathlib compiled from source: all 60,475 modules
  built, every declaration checked by the Lean kernel, 5 h 32 min at 96 jobs, peak 153 GB of memory.
- leanprover/comparator v4.33.0 against `verification/comparator/Challenge.lean`, which states the
  theorem using only Mathlib: 14 h 46 min, peak 230 GB, verdict `Your solution is okay!`.
- nanoda 0.4.13, a second Lean kernel written in Rust, over a 37.8 GB `lean4export` dump:
  `Checked 1052234 declarations with no errors`. "Independent" needs qualifying. Anthropic applied four
  patches of its own, one adding progress output and **three speeding up definitional-equality search**,
  which is the part of a kernel a soundness argument most depends on, and the assurance that none of
  them "adds, removes or weakens a typing rule" is the checked party's own.

Independently of Anthropic, Buzzard reports that he compiled the code base and ran comparator himself
and that "it checks out", and that the repository is "over 13.4 million lines of code" taking "nearly 20
times as long to compile as Lean's mathematics library". A line-by-line manual-inspection claim also
circulates; it is not used. It appears in a comment reply rather than the post body, and it describes a check for
malicious content on the subset of lines Claude itself classified as non-mathematical, not a
correctness check.

A check on the artifact, from the GitHub tree API on 13 September 2026, is a shape check rather
than a kernel check. `P2M/Sol/` contains exactly 29,511 proof modules, one per theorem in the final
dependency tree, and `Definitions/` contains exactly 1,450 definition modules. Both figures match the
README's counts exactly. `Theorems/` is cut off by the API's listing cap and is therefore a floor, not a
total. The repository was not cloned and the kernel not re-run; the verification claims above are
Anthropic's and Buzzard's, and the row's `performance_evidence` says so.

### Model identity

This is the weakest structural part of the row, and it cannot be fixed with more research.

The model is an internal Anthropic research model that was never released, never named, and
characterized only by comparability to Claude Fable 5.1. Fable 5.1 itself was announced in September
2026, with the accompanying system card dated 1 September 2026, which is after the run ended on 17
August. The internal model has its own model record, with Fable 5.1 recorded as the stated comparability
anchor rather than as the model.

The coefficient is the dataset's shared frontier closed-model prior: 100B active parameters,
2e11 FLOPs per token, estimated. That is the same value carried by
`claude-opus-4-5`, `claude-opus-4-8`, `claude-opus-5` and `gpt-6-astra`, so the row stays comparable
with the rest of the dataset. The scenario range is 30B to 300B active, which moves the recorded value from
4.3e21 to 4.3e22.

One tokenizer point matters. Anthropic's pricing documentation states that
Claude 4.7 and later models use a newer tokenizer producing "approximately 30% more tokens for the same
text". Fable 5.1 sits in that era, and the Meta donor run used Opus 4.5, which does not. The transferred
ratio is a ratio of token counts and is roughly tokenizer-neutral, but the FLOPs coefficient is applied
per token, so the same Lean text costs about 30% more recorded FLOPs under this run's tokenizer than it
would under the donor's. The effect is inside the recorded value, not an adjustment to it.

## reas-flt-lean-anthropic-internal

### Compute

The published record gives output tokens only. `compute_flops` must represent total processed tokens,
so the input side has to be estimated, and the output-only figure is kept as an explicit floor.

**Floor.** 6e9 output tokens × 2e11 FLOPs per token = **1.2e21 FLOPs**. This counts no prompt, no system
or tool definition, no Lean compiler output fed back to an agent, no Prove2Me card text, and no cache
creation. It is a bound, not an estimate.

**The donor.** Meta FAIR's "Automatic Textbook Formalization" (arXiv:2604.03071) is the only published
multi-agent Lean formalization run that reports both token counts and an explicit model of how much of
its input total is cache re-reads. It reports "a total of 83B input tokens (with multiple counting in
multi-turn dialogs) and 561M output tokens", $430K without caching, and a back-of-the-envelope "$100K
overall, $14K out of which for output tokens in both cases".

The parenthesis is the whole story, and Appendix A spells it out. With N agents, T turns each and m
tokens added per turn, the gross count is C = N·m·T(T+1)/2, because every turn re-reads the whole
prefix. The distinct positions the model actually forwards are only

    N·L = N·T·m = 2C / (T + 1)

and that is exactly what the params_tokens rule counts: every position once, as fresh input or cache
creation, cache reads excluded. N·L already contains the run's output positions, since an assistant
message joins the prefix of the next turn. N cancels, so the ratio turns on T alone, and the paper
states T ≈ 54.8.

| Quantity | Value |
|---|---|
| Gross input C | 8.30e10 |
| Appended share 2/(T+1) | 0.0358 |
| Counted tokens N·L | 2.975e9 |
| Counted tokens per output token | 5.30 |
| Counted input per output token | 4.30 |
| Tokens added per turn, m | 1810 |
| Output tokens per turn | 341 |
| Input tokens per turn | 1468 |

Evaluating Appendix A's own price formulas at Claude Opus 4.5 list prices confirms the structure rather
than assuming it: P_nocache + output = $415,000 + $14,025 = $429,025 against the published $430K, 0.23%
out, and P_cache + output = 0.1 × $415,000 + 3 × $14,875 + $14,025 = $100,149 against the published
$100K, 0.15% out. Sensitivity to T: 30 turns would give 9.55, 40 would give 7.22, 70 would give 4.17,
90 would give 3.25.

Inverting the cost ratio for a fresh share gives the same answer. Appendix A sets c_store = 2·c_in,
so appended tokens cost three times the base rate; at 3× the inversion returns 5.29 when c_hit is
charged across the whole of C and 5.47 when it is charged on C − N·L, both within 3% of the geometry
route's 5.30.

**What is being transferred.** A per-turn composition ratio, and nothing about dialog length. Writing
the donor's geometry out, r = N·L / output = (N·T·m)/(N·T·o) = m/o, so **T cancels**, and

    k = 1 + r = 2 + (tool-result tokens per turn) / (output tokens per turn)

T enters only on the donor side, where C and the output total are reported and T must be supplied to
recover m. An FLT agent whose dialogs run twice as long as Meta's, at the same tool-result and output
volume per turn, has exactly the same r and the same k; what changes is its gross count, which the
appended basis excludes.

The transfer assumption, stated properly: **the FLT harness appends about 3.2 tokens of tool result,
card text and system prompt per token the model emits**, which is what Meta's agents did.

**The caching premise, which is the largest lever in the row.** The appended basis is selected over the
gross one because the harness cached. That is worth a factor of 28.6, and it is inferred rather than
observed: Anthropic published no cache counters. The evidence is that Anthropic describes the harness as
"a Claude Code-based multi-agent harness", and Claude Code runs against the Anthropic API, where
automatic caching "moves the cache point forward automatically as conversations grow. Each new request
caches everything up to the last cacheable block, and previous content is read from cache." Meta's
RepoProver went through the OpenAI-compatibility layer, which supports no prompt caching, which is why
that row is on the gross basis. The params_tokens rule excludes cache *reads*, and where no cache
exists a re-read position is a real forward pass. The gross figure is carried as a scenario
conditioned on this premise failing.

**Two bands, not one.** The donor's 3.5 to 5.3 is an **append-profile** band at the donor's fixed T,
from a front-loaded opening block to linearly growing appends. It is a band on the donor's own r. The
larger uncertainty, whether the FLT harness's tool-result-to-output composition resembles Meta's at all,
is separate: the two differ in scaffold, model generation, agent count by three orders of magnitude, and
in what a turn consists of. A tool-result-to-output ratio from about 1 to about 8 gives **k = 3 to 10**.

**Which way it points.** One consideration down, two up, and one that is void.

- **Down.** Meta's agents were short-output and file-read-heavy, 341 output tokens against 1,468
  tool-result tokens a turn. A proving run emitting whole Lean proof bodies and extended thinking per
  turn divides a similar tool-result volume into more output. At twice Meta's output per turn, r = 3.15.
- **Up.** Session restarts and compaction rebuild the prefix as new appended positions, re-paying the
  system prompt, tool definitions and re-read files each time. Anthropic's own account of the earlier
  failed campaign, that agents "quickly lost track of the project's state", is what restarts look like
  from outside.
- **Up.** Prove2Me maintains a DAG of theorem statements with natural-language descriptions that agents
  read to choose what to attempt, plus search over them. That is per-turn tool-result volume Meta's
  agents did not carry on top of their own file reads.
- **Void.** Dialog length, on the argument above.

**Structural evidence from the published record.** The blog says "Dozens of Claude agents collaborated". Combined with
the other two published numbers, 6e9 output tokens over 11 days is 6,313 output tokens per second in
aggregate, which at 24, 48 and 96 agents is 263, 132 and 66 sustained output tokens per second per
agent. The low end of "dozens" is not achievable by one sequential stream, so either concurrency ran
well above the named agent count or each named agent drove many parallel sessions. It does not fix r,
but it does say the run was output-dense rather than idling on long reads.

| Scenario | r | k = 1 + r | Tokens counted | compute_flops |
|---|---|---|---|---|
| Output only (floor) | 0 | 1.00 | 6.00e9 | 1.20e21 |
| Transfer band, low | 2.00 | 3.00 | 1.80e10 | 3.60e21 |
| Output-length argument | 3.15 | 4.15 | 2.49e10 | 4.98e21 |
| Donor append-profile, low | 3.50 | 4.50 | 2.70e10 | 5.40e21 |
| **Central (recorded)** | **4.21** | **5.21** | **3.13e10** | **6.25e21** |
| Donor append-profile, high | 5.30 | 6.30 | 3.78e10 | 7.56e21 |
| Transfer band, high | 9.00 | 10.00 | 6.00e10 | 1.20e22 |
| Gross, caching premise failed | 147.95 | 148.95 | 8.94e11 | 1.79e23 |

The donor's central, 4.21, comes from applying the geometry role by role over its Table 2 rather than at
a single mean T; 2/(T+1) is convex in T, so the single-mean-T reading returns the band's upper end,
5.30. The 4.21 comes from [meta-textbook.md](meta-textbook.md).

Active-parameter sensitivity on the central row: 30B gives 1.88e21, 300B gives 1.88e22.

Tokens are fresh input plus cache creation plus output, cache reads excluded, which is what the estimate is constructed to represent.

**Accounting limitations, all one-sided upward.**

- The 6e9 output figure covers the successful Prove2Me run. The earlier failed attempts contributed
  about 7% of the final non-boilerplate lines but are not described as inside that count, so their
  compute is unaccounted.
- Anthropic does not say whether the 6e9 includes extended thinking tokens. Anthropic's API counts
  thinking inside output tokens, so on the natural reading it does; if it does not, the figure is low.
- Lean compilation, the comparator replay and the nanoda check are conventional computation, not neural
  work, and are excluded. They are large in wall-clock terms and nil in FLOPs under this schema.
- No helper model is identified. If a smaller model handled triage or search, the total is overstated
  by whatever share it carried; the row uses the primary model's coefficient throughout, an explicit
  assumption.

**Cached-context attention.** The parameter term stays on the 2 × active_parameters
convention and the attention term, folded into `compute_flops` by
[attention-correction.md](attention-correction.md), is quantified here at
`4 × layers × d_model × context_positions` per appended position over the 3.13e10 forwarded positions.
The mean context is not published; 30k to 200k brackets a Claude Code agent session, with 100k central.

| Shape | 30k context | 100k context | 200k context |
|---|---|---|---|
| L=64, d=8192 | 1.97e21 | 6.56e21 | 1.31e22 |
| L=80, d=10240 | 3.07e21 | 1.02e22 | 2.05e22 |
| L=96, d=12288 | 4.43e21 | 1.48e22 | 2.95e22 |

At the central context the omitted term is 1.0 to 2.4 times the recorded value, in the same band as the
Portal row's 1.4 to 3.1. The omission is one-sided.

### Human baseline

There is no timing sample, and there never will be one, because no human has produced this
deliverable. But the figure no longer rests on judgment: it is the Imperial College FLT
project's own observed work record, measured from its commit history, carried through the
research-mathematics calibration in [math-human-time.md](math-human-time/math-human-time.md). The
one donor project's record is described below.

**The population.** People with substantial training in arithmetic geometry and the Langlands program
who are also proficient Lean formalizers: the Imperial College FLT project's own contributor
population, which is Mathlib maintainers, number-theory postdocs and their collaborators. They are
experts. World-class is arguable, since the project's leadership is at the top of both fields, but
the estimate prices a team of the ICL project's composition, which is the same population the rate
is derived from, so expert keeps the donor and the target matched.

**What they have to produce.** The same verified deliverable: a Lean 4 proof of `fermat_last_theorem`
for all n ≥ 3, `sorry`-free, resting on the three standard axioms, and passing comparator against a
Mathlib-only statement. Same starting point the run had: Mathlib v4.33.0, the Imperial College FLT
project and flt-regular, all of which are open source and none of which counts against the human's time.
No AI assistance. The human deliverable is Mathlib-idiom Lean, not 13 million lines of machine-idiom
Lean, which is why the task is flagged as different.

**The anchor.** Kevin Buzzard holds EPSRC fellowship EP/Y022904/1, "Formalising Fermat", £934,043 from
September 2024 to September 2029. Its stated aim is narrower than the artifact: "reduce FLT to claims
which were known to mathematicians by the end of the 1980s" during that initial five-year period, by
formalizing the modern proof. Buzzard states the difference himself, that the Anthropic repository "goes
much further in terms of what is formalized (I only promised the EPSRC that I would reduce FLT to the
1980s; this repo proves the whole thing)", and adds "I was given £1M to run my project over 5 years;
Anthropic took only 11 days but I do wonder if they spent more money".

Measurements of that project, from a clone on 13 September 2026 at commit 81d8bee, pushed
2026-09-08:

| Quantity | Value |
|---|---|
| Lean files | 271 |
| Lean lines | 58827 |
| `sorry` occurrences remaining | 70 |
| Theorem or lemma declarations at line start | 2014 |
| All declarations at line start | 3335 |
| Blueprint LaTeX lines | 6205 |
| Commits | 1703 |
| Bot commits | 133 |
| Distinct commit author names | 75 |
| Non-anonymous GitHub contributors | 69 |
| Commits by Buzzard | 928 |
| Elapsed since first commit (years) | 2.82 |

**What the artifact actually proves, which sets the size of the job.** The report says in §2 that the
deep theorems "are proved in the special cases the argument needs", and `PROOF-PATH.md` — which the
README describes as stating "exactly how strong each named classical result is as proved here" — makes
that precise. Langlands–Tunnell is proved in "the octahedral case with explicit lift, for surjective ρ̄₃
with cyclotomic determinant", explicitly not "automorphy of general odd two-dimensional representations
with soluble image". Mazur is irreducibility of E_P[p] for Frey curves, explicitly not his theorems on
rational isogenies or torsion of general curves. Ribet is "level lowering for the Frey representation at
squarefree conductor-supported levels", not the general modular mod-p case. R = T holds only for
semistable W at p = 3 and p ∈ {3, 5}, and Wiles's modularity only for semistable curves. The exponent
coverage is likewise more precise than Buzzard's summary: the proof "handles p ≥ 5 prime, with special
cases for p ∈ {5, 7, 11, 13} and p ≥ 17", with p ≤ 13 settled by Kummer or descent rather than modular
curves.

**The observed work record.** The calibration re-measured the same repository on 16 September
2026 at commit `bb71146`, counting **distinct (author, calendar day) pairs excluding bots**.
A day on which someone pushed a commit is a day they worked.

| Quantity | Value |
|---|---:|
| Lean lines | 58777 |
| Commits, non-bot | 1571 |
| Commits, bot | 133 |
| Distinct non-bot commit authors | 73 |
| Distinct author-days, non-bot | 727 |
| Of which Buzzard's | 302 |
| Elapsed since first commit (days) | 1032 |
| Blueprint LaTeX lines | 6205 |

Author-days by half-year run 28, 148, 159, 176, 106, 75, 35 from 2023H2 to 2026H2: the project
peaked in 2025H1 and 2026H2 is a third of the peak.

    727 author-days x 4 h per active day x 1.5 for uncommitted work  =  4,362 active hours
                                                                     =  2.18 person-years

Both factors are the calibration's and both are assumptions it states: 4 hours because a
volunteer formalizer's commit-day is a session rather than a full day, and 1.5 because
blueprint writing, review and Zulip discussion leave no commit. Its band runs `× 2 × 1.2` to
`× 8 × 2.5`, which is 1,745 to 14,540 hours.

**The grant overstates the work by 1.4 to 1.9×.**
The fellowship awards £934,043 over five years, £186,809 a year, which funds 1.5 to 2.0 FTE at
UK full economic cost; 2.04 funded years have elapsed since the September 2024 start, so the
money buys 3.1 to 4.1 person-years, **6,101 to 8,200 hours against 4,362 observed**. Three
things explain the gap and none is a defect in the project. The fellowship buys out Buzzard's
teaching and administration, and a bought-out professor does not spend every bought-out hour on
one project. Funded postdoc time goes partly to Mathlib upstreaming the FLT repository never
sees. And 302 of 727 author-days are Buzzard's, so the volunteer tail — 72 other people over
425 author-days — is real but thin, which pushes the other way and is already inside the
observed figure.

**The comparison also bounds the estimator's error.** If 6 hours per author-day (4 hours per
active day times 1.5 for uncommitted work) were badly
wrong, the observed and funded figures would not agree to within a factor of two on the one
project where both exist. At 4 hours per author-day the observed figure is 2,908 and the grant
overstates by 2.1 to 2.8×; at 9 it is 6,543 and the grant understates slightly. Six is the
value that makes the two accounts consistent, which is weak evidence for it and the only
evidence available.

**Scaling the record to the whole deliverable.** No page count applies to this row: there is no
informal paper, and the Imperial blueprint outlines an unfinished reduction rather than a
complete proof, so the calibration's page route is unavailable and the row is priced by scaling
the one project aimed at the same deliverable.

    4,362 observed active hours / 0.55 of the reduction delivered  =   7,931 h for the whole reduction
    7,931 x (1 + 2.5) for the remainder the artifact also proves   =  27,758 h

**The 0.55 is an assumption**, from 70 `sorry` still open against 2,014 theorem declarations and
`PROOF-PATH.md`'s restricted forms at 2.83 years of a five-year plan: the reduction is roughly
half delivered. **The 2.5 remainder multiplier is a judgment**,
priced against the restricted forms `PROOF-PATH.md` sets out rather than against the full
classical theorems.

| | Low | **Central** | High |
|---|---:|---:|---:|
| Author-days, non-bot | 727 | 727 | 727 |
| Hours per author-day | 2 | 4 | 8 |
| Uncommitted multiplier | 1.2 | 1.5 | 2.5 |
| Observed active hours | 1745 | **4362** | 14540 |
| Fraction of the reduction delivered | 0.55 | 0.55 | 0.55 |
| Remainder multiplier | 2.5 | 2.5 | 2.5 |
| **Total hours** | **11103** | **27758** | **92527** |
| Person-years of 2,000 h | 5.6 | 13.9 | 46.3 |

**The bounds are the author-day estimator's own band and nothing else.** No default factor is
applied. The 0.55 and the 2.5 are held at both ends, because varying them alongside the
estimator would compound three discretionary steps into one span, and the estimator's band is
the one the calibration measured.

**Recorded value: 27,758 active hours, 9.99288e7 seconds**, 13.9 person-years at
the dataset's 2,000-hour convention, with 11,103 to 92,527 hours as the range. No further
on-task fraction is applied: the author-day estimator already prices sessions rather than
calendar employment, and its 4-hours-per-commit-day factor is the fraction.

Restated on the observed record, the Imperial project's own rate is 58,777 / 4,362 = 13.5 lines
per active hour, inside the calibration's band of 5.4 to 15.0 around its central 12.6 formal lines
per active hour.

Two things the estimate still does not include. Mathlib's own construction, about 2.3 million
lines over nine years, is excluded on both sides, because both sides start from it. And it
prices producing the proof, not reviewing it: Buzzard's own review, and the months or years a
community would spend gaining confidence in a human-written proof of this size, are outside the
work unit.

### Performance

The row is a match. The human time explicitly estimates producing the same verified
deliverable at the same standard, so the match is by construction. No
human has produced this deliverable, so there is no observed human result to compare against, and
`performance_evidence` says so rather than implying one.

The AI side of the criterion is met and independently checked: the build asserts the axiom list, the
comparator confirms the statement against Mathlib's own, nanoda replays 1,052,234 declarations in a
second kernel on a build Anthropic patched, and Buzzard compiled the repository and ran comparator
himself. His caveat is about
significance rather than correctness: the formalization follows the early literature and "adds nothing"
mathematically, and he is on record at "99.9% sure that the proof of FLT is OK" independently of it.

### Comparison issues

The task is flagged as different. The human-side unit is the same theorem to the same verification standard, written in
ordinary Mathlib idiom; the run's realization of it is 13 million lines of machine-written Lean carrying
about 562,500 declarations, more than three times the declaration count of all of Mathlib. The theorem
and the checking are identical; the quantity of code is not, by more than an order of magnitude, and
the human estimate prices the former.

Considered and not flagged. The occasional human priority nudges inside the run are quoted in full in
the report and contain no mathematics and no Lean. The reuse of 106 files from the Imperial College
project and flt-regular is granted to both sides. The verification tooling is the same on both sides.

## Largest sensitivities

1. **The caching premise.** It selects the appended basis over the gross one and is worth a factor of
   28.6, the difference between 6.25e21 and 1.79e23. It is inferred from Anthropic calling the harness
   "Claude Code-based", not observed: no cache counters were published. It is almost certainly right,
   and it is the single largest unevidenced lever in the row.
2. **The r = 4.21 transfer.** The donor differs from the target in scaffold, model generation, agent
   count by three orders of magnitude, and in what a turn consists of. The transfer band of k = 3 to 10
   is meant to cover that and is wider than the donor's own append-profile band for a reason.
3. **The 0.55 fraction of the reduction delivered.** It converts the Imperial project's observed
   4,362 hours into a whole-reduction figure and the row is linear in it. It rests on 70 `sorry`
   against 2,014 theorem declarations and `PROOF-PATH.md`'s restricted forms at 2.83 years of a
   five-year plan, which is a reading of progress, not a measurement of it.
4. **The 2.5 remainder multiplier.** It prices everything the Anthropic artifact proves beyond
   the reduction to the 1980s, against the restricted forms `PROOF-PATH.md` sets out. It is the one
   judgment in the row that no measurement touches.
5. **Expert rather than world-class skill**, given that the leadership of any such team would be at
   the top of two fields at once.
6. **A task difference rather than none**, which is a judgment about whether line count is part of
   the work unit or an implementation detail.
