#!/usr/bin/env python3
"""Dispositions and candidate rows for the ARC-AGI-3 entries added after 2026-09-04.

Applies the recipe of research/arc-agi-3.md to the leaderboard entries that are
not in the 2026-09-04 payload the original rows were built from:

1. Performance line. RHAE is normalised so 1.0 is the median human who completed
   the level, with a chance floor of about zero, so the half-of-human guide sits
   at 0.5. An entry below 0.5 is kept only as a close call, within one standard
   error of the guide, the standard error being the public-demo per-environment
   SD of the same configuration over sqrt(55) where the results page prints one,
   otherwise the bounding 0.5 / sqrt(55) (DECISIONS, ARC-AGI-3 review ruling c).
2. Conditions for the cost inversion: a known price sheet (prices.csv, read off
   the ARC results page header) and donor usage counters from the public-demo
   runs of the same configuration. The counters are optional input here; without
   them a row is drafted with the compute columns blank.
3. Compute, when a usage CSV is supplied (fetch_usage.py format from
   research/arc-agi-3/): ARC prices the gross input counter at the input rate
   with no cached tier, so per configuration
       I = C * 1e6 / (P_in + r * P_out),  r = output / gross input,
       counted = I * (1 - k) + r * I,     k = cached / gross input,
   per environment = / 55, and compute_flops adds the attention term at the
   donor's mean gross input per call.

Usage:
    python3 build_arc3_2026_11.py <leaderboard-now.json> <leaderboard-2026-09-04.json> \
        <cells-dir> <prices.csv> <models.csv> <points-header.csv> \
        <out-rows.csv> <out-dispositions.csv> [<perrun.csv> <runs.csv>]

<perrun.csv> is stream_runs.py output (usage counters per public-demo run);
<runs.csv> is fetch_sessions.py output (per-level actions and human baselines).

<cells-dir> holds cells-<results-slug>.csv files written by
research/arc-agi-3/parse_results_page.py from each saved results page.
<models.csv> carries the proposed model records (attention shape, active
parameters). Dependencies: Python 3.9+ standard library.

The Anthropic Standard rows it writes carry the run's measured k = 0. Since 2026-12-22
their values credit the median k of the other Standard configurations
(research/arc-agi-3-2026-11.md#caching-credited), applied by
research/caching/recompute_cached.py; rerunning this script alone restores the as-run values.
"""
import csv
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "attention-correction"))
from architectures import family_for, shape_from_active  # noqa: E402

N_SEMI_PRIVATE = 55
GUIDE = 0.5
BOUNDING_SE = 0.5 / math.sqrt(N_SEMI_PRIVATE)
MATCH_FLOOR = 0.95          # this note's line between `below` and `match`
UNCENSORED_ABOVE = 0.75     # public-demo actions / human baseline actions at or below this
CONTEXT_CAP = 200_000
HUMAN_TIME = 486            # research/arc-agi-3.md#human-baseline
HUMAN_COST = "12.78"        # research/arc-agi-3.md#human-cost

# Session-record config ids that differ from the leaderboard id of the results-page
# cell that links them. The Sonnet 5.5 Provider Adapter xhigh cells all link
# sessions tagged "-a-"; they are the replays ARC publishes for that entry.
CONFIG_ALIAS = {
    "anthropic-claude-sonnet-5-5-a-xhigh-provider-adapter":
        "anthropic-claude-sonnet-5-5-xhigh-provider-adapter",
}

TASK_ID = "solve-one-unseen-arc-agi-3-environment-on-first-exposure"
DESCRIPTION = ("Play an unfamiliar puzzle-game environment from the first frame to the "
               "end, with no instructions about the goal or the rules, working out the "
               "mechanics as you go.")
SHORT = {
    "openai-gpt-6-1-sol": "gpt61sol", "openai-gpt-6-2-astra": "gpt62astra",
    "openai-gpt-6-2-sol": "gpt62sol", "anthropic-claude-fable-5-2": "fable52",
    "anthropic-claude-sonnet-5-5": "sonnet55", "google-gemini-4-argon": "gemini4argon",
    "google-gemini-4-carbon": "gemini4carbon",
}


