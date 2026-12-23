#!/usr/bin/env python3
"""Arithmetic for the six rows of research/ai-mathematics-2026-winter.md.

Every input is a named constant with its source beside it; the script reads no
file. It prints one JSON document and, with --out, writes the same document to
that path. It writes nothing else.

    python3 compute_ai_mathematics_2026_winter.py --out NEW_OUTPUT.json

Compute recipe (research/attention-correction.md): FLOPs = processed positions
x (2 x active parameters + 4 x attention layers x attention width x mean
attended context). Where the attention shape is estimated it follows the
dense-transformer rule L_dense = round((N / 196608)^(1/3)), width = 128 x
L_dense, layers = round(share x L_dense), with the family share (OpenAI 0.65,
Anthropic 0.70). Ranges follow research/compute-range/compute-range.md.

Human recipe (research/math-human-time/math-human-time.md): pages x the size
class's median hours per page, range from the class's minimum and maximum,
unless the method's neighbour check overrides the rate (the Euler row).

Before computing anything the script reproduces the dataset's
reas-zeta-zeros-anthropic-internal compute (9.6613473088e19) and exits with an
error if it does not.

Dependencies: Python 3.8+ standard library only.
"""

import argparse
import json
import sys

SHARE = {"OpenAI": 0.65, "Anthropic": 0.70}   # attention-correction.md#model-architectures
N_LOW, N_CENTRAL, N_HIGH = 1976.0, 2800.0, 19088.0   # compute-range.md, new tokens per call
CAP = 200000.0                                   # attended-context cap


def shape(active, company):
    dense = max(8, int(round((active / 196608.0) ** (1.0 / 3.0))))
    return max(1, int(round(dense * SHARE[company]))), 128 * dense


def flops(tokens, active, company, context):
    layers, width = shape(active, company)
    weights = 2.0 * active * tokens
    attention = 4.0 * layers * width * context * tokens
    return {"tokens": tokens, "active": active, "layers": layers, "width": width,
            "context": context, "weights_flops": weights, "attention_flops": attention,
            "compute_flops": weights + attention,
            "attention_ratio": 2.0 * layers * width * context / active}


# ------------------------------------------------------------------ models
# dataset/models.csv records (active central, low, high, company)
ANTHROPIC_INTERNAL = (1.5e11, 5.5e10, 4.0e11, "Anthropic")   # anthropic-internal-research-{eth,3sum}-2026-10, the zeta record's prior
OPENAI_NS_INTERNAL = (3.0e11, 1.0e11, 8.0e11, "OpenAI")      # openai-ns-2026-09-internal
GPT56_SOL = (1.5e11, 6.0e10, 4.0e11, "OpenAI")               # gpt-5-6-sol

# -------------------------------------------------- reproduction check
zeta = flops(3.1e7 * 5.21, 1.5e11, "Anthropic", 1.0e5)["compute_flops"]
if abs(zeta / 9.6613473088e19 - 1.0) > 1e-9:
    sys.exit("does not reproduce reas-zeta-zeros-anthropic-internal: %r" % zeta)

out = {"check_zeta_compute_flops": zeta, "rows": {}}

# ============================================== Anthropic output-token rows
K_ANTHROPIC = 5.21          # 1 + r, r = 4.21 appended per output token (flt-anthropic.md#compute)
CTX_CLAUDE_CODE = 1.0e5     # zeta-zeros-anthropic.md, Claude Code agent session


def anthropic_row(output_tokens):
    a, lo, hi, co = ANTHROPIC_INTERNAL
    tok = K_ANTHROPIC * output_tokens
    c = flops(tok, a, co, CTX_CLAUDE_CODE)
    # parameter band only; the context is a same-harness transfer, not cache-implied
    c["compute_flops_low"] = flops(tok, lo, co, CTX_CLAUDE_CODE)["compute_flops"]
    c["compute_flops_high"] = flops(tok, hi, co, CTX_CLAUDE_CODE)["compute_flops"]
    c["output_tokens"] = output_tokens
    c["scenarios"] = {
        "output_only_floor": flops(output_tokens, a, co, CTX_CLAUDE_CODE)["compute_flops"],
        "k3": flops(3.0 * output_tokens, a, co, CTX_CLAUDE_CODE)["compute_flops"],
        "k10": flops(10.0 * output_tokens, a, co, CTX_CLAUDE_CODE)["compute_flops"],
    }
    return c


