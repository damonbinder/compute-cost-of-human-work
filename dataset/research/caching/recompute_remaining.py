#!/usr/bin/env python3
"""Rows still charged as run although caching was available, recomputed as sensibly cached runs
(merged 2026-12-22, after recompute_cached.py and research/metr/metr_caching.py).

The rule: a row's compute is what the task would cost if it were run in the most sensible,
cost-efficient way, so a run is not charged for caching its operator did not use. Where the
cached share has to be estimated, the central takes the most reasonable estimate and the low
and high carry the spread between the defensible readings. A run routed through a layer that
cannot cache (the RepoProver row) is treated the same way.

Follows dataset/research/caching/recompute_cached.py: the same per-position term
(2N + 4 L d ctx), the METR input-side recipe D = min(I, sqrt(2 I n)), n = 1,269 (ends 857.5
and 6,826.2), every generated token processed once, the ALE one-write-fourteen-reads rule,
the padding rule (below, at BALROG) and frontier.derive. Where two readings are defensible
the central is their geometric mean and the bar takes the readings at the parameter band's
ends.

The padding rule is a per-run cost comparison. A prompt shorter than the provider's minimum
cacheable length is padded to that minimum only where, over the run, writing the padded block
once and reading it on every later call costs materially less than sending the prompt fresh
on every call, counting any write premium and the read discount. Where the two costs are
within about 1% of the run's input bill either way, a cost-minimizing operator gains nothing
and the row stays as run.

It recomputes from the rows as they stood before this merge, so it runs against the
points.csv of commit 2c9fccc (dataset/ there is identical to 4db954c):

  git show 2c9fccc:dataset/points.csv > /tmp/points-2c9fccc.csv
  python3 recompute_remaining.py /tmp/points-2c9fccc.csv

and the notes it rewrites are matched sentence by sentence on that file. Reads
dataset/models.csv, agent-work/derived/village-gpt5-first-site/calculations.json,
agent-work/derived/lumen/calculations.json, and the reruns of the MLE-bench and AI
Scientist-v2 scripts in agent-work/derived/caching-remaining/ (mle-cached.json from
research/mlebench/recompute.py on the gitignored agent-work/sources/mlebench/; ais-cached.json
from ai-scientist-v2-calculate.py on ai-scientist-v2-workload.json). Writes changes.csv,
rows.csv, frontier-changes.csv, left-as-run.csv and summary.txt to
agent-work/derived/caching-remaining/. Python 3.9+, standard library.
"""
import csv
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
DS = REPO / "dataset"
DER = REPO / "agent-work" / "derived"
OUTDIR = DER / "caching-remaining"
OUTDIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(DS / "research" / "attention-correction"))
sys.path.insert(0, str(DS / "research" / "frontier"))
from architectures import family_for, shape_from_active  # noqa: E402
from frontier import derive  # noqa: E402

CAP = 200000.0
N_C, N_LO, N_HI = 1269.0, 857.5, 6826.2


def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


HEADS, POINTS = read_csv(Path(sys.argv[1]) if len(sys.argv) > 1 else DS / "points.csv")
_, MODELS = read_csv(DS / "models.csv")
MODELS = {m["model_id"]: m for m in MODELS}
ROW = {r["point_id"]: r for r in POINTS}


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def term(mid, n=None, ctx=0.0):
    m = MODELS[mid]
    n = float(m["active_parameters"]) if n is None else n
    if m["attention_basis"] == "estimated":
        L, d = shape_from_active(n, family_for(m["company"]))
    else:
        L, d = int(m["attention_layers"]), int(m["attention_width"])
    return 2.0 * n + 4.0 * L * d * ctx


def nband(mid):
    m = MODELS[mid]
    c = float(m["active_parameters"])
    return num(m["active_parameters_low"]) or c, num(m["active_parameters_high"]) or c


def ratio(mid, ctx):
    n = float(MODELS[mid]["active_parameters"])
    return (term(mid, n, ctx) - 2 * n) / (2 * n)


def guard(c, msg):
    if not c:
        raise AssertionError(msg)


OUT, LEFT, INFO = {}, [], {}


def put(pid, group, rule, tokens, F, lo, hi, ctx=None, acct="input_cache_creation_output",
        detail="", spread="", note=None):
    d = {"group": group, "rule": rule, "tokens": tokens, "compute_flops": F,
         "compute_flops_low": lo, "compute_flops_high": hi, "detail": detail, "spread": spread}
    if ctx is not None:
        d["attention_context"] = ctx
        d["attention_ratio"] = ratio(ROW[pid]["model_id"], ctx)
    if acct and acct != ROW[pid]["tokens_accounting"]:
        d["tokens_accounting"] = acct
    if note is not None:
        d["notes"] = note
    OUT[pid] = d


def other_parts(pid, T_old=None):
    """Compute outside the primary token term (helpers at other coefficients, non-token
    work), at the central and at the parameter band's ends, from the row as it stands."""
    r = ROW[pid]
    mid = r["model_id"]
    T = float(r["tokens"]) if T_old is None else T_old
    ctx = float(r["attention_context"] or 0)
    F = float(r["compute_flops"])
    Nlo, Nhi = nband(mid)
    lo, hi = num(r["compute_flops_low"]), num(r["compute_flops_high"])
    o_c = F - T * term(mid, None, ctx)
    o_lo = (lo - T * term(mid, Nlo, ctx)) if lo else o_c
    o_hi = (hi - T * term(mid, Nhi, ctx)) if hi else o_c
    guard(o_c >= -1e-6 * F, ("other", pid, o_c / F))
    return o_c, max(o_lo, 0.0), max(o_hi, 0.0)


