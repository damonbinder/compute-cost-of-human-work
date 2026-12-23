#!/usr/bin/env python3
"""MirrorCode leaderboard rows (Epoch AI, December 2026), research/mirrorcode-leaderboard.md.

    python3 build_rows.py --cells mirrorcode_cells.csv --leaderboard mirrorcode.csv \
        --donor mirrorcode-run-records.csv --tb-board <Terminal-Bench 4.1 board entries csv> \
        --tb-december <Terminal-Bench 4.1 December run totals csv> --models ../../models.csv \
        --prices ../cost/list-prices.csv --extra-prices prices.csv --model-map model-map.csv \
        --extra-models <models csv, may be ../../models.csv again> --points ../../points.csv \
        --arch ../attention-correction --frontier ../frontier --outdir <output dir>

The cells file and mirrorcode.csv are Epoch's (https://epoch.ai/data/mirrorcode_cells.csv and
benchmark_data.zip); the donor records are the MirrorCode preliminary records behind
research/mirrorcode.md. The Terminal-Bench inputs feed only the comparison with the vendor
cache shares that the paper's costs rule out. Standard library only,
plus the dataset's research/attention-correction/architectures.py (imported read-only) for the
attention shape an `estimated` model takes at the ends of its parameter band, and
research/frontier/frontier.py (imported read-only) to report which task frontiers move.

Conversion from Epoch's median dollar cost to counted tokens (fresh input, cache writes, output):
  One call of the MirrorCode agent processes u new input tokens and o output tokens at a prefix
  of P tokens, of which P - u are cache reads. u and o are measured on the ten Opus 4.6 MirrorCode
  preliminary records (29,711 calls): u = 1,216, o = 301, and 52.7% of u is written to cache
  where the sheet charges a write. Per call, at the row model's sheet,
      c(P) = (P - u) p_cr + u ((1 - w) p_in + w p_cw) + o p_out
  and k(P) = (u + o) / c(P) counted tokens per dollar. Tokens = median cost * k(P).
  P has two readings:
      P_B = 96,900, measured on the same ten records (the paper's prototype scaffold);
      P_C = 130,100 (169,100 in Opus 4.7 tokens), the prefix at which the same cadence reproduces the paper's mean cost per call
            for Opus 4.7 on the released scaffold, $106 per attempt (Table 8) over 1,034 calls per
            attempt (Table 9), at Opus 4.7's list prices.
  The central is their geometric mean, 112,300; the bounds take each end.
  Prefixes within a run are taken as spread evenly over [0, 2P]. Where a sheet bills a whole
  request at higher rates past a prompt threshold (Haiku 5.5 at 100,000 of its own tokens; Grok
  4.5-4.7, Muse Ember and Gemini 3.1 Pro at 200,000), a share 1 - threshold / 2P of calls pays
  the higher tier. Claude 4.7-and-later models count P, u and o in their own tokens, 1.3x.
compute_flops = 2 N tokens + 4 L d ctx tokens, ctx = min(P, 200,000, tokens / 2).
Range: parameter band times the two prefix readings, each end recomputed with its own tokens
and context.
"""
import argparse, csv, json, math, statistics, sys
from pathlib import Path

GOTREE_ESTIMATE_WEEKS = [(1.5, 2.5), (13.0, 17.0), (3.0, 3.0), (13.0, 13.0)]
HOURS_PER_WEEK = 40.0
GOTREE_LOC = 16905
GOTREE_TESTS = 2001
TARGETS = {
    "ruff":        {"loc": 250000, "tests": 761 + 61,  "lang": "Rust",    "desc": "the ruff Python linter (linting only)"},
    "pkl":         {"loc": 61000,  "tests": 733 + 37,  "lang": "Java",    "desc": "the Pkl configuration language evaluator"},
    "cprepro":     {"loc": 27000,  "tests": 680 + 630, "lang": "C",       "desc": "the GCC C preprocessor"},
    "giac_subset": {"loc": 31000,  "tests": 78 + 159,  "lang": "C++",     "desc": "the Giac computer algebra system, on definite integration and Groebner bases only"},
    "texmacros":   {"loc": 18000,  "tests": 125 + 125, "lang": "C",       "desc": "the TeX macro-expansion engine of pdfTeX"},
    "gotree":      {"loc": GOTREE_LOC, "tests": GOTREE_TESTS, "lang": "Go", "desc": "the gotree phylogenetics toolkit"},
    "mailauth":    {"loc": 16000,  "tests": 851 + 702, "lang": "Rust",    "desc": "the mailauth email-authentication verifier (SPF, DKIM, DMARC)"},
    "brotlid":     {"loc": 13000,  "tests": 113 + 82,  "lang": "C",       "desc": "the Brotli decompressor"},
    "wren_cli":    {"loc": 7800,   "tests": 853 + 694, "lang": "C",       "desc": "the Wren language interpreter"},
    "nonogrid":    {"loc": 5900,   "tests": 354 + 247, "lang": "Rust",    "desc": "the nonogrid nonogram solver"},
    "sed":         {"loc": 4100,   "tests": 470 + 324, "lang": "C",       "desc": "the sed stream editor"},
    "tssql":       {"loc": 2100,   "tests": 248 + 10,  "lang": "Haskell", "desc": "tssql, which runs SQL SELECT queries over CSV files"},
    "bib2json":    {"loc": 2000,   "tests": 126 + 10,  "lang": "Haskell", "desc": "pandoc's BibTeX-to-CSL-JSON conversion"},
}
GOTREE_DESC = ("Reimplement a 16,905-line Go phylogenetics toolkit (gotree) from its behavior alone — you can run "
               "the original and see its tests, but not read its source — until your output matches byte-for-byte.")
