# Minecraft: four Gemini 4 Argon agents kill the Ender Dragon

One row, `game-minecraft-gemini4argon`: a team of four Gemini 4 Argon agents playing
Minecraft survival from a fresh random world to the dragon kill spent **4.01e19 FLOPs**
(range 1.77e19 to 1.02e20 on the registry's parameter band) against a human main-story
median of **45 hours, 162,000 seconds**. Labelled `match`: both sides finish the game.
The model record `gemini-4-argon` is the registry's estimate, 120B active with 50-320B
(`research/model-priors/autumn-2026.md#gemini-4-argon`).

Source: [Faldor, Singh and Raileanu (2026)](https://arxiv.org/abs/2610.22319),
"A team of Gemini 4 Argon agents beats Minecraft", arXiv 2610.22319v1, submitted
2026-10-15, read in its HTML version on 2026-11-25. No logs are released; every
number below is the paper's.

## The run

Four players and one Observer, each an instance of the same general-purpose Gemini 4
Argon coding agent on its own cloud machine (section 2.1). A player acts by writing a
JavaScript program that a Mineflayer bot runs in the shared world, then reads the text
that comes back: position, health, inventory, what was found, errors. The median
program ran 33.5 seconds and a player had a program running about 40% of the time
(section 2). Minecraft Java Edition 1.20.4, survival, **Easy difficulty**, random seed,
cheats disabled, no human input. The agents' only game instruction was one paragraph
naming the dragon kill as the sole criterion. They had a code workspace, shell, file
editing, web search and a shared memory; the paper states that none of the 2,839
programs made a network request or referred to a web source.

**What "beat" means.** The server log records bulicame earning the advancement
[Free the End] 27 hours 14 minutes after the first program (section 5); that is the
dragon kill, Minecraft's ending. The span includes six server restarts, about 20
minutes in all. 2,783 programs, 229 chat messages and 605 deaths before the win. This
was the first launch the authors tried (section 8), so no failed AI attempt was
selected away.

## Human baseline

**Value used: 162,000 seconds**, HowLongToBeat's main-story median of 45 hours as the
paper cites it in section 3 ("HowLongToBeat's median for Minecraft's main story is 45
hours"). For Minecraft the main story is the dragon kill, the same criterion.

HowLongToBeat aggregates players' logged completion times, the same population the
Portal and Factorio rows use. Those rows read the main-story *mean* and the polled count
from HowLongToBeat's own page. This row carries the median the source paper reports,
because HowLongToBeat's page was not read, so the polled count is blank. For Portal the
mean ran 8% above the median and for Factorio 12%; the Minecraft mean is probably above
45 hours by a similar margin. Nothing else in the row depends on it.

`human_time_low` and `human_time_high` are blank: a `task_timings` value carries no
dataset-made range.

## Compute

Section 6: "Up to the win, the four players processed about 1.35 billion input tokens,
91% of them served from the context cache, and generated about 16 million output
tokens, including 4 million thinking tokens, over roughly 24,000 model calls."

| Quantity | Tokens |
|---|---:|
| Gross input (cached included) | 1.35e9 |
| Cached, 91% | 1.2285e9 |
| Fresh input | 1.215e8 |
| Output, thinking included | 1.6e7 |
| Counted: fresh input + output | 1.375e8 |
| Mean gross input per call, 1.35e9 / 24,000 | 56,250 |

Counted tokens follow COLUMNS `params_tokens`, cache reads excluded. Gemini 4 Argon has
implicit caching only and no cache-write counter or charge, so written positions sit
inside the fresh input and cache creation is zero. The tokens are the four players' up
to the win. The Observer agent monitored the session and never played (section 2.3); it
is an evaluation role outside the work unit and its tokens are not separately
reported, so it is excluded. Context compaction is part of each agent's own operation
and inside the counters as far as the paper says.

`attention_context` is the per-source tier: mean gross input per call, 56,250, which
is the prefix each processed position was appended to.

```
weights   = 2 * N_active * 1.375e8
attention = 4 * L * d_attn * 56,250 * 1.375e8
```

| Active parameters | L | d_attn | Attention ratio | compute_flops |
|---:|---:|---:|---:|---:|
| 50B (low) | 16 | 8,064 | 0.290 | 1.774e19 |
| 120B (central) | 21 | 10,880 | 0.214 | 4.007e19 |
| 320B (high) | 30 | 15,104 | 0.159 | 1.020e20 |

The shape is the dataset's estimated rule with Google's 0.25 layer share
(`research/attention-correction.md#model-architectures`). The range carries only the
parameter band: the context comes from the run's own call count, so it takes no
context band. Script: `research/minecraft-argon-2026-10/compute_minecraft_argon.py`.

The paper's counts are rounded ("about"), which moves the figure by a few percent at
most; it is not a range.

`compute_evidence` is `derived_assumed_inputs`: the token counts are the source's, the
model size is an assumed prior.

### Prices at the run date

The run date is not stated; the paper was submitted two days after Argon's general
availability on 2026-10-13. Google's pricing page lists Argon at introductory rates of
$2.00 input, $0.10 cached input and $10.00 output per million tokens through 30 November
2026, doubling from 1 December. Pricing the counted split:

| Rates | Computed, USD | Paper, USD |
|---|---:|---:|
| Introductory | 525.85 | about 520 |
| Standard | 1,051.70 | about 1,040 |

The match confirms that the paper's 1.35B is gross input with the cache inside it.
`ai_cost_usd` 525.85, `list_price`, dated 2026-10-13, the price sheet's start.
The paper's whole-session figure ($810, with the Observer and a day after the win) is not
used, because it covers more than the work unit.

## Performance and comparison

`match`, by the Portal and Factorio convention: the criterion is completion, the agents
met it on their first launch, and every HowLongToBeat main-story time is a completion.
The comparison is of outcomes, not speed; the team's 27-hour wall clock against the
human 45 hours is not the axis, and four agents worked in parallel.

`comparison_issues`:

- `different_task`: Easy difficulty, where monsters deal less damage and hunger cannot
  kill. HowLongToBeat does not record submitters' difficulty, and most players play
  Normal.
- `different_inputs_or_tools`: Mineflayer reports exact blocks and creatures around the
  player, including blocks behind rock and the dragon's internal state, and its
  pathfinding plugin plans routes; the agents play through programs, not a screen and
  keyboard (section 8). Four players rather than one.

Not flagged: `different_attempt_selection`. Both sides are completions, and the AI run
was the authors' first launch, so neither side selects on success in a way the other
does not. Portal and Factorio flag it because those operators' failed attempts were
unknown; here the paper says there were none.

Also not a flag: the paper notes Argon "knows a great deal about
Minecraft and Mineflayer from its training data". So does a typical human player who
has watched or read about the game; the task is the same either way.

## Model record

`gemini-4-argon` is in `models.csv`
(`research/model-priors/autumn-2026.md#gemini-4-argon`): 120B active, 50-320B, shape
21 layers at 10,880 by the estimated rule. `compute_minecraft_argon.py` reads it from
`models.csv`.

- Release date 2026-10-13, the Gemini API changelog's general-availability entry. The
  ARC-AGI-3 public-demo runs of 3-6 October record the model as `models/barium-bb3`, a
  pre-release identifier; whether the Minecraft run used a pre-release checkpoint is
  not stated.
