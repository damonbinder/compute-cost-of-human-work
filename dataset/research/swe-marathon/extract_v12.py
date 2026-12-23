"""Pull the SWE-Marathon v1.2 leaderboard, and both versions' task metadata, out of the
swe-marathon.org bundle.

Adapted from dataset/research/swe-marathon/extract_leaderboard.py (v1.1). The site is a
client-rendered single-page app; every number it shows sits in its one JavaScript bundle.
In the bundle retrieved 2026-12-22 (assets/index-CN5Y3W8v.js):
  - `ct={version:`v1.2`,...}` holds the v1.2 leaderboard and per-trial records;
  - `st={dataset:...,tasks:[...]}` is the v1.2 task metadata (the v1.2 page builds its task
    list as Ot=Et(st.tasks));
  - `at={dataset:...,tasks:[...]}` is the v1.1 task metadata (the v1.1 page uses at.dataset).

Usage   python3 extract_v12.py <bundle.js> <output-dir>
Writes  task-meta.csv     both versions' per-task metadata side by side (20 + 20 tasks)
        cells.csv         v1.2 task x configuration cells
        trials.csv        v1.2 rollouts
        leaderboard.csv   v1.2 leaderboard entries, including the two listed without trials
Stdlib only.
"""
import csv, hashlib, json, os, re, statistics as st, sys


def js_string(seg, key):
    """Value of key:`...` or key:"..." inside a JS object-literal segment."""
    m = re.search(key + r':(`|")', seg)
    if not m:
        return ""
    q, i = m.group(1), m.end()
    j = i
    while True:
        j = seg.index(q, j)
        if seg[j - 1] != "\\":
            break
        j += 1
    return seg[i:j]


def task_block(s, var):
    """Per-task metadata from the object literal `<var>={dataset:...,tasks:[...]`."""
    start = s.index("," + var + "={dataset:`abundant/swe-marathon`,tasks:[")
    heads = [(m.group(1), m.start()) for m in
             re.finditer(r"\{id:`([a-z][a-z0-9-]+)`,digest:(?:null|`[^`]*`)", s[start:start + 400000])]
    out = {}
    for n, (tid, off) in enumerate(heads):
        a = start + off
        b = start + heads[n + 1][1] if n + 1 < len(heads) else a + 60000
        seg = s[a:b]
        e = re.search(r"expert_time_estimate_hours:([0-9.]+)", seg)
        t = re.search(r"agent:\{[^}]*timeout_sec:([0-9e.]+)", seg)
        g = re.search(r"environment:\{[^}]*gpus:([0-9]+)", seg)
        gt = re.search(r"gpu_types:\[`([^`]+)`\]", seg)
        desc = js_string(seg, "description")
        ver = js_string(seg, "verification_explanation")
        out[tid] = dict(task=tid,
                        digest=re.search(r"digest:(null|`[^`]*`)", seg).group(1).strip("`"),
                        expert_hours=float(e.group(1)) if e else "",
                        agent_timeout_sec=float(t.group(1)) if t else "",
                        gpus=int(g.group(1)) if g else "",
                        gpu_type=gt.group(1) if gt else "",
                        description=desc,
                        verification_sha1=hashlib.sha1(ver.encode()).hexdigest()[:12],
                        verification_explanation=ver)
    return out


def v12(s):
    i = s.index("ct={version:`v1.2`")
    j = s.index("tasks:JSON.parse(`", i) + len("tasks:JSON.parse(`")
    k = j
    while True:
        k = s.index("`", k)
        if s[k - 1] != "\\":
            break
        k += 1
    tasks = json.loads(s[j:k].replace("\\`", "`").replace("\\$", "$"))
    head = s[i:j]
    lb = []
    for m in re.finditer(r"\{id:`([^`]+)`,name:`([^`]+)`,displayLabel:`([^`]+)`,reasoningEffort:`([^`]+)`,"
                         r"modelVariant:`([^`]+)`,scaffold:`([^`]+)`,pass1:([0-9.]+),tokAvg:([0-9.]+),"
                         r"nTasks:([0-9]+),nLoggedTrials:([0-9]+)", head):
        lb.append(dict(zip(["id", "name", "display_label", "reasoning_effort", "model_variant",
                            "scaffold", "pass1", "tok_avg_M", "n_tasks", "n_logged_trials"],
                           m.groups()), listed_with_trials="yes"))
    q = s.index("qt=[...ct.leaderboard,")
    extra = s[q:s.index("].sort(", q)]
    for m in re.finditer(r"\{id:`([^`]+)`,name:`([^`]+)`,scaffold:`([^`]+)`,reasoningEffort:`([^`]+)`,"
                         r"pass1:([0-9.]+)", extra):
        lb.append(dict(id=m.group(1), name=m.group(2), display_label="", reasoning_effort=m.group(4),
                       model_variant="", scaffold=m.group(3), pass1=m.group(5), tok_avg_M="",
                       n_tasks="", n_logged_trials="", listed_with_trials="no"))
    return tasks, lb


