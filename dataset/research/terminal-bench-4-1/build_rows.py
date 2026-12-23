#!/usr/bin/env python3
"""Build the Terminal-Bench 4.1 candidate rows.

Reads the retained extracts (leaderboard submission files, the tbench.ai board
entries, the Harbor Hub per-trial records of each run's jobs, the v4.1.0
task.toml files) plus the hand-made run manifest beside this script and the
current dataset registry, and writes candidate points, candidate model records,
dispositions, a regrade comparison for the existing Terminal-Bench 4.0 rows and
a calculations dump. Nothing here touches dataset/points.csv or
dataset/models.csv. Standard library only; the attention shape rule is imported
from research/attention-correction/architectures.py.

    python3 dataset/research/terminal-bench-4-1/build_rows.py \
        --sources <dir holding submissions/, hub-trials/, v410-tasks/,
                   tb41-board-entries.csv> \
        --tb40-trials agent-work/sources/terminal-bench-4/tb40-hub-trials.csv \
        --out <output dir>

The research note is research/terminal-bench-4-1/terminal-bench-4-1.md.
"""

import argparse
import collections
import csv
import json
import math
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = HERE.parent.parent
sys.path.insert(0, str(HERE.parent / "attention-correction"))
from architectures import family_for, shape_from_active  # noqa: E402

NOTE = "research/terminal-bench-4-1/terminal-bench-4-1.md"
CAP = 200000.0
MATCH_LOW, MATCH_HIGH = 0.85, 1.15
# New tokens per call: the dataset's central and the 10th/90th percentiles of
# the sixteen Terminal-Bench 2.1 submissions, research/compute-range/compute-range.md#the-constant.
N_NEW, N_LOW, N_HIGH = 2800.0, 1976.0, 19088.0
LEAN_TASKS = {"takens-embedding-lean", "coq-block-bound"}
TOKEN_FALLBACK = {"050bd68b-06d0-535c-9017-4e44402c2933": "8d4322c8-a83a-533a-80fe-3476eef7c964"}
BIG_REGRADE_JOB = "6179005b-d9e6-5304-8eb3-5564518ac97b"
BOARD = "https://www.tbench.ai/leaderboard"
HF = "https://huggingface.co/%s/blob/main/config.json"
AA = "https://artificialanalysis.ai/evaluations/terminalbench-v4-0"

# ---------------------------------------------------------------------------
# Proposed model records. Every number is entered here with its source.
# active, low, high in parameters; shape None means the dense-rule estimate at
# the company's family share (research/attention-correction.md#model-architectures),
# otherwise (layers, width) read from the published config named in the source.
# Prices quoted in notes are the Artificial Analysis payload's price1mInputTokens
# and price1mOutputTokens fields on the v4.0 page retrieved 2026-11-25, and for
# the anchors research/cost/list-prices.csv or the within-lab ratio table in
# research/model-priors/pricing-crosscheck.md.
# ---------------------------------------------------------------------------
INKLING_BAND = (20e9 / 41e9, 80e9 / 41e9)  # models.csv `inkling`: AA open-weight figure, 20-80B on 41B


def band(active):
    """The inkling record's band applied to another unverified board figure, to 3 s.f."""
    return dict(active=active, low=float("%.3g" % (active * INKLING_BAND[0])),
                high=float("%.3g" % (active * INKLING_BAND[1])))

