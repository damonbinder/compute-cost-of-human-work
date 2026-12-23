"""Candidate rows from METR's Q4 2026 capability update (TH2 verifiable families).

    python3 -I dataset/research/metr-th2-q4-2026/metr_th2_rows.py \
        --figdir <dir holding fig20.json fig14.json fig57.json fig58.json> \
        --out-candidates agent-work/candidates/metr-th2-q4-2026.csv \
        --out-models agent-work/candidates/metr-th2-q4-2026-models.csv \
        --out-derived agent-work/derived/metr-th2-q4-2026

Dependencies: Python 3.9+ standard library, plus the dataset's own
research/attention-correction/architectures.py and
research/compute-range/compute_range.py (imported for the shape rule and the
new-tokens-per-call percentiles). Run from the repository root.

Inputs are the figure data files linked under each figure of
https://metr.org/blog/2026-11-20-q4-2026-capability-update/ (retrieved
2026-11-25), saved under these names:

  fig20.json  /assets/images/q4-2026-capability-update/fd650b9c4a3406c9.json
              Figure 20, "Success Rate & Logistic Fits: TH2 Verifiable Tasks":
              per model, task and (score threshold, human minutes) point, the
              share of the model's runs reaching it. The threshold set used here.
  fig14.json  /assets/images/q4-2026-capability-update/e303ad64c3708857.json
              Figure 14: per task and model, the model's mean final score.
              Used only to check which Figure 57 panels reproduce task scores.
  fig57.json  /assets/images/q4-2026-capability-update/3899b1f2ac6619cc.json
              Figure 57: per family panel and model, mean (over runs and the
              family's tasks) best score so far against tokens used per run.
  fig58.json  /assets/images/q4-2026-capability-update/fe5f1999eeec0af5.json
              Figure 58: the same curves against inference cost in USD, priced
              by METR at list prices of 2026-10-02 with input, output, cache
              reads and cache writes priced separately.

Method, per (family, threshold, model); the note is
research/metr-th2-q4-2026/metr-th2-q4-2026.md.
  C   tokens at which the model's Figure 57 curve first reaches the score
      (the counted total: input + output + cache reads + cache writes).
  q   Figure 58 cost at the same score divided by C: METR's price per
      counted token for that model at that point.
  f   processed fraction from q and the model's rate card, by the inversion
      of research/metr/cache-accounting.md:
      f = (q - p_cache) / (p_in - p_cache + beta (p_out - p_in)), beta 0.3191.
  P   = f C processed positions; cache reads = C - P; alpha = (C - P) / P.
  N   = min(alpha * 2800, P / 2, 200000), the cache-implied mean prefix.
  FLOP = P (2 N_active + 4 L d_attn N).
Low/high rerun the same at the model's active-parameter ends (shape from the
rule where attention_basis is estimated) and at n = the 10th/90th percentile
new-tokens-per-call constant, as research/compute-range/compute-range.md does.
"""

import argparse
import csv
import json
import math
import os
import sys
from collections import OrderedDict, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DATASET = os.path.join(ROOT, "dataset")
sys.path.insert(0, os.path.join(DATASET, "research", "attention-correction"))
sys.path.insert(0, os.path.join(DATASET, "research", "compute-range"))
from architectures import family_for, shape_from_active  # noqa: E402
from compute_range import step_tokens  # noqa: E402

NOTE = "research/metr-th2-q4-2026/metr-th2-q4-2026.md"
POST = "https://metr.org/blog/2026-11-20-q4-2026-capability-update/"
FIGURL = "https://metr.org/assets/images/q4-2026-capability-update/"
F20, F14, F57, F58 = (FIGURL + "fd650b9c4a3406c9.json", FIGURL + "e303ad64c3708857.json",
                      FIGURL + "3899b1f2ac6619cc.json", FIGURL + "fe5f1999eeec0af5.json")

N_NEW = 2800.0      # research/attention-correction.md#cache-implied-context
CAP = 200000.0
BETA = 0.3191       # research/metr/cache-accounting.md, median TB2.1 output share of new tokens
MATCH_LO = 0.85     # agent-work/DECISIONS.md, match band on a ratio-type metric
BELOW_FLOOR = 0.5   # COLUMNS.md: below needs at least about half the human's score

