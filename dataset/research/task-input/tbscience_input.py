#!/usr/bin/env python3
"""Input size, in characters and bits, of the Terminal-Bench-Science 0.1 rows of points.csv.

Dependencies: Python 3.9+ standard library and the Harbor CLI (`harbor`), logged in. Only
`harbor trial download <trial_id> --trajectory -o <dir>` is called.

    python3 -I -B dataset/research/task-input/tbscience_input.py read  --harbor PATH --scratch DIR [--workers 3]
    python3 -I -B dataset/research/task-input/tbscience_input.py build

`read` takes every trial that a Terminal-Bench-Science row of points.csv averages (the
resolved trials its `source_record` lists), downloads that trial's ATIF trajectory into
DIR/<trial_id>/, counts it, appends one line to
agent-work/derived/task-input/tbscience-pertrial.csv, and deletes the trajectory. It resumes:
trials already in that file are skipped. At most 3 downloads run at once, and a failed
download is retried after 15, 60 and 240 s.

`build` averages the per-trial counts onto each row over the same trials as the row's
`tokens`, and writes agent-work/candidates/task-input/terminal-bench-science.csv. It never
writes to the dataset CSVs.

What counts (one bit per character), per trial:
  - every `user` and `system` step's message (the task instruction, and whatever system
    prompt or context messages the harness wrote into the trajectory), exact;
  - every tool result, exact, as the text the model received:
      claude-code: `extra.tool_result_metadata.raw_tool_result.content`, the tool_result
        block Claude Code sent. Harbor's `content` field is NOT that text: it strips
        leading whitespace and appends `\\n\\n[stdout]\\n<stdout again>`,
        `\\n\\n[error] tool reported failure` and `\\n[metadata] {...}` blocks, and for a
        file read the metadata block repeats the whole file. Where the raw block is absent
        the text before the first of those markers is used, and the result is counted in
        `n_tool_results_fallback`.
      codex: `content` is the repr of a list of `input_text` parts; their `text` is summed.
      grok-build: `content` as given.
  - not agent messages, reasoning, or tool-call arguments (their totals are recorded);
  - the harness's system prompt and tool definitions where they are not in the trajectory:
    estimated as first_call_prompt_tokens x 4.37 characters minus the characters of the
    user and system steps before the first model call, floored at zero.
  - sub-agents' tool results (steps marked `is_sidechain`), extracted the same way: what a
    sub-agent read from outside counts (ruling of 2026-11-25);
  - images in tool results, at the size the receiving model is given under its provider's
    documented handling, at 24 bits per pixel, with dimensions decoded from the image
    header (`image_bits`); the decoded size itself is kept as `image_sensor_bits`. Images
    sent to a model whose handling is not documented are left out and recorded in
    `images_uncounted` and `image_uncounted_sensor_bits`.
Recorded separately and left out of every count: results of sub-agent tools (Task, Agent,
spawn_agent, wait_agent and the like, i.e. sub-agents' reports), messages a sub-agent sent
the main agent, the prompts the main agent wrote for sub-agents, Claude Code's compaction
summaries, other non-text parts, and tool calls with no result. Compaction that
leaves no message (Codex) is detected as a main-agent call whose prompt falls below 60% of
the previous call's, in `prompt_token_drops`.
"""

import argparse
import ast
import base64
import binascii
import collections
import concurrent.futures
import csv
import json
import math
import re
import shutil
import statistics
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SRC = REPO / "agent-work" / "sources" / "terminal-bench-science"
TRIALS = SRC / "tbscience-hub-trials.csv"
POINTS = REPO / "dataset" / "points.csv"
PERTRIAL = REPO / "agent-work" / "derived" / "task-input" / "tbscience-pertrial.csv"
OUT = REPO / "agent-work" / "candidates" / "task-input" / "terminal-bench-science.csv"
NOTE = "research/task-input/terminal-bench-science.md"
ROWS_NOTE = "research/terminal-bench-science/terminal-bench-science.md#compute"
SOURCE_DATASET = "Terminal-Bench-Science 0.1 official leaderboard"

