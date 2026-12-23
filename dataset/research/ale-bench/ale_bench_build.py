#!/usr/bin/env python3
"""Candidate rows for the ALE-Bench leaderboard configurations added since version 2026-09-08.

The rows it writes are as first built. Since 2026-12-22 the existing rows' values credit caching
(research/ale-bench.md#caching-credited), applied by research/caching/recompute_cached.py
and, for the four rows merged after it ran, research/caching/recompute_remaining.py;
rerunning this script alone restores the as-built values.

Same construction as dataset/research/ale-bench/build_rows.py (one short-format AHC problem,
contest window as human time, 15 x the submitted sample's tokens, cache reads inverted from the
billed cost and removed), carried to the 49-column points.csv layout with the attention term of
research/attention-correction.md and the parameter band of research/compute-range/.

Differences from the September build, each stated in ale-bench-note.md:
  * the cache inversion runs per problem at the harness's own billing table (calc_cost.py
    FALLBACK_DICT on SakanaAI/ALE-Bench branch feat/add-models), because the dataset's price
    sheet carries none of these models; the table's text is parsed with ast, never executed;
  * models with no registry record get a provisional model_id and blank compute; their tokens
    and context are carried so compute can be filled once the record exists.

Usage:
    python3 ale_bench_build.py --summary <results_summary.json> \
        --human <alebench-human-performance-per-problem.csv> \
        --calc-cost <ALE-Bench/src/ale_bench_eval/calc_cost.py> \
        --map ale-bench-model-map.csv --models <dataset/models.csv> \
        --architectures <dataset/research/attention-correction> \
        --old-aggregates <alebench-leaderboard-aggregates.csv> --out <dir>

Standard library only.
"""
from __future__ import annotations

import argparse
import ast
import csv
import json
import math
import statistics
import sys
from pathlib import Path

N_SAMPLES = 15
LEADERBOARD_VERSION = "2026-12-19"
T_EXCLUDE, T_MATCH_LO, T_MATCH_HI = 0.50, 0.85, 1.15
ATTENTION_CONTEXT = 9000.0   # the ALE-Bench per-source mean in research/attention-correction.md
INPUT_BITS = "7738.3"        # fixed task input of the existing ALE-Bench rows

TASK = "Solve one short-format AtCoder Heuristic Contest problem"
TASK_ID = "solve-one-short-format-atcoder-heuristic-contest-problem"
TASK_DESC = ("Solve one short-format AtCoder Heuristic Contest problem — an NP-hard optimization "
             "with no known optimum — by writing a C++ program within the contest window.")

FIELDS = ["point_id", "task", "task_category", "task_description", "model_id", "compute_scope",
          "compute_flops", "compute_flops_low", "compute_flops_high", "human_skill",
          "human_time_scope", "human_time", "human_time_low", "human_time_high",
          "performance_vs_human", "comparison_issues", "compute_evidence", "human_time_evidence",
          "performance_evidence", "human_time_statistic", "human_time_subset", "human_attempts",
          "human_time_source", "compute_method", "compute_statistic", "compute_subset",
          "ai_attempts", "compute_source", "tokens", "tokens_accounting", "source_dataset",
          "source_record", "notes", "ai_cost_usd", "ai_cost_basis", "ai_cost_date",
          "human_cost_usd", "human_cost_basis", "attention_context", "attention_ratio", "task_id",
          "frontier", "input_type", "input_bits", "input_bits_low", "input_bits_high",
          "input_sensor_bits", "input_evidence", "human_visual_time"]