PRIVATE = {"private_M", "private_L"}
LOC_OVERSTATES_SCOPE = {"ruff", "giac_subset"}
SOFT_FLOOR_H_PER_LOC = 20.0 / 2000

CONTEXT_CAP = 200000.0
DONOR_MODEL = "anthropic/claude-opus-4-6"
# Paper (arXiv 2606.30182 v2) Appendix E.2: Opus 4.7 on the released scaffold.
PAPER_OPUS47_MEAN_COST = 106.0      # Table 8, mean cost per attempt, USD
PAPER_OPUS47_MEAN_CALLS = 1034.0    # Table 9, mean API calls per attempt
PAPER_OPUS47_SHEET = {"in": 5.0, "cw": 6.25, "cr": 0.5, "out": 25.0}
PAPER_USD_PER_10B = 6000.0          # section 2.4, "10 billion tokens cost roughly $6,000"
PAPER_MAX_TOKENS_OPUS47 = 4.9e9     # section 2.4, "Opus 4.7 used at most 4.9 billion tokens"
PAPER_MAX_COST_OPUS47 = 2846.0      # Table 8, max cost per attempt
PAPER_GEMINI_BUDGET = 1.0e10        # section 2.4, Gemini 3.1 Pro "sometimes hit the 10 billion token budget"
PAPER_GEMINI_MAX_COST = 2698.0      # Table 8, max cost per attempt
GEMINI31PRO_SHEET = {"in": 2.0, "cw": None, "cr": 0.2, "out": 12.0}

# Claude 4.7 and later use a tokenizer that counts about 30% more tokens for the same text
# (prices2/anthropic-20261021.txt); the donor (Opus 4.6) and every other vendor are taken in donor units.
NEW_TOKENIZER = {"claude-opus-4-7", "claude-opus-4-8", "claude-opus-5-max", "claude-opus-5-5", "claude-sonnet-5",
                 "claude-sonnet-5-5", "claude-haiku-5-5", "claude-fable-5", "claude-fable-5-1", "claude-fable-5-2"}
TOKENIZER_FACTOR = 1.3
# Per-request long-context tiers (whole request at the higher rates once the prompt passes the threshold,
# in the model's own tokens). OpenAI's 272,000 tier is not listed: under the prefix spread used here no
# call reaches it at either reading.
TIERS = {
    "claude-haiku-5-5": {"T": 100000.0, "hi": {"in": 0.50, "cw": 0.625, "cr": 0.05, "out": 2.50}},
    "grok-4-5": {"T": 200000.0, "hi": {"in": 4.0, "cw": None, "cr": 0.60, "out": 12.0}},
    "grok-4-6": {"T": 200000.0, "hi": {"in": 4.0, "cw": None, "cr": 1.00, "out": 12.0}},
    "grok-4-7": {"T": 200000.0, "hi": {"in": 4.0, "cw": None, "cr": 1.00, "out": 12.0}},
    "muse-ember": {"T": 200000.0, "hi": {"in": 0.30, "cw": None, "cr": 0.012, "out": 1.50}},
    "gemini-3.1-pro-preview": {"T": 200000.0, "hi": {"in": 4.0, "cw": None, "cr": 0.40, "out": 18.0}},
}

# Epoch alias -> (model_id, point_id suffix or None). Settled from the evidence (review, open case 6).
ALIAS_MODEL = {
    "gemini-3.7-flash_high": ("gemini-3-8-flash", "3-7-endpoint"),
    "deepseek-v4.1-flash_max": ("deepseek-v4-1-flash-1017", None),
}
# Sheets corrected from the second pass.
SHEET_OVERRIDE = {
    # implicit caching, as for the other Alibaba rows (review finding P2)
    "qwen3.7-max": {"in": 2.50, "cw": None, "cr": 0.50, "out": 7.50,
                    "source": "research/cost/list-prices.csv input and output; implicit cache hit at 20% of input, "
                              "no write charge, https://web.archive.org/web/20261003071628/https://www.alibabacloud.com/help/en/model-studio/context-cache",
                    "rule": "implicit caching (automatic, cannot be disabled); qwen3.7-max listed among implicit-cache models"},
    # the 3.7 alias ran on gemini-3.8-flash: its sheet on the run date
    "gemini-3.7-flash_high": {"in": 0.75, "cw": None, "cr": 0.075, "out": 3.75,
                              "source": "https://web.archive.org/web/20261021080840/https://ai.google.dev/gemini-api/docs/pricing",
                              "rule": "gemini-3.8-flash introductory rates through 2026-12-31; implicit caching, no write charge"},
}
# Models whose size is not settled: tokens built, compute left to the merge. Empty since the size reviews.
PENDING_SIZE = {}