BITS_PER_CHAR = 1
CHARS_PER_TOKEN = 4.37   # measured on another harness's logged prompts; a stated conversion
MAX_WORKERS = 3
BACKOFF_S = (15, 60, 240)

SUBAGENT_TOOLS = {"Task", "Agent", "spawn_agent", "followup_task", "send_message",
                  "wait_agent", "interrupt_agent", "list_agents", "spawn_subagent",
                  "wait_subagent", "subagent"}
# Opening text of the user message Claude Code writes when it compacts the transcript
COMPACTION_MARKERS = ("This session is being continued from a previous conversation",)
# Opening text of a message a Claude Code sub-agent sends to the main agent
AGENT_MESSAGE = "<agent-message from="
BARE_REDACTED = re.compile(r"(?<=: )\[REDACTED\](?=\s*[,}\]])")
HARBOR_MARKERS = re.compile(r"\n\n\[stdout\]\n|\n\n\[stderr\]\n|\n\n\[error\] |\n\n\[metadata\] |\n\[metadata\] ")

PERTRIAL_COLS = [
    "trial_id", "entry_model", "agent_name", "agent_version", "task", "job_id",
    "traj_agent", "traj_agent_version", "traj_model",
    "n_steps", "n_agent_steps", "n_user_steps", "n_system_steps",
    "precall_user_chars", "precall_system_chars", "later_user_chars", "later_system_chars",
    "instruction_chars",
    "tool_result_chars", "n_tool_results", "n_tool_results_fallback", "harbor_added_chars",
    "exact_chars",
    "first_call_prompt_tokens", "harness_est_chars", "input_characters",
    "subagent_result_chars", "n_subagent_results", "subagent_message_chars",
    "sidechain_steps", "sidechain_user_chars", "sidechain_result_chars",
    "compaction_summary_chars",
    "image_parts", "image_bits", "image_sensor_bits", "images_uncounted",
    "image_uncounted_sensor_bits", "image_decode_failures", "image_rules",
    "input_bits_low", "input_bits",
    "other_part_chars", "unparsed_results",
    "tool_calls_without_result", "compaction_markers", "prompt_token_drops",
    "post_drop_excess_tokens",
    "agent_message_chars", "reasoning_chars", "tool_arg_chars",
    "traj_total_prompt_tokens", "hub_input_tokens", "redacted_values", "redacted_strings",
    "tool_names",
]


def text_of_cc(r):
    """(text, images, other_chars, fallback, harbor_added) for a Claude Code result."""
    content = r.get("content") or ""
    raw = ((r.get("extra") or {}).get("tool_result_metadata") or {}).get("raw_tool_result")
    if isinstance(raw, dict) and "content" in raw:
        rc = raw["content"]
        if isinstance(rc, str):
            return rc, [], 0, 0, len(content) - len(rc)
        if isinstance(rc, list):
            txt, imgs, oc = [], [], 0
            for part in rc:
                if not isinstance(part, dict):
                    oc += len(str(part))
                elif part.get("type") == "text":
                    txt.append(part.get("text") or "")
                elif part.get("type") == "image":
                    imgs.append(part)
                else:
                    oc += len(json.dumps(part))
            t = "".join(txt)
            return t, imgs, oc, 0, len(content) - len(t)
        if rc is None:
            return "", [], 0, 0, len(content)
    m = HARBOR_MARKERS.search(content)
    t = content[:m.start()] if m else content
    return t, [], 0, 1, len(content) - len(t)


def text_of_codex(r):
    """(text, images, other_chars, unparsed) for a Codex result."""
    content = r.get("content") or ""
    if not content.startswith("[{"):
        return content, [], 0, 0
    try:
        parts = ast.literal_eval(content)
    except (ValueError, SyntaxError, MemoryError, RecursionError):
        return content, [], 0, 1
    txt, imgs, oc = [], [], 0
    for part in parts:
        if not isinstance(part, dict):
            oc += len(str(part))
        elif part.get("type") in ("input_text", "output_text", "text"):
            txt.append(part.get("text") or "")
        elif "image" in str(part.get("type")):
            imgs.append(part)
        else:
            oc += len(str(part))
    return "".join(txt), imgs, oc, 0