# ================================================ running-time transfers
# Same-model donor: agen-tbench21-gpt56sol-codex (research/terminal-bench.md)
SOL_CODEX_TRIALS = 445
SOL_CODEX_MEAN_S = 431.0
SOL_CODEX_UNCACHED = 25266704
SOL_CODEX_CACHED = 540552541
SOL_CODEX_OUTPUT = 5935747
sol_hours = SOL_CODEX_TRIALS * SOL_CODEX_MEAN_S / 3600.0
sol_counted = SOL_CODEX_UNCACHED + SOL_CODEX_OUTPUT
SOL_COUNTED_PER_H = sol_counted / sol_hours
SOL_OUTPUT_PER_H = SOL_CODEX_OUTPUT / sol_hours
SOL_ALPHA = SOL_CODEX_CACHED / sol_counted

# Epoch GPT-6 Astra attempts with counters and working hours
# (frontiermath-erdos.md#compute, ai-mathematics-2026-autumn.md#compute):
# (label, working h, input M, output M, cache read M, cache write M)
EPOCH = [("erdos1-a", 27.1, 0.05, 3.3, 74, 13.4), ("erdos1-b", 84.0, 0.41, 8.6, 410, 43.4),
         ("erdos74-a", 14.5, 0.04, 1.7, 44, 7.2), ("erdos74-b", 5.0, 0.02, 0.3, 16, 1.1),
         ("erdos74-c", 5.8, 0.04, 0.7, 18, 2.4), ("erdos74-d", 8.2, 0.06, 1.1, 30, 5.2),
         ("erdos74-e", 11.5, 0.03, 1.5, 34, 6.1), ("erdos74-f", 18.5, 0.05, 2.0, 65, 8.5),
         ("erdos126-a", 15.8, 0.06, 1.8, 53, 8.3), ("erdos126-b", 8.4, 0.02, 0.9, 38, 5.5),
         ("erdos126-c", 9.5, 0.03, 1.3, 40, 7.0), ("erdos126-d", 17.0, 0.02, 1.7, 77, 7.1),
         ("erdos548", 20.5, 0.19, 2.1, 113, 11.5), ("erdos571", 41.3, 0.35, 3.3, 222, 18.1),
         ("koethe", 26.1, 0.19, 4.2, 64, 12.4)]
ep_h = sum(r[1] for r in EPOCH)
ep_counted = sum(r[2] + r[3] + r[5] for r in EPOCH) * 1e6
ep_out = sum(r[3] for r in EPOCH) * 1e6
ep_rates = sorted((r[2] + r[3] + r[5]) * 1e6 / r[1] for r in EPOCH)
ep_out_rates = sorted(r[3] * 1e6 / r[1] for r in EPOCH)

# Navier-Stokes run (navier-stokes-openai.md): 130e9 output, k = 2.7187, 10,000 agents x 88 h
NS_AGENT_H = 1.0e4 * 88.0
NS_TOKENS = 353425925925.9259
NS_COUNTED_PER_AGENT_H = NS_TOKENS / NS_AGENT_H
NS_OUTPUT_PER_AGENT_H = 130e9 / NS_AGENT_H
NS_CONTEXT = 247500.0

out["transfer_rates"] = {
    "sol_codex": {"hours": sol_hours, "counted_tokens": sol_counted,
                  "counted_per_hour": SOL_COUNTED_PER_H, "output_per_hour": SOL_OUTPUT_PER_H,
                  "cache_alpha": SOL_ALPHA},
    "epoch_astra": {"hours": ep_h, "pooled_counted_per_hour": ep_counted / ep_h,
                    "pooled_output_per_hour": ep_out / ep_h,
                    "counted_per_hour_min": ep_rates[0], "counted_per_hour_max": ep_rates[-1],
                    "output_per_hour_min": ep_out_rates[0], "output_per_hour_max": ep_out_rates[-1]},
    "navier_stokes": {"counted_per_agent_hour": NS_COUNTED_PER_AGENT_H,
                      "output_per_agent_hour": NS_OUTPUT_PER_AGENT_H, "context": NS_CONTEXT},
}


