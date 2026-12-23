#!/usr/bin/env python3
"""Compute for the mass-profiling rows: dollars to FLOPs without a named model.

Paleka et al. (2026), arXiv:2612.02638, report the profiling agent's spend in
dollars only and name no model. This script converts the reported spend into
processed positions and FLOPs on the FLOPs per dollar measured, under the
dataset's own conventions, on same-model agent runs from the same months: the
Terminal-Bench 4.1 official leaderboard runs, whose board totals of fresh input,
cache reads, output and cost are transcribed in donor-runs.csv.

For each candidate model, pooling its runs:

    P          = fresh input (including cache creation) + output
    alpha      = cache reads / P
    usd_per_P  = cost / P
    positions bought by X dollars:   P_X = X / usd_per_P
    attended context (cache-implied): N_bar = min(alpha * 2800, P_X / 2, 200000)
    r          = 2 * L * d_attn * N_bar / N_active
    FLOPs(X)   = 2 * N_active * P_X * (1 + r)

The candidates are the proprietary frontier-tier models with a donor run whose
board cost reconciles with the documented list prices in prices.csv (between a
floor with every fresh position at the input rate and a ceiling at the dearest
cache-write or long-context rate). The central is the geometric mean of the
lowest and highest candidate, the dataset's rule for several defensible donor
branches. The row's model record is the geometric mean of those two models'
records (parameter count, range and attention shape); its tokens are the
processed positions that reproduce the central at that coefficient and shape.

Every input is an explicit path. Python 3.9+ standard library only.

Usage:
  python3 compute_mass_profiling.py --models models.csv \
      --donors donor-runs.csv --prices prices.csv --out calculations.json
"""

import argparse
import csv
import json
import math
import statistics

AI_COST_FULL = 70.0      # mean spend per run, section 1 and Figure 2
AI_COST_MATCH = 16.0     # spend at which the mean agent score reaches 55%, section 6
HUMAN_USD = 284.0        # mean investigator spend at the study's rate, section 6
HUMAN_RATE = 72.0        # average hourly rate, section 6
N_NEW = 2800.0           # new tokens per call, research/attention-correction.md
N_NEW_LOW, N_NEW_HIGH = 1976.0, 19088.0   # research/compute-range/compute-range.md
CAP = 200000.0
NON_PROPRIETARY_SHARE = 0.49
TOL = 0.005               # rounding tolerance on the price check   # the paper: "the majority of the cost" is proprietary

# Full-attention layer share by family, research/attention-correction.md.
SHARE = {"OpenAI": 0.65, "Anthropic": 0.70, "Google DeepMind": 0.25, "xAI": 1.00}


def shape_from_active(active, share):
    dense = max(8, int(round((active / 196608.0) ** (1.0 / 3.0))))
    return max(1, int(round(dense * share))), 128 * dense


