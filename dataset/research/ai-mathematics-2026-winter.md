# AI research mathematics, July to October 2026 — six results with published run sizes

*Created 2026-12-16 10:11.*

## Summary

Six rows, one per AI-found result, each with something published about the run that found it.

| Row | Result | Model | What is published about the run | compute_flops | low | high | Human h | low | high | FLOPs per human second |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `reas-eth-anthropic-internal` | 3-SAT in 2^o(n) time, refuting ETH and SETH | Anthropic internal | 14M output tokens | 4.363e19 | 1.919e19 | 1.006e20 | 182.6 | 24.2 | 440 | 6.6e13 |
| `reas-3sum-apsp-anthropic-internal` | Truly subquadratic 3SUM, truly subcubic APSP | Anthropic internal | 16M output tokens | 4.987e19 | 2.193e19 | 1.149e20 | 298.8 | 39.6 | 720 | 4.6e13 |
| `reas-euler-blowup-openai` | Finite-time blowup of 3D Euler from smooth data | OpenAI internal | about 100 agents for about 50 hours | 2.978e21 | 1.257e21 | 6.635e21 | 1853.5 | 456.5 | 3113 | 4.5e14 |
| `reas-cdc-gpt56sol` | Cycle double cover conjecture | GPT-5.6 Sol | just under an hour, 64 subagents | 4.894e18 | 1.939e18 | 2.122e19 | 20.0 | 10.25 | 105 | 6.8e13 |
| `reas-crouzeix-gpt56sol` | Crouzeix's conjecture | GPT-5.6 Sol | 53,401 s, 13 agent threads, the root's counted tokens | 1.182e19 | 4.683e18 | 5.127e19 | 56.0 | 28.7 | 294 | 5.9e13 |
| `reas-gpi-gpt56sol` | Gaussian product inequality | GPT-5.6 Sol | 129 min 45 s | 5.488e17 | 2.174e17 | 2.380e18 | 30.4 | 15.6 | 159.6 | 5.0e12 |

Two rows rest on a published output-token count, and the other four on a published running time
turned into tokens at a rate measured on other runs; on the Crouzeix row a measured count for the
root thread covers part of the run. On those four, the token count comes from a
different run of work, so the compute range in the CSV does not cover the rate's own spread; that
spread is stated in each row's section. Every row's human side is the standing research-mathematics
calibration, [math-human-time.md](math-human-time/math-human-time.md). No row has a formalization
term, because no published compute figure covers any of the six formalizations.

The arithmetic is in `ai-mathematics-2026-winter/compute_ai_mathematics_2026_winter.py`, beside this
note. It reads no file, reproduces `reas-zeta-zeros-anthropic-internal`'s compute before computing
these rows, and exits with an error if it does not.

<a id="method"></a>

## Shared method

<a id="compute-recipe"></a>

### Compute

Every row is `params_tokens`: processed positions times `2 × active_parameters + 4 × layers × width ×
attended context`, on the model's record in `models.csv`, per
[attention-correction.md](attention-correction.md). Where the model's attention shape is estimated,
the range re-derives it from the parameter count at each end of the model's band, per
[compute-range.md](compute-range/compute-range.md).

<a id="output-token-rows"></a>