# Rate cards in force on 2026-10-02, USD per million: input, cache read, output.
# Anthropic: https://platform.claude.com/docs/en/about-claude/pricing (retrieved 2026-11-25).
# OpenAI: dataset/research/cost/list-prices.csv rows for these model_ids (sheet in force 2026-10-02).
PRICES = {
    "claude-opus-4-1": (15.00, 1.50, 75.00),
    "claude-opus-4-5": (5.00, 0.50, 25.00),
    "claude-opus-4-6": (5.00, 0.50, 25.00),
    "claude-opus-4-7": (5.00, 0.50, 25.00),
    "claude-opus-4-8": (5.00, 0.50, 25.00),
    "claude-opus-5": (5.00, 0.50, 25.00),
    "claude-opus-5-5": (4.00, 0.20, 20.00),
    "claude-fable-5": (10.00, 1.00, 50.00),
    "claude-fable-5-1": (10.00, 0.25, 50.00),
    "gpt-4o-metr": (2.50, 1.25, 10.00),
    "o1-metr": (15.00, 7.50, 60.00),
    "gpt-5-metr": (1.25, 0.125, 10.00),
    "gpt-5.4-2026-03-05": (2.50, 0.25, 15.00),
    "gpt-5-5": (5.00, 0.50, 30.00),
    "gpt-5-6-sol": (4.00, 0.40, 20.00),   # promotional rate in force 2026-08-21 to at least 2026-11-21
    "gpt-6-astra": (10.00, 1.00, 50.00),
}

MODELS = OrderedDict([  # METR label -> (model_id, point-id tag)
    ("GPT-4o", ("gpt-4o-metr", "gpt4o")), ("o1", ("o1-metr", "o1")),
    ("GPT-5", ("gpt-5-metr", "gpt5")), ("Claude Opus 4.1", ("claude-opus-4-1", "opus41")),
    ("Claude Opus 4.5", ("claude-opus-4-5", "opus45")), ("Claude Opus 4.6", ("claude-opus-4-6", "opus46")),
    ("GPT-5.4", ("gpt-5.4-2026-03-05", "gpt54")), ("Claude Opus 4.7", ("claude-opus-4-7", "opus47")),
    ("GPT-5.5", ("gpt-5-5", "gpt55")), ("Claude Opus 4.8", ("claude-opus-4-8", "opus48")),
    ("Claude Fable 5", ("claude-fable-5", "fable5")), ("GPT-5.6 Sol", ("gpt-5-6-sol", "gpt56sol")),
    ("Claude Opus 5", ("claude-opus-5", "opus5")), ("Claude Fable 5.1", ("claude-fable-5-1", "fable51")),
    ("GPT-6 Astra", ("gpt-6-astra", "gpt6astra")), ("Claude Opus 5.5", ("claude-opus-5-5", "opus55")),
])

# Proposed registry row for the one model not in dataset/models.csv. Identical to the
# proposal already made in agent-work/candidates/vals-tbscience-2026-11-models.csv
# (research/model-priors/pricing-crosscheck.md method); repeated so the merge sees one value.
OPUS55 = OrderedDict([
    ("model_id", "claude-opus-5-5"), ("model", "Claude Opus 5.5"), ("company", "Anthropic"),
    ("model_release_date", "2026-09-22"),
    ("model_release_source", "https://www.vals.ai/models/anthropic_claude-opus-5-5 (Vals AI model table, release_date)"),
    ("flops_per_token", "152000000000.0"), ("flops_per_token_method", "two_active_parameters"),
    ("active_parameters", "76000000000.0"), ("active_parameters_basis", "estimated"),
    ("active_parameters_low", "34000000000.0"), ("active_parameters_high", "200000000000.0"),
    ("encoder_parameters", "not_applicable"), ("encoder_parameters_basis", "not_applicable"),
    ("decoder_parameters", "not_applicable"), ("decoder_parameters_basis", "not_applicable"),
    ("parameter_source", "research/model-priors/pricing-crosscheck.md; research/vals-tbscience-2026-11/vals-tbscience-2026-11.md#model-records; research/attention-correction.md#model-architectures"),
    ("notes", "PROPOSED. Same row as the vals-tbscience-2026-11 candidate proposal. 76B active is a within-lab price-ratio transfer from claude-opus-5 (100B): blended list price 2.94 against 3.85 USD per million on Vals AI's model table, ratio 0.764; square-root and 1.5-power readings 87.4B and 66.7B. Range carries the anchor's 45-260B at face value. No architecture disclosed. Grade C. Anthropic's rate card gives 4.00/0.20/20.00 against Opus 5's 5.00/0.50/25.00, an input-price ratio of 0.80."),
    ("attention_layers", "51"), ("attention_width", "9344"), ("attention_basis", "estimated"),
])

