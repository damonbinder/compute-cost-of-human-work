#!/usr/bin/env python3
"""Candidate rows from the Vals AI Terminal-Bench-Science board, updated 2026-11-19.

Two kinds of row, following the two recipes already in the dataset:

* Per task (research/terminal-bench-science/terminal-bench-science.md): for the
  42 board entries whose per-task records Vals publishes, one row per task the
  model resolved, against that task's author expert estimate, `match`.
* Collection (the existing agen-tbsci-gpt6astra-valsai row): for entries with
  only the board-level averages, one row at the 70-task mean expert estimate,
  built only where the resolution rate clears the half-of-human guide.

Inputs (all in this folder unless given): board-overall.csv, task-records.csv,
billed-prices.csv (from extract_board.py); dataset/models.csv and the candidate
registry rows; the task metadata extract
agent-work/sources/terminal-bench-science/tbscience-task-metadata.csv;
dataset/points.csv for existing task_id and task_description values.

Usage:
  python3 dataset/research/vals-tbscience-2026-11/build_rows.py \
      --models dataset/models.csv \
      --candidate-models agent-work/candidates/vals-tbscience-2026-11-models.csv \
      --meta agent-work/sources/terminal-bench-science/tbscience-task-metadata.csv \
      --points dataset/points.csv \
      --descriptions dataset/research/vals-tbscience-2026-11/new-task-descriptions.csv \
      --out agent-work/candidates
Dependencies: Python 3.9+ standard library.
"""
import argparse
import csv
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "attention-correction"))
from architectures import family_for, shape_from_active  # noqa: E402

CAP = 200000.0
BOARD = "https://www.vals.ai/benchmarks/terminal-bench-science"
COMMIT = "ff55a1b0810a5cc2ebac3ebb007cbe6a26aa2e3b"
TASKS_URL = "https://github.com/harbor-framework/terminal-bench-science/tree/%s/tasks" % COMMIT
NOTE = "research/vals-tbscience-2026-11/vals-tbscience-2026-11.md"
SOURCE = "Vals AI Terminal-Bench-Science 0.1 board"
UPDATED = "2026-11-19"
COLLECTION_TASK_ID = "complete-a-terminal-bench-science-research-workflow-task"

