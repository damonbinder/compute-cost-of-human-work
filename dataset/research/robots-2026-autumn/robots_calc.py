"""Compute and human-time arithmetic for the autumn-2026 robot rows.

Usage (from the repository root):
  python3 dataset/research/robots-2026-autumn/robots_calc.py \
      --trials dataset/research/robots-2026-autumn/agp_trials.csv \
      --demo agent-work/derived/robots-2026-autumn/demo_activity.csv \
      --models dataset/models.csv \
      --calc-out agent-work/derived/robots-2026-autumn/calc.csv \
      --candidates-out agent-work/candidates/robots-2026-autumn.csv

Dependencies: Python 3 standard library, plus
dataset/research/attention-correction/architectures.py for the estimated
attention shape at the ends of the active-parameter band.

Inputs
  agp_trials.csv  one row per Agent-as-Policy trial, transcribed from the public
                  repository https://github.com/agent-as-policy-2026/agent-as-policy
                  (agp/paper_runs/*/results.csv, table1_metrics.csv,
                  table2_metrics.csv, snapshots/b01/labels.csv); the source of
                  each row is in its `source` column.
  demo_activity   output of demo_activity.py: the active interval of the
                  human demonstration videos.
  models.csv      the registry, for active parameters, their band and shape.
Every other input is a constant below with its source beside it.
"""
import argparse, csv, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "attention-correction"))
from architectures import family_for, shape_from_active  # noqa: E402

NOTE = "research/robots-2026-autumn.md"
JIA = "https://arxiv.org/html/2609.12541v4"
REPO = "https://github.com/agent-as-policy-2026/agent-as-policy"
HF = "https://huggingface.co/datasets/Agent-as-Policy/agent-as-policy"
AA = "https://artificialanalysis.ai/articles/aa-robotics"

# research/attention-correction.md#cache-implied-context and
# research/compute-range/compute-range.md
N_NEW = 2800.0
N_NEW_LO, N_NEW_HI = 1976.0, 19088.0
CTX_CAP = 200000.0

# List prices, USD per 1M tokens (research/cost/list-prices.csv; the same rates
# the AGP metrics scripts use, agp/tools/paper_table2_metrics.py RATES).
PRICES = {
    "gpt-6-astra": dict(inp=10.0, cached=1.0, out=50.0),
    "gpt-5-6-sol": dict(inp=4.0, cached=0.4, out=20.0),
}

MODEL_OF = {"gpt-6-astra": "gpt-6-astra", "gpt-5.6-sol": "gpt-5-6-sol", "gpt-5.6-terra": "gpt-5-6-terra",
            "gpt-5.6-luna": "gpt-5-6-luna", "claude-opus-5": "claude-opus-5", "claude-fable-5-1": "claude-fable-5-1"}

# Human movement-time anchor, Choi et al. (2023) Table 2: 20 healthy adults,
# reach to a glass 30 cm away 1.00 s, transport 1.32 s, middle three of five
# trials each, 60 contributing attempts. The same donor as
# research/openvla/openvla.md.
CHOI_REACH, CHOI_TRANSPORT, CHOI_ATTEMPTS = 1.00, 1.32, 60
CHOI = "https://www.frontiersin.org/journals/neurology/articles/10.3389/fneur.2023.1225425/full"


def num(x):
    return float(x) if x not in (None, "") else None


def load_models(path):
    return {r["model_id"]: r for r in csv.DictReader(open(path, newline=""))}


def trial_positions(t, claude_excl_cached):
    """Processed positions P, gross input, cached reads of one trial.

    Codex counters: tokens_input includes cached reads (OpenAI input_tokens);
    P = input - cached + output. table2's Claude rows also fold cache reads and
    writes into tokens_input, so the same formula gives uncached + writes +
    output. The Fable rows come from results.csv, whose tokens_input excludes
    cache reads (claude_excl_cached), so P = input + output there.
    """
    inp, cached, out = num(t["tokens_input"]), num(t["tokens_cached"]), num(t["tokens_output"])
    if claude_excl_cached:
        return inp + out, inp + cached, cached
    return inp - cached + out, inp, cached


def trial_context(P, gross, cached, requests):
    """Mean attended context of one trial and its tier, with its band."""
    if requests:
        c = min(gross / requests, CTX_CAP)
        return c, "per_call_records", c, c
    alpha = cached / P
    def at(n):
        return min(alpha * n, P / 2.0, CTX_CAP)
    c = at(N_NEW)
    tier = "half_counted" if c >= P / 2.0 else "cache_implied_own_split"
    if tier == "half_counted":
        return c, tier, c, c
    return c, tier, at(N_NEW_LO), at(N_NEW_HI)