def sol_row(agent_hours, alt_agent_hours=None, measured_tokens=0.0):
    a, lo, hi, co = GPT56_SOL
    tok = measured_tokens + agent_hours * SOL_COUNTED_PER_H
    bound = min(CAP, tok / 2.0)
    ctx = min(SOL_ALPHA * N_CENTRAL, bound)
    c = flops(tok, a, co, ctx)
    c["agent_hours_at_donor_rate"] = agent_hours
    c["measured_tokens"] = measured_tokens
    c["context_low"] = min(SOL_ALPHA * N_LOW, bound)
    c["context_high"] = min(SOL_ALPHA * N_HIGH, bound)
    c["compute_flops_low"] = flops(tok, lo, co, c["context_low"])["compute_flops"]
    c["compute_flops_high"] = flops(tok, hi, co, c["context_high"])["compute_flops"]
    sc = {}
    for name, rate in [("epoch_pooled_rate", ep_counted / ep_h),
                       ("epoch_min_rate", ep_rates[0]), ("epoch_max_rate", ep_rates[-1]),
                       ("navier_stokes_rate", NS_COUNTED_PER_AGENT_H)]:
        t = measured_tokens + agent_hours * rate
        sc[name] = flops(t, a, co, min(SOL_ALPHA * N_CENTRAL, CAP, t / 2.0))["compute_flops"]
    if alt_agent_hours is not None:
        t = alt_agent_hours * SOL_COUNTED_PER_H
        sc["alt_agent_hours"] = {"agent_hours": alt_agent_hours,
                                 "compute_flops": flops(t, a, co, min(SOL_ALPHA * N_CENTRAL, CAP, t / 2.0))["compute_flops"]}
    c["scenarios"] = sc
    return c


def ns_model_row(agent_hours):
    # The Navier-Stokes context, 247,500, is held at the 200,000 cap: the cap binds a
    # transferred context; only a single published reasoning dialog is exempt.
    a, lo, hi, co = OPENAI_NS_INTERNAL
    tok = agent_hours * NS_COUNTED_PER_AGENT_H
    ctx = min(NS_CONTEXT, CAP)
    c = flops(tok, a, co, ctx)
    c["agent_hours"] = agent_hours
    c["compute_flops_low"] = flops(tok, lo, co, ctx)["compute_flops"]
    c["compute_flops_high"] = flops(tok, hi, co, ctx)["compute_flops"]
    c["scenarios"] = {
        "context_uncapped_247500": flops(tok, a, co, NS_CONTEXT)["compute_flops"],
        "epoch_pooled_rate": flops(agent_hours * ep_counted / ep_h, a, co, ctx)["compute_flops"],
        "sol_codex_rate": flops(agent_hours * SOL_COUNTED_PER_H, a, co, ctx)["compute_flops"],
        "output_only_floor": flops(agent_hours * NS_OUTPUT_PER_AGENT_H, a, co, ctx)["compute_flops"],
    }
    return c


# ------------------------------------------------------------------ human
RATE = {"short": (8.0, 4.1, 42.0), "medium": (8.3, 1.1, 20.0), "large": (56.6, 18.8, 196.5)}


def human(pages, cls):
    r, lo, hi = RATE[cls]
    return {"pages": pages, "class": cls, "hours": pages * r,
            "hours_low": pages * lo, "hours_high": pages * hi,
            "seconds": pages * r * 3600, "seconds_low": pages * lo * 3600,
            "seconds_high": pages * hi * 3600}


rows = out["rows"]

# 1. ETH: 14M output tokens (paper p. 2, Provenance); pages 1-22 of the 49-page paper
rows["reas-eth-anthropic-internal"] = {
    "compute": anthropic_row(14.0e6),
    "human": human(22, "medium"),
    "human_scenarios": {"all_mathematics_37pp": human(37, "medium")["hours"],
                        "whole_paper_49pp": human(49, "medium")["hours"]},
}

# 2. 3SUM/APSP: 16M output tokens (arXiv:2610.06783 p. 63); pages 1-36 of 76
rows["reas-3sum-apsp-anthropic-internal"] = {
    "compute": anthropic_row(16.0e6),
    "human": human(36, "medium"),
    "human_scenarios": {"sections_2_3_only_24pp": human(24, "medium")["hours"],
                        "paper_before_references_62pp_large": human(62, "large")["hours"]},
}

# 3. Euler: ~100 agents x ~50 h (OpenAI post); 55 pages of mathematics (57 with references)
EULER_AGENT_H = 100 * 50.0
euler_rate = human(55, "medium")
NEIGHBOURS = {"alpoge-buckmaster": 1848.0, "chen-hou-euler": 6205.0}   # math-human-time.md#table1
CHEN_HOU_H_PER_PAGE = 33.7          # Table 1: 6,205 h over 184 pages
euler_central_h = CHEN_HOU_H_PER_PAGE * 55
euler_low_h = euler_rate["hours"]   # medium class, 55 pages
euler_high_h = 56.6 * 55            # large class, 55 pages
rows["reas-euler-blowup-openai"] = {
    "compute": ns_model_row(EULER_AGENT_H),
    "human": {"pages": 55, "class": "medium", "class_rate_hours": euler_rate["hours"],
              "neighbours": NEIGHBOURS, "hours": euler_central_h,
              "hours_low": euler_low_h, "hours_high": euler_high_h,
              "seconds": euler_central_h * 3600, "seconds_low": euler_low_h * 3600,
              "seconds_high": euler_high_h * 3600,
              "neighbour_to_rate_ratios": {k: v / euler_rate["hours"] for k, v in NEIGHBOURS.items()}},
    "human_scenarios": {"medium_class_rate_55pp": euler_rate["hours"],
                        "large_class_rate_55pp": 55 * 56.6,
                        "neighbour_median_of_totals": sum(NEIGHBOURS.values()) / 2.0},
}