# Vals model key -> (model_id, point_id suffix, configuration note)
MODELS = {
    "alibaba/qwen3.8-max": ("qwen3.8-2.4t-a95b", "qwen38max", "Served as Qwen 3.8 Max, which Epoch records as the 2.4T-total, 95B-active Qwen3.8 release."),
    "anthropic/claude-fable-5": ("claude-fable-5", "fable5", "Anthropic serves Fable 5 with an Opus 4.8 fallback, so a share of turns may have run on a different model."),
    "anthropic/claude-fable-5-1": ("claude-fable-5-1", "fable51", ""),
    "anthropic/claude-opus-4-8": ("claude-opus-4-8", "opus48", ""),
    "anthropic/claude-opus-5": ("claude-opus-5-max", "opus5", ""),
    "anthropic/claude-opus-5-5": ("claude-opus-5-5", "opus55", ""),
    "anthropic/claude-sonnet-5": ("claude-sonnet-5", "sonnet5", ""),
    "anthropic/claude-sonnet-5-5": ("claude-sonnet-5-5", "sonnet55", ""),
    "deepseek/deepseek-v4-flash-0731": ("deepseek-v4-flash-0731", "dsv4flash", ""),
    "deepseek/deepseek-v4-pro-0813": ("deepseek-v4-pro-0813", "dsv4pro", ""),
    "fireworks/ember-1": ("fireworks-ember-1", "ember1", ""),
    "google/gemini-3.1-pro-preview": ("gemini-3.1-pro-preview", "gem31pro", ""),
    "google/gemini-3.5-flash": ("gemini-3.5-flash", "gem35flash", ""),
    "google/gemini-3.6-flash": ("gemini-3-6-flash", "gem36flash", ""),
    "google/gemini-3.7-flash": ("gemini-3-7-flash", "gem37flash", ""),
    "google/gemini-3.8-flash": ("gemini-3-8-flash", "gem38flash", ""),
    "google/gemini-4-argon": ("gemini-4-argon", "gem4argon", ""),
    "grok/grok-4.6": ("grok-4-6", "grok46", ""),
    "grok/grok-4.7": ("grok-4-7", "grok47", ""),
    "kimi/kimi-k3": ("kimi-k3", "kimik3", ""),
    "meta/muse_spark_1_3": ("muse-spark-1-3", "musespark13", ""),
    "meta/muse_spark_1_3_max": ("muse-spark-1-3", "musespark13max", "Vals's max-effort configuration of Muse Spark 1.3."),
    "meta/muse-wonder": ("muse-wonder", "musewonder", ""),
    "meta/muse-wonder-full": ("muse-wonder-full", "musewonderfull", ""),
    "openai/gpt-5.6-sol": ("gpt-5-6-sol", "gpt56sol", ""),
    "openai/gpt-5.6-terra": ("gpt-5-6-terra", "gpt56terra", ""),
    "openai/gpt-6-astra": ("gpt-6-astra", "gpt6astra", ""),
    "openai/gpt-6-luna": ("gpt-6-luna", "gpt6luna", ""),
    "openai/gpt-6-sol": ("gpt-6-sol", "gpt6sol", ""),
    "openai/gpt-6.1-sol": ("gpt-6-1-sol", "gpt61sol", ""),
    "reflection/Beam-1.0": ("beam-1-0", "beam10", ""),
    "stepfun/step-5-preview": ("step-5-preview", "step5", ""),
    "xiaomi/mimo-v2.6-flash": ("mimo-v2-6-flash", "mimo26flash", ""),
    "xiaomi/mimo-v2.6-pro": ("mimo-v2-6-pro", "mimo26pro", ""),
    "zai/glm-5.3-flash": ("glm-5.3-flash", "glm53flash", ""),
    # entries with no resolved task in the public records
    "alibaba/qwen3.8-27b": ("qwen3.8-27b", "qwen3827b", ""),
    "anthropic/claude-haiku-5-5": (None, "haiku55", ""),
    "deepseek/deepseek-v4.1-flash": (None, "dsv41flash", ""),
    "inception/mercury-2.5": (None, "mercury25", ""),
    "openai/gpt-5.6-luna": ("gpt-5-6-luna", "gpt56luna", ""),
    "tencent/hy4-preview": (None, "hy4", ""),
    "zai/glm-5.3": ("glm-5.3", "glm53", ""),
}
# board entries with no public per-task records: collection rows
COLLECTION = {
    "openai/gpt-6.2-astra": ("gpt-6-2-astra", "gpt62astra"),
    "google/cobalt-c-high-1p00": ("gemini-4-neon", "gem4neon"),
    "openai/gpt-6.2-sol": ("gpt-6-2-sol", "gpt62sol"),
    "anthropic/claude-fable-5-2": ("claude-fable-5-2", "fable52"),
    "kimi/kimi-k3.1-pro": (None, "kimik31pro"),
    "thinkingmachines/inkling-2-small": (None, "inkling2small"),
    "thinkingmachines/inkling-mini-1117": (None, "inklingmini"),
}

HEADER = None  # read from points.csv


def f(x):
    return None if x in ("", None, "None") else float(x)


def shape_at(model, n_active):
    if model["attention_basis"] == "estimated":
        return shape_from_active(n_active, family_for(model["company"]))
    return int(model["attention_layers"]), int(model["attention_width"])


def flops_at(model, n_active, P, ctx):
    L, W = shape_at(model, n_active)
    return 2.0 * n_active * P + 4.0 * L * W * ctx * P