def readings_row(pid, group, rule, readings, central=None, detail="", note=None, extra=None):
    """readings: list of (P, ctx) processed tokens and attended context, each a defensible
    reading. Central at the geometric mean of the first two readings' P (or `central`),
    context interpolated in log P; bar from the extreme readings at the band's ends."""
    r = ROW[pid]
    mid = r["model_id"]
    o_c, o_lo, o_hi = other_parts(pid)
    if extra:                       # (o_c, o_lo, o_hi) replacing the as-run remainder
        o_c, o_lo, o_hi = extra
    Nlo, Nhi = nband(mid)
    if central is None:
        (Pa, ca), (Pb, cb) = readings[0], readings[1]
        Pc = math.sqrt(Pa * Pb)
        cc = math.sqrt(ca * cb)
    else:
        Pc, cc = central
    Fc = Pc * term(mid, None, cc) + o_c
    ends = [P * term(mid, n, c) + o for (P, c) in readings for (n, o) in ((Nlo, o_lo), (Nhi, o_hi))]
    ends.append(Fc)
    T_old = float(r["tokens"])
    guard(Fc <= float(r["compute_flops"]) * 1.0001, ("above as run", pid, Fc / float(r["compute_flops"])))
    put(pid, group, rule, Pc, Fc, min(ends), max(ends), ctx=cc, detail=detail,
        spread=f"{min(P for P, _ in readings) / Pc:.3f}-{max(P for P, _ in readings) / Pc:.3f}",
        note=note)
    INFO[pid] = {"Pc": Pc, "T_old": T_old}


def linear(pid, group, rule, fc, acct="input_cache_creation_output", detail="", note=None):
    r = ROW[pid]
    # ctx is unchanged, so scaling is exact; the guard checks the row against its own ratio
    t = 2 * float(MODELS[r["model_id"]]["active_parameters"]) * (1 + float(r["attention_ratio"] or 0))
    guard(abs(t * float(r["tokens"]) / float(r["compute_flops"]) - 1) < 5e-3, ("repro", pid))
    F = float(r["compute_flops"])
    lo, hi = num(r["compute_flops_low"]), num(r["compute_flops_high"])
    put(pid, group, rule, float(r["tokens"]) * fc, F * fc, None if lo is None else lo * fc,
        None if hi is None else hi * fc, acct=acct, detail=detail, note=note)


def renote(pid, old, new):
    text = ROW[pid]["notes"]
    guard(old in text, ("stale sentence not found", pid, old))
    return text.replace(old, new).replace("  ", " ").strip()


# ===================================================================== RepoProver ==
# Appendix A: C = 83,176M gross input over N = 30,046 agents at T = 54.76 turns, O = 561.2M.
# One cached append-only dialog per agent: D = N L, L = 2C/(N (T+1)). METR recipe per agent:
# D = N sqrt(2 (C/N) n). Owner's ruling (2026-12-22): cache it like the others.
pid = "reas-lean-textbook-algcomb-opus45"
C, O, NA, TT = 83176e6, 561.2e6, 30046.0, 54.76
guard(abs(float(ROW[pid]["tokens"]) - (C + O)) / (C + O) < 1e-3, pid)
Lth = 2 * C / (NA * (TT + 1))
Da = NA * Lth
Db = NA * math.sqrt(2 * (C / NA) * N_C)
reads = [(Da + O, Lth / 2), (Db + O, Db / NA / 2)]
REPO_READ = (Da + O, Db + O)
readings_row(pid, "RepoProver", "thread_vs_metr_geomean", reads,
             detail=f"gross {C + O:.4g}; one thread per agent {Da + O:.4g} (L {Lth:.0f}); METR recipe {Db + O:.4g}",
             note=renote(pid,
                         "No caching directives exist in the released code and the default endpoint cannot cache, so the 83,176M input tokens are each agent's dialog re-read every turn, nothing excluded from the parameter term. The configuration used is unpublished; a caching proxy gives at least 7.09e20.",
                         "The released code sets no cache directive and calls a compatibility endpoint that cannot cache, so the run re-read each agent's dialog on every turn (83,176M input). Compute credits the caching a sensible operator would use through Anthropic's own API: PLACEHOLDER_REPO").replace(
                 " 30B-300B active gives 5.0e21-5.0e22. Attention adds 7.6e21-1.2e22.", ""))

# ===================================================================== Paper2Env ==
pid = "coding-paper2env-apt-sonnet37"
I, O, k = 405556.0, 6657.0, 34.0
guard(abs(float(ROW[pid]["tokens"]) - (I + O)) < 1, pid)
Da = min(I, 2 * I / k)
Db = min(I, math.sqrt(2 * I * N_C))
readings_row(pid, "Paper2Env", "thread_vs_metr_geomean", [(Da + O, Da / 2), (Db + O, Db / 2)],
             detail=f"34 turns; gross {I + O:.0f}; one thread {Da + O:.0f}; METR recipe {Db + O:.0f}",
             note=renote(pid, "Cache counts are absent; compute assumes full-prefix processing and equal call lengths.",
                         "PLACEHOLDER_P2E"))

