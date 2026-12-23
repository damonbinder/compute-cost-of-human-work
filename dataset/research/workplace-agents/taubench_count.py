#!/usr/bin/env python3
"""Processed positions for agen-work-taubench-retail run with its prefix cached.

Reads the released trajectories (sierra-research/tau-bench,
historical_trajectories/sonnet-35-new-retail.json, passed as an argument) with the
counting rule of dataset/research/workplace-agents/recompute_workplace.py: cl100k text,
four formatting positions per message, three response-prefix positions per call, and the
note's 2,430-token tool-schema block on every call.

  gross   = sum over calls of (schema + 3 + history before the call) + outputs
  cached  = each call prefills only what is new since the previous call (tool results, user
            turns, and the previous assistant turn re-entering, since generation does not
            write the cache) plus its 3 prefix positions, then generates its output:
            schema + history before the last call + 3 x calls + all outputs
  context = mean position index over every processed position (prefill and generation),
            pooled over attempts

Prints one JSON object. Python 3.9+, tiktoken.
Usage: python3 -I taubench_count.py PATH/sonnet-35-new-retail.json > taubench-count.json
"""
import json
import statistics
import sys

import tiktoken

SCHEMA = 2430
enc = tiktoken.get_encoding("cl100k_base")


def nt(s):
    return len(enc.encode(s))


def seg(a, b):
    """Sum of position indices a..b-1 and count."""
    return (a + b - 1) * (b - a) / 2.0, b - a


rows = json.load(open(sys.argv[1]))
gross, cached = [], []
pos_sum = pos_n = 0.0
for row in rows:
    history = inputs = outputs = calls = 0
    hist_before_last = 0
    frontier_pos = 0            # positions already in the cache
    for m in row["traj"]:
        body = str(m.get("content") or "")
        if m.get("tool_calls"):
            body += json.dumps([x["function"] for x in m["tool_calls"]], separators=(",", ":"))
        if m.get("name"):
            body += m["name"]
        n = nt(body) + 4
        if m["role"] == "assistant":
            L = SCHEMA + history + 3
            inputs += L
            outputs += n
            calls += 1
            hist_before_last = history
            s, c = seg(frontier_pos, L)      # new prefill
            pos_sum += s
            pos_n += c
            s, c = seg(L, L + n)             # generation
            pos_sum += s
            pos_n += c
            frontier_pos = SCHEMA + history  # the assistant turn re-enters as fresh prefill next call
        history += n
    gross.append(inputs + outputs)
    cached.append(SCHEMA + hist_before_last + 3 * calls + outputs)

print(json.dumps({
    "attempts": len(rows),
    "mean_gross_tokens": statistics.mean(gross),
    "mean_processed_cached": statistics.mean(cached),
    "processed_fraction": statistics.mean(cached) / statistics.mean(gross),
    "mean_attended_context_cached": pos_sum / pos_n,
    "check_positions_equal_processed": abs(pos_n / len(rows) - statistics.mean(cached)) < 1e-6 * statistics.mean(cached),
}, indent=1))