PROPOSED = {
    "claude-opus-5-5": dict(
        model="Claude Opus 5.5", company="Anthropic", active=100e9, low=45e9, high=260e9,
        basis="estimated", shape=None,
        source="research/model-priors/anthropic.md; research/attention-correction.md#model-architectures",
        notes="Proposed. 100B active transfers the Opus-tier prior claude-opus-5 carries (45-260B), which the Anthropic report holds flat across the Opus line from 4.5 to 5; Anthropic discloses nothing for Opus 5.5. Its $4/$20 price is 0.8x Opus 5's $5/$25, a cut and not a size signal. Grade C."),
    "claude-sonnet-5-5": dict(
        model="Claude Sonnet 5.5", company="Anthropic", active=100e9, low=50e9, high=200e9,
        basis="estimated", shape=None,
        source="research/model-priors/anthropic.md; research/attention-correction.md#model-architectures",
        notes="Proposed. 100B active transfers the Sonnet-tier prior claude-sonnet-5 carries (50-200B); nothing is disclosed for Sonnet 5.5, and its $2/$10 price equals Sonnet 5's. Grade C."),
    "claude-haiku-5-5": dict(
        model="Claude Haiku 5.5", company="Anthropic", active=40e9, low=15e9, high=80e9,
        basis="estimated", shape=None,
        source="research/model-priors/anthropic.md#claude-haiku-4-5--change-20b-to-40b-grade-c-plus; research/attention-correction.md#model-architectures",
        notes="Proposed and flagged. 40B active transfers the Haiku-tier prior claude-haiku-4-5 carries (15-80B). Haiku 5.5 is priced at $0.10/$0.50, one tenth of Haiku 4.5's $1/$5, which at face value under the pricing cross-check's within-lab read would put it near 4B; the tier transfer is kept because no other Anthropic price moved by more than 0.8x in the same generation, so the cut reads as pricing rather than size, but the conflict is unresolved. Grade C."),
    "claude-fable-5-2": dict(
        model="Claude Fable 5.2", company="Anthropic", active=150e9, low=60e9, high=400e9,
        basis="estimated", shape=None,
        source="research/model-priors/anthropic.md; research/model-priors/pricing-crosscheck.md; research/attention-correction.md#model-architectures",
        notes="Proposed. 150B active transfers the Fable prior claude-fable-5-1 carries (60-400B); Anthropic discloses nothing for Fable 5.2. Its $8/$40 price is 0.8x Fable 5.1's $10/$50. Grade C."),
    "gpt-6-2-astra": dict(
        model="GPT-6.2 Astra", company="OpenAI", active=300e9, low=100e9, high=600e9,
        basis="estimated", shape=None,
        source="research/model-priors/openai.md; research/model-priors/pricing-crosscheck.md; research/attention-correction.md#model-architectures",
        notes="Proposed. 300B active transfers the gpt-6-astra prior (100-600B); no size is disclosed. Its $8/$40 price is 0.8x GPT-6 Astra's $10/$50. Grade C."),
    "gpt-6-sol": dict(
        model="GPT-6 Sol", company="OpenAI", active=150e9, low=60e9, high=400e9,
        basis="estimated", shape=None,
        source="research/model-priors/openai.md; research/attention-correction.md#model-architectures",
        notes="Proposed. 150B active transfers the Sol-tier prior gpt-5-6-sol carries (60-400B); no size is disclosed. Grade C."),
    "gpt-6-1-sol": dict(
        model="GPT-6.1 Sol", company="OpenAI", active=150e9, low=60e9, high=400e9,
        basis="estimated", shape=None,
        source="research/model-priors/openai.md; research/attention-correction.md#model-architectures",
        notes="Proposed. 150B active transfers the Sol-tier prior gpt-5-6-sol carries (60-400B); no size is disclosed. Grade C."),
    "gpt-6-2-sol": dict(
        model="GPT-6.2 Sol", company="OpenAI", active=150e9, low=60e9, high=400e9,
        basis="estimated", shape=None,
        source="research/model-priors/openai.md; research/model-priors/pricing-crosscheck.md; research/attention-correction.md#model-architectures",
        notes="Proposed and flagged. 150B active transfers the Sol-tier prior gpt-5-6-sol carries (60-400B). GPT-6.2 Sol is priced at $2/$10, half GPT-5.6 Sol's $4/$20 and a quarter of GPT-6.2 Astra's $8/$40; OpenAI halved the Luna and Terra tiers in the same generation, so the cut reads as pricing, but the Astra-to-Sol ratio is 4x against 2.5x a generation earlier. Grade C."),
    "gpt-6-luna": dict(
        model="GPT-6 Luna", company="OpenAI", active=8e9, low=3e9, high=20e9,
        basis="estimated", shape=None,
        source="research/model-priors/openai.md; research/attention-correction.md#model-architectures",
        notes="Proposed. 8B active transfers the Luna-tier prior gpt-5-6-luna carries (3-20B); no size is disclosed. Priced $0.10/$0.50 against GPT-5.6 Luna's $0.20/$1.20. Grade C."),
    "gpt-6-1-terra": dict(
        model="GPT-6.1 Terra", company="OpenAI", active=20e9, low=8e9, high=60e9,
        basis="estimated", shape=None,
        source="research/model-priors/openai.md; research/attention-correction.md#model-architectures",
        notes="Proposed. 20B active transfers the Terra-tier prior gpt-5-6-terra carries (8-60B); no size is disclosed. Priced $1/$5 against GPT-5.6 Terra's $2/$12. Grade C."),
    "grok-4-7": dict(
        model="Grok 4.7", company="xAI", active=100e9, low=45e9, high=210e9,
        basis="estimated", shape=None,
        source="research/model-priors/google-xai-others.md; research/model-priors/pricing-crosscheck.md; research/attention-correction.md#model-architectures",
        notes="Proposed. 100B active transfers the grok-4-6 prior (45-210B); xAI discloses nothing for Grok 4.7, priced $2/$6 like Grok 4.6. Grade C."),
    "muse-wonder": dict(
        model="Muse Wonder", company="Meta", active=388e9, low=194e9, high=660e9,
        basis="estimated", shape=None,
        source="research/model-priors/pricing-crosscheck.md; " + AA + "; research/attention-correction.md#model-architectures",
        notes="Proposed and flagged. The registry's only Muse route is the within-lab price ratio muse-spark-1-3 used: Muse Wonder's $4/$20 against Muse Spark 1.3's $1.25/$4.25 is 3.2x and 4.71x, 3.88x on the geometric mean, giving 388B on Spark's 100B; the range carries Spark's own 0.5-1.7x band. Meta discloses nothing, and the anchor itself rests on one price ratio. Grade C."),
    "muse-ember": dict(
        model="Muse Ember", company="Meta", active=9.3e9, low=4.6e9, high=18.5e9,
        basis="estimated", shape=None,
        source="research/model-priors/pricing-crosscheck.md; " + AA + "; research/attention-correction.md#model-architectures",
        notes="Proposed and flagged. Within-lab price ratio, the route muse-spark-1-3 used: Muse Ember's $0.10/$0.50 against Muse Glimmer's $0.35/$1.50 is 0.286x and 0.333x, 0.309x on the geometric mean, giving 9.3B on Glimmer's 30B; the range carries Glimmer's 0.5-2.0x band. Grade C."),
    "qwen3.8-max-0902": dict(
        model="Qwen3.8-Max-0902", company="Alibaba", active=100e9, low=50e9, high=150e9,
        basis="estimated", shape=None,
        source="research/epoch/epoch-native-final-models.md#qwen37-max; research/attention-correction.md#model-architectures",
        notes="Proposed. 100B active transfers the Max-tier prior qwen3.7-max carries (50-150B); Alibaba discloses no size for the Max endpoint. The open Qwen3.8-2.4T-A95B is not established as the same model. Grade C."),
    "kimi-k3-1-pro": dict(
        model="Kimi K3.1 Pro", company="Moonshot AI", active=104e9, low=85e9, high=165e9,
        basis="estimated", shape=(24, 15360),
        source=AA + "; " + HF % "moonshotai/Kimi-K3.1-Pro" + "; research/attention-correction.md#model-architectures",
        notes="Proposed. Open weights. Artificial Analysis gives 104B active of 2.8T, the same figure kimi-k3 carries, so the kimi-k3 range (85-165B) is transferred; not reproduced from the config. Attention from the config: 24 of 93 layers are full attention (linear_attn_config.full_attn_layers), the rest KDA linear; MLA at 96 heads of 192-wide query/key and 128-wide value, 96 x 160 = 15,360. Grade C."),
    "deepseek-v4-1-flash-1017": dict(
        model="DeepSeek V4.1 Flash 1017", company="DeepSeek", **band(16e9),
        basis="estimated", shape=None,
        source=AA + "; " + HF % "deepseek-ai/DeepSeek-V4.1-Flash-1017" + "; research/attention-correction.md#model-architectures",
        notes="Proposed. Open weights. 16B active of 552B is the Artificial Analysis figure, not reproduced from the config; the range is the inkling record's band for an unverified board figure (0.49-1.95x). The config's attention (single shared KV head of 512, 128-token windows, cross-layer KV sources) does not map onto the dataset's shape fields, so the shape is the estimated rule. Grade C."),
    "hy4": dict(
        model="Hy4", company="Tencent", **band(50.2e9),
        basis="estimated", shape=(78, 16384),
        source=AA + "; " + HF % "tencent/Hy4" + "; research/attention-correction.md#model-architectures",
        notes="Proposed. Open weights. 50.2B active of 774B is the Artificial Analysis figure, not reproduced from the config; range is the inkling record's band (0.49-1.95x). Attention from the config: all 78 layers DeepSeek-style sparse attention, MLA at 64 heads of 256-wide query/key and value, 64 x 256 = 16,384; the sparse selection makes the term an upper bound, as on DeepSeek-V3.2. Grade C."),
    "mimo-v2.6-pro": dict(
        model="MiMo-V2.6-Pro", company="Xiaomi", **band(42e9),
        basis="estimated", shape=(10, 20480),
        source=AA + "; " + HF % "XiaomiMiMo/MiMo-V2.6-Pro-RL" + "; research/attention-correction.md#model-architectures",
        notes="Proposed. Open weights. 42B active of 1.02T is the Artificial Analysis figure, not reproduced from the config; range is the inkling record's band (0.49-1.95x). Attention from the config: 10 of 70 layers full attention, the rest a 128-token sliding window; 128 heads of 192-wide query/key and 128-wide value, 128 x 160 = 20,480. The served endpoint is not tied to the -RL or -MOPD checkpoint. Grade C."),
    "inkling-2-small": dict(
        model="Inkling 2 Small", company="Thinking Machines", **band(17e9),
        basis="estimated", shape=(8, 6144),
        source=AA + "; " + HF % "thinkingmachines/Inkling-2-Small" + "; research/attention-correction.md#model-architectures",
        notes="Proposed. Open weights; the run's endpoint is inkling-small-1102-rc17. 17B active of 594B is the Artificial Analysis figure, not reproduced from the config; range is the inkling record's band (0.49-1.95x). Attention from the config: 8 of 48 layers global, 40 on a 1,024-token window; 48 heads of 128. Grade C."),
    "mistral-large-4": dict(
        model="Mistral Large 4", company="Mistral AI", active=52e9, low=None, high=None,
        basis="reported", shape=(72, 8192),
        source=HF % "mistralai/Mistral-Large-4-1T-A52B" + "; research/attention-correction.md#model-architectures",
        notes="Proposed. Open weights; 52B active of 1T is stated in the developer's model name (Mistral-Large-4-1T-A52B), and Artificial Analysis gives the same. Attention from the config: 72 layers of indexed sparse attention, MLA at 64 heads of 128-wide query/key and value, 64 x 128 = 8,192; the indexed selection makes the term an upper bound."),
    "beam-1-0": dict(
        model="Beam 1.0", company="Reflection", active=23e9, low=None, high=None,
        basis="reported", shape=(9, 6144),
        source=HF % "reflection/Beam-1.0-501B-A23B" + "; research/attention-correction.md#model-architectures",
        notes="Proposed. Open weights; 23B active of 501B is stated in the developer's model name (Beam-1.0-501B-A23B), the run's endpoint name and Artificial Analysis. Attention from the config: 9 of 52 layers full attention, 43 on a 512-token window; 48 heads of 128."),
    "nemotron-3-5-super-vl": dict(
        model="Nemotron 3.5 Super VL", company="NVIDIA", active=12e9, low=None, high=None,
        basis="reported", shape=(8, 4096),
        source=HF % "nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16" + "; research/attention-correction.md#model-architectures",
        notes="Proposed. Open weights; 12B active of 120B is stated in the developer's model name (NVIDIA-Nemotron-3.5-Super-VL-120B-A12B) and by Artificial Analysis. Attention from the config: 8 attention blocks among 88, the rest Mamba and MoE; 32 heads of 128."),
}

