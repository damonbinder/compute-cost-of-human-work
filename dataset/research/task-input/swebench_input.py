#!/usr/bin/env python3
"""Input size, in characters and bits, of the Epoch AI SWE-bench Verified rows of points.csv.

Dependencies: Python 3.9+ standard library, `zstandard`, and `curl` on PATH. Network access
to Epoch's public S3 bucket is required for the read step.

    python3 -B dataset/research/task-input/swebench_input.py read  [--runs RUN ...] [--workers 4]
    python3 -B dataset/research/task-input/swebench_input.py build

`read` range-reads each issue's sample member (`samples/<instance_id>_epoch_1.json`) out of
each run's remote Inspect `.eval` log, in memory, and appends one line of character counts per
issue to agent-work/derived/task-input/swebench-perissue.csv. It resumes: issues already in
that file are skipped. Nothing else is written; no log or sample is saved.

Most of a sample member is the event record, which comes after `messages` in the JSON. The
reader therefore decompresses the member as a stream, fetching compressed bytes in growing
chunks, and stops as soon as the top-level `messages` value has been parsed. When a message's
content is an Inspect `attachment://` reference, the whole member is read so the reference
can be resolved from the sample's `attachments` table.

`build` averages the per-issue counts onto each dataset row, using the same issues and the
same statistic as the row's `tokens` (every instance in the row's difficulty bin, divided by
the completed evaluations in that bin; see research/epoch-swebench-bins.md#denominator), and
writes agent-work/candidates/task-input/swebench.csv. It never writes to the dataset CSVs.

What counts (one bit per character):
  - every system message,
  - every user message (the issue and the harness's own follow-up messages),
  - every tool-result message (its text parts; a tool error's text is already in the
    content where checked, so the `error` field is recorded separately, as
    `tool_error_chars`; where the content is empty, the error text is what the model was
    sent as the result, and it is counted, and also kept as `tool_error_only_chars`),
  - not assistant messages (text, reasoning, tool-call arguments), and not tool definitions.
Anything else met (images and other non-text parts, unresolved attachment references) is
counted in its own column and left out of `input_characters`.
"""

import argparse
import collections
import concurrent.futures
import csv
import json
import os
import random
import struct
import subprocess
import sys
import threading
import time
import zlib
from pathlib import Path

import zstandard

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "dataset" / "research" / "epoch-swebench-bins"))
from fetch_log_members import central_directory, content_length  # noqa: E402

SRC = REPO / "agent-work" / "sources" / "epoch-swebench-bins"
RUN_LINKS = SRC / "epoch-swebench-run-links.csv"
PERINSTANCE = SRC / "epoch-swebench-perinstance.csv"
POINTS = REPO / "dataset" / "points.csv"
PERISSUE = REPO / "agent-work" / "derived" / "task-input" / "swebench-perissue.csv"
OUT = REPO / "agent-work" / "candidates" / "task-input" / "swebench.csv"
NOTE = "research/task-input/swebench.md"
BINS_NOTE = "research/epoch-swebench-bins.md"

BITS_PER_CHAR = 1
UA = "task-input-count/1.0"
# Text the Claude Code and Codex CLIs put in a user message when they compact a transcript
COMPACTION_MARKERS = ("continued from a previous conversation",
                      "Another language model started to solve this problem")
# Runs whose message list is not the whole of what the model read; their rows stay blank
HELD_RUNS = {
    "agen-epoch-swebench-opus46cc":
        "Claude Code launched Task sub-agents (302 calls in 273 of 484 issues); each "
        "sub-agent's own prompt and tool output are not in the sample's message list, "
        "only the result it returned.",
}
TASK_PREFIX = "resolve-a-swe-bench-verified-issue-"
SUFFIX_TO_BIN = {"lt15m": "<15 min fix", "15m1h": "15 min - 1 hour",
                 "1h4h": "1-4 hours", "gt4h": ">4 hours"}

PERISSUE_COLS = [
    "run", "instance_id", "bin",
    "system_chars", "user_chars", "tool_chars", "input_characters",
    "issue_chars", "tool_error_chars", "tool_error_only_chars", "compaction_markers",
    "n_messages", "n_system", "n_user", "n_assistant", "n_tool",
    "summary_message_count",
    "other_part_types", "other_part_chars",
    "attachment_refs", "attachment_chars_resolved",
    "member_csize", "compressed_bytes_read", "full_member_read",
]