TB_VENDOR = {
    "Opus 5.5": "anthropic", "Fable 5.2": "anthropic", "Sonnet 5.5": "anthropic", "Fable 5.1": "anthropic",
    "Opus 5": "anthropic", "Fable 5": "anthropic", "Haiku 5.5": "anthropic", "Opus 4.8": "anthropic",
    "Sonnet 5": "anthropic",
    "GPT-6.2 Astra": "openai", "GPT-6.2 Sol": "openai", "GPT-6.1 Sol": "openai", "GPT-6 Astra": "openai",
    "GPT-6.1 Terra": "openai", "GPT-6 Sol": "openai", "GPT-5.6 Sol": "openai", "GPT-5.6 Terra": "openai",
    "GPT-5.6 Luna": "openai", "GPT-6 Luna": "openai", "GPT-5.4 Mini": "openai", "GPT-6.3 Astra": "openai",
    "Gemini 4 Carbon": "google", "Gemini 4 Neon": "google", "Gemini 4 Hydrogen": "google",
    "Gemini 4 Argon": "google", "Gemini 3.8 Flash": "google", "Gemini 3.7 Flash": "google",
    "Gemini 3.1 Pro": "google", "Gemini Helium": "google",
    "Grok 4.6": "xai", "Grok 4.5": "xai", "Grok 4.7": "xai",
    "Muse Wonder": "meta", "Muse Ember": "meta", "Muse Spark 1.3": "meta", "Muse Ember 1.1": "meta",
    "GLM-5.3": "zhipu", "GLM-5.3-Flash": "zhipu", "GLM 5.4": "zhipu",
    "DeepSeek V4.1 Flash 1017": "deepseek", "DeepSeek V4 Pro 0813": "deepseek", "DeepSeek V4.1 Flash 1214": "deepseek",
    "Kimi K3.1 Pro": "moonshot", "Kimi K3": "moonshot",
    "Qwen3.8-Max-0902": "alibaba", "Qwen4 Max": "alibaba",
    "Mistral Large 4": "mistral",
}
MODEL_VENDOR_PREFIX = [("claude", "anthropic"), ("gpt", "openai"), ("gemini", "google"), ("grok", "xai"),
                       ("muse", "meta"), ("glm", "zhipu"), ("deepseek", "deepseek"), ("kimi", "moonshot"),
                       ("qwen", "alibaba"), ("mistral", "mistral"), ("hy4", "tencent")]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def slug(s):
    return s.lower().replace("_", "-").replace(".", "-")


def vendor_of(model_id):
    for p, v in MODEL_VENDOR_PREFIX:
        if model_id.startswith(p):
            return v
    return None


def human_time():
    mids = [(a + b) / 2 for a, b in GOTREE_ESTIMATE_WEEKS]
    gotree_h = statistics.fmean(mids) * HOURS_PER_WEEK
    per_loc = gotree_h / GOTREE_LOC
    per_test = gotree_h / GOTREE_TESTS
    out = {}
    for t, d in TARGETS.items():
        if t == "gotree":
            out[t] = {"hours": gotree_h, "seconds": round(gotree_h * 3600), "low": None, "high": None,
                      "evidence": "source_estimate"}
            continue
        h = d["loc"] * per_loc
        alts = {"exp0.8": gotree_h * (d["loc"] / GOTREE_LOC) ** 0.8,
                "exp1.2": gotree_h * (d["loc"] / GOTREE_LOC) ** 1.2,
                "tests": d["tests"] * per_test}
        soft_floor = d["loc"] * SOFT_FLOOR_H_PER_LOC
        used = {k: v for k, v in alts.items() if k != "tests" or v >= soft_floor}
        lo, hi = min(min(used.values()), h), max(max(used.values()), h)
        out[t] = {"hours": h, "seconds": round(h * 3600), "low": round(lo * 3600), "high": round(hi * 3600),
                  "alternatives_hours": {k: round(v, 2) for k, v in alts.items()},
                  "test_transfer_in_range": "tests" in used, "evidence": "llm_estimate_judgment"}
    return out


