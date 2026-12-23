# The frontier row of a task

`points.csv` carries one row per task × AI system, so most tasks appear several
times over and a count of rows counts models. `task_id` says which rows are the
same task, and `frontier` marks the one row per task that reaches the human
baseline most cheaply. Filtering to `frontier == yes` gives the one-row-per-task
view.

The rule:

- The frontier row is the cheapest row of the task labelled `match` or `above`,
  which is the least compute at which the task has been done at or above the
  human baseline. A cheaper `below` row does not win the tag.
- A task all of whose rows sit `below` has no frontier row at all. Every row is
  tagged `no`.
- A task whose rows disagree on `human_time` is not eligible. Every row is left
  blank.

The script is `frontier.py`, beside this note. `--check` prints a run summary
and reports the derived tag against the file; `--write` writes the tag into
`points.csv`.

## Where the tag lands

Tasks with no frontier row are the ones no model has yet done to human
standard, and they belong in a count of tasks as much as the tasks with one.
Reading `frontier == no` as "beaten" is therefore wrong on those rows.

## How a task is keyed

`task_id` is asserted in the CSV rather than computed from the task name,
because the name is not a reliable key in either direction. Some rows name the
model or its configuration in `task` — "Learn to read written Basque (Latxa
70B)", "Create a low-poly cabin scene (gpt-5.6-sol ultra)" — which would split
one task into as many tasks as there are configurations, whereas different
scaffolds, effort levels and other configurations compete for the one tag.
Stripping a trailing parenthetical instead would merge the four
`Resolve a SWE-bench Verified issue` rows, which are four human-fix-time bins of
the benchmark and four different units of work. Neither transformation is
mechanical, so the grouping is in the data where it can be read and checked.

The seeded values are the slugified task name, with four families merged where
the parenthetical named a model or a configuration of one:

| Task | Rows | Merged variants |
|---|---|---|
| Annotate coherence errors in a book summary | 2 | 2 |
| Check concatenated parentheses | 2 | 2 |
| Solve an ARC-AGI-2 test grid | 6 | 6 |
| Solve one unseen ARC-AGI-3 environment on first exposure | 9 | 9 |

The ARC-AGI-3 grid of nine harness × reasoning-level configurations resolves to
one row, `game-arcagi3-astra-pa-max`, and the parentheses-checking pair to
`code-function-parentheses-qwen25coder7b`. The summary-annotation pair,
hierarchical against incremental, sits `below` on both rows and so has no
frontier row. The ARC-AGI-2 family takes one human duration and also includes
`reas-arcagi-v2-gemini3dt` and `reas-arcagi-v2-grok420`, built on the same
benchmark and the same case-mix construction; four of its six rows come from the
name merge.

## A human time the AI's own level defines is its own task

Seven families are kept apart: the five skill-acquisition families, the cabin
scene and the two personal-website rows. Their rows do not share a job. Each
training run reached a different level, and each row's human time is the time
to learn to *that* level, so a human learning to the proficiency of Latxa 13B is
not doing the work a human learning to Latxa 70B's proficiency does. The
cabin-scene rows work the same way, one step removed: each row's human time
estimates reproducing that configuration's own output at comparable quality,
which is why all ten sit at `match` by construction and why they spread over
seven durations.

**The rule this establishes.** Where a row's `human_time` is defined by the
level the AI itself reached, the row is its own task and is never merged with
another configuration's row. A configuration that competes for one tag has to
be competing against one human duration; these rows are not. The twenty-seven
rows below are therefore twenty-seven single-row tasks, each its own frontier
row:

| Family | Rows, each its own task |
|---|---|
| Acquire English grammatical discrimination | 4 |
| Build and hand off a personal website | 2 |
| Create a low-poly cabin scene | 10 |
| Improve Portuguese academic and cultural task performance | 2 |
| Learn to read written Basque | 2 |
| Learn to write short OCaml functions | 2 |
| Learn to write short Python functions | 5 |

All twenty-seven sit at `match`, so each is tagged `yes`. The two website rows
are the cabin situation without the parenthetical: each row's human time is an
expert's time to reproduce what that model itself delivered, a 221-line page
against a 433-line one, so 8,400 and 10,800 seconds are two jobs and not two
estimates of one. Their `task_id` values take the model from `model_id`, which
is where the configuration lives when the task name does not carry it:
`build-and-hand-off-a-personal-website-opus-4-1` and
`build-and-hand-off-a-personal-website-sonnet-4-5`.

## Tasks left out because human_time varies

No task is left out. A task whose rows pair the same named work against
different human durations gives a frontier row nothing to be cheapest against,
so every row would be left blank, neither tagged nor beaten.

Tasks whose rows once paired one job against several durations take one human
time per task, and the reasoning for each is in its own research note: the
eleven HCAST tasks adopt METR's Time Horizon 1.1 human rating on every row,
including the rows whose AI runs came from the 1.0 export, because the two
ratings are a retiming of one baseline; `classify-an-imagenet-image` takes
Shankar et al.'s measured 26-second median over Karpathy's approximate
one-image-per-minute pace; `choose-a-chess-move-from-a-text-board` takes the
rating-pooled 7.1-second move time rather than the bin matching each model's
Estimated Human Elo; `negotiate-a-three-item-allocation` takes 74.22 seconds,
the recipe at the mean of the two published dialogue lengths; and
`solve-an-arc-agi-2-test-grid` takes 255.21 seconds over every human-viewed case
rather than each run's response-complete subset, on all six of its rows.

## Keeping the tag current

`frontier` is derived, never edited. After rows are added or a
`performance_vs_human`, `compute_flops` or `human_time` value changes:

```
python3 dataset/research/frontier/frontier.py --seed-task-ids   # fills blank task_id from the task name
python3 dataset/research/frontier/frontier.py --write           # rewrites the frontier column
```

A new row on a task already in the file must take that task's existing
`task_id`; the seeding step only fills blanks, and a slug minted from a name
carrying a configuration would make a new task out of an old one.
