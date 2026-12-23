#!/usr/bin/env python3
"""Read the Harbor Hub outcomes view of each December 2026 Terminal-Bench 4.1 job.

The job's outcomes page, https://hub.harborframework.com/orgs/<org>/jobs/<job>/outcomes,
server-renders every scored trial record of the job (66 task rows on one page of
100, five trials each) with the record fields of the autumn extracts in
agent-work/sources/terminal-bench-4-1/hub-trials/: reward (from the verifier,
also on trials that ended in an agent error), input_tokens, cache_tokens,
output_tokens, cost_usd, attempt, n_attempts, is_scored and the rest. The trials
view that fetch_hub_trials_tb41.py reads leaves reward empty on errored trials,
so the board's successes reconcile only with this view. Each record is written
as one line of <out>/<job>.jsonl with `_job_id` added, as in autumn. The
organization of each job comes from the job page that fetch_hub_trials_tb41.py
saved under --raw. Stdlib only; one request per job, three seconds apart.

    python3 fetch_hub_outcomes_tb41.py --runs runs-2026-12-per-task.csv \
        --raw agent-work/sources/terminal-bench-4-1-2026-12/hub \
        --out agent-work/sources/terminal-bench-4-1-2026-12/hub-trials
"""
import argparse, csv, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "terminal-bench-science-official-2026-12"))
from fetch_hub_trials import flight  # noqa: E402
from fetch_hub_trials_tb41 import HUB, cached  # noqa: E402


def records(text):
    i = text.find('"outcomes":{"items":')
    if i < 0:
        return None, None
    outcomes, _ = json.JSONDecoder().raw_decode(text, i + len('"outcomes":'))
    recs, dec = {}, json.JSONDecoder()
    blob = json.dumps(outcomes)
    for m in re.finditer(r'\{"id": "[0-9a-f-]{36}", "name": ', blob):
        o, _ = dec.raw_decode(blob, m.start())
        if "task_name" in o and "reward" in o:
            recs[o["id"]] = o
    meta = {k: v for k, v in outcomes.items() if k != "items"}
    return list(recs.values()), meta


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--runs", required=True)
    p.add_argument("--raw", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    raw, out = Path(a.raw), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(a.runs, newline="", encoding="utf-8") as f:
        jobs = [(r["board_label"], j) for r in csv.DictReader(f) for j in r["jobs"].split(";")]
    for label, job in jobs:
        job_html = (raw / ("%s-job.html" % job)).read_text(encoding="utf-8")
        org = set(re.findall(r"orgs/([A-Za-z0-9_-]+)/jobs/%s" % job, job_html)).pop()
        text = flight(cached(raw / ("%s-outcomes.html" % job), "%s/orgs/%s/jobs/%s/outcomes" % (HUB, org, job)))
        recs, meta = records(text)
        if recs is None:
            print(label, job, "no outcomes on the public page; skipped")
            continue
        if meta.get("totalPages") != 1 or len(recs) != meta.get("total"):
            raise SystemExit("%s: %d records against total %s over %s pages"
                             % (job, len(recs), meta.get("total"), meta.get("totalPages")))
        with open(out / ("%s.jsonl" % job), "w", encoding="utf-8") as fh:
            for r in sorted(recs, key=lambda r: r["id"]):
                r = dict(r)
                r.pop("job_id", None)
                for k in ("started_at", "finished_at", "paused_at"):  # flight date marker
                    if isinstance(r.get(k), str) and r[k].startswith("$D"):
                        r[k] = r[k][2:]
                r["_job_id"] = job
                fh.write(json.dumps(r) + "\n")
        print(label, job, org, len(recs), "records, total", meta["total"], "task rows", meta.get("totalRows"))


if __name__ == "__main__":
    main()
