#!/usr/bin/env python3
"""Compute the Minecraft Gemini 4 Argon row (research/minecraft-argon-2026-10.md).

Four Gemini 4 Argon agents killed the Ender Dragon in a random survival world
(Faldor, Singh and Raileanu 2026, arXiv 2610.22319v1). The paper's section 6
gives the players' token counters up to the win; this script turns them into
the dataset's params_tokens figure with the attention term, the compute range
on the proposed active-parameter band, and the list-price cost.

Usage:
    python3 compute_minecraft_argon.py <points-header.csv> <out-row.csv> <out-calculations.json>

<points-header.csv> is any CSV whose first line is the 42-column points.csv
header (dataset/points.csv itself works); the row is written in that order.

Dependencies: Python 3.9+ standard library, plus
research/attention-correction/architectures.py for the estimated attention
shape, imported by path.
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "attention-correction"))
from architectures import shape_from_active  # noqa: E402

# --- Inputs, with their sources -------------------------------------------

# arXiv 2610.22319v1, section 6 (Cost): "Up to the win, the four players
# processed about 1.35 billion input tokens, 91% of them served from the
# context cache, and generated about 16 million output tokens, including 4
# million thinking tokens, over roughly 24,000 model calls."
GROSS_INPUT = 1.35e9          # includes the cached tokens ("91% of them")
CACHED_SHARE = 0.91
OUTPUT = 16e6                 # includes the 4M thinking tokens
THINKING = 4e6
CALLS = 24_000

# Paper's own list-price figures, for the cross-check only.
PAPER_COST_INTRO = 520.0
PAPER_COST_STANDARD = 1040.0

# Gemini 4 Argon list prices, USD per million tokens, standard tier,
# https://ai.google.dev/gemini-api/docs/pricing#gemini-4-argon, read 2026-11-25:
# introductory rates "through November 30, 2026", standard from December 1.
PRICE_INTRO = {"input": 2.00, "cached": 0.10, "output": 10.00}
PRICE_STANDARD = {"input": 4.00, "cached": 0.20, "output": 20.00}

# Registry record gemini-4-argon, read from dataset/models.csv (merged
# 2026-11-25 from the accepted autumn-2026 entries,
# research/model-priors/autumn-2026.md#gemini-4-argon). The script first used a
# stopgap 100B (50-320B) proposal; the merge replaced it with the registry read.
with open(HERE.parent.parent / "models.csv", newline="", encoding="utf-8") as _fh:
    _ARGON = {r["model_id"]: r for r in csv.DictReader(_fh)}["gemini-4-argon"]
ACTIVE = float(_ARGON["active_parameters"])
ACTIVE_LOW = float(_ARGON["active_parameters_low"])
ACTIVE_HIGH = float(_ARGON["active_parameters_high"])
FAMILY = "google"             # share 0.25 of the dense layer count

# --- Arithmetic -----------------------------------------------------------


def main(header_csv, out_csv, out_json):
    cached = GROSS_INPUT * CACHED_SHARE
    fresh = GROSS_INPUT - cached
    # COLUMNS params_tokens: fresh input + cache creation + output, cache reads
    # excluded. Gemini implicit caching reports no write counter and charges no
    # write rate; written positions are inside the fresh input.
    counted = fresh + OUTPUT

    # attention_context, per-source tier: mean gross input per call.
    context = GROSS_INPUT / CALLS

    def flops_at(active):
        layers, width = shape_from_active(active, FAMILY)
        weights = 2.0 * active * counted
        attention = 4.0 * layers * width * context * counted
        return {
            "active_parameters": active, "attention_layers": layers,
            "attention_width": width, "weights_flops": weights,
            "attention_flops": attention, "compute_flops": weights + attention,
            "attention_ratio": 2.0 * layers * width * context / active,
        }

    central = flops_at(ACTIVE)
    low = flops_at(ACTIVE_LOW)
    high = flops_at(ACTIVE_HIGH)

    def cost(p):
        return (fresh * p["input"] + cached * p["cached"] + OUTPUT * p["output"]) / 1e6

    calc = {
        "inputs": {
            "gross_input_tokens": GROSS_INPUT, "cached_share": CACHED_SHARE,
            "output_tokens": OUTPUT, "thinking_tokens_inside_output": THINKING,
            "model_calls": CALLS,
        },
        "cached_tokens": cached, "fresh_input_tokens": fresh,
        "counted_tokens": counted, "attention_context": context,
        "central": central, "low": low, "high": high,
        "list_price_usd_introductory": cost(PRICE_INTRO),
        "list_price_usd_standard": cost(PRICE_STANDARD),
        "paper_usd_introductory": PAPER_COST_INTRO,
        "paper_usd_standard": PAPER_COST_STANDARD,
        "output_per_call": OUTPUT / CALLS,
        "fresh_input_per_call": fresh / CALLS,
    }
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(calc, fh, indent=1)

    with open(header_csv, newline="", encoding="utf-8") as fh:
        header = next(csv.reader(fh))
    row = {k: "" for k in header}
    row.update({
        "point_id": "game-minecraft-gemini4argon",
        "task": "Defeat the Ender Dragon in Minecraft from a new survival world",
        "task_category": "games",
        "task_description": (
            "Play Minecraft in survival mode from a freshly generated world through "
            "to killing the Ender Dragon, the game's ending, gathering, crafting and "
            "travelling through the Nether and the End along the way."),
        "model_id": "gemini-4-argon",
        "compute_scope": "inference",
        "compute_flops": repr(central["compute_flops"]),
        "compute_flops_low": repr(low["compute_flops"]),
        "compute_flops_high": repr(high["compute_flops"]),
        "human_skill": "typical",
        "human_time_scope": "task_performance",
        "human_time": "162000",
        "performance_vs_human": "match",
        "comparison_issues": "different_task; different_inputs_or_tools",
        "compute_evidence": "derived_assumed_inputs",
        "human_time_evidence": "task_timings",
        "performance_evidence": (
            "The server log records the team's Free the End advancement, the dragon "
            "kill, 27 h 14 min after the first program, on the first launch the "
            "authors tried. The human baseline is HowLongToBeat's main-story median, "
            "45 hours, as the paper cites it; both sides finish, so this compares "
            "outcomes rather than speed."),
        "human_time_statistic": "median",
        "human_time_subset": "successful",
        "human_attempts": "",
        "human_time_source": (
            "https://arxiv.org/html/2610.22319v1 section 3, citing HowLongToBeat; "
            "research/minecraft-argon-2026-10.md#human-baseline"),
        "compute_method": "params_tokens",
        "compute_statistic": "total",
        "compute_subset": "all",
        "ai_attempts": "1",
        "compute_source": (
            "https://arxiv.org/html/2610.22319v1 section 6; "
            "research/minecraft-argon-2026-10.md#compute; "
            "research/minecraft-argon-2026-10/compute_minecraft_argon.py; "
            "research/attention-correction.md"),
        "tokens": repr(counted),
        "tokens_accounting": "input_cache_creation_output",
        "source_dataset": "Faldor, Singh and Raileanu (2026), Gemini 4 Argon agents beat Minecraft",
        "source_record": (
            "https://arxiv.org/abs/2610.22319v1: section 6 token counters for the four "
            "players up to the win; sections 2 and 3 for the setup and run; "
            "performance: section 5, server-log advancement [Free the End]"),
        "notes": (
            "Four Gemini 4 Argon agents each drove a player through Mineflayer by "
            "writing JavaScript, on Easy difficulty, coordinating in game chat; the "
            "FLOPs cover all four. The paper's counts are rounded: 1.35B input, 91% "
            "cached, and 16M output including 4M thinking, over about 24,000 calls; "
            "cache reads are excluded from the parameter term. The fifth, Observer "
            "agent only monitored and is outside the work unit. Mineflayer reports "
            "blocks behind rock and the dragon's internal state and plans paths. "
            "Gemini 4 Argon's active count is the registry's estimate "
            f"({ACTIVE / 1e9:.0f}B); {ACTIVE_LOW / 1e9:.0f}-{ACTIVE_HIGH / 1e9:.0f}B "
            "brackets it."),
        "ai_cost_usd": f"{cost(PRICE_INTRO):.2f}",
        "ai_cost_basis": "list_price",
        "ai_cost_date": "2026-10-13",
        "human_cost_usd": "",
        "human_cost_basis": "not_available",
        "attention_context": repr(context),
        "attention_ratio": f"{central['attention_ratio']:.4f}",
        "task_id": "defeat-the-ender-dragon-in-minecraft-from-a-new-survival-world",
        "frontier": "",
    })
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header, lineterminator="\r\n")
        w.writeheader()
        w.writerow(row)
    print(json.dumps({k: calc[k] for k in (
        "counted_tokens", "attention_context", "list_price_usd_introductory",
        "list_price_usd_standard")}, indent=1))
    for name in ("low", "central", "high"):
        print(name, calc[name])


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