# ---------------------------------------------------------------- network

class FetchError(Exception):
    pass


def curl_range(url, start, end):
    cmd = ["curl", "-sS", "--fail", "--max-time", "600", "-A", UA,
           "-H", "Range: bytes=%d-%d" % (start, end), url, "--output", "-"]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        raise FetchError(res.stderr.decode()[:300])
    if len(res.stdout) != end - start + 1:
        raise FetchError("short read %d of %d" % (len(res.stdout), end - start + 1))
    return res.stdout


def with_retries(fn, *args, tries=6):
    for k in range(tries):
        try:
            return fn(*args)
        except (FetchError, SystemExit) as exc:  # fetch_log_members raises SystemExit
            if k == tries - 1:
                raise FetchError("gave up after %d tries: %s" % (tries, exc))
            time.sleep(min(60, 2 ** k) + random.random())


# ---------------------------------------------------------------- partial member read

class Truncated(Exception):
    pass


def _skip_ws(s, i):
    while i < len(s) and s[i] in " \t\r\n":
        i += 1
    return i


def top_level_value(text, key):
    """Parse the top-level JSON object in `text` key by key until `key`; return its value.
    Raises Truncated if `text` ends before that value is complete."""
    dec = json.JSONDecoder()
    i = _skip_ws(text, 0)
    if i >= len(text):
        raise Truncated
    if text[i] != "{":
        raise ValueError("member is not a JSON object")
    i += 1
    while True:
        i = _skip_ws(text, i)
        if i >= len(text):
            raise Truncated
        if text[i] == "}":
            raise KeyError(key)
        try:
            k, i = dec.raw_decode(text, i)
            i = _skip_ws(text, i)
            if i >= len(text):
                raise Truncated
            assert text[i] == ":"
            i = _skip_ws(text, i + 1)
            v, i = dec.raw_decode(text, i)
        except json.JSONDecodeError:
            raise Truncated
        if k == key:
            return v
        i = _skip_ws(text, i)
        if i >= len(text):
            raise Truncated
        if text[i] == ",":
            i += 1


def read_member_prefix(url, entry, key, full=False):
    """Stream-decompress a ZIP member until top-level `key` parses (or the whole member if
    `full`). Returns (parsed whole document or {key: value}, compressed bytes read)."""
    head = with_retries(curl_range, url, entry["offset"], entry["offset"] + 29)
    if head[:4] != b"PK\x03\x04":
        raise FetchError("bad local file header")
    n, m = struct.unpack("<HH", head[26:30])
    start = entry["offset"] + 30 + n + m
    end = start + entry["csize"] - 1
    if entry["method"] == 93:
        dobj = zstandard.ZstdDecompressor().decompressobj()
    elif entry["method"] == 8:
        dobj = zlib.decompressobj(-zlib.MAX_WBITS)
    elif entry["method"] == 0:
        dobj = None
    else:
        raise FetchError("unsupported compression method %d" % entry["method"])
    raw_text = bytearray()
    pos, chunk, read = start, 1 << 16, 30
    if full:
        chunk = entry["csize"]
    while pos <= end:
        stop = min(end, pos + chunk - 1)
        data = with_retries(curl_range, url, pos, stop)
        read += len(data)
        pos = stop + 1
        raw_text += dobj.decompress(data) if dobj else data
        chunk *= 2
        if full and pos <= end:
            continue
        text = raw_text.decode("utf-8", "ignore") if pos <= end else raw_text.decode("utf-8")
        if full or pos > end:
            doc = json.loads(text)
            if entry["usize"] and len(raw_text) != entry["usize"]:
                raise FetchError("inflated size %d != %d" % (len(raw_text), entry["usize"]))
            return doc, read
        try:
            return {key: top_level_value(text, key)}, read
        except Truncated:
            continue
    raise FetchError("member ended before %s parsed" % key)


# ---------------------------------------------------------------- counting

def part_text(p):
    return p.get("text") or ""


def input_of(c):
    """Counted input: system, user and tool-result text, plus the error text of tool results
    whose content is empty (what the model was sent in their place)."""
    return (int(c["system_chars"]) + int(c["user_chars"]) + int(c["tool_chars"])
            + int(c["tool_error_only_chars"]))


