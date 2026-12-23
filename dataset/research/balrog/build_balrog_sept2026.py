#!/usr/bin/env python3
"""Candidate rows for the five BALROG Crafter submissions added 2026-09-18 to 2026-09-20.

Follows research/balrog.md (the dataset's BALROG recipe): one Crafter episode is the unit,
compute is the run's mean recorded input+output tokens per episode times the model's
FLOPs per token, plus the attention term at the 3,000-token BALROG context of
research/attention-correction.md; human time and labels as in research/balrog.md.

Inputs (read-only):
  --runs-dir      folder holding <run>.crafter_summary.json, <run>.summary.json, <run>.metadata.yaml
                  as downloaded from https://github.com/balrog-ai/experiments submissions/LLM/<run>/
  --human         crafter-human-episodes.csv (the retained extract behind research/balrog.md)
  --models        dataset/models.csv
  --prices        dataset/research/cost/list-prices.csv
  --header-from   dataset/points.csv (only its header row is read, for the 49 column names)
Outputs:
  --out           candidate rows
  --calc-out      JSON record of every input and intermediate

Dependencies: python3 standard library only.

Its central is the run as counted. Since 2026-12-22 the dataset's rows credit the caching a
sensibly run version of the task would use (research/balrog.md), applied by
research/caching/recompute_cached.py and research/caching/recompute_remaining.py; rerunning this script alone does not reproduce the rows it changed.
"""
import argparse, csv, json, math, os, statistics

REPO = "https://github.com/balrog-ai/experiments"
COMMIT = "bf4b8395b8"  # head of main after the 2026-09-20 additions
ATTN_CONTEXT = 3000.0  # research/attention-correction.md, BALROG row
HUMAN_STEPS_PER_SECOND = 5.0
MATCH_LOW, MATCH_HIGH = 0.85, 1.15  # DECISIONS.md 2026-09-13 match band on a ratio metric

# run, model_id, slug, provider for list price, configuration text for notes
RUNS = [
    ("20260918_naive_gpt-6-astra-max", "gpt-6-astra", "gpt6astramax", "GPT-6 Astra at max reasoning effort"),
    ("20260918_naive_gpt-5.6-sol-max", "gpt-5-6-sol", "gpt56solmax", "GPT-5.6 Sol at max reasoning effort"),
    ("20260918_naive_gpt-5.6-luna-max", "gpt-5-6-luna", "gpt56lunamax", "GPT-5.6 Luna at max reasoning effort"),
    ("20260920_naive_gpt-5.6-terra-max", "gpt-5-6-terra", "gpt56terramax", "GPT-5.6 Terra at max reasoning effort"),
    ("20260920_naive_claude-opus-5-max", "claude-opus-5", "claudeopus5max", "Claude Opus 5 at max effort, adaptive thinking"),
]


def g(x, sig=6):
    return f"{x:.{sig}g}"


def price_on(prices, model_id, date):
    rows = [r for r in prices if r["model_id"] == model_id and r["price_sheet_start"] <= date
            and (not r["price_sheet_end"] or r["price_sheet_end"] >= date)]
    if len(rows) != 1:
        raise SystemExit(f"price lookup for {model_id} on {date}: {len(rows)} rows")
    return rows[0]