# Models the dataset's prior method cannot reach: drafted without compute.
NO_METHOD = {
    "gemini-4-argon": ("Gemini 4 Argon", "Google DeepMind", "Google discloses no size, and the registry's Gemini priors are tier transfers keyed on Pro, Flash and Flash-Lite; the Gemini 4 names (Argon, Carbon, Neon, Hydrogen) carry no tier, and the Google report rules cross-generation Gemini prices unusable as size evidence."),
    "gemini-4-carbon": ("Gemini 4 Carbon", "Google DeepMind", "As gemini-4-argon."),
    "gemini-4-neon": ("Gemini 4 Neon", "Google DeepMind", "As gemini-4-argon."),
    "gemini-4-hydrogen": ("Gemini 4 Hydrogen", "Google DeepMind", "As gemini-4-argon."),
    "ember-1": ("Ember-1", "Fireworks AI", "Served as openrouter/fireworks/ember-1; no size, config or prior-report coverage, and Artificial Analysis publishes no parameter figure."),
    "copilot-fusion": ("Copilot Fusion", "GitHub", "A product that routes between models: the one trajectory inspected (bun-sourcemap-leak) reports claude-sonnet-5.5 as its model, so the work is not one model's and the share by model is not published."),
    "mimo-v2.6-flash": ("MiMo-V2.6-Flash", "Xiaomi", "Open weights, but no developer or Artificial Analysis active count; a count would have to be computed from the config, which the registry has not done for this architecture."),
    "hy4-flash": ("Hy4 Flash", "Tencent", "Open weights, but no developer or Artificial Analysis active count; a count would have to be computed from the config, which the registry has not done for this architecture."),
}