def main():
    global HEADER
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--candidate-models", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--points", required=True)
    ap.add_argument("--descriptions", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)

    reg = {r["model_id"]: r for r in csv.DictReader(open(a.models, newline=""))}
    for r in csv.DictReader(open(a.candidate_models, newline="")):
        reg[r["model_id"]] = r
    meta = {r["task"]: r for r in csv.DictReader(open(a.meta, newline=""))}
    pts = list(csv.DictReader(open(a.points, newline="")))
    HEADER = list(pts[0].keys())
    existing = {}
    for r in pts:
        if r["task_id"].startswith("complete-the-terminal-bench-science-task-"):
            existing[r["task_id"]] = r["task_description"]
        if r["task_id"] == COLLECTION_TASK_ID:
            coll_desc = r["task_description"]
    newdesc = {r["task"]: r["task_description"]
               for r in csv.DictReader(open(a.descriptions, newline=""))} \
        if Path(a.descriptions).exists() else {}

    board = {r["model"]: r for r in csv.DictReader(open(HERE / "board-overall.csv", newline=""))}
    prices = {r["model"]: r for r in csv.DictReader(open(HERE / "billed-prices.csv", newline=""))}
    recs = list(csv.DictReader(open(HERE / "task-records.csv", newline="")))

    # per-model run date and harness version, from the downloaded trajectories
    run_date, agent_ver = {}, {}
    for t in recs:
        if t["traj_downloaded"] == "True":
            d = t["traj_first_timestamp"][:10]
            run_date[t["model"]] = min(run_date.get(t["model"], d), d)
            agent_ver[t["model"]] = t["agent_version"]

    rows, calcs, disp, recon = [], [], [], []
    missing_desc = set()
    by_model = {}
    for t in recs:
        by_model.setdefault(t["model"], []).append(t)

    for vm, ts in sorted(by_model.items()):
        mid, short, cfg = MODELS[vm]
        b = board[vm]
        I_m, C_m = f(b["input_tokens"]), f(b["cache_read_tokens"])
        W_m = f(b["cache_write_tokens"]) or 0.0
        O_m = f(b["output_tokens"])
        P_m = I_m - C_m + O_m
        n_call = P_m / (70.0 * f(b["avg_turns"]))      # counted tokens per call, the run's own cadence
        pr = prices.get(vm)
        if pr:
            fresh = I_m - C_m - W_m
            p_fresh, p_w = f(pr["p_fresh"]), f(pr["p_cache_write"])
            p_N = (fresh * p_fresh + W_m * p_w) / (fresh + W_m) if W_m else p_fresh
            p_c, p_o = f(pr["p_cache_read"]), f(pr["p_output"])
        solved_sum, n_tasks = 0.0, 0
        for t in sorted(ts, key=lambda x: x["task"]):
            I, O, cost = f(t["input_tokens"]), f(t["output_tokens"]), f(t["cost"])
            # cache reads: the trajectory's own count where downloaded, else
            # solved from the task's billed cost at the run's fitted prices
            if t["traj_downloaded"] == "True":
                C = f(t["traj_cached_tokens"])
                c_basis = "trajectory"
            elif pr and cost is not None:
                N = (cost * 1e6 - p_c * I - p_o * O) / (p_N - p_c)
                C = I - N
                c_basis = "cost_solve"
            else:
                C, c_basis = None, "none"
            if C is not None:
                solved_sum += I - C
                n_tasks += 1
            if float(t["pass_percentage"]) < 100:
                disp.append(dict(vals_model=vm, model_id=mid or "", task=t["task"],
                                 expert_hours=meta[t["task"]]["expert_time_estimate_hours"],
                                 resolved=0, reason="not resolved in the run's one graded attempt; "
                                 "the row would sit substantially below the completion the "
                                 "expert estimate implies"))
                continue
            md = meta[t["task"]]
            hours = float(md["expert_time_estimate_hours"])
            tid = "complete-the-terminal-bench-science-task-" + t["task"]
            desc = existing.get(tid) or newdesc.get(t["task"])
            if not desc:
                missing_desc.add(t["task"])
                desc = ""
            model = reg.get(mid)
            note = []
            if C is None or model is None or not model.get("active_parameters"):
                P = ctx = ratio = flops = lo = hi = None
                if C is not None:
                    P = I - C + O
                note.append("No compute: %s." % (
                    "no cost or trajectory fixes the cache split" if C is None else
                    "the model has no parameter prior (see the research note)"))
            else:
                P = I - C + O
                if c_basis == "trajectory":
                    calls_t = float(t["traj_llm_calls"])
                    ctx_basis = "the trajectory's own %d calls" % int(calls_t)
                else:
                    calls_t = P / n_call
                    ctx_basis = ("the run's own %.0f counted tokens per call (board turn count)"
                                 % n_call)
                ctx = min(C / calls_t, CAP, P / 2.0)
                n_act = float(model["active_parameters"])
                L, W = int(model["attention_layers"]), int(model["attention_width"])
                ratio = 2.0 * L * W * ctx / n_act
                flops = float(model["flops_per_token"]) * P * (1.0 + ratio)
                lo = hi = None
                if model.get("active_parameters_low"):
                    lo = flops_at(model, float(model["active_parameters_low"]), P, ctx)
                    hi = flops_at(model, float(model["active_parameters_high"]), P, ctx)
                note.append("One graded run; compute is that run's counted tokens, fresh input "
                            "plus cache writes plus output, with %s cache reads excluded and "
                            "entering only the attended context (%s)."
                            % (format(round(C), ","), "read from the trajectory" if c_basis ==
                               "trajectory" else "solved from the task's billed cost at the "
                               "run's per-call prices"))
                note.append("attention_context is cache reads per call over %s." % ctx_basis)
            if cfg:
                note.append(cfg)
            ver = agent_ver.get(vm, "")
            note.append("Run under Mini-SWE-agent%s at %s." % (
                " " + ver if ver else "",
                ("reasoning effort " + b["reasoning_effort"]) if b["reasoning_effort"]
                else ("compute effort " + b["compute_effort"]) if b["compute_effort"]
                else "Vals's default settings"))
            perf = ("The model resolved this task in its one graded attempt, so the task was "
                    "completed. No human attempt was scored or timed: the task author's expert "
                    "time estimate is how long a focused domain expert needs to finish this task, "
                    "so the human baseline it implies is completion, which the resolved attempt "
                    "meets. The same run resolved %.2f%% of the board's 70 tasks."
                    % float(b["accuracy"]))
            pid = "agen-tbsci-%s-vals%s" % (t["task"], short)
            cost_ok = cost is not None
            rows.append({k: "" for k in HEADER} | dict(
                point_id=pid,
                task="Complete the Terminal-Bench-Science task " + t["task"],
                task_category="research_analysis", task_description=desc,
                model_id=mid, compute_scope="inference",
                compute_flops=repr(flops) if flops else "",
                compute_flops_low=repr(lo) if lo else "",
                compute_flops_high=repr(hi) if hi else "",
                human_skill="expert", human_time_scope="task_performance",
                human_time=repr(hours * 3600.0), performance_vs_human="match",
                comparison_issues="none_identified",
                compute_evidence="derived_assumed_inputs" if flops else "",
                human_time_evidence="source_estimate", performance_evidence=perf,
                human_time_statistic="point_estimate", human_time_subset="not_applicable",
                human_attempts="not_applicable",
                human_time_source="%s/%s/%s/%s/task.toml; %s#human-time"
                                  % (TASKS_URL, md["domain"], md["field"], t["task"], NOTE),
                compute_method="params_tokens", compute_statistic="mean",
                compute_subset="successful", ai_attempts="1",
                compute_source="%s; %s#compute; research/attention-correction.md" % (BOARD, NOTE),
                tokens=repr(P) if P else "",
                tokens_accounting="input_cache_creation_output",
                source_dataset=SOURCE,
                source_record=("%s, board updated %s, model %s under Mini-SWE-agent, one graded "
                               "run over the tasks of Terminal-Bench-Science 0.1; per-task tokens, "
                               "cost and pass from the board's public trajectory index, trajectory "
                               "artifact sha256 %s; task definition and expert time estimate from "
                               "the repository at commit %s; performance: the same index's "
                               "pass_percentage" % (BOARD, UPDATED, vm, t["artifact_sha256"], COMMIT)),
                notes=" ".join(note),
                ai_cost_usd=("%.5f" % cost) if cost_ok else "",
                ai_cost_basis="reported" if cost_ok else "not_available",
                ai_cost_date=run_date.get(vm, UPDATED) if cost_ok else "",
                human_cost_basis="not_available",
                attention_context=repr(round(ctx, 1)) if ctx else "",
                attention_ratio=repr(round(ratio, 4)) if ratio else "",
                task_id=tid, frontier=""))
            calcs.append(dict(point_id=pid, vals_model=vm, model_id=mid, task=t["task"],
                              expert_hours=hours, input_tokens=I, output_tokens=O, cost=cost,
                              cache_reads=C, cache_basis=c_basis, counted_tokens=P,
                              attention_context=ctx, attention_ratio=ratio,
                              compute_flops=flops, flops_low=lo, flops_high=hi,
                              flops_per_human_second=(flops / (hours * 3600)) if flops else None))
        n_pub = sum(float(t["pass_percentage"]) >= 100 for t in ts)
        if n_pub == 0 and float(b["accuracy"]) > 0:
            disp.append(dict(vals_model=vm, model_id=mid or "", task="(entry)",
                             expert_hours="", resolved=b["accuracy"],
                             reason="the board credits %s%% but the public per-task index marks "
                                    "no task resolved, so no task can be identified"
                                    % b["accuracy"]))
        recon.append(dict(vals_model=vm, tasks_public=len(ts), tasks_with_split=n_tasks,
                          board_noncached_per_task=(I_m - C_m) / 70.0,
                          public_noncached_per_task=(solved_sum / n_tasks) if n_tasks else None,
                          tokens_per_call=n_call, board_accuracy=b["accuracy"],
                          public_resolved=sum(float(t["pass_percentage"]) >= 100 for t in ts)))

    # collection rows
    mean_h = statistics.fmean(float(m["expert_time_estimate_hours"]) for m in meta.values())
    for vm, (mid, short) in COLLECTION.items():
        b = board[vm]
        acc, se = float(b["accuracy"]) / 100, float(b["stderr"]) / 100
        if acc < 0.5 and (0.5 - acc) > se:
            disp.append(dict(vals_model=vm, model_id=mid or "", task="(collection)",
                             expert_hours=round(mean_h, 4), resolved=b["accuracy"],
                             reason=("no public per-task records; resolution rate %.1f%% is %.1f "
                                     "standard errors below the half-of-human guide"
                                     % (acc * 100, (0.5 - acc) / se)) if se > 0 else
                                    "no public per-task records; resolved none of the 70 tasks"))
            continue
        I, C, O = f(b["input_tokens"]), f(b["cache_read_tokens"]), f(b["output_tokens"])
        P = (I - C + O) / 70.0
        ctx = min(C / (70.0 * f(b["avg_turns"])), CAP, P / 2.0)
        model = reg[mid]
        n_act = float(model["active_parameters"])
        L, W = int(model["attention_layers"]), int(model["attention_width"])
        ratio = 2.0 * L * W * ctx / n_act
        flops = float(model["flops_per_token"]) * P * (1 + ratio)
        lo = flops_at(model, float(model["active_parameters_low"]), P, ctx)
        hi = flops_at(model, float(model["active_parameters_high"]), P, ctx)
        pid = "agen-tbsci-collection-vals%s" % short
        rows.append({k: "" for k in HEADER} | dict(
            point_id=pid, task="Complete a Terminal-Bench-Science research workflow task",
            task_category="research_analysis", task_description=coll_desc, model_id=mid,
            compute_scope="inference", compute_flops=repr(flops),
            compute_flops_low=repr(lo), compute_flops_high=repr(hi),
            human_skill="expert", human_time_scope="task_performance",
            human_time=repr(round(mean_h * 3600, 2)), performance_vs_human="below",
            comparison_issues="different_attempt_selection",
            compute_evidence="derived_assumed_inputs", human_time_evidence="source_estimate",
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
            source_record=("%s, board updated %s, model %s under Mini-SWE-agent at reasoning "
                           "effort %s, one graded run over the 70 tasks; token totals and turn "
                           "count from the board's own payload; task times from the repository "
                           "at commit %s; performance: the same board's accuracy"
                           % (BOARD, UPDATED, vm, b["reasoning_effort"], COMMIT)),
            notes=("Collection average: Vals publishes no per-task records for this model. "
                   "Tokens are the board's measured totals over 70 tasks, input less cache reads "
                   "plus output; attention_context is cache reads per call over the board's "
                   "%.1f turns per task." % f(b["avg_turns"])),
            ai_cost_usd="%.5f" % float(b["cost_per_test"]), ai_cost_basis="reported",
            ai_cost_date=UPDATED, human_cost_basis="not_available",
            attention_context=repr(round(ctx, 1)), attention_ratio=repr(round(ratio, 4)),
            task_id=COLLECTION_TASK_ID, frontier=""))
        calcs.append(dict(point_id=pid, vals_model=vm, model_id=mid, task="(collection)",
                          expert_hours=mean_h, input_tokens=I / 70, output_tokens=O / 70,
                          cost=b["cost_per_test"], cache_reads=C / 70, cache_basis="board",
                          counted_tokens=P, attention_context=ctx, attention_ratio=ratio,
                          compute_flops=flops, flops_low=lo, flops_high=hi,
                          flops_per_human_second=flops / (mean_h * 3600)))

    rows.sort(key=lambda r: r["point_id"])
    with open(out / "vals-tbscience-2026-11.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=HEADER, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    with open(out / "vals-tbscience-2026-11-dispositions.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(disp[0]), lineterminator="\r\n")
        w.writeheader()
        w.writerows(sorted(disp, key=lambda d: (d["vals_model"], d["task"])))
    calc_path = Path(a.out) / "vals-tbscience-2026-11-calculations.csv"
    with open(calc_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(calcs[0]), lineterminator="\r\n")
        w.writeheader()
        w.writerows(sorted(calcs, key=lambda d: d["point_id"]))
    with open(Path(a.out) / "vals-tbscience-2026-11-reconciliation.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(recon[0]), lineterminator="\r\n")
        w.writeheader()
        w.writerows(recon)
    print(json.dumps(dict(rows=len(rows), dispositions=len(disp),
                          missing_descriptions=sorted(missing_desc)), indent=1))


if __name__ == "__main__":
    main()
