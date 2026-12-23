#!/usr/bin/env python3
"""Candidate GDPval collection rows from the Artificial Analysis GDPval-AA v2.1 board.

One row per model: the 220-task gold set at its published mean expert time (Appendix Table 5,
9.49 h) against that model's per-task compute, built exactly as work-gdpval-collection-opus5 in
dataset/research/gdpval/gdpval.md: (input - cache reads + answer + reasoning) / 220 plus a
10,000-position helper allowance, at the model's coefficient, plus the attention term at the
GDPval per-source context of research/attention-correction.md.

The board's per-model records are the `initialModels` array of the page's server-rendered payload,
saved as JSON. `evalCacheTokens` gives AA's cache split; for claude-opus-5 it equals the
cacheableInput x cacheHitRate construction of the existing row to the token, which is the check
that the published split is the same quantity.

Usage:
    python3 gdpval_aa_build.py --records aa-gdpval-aa-initialModels.json --map gdpval-aa-model-map.csv \
        --models <dataset/models.csv> --architectures <dataset/research/attention-correction> --out <dir>
Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

N_TASKS = 220
HELPER = 10000.0
CTX_SOURCE = 108500.0     # GDPval per-source mean attended context
CAP = 200000.0
# The v2.1 board is anchored to DeepSeek V4.1 Flash (max) at 1600 and lists no human entry.
# Holding each model rated on both boards at its v2 distance from the expert (anchored at 1000
# on v2) places the expert at about 916 to 1000 on v2.1 (GPT-5 high moved -84, DeepSeek V4.1
# Flash max -32, Claude Opus 5 max 0).
EXPERT_V21_LOW = 916.0
HUMAN_TIME = 34164
FETCHED = "2026-12-22"
TASK_DESC = ("Produce a professional deliverable — a document, spreadsheet, slide deck, diagram or media "
             "file — from a written brief and its reference files, drawn from 44 occupations across nine sectors.")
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


def main() -> None:
    ap = argparse.ArgumentParser()
    for a in ("--records", "--map", "--models", "--architectures", "--out"):
        ap.add_argument(a, required=True, type=Path)
    args = ap.parse_args()
    sys.path.insert(0, str(args.architectures))
    from architectures import family_for, shape_from_active  # noqa: E402

    recs = {m["slug"]: m for m in json.loads(args.records.read_text())}
    with args.map.open(newline="") as fh:
        mapping = list(csv.DictReader(fh))
    with args.models.open(newline="") as fh:
        registry = {r["model_id"]: r for r in csv.DictReader(fh)}

    rows, held, calcs = [], [], []
    for mp in mapping:
        m = recs[mp["aa_slug"]]
        eff = m["effort"]["slug"] if isinstance(m["effort"], dict) else ""
        tc = m["tokenCounts"] if isinstance(m["tokenCounts"], dict) else None
        ec = m["evalCacheTokens"] if isinstance(m["evalCacheTokens"], dict) else None
        cost = m["evalCost"]["total"] / N_TASKS if isinstance(m["evalCost"], dict) else None
        elo, lo95, hi95 = m["score"], m["lower95ci"], m["upper95ci"]
        turns = m["averageTurnsPerTask"]
        model_id = mp["model_id"]
        base = {"aa_slug": mp["aa_slug"], "name": m["name"], "effort": eff, "model_id": model_id,
                "elo": elo, "lower95ci": lo95, "upper95ci": hi95, "turns": turns}
        if tc is None or ec is None:
            held.append({**base, "reason": "The board publishes token totals but no cache split (evalCacheTokens) for this "
                                           "record, so cache reads cannot be removed on the existing row's construction; "
                                           f"gross input is {tc['inputTokens'] / N_TASKS:,.0f} positions per task." if tc else
                                           "No token counts published."})
            continue
        if not cost and ec["cacheRead"] == 0:
            held.append({**base, "reason": "The board prices this record at zero and its cache split assigns every input "
                                           "token to cache writes, a placeholder rather than a split, so cache reads cannot "
                                           "be removed on the existing row's construction; gross input is "
                                           f"{tc['inputTokens'] / N_TASKS:,.0f} positions per task."})
            continue
        inp, out = tc["inputTokens"], tc["outputTokens"]
        assert out == tc["answerTokens"] + tc["reasoningTokens"]
        reads = ec["cacheRead"]
        assert abs(ec["nonCacheInput"] + ec["cacheRead"] + ec["cacheWrite"] - inp) < 1.0, mp["aa_slug"]
        counted = (inp - reads + out) / N_TASKS
        tokens = counted + HELPER
        ctx_row = min(inp / N_TASKS / turns, CAP)
        p_win = 1 / (1 + 10 ** (-(elo - 1000) / 400))
        # v2.1 has no human entry; the expert sits at about 916 to 1000 by transfer from v2.
        p_win_hi = 1 / (1 + 10 ** (-(elo - EXPERT_V21_LOW) / 400))
        flops = lo = hi = ratio = flops_rowctx = ""
        reg = registry.get(model_id)
        if reg and reg["active_parameters"] not in ("", "not_applicable"):
            P, L, W = float(reg["active_parameters"]), float(reg["attention_layers"]), float(reg["attention_width"])
            f = lambda p, l, w, c=CTX_SOURCE: tokens * (2 * p + 4 * l * w * c)  # noqa: E731
            flops, flops_rowctx = f(P, L, W), f(P, L, W, ctx_row)
            ratio = f"{2 * L * W * CTX_SOURCE / P:.4g}"
            if reg["active_parameters_basis"] == "estimated" and reg["active_parameters_low"]:
                ends = []
                for px in (float(reg["active_parameters_low"]), float(reg["active_parameters_high"])):
                    lx, wx = (shape_from_active(px, family_for(reg["company"])) if reg["attention_basis"] == "estimated"
                              else (L, W))
                    ends.append(f(px, lx, wx))
                lo, hi = ends
        calcs.append({**base, "input_total": inp, "output_total": out, "cache_read_total": reads,
                      "cache_write_total": ec["cacheWrite"], "counted_per_task": counted, "tokens": tokens,
                      "cost_per_task": cost, "win_prob_vs_expert": p_win, "ctx_source": CTX_SOURCE,
                      "ctx_row_turns": ctx_row, "compute_flops": flops, "compute_flops_low": lo,
                      "compute_flops_high": hi, "compute_flops_at_row_turn_context": flops_rowctx})
        slug = mp["point_slug"]
        rows.append({
            "point_id": f"work-gdpval-collection-{slug}", "task": "GDPval gold set, average task",
            "task_category": "research_analysis", "task_description": TASK_DESC, "model_id": model_id,
            "compute_scope": "inference", "compute_flops": flops, "compute_flops_low": lo, "compute_flops_high": hi,
            "human_skill": "expert", "human_time_scope": "task_performance", "human_time": HUMAN_TIME,
            "human_time_low": "", "human_time_high": "", "performance_vs_human": "above",
            "comparison_issues": "different_assessment", "compute_evidence": "derived_assumed_inputs",
            "human_time_evidence": "source_estimate",
            "performance_evidence": (f"An AI panel rated {m['name']} at {elo:.0f} Elo (95% interval {lo95:.0f} to {hi95:.0f}) "
                                     "over the same 220 tasks on GDPval-AA v2.1, under anonymized pairwise comparison with "
                                     "Bradley-Terry scoring and half-credit ties. v2.1 is anchored to DeepSeek V4.1 Flash "
                                     "(max) at 1600 and lists no human entry; carried over from v2, which anchored the "
                                     "expert deliverables at 1000, through the models rated on both boards, the expert sits "
                                     f"at about 916 to 1000, an expected {100 * p_win:.0f}% to {100 * p_win_hi:.0f}% "
                                     "preference over the expert deliverable. No human expert "
                                     "grading of these deliverables exists. Human target: the expert deliverable."),
            "human_time_statistic": "mean", "human_time_subset": "all", "human_attempts": 220,
            "human_time_source": "https://arxiv.org/html/2510.04374v1; Appendix A Table 5; research/gdpval/gdpval.md#human-time",
            "compute_method": "params_tokens", "compute_statistic": "total_per_completed_sample",
            "compute_subset": "all", "ai_attempts": 220,
            "compute_source": (f"research/gdpval/gdpval.md#work-gdpval-collection-{slug}; "
                               "https://artificialanalysis.ai/methodology/intelligence-benchmarking; research/attention-correction.md"),
            "tokens": tokens, "tokens_accounting": "input_cache_creation_output",
            "source_dataset": "GDPval / GDPval-AA v2.1",
            "source_record": (f"https://huggingface.co/datasets/openai/gdpval; the 220 gold tasks; "
                              f"research/gdpval/gdpval.md#work-gdpval-collection-{slug}; performance: "
                              f"https://artificialanalysis.ai/evaluations/gdpval-aa; slug={mp['aa_slug']}"
                              + (f", effort {eff}" if eff else "") + "; GDPval-AA v2.1 judging and Bradley-Terry scoring"),
            "notes": ("A collection row: both numbers are averages over the same 220 gold tasks, and the source publishes "
                      "neither a per-task time nor a per-task token count, so the collection gets one row and its tasks "
                      "get none. Human time is Appendix Table 5's 9.49 h gold-set mean; section A.2.1 gives 404 min for "
                      "the same quantity and the paper does not reconcile the two. Compute divides Artificial Analysis's "
                      "token totals by the 220 tasks and excludes the cache reads AA's own split assigns, which AA builds "
                      "from its live typical-model cache rate rather than this run's logs, and adds 10,000 assumed helper "
                      f"positions. Cache reads are {100 * reads / inp:.1f}% of input. The expert's v2.1 position is carried "
                      "over from v2, so the label is a transfer, on a grading protocol the expert graders never ran."
                      + (" " + mp["note"] if mp["note"] else "")),
            "ai_cost_usd": cost, "ai_cost_basis": "list_price", "ai_cost_date": FETCHED,
            "human_cost_usd": "", "human_cost_basis": "not_available",
            "attention_context": CTX_SOURCE, "attention_ratio": ratio,
            "task_id": "gdpval-gold-set-average-task", "frontier": "",
            "input_type": "", "input_bits": "", "input_bits_low": "", "input_bits_high": "",
            "input_sensor_bits": "", "input_evidence": "", "human_visual_time": "",
        })

    out = args.out
    with (out / "gdpval-aa-2026-12.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    with (out / "gdpval-aa-2026-12-held-back.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, list(held[0].keys()), lineterminator="\r\n")
        w.writeheader()
        w.writerows(held)
    (out / "gdpval-aa-2026-12-calculations.json").write_text(json.dumps(calcs, indent=1) + "\n")
    print(f"{len(rows)} rows, {len(held)} held")
    for c in calcs:
        F = f"{c['compute_flops']:.3g}" if c["compute_flops"] != "" else "-"
        print(f"{c['aa_slug']:26s} {c['model_id']:40s} elo={c['elo']:.0f} p={c['win_prob_vs_expert']:.2f} "
              f"tok/task={c['tokens']:.4g} reads={100 * c['cache_read_total'] / c['input_total']:.1f}% "
              f"ctx_row={c['ctx_row_turns']:.0f} F={F} cost={c['cost_per_task']:.3f}")


if __name__ == "__main__":
    main()
