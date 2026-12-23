#!/usr/bin/env python3
"""Read the Harbor Hub trial lists behind new Terminal-Bench-Science 0.1 entries.

For each public job (one pass over the 70 tasks), reads the server-rendered
trial table at https://hub.harborframework.com/orgs/terminal-bench-science/jobs/<job>/trials,
following its nextCursor pages (30 trials per page), saves each page's HTML
under --raw, and writes one CSV row per trial with the table's own fields.
Stdlib only. One request per page, one second apart.

Usage:
  python3 fetch_hub_trials.py --board <leaderboard api json> \
      --entries "GPT-6 Astra" "Opus 5.5" "Grok 4.7" --raw <dir> --out <csv>
"""
import argparse, csv, json, re, time, urllib.parse, urllib.request
from pathlib import Path

BASE = "https://hub.harborframework.com/orgs/terminal-bench-science/jobs/%s/trials"
FIELDS = ["entry_model", "job_id", "trial_id", "name", "task", "reward", "state",
          "error", "agent", "agent_version", "model", "provider", "input_tokens",
          "cache_tokens", "cache_write_tokens", "output_tokens", "cost_usd",
          "started_at", "finished_at"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8")


def flight(html):
    """Concatenate the decoded React flight chunks of a Next.js page."""
    out = []
    for m in re.finditer(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', html):
        out.append(json.loads('"' + m.group(1) + '"'))
    return "".join(out)


def parse_list(text):
    i = text.find('"list":{"rows":')
    if i < 0:
        raise SystemExit("no trial list on page")
    dec = json.JSONDecoder()
    obj, _ = dec.raw_decode(text, i + len('"list":'))
    return obj


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--board", required=True)
    p.add_argument("--entries", nargs="+", required=True)
    p.add_argument("--raw", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    raw = Path(a.raw); raw.mkdir(parents=True, exist_ok=True)
    b = json.loads(Path(a.board).read_text(encoding="utf-8"))
    lab = {r["id"]: r["metadata"]["model_display"]["label"] for r in b["rows"]}
    jobs = []
    for rid, v in b["task_matrix"]["rows"].items():
        if lab[rid] in a.entries:
            for j in sorted({t["job"] for task in v.values() for t in task["trials"]}):
                jobs.append((lab[rid], j))
    rows = []
    for label, job in jobs:
        cursor, page = "", 1
        while True:
            url = BASE % job
            if cursor:
                url += "?" + urllib.parse.urlencode({"cursor": cursor, "page": page})
            f = raw / ("%s-trials-p%d.html" % (job, page))
            if f.exists():
                html = f.read_text(encoding="utf-8")
            else:
                html = get(url); f.write_text(html, encoding="utf-8"); time.sleep(1)
            lst = parse_list(flight(html))
            for t in lst["rows"]:
                rw = {r["key"]: r["mean"] for r in (t.get("rewards") or [])}
                rows.append(dict(
                    entry_model=label, job_id=job, trial_id=t["id"], name=t["name"],
                    task=t["task"].split("/")[-1], reward=rw.get("reward", ""),
                    state=t["state"], error=t["error"] or "", agent=t["agent"],
                    agent_version=t.get("agentVersion") or "", model=t["model"],
                    provider=t.get("provider") or "",
                    input_tokens=t["inputTokens"] if t["inputTokens"] is not None else "",
                    cache_tokens=t["cachedTokens"] if t["cachedTokens"] is not None else "",
                    cache_write_tokens=t["cacheWriteTokens"] if t["cacheWriteTokens"] is not None else "",
                    output_tokens=t["outputTokens"] if t["outputTokens"] is not None else "",
                    cost_usd=t["cost"] if t["cost"] is not None else "",
                    started_at=t.get("startedAt") or "", finished_at=t.get("finishedAt") or ""))
            print(label, job, "page", page, len(lst["rows"]), "of", lst.get("total"))
            cursor = lst.get("nextCursor")
            if not cursor:
                break
            page += 1
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    print(len(rows), "trials")


if __name__ == "__main__":
    main()
