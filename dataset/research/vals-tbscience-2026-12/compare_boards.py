#!/usr/bin/env python3
"""Compare the Vals AI Terminal-Bench-Science board as published 2026-12-21 with
the 2026-11-19 extract the dataset's rows were built from.

Reads:
  --view          saved /_astro/benchmark_view_terminal_bench_science.CtTywgJ7.json (Dec board)
  --trajectories  saved /_astro/public_trajectories.DM3AZzUA.json (Dec index)
  --old-board     dataset/research/vals-tbscience-2026-11/board-overall.csv
  --old-records   dataset/research/vals-tbscience-2026-11/task-records.csv
  --meta          Terminal-Bench-Science task metadata (task, domain)
Writes, into --out:
  board-changes.csv    one row per entry on either board: old and new accuracy,
                       stderr, cost, token totals, turns; whether tasks counted
                       in the public index changed
  domain-changes.csv   for entries whose accuracy rose: per domain, the board's
                       Dec accuracy against the passes in the public index, to
                       place the extra passes in a domain
Dependencies: Python 3.9+ standard library.
"""
import argparse, csv, json, os, collections


def norm(d):
    return d.replace(" ", "-").replace("_", "-")


def main():
    ap = argparse.ArgumentParser()
    for k in ["view", "trajectories", "old_board", "old_records", "meta", "out"]:
        ap.add_argument("--" + k.replace("_", "-"), required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    view = json.load(open(a.view))["tasks"]
    ov = view["overall"]
    idx = json.load(open(a.trajectories))["runs"]
    old = {r["model"]: r for r in csv.DictReader(open(a.old_board, newline=""))}
    oldrec = collections.defaultdict(dict)
    for r in csv.DictReader(open(a.old_records, newline="")):
        oldrec[r["model"]][r["task"]] = r
    meta = {r["task"]: norm(r["domain"]) for r in csv.DictReader(open(a.meta, newline=""))}
    newidx = {r["model"]: {x["key"]: x for x in r["tasks"]} for r in idx}

    rows = []
    for m in sorted(set(ov) | set(old)):
        x, o = ov.get(m), old.get(m)
        tt = (x or {}).get("token_totals") or {}
        tm = (x or {}).get("turn_metrics") or {}
        changed = ""
        if m in newidx and m in oldrec:
            n = 0
            for t, r in newidx[m].items():
                orr = oldrec[m].get(t)
                if orr is None or float(orr["pass_percentage"]) != float(r["pass_percentage"]) \
                        or orr["artifact_sha256"] != r["trajectory"]["artifact"]["sha256"] \
                        or int(orr["input_tokens"]) != int(r["input_tokens"]) \
                        or int(orr["output_tokens"]) != int(r["output_tokens"]):
                    n += 1
            n += len(set(oldrec[m]) - set(newidx[m]))
            changed = n
        rows.append(dict(
            model=m,
            on_nov_board=o is not None, on_dec_board=x is not None,
            acc_nov=o["accuracy"] if o else "", acc_dec=x["accuracy"] if x else "",
            tasks_gained=round((float(x["accuracy"]) - float(o["accuracy"])) * 0.7, 2) if (x and o) else "",
            stderr_nov=o["stderr"] if o else "", stderr_dec=x["stderr"] if x else "",
            cost_nov=o["cost_per_test"] if o else "", cost_dec=(x or {}).get("cost_per_test", ""),
            input_nov=o["input_tokens"] if o else "", input_dec=tt.get("input_tokens", ""),
            output_dec=tt.get("output_tokens", ""), cache_read_dec=tt.get("cache_read_tokens", ""),
            cache_write_dec=tt.get("cache_write_tokens", ""), avg_turns_dec=tm.get("avg_turns", ""),
            reasoning_effort_dec=(x or {}).get("reasoning_effort", ""),
            index_passes_dec=sum(r["pass_percentage"] >= 100 for r in newidx[m].values()) if m in newidx else "",
            index_records_changed=changed))
    with open(os.path.join(a.out, "board-changes.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\r\n")
        w.writeheader(); w.writerows(rows)

    ntask = collections.Counter(meta.values())
    dom_rows = []
    for m in sorted(newidx):
        if m not in old or float(ov[m]["accuracy"]) <= float(old[m]["accuracy"]):
            continue
        passes = collections.Counter(meta[t] for t, r in newidx[m].items() if r["pass_percentage"] >= 100)
        for d in sorted(ntask):
            key = d.replace("-", "_")
            acc = view[key][m]["accuracy"]
            board_passes = round(acc * ntask[d] / 100, 2)
            if abs(board_passes - passes[d]) > 0.01:
                dom_rows.append(dict(model=m, domain=d, domain_tasks=ntask[d],
                                     dec_board_accuracy=acc, dec_board_passes=board_passes,
                                     index_passes=passes[d]))
    with open(os.path.join(a.out, "domain-changes.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dom_rows[0]), lineterminator="\r\n")
        w.writeheader(); w.writerows(dom_rows)
    print("entries", len(rows), "domain mismatches", len(dom_rows))


if __name__ == "__main__":
    main()