# 5 first: Crouzeix. Root goal record: 53,401 s, 1,938,169 tokens, where Codex's goal
# accounting at the time counted input - cached input + output for the root thread only
# (codex-rs/ext/goal/src/accounting.rs; subagent usage added 2026-08-27, #41183).
CRZ_H = 53401 / 3600.0
CRZ_ROOT_TOKENS = 1938169.0
CRZ_ITEMS_ALL, CRZ_ITEMS_ROOT = 9173, 2342      # reasoning items with summaries, run record
crz_items_per_h = CRZ_ITEMS_ROOT / CRZ_H
crz_sub_h = (CRZ_ITEMS_ALL - CRZ_ITEMS_ROOT) / crz_items_per_h
crz_thread_h = CRZ_ITEMS_ALL / crz_items_per_h
crz = sol_row(crz_sub_h, measured_tokens=CRZ_ROOT_TOKENS)
a_, lo_, hi_, co_ = GPT56_SOL


def _sol_flops(t):
    return flops(t, a_, co_, min(SOL_ALPHA * N_CENTRAL, CAP, t / 2.0))["compute_flops"]


crz["scenarios"].update({
    "root_only_measured": _sol_flops(CRZ_ROOT_TOKENS),
    "all_threads_at_root_measured_rate": _sol_flops(CRZ_ROOT_TOKENS / CRZ_H * crz_thread_h),
    "all_thread_hours_at_donor_rate": _sol_flops(crz_thread_h * SOL_COUNTED_PER_H),
    "thirteen_threads_whole_run_at_donor_rate": _sol_flops(13 * CRZ_H * SOL_COUNTED_PER_H),
})
crz["thread_hours"] = crz_thread_h
crz["subagent_hours"] = crz_sub_h
crz["root_counted_per_hour"] = CRZ_ROOT_TOKENS / CRZ_H
CRZ_SHARE = crz_thread_h / (13 * CRZ_H)          # thread-hours used / threads x run length

# 4. Cycle double cover: just under an hour, 64 subagents; 2.5 pages of proof.
# Central: 64 agent-hours x the Crouzeix run's share of its maximum thread-time.
cdc = sol_row(64 * 1.0 * CRZ_SHARE)
cdc["share_from_crouzeix"] = CRZ_SHARE
cdc["scenarios"].update({"sixty_four_agent_hours": _sol_flops(64 * SOL_COUNTED_PER_H),
                         "root_only_one_hour": _sol_flops(1.0 * SOL_COUNTED_PER_H)})
# Blender Sol Ultra run (blender-bench.md): native fresh tokens over wall clock, children included
BL_FRESH = 9381999 - 8944896 + 83945
BL_H = 3151.86 / 3600.0
cdc["blender_ultra"] = {"fresh_tokens": BL_FRESH, "hours": BL_H, "per_wall_hour": BL_FRESH / BL_H,
                        "cache_alpha": 8944896 / BL_FRESH,
                        "cdc_one_wall_hour_flops": _sol_flops(BL_FRESH / BL_H)}
rows["reas-cdc-gpt56sol"] = {
    "compute": cdc,
    "human": human(2.5, "short"),
    "human_scenarios": {"oum_exposition_10pp": human(10, "short")["hours"]},
}

rows["reas-crouzeix-gpt56sol"] = {
    "compute": crz,
    "human": human(7, "short"),
    "published_root_goal_tokens": 1938169,
}

# 6. Gaussian product inequality: 129 min 45 s, one session; 3.8 pages
GPI_H = (129 * 60 + 45) / 3600.0
GPI_PAGES = round(6381 / (14976 / 9.0), 1)
rows["reas-gpi-gpt56sol"] = {
    "compute": sol_row(GPI_H),
    "human": human(GPI_PAGES, "short"),
    "human_scenarios": {"complete_writeup_9pp": human(9, "short")["hours"]},
}

for pid, r in rows.items():
    r["flops_per_human_second"] = r["compute"]["compute_flops"] / r["human"]["seconds"]

ap = argparse.ArgumentParser()
ap.add_argument("--out", help="path for the JSON output (optional)")
args = ap.parse_args()
text = json.dumps(out, indent=2)
print(text)
if args.out:
    with open(args.out, "w") as f:
        f.write(text + "\n")
