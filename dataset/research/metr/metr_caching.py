#!/usr/bin/env python3
"""Recomputation of the 283 METR time-horizon rows with prompt caching credited
(merged 2026-12-22).

The rule: a row's compute is what the task would cost if it were run in the most sensible,
cost-efficient way, so a run is not charged for caching its operator did not use. Where the
cached share has to be estimated, the central takes the most reasonable estimate and the low
and high carry the spread between the defensible readings.

Recipe, per run i with counted (cache-inclusive) total C_i and generated
output O_i (reasoning included):

  D_i = min(C_i - O_i, sqrt(2 (C_i - O_i) n))   input-side dialog, cached
  T_i = D_i + O_i                                every generated token takes one pass
  N_i = min(D_i / 2, 200,000)                    attended context
  row: P = mean_i T_i, N_bar = sum T_i N_i / sum T_i
  compute_flops = 2 N_active P + 4 L d N_bar P;  tokens = P (input_cache_creation_output)

n = 1,269 is the Terminal-Bench 2.1 constant inverted on the input side,
n = U^2 / (2 (U + R)) per submission (U uncached input, R cache reads), the
convention that matches sqrt(2 (C - O) n). Its 10th and 90th percentiles,
857 and 6,826, are the bar's ends.

O_i: the run's own billing where the run carries one and the rate card is
known (DeepSeek-R1), at the no-cache reading o = (q - p_in)/(p_out - p_in),
which the billing (at or above the input price) shows is the reading that
applies. Otherwise transferred as a power law O = A C^b fitted on a donor
alias's billed HCAST runs: the same model's TH1.0 alias where one exists, a
same-vendor predecessor otherwise, and for the three reasoning aliases with no
billed donor (GPT-5 (Inspect), GPT-5.3-Codex, gpt-oss-120b) the median over
the five billed reasoning aliases of their fits at the run's C, with the
25th and 75th percentile of those five fits as the ends. A single-donor
transfer takes the donor's 25th and 75th percentile residuals as its ends.

The bar takes the extremes over the n ends and the O ends, with the
active-parameter band and the attention shape the shape rule derives from it.

Stage 1 (needs the gitignored METR exports in agent-work/sources/metr/) writes
metr-output-runs.csv and metr-output-donors.csv beside this script; without the
exports it keeps the two files already here. Stage 2 reads only those two files
and a points.csv, and writes changes.csv, rows.csv and summary.txt to
agent-work/derived/metr-caching/. It recomputes from the September rows
(tokens_accounting = source_total) and guards against their recipe, so it runs on
points.csv as it stood before the merge, commit 929173a:

  git show 929173a:dataset/points.csv > /tmp/points-929173a.csv
  python3 metr_caching.py /tmp/points-929173a.csv

Python 3.9+ standard library only.
"""

import ast
import csv
import json
import math
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = REPO / "agent-work" / "derived" / "metr-caching"
DATASET = REPO / "dataset"
RESEARCH = DATASET / "research"
EXPORTS = REPO / "agent-work" / "sources" / "metr" / "eval-analysis-public" / "reports"
sys.path.insert(0, str(RESEARCH / "attention-correction"))
sys.path.insert(0, str(RESEARCH / "frontier"))
sys.path.insert(0, str(RESEARCH / "compute-range"))
from architectures import family_for, shape_from_active  # noqa: E402
from frontier import derive  # noqa: E402
from compute_range import TB21_SUBMISSIONS, quantile  # noqa: E402

CAP = 200000.0
N_SEP = 2800.0     # the constant the current rows were built with (guard only)

