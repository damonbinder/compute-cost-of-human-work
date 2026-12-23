#!/usr/bin/env python3
"""Candidate rows for the Terminal-Bench-Science 0.1 official-board entries
added since the 2026-09-14 collection.

A copy of dataset/research/terminal-bench-science/build_rows.py brought to the
current points.csv form: the same per-task recipe (one row per task-and-model
pair the model resolved, mean over the resolved trials, counted tokens = gross
input - cache reads + output, attended context = (cache reads / counted) x
2,800), plus the compute_flops_low/high bar computed as
research/compute-range/compute_range.py would compute it, the existing
task_id and task_description for each task, and a cache-alpha file for the
range script.

Inputs:
  --trials   per-trial extract written by fetch_hub_trials.py
  --board    the leaderboard API response (2026-12-22)
  --meta     the task.toml extract at commit ff55a1b (the 2026-09-14 retrieval)
  --models   dataset/models.csv
  --points   dataset/points.csv (header, task_id and task_description)
  --descriptions  task descriptions written here for tasks with no row yet
  --out      output folder
Dependencies: Python 3.9+ standard library, and the repository's
dataset/research/attention-correction/architectures.py and
dataset/research/compute-range/compute_range.py (imported, not run).
"""
import argparse
import collections
import csv
import json
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "dataset" / "research" / "attention-correction"))
sys.path.insert(0, str(REPO / "dataset" / "research" / "compute-range"))
from architectures import family_for, shape_from_active  # noqa: E402
import compute_range  # noqa: E402

N_NEW_PER_CALL = 2800.0
CONTEXT_CAP = 200000.0
COMMIT = "ff55a1b0810a5cc2ebac3ebb007cbe6a26aa2e3b"
TASKS_URL = ("https://github.com/harbor-framework/terminal-bench-science/tree/"
             + COMMIT + "/tasks")
BOARD_URL = "https://www.terminal-bench-science.ai/"
HUB = "https://hub.harborframework.com/orgs/terminal-bench-science/jobs/%s/trials"
NOTE = "research/terminal-bench-science/terminal-bench-science.md"
SOURCE = "Terminal-Bench-Science 0.1 official leaderboard"

# Board label -> (model_id, point_id suffix, served-model note)
ENTRIES = {
    "GPT-6 Astra": ("gpt-6-astra", "gpt6astra", ""),
    "Opus 5.5": ("claude-opus-5-5", "opus55", ""),
    "Grok 4.7": ("grok-4-7", "grok47",
                 "Harbor Hub records the served model as xai/grok-s1070-0919; the "
                 "board names the entry Grok 4.7 with release date 2026-09-21."),
}
# Trials whose verifier reward the /trials view leaves empty because the trial ended in
# an agent error, read from the same jobs' /outcomes view, which carries the verifier's
# reward on every trial (both AgentTimeoutError, both reward 1; the board marks them solved).
OUTCOME_REWARD = {
    "32e59d36-d08c-5c38-bdd6-dd49e1f08abb": "1",
    "7c53a7ee-9152-555c-8591-8c3a38bd67d1": "1",
}
# Entries whose Hub per-trial cost reconciles with the provider's list prices. On the
# others the Hub cost sums to the board total but priced at list rates the counters give
# 1.26x (Opus 5.5) and 1.43x (Grok 4.7) of it, trial ratios varying, so no cost is shown.
COST_RECONCILES = {"GPT-6 Astra"}
# Board entries with no public trial records.
NOT_BUILT = {
    "Copilot Fusion": "Harbor Hub job 3144c1d9-ea08-44af-a027-702080b681a6 does not "
                      "render for a visitor without a session, so there are no per-trial "
                      "token counts; the model is also a router whose registry record "
                      "is not_applicable, as on Terminal-Bench 4.1.",
    "Fable 5.1": "jobs still do not render without a session (as on 2026-09-14)",
    "DeepSeek V4.1 Flash": "jobs still do not render without a session (as on 2026-09-14)",
    "Gemini 3.8 Flash": "jobs still do not render without a session (as on 2026-09-14)",
    "Gemini 3.7 Flash": "jobs still do not render without a session (as on 2026-09-14)",
    "DeepSeek V4 Pro": "jobs still do not render without a session (as on 2026-09-14)",
}