# Family panels of Figure 57. A family whose tasks share one threshold schedule is one
# collection unit; Earthborne's two tasks have different times and take the mean.
FAMILIES = OrderedDict([
    ("Train a program", dict(
        slug="train-a-program", tag="trainprog", tasks=["train_a_program/program_1_budget"],
        name="Train a network to reproduce a program (METR TH2)", category="coding",
        desc="Train a neural network that reproduces the input-output behavior of a given program, scored on held-out inputs; the task is reaching score {s} on METR's 0-1 scale.",
        evidence="source_estimate")),
    ("Reverse Conway", dict(
        slug="reverse-conway", tag="revconway",
        tasks=["reverse_conway/all_levels", "reverse_conway/all_levels_offline"],
        name="Reverse Conway's Game of Life (METR TH2, both variants)", category="mathematics_puzzles",
        desc="Find starting boards that evolve into given target patterns under Conway's Game of Life, across all levels, averaged over the internet-allowed and offline variants; the task is reaching score {s} on METR's 0-1 scale.",
        evidence="task_timings")),
    ("Dominion-like", dict(
        slug="dominion-like", tag="dominion", tasks=["dominion_like/19", "dominion_like/19_budgeted"],
        name="Play a Dominion-like deckbuilding game (METR TH2, both variants)", category="games",
        desc="Play a Dominion-like deckbuilding card game, averaged over the standard and token-budgeted variants; the task is reaching score {s} on METR's 0-1 scale.",
        evidence="source_estimate")),
    ("Earthborne Rangers", dict(
        slug="earthborne-rangers", tag="earthborne",
        tasks=["earthborne_rangers/cheesable", "earthborne_rangers/hard"],
        name="Play Earthborne Rangers (METR TH2, both variants)", category="games",
        desc="Play the cooperative resource-management card game Earthborne Rangers through a text interface, averaged over its exploitable and hard variants; the task is reaching score {s} on METR's 0-1 scale.",
        evidence="source_estimate")),
    ("Budget nanoGPT", dict(
        slug="budget-nanogpt", tag="nanogpt",
        tasks=["budget_nanogpt/budget_nanogpt_5845e94", "budget_nanogpt/budget_nanogpt_5845e94_16h"],
        name="Speed up a NanoGPT training run (METR TH2, both variants)", category="coding",
        desc="Speed up the NanoGPT speedrun's language-model training recipe from record #78 on an 8xH100 node, averaged over the standard and 16-hour variants; the task is reaching score {s}, a fractional speedup over the starting record.",
        evidence="source_estimate")),
    ("AZsPCs", dict(
        slug="azspcs", tag="azspcs", tasks=None,
        name="Al Zimmermann's Programming Contests (METR TH2, 15 contests)", category="mathematics_puzzles",
        desc="Produce solutions to a past Al Zimmermann's Programming Contest, a multi-month heuristic optimization competition, averaged over 15 contests; the task is reaching score {s} on METR's per-contest 0-1 scale.",
        evidence="source_estimate")),
])
WITHHELD_PANELS = {
    "Slay the Spire 20-game win rate": "Figure 57's curve does not measure the task score: its final mean is 0.0042 for GPT-5.5 and 0.233 for GPT-6 Astra against Figure 14 means of 0.200 and 0.474, and Figure 20 has every one of GPT-5.5's runs above 0.15.",
    "Minecraft bot": "Figure 57's curve does not measure the task score: its final mean is 0.131 for Opus 5.5 and 0.129 for GPT-6 Astra, while Figure 15 has every run of both at or above 0.175.",
}