def donor(path):
    recs = [r for r in read(path) if r["model"] == DONOR_MODEL]
    k = ["input_tokens", "cache_write", "cache_read", "output_tokens", "assistant_messages"]
    t = {x: sum(int(r[x]) for r in recs) for x in k}
    calls = t["assistant_messages"]
    all_in = t["input_tokens"] + t["cache_write"] + t["cache_read"]
    uncached = t["input_tokens"] + t["cache_write"]
    per_record = []
    for r in recs:
        ai = int(r["input_tokens"]) + int(r["cache_write"]) + int(r["cache_read"])
        per_record.append({"target": r["target"], "language": r["language"], "calls": int(r["assistant_messages"]),
                           "prefix": ai / int(r["assistant_messages"]),
                           "cache_share": int(r["cache_read"]) / ai,
                           "new_input_per_call": (int(r["input_tokens"]) + int(r["cache_write"])) / int(r["assistant_messages"]),
                           "output_per_call": int(r["output_tokens"]) / int(r["assistant_messages"])})
    return {"n_records": len(recs), "totals": t, "calls": calls,
            "u": uncached / calls, "o": t["output_tokens"] / calls, "prefix": all_in / calls,
            "w": t["cache_write"] / uncached, "cache_share": t["cache_read"] / all_in,
            "output_per_input": t["output_tokens"] / all_in, "per_record": per_record}


def tb_runs(board_path, dec_path):
    runs = []
    for r in read(board_path):
        g, c, o = num(r["uncached_input_tokens"]), num(r["cached_input_tokens"]), num(r["output_tokens"])
        if not g:
            continue
        runs.append({"model": r["model"], "effort": r["effort"], "agent": r["agent"],
                     "vendor": TB_VENDOR.get(r["model"]), "s": c / g, "o": o / g, "valid": c <= g})
    for r in read(dec_path):
        g, c, o = float(r["gross_input"]), float(r["cache_reads"]), float(r["output"])
        runs.append({"model": r["model"], "effort": r["effort"], "agent": r["agent"],
                     "vendor": TB_VENDOR.get(r["model"]), "s": c / g, "o": o / g, "valid": c <= g})
    return runs


def blend_uncached(sheet, w):
    if sheet["cw"] is None:
        return sheet["in"]
    return (1 - w) * sheet["in"] + w * sheet["cw"]


def call_cost(p, sheet, dn, tau=1.0):
    """USD per call at prefix p, all in the model's own tokens (per-million prices)."""
    u, o = tau * dn["u"], tau * dn["o"]
    return ((p - u) * sheet["cr"] + u * blend_uncached(sheet, dn["w"]) + o * sheet["out"]) / 1e6


def mean_call_cost(P_own, sheet, dn, tau=1.0, tier=None):
    """Prefixes spread evenly over [0, 2 P_own]: the context grows from near empty after each compaction."""
    if tier is None or 2 * P_own <= tier["T"]:
        return call_cost(P_own, sheet, dn, tau), 0.0
    T = tier["T"]
    f = 1.0 - T / (2 * P_own)
    hi = dict(tier["hi"])
    return ((1 - f) * call_cost(T / 2, sheet, dn, tau) + f * call_cost((T + 2 * P_own) / 2, hi, dn, tau)), f


def k_at(P, sheet, dn, tau=1.0, tier=None):
    """Counted tokens (model's own) per dollar at donor-unit prefix P."""
    c, f = mean_call_cost(tau * P, sheet, dn, tau, tier)
    return tau * (dn["u"] + dn["o"]) / c, f


def k_tb_vendor(sheet, vendor, runs, w):
    """Reading A (the ruled method of the second pass): vendor's Terminal-Bench 4.1 median."""
    own = [r for r in runs if r["valid"] and r["vendor"] == vendor]
    ks = []
    for r in own:
        u = 1.0 - r["s"]
        cost = u * blend_uncached(sheet, w) + r["s"] * sheet["cr"] + r["o"] * sheet["out"]
        ks.append((u + r["o"]) / cost * 1e6)
    return statistics.median(ks) if ks else None


def sheet_for(alias, model_id, date, prices, extra):
    if alias in SHEET_OVERRIDE:
        return dict(SHEET_OVERRIDE[alias])
    if model_id in SHEET_OVERRIDE:
        return dict(SHEET_OVERRIDE[model_id])
    for p in extra:
        if p["epoch_alias"] == alias:
            if not p["input_usd_per_m"]:
                return None
            return {"in": num(p["input_usd_per_m"]), "cw": num(p["cache_write_usd_per_m"]),
                    "cr": num(p["cached_input_usd_per_m"]), "out": num(p["output_usd_per_m"]),
                    "source": p["source_url"], "rule": p["rule"]}
    for p in prices:
        if p["model_id"] != model_id:
            continue
        s, e = p["price_sheet_start"], p["price_sheet_end"]
        if (not s or s <= date) and (not e or date <= e):
            return {"in": num(p["input_usd_per_m"]), "cw": num(p["cache_write_usd_per_m"]),
                    "cr": num(p["cached_input_usd_per_m"]), "out": num(p["output_usd_per_m"]),
                    "source": "research/cost/list-prices.csv", "rule": f"window {s} to {e or 'open'}"}
    return None


