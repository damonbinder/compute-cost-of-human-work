#!/usr/bin/env python3
"""Dispositions and candidate rows for the ARC-AGI-3 entries added after 2026-11-19.

Copy of research/arc-agi-3-2026-11/build_arc3_2026_11.py, applying the same
recipe (research/arc-agi-3.md, research/arc-agi-3-2026-11.md) to the entries of
the 2026-12-21 leaderboard payload that are not in the 2026-11-19 one. Changes
from the original:

- Models not yet in models.csv. The cost inversion up to counted tokens per
  environment, the context per call and the input carry-over do not depend on
  the model's size, so they are written; compute_flops, its range and
  attention_ratio are left blank and the row's notes say so. The row carries the
  model's provisional id from prices.csv.
- The input columns are filled by the carry-over of
  research/task-input/arc3_2026_11_input.py (pooled public-demo characters per
  gross input token times the row's semi-private gross input per environment),
  done here so the rows are complete.
- A row whose configuration has no public-demo replays, or whose entry is not on
  the Semi-Private set, goes to the held-back file with its reason, not the rows.
- Notes the results page prints for a configuration (partial coverage and the
  like) are carried into the row's notes.

Usage:
    python3 build_arc3_2026_12.py <leaderboard-now.json> <leaderboard-2026-11-19.json> \
        <cells-dir> <prices.csv> <models.csv> <points.csv> <page-notes.csv> \
        <perrun.csv> <runs.csv> <out-rows.csv> <out-held-back.csv> <out-dispositions.csv>

<perrun.csv> is stream_runs.py output; <runs.csv> is fetch_sessions.py output;
<page-notes.csv> is config,note read off the results pages (extract_page_notes.py).
Dependencies: Python 3.9+ standard library and research/attention-correction/architectures.py.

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

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "dataset" / "research" / "attention-correction"))
from architectures import family_for, shape_from_active  # noqa: E402

N_SEMI_PRIVATE = 55
GUIDE = 0.5
BOUNDING_SE = 0.5 / math.sqrt(N_SEMI_PRIVATE)
MATCH_FLOOR = 0.95
UNCENSORED_ABOVE = 0.75
CONTEXT_CAP = 200_000
HUMAN_TIME = 486
HUMAN_COST = "12.78"
TASK_ID = "solve-one-unseen-arc-agi-3-environment-on-first-exposure"
DESCRIPTION = ("Play an unfamiliar puzzle-game environment from the first frame to the "
               "end, with no instructions about the goal or the rules, working out the "
               "mechanics as you go.")
SHORT = {
    "anthropic-claude-opus-5-6": "opus56", "anthropic-claude-sonnet-5-6": "sonnet56",
    "openai-gpt-6-3-astra": "gpt63astra", "google-gemini-4-neon": "gemini4neon",
    "deepseek-v4-1-flash-1214": "dsv41flash1214",
}


def split_id(model_id, slug):
    rest = model_id[len(slug) + 1:]
    harness = "provider_adapter" if rest.endswith("-provider-adapter") else "standard"
    return harness, rest.replace("-provider-adapter", "")


def main(lb_now, lb_old, cells_dir, prices_csv, models_csv, points_csv, notes_csv,
         usage_csv, runs_csv, out_rows, out_held, out_disp):
    now = json.load(open(lb_now, encoding="utf-8"))
    old_ids = {e["modelId"] for e in json.load(open(lb_old, encoding="utf-8"))["evaluations"]}
    added = [e for e in now["evaluations"] if e["modelId"] not in old_ids]
    prices = {r["results_slug"]: r for r in csv.DictReader(open(prices_csv, newline="", encoding="utf-8"))}
    models = {r["model_id"]: r for r in csv.DictReader(open(models_csv, newline="", encoding="utf-8"))}
    page_notes = {r["config"]: r["note"] for r in csv.DictReader(open(notes_csv, newline="", encoding="utf-8"))}
    with open(points_csv, newline="", encoding="utf-8") as fh:
        header = next(csv.reader(fh))

    cells = {}
    for f in Path(cells_dir).glob("cells-*.csv"):
        slug = f.stem[len("cells-"):]
        for r in csv.DictReader(open(f, newline="", encoding="utf-8")):
            cells.setdefault((slug, r["harness"], r["effort"]), []).append(float(r["rhae_pct"]) / 100)
    usage = {}
    for r in csv.DictReader(open(usage_csv, newline="", encoding="utf-8")):
        usage.setdefault(r["config"], []).append(r)
    actions = {}
    per = {}
    for r in csv.DictReader(open(runs_csv, newline="", encoding="utf-8")):
        per.setdefault(r["config"], []).append(r)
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
        actions[cfg] = {"share": agent / base, "beaten": beaten / levels, "n": len(rs)}

    disp, rows, held = [], [], []
    for e in sorted(added, key=lambda e: (e["modelReleaseDate"], e["modelId"])):
        rec = {"record": e["modelId"], "dataset": e["datasetId"],
               "release_date": e["modelReleaseDate"][:10], "harness": "", "effort": "",
               "rhae": f"{float(e['score']):.4f}", "cost_usd": f"{float(e['cost']):.2f}",
               "se": "", "se_basis": "", "point_id": "", "outcome": "", "reason": ""}
        if e["datasetId"] != "v3_Semi_Private":
            rec["outcome"] = "held_back"
            rec["reason"] = (f"{e['datasetId']} entry ({e.get('tooltipNote', '')}); not the "
                             "Semi-Private set and no public-demo replays")
            disp.append(rec)
            held.append({"record": e["modelId"], "reason": rec["reason"],
                         "score": e["score"], "cost_usd": e["cost"],
                         "source": e.get("resultsUrl", "")})
            continue
        slug = (e.get("resultsUrl") or "").rsplit("/", 1)[-1]
        if not slug:
            rec["outcome"] = "withheld"
            rec["reason"] = (f"RHAE {float(e['score']):.4f}, far below the half-of-human guide; "
                             "no results page")
            disp.append(rec)
            continue
        harness, effort = split_id(e["modelId"], slug)
        rec["harness"], rec["effort"] = harness, effort
        score, cost = float(e["score"]), float(e["cost"])
        pub = cells.get((slug, harness, effort))
        if pub and len(pub) > 1:
            se, se_basis = statistics.stdev(pub) / math.sqrt(N_SEMI_PRIVATE), \
                f"public-demo SD over {len(pub)} environments / sqrt(55)"
        else:
            se, se_basis = BOUNDING_SE, "bounding 0.5 / sqrt(55)"
        rec["se"], rec["se_basis"] = f"{se:.4f}", se_basis
        gap = GUIDE - score
        if score < GUIDE and gap > se:
            rec["outcome"] = "withheld"
            rec["reason"] = f"RHAE {score:.4f}, {gap / se:.1f} standard errors below the half-of-human guide"
            disp.append(rec)
            continue
        close = score < GUIDE
        price = prices[slug]
        h = "pa" if harness == "provider_adapter" else "std"
        pid = f"game-arcagi3-{SHORT[slug]}-{h}-{effort}"
        rec["point_id"] = pid
        label = "match" if score >= MATCH_FLOOR else "below"
        act = actions.get(e["modelId"])
        if label == "match" and act and act["share"] <= UNCENSORED_ABOVE:
            label = "above"
        sel = usage.get(e["modelId"], [])
        if not sel:
            rec["outcome"] = "held_back"
            rec["reason"] = (f"RHAE {score:.4f}; ARC publishes no public-demo replays for this "
                             "configuration, so the cost cannot be inverted by the recipe")
            disp.append(rec)
            held.append({"record": e["modelId"], "reason": rec["reason"], "score": e["score"],
                         "cost_usd": e["cost"], "source": f"https://arcprize.org/results/{slug}"})
            continue
        if len(sel) != len(pub or []):
            raise SystemExit(f"{e['modelId']}: {len(sel)} donor runs against {len(pub or [])} cells")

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
            "compute_source": ("research/arc-agi-3-2026-12.md#compute; "
                               "research/arc-agi-3-2026-12/build_arc3_2026_12.py; "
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
        if page_notes.get(e["modelId"]):
            notes.append("ARC's results page: " + page_notes[e["modelId"]])
        if close:
            notes.append(f"Close call: {gap:.3f} below the 0.5 guide against a standard error of {se:.3f}.")

        I_d = sum(int(r["gross_input_tokens"]) for r in sel)
        K_d = sum(int(r["cached_tokens"]) for r in sel)
        O_d = sum(int(r["output_tokens"]) for r in sel)
        C_d = sum(int(r["input_characters"]) for r in sel)
        calls = sum(int(r["model_calls"]) for r in sel)
        k, rr = K_d / I_d, O_d / I_d
        p_in, p_out = float(price["input_usd_per_m"]), float(price["output_usd_per_m"])
        p_c = float(price["cached_input_usd_per_m"])
        per_gross = {"gross_input": p_in + rr * p_out,
                     "cached_tier": (1 - k) * p_in + k * p_c + rr * p_out}
        gross = cost * 1e6 / per_gross[price["arc_cost_rule"]]
        counted = gross * (1 - k) + rr * gross
        per_env = counted / N_SEMI_PRIVATE
        gross_env = gross / N_SEMI_PRIVATE
        ctx = min(I_d / calls, CONTEXT_CAP)
        input_bits = (C_d / I_d) * gross_env
        row.update({"tokens": repr(per_env), "attention_context": f"{ctx:.0f}",
                    "input_type": "variable", "input_bits": repr(input_bits),
                    "input_evidence": "transferred"})
        m = models.get(price["model_id"])
        if m:
            active = float(m["active_parameters"])
            L, W = int(m["attention_layers"]), int(m["attention_width"])
            ratio = 2 * L * W * ctx / active
            flops = per_env * 2 * active * (1 + ratio)

            def flops_at(n_active):
                Lb, Wb = shape_from_active(n_active, family_for(m["company"]))
                return per_env * (2 * n_active + 4 * Lb * Wb * ctx)

            lo = flops_at(float(m["active_parameters_low"]))
            hi = flops_at(float(m["active_parameters_high"]))
            row.update({"compute_flops": repr(flops), "compute_flops_low": repr(min(lo, flops)),
                        "compute_flops_high": repr(max(hi, flops)), "attention_ratio": f"{ratio:.4f}"})
            rec["flops_per_env"] = f"{flops:.4e}"
        donor_cost_env = (I_d * p_in + O_d * p_out) / 1e6 / len(sel)
        donor_cost_env_cached = ((I_d - K_d) * p_in + K_d * p_c + O_d * p_out) / 1e6 / len(sel)
        work_ratio = (cost / N_SEMI_PRIVATE) / donor_cost_env
        rec.update({
            "work_ratio": f"{work_ratio:.3f}",
            "work_ratio_cached_tier": f"{(cost / N_SEMI_PRIVATE) / donor_cost_env_cached:.3f}",
            "arc_cost_rule": price["arc_cost_rule"], "kappa": f"{k:.4f}", "rho": f"{rr:.6f}",
            "donor_calls_per_env": f"{calls / len(sel):.1f}",
            "implied_calls_per_env": f"{gross_env / (I_d / calls):.1f}",
            "tokens_per_env": f"{per_env:.4e}", "context": f"{ctx:.0f}",
            "chars_per_gross_token": f"{C_d / I_d:.5f}", "input_bits": f"{input_bits:.4e}",
        })
        if act:
            rec["public_actions_share"] = f"{act['share']:.3f}"
            rec["public_levels_beaten_share"] = f"{act['beaten']:.3f}"
        notes.append(f"No token counts are published for the semi-private run; compute inverts "
                     f"the published cost with ARC's gross-input cost model, using the mix of the "
                     f"{len(sel)} public-demo runs of this configuration: cached share {k:.3f}, "
                     f"output per gross input {rr:.5f}, mean context {ctx:,.0f} per call. "
                     f"Semi-private to public-demo cost per environment {work_ratio:.2f}.")
        if not m:
            notes.append(f"Compute pending: {price['model_id']} has no registry record yet; "
                         "tokens and attention_context are set, compute_flops waits on the model's size.")
        row["notes"] = " ".join(notes)
        rec["outcome"] = "row"
        rec["reason"] = (("close call kept: " if close else "") + f"RHAE {score:.4f}, label {label}" +
                         ("" if m else "; compute pending a registry record"))
        disp.append(rec)
        rows.append(row)

    with open(out_rows, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    with open(out_held, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["record", "reason", "score", "cost_usd", "source"],
                           lineterminator="\r\n")
        w.writeheader()
        w.writerows(held)
    with open(out_disp, "w", newline="", encoding="utf-8") as fh:
        keys = []
        for d in disp:
            keys += [k for k in d if k not in keys]
        w = csv.DictWriter(fh, fieldnames=keys, lineterminator="\r\n", restval="")
        w.writeheader()
        w.writerows(disp)
    from collections import Counter
    print(len(added), "added entries;", Counter(d["outcome"] for d in disp))


if __name__ == "__main__":
    if len(sys.argv) != 13:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