def flops(n_active, layers, width, P, ctx):
    return 2.0 * n_active * P + 4.0 * layers * width * ctx * P


def cell_compute(trials, model, claude_excl_cached=False, successes_override=None):
    n = float(model["active_parameters"])
    L, d = int(model["attention_layers"]), int(model["attention_width"])
    n_lo, n_hi = float(model["active_parameters_low"]), float(model["active_parameters_high"])
    fam = family_for(model["company"])
    L_lo, d_lo = shape_from_active(n_lo, fam)
    L_hi, d_hi = shape_from_active(n_hi, fam)
    # Trials whose counters were lost (time-outs) take the cell's own token rate
    # per second of session over the trials that have counters.
    have = [t for t in trials if t["tokens_input"]]
    rate = {k: sum(num(t[k]) for t in have) / sum(num(t["duration_s"]) for t in have)
            for k in ("tokens_input", "tokens_cached", "tokens_output")}
    rows, est = [], 0
    for t in trials:
        t = dict(t)
        if not t["tokens_input"]:
            for k in rate:
                t[k] = rate[k] * num(t["duration_s"])
            t["estimated"] = "yes"; est += 1
        P, gross, cached = trial_positions(t, claude_excl_cached)
        req = num(t["requests"])
        ctx, tier, c_lo, c_hi = trial_context(P, gross, cached, req)
        rows.append(dict(t, P=P, gross=gross, cached=cached, ctx=ctx, tier=tier, ctx_lo=c_lo, ctx_hi=c_hi))
    succ = successes_override if successes_override is not None else sum(int(t["success"]) for t in trials)
    sumP = sum(r["P"] for r in rows)
    f = sum(flops(n, L, d, r["P"], r["ctx"]) for r in rows) / succ
    f_lo = sum(flops(n_lo, L_lo, d_lo, r["P"], r["ctx_lo"]) for r in rows) / succ
    f_hi = sum(flops(n_hi, L_hi, d_hi, r["P"], r["ctx_hi"]) for r in rows) / succ
    ctx_row = sum(r["P"] * r["ctx"] for r in rows) / sumP
    ratio = 2.0 * L * d * ctx_row / n
    costs = [num(t["cost_std_usd"]) for t in trials]
    if all(c is not None for c in costs):
        cost, basis = sum(costs) / succ, "reported"
    elif model["model_id"] in PRICES:
        p = PRICES[model["model_id"]]
        cost = sum(((r["gross"] - r["cached"]) * p["inp"] + r["cached"] * p["cached"] + num(r["tokens_output"]) * p["out"]) / 1e6
                   for r in rows) / succ
        basis = "list_price"
    else:
        cost, basis = None, "not_available"
    dur = sum(num(t["duration_s"]) for t in trials if t["duration_s"]) / succ
    tiers = sorted({r["tier"] for r in rows})
    return dict(flops=f, flops_lo=min(f_lo, f), flops_hi=max(f_hi, f), tokens=sumP / succ, ctx=ctx_row, ratio=ratio,
                attempts=len(trials), successes=succ, cost=cost, cost_basis=basis, robot_s_per_success=dur,
                estimated_trials=est, tiers=";".join(tiers), sumP=sumP,
                gross_per_success=sum(r["gross"] for r in rows) / succ,
                cached_per_success=sum(r["cached"] for r in rows) / succ,
                flops_total=f * succ, cost_total=(cost * succ if cost is not None else None), rows=rows)


