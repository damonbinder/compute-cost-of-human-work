#!/usr/bin/env python3
"""Build the Terminal-Bench 4.1 candidate rows: December 2026 copy.

Copied 2026-12-22 from dataset/research/terminal-bench-4-1/build_rows.py for the
seven submissions merged 2026-12-01 to 2026-12-20. Changes from the original:
the run manifest and board extract are arguments (--runs, --board); the
autumn PROPOSED/NO_METHOD model blocks are removed, so a model without a
registry record gets blank compute; the 4.0 regrade comparison runs only when
--tb40-trials is given; the retrieval date is an argument; the dataset path is
fixed to the repo's dataset/ so the copy runs from the candidate folder.

    python3 build_rows_2026_12.py --sources <dir holding submissions/, hub-trials/,
        v410-tasks/> --board <board entries csv> --runs runs-2026-12.csv
        --retrieved 2026-12-22 --out <output dir>

Original docstring follows.

Build the Terminal-Bench 4.1 candidate rows.

Reads the retained extracts (leaderboard submission files, the tbench.ai board
entries, the Harbor Hub per-trial records of each run's jobs, the v4.1.0
task.toml files) plus the hand-made run manifest beside this script and the
current dataset registry, and writes candidate points, candidate model records,
dispositions, a regrade comparison for the existing Terminal-Bench 4.0 rows and
a calculations dump. Nothing here touches dataset/points.csv or
dataset/models.csv. Standard library only; the attention shape rule is imported
from research/attention-correction/architectures.py.

    python3 dataset/research/terminal-bench-4-1/build_rows.py \
        --sources <dir holding submissions/, hub-trials/, v410-tasks/,
                   tb41-board-entries.csv> \
        --tb40-trials agent-work/sources/terminal-bench-4/tb40-hub-trials.csv \
        --out <output dir>

The research note is research/terminal-bench-4-1/terminal-bench-4-1.md.
"""

import argparse
import collections
import csv
import json
import math
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = HERE.parent.parent.parent / "dataset"
sys.path.insert(0, str(DATASET / "research" / "attention-correction"))
from architectures import family_for, shape_from_active  # noqa: E402

NOTE = "research/terminal-bench-4-1/terminal-bench-4-1.md"
CAP = 200000.0
MATCH_LOW, MATCH_HIGH = 0.85, 1.15
# New tokens per call: the dataset's central and the 10th/90th percentiles of
# the sixteen Terminal-Bench 2.1 submissions, research/compute-range/compute-range.md#the-constant.
N_NEW, N_LOW, N_HIGH = 2800.0, 1976.0, 19088.0
LEAN_TASKS = {"takens-embedding-lean", "coq-block-bound"}
TOKEN_FALLBACK = {"050bd68b-06d0-535c-9017-4e44402c2933": "8d4322c8-a83a-533a-80fe-3476eef7c964"}
BIG_REGRADE_JOB = "6179005b-d9e6-5304-8eb3-5564518ac97b"
BOARD = "https://www.tbench.ai/leaderboard"
HF = "https://huggingface.co/%s/blob/main/config.json"
AA = "https://artificialanalysis.ai/evaluations/terminalbench-v4-0"

# ---------------------------------------------------------------------------
# Proposed model records. Every number is entered here with its source.
# active, low, high in parameters; shape None means the dense-rule estimate at
# the company's family share (research/attention-correction.md#model-architectures),
# otherwise (layers, width) read from the published config named in the source.
# Prices quoted in notes are the Artificial Analysis payload's price1mInputTokens
# and price1mOutputTokens fields on the v4.0 page retrieved 2026-11-25, and for
# the anchors research/cost/list-prices.csv or the within-lab ratio table in
# research/model-priors/pricing-crosscheck.md.
# ---------------------------------------------------------------------------
INKLING_BAND = (20e9 / 41e9, 80e9 / 41e9)  # models.csv `inkling`: AA open-weight figure, 20-80B on 41B


def band(active):
    """The inkling record's band applied to another unverified board figure, to 3 s.f."""
    return dict(active=active, low=float("%.3g" % (active * INKLING_BAND[0])),
                high=float("%.3g" % (active * INKLING_BAND[1])))

