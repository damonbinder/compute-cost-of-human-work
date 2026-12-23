#!/usr/bin/env python3
"""Vals Time Horizon Index: KSP, board updated 2026-10-07 -- rows for the models
not already in the dataset, on the recipe of research/vals-ksp/vals-ksp.md.

Work unit: the first N missions of the ladder, N the model's completed rungs.
Human time: Vals's own conversion, transcribed below from the board bundle
_astro/timeHorizon.By88J3gp.js, at exactly N rungs (the faster, marathon-based
scenario, which is what the board plots).
Compute: the campaign's counted tokens, prorated to the day the model completed
rung N on the board's progress series (ksp-series-2026-10-07.json, transcribed
from the same bundle), at the registry's coefficient plus attention. Where the
board publishes the campaign's own token split it is used directly; where it
publishes only a dollar figure the dollar is inverted on same-model donor runs'
cache structure, as the earlier rows were.

Usage: compute_vals_ksp_2026_10.py --models dataset/models.csv \
          --candidate-models agent-work/candidates/vals-tbscience-2026-11-models.csv \
          --out agent-work/candidates/vals-ksp-2026-10.csv
Dependencies: Python 3.9+ standard library.
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "attention-correction"))
from architectures import family_for, shape_from_active  # noqa: E402

BOARD = "https://www.vals.ai/benchmarks/time_horizon_index"
NOTE = "research/vals-ksp-2026-10/vals-ksp-2026-10.md"
SOURCE = "Vals AI Time Horizon Index: KSP board"
UPDATED = "2026-10-07"
N_NEW, N_LOW, N_HIGH = 2783, 1976, 19088   # research/attention-correction.md; compute-range.md
CAP = 200000.0

# ---------------------------------------------------------- Vals's conversion
R = {"Mun": 120, "Minmus": 31, "Duna": 36, "Ike": 180, "Gilly": 113, "Dres": 100,
     "Eeloo": 190, "Moho": 418, "Vall": 68, "Bop": 388, "Pol": 53, "Laythe": 300,
     "Tylo": 111, "Eve": 315}
RET = {"Mun": 12, "Minmus": 13, "Gilly": 60, "Moho": 120, "Dres": 160, "Laythe": 95, "Eve": 60}
MARATHON_H = 50.3 + 58 / 3600            # 50:18:58
LANDING_PASS_H = sum(R.values()) / 60     # 40 h 23 min
FAST_H = MARATHON_H + LANDING_PASS_H      # 90 h 42 min
SLOW_H = 80 + LANDING_PASS_H              # 120 h 23 min
RUNGS = []
for body in R:
    t = R["Ike"] + R["Duna"] if body == "Duna" else R[body]
    RUNGS += [(body + " landing", t), (body + " landing and return", t + RET.get(body, 0))]
D5 = sum(m for _, m in RUNGS[:5])
REST = sum(m for _, m in RUNGS[5:])


def vals_hours(score):
    """Vals's p(): (faster, slower) hours at a score in percent."""
    r = score / (100 / 30)
    if abs(r - round(r)) <= 1e-4:
        r = round(r)
    r = min(r, 28)
    a = sum(m * max(0, min(1, r - e)) for e, (_, m) in enumerate(RUNGS))
    if r <= 5:
        return a / 60, a / 60
    o = (a - D5) / REST
    p = lambda tot: D5 / 60 + o * (tot - D5 / 60)  # noqa: E731
    return p(FAST_H), p(SLOW_H)


