#!/usr/bin/env python3
"""Input size, in characters and bits, of the 41 ARC-AGI-3 rows added 2026-11-25.

The carry-over of arc3_input.py's `summarize`, applied to the rows built by
research/arc-agi-3-2026-11/build_arc3_2026_11.py. Per configuration:

    ratio      = sum(input_characters) / sum(gross_input_tokens)
                 over the configuration's 25 public-demo runs;
    gross/env  = the row's semi-private gross input tokens per environment
                 from the cost inversion;
    input_bits = ratio * gross/env, at one bit per character.

The inversion writes counted tokens per environment (`tokens`), equal to
gross/env * (1 - k + r) with k the cached share and r output per gross input of
the same 25 donor runs (build_arc3_2026_11.py), so gross/env is recovered here
as tokens / (1 - k + r) from those runs' counters.

Usage:
    python3 -B arc3_2026_11_input.py <rows.csv> <perrun.csv> <out.csv>

<rows.csv> is any CSV holding the rows (dataset/points.csv works; rows whose
point_id is not an ARC-AGI-3 2026-11 row are ignored). <perrun.csv> is
agent-work/derived/task-input/arc3-2026-11-perrun.csv (stream_runs.py output).
Standard library only. Note: research/task-input/arc-agi-3.md#carry-over-to-the-2026-11-rows.
"""
import csv
import sys

NOTE = "research/task-input/arc-agi-3.md#carry-over-to-the-2026-11-rows"
BITS_PER_CHAR = 1
N_PUBLIC_DEMO = 25
SLUG = {
    "gpt61sol": "openai-gpt-6-1-sol", "gpt62astra": "openai-gpt-6-2-astra",
    "gpt62sol": "openai-gpt-6-2-sol", "fable52": "anthropic-claude-fable-5-2",
    "sonnet55": "anthropic-claude-sonnet-5-5", "gemini4argon": "google-gemini-4-argon",
    "gemini4carbon": "google-gemini-4-carbon",
}
# Session config ids that differ from the leaderboard id (build_arc3_2026_11.py).
CONFIG_ALIAS = {
    "anthropic-claude-sonnet-5-5-a-xhigh-provider-adapter":
        "anthropic-claude-sonnet-5-5-xhigh-provider-adapter",
}


def config_of(point_id):
    short, h, effort = point_id[len("game-arcagi3-"):].rsplit("-", 2)
    return SLUG[short] + "-" + effort + ("-provider-adapter" if h == "pa" else "")


def main(rows_csv, perrun_csv, out_csv):
    runs = {}
    for r in csv.DictReader(open(perrun_csv, newline="", encoding="utf-8")):
        runs.setdefault(CONFIG_ALIAS.get(r["config"], r["config"]), []).append(r)
    out = []
    for row in csv.DictReader(open(rows_csv, newline="", encoding="utf-8")):
        pid = row["point_id"]
        if not pid.startswith("game-arcagi3-") or pid[len("game-arcagi3-"):].split("-")[0] not in SLUG:
            continue
        sel = runs[config_of(pid)]
        if len(sel) != N_PUBLIC_DEMO:
            raise SystemExit("%s: %d donor runs, expected %d" % (pid, len(sel), N_PUBLIC_DEMO))
        chars = sum(int(r["input_characters"]) for r in sel)
        gross = sum(int(r["gross_input_tokens"]) for r in sel)
        k = sum(int(r["cached_tokens"]) for r in sel) / gross
        rr = sum(int(r["output_tokens"]) for r in sel) / gross
        gross_env = float(row["tokens"]) / (1 - k + rr)
        ratio = chars / gross
        row_chars = ratio * gross_env
        out.append({
            "point_id": pid, "task_id": row["task_id"], "input_type": "variable",
            "input_characters": row_chars, "input_bits": row_chars * BITS_PER_CHAR,
            "input_bits_low": "", "input_bits_high": "", "input_evidence": "transferred",
            "chars_per_gross_token": ratio, "semi_private_gross_input_per_env": gross_env,
            "public_demo_chars_per_env": chars / len(sel), "runs_included": len(sel),
            "source": NOTE,
        })
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()), lineterminator="\r\n")
        w.writeheader()
        w.writerows(out)
    print("wrote %d rows to %s" % (len(out), out_csv))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