BITS_PER_PIXEL = 24


def image_dims(b):
    """(width, height) from a PNG, JPEG, GIF or WebP header, or None."""
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", b[6:10])
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        if b[12:16] == b"VP8X":
            return (int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1)
        if b[12:16] == b"VP8 ":
            return (struct.unpack("<H", b[26:28])[0] & 0x3FFF, struct.unpack("<H", b[28:30])[0] & 0x3FFF)
        if b[12:16] == b"VP8L":
            v = int.from_bytes(b[21:25], "little")
            return ((v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1)
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return (w, h)
            if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7 or m == 0xFF:
                i += 1 if m == 0xFF else 2
                continue
            i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    return None


def image_payload(part):
    """(base64 data, detail) of a Claude Code `image` or Codex `input_image` part."""
    src = part.get("source")
    if isinstance(src, dict) and src.get("data"):
        return src["data"], None
    url = part.get("image_url")
    if isinstance(url, dict):
        url = url.get("url")
    if isinstance(url, str):
        url = url.strip('"')
        if url.startswith("data:") and "," in url:
            return url.split(",", 1)[1], part.get("detail")
    return None, part.get("detail")


def claude_resized(width, height, max_edge, max_tokens):
    """The size Claude resizes an image to before padding: Anthropic's reference
    implementation, platform.claude.com/docs/en/build-with-claude/vision-coordinates."""
    def fits(w, h):
        return (math.ceil(w / 28) * 28 <= max_edge and math.ceil(h / 28) * 28 <= max_edge
                and math.ceil(w / 28) * math.ceil(h / 28) <= max_tokens)
    if fits(width, height):
        return (width, height)
    if height > width:
        h, w = claude_resized(height, width, max_edge, max_tokens)
        return (w, h)
    ar = width / height
    lo, hi = 1, width
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if fits(mid, max(round(mid / ar), 1)):
            lo = mid
        else:
            hi = mid
    return (lo, max(round(lo / ar), 1))


def gpt56_resized(width, height, detail):
    """GPT-5.6 (sol, terra, luna) sizing, developers.openai.com/api/docs/guides/images-vision:
    `high` fits within 2048 x 2048 and then a 2,500-patch budget of 32 x 32 patches, scaling
    proportionally and rounding down; `low` fits within 512 x 512; `original` and `auto`
    only cap each side at 65,535. Never enlarges."""
    detail = detail or "auto"
    box = {"high": 2048, "low": 512}.get(detail, 65535)
    s = min(1.0, box / max(width, height))
    w, h = width * s, height * s
    if detail == "high" and math.ceil(w / 32) * math.ceil(h / 32) > 2500:
        f = math.sqrt(2500 * 32 * 32 / (w * h))
        w, h = w * f, h * f
        while math.ceil(int(w) / 32) * math.ceil(int(h) / 32) > 2500:
            w, h = w * 0.999, h * 0.999
    return (int(w), int(h))


def image_rule(model):
    """Which documented resize applies to an image a model receives, or None."""
    m = model.lower()
    if m.startswith("claude-") or "/claude-" in m:
        # High-resolution tier: Claude 4.7 and later (Opus 4.8, Opus 5, Fable 5)
        if any(k in m for k in ("opus-4-7", "opus-4-8", "opus-5", "fable-5", "sonnet-5",
                                "haiku-5", "mythos-5")):
            return "claude-high-res"
        return "claude-standard"
    if "gpt-5.6" in m:
        return "gpt-5.6"
    return None


def count_image(c, part, model):
    """Add one image part to the counter: its received size under the provider's documented
    handling at 24 bits per pixel, and its decoded size from the header (`sensor`).
    Returns the rule applied."""
    c["image_parts"] += 1
    data, detail = image_payload(part)
    dims = None
    if data:
        for n in (65536, len(data)):
            try:
                raw = base64.b64decode(data[:n - n % 4] if n < len(data) else data + "=" * (-len(data) % 4))
            except (ValueError, binascii.Error):
                raw = b""
            dims = image_dims(raw)
            if dims:
                break
    if not dims:
        c["image_decode_failures"] += 1
        return "undecoded"
    sensor = dims[0] * dims[1] * BITS_PER_PIXEL
    rule = image_rule(model)
    if rule is None:
        c["images_uncounted"] += 1
        c["image_uncounted_sensor_bits"] += sensor
        return "undocumented:" + model
    if rule == "claude-high-res":
        w, h = claude_resized(dims[0], dims[1], 2576, 4784)
    elif rule == "claude-standard":
        w, h = claude_resized(dims[0], dims[1], 1568, 1568)
    else:
        w, h = gpt56_resized(dims[0], dims[1], detail)
        rule = "gpt-5.6-%s" % (detail or "auto")
    c["image_sensor_bits"] += sensor
    c["image_bits"] += w * h * BITS_PER_PIXEL
    return rule


def count_trajectory(d, redacted_values=0, redacted_strings=0):
    steps = d["steps"]
    agent = d.get("agent") or {}
    name = agent.get("name", "")
    calls = {}
    for s in steps:
        for tc in s.get("tool_calls") or []:
            calls[tc.get("tool_call_id")] = tc.get("function_name")
    c = collections.Counter()
    tool_names = collections.Counter()
    first_agent = next((i for i, s in enumerate(steps) if s.get("source") == "agent"), len(steps))
    first_metrics = next((s for s in steps if s.get("source") == "agent" and s.get("metrics")), None)
    answered = set()
    rules = set()
    for i, s in enumerate(steps):
        src = s.get("source")
        msg = s.get("message")
        msg = msg if isinstance(msg, str) else json.dumps(msg) if msg is not None else ""
        c["n_steps"] += 1
        side = bool((s.get("extra") or {}).get("is_sidechain"))
        if src in ("user", "system"):
            c["n_%s_steps" % src] += 1
            if side:
                # A sub-agent's prompt, written by the main model
                c["sidechain_user_chars"] += len(msg)
                continue
            if any(k in msg for k in COMPACTION_MARKERS):
                # A compaction summary, written by a model call of the harness
                c["compaction_markers"] += 1
                c["compaction_summary_chars"] += len(msg)
                continue
            if AGENT_MESSAGE in msg:
                # A message a sub-agent sent to the main agent
                c["subagent_message_chars"] += len(msg)
                continue
            when = "precall" if i < first_agent else "later"
            c["%s_%s_chars" % (when, src)] += len(msg)
            if src == "user" and not c["instruction_seen"] and name == "claude-code":
                c["instruction_chars"] = len(msg)
                c["instruction_seen"] = 1
            continue
        c["n_agent_steps"] += 1
        if side:
            c["sidechain_steps"] += 1
        c["agent_message_chars"] += len(msg)
        rc = s.get("reasoning_content")
        if isinstance(rc, str):
            c["reasoning_chars"] += len(rc)
        for tc in s.get("tool_calls") or []:
            tool_names[tc.get("function_name")] += 1
            a = tc.get("arguments")
            c["tool_arg_chars"] += len(a if isinstance(a, str) else json.dumps(a))
        for r in (s.get("observation") or {}).get("results") or []:
            fn = calls.get(r.get("source_call_id"))
            answered.add(r.get("source_call_id"))
            if name == "claude-code":
                t, imgs, oc, fb, added = text_of_cc(r)
                unparsed = 0
            elif name == "codex":
                t, imgs, oc, unparsed = text_of_codex(r)
                fb, added = 0, len(r.get("content") or "") - len(t)
            else:
                t = r.get("content")
                t = t if isinstance(t, str) else json.dumps(t)
                imgs, oc, unparsed, fb, added = [], 0, 0, 0, 0
            for part in imgs:
                rules.add(count_image(c, part, s.get("model_name") or agent.get("model_name") or ""))
            c["other_part_chars"] += oc
            c["unparsed_results"] += unparsed
            if fn in SUBAGENT_TOOLS:
                c["subagent_result_chars"] += len(t)
                c["n_subagent_results"] += 1
            elif side:
                c["sidechain_result_chars"] += len(t)
            else:
                c["tool_result_chars"] += len(t)
                c["n_tool_results"] += 1
                c["n_tool_results_fallback"] += fb
                c["harbor_added_chars"] += added
    c["tool_calls_without_result"] = sum(1 for k in calls if k not in answered)
    # Sub-agents' tool results count: they are what the sub-agents read from outside
    # (ruling of 2026-11-25). Their prompts, reports and messages are model-written and do not.
    exact = (c["precall_user_chars"] + c["precall_system_chars"] + c["later_user_chars"]
             + c["later_system_chars"] + c["tool_result_chars"] + c["sidechain_result_chars"])
    # Every count column is written, zero where nothing was met
    out = {k: c[k] for k in PERTRIAL_COLS}
    out["exact_chars"] = exact
    # Context compaction leaves no message in a Codex trajectory; it shows as the next call's
    # prompt falling below 60% of the previous one. The tokens a post-drop call carries
    # beyond the first call's prompt are the summary and whatever the harness kept.
    pts = [int(s["metrics"].get("prompt_tokens") or 0) for s in steps
           if s.get("source") == "agent" and s.get("metrics")
           and not (s.get("extra") or {}).get("is_sidechain")]
    drops = [(a, b) for a, b in zip(pts, pts[1:]) if b < 0.6 * a]
    out["prompt_token_drops"] = len(drops)
    out["post_drop_excess_tokens"] = sum(max(0, b - pts[0]) for _, b in drops)
    if first_metrics is not None:
        pt = int(first_metrics["metrics"].get("prompt_tokens") or 0)
        precall = c["precall_user_chars"] + c["precall_system_chars"]
        est = max(0.0, pt * CHARS_PER_TOKEN - precall)
        out["first_call_prompt_tokens"] = pt
        out["harness_est_chars"] = round(est, 1)
        out["input_characters"] = round(exact + est, 1)
    else:
        out["first_call_prompt_tokens"] = ""
        out["harness_est_chars"] = ""
        out["input_characters"] = exact
    out["input_bits_low"] = exact * BITS_PER_CHAR + c["image_bits"]
    out["input_bits"] = round(float(out["input_characters"]) * BITS_PER_CHAR + c["image_bits"], 1)
    out["image_rules"] = " ".join(sorted(rules))
    fm = d.get("final_metrics") or {}
    out["traj_total_prompt_tokens"] = fm.get("total_prompt_tokens", "")
    out["traj_agent"] = name
    out["traj_agent_version"] = agent.get("version", "")
    out["traj_model"] = agent.get("model_name", "")
    out["redacted_values"] = redacted_values
    out["redacted_strings"] = redacted_strings
    out["tool_names"] = " ".join("%s:%d" % kv for kv in sorted(tool_names.items()))
    return out


def load_trajectory(path):
    """Parse a trajectory. Some hub copies carry a bare `[REDACTED]` in place of a number
    (seen on `completion_tokens` and `thinking_tokens`), which is not JSON; those become null
    and are counted, as are `[REDACTED]` strings anywhere else."""
    s = open(path, encoding="utf-8").read()
    bare = len(BARE_REDACTED.findall(s))
    total = s.count("[REDACTED]")
    d = json.loads(BARE_REDACTED.sub("null", s))
    return d, bare, total - bare


def wanted_trials():
    """Trial ids the TB-Science rows average, with the hub record of each."""
    hub = {t["trial_id"]: t for t in csv.DictReader(open(TRIALS, newline="", encoding="utf-8"))}
    rows = [r for r in csv.DictReader(open(POINTS, newline="", encoding="utf-8"))
            if r["source_dataset"] == SOURCE_DATASET]
    per_row = {}
    for r in rows:
        seg = r["source_record"].split("resolved trials ", 1)[1].split(" on Harbor Hub jobs", 1)[0]
        ids = [x.strip() for x in seg.split(",")]
        for i in ids:
            assert hub[i]["reward"] == "1", (r["point_id"], i)
        per_row[r["point_id"]] = (r, ids)
    return hub, per_row


def download(harbor, scratch, tid):
    d = Path(scratch) / tid
    for attempt in range(len(BACKOFF_S) + 1):
        if d.exists():
            shutil.rmtree(d)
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


def read(harbor, scratch, workers):
    if workers > MAX_WORKERS:
        raise SystemExit("at most %d concurrent downloads" % MAX_WORKERS)
    hub, per_row = wanted_trials()
    todo = sorted({i for _, ids in per_row.values() for i in ids})
    done = set()
    if PERTRIAL.exists():
        done = {r["trial_id"] for r in csv.DictReader(open(PERTRIAL, newline=""))}
    todo = [t for t in todo if t not in done]
    print("%d trials wanted, %d already counted, %d to do" % (len(done) + len(todo), len(done), len(todo)),
          flush=True)
    PERTRIAL.parent.mkdir(parents=True, exist_ok=True)
    new = not PERTRIAL.exists()
    lock = threading.Lock()
    fh = open(PERTRIAL, "a", newline="")
    w = csv.DictWriter(fh, PERTRIAL_COLS)
    if new:
        w.writeheader()
        fh.flush()
    t0 = time.time()
    n = [0]
    failed = []

    def one(tid):
        h = hub[tid]
        d, path = download(harbor, scratch, tid)
        try:
            rec = count_trajectory(*load_trajectory(path))
        finally:
            shutil.rmtree(d, ignore_errors=True)
        rec.update(trial_id=tid, entry_model=h["entry_model"], agent_name=h["agent_name"],
                   agent_version=h["agent_version"], task=h["task"], job_id=h["job_id"],
                   hub_input_tokens=h["input_tokens"])
        with lock:
            w.writerow({k: rec.get(k, "") for k in PERTRIAL_COLS})
            fh.flush()
            n[0] += 1
            el = time.time() - t0
            print("[%d/%d] %s %s %s chars=%s (%.0fs, %.1f s/trial)"
                  % (n[0], len(todo), h["entry_model"], h["task"], tid[:8],
                     rec["input_characters"], el, el / n[0]), flush=True)

    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(one, t): t for t in todo}
        for f in concurrent.futures.as_completed(futs):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001 - report and continue
                failed.append(futs[f])
                print("FAILED %s: %s" % (futs[f], e), flush=True)
    fh.close()
    print("done: %d counted, %d failed %s" % (n[0], len(failed), " ".join(failed)), flush=True)