# --- the harness's price table, read as data ---------------------------------------------
def _eval(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _eval(node.left) / _eval(node.right)
    if isinstance(node, ast.Call):
        name = node.func.id if isinstance(node.func, ast.Name) else node.func.attr
        args = [_eval(a) for a in node.args]
        kw = {k.arg: _eval(k.value) for k in node.keywords}
        if name == "Decimal":
            return float(args[0])
        if name == "Tier":
            return {"start": kw["start"], "price": kw["price"]}
        if name == "TieredPrices":
            return {"base": kw["base"], "tiers": kw.get("tiers", [])}
        if name == "ModelPrice":
            return kw
    if isinstance(node, ast.List):
        return [_eval(e) for e in node.elts]
    raise ValueError(ast.dump(node))


def harness_prices(path: Path) -> dict:
    tree = ast.parse(path.read_text())
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and stmt.targets[0].id == "FALLBACK_DICT":
            return {_eval(k): _eval(v) for k, v in zip(stmt.value.keys, stmt.value.values)}
    raise SystemExit("FALLBACK_DICT not found")


def rate(field, total_input: float) -> float:
    """USD per token. A tiered rate applies to every token once total input passes a tier start."""
    if field is None:
        return 0.0
    if isinstance(field, dict):
        r = field["base"]
        for t in field["tiers"]:
            if total_input > t["start"]:
                r = t["price"]
        return r / 1e6
    return field / 1e6


def invert(price: dict, inp: float, out: float, cost: float) -> tuple[float, float]:
    """Cache reads implied by one problem's billed cost, and the gross cost at full input rate."""
    p_in, p_out = rate(price["input_mtok"], inp), rate(price.get("output_mtok"), inp)
    p_cr = rate(price.get("cache_read_mtok"), inp) if price.get("cache_read_mtok") is not None else None
    gross = inp * p_in + out * p_out
    if p_cr is None or p_in <= p_cr:
        return 0.0, gross
    reads = (gross - cost) / (p_in - p_cr)
    return min(max(reads, 0.0), inp), gross


def read_csv(p: Path) -> list[dict]:
    with p.open(newline="") as fh:
        return list(csv.DictReader(fh))


def g(x: float, sig: int = 4) -> str:
    return f"{x:.{sig}g}"


def main() -> None:
    ap = argparse.ArgumentParser()
    for a in ("--summary", "--human", "--calc-cost", "--map", "--models", "--architectures",
              "--old-aggregates", "--out"):
        ap.add_argument(a, required=True, type=Path)
    args = ap.parse_args()
    sys.path.insert(0, str(args.architectures))
    from architectures import family_for, shape_from_active  # noqa: E402

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    prices = harness_prices(args.calc_cost)
    registry = {r["model_id"]: r for r in read_csv(args.models)}

    human = [r for r in read_csv(args.human) if r["format"] == "short"]
    short_ids = {r["problem_id"] for r in human}
    entrants = {r["problem_id"]: int(r["n_participants"]) for r in human}
    h_mean = statistics.mean(float(r["mean_performance"]) for r in human)
    h_floor = statistics.mean(float(r["min_performance"]) for r in human)
    window = statistics.mean(float(r["window_hours"]) for r in human) * 3600.0
    span = h_mean - h_floor

    summary = {m["model_name"]: m for m in json.loads(args.summary.read_text())}
    old = {r["model_name"] for r in read_csv(args.old_aggregates)}
    mapping = {r["leaderboard_config"]: r for r in read_csv(args.map)}
    new_cfgs = [c for c in summary if c not in old]
    missing = [c for c in new_cfgs if c not in mapping]
    if missing:
        raise SystemExit(f"unmapped new configurations: {missing}")

    rows, held, calcs = [], [], []
    for cfg in new_cfgs:
        m = mapping[cfg]
        block = next(b for b in summary[cfg]["overall_results"] if b["num_self_refine"] == 1)
        recs = [r for r in block["results"] if r["problem_id"] in short_ids]
        assert len(recs) == 23, (cfg, len(recs))
        inp = statistics.mean(r["input_tokens"] for r in recs)
        outp = statistics.mean(r["output_tokens"] for r in recs)
        cost = statistics.mean(r["cost"] for r in recs)
        perf = statistics.mean(r["performance"] for r in recs)
        # reproduce the board's own short-subset means from its per-problem records
        for key, val in (("input_tokens", inp), ("output_tokens", outp), ("cost", cost), ("performance", perf)):
            pub = block[key]["short"]["mean"]
            assert abs(pub - val) <= 1e-6 * max(1.0, abs(pub)), (cfg, key, pub, val)
        sd = block["performance"]["short"]["stdev"]
        price = prices.get(m["harness_price_key"])
        if price is None:
            reads, basis = 0.0, "no_price_in_harness_table"
            gross_cost = float("nan")
        else:
            per = [invert(price, r["input_tokens"], r["output_tokens"], r["cost"]) for r in recs]
            reads = statistics.mean(p[0] for p in per)
            gross_cost = statistics.mean(p[1] for p in per)
            gap = gross_cost - cost
            if abs(gap) <= 1e-6 * max(gross_cost, 1e-12):
                basis = "no_cache_discount_billed"
            elif gap < 0:
                basis = "billed_above_gross_rate"
                reads = 0.0
            else:
                basis = "inverted_from_billed_cost"
        gross_tokens = N_SAMPLES * (inp + outp)
        net_tokens = N_SAMPLES * (inp - reads + outp)
        tokens = net_tokens if basis == "inverted_from_billed_cost" else gross_tokens
        ratio = (perf - h_floor) / span
        se = (sd / math.sqrt(23)) / span
        if ratio >= T_MATCH_HI:
            label = "above"
        elif ratio >= T_MATCH_LO:
            label = "match"
        elif ratio >= T_EXCLUDE or ratio + se >= T_EXCLUDE:
            label = "below"
        else:
            label = None
        close = label == "below" and ratio < T_EXCLUDE
        mean_rank = statistics.mean(r["rank"] for r in recs)
        mean_field = statistics.mean(entrants[r["problem_id"]] for r in recs)
        share_above = 100 * statistics.mean((r["rank"] - 1) / entrants[r["problem_id"]] for r in recs)
        firsts = sum(1 for r in recs if r["rank"] == 1)
        # one-shot geometry of the attended context, for the open case on per-row context
        geo_ctx = (inp * inp / 2 + outp * (inp + outp / 2)) / (inp + outp)

        model_id = m["model_id"]
        reg = registry.get(model_id)
        flops = lo = hi = ratio_att = ""
        flops_geo = ""
        if reg and reg["active_parameters"] not in ("", "not_applicable"):
            P = float(reg["active_parameters"])
            L, W = float(reg["attention_layers"]), float(reg["attention_width"])

            def total(p, l, w, ctx=ATTENTION_CONTEXT):
                return tokens * (2 * p + 4 * l * w * ctx)

            flops = total(P, L, W)
            flops_geo = total(P, L, W, geo_ctx)
            ratio_att = 2 * L * W * ATTENTION_CONTEXT / P
            if reg["active_parameters_basis"] == "estimated" and reg["active_parameters_low"]:
                ends = []
                for px in (float(reg["active_parameters_low"]), float(reg["active_parameters_high"])):
                    if reg["attention_basis"] == "estimated":
                        lx, wx = shape_from_active(px, family_for(reg["company"]))
                    else:
                        lx, wx = L, W
                    ends.append(total(px, lx, wx))
                lo, hi = ends
        calcs.append({
            "leaderboard_config": cfg, "model_id": model_id, "in_registry": bool(reg),
            "api_model": m["api_model"], "settings": m["settings"],
            "input_short_mean": inp, "output_short_mean": outp, "cost_short_mean": cost,
            "gross_cost_short_mean_at_harness_rates": gross_cost,
            "implied_cache_reads_per_call": reads, "cache_basis": basis,
            "tokens": tokens, "gross_tokens": gross_tokens,
            "performance_short_mean": perf, "performance_short_stdev": sd,
            "ratio_to_human": ratio, "se_of_ratio": se, "label": label or "excluded",
            "close_call": close, "mean_rank": mean_rank, "mean_field": mean_field,
            "share_of_field_above_pct": share_above, "firsts": firsts,
            "attention_context": ATTENTION_CONTEXT, "one_shot_geometry_context": geo_ctx,
            "compute_flops": flops, "compute_flops_low": lo, "compute_flops_high": hi,
            "compute_flops_at_geometry_context": flops_geo,
            "ai_cost_usd": N_SAMPLES * cost,
        })
        if label is None:
            held.append({"leaderboard_config": cfg, "model_id": model_id,
                         "performance_short_mean": round(perf, 1), "ratio_to_human": round(ratio, 3),
                         "se_of_ratio": round(se, 3),
                         "reason": f"Mean AtCoder performance {perf:.0f} is {ratio:.2f} of the mean entrant after the "
                                   f"last-place floor, {(T_EXCLUDE - ratio) / se:.1f} standard errors under the "
                                   "half-of-human guide; not comparable, not built."})
            continue

        inp_share = (inp - (reads if basis == "inverted_from_billed_cost" else 0)) * N_SAMPLES / tokens
        if basis == "inverted_from_billed_cost":
            cache_note = f"Cache reads implied by the billed cost are removed; the gross count is {gross_tokens / tokens:.2f}x this."
        elif basis == "no_cache_discount_billed":
            cache_note = "Billed cost lands on the gross rate, so no cache discount was taken."
        else:
            cache_note = "Billed cost sits above the gross rate in the harness's table, so input is counted gross."
        extra = m["note"].strip()
        notes = ("Human time is the contest window (4.07 h mean), not measured effort; AHC publishes none. "
                 "Published tokens cover the submitted sample only, so compute scales them by the harness's 15 "
                 f"samples, taking the discarded ones to match it. {cache_note} Input is {100 * inp_share:.0f}% of tokens. "
                 "The agent sees the scorer source and 50 local cases but no live leaderboard, and is re-scored on "
                 "150 private seeds." + (" " + extra if extra else ""))
        firsts_txt = f", 1st on {firsts} of 23" if firsts else ""
        perf_ev = (f"AtCoder performance, the contests' own Elo-like transform of final rank, averaged over the 23 "
                   f"short-format problems: {perf:.0f} against 1414.5, the unweighted mean of those 23 contests' own "
                   f"entrant means. Ratio {ratio:.2f} once the 55.3 last-place floor is subtracted. Mean rank "
                   f"{mean_rank:.0f} of {mean_field:.0f} entrants, {share_above:.1f}% of the field above it{firsts_txt}.")
        if close:
            perf_ev += f" Kept as below under the one-standard-error close-call rule (standard error {se:.3f})."
        rows.append({
            "point_id": f"agen-alebench-short-{m['slug']}", "task": TASK, "task_category": "coding",
            "task_description": TASK_DESC, "model_id": model_id, "compute_scope": "inference",
            "compute_flops": flops, "compute_flops_low": lo, "compute_flops_high": hi,
            "human_skill": "expert", "human_time_scope": "task_performance",
            "human_time": round(window, 1), "human_time_low": "", "human_time_high": "",
            "performance_vs_human": label,
            "comparison_issues": "different_inputs_or_tools; different_assessment",
            "compute_evidence": "derived_assumed_inputs", "human_time_evidence": "defined_duration",
            "performance_evidence": perf_ev, "human_time_statistic": "point_estimate",
            "human_time_subset": "not_applicable", "human_attempts": "not_applicable",
            "human_time_source": "research/ale-bench.md#human-time", "compute_method": "params_tokens",
            "compute_statistic": "mean", "compute_subset": "all", "ai_attempts": 23,
            "compute_source": f"research/ale-bench.md#agen-alebench-short-{m['slug']}; research/ale-bench/ale_bench_build.py; research/attention-correction.md",
            "tokens": tokens,
            "tokens_accounting": "input_cache_creation_output" if basis == "inverted_from_billed_cost" else "input_output",
            "source_dataset": "ALE-Bench leaderboard (AtCoder Heuristic Contests)",
            "source_record": (f"ALE-Bench leaderboard version {LEADERBOARD_VERSION}, configuration {cfg} "
                              f"({m['settings_short']}), model {model_id}, self-refine x1, C++20, judge 202301, the 23 "
                              "short-format problems of 40; per-problem records read by research/ale-bench/ale_bench_build.py; "
                              "performance: the same records against each contest's own entrant field"),
            "notes": notes, "ai_cost_usd": N_SAMPLES * cost, "ai_cost_basis": "list_price",
            "ai_cost_date": LEADERBOARD_VERSION, "human_cost_usd": "", "human_cost_basis": "not_available",
            "attention_context": ATTENTION_CONTEXT,
            "attention_ratio": (f"{ratio_att:.4g}" if ratio_att != "" else ""),
            "task_id": TASK_ID, "frontier": "", "input_type": "fixed", "input_bits": INPUT_BITS,
            "input_bits_low": "", "input_bits_high": "", "input_sensor_bits": "",
            "input_evidence": "counted_from_task_files", "human_visual_time": "",
        })

    with (out / "ale-bench-2026-12.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    with (out / "ale-bench-2026-12-held-back.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, list(held[0].keys()) if held else ["leaderboard_config"], lineterminator="\r\n")
        w.writeheader()
        w.writerows(held)
    (out / "ale-bench-2026-12-calculations.json").write_text(json.dumps(calcs, indent=1) + "\n")
    print(f"human mean {h_mean:.2f} floor {h_floor:.2f} window {window:.1f}s; {len(rows)} rows, {len(held)} held")
    for c in calcs:
        print(f"{c['leaderboard_config']:32s} {c['model_id']:28s} {c['label']:8s} r={c['ratio_to_human']:.3f} "
              f"in={c['input_short_mean']:.0f} out={c['output_short_mean']:.0f} reads={c['implied_cache_reads_per_call']:.0f} "
              f"{c['cache_basis']:26s} tok={c['tokens']:.4g} F={g(c['compute_flops']) if c['compute_flops'] != '' else '-'} "
              f"geo_ctx={c['one_shot_geometry_context']:.0f}")


if __name__ == "__main__":
    main()