# ===================================================================== MLE-bench ==
# recompute.py rerun on the retained sources with two cached layouts of GPT-5's turns: the
# note's stable-prefix scenario (task and wrapper once, new history only, notebook state
# re-sent each turn) and the same with the notebook state appended once as it grows.
pid = "agen-mlebench-operand-insults"
mle = json.loads((OUTDIR / "mle-cached.json").read_text())
T_old = float(ROW[pid]["tokens"])
guard(abs(mle["central"]["text_tokens"] - T_old) < 1, pid)
Ta = mle["scenarios"]["stable_prefix_cache_reuse"]["text_tokens"]
Tb = mle["scenarios"]["append_only_cache"]["text_tokens"]
readings_row(pid, "MLE-bench", "stable_prefix_vs_append_only_geomean", [(Ta, Ta / 2), (Tb, Tb / 2)],
             detail=f"text tokens {T_old:.0f} as run; notebook re-sent {Ta:.0f}; append-only {Tb:.0f}",
             note=renote(pid, "Cache decomposition is unavailable; full-prefix processing assumed.", "PLACEHOLDER_MLE"))

# ===================================================================== Pokemon ==
# Gemini implicit caching on a 24,178-turn game run; the harness's context management is
# unpublished. Two transfers of Google's cached share of input: the Minecraft Gemini 4 Argon
# game agent's measured 91% (dataset row game-minecraft-gemini4argon), and Google's median
# 94.9% over eight Terminal-Bench 4.1 runs (DECISIONS.md 2026-12-22). Output share 1.2% from
# the Minecraft run (16M of 1.366B). Screenshots stay in the non-text remainder as built.
pid = "game-pokemon-crystal-gemini3pro-red"
T_old = float(ROW[pid]["tokens"])
o_sh = 16e6 / (1.35e9 + 16e6)
per_call = T_old * (1 - o_sh) / 24178
reads = []
for h in (0.91, 0.949):
    P = T_old * (o_sh + (1 - o_sh) * (1 - h))
    tail = per_call * (1 - h)
    reads.append((P, per_call - tail / 2))
readings_row(pid, "Pokemon", "google_cached_share_transfer_geomean", reads,
             detail=f"text {T_old:.4g} as run; cached share 0.91 -> {reads[0][0]:.4g}, 0.949 -> {reads[1][0]:.4g}; per-turn prompt {per_call:.0f}",
             note=renote(pid, "Cache decomposition is absent; full-prefix processing and inclusion of helpers are assumed.",
                         "Helpers are assumed inside the total. PLACEHOLDER_POKE"))

# ===================================================================== Vending-Bench 2 ==
# Context limited to about 69,000 tokens; when reached, older messages are trimmed keeping
# about 61% (Andon Labs V2 page). Between trims the dialog is append-only and cached; each trim
# rewrites the kept 42,090 tokens fresh. Per cycle the processed input is the full window W,
# over (W - s)/g calls whose mean prompt is (s + W)/2, so processed input = I W g / ((W - s)(s + W)/2)
# with g new tokens per call: n = 1,269 central, bar at 857.5 and 6,826.2.
W, KEEP = 69000.0, 0.61
s = W * KEEP
meanp = (s + W) / 2
VB = {"vending-bench-2-gpt56sol": (66208258.0, 284368.0), "vending-bench-2-opus46": (135113544.0, 272240.0),
      "vending-bench-2-opus47": (109520875.0, 439787.0), "vending-bench-2-opus5": (108801181.0, 439900.0)}
ctx_in = ((W - s) * meanp + s * (s / 2)) / W
for pid, (I, O) in VB.items():
    guard(abs(float(ROW[pid]["tokens"]) - (I + O)) < 2, pid)

    def vb(g):
        Pin = min(I, I * W * g / ((W - s) * meanp))
        return Pin + O, (Pin * ctx_in + O * meanp) / (Pin + O)
    rd = [vb(N_LO), vb(N_HI)]
    readings_row(pid, "Vending-Bench 2", "trim_cycle_window", rd, central=vb(N_C),
                 detail=f"input {I:.4g}, output {O:.0f}; calls {I / meanp:.0f}; processed {vb(N_C)[0]:.4g} (n ends {rd[0][0]:.4g}-{rd[1][0]:.4g})",
                 note=renote(pid, "Full reported input is charged because cache decomposition is unavailable.", "PLACEHOLDER_VB"))
    INFO[pid]["calls"] = I / meanp

# ===================================================================== AI Village GPT-5 ==
# Readings: the note's append-only within-session reuse (the scaffold's history caching, as
# the Claude agents in the same village use it), and the cached share those agents realize
# on the same scaffold as run (Opus 4.1 0.710, Sonnet 4.5 0.657; mean 0.684) applied to
# GPT-5's gross input. Images keep their separate 2N charge; frontend unchanged.
pid = "agen-village-gpt5-first-site"
vc = json.load(open(DER / "village-gpt5-first-site" / "calculations.json"))
cen = vc["central"]
sc = {x["name"]: x for x in vc["scenarios"]}
nocache = sc["all input treated as newly processed; no cache reuse"]
app = sc["append-only within-session prompt reuse"]
outs = (sum(c["output"] for c in cen["computer_calls_detail"]) + sum(c["output"] for c in cen["controllers"])
        + sum(c["output"] for c in cen["memory_writes"]) + cen["helper_tokens_estimate"])