def flops_at(n_active, layers, width, tokens, P):
    ctx = min(P, CONTEXT_CAP, tokens / 2.0)  # P in the model's own tokens
    return 2.0 * n_active * tokens + 4.0 * layers * width * ctx * tokens, ctx


def compute(cost, sheet, model, dn, P, arch, tier, tau):
    active = num(model["active_parameters"])
    lo_p, hi_p = num(model["active_parameters_low"]), num(model["active_parameters_high"])
    layers, width = int(model["attention_layers"]), int(model["attention_width"])
    ends = {}
    for name, p in P.items():
        k, f = k_at(p, sheet, dn, tau, tier)
        ends[name] = {"P": p, "P_own": tau * p, "k": k, "tokens": cost * k, "tier_share": f}
    c = ends["central"]
    flops, ctx = flops_at(active, layers, width, c["tokens"], c["P_own"])
    ratio = 2.0 * layers * width * ctx / active

    def shape(n):
        if model["attention_basis"] == "estimated":
            return arch.shape_from_active(n, arch.family_for(model["company"]))
        return layers, width

    has_p = lo_p is not None and hi_p is not None
    n_lo, n_hi = (lo_p, hi_p) if has_p else (active, active)
    lows, highs = [], []
    for name in ("B", "C"):
        e = ends[name]
        lows.append(flops_at(n_lo, *shape(n_lo), e["tokens"], e["P_own"])[0])
        highs.append(flops_at(n_hi, *shape(n_hi), e["tokens"], e["P_own"])[0])
    low, high = min(min(lows), flops), max(max(highs), flops)
    return {"flops": flops, "low": low, "high": high, "context": ctx, "ratio": ratio, "ends": ends,
            "tokens": c["tokens"], "tokens_low": min(ends["B"]["tokens"], ends["C"]["tokens"]),
            "tokens_high": max(ends["B"]["tokens"], ends["C"]["tokens"])}


def g(x, p=6):
    return "" if x is None else f"{float(x):.{p}g}"


