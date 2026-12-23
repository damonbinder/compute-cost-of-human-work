"""Count API turns and model output in the published SWE-Marathon v1.2 trajectories.

Adapted from dataset/research/swe-marathon/fetch_turns.py (v1.1). v1.2 links one trajectory
per (task, configuration) for six configurations per task, 120 in all, against a trajectory
for every v1.1 rollout. Each trajectory row carries `step`, the API turn it belongs to, and
the model's own text for that call (message and tool arguments). The turn count is
max(step); output characters are summed over `title` and `detail`, as for v1.1.

Usage   python3 fetch_turns_v12.py <trials.csv> <turns.csv>
Reads   trials.csv from extract_v12.py (its trajectory_url column)
Writes  turns.csv: trial, api_turns, rows, output_chars, error
Fetches https://www.swe-marathon.org<trajectory_url>, four at a time; nothing is retained.
Stdlib only.
"""
import csv, json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://www.swe-marathon.org"


def turns(arg):
    tid, path = arg
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "Mozilla/5.0"})
    err = ""
    for _ in range(3):
        try:
            rows = json.load(urllib.request.urlopen(req, timeout=180))["rows"]
            chars = sum(len(r.get("detail") or "") + len(r.get("title") or "") for r in rows)
            return dict(trial=tid, api_turns=max(r.get("step", 0) for r in rows),
                        rows=len(rows), output_chars=chars, error="")
        except Exception as e:
            err = str(e)
    return dict(trial=tid, api_turns="", rows="", output_chars="", error=err)


def main(trials_csv, out_csv):
    todo = [(t["trial"], t["trajectory_url"])
            for t in csv.DictReader(open(trials_csv, newline="")) if t["trajectory_url"]]
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(turns, todo))
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["trial", "api_turns", "rows", "output_chars", "error"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} trajectories, {sum(1 for r in rows if not r['api_turns'])} failed")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