def main(src, out):
    s = open(src, encoding="utf-8", errors="replace").read()
    m11, m12 = task_block(s, "at"), task_block(s, "st")
    assert len(m11) == 20 and len(m12) == 20, (len(m11), len(m12))
    tasks, lb = v12(s)
    os.makedirs(out, exist_ok=True)

    meta = []
    for tid in sorted(set(m11) | set(m12)):
        a, b = m11.get(tid, {}), m12.get(tid, {})
        meta.append(dict(task=tid,
                         in_v11="yes" if a else "no", in_v12="yes" if b else "no",
                         same_digest=("yes" if a and b and a["digest"] == b["digest"] else
                                      "no" if a and b else ""),
                         expert_hours_v11=a.get("expert_hours", ""),
                         expert_hours_v12=b.get("expert_hours", ""),
                         agent_timeout_sec_v11=a.get("agent_timeout_sec", ""),
                         agent_timeout_sec_v12=b.get("agent_timeout_sec", ""),
                         gpus_v11=a.get("gpus", ""), gpus_v12=b.get("gpus", ""),
                         gpu_type_v12=b.get("gpu_type", ""),
                         same_description=("yes" if a and b and a["description"] == b["description"]
                                           else "no" if a and b else ""),
                         same_verification=("yes" if a and b and a["verification_sha1"] ==
                                            b["verification_sha1"] else "no" if a and b else ""),
                         description_v12=b.get("description", ""),
                         verification_v12=b.get("verification_explanation", ""),
                         description_v11=a.get("description", ""),
                         verification_v11=a.get("verification_explanation", "")))
    with open(os.path.join(out, "task-meta.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(meta[0]))
        w.writeheader()
        w.writerows(meta)

    trials, cells = [], []
    for task, d in sorted(tasks.items()):
        for c in d["configs"]:
            ok = [t for t in c["trials"] if t.get("status") == "success"]
            ps = [t for t in ok if t["reward"] == 1.0]
            for t in c["trials"]:
                trials.append(dict(
                    trial=t["id"], task=task, agent=c["agent"], model=c["model"],
                    reasoning_effort=c.get("reasoningEffort") or "",
                    model_variant=c.get("modelVariant") or "",
                    display_label=c.get("displayLabel") or "",
                    reward=t["reward"], partial=t["partial"], status=t.get("status", ""),
                    tokens=t["tokensRaw"], steps=t["steps"], duration=t["duration"],
                    started_at=t["startedAt"], trajectory_url=t.get("trajectoryUrl") or ""))
            mean = lambda xs: st.mean(xs) if xs else ""
            cells.append(dict(
                task=task, expert_hours=m12[task]["expert_hours"],
                agent=c["agent"], model=c["model"],
                reasoning_effort=c.get("reasoningEffort") or "",
                model_variant=c.get("modelVariant") or "",
                display_label=c.get("displayLabel") or "",
                n_listed=c["n"], n_success=len(ok), n_error=len(c["trials"]) - len(ok),
                n_pass=len(ps), pass_rate=len(ps) / len(ok) if ok else "",
                mean_partial=c["partial"], best_partial=c["best"],
                tokens_mean_all=mean([t["tokensRaw"] for t in ok]),
                tokens_mean_pass=mean([t["tokensRaw"] for t in ps]),
                steps_mean_pass=mean([t["steps"] for t in ps]),
                pass_trials=";".join(t["id"] for t in ps)))
    for name, rows in (("trials.csv", trials), ("cells.csv", cells), ("leaderboard.csv", lb)):
        with open(os.path.join(out, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print(f"v1.2: {len(tasks)} tasks, {len(cells)} cells, {len(trials)} trials, "
          f"{len(lb)} leaderboard entries")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
