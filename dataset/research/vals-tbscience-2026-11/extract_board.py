#!/usr/bin/env python3
"""Transcribe the Vals AI Terminal-Bench-Science board (updated 2026-11-19) into
three small input tables for build_rows.py.

Reads the public files the board page itself loads, saved locally:
  --view          /_astro/benchmark_view_terminal_bench_science.JZd2cn_t.json
  --trajectories  /_astro/public_trajectories.D5nJVP1w.json
  --traj-dir      directory of downloaded trajectory.json artifacts (gzip as
                  served by the CDN), named <run key>__<task>.json.gz
Writes, into --out:
  board-overall.csv   one row per board entry: accuracy, cost, token totals,
                      turn metrics, effort, harness
  task-records.csv    one row per model x task from the public-trajectories
                      index, with the trajectory's own final_metrics where the
                      artifact was downloaded
  billed-prices.csv   per-model price vector fitted exactly to the per-call
                      cost_usd of one downloaded trajectory (least squares on
                      fresh, cache-write, cache-read and output tokens)

Dependencies: Python 3.9+, numpy.
"""
import argparse
import csv
import glob
import gzip
import json
import os

import numpy as np


def load_traj(path):
    with gzip.open(path) as f:
        return json.loads(f.read())


def calls(d):
    out = []
    for s in d["steps"]:
        m = s.get("metrics")
        if not m or m.get("prompt_tokens") is None:
            continue
        w = ((m.get("extra") or {}).get("vals") or {}).get("cache_write_tokens") or 0
        c = m.get("cached_tokens") or 0
        p = m["prompt_tokens"]
        o = m.get("completion_tokens") or 0
        out.append((p - c - w, w, c, o, m.get("cost_usd"), s.get("timestamp")))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", required=True)
    ap.add_argument("--trajectories", required=True)
    ap.add_argument("--traj-dir", required=True, nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    view = json.load(open(a.view))
    trajs = json.load(open(a.trajectories))
    with_traj = {r["model"] for r in trajs["runs"]}

    ov = view["tasks"]["overall"]
    fields = ["model", "accuracy", "stderr", "cost_per_test", "latency",
              "input_tokens", "output_tokens", "reasoning_tokens",
              "cache_read_tokens", "cache_write_tokens", "token_tasks_measured",
              "avg_turns", "reasoning_effort", "compute_effort", "harness",
              "public_trajectories"]
    with open(os.path.join(a.out, "board-overall.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
        w.writeheader()
        for m, v in sorted(ov.items(), key=lambda x: -x[1]["accuracy"]):
            tt = v.get("token_totals") or {}
            tm = v.get("turn_metrics") or {}
            w.writerow(dict(model=m, accuracy=v["accuracy"], stderr=v["stderr"],
                            cost_per_test=v["cost_per_test"], latency=v["latency"],
                            input_tokens=tt.get("input_tokens"),
                            output_tokens=tt.get("output_tokens"),
                            reasoning_tokens=tt.get("reasoning_tokens"),
                            cache_read_tokens=tt.get("cache_read_tokens"),
                            cache_write_tokens=tt.get("cache_write_tokens"),
                            token_tasks_measured=v.get("token_tasks_measured"),
                            avg_turns=tm.get("avg_turns"),
                            reasoning_effort=v.get("reasoning_effort"),
                            compute_effort=v.get("compute_effort"),
                            harness=v.get("harness"),
                            public_trajectories=m in with_traj))

    files = {}
    for d in a.traj_dir:
        for p in glob.glob(os.path.join(d, "*.json.gz")):
            rk, tk = os.path.basename(p)[:-len(".json.gz")].split("__")
            files[(rk, tk)] = p

    tfields = ["model", "run_key", "task", "pass_percentage", "input_tokens",
               "output_tokens", "cost", "latency", "artifact_sha256",
               "artifact_size_bytes", "traj_downloaded", "traj_prompt_tokens",
               "traj_cached_tokens", "traj_completion_tokens", "traj_cost_usd",
               "traj_llm_calls", "traj_first_timestamp", "agent_version"]
    prices = []
    with open(os.path.join(a.out, "task-records.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=tfields, lineterminator="\r\n")
        w.writeheader()
        for r in trajs["runs"]:
            for x in r["tasks"]:
                art = x["trajectory"]["artifact"]
                row = dict(model=r["model"], run_key=r["key"], task=x["key"],
                           pass_percentage=x["pass_percentage"],
                           input_tokens=x["input_tokens"],
                           output_tokens=x["output_tokens"], cost=x["cost"],
                           latency=x["latency"], artifact_sha256=art["sha256"],
                           artifact_size_bytes=art["size_bytes"],
                           traj_downloaded=False)
                p = files.get((r["key"], x["key"]))
                if p:
                    d = load_traj(p)
                    fm = d["final_metrics"]
                    cs = calls(d)
                    row.update(traj_downloaded=True,
                               traj_prompt_tokens=fm.get("total_prompt_tokens"),
                               traj_cached_tokens=fm.get("total_cached_tokens"),
                               traj_completion_tokens=fm.get("total_completion_tokens"),
                               traj_cost_usd=fm.get("total_cost_usd"),
                               traj_llm_calls=len(cs),
                               traj_first_timestamp=min(c[5] for c in cs if c[5]),
                               agent_version=d["agent"].get("version"))
                    if all(c[4] is not None for c in cs) and \
                            not any(pr["model"] == r["model"] for pr in prices):
                        A = np.array([c[:4] for c in cs], float)
                        y = np.array([c[4] for c in cs], float) * 1e6
                        cols = [i for i in range(4) if A[:, i].sum() > 0]
                        coef = np.zeros(4)
                        coef[cols] = np.linalg.lstsq(A[:, cols], y, rcond=None)[0]
                        err = float(np.max(np.abs(A @ coef - y)) / y.max())
                        prices.append(dict(model=r["model"], sample_task=x["key"],
                                           calls=len(cs),
                                           p_fresh=round(coef[0], 6),
                                           p_cache_write=round(coef[1], 6),
                                           p_cache_read=round(coef[2], 6),
                                           p_output=round(coef[3], 6),
                                           max_rel_error=err))
                w.writerow(row)
    with open(os.path.join(a.out, "billed-prices.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(prices[0]), lineterminator="\r\n")
        w.writeheader()
        w.writerows(prices)
    print("models on board", len(ov), "with trajectories", len(with_traj),
          "downloaded trajectories", len(files), "price fits", len(prices))


if __name__ == "__main__":
    main()