def gmean(values):
    return math.exp(sum(math.log(v) for v in values) / len(values))


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--donors", required=True)
    ap.add_argument("--prices", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    registry = {m["model_id"]: m for m in read(a.models)}
    prices = {p["model_id"]: p for p in read(a.prices)}

    pooled = {}
    for r in read(a.donors):
        d = pooled.setdefault(r["model_id"], {"group": r["group"], "runs": [],
                                              "fresh": 0, "cache": 0, "out": 0, "cost": 0.0})
        d["runs"].append(r["run"])
        d["fresh"] += int(r["fresh_input"])
        d["cache"] += int(r["cache_reads"])
        d["out"] += int(r["output"])
        d["cost"] += float(r["cost_usd"])

    cand = {}
    for mid, d in pooled.items():
        m = registry[mid]
        n = float(m["active_parameters"])
        L, w = int(m["attention_layers"]), int(m["attention_width"])
        p = d["fresh"] + d["out"]
        alpha = d["cache"] / p
        usd_per_p = d["cost"] / p

        def flops(dollars, n_new=N_NEW, n_act=n, lay=L, wid=w):
            pos = dollars / usd_per_p
            ctx = min(alpha * n_new, pos / 2.0, CAP)
            ratio = 2.0 * lay * wid * ctx / n_act
            return {"positions": pos, "context": ctx, "ratio": ratio,
                    "flops": 2.0 * n_act * pos * (1.0 + ratio)}

        rec = {"group": d["group"], "runs": d["runs"], "company": m["company"],
               "release": m["model_release_date"], "active": n,
               "active_low": float(m["active_parameters_low"] or n),
               "active_high": float(m["active_parameters_high"] or n),
               "layers": L, "width": w,
               "counted": p, "cache_reads": d["cache"], "alpha": alpha,
               "beta": d["out"] / p, "usd_per_million_counted": usd_per_p * 1e6,
               "param_flops_per_usd": 2.0 * n / usd_per_p,
               "full": flops(AI_COST_FULL), "match": flops(AI_COST_MATCH)}
        rec["total_flops_per_usd"] = rec["full"]["flops"] / AI_COST_FULL
        rec["price_check"] = None
        rec["reconciles"] = False
        if mid in prices:
            pr = prices[mid]
            f = lambda k: float(pr[k])
            floor = (d["fresh"] * f("input_usd_per_m") + d["cache"] * f("cache_read_usd_per_m")
                     + d["out"] * f("output_usd_per_m")) / 1e6
            ceil = (d["fresh"] * f("fresh_ceiling_usd_per_m") + d["cache"] * f("cache_read_ceiling_usd_per_m")
                    + d["out"] * f("output_ceiling_usd_per_m")) / 1e6
            rec["price_check"] = {"board_cost": d["cost"], "list_price_floor": floor,
                                  "list_price_ceiling": ceil, "rates": pr["rates"],
                                  "source": pr["source_url"]}
            rec["reconciles"] = floor * (1 - TOL) <= d["cost"] <= ceil * (1 + TOL)
        cand[mid] = rec

    def extremes(ids):
        lo = min(ids, key=lambda k: cand[k]["total_flops_per_usd"])
        hi = max(ids, key=lambda k: cand[k]["total_flops_per_usd"])
        return lo, hi

    # A proprietary donor enters only if its board cost reconciles with the
    # documented list prices applied to its own counters.
    frontier = [k for k, v in cand.items() if v["group"] == "frontier" and v["reconciles"]]
    small = [k for k, v in cand.items() if v["group"] == "small" and v["reconciles"]]
    lo_id, hi_id = extremes(frontier)
    lo, hi = cand[lo_id], cand[hi_id]

    # Representative model record for the row.
    # Rounded to three significant figures for the record; tokens follow from the rounded value.
    n_rep = float("%.3g" % gmean([lo["active"], hi["active"]]))
    n_rep_low = float("%.3g" % gmean([lo["active_low"], hi["active_low"]]))
    n_rep_high = float("%.3g" % gmean([lo["active_high"], hi["active_high"]]))
    alpha_rep = gmean([lo["alpha"], hi["alpha"]])
    # Attention shape: geometric mean of the two end models' shapes, each from
    # its own record at the central and from its family rule at the range ends.
    def rep_shape(n_lo_model, n_hi_model):
        a = shape_from_active(n_lo_model, SHARE[lo["company"]])
        b = shape_from_active(n_hi_model, SHARE[hi["company"]])
        return int(round(gmean([a[0], b[0]]))), int(round(gmean([a[1], b[1]])))
    L_rep = int(round(gmean([lo["layers"], hi["layers"]])))
    w_rep = int(round(gmean([lo["width"], hi["width"]])))
    rows = {}
    for key, dollars in (("full", AI_COST_FULL), ("match", AI_COST_MATCH)):
        central = gmean([lo[key]["flops"], hi[key]["flops"]])
        # Context is set before P: the cap at P / 2 does not bind here (checked below).
        ctx = min(alpha_rep * N_NEW, CAP)
        ratio = 2.0 * L_rep * w_rep * ctx / n_rep
        pos = central / (2.0 * n_rep * (1.0 + ratio))
        assert ctx <= pos / 2.0, "context cap at half the counted tokens binds"

        def end(n_act, n_new, which):
            if which == "low":
                lay, wid = rep_shape(lo["active_low"], hi["active_low"])
            else:
                lay, wid = rep_shape(lo["active_high"], hi["active_high"])
            c = min(alpha_rep * n_new, pos / 2.0, CAP)
            return 2.0 * n_act * pos + 4.0 * lay * wid * c * pos, c, lay, wid

        low, ctx_lo, L_lo, w_lo = end(n_rep_low, N_NEW_LOW, "low")
        high, ctx_hi, L_hi, w_hi = end(n_rep_high, N_NEW_HIGH, "high")
        rows[key] = {"dollars": dollars, "central_flops": central,
                     "branch_low": {"model": lo_id, "flops": lo[key]["flops"]},
                     "branch_high": {"model": hi_id, "flops": hi[key]["flops"]},
                     "tokens": pos, "attention_context": ctx, "attention_ratio": ratio,
                     "compute_flops_low": min(low, central), "compute_flops_high": max(high, central),
                     "range_low_inputs": {"active": n_rep_low, "layers": L_lo, "width": w_lo,
                                          "context": ctx_lo},
                     "range_high_inputs": {"active": n_rep_high, "layers": L_hi, "width": w_hi,
                                           "context": ctx_hi},
                     "calls_at_2800_new_tokens": pos / N_NEW}

    # Scenarios, each on the full-run row, as a ratio to its central.
    c_full = rows["full"]["central_flops"]
    scen = {}
    for label, start, cutoff in (("released by 2026-09-30", "0000-00-00", "2026-09-30"),
                                 ("released by 2026-10-31", "0000-00-00", "2026-10-31"),
                                 ("released 2026-06-01 to 2026-11-30", "2026-06-01", "2026-11-30"),
                                 ("released 2026-09-01 to 2026-11-30", "2026-09-01", "2026-11-30")):
        ids = [k for k in frontier if start <= cand[k]["release"] <= cutoff]
        l, h = extremes(ids)
        v = gmean([cand[l]["full"]["flops"], cand[h]["full"]["flops"]])
        scen[label] = {"low": l, "high": h, "flops": v, "ratio": v / c_full}
    ids = frontier + small
    l, h = extremes(ids)
    v = gmean([cand[l]["full"]["flops"], cand[h]["full"]["flops"]])
    scen["all proprietary tiers"] = {"low": l, "high": h, "flops": v, "ratio": v / c_full}
    scen["lowest candidate alone"] = {"model": lo_id, "flops": lo["full"]["flops"],
                                      "ratio": lo["full"]["flops"] / c_full}
    scen["highest candidate alone"] = {"model": hi_id, "flops": hi["full"]["flops"],
                                       "ratio": hi["full"]["flops"] / c_full}

    s = NON_PROPRIETARY_SHARE
    scen["49% of spend on lookup services"] = {"ratio": 1.0 - s, "flops": (1.0 - s) * c_full}
    ow = {k: v["total_flops_per_usd"] for k, v in cand.items() if v["group"] == "open_weight"}
    k_med = statistics.median(ow.values()) / (c_full / AI_COST_FULL)
    k_max = max(ow.values()) / (c_full / AI_COST_FULL)
    scen["49% of spend on open-weight models, median donor"] = {
        "k": k_med, "ratio": (1.0 - s) + s * k_med, "flops": ((1.0 - s) + s * k_med) * c_full}
    scen["49% of spend on open-weight models, highest donor"] = {
        "k": k_max, "ratio": (1.0 - s) + s * k_max, "flops": ((1.0 - s) + s * k_max) * c_full}

    # A browsing-shaped cache structure on the two extreme candidates, at list price
    # with fresh input at the input rate: alpha 3, output share 0.10.
    def browsing(mid, alpha_b=3.0, beta_b=0.10):
        pr = prices[mid]
        usd = (alpha_b * float(pr["cache_read_usd_per_m"])
               + (1 - beta_b) * float(pr["input_usd_per_m"])
               + beta_b * float(pr["output_usd_per_m"])) / 1e6
        c = cand[mid]
        pos = AI_COST_FULL / usd
        ctx = min(alpha_b * N_NEW, pos / 2.0, CAP)
        ratio = 2.0 * c["layers"] * c["width"] * ctx / c["active"]
        return 2.0 * c["active"] * pos * (1.0 + ratio)
    v = gmean([browsing(lo_id), browsing(hi_id)])
    scen["browsing-shaped structure, alpha 3, output share 0.10"] = {"flops": v, "ratio": v / c_full}

    human_s = HUMAN_USD / HUMAN_RATE * 3600.0
    out = {"candidates": cand, "frontier_low": lo_id, "frontier_high": hi_id,
           "representative": {"active": n_rep, "active_low": n_rep_low, "active_high": n_rep_high,
                              "layers": L_rep, "width": w_rep, "alpha": alpha_rep},
           "rows": rows, "scenarios": scen, "open_weight_total_flops_per_usd": ow,
           "human_time_s": human_s,
           "flops_per_human_second": {k: v["central_flops"] / human_s for k, v in rows.items()}}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)

    # Readable summary.
    print("candidate                  group        alpha   $/M counted  param FLOP/$  total FLOP/$  r(full)")
    for k, v in sorted(cand.items(), key=lambda kv: kv[1]["total_flops_per_usd"]):
        print("%-26s %-11s %6.2f %12.3f %13.3e %13.3e %7.3f"
              % (k, v["group"], v["alpha"], v["usd_per_million_counted"],
                 v["param_flops_per_usd"], v["total_flops_per_usd"], v["full"]["ratio"]))
    for k, v in cand.items():
        if v["price_check"]:
            pc = v["price_check"]
            print("price check %-24s board %10.2f list %10.2f to %10.2f %s"
                  % (k, pc["board_cost"], pc["list_price_floor"],
                     pc["list_price_ceiling"], "ok" if v["reconciles"] else "DOES NOT RECONCILE"))
        elif v["group"] != "open_weight":
            print("price check %-24s no documented price" % k)
    print("frontier extremes:", lo_id, hi_id)
    print("representative:", json.dumps(out["representative"]))
    for k, v in rows.items():
        print(k, json.dumps({x: v[x] for x in ("dollars", "central_flops", "tokens",
                                               "attention_context", "attention_ratio",
                                               "compute_flops_low", "compute_flops_high",
                                               "calls_at_2800_new_tokens")}))
        print("   branches", v["branch_low"], v["branch_high"])
    for k, v in scen.items():
        print("scenario %-55s %s" % (k, json.dumps(v)))
    print("human time s", human_s, "FLOPs per human second", out["flops_per_human_second"])


if __name__ == "__main__":
    main()
