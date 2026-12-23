#!/usr/bin/env python3
"""Rows outside the METR time horizons recomputed as sensibly cached runs (merged 2026-12-22).

The rule: a row's compute is what the task would cost if it were run in the most sensible,
cost-efficient way, so a run is not charged for caching its operator did not use. Where the
cached share has to be estimated, the central takes the most reasonable estimate and the low
and high carry the spread between the defensible readings.

So: where the cached structure is known (identical prompts, a measured trajectory) it is
applied with no caching band; where it has to be estimated, the two defensible estimates
bound the bar and the central is their geometric mean.

Reads a points.csv, dataset/models.csv, agent-work/derived/, the gitignored
agent-work/sources/gaia/hal-run-summaries and agent-work/sources/artemis/gaia-donor-rows.csv,
and research/workplace-agents/taubench-count.json. Runs research/artemis/compute_artemis.py
on rewritten donor files. Writes changes.csv, rows.csv and the ARTEMIS reruns to
agent-work/derived/caching/.

It recomputes from the rows as they stood before caching was credited and parses the
source notes as they then read, so it runs against commit 34a24e0:

  git show 34a24e0:dataset/points.csv > /tmp/points-34a24e0.csv
  python3 recompute_cached.py /tmp/points-34a24e0.csv

(the notes it parses are read from the working tree, and some have since been revised; check
out 34a24e0's dataset/research/ alongside if a rerun's parsers fail). Commit 929173a moved
the two ALE-Bench DeepSeek V4.1 Flash rows (dsv41flashmax, dsv41flash1214max) to DeepSeek's
8B-per-prompt, 16B-per-generated split; at the merge their processed tokens were taken from
this script's ALE rule and their compute redone on that split
(research/ale-bench.md#deepseek-v4-1-flash-split). Python 3.9+, standard library.
"""
import csv
import json
import math
import re
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUTDIR = REPO / "agent-work" / "derived" / "caching"
OUTDIR.mkdir(parents=True, exist_ok=True)
DS = REPO / "dataset"
DER = REPO / "agent-work" / "derived"
SRC = REPO / "agent-work" / "sources"
sys.path.insert(0, str(DS / "research" / "attention-correction"))
sys.path.insert(0, str(DS / "research" / "frontier"))
from architectures import family_for, shape_from_active  # noqa: E402
from frontier import derive  # noqa: E402

CAP = 200000.0
# The METR final candidate's cached-run recipe as its note stands at "Last revised 2026-12-22
# 13:08": input-side dialog D = min(C - O, sqrt(2 (C - O) n)), P = D + O (every generated
# token one pass), context min(D/2, 200,000); n = 1,269, bar ends 857.5 and 6,826.2.
import os
N_C, N_LO, N_HI = 1269.0, 857.5, 6826.2
INFO = {}      # per-row figures for the rewritten notes cells



def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


HEADS, POINTS = read_csv(Path(sys.argv[1]) if len(sys.argv) > 1 else DS / "points.csv")
_, MODELS = read_csv(DS / "models.csv")
MODELS = {m["model_id"]: m for m in MODELS}
ROW = {r["point_id"]: r for r in POINTS}


def term(model_id, n_active=None, ctx=0.0):
    """FLOPs per processed position at a context."""
    m = MODELS[model_id]
    n = float(m["active_parameters"]) if n_active is None else n_active
    if m["attention_basis"] == "estimated":
        L, d = shape_from_active(n, family_for(m["company"]))
    else:
        L, d = int(m["attention_layers"]), int(m["attention_width"])
    return 2.0 * n + 4.0 * L * d * ctx


def nband(model_id):
    m = MODELS[model_id]
    lo, hi = num(m["active_parameters_low"]), num(m["active_parameters_high"])
    c = float(m["active_parameters"])
    return (lo or c), (hi or c), (lo is not None)


def ratio(model_id, ctx):
    m = MODELS[model_id]
    n = float(m["active_parameters"])
    return f"{(term(model_id, n, ctx) - 2 * n) / (2 * n):.4f}"


def guard(cond, msg):
    if not cond:
        raise AssertionError(msg)


OUT = {}       # point_id -> dict of new values and detail
LEFT = []      # rows checked and left as run


def put(pid, group, rule, tokens, flops, low, high, ctx=None, acct=None, detail="", spread=""):
    r = ROW[pid]
    d = {"group": group, "rule": rule, "tokens": tokens, "compute_flops": flops,
         "compute_flops_low": low, "compute_flops_high": high, "detail": detail,
         "caching_spread": spread}
    if ctx is not None:
        d["attention_context"] = ctx
        d["attention_ratio"] = ratio(r["model_id"], ctx)
    if acct is None and r["tokens_accounting"] == "input_output":
        acct = "input_cache_creation_output"      # tokens is now the processed count
    if acct:
        d["tokens_accounting"] = acct
    OUT[pid] = d


def linear(pid, group, rule, fc, fl=None, fh=None, acct=None, detail="", spread=""):
    """Context unchanged: tokens and compute scale with the processed count.
    fl, fh are the processed-count factors at the caching bar's ends (None: no band)."""
    r = ROW[pid]
    t = term(r["model_id"], None, float(r["attention_context"] or 0))
    guard(abs(t * float(r["tokens"]) / float(r["compute_flops"]) - 1) < 5e-3, ("repro", pid))
    F = float(r["compute_flops"])
    lo, hi = num(r["compute_flops_low"]), num(r["compute_flops_high"])
    fl = fc if fl is None else fl
    fh = fc if fh is None else fh
    if lo is None and fl == fc and fh == fc:
        nlo = nhi = None
    else:
        nlo = (lo if lo is not None else F) * fl
        nhi = (hi if hi is not None else F) * fh
    put(pid, group, rule, float(r["tokens"]) * fc, F * fc, nlo, nhi, acct=acct,
        detail=detail, spread=spread)


