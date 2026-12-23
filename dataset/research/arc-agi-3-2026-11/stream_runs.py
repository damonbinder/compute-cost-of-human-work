#!/usr/bin/env python3
"""Stream the public-demo replay recordings behind the 2026-11 ARC-AGI-3 rows once,
keeping per run both the provider usage counters the cost inversion needs and the
input-size counts the task-input work needs.

Each recording (https://arcprize.org/api/recordings/<game_id>/<guid>, NDJSON) is
parsed line by line by `stream_run` from research/task-input/arc3_input.py, which
renders every observation with the ARC harness's own rendering code and keeps
only counts; nothing of a recording is held whole or saved. The harness's
rendering and system prompts are unchanged between the commit that script
transcribes (eb6b8cd5) and the one current for these runs (27f3d03).

Usage:
    python3 stream_runs.py <runs.csv> <out-perrun.csv> [--config SUBSTR] [--workers N]

<runs.csv> is research/arc-agi-3-2026-11/public-demo-runs.csv (fetch_sessions.py
output: session_guid, harness, effort, environment, game_id, config, ...).
Rows already in <out-perrun.csv> are skipped, so the job resumes. At most three
streams run at once; the job stops on an access refusal or after five
consecutive failures.

Dependencies: Python 3.9+ standard library.
"""
import concurrent.futures as cf
import csv
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "task-input"))
import arc3_input as A  # noqa: E402

FIELDS = ["config"] + A.PERRUN_FIELDS


def main(argv):
    runs_csv, out_csv = argv[0], argv[1]
    sub, workers = None, 3
    rest = argv[2:]
    while rest:
        if rest[0] == "--config":
            sub, rest = rest[1], rest[2:]
        elif rest[0] == "--workers":
            workers, rest = min(3, int(rest[1])), rest[2:]
        else:
            raise SystemExit(__doc__)
    runs = list(csv.DictReader(open(runs_csv, newline="", encoding="utf-8")))
    if sub:
        runs = [r for r in runs if sub in r["config"]]
    out = Path(out_csv)
    done = set()
    if out.exists():
        done = {r["session_guid"] for r in csv.DictReader(open(out, newline="", encoding="utf-8"))}
    todo = [r for r in runs if r["session_guid"] not in done]
    out.parent.mkdir(parents=True, exist_ok=True)
    new = not out.exists()
    fh = open(out, "a", newline="", encoding="utf-8")
    w = csv.DictWriter(fh, fieldnames=FIELDS)
    if new:
        w.writeheader()
        fh.flush()
    lock = threading.Lock()
    stop = threading.Event()
    fails = [0]
    t0, n, gb = time.time(), [0], [0.0]

    def work(run):
        if stop.is_set():
            return None
        return A.stream_run(run)

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(work, r): r for r in todo}
        for fut in cf.as_completed(futs):
            r = futs[fut]
            try:
                row = fut.result()
            except A.AuthRequired as exc:
                stop.set()
                print(f"STOP: access refused: {exc}", file=sys.stderr, flush=True)
                break
            except Exception as exc:  # noqa: BLE001
                fails[0] += 1
                print(f"FAILED {r['session_guid']}: {exc}", file=sys.stderr, flush=True)
                if fails[0] >= 5:
                    stop.set()
                    print("STOP: five consecutive failures", file=sys.stderr, flush=True)
                    break
                continue
            if row is None:
                continue
            fails[0] = 0
            row["config"] = r["config"]
            with lock:
                w.writerow(row)
                fh.flush()
            n[0] += 1
            gb[0] += row["bytes"] / 1e9
            print(f"{n[0]}/{len(todo)} {r['config']}/{r['environment']} calls={row['model_calls']} "
                  f"gross={row['gross_input_tokens']} cached={row['cached_tokens']} "
                  f"{gb[0]:.2f} GB {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
        if stop.is_set():
            for f in futs:
                f.cancel()
    fh.close()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
