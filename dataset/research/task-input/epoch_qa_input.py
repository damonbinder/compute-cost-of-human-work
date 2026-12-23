#!/usr/bin/env python3
"""Input size, in characters and bits, for the Epoch question-benchmark rows.

Covers the 109 rows of points.csv with source_dataset "Epoch AI benchmarks" and task_id
simpleqa-verified-factual-lookup, gpqa-diamond-question, math-level-5-problem or
otis-mock-aime-problem.  1 bit per character of the text the solver was sent.

Two kinds of row:

* Logged rows (24): source_record names a public Inspect `.eval` log on Epoch's staging
  bucket.  Every sample member is range-read in memory (never written to disk) and the
  system, user and tool messages are counted; assistant messages are not.  The row value is
  the mean over the run's completed samples, matching the rows' `total_per_completed_sample`
  token statistic.  Every epoch of a question carries its own copy of the prompt, so the
  mean over samples is the mean prompt with each question weighted by its completed epochs.

* Historical rows (85): tokens come from Epoch's output-length scatter_data.csv, and the
  matching runs' logs are not public (production bucket AccessDenied; MATH logs are on the
  production-private bucket).  The prompt is rebuilt from Epoch's published implementation
  (GitHub gists of February 2025) and the benchmark's question text, and averaged with equal
  weight over the benchmark's full question set, as the scatter output means are.

Usage:
  python3 epoch_qa_input.py --cache DIR [--fetch] [--points P] [--scatter S]
      [--math-parquets GLOB] [--gpqa-csv C] [--out-perq F] [--out-cand F]

--fetch reads any logged run not yet in DIR (one JSON per run of per-question counts, no
text).  Without --fetch the script only builds outputs from DIR.  At most 3 concurrent HTTP
range requests, with retries and backoff.
"""

import argparse
import csv
import glob
import json
import os
import re
import struct
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "epoch-swebench-bins"))
from fetch_log_members import content_length, central_directory, curl_range  # noqa: E402

TASKS = {
    "simpleqa-verified-factual-lookup": "simpleqa",
    "gpqa-diamond-question": "gpqa",
    "math-level-5-problem": "math",
    "otis-mock-aime-problem": "otis",
}
LOG_RE = re.compile(r"(https://epoch-benchmarks-staging-public\.s3\.us-east-2\.amazonaws\.com/"
                    r"inspect_ai_logs/(\w+)\.eval)")

# ---- Epoch's published templates -------------------------------------------------------
# GPQA: https://gist.github.com/tadamcz/a61515465e34a3c66f3a78673502bc3f (2025-02-03; the
# first and current revisions carry the same template).  Inspect's multiple_choice fills
# {letters} with "A,B,C,D" and {choices} with "A) ...\nB) ..." lines; verified below against
# the logged prompts.
GPQA_TEMPLATE = r"""
Answer the following multiple choice question. The last line of your response should be of the following format: 'ANSWER: $LETTER' (without quotes) where LETTER is one of {letters}. Think step by step before answering.

{question}

{choices} """.strip()

# MATH: https://gist.github.com/tadamcz/e639d7df0663a9c2e15ac7f97275b01b (2025-02-03),
# solver.py USER_PROMPT_TEMPLATE, fewshot=0 (no system message), copied with its escaping.
MATH_TEMPLATE = """
Solve the following math problem step by step. The last line of your response should be of the form "ANSWER: $ANSWER" (without quotes) where $ANSWER is the answer to the problem.

{prompt}

Remember to put your answer on its own line at the end in the form "ANSWER: $ANSWER" (without quotes) where $ANSWER is the answer to the problem, and you do not need to use a \\boxed command.
""".strip()

# OTIS: https://gist.github.com/tadamcz/faf4681e154be2e4c8a6579d67aca7d3 (2025-02-24).
OTIS_TEMPLATE = """Please solve this AIME problem step by step. The answer is an integer ranging from
000 to 999, inclusive.

{prompt}

Remember to show your work clearly and end with 'ANSWER: X' where X is your final numerical answer."""


def gpqa_prompt(question, choices):
    letters = ",".join(chr(65 + i) for i in range(len(choices)))
    lines = "\n".join("%s) %s" % (chr(65 + i), c) for i, c in enumerate(choices))
    return GPQA_TEMPLATE.replace("{letters}", letters).replace(
        "{question}", question).replace("{choices}", lines)


def fill(template, text):
    return template.replace("{prompt}", text)


# ---- reading a log ---------------------------------------------------------------------
def retry(fn, *a):
    for k in range(6):
        try:
            return fn(*a)
        except SystemExit as e:  # fetch_log_members signals failures this way
            if k == 5:
                raise RuntimeError(str(e))
            time.sleep(2 ** k)