def split_id(model_id, slug):
    rest = model_id[len(slug) + 1:]
    harness = "provider_adapter" if rest.endswith("-provider-adapter") else "standard"
    effort = rest.replace("-provider-adapter", "")
    return harness, effort


def main(lb_now, lb_old, cells_dir, prices_csv, models_csv, header_csv,
         out_rows, out_disp, usage_csv=None, runs_csv=None):
    now = json.load(open(lb_now, encoding="utf-8"))
    old_ids = {e["modelId"] for e in json.load(open(lb_old, encoding="utf-8"))["evaluations"]}
    added = [e for e in now["evaluations"] if e["modelId"] not in old_ids]
    prices = {r["results_slug"]: r for r in csv.DictReader(open(prices_csv, newline="", encoding="utf-8"))}
    models = {r["model_id"]: r for r in csv.DictReader(open(models_csv, newline="", encoding="utf-8"))}

    cells = {}
    for f in Path(cells_dir).glob("cells-*.csv"):
        slug = f.stem[len("cells-"):]
        for r in csv.DictReader(open(f, newline="", encoding="utf-8")):
            cells.setdefault((slug, r["harness"], r["effort"]), []).append(float(r["rhae_pct"]) / 100)

    usage = {}
    if usage_csv:
        for r in csv.DictReader(open(usage_csv, newline="", encoding="utf-8")):
            usage.setdefault(CONFIG_ALIAS.get(r["config"], r["config"]), []).append(r)
    actions = {}
    if runs_csv:
        per = {}
        for r in csv.DictReader(open(runs_csv, newline="", encoding="utf-8")):
            per.setdefault(CONFIG_ALIAS.get(r["config"], r["config"]), []).append(r)
        for cfg, rs in per.items():
            agent = sum(int(r["actions"]) for r in rs)
            base = sum(sum(json.loads(r["level_baseline_actions"]) or []) for r in rs)
            levels = beaten = 0
            for r in rs:
                acts = json.loads(r["level_actions"]) or []
                for i, b in enumerate(json.loads(r["level_baseline_actions"]) or []):
                    levels += 1
                    if i < int(r["levels_completed"]) and i < len(acts) and acts[i] < b:
                        beaten += 1
            actions[cfg] = {"share": agent / base, "beaten": beaten / levels}

    with open(header_csv, newline="", encoding="utf-8") as fh:
        header = next(csv.reader(fh))

    disp, rows = [], []
    for e in sorted(added, key=lambda e: (e["modelReleaseDate"], e["modelId"])):
        slug = e["resultsUrl"].rsplit("/", 1)[-1]
        harness, effort = split_id(e["modelId"], slug)
        score, cost = float(e["score"]), float(e["cost"])
        pub = cells.get((slug, harness, effort))
        if pub and len(pub) > 1:
            se, se_basis = statistics.stdev(pub) / math.sqrt(N_SEMI_PRIVATE), \
                f"public-demo SD over {len(pub)} environments / sqrt(55)"
        else:
            se, se_basis = BOUNDING_SE, "bounding 0.5 / sqrt(55)"
        gap = GUIDE - score
        rec = {"record": e["modelId"], "release_date": e["modelReleaseDate"][:10],
               "harness": harness, "effort": effort, "rhae": f"{score:.4f}",
               "cost_usd": f"{cost:.2f}", "se": f"{se:.4f}", "se_basis": se_basis,
               "point_id": "", "outcome": "", "reason": ""}
        if score < GUIDE and gap > se:
            rec["outcome"] = "withheld"
            rec["reason"] = (f"RHAE {score:.4f}, {gap / se:.1f} standard errors below the "
                             "half-of-human guide")
            disp.append(rec)
            continue
        close = score < GUIDE
        price = prices.get(slug)
        h = "pa" if harness == "provider_adapter" else "std"
        pid = f"game-arcagi3-{SHORT.get(slug, slug)}-{h}-{effort}"
        rec["point_id"] = pid
        if price is None:
            rec["outcome"] = "left_out"
            rec["reason"] = "no price sheet for the cost inversion"
            disp.append(rec)
            continue
        label = "match" if score >= MATCH_FLOOR else "below"
        act = actions.get(e["modelId"])
        # Ruling (a) of the ARC-AGI-3 review: a metric censored at parity does not
        # cap the label where the uncensored action counts show the job done with
        # materially less work than the median completing human.
        if label == "match" and act and act["share"] <= UNCENSORED_ABOVE:
            label = "above"
        rec["outcome"] = "row"
        rec["reason"] = (("close call kept: " if close else "") +
                         f"RHAE {score:.4f}, label {label}; compute " +
                         ("inverted" if e["modelId"] in usage else "pending donor counters"))
        disp.append(rec)

        hname = "Provider Adapter harness" if harness == "provider_adapter" else "Standard harness"
        row = {k: "" for k in header}
        row.update({
            "point_id": pid,
            "task": f"Solve one unseen ARC-AGI-3 environment on first exposure ({hname}, {effort} reasoning)",
            "task_category": "games", "task_description": DESCRIPTION,
            "model_id": price["model_id"], "compute_scope": "inference",
            "human_skill": "typical", "human_time_scope": "task_performance",
            "human_time": str(HUMAN_TIME), "performance_vs_human": label,
            "comparison_issues": "different_task; different_inputs_or_tools; different_attempt_selection",
            "compute_evidence": "derived_assumed_inputs", "human_time_evidence": "task_timings",
            "performance_evidence": (
                "RHAE normalises a level's action count to the median human who completed it, "
                "squared and capped at 1.15, so 100% is human parity and the metric censors above it. "
                f"This run scored {100 * score:.2f}% over the 55 semi-private environments, all "
                "solvable by humans on first exposure; the chance floor is about zero." +
                (f" Uncensored on the public set it used {100 * act['share']:.1f}% of the baseline "
                 f"actions, beating it on {100 * act['beaten']:.1f}% of levels." if act else "")),
            "human_time_statistic": "median", "human_time_subset": "successful",
            "human_attempts": "",
            "human_time_source": ("https://arcprize.org/media/ARC_AGI_3_Technical_Report.pdf "
                                  "section 5.3.1; research/arc-agi-3.md#human-baseline"),
            "compute_method": "params_tokens", "compute_statistic": "mean",
            "compute_subset": "all", "ai_attempts": str(N_SEMI_PRIVATE),
            "compute_source": (f"research/arc-agi-3-2026-11.md#compute; "
                               "research/arc-agi-3-2026-11/build_arc3_2026_11.py; "
                               "research/arc-agi-3.md#arcs-cost-model-established-from-its-own-code; "
                               "research/attention-correction.md"),
            "tokens_accounting": "input_cache_creation_output",
            "source_dataset": f"ARC-AGI-3 Semi-Private leaderboard, {price['model_display']}, {e['modelReleaseDate'][:7]}",
            "source_record": (f"arcprize.org leaderboard v3.json entry {e['modelId']}, ARC-AGI-3 "
                              f"Semi-Private, 55 environments, score {score:.5f}, cost {cost:.2f}, "
                              f"payload generated {now['generatedAt'][:10]}; price "
                              f"{price['input_usd_per_m']}/{price['output_usd_per_m']} USD per 1M "
                              f"from https://arcprize.org/results/{slug}; performance: ARC-AGI-3 "
                              "technical report sections 4.1 and 5"),
            "ai_cost_usd": f"{cost / N_SEMI_PRIVATE:.2f}", "ai_cost_basis": "reported",
            "ai_cost_date": price["price_date"],
            "human_cost_usd": HUMAN_COST, "human_cost_basis": "reported_payment",
            "task_id": TASK_ID,
        })
        notes = []
        if e.get("tooltipNote"):
            notes.append(e["tooltipNote"])
        if close:
            notes.append(f"Close call: {gap:.3f} below the 0.5 guide against a standard error of {se:.3f}.")
        if e["modelId"] in usage:
            sel = usage[e["modelId"]]
            if len(sel) != len(pub or []):
                raise SystemExit(f"{e['modelId']}: {len(sel)} donor runs against {len(pub or [])} cells")
            I_d = sum(int(r["gross_input_tokens"]) for r in sel)
            K_d = sum(int(r["cached_tokens"]) for r in sel)
            O_d = sum(int(r["output_tokens"]) for r in sel)
            calls = sum(int(r["model_calls"]) for r in sel)
            k, rr = K_d / I_d, O_d / I_d
            p_in, p_out = float(price["input_usd_per_m"]), float(price["output_usd_per_m"])
            p_c = float(price["cached_input_usd_per_m"])
            # ARC's cost rule for this model (prices.csv, arc_cost_rule): gross input at
            # the input rate, or cache reads at the cached rate.
            per_gross = {"gross_input": p_in + rr * p_out,
                         "cached_tier": (1 - k) * p_in + k * p_c + rr * p_out}
            gross = cost * 1e6 / per_gross[price["arc_cost_rule"]]
            counted = gross * (1 - k) + rr * gross
            per_env = counted / N_SEMI_PRIVATE
            m = models[price["model_id"]]
            active = float(m["active_parameters"])
            ctx = min(I_d / calls, CONTEXT_CAP)

            def flops_at(n_active):
                L, W = shape_from_active(n_active, family_for(m["company"]))
                return per_env * (2 * n_active + 4 * L * W * ctx), 2 * L * W * ctx / n_active

            L, W = int(m["attention_layers"]), int(m["attention_width"])
            ratio = 2 * L * W * ctx / active
            flops = per_env * 2 * active * (1 + ratio)
            lo, _ = flops_at(float(m["active_parameters_low"]))
            hi, _ = flops_at(float(m["active_parameters_high"]))
            donor_cost_env = (I_d * p_in + O_d * p_out) / 1e6 / len(sel)
            donor_cost_env_cached = ((I_d - K_d) * p_in + K_d * p_c + O_d * p_out) / 1e6 / len(sel)
            work_ratio = (cost / N_SEMI_PRIVATE) / donor_cost_env
            rec["work_ratio_cached_tier"] = f"{(cost / N_SEMI_PRIVATE) / donor_cost_env_cached:.3f}"
            rec["arc_cost_rule"] = price["arc_cost_rule"]
            row.update({"compute_flops": repr(flops), "compute_flops_low": repr(min(lo, flops)),
                        "compute_flops_high": repr(max(hi, flops)), "tokens": repr(per_env),
                        "attention_context": f"{ctx:.0f}", "attention_ratio": f"{ratio:.4f}"})
            rule_text = ("ARC's gross-input cost model" if price["arc_cost_rule"] == "gross_input"
                         else "cache reads at the cached rate, which is how ARC's cost for GPT-6.2 "
                              "reads against the public-demo counters")
            notes.append(f"No token counts are published for the semi-private run; compute inverts "
                         f"the published cost with {rule_text}, using the mix of the "
                         f"{len(sel)} public-demo runs of this configuration: cached share {k:.3f}, "
                         f"output per gross input {rr:.5f}, mean context {ctx:,.0f} per call. "
                         f"Semi-private to public-demo cost per environment {work_ratio:.2f} at the gross rule, "
                         f"{rec['work_ratio_cached_tier']} at the cached tier.")
            rec["work_ratio"] = f"{work_ratio:.3f}"
            rec["kappa"] = f"{k:.4f}"
            rec["rho"] = f"{rr:.6f}"
            rec["donor_calls_per_env"] = f"{calls / len(sel):.1f}"
            rec["implied_calls_per_env"] = f"{gross / N_SEMI_PRIVATE / (I_d / calls):.1f}"
            rec["flops_per_env"] = f"{flops:.4e}"
        if e["modelId"] in actions:
            a = actions[e["modelId"]]
            rec["public_actions_share"] = f"{a['share']:.3f}"
            rec["public_levels_beaten_share"] = f"{a['beaten']:.3f}"
        else:
            notes.append("Compute pending: the cost inversion needs the cached share and output "
                         "ratio of the public-demo runs of this configuration.")
        row["notes"] = " ".join(notes)
        rows.append(row)

    with open(out_rows, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    with open(out_disp, "w", newline="", encoding="utf-8") as fh:
        keys = list(disp[0].keys())
        for d in disp:
            keys += [k for k in d if k not in keys]
        w = csv.DictWriter(fh, fieldnames=keys, lineterminator="\r\n", restval="")
        w.writeheader()
        w.writerows(disp)
    from collections import Counter
    print(len(added), "added entries;", Counter(d["outcome"] for d in disp))


if __name__ == "__main__":
    if len(sys.argv) not in (9, 11):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