def main():
    ap = argparse.ArgumentParser()
    for a in ("--runs-dir", "--human", "--models", "--prices", "--header-from", "--out", "--calc-out"):
        ap.add_argument(a, required=True)
    a = ap.parse_args()

    header = next(csv.reader(open(a.header_from, newline="")))
    models = {r["model_id"]: r for r in csv.DictReader(open(a.models, newline=""))}
    prices = list(csv.DictReader(open(a.prices, newline="")))
    human = list(csv.DictReader(open(a.human, newline="")))

    ach = [k[len("first_unlock_step_"):] for k in human[0] if k.startswith("first_unlock_step_")]
    h_steps = [int(r["steps"]) for r in human]
    h_prog = [100.0 * float(r["progression"]) for r in human]
    n_h = len(human)
    human_time = statistics.mean(h_steps) / HUMAN_STEPS_PER_SECOND
    h_mean = statistics.mean(h_prog)
    h_sem = statistics.stdev(h_prog) / math.sqrt(n_h)

    def human_at(budget):
        s = [100.0 * sum(1 for x in ach if 0 <= int(r["first_unlock_step_" + x]) <= budget) / len(ach) for r in human]
        return statistics.mean(s), statistics.stdev(s) / math.sqrt(n_h)

    calc = {"human": {"episodes": n_h, "mean_steps": statistics.mean(h_steps), "human_time_s": human_time,
                      "progression_mean": h_mean, "progression_sem": h_sem}, "runs": {}}
    out = []
    for run, model_id, slug, config in RUNS:
        cs = json.load(open(os.path.join(a.runs_dir, run + ".crafter_summary.json")))
        rs = json.load(open(os.path.join(a.runs_dir, run + ".summary.json")))
        meta = open(os.path.join(a.runs_dir, run + ".metadata.yaml")).read()
        date = [l.split(":", 1)[1].strip().strip("'\"") for l in meta.splitlines() if l.startswith("date:")][0]
        n_ep = cs["episodes_played"]
        tin, tout = cs["input_tokens"], cs["output_tokens"]
        steps = cs["average_steps"]
        tokens = (tin + tout) / n_ep
        m = models[model_id]
        N = float(m["active_parameters"]); fpt = float(m["flops_per_token"])
        L = float(m["attention_layers"]); W = float(m["attention_width"])
        ratio = 2 * L * W * ATTN_CONTEXT / N
        flops = fpt * tokens * (1 + ratio)
        prog, se = cs["progression_percentage"], cs["standard_error"]
        r_ratio = prog / h_mean
        z = (h_mean - prog) / math.sqrt(se ** 2 + h_sem ** 2)
        label = "above" if r_ratio > MATCH_HIGH else ("match" if r_ratio >= MATCH_LOW else "below")
        hm, hs = human_at(steps)
        p = price_on(prices, model_id, date)
        cost_ep = (tin * float(p["input_usd_per_m"]) + tout * float(p["output_usd_per_m"])) / 1e6 / n_ep
        calc["runs"][run] = dict(model_id=model_id, date=date, client=rs["client"], episodes=n_ep,
                                 input_tokens=tin, output_tokens=tout, mean_steps=steps,
                                 tokens_per_episode=tokens, flops_per_token=fpt, attention_ratio=ratio,
                                 compute_flops=flops, progression=prog, se=se, ratio_to_human=r_ratio,
                                 z_shortfall=z, label=label, human_at_mean_steps=hm, human_at_mean_steps_sem=hs,
                                 price_row=p, cost_per_episode=cost_ep)
        perf = (f"BALROG Crafter progression {prog:.2f}% +/- {se:.2f} over {n_ep} episodes. The same metric "
                f"computed on the 100 recorded human expert episodes is {h_mean:.2f}% +/- {h_sem:.2f}; "
                f"the AI score is {r_ratio:.3f} of the human.")
        if label != "below":
            perf += (f" Restricting the human episodes to this run's mean episode length of {steps:.1f} steps, "
                     f"the human score is {hm:.2f}% +/- {hs:.2f}.")
        notes = (f"Mean over {n_ep} episodes; {int(round(steps * n_ep))} model calls, one per environment step. "
                 f"Episodes averaged {steps:.1f} steps against the human {statistics.mean(h_steps):.2f}, so "
                 f"human_time covers {statistics.mean(h_steps) / steps:.1f} times more play than compute_flops. "
                 f"Naive agent, {config}, called through the GitHub Copilot enterprise endpoint (client 'capi', "
                 f"not in the public harness), so whether the output counter includes hidden reasoning is not "
                 f"documented.")
        row = {k: "" for k in header}
        row.update({
            "point_id": f"game-balrog-crafter-{slug}",
            "task": "Play one episode of Crafter",
            "task_category": "games",
            "task_description": "Play one episode of the survival game Crafter, unlocking as many of its 22 achievements as possible before dying, acting from a text description of the local view.",
            "model_id": model_id, "compute_scope": "inference",
            "compute_flops": g(flops),
            "human_skill": "expert", "human_time_scope": "task_performance",
            "human_time": "123.804", "human_time_low": "61.902", "human_time_high": "206.34",
            "performance_vs_human": label,
            "comparison_issues": "different_inputs_or_tools",
            "compute_evidence": "derived_assumed_inputs",
            "human_time_evidence": "llm_estimate_judgment",
            "performance_evidence": perf,
            "human_time_statistic": "mean", "human_time_subset": "all", "human_attempts": "100",
            "human_time_source": "https://archive.org/details/crafter_human_dataset; research/balrog.md#human-baseline",
            "compute_method": "params_tokens", "compute_statistic": "mean", "compute_subset": "all",
            "ai_attempts": str(n_ep),
            "compute_source": f"{REPO} submissions/LLM/{run}/crafter/crafter_summary.json at commit {COMMIT}; research/balrog.md#compute; research/attention-correction.md",
            "tokens": f"{tokens:.1f}", "tokens_accounting": "input_output",
            "source_dataset": "BALROG",
            "source_record": f"submissions/LLM/{run} crafter default, {n_ep} episodes, commit {COMMIT}; endpoint {rs['client']['model_id']} via api.enterprise.githubcopilot.com, reasoning_effort max; dated {date}; performance: crafter_summary.json progression_percentage; human: crafter_human_dataset 100 episodes",
            "notes": notes,
            "ai_cost_usd": g(cost_ep), "ai_cost_basis": "list_price", "ai_cost_date": date,
            "human_cost_basis": "not_available",
            "attention_context": f"{ATTN_CONTEXT:.1f}", "attention_ratio": f"{ratio:.4g}",
            "task_id": "play-one-episode-of-crafter",
        })
        out.append(row)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, lineterminator="\r\n")
        w.writeheader(); w.writerows(out)
    json.dump(calc, open(a.calc_out, "w"), indent=1)
    for r in out:
        print(r["point_id"], r["compute_flops"], r["performance_vs_human"], r["ai_cost_usd"])


if __name__ == "__main__":
    main()