def count_sample(messages, attachments=None):
    c = collections.Counter()
    other_types = collections.Counter()
    refs = 0
    ref_chars = 0

    def text_of(content):
        nonlocal refs, ref_chars
        if content is None:
            return 0
        if isinstance(content, str):
            parts = [{"type": "text", "text": content}]
        else:
            parts = content
        total = 0
        for p in parts:
            if p.get("type") == "text":
                t = part_text(p)
                if t.startswith("attachment://"):
                    refs += 1
                    if attachments is not None and t[len("attachment://"):] in attachments:
                        ref_chars += len(attachments[t[len("attachment://"):]])
                    continue
                total += len(t)
            else:
                other_types[p.get("type")] += 1
                c["other_part_chars"] += len(json.dumps(p, ensure_ascii=False))
        return total

    first_user = None
    for msg in messages:
        role = msg.get("role")
        c["n_" + role] += 1
        if role == "assistant":
            continue
        chars = text_of(msg.get("content"))
        if role == "system":
            c["system_chars"] += chars
        elif role == "user":
            c["user_chars"] += chars
            body = msg.get("content")
            body = body if isinstance(body, str) else " ".join(part_text(p) for p in body or [])
            if first_user is None and body.startswith("Please solve this issue"):
                first_user = chars
            if any(mk in body for mk in COMPACTION_MARKERS):
                c["compaction_markers"] += 1
        elif role == "tool":
            c["tool_chars"] += chars
            err = msg.get("error")
            if err:
                c["tool_error_chars"] += len(err.get("message") or "")
                if chars == 0:
                    c["tool_error_only_chars"] += len(err.get("message") or "")
        else:
            raise ValueError("unknown role %r" % role)
    c["issue_chars"] = first_user or 0
    c["input_characters"] = input_of(c)
    c["n_messages"] = len(messages)
    c["attachment_refs"] = refs
    c["attachment_chars_resolved"] = ref_chars
    return c, other_types


def count_member(url, entry):
    doc, read = read_member_prefix(url, entry, "messages")
    full = False
    c, other = count_sample(doc["messages"])
    if c["attachment_refs"]:
        doc, read2 = read_member_prefix(url, entry, "messages", full=True)
        read += read2
        full = True
        c, other = count_sample(doc["messages"], doc.get("attachments") or {})
    return c, other, read, full


# ---------------------------------------------------------------- read step

def load_perinstance():
    out = collections.defaultdict(dict)
    with open(PERINSTANCE, newline="") as fh:
        for r in csv.DictReader(fh):
            out[r["run"]][r["instance_id"]] = r
    return out


def done_keys():
    if not PERISSUE.exists():
        return set()
    with open(PERISSUE, newline="") as fh:
        return {(r["run"], r["instance_id"]) for r in csv.DictReader(fh)}


def read_runs(runs, workers):
    links = {r["run"]: r for r in csv.DictReader(open(RUN_LINKS, newline=""))}
    per = load_perinstance()
    PERISSUE.parent.mkdir(parents=True, exist_ok=True)
    new_file = not PERISSUE.exists()
    fh = open(PERISSUE, "a", newline="")
    w = csv.DictWriter(fh, PERISSUE_COLS)
    if new_file:
        w.writeheader()
        fh.flush()
    lock = threading.Lock()
    done = done_keys()
    for run in runs:
        url = links[run]["log_url"]
        size = with_retries(content_length, url)
        entries, _ = with_retries(central_directory, url, size)
        todo = [iid for iid in sorted(per[run]) if (run, iid) not in done]
        print("%s: %.2f GB log, %d members, %d issues to read"
              % (run, size / 1e9, len(entries), len(todo)), flush=True)
        names = [n for n in entries if n.startswith("samples/")]
        for iid in per[run]:
            if "samples/%s_epoch_1.json" % iid not in entries:
                raise SystemExit("%s: no member for %s" % (run, iid))
        extra = [n for n in names if not any(n == "samples/%s_epoch_1.json" % i for i in per[run])]
        if extra:
            print("  extra sample members (not counted): %s" % extra[:10], flush=True)
        t0, nbytes, k = time.time(), 0, 0

        def job(iid):
            e = entries["samples/%s_epoch_1.json" % iid]
            c, other, read, full = count_member(url, e)
            row = {col: c.get(col, 0) for col in PERISSUE_COLS}
            row.update(run=run, instance_id=iid, bin=per[run][iid]["difficulty"],
                       summary_message_count=per[run][iid]["message_count"],
                       other_part_types=";".join("%s:%d" % kv for kv in sorted(other.items())),
                       member_csize=e["csize"], compressed_bytes_read=read,
                       full_member_read=int(full))
            return row

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for row in ex.map(job, todo):
                with lock:
                    w.writerow(row)
                    fh.flush()
                k += 1
                nbytes += row["compressed_bytes_read"]
                if k % 25 == 0 or k == len(todo):
                    dt = time.time() - t0
                    print("  %s %d/%d  %.1f MB read  %.1f s  (%.2f issues/s)"
                          % (run, k, len(todo), nbytes / 1e6, dt, k / dt), flush=True)
    fh.close()


