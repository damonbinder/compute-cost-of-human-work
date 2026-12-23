#!/usr/bin/env python3
"""Koethe conjecture disproof by a pre-release GPT-6 Astra (Epoch AI, September 2026):
measured-token compute and research-mathematics human time for reas-koethe-astra.

Every number in research/ai-mathematics-2026-autumn.md comes out of this script. It
reads nothing: every input is a named constant below with its source in the comment
above it. Standard library only, Python 3.9+.

    python3 compute_koethe_astra.py --out /path/to/calculations.json

The recipe is the FrontierMath Erdos rows' (research/frontiermath-erdos/
compute_frontiermath_erdos.py), which priced the same model in the same harness from
the same kind of README token table, and the human side is the standing
research-mathematics calibration (research/math-human-time/math-human-time.md).
As a check, the script reproduces the published reas-erdos548-astra compute values
from that row's own counters before computing the new row.
"""
import argparse
import json

# ---------------------------------------------------------------- AI side
# OpenAI list prices for gpt-6-astra, USD per million tokens, as OpenAI provided them
# on 2026-09-03 and as https://github.com/tadamcz/koethe README "Cost and time"
# restates them: input / output / cache read / cache write.
P_INPUT, P_OUTPUT, P_CACHE_READ, P_CACHE_WRITE = 10.00, 50.00, 1.00, 12.50

# The attempt's counters, https://github.com/tadamcz/koethe README "Cost and time"
# (commit 2463511, 2026-09-17), in millions as published: "0.19 million input,
# 4.2 million output, 64 million cache-read and 12.4 million cache-write tokens,
# which cost $432". Working time 26.1 hours. One attempt, the statement's only one
# in run wikipedia-vega-1000usd.
INPUT_M, OUTPUT_M, CACHE_READ_M, CACHE_WRITE_M = 0.19, 4.2, 64.0, 12.4
REPORTED_USD = 432.0
WORKING_HOURS = 26.1

# gpt-6-astra, copied from dataset/models.csv (not edited here).
ACTIVE, ACTIVE_LOW, ACTIVE_HIGH = 3.0e11, 1.0e11, 6.0e11
ATT_LAYERS, ATT_WIDTH = 75, 14720
OPENAI_LAYER_SHARE = 0.65  # research/attention-correction.md#model-architectures

# research/attention-correction.md#cache-implied-context and COLUMNS.md: mean attended
# context = alpha * n, alpha the run's own cache-read multiple, n new tokens per call;
# p10 and p90 over the sixteen official Terminal-Bench 2.1 submissions for the range.
N_NEW_CENTRAL, N_NEW_P10, N_NEW_P90 = 2800.0, 1976.0, 19088.0
CONTEXT_CAP = 200000.0

# Check case: reas-erdos548-astra's counters (github.com/tadamcz/erdos548 README) and
# its values in dataset/points.csv.
CHECK_548 = dict(inp=0.19, out=2.1, cread=113.0, cwrite=11.5,
                 flops=9.6712224e18, low=3.23358557696e18, high=3.160036312064e19)

# ---------------------------------------------------------------- human side
# research/math-human-time/math-human-time.md, Table 1 class rates (hours per written
# page: class minimum, median, maximum) and Table 2 formalization rate (formal lines
# per active hour: fast, median, slow), and the research-paper page ratio.
HOURS_PER_PAGE = {"short": (4.1, 8.0, 42.0),
                  "medium": (1.1, 8.3, 20.0),
                  "large": (18.8, 56.6, 196.5)}
LINES_PER_ACTIVE_HOUR = (15.0, 12.6, 5.4)
LINES_PER_PAPER_PAGE = 417.2
# Donor records behind a row resting on both tables: 30 solves + 8 formalizations,
# as on reas-erdos{1,74,126,571}-astra.
DONOR_RECORDS = 38

# Written mathematics. Adamczewski, Boehmler and Marczinzik, arXiv:2609.07996v1
# (7 Sep 2026), 21 pages by pdfinfo. Sections 1-5, the counterexample, occupy pages
# 1-18 (Section 5 ends on page 18); Section 6, Rowen's 1989 question, is pages 19-20;
# the contribution statement and references fill the rest. Section 6 answers a
# question the AI was never set and is excluded.
PAPER_PAGES_TOTAL = 21
PAPER_PAGES_KOETHE = 18

# Lean artifact. Koethe/Resolutions/Koethe.lean in github.com/tadamcz/koethe at
# commit 2463511, wc -l, the model's final Spec.lean with only the mechanical edits
# the README lists.
LEAN_LINES = 3252

# Write-up record, reported as a scenario and not used in the central:
# Boehmler and Marczinzik wrote the paper from the AI construction. Start: the
# repository was packaged 2026-09-03 22:49 UTC (first commit cee2387); the paper is
# dated 5 September and v1 was submitted 2026-09-07 21:31 UTC. 4 calendar days,
# 2 people, fraction 0.50 (math-human-time.md ladder, intensive collaborative burst
# out of term; the German winter semester starts in October), x 1.2 cold start as on
# reas-erdos548-astra.
WRITEUP = dict(people=2, days=4.0, fraction=0.50, cold_start=1.2)
HOURS_PER_WORKING_DAY = 8.0