share = statistics.mean([1743403 / (493978 + 217712 + 1743403), 1479446 / (467118 + 303687 + 1479446)])
Tb = (nocache["tokens"] - outs) * (1 - share) + outs
Ib = nocache["image_positions_estimate"] * (1 - share)
Ta, Ia = app["tokens"], app["image_positions_estimate"]
# attended context: growth-weighted midpoint of each session's context
starts = {}
for c in cen["computer_calls_detail"]:
    starts.setdefault(c["session_id"], c["input_combined"])
g = [(s_["stop_input"] - starts[s_["session_id"]], (s_["stop_input"] + starts[s_["session_id"]]) / 2) for s_ in cen["per_session"]]
ctxv = sum(a * b for a, b in g) / sum(a for a, _ in g)
fe = cen["vision_frontend_flops"]
r = ROW[pid]
guard(abs(float(r["tokens"]) - cen["tokens"]) < 1, pid)
Nc_ = float(MODELS["gpt-5"]["active_parameters"])
Nlo, Nhi = nband("gpt-5")
Fa = lambda n: Ta * term("gpt-5", n, ctxv) + Ia * 2 * n + fe
Fb = lambda n: Tb * term("gpt-5", n, ctxv) + Ib * 2 * n + fe
Pc = math.sqrt(Ta * Tb)
Ic = math.sqrt(Ia * Ib)
Fc = Pc * term("gpt-5", None, ctxv) + Ic * 2 * Nc_ + fe
ends = [Fa(Nlo), Fa(Nhi), Fb(Nlo), Fb(Nhi), Fc]
put(pid, "AI Village", "append_only_vs_sibling_share_geomean", Pc, Fc, min(ends), max(ends), ctx=ctxv,
    detail=f"text {cen['tokens']:.0f} as run ({nocache['tokens']:.0f} uncached); append-only {Ta:.0f} (+{Ia:.0f} image); sibling share {share:.3f}: {Tb:.0f} (+{Ib:.0f} image)",
    spread=f"{Ta / Pc:.3f}-{Tb / Pc:.3f}",
    note=renote(pid, "A 2,048-token reusable static prefix is assumed; whole-history reuse would reduce compute roughly elevenfold.",
                "PLACEHOLDER_VIL"))
INFO[pid] = {"Pc": Pc, "Ta": Ta, "Tb": Tb, "share": share, "ctx": ctxv}

# ===================================================================== AI Scientist-v2 ==
# The row already reads an assumed 1,024-token recurring prefix from OpenAI's default cache on
# every GPT-4o and o3-mini call; the Claude 3.5 Sonnet calls, whose route set no cache control,
# take the same 1,024 (Claude 3.5 Sonnet's minimum cacheable length). Script rerun unchanged.
pid = "research-ai-scientist-v2-compositional"
ais = json.loads((OUTDIR / "ais-cached.json").read_text())
put(pid, "AI Scientist-v2", "claude_calls_recurring_prefix_cached", ais["tokens"], ais["compute_flops"],
    ais["compute_flops_low"], ais["compute_flops_high"], ctx=ais["attention_context"], acct=None,
    detail=f"tokens {float(ROW[pid]['tokens']):.0f} -> {ais['tokens']:.0f}")
OUT[pid]["attention_ratio"] = ais["attention_ratio"]
OUT[pid]["notes"] = (ROW[pid]["notes"].rstrip() + " PLACEHOLDER_AIS").strip()

# ===================================================================== DeepSeek-Prover ==
pid = "reas-lean-minif2f-deepseekprov2-cot32"
T = float(ROW[pid]["tokens"])
newT = T - 31 * 237.012295
linear(pid, "DeepSeek-Prover-V2", "one_prefill_for_32_samples", newT / T, acct="input_cache_creation_output",
       detail=f"tokens {T:.1f} -> {newT:.1f}",
       note=renote(pid, "Separate compact prefills follow predecessor sampling code.",
                   "The 32 samples share one prefill of the 237-token prompt, as a sensible vLLM operator would run them; the predecessor's code prefilled each separately."))

# ===================================================================== ALE-Bench ==
# The merged rule: tokens = 15 x output + prompt (no padding minimum known for these providers,
# no in-run excess since every prompt is under 6,000).
ALE4 = {"agen-alebench-short-dsv41flash1017max": (2410, 78540, 401), "agen-alebench-short-glm54max": (2437, 108604, 1747),
        "agen-alebench-short-inkling2minimax": (2846, 45306, 1747), "agen-alebench-short-mercury3high": (2348, 65620, 939)}
ALE_OLD = "Cache reads implied by the billed cost are removed; the gross count is {}x this."
ALE_NEW = ("Compute credits the caching a sensible operator would use: across the 15 samples the prompt "
           "is written once and read fourteen times. The run billed no cache discount or only a partial one.")