**Rows with a published output-token count** (ETH, 3SUM and APSP). Anthropic published output tokens
only, as it did for the zeta-zeros result, and these two rows take the zeta-zeros row's treatment of
that gap without change ([zeta-zeros-anthropic.md](zeta-zeros-anthropic.md#compute)): processed
positions are `5.21 × output`, the transferred appended-token ratio r = 4.21 plus the output itself;
the attended context is 100,000, the Claude Code agent session's central; the model is priced at the
zeta-zeros record's 150B active. Each run has its own record, `anthropic-internal-research-eth-2026-10`
and `anthropic-internal-research-3sum-2026-10`, dated to the paper that announced its result, because
neither model is named and the dataset keeps unnamed internal models of different dates apart. Neither paper names a harness, so the
Claude Code premise is carried over rather than observed. The range is the parameter band alone
(55B to 400B), because the context is a transfer and not the cache-implied route.

<a id="running-time-rows"></a>

**Rows with a published running time** (Euler, cycle double cover, Crouzeix, Gaussian product
inequality). Processed positions are `agent-hours × counted tokens per agent-hour`, where the rate is
taken from runs this dataset already holds with both a token count and a duration. The rates on
record:

| Donor run | Model | Hours | Counted tokens per hour | Output tokens per hour | Cache-read multiple |
|---|---|---:|---:|---:|---:|
| Terminal-Bench 2.1, Codex at max effort, 445 trials ([terminal-bench.md](terminal-bench.md#agen-tbench21-gpt56sol-codex)) | GPT-5.6 Sol | 53.28 | 585,671 | 111,414 | 17.32 |
| Fifteen Epoch LeanOpenProblems attempts, pooled ([frontiermath-erdos.md](frontiermath-erdos/frontiermath-erdos.md#compute), [ai-mathematics-2026-autumn.md](ai-mathematics-2026-autumn.md#compute)) | GPT-6 Astra | 313.2 | 617,050 | 110,153 | 6.72 |
| Same fifteen, per attempt, lowest and highest | GPT-6 Astra | 5.0 to 84.0 | 284,000 to 876,842 | 60,000 to 160,920 | — |
| Navier–Stokes, 10,000 concurrent agents for 88 hours ([navier-stokes-openai.md](navier-stokes-openai.md#compute)) | OpenAI internal | 880,000 agent-hours | 401,620 | 147,727 | — |

The Terminal-Bench figures are 445 × 431 s = 53.28 hours, (25,266,704 uncached input + 5,935,747
output) / 53.28 h, and 540,552,541 cached input / 31,202,451 counted tokens. The Epoch figures are
the published counters of each attempt (input plus cache write plus output) over its harness working
time. The Navier–Stokes figures are that row's 3.534e11 counted tokens and 1.3e11 output tokens
over 10,000 × 88 agent-hours, which treats the published concurrency as the agent count throughout.

Two independent same-shape measurements, GPT-5.6 Sol in Codex and GPT-6 Astra in Epoch's harness,
agree to within 5% on counted tokens per hour. Each row takes the donor closest to it:

- **The three GPT-5.6 Sol rows take the GPT-5.6 Sol Codex rate**, 585,671 counted tokens per
  agent-hour, because it is the same model in OpenAI's own agent harness, and the Crouzeix run is on
  record as a Codex session. The attended context is that run's cache-read multiple times the
  2,800-token constant, 17.32 × 2,800 = 48,507 — the cache-implied tier transferred from a same-model
  run in a comparable agentic harness — which is below half the counted tokens and below the cap on
  all three rows. The range combines the record's 60B to 400B with that multiple times 1,976 and
  19,088, giving contexts of 34,232 and 200,000 (the upper end held at the cap).
- **The Euler row takes the Navier–Stokes rate**, 401,620 counted tokens per agent-hour, because the
  Euler disproof came from the same effort, the same internal model and the same coordinating
  harness. That row's attended context, 247,500, is held at the 200,000 cap: the cap binds every
  tier, and the one exemption, a single published reasoning dialog, is the Navier–Stokes row's own
  and does not travel with a transfer. The range is the record's 100B to 800B with the context fixed.

`compute_evidence` is `transferred_workload` on these four rows: the main workload is borrowed from
other runs. What the CSV range does not carry is the rate itself. Each section states what the row
becomes at the other donors' rates, and at the Epoch attempts' lowest and highest.

<a id="human-method"></a>

### Human time

The quantity is the summed active time of an expert who does produce the result, from sitting down
with it to a written proof, conditional on success, priced by
[math-human-time.md](math-human-time/math-human-time.md#method): pages of written mathematics at the
size class's median hours per page (8.0 short, 8.3 medium, 56.6 large), range from the class's
minimum and maximum, a cross-check against the nearest rows of its Table 1, and the neighbours in
place of the rate where they disagree with it by more than three times. Pages are counted from the
document that corresponds to what the AI produced, excluding references, Lean listings, history and
results the run did not reach.

**No formalization term on any row.** ETH, 3SUM and APSP, Euler, Crouzeix and the Gaussian product
inequality each have a Lean formalization, but none of the published compute figures covers it: the
two Anthropic token counts describe the run that found the result, the 3SUM and APSP Lean was
written "after the paper was completely written", the Euler time is for the disproof, and the other
formalizations were separate Codex work with no published size of run. The formal proofs are left out
of both sides, as on the zeta-zeros row, and used here only as evidence that the results hold.

All six are `match` by construction: the human estimate prices the same result written at comparable
quality, and no human produced it first.

<a id="reas-eth-anthropic-internal"></a>

## reas-eth-anthropic-internal

**Sources.** The paper *A 2^o(n) Time Algorithm for 3-SAT*, credited to Claude (Anthropic), dated
26 October 2026, 49 pages,
[anthropics/formal-math, eth/paper.pdf](https://github.com/anthropics/formal-math/blob/main/eth/paper.pdf);
the folder's [README](https://github.com/anthropics/formal-math/tree/main/eth).

**What was published about the run.** Page 2, "Provenance": "The core algorithm was found on
October 16 by an internal Claude research model with 14M output tokens and no human input. Anthropic
researchers worked with Claude to improve the presentation, resulting in this paper." The paper
reports that an OpenAI internal model independently claims a similar result. No input tokens, cache
counters, agent count, wall clock or model name.

**What the work unit is.** Finding a deterministic 2^o(n) algorithm for 3-SAT and proving it,
refuting the exponential time hypothesis and with it the strong exponential time hypothesis
(Corollary 5). The 14M tokens are the discovery run; the presentation work with Anthropic researchers,
the appendices that sharpen the bound and the Lean formalization are not described as inside them.

**Compute.** `14e6 × 5.21 = 7.294e7` processed positions, priced at 150B active with the attention
term at a 100,000-token context: **4.363e19 FLOPs**, attention ratio 0.994. Range 1.919e19 to
1.006e20 (55B and 400B, shapes 46 × 8,320 and 89 × 16,256).

| Scenario | FLOPs |
|---|---:|
| Output tokens only (floor) | 8.37e18 |
| k = 3 | 2.51e19 |
| **Central, k = 5.21** | **4.363e19** |
| k = 10 | 8.37e19 |

**Human time.** Page structure (located with `pdftotext` page by page): main body pages 1–22
(introduction, overview, Lemmas 1–2, Proposition 3, Theorem 2, consequences in §7 and pseudocode in
§8), references 23–25, Appendices A–D 26–39 (the sharper Main Theorem), Appendix E 40–43 (the Lean
statement listing), F 44 (the eight-square identity), G 45 (related work) and H 46–49 (how the search
led to the identity). The main body proves Theorem 2, which the paper says "suffices to refute ETH
and explains the key ideas". It is the part that corresponds to the core algorithm, and it is the
central: **22 pages, medium class, × 8.3 = 182.6 hours**. Range 22 × 1.1 = 24.2 to 22 × 20.0 = 440
hours.

| Scenario | Pages | Hours |
|---|---:|---:|
| **Central: main body** | **22** | **182.6** |
| All mathematics: main body, A–D and F | 37 | 307.1 |
| Whole paper | 49 | 406.7 |

Table 1 has no theoretical computer science rows, so the neighbour check has nothing close by area;
the medium class's median total of 151 hours sits beside the central. Human skill is `expert`.

**Status and label.** The Lean development proves `ETHIsFalse` and the Main Theorem on Mathlib's
Turing machines; the README says Comparator compares the statements with the challenge file and
re-checks the proofs with a second kernel (nanoda), and Appendix E says "no person is known to have
checked it". The paper itself has no human checker on record. `match`, with `different_assessment`:
the AI result is machine-checked against a short statement file and unread by referees, as on the
Köthe row.

<a id="reas-3sum-apsp-anthropic-internal"></a>

## reas-3sum-apsp-anthropic-internal

**Sources.** [Alman and Vassilevska Williams (2026)](https://arxiv.org/abs/2610.06783), *Truly
Subquadratic 3SUM and Truly Subcubic APSP via Triangles in Sparse Lopsided Graphs*, v1 5 October
2026, 76 pages; the Lean certification,
[anthropics/formal-math, 3sum-apsp](https://github.com/anthropics/formal-math/tree/main/3sum-apsp).

**What was published about the run.** Page 63, "How the result was originally found and shared with
the authors": an Anthropic employee had an internal research model investigating cryptographic
constructions from Zero-k-Clique; "Claude was tasked with verifying and improving the constructions,
but instead developed this algorithm, first for the average case, then for the worst case. The
session used 16M output tokens with no human input." Under "Shared algorithm": what was shared "is
essentially the algorithm in Section 2, although presented differently and with other numerical
parameters", together with a different reduction from Exact Triangle that the authors replaced with
known reductions; "The authors derived the data structure version in Section 4". The Lean
certification of Theorems 19 and 22 and of Corollary 39's zero-weight case was done afterwards.

**What the work unit is.** Finding a truly subquadratic algorithm for 3SUM and a truly subcubic one
for APSP and proving them, through the thin-matrix-product algorithm and a reduction from Exact
Triangle.

**Compute.** `16e6 × 5.21 = 8.336e7` processed positions: **4.987e19 FLOPs**, range 2.193e19 to
1.149e20. Output-only floor 9.57e18; k = 3 gives 2.87e19 and k = 10 gives 9.57e19.

**Human time.** Section pages (located page by page): §1 introduction and known reductions 1–12,
§2 the thin-matrix-product algorithm 13–29, §3 the reduction from Exact Triangle through Theorem 19
(Exact Triangle) and Theorem 22 (3SUM and APSP) 29–36, §4 the data-structure version 36–49, §5
further reductions 50–60, §6 conclusion 61–62, acknowledgments and references from 63. The central is
pages 1–36, the part that states and proves the refutation: **36 pages, medium class, × 8.3 = 298.8
hours**, range 39.6 to 720 hours. Section 4 is the authors' own extension and Section 5 their further
consequences, so both are excluded.

| Scenario | Pages | Hours |
|---|---:|---:|
| §2 and §3 only, without the introduction | 24 | 199.2 |
| **Central: §1 to §3** | **36** | **298.8** |
| Everything before the references, large class | 62 | 3509.2 |

The last line crosses the sixty-page break, where the class rate jumps sevenfold; the pages added
are work the run did not do. Table 1 has no theoretical computer science rows to check against.
Human skill is `expert`.

**Status and label.** Written up by two specialists who "take full responsibility for this paper",
with the five headline claims proved in Lean against a 139-line statement file that imports nothing.
`match`, `none_identified`. The run's own write-up is not public; the written form priced here is the
authors', which presents the same algorithm with different reductions and parameters.

<a id="reas-euler-blowup-openai"></a>

## reas-euler-blowup-openai

**Sources.** OpenAI, [Navier–Stokes post](https://openai.com/index/navier-stokes-solution/),
8 September 2026; the paper *Finite Time Blowup for the Euler Equation*, credited to OpenAI, 57 pages,
[euler.pdf](https://cdn.openai.com/pdf/315b36cd-ec98-4023-8342-93345194ece1/euler.pdf); the Lean
repository [openai/NavierStokesAndEuler](https://github.com/openai/NavierStokesAndEuler).

**What was published about the run.** "Nearly 100 agents worked together for approximately 50 hours
to produce our Euler regularity disproof", run on "a system of coordinating agents powered by our
internal model", before the Navier–Stokes effort ("Once we saw the Euler solution, we thought that
Navier–Stokes was the most promising problem to work on"). No tokens are separated out for Euler;
they sit inside the post's 300 billion output tokens across all attempted problems. The Lean time
published (17 hours on GPT-6 Astra) is for Navier–Stokes.

**What the work unit is.** Proving finite-time blowup for the unforced incompressible 3D Euler
equations from smooth, compactly supported, divergence-free initial data (Theorem 1.1). The model is
`openai-ns-2026-09-internal`, the record of the Navier–Stokes row; the Euler run preceded that run's
mid-run model swap.

**Compute.** Agent-hours `100 × 50 = 5,000`, an upper reading of "nearly 100" for "approximately
50 hours". At the Navier–Stokes rate of 401,620 counted tokens per agent-hour, **2.008e9 processed
positions**, at 300B active with the attention term at the 200,000 cap: **2.978e21 FLOPs**, attention
ratio 1.47. Range 1.257e21 to 6.635e21 (100B and 800B, shapes 52 × 10,240 and 104 × 20,480).

| Scenario | FLOPs |
|---|---:|
| Output tokens only, 147,727 per agent-hour (floor) | 1.10e21 |
| **Central, Navier–Stokes rate, context at the cap** | **2.978e21** |
| Navier–Stokes context uncapped, 247,500 | 3.40e21 |
| GPT-5.6 Sol Codex rate, 585,671 per hour | 4.34e21 |
| Epoch pooled rate, 617,050 per hour | 4.58e21 |

**Human time.** The paper's contents: §1 introduction 1, §2 mechanism and proof order 3, §3 the
localized oscillation 9, §4 amplification 34, §5 scales and iteration 44, §6 the limiting datum 54,
references 56–57. **55 pages of mathematics**, which is the medium class by size: 55 × 8.3 = 456.5
hours.

The method's cross-check overrides that rate. The two nearest rows of Table 1 by area and character
are the two other blowup constructions for Euler: Chen and Hou's smooth-data blowup for Boussinesq
and 3D Euler with a boundary, 6,205 hours for 184 pages, and Alpöge and Buckmaster's smooth-forcing
Euler blowup, 1,848 hours with no page count and outside the calibration's fit. Both totals sit more
than three times above the class rate, so the method takes the neighbours. They are taken per page,
because a total prices the neighbour's own length: Chen and Hou's 33.7 hours per page on this proof's
55 pages gives **1,853.5 hours**, which Alpöge and Buckmaster's 1,848-hour total for the adjacent
result corroborates. That total is biased low as a measure of unassisted time, because that work was
heavily AI-assisted, and it has no page count, so it checks the central and does not set it.

The range is the two class rates on the same 55 pages: the medium class the page count assigns,
456.5 hours, as the low, and the large class, 56.6 × 55 = 3,113 hours, as the high. The large class
is the per-page rate of the multi-year analytic programmes the neighbours belong to, so it is the
alternative the neighbour rule points to; the neighbours' totals price 184 pages and an unpaged
result, so they are not alternatives for a 55-page proof.

| Scenario | Hours |
|---|---:|
| Medium-class rate, 55 pages (low) | 456.5 |
| Alpöge and Buckmaster, total | 1848 |
| **Central, Chen and Hou per page, 55 pages** | **1853.5** |
| Large-class rate, 55 pages (high) | 3113.0 |
| Median of the two neighbours' totals | 4026.5 |

Human skill is `expert`, the label of every research-mathematics row in the dataset except the
Navier–Stokes row, which takes `world_class` because it resolves a Millennium Prize problem. Euler
blowup is not one.

**Status and label.** The repository carries the Euler formalization and its Comparator challenge
beside the Navier–Stokes one; it has not been checked here, and the paper is not refereed.
`match`, with `different_inputs_or_tools` (a cached snapshot of the internet, code execution and
cross-group consolidation by Codex, as on the Navier–Stokes row) and `different_assessment`.

<a id="reas-cdc-gpt56sol"></a>

## reas-cdc-gpt56sol

**Sources.** OpenAI, *A Proof of the Cycle Double Cover Conjecture*, 3 pages, created 10 July 2026,
[cdc_proof.pdf](https://cdn.openai.com/pdf/04d1d1e4-bc75-476a-97cf-49055cd98d31/cdc_proof.pdf), and
the prompt, [cdc_prompt.pdf](https://cdn.openai.com/pdf/04d1d1e4-bc75-476a-97cf-49055cd98d31/cdc_prompt.pdf);
[The Decoder, 11 July 2026](https://the-decoder.com/openais-gpt-5-6-sol-ultra-reportedly-solves-a-50-year-old-math-problem-in-under-an-hour/);
[Oum (2026)](https://arxiv.org/abs/2607.16356), an exposition, 10 pages, v3 1 August 2026.

**What was published about the run.** The proof's "Statement of AI use": "The proof in this note is
entirely due to GPT 5.6 Sol Ultra and the writeup with Codex (with GPT 5.6 Sol)." The prompt asks for
"multiagent v2" with "up to 64 concurrent agents available", public search limited to background,
and "Spend at least 8 hours on this before even thinking of returning or giving up." The running time
is OpenAI's post of 10 July 2026, [x.com/__eknight__/status/2075643450196971805](https://x.com/__eknight__/status/2075643450196971805),
which The Decoder links and reports: "The AI model took just under an hour to complete the task,
utilizing 64 subagents working in parallel." The post's own wording is cited here as The Decoder
reports it. The one hour sits against the prompt's eight; the row takes the post, because the
prompt is an instruction and the post is the report of what ran. No tokens.

**Compute.** 64 subagents for just under an hour is at most 64 agent-hours. A run on this prompt
family need not keep every agent busy for the whole run, and one run measures how much it did: the
Crouzeix run, on a prompt adapted from this one, used 58.1 of the 192.8 thread-hours its 13 threads
could have filled over its 14.83 hours, 30.1% (see [its section](#reas-crouzeix-gpt56sol)). The
central takes that share: **64 × 0.301 = 19.3 agent-hours**. The share is one run's, and its
denominator is the threads that run actually opened, not the 64 this prompt allows. At 585,671
counted tokens per agent-hour, **1.129e7 processed positions**, at 150B active with the attention term
at 48,507: **4.894e18 FLOPs**, attention ratio 0.44. Range 1.939e18 to 2.122e19.

The dataset holds one GPT-5.6 Sol Ultra run with both tokens and a wall clock: the Blender cabin
([blender-bench.md](blender-bench.md#media-blender-cabin-gpt-5-6-sol-ultra)), 9,381,999 input
(8,944,896 cached) and 83,945 output, child agents included, over 3,151.86 s. That is 521,048 counted
tokens, 595,132 per wall-clock hour, with a cache-read multiple of 17.17. Both agree with the Codex
donor's 585,671 per agent-hour and 17.32. It does not publish its child-agent count, so it cannot say
how many agents a wall-clock hour holds; read as one agent-hour per wall-clock hour, it puts this run
at 2.6e17, the root-alone scenario below.

| Scenario | FLOPs |
|---|---:|
| One agent-hour, the root agent alone | 2.54e17 |
| Epoch lowest per-attempt rate | 2.37e18 |
| Navier–Stokes rate | 3.36e18 |
| **Central, 19.3 agent-hours** | **4.894e18** |
| Epoch pooled rate | 5.16e18 |
| Epoch highest per-attempt rate | 7.33e18 |
| 64 agent-hours, every agent busy for the hour (high) | 1.62e19 |

**Human time.** The proof runs to page 3, where the references take the lower part; the mathematics
before the references is 7,147 of the document's 8,367 extracted characters, and on page 3 alone
1,083 of 2,303, so **2.5 pages**. Short class: 2.5 × 8.0 = **20 hours**, range 10.25 to 105. The
nearest short combinatorics rows of Table 1 (Ellenberg's cap set, 28 hours for 4 pages; Huang's
sensitivity proof, 60 hours for 6) sit within three times. Oum's 10-page exposition, written to
teach the proof, would be 80 hours on the same rate. Human skill is `expert`.

**Status and label.** Oum presents the proof "with slight modifications intended to make it more
accessible", a graph theorist re-deriving it in full; no formalization is part of OpenAI's release.
`match`, `none_identified`.

<a id="reas-crouzeix-gpt56sol"></a>

## reas-crouzeix-gpt56sol

**Sources.** [Townsend and Greenbaum, SIAM News, 15 August 2026](https://alextownsend.net/essays/SIAMNews_CrouzeixConjecture.pdf);
the repository [jinshanmu/CrouzeixConjecture](https://github.com/jinshanmu/CrouzeixConjecture):
`crouzeix_conjecture_prompt.txt`, `LaTeX/crouzeix_conjecture_proof.tex` and its compiled PDF, and the
run record `conversation-019f7059-public/`.

**What was published about the run.** SIAM News: "the key result (see Theorem 2 of his preprint)
emerged during an approximately sixteen-hour autonomous run of GPT-5.6 Sol in ChatGPT Work mode", the
prompt "explicitly denied the system access to the public web", "Jin then started the run and did not
intervene", and the prompt told the model "to spin up lots of subagents". The repository calls the
same run "the Codex proof-development conversation" and its record a Codex App Server record, so the
two sources name the product differently. The run record is the more exact. Its README counts 13
threads: one root, ten direct subagents and two second-level subagents. The root's goal record at
completion reads `"timeUsedSeconds": 53401` and `"tokensUsed": 1938169`, and the final message is
"Completed after approximately 14 hours 50 minutes of iterative proof development and adversarial
auditing" with a "Compiled 7-page PDF". The root thread has one user turn, the task.

**What `tokensUsed` counts.** Codex's goal accounting as of 16 July 2026
([`codex-rs/ext/goal/src/accounting.rs` at `2edad72de`](https://github.com/openai/codex/blob/2edad72de/codex-rs/ext/goal/src/accounting.rs),
`goal_token_delta_for_usage`) adds input tokens minus cached input tokens plus output tokens over the
goal's thread. Subagent usage was first charged to the root's goal on 27 August 2026 (commit
`4761851ff`, "Account subagent token usage toward root goals"), after this 17 July run. So 1,938,169
is the root thread's own counted tokens, measured, at 130,661 per hour. That is under a quarter of the
donor's 585,671, as it should be for an orchestrator that spends much of its time waiting on
subagents.

**How long the subagents ran.** The record has no clock for the subagents, and the root's 16 spawn
calls are spread across the run (four before the goal clock starts, the last near 51,000 s on it). The record does count reasoning items with summaries per thread: 9,173 in all, 2,342 in the
root. At the root's pace of 158 items per hour, the subagents' 6,831 items are **43.3 agent-hours**,
and the whole run 58.1 thread-hours, 30.1% of the 192.8 that 13 threads over 14.83 hours could fill.
A subagent that does not wait on others probably writes items faster than the root, which would make
43.3 hours slightly long.

**Compute.** Counted tokens are the root's measured 1,938,169 plus 43.3 subagent-hours at the donor's
585,671 per hour, 2.534e7: **2.728e7 processed positions**, at 150B active with the attention term at
48,507: **1.182e19 FLOPs**, range 4.683e18 to 5.127e19. `compute_evidence` is `transferred_workload`,
because 93% of the workload is the transferred part.

| Scenario | FLOPs |
|---|---:|
| Root thread alone, measured | 8.4e17 |
| All 58.1 thread-hours at the root's measured rate | 3.29e18 |
| Subagents at the Epoch lowest per-attempt rate | 6.16e18 |
| **Central, root measured plus subagents at the donor rate** | **1.182e19** |
| All 58.1 thread-hours at the donor rate | 1.47e19 |
| Subagents at the Epoch highest per-attempt rate | 1.73e19 |
| 13 threads for the whole run at the donor rate | 4.89e19 |

**Human time.** The run's deliverable is a complete proof in a standalone LaTeX file, compiled to
**7 pages** (the PDF is dated 18 July 2026, inside the run). Short class: 7 × 8.0 = **56 hours**,
range 28.7 to 294. The nearest short analysis row of Table 1, Royen's Gaussian correlation inequality
proof (7 pages, 53 hours), agrees. Human skill is `expert`.

**Status and label.** "Both authors of this article, as well as Michel Crouzeix himself, have checked
the proof thoroughly and believe that Dr. Jin's manuscript is correct." The manuscript they checked
was written up from the run and later revised; the repository's Lean development formalizes its
version 4, which replaced one route of the earlier version. `match`, with `different_assessment`,
because the expert check is of the manuscript and not of the run's own 7 pages.

<a id="reas-gpi-gpt56sol"></a>

## reas-gpi-gpt56sol

**Sources.** The repository [dylgre/gaussian-product-inequality](https://github.com/dylgre/gaussian-product-inequality),
first commit 20 July 2026: `README.md`, `initial_response.md`,
`Gaussian_Product_Inequality_Complete_Proof.pdf` (9 pages), `comparator/Challenge.lean`;
[Ouimet and Greaves (2026)](https://arxiv.org/abs/2609.20234), 17 pages, v1 27 July 2026.

**What was published about the run.** README: "Solved in 129m 45s by ChatGPT 5.6 Sol Max", with a
link to the conversation and three follow-up conversations, and "Formalized in Lean with Codex". No
tokens, no agent count. The follow-ups have no published time.

**What the work unit is.** Proving, for a centered Gaussian vector and positive exponents, that the
expectation of the product of |X_i|^α_i is at least the product of the expectations (Frenkel's
conjecture as strengthened by Li and Wei). The run's output is `initial_response.md`: a branch
identity proved by a Fourier argument, a lower bound for an inverse-square Gaussian kernel by
Jensen's inequality, and recovery of all positive moments by a Mellin-type integral.

**Compute.** One session of 129 min 45 s, 2.1625 agent-hours, read as a single agent because nothing
published says otherwise. At 585,671 counted tokens per agent-hour, **1.267e6 processed positions**:
**5.488e17 FLOPs**, range 2.174e17 to 2.380e18. At the Epoch lowest and highest per-attempt rates,
2.66e17 and 8.22e17; at the Navier–Stokes rate, 3.76e17.

The donor fits this row less well than the agent rows. A ChatGPT reasoning session is mostly output,
while 81% of the donor's counted tokens are uncached tool input (25,266,704 of 31,202,451), so a
session's counted tokens per hour are closer to the model's decode rate than to an agent's. The
donor spread in [the shared method](#running-time-rows), and the Epoch range above, are the measure
of that uncertainty.

**Human time.** `initial_response.md` is 6,381 characters. The 9-page complete write-up in the same
repository extracts to 14,976 characters, 1,664 per page, so the run's argument is **3.8 pages** at
that density; the response is Markdown with LaTeX source, which is longer than typeset text, so this
reads it slightly long. Short class: 3.8 × 8.0 = **30.4 hours**, range 15.6 to 159.6. The 9-page
complete write-up, which treats the Fourier step with a regularization and handles the degenerate
cases at length, would be 72 hours. Royen's Gaussian correlation inequality proof (7 pages, 53 hours)
is the nearest row of Table 1 and sits within three times. Human skill is `expert`.

**Status and label.** The repository's Comparator challenge states the inequality for every positive
semidefinite covariance and positive exponents, and the Lean proof was written with Codex. Ouimet, a
specialist in these inequalities, and Greaves, the repository's owner, posted a 17-page proof that
settles the conjecture and its strengthening. `match`, with `different_assessment`, because the
checked versions (the complete write-up, the paper and the Lean) were made after the 129-minute run.

## Reproducing

```
python3 ai-mathematics-2026-winter/compute_ai_mathematics_2026_winter.py --out NEW_OUTPUT.json
```

Python 3.8 or later, standard library only. Page structures were read with `pdftotext` and `pdfinfo`
(Poppler) from the PDFs linked above; character counts are `pdftotext` output and `wc -c`.
