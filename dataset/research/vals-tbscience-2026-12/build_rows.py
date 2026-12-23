#!/usr/bin/env python3
"""Candidate rows and existing-row findings from the Vals AI Terminal-Bench-Science
board, updated 2026-12-21, against the 2026-11-19 extract already in the dataset.

Adapted from dataset/research/vals-tbscience-2026-11/build_rows.py (collection
recipe unchanged). Only entries new since the 2026-11-19 board are built:

* Entries with public per-task records: one row per resolved task (the November
  recipe). No new entry has such records, so none are built here.
* Entries with only board-level averages: one collection row at the 70-task
  mean expert estimate, unless the resolution rate is more than one standard
  error below the half-of-human guide (the November rule). Compute is filled
  only where the model has a registry record (--models, plus any
  --candidate-models); otherwise tokens and attended context are filled and
  compute is left for the merge.

Also writes existing-row-changes.csv: each existing points.csv row from this
board whose text cites a board figure that the 2026-12-21 board now shows
differently, with the old and new figure. Nothing in points.csv is changed.

Usage (from the repository root):
  python3 dataset/research/vals-tbscience-2026-12/build_rows.py \
      --view <saved benchmark_view_terminal_bench_science.CtTywgJ7.json> \
      --trajectories <saved public_trajectories.DM3AZzUA.json> \
      --old-board dataset/research/vals-tbscience-2026-11/board-overall.csv \
      --models dataset/models.csv [--candidate-models <csv>] \
      --meta <Terminal-Bench-Science task metadata CSV> \
      --points dataset/points.csv \
      --out <output folder>
Dependencies: Python 3.9+ standard library; dataset/research/attention-correction/architectures.py.
"""
import argparse
import csv
import json
import re
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "dataset" / "research" / "attention-correction"))
from architectures import family_for, shape_from_active  # noqa: E402

CAP = 200000.0
BOARD = "https://www.vals.ai/benchmarks/terminal-bench-science"
COMMIT = "ff55a1b0810a5cc2ebac3ebb007cbe6a26aa2e3b"
TASKS_URL = "https://github.com/harbor-framework/terminal-bench-science/tree/%s/tasks" % COMMIT
NOTE = "research/vals-tbscience-2026-12/vals-tbscience-2026-12.md"
SOURCE = "Vals AI Terminal-Bench-Science 0.1 board"
UPDATED = "2026-12-21"
COLLECTION_TASK_ID = "complete-a-terminal-bench-science-research-workflow-task"

# new board entries without public per-task records -> (provisional model_id, point_id suffix)
NEW_COLLECTION = {
    "openai/gpt-6.3-astra": ("gpt-6-3-astra", "gpt63astra"),
    "anthropic/claude-opus-5-6": ("claude-opus-5-6", "opus56"),
    "anthropic/claude-sonnet-5-6": ("claude-sonnet-5-6", "sonnet56"),
    "minimax/MiniMax-M4": ("minimax-m4", "minimaxm4"),
    "amazon/ergo-1.0": ("ergo-1-0", "ergo10"),
    "amazon/ergo-1.0-2026-12-11": ("ergo-1-0", "ergo10dec11"),
    "thinkingmachines/inkling-2-mini": ("", "inkling2mini"),
}
# keys renamed between the boards (same token totals, same run)
RENAMED = {"google/gemini-4-neon": "google/cobalt-c-high-1p00",
           "thinkingmachines/inkling-2-mini": "thinkingmachines/inkling-mini-1117"}


def f(x):
    return None if x in ("", None, "None") else float(x)


def flops_at(model, n_active, P, ctx):
    if model["attention_basis"] == "estimated":
        L, W = shape_from_active(n_active, family_for(model["company"]))
    else:
        L, W = int(model["attention_layers"]), int(model["attention_width"])
    return 2.0 * n_active * P + 4.0 * L * W * ctx * P