for pid, (i, o, rd) in ALE4.items():
    r = ROW[pid]
    T = float(r["tokens"])
    guard(abs(15 * (i - rd + o) / T - 1) < 3e-3, ("ale", pid))
    newT = 15 * o + i
    import re as _re
    m = _re.search(r"Cache reads implied by the billed cost are removed; the gross count is [\d.]+x this\.", r["notes"])
    guard(m, pid)
    note = r["notes"].replace(m.group(0), ALE_NEW)
    if pid.endswith("dsv41flash1017max"):
        # operation_count on DeepSeek's split: 2 (8B x processed input + 16B x output) + attention at 9,000
        F = float(r["compute_flops"])
        w_old = 2 * (8e9 * 15 * (i - rd) + 16e9 * 15 * o)
        w_new = 2 * (8e9 * i + 16e9 * 15 * o)
        a_c = F - w_old
        f = newT / T
        lo, hi = float(r["compute_flops_low"]), float(r["compute_flops_high"])
        put(pid, "ALE-Bench", "ale_one_write_fourteen_reads", newT, w_new + a_c * f,
            w_new + (lo - w_old) * f, w_new + (hi - w_old) * f, acct=None,
            detail=f"input {i}, output {o}, reads deducted as run {rd}; DeepSeek split",
            note=note.replace("on `dsv41flash1017max` it is 15 x (input - cache reads + output), as first built", ""))
    else:
        linear(pid, "ALE-Bench", "ale_one_write_fourteen_reads", newT / T, acct=None,
               detail=f"input {i}, output {o}, reads deducted as run {rd}", note=note)

# ===================================================================== BALROG ==
# One call per step; only the 424-token instruction prompt repeats. The padding rule is the
# per-run cost comparison in the docstring: pad the prompt to the provider's minimum only where
# one padded write plus a read on every later call costs materially less over the episode
# than sending 424 tokens fresh on every call. OpenAI caches automatically from 1,024 tokens
# at a tenth of the input rate: the padded read costs 102 against 424 fresh, and even with the
# 1.25x write GPT-5.6 and later carry, the extra 856 on the first call is recovered in three
# calls. Gemini 2.5 Flash (run 2025-07-22) caches implicitly from 1,024 at a tenth, with no
# write premium. Self-hosted vLLM and the NIM-served open-weight DeepSeek-R1 cache the prefix
# with no minimum. xAI caches automatically on every request with no minimum stated (docs.x.ai
# models page, Wayback capture 2025-07-12, which lists grok-4-0709; the run is dated 2025-07-23),
# so Grok 4 reads the unpadded 424 tokens after one write, as the open-weight rows do. Left:
# Gemini 2.5 Pro (run before implicit caching existed), and Gemini 3, whose 4,096 minimum read
# at a tenth costs 410 against 424 fresh: the first padded call costs 3,672 extra and each later
# call saves 14, so caching breaks even at about 255 calls, and on these rows' 218 to 302.5
# steps the net is within about 1% of the input bill either way. Opus 4.5 (4,096 at a 1.25x
# write) was left by recompute_cached.py on the same comparison.
BAL = {"game-balrog-crafter-gpt5minimal": (245.1, 1024, "openai"), "game-balrog-crafter-gpt6astramax": (394.8, 1024, "openai"),
       "game-balrog-crafter-gpt56solmax": (205.2, 1024, "openai"), "game-balrog-crafter-gpt56lunamax": (280.5, 1024, "openai"),
       "game-balrog-crafter-gpt56terramax": (221.3, 1024, "openai"),
       "game-balrog-crafter-gemini25flash": (183.3, 1024, "google"),
       "game-balrog-crafter-deepseekr1": (211.4, 424, "open"), "game-balrog-crafter-rekaflash3": (194.7, 424, "open"),
       "game-balrog-crafter-grok4": (261.7, 424, "xai")}
for pid, (calls, mn, kind) in BAL.items():
    r = ROW[pid]
    T, F = float(r["tokens"]), float(r["compute_flops"])
    d_tok = 424.0 * calls - mn
    d_F = d_tok * term(r["model_id"], None, float(r["attention_context"]))
    guard(abs(term(r["model_id"], None, float(r["attention_context"])) * T / F - 1) < 5e-3, ("bal repro", pid))
    f = (F - d_F) / F
    lo, hi = num(r["compute_flops_low"]), num(r["compute_flops_high"])
    s_ = ("Compute reads the 424-token instruction prompt from cache, padded to the 1,024 tokens OpenAI's automatic caching needs, as a cost-minimizing operator would; the shorter prompt was never cached as run."
          if kind == "openai" else
          "Compute reads the 424-token instruction prompt from cache, padded to the 1,024 tokens Gemini 2.5 Flash's implicit caching needs, as a cost-minimizing operator would; the shorter prompt was never cached as run."
          if kind == "google" else
          "Compute reads the 424-token instruction prompt from cache after the first call, as xAI's automatic caching, on for every request, allows; no cached tokens are reported for the run."
          if kind == "xai" else
          "Compute reads the 424-token instruction prompt from the server's prefix cache after the first call, as an operator serving these open weights sensibly would; the run did not enable it.")
    put(pid, "BALROG", "balrog_instruction_prefix_cached", T - d_tok, F * f,
        None if lo is None else lo * f, None if hi is None else hi * f,
        detail=f"{calls} calls per episode; prefix {'cached unpadded' if kind in ('open', 'xai') else 'padded to 1,024'}",
        note=(r["notes"].rstrip() + " " + s_).strip())