def main():
    ap = argparse.ArgumentParser()
    for k in ("trials", "board", "meta", "models", "points", "descriptions", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    out = Path(a.out)

    trials = list(csv.DictReader(open(a.trials, newline="", encoding="utf-8")))
    for t in trials:
        if t["trial_id"] in OUTCOME_REWARD:
            t["reward"] = OUTCOME_REWARD[t["trial_id"]]
    board = json.loads(Path(a.board).read_text(encoding="utf-8"))
    meta = {r["task"]: r for r in csv.DictReader(open(a.meta, newline="", encoding="utf-8"))}
    models = {r["model_id"]: r for r in csv.DictReader(open(a.models, newline="", encoding="utf-8"))}
    pts = list(csv.DictReader(open(a.points, newline="", encoding="utf-8")))
    header = list(pts[0].keys())
    desc_by_tid = {r["task_id"]: r["task_description"] for r in pts
                   if r["task_id"].startswith("complete-the-terminal-bench-science-task-")}
    newdesc = {r["task"]: r["task_description"]
               for r in csv.DictReader(open(a.descriptions, newline="", encoding="utf-8"))}
    _, n_low, n_high = compute_range.step_tokens()

    label = {r["id"]: r["metadata"]["model_display"]["label"] for r in board["rows"]}
    metrics = {label[r["id"]]: r for r in board["rows"]}
    solved_on_board = {t["id"]: t["solved"]
                       for v in board["task_matrix"]["rows"].values()
                       for d in v.values() for t in d["trials"]}

    by_pair = collections.defaultdict(list)
    for t in trials:
        by_pair[(t["entry_model"], t["task"])].append(t)

    rows, held, calcs, disp, alpha_rows = [], [], [], [], []
    missing_desc = set()
    for (lab, task), ts in sorted(by_pair.items()):
        model_id, short, cfg = ENTRIES[lab]
        m = models[model_id]
        md = meta[task]
        hours = float(md["expert_time_estimate_hours"])
        good = [t for t in ts if t["reward"] == "1"]
        board_only = [t for t in ts if t["reward"] != "1" and solved_on_board[t["trial_id"]]]
        hold_reason = ""
        if not good and board_only:
            # The board counts these trials as solved; Harbor Hub records no
            # reward for them. Built on them, but held back.
            good = board_only
            hold_reason = ("The board's task matrix marks %d trial(s) of this task solved, "
                           "but Harbor Hub records no reward for them (status Failed, %s, "
                           "after the 8-hour agent limit); no other trial resolved the task."
                           % (len(board_only), ", ".join(sorted({t['error'] for t in board_only}))))
        if not good:
            disp.append(dict(entry=lab, model_id=model_id, task=task, expert_hours=hours,
                             resolved=0, trials=len(ts),
                             reason="no trial resolved the task; the row would be "
                                    "substantially below the completion the expert "
                                    "estimate implies"))
            continue

        proc = [int(t["input_tokens"]) - int(t["cache_tokens"]) + int(t["output_tokens"])
                for t in good]
        cache = [int(t["cache_tokens"]) for t in good]
        P = statistics.fmean(proc)
        C = statistics.fmean(cache)
        ctx = min((C / P) * N_NEW_PER_CALL, P / 2.0, CONTEXT_CAP)
        L, W = float(m["attention_layers"]), float(m["attention_width"])
        nact = float(m["active_parameters"])
        ratio = 2.0 * L * W * ctx / nact
        flops = float(m["flops_per_token"]) * P * (1.0 + ratio)

        # The bar, as research/compute-range/compute_range.py builds it for a
        # params_tokens row with a cache-alpha entry.
        alpha = C / P
        bound = min(CONTEXT_CAP, P / 2.0)
        ctx_lo = min(min(alpha * n_low, bound), ctx)
        ctx_hi = max(min(alpha * n_high, bound), ctx)
        if ctx_hi <= ctx_lo * 1.0001:
            ctx_lo = ctx_hi = ctx

        def endpoint(n_active, context):
            if m["attention_basis"] == "estimated":
                lay, wid = shape_from_active(n_active, family_for(m["company"]))
            else:
                lay, wid = int(m["attention_layers"]), int(m["attention_width"])
            return 2.0 * n_active * P + 4.0 * lay * wid * context * P

        a_lo = float(m["active_parameters_low"]) if m["active_parameters_low"] else nact
        a_hi = float(m["active_parameters_high"]) if m["active_parameters_high"] else nact
        lo = min(endpoint(a_lo, ctx_lo), flops)
        hi = max(endpoint(a_hi, ctx_hi), flops)

        cost = statistics.fmean(float(t["cost_usd"]) for t in good)
        date = min(t["started_at"][:10] for t in good)
        jobs = sorted({t["job_id"] for t in good})
        entry = metrics[lab]
        effort = entry["metadata"]["reasoning_effort"]
        agent_lab = entry["metadata"]["agent_display"]["label"]
        acc = entry["metrics"]["accuracy"]

        tid = "complete-the-terminal-bench-science-task-" + task
        desc = desc_by_tid.get(tid) or newdesc.get(task, "")
        if not desc:
            missing_desc.add(task)

        pid = "agen-tbsci-%s-%s" % (task, short)
        perf = ("The model resolved this task in %d of its %d graded trials, so the task "
                "was completed. No human attempt was scored or timed: the task author's "
                "expert time estimate is how long a focused domain expert needs to finish "
                "this task, so the human baseline it implies is completion, which a resolved "
                "trial meets. The same run resolved %.2f%% of the benchmark's 210 trials "
                "overall." % (len(good), len(ts), acc))
        nb = [
            "Compute is the mean over the %d resolved trial%s; cache reads of %s per resolved "
            "trial are excluded from the counted tokens and enter only the attended context."
            % (len(good), "" if len(good) == 1 else "s", format(round(C), ",")),
            "attention_context is (cache reads / counted tokens) x 2,800 assumed new tokens "
            "per call, the cadence constant in research/attention-correction.md; the sixteen "
            "Terminal-Bench 2.1 submissions put its 10th and 90th percentiles at 1,976 and "
            "19,088, which the compute_flops_low and compute_flops_high bar takes.",
        ]
        if len(ts) - len(good):
            nb.append("%d of the %d trials failed; their compute is not counted, so the "
                      "figure is the cost of one success and not the expected cost of "
                      "reaching one." % (len(ts) - len(good), len(ts)))
        if board_only and not hold_reason:
            nb.append("The board's task matrix also marks %d of the failed trials solved; "
                      "Harbor Hub records no reward for them (%s at the 8-hour agent limit), "
                      "so they are not counted here." % (
                          len(board_only),
                          ", ".join(sorted({t['error'] for t in board_only}))))
        from_outcomes = [t["trial_id"] for t in good if t["trial_id"] in OUTCOME_REWARD]
        if from_outcomes:
            nb.append("%d of the resolved trials ended in AgentTimeoutError at the 8-hour agent "
                      "limit after the verifier had passed them; their reward is read from the "
                      "jobs' /outcomes view." % len(from_outcomes))
        if lab not in COST_RECONCILES:
            nb.append("No cost is shown: the Hub's per-trial cost sums to the board total but "
                      "does not reconcile with the provider's list prices.")
        nb.append("Run under the %s %s harness." % (good[0]["agent"], good[0]["agent_version"]))
        if cfg:
            nb.append(cfg)

        row = {k: "" for k in header}
        row.update(dict(
            point_id=pid,
            task="Complete the Terminal-Bench-Science task " + task,
            task_category="research_analysis", task_description=desc,
            model_id=model_id, compute_scope="inference",
            compute_flops=repr(flops), compute_flops_low=repr(lo), compute_flops_high=repr(hi),
            human_skill="expert", human_time_scope="task_performance",
            human_time=repr(hours * 3600.0), performance_vs_human="match",
            comparison_issues="none_identified", compute_evidence="derived_assumed_inputs",
            human_time_evidence="source_estimate", performance_evidence=perf,
            human_time_statistic="point_estimate", human_time_subset="not_applicable",
            human_attempts="not_applicable",
            human_time_source="%s/%s/%s/%s/task.toml; %s#human-time"
                              % (TASKS_URL, md["domain"].replace(" ", "-"),
                                 md["field"].replace(" ", "-"), task, NOTE),
            compute_method="params_tokens", compute_statistic="mean",
            compute_subset="successful", ai_attempts=str(len(good)),
            compute_source="%s; %s#compute; research/attention-correction.md"
                           % ("; ".join(HUB % j for j in jobs), NOTE),
            tokens=repr(P), tokens_accounting="input_cache_creation_output",
            source_dataset=SOURCE,
            source_record=("%s, leaderboard v0-1-eval entry %s + %s (%s, reasoning effort "
                           "%s), 3 trials of each of the 70 tasks; resolved trials %s on "
                           "Harbor Hub jobs %s; task definition and expert time estimate from "
                           "the repository at commit %s; performance: the same leaderboard's "
                           "per-task trial matrix%s"
                           % (BOARD_URL, lab, agent_lab, good[0]["model"], effort,
                              ", ".join(t["trial_id"] for t in good), ", ".join(jobs), COMMIT,
                              " and Harbor Hub's /outcomes rewards" if from_outcomes else "")),
            notes=" ".join(nb),
            ai_cost_usd="%.5f" % cost if lab in COST_RECONCILES else "",
            ai_cost_basis="reported" if lab in COST_RECONCILES else "not_available",
            ai_cost_date=date if lab in COST_RECONCILES else "",
            human_cost_basis="not_available",
            attention_context=repr(round(ctx, 1)), attention_ratio=repr(round(ratio, 4)),
            task_id=tid, frontier=""))
        if hold_reason:
            held.append(dict(row, held_back_reason=hold_reason))
        else:
            rows.append(row)
            alpha_rows.append(dict(point_id=pid, cache_alpha=repr(alpha),
                                   alpha_basis="tbscience_hub_trials"))
        calcs.append(dict(point_id=pid, entry=lab, model_id=model_id, task=task,
                          expert_hours=hours, trials=len(ts), resolved=len(good),
                          held_back=bool(hold_reason),
                          mean_counted_tokens=P, mean_cache_reads=C, cache_over_counted=alpha,
                          attention_context=ctx, attention_ratio=ratio,
                          flops_per_token=float(m["flops_per_token"]), compute_flops=flops,
                          compute_flops_low=lo, compute_flops_high=hi,
                          flops_per_human_second=flops / (hours * 3600.0),
                          mean_cost_usd=cost, job_ids=" ".join(jobs)))

    for lab, why in NOT_BUILT.items():
        e = metrics[lab]["metrics"]
        disp.append(dict(entry=lab, model_id="", task="(entry)", expert_hours="",
                         resolved=e["passes"], trials=e["tasks"],
                         reason="no public per-trial records: " + why))

    def write(name, fields, data):
        with open(out / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\r\n")
            w.writeheader()
            w.writerows(data)

    rows.sort(key=lambda r: r["point_id"])
    write("terminal-bench-science-official-2026-12.csv", header, rows)
    write("held-back.csv", header + ["held_back_reason"], held)
    write("dispositions.csv", list(disp[0]), sorted(disp, key=lambda d: (d["entry"], d["task"])))
    write("calculations.csv", list(calcs[0]), sorted(calcs, key=lambda d: d["point_id"]))
    write("cache-alpha-additions.csv", ["point_id", "cache_alpha", "alpha_basis"], alpha_rows)
    print(json.dumps(dict(rows=len(rows), held=len(held), dispositions=len(disp),
                          by_model=collections.Counter(r["model_id"] for r in rows),
                          missing_descriptions=sorted(missing_desc),
                          n_low=n_low, n_high=n_high), indent=1, default=str))


if __name__ == "__main__":
    main()