def shape_from_active(active):
    """research/attention-correction/architectures.py, OpenAI family."""
    dense = max(8, int(round((active / 196608.0) ** (1.0 / 3.0))))
    return max(1, int(round(dense * OPENAI_LAYER_SHARE))), 128 * dense


def flops_for(inp, out, cread, cwrite):
    counted = (inp + out + cwrite) * 1e6
    alpha = cread * 1e6 / counted

    def endpoint(active, n_new):
        layers, width = shape_from_active(active)
        ctx = min(alpha * n_new, counted / 2.0, CONTEXT_CAP)
        return 2.0 * active * counted + 4.0 * layers * width * ctx * counted, ctx

    ctx = min(alpha * N_NEW_CENTRAL, counted / 2.0, CONTEXT_CAP)
    ratio = 2.0 * ATT_LAYERS * ATT_WIDTH * ctx / ACTIVE
    flops = 2.0 * ACTIVE * counted * (1.0 + ratio)
    low, ctx_low = endpoint(ACTIVE_LOW, N_NEW_P10)
    high, ctx_high = endpoint(ACTIVE_HIGH, N_NEW_P90)
    return dict(counted_tokens=counted, alpha=alpha, attention_context=ctx,
                attention_ratio=ratio, compute_flops=flops,
                compute_flops_low=low, compute_flops_high=high,
                context_low=ctx_low, context_high=ctx_high,
                parameter_only=2.0 * ACTIVE * counted,
                cache_reads_as_weights_pass=2.0 * ACTIVE * (counted + cread * 1e6)
                * (1.0 + ratio),
                output_only_floor=2.0 * ACTIVE * out * 1e6)


def size_class(pages):
    return "short" if pages <= 12 else ("medium" if pages <= 60 else "large")


def human(pages):
    cls = size_class(pages)
    hp_lo, hp, hp_hi = HOURS_PER_PAGE[cls]
    lf, lc, ls = LINES_PER_ACTIVE_HOUR
    solve = pages * hp
    lean = LEAN_LINES / lc
    return dict(pages=pages, size_class=cls,
                solve_hours=solve, lean_hours=lean, hours=solve + lean,
                hours_low=pages * hp_lo + LEAN_LINES / lf,
                hours_high=pages * hp_hi + LEAN_LINES / ls,
                lean_hours_fast=LEAN_LINES / lf, lean_hours_slow=LEAN_LINES / ls)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    chk = flops_for(CHECK_548["inp"], CHECK_548["out"], CHECK_548["cread"],
                    CHECK_548["cwrite"])
    for k in ("flops", "low", "high"):
        mine = chk[{"flops": "compute_flops", "low": "compute_flops_low",
                    "high": "compute_flops_high"}[k]]
        if abs(mine / CHECK_548[k] - 1) > 1e-9:
            raise SystemExit("recipe does not reproduce reas-erdos548-astra %s: %r vs %r"
                             % (k, mine, CHECK_548[k]))

    c = flops_for(INPUT_M, OUTPUT_M, CACHE_READ_M, CACHE_WRITE_M)
    priced = (INPUT_M * P_INPUT + OUTPUT_M * P_OUTPUT + CACHE_READ_M * P_CACHE_READ
              + CACHE_WRITE_M * P_CACHE_WRITE)
    c.update(priced_usd=priced, reported_usd=REPORTED_USD,
             priced_over_reported=priced / REPORTED_USD, working_hours=WORKING_HOURS)
    for a, name in ((ACTIVE_LOW, "astra_100B"), (ACTIVE_HIGH, "astra_600B")):
        layers, width = shape_from_active(a)
        ctx = c["attention_context"]
        c[name + "_central_context"] = 2.0 * a * c["counted_tokens"] + \
            4.0 * layers * width * ctx * c["counted_tokens"]

    central = human(PAPER_PAGES_KOETHE)
    scen_full_paper = human(PAPER_PAGES_TOTAL)
    scen_lean_pages = human(LEAN_LINES / LINES_PER_PAPER_PAGE)
    w = WRITEUP
    writeup_hours = w["people"] * w["days"] * HOURS_PER_WORKING_DAY * w["fraction"]
    writeup_solve = writeup_hours * w["cold_start"]
    scen_writeup = dict(writeup_hours=writeup_hours, solve_hours=writeup_solve,
                        hours=writeup_solve + central["lean_hours"],
                        elapsed_bound=w["people"] * w["days"] * HOURS_PER_WORKING_DAY)

    out = dict(
        check_reas_erdos548_astra=dict(reproduced=True, **{k: chk[k] for k in (
            "compute_flops", "compute_flops_low", "compute_flops_high")}),
        compute=c,
        human_central=dict(human_seconds=central["hours"] * 3600.0,
                           human_seconds_low=central["hours_low"] * 3600.0,
                           human_seconds_high=central["hours_high"] * 3600.0,
                           human_attempts=DONOR_RECORDS, **central),
        human_scenarios=dict(full_21_pages=scen_full_paper,
                             pages_from_lean_at_417=scen_lean_pages,
                             writeup_record_as_solve=scen_writeup),
        flops_per_human_second=c["compute_flops"] / (central["hours"] * 3600.0),
        lines_per_paper_page_observed=LEAN_LINES / PAPER_PAGES_KOETHE,
    )
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