# ===================================================================== LUMEN ==
# Title/abstract screening is two independent calls per record (Gemini 3.1 Pro and GPT-4.1
# Mini), each the screener system prompt, then the review's PICO and screening criteria as
# JSON, then the record (LUMEN v3 lumen/agents/screener.py, read 2026-12-22; copies in
# agent-work/candidates/remaining-caching-2026-12/lumen-sources/). Everything before the record is identical across a review's thousands of
# calls. Static block: the 195-token system prompt (o200k) plus PICO and criteria JSON, at
# least 450 tokens in all. The share is taken against each review's own per-call screening
# input, the basis the rows use: its dollar-allocated screening input over its derived call
# count (Table S3), 789 to 832 tokens on D1, D2, D4 and D5. The record (title and abstract)
# takes the rest, taken at no less than 300 tokens, so the block is 450 tokens to the per-call
# input less 300: a share of 450/p to (p - 300)/p, central their geometric mean. D3's
# allocation gives 200 tokens per call, which cannot hold the block and a record (the D3 cost
# outlier lumen.md describes), so D3 takes the mean of the other four reviews' shares.
# Caching pays on both screeners under the per-run cost comparison: Gemini 3.1 Pro pads to its
# 4,096 minimum and reads it at a tenth of the input rate, 410 token-equivalents against 450
# or more fresh on every call, with no write premium; GPT-4.1 Mini pads to 1,024 at a quarter
# (256). The padded block is written once per review, against thousands of calls.
# Screening input is 94.7% of screening tokens (Table S1: 5,160,000 of 5,448,000). The
# removed positions come out of the parameter term at the screening phase's 1.24e11 per token;
# the attended context is held, since screening's short contexts barely move it. Other phases
# are unchanged: extraction rounds rebuild their prompts per round.
lumen_calc = json.loads((DER / "lumen" / "calculations.json").read_text())
SCR_IN = 5160000 / 5448000
BLOCK_LO, RECORD_MIN = 450.0, 300.0
CALLS = {k: v["derived_screening_calls"]
         for k, v in lumen_calc["scenarios"]["screening_allocated_by_derived_calls"]["per_review"].items()}
LUMEN_SHARE = {}
for dkey, pr in lumen_calc["per_review"].items():
    p_call = pr["by_phase"]["P3.1_screen"]["input_tokens"] / CALLS[dkey]
    if p_call >= BLOCK_LO + RECORD_MIN:
        lo_, hi_ = BLOCK_LO / p_call, (p_call - RECORD_MIN) / p_call
        LUMEN_SHARE[dkey] = (lo_, hi_, math.sqrt(lo_ * hi_), p_call)
others = list(LUMEN_SHARE.values())
guard(len(others) == 4, ("lumen per-call basis", {k: v[3] for k, v in LUMEN_SHARE.items()}))
for dkey in lumen_calc["per_review"]:
    if dkey not in LUMEN_SHARE:
        p_call = lumen_calc["per_review"][dkey]["by_phase"]["P3.1_screen"]["input_tokens"] / CALLS[dkey]
        LUMEN_SHARE[dkey] = tuple(statistics.mean(v[i] for v in others) for i in range(3)) + (p_call,)
for pid in [x for x in ROW if x.startswith("agen-lumen-")]:
    r = ROW[pid]
    dkey = pid.split("-")[2].upper()
    pr = lumen_calc["per_review"][dkey]
    Ts = pr["by_phase"]["P3.1_screen"]["tokens"]
    Pold = pr["compute_flops"]
    guard(abs(pr["tokens"] - float(r["tokens"])) < 1, pid)
    F_LO, F_HI, F_C, p_call = LUMEN_SHARE[dkey]
    fac = lambda f: (Pold - f * SCR_IN * Ts * 1.24e11) / Pold
    F, lo, hi = float(r["compute_flops"]), float(r["compute_flops_low"]), float(r["compute_flops_high"])
    saved = F_C * SCR_IN * Ts
    basis = ("its own screening input per call" if p_call >= BLOCK_LO + RECORD_MIN else
             "the other four reviews' mean, since this review's allocation gives too few screening tokens per call to hold the block")
    note = (r["notes"].rstrip() + f" Compute reads each review's static screening block (system prompt, PICO and "
            f"criteria) from cache on its thousands of screening calls, as a sensible operator would; no cache was "
            f"logged as run. The block is taken as {100 * F_LO:.0f}% to {100 * F_HI:.0f}% of screening input, on {basis}.")
    put(pid, "LUMEN", "screening_static_block_cached", float(r["tokens"]) - saved, F * fac(F_C),
        lo * fac(F_HI), hi * fac(F_LO),
        detail=f"screening tokens {Ts:.0f}; {p_call:.0f} input per call; {saved:.0f} read from cache at the central share {F_C:.3f} ({F_LO:.3f}-{F_HI:.3f})",
        spread=f"{fac(F_HI) / fac(F_C):.3f}-{fac(F_LO) / fac(F_C):.3f}", note=note)