def inflate(raw, method, usize):
    if method == 0:
        return raw
    if method == 8:
        return zlib.decompress(raw, -zlib.MAX_WBITS)
    if method == 93:
        import zstandard
        return zstandard.ZstdDecompressor().decompress(raw, max_output_size=max(usize, 1))
    raise RuntimeError("compression method %d" % method)


def read_members(url, entries, names, chunk=16 << 20, workers=3):
    """Yield (name, bytes) for the named members, reading contiguous spans of the archive."""
    order = sorted(names, key=lambda n: entries[n]["offset"])
    groups, cur = [], []
    for n in order:
        if cur and (entries[n]["offset"] + entries[n]["csize"] - entries[cur[0]]["offset"]) > chunk:
            groups.append(cur)
            cur = []
        cur.append(n)
    if cur:
        groups.append(cur)

    def fetch(group):
        start = entries[group[0]]["offset"]
        last = entries[group[-1]]
        end = last["offset"] + 30 + 1024 + len(group[-1].encode()) + last["csize"]
        blob = retry(curl_range, url, start, end - 1)
        out = []
        for n in group:
            e = entries[n]
            p = e["offset"] - start
            if blob[p:p + 4] != b"PK\x03\x04":
                raise RuntimeError("bad local header for %s" % n)
            ln, lm = struct.unpack("<HH", blob[p + 26:p + 30])
            s = p + 30 + ln + lm
            raw = blob[s:s + e["csize"]]
            if len(raw) != e["csize"]:
                raise RuntimeError("short read for %s" % n)
            data = inflate(raw, e["method"], e["usize"])
            if e["usize"] and len(data) != e["usize"]:
                raise RuntimeError("size mismatch for %s" % n)
            out.append((n, data))
        return out

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(fetch, groups):
            for item in res:
                yield item


def text_of(content, flags):
    """Characters of the text in a message's content; flags non-text parts."""
    if isinstance(content, str):
        return len(content), content
    n, parts = 0, []
    for part in content:
        t = part.get("type")
        if t == "text":
            n += len(part["text"])
            parts.append(part["text"])
        else:
            flags.add("content part type %s" % t)
    return n, "".join(parts)


def measure_run(url, log_id):
    size = retry(content_length, url)
    entries, _ = retry(central_directory, url, size)
    header = json.loads(inflate(*_raw(url, entries["header.json"])))
    samples = [n for n in entries if n.startswith("samples/")]
    flags = set()
    perq = {}
    usage_in = []
    for i, (name, data) in enumerate(read_members(url, entries, samples)):
        d = json.loads(data)
        roles = [m["role"] for m in d["messages"]]
        sys_c = usr_c = tool_c = 0
        user_text = []
        for m in d["messages"]:
            if m["role"] == "system":
                sys_c += text_of(m["content"], flags)[0]
            elif m["role"] == "user":
                c, t = text_of(m["content"], flags)
                usr_c += c
                user_text.append(t)
            elif m["role"] == "tool":
                tool_c += text_of(m["content"], flags)[0]
        if roles.count("user") != 1:
            flags.add("sample with %d user messages" % roles.count("user"))
        if "tool" in roles:
            flags.add("tool messages present")
        if roles.count("assistant") > 1:
            flags.add("sample with %d assistant messages" % roles.count("assistant"))
        completed = bool(d.get("scores")) and not d.get("error")
        # check the user message against Epoch's template rebuilt from the sample's own fields
        inp = d.get("input")
        inp = inp if isinstance(inp, str) else None
        rebuilt = None
        if d.get("choices") and inp is not None:
            rebuilt = gpqa_prompt(inp, d["choices"])
        q = perq.setdefault(str(d["id"]), {
            "n_samples": 0, "n_completed": 0, "chars": [], "system": [], "user": [],
            "tool": [], "input_chars": len(inp) if inp is not None else None,
            "choices_chars": sum(len(c) for c in d.get("choices") or []),
            "template_match": []})
        q["n_samples"] += 1
        q["n_completed"] += int(completed)
        tot = sys_c + usr_c + tool_c
        q["chars"].append([tot, int(completed)])
        q["system"].append(sys_c)
        q["user"].append(usr_c)
        q["tool"].append(tool_c)
        if rebuilt is not None:
            q["template_match"].append(rebuilt == "".join(user_text))
        elif inp is not None:
            q["template_match"].append(None)
        if (i + 1) % 200 == 0:
            print("  %s %d/%d samples" % (log_id, i + 1, len(samples)), flush=True)
    res = header.get("results") or {}
    plan = header.get("plan") or {}
    return {
        "log_id": log_id, "url": url, "object_bytes": size,
        "task": header["eval"].get("task"), "dataset": header["eval"].get("dataset", {}).get("name"),
        "epochs": header["eval"].get("config", {}).get("epochs"),
        "header_completed_samples": res.get("completed_samples"),
        "header_total_samples": res.get("total_samples"),
        "plan": plan.get("steps"), "flags": sorted(flags), "questions": perq,
        "first_user_prompt_example": None,
    }