# ===================================================================== GAIA =====
# Per question, from the HAL per-task usage: I gross prompt tokens, O generated, k calls.
#   P_thread = 2 I / k + O        one append-only thread, every prior position read from
#                                 cache, earlier output prefilled once when it re-enters
#   P_metr   = sqrt(2 I n) + O    the METR cached-run recipe on the input side, every
#                                 generated token (reasoning included) processed once; it
#                                 builds in real misses, planning calls and threads
# Central: geometric mean of the two level means; bar: the two. Never above what ran.
levels = {}
with open(SRC / "gaia" / "gaia-validation-annotator-times.csv", newline="") as f:
    for x in csv.DictReader(f):
        levels[x["task_id"]] = x["level"]
calc = json.loads((DER / "gaia" / "calculations.json").read_text())
GAIA = {}
for p in calc["points"]:
    pid = p["point_id"]
    if pid not in ROW:
        continue
    r = ROW[pid]
    um = p["primary_model_usage_name"]
    if p["primary_model_id"] == "gemini-2.0-flash-001":
        LEFT.append((pid, r["model_id"], r["frontier"],
                     "No caching was offered for Gemini 2.0 Flash when it ran (2025-04-16): Google's "
                     "context-caching page then listed only Gemini 1.5 Pro and 1.5 Flash, with a "
                     "32,768-token minimum (Wayback capture 2025-04-11 of ai.google.dev/gemini-api/docs/caching); "
                     "implicit caching starts with Gemini 2.5"))
        continue
    summ = json.loads((SRC / "gaia" / "hal-run-summaries" / f"{p['run_id']}.json").read_text())
    lo_l, hi_l, meas_l, help_l = [], [], [], []
    for tid, mods in summ["per_task_usage"].items():
        if levels.get(tid) != p["level"]:
            continue
        u = mods.get(um)
        if not u:
            if mods:
                help_l.append(0)
            continue
        I, O, k = float(u["prompt_tokens"]), float(u["completion_tokens"]), float(u["calls"])
        cached = float(u.get("cached_tokens") or 0) + float(u.get("cache_read_input_tokens") or 0)
        C = I + O
        lo_l.append(min(C, 2 * I / k + O))
        hi_l.append(min(I, math.sqrt(2 * I * N_C)) + O)
        meas_l.append(I - cached + O + float(u.get("cache_creation_input_tokens") or 0))
    n = p["n_with_usage"]
    pm = p["per_model"][um]
    guard(len(meas_l) <= n, pid)
    C_p = pm["counted_tokens"] / n                    # current primary counted per question
    guard(abs(sum(meas_l) / n - C_p) < 1e-6 * C_p + 1e-6, ("gaia primary", pid, sum(meas_l) / n, C_p))
    a, b = sum(lo_l) / n, sum(hi_l) / n
    P_lo, P_hi = min(a, b, C_p), min(max(a, b), C_p)
    P_c = min(math.sqrt(a * b), C_p)
    helper_tok = float(r["tokens"]) - C_p
    ctx = float(r["attention_context"])
    mid = r["model_id"]
    F = float(r["compute_flops"])
    Nlo, Nhi, has_band = nband(mid)
    helper_F = F - C_p * term(mid, None, ctx)
    guard(helper_F >= -1e-3 * F and helper_F <= 0.02 * F, ("gaia helper", pid, helper_F / F))
    lo_old, hi_old = num(r["compute_flops_low"]), num(r["compute_flops_high"])
    h_lo = (lo_old - C_p * term(mid, Nlo, ctx)) if lo_old else helper_F
    h_hi = (hi_old - C_p * term(mid, Nhi, ctx)) if hi_old else helper_F
    guard(abs(h_lo) <= 0.02 * F and abs(h_hi) <= 0.05 * F, ("gaia band", pid, h_lo / F, h_hi / F))
    new = P_c * term(mid, None, ctx) + helper_F
    put(pid, "GAIA", "gaia_thread_vs_metr_geomean", P_c + helper_tok, new,
        P_lo * term(mid, Nlo, ctx) + max(h_lo, 0), P_hi * term(mid, Nhi, ctx) + max(h_hi, 0),
        acct="input_cache_creation_output",
        detail=(f"per question: counted as run {C_p:.0f}; one-thread {a:.0f}; METR recipe {b:.0f}; "
                f"central {P_c:.0f}; helper {helper_tok:.1f}"),
        spread=f"{P_lo / P_c:.3f}-{P_hi / P_c:.3f}")
    INFO[pid] = {"c": P_c, "a": a, "b": b, "asrun": C_p,
                 "openai": p["cached_share_of_prompt_tokens"], "openrouter": um.startswith("anthropic/")}
    GAIA[pid] = {"old": float(r["tokens"]), "c": P_c + helper_tok,
                 "lo": P_lo + helper_tok, "hi": P_hi + helper_tok}