def main():
    ap = argparse.ArgumentParser()
    for a in ("cells", "leaderboard", "donor", "tb_board", "tb_december", "models", "prices", "extra_prices",
              "model_map", "extra_models", "points", "arch", "frontier", "outdir"):
        ap.add_argument("--" + a.replace("_", "-"), required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.arch)
    sys.path.insert(0, a.frontier)
    import architectures as arch  # noqa: E402
    import frontier as fr  # noqa: E402

    cells = read(a.cells)
    started = {r["Model version"]: r["Started at"][:10] for r in read(a.leaderboard)}
    models = {m["model_id"]: m for m in read(a.models)}
    for m in read(a.extra_models):
        models.setdefault(m["model_id"], m)
    prices = read(a.prices)
    extra = read(a.extra_prices)
    mmap = {m["epoch_model"]: m for m in read(a.model_map)}
    with open(a.points, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames
        points = list(reader)
    dn = donor(a.donor)
    runs = tb_runs(a.tb_board, a.tb_december)
    ht = human_time()

    # --- the two readings of the per-call prefix
    target = PAPER_OPUS47_MEAN_COST / PAPER_OPUS47_MEAN_CALLS * 1e6
    s47 = PAPER_OPUS47_SHEET
    t47 = TOKENIZER_FACTOR  # the paper's dollars are per Opus 4.7 token
    P_C_own = (target - t47 * dn["u"] * blend_uncached(s47, dn["w"]) - t47 * dn["o"] * s47["out"]
               + t47 * dn["u"] * s47["cr"]) / s47["cr"]
    P_C = P_C_own / t47
    P_B = dn["prefix"]
    P = {"B": P_B, "C": P_C, "central": math.sqrt(P_B * P_C)}

    def usd_per_m_total(p, sheet, tau=1.0):
        return call_cost(tau * p, sheet, dn, tau) / (tau * (p + dn["o"])) * 1e6

    checks = {
        "P_B": P_B, "P_C": P_C, "P_C_opus47_tokens": P_C_own, "P_central": P["central"],
        "gemini31pro_paper_mean_cost_per_call": 162.0 / 3118.0,
        "gemini31pro_prefix_at_paper_cost_per_call_donor_cadence":
            (162.0 / 3118.0 * 1e6 - dn["u"] * GEMINI31PRO_SHEET["in"] - dn["o"] * GEMINI31PRO_SHEET["out"]
             + dn["u"] * GEMINI31PRO_SHEET["cr"]) / GEMINI31PRO_SHEET["cr"],
        "opus47_usd_per_m_total": {"B": usd_per_m_total(P_B, s47), "C": usd_per_m_total(P_C, s47),
                                   "central": usd_per_m_total(P["central"], s47),
                                   "paper_roughly": PAPER_USD_PER_10B / 1e4,
                                   "paper_bound_max_token_run": PAPER_MAX_COST_OPUS47 / PAPER_MAX_TOKENS_OPUS47 * 1e6},
        "gemini31pro_usd_per_m_total": {"B": usd_per_m_total(P_B, GEMINI31PRO_SHEET),
                                        "C": usd_per_m_total(P_C, GEMINI31PRO_SHEET),
                                        "paper_bound_10B_run": PAPER_GEMINI_MAX_COST / PAPER_GEMINI_BUDGET * 1e6},
        "k_opus46": {n: k_at(p, s47, dn)[0] for n, p in P.items()},
    }
    # Reading A at the same two sheets, per Terminal-Bench 4.1 run, as dollars per million total tokens
    for vend, sheet, key in (("anthropic", s47, "tb41_anthropic_usd_per_m_total"),
                             ("google", GEMINI31PRO_SHEET, "tb41_google_usd_per_m_total")):
        vals = []
        for r in runs:
            if r["valid"] and r["vendor"] == vend:
                u = 1 - r["s"]
                vals.append((u * blend_uncached(sheet, dn["w"]) + r["s"] * sheet["cr"] + r["o"] * sheet["out"]) / (1 + r["o"]))
        checks[key] = {"min": min(vals), "median": statistics.median(vals), "max": max(vals), "n": len(vals)}
    checks["k_opus46"]["A_tb41_anthropic_median"] = k_tb_vendor(s47, "anthropic", runs, dn["w"])

    rows, pending, held, disp, calc = [], [], [], [], []
    for c in cells:
        em, tgt, lang = c["model"], c["target"], c["language"]
        n, s99, s100 = int(c["n"]), int(c["solved_99"]), int(c["solved_100"])
        mid, suffix = ALIAS_MODEL.get(em, (None, None))
        if mid is None:
            mid = mmap[em]["model_id"]
        if em == "gpt-5.6-sol_high" or em == "gpt-5.6-sol_max":
            suffix = em.rsplit("_", 1)[-1]
        base = {"epoch_model": em, "model_id": mid, "target": tgt, "language": lang, "n": n,
                "solved_100": s100, "solved_99": s99, "median_cost": c["median_cost"], "run": c["run"]}
        if n == 0 or s99 == 0:
            disp.append({**base, "disposition": "no_row", "reason": "no attempt reached 99% of tests; a cell where "
                         "no attempt did the job is substantially below the human and is withheld"})
            continue
        if tgt in PRIVATE:
            disp.append({**base, "disposition": "no_row", "reason": "private target: no reference size or "
                         "description published, so no human time can be transferred"})
            continue
        if not c["median_cost"]:
            disp.append({**base, "disposition": "no_row", "reason": "no cost published for this entry"})
            continue
        if float(c["median_cost"]) == 0:
            disp.append({**base, "disposition": "no_row", "reason": "Epoch records a cost of zero on every cell of "
                         "this entry (run before the model's public launch), so there is no dollar figure to convert"})
            continue

        date = started.get(em, "")
        model = models.get(mid)
        sheet = sheet_for(em, mid, date, prices, extra)
        cost = float(c["median_cost"])
        tier = TIERS.get(mid)
        tau = TOKENIZER_FACTOR if mid in NEW_TOKENIZER else 1.0
        cr = None
        tok = None
        ends = None
        if sheet:
            if model and model.get("attention_layers") and mid not in PENDING_SIZE:
                cr = compute(cost, sheet, model, dn, P, arch, tier, tau)
                tok, ends = cr["tokens"], cr["ends"]
            else:
                ends = {nm: {"P": p, "k": k_at(p, sheet, dn, tau, tier)[0]} for nm, p in P.items()}
                for e in ends.values():
                    e["tokens"] = cost * e["k"]
                tok = ends["central"]["tokens"]
        k_A = k_tb_vendor(sheet, vendor_of(mid), runs, dn["w"]) if sheet else None

        h = ht[tgt]
        pid = f"agen-mirrorcode-lb-{slug(tgt)}-{lang.lower()}-{slug(mid)}"
        if suffix:
            pid += "-" + suffix
        d = TARGETS[tgt]
        desc = GOTREE_DESC if tgt == "gotree" else (
            f"Reimplement {d['desc']}, about {d['loc']:,} lines of {d['lang']}, from its behavior alone — "
            "run the original and see its tests, but not its source — matching its output byte-for-byte.")
        if s99 == n:
            label = "match"
            lead = f"All {n} attempts" if n > 1 else "The one scored attempt"
            perf_ev = (f"{lead} reached at least 99% of the target's visible and hidden "
                       f"tests ({s100} of {n} at 100%), the benchmark's substantial-reimplementation band; Epoch "
                       "publishes solve counts per cell, not per-attempt pass fractions. The human baseline is an "
                       "assumed complete pass by a skilled engineer, not an observed human result.")
        else:
            label = "below"
            perf_ev = (f"{s99} of {n} attempts reached at least 99% of the target's visible and hidden tests ({s100} "
                       f"at 100%), a solve ratio of {s99 / n:.2f}; Epoch publishes solve counts per cell, not "
                       "per-attempt pass fractions. The human baseline is an assumed complete pass by a skilled "
                       "engineer, not an observed human result.")
        if tgt == "gotree":
            hsrc = ("https://epoch.ai/MirrorCode text; https://arxiv.org/abs/2606.30182 section 4.1; "
                    "research/mirrorcode.md#human-baseline")
        else:
            hsrc = ("research/mirrorcode-leaderboard.md#human-time; https://arxiv.org/abs/2606.30182 Table 3 and "
                    "section 4.1; research/mirrorcode.md#human-baseline")
        effort = em.split("_")[-1] if "_" in em else "default"
        bits = [f"Cell in {lang}, {n} attempt{'s' if n != 1 else ''} at a 10-billion-token, 7-day budget on Epoch's "
                f"released scaffold, {effort} effort."]
        if n < int(c["planned_n"]):
            bits.append(f"Only {n} of {c['planned_n']} planned attempts {'was' if n == 1 else 'were'} scored; Epoch "
                        "counts the missing ones as failures in its headline score.")
        if s99 < n and 3 * s99 >= 2 * n:
            bits.append("Within one standard error of the match edge.")
        elif s99 < n:
            bits.append("Kept under the close-call rule: within one standard error of the 0.5 exclusion line.")
        bits.append(f"Compute converts Epoch's median cost, ${cost:,.2f}, at the model's prices and MirrorCode's "
                    "measured per-call cadence at a 112,300-token mean prefix (96,900 and 130,100 at the bounds).")
        if tier and ends:
            fs = [ends[k].get("tier_share") for k in ("central", "B", "C")]
            if fs[0] is None:
                fs = [k_at(ends[k]["P"], sheet, dn, tau, tier)[1] for k in ("central", "B", "C")]
            bits.append(f"Requests over {tier['T']:,.0f} prompt tokens bill at the higher tier: {fs[0]:.0%} of calls "
                        f"({fs[1]:.0%} to {fs[2]:.0%} at the bounds).")
        if em == "gemini-3.7-flash_high":
            bits.append("Epoch's gemini-3.7-flash entry: on the run date that endpoint routed to gemini-3.8-flash.")
        if em == "deepseek-v4.1-flash_max":
            bits.append("Epoch's deepseek-v4.1-flash entry: on the run date that endpoint served DeepSeek-V4.1-Flash-1017.")
        if mid == "qwen3.7-max":
            bits.append("Priced on Alibaba's implicit caching, hits at 20% of input.")
        if mid == "claude-sonnet-5-5":
            bits.append("Cache hits priced at the run-start $0.20; the price fell to $0.10 two days into the run.")
        if tgt == "gotree":
            bits.append("Human time is the mean of four contributors' estimates, 8.25 weeks at 40 active hours.")
        else:
            bits.append(f"Human time is {d['loc']:,} reference lines at 19.5 active hours per 1,000, the gotree rate.")
        if not (model and model.get("active_parameters_basis") == "reported"):
            bits.append("Parameter size is assumed.")
        notes = " ".join(bits)
        row = {k: "" for k in header}
        row.update({
            "point_id": pid, "task": f"Reimplement {tgt} from its behavior alone", "task_category": "coding",
            "task_description": desc, "model_id": mid, "compute_scope": "inference",
            "compute_flops": g(cr["flops"], 10) if cr else "",
            "compute_flops_low": g(cr["low"], 10) if cr else "",
            "compute_flops_high": g(cr["high"], 10) if cr else "",
            "human_skill": "expert", "human_time_scope": "task_performance", "human_time": str(h["seconds"]),
            "human_time_low": str(h["low"]) if h["low"] else "", "human_time_high": str(h["high"]) if h["high"] else "",
            "performance_vs_human": label, "comparison_issues": "none_identified",
            "compute_evidence": "derived_assumed_inputs", "human_time_evidence": h["evidence"],
            "performance_evidence": perf_ev, "human_time_statistic": "point_estimate",
            "human_time_subset": "not_applicable", "human_attempts": "not_applicable",
            "human_time_source": hsrc, "compute_method": "params_tokens", "compute_statistic": "median",
            "compute_subset": "all", "ai_attempts": str(n),
            "compute_source": ("research/mirrorcode-leaderboard.md#cost-to-tokens; https://epoch.ai/data/mirrorcode_cells.csv; "
                               "research/attention-correction.md"),
            "tokens": g(tok, 10) if tok else "", "tokens_accounting": "input_cache_creation_output",
            "source_dataset": "MirrorCode leaderboard (ML, +Private, 2L), Epoch AI, December 2026",
            "source_record": (f"https://epoch.ai/data/mirrorcode_cells.csv, model {em}, target {tgt}, language "
                              f"{lang}, run {c['run']}; leaderboard row in https://epoch.ai/data/benchmark_data.zip "
                              "mirrorcode.csv"),
            "notes": notes, "ai_cost_usd": c["median_cost"], "ai_cost_basis": "reported", "ai_cost_date": date,
            "human_cost_basis": "not_available",
            "attention_context": g(cr["context"], 7) if cr else "", "attention_ratio": g(cr["ratio"], 4) if cr else "",
            "task_id": f"reimplement-{slug(tgt)}-from-its-behavior-alone",
        })
        calc.append({**base, "point_id": pid, "run_started": date, "vendor": vendor_of(mid), "price_sheet": sheet,
                     "label": label, "tokens": tok, "ends": ends, "k_A_tb41_vendor_median": k_A,
                     "A_over_central_tokens": (k_A / ends["central"]["k"]) if (k_A and ends) else None,
                     "compute": {k: v for k, v in cr.items() if k != "ends"} if cr else None, "human_time": h})

        reasons = []
        if not sheet:
            reasons.append("no published price for this model (invitation-only preview), so the dollar cost cannot "
                           "be converted under the rule that a cost-only row uses documented prices at the run date")
        if tgt in LOC_OVERSTATES_SCOPE:
            reasons.append("the reference line count covers more than the tested scope (paper Table 3), so the "
                           "line-count transfer overstates human time and no tested-scope size is published")
        if reasons:
            row["hold_reason"] = "; ".join(reasons)
            held.append(row)
        elif mid in PENDING_SIZE:
            row["pending_reason"] = PENDING_SIZE[mid]
            pending.append(row)
        else:
            rows.append(row)

    out = Path(a.outdir)

    def write(name, rs, fields):
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n", extrasaction="ignore")
            wr.writeheader()
            wr.writerows(rs)

    write("rows.csv", rows, header)
    write("rows-compute-pending.csv", pending, header + ["pending_reason"])
    write("held-back.csv", held, header + ["hold_reason"])
    write("dispositions.csv", disp, ["epoch_model", "model_id", "target", "language", "n", "solved_100",
                                     "solved_99", "median_cost", "run", "disposition", "reason"])

    # --- the eight first-pass rows already merged, and frontiers against the current dataset
    new_by_id = {r["point_id"]: r for r in rows}
    merged8 = [p for p in points if p["point_id"].startswith("agen-mirrorcode-lb-")]
    changes = []
    for p in merged8:
        nr = new_by_id.get(p["point_id"])
        changes.append({"point_id": p["point_id"], "in_final_rows": "yes" if nr else "no",
                        "compute_flops_old": p["compute_flops"], "compute_flops_new": nr["compute_flops"] if nr else "",
                        "factor": g(float(nr["compute_flops"]) / float(p["compute_flops"]), 4) if nr else "",
                        "tokens_old": p["tokens"], "tokens_new": nr["tokens"] if nr else "",
                        "attention_context_old": p["attention_context"],
                        "attention_context_new": nr["attention_context"] if nr else ""})
    write("merged-rows-replacement.csv", changes, list(changes[0].keys()))

    before_tags, before_rec = fr.derive(points)
    merged_ids = {p["point_id"] for p in merged8}
    gotree_text = GOTREE_DESC
    after_points = []
    for p in points:
        if p["point_id"] in merged_ids:
            continue
        q = dict(p)
        if q["task_id"] == "reimplement-gotree-from-its-behavior-alone":
            q["task_description"] = gotree_text
        after_points.append(q)
    after_points += rows
    after_tags, after_rec = fr.derive(after_points)
    ft = []
    for tid in sorted(set(r["task_id"] for r in rows)):
        b = before_rec.get(tid, {})
        aft = after_rec[tid]
        wrow = next((r for r in after_points if r["point_id"] == aft["winner"]), None)
        brow = next((r for r in points if r["point_id"] == b.get("winner")), None)
        ft.append({"task_id": tid, "frontier_before": b.get("winner") or "",
                   "compute_before": brow["compute_flops"] if brow else "",
                   "frontier_after": aft["winner"] or "", "compute_after": wrow["compute_flops"] if wrow else "",
                   "label_after": aft["label"] or "", "status_after": aft["status"],
                   "rows_after": aft["rows"]})
    write("frontier-changes.csv", ft, list(ft[0].keys()))

    with open(out / "calculations.json", "w", encoding="utf-8") as f:
        json.dump({"donor": dn, "prefix_readings_and_checks": checks, "rows": calc}, f, indent=1, default=str)
    print(f"rows {len(rows)}  compute-pending {len(pending)}  held {len(held)}  dispositions {len(disp)}  "
          f"cells {len(cells)}")
    print(json.dumps(checks, indent=1, default=str))


if __name__ == "__main__":
    main()
