#!/usr/bin/env python3
"""Input size, in characters and bits, of the Terminal-Bench 4.0 per-task rows of points.csv.

Dependencies: Python 3.9+ standard library and the Harbor CLI (`harbor`), logged in. Only
`harbor trial download <trial_id> --trajectory -o <dir>` is called.

    python3 -I -B dataset/research/task-input/tb4_input.py read  --harbor PATH --scratch DIR [--keep]
    python3 -I -B dataset/research/task-input/tb4_input.py build

`read` takes every trial a Terminal-Bench 4.0 per-task row averages (the row's run on the
row's task, trials with token records, exactly as research/terminal-bench-4/build_rows.py
builds the row's tokens), downloads its ATIF trajectory into DIR/<trial_id>/ unless one is
already there, counts it, and appends one line to
agent-work/derived/task-input/tb4-pertrial.csv. It resumes from that file. At most 4
downloads run at once; a failed download is retried after 15, 60 and 240 s. Without
--keep the trajectory is deleted after counting.

`build` averages the per-trial counts onto each row and writes
agent-work/candidates/task-input/terminal-bench-4.csv. It never writes to the dataset CSVs.

Extraction is the Terminal-Bench-Science one, imported from tbscience_input.py so the two
benchmarks are counted identically (see research/task-input/terminal-bench-science.md):
user and system steps exact; Claude Code tool results from
`extra.tool_result_metadata.raw_tool_result.content`; Codex results as the summed `text` of
their `input_text` parts; Grok Build and mini-swe-agent results as given; the harness
prompt not in the trajectory estimated as first_call_prompt_tokens x 4.37 minus the user
and system characters before that call, floored at zero. mini-swe-agent's `content` is the
JSON observation its template renders, so it is taken as given.

The counting rules of COLUMNS.md (`input_bits`), applied inside tbscience_input.py and so identically here:
sub-agents' tool results (`is_sidechain` steps) count, while their prompts, reports and
inter-agent messages do not; compaction summaries do not count and their size is recorded;
images in tool results count at 24 bits per pixel of the size the receiving model is given
under its provider's documented handling (Anthropic's high-resolution tier for the recent
Claude models, OpenAI's `detail: high` for GPT-5.6), dimensions from the image header, with
the decoded size kept as image_sensor_bits. Images sent to a model whose handling is not
documented (GLM-5.3) are recorded and left out.

Added here: attachments sent as a user message (Claude Code's Read of a PDF arrives as a user
message holding a JSON `document` block) are not characters. They are blanked before counting
and recorded by count, media type, base64 size, and, for PDFs, page count and the characters
of text pypdf extracts. None of that is counted.

Candidates: input_characters = text characters (exact plus the harness estimate);
input_bits = input_characters + image bits; input_bits_low = exact text + image bits;
input_bits_high blank; input_evidence = bounded; sensor_bits = the image part at decoded size.
"""

import argparse
import base64
import collections
import concurrent.futures
import csv
import json
import shutil
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "dataset" / "research" / "terminal-bench-4"))
import tbscience_input as tbs  # noqa: E402
from build_rows import RUNS  # noqa: E402

TRIALS = REPO / "agent-work" / "sources" / "terminal-bench-4" / "tb40-hub-trials.csv"
POINTS = REPO / "dataset" / "points.csv"
PERTRIAL = REPO / "agent-work" / "derived" / "task-input" / "tb4-pertrial.csv"
OUT = REPO / "agent-work" / "candidates" / "task-input" / "terminal-bench-4.csv"
NOTE = "research/task-input/terminal-bench-4.md"
ROWS_NOTE = "research/terminal-bench-4/terminal-bench-4.md#compute"
SOURCE_DATASET = "Terminal-Bench 4.0 official leaderboard"
BITS_PER_CHAR = 1
MAX_WORKERS = 4
BACKOFF_S = (15, 60, 240)

EXTRA_COLS = ["run", "attachment_user_parts", "attachment_user_b64_chars", "attachment_types",
              "attachment_pdf_pages", "attachment_pdf_text_chars", "n_subagent_calls",
              "subagent_reads_unobserved"]
COLS = ["trial_id", "run"] + [c for c in tbs.PERTRIAL_COLS if c not in ("trial_id",)] + \
       [c for c in EXTRA_COLS if c != "run"]