# ===================================================================== left as run ==
def left(pid, reason):
    LEFT.append({"point_id": pid, "model_id": ROW[pid]["model_id"], "frontier": ROW[pid]["frontier"], "reason": reason})


for p in [x for x in ROW if x.startswith("reas-strawberry-")]:
    left(p, "One call per attempt with a prompt of about 15 tokens, under every provider's cache minimum; the 100 repeats are separate attempts")
for p in [x for x in ROW if x.startswith("memo-story-") and x.endswith("-taskpr")]:
    left(p, "One request per attempt (the story and the recall instruction); repeats are separate attempts at the work unit, so one attempt has nothing to cache")
left("research-vesper-openevolve-gpt52", "OpenEvolve makes one stateless call per candidate program, each prompt built from a different parent and inspirations; only a short system message repeats, worth a few percent at most, and the source gives neither its length nor the input/output split of the rounded 23,900 tokens per program")
for p in ("game-balrog-crafter-gemini25pro", "game-balrog-crafter-vlm-gemini25pro"):
    left(p, "Run 2025-04-25 on the Gemini 2.5 Pro experimental endpoint, before Google's implicit caching for 2.5 models; explicit caching then covered only Gemini 1.5 at a 32,768-token minimum (the merged GAIA Gemini 2.0 Flash finding)")
for p in ("game-balrog-crafter-gemini3pro", "game-balrog-crafter-gemini3flash", "game-balrog-crafter-gemini31pro", "game-balrog-crafter-gemini31prothinking"):
    left(p, "Gemini 3's caching minimum is 4,096 tokens at a tenth of the input rate: the padded first call costs 3,672 token-equivalents extra and each later call saves 14 against sending the 424-token prompt fresh, so caching breaks even at about 255 calls and on these episodes (218 to 302.5 steps) the net is within about 1% of the input bill either way; a cost-minimizing operator gains nothing (the merged Opus 4.5 call)")
left("work-gdpval-collection-gpt5", "Compute inverts an invoice at an assumed 4:1 input:output ratio with no cache split; caching would raise the positions the dollars buy and lower the processed share, so the direction is unknown. The row is below and no frontier rests on it")
left("writing-sketchagent-quickdraw-sonnet35", "One call per sketch; nothing in one attempt repeats")
for p in ("lang-exam-gre-verbal-gpt4", "writing-news-summary-textdavinci002", "lang-bigbench-parity-palm"):
    left(p, "No provider offered prompt caching for this model at the time (2022-2023), and the prefixes are a few hundred tokens")
# ===================================================================== placeholders ==
def fmtk(x):
    return f"{x:,.0f}"


rp = INFO["reas-lean-textbook-algcomb-opus45"]
REPL = {
    "PLACEHOLDER_REPO": (f"one cached dialog per agent ({REPO_READ[0] / 1e9:.2f}B processed tokens on Appendix A's geometry, "
                         f"1,813 added per turn) and the METR cached-run recipe per agent ({REPO_READ[1] / 1e9:.2f}B), "
                         f"geometric mean {rp['Pc'] / 1e9:.2f}B, against {rp['T_old'] / 1e9:.1f}B as run; cache expiry between turns is not modelled."),
}
p2 = INFO["coding-paper2env-apt-sonnet37"]
REPL["PLACEHOLDER_P2E"] = (f"Cache counts are absent and the run set no cache control; compute credits the caching a sensible operator "
                           f"would use, {fmtk(p2['Pc'])} processed tokens, the geometric mean of one cached thread over the 34 turns and "
                           f"the METR cached-run recipe, against {fmtk(p2['T_old'])} as run.")
m_ = INFO["agen-mlebench-operand-insults"]
REPL["PLACEHOLDER_MLE"] = (f"Cache decomposition is unavailable; compute credits GPT-5's automatic caching, {fmtk(m_['Pc'])} text tokens, the "
                           f"geometric mean of a stable cached prefix with the notebook re-sent each turn and a fully append-only "
                           f"dialog, against {fmtk(m_['T_old'])} as run.")
pk = INFO["game-pokemon-crystal-gemini3pro-red"]
REPL["PLACEHOLDER_POKE"] = (f"No cache split is published; compute reads 91% to 94.9% of input from Gemini's cache, the measured shares "
                            f"of the Minecraft Gemini 4 Argon agent and of Google's Terminal-Bench 4.1 runs, giving {pk['Pc'] / 1e6:,.0f}M "
                            f"processed text tokens against {pk['T_old'] / 1e6:,.0f}M as run.")
for pid in VB:
    v = INFO[pid]
    REPL.setdefault("PLACEHOLDER_VB", {})[pid] = (
        f"No cache split is published. The harness trims the context at about 69,000 tokens, keeping 61%; compute "
        f"credits caching between trims and rewrites the kept history after each, at the METR constant of 1,269 new "
        f"tokens per call: {v['Pc'] / 1e6:.2f}M processed against {v['T_old'] / 1e6:.1f}M as run.")