def _raw(url, e):
    head = retry(curl_range, url, e["offset"], e["offset"] + 29)
    n, m = struct.unpack("<HH", head[26:30])
    s = e["offset"] + 30 + n + m
    return retry(curl_range, url, s, s + e["csize"] - 1), e["method"], e["usize"]


# ---- task-file reconstruction --------------------------------------------------------
def task_file_counts(runs_by_bench, math_glob, gpqa_csv):
    """Per-question prompt characters from Epoch's templates and the question text."""
    import pandas as pd
    out = {}
    # MATH Level 5: 1,324 test problems (EleutherAI/hendrycks_math Parquets).
    df = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(math_glob))])
    l5 = df[df.level == "Level 5"].reset_index(drop=True)
    assert len(l5) == 1324, len(l5)
    out["math"] = {"%s#%d" % (r.type, i): {"question": len(r.problem),
                                           "prompt": len(fill(MATH_TEMPLATE, r.problem))}
                   for i, r in l5.iterrows()}
    # OTIS and GPQA: question text as Epoch's own logs carry it (sample input and choices),
    # identical across every public run (asserted), assembled with the published template.
    for bench in ("otis", "gpqa"):
        per = {}
        for run in runs_by_bench[bench]:
            for qid, q in run["questions"].items():
                key = (q["input_chars"], q["choices_chars"])
                if qid in per:
                    assert per[qid] == key, (bench, qid, per[qid], key, run["log_id"])
                per[qid] = key
        tmpl = OTIS_TEMPLATE if bench == "otis" else None
        res = {}
        for qid, (ic, cc) in per.items():
            if bench == "otis":
                res[qid] = {"question": ic, "prompt": len(tmpl) - len("{prompt}") + ic}
            else:
                fixed = len(gpqa_prompt("", ["", "", "", ""]))
                res[qid] = {"question": ic + cc, "prompt": fixed + ic + cc}
        out[bench] = res
    # Cross-check GPQA question+choice text against OpenAI's public simple-evals CSV.
    chk = {}
    with open(gpqa_csv, newline="") as fh:
        for r in csv.DictReader(fh):
            chk[r["Record ID"]] = len(r["Question"]) + sum(
                len(r[k]) for k in ("Correct Answer", "Incorrect Answer 1",
                                    "Incorrect Answer 2", "Incorrect Answer 3"))
    diffs = {k: out["gpqa"][k]["question"] - chk[k] for k in out["gpqa"] if k in chk}
    out["gpqa_csv_check"] = {"matched_ids": len(diffs), "ids_differing": sum(1 for v in diffs.values() if v),
                             "sum_abs_diff_chars": sum(abs(v) for v in diffs.values())}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    root = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
    ap.add_argument("--cache", required=True)
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--points", default=os.path.join(root, "dataset", "points.csv"))
    ap.add_argument("--scatter", default=os.path.join(root, "agent-work", "sources", "epoch", "scatter_data.csv"))
    ap.add_argument("--math-parquets", default=os.path.join(root, "agent-work", "sources", "minerva", "math-test-*.parquet"))
    ap.add_argument("--gpqa-csv", default=os.path.join(root, "agent-work", "sources", "epoch", "gpqa_diamond.csv"))
    ap.add_argument("--out-perq", default=os.path.join(root, "agent-work", "derived", "task-input", "epoch-qa-perquestion.csv"))
    ap.add_argument("--out-cand", default=os.path.join(root, "agent-work", "candidates", "task-input", "epoch-qa.csv"))
    ap.add_argument("--summary", default=None, help="optional JSON of run-level checks")
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)

    with open(a.points, newline="") as fh:
        rows = [r for r in csv.DictReader(fh)
                if r["source_dataset"] == "Epoch AI benchmarks" and r["task_id"] in TASKS]
    assert len(rows) == 109, len(rows)

    logged = {}
    for r in rows:
        m = LOG_RE.search(r["source_record"])
        if m:
            logged[r["point_id"]] = (m.group(1), m.group(2))

    runs = {}
    for pid, (url, lid) in logged.items():
        path = os.path.join(a.cache, lid + ".json")
        if not os.path.exists(path):
            if not a.fetch:
                raise SystemExit("run %s not cached; pass --fetch" % lid)
            t0 = time.time()
            print("reading %s (%s)" % (lid, pid), flush=True)
            res = measure_run(url, lid)
            tmp = path + ".tmp"
            with open(tmp, "w") as fh:
                json.dump(res, fh)
            os.replace(tmp, path)
            print("  done %s in %.0fs, %.1f MB object" % (lid, time.time() - t0, res["object_bytes"] / 1e6), flush=True)
        with open(path) as fh:
            runs[pid] = json.load(fh)

    by_bench = {"otis": [], "gpqa": []}
    for r in rows:
        if r["point_id"] in runs and TASKS[r["task_id"]] in by_bench:
            by_bench[TASKS[r["task_id"]]].append(runs[r["point_id"]])
    tf = task_file_counts(by_bench, a.math_parquets, a.gpqa_csv)

    perq_rows, cand, summary = [], [], {"gpqa_csv_check": tf["gpqa_csv_check"], "runs": {}}
    for r in rows:
        pid, bench = r["point_id"], TASKS[r["task_id"]]
        if pid in runs:
            run = runs[pid]
            num = den = 0
            allq = []
            variants = 0
            tm = [x for q in run["questions"].values() for x in q["template_match"] if x is not None]
            for qid, q in sorted(run["questions"].items()):
                cs = [c for c, done in q["chars"]]
                done = [c for c, ok in q["chars"] if ok]
                num += sum(done)
                den += len(done)
                variants += int(len(set(cs)) > 1)
                allq.append(sum(cs) / len(cs))
                perq_rows.append({
                    "point_id": pid, "source": "log:" + run["log_id"], "question_id": qid,
                    "samples": q["n_samples"], "completed_samples": q["n_completed"],
                    "system_chars": max(q["system"]), "user_chars_min": min(q["user"]),
                    "user_chars_max": max(q["user"]), "tool_chars": max(q["tool"]),
                    "input_chars_min": min(cs), "input_chars_max": max(cs),
                    "question_chars": q["input_chars"] + q["choices_chars"] if q["input_chars"] is not None else "",
                })
            mean = num / den
            summary["runs"][pid] = {
                "log_id": run["log_id"], "questions": len(run["questions"]), "completed": den,
                "header_completed": run["header_completed_samples"],
                "samples": sum(q["n_samples"] for q in run["questions"].values()),
                "mean_completed": mean, "mean_equal_question": sum(allq) / len(allq),
                "questions_with_epoch_variants": variants, "flags": run["flags"],
                "gpqa_template_rebuild_exact": (sum(1 for x in tm if x), len(tm)) if tm else None,
                "plan": run["plan"],
            }
            cand.append({"point_id": pid, "task_id": r["task_id"], "input_type": "fixed",
                         "input_characters": repr(mean), "input_bits": repr(mean),
                         "input_bits_low": "", "input_bits_high": "", "input_evidence": "exact",
                         "questions_included": "%d completed samples of %d questions" % (den, len(run["questions"])),
                         "source": run["url"]})
        else:
            per = tf[bench]
            mean = sum(v["prompt"] for v in per.values()) / len(per)
            src = {"gpqa": "https://gist.github.com/tadamcz/a61515465e34a3c66f3a78673502bc3f",
                   "math": "https://gist.github.com/tadamcz/e639d7df0663a9c2e15ac7f97275b01b",
                   "otis": "https://gist.github.com/tadamcz/faf4681e154be2e4c8a6579d67aca7d3"}[bench]
            cand.append({"point_id": pid, "task_id": r["task_id"], "input_type": "fixed",
                         "input_characters": repr(mean), "input_bits": repr(mean),
                         "input_bits_low": "", "input_bits_high": "",
                         "input_evidence": "counted_from_task_files",
                         "questions_included": "all %d questions, equal weight" % len(per),
                         "source": src})
    for bench in ("gpqa", "math", "otis"):
        for qid, v in sorted(tf[bench].items()):
            perq_rows.append({"point_id": "", "source": "task_files:" + bench, "question_id": qid,
                              "samples": "", "completed_samples": "", "system_chars": 0,
                              "user_chars_min": v["prompt"], "user_chars_max": v["prompt"],
                              "tool_chars": 0, "input_chars_min": v["prompt"],
                              "input_chars_max": v["prompt"], "question_chars": v["question"]})
        summary["task_files_" + bench] = {"questions": len(tf[bench]),
                                          "mean_prompt": sum(v["prompt"] for v in tf[bench].values()) / len(tf[bench]),
                                          "mean_question": sum(v["question"] for v in tf[bench].values()) / len(tf[bench])}

    for path, data, cols in ((a.out_perq, perq_rows, list(perq_rows[0])),
                             (a.out_cand, cand, list(cand[0]))):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\r\n")
            w.writeheader()
            w.writerows(data)
    print(json.dumps(summary, indent=1, default=str) if a.summary is None else "")
    if a.summary:
        with open(a.summary, "w") as fh:
            json.dump(summary, fh, indent=1, default=str)


if __name__ == "__main__":
    main()
