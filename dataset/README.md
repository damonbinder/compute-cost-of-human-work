# AI compute vs human time — dataset

For a given task, how much compute does an AI system spend on it, and how much
active time does a human spend on the same task? Each row pairs the two and says
how the AI's performance compared with the human's.

The dataset was built with the assistance of ChatGPT Astra 6, Claude Fable 5.1,
Claude Fable 5.2, and Claude Opus 5.

This is version 2.0, tagged `v2-2026-12-23`. The first release is the tag
`v1-2026-09-17`. Later commits on `main` may revise the data; cite the tag for
the version described here. What changed between the two is listed at the end.

## The files

| File | What it holds |
|---|---|
| `points.csv` | 4,947 rows, 49 columns. One row is one task × one AI system; 586 tasks, of which 512 have a frontier row. |
| `models.csv` | 415 rows, 20 columns. The model registry: release date, parameters, FLOPs per token, attention shape. |
| `COLUMNS.md` | The field definitions and allowed values for both files. |
| `research/` | 570 derivation notes, one per study, plus the calculation scripts and the hand-made inputs they read. What those scripts wrote is not shipped. |

## How to read a row

Three numbers and a label carry the comparison:

- `compute_flops` — the AI's compute for the unit of work described in
  `task_description`, in FLOPs.
- `human_time` — a human's active time on the same unit of work, in seconds.
- `performance_vs_human` — `below`, `match` or `above`. There is no `unknown`
  and no `far_below`: a row whose evidence does not support a comparison, or
  where the AI does not do the job, is withheld rather than labelled.
- `compute_scope` and `human_time_scope` say what is inside each figure, and
  `compute_evidence` and `human_time_evidence` say how good the evidence for it
  is. Read both before comparing rows.

`model_id` joins to `models.csv`. Rows are not independent: one task often appears
under several models, and rows sharing a `source_dataset` usually share their
human timings and their model assumptions.

## One row per task

Because a task appears once per model, and sometimes once per configuration of a
model, a count over the rows counts models rather than tasks. Two columns give
the task-level view:

- `task_id` — the task itself. Rows sharing it cover the same unit of work,
  including rows that differ only in the model's scaffold or effort level.
- `frontier` — `yes` on the one row per task that reaches the human baseline
  most cheaply: the cheapest row labelled `match` or `above`. It is `no` on the rows that row beat, and `no` on
  every row of a task where nothing has reached the baseline yet.

Filtering to `frontier == yes` is the recommended view for a question about
tasks: 512 rows, one per task, each the cheapest compute at which that task has
been done to human standard. No row is left blank. A task whose rows disagree on
`human_time` is left untagged until the disagreement is settled, and the
twenty-two tasks that were in that position are recorded in
`research/frontier/frontier.md`. The tag is derived from the data by
`research/frontier/frontier.py`, so it stays correct as rows are added.

## Provenance

Every value is derivable. The citation columns — `human_time_source`,
`compute_source`, `source_record`, `parameter_source`, `model_release_source` —
carry public URLs and paths into `research/`, and every one of those paths
resolves to a file in this folder. The retained copies of the sources themselves
are not shipped here; the notes describe where each came from.

## What changed since version 1

Version 1 had 1,684 rows over 484 tasks, 329 models, and 42 columns. No row
from it has been removed.

- **3,263 new rows.** Most come from sources published since September 2026:
  Terminal-Bench 4.1 (1,359 rows), the MirrorCode leaderboard (862), the Vals Terminal-Bench-Science board (410),
  METR's Q4 2026 time-horizon tasks (227), the official Terminal-Bench-Science
  board's later entries (128), SWE-Marathon v1.2 (81), new ARC-AGI-3 entries,
  ALE-Bench's later configurations (37), GDPval-AA v2.1 (24), an AISI cyber
  range, language models driving a robot arm, an agent set against
  private investigators, six more AI-found results in research mathematics, and
  a handful of long single runs.
- **Visual tasks done at a person's level.** 27 rows on recognizing, locating,
  counting and reading from single images, and on playing games and judging
  short video clips from pixels. Seven are cheaper systems on tasks version 1
  already had, including ImageNet, MNIST and face verification, and twenty are
  new tasks. Their notes are in `research/visual-tasks/`.
- **Six input columns**, `input_type` to `input_evidence`: how much the AI
  read over the unit of work, in bits, where that could be counted. Filled on
  1,113 rows.
- **A looking-time column**, `human_visual_time`: for a single-image task, the
  time a person needs to look at the image, as distinct from the whole task
  time in `human_time`, which also covers finding the label and typing,
  clicking or drawing the answer. Filled on 32 rows over 24 tasks.
- **The frontier is the cheapest row at or above the human.** In version 1 a
  row matching the human outranked a cheaper row that beat the human. A system
  that beats the human has done the task to human standard, so the cheapest
  such row is now the frontier. Six of version 1's tasks changed their
  frontier row.
- **Compute credits prompt caching.** A row's compute is what the work costs
  run sensibly, with prompt caching wherever the provider offered it, rather
  than what a particular harness spent. Version 1 charged the METR
  time-horizon rows at every counted position; the 277 of them whose model had
  a cached tier now fall by a median factor of 0.50, and 178 rows from nine
  other sources by a median 0.82. A further 29 rows whose sources publish no
  cache counts, or whose harness could not cache, are recomputed as cached runs
  from the structure of their dialogs. Rows are charged as run only where
  caching was not offered for the model at the time, where nothing in one
  attempt repeats, where caching would not have lowered the run's cost, or, on
  one GDPval row, where compute is inverted from a bill with no cache split.
- **Two human levels are now measured.** The MNIST rows rest on NIST's
  measurements of people classifying the digits the MNIST test set was drawn
  from, and the printed-text rows on a timed transcription of the test image.
  Both were assumed in version 1.
- **The notes were edited down to their evidence.** Sections describing rows
  that were never published, revision history, and pointers to files outside
  this folder are gone.