# Rate cards (USD per million: input, output), from metr_billing_rebuild.py,
# except GPT-4o. Its TH1.0 HCAST billing is bimodal: about 80% of runs bill at
# 5.1 to 6.1 USD per million counted tokens, the gpt-4o-2024-05-13 card of
# 5.00/15.00, and about 10% at 1.7 to 2.6, the later 2.50/10.00 card with
# caching. Reading every run at 2.50/10.00 makes the upper mode look like 38%
# output. The donor fit uses the upper mode (q >= 4) at 5.00/15.00.
CARDS = {
    "o1": (15.00, 60.00), "o1-preview": (15.00, 60.00),
    "DeepSeek-R1": (0.55, 2.19), "Gemini 2.5 Pro Preview": (1.25, 10.00),
    "Kimi K2 Thinking": (0.60, 2.50), "GPT-4o": (5.00, 15.00),
    "Claude 3.5 Sonnet (New)": (3.00, 15.00), "Claude 3.7 Sonnet": (3.00, 15.00),
    "Claude Opus 4.5": (5.00, 25.00),
}
REASONING_DONORS = ["o1", "o1-preview", "DeepSeek-R1", "Gemini 2.5 Pro Preview",
                    "Kimi K2 Thinking"]
# Row alias -> donor alias, or "pooled" for the reasoning-donor median.
DONOR = {
    "o1 (Inspect)": "o1",
    "GPT-4o (Inspect)": "GPT-4o",
    "Claude 3.5 Sonnet (New) (Inspect)": "Claude 3.5 Sonnet (New)",
    "Claude 3.7 Sonnet (Inspect)": "Claude 3.7 Sonnet",
    "Claude Opus 4.6 (Inspect)": "Claude Opus 4.5",
    "Gemini 3 Pro": "Gemini 2.5 Pro Preview",
    "GPT-5 (Inspect)": "pooled",
    "GPT-5.3-Codex": "pooled",
    "gpt-oss-120b": "pooled",
}
OWN_BILLING = {"DeepSeek-R1"}
DONOR_MIN_PRICE = {"GPT-4o": 4.0}

NO_CACHING_OFFERED = {
    "GPT-4 0314": "no cached tier ever existed for gpt-4-0314; OpenAI's prompt "
                  "caching (October 2024) covered GPT-4o and later models only",
}