def sig(x, n=6):
    if x == 0:
        return 0.0
    return round(x, -int(math.floor(math.log10(abs(x)))) + (n - 1))


def fmt(x):
    return "%.6g" % x if isinstance(x, float) else x


def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def label(r):
    return "above" if r >= MATCH_HIGH else ("match" if r >= MATCH_LOW else "below")


def uuid_from_hex(h):
    return "%s-%s-%s-%s-%s" % (h[:8], h[8:12], h[12:16], h[16:20], h[20:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", required=True)
    ap.add_argument("--tb40-trials", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    src, out = Path(a.sources), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    points_header = list(read_csv(DATASET / "points.csv")[0].keys())
    models_rows = read_csv(DATASET / "models.csv")
    models_header = list(models_rows[0].keys())
    registry = {m["model_id"]: m for m in models_rows}
    existing = [r for r in read_csv(DATASET / "points.csv") if r["point_id"].startswith("agen-tb40-")]
    desc_by_task = {}
    for r in existing:
        desc_by_task.setdefault(r["task_id"], (r["task_description"], r["task_category"]))
    from task_descriptions_41 import NEW_DESCRIPTIONS  # noqa: E402

    runs = read_csv(HERE / "runs.csv")
    board = {(r["model"], r["effort"]): r for r in read_csv(src / "tb41-board-entries.csv")}
    subs = {}
    for f in (src / "submissions").glob("*.json"):
        subs[f.name] = json.loads(f.read_text())

    tasks = {}
    for d in (src / "v410-tasks").iterdir():
        if (d / "task.toml").exists():
            t = tomllib.loads((d / "task.toml").read_text())
            tasks[d.name] = t

    trials_by_job = {}
    by_id = {}
    for f in (src / "hub-trials").glob("*.jsonl"):
        rs = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        trials_by_job[f.stem] = rs
        for r in rs:
            by_id[r["id"]] = r

    # The 4.0 per-trial records already retained for the 4.0 rows.
    tb40 = {r["trial_id"]: r for r in read_csv(a.tb40_trials)}

    # DeepSeek V4.1 Flash: neither its 4.1 regrade job nor its original 4.0 job
    # carries token counters, so its counts come from each original trial's
    # trajectory final_metrics (total_prompt_tokens is gross input, with
    # total_cached_tokens a subset of it), downloaded for the trials of the
    # tasks it resolved in a majority of repeats.
    traj_metrics = {}
    mf = src / "dsv41-final-metrics.jsonl"
    if mf.exists():
        for l in mf.read_text().splitlines():
            d = json.loads(l)
            traj_metrics[d["trial_id"]] = d["final_metrics"]

    points, disp, calc, model_out, recon = [], [], {}, {}, []
    for run in runs:
        key = (run["board_label"], run["board_effort"])
        entry = board[key]
        sub = subs.get(run["submission_file"]) if run["submission_file"] else None
        jobs = run["jobs"].split(";")
        rs = []
        for j in jobs:
            rs += [r for r in trials_by_job[j]
                   if j != BIG_REGRADE_JOB or r["model_name"] == run["hub_model_name"]]
        if run["status"] == "existing":
            # already in the dataset as Terminal-Bench 4.0 rows; the regrade's
            # effect on them is reported in regrade-vs-tb40.csv instead
            continue
        if run["status"] == "effort_split":
            groups = split_efforts(rs, [b for b in board.values() if b["model"] == run["board_label"]])
            rs = groups[run["board_effort"]]
        dq = set()
        if sub:
            dq = {d["trial_id"] for d in sub.get("disqualified_trials", [])}
        succ = sum(1 for r in rs if r["reward"] == 1 and r["id"] not in dq)
        tok = [r for r in rs if r["input_tokens"] is not None]
        recon.append(dict(
            run="%s (%s)" % key, trials=len(rs), board_trials=int(entry["n_trials"]),
            successes=succ, board_successes=int(entry["successes"]),
            gross_input=sum(r["input_tokens"] for r in tok), board_gross=int(entry["uncached_input_tokens"]),
            cache=sum(r["cache_tokens"] for r in tok), board_cache=int(entry["cached_input_tokens"]),
            output=sum(r["output_tokens"] for r in tok), board_output=int(entry["output_tokens"]),
            hub_cost=round(sum(r["cost_usd"] or 0 for r in rs), 2), board_cost=float(entry["total_cost_usd"] or 0),
            trials_with_tokens=len(tok), disqualified=len(dq & {r["id"] for r in rs})))
        rc = recon[-1]
        cost_ok = rc["board_cost"] > 0 and abs(rc["hub_cost"] - rc["board_cost"]) <= 0.01 * rc["board_cost"]
        nested_ok = all(r["cache_tokens"] <= r["input_tokens"] for r in tok)

        mid = run["model_id"]
        # A registry record with no shared coefficient (copilot-fusion routes
        # across models) is treated as having no method; merged 2026-11-25.
        if mid in registry and registry[mid]["flops_per_token_method"] != "not_applicable":
            m = registry[mid]
            active = float(m["active_parameters"])
            lo = float(m["active_parameters_low"]) if m["active_parameters_low"] else None
            hi = float(m["active_parameters_high"]) if m["active_parameters_high"] else None
            layers, width = int(m["attention_layers"]), int(m["attention_width"])
            shape_basis, company = m["attention_basis"], m["company"]
        elif mid in PROPOSED:
            p = PROPOSED[mid]
            active, lo, hi, company = p["active"], p["low"], p["high"], p["company"]
            if p["shape"] is None:
                layers, width = shape_from_active(active, family_for(company))
                shape_basis = "estimated"
            else:
                layers, width = p["shape"]
                shape_basis = "reported"
            model_out[mid] = dict(p, layers=layers, width=width, shape_basis=shape_basis,
                                  release=entry["date"])
        else:
            active = lo = hi = layers = width = shape_basis = None
            company = NO_METHOD[mid][1]
            model_out[mid] = dict(model=NO_METHOD[mid][0], company=company, no_method=NO_METHOD[mid][2],
                                  release=entry["date"])

        cells = collections.defaultdict(list)
        for r in rs:
            cells[r["task_name"].split("/")[-1]].append(r)
        for slug, cr in sorted(cells.items()):
            n = len(cr)
            k = sum(1 for r in cr if r["reward"] == 1 and r["id"] not in dq)
            kdq = sum(1 for r in cr if r["reward"] == 1 and r["id"] in dq)
            ratio = k / n
            hours = float(tasks[slug]["metadata"]["expert_time_estimate_hours"])
            if run["jobs"] in TOKEN_FALLBACK and all(r["input_tokens"] is None for r in cr):
                orig = [o for o in trials_by_job[TOKEN_FALLBACK[run["jobs"]]]
                        if o["task_name"] == cr[0]["task_name"] and o["id"] in traj_metrics]
                for r, o in zip(cr, orig):
                    fm = traj_metrics[o["id"]]
                    r["input_tokens"] = fm["total_prompt_tokens"]
                    r["cache_tokens"] = fm["total_cached_tokens"]
                    r["output_tokens"] = fm["total_completion_tokens"]
                    r["_tok_from"] = o["id"]
            ct = [r for r in cr if r["input_tokens"] is not None]
            counted = [r["input_tokens"] - r["cache_tokens"] + r["output_tokens"] for r in ct]
            P = sum(counted) / len(counted) if counted else None
            C = sum(r["cache_tokens"] for r in ct) / len(ct) if ct else None
            if k < 3:
                disp.append(dict(run="%s %s" % key, task=slug, model_id=mid, trials=n, resolved=k,
                                 resolution_rate=round(ratio, 4), expert_time_hours=hours,
                                 counted_tokens_per_trial=round(P, 2) if P else "",
                                 reason=("no trial resolved the task" if k == 0 else
                                         "resolved in a minority of repeats (%d of %d)" % (k, n))
                                 + ("; %d passing trial(s) disqualified for reward hacking" % kdq if kdq else "")))
                continue
            pid = "agen-tb41-%s-%s" % (slug, run["short"])
            task_id = "terminal-bench-4-0-%s" % slug
            if task_id in desc_by_task:
                desc, cat = desc_by_task[task_id]
            else:
                desc = NEW_DESCRIPTIONS.get(slug, "MISSING DESCRIPTION")
                cat = "mathematics_puzzles" if slug in LEAN_TASKS else "coding"
            row = {h: "" for h in points_header}
            flops = flo = fhi = ctx = r_att = ""
            if active is not None and P:
                ctx = min((C / P) * N_NEW, P / 2.0, CAP)
                r_att = 2.0 * layers * width * ctx / active
                flops = P * 2.0 * active * (1.0 + r_att)

                def endpoint(n_act, n_new):
                    if shape_basis == "estimated":
                        lay, wid = shape_from_active(n_act, family_for(company))
                    else:
                        lay, wid = layers, width
                    c = min((C / P) * n_new, P / 2.0, CAP)
                    c = min(c, ctx) if n_new < N_NEW else max(c, ctx)
                    return 2.0 * n_act * P + 4.0 * lay * wid * c * P
                flo = min(endpoint(lo if lo else active, N_LOW), flops)
                fhi = max(endpoint(hi if hi else active, N_HIGH), flops)
            # A bar exists where the parameter prior has a range or the context
            # moves with the constant; a context held by the same bound at both
            # ends with no parameter range carries none (compute-range.md).
            has_bar = active is not None and P and (lo is not None or abs(fhi - flo) > 1e-6 * flops)
            effort = run["board_effort"]
            n_dq_note = (" %d passing trial(s) the leaderboard disqualified for reward hacking are "
                         "counted as failures." % kdq) if kdq else ""
            sub_url = ("https://github.com/harbor-framework/terminal-bench/blob/main/leaderboard/submissions/%s"
                       % run["submission_file"]) if run["submission_file"] else BOARD
            job_urls = "; ".join("https://hub.harborframework.com/jobs/%s" % j for j in jobs)
            notes = ("Terminal-Bench 4.1, the same 66 tasks as 4.0 graded by the hardened 4.1 verifiers; "
                     "%s driving %s at %s effort. Counted tokens are the run's own per-trial records: "
                     "%s gross input less %s cache reads plus %s output over %d trials. The task author's "
                     "expert estimate is %s h. attention_context is cache reads over counted tokens times "
                     "2,800 new tokens per call.%s"
                     % (run["board_agent"], run["board_label"], effort,
                        f"{sum(r['input_tokens'] for r in ct):,}", f"{sum(r['cache_tokens'] for r in ct):,}",
                        f"{sum(r['output_tokens'] for r in ct):,}", len(ct), fmt_h(hours), n_dq_note))
            if active is None:
                notes += " compute_flops is left blank: %s" % NO_METHOD[mid][2]
            if any("_tok_from" in r for r in cr):
                notes += (" Token counts are the trajectory final_metrics of the original 4.0 trials of this task; "
                          "neither Hub job carries per-trial counters for this run.")
            row.update({
                "point_id": pid,
                "task": "Terminal-Bench 4.1: %s" % slug,
                "task_category": cat,
                "task_description": desc,
                "model_id": mid,
                "compute_scope": "inference",
                "compute_flops": fmt(flops),
                "compute_flops_low": fmt(flo) if has_bar else "",
                "compute_flops_high": fmt(fhi) if has_bar else "",
                "human_skill": "expert",
                "human_time_scope": "task_performance",
                "human_time": hours * 3600.0,
                "performance_vs_human": label(ratio),
                "comparison_issues": "different_attempt_selection",
                "compute_evidence": "derived_assumed_inputs",
                "human_time_evidence": "source_estimate",
                "performance_evidence": (
                    "The model resolved %d of its %d repeats of this task (%.1f%%) under the Terminal-Bench 4.1 "
                    "verifiers. No human attempt at the task was timed or scored: the task author's expert time "
                    "estimates how long a focused domain expert needs to complete it, so the human baseline it "
                    "implies is completion and the resolution rate is read against 100%%." % (k, n, 100 * ratio)),
                "human_time_statistic": "point_estimate",
                "human_time_subset": "not_applicable",
                "human_attempts": "not_applicable",
                "human_time_source": ("https://github.com/harbor-framework/terminal-bench/blob/v4.1.0/tasks/%s/task.toml; "
                                      "%s#human-time" % (slug, NOTE)),
                "compute_method": "params_tokens",
                "compute_statistic": "mean",
                "compute_subset": "all",
                "ai_attempts": len(ct),
                "compute_source": "%s; %s#compute; research/attention-correction.md" % (job_urls, NOTE),
                "tokens": P if P else "",
                "tokens_accounting": "input_cache_creation_output",
                "source_dataset": "Terminal-Bench 4.1 official leaderboard",
                "source_record": ("%s; per-trial records for task %s from Harbor Hub job(s) %s retrieved 2026-11-25; "
                                  "model %s, agent %s, reasoning effort %s; performance: the reward field of the same "
                                  "records, with the submission's disqualified trials as failures"
                                  % (sub_url, slug, job_urls, run["board_label"], run["board_agent"], effort)),
                "notes": notes,
                "ai_cost_usd": round(sum((r["cost_usd"] or 0) for r in cr) / n, 5) if cost_ok else "",
                "ai_cost_basis": "reported" if cost_ok else "not_available",
                "ai_cost_date": entry["date"] if cost_ok else "",
                "human_cost_usd": "",
                "human_cost_basis": "not_available",
                "attention_context": sig(ctx) if ctx != "" else "",
                "attention_ratio": sig(r_att, 4) if r_att != "" else "",
                "task_id": task_id,
                "frontier": "",
            })
            points.append(row)
            calc[pid] = dict(run="%s (%s)" % key, task=slug, trials=n, resolved=k, disqualified_passes=kdq,
                             counted_tokens_per_trial=P, cache_reads_per_trial=C, active=active,
                             layers=layers if active else None, width=width if active else None,
                             attention_context=ctx, attention_ratio=r_att, compute_flops=flops,
                             compute_flops_low=flo, compute_flops_high=fhi, human_time=hours * 3600.0,
                             cost_reconciles=cost_ok, nested_counters_hold=nested_ok)

    # ---- the regrade's effect on the existing 4.0 rows ---------------------
    big = trials_by_job[BIG_REGRADE_JOB]
    regraded = {}
    for r in big:
        if r["name"].startswith("regrade__"):
            regraded[uuid_from_hex(r["name"][9:])] = r["reward"]
    cmp_rows = []
    by_cell40 = collections.defaultdict(list)
    for t in tb40.values():
        by_cell40[(t["run"], t["task"].split("/")[-1])].append(t)
    for (run40, slug), ts in sorted(by_cell40.items()):
        k40 = sum(1 for t in ts if t["reward"] == "1")
        matched = [t for t in ts if t["trial_id"] in regraded]
        k41 = sum(1 for t in ts if regraded.get(t["trial_id"]) == 1)
        if len(matched) != len(ts):
            k41 = None
        if k41 is not None and k41 != k40:
            lab = lambda k: ("withheld" if k < 3 else label(k / len(ts)))
            cmp_rows.append(dict(run=run40, task=slug, trials=len(ts), resolved_40=k40, resolved_41=k41,
                                 label_40=lab(k40), label_41=lab(k41),
                                 matched_trials=len(matched)))

    write(out / "points.csv", points_header, points)
    write(out / "dispositions.csv", list(disp[0].keys()), disp)
    write(out / "reconciliation.csv", list(recon[0].keys()), recon)
    write(out / "regrade-vs-tb40.csv",
          ["run", "task", "trials", "resolved_40", "resolved_41", "label_40", "label_41", "matched_trials"], cmp_rows)
    mrows = []
    for mid, p in sorted(model_out.items()):
        row = {h: "" for h in models_header}
        row.update(model_id=mid, model=p["model"], company=p["company"], model_release_date=p["release"],
                   model_release_source="%s (entry metadata date for %s)" % (BOARD, p["model"]))
        if "no_method" in p:
            row.update(flops_per_token="", flops_per_token_method="two_active_parameters",
                       active_parameters="", active_parameters_basis="estimated",
                       encoder_parameters="not_applicable", encoder_parameters_basis="not_applicable",
                       decoder_parameters="not_applicable", decoder_parameters_basis="not_applicable",
                       parameter_source=NOTE + "#models",
                       notes="Proposed without a parameter count: " + p["no_method"],
                       attention_layers="", attention_width="", attention_basis="estimated")
        else:
            row.update(flops_per_token=fmt(2.0 * p["active"]), flops_per_token_method="two_active_parameters",
                       active_parameters=fmt(p["active"]), active_parameters_basis=p["basis"],
                       active_parameters_low=fmt(p["low"]) if p["low"] else "",
                       active_parameters_high=fmt(p["high"]) if p["high"] else "",
                       encoder_parameters="not_applicable", encoder_parameters_basis="not_applicable",
                       decoder_parameters="not_applicable", decoder_parameters_basis="not_applicable",
                       parameter_source=p["source"], notes=p["notes"],
                       attention_layers=p["layers"], attention_width=p["width"], attention_basis=p["shape_basis"])
        mrows.append(row)
    write(out / "models.csv", models_header, mrows)
    (out / "calculations.json").write_text(json.dumps(calc, indent=1, sort_keys=True, default=str))
    print(json.dumps(dict(points=len(points), dispositions=len(disp), models=len(mrows),
                          by_label=collections.Counter(p["performance_vs_human"] for p in points),
                          blank_compute=sum(1 for p in points if p["compute_flops"] == ""),
                          regrade_changed_cells=len(cmp_rows)), indent=1))


_SPLIT_CACHE = {}


def split_efforts(records, entries):
    """Assign one model's pooled regrade records to its reasoning efforts.

    The 4.0-to-4.1 regrade job carries one model's five effort runs with no
    effort field. The regrade re-verified each source run as its own batch, so
    the records' regrade start times fall in batches separated by minutes. The
    few records that were not re-verified (errored trials, which kept their 4.0
    score) carry their original September start time instead. Each batch, with
    the stragglers placed, must reproduce one board entry's gross input tokens
    exactly; any assignment that does not reconcile exactly raises.
    """
    from datetime import datetime
    from itertools import product
    key = (records[0]["model_name"], len(records))
    if key in _SPLIT_CACHE:
        return _SPLIT_CACHE[key]

    def t(s):
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    cut = t("2026-11-01T00:00:00+00:00")
    reg = sorted([r for r in records if t(r["started_at"]) >= cut], key=lambda r: r["started_at"])
    strag = [r for r in records if t(r["started_at"]) < cut]
    batches = [[reg[0]]]
    for a, b in zip(reg, reg[1:]):
        if (t(b["started_at"]) - t(a["started_at"])).total_seconds() > 60:
            batches.append([])
        batches[-1].append(b)
    main = [b for b in batches if len(b) >= 300]
    strag += [r for b in batches if len(b) < 300 for r in b]
    target = {e["effort"]: int(e["uncached_input_tokens"]) for e in entries}
    tok = lambda rs: sum(r["input_tokens"] or 0 for r in rs)
    for assign in product(range(len(main)), repeat=len(strag)):
        groups = [list(b) for b in main]
        for r, gi in zip(strag, assign):
            groups[gi].append(r)
        sums = {tok(g): g for g in groups}
        if sorted(sums) == sorted(target.values()) and all(len(g) == 330 for g in groups):
            out = {eff: sums[v] for eff, v in target.items()}
            _SPLIT_CACHE[key] = out
            return out
    raise RuntimeError("no exact effort assignment for %s" % key[0])


def fmt_h(h):
    return ("%g" % h)


def write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    main()