# drop the TB-Science entry fields that this hub file does not carry
COLS = [c for c in COLS if c not in ("entry_model", "agent_name", "agent_version", "job_id")]


def pdf_facts(b64):
    """(pages, extracted text characters) of a base64 PDF, or (0, 0) if unreadable. Uses pypdf
    when installed; recorded only, never counted."""
    try:
        import io
        import pypdf
        r = pypdf.PdfReader(io.BytesIO(base64.b64decode(b64)))
        return len(r.pages), sum(len(pg.extract_text() or "") for pg in r.pages)
    except Exception:  # noqa: BLE001 - a fact we record, not one we depend on
        return 0, 0


def blank_attachments(d):
    """Blank user/system messages that are attachment blocks, not text; return what was there.
    Claude Code's Read of a PDF arrives as a user message holding a JSON `document` block."""
    n, b64, pages, ptext, types = 0, 0, 0, 0, collections.Counter()
    for s in d["steps"]:
        if s.get("source") not in ("user", "system"):
            continue
        m = s.get("message")
        obj = None
        if isinstance(m, (list, dict)):
            obj = m
        elif isinstance(m, str) and m.startswith('{"type": "') and m.endswith("}"):
            try:
                obj = json.loads(m)
            except ValueError:
                obj = None
        if obj is None:
            continue
        parts = obj if isinstance(obj, list) else [obj]
        if not all(isinstance(p, dict) and p.get("type") in ("document", "image") for p in parts):
            continue
        for p in parts:
            src = p.get("source") or {}
            data = src.get("data") or ""
            n += 1
            b64 += len(data)
            mt = src.get("media_type") or p.get("type")
            types[mt] += 1
            if mt == "application/pdf":
                pg, tx = pdf_facts(data)
                pages += pg
                ptext += tx
        s["message"] = ""
    return n, b64, pages, ptext, " ".join("%s:%d" % kv for kv in sorted(types.items()))


def count(path):
    """tbscience_input.count_trajectory on the trajectory with attachment blocks blanked.
    Its exact_chars already include sub-agents' tool results, and its image columns apply
    the documented resize rules (image_rule, claude_resized, gpt56_resized)."""
    d, red_v, red_s = tbs.load_trajectory(path)
    att_n, att_b64, pages, ptext, att_types = blank_attachments(d)
    out = tbs.count_trajectory(d, red_v, red_s)
    calls = [tc for s in d["steps"] for tc in (s.get("tool_calls") or [])
             if tc.get("function_name") in tbs.SUBAGENT_TOOLS]
    out.update(attachment_user_parts=att_n, attachment_user_b64_chars=att_b64,
               attachment_types=att_types, attachment_pdf_pages=pages,
               attachment_pdf_text_chars=ptext, n_subagent_calls=len(calls),
               subagent_reads_unobserved=int(bool(calls) and not out["sidechain_result_chars"]))
    return out


def wanted_trials():
    """point_id -> (point row, [hub trial records]) for the per-task rows."""
    hub = list(csv.DictReader(open(TRIALS, newline="", encoding="utf-8")))
    cells = collections.defaultdict(list)
    for t in hub:
        cells[(t["run"], t["task"].split("/")[-1])].append(t)
    short = {m["short"]: run for run, m in RUNS.items()}
    per_row = {}
    for r in csv.DictReader(open(POINTS, newline="", encoding="utf-8")):
        if r["source_dataset"] != SOURCE_DATASET or r["point_id"].startswith("agen-tb40-aa-"):
            continue
        slug, sh = r["point_id"][len("agen-tb40-"):].rsplit("-", 1)
        tok = [t for t in cells[(short[sh], slug)] if t["input_tokens"] not in ("", "None")]
        per_row[r["point_id"]] = (r, tok)
    return per_row


def get(harbor, scratch, tid):
    d = Path(scratch) / tid
    found = list(d.glob("*/trajectory.json"))
    if len(found) == 1:
        return d, found[0]
    err = ["no trajectory"]
    for attempt in range(len(BACKOFF_S) + 1):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        p = subprocess.run([harbor, "trial", "download", tid, "--trajectory", "-o", str(d)],
                           capture_output=True, text=True, timeout=900)
        found = list(d.glob("*/trajectory.json"))
        if p.returncode == 0 and len(found) == 1:
            return d, found[0]
        err = (p.stderr or p.stdout or "").strip().splitlines()[-1:] or ["no trajectory"]
        if attempt < len(BACKOFF_S):
            print("  retry %s in %ds: %s" % (tid, BACKOFF_S[attempt], err[0][:200]), flush=True)
            time.sleep(BACKOFF_S[attempt])
    raise RuntimeError("download failed for %s: %s" % (tid, err[0][:300]))