# ---------------------------------------------------------------- the board
# BenchmarkView payload, /_astro/benchmark_view_ksp_bench.C0WqKjUJ.json,
# updated 2026-10-07. Tokens: input (gross, incl. cache reads), cache_read,
# cache_write, output; None where the board publishes none.
NEW = [
    # series label, Vals key, model_id, accuracy, cost, input, cache_read, cache_write, output, setting
    ("Claude Opus 5.5", "anthropic/claude-opus-5-5", "claude-opus-5-5", 91.333, 921.761327,
     2996235143, 2956716165, 39508842, 6641667, "compute effort max, temperature 1, 128,000 max output tokens"),
    ("GPT-6 Astra", "openai/gpt-6-astra", "gpt-6-astra", 90.5, 4206.58511,
     None, None, None, None, "reasoning effort max, 128,000 max output tokens"),
    ("Claude Fable 5.1", "anthropic/claude-fable-5-1", "claude-fable-5-1", 63.333, 4655.011028,
     1154210745, 808050420, 346156269, 2520090, "compute effort max, temperature 1, 128,000 max output tokens"),
    ("Gemini 4 Argon", "google/gemini-4-argon", "gemini-4-argon", 52.5, 708.627391,
     None, None, None, None, "reasoning effort high, temperature 1, 262,144 max output tokens"),
    ("Gemini 3.8 Flash", "google/gemini-3.8-flash", "gemini-3-8-flash", 18.833, 543.140818,
     1788590251, 1600273736, 0, 2749998, "reasoning effort high, temperature 1, 65,536 max output tokens"),
    ("Kimi K3", "kimi/kimi-k3", "kimi-k3", 10.5, 216.426849,
     374582733, None, None, 1078246, "reasoning effort max, temperature 1, top_p 0.95, 262,144 max output tokens"),
]

# Prices Vals is billed, USD per million: fresh input, cache read, output. From
# the per-call cost records of the same operator's Terminal-Bench-Science runs,
# research/vals-tbscience-2026-11/billed-prices.csv (Argon's from its 31 per-task
# costs), which reproduce every call to rounding.
PRICES = {
    "gpt-6-astra": (10.0, 1.0, 50.0),
    "gemini-4-argon": (4.0, 0.2, 20.0),
    "kimi-k3": (3.0, 0.3, 15.0),
}

# Same-model donor runs for the cost-only cells: U (fresh input plus cache
# writes), C (cache reads), O (output).
DONORS = {
    "gpt-6-astra": [
        ("Artificial Analysis Terminal-Bench 2.1, gpt-6-astra max (research/terminal-bench.md)",
         2232529, 17081564, 1209817),
        ("Vals Terminal-Bench-Science, GPT-6 Astra max, Mini-SWE-agent (research/vals-tbscience-2026-11/board-overall.csv)",
         405026379 - 386366671, 386366671, 11095298),
    ],
    "gemini-4-argon": [
        ("Vals Terminal-Bench-Science, Gemini 4 Argon high, Mini-SWE-agent (research/vals-tbscience-2026-11/board-overall.csv)",
         2230737485 - 1635454933, 1635454933, 21755185),
    ],
}


SHORT = {"claude-opus-5-5": "opus55max", "gpt-6-astra": "gpt6astra",
         "claude-fable-5-1": "fable51max", "gemini-4-argon": "gem4argon",
         "gemini-3-8-flash": "gem38flash", "kimi-k3": "kimik3"}


def first_day(series, target):
    for p in series:
        if p["score"] >= target - 1e-3:
            return p["day"]
    raise ValueError("rung not reached")