def build():
    hub, per_row = wanted_trials()
    counts = {r["trial_id"]: r for r in csv.DictReader(open(PERTRIAL, newline=""))}
    out = []
    for pid in sorted(per_row):
        r, ids = per_row[pid]
        # The row's own tokens, rebuilt from the same trials, as a check that these are its trials
        tok = statistics.fmean(int(hub[i]["input_tokens"]) - int(hub[i]["cache_tokens"])
                               + int(hub[i]["output_tokens"]) for i in ids)
        assert abs(tok / float(r["tokens"]) - 1) < 1e-9, (pid, tok, r["tokens"])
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
            rec.update(input_characters=repr(chars), input_bits=repr(bits),
                       input_bits_low=repr(low), input_evidence="bounded",
                       sensor_bits=repr(sensor) if sensor else "", trials_included=len(ids))
        out.append(rec)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(out[0]))
        w.writeheader()
        w.writerows(out)
    filled = sum(1 for o in out if o["input_characters"])
    print("wrote %s: %d rows, %d filled" % (OUT, len(out), filled))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    rd = sub.add_parser("read")
    rd.add_argument("--harbor", required=True)
    rd.add_argument("--scratch", required=True)
    rd.add_argument("--workers", type=int, default=3)
    sub.add_parser("build")
    a = ap.parse_args()
    if a.cmd == "read":
        read(a.harbor, a.scratch, a.workers)
    else:
        build()


if __name__ == "__main__":
    sys.exit(main())