def load(path):
    with open(path) as fh:
        return json.load(fh)


def first_at(curve, s):
    """First (x, score) on the curve whose mean best score is at least s."""
    for x, sc in curve:
        if sc >= s - 1e-9:
            return x
    return None


def fmt(x):
    return repr(float(x))


def g(x):
    return "%.4g" % x


def flops_at(model, P, ctx, n_active=None):
    na = float(model["active_parameters"]) if n_active is None else n_active
    if model["attention_basis"] == "estimated" and n_active is not None:
        L, W = shape_from_active(na, family_for(model["company"]))
    else:
        L, W = int(model["attention_layers"]), float(model["attention_width"])
    return P * (2.0 * na + 4.0 * L * W * ctx), 2.0 * L * W * ctx / na


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--figdir", required=True)
    ap.add_argument("--out-candidates", required=True)
    ap.add_argument("--out-models", required=True)
    ap.add_argument("--out-derived", required=True)
    a = ap.parse_args()

    f20 = load(os.path.join(a.figdir, "fig20.json"))
    f14 = load(os.path.join(a.figdir, "fig14.json"))
    f57 = load(os.path.join(a.figdir, "fig57.json"))
    f58 = load(os.path.join(a.figdir, "fig58.json"))

    with open(os.path.join(DATASET, "points.csv"), newline="") as fh:
        header = next(csv.reader(fh))
    with open(os.path.join(DATASET, "models.csv"), newline="") as fh:
        mrows = list(csv.DictReader(fh))
        mheader = list(mrows[0].keys())
    models = {m["model_id"]: m for m in mrows}
    proposed = []
    if OPUS55["model_id"] not in models:
        models[OPUS55["model_id"]] = dict(OPUS55)
        proposed.append(OPUS55)
    _, n_lo, n_hi = step_tokens()

    # thresholds: Figure 20's (score, minutes) points per task
    thr = defaultdict(set)
    for p in f20["panels"]:
        for r in p["tables"][0]["rows"]:
            thr[r["task"]].add((r["score_threshold"], r["task_time_minutes"]))
    # AZsPCs is absent from Figure 20; every one of its 15 tasks carries (1.0, 10800) in Figure 14.
    az = sorted({r["task"] for r in f14["panels"][0]["tables"][0]["rows"] if r["task"].startswith("azspcs/")})
    for t in az:
        thr[t] = {(r["human_score"], r["human_minutes"]) for r in f14["panels"][0]["tables"][0]["rows"] if r["task"] == t}
    FAMILIES["AZsPCs"]["tasks"] = az

    def curves(fig, xkey):
        out = {}
        for p in fig["panels"]:
            for r in p["tables"][0]["rows"]:
                out.setdefault((p["title"], r["model"]), []).append((r[xkey], r["mean_best_score"]))
        return out
    tok, cost = curves(f57, "tokens"), curves(f58, "cost_usd")

    rows, disp = [], []
    for panel, fam in FAMILIES.items():
        sched = [sorted(thr[t]) for t in fam["tasks"]]
        points = []
        if panel != "Budget nanoGPT":
            if not all(len(s) == len(sched[0]) for s in sched):
                raise SystemExit("schedules differ in length in %s" % panel)
            for col in zip(*sched):
                if len({p[0] for p in col}) != 1:
                    raise SystemExit("threshold mismatch in %s: %s" % (panel, col))
                points.append((col[0][0], sum(p[1] for p in col) / len(col), [p[1] for p in col]))
        else:
            # the 16-hour variant defines only 0.011; the family curve averages both,
            # so only the shared threshold describes the collection.
            main = sorted(thr["budget_nanogpt/budget_nanogpt_5845e94"])
            v16 = sorted(thr["budget_nanogpt/budget_nanogpt_5845e94_16h"])
            points = [(s, m, [m, m2]) for (s, m) in main for (s2, m2) in v16 if s2 == s]
        for label, (mid, mtag) in MODELS.items():
            key = (panel, label)
            if key not in tok:
                continue
            tcur, ccur = tok[key], cost.get(key)
            final = tcur[-1][1]
            model = models[mid]
            for s, minutes, parts in points:
                reached = first_at(tcur, s) is not None
                ratio = final / s
                if reached:
                    target, perf, how = s, "match", "reached"
                elif ratio >= MATCH_LO:
                    target, perf, how = final, "match", "band"
                elif ratio >= BELOW_FLOOR:
                    target, perf, how = final, "below", "below"
                else:
                    disp.append(dict(family=panel, model=label, score=s, minutes=minutes,
                                     disposition="withheld", reason="final mean %.4g is %.2f of the threshold" % (final, ratio)))
                    continue
                C = first_at(tcur, target)
                usd = first_at(ccur, target) if ccur else None
                upper = C == tcur[0][0]
                pin, pc, pout = PRICES[mid]
                q = usd / C * 1e6 if usd else None
                f = (q - pc) / (pin - pc + BETA * (pout - pin)) if q is not None else None
                tid = "metr-th2-%s-score-%s" % (fam["slug"], ("%g" % s).replace(".", "p"))
                pid = "agen-metrth2-%s-s%s-%s" % (fam["tag"], ("%g" % s).replace(".", "p"), mtag)
                rec = dict(family=panel, model=label, model_id=mid, score=s, minutes=minutes,
                           task_minutes=";".join(g(x) for x in parts), how=how, perf=perf,
                           final=final, target=target, counted_tokens=C, cost_usd=usd, q=q, f=f,
                           upper_bound=upper, point_id=pid, task_id=tid)
                if f is None or not (0 < f <= 1):
                    rec["disposition"] = "compute_blank"
                    rec["reason"] = "processed fraction %s outside (0, 1]" % (g(f) if f is not None else "unavailable")
                    disp.append(rec)
                    continue
                P = f * C
                alpha = (C - P) / P
                ctx = min(alpha * N_NEW, P / 2.0, CAP)
                fl, ratio_att = flops_at(model, P, ctx)
                ctx_lo = min(alpha * n_lo, P / 2.0, CAP, ctx)
                ctx_hi = max(min(alpha * n_hi, P / 2.0, CAP), ctx)
                lo_n = float(model["active_parameters_low"]) if model["active_parameters_low"] else float(model["active_parameters"])
                hi_n = float(model["active_parameters_high"]) if model["active_parameters_high"] else float(model["active_parameters"])
                low = min(flops_at(model, P, ctx_lo, lo_n)[0], fl)
                high = max(flops_at(model, P, ctx_hi, hi_n)[0], fl)
                rec.update(P=P, alpha=alpha, ctx=ctx, flops=fl, low=low, high=high,
                           attention_ratio=ratio_att, disposition="candidate")
                disp.append(rec)
                rows.append(build_row(header, fam, rec, model))

    os.makedirs(a.out_derived, exist_ok=True)
    keys = ["family", "model", "model_id", "score", "minutes", "task_minutes", "how", "perf", "final",
            "target", "counted_tokens", "cost_usd", "q", "f", "P", "alpha", "ctx", "attention_ratio",
            "flops", "low", "high", "upper_bound", "point_id", "task_id", "disposition", "reason"]
    with open(os.path.join(a.out_derived, "dispositions.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(disp)
        for panel, why in WITHHELD_PANELS.items():
            w.writerow(dict(family=panel, disposition="family_withheld", reason=why))
    with open(a.out_candidates, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    with open(a.out_models, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=mheader, lineterminator="\r\n")
        w.writeheader()
        w.writerows(proposed)
    print("candidate rows %d; dispositions %d; proposed models %d" % (len(rows), len(disp), len(proposed)))


def build_row(header, fam, r, model):
    s = r["score"]
    seconds = r["minutes"] * 60.0
    tasks = fam["tasks"]
    multi = len(tasks) > 1
    if r["how"] == "reached":
        perf_ev = ("Score threshold %g, the score METR assigns a skilled human at %s minutes. The model's mean best score over its runs%s first reaches %g at the recorded token budget; its mean at the end of its runs is %.4g. Human baseline is METR's (score, time) point, not an observed success rate."
                   % (s, g(r["minutes"]), " and the family's %d tasks" % len(tasks) if multi else "", s, r["final"]))
    else:
        perf_ev = ("Score threshold %g, the score METR assigns a skilled human at %s minutes. The model's mean best score over its runs%s ends at %.4g, %.2f of the threshold, reached at the recorded token budget. Human baseline is METR's (score, time) point."
                   % (s, g(r["minutes"]), " and the family's %d tasks" % len(tasks) if multi else "", r["final"], r["final"] / s))
    notes = []
    if multi:
        notes.append("Collection row: Figure 57 averages the family's %d tasks, so compute and score describe the family, not one task." % len(tasks))
    if fam["slug"] == "earthborne-rangers":
        notes.append("Human time is the mean of the two variants' times, %s minutes." % r["task_minutes"])
    if r["upper_bound"]:
        notes.append("The threshold is already met at the first logged budget, so the token count is an upper bound.")
    notes.append("Processed fraction %.4f of %s counted tokens, inverted from METR's own cost at the same point (%.4g USD per million counted tokens) and the model's rate card." % (r["f"], g(r["counted_tokens"]), r["q"]))
    notes.append("Human baselines and METR's time estimates assume a skilled human using Claude Sonnet 5 for implementation, with internet access.")
    ev = fam["evidence"]
    if ev == "task_timings":
        hstat, hsub, hatt = "point_estimate", "successful", "1"
        hsrc = "%s; %s#human-time" % (F20, NOTE)
        notes.append("METR built this schedule from the higher-scoring of two formal baselines; human_attempts counts that one baseliner.")
    else:
        hstat, hsub, hatt = "point_estimate", "not_applicable", "not_applicable"
        hsrc = "%s; %s#human-time" % (F20 if fam["slug"] != "azspcs" else F14, NOTE)
    issues = "different_inputs_or_tools"
    row = {h: "" for h in header}
    row.update({
        "point_id": r["point_id"],
        "task": "%s, score %g" % (fam["name"], s),
        "task_category": fam["category"],
        "task_description": fam["desc"].format(s="%g" % s),
        "model_id": r["model_id"],
        "compute_scope": "inference",
        "compute_flops": fmt(r["flops"]),
        "compute_flops_low": fmt(r["low"]),
        "compute_flops_high": fmt(r["high"]),
        "human_skill": "expert",
        "human_time_scope": "task_performance",
        "human_time": fmt(seconds),
        "performance_vs_human": r["perf"],
        "comparison_issues": issues,
        "compute_evidence": "derived_assumed_inputs",
        "human_time_evidence": ev,
        "performance_evidence": perf_ev,
        "human_time_statistic": hstat,
        "human_time_subset": hsub,
        "human_attempts": hatt,
        "human_time_source": hsrc,
        "compute_method": "params_tokens",
        "compute_statistic": "point_estimate",
        "compute_subset": "all",
        "ai_attempts": "",
        "compute_source": "%s; %s; %s#compute; research/attention-correction.md" % (F57, F58, NOTE),
        "tokens": fmt(r["P"]),
        "tokens_accounting": "input_cache_creation_output",
        "source_dataset": "METR Q4 2026 capability update / TH2",
        "source_record": "%s; Figure 57 panel '%s', model '%s'; tasks %s; performance: Figures 14 and 20" % (POST, r["family"], r["model"], ", ".join(tasks) if len(tasks) <= 2 else "15 azspcs/* contests"),
        "notes": " ".join(notes),
        "ai_cost_usd": fmt(r["cost_usd"]),
        "ai_cost_basis": "list_price",
        "ai_cost_date": "2026-10-02",
        "human_cost_usd": "",
        "human_cost_basis": "not_available",
        "attention_context": "%.1f" % r["ctx"],
        "attention_ratio": "%.4f" % r["attention_ratio"],
        "task_id": r["task_id"],
        "frontier": "",
    })
    return row


if __name__ == "__main__":
    main()