FIELDS = ["tokens", "tokens_accounting", "compute_flops", "compute_flops_low",
          "compute_flops_high", "attention_context", "attention_ratio"]


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write(name, rows):
    d = HERE if name.startswith("metr-output-") else OUT
    d.mkdir(parents=True, exist_ok=True)
    with (d / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def constant():
    ns = []
    for _, u, r, _, t in TB21_SUBMISSIONS:
        U, R = u / t, r / t
        ns.append(U * U / (2.0 * (U + R)))
    return statistics.median(ns), quantile(ns, 0.10), quantile(ns, 0.90)


def per_run():
    """point_id -> list of (run_id, counted total), from the two METR notes."""
    out = {}
    text = (RESEARCH / "metr" / "metr.md").read_text(encoding="utf-8")
    for sec in re.split(r"\n## ", text)[1:]:
        pid = sec.split("\n", 1)[0].strip()
        ids = re.search(r"Run IDs: ([^\n]+?)\.\n", sec)
        tok = re.search(r"Native tokens by run, in that order: ([^\n]+?)\.\n", sec)
        if tok:
            ids = [x.strip() for x in ids.group(1).split(",")]
            out[pid] = list(zip(ids, [float(x) for x in tok.group(1).split(",")]))
    text = (RESEARCH / "metr" / "metr-expanded.md").read_text(encoding="utf-8")
    for sec in re.split(r"\n## ", text)[1:]:
        pid = sec.split("\n", 1)[0].strip()
        m = re.search(r"Native run tokens: (\[.*?\])\. Sum", sec)
        if m:
            out[pid] = [(i, float(t)) for i, t in ast.literal_eval(m.group(1))]
    return out


# --- Stage 1: from the exports ----------------------------------------------
def extract(needed_runs):
    if not EXPORTS.exists():
        return False
    recs = []
    for rep in ("time-horizon-1-0", "time-horizon-1-1"):
        with (EXPORTS / rep / "data" / "raw" / "runs.jsonl").open() as f:
            recs.extend(json.loads(line) for line in f)
    # Own billing, DeepSeek-R1 rows.
    idx = {(r["run_id"], r["alias"], r["tokens_count"]): r for r in recs}
    rows = []
    for alias, rid, C in needed_runs:
        r = idx[(rid, alias, C)]
        p_in, p_out = CARDS[alias]
        q = r["generation_cost"] / C * 1e6
        o = min(1.0, max(0.0, (q - p_in) / (p_out - p_in)))
        rows.append({"alias": alias, "run_id": rid, "tokens_count": repr(C),
                     "generation_cost": repr(r["generation_cost"]),
                     "output_share": f"{o:.6f}"})
    write("metr-output-runs.csv", rows)
    # Donor fits, log O = a + b log C on billed HCAST runs with positive output.
    donors = []
    for alias, (p_in, p_out) in CARDS.items():
        xs, ys = [], []
        for r in recs:
            if r["alias"] != alias or r.get("task_source") != "HCAST" \
                    or not r.get("generation_cost") or not r.get("tokens_count"):
                continue
            C = r["tokens_count"]
            q = r["generation_cost"] / C * 1e6
            if q < DONOR_MIN_PRICE.get(alias, 0.0):
                continue
            o = (q - p_in) / (p_out - p_in)
            if o > 0:
                xs.append(math.log(C))
                ys.append(math.log(min(o, 1.0) * C))
        mx, my = statistics.mean(xs), statistics.mean(ys)
        b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
        a = my - b * mx
        res = [y - a - b * x for x, y in zip(xs, ys)]
        donors.append({"alias": alias, "runs": len(xs), "a": f"{a:.6f}", "b": f"{b:.6f}",
                       "resid_q25": f"{quantile(res, 0.25):.6f}",
                       "resid_q75": f"{quantile(res, 0.75):.6f}"})
    write("metr-output-donors.csv", donors)
    return True


# --- Stage 2 ------------------------------------------------------------------
def main():
    n_c, n_lo, n_hi = constant()
    n_c = float(round(n_c))
    _, models = read_csv(DATASET / "models.csv")
    _, points = read_csv(Path(sys.argv[1]) if len(sys.argv) > 1 else DATASET / "points.csv")
    by_id = {m["model_id"]: m for m in models}
    runs_by_pid = per_run()

    metr = [r for r in points if r["tokens_accounting"] == "source_total"
            and "METR/eval-analysis-public" in r["compute_source"]]
    assert len(metr) == 283, len(metr)

    def alias(r):
        return re.search(r"alias=([^;]+)", r["source_record"]).group(1).strip()

    needed = [(alias(r), rid, c) for r in metr if alias(r) in OWN_BILLING
              for rid, c in runs_by_pid[r["point_id"]]]
    extract(needed)
    _, own = read_csv(HERE / "metr-output-runs.csv")
    own = {(x["alias"], x["run_id"]): float(x["output_share"]) for x in own}
    _, dl = read_csv(HERE / "metr-output-donors.csv")
    fits = {x["alias"]: tuple(float(x[k]) for k in ("a", "b", "resid_q25", "resid_q75"))
            for x in dl}

    def fit(d, C):
        a, b, _, _ = fits[d]
        return math.exp(a + b * math.log(C))

    def output(a_row, rid, C):
        """(central, low, high) generated output of one run."""
        if a_row in OWN_BILLING:
            o = own[(a_row, rid)] * C
            return o, o, o
        d = DONOR[a_row]
        if d == "pooled":
            v = [fit(x, C) for x in REASONING_DONORS]
            c, lo, hi = statistics.median(v), quantile(v, 0.25), quantile(v, 0.75)
        else:
            c = fit(d, C)
            lo, hi = c * math.exp(fits[d][2]), c * math.exp(fits[d][3])
        return tuple(min(x, C) for x in (c, lo, hi))

    def geometry(runs, outs, n):
        T, ctx = [], []
        for (_, C), O in zip(runs, outs):
            D = min(C - O, math.sqrt(2.0 * (C - O) * n))
            T.append(D + O)
            ctx.append(min(D / 2.0, CAP))
        P = sum(T) / len(T)
        return P, sum(t * x for t, x in zip(T, ctx)) / sum(T)

    def sep16_context(C):
        T = min(C, math.sqrt(2.0 * C * N_SEP))
        return T * (max(0.0, C - T) / 3.0 + T / 2.0) / C

    detail, kept, long_changes, new_cells = [], [], [], {}
    for r in metr:
        pid, a = r["point_id"], alias(r)
        model = by_id[r["model_id"]]
        N = float(model["active_parameters"])
        N_lo, N_hi = num(model["active_parameters_low"]), num(model["active_parameters_high"])
        L, d = int(model["attention_layers"]), int(model["attention_width"])
        est = model["attention_basis"] == "estimated"
        fam = family_for(model["company"])
        C = float(r["tokens"])
        runs = runs_by_pid[pid]
        assert abs(sum(c for _, c in runs) / len(runs) / C - 1) < 1e-6, pid

        def term(n_active, ctx, proc):
            lay, wid = shape_from_active(n_active, fam) if est else (L, d)
            return 2.0 * n_active * proc + 4.0 * lay * wid * ctx * proc

        old = float(r["compute_flops"])
        assert abs(term(N, sep16_context(C), C) / old - 1) < 2e-3, pid
        if a in NO_CACHING_OFFERED:
            kept.append({"point_id": pid, "alias": a, "model_id": r["model_id"],
                         "counted_tokens": f"{C:.6g}", "compute_flops": r["compute_flops"],
                         "frontier": r["frontier"], "reason": NO_CACHING_OFFERED[a]})
            continue

        outs = [output(a, rid, c) for rid, c in runs]
        oc = [o[0] for o in outs]
        P, ctx = geometry(runs, oc, n_c)
        new = term(N, ctx, P)
        ratio = 2.0 * L * d * ctx / N
        ends = [geometry(runs, [o[k] for o in outs], nn) for k in (1, 2) for nn in (n_lo, n_hi)]
        has_param = N_lo is not None and N_hi is not None
        lo = min([term(N_lo if has_param else N, c, p) for p, c in ends] + [new])
        hi = max([term(N_hi if has_param else N, c, p) for p, c in ends] + [new])
        newvals = {"tokens": repr(round(P, 3)), "tokens_accounting": "input_cache_creation_output",
                   "compute_flops": repr(new), "compute_flops_low": repr(lo),
                   "compute_flops_high": repr(hi),
                   "attention_context": f"{ctx:.6g}", "attention_ratio": f"{ratio:.4f}"}
        changed = []
        for k in FIELDS:
            if k == "tokens_accounting":
                same = r[k] == newvals[k]
            else:
                ov, nv = num(r[k]), float(newvals[k])
                tol = 5e-4 if k.startswith("attention") else 1e-6
                same = ov is not None and abs(nv / ov - 1) <= tol
            if not same:
                changed.append(k)
                long_changes.append({"point_id": pid, "column": k, "old": r[k], "new": newvals[k]})
        if "compute_flops" in changed:
            new_cells[pid] = newvals["compute_flops"]
        O_mean = sum(oc) / len(oc)
        detail.append({
            "point_id": pid, "alias": a, "model_id": r["model_id"],
            "source_dataset": r["source_dataset"], "runs": len(runs),
            "output_basis": "own_billing" if a in OWN_BILLING else
                            ("reasoning_donors" if DONOR[a] == "pooled" else "donor:" + DONOR[a]),
            "counted_tokens": f"{C:.6g}", "output_tokens": f"{O_mean:.6g}",
            "output_share": f"{O_mean / C:.4f}",
            "processed_positions": f"{P:.6g}", "processed_fraction": f"{P / C:.4f}",
            "compute_flops_old": r["compute_flops"], "compute_flops_new": repr(new),
            "factor": f"{new / old:.4f}",
            "bar_ratio_old": f"{float(r['compute_flops_high']) / float(r['compute_flops_low']):.3f}",
            "bar_ratio_new": f"{hi / lo:.3f}",
            "cells_changed": " ".join(changed),
        })

    # --- Frontier ---------------------------------------------------------------
    tags_old, rec_old = derive(points)
    sub = [dict(r, compute_flops=new_cells.get(r["point_id"], r["compute_flops"])) for r in points]
    tags_new, rec_new = derive(sub)
    old_by, new_by = {r["point_id"]: r for r in points}, {r["point_id"]: r for r in sub}
    fr = []
    for task, ro in rec_old.items():
        wo, wn = ro["winner"], rec_new[task]["winner"]
        if wo != wn:
            fr.append({"task_id": task, "human_time": new_by[wn or wo]["human_time"],
                       "winner_old": wo or "",
                       "winner_old_flops": old_by[wo]["compute_flops"] if wo else "",
                       "winner_new": wn or "",
                       "winner_new_flops": new_by[wn]["compute_flops"] if wn else ""})
    for pid in tags_new:
        if tags_new[pid] != tags_old[pid]:
            long_changes.append({"point_id": pid, "column": "frontier",
                                 "old": tags_old[pid], "new": tags_new[pid]})
    long_changes.sort(key=lambda x: (x["point_id"], x["column"]))
    write("changes.csv", long_changes)
    write("rows.csv", detail)
    write("unchanged-no-caching.csv", kept)
    write("frontier-changes.csv", fr)

    # --- Summary ------------------------------------------------------------------
    S = []
    S.append(f"n (input side, TB2.1): median {n_c:.0f}, ends {n_lo:.1f} and {n_hi:.1f}")
    for k, v in sorted(fits.items()):
        S.append(f"  donor {k:26s} O = exp({v[0]:.3f}) C^{v[1]:.3f}; resid q25/q75 x{math.exp(v[2]):.2f}/x{math.exp(v[3]):.2f}")
    moved = [x for x in detail if "compute_flops" in x["cells_changed"].split()]
    S.append(f"rows: {len(metr)}; left as run: {len(kept)}; recomputed: {len(detail)}; "
             f"central changes: {len(moved)}")
    fac = [float(x["factor"]) for x in detail]
    big = [f for f in fac if abs(f - 1) > 0.01]
    S.append("factor, all 277: median %.3f min %.3f max %.3f" % (statistics.median(fac), min(fac), max(fac)))
    S.append("factor, %d rows moving >1%%: median %.3f; rising: %d"
             % (len(big), statistics.median(big), sum(1 for f in big if f > 1)))
    by_alias = {}
    for x in detail:
        by_alias.setdefault(x["alias"], []).append(x)
    for k, v in sorted(by_alias.items()):
        S.append(f"  {k:36s} rows {len(v):3d}  median factor "
                 f"{statistics.median(float(x['factor']) for x in v):.3f}  median output share "
                 f"{statistics.median(float(x['output_share']) for x in v):.3f}  median P/C "
                 f"{statistics.median(float(x['processed_fraction']) for x in v):.3f}")
    bo = [float(x["bar_ratio_old"]) for x in detail]
    bn = [float(x["bar_ratio_new"]) for x in detail]
    S.append("bar high/low: old median %.2f max %.2f; new median %.2f max %.2f"
             % (statistics.median(bo), max(bo), statistics.median(bn), max(bn)))
    widest = max(detail, key=lambda x: float(x["bar_ratio_new"]))
    S.append(f"widest bar: {widest['point_id']} {widest['bar_ratio_new']}")
    S.append(f"tasks whose frontier row changes hands: {len(fr)}")
    for x in fr:
        S.append(f"  {x['task_id']}: {x['winner_old']} -> {x['winner_new']}")

    def med(rows, tags, hcast_only):
        v = [float(r["compute_flops"]) / float(r["human_time"]) for r in rows
             if tags[r["point_id"]] == "yes" and r["compute_scope"] == "inference"
             and (not hcast_only or "HCAST" in r["source_dataset"])]
        return statistics.median(v), len(v), sum(1 for x in v if x > 1e13) / len(v)
    for label, h in (("HCAST frontier", True), ("all inference frontier rows", False)):
        mo, no, so = med(points, tags_old, h)
        mn, nn, sn = med(sub, tags_new, h)
        S.append(f"{label}: median FLOP per human-second {mo:.3g} ({no}) -> {mn:.3g} ({nn}); "
                 f"share above 1e13 {so:.3f} -> {sn:.3f}")
    text = "\n".join(S)
    print(text)
    (OUT / "summary.txt").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