vi = INFO["agen-village-gpt5-first-site"]
REPL["PLACEHOLDER_VIL"] = (f"Compute credits GPT-5's automatic caching of the session history: {fmtk(vi['Pc'])} text tokens, the geometric "
                           f"mean of append-only reuse within each session ({fmtk(vi['Ta'])}) and the {100 * vi['share']:.0f}% cached share "
                           f"the Claude agents realize on the same scaffold ({fmtk(vi['Tb'])}), against {fmtk(float(ROW['agen-village-gpt5-first-site']['tokens']))} as run.")
REPL["PLACEHOLDER_AIS"] = ("Compute reads a 1,024-token recurring prefix from cache on every call, Claude's as well as the GPT-4o "
                           "and o3-mini helpers', although the Claude route set no cache control.")
for pid, o in OUT.items():
    n = o.get("notes")
    if n is None:
        continue
    for k_, v_ in REPL.items():
        if k_ in n:
            n = n.replace(k_, v_[pid] if isinstance(v_, dict) else v_)
    guard("PLACEHOLDER" not in n, pid)
    o["notes"] = n

# ===================================================================== outputs ==
COLS = ["tokens", "tokens_accounting", "compute_flops", "compute_flops_low", "compute_flops_high",
        "attention_context", "attention_ratio", "notes"]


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
for y in sub:
    if y["compute_flops_low"]:
        guard(float(y["compute_flops_low"]) <= float(y["compute_flops"]) * (1 + 1e-9) <= float(y["compute_flops_high"]) * (1 + 2e-9), ("bar", y["point_id"]))

changes, rowsout = [], []
for x, y in zip(POINTS, sub):
    pid = x["point_id"]
    if pid not in OUT:
        if tags_new[pid] != x["frontier"]:
            changes.append({"point_id": pid, "column": "frontier", "old": x["frontier"], "new": tags_new[pid]})
        continue
    for c in COLS:
        if c in OUT[pid] and x[c] != y[c]:
            if c in ("compute_flops", "compute_flops_low", "compute_flops_high", "tokens", "attention_context",
                     "attention_ratio") and x[c] and y[c] and abs(float(y[c]) / float(x[c]) - 1) < 1e-12:
                continue
            changes.append({"point_id": pid, "column": c, "old": x[c], "new": y[c]})
    if tags_new[pid] != x["frontier"]:
        changes.append({"point_id": pid, "column": "frontier", "old": x["frontier"], "new": tags_new[pid]})
    o = OUT[pid]
    # margin over the runner-up on the task (cheapest other match/above row)
    task = x["task_id"]
    mates = sorted([(float(z["compute_flops"]), z["point_id"]) for z in sub if z["task_id"] == task
                    and z["performance_vs_human"] in ("match", "above")])
    margin = ""
    if len(mates) > 1 and tags_new[pid] == "yes":
        margin = f"{mates[1][0] / mates[0][0]:.3f} ({mates[1][1]})"
    rowsout.append({"point_id": pid, "model_id": x["model_id"], "group": o["group"], "rule": o["rule"],
                    "task_id": task, "performance_vs_human": x["performance_vs_human"],
                    "compute_flops_old": x["compute_flops"], "compute_flops_new": y["compute_flops"],
                    "factor": f"{float(y['compute_flops']) / float(x['compute_flops']):.4f}",
                    "low_new": y["compute_flops_low"], "high_new": y["compute_flops_high"],
                    "caching_spread_low_high": o["spread"], "frontier_old": x["frontier"], "frontier_new": tags_new[pid],
                    "runner_up_over_frontier": margin, "detail": o["detail"]})

fr = []
byid = {y["point_id"]: y for y in sub}
for task, ro in rec_old.items():
    rn = rec_new[task]
    if ro["winner"] != rn["winner"]:
        fr.append({"task_id": task, "winner_old": ro["winner"] or "", "winner_new": rn["winner"] or "",
                   "winner_new_flops": byid[rn["winner"]]["compute_flops"] if rn["winner"] else ""})


def write(name, rows, fields):
    with open(OUTDIR / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


write("changes.csv", changes, ["point_id", "column", "old", "new"])
write("rows.csv", rowsout, list(rowsout[0]))
write("frontier-changes.csv", fr, ["task_id", "winner_old", "winner_new", "winner_new_flops"])
write("left-as-run.csv", LEFT, ["point_id", "model_id", "frontier", "reason"])
lines = [f"rows changed: {len(rowsout)}; cells changed: {len(changes)}; left as run: {len(LEFT)}"]
groups = {}
for x in rowsout:
    groups.setdefault(x["group"], []).append(float(x["factor"]))
for g_, v in groups.items():
    lines.append(f"  {g_:18s} rows {len(v):3d}  factor median {statistics.median(v):.4f}  min {min(v):.4f}  max {max(v):.4f}")
lines.append(f"tasks whose frontier row changes: {len(fr)}")
for x in fr:
    lines.append(f"  {x['task_id']}: {x['winner_old']} -> {x['winner_new']}")
for x in rowsout:
    if x["frontier_new"] == "yes":
        lines.append(f"  frontier {x['point_id']}: {float(x['compute_flops_old']):.3g} -> {float(x['compute_flops_new']):.3g}, runner-up {x['runner_up_over_frontier'] or 'none'}")
text = "\n".join(lines)
print(text)
(OUTDIR / "summary.txt").write_text(text + "\n", encoding="utf-8")