# ---------------------------------------------------------------- build step

def build():
    per = load_perinstance()
    counts = collections.defaultdict(dict)
    with open(PERISSUE, newline="") as fh:
        perissue = list(csv.DictReader(fh))
    for r in perissue:
        r["input_characters"] = str(input_of(r))
        counts[r["run"]][r["instance_id"]] = r
    with open(PERISSUE, "w", newline="") as fh:  # keep the file on the current definition
        w = csv.DictWriter(fh, PERISSUE_COLS)
        w.writeheader()
        w.writerows(perissue)
    with open(POINTS, newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["task_id"].startswith(TASK_PREFIX)]
    out, table = [], []
    for r in rows:
        run, suffix = r["point_id"].rsplit("-", 1)
        b = SUFFIX_TO_BIN[suffix]
        assert r["compute_statistic"] == "total_per_completed_sample", r["point_id"]
        issues = [iid for iid, p in per[run].items() if p["difficulty"] == b]
        scored = sum(int(per[run][iid]["scored"]) for iid in issues)
        # The row's own tokens, rebuilt from the same issues and statistic, as a check
        tok = sum(float(per[run][i]["counted_tokens"]) + float(per[run][i]["allowance_tokens"])
                  for i in issues) / scored
        assert abs(tok / float(r["tokens"]) - 1) < 1e-9, (r["point_id"], tok, r["tokens"])
        have = [i for i in issues if i in counts[run]]
        rec = {"point_id": r["point_id"], "task_id": r["task_id"], "input_type": "variable",
               "input_characters": "", "input_bits": "", "input_bits_low": "",
               "input_bits_high": "", "input_evidence": "", "issues_included": "",
               "source": "%s; %s#denominator" % (NOTE, BINS_NOTE)}
        if len(have) != len(issues):
            print("%s: %d of %d issues read; left blank" % (r["point_id"], len(have), len(issues)))
        else:
            mean = lambda col: sum(int(counts[run][i][col]) for i in issues) / scored
            chars = mean("input_characters")
            table.append((r["point_id"], len(issues), scored, mean("system_chars"),
                          mean("user_chars"), mean("tool_chars"), chars,
                          mean("tool_error_only_chars"), run in HELD_RUNS))
            if run in HELD_RUNS:
                print("%s: held blank: %s" % (r["point_id"], HELD_RUNS[run]))
            else:
                rec.update(input_characters=repr(chars), input_bits=repr(chars * BITS_PER_CHAR),
                           input_evidence="exact", issues_included=len(issues))
        out.append(rec)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(out[0]))
        w.writeheader()
        w.writerows(out)
    filled = sum(1 for o in out if o["input_characters"])
    print("wrote %s: %d rows, %d filled" % (OUT, len(out), filled))
    # Per-row table for the derivation note: means per completed evaluation, in characters
    print("\n| Point | Issues | Completed | System | User | Tool | Input characters "
          "| Of which tool-error text |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for p, n, sc, s, u, t, c, e, held in sorted(table):
        print("| %s | %d | %d | %.0f | %.0f | %.0f | %.0f | %.0f |" % (p, n, sc, s, u, t, c, e))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    rd = sub.add_parser("read")
    rd.add_argument("--runs", nargs="*")
    rd.add_argument("--workers", type=int, default=4)
    sub.add_parser("build")
    args = ap.parse_args()
    if args.cmd == "read":
        if args.workers > 4:
            raise SystemExit("at most 4 concurrent requests")
        runs = args.runs or sorted({r["run"] for r in csv.DictReader(open(RUN_LINKS, newline=""))})
        read_runs(runs, args.workers)
    else:
        build()


if __name__ == "__main__":
    main()