# December 2026: no proposed records here. Every model in this batch is new
# and its registry entry is being prepared separately; a model with no record
# in dataset/models.csv gets blank compute and is listed in models.csv output.
PROPOSED = {}
NO_METHOD = {}
PENDING = "no record in dataset/models.csv yet; its entry is being prepared separately (new-models.txt)"


def sig(x, n=6):
    if x == 0:
        return 0.0
    return round(x, -int(math.floor(math.log10(abs(x)))) + (n - 1))


def fmt(x):
    return "%.6g" % x if isinstance(x, float) else x


def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def label(r):
    return "above" if r >= MATCH_HIGH else ("match" if r >= MATCH_LOW else "below")


def uuid_from_hex(h):
    return "%s-%s-%s-%s-%s" % (h[:8], h[8:12], h[12:16], h[16:20], h[20:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", required=True)
    ap.add_argument("--tb40-trials", default=None)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--board", required=True)
    ap.add_argument("--retrieved", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    src, out = Path(a.sources), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    points_header = list(read_csv(DATASET / "points.csv")[0].keys())
    models_rows = read_csv(DATASET / "models.csv")
    models_header = list(models_rows[0].keys())
    registry = {m["model_id"]: m for m in models_rows}
    existing = [r for r in read_csv(DATASET / "points.csv") if r["point_id"].startswith("agen-tb40-")]
    desc_by_task = {}
    for r in existing:
        desc_by_task.setdefault(r["task_id"], (r["task_description"], r["task_category"]))
    from task_descriptions_41 import NEW_DESCRIPTIONS  # noqa: E402

    runs = read_csv(a.runs)
    board = {(r["model"], r["effort"]): r for r in read_csv(a.board)}
    subs = {}
    for f in (src / "submissions").glob("*.json"):
        subs[f.name] = json.loads(f.read_text())

    tasks = {}
    for d in (src / "v410-tasks").iterdir():
        if (d / "task.toml").exists():
            t = tomllib.loads((d / "task.toml").read_text())
            tasks[d.name] = t

    trials_by_job = {}
    by_id = {}
    for f in (src / "hub-trials").glob("*.jsonl"):
        rs = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        trials_by_job[f.stem] = rs
        for r in rs:
            by_id[r["id"]] = r

    # The 4.0 per-trial records already retained for the 4.0 rows.
    tb40 = {r["trial_id"]: r for r in read_csv(a.tb40_trials)} if a.tb40_trials else {}

    # DeepSeek V4.1 Flash: neither its 4.1 regrade job nor its original 4.0 job
    # carries token counters, so its counts come from each original trial's
    # trajectory final_metrics (total_prompt_tokens is gross input, with
    # total_cached_tokens a subset of it), downloaded for the trials of the
    # tasks it resolved in a majority of repeats.
    traj_metrics = {}
    mf = src / "dsv41-final-metrics.jsonl"
    if mf.exists():
        for l in mf.read_text().splitlines():
            d = json.loads(l)
            traj_metrics[d["trial_id"]] = d["final_metrics"]

    points, disp, calc, model_out, recon = [], [], {}, {}, []
    for run in runs:
        key = (run["board_label"], run["board_effort"])
        entry = board[key]
        sub = subs.get(run["submission_file"]) if run["submission_file"] else None
        jobs = run["jobs"].split(";")
        rs = []
        for j in jobs:
            rs += [r for r in trials_by_job[j]
                   if j != BIG_REGRADE_JOB or r["model_name"] == run["hub_model_name"]]
        if run["status"] == "existing":
            # already in the dataset as Terminal-Bench 4.0 rows; the regrade's
            # effect on them is reported in regrade-vs-tb40.csv instead
            continue
        if run["status"] == "effort_split":
            groups = split_efforts(rs, [b for b in board.values() if b["model"] == run["board_label"]])
            rs = groups[run["board_effort"]]
        dq = set()
        if sub:
            dq = {d["trial_id"] for d in sub.get("disqualified_trials", [])}
        succ = sum(1 for r in rs if r["reward"] == 1 and r["id"] not in dq)
        tok = [r for r in rs if r["input_tokens"] is not None]
        recon.append(dict(
            run="%s (%s)" % key, trials=len(rs), board_trials=int(entry["n_trials"]),
            successes=succ, board_successes=int(entry["successes"]),
            gross_input=sum(r["input_tokens"] for r in tok), board_gross=int(entry["uncached_input_tokens"]),
            cache=sum(r["cache_tokens"] for r in tok), board_cache=int(entry["cached_input_tokens"]),
            output=sum(r["output_tokens"] for r in tok), board_output=int(entry["output_tokens"]),
            hub_cost=round(sum(r["cost_usd"] or 0 for r in rs), 2), board_cost=float(entry["total_cost_usd"] or 0),
            trials_with_tokens=len(tok), disqualified=len(dq & {r["id"] for r in rs})))
        rc = recon[-1]
        cost_ok = rc["board_cost"] > 0 and abs(rc["hub_cost"] - rc["board_cost"]) <= 0.01 * rc["board_cost"]
        nested_ok = all(r["cache_tokens"] <= r["input_tokens"] for r in tok)

        mid = run["model_id"]
        # A registry record with no shared coefficient (copilot-fusion routes
        # across models) is treated as having no method; merged 2026-11-25.
        if mid in registry and registry[mid]["flops_per_token_method"] != "not_applicable":
            m = registry[mid]
            active = float(m["active_parameters"])
            lo = float(m["active_parameters_low"]) if m["active_parameters_low"] else None
            hi = float(m["active_parameters_high"]) if m["active_parameters_high"] else None
            layers, width = int(m["attention_layers"]), int(m["attention_width"])
            shape_basis, company = m["attention_basis"], m["company"]
        elif mid in PROPOSED:
            p = PROPOSED[mid]
            active, lo, hi, company = p["active"], p["low"], p["high"], p["company"]
            if p["shape"] is None:
                layers, width = shape_from_active(active, family_for(company))
                shape_basis = "estimated"
            else:
                layers, width = p["shape"]
                shape_basis = "reported"
            model_out[mid] = dict(p, layers=layers, width=width, shape_basis=shape_basis,
                                  release=entry["date"])
        else:
            active = lo = hi = layers = width = shape_basis = None
            company = ""
            model_out[mid] = dict(model=run["board_label"], company=company, no_method=PENDING,
                                  release=entry["date"])

        cells = collections.defaultdict(list)
        for r in rs:
            cells[r["task_name"].split("/")[-1]].append(r)
        for slug, cr in sorted(cells.items()):
            n = len(cr)
            k = sum(1 for r in cr if r["reward"] == 1 and r["id"] not in dq)
            kdq = sum(1 for r in cr if r["reward"] == 1 and r["id"] in dq)
            ratio = k / n
            hours = float(tasks[slug]["metadata"]["expert_time_estimate_hours"])
            if run["jobs"] in TOKEN_FALLBACK and all(r["input_tokens"] is None for r in cr):
                orig = [o for o in trials_by_job[TOKEN_FALLBACK[run["jobs"]]]
                        if o["task_name"] == cr[0]["task_name"] and o["id"] in traj_metrics]
                for r, o in zip(cr, orig):
                    fm = traj_metrics[o["id"]]
                    r["input_tokens"] = fm["total_prompt_tokens"]
                    r["cache_tokens"] = fm["total_cached_tokens"]
                    r["output_tokens"] = fm["total_completion_tokens"]
                    r["_tok_from"] = o["id"]
            ct = [r for r in cr if r["input_tokens"] is not None]
            counted = [r["input_tokens"] - r["cache_tokens"] + r["output_tokens"] for r in ct]
            P = sum(counted) / len(counted) if counted else None
            C = sum(r["cache_tokens"] for r in ct) / len(ct) if ct else None
            if k < 3:
                disp.append(dict(run="%s %s" % key, task=slug, model_id=mid, trials=n, resolved=k,
                                 resolution_rate=round(ratio, 4), expert_time_hours=hours,
                                 counted_tokens_per_trial=round(P, 2) if P else "",
                                 reason=("no trial resolved the task" if k == 0 else
                                         "resolved in a minority of repeats (%d of %d)" % (k, n))
                                 + ("; %d passing trial(s) disqualified for reward hacking" % kdq if kdq else "")))
                continue
            pid = "agen-tb41-%s-%s" % (slug, run["short"])
            task_id = "terminal-bench-4-0-%s" % slug
            if task_id in desc_by_task:
                desc, cat = desc_by_task[task_id]
            else:
                desc = NEW_DESCRIPTIONS.get(slug, "MISSING DESCRIPTION")
                cat = "mathematics_puzzles" if slug in LEAN_TASKS else "coding"
            row = {h: "" for h in points_header}
            flops = flo = fhi = ctx = r_att = ""
            if active is not None and P:
                ctx = min((C / P) * N_NEW, P / 2.0, CAP)
                r_att = 2.0 * layers * width * ctx / active
                flops = P * 2.0 * active * (1.0 + r_att)

                def endpoint(n_act, n_new):
                    if shape_basis == "estimated":
                        lay, wid = shape_from_active(n_act, family_for(company))
                    else:
                        lay, wid = layers, width
                    c = min((C / P) * n_new, P / 2.0, CAP)
                    c = min(c, ctx) if n_new < N_NEW else max(c, ctx)
                    return 2.0 * n_act * P + 4.0 * lay * wid * c * P
                flo = min(endpoint(lo if lo else active, N_LOW), flops)
                fhi = max(endpoint(hi if hi else active, N_HIGH), flops)
            # A bar exists where the parameter prior has a range or the context
            # moves with the constant; a context held by the same bound at both
            # ends with no parameter range carries none (compute-range.md).
            has_bar = active is not None and P and (lo is not None or abs(fhi - flo) > 1e-6 * flops)
            effort = run["board_effort"]
            n_dq_note = (" %d passing trial(s) the leaderboard disqualified for reward hacking are "
                         "counted as failures." % kdq) if kdq else ""
            sub_url = ("https://github.com/harbor-framework/terminal-bench/blob/main/leaderboard/submissions/%s"
                       % run["submission_file"]) if run["submission_file"] else BOARD
            job_urls = "; ".join("https://hub.harborframework.com/jobs/%s" % j for j in jobs)
            notes = ("Terminal-Bench 4.1, the same 66 tasks as 4.0 graded by the hardened 4.1 verifiers; "
                     "%s driving %s at %s effort. Counted tokens are the run's own per-trial records: "
                     "%s gross input less %s cache reads plus %s output over %d trials. The task author's "
                     "expert estimate is %s h. attention_context is cache reads over counted tokens times "
                     "2,800 new tokens per call.%s"
                     % (run["board_agent"], run["board_label"], effort,
                        f"{sum(r['input_tokens'] for r in ct):,}", f"{sum(r['cache_tokens'] for r in ct):,}",
                        f"{sum(r['output_tokens'] for r in ct):,}", len(ct), fmt_h(hours), n_dq_note))
            if active is None:
                notes += " compute_flops is left blank: %s" % PENDING
            if any("_tok_from" in r for r in cr):
                notes += (" Token counts are the trajectory final_metrics of the original 4.0 trials of this task; "
                          "neither Hub job carries per-trial counters for this run.")
            row.update({
                "point_id": pid,
                "task": "Terminal-Bench 4.1: %s" % slug,
                "task_category": cat,
                "task_description": desc,
                "model_id": mid,
                "compute_scope": "inference",
                "compute_flops": fmt(flops),
                "compute_flops_low": fmt(flo) if has_bar else "",
                "compute_flops_high": fmt(fhi) if has_bar else "",
                "human_skill": "expert",
                "human_time_scope": "task_performance",
                "human_time": hours * 3600.0,
                "performance_vs_human": label(ratio),
                "comparison_issues": "different_attempt_selection",
                "compute_evidence": "derived_assumed_inputs",
                "human_time_evidence": "source_estimate",
                "performance_evidence": (
                    "The model resolved %d of its %d repeats of this task (%.1f%%) under the Terminal-Bench 4.1 "
                    "verifiers. No human attempt at the task was timed or scored: the task author's expert time "
                    "estimates how long a focused domain expert needs to complete it, so the human baseline it "
                    "implies is completion and the resolution rate is read against 100%%." % (k, n, 100 * ratio)),
                "human_time_statistic": "point_estimate",
                "human_time_subset": "not_applicable",
                "human_attempts": "not_applicable",
                "human_time_source": ("https://github.com/harbor-framework/terminal-bench/blob/v4.1.0/tasks/%s/task.toml; "
                                      "%s#human-time" % (slug, NOTE)),
                "compute_method": "params_tokens",
                "compute_statistic": "mean",
                "compute_subset": "all",
                "ai_attempts": len(ct),
                "compute_source": "%s; %s#compute; research/attention-correction.md" % (job_urls, NOTE),
                "tokens": P if P else "",
                "tokens_accounting": "input_cache_creation_output",
                "source_dataset": "Terminal-Bench 4.1 official leaderboard",
                "source_record": ("%s; per-trial records for task %s from Harbor Hub job(s) %s retrieved %s; "
                                  "model %s, agent %s, reasoning effort %s; performance: the reward field of the same "
                                  "records, with the submission's disqualified trials as failures"
                                  % (sub_url, slug, job_urls, a.retrieved, run["board_label"], run["board_agent"], effort)),
                "notes": notes,
                "ai_cost_usd": round(sum((r["cost_usd"] or 0) for r in cr) / n, 5) if cost_ok else "",
                "ai_cost_basis": "reported" if cost_ok else "not_available",
                "ai_cost_date": entry["date"] if cost_ok else "",
                "human_cost_usd": "",
                "human_cost_basis": "not_available",
                "attention_context": sig(ctx) if ctx != "" else "",
                "attention_ratio": sig(r_att, 4) if r_att != "" else "",
                "task_id": task_id,
                "frontier": "",
            })
            points.append(row)
            calc[pid] = dict(run="%s (%s)" % key, task=slug, trials=n, resolved=k, disqualified_passes=kdq,
                             counted_tokens_per_trial=P, cache_reads_per_trial=C, active=active,
                             layers=layers if active else None, width=width if active else None,
                             attention_context=ctx, attention_ratio=r_att, compute_flops=flops,
                             compute_flops_low=flo, compute_flops_high=fhi, human_time=hours * 3600.0,
                             cost_reconciles=cost_ok, nested_counters_hold=nested_ok)

    # ---- the regrade's effect on the existing 4.0 rows ---------------------
    big = trials_by_job.get(BIG_REGRADE_JOB, [])
    regraded = {}
    for r in big:
        if r["name"].startswith("regrade__"):
            regraded[uuid_from_hex(r["name"][9:])] = r["reward"]
    cmp_rows = []
    by_cell40 = collections.defaultdict(list)
    for t in tb40.values():
        by_cell40[(t["run"], t["task"].split("/")[-1])].append(t)
    for (run40, slug), ts in sorted(by_cell40.items()):
        k40 = sum(1 for t in ts if t["reward"] == "1")
        matched = [t for t in ts if t["trial_id"] in regraded]
        k41 = sum(1 for t in ts if regraded.get(t["trial_id"]) == 1)
        if len(matched) != len(ts):
            k41 = None
        if k41 is not None and k41 != k40:
            lab = lambda k: ("withheld" if k < 3 else label(k / len(ts)))
            cmp_rows.append(dict(run=run40, task=slug, trials=len(ts), resolved_40=k40, resolved_41=k41,
                                 label_40=lab(k40), label_41=lab(k41),
                                 matched_trials=len(matched)))

    write(out / "points.csv", points_header, points)
    write(out / "dispositions.csv", list(disp[0].keys()), disp)
    write(out / "reconciliation.csv", list(recon[0].keys()), recon)
    write(out / "regrade-vs-tb40.csv",
          ["run", "task", "trials", "resolved_40", "resolved_41", "label_40", "label_41", "matched_trials"], cmp_rows)
    mrows = []
    for mid, p in sorted(model_out.items()):
        row = {h: "" for h in models_header}
        row.update(model_id=mid, model=p["model"], company=p["company"], model_release_date=p["release"],
                   model_release_source="%s (entry metadata date for %s)" % (BOARD, p["model"]))
        if "no_method" in p:
            row.update(flops_per_token="", flops_per_token_method="two_active_parameters",
                       active_parameters="", active_parameters_basis="estimated",
                       encoder_parameters="not_applicable", encoder_parameters_basis="not_applicable",
                       decoder_parameters="not_applicable", decoder_parameters_basis="not_applicable",
                       parameter_source=NOTE + "#models",
                       notes="Proposed without a parameter count: " + p["no_method"],
                       attention_layers="", attention_width="", attention_basis="estimated")
        else:
            row.update(flops_per_token=fmt(2.0 * p["active"]), flops_per_token_method="two_active_parameters",
                       active_parameters=fmt(p["active"]), active_parameters_basis=p["basis"],
                       active_parameters_low=fmt(p["low"]) if p["low"] else "",
                       active_parameters_high=fmt(p["high"]) if p["high"] else "",
                       encoder_parameters="not_applicable", encoder_parameters_basis="not_applicable",
                       decoder_parameters="not_applicable", decoder_parameters_basis="not_applicable",
                       parameter_source=p["source"], notes=p["notes"],
                       attention_layers=p["layers"], attention_width=p["width"], attention_basis=p["shape_basis"])
        mrows.append(row)
    write(out / "models.csv", models_header, mrows)
    (out / "calculations.json").write_text(json.dumps(calc, indent=1, sort_keys=True, default=str))
    print(json.dumps(dict(points=len(points), dispositions=len(disp), models=len(mrows),
                          by_label=collections.Counter(p["performance_vs_human"] for p in points),
                          blank_compute=sum(1 for p in points if p["compute_flops"] == ""),
                          regrade_changed_cells=len(cmp_rows)), indent=1))


_SPLIT_CACHE = {}


def split_efforts(records, entries):
    """Assign one model's pooled regrade records to its reasoning efforts.

    The 4.0-to-4.1 regrade job carries one model's five effort runs with no
    effort field. The regrade re-verified each source run as its own batch, so
    the records' regrade start times fall in batches separated by minutes. The
    few records that were not re-verified (errored trials, which kept their 4.0
    score) carry their original September start time instead. Each batch, with
    the stragglers placed, must reproduce one board entry's gross input tokens
    exactly; any assignment that does not reconcile exactly raises.
    """
    from datetime import datetime
    from itertools import product
    key = (records[0]["model_name"], len(records))
    if key in _SPLIT_CACHE:
        return _SPLIT_CACHE[key]

    def t(s):
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    cut = t("2026-11-01T00:00:00+00:00")
    reg = sorted([r for r in records if t(r["started_at"]) >= cut], key=lambda r: r["started_at"])
    strag = [r for r in records if t(r["started_at"]) < cut]
    batches = [[reg[0]]]
    for a, b in zip(reg, reg[1:]):
        if (t(b["started_at"]) - t(a["started_at"])).total_seconds() > 60:
            batches.append([])
        batches[-1].append(b)
    main = [b for b in batches if len(b) >= 300]
    strag += [r for b in batches if len(b) < 300 for r in b]
    target = {e["effort"]: int(e["uncached_input_tokens"]) for e in entries}
    tok = lambda rs: sum(r["input_tokens"] or 0 for r in rs)
    for assign in product(range(len(main)), repeat=len(strag)):
        groups = [list(b) for b in main]
        for r, gi in zip(strag, assign):
            groups[gi].append(r)
        sums = {tok(g): g for g in groups}
        if sorted(sums) == sorted(target.values()) and all(len(g) == 330 for g in groups):
            out = {eff: sums[v] for eff, v in target.items()}
            _SPLIT_CACHE[key] = out
            return out
    raise RuntimeError("no exact effort assignment for %s" % key[0])


def fmt_h(h):
    return ("%g" % h)


def write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(DATASET / "research" / "terminal-bench-4-1"))
    main()