def main():
    ap = argparse.ArgumentParser()
    for k in ["view", "trajectories", "old_board", "models", "meta", "points", "out"]:
        ap.add_argument("--" + k.replace("_", "-"), required=True)
    ap.add_argument("--candidate-models")
    a = ap.parse_args()
    out = Path(a.out)

    ov = json.load(open(a.view))["tasks"]["overall"]
    idx = {r["model"] for r in json.load(open(a.trajectories))["runs"]}
    old = {r["model"]: r for r in csv.DictReader(open(a.old_board, newline=""))}
    reg = {r["model_id"]: r for r in csv.DictReader(open(a.models, newline=""))}
    if a.candidate_models:
        for r in csv.DictReader(open(a.candidate_models, newline="")):
            reg[r["model_id"]] = r
    meta = list(csv.DictReader(open(a.meta, newline="")))
    mean_h = statistics.fmean(float(m["expert_time_estimate_hours"]) for m in meta)
    pts = list(csv.DictReader(open(a.points, newline="")))
    header = list(pts[0].keys())
    coll_desc = next(r["task_description"] for r in pts if r["task_id"] == COLLECTION_TASK_ID)

    # Gemini 4 Neon is the November cobalt-c-high-1p00 run, which already has a row
    new_keys = sorted(set(ov) - set(old) - {"google/gemini-4-neon"})
    rows, calcs, held = [], [], []
    for vm in new_keys:
        b = ov[vm]
        if vm in idx:
            raise SystemExit("new entry with per-task records, needs the per-task recipe: " + vm)
        mid, short = NEW_COLLECTION[vm]
        acc, se = b["accuracy"] / 100, b["stderr"] / 100
        if acc < 0.5 and (0.5 - acc) > se:
            held.append(dict(vals_model=vm, model_id=mid, accuracy=b["accuracy"], stderr=b["stderr"],
                             reason=("no public per-task records; resolution rate %.2f%% is %.1f "
                                     "standard errors below the half-of-human guide"
                                     % (acc * 100, (0.5 - acc) / se)) if se > 0 else
                                    "no public per-task records; resolved none of the 70 tasks"
                                    + ("; same run as the November entry %s (identical token totals)"
                                       % RENAMED[vm] if vm in RENAMED else "")))
            continue
        tt, tm = b["token_totals"], b["turn_metrics"]
        I, C, O = float(tt["input_tokens"]), float(tt["cache_read_tokens"]), float(tt["output_tokens"])
        P = (I - C + O) / 70.0
        ctx = min(C / (70.0 * float(tm["avg_turns"])), CAP, P / 2.0)
        model = reg.get(mid)
        flops = lo = hi = ratio = None
        if model and model.get("active_parameters"):
            n_act = float(model["active_parameters"])
            L, W = int(model["attention_layers"]), int(model["attention_width"])
            ratio = 2.0 * L * W * ctx / n_act
            flops = float(model["flops_per_token"]) * P * (1 + ratio)
            if model.get("active_parameters_low"):
                lo = flops_at(model, float(model["active_parameters_low"]), P, ctx)
                hi = flops_at(model, float(model["active_parameters_high"]), P, ctx)
        pid = "agen-tbsci-collection-vals%s" % short
        rows.append({k: "" for k in header} | dict(
            point_id=pid, task="Complete a Terminal-Bench-Science research workflow task",
            task_category="research_analysis", task_description=coll_desc, model_id=mid,
            compute_scope="inference",
            compute_flops=repr(flops) if flops else "",
            compute_flops_low=repr(lo) if lo else "", compute_flops_high=repr(hi) if hi else "",
            human_skill="expert", human_time_scope="task_performance",
            human_time=repr(round(mean_h * 3600, 2)), performance_vs_human="below",
            comparison_issues="different_attempt_selection",
            compute_evidence="derived_assumed_inputs" if flops else "",
            human_time_evidence="source_estimate",
            performance_evidence=("The run resolved %.2f%% of the 70 tasks, one graded run each "
                                  "(standard error %.2f pp). No human attempt was scored: the "
                                  "authors' expert time estimates how long a domain expert needs "
                                  "to finish a task, so the implied baseline is completion."
                                  % (acc * 100, se * 100)),
            human_time_statistic="mean", human_time_subset="not_applicable",
            human_attempts="not_applicable",
            human_time_source="%s; %s#human-time" % (TASKS_URL, NOTE),
            compute_method="params_tokens", compute_statistic="mean", compute_subset="all",
            ai_attempts="70",
            compute_source="%s; %s#collection-rows; research/attention-correction.md" % (BOARD, NOTE),
            tokens=repr(P), tokens_accounting="input_cache_creation_output",
            source_dataset=SOURCE,
            source_record=("%s, board updated %s, model %s under Mini-SWE-agent at %s, one "
                           "graded run over the 70 tasks; token totals and turn "
                           "count from the board's own payload; task times from the repository "
                           "at commit %s; performance: the same board's accuracy"
                           % (BOARD, UPDATED, vm,
                              ("reasoning effort " + b["reasoning_effort"]) if b.get("reasoning_effort")
                              else "Vals's default settings", COMMIT)),
            notes=("Collection average: Vals publishes no per-task records for this model. "
                   "Tokens are the board's measured totals over 70 tasks, input less cache reads "
                   "plus output; attention_context is cache reads per call over the board's "
                   "%.1f turns per task." % float(tm["avg_turns"])),
            ai_cost_usd="%.5f" % float(b["cost_per_test"]), ai_cost_basis="reported",
            ai_cost_date=UPDATED, human_cost_basis="not_available",
            attention_context=repr(round(ctx, 1)),
            attention_ratio=repr(round(ratio, 4)) if ratio else "",
            task_id=COLLECTION_TASK_ID, frontier=""))
        calcs.append(dict(point_id=pid, vals_model=vm, model_id=mid,
                          model_in_registry=bool(model), accuracy=b["accuracy"], stderr=b["stderr"],
                          input_tokens_per_task=I / 70, cache_reads_per_task=C / 70,
                          cache_writes_per_task=float(tt.get("cache_write_tokens") or 0) / 70,
                          output_tokens_per_task=O / 70, avg_turns=tm["avg_turns"],
                          counted_tokens=P, attention_context=ctx, attention_ratio=ratio,
                          compute_flops=flops, flops_low=lo, flops_high=hi,
                          cost_per_test=b["cost_per_test"], expert_hours_mean=mean_h))

    # existing rows whose text cites a board figure that has since changed
    changes = []
    acc_re = re.compile(r"resolved (\d+\.\d+)% of the (?:board's )?70 tasks")
    se_re = re.compile(r"standard error (\d+\.\d+) pp")
    for r in pts:
        if r["source_dataset"] != SOURCE or "board updated 2026-11-19" not in r["source_record"]:
            continue
        m = re.search(r"model (\S+) under Mini-SWE-agent", r["source_record"])
        vm = m.group(1)
        key = next((k for k, v in RENAMED.items() if v == vm), vm)
        b = ov.get(key)
        cited = acc_re.search(r["performance_evidence"])
        if b is None:
            changes.append(dict(point_id=r["point_id"], vals_model=vm, field="performance_evidence",
                                cited="%s%%" % cited.group(1) if cited else "",
                                dec_board="entry no longer on the board", label_now=r["performance_vs_human"],
                                label_change="no"))
            continue
        if cited and abs(float(cited.group(1)) - b["accuracy"]) > 0.006:
            se_c = se_re.search(r["performance_evidence"])
            changes.append(dict(
                point_id=r["point_id"], vals_model=vm, field="performance_evidence",
                cited="%s%%" % cited.group(1) + (" (SE %s pp)" % se_c.group(1) if se_c else ""),
                dec_board="%.2f%%" % b["accuracy"] + (" (SE %.2f pp)" % b["stderr"] if se_c else ""),
                label_now=r["performance_vs_human"],
                label_change="no" if r["performance_vs_human"] == "match" or b["accuracy"] < 85 else "check"))
        if key != vm:
            changes.append(dict(point_id=r["point_id"], vals_model=vm, field="source_record",
                                cited="model key %s" % vm, dec_board="model key %s" % key,
                                label_now=r["performance_vs_human"], label_change="no"))

    with open(out / "vals-tbscience-2026-12.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, lineterminator="\r\n")
        w.writeheader(); w.writerows(sorted(rows, key=lambda r: r["point_id"]))
    with open(out / "vals-tbscience-2026-12-calculations.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(calcs[0]), lineterminator="\r\n")
        w.writeheader(); w.writerows(calcs)
    with open(out / "vals-tbscience-2026-12-held-back.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(held[0]), lineterminator="\r\n")
        w.writeheader(); w.writerows(held)
    with open(out / "existing-row-changes.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(changes[0]), lineterminator="\r\n")
        w.writeheader(); w.writerows(changes)
    print(json.dumps(dict(rows=len(rows), held=len(held), existing_changes=len(changes),
                          new_keys=new_keys), indent=1))


if __name__ == "__main__":
    main()