def human_from_choi(goal_s, placements, extra_s):
    return goal_s + placements * (CHOI_REACH + CHOI_TRANSPORT + extra_s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", required=True)
    ap.add_argument("--demo", required=True)
    ap.add_argument("--models", required=True)
    ap.add_argument("--calc-out", required=True)
    ap.add_argument("--candidates-out", required=True)
    a = ap.parse_args()
    models = load_models(a.models)
    trials = list(csv.DictReader(open(a.trials, newline="")))
    by = {}
    for t in trials:
        by.setdefault(t["cell"], []).append(t)
    demo = {r["video"]: r for r in csv.DictReader(open(a.demo, newline=""))}

    C = {}
    # Throwing: the paper reports 9/10 (Table 1); the repository's results.csv
    # marks all ten successful. The paper's count is used.
    plan = [
        ("pyramid_astra_high", "gpt-6-astra", False, None),
        ("twotowers_astra_high", "gpt-6-astra", False, None),
        ("sixtower_astra_high", "gpt-6-astra", False, None),
        ("dice_astra_high", "gpt-6-astra", False, None),
        ("throw_astra_high", "gpt-6-astra", False, 9),
        ("fourpair_astra_high", "gpt-6-astra", False, None),
        ("twopair_astra_low", "gpt-6-astra", False, None),
        ("twopair_astra_medium", "gpt-6-astra", False, None),
        ("twopair_astra_high", "gpt-6-astra", False, None),
        ("twopair_sol56", "gpt-5-6-sol", False, None),
        ("twopair_opus5", "claude-opus-5", False, None),
        ("twopair_fable51", "claude-fable-5-1", True, None),
        ("towelseq_astra_high_held", "gpt-6-astra", False, None),
        ("towelsim_astra_high_held", "gpt-6-astra", False, None),
    ]
    for cell, mid, excl, so in plan:
        C[cell] = cell_compute(by[cell], models[mid], excl, so)

    # GPT-5.6 Sol on the pyramid: Jia et al. Appendix C Table 8 gives 7/10
    # successes, 18.86M tokens and $9.22, means over successful sessions, and no
    # per-trial counters. The cached share and per-call context are transferred
    # from the same model's five two-pair runs in the same Codex harness.
    sol = models["gpt-5-6-sol"]
    donor = C["twopair_sol56"]["rows"]
    d_gross = sum(r["gross"] for r in donor); d_out = sum(num(r["tokens_output"]) for r in donor)
    d_cached = sum(r["cached"] for r in donor); d_req = sum(num(r["requests"]) for r in donor)
    T_SOL_PYR, SUCC_SOL_PYR, COST_SOL_PYR = 18.86e6, 7, 9.22
    cached_share = d_cached / (d_gross + d_out)
    P_sol = T_SOL_PYR * (1 - cached_share)
    ctx_sol = d_gross / d_req
    n = float(sol["active_parameters"]); L, d = int(sol["attention_layers"]), int(sol["attention_width"])
    fam = family_for(sol["company"])
    lo = shape_from_active(float(sol["active_parameters_low"]), fam); hi = shape_from_active(float(sol["active_parameters_high"]), fam)
    C["pyramid_sol56"] = dict(
        flops=flops(n, L, d, P_sol, ctx_sol), flops_lo=flops(float(sol["active_parameters_low"]), lo[0], lo[1], P_sol, ctx_sol),
        flops_hi=flops(float(sol["active_parameters_high"]), hi[0], hi[1], P_sol, ctx_sol), tokens=P_sol, ctx=ctx_sol,
        ratio=2.0 * L * d * ctx_sol / n, attempts=SUCC_SOL_PYR, successes=SUCC_SOL_PYR, cost=COST_SOL_PYR, cost_basis="reported",
        robot_s_per_success=None, estimated_trials=0, tiers="donor_per_call_records", cached_share=cached_share)

    # AA-Robotics v0.1 collection row for GPT-6 Astra. $16.36 average cost per
    # task (AA, 2026-10-14). FLOPs per dollar from every zero-shot GPT-6 Astra
    # high trial above with counters (same model, same Codex harness, robot arm
    # through a CLI), pooled as total FLOPs over total list-price dollars.
    pool = ["pyramid_astra_high", "twotowers_astra_high", "sixtower_astra_high", "dice_astra_high",
            "throw_astra_high", "fourpair_astra_high", "twopair_astra_high"]
    astra = models["gpt-6-astra"]; pa = PRICES["gpt-6-astra"]
    tot_f = tot_c = tot_f_lo = tot_f_hi = tot_P = tot_Pctx = 0.0
    for cell in pool:
        for r in C[cell]["rows"]:
            if r.get("estimated") == "yes":
                continue
            c = ((r["gross"] - r["cached"]) * pa["inp"] + r["cached"] * pa["cached"] + num(r["tokens_output"]) * pa["out"]) / 1e6
            tot_c += c
            nA = float(astra["active_parameters"]); LA, dA = int(astra["attention_layers"]), int(astra["attention_width"])
            famA = family_for(astra["company"])
            l_lo = shape_from_active(float(astra["active_parameters_low"]), famA); l_hi = shape_from_active(float(astra["active_parameters_high"]), famA)
            tot_f += flops(nA, LA, dA, r["P"], r["ctx"])
            tot_f_lo += flops(float(astra["active_parameters_low"]), l_lo[0], l_lo[1], r["P"], r["ctx_lo"])
            tot_f_hi += flops(float(astra["active_parameters_high"]), l_hi[0], l_hi[1], r["P"], r["ctx_hi"])
            tot_P += r["P"]; tot_Pctx += r["P"] * r["ctx"]
    AA_COST = 16.36
    fpd, fpd_lo, fpd_hi = tot_f / tot_c, tot_f_lo / tot_c, tot_f_hi / tot_c
    ctx_aa = tot_Pctx / tot_P
    # Alternative read: AA's statement that 70% of spend (all models) goes on
    # context. Output = 30% of $16.36 at $50/M; input dollars split between
    # fresh and cached at the donor pool's token ratio.
    don_cached = sum(r["cached"] for cell in pool for r in C[cell]["rows"] if r.get("estimated") != "yes")
    don_fresh = sum(r["gross"] - r["cached"] for cell in pool for r in C[cell]["rows"] if r.get("estimated") != "yes")
    rr = don_cached / don_fresh
    out_alt = 0.30 * AA_COST / pa["out"] * 1e6
    fresh_alt = 0.70 * AA_COST / (pa["inp"] + rr * pa["cached"]) * 1e6
    P_alt = out_alt + fresh_alt
    nA = float(astra["active_parameters"]); LA, dA = int(astra["attention_layers"]), int(astra["attention_width"])
    f_alt = flops(nA, LA, dA, P_alt, ctx_aa)
    C["aa_robotics_astra"] = dict(flops=fpd * AA_COST, flops_lo=fpd_lo * AA_COST, flops_hi=fpd_hi * AA_COST,
                                  tokens=(tot_P / tot_c) * AA_COST, ctx=ctx_aa, ratio=2.0 * LA * dA * ctx_aa / nA,
                                  attempts=None, successes=None, cost=AA_COST, cost_basis="reported",
                                  robot_s_per_success=1800, estimated_trials=0, tiers="donor_flops_per_dollar",
                                  flops_per_usd=fpd, alt_flops_70pct=f_alt, alt_P=P_alt, donor_cost=tot_c)

    # Human times.
    twop = demo["20260910_v3_twopairs__demo_top.mp4"]; fourp = demo["assembly_demo_wrist.mp4"]
    tow1 = demo["20260908_v4_towel__demo_top.mp4"]; tow2 = demo["20260909_v4_towel2__demo_top.mp4"]
    demo_pace = float(twop["active_s"]) / 2.0     # seconds per pick-and-insert, measured
    H = {
        # goal image 3 s (2-5); placements; per placement Choi reach + transport
        # plus 1.0 s align and release (0.5 low); high end at the measured
        # demonstration pace per pick-and-insert.
        "pyramid": (human_from_choi(3, 6, 1.0), human_from_choi(2, 5, 0.5), 5 + 6 * demo_pace),
        "twotowers": (human_from_choi(3, 5, 1.0), human_from_choi(2, 4, 0.5), 5 + 6 * demo_pace),
        "sixtower": (human_from_choi(3, 5, 1.0), human_from_choi(2, 5, 0.5), 5 + 5 * demo_pace),
        # six dice: reach 1.0, turn in the fingers to the target face 1.5 (0.8-3.0),
        # set down 0.7 (0.5-1.0); goal image 3 s (2-5).
        "dice": (3 + 6 * (1.0 + 1.5 + 0.7), 2 + 6 * (1.0 + 0.8 + 0.5), 5 + 6 * (1.0 + 3.0 + 1.0)),
        # pick up the toy 1.5, square up to the bowl 1.0, underhand toss 1.5;
        # low 3 s; high 8 s is one miss, retrieve, second toss.
        "throw": (4.0, 3.0, 8.0),
        "fourpair": (float(fourp["active_s"]), None, None),
        "twopair": (float(twop["active_s"]), None, None),
        "towelseq": (float(tow1["active_s"]), None, None),
        "towelsim": (float(tow2["active_s"]), None, None),
        "aa": (20.0, None, None),
    }

    calc = []
    for k, v in C.items():
        calc.append({kk: (round(vv, 6) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk != "rows"} | {"cell": k})
    keys = sorted({kk for r in calc for kk in r}, key=lambda x: (x != "cell", x))
    with open(a.calc_out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator="\r\n"); w.writeheader(); w.writerows(calc)
    with open(a.calc_out.replace(".csv", "_trials.csv"), "w", newline="") as f:
        tr = [dict(r, cell=cell) for cell, v in C.items() if "rows" in v for r in v["rows"]]
        ks = sorted({kk for r in tr for kk in r})
        w = csv.DictWriter(f, fieldnames=ks, lineterminator="\r\n"); w.writeheader(); w.writerows(tr)
    with open(a.calc_out.replace(".csv", "_human.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n"); w.writerow(["task", "central_s", "low_s", "high_s"])
        for k, (c, l, h) in H.items():
            w.writerow([k, round(c, 3), "" if l is None else round(l, 3), "" if h is None else round(h, 3)])
    write_candidates(a.candidates_out, C, H, models, twop, fourp)
    for r in calc:
        print(r["cell"], f"{r['flops']:.3e}", f"[{r['flops_lo']:.3e}, {r['flops_hi']:.3e}]", "tok", round(r["tokens"]), "ctx", round(r["ctx"]),
              "ratio", round(r["ratio"], 4), "succ", r["successes"], "/", r["attempts"], "cost", r["cost"], r["cost_basis"], r["tiers"])
    for k, v in H.items():
        print("human", k, v)


def sig(x, n=4):
    return float(f"{x:.{n}g}")


def write_candidates(path, C, H, models, twop, fourp):
    header = ("point_id,task,task_category,task_description,model_id,compute_scope,compute_flops,compute_flops_low,compute_flops_high,"
              "human_skill,human_time_scope,human_time,human_time_low,human_time_high,performance_vs_human,comparison_issues,"
              "compute_evidence,human_time_evidence,performance_evidence,human_time_statistic,human_time_subset,human_attempts,"
              "human_time_source,compute_method,compute_statistic,compute_subset,ai_attempts,compute_source,tokens,tokens_accounting,"
              "source_dataset,source_record,notes,ai_cost_usd,ai_cost_basis,ai_cost_date,human_cost_usd,human_cost_basis,"
              "attention_context,attention_ratio,task_id,frontier").split(",")
    SRC = "Agent as Policy (Jia et al. 2026), real I2RT YAM arm"
    TT = {
        "pyramid": ("Build a six-cube pyramid from a goal photo", "robo-agp-pyramid",
                    "Using a robot arm with a two-finger gripper, arrange six small coloured cubes lying on a table into the three-two-one pyramid shown in a goal photo, faces flush and each cube squarely on the ones below."),
        "twotowers": ("Build two three-cube towers from a goal photo", "robo-agp-two-towers",
                      "Using a robot arm with a two-finger gripper, arrange six small coloured cubes lying on a table into the two three-cube towers shown in a goal photo, with each cube's colour in the place the photo shows."),
        "sixtower": ("Build a six-cube tower from a goal photo", "robo-agp-six-tower",
                     "Using a robot arm with a two-finger gripper, stack six small coloured cubes lying on a table into the single six-high tower shown in a goal photo, in the photo's colour order."),
        "dice": ("Turn six dice to a target face", "robo-agp-dice",
                 "Using a robot arm with a two-finger gripper, turn six ordinary dice lying on a table so that each shows the face a goal photo specifies for its colour."),
        "throw": ("Throw a toy into a bowl", "robo-agp-throw",
                  "Using a robot arm with a two-finger gripper, pick up a small potato toy and throw it, in a rising and falling arc rather than a drop, into a bowl on the table."),
        "fourpair": ("Assemble four peg-and-socket pairs from a video", "robo-agp-four-pair-assembly",
                     "Using a robot arm with a two-finger gripper, put four 3D-printed blue parts onto or into their four white counterparts, which fit with about a millimetre of clearance, working out from a 56-second video of a person doing it which part goes with which."),
        "twopair": ("Assemble two peg-and-socket pairs from a video", "robo-agp-two-pair-assembly",
                    "Using a robot arm with a two-finger gripper, put two 3D-printed blue parts (a hexagonal ring and a sleeve) onto their two white counterparts, working out the pairing from a short overhead video of a person doing it."),
    }
    GRIP = ("A parallel-jaw gripper and two cameras, driven by a coding agent that writes and runs its own Python against a robot "
            "command-line interface (target poses solved by inverse kinematics), against a person's hand and eyes.")
    rows = []

    def base(pid, key, model_id, cell, perf, perf_ev, hkey, hev, notes, extra_issue=""):
        c = C[cell]
        task, tid, desc = TT[key]
        central, low, high = H[hkey]
        r = dict.fromkeys(header, "")
        issues = "different_inputs_or_tools" + extra_issue
        r.update(point_id=pid, task=task, task_category="physical_tasks", task_description=desc, model_id=model_id,
                 compute_scope="inference", compute_flops=f"{sig(c['flops'], 6):.6g}", compute_flops_low=f"{sig(c['flops_lo'], 6):.6g}",
                 compute_flops_high=f"{sig(c['flops_hi'], 6):.6g}", human_skill="typical", human_time_scope="task_performance",
                 human_time=f"{round(central, 2):g}", performance_vs_human=perf, comparison_issues=issues,
                 compute_evidence="derived_supported_inputs", performance_evidence=perf_ev,
                 compute_method="params_tokens", compute_statistic="total_per_completed_sample", compute_subset="all",
                 ai_attempts=str(c["attempts"]), compute_source=f"{REPO} agp/paper_runs; {NOTE}#compute",
                 tokens=f"{round(c['tokens'])}", tokens_accounting="input_cache_creation_output", source_dataset=SRC,
                 notes=notes, ai_cost_usd=("" if c["cost"] is None else f"{round(c['cost'], 2):g}"), ai_cost_basis=c["cost_basis"],
                 human_cost_basis="not_available", attention_context=f"{round(c['ctx'])}", attention_ratio=f"{round(c['ratio'], 4):g}",
                 task_id=tid, frontier="")
        if hev == "from_data":
            r.update(human_time_evidence="llm_estimate_from_data", human_time_statistic="point_estimate", human_time_subset="all",
                     human_attempts=str(CHOI_ATTEMPTS), human_time_low=f"{round(low, 2):g}", human_time_high=f"{round(high, 2):g}",
                     human_time_source=f"{NOTE}#human-time; {CHOI} Table 2")
        elif hev == "judgment":
            r.update(human_time_evidence="llm_estimate_judgment", human_time_statistic="point_estimate", human_time_subset="not_applicable",
                     human_attempts="not_applicable", human_time_low=f"{round(low, 2):g}", human_time_high=f"{round(high, 2):g}",
                     human_time_source=f"{NOTE}#human-time")
        elif hev == "demo":
            r.update(human_time_evidence="task_timings", human_time_statistic="point_estimate", human_time_subset="all",
                     human_attempts="1", human_time_source=f"{HF} reference/ demonstration video; {NOTE}#human-time")
        if c["cost"] is not None:
            r["ai_cost_date"] = "2026-09-09"
        rows.append(r)
        return r

    def robot_min(cell):
        return f"{C[cell]['robot_s_per_success'] / 60:.1f}"

    std_note = ("Compute is every trial's fresh input, output and attention over the run's own context, summed over all attempts "
                "and divided by successes. Image inputs are counted at billed units, not patch positions, which can overstate "
                "fresh positions by up to a sixth of their image share.")
    # Block tasks
    for key, cell, pid in [("pyramid", "pyramid_astra_high", "robo-agp-pyramid-gpt6astra-high"),
                           ("twotowers", "twotowers_astra_high", "robo-agp-two-towers-gpt6astra-high"),
                           ("sixtower", "sixtower_astra_high", "robo-agp-six-tower-gpt6astra-high")]:
        c = C[cell]
        ev = (f"GPT-6 Astra (high effort, Codex) completed the structure in {c['successes']} of {c['attempts']} human-judged trials. "
              "The human baseline assumes an ordinary adult builds it correctly by hand.")
        r = base(pid, key, "gpt-6-astra", cell, "match", ev, key, "from_data",
                 f"Robot took {robot_min(cell)} min of session per completed structure. " + std_note + " " + GRIP)
        r["source_record"] = (f"{JIA} Table 1 and Appendix B Table 6; {REPO} agp/paper_runs/{ {'pyramid':'pyramid_tools1','twotowers':'twopiles_tools1','sixtower':'onebigpile_tools1'}[key] }/results.csv, "
                              f"table1_metrics.csv, snapshots/b01/labels.csv; performance: {JIA} Table 1")
    c = C["dice_astra_high"]
    r = base("robo-agp-dice-gpt6astra-high", "dice", "gpt-6-astra", "dice_astra_high", "match",
             f"GPT-6 Astra (high effort, Codex) left all six dice showing the goal face in {c['successes']} of {c['attempts']} human-judged trials. "
             "The human baseline assumes an ordinary adult does this reliably by hand.", "dice", "judgment",
             f"Robot took {robot_min('dice_astra_high')} min per completed trial. " + std_note + " " + GRIP)
    r["source_record"] = f"{JIA} Table 1; {REPO} agp/paper_runs/dice_tools1/results.csv, table1_metrics.csv, snapshots/b01/labels.csv; performance: {JIA} Table 1"
    c = C["throw_astra_high"]
    r = base("robo-agp-throw-gpt6astra-high", "throw", "gpt-6-astra", "throw_astra_high", "match",
             "GPT-6 Astra (high effort, Codex) landed the toy in the bowl by a thrown arc in 9 of 10 trials per the paper; the repository's "
             "trial log marks all 10 successful after operator review. A person is assumed to toss a toy into a nearby bowl reliably.",
             "throw", "judgment",
             f"The robot had to throw with a single-joint swing and timed gripper release, a constraint a person does not face. Compute uses the paper's 9 successes "
             f"over 10 logged trials. Robot took {robot_min('throw_astra_high')} min per success. " + std_note, extra_issue="; different_task")
    r["source_record"] = f"{JIA} Table 1; {REPO} agp/PROMPT_throw_left.md, agp/paper_runs/throw_tools1/results.csv; performance: {JIA} Table 1"
    c = C["fourpair_astra_high"]
    r = base("robo-agp-four-pair-assembly-gpt6astra-high", "fourpair", "gpt-6-astra", "fourpair_astra_high", "below",
             "GPT-6 Astra (high effort, Codex) had all four pairs assembled and standing in 8 of 10 trials; the two failures ran out of time. "
             "The human demonstration completes all four pairs.", "fourpair", "demo",
             f"The two timed-out trials have no token record; each is charged the cell's own tokens per session-second times its 5,411 s, "
             f"{C['fourpair_astra_high']['estimated_trials']} trials estimated. Human time is the active span of the 56.5 s demonstration video, one person, "
             f"one attempt, who knew the pairings. Robot took {robot_min('fourpair_astra_high')} min per success. " + std_note)
    r["source_record"] = (f"{JIA} Table 1, Appendix B Tables 6 and 7; {REPO} agp/PROMPT_assembly.md, agp/paper_runs/assembly_full_high_right/results.csv, "
                          f"snapshots/b01/labels.csv; {HF} reference/20260907_assembly/demo_wrist.mp4; performance: {JIA} Table 1")
    # Two-pair cells
    for cell, mid, pid, label, perf in [
        ("twopair_astra_low", "gpt-6-astra", "robo-agp-two-pair-assembly-gpt6astra-low", "GPT-6 Astra (low effort, Codex)", "match"),
        ("twopair_astra_medium", "gpt-6-astra", "robo-agp-two-pair-assembly-gpt6astra-medium", "GPT-6 Astra (medium effort, Codex)", "match"),
        ("twopair_astra_high", "gpt-6-astra", "robo-agp-two-pair-assembly-gpt6astra-high", "GPT-6 Astra (high effort, Codex)", "match"),
        ("twopair_sol56", "gpt-5-6-sol", "robo-agp-two-pair-assembly-gpt56sol-high", "GPT-5.6 Sol (high effort, Codex)", "match"),
        ("twopair_opus5", "claude-opus-5", "robo-agp-two-pair-assembly-opus5-high", "Claude Opus 5 (high effort, Claude Code)", "match"),
        ("twopair_fable51", "claude-fable-5-1", "robo-agp-two-pair-assembly-fable51-high", "Claude Fable 5.1 (high effort, Claude Code)", "below"),
    ]:
        c = C[cell]
        if cell == "twopair_fable51":
            ev = (f"{label} assembled both pairs in 3 of 5 trials in the paper's Table 2; the repository logs four of them (3 of 4). "
                  "The human demonstration assembles both pairs.")
            extra = ("The fifth, failed trial is unreleased and has no token record, so compute is the four logged trials over three "
                     "successes and understates the per-success cost by roughly a quarter. Cache writes are not split out for these runs; "
                     "the logged input excludes cache reads and is charged in full. ")
        else:
            ev = (f"{label} assembled both pairs in {c['successes']} of {c['attempts']} trials (paper Table 2). "
                  "The human demonstration assembles both pairs.")
            extra = ""
        if cell == "twopair_opus5":
            extra = "Token totals include Claude Code's Haiku helper calls, charged at Opus's coefficient. "
        r = base(pid, "twopair", mid, cell, perf, ev, "twopair", "demo",
                 extra + f"Human time is the active span of the 13.9 s overhead demonstration video, one person, one attempt, who knew the pairings. "
                 f"Robot took {robot_min(cell)} min per success. " + std_note)
        r["source_record"] = (f"{JIA} Table 2; {REPO} agp/PROMPT_twopairs_left.md, agp/paper_runs/table2_metrics.csv, agp/paper_runs/twopairs_*/results.csv, "
                              f"snapshots/b01/labels.csv; {HF} reference/20260910_v3_twopairs/demo_top.mp4; performance: {JIA} Table 2")
        if cell == "twopair_fable51":
            r["ai_cost_usd"], r["ai_cost_basis"], r["ai_cost_date"] = "", "not_available", ""
    # Sol pyramid
    c = C["pyramid_sol56"]
    r = base("robo-agp-pyramid-gpt56sol-high", "pyramid", "gpt-5-6-sol", "pyramid_sol56", "below",
             "GPT-5.6 Sol (high effort, Codex) completed the pyramid in 7 of 10 trials (paper Appendix C Table 8), against 10 of 10 for GPT-6 Astra. "
             "The human baseline assumes an ordinary adult builds it correctly by hand.", "pyramid", "from_data",
             f"Only the paper's mean over the 7 successful sessions, 18.86M tokens, is published; the cached share ({c['cached_share']:.4f}) and the per-call "
             "context are transferred from the same model's two-pair runs in the same harness. Failed sessions are not counted. " + GRIP)
    r.update(compute_evidence="derived_assumed_inputs", compute_statistic="mean", compute_subset="successful", ai_attempts="7",
             source_record=f"{JIA} Appendix C Table 8; donor: {REPO} agp/paper_runs/table2_metrics.csv GPT-5.6 Sol rows; performance: {JIA} Table 8")
    # AA-Robotics collection row
    c = C["aa_robotics_astra"]
    r = dict.fromkeys(header, "")
    r.update(point_id="robo-aa-robotics-v01-collection-gpt6astra", task="AA-Robotics v0.1: eight tabletop arm tasks",
             task_category="physical_tasks",
             task_description=("Using a small six-axis robot arm with a gripper and four cameras, do eight everyday tabletop jobs: press a button, "
                               "put a toy inside a marked rectangle, pour a drink into a cup, put four blocks in a box and close the lid, fit "
                               "blocks into a shape board to match a picture, write \"hello world\" in a box with a marker, build the tallest "
                               "free-standing foam-block tower, and measure a box to within 2 mm."),
             model_id="gpt-6-astra", compute_scope="inference", compute_flops=f"{sig(c['flops'], 6):.6g}",
             compute_flops_low=f"{sig(c['flops_lo'], 6):.6g}", compute_flops_high=f"{sig(c['flops_hi'], 6):.6g}", human_skill="typical",
             human_time_scope="task_performance", human_time="20", performance_vs_human="below",
             comparison_issues="different_inputs_or_tools", compute_evidence="derived_assumed_inputs", human_time_evidence="source_estimate",
             performance_evidence=("GPT-6 Astra (high effort, Codex) scored 69.4 of 100 averaged over the eight tasks, with partial credit; it passed "
                                   "four outright and scored 0 on measuring the box. A person is assumed to pass all eight."),
             human_time_statistic="mean", human_time_subset="not_applicable", human_attempts="not_applicable",
             human_time_source=f"{AA}; {NOTE}#aa-robotics", compute_method="params_tokens", compute_statistic="mean", compute_subset="all",
             ai_attempts="", compute_source=f"{AA}; {NOTE}#aa-robotics", tokens=f"{round(c['tokens'])}",
             tokens_accounting="input_cache_creation_output", source_dataset="AA-Robotics v0.1 (Artificial Analysis)",
             source_record=f"{AA} results table and cost and time statements, 2026-10-14; performance: same",
             notes=(f"Only the average cost per task, $16.36, is published. It is converted at {c['flops_per_usd']:.3g} FLOP per list-price dollar, "
                    "the ratio over the Agent-as-Policy GPT-6 Astra high trials in the same Codex harness. AA's statement that 70% of all models' spend "
                    f"is input would give {c['alt_flops_70pct']:.2g} instead. The human time is AA's unexplained 'human average of 20 seconds' "
                    "across the tasks; the models averaged about 30 minutes per task."),
             ai_cost_usd="16.36", ai_cost_basis="reported", ai_cost_date="2026-10-14", human_cost_basis="not_available",
             attention_context=f"{round(c['ctx'])}", attention_ratio=f"{round(c['ratio'], 4):g}",
             task_id="robo-aa-robotics-v01-collection", frontier="")
    rows.append(r)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\r\n"); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