def read(harbor, scratch, workers, keep):
    workers = min(workers, MAX_WORKERS)
    per_row = wanted_trials()
    todo = {t["trial_id"]: t for _, ts in per_row.values() for t in ts}
    done = set()
    if PERTRIAL.exists():
        done = {r["trial_id"] for r in csv.DictReader(open(PERTRIAL, newline=""))}
    ids = sorted(k for k in todo if k not in done)
    print("%d trials wanted, %d already counted, %d to do" % (len(todo), len(done), len(ids)), flush=True)
    PERTRIAL.parent.mkdir(parents=True, exist_ok=True)
    new = not PERTRIAL.exists()
    lock = threading.Lock()
    fh = open(PERTRIAL, "a", newline="")
    w = csv.DictWriter(fh, COLS, lineterminator="\r\n")
    if new:
        w.writeheader()
        fh.flush()
    t0, n, failed = time.time(), [0], []

    def one(tid):
        h = todo[tid]
        d, path = get(harbor, scratch, tid)
        try:
            rec = count(path)
        finally:
            if not keep:
                shutil.rmtree(d, ignore_errors=True)
        rec.update(trial_id=tid, run=h["run"], task=h["task"].split("/")[-1],
                   hub_input_tokens=h["input_tokens"])
        with lock:
            w.writerow({k: rec.get(k, "") for k in COLS})
            fh.flush()
            n[0] += 1
            el = time.time() - t0
            print("[%d/%d] %s %s %s bits=%s (%.0fs, %.2f s/trial)"
                  % (n[0], len(ids), h["run"][11:], rec["task"], tid[:8],
                     rec["input_bits"], el, el / n[0]), flush=True)

    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(one, t): t for t in ids}
        for f in concurrent.futures.as_completed(futs):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001 - report and continue
                failed.append(futs[f])
                print("FAILED %s: %s" % (futs[f], e), flush=True)
    fh.close()
    print("done: %d counted, %d failed %s" % (n[0], len(failed), " ".join(failed)), flush=True)


def build():
    per_row = wanted_trials()
    counts = {r["trial_id"]: r for r in csv.DictReader(open(PERTRIAL, newline=""))}
    out = []
    for pid in sorted(per_row):
        r, ts = per_row[pid]
        ids = [t["trial_id"] for t in ts]
        rec = {"point_id": pid, "task_id": r["task_id"], "input_type": "variable",
               "input_characters": "", "input_bits": "", "input_bits_low": "",
               "input_bits_high": "", "input_evidence": "", "sensor_bits": "", "trials_included": "",
               "source": "%s; %s" % (NOTE, ROWS_NOTE)}
        if all(i in counts for i in ids):
            cs = [counts[i] for i in ids]
            chars = statistics.fmean(float(c["input_characters"]) for c in cs)
            bits = statistics.fmean(float(c["input_bits"]) for c in cs)
            low = statistics.fmean(float(c["input_bits_low"]) for c in cs)
            # Image part only, at the decoded size, for the images counted in input_bits
            sensor = statistics.fmean(float(c["image_sensor_bits"]) for c in cs)
            rec.update(input_characters=round(chars), input_bits=round(bits),
                       input_bits_low=round(low), input_evidence="bounded",
                       sensor_bits=round(sensor) if sensor else "", trials_included=len(ids))
        out.append(rec)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(out[0]), lineterminator="\r\n")
        w.writeheader()
        w.writerows(out)
    print("wrote %s: %d rows, %d filled" % (OUT, len(out), sum(1 for o in out if o["input_bits"])))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    rd = sub.add_parser("read")
    rd.add_argument("--harbor", required=True)
    rd.add_argument("--scratch", required=True)
    rd.add_argument("--workers", type=int, default=4)
    rd.add_argument("--keep", action="store_true")
    sub.add_parser("build")
    a = ap.parse_args()
    if a.cmd == "read":
        read(a.harbor, a.scratch, a.workers, a.keep)
    else:
        build()


if __name__ == "__main__":
    sys.exit(main())