# ===================================================================== ARTEMIS ==
# compute_artemis.py, unchanged, rerun with its GAIA donors' compute_flops scaled by each
# donor row's processed-token factor (donors are the param-only snapshot of those rows; their
# dollars are what was paid, as ARTEMIS's were). Three runs: donors at central, low, high.
donor_path = SRC / "artemis" / "gaia-donor-rows.csv"
dh, drows = read_csv(donor_path)
art = {}
for tag in ("asrun", "c", "lo", "hi"):
    rows = []
    for x in drows:
        y = dict(x)
        g = GAIA.get(x["point_id"])
        if g and tag != "asrun":
            f = g[tag] / g["old"]
            y["compute_flops"] = repr(float(x["compute_flops"]) * f)
            y["tokens"] = repr(float(x["tokens"]) * f)
        rows.append(y)
    dp = OUTDIR / f"artemis-donors-{tag}.csv"
    with open(dp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=dh, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    op = OUTDIR / f"artemis-calculations-{tag}.json"
    subprocess.run([sys.executable, str(DS / "research" / "artemis" / "compute_artemis.py"),
                    "--donors", str(dp), "--prices", str(DS / "research" / "cost" / "list-prices.csv"),
                    "--out", str(op)], check=True, capture_output=True)
    art[tag] = json.loads(op.read_text())
for pid, key in (("cyber-artemis-a1-gpt5", "A1"), ("cyber-artemis-a2-sonnet4", "A2")):
    r = ROW[pid]
    base = art["asrun"][key]
    guard(abs(base["tokens_central"] / float(r["tokens"]) - 1) < 1e-9, pid)
    fc = art["c"][key]["flops_central"] / base["flops_central"]
    fl = art["lo"][key]["flops_central"] / base["flops_central"]
    fh = art["hi"][key]["flops_central"] / base["flops_central"]
    tf = art["c"][key]["tokens_central"] / base["tokens_central"]
    F = float(r["compute_flops"])
    put(pid, "ARTEMIS", "artemis_donors_recomputed", float(r["tokens"]) * tf, F * fc,
        float(r["compute_flops_low"]) * fl, float(r["compute_flops_high"]) * fh,
        detail=f"FLOPs per dollar x{fc:.4f} (donor low x{fl:.4f}, high x{fh:.4f})",
        spread=f"{fl / fc:.3f}-{fh / fc:.3f}")

# ===================================================================== APEX =====
# All five rows of the task alike. Full reuse of the eligible share s, against the METR
# recipe on the gross count; geometric mean, bar the two. Never above what was counted.
apex = json.loads((DER / "apex-agents" / "calculations.json").read_text())
for key, a in apex["models"].items():
    pid = {"claude-opus-4-6": "work-apex-agents-opus46", "kimi-k3": "work-apex-agents-kimik3",
           "gpt-5-5": "work-apex-agents-gpt55", "glm-5.2": "work-apex-agents-glm52",
           "gpt-5.4-2026-03-05": "work-apex-agents-gpt54"}.get(a["model_id"])
    if pid not in ROW:
        continue
    C = float(ROW[pid]["tokens"])
    guard(abs(a["counted_tokens_per_task"] / C - 1) < 1e-9, pid)
    G, I, s = a["gross_tokens_per_task"], a["input_tokens_per_task"], a["cacheable_share_donor"]
    O = G - I
    full = I * (1 - s) + O
    metr = min(I, math.sqrt(2 * I * N_C)) + O
    # Full eligible reuse is the least the run can process on the source's own eligible share.
    lo, hi = min(full, C), min(max(full, metr), C)
    c = min(math.sqrt(lo * hi), C)
    INFO[pid] = {"full": full, "metr": metr, "asrun": C, "s": s, "floor": metr < full}
    linear(pid, "APEX-Agents", "apex_full_reuse_vs_metr_geomean", c / C, lo / C, hi / C,
           detail=f"gross {G:.0f}; full eligible reuse {full:.0f}; METR recipe {metr:.0f}; was {C:.0f}",
           spread=f"{lo / c:.3f}-{hi / c:.3f}")

# ===================================================================== ARC-AGI-3 ===
# Anthropic Standard-harness rows took no cache hit. Transfer the cached share k of every
# other model's Standard configuration in the Nov and Dec payloads (the harness's trimmer and
# frame size set k); central the median, bar the extremes.
def md_table(path):
    rows, head = [], None
    for line in Path(path).read_text().splitlines():
        if line.startswith("| Row |"):
            head = [c.strip() for c in line.strip("|").split("|")]
        elif head and line.startswith("| game-arcagi3-"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            rows.append(dict(zip(head, cells)))
        elif head and not line.startswith("|"):
            head = None
    return rows


arc3 = md_table(DS / "research" / "arc-agi-3-2026-11.md") + md_table(DS / "research" / "arc-agi-3-2026-12.md")
ANTH = ("fable", "opus", "sonnet", "haiku")
std_other = [float(x["Cached share"]) for x in arc3 if "-std-" in x["Row"]
             and not any(a in x["Row"] for a in ANTH)]
K_C, K_LO, K_HI = statistics.median(std_other), min(std_other), max(std_other)
for x in arc3:
    pid = x["Row"]
    if "-std-" in pid and any(a in pid for a in ANTH) and pid in ROW:
        guard(float(x["Cached share"]) == 0.0, pid)
        rr = float(x["Output/gross input"])
        f = lambda k: ((1 - k) + rr) / (1 + rr)
        linear(pid, "ARC-AGI-3", "arc3_standard_k_transfer", f(K_C), f(K_HI), f(K_LO),
               detail=f"k 0 -> {K_C:.4f} (median of {len(std_other)} other Standard configurations, "
                      f"{K_LO:.4f}-{K_HI:.4f}); output/gross input {rr}",
               spread=f"{f(K_HI) / f(K_C):.3f}-{f(K_LO) / f(K_C):.3f}")

# ===================================================================== ALE-Bench ===
# Fifteen samples of one identical prompt per problem: one written, fourteen read, with the
# first response awaited before the rest are sent (Anthropic's documented route to hits on
# parallel requests). tokens = 15 x output + 1 x prompt. A prompt under an Anthropic model's
# minimum is padded to the minimum, as Anthropic's documentation advises when that is
# cheaper, and the padded prompt is written once. Where input per sample is many times the
# prompt (in-run retries re-reading prompt and earlier output), the excess is bounded between
# all fresh and all read except the earlier output that re-enters once, taken as half the
# sample's output (one retry re-enters the first attempt's output); geometric mean, bar the two.
# Minimum cacheable lengths: Anthropic's prompt-caching page and Google's caching page, both
# read 2026-12-22 (Gemini 2.5: 2,048; Gemini 3 and 4: 4,096). A prompt under the minimum is
# padded to it where reads are discounted, which on fourteen reads is always the cheaper choice.
ANTH_MIN = {"claude-opus-4-5": 4096, "claude-opus-4-6": 4096, "claude-haiku-4-5": 4096,
            "claude-opus-4-7": 2048, "claude-opus-4-8": 1024, "claude-opus-4-1": 1024,
            "claude-sonnet-4": 1024, "claude-sonnet-4-5": 1024, "claude-sonnet-4-6": 1024,
            "claude-opus-5": 512, "claude-fable-5-2": 512, "claude-opus-5-5": 512,
            "claude-sonnet-5-5": 512, "claude-haiku-5-5": 512}
ale_note = (DS / "research" / "ale-bench.md").read_text()
ALE = {}
for sec in re.split(r"\n### ", ale_note):
    mm = re.match(r"(agen-alebench-short-[\w-]+)", sec)
    if not mm:
        continue
    s = re.search(r"Short-subset means: input ([\d,]+) tokens, output ([\d,]+)", sec)
    if not s:
        continue
    cr = re.search(r"Cache reads per call implied by the billed cost: ([\d,]+) of", sec)
    ALE[mm.group(1)] = tuple(float(v.replace(",", "")) for v in
                             (s.group(1), s.group(2), cr.group(1) if cr else "0"))
for line in ale_note.splitlines():
    c = [v.strip() for v in line.strip("|").split("|")]
    if line.startswith("| agen-alebench-short-") and len(c) > 6 and c[3].replace(".", "").isdigit():
        ALE.setdefault(c[0], (float(c[3]), float(c[4]), float(c[5])))
# Reference prompt for a row whose input carries retries: the median single-call input of
# the same company's rows on the same board generation (the Gemini 4 family's is Argon low's).
_pr = {}
for _pid, _r in ROW.items():
    if _pid.startswith("agen-alebench-short-") and _pid in ALE and ALE[_pid][0] <= 6000:
        _pr.setdefault(MODELS[_r["model_id"]]["company"], []).append(ALE[_pid][0])
REF_PROMPT = {k: statistics.median(v) for k, v in _pr.items()}
REF_ALL = statistics.median([x for v in _pr.values() for x in v])
GEMINI4_PROMPT = ALE["agen-alebench-short-gemini4argon-low"][0]
for pid, r in ROW.items():
    if not pid.startswith("agen-alebench-short-"):
        continue
    guard(pid in ALE, ("ale parse", pid))
    i, o, rd = ALE[pid]
    T = float(r["tokens"])
    guard(abs(15 * (i - rd + o) / T - 1) < 3e-3, ("ale repro", pid, 15 * (i - rd + o), T))
    comp = MODELS[r["model_id"]]["company"]
    if i > 6000:
        p = GEMINI4_PROMPT if r["model_id"].startswith("gemini-4") else REF_PROMPT.get(comp, REF_ALL)
        excess = i - p
    else:
        p, excess = i, 0.0
    mid_ = r["model_id"]
    mn = ANTH_MIN.get(mid_, 0)
    if mid_.startswith("gemini-2.5"):
        mn = 2048
    elif mid_.startswith(("gemini-3", "gemini-4", "gemini-helium")):
        mn = 4096
    if comp == "Anthropic":
        guard(r["model_id"] in ANTH_MIN, ("min unknown", pid))
    p_eff = max(p, mn)
    lo = 15 * (o + min(excess, o / 2)) + p_eff
    hi = 15 * (o + excess) + p_eff
    c = math.sqrt(lo * hi)
    lo, hi, c = min(lo, T), min(hi, T), min(c, T)
    if abs(c / T - 1) < 1e-4:
        continue
    pad = f"; prompt padded {p:.0f} -> {mn}" if mn > p else ""
    INFO[pid] = {"pad": mn if mn > p else 0, "prompt": p, "excess": excess}
    linear(pid, "ALE-Bench", "ale_one_write_fourteen_reads", c / T, lo / T, hi / T,
           acct="input_cache_creation_output",
           detail=f"per sample input {i:.0f} (prompt {p:.0f}, excess {excess:.0f}), output {o:.0f}, "
                  f"reads deducted as run {rd:.0f}{pad}",
           spread="" if excess == 0 else f"{lo / c:.3f}-{hi / c:.3f}")

# ===================================================================== tau-bench ==
tau = json.loads((DS / "research" / "workplace-agents" / "taubench-count.json").read_text())
pid = "agen-work-taubench-retail"
r = ROW[pid]
guard(abs(tau["mean_gross_tokens"] / float(r["tokens"]) - 1) < 1e-6, pid)
mid = r["model_id"]
guard(abs(term(mid, None, float(r["attention_context"])) * float(r["tokens"]) / float(r["compute_flops"]) - 1) < 5e-3, pid)
P, ctx = tau["mean_processed_cached"], tau["mean_attended_context_cached"]
Nlo, Nhi, _ = nband(mid)
put(pid, "tau-bench", "tau_trajectory_cached_with_reentry", P, P * term(mid, None, ctx),
    P * term(mid, Nlo, ctx), P * term(mid, Nhi, ctx), ctx=ctx, acct="input_cache_creation_output",
    detail=f"920 released attempts; gross {tau['mean_gross_tokens']:.1f}, processed {P:.1f}, context {ctx:.1f}")

# ===================================================================== RE-Bench ===
# Modular (METR's scaffold): the METR final candidate's recipe (13:08 revision) on the per-run
# mean, output from rebench.md's Figure 12 table with no band, bar at the n ends with the
# parameter band.
REB_RUN = {"claude-3-5-sonnet-20240620": (2465604.0, 20262.0), "claude-3-5-sonnet-20241022": (2137199.0, 15893.0)}
for pid in ("agen-rebench-2h-sonnet35old-modular", "agen-rebench-2h-sonnet35new-modular",
            "agen-rebench-8h-sonnet35new-modular", "agen-rebench-32h-sonnet35new-modular"):
    r = ROW[pid]
    mid = r["model_id"]
    C, O_run = REB_RUN[mid]
    k = round(float(r["tokens"]) / C)
    guard(abs(float(r["tokens"]) / C - k) < 1e-3, pid)
    guard(abs(term(mid, None, float(r["attention_context"])) * float(r["tokens"]) / float(r["compute_flops"]) - 1) < 5e-3, pid)

    def geo(n):
        D = min(C - O_run, math.sqrt(2 * (C - O_run) * n))
        return k * (D + O_run), min(D / 2, CAP)
    Pc, Nc = geo(N_C)
    Nlo, Nhi, _ = nband(mid)
    ends = [Pn * term(mid, na, Nn) for (Pn, Nn) in (geo(N_LO), geo(N_HI)) for na in (Nlo, Nhi)]
    new = Pc * term(mid, None, Nc)
    INFO[pid] = {"T": Pc / k, "C": C}
    put(pid, "RE-Bench", f"metr_final_recipe_n{N_C:.0f}", Pc, new, min(ends + [new]), max(ends + [new]),
        ctx=Nc, acct="input_cache_creation_output",
        detail=f"{k} runs of {C:.0f}; T = {Pc / k:.0f} per run")

# AIDE: the prompt is rebuilt every step as call-type introduction, task description,
# Memory (append-only summaries of good nodes), then the instructions block, the parent's
# code and execution output (aideml agent.py). Four call types keep four cache lanes; the
# task description and earlier Memory are cacheable, the rest is new on every call. Share of
# input served from cache s bounded at 0.25 and 0.60.
# Context: AIDE holds no growing dialog, so the attended context is set by the per-call
# prompt x = input per run / calls per run, with calls = output per run / output per call.
# Output per call is bounded at 3,000-10,000 for o1-preview (plan and code plus reasoning,
# billed as output) and 1,000-3,000 for Claude 3.5 Sonnet (plan and code). Within a call the
# processed input sits between s*x and x and the output after x, so
#   ctx = [I(1-s)(1+s)x/2 + O(x + o/2)] / [I(1-s) + O].
# Central: geometric means of s's processed counts and of the per-call ends; bar: extremes
# over the s ends, the per-call ends and the parameter band.
REB_AIDE = {"o1-preview-2024-09-12": (952986.0, 251235.0, 3000.0, 10000.0),
            "claude-3-5-sonnet-20241022": (2610875.0, 203356.0, 1000.0, 3000.0)}
S_LO, S_HI = 0.25, 0.60
for pid in ("agen-rebench-2h-sonnet35new-aide", "agen-rebench-2h-o1preview-aide",
            "agen-rebench-8h-o1preview-aide", "agen-rebench-32h-o1preview-aide"):
    r = ROW[pid]
    mid = r["model_id"]
    I, O, oc_lo, oc_hi = REB_AIDE[mid]
    C = I + O
    k = round(float(r["tokens"]) / C)
    guard(abs(float(r["tokens"]) / C - k) < 2e-3, (pid, float(r["tokens"]) / C))
    guard(abs(term(mid, None, float(r["attention_context"])) * float(r["tokens"]) / float(r["compute_flops"]) - 1) < 5e-3, pid)

    def proc(sh):
        return I * (1 - sh) + O

    def ctx_of(sh, oc):
        x = I / (O / oc)
        return (I * (1 - sh) * (1 + sh) * x / 2 + O * (x + oc / 2)) / proc(sh)
    p_c = math.sqrt(proc(S_LO) * proc(S_HI))
    s_c = 1 - (p_c - O) / I
    oc_c = math.sqrt(oc_lo * oc_hi)
    ctx_c = ctx_of(s_c, oc_c)
    Nlo, Nhi, _ = nband(mid)
    ends = [k * proc(sh) * term(mid, na, ctx_of(sh, oc))
            for sh in (S_LO, S_HI) for oc in (oc_lo, oc_hi) for na in (Nlo, Nhi)]
    new = k * p_c * term(mid, None, ctx_c)
    INFO[pid] = {"x_lo": I * oc_lo / O, "x_hi": I * oc_hi / O, "ctx": ctx_c}
    put(pid, "RE-Bench", "aide_share_and_per_call_context", k * p_c, new, min(ends), max(ends),
        ctx=ctx_c, acct="input_cache_creation_output",
        detail=(f"per 2-hour run input {I:.0f}, output {O:.0f}; processed {proc(S_HI):.0f}-{proc(S_LO):.0f}, "
                f"central {p_c:.0f}; per-call prompt {I * oc_lo / O:.0f}-{I * oc_hi / O:.0f}; context {ctx_c:.0f}"),
        spread=f"{min(ends) / new:.3f}-{max(ends) / new:.3f} incl. parameter band")

# ===================================================================== ARC-AGI-1/2 ==
# Two independent responses to one identical prompt: the second prompt is read from cache.
def arc_cached(pid):
    for f in ("arc-v1/calculations.json", "arc-v1-expansion/calculations.json",
              "arc-modern/calculations-v1-first.json", "arc-modern/calculations-v1-remaining.json",
              "arc-modern/calculations-v2.json"):
        for p in json.loads((DER / f).read_text())["points"]:
            if p["point_id"] == pid:
                cs = p["cache_sensitivity"]
                return p["tokens"], cs.get("second_identical_prompt_all_cached_tokens",
                                           cs.get("second_input_cached_tokens"))
    summ = {"reas-arcagi-v2-gpt52-xhigh": "arc/summary.json",
            "reas-arcagi-v2-gpt52-high": "arc-settings/high/summary.json",
            "reas-arcagi-v2-opus46-max": "arc-expansion/claude-opus-4-6-thinking-120K-max/summary.json",
            "reas-arcagi-v2-gpt54-high": "arc-expansion/gpt-5-4-high/summary.json"}[pid]
    d = json.loads((DER / summ).read_text())
    return d["tokens"], d["tokens"] - d["input_tokens"] / 2


for pid in ROW:
    if not (pid.startswith("reas-arcagi-v1-") or pid.startswith("reas-arcagi-v2-")):
        continue
    if "gemini3dt" in pid:
        LEFT.append((pid, ROW[pid]["model_id"], ROW[pid]["frontier"],
                     "Deep Think's input counter is mostly internal reasoning positions, not the "
                     "repeated user prompt; the shared prompt is a small share and is not separable"))
        continue
    tok, new = arc_cached(pid)
    T = float(ROW[pid]["tokens"])
    guard(abs(tok / T - 1) < 1e-6, ("arc tokens", pid, tok, T))
    linear(pid, "ARC-AGI-1/2", "arc_second_identical_prompt_cached", new / T,
           acct="input_cache_creation_output", detail=f"tokens {T:.1f} -> {new:.1f}")

# ===================================================================== BALROG =====
# One call per step; the only prefix shared across calls is the 424-token instruction prompt
# (research/balrog.md), the history window slides behind it. Padding it to the model's
# minimum is worth it only where reading the padded block costs at most half of sending the
# 424 tokens fresh (0.1 x minimum <= 212): Claude 3.5 Sonnet (1,024) and Opus 5 (512), not
# Opus 4.5 (4,096). Saving per episode: 424 x calls, less the padded block written once.
BAL = {"game-balrog-crafter-vlm-claude35sonnet": (195.5, 1024),
       "game-balrog-crafter-claudeopus5max": (258.1, 512)}
for pid, (calls, mn) in BAL.items():
    r = ROW[pid]
    T = float(r["tokens"])
    F = float(r["compute_flops"])
    d_tok = 424.0 * calls - mn
    d_F = d_tok * term(r["model_id"], None, float(r["attention_context"]))
    f = (F - d_F) / F
    lo, hi = num(r["compute_flops_low"]), num(r["compute_flops_high"])
    put(pid, "BALROG", "balrog_instruction_prefix_padded_and_cached", T - d_tok, F * f,
        None if lo is None else lo * f, None if hi is None else hi * f,
        detail=f"{calls} calls per episode; 424-token instruction prefix padded to {mn} and read from cache")
for pid in ("game-balrog-crafter-claudeopus45", "game-balrog-crafter-claudeopus45thinking"):
    LEFT.append((pid, "claude-opus-4-5", ROW[pid]["frontier"],
                 "Only the 424-token instruction prompt repeats; padding it to Opus 4.5's 4,096-token "
                 "minimum costs as much to read as sending it fresh, so a cost-minimizing operator would not cache"))
for pid in ("research-coscientist-buchwald-hartwig-gpt4", "research-coscientist-suzuki-no-prior-gpt4",
            "research-coscientist-suzuki-prior-gpt4"):
    LEFT.append((pid, ROW[pid]["model_id"], ROW[pid]["frontier"],
                 "GPT-4 in 2023; no provider offered prompt caching for it"))
for pid in ("admin-taxcalc2024-single-w2-sonnet4", "admin-taxcalc2024-hoh-box12-sonnet4"):
    LEFT.append((pid, ROW[pid]["model_id"], ROW[pid]["frontier"],
                 "One call per attempt; the only reuse is across the benchmark's repeats, which are "
                 "separate attempts at the work unit, so one attempt has nothing to cache"))

# ===================================================================== notes ======
# The caching sentences each changed row's notes carry are replaced by one written for its
# group, with the row's own figures; every other sentence is kept as it is. Each stale
# sentence is matched whole, and a row whose notes match none of its group's sentences gets
# the new sentence appended.
STALE = {
    "GAIA": [r"No cache_control in the harness and zero cache reads reported, so every call re-processed the whole prefix: harness re-processing, not the task, sets the size\.",
             r"No cache_control in the harness, so no Anthropic caching occurred; OpenRouter returns null details blocks, so zero cached tokens is a missing counter, and its counts are its own, not Anthropic's\.",
             r"Cache reads excluded at \d+% of prompt tokens; the endpoint caches by default, so no reuse is not live and the full prefix gives [\d.]+x\."],
    "APEX-Agents": [r"Central is gross input\.",
                    r"The published Stirrup harness sets no Anthropic cache_control breakpoints anywhere in its tree and Anthropic caches nothing without them, so no input position was served from cache; AA's cacheableInput is its own eligibility computation, not a provider counter\.",
                    r"At the [\d.]+% eligible share AA measures for other Anthropic models it would fall to [\d.]+x\.",
                    r"Counted positions exclude cache reads at an implied \d+% of input\.",
                    r"This endpoint caches by default, so no reuse is not a live branch; the central is the geometric mean of full reuse of the [\d.]+% cacheable input AA measures for this model on its other Stirrup runs, and of that prefix served at a 60% floor\.",
                    r"Range [\d.]+x-[\d.]+x; gross [\d.]+x\."],
    "ALE-Bench": [r"Billed cost lands on the gross (list price|rate), so no cache discount was taken\.",
                  r"Cache reads implied by the billed cost are removed; the gross count is [\d.]+x this\.",
                  r"No cache split inverts: [^.]*?(\.\d+[^.]*?)*, so input is gross\.",
                  r"Published input per sample is many times the prompt length on some problems, most likely requests repeated inside one run; it is counted as published\."],
    "ARC-AGI-1/2": [r"Cache counts are absent; compute assumes full processing of retained input\.",
                    r"Cache counts are absent; full-input compute would fall [\d.]+% if the second identical prompt were fully cached\.",
                    r"Fireworks caches prompts by default but retained (logs omit hits|hit counts are absent); full-input compute would fall [\d.]+% if the second identical prompt were fully cached\.",
                    r"Native (input/output )?counts lack cache components; active model size is assumed\."],
    "RE-Bench": [r"No prompt caching was used, so input is gross re-processing\."],
    "tau-bench": [r"Tokens reconstruct every retained agent call and its repeated history with a cl100k tokenizer proxy and 16 tool schemas\.",
                  r"Cache use is unreported; reconstruction assumes full processing because the released agent has no explicit cache directives\."],
    "ARC-AGI-3": [], "BALROG": [], "ARTEMIS": [],
}


def note_sentence(pid, g):
    i = INFO.get(pid, {})
    if g == "GAIA":
        tail = (f"against {i['asrun']:,.0f} as run, where automatic caching served "
                f"{100 * i['openai']:.0f}% of prompt tokens" if i["openai"] > 0 else
                f"against {i['asrun']:,.0f} as run, where the harness set no cache directive")
        if abs(i["c"] - i["asrun"]) < 1:
            return (f"Automatic caching served {100 * i['openai']:.0f}% of prompt tokens, which leaves "
                    f"{i['asrun']:,.0f} processed tokens per question, fewer than either sensible-caching "
                    f"reading (one cached append-only thread {i['a']:,.0f}, the METR cached-run recipe "
                    f"{i['b']:,.0f}), so compute stays as run.")
        s = (f"Compute credits the caching a sensible operator would use: {i['c']:,.0f} processed "
             f"tokens per question, the geometric mean of one append-only thread read from cache "
             f"({i['a']:,.0f}) and the METR cached-run recipe ({i['b']:,.0f}), {tail}.")
        if i["openrouter"]:
            s += " OpenRouter's token counts are its own, not Anthropic's."
        return s
    if g == "APEX-Agents":
        if i["floor"]:
            return (f"Compute credits the caching a sensible operator would use: full reuse of the "
                    f"{100 * i['s']:.1f}% cacheable input AA measures for this model, {i['full']:,.0f} "
                    f"tokens a task, which the METR cached-run recipe ({i['metr']:,.0f}) falls below, "
                    f"against {i['asrun']:,.0f} counted as run.")
        return (f"Compute credits the caching a sensible operator would use: the geometric mean of "
                f"full reuse of the {100 * i['s']:.1f}% cacheable input AA measures ({i['full']:,.0f} "
                f"tokens a task) and the METR cached-run recipe ({i['metr']:,.0f}), against "
                f"{i['asrun']:,.0f} counted as run.")
    if g == "ALE-Bench":
        s = ("Compute credits the caching a sensible operator would use: across the 15 samples the "
             "prompt is written once and read fourteen times")
        if i["pad"]:
            s += f", padded from {i['prompt']:,.0f} tokens to the {i['pad']:,} the model needs to cache"
        if i["excess"]:
            s += (f"; the {i['excess']:,.0f} tokens a sample beyond the prompt, most likely requests "
                  f"repeated inside one run, are taken between all fresh and all read except the "
                  f"earlier output re-entering once")
        return s + ". The run billed no cache discount or only a partial one."
    if g == "ARC-AGI-1/2":
        s = "Compute reads the second of the two identical prompts from cache."
        if "active model size is assumed" in ROW[pid]["notes"]:
            s += " Active model size is assumed."
        return s
    if g == "RE-Bench":
        if "modular" in pid:
            return (f"No prompt caching was used; compute credits it with METR's cached-run recipe, "
                    f"{i['T']:,.0f} processed tokens per 30-minute run against {i['C']:,.0f} as run.")
        return (f"No prompt caching was used; compute credits AIDE's cacheable task description and "
                f"memory at 25% to 60% of input, and takes the attended context from an estimated "
                f"per-call prompt of {i['x_lo']:,.0f} to {i['x_hi']:,.0f} tokens, since AIDE builds a "
                f"fresh prompt each step.")
    if g == "tau-bench":
        return ("Tokens count every retained agent call with a cl100k tokenizer proxy and 16 tool "
                "schemas, each position processed once as a cached run would: the released agent "
                "sets no cache directive and processed about 8.4 times this.")
    if g == "ARC-AGI-3":
        return (f"Compute credits the cached share the other models' Standard configurations take, "
                f"median {K_C:.3f} ({K_LO:.3f} to {K_HI:.3f}), since this run sent no cache directive.")
    if g == "BALROG":
        return ("Compute reads the 424-token instruction prompt from cache, padded to the model's "
                "minimum cacheable length, as a cost-minimizing operator would; the run set no cache directive.")
    return ""


ARTEMIS_NOTES = {
    "cyber-artemis-a1-gpt5": (
        "No token counts are published. Compute inverts $291.47 at 10 of the 16 reported hours, on "
        "FLOPs per dollar for GPT-5 from two accepted GAIA runs of this collection, recomputed with "
        "caching credited as a sensible operator would use it; the recorded value is their geometric "
        "mean, and the donors' caching spread is in the bar. Omitted attention adds 0.8-3.0x. The "
        "agents ran 8 hours on each of two days; humans had 4 days of access for their 10 hours, and "
        "P1's earlier recon is uncounted. Architecture A1: a supervisor spawning up to eight Codex "
        "sub-agents, with a triage module that reproduces each finding."),
    "cyber-artemis-a2-sonnet4": (
        "No token counts are published. Compute inverts $944.07 at 10 of the 16 reported hours. "
        "Assumed dollar shares: sub-agents 0.55 and the triager 0.15, both on Sonnet 4 at the FLOPs "
        "per dollar of the Sonnet 4.5 GAIA runs recomputed with caching credited; supervisor 0.20 "
        "over the five-model pool, by dollars or by calls with the geometric mean recorded; Opus 4.1 "
        "and o4-mini helpers 0.10. The scaffold pins the triager to the startup supervisor. The run "
        "set no cache_control; compute credits the caching a sensible operator would use, with the "
        "donors' spread in the bar. Omitted attention adds 0.8-3.0x. The agents ran 8 hours on each "
        "of two days. Architecture A2: Codex sub-agents under a supervisor rotating over Sonnet 4, o3, "
        "Opus 4, Gemini 2.5 Pro and o3-pro, with a triager on the startup model."),
}
NOTE_NEW = {}
for pid, o in OUT.items():
    g = o["group"]
    old = ROW[pid]["notes"]
    if pid in ARTEMIS_NOTES:
        NOTE_NEW[pid] = ARTEMIS_NOTES[pid]
        continue
    if g == "ARC-AGI-3":
        guard("cached share 0.000," in old, pid)
        NOTE_NEW[pid] = old.replace("cached share 0.000,", "measured cached share 0.000,") + " " + note_sentence(pid, g)
        continue
    text, first = old, None
    for pat in STALE[g]:
        m = re.search(pat, text)
        if m:
            first = m.start() if first is None else min(first, m.start())
            text = text[:m.start()] + "\x00" + text[m.end():]
    new_s = note_sentence(pid, g)
    if "\x00" in text:
        text = text.replace("\x00", new_s, 1).replace("\x00", "")
    else:
        text = (text.rstrip() + " " + new_s).strip()
    NOTE_NEW[pid] = re.sub(r"  +", " ", text).replace(" .", ".").strip()
    guard("gross re-processing" not in NOTE_NEW[pid] and "full processing of retained" not in NOTE_NEW[pid], pid)

# ===================================================================== outputs ====
COLS = ["tokens", "tokens_accounting", "compute_flops", "compute_flops_low", "compute_flops_high",
        "attention_context", "attention_ratio", "notes"]
for _pid, _t in NOTE_NEW.items():
    OUT[_pid]["notes"] = _t


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    return repr(float(v))


sub = []
for x in POINTS:
    y = dict(x)
    if x["point_id"] in OUT:
        for c in COLS:
            if c in OUT[x["point_id"]]:
                y[c] = fmt(OUT[x["point_id"]][c])
    sub.append(y)
tags_old, rec_old = derive(POINTS)
tags_new, rec_new = derive(sub)
for x in POINTS:
    guard(tags_old[x["point_id"]] == x["frontier"], ("frontier repro", x["point_id"]))

changes, rowsout = [], []
for x, y in zip(POINTS, sub):
    pid = x["point_id"]
    if pid not in OUT:
        continue
    for c in COLS:
        if c in OUT[pid] and x[c] != y[c]:
            if c in ("compute_flops", "compute_flops_low", "compute_flops_high", "tokens",
                     "attention_context") and x[c] and y[c] and abs(float(y[c]) / float(x[c]) - 1) < 1e-12:
                continue
            changes.append({"point_id": pid, "column": c, "old": x[c], "new": y[c]})
    if tags_new[pid] != x["frontier"]:
        changes.append({"point_id": pid, "column": "frontier", "old": x["frontier"], "new": tags_new[pid]})
    o = OUT[pid]
    rowsout.append({"point_id": pid, "model_id": x["model_id"], "group": o["group"], "rule": o["rule"],
                    "task_id": x["task_id"], "performance_vs_human": x["performance_vs_human"],
                    "compute_flops_old": x["compute_flops"], "compute_flops_new": y["compute_flops"],
                    "factor": f"{float(y['compute_flops']) / float(x['compute_flops']):.4f}",
                    "low_new": y["compute_flops_low"], "high_new": y["compute_flops_high"],
                    "caching_spread_low_high": o["caching_spread"],
                    "frontier_old": x["frontier"], "frontier_new": tags_new[pid], "detail": o["detail"]})
# frontier rows elsewhere whose tag moves (rows not changed here but beaten or restored)
for x in POINTS:
    pid = x["point_id"]
    if pid not in OUT and tags_new[pid] != x["frontier"]:
        changes.append({"point_id": pid, "column": "frontier", "old": x["frontier"], "new": tags_new[pid]})

fr = []
byid = {y["point_id"]: y for y in sub}
for task, ro in rec_old.items():
    rn = rec_new[task]
    if ro["winner"] != rn["winner"]:
        fr.append({"task_id": task, "winner_old": ro["winner"] or "",
                   "winner_old_flops_old": ROW[ro["winner"]]["compute_flops"] if ro["winner"] else "",
                   "winner_old_flops_new": byid[ro["winner"]]["compute_flops"] if ro["winner"] else "",
                   "winner_new": rn["winner"] or "",
                   "winner_new_flops": byid[rn["winner"]]["compute_flops"] if rn["winner"] else "",
                   "winner_new_low": byid[rn["winner"]]["compute_flops_low"] if rn["winner"] else "",
                   "winner_new_high": byid[rn["winner"]]["compute_flops_high"] if rn["winner"] else ""})


def write(name, rows, fields):
    with open(OUTDIR / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


write("changes.csv", changes, ["point_id", "column", "old", "new"])
write("rows.csv", rowsout, list(rowsout[0]))
write("frontier-changes.csv", fr, ["task_id", "winner_old", "winner_old_flops_old", "winner_old_flops_new",
                                   "winner_new", "winner_new_flops", "winner_new_low", "winner_new_high"])
write("left-as-run-checked.csv", [dict(zip(["point_id", "model_id", "frontier", "reason"], t)) for t in LEFT],
      ["point_id", "model_id", "frontier", "reason"])

lines = [f"rows changed: {len(rowsout)}; cells changed: {len(changes)}"]
groups = {}
for x in rowsout:
    groups.setdefault(x["group"], []).append(float(x["factor"]))
for g, v in groups.items():
    lines.append(f"  {g:14s} rows {len(v):3d}  factor median {statistics.median(v):.3f}  "
                 f"min {min(v):.3f}  max {max(v):.3f}")
allf = [float(x["factor"]) for x in rowsout]
lines.append(f"all: median {statistics.median(allf):.3f}, min {min(allf):.3f}, max {max(allf):.3f}")
lines.append(f"ARC-AGI-3 Standard k: median {K_C:.4f} of {len(std_other)}, {K_LO:.4f}-{K_HI:.4f}")
lines.append(f"tasks whose frontier row changes: {len(fr)}")
for x in fr:
    lines.append(f"  {x['task_id']}: {x['winner_old']} ({float(x['winner_old_flops_new']):.3g} new) -> "
                 f"{x['winner_new']} ({float(x['winner_new_flops']):.3g}, bar {x['winner_new_low'][:8]}..{x['winner_new_high'][:8]})")
text = "\n".join(lines)
print(text)
(OUTDIR / "summary.txt").write_text(text + "\n", encoding="utf-8")