def flops_at(model, n_active, P, ctx):
    if model["attention_basis"] == "estimated":
        L, W = shape_from_active(n_active, family_for(model["company"]))
    else:
        L, W = int(model["attention_layers"]), int(model["attention_width"])
    return 2 * n_active * P + 4 * L * W * ctx * P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--candidate-models", required=True)
    ap.add_argument("--points", required=True)
    ap.add_argument("--descriptions", default=str(HERE / "task-descriptions.csv"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    reg = {r["model_id"]: r for r in csv.DictReader(open(a.models, newline=""))}
    for r in csv.DictReader(open(a.candidate_models, newline="")):
        reg[r["model_id"]] = r
    pts = list(csv.DictReader(open(a.points, newline="")))
    header = list(pts[0].keys())
    desc = {int(r["rungs"]): r for r in csv.DictReader(open(a.descriptions, newline=""))}
    series = json.load(open(HERE / "ksp-series-2026-10-07.json"))

    print("Vals conversion check: 10%% -> %.4f h (board: 4h43m); 28 rungs -> %.4f / %.4f h"
          % (vals_hours(10)[0], *vals_hours(100 * 28 / 30)))
    rows, log = [], []
    for label, key, mid, acc, cost, I, C, W, O, setting in NEW:
        # the board rounds scores to three decimals (63.333 for 19 rungs), so
        # snap to a whole rung within 1e-3, as Vals's own conversion does at 1e-4
        r = acc / (100 / 30)
        n = int(round(r)) if abs(r - round(r)) <= 1e-3 else int(math.floor(r))
        fast, slow = vals_hours(n * 100 / 30)
        check = vals_hours(acc)
        day = first_day(series[label], n * 100 / 30)
        f = day / 5.0
        model = reg[mid]
        readings = []
        if I is not None and C is not None:
            B = I - C + O
            alpha = C / B
            basis = "measured"
            readings.append(("campaign's own token split", B, alpha))
        elif I is not None:
            # Kimi K3: gross input and output, no split. The split follows from
            # the recorded dollar at the billed rates: cost = p_in*N + p_c*(I-N) + p_o*O.
            p_in, p_c, p_o = PRICES[mid]
            N = (cost * 1e6 - p_c * I - p_o * O) / (p_in - p_c)
            C = I - N
            B = N + O
            alpha = C / B
            basis = "split_from_cost"
            readings.append(("gross tokens split at billed rates", B, alpha))
        else:
            p_in, p_c, p_o = PRICES[mid]
            for dl, U, Cd, Od in DONORS[mid]:
                Bd = U + Od
                al, u, be = Cd / Bd, U / Bd, Od / Bd
                P_eff = al * p_c + u * p_in + be * p_o
                readings.append((dl, cost * 1e6 / P_eff, al))
            basis = "cost_inverted"
        toks = [x[1] for x in readings]
        B_c = math.exp(sum(map(math.log, toks)) / len(toks))
        alpha_c = math.exp(sum(math.log(x[2]) for x in readings) / len(readings))
        P = B_c * f
        ctx = min(alpha_c * N_NEW, CAP, P / 2)
        ctx_lo = min(alpha_c * N_LOW, CAP, P / 2, ctx)
        ctx_hi = max(min(alpha_c * N_HIGH, CAP, P / 2), ctx)
        n_act = float(model["active_parameters"])
        L, Wd = int(model["attention_layers"]), int(model["attention_width"])
        ratio = 2 * L * Wd * ctx / n_act
        flops = float(model["flops_per_token"]) * P * (1 + ratio)
        lo = flops_at(model, float(model["active_parameters_low"] or n_act), P, ctx_lo)
        hi = flops_at(model, float(model["active_parameters_high"] or n_act), P, ctx_hi)
        # Named alternative for the two rows whose cache-read multiple is held
        # down by cache rewrites: the same model's mean cached prefix per call on
        # the same operator's Terminal-Bench-Science run (board cache reads over
        # 70 x avg_turns, research/vals-tbscience-2026-11/board-overall.csv).
        ALT = {"claude-fable-5-1": 1275387088 / (70 * 105.8),
               "gemini-4-argon": 1635454933 / (70 * 113.1)}
        alt = None
        if mid in ALT:
            ctx_alt = min(ALT[mid], CAP, P / 2)
            r_alt = 2 * L * Wd * ctx_alt / n_act
            alt = (ctx_alt, float(model["flops_per_token"]) * P * (1 + r_alt))
        hs = round(fast * 3600, 1)
        d = desc[n]
        pid = "game-ksp-ladder%d-%s" % (n, SHORT[mid])
        cost_note = ("The $%.2f recorded campaign cost" % cost)
        tok_note = {"measured": "the board's measured campaign token split (input less cache "
                                "reads, plus output) is prorated",
                    "split_from_cost": "the board's gross campaign tokens, split into cache "
                                       "reads and the rest at Kimi's billed 3.00/0.30/15.00, "
                                       "are prorated",
                    "cost_inverted": "the recorded campaign cost is prorated and inverted on "
                                     "same-model donor cache structure"}[basis]
        notes = ("%s to day %.4f of 5, where the board's progress series puts rung %d, so f = "
                 "%.5f. Proration assumes constant spend over effective run time, an upper bound "
                 "if spend grows with context. attention_context is the cache-read multiple %.3f x "
                 "2,783. Human time is Vals's own conversion at exactly %d rungs on its faster, "
                 "marathon-based reference; its slower survey-based reference gives %.0f s. "
                 "Under OpenCode, %s." % (tok_note[0].upper() + tok_note[1:], day, n, f, alpha_c,
                                          n, slow * 3600, setting))
        if mid == "gemini-4-argon":
            notes += (" Vals's recorded cost omits 108 successful requests and 22 failed or "
                      "unresolved attempts that returned no charge, so the dollar, and the "
                      "compute inverted from it, is a lower bound.")
        if basis == "cost_inverted":
            notes += " %s is a subtotal of requests that returned cost metadata." % cost_note
        rows.append({k: "" for k in header} | dict(
            point_id=pid, task=d["task"], task_category="games",
            task_description=d["task_description"], model_id=mid, compute_scope="inference",
            compute_flops=repr(flops), compute_flops_low=repr(lo), compute_flops_high=repr(hi),
            human_skill="expert", human_time_scope="task_performance", human_time=repr(hs),
            performance_vs_human="match",
            comparison_issues="different_task; different_inputs_or_tools; different_attempt_selection",
            compute_evidence="derived_assumed_inputs",
            human_time_evidence="source_estimate",
            performance_evidence=("Rungs 1 to %d of the 30-rung ladder complete, scored by the "
                                  "referee from signed telemetry; board score %.3f%%. The human "
                                  "side is Vals's per-rung reference for exactly those missions, "
                                  "so both sides complete the stated work." % (n, acc))
            if n > 1 else ("Rung 1 of the 30-rung ladder complete, scored by the referee from "
                           "signed telemetry; board score %.3f%%." % acc),
            human_time_statistic="point_estimate", human_time_subset="successful",
            human_attempts="1",
            human_time_source="%s; %s#human-time" % (BOARD, NOTE),
            compute_method="params_tokens", compute_statistic="total", compute_subset="all",
            ai_attempts="1",
            compute_source="%s; %s#%s; research/attention-correction.md" % (BOARD, NOTE, pid),
            tokens=repr(P), tokens_accounting="input_cache_creation_output",
            source_dataset=SOURCE,
            source_record=("%s, ksp_bench v1, board updated %s, model %s (%s) at %s under "
                           "OpenCode, one full_ladder campaign on a 120-hour clock; accuracy, "
                           "recorded cost and token totals from the board's BenchmarkView payload "
                           "and the rung-completion day from its progress series; performance: "
                           "the same board's accuracy field" % (BOARD, UPDATED, key, label, setting)),
            notes=notes, ai_cost_basis="not_available", human_cost_basis="not_available",
            attention_context=repr(ctx), attention_ratio=repr(round(ratio, 4)),
            task_id=d["task_id"], frontier=""))
        log.append(dict(point_id=pid, rungs=n, day=day, f=f, basis=basis,
                        readings=[(x[0], round(x[1]), round(x[2], 3)) for x in readings],
                        campaign_tokens=B_c, prorated_tokens=P, alpha=alpha_c, ctx=ctx,
                        ratio=ratio, flops=flops, low=lo, high=hi, human_s=hs,
                        human_slow_s=slow * 3600, vals_hours_at_score=check,
                        alt_context=alt[0] if alt else None, alt_flops=alt[1] if alt else None,
                        flops_per_human_s=flops / hs))
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    for x in log:
        print(json.dumps(x))


if __name__ == "__main__":
    main()
