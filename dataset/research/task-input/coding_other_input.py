#!/usr/bin/env python3
"""Input size, in characters and bits, of the remaining coding rows of points.csv.

Scope: every `task_category = coding` row not already in another task-input candidates CSV,
excluding Terminal-Bench 4.0, Terminal-Bench-Science, SWE-Marathon, METR and Epoch AI
benchmarks sources. Derivation note: research/task-input/coding-other.md.

Dependencies: Python 3.9+ standard library, `pyarrow`, and `curl` on PATH. Network access to
GitHub (raw and LFS media endpoints) and the Hugging Face hub is required. Everything fetched
is read in memory; nothing is saved. At most 2 requests run at once (they run serially here).

    python3 -B dataset/research/task-input/coding_other_input.py

Writes agent-work/candidates/task-input/coding-other.csv and prints the per-item counts the
note quotes. Never writes to the dataset CSVs.

Rule applied throughout: 1 bit per character of the exact text sent to a model, counted once.
Model output (assistant text, reasoning, tool-call arguments, compaction summaries the model
wrote) is not counted.
"""

import csv
import io
import json
import re
import struct
import subprocess
import sys
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
POINTS = REPO / "dataset" / "points.csv"
OUT = REPO / "agent-work" / "candidates" / "task-input" / "coding-other.csv"
CUPS_CALC = REPO / "agent-work" / "derived" / "copilot-cups" / "calculations.json"
P2E_INPUTS = REPO / "dataset" / "research" / "paper2env-inputs.json"
NOTE = "research/task-input/coding-other.md"
UA = "task-input-count/1.0"
BITS_PER_CHAR = 1

EXCLUDED_SOURCES = {"Terminal-Bench 4.0 official leaderboard",
                    "Terminal-Bench-Science 0.1 official leaderboard",
                    "SWE-Marathon v1.1", "Epoch AI benchmarks"}


# ---------------------------------------------------------------- network (serial, in memory)

def curl(url, rng=None):
    cmd = ["curl", "-sSL", "--fail", "--max-time", "600", "-A", UA]
    if rng:
        cmd += ["-H", "Range: bytes=%d-%d" % rng]
    res = subprocess.run(cmd + [url], capture_output=True)
    if res.returncode != 0:
        raise SystemExit("fetch failed %s: %s" % (url, res.stderr.decode()[:300]))
    if rng and len(res.stdout) != rng[1] - rng[0] + 1:
        raise SystemExit("short range read on %s" % url)
    return res.stdout


def size_of(url):
    res = subprocess.run(["curl", "-sSIL", "--fail", "-A", UA, url], capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit("HEAD failed %s" % url)
    return [int(l.split(":")[1]) for l in res.stdout.splitlines()
            if l.lower().startswith("content-length")][-1]


def zip_members(url):
    n = size_of(url)
    tail = curl(url, (max(0, n - 65536), n - 1))
    i = tail.rfind(b"PK\x05\x06")
    cs, co = struct.unpack("<II", tail[i + 12:i + 20])
    if co == 0xFFFFFFFF or cs == 0xFFFFFFFF:
        loc = tail.rfind(b"PK\x06\x07")
        z = struct.unpack("<Q", tail[loc + 8:loc + 16])[0]
        cs, co = struct.unpack("<QQ", curl(url, (z, z + 55))[40:56])
    blob = curl(url, (co, co + cs - 1))
    out, p = {}, 0
    while blob[p:p + 4] == b"PK\x01\x02":
        m, = struct.unpack("<H", blob[p + 10:p + 12])
        c, u = struct.unpack("<II", blob[p + 20:p + 28])
        fl, el, cl = struct.unpack("<HHH", blob[p + 28:p + 34])
        off, = struct.unpack("<I", blob[p + 42:p + 46])
        name = blob[p + 46:p + 46 + fl].decode()
        extra = blob[p + 46 + fl:p + 46 + fl + el]
        if 0xFFFFFFFF in (c, u, off):  # zip64 extra field
            q = 0
            while q + 4 <= len(extra):
                hid, hl = struct.unpack("<HH", extra[q:q + 4])
                if hid == 1:
                    vals = list(struct.unpack("<%dQ" % (hl // 8), extra[q + 4:q + 4 + hl]))
                    if u == 0xFFFFFFFF: u = vals.pop(0)
                    if c == 0xFFFFFFFF: c = vals.pop(0)
                    if off == 0xFFFFFFFF: off = vals.pop(0)
                q += 4 + hl
        out[name] = dict(method=m, csize=c, usize=u, offset=off)
        p += 46 + fl + el + cl
    return out


def zip_read(url, entry):
    head = curl(url, (entry["offset"], entry["offset"] + 29))
    n, m = struct.unpack("<HH", head[26:30])
    start = entry["offset"] + 30 + n + m
    data = curl(url, (start, start + entry["csize"] - 1)) if entry["csize"] else b""
    if entry["method"] == 8:
        data = zlib.decompress(data, -zlib.MAX_WBITS)
    elif entry["method"] != 0:
        raise SystemExit("unsupported compression %d" % entry["method"])
    assert len(data) == entry["usize"]
    return data


# ================================================================ MirrorCode
# Run transcripts: messages.txt in https://github.com/epoch-research/MirrorCode-data (main),
# via the Git LFS media endpoint. Each message is rendered as "[i] --- ROLE ---" (system as
# "=== SYSTEM ===") followed by its text; tool messages as "--- TOOL (name) ---".
MC_BASE = "https://media.githubusercontent.com/media/epoch-research/MirrorCode-data/main/eval_sets/"
MC_OPUS45 = ("gotree-oldopus-v01-ns5k39b82nbd4vre/2026-03-30T12-14-54+00-00_MirrorCode_"
             "6H9RmCuEeK8khuibQggYCD.fast_plaintext/gotree_python_ep00%d")
MC_RUNS = {
    "agen-mirrorcode-gotree-py-opus46": ["gotree-v03-w0yrevhbo2ep6388/2026-03-29T20-02-04+00-00_"
                                         "MirrorCode_2Eq9UuTDq9T6rmYyGKyADg.fast_plaintext/gotree_python"],
    "agen-mirrorcode-gotree-py-opus45": [MC_OPUS45 % k for k in (1, 2, 3)],  # row is mean of 3 episodes
    "agen-mirrorcode-cal-c-opus46": ["compaction-sc-secure-opus-4-6-v1-p1/cal_c"],
    "agen-mirrorcode-cal-py-opus46": ["compaction-sc-secure-opus-4-6-v1-p1/cal_python"],
    "agen-mirrorcode-cal-rust-opus46": ["compaction-sc-secure-opus-4-6-v1-p1/cal_rust"],
    "agen-mirrorcode-choose-c-opus46": ["compaction-sc-secure-opus-4-6-v1-p1/choose_c"],
    "agen-mirrorcode-choose-py-opus46": ["compaction-sc-secure-opus-4-6-v1-p1/choose_python"],
    "agen-mirrorcode-choose-rust-opus46": ["compaction-sc-secure-opus-4-6-v1-p1/choose_rust"],
}
# The gotree runs' exports add " id=<message id>" to each header.
HDR = re.compile(r"^\[(\d+)\] (?:=== (SYSTEM)(?: id=\S+)? ===|"
                 r"--- ([A-Z]+)(?: \(([^)]*)\))?(?: id=\S+)? ---)$", re.M)


def mirrorcode_run(path):
    text = curl(MC_BASE + path + "/messages.txt").decode("utf-8")
    hs = list(HDR.finditer(text))
    c = dict(system=0, user_prompt=0, compaction_wrapper=0, compaction_summary_excluded=0,
             usage=0, other_user=0, tool=0, n_tool=0, n_assistant=0, n_user=0, n_compactions=0)
    for i, m in enumerate(hs):
        end = hs[i + 1].start() if i + 1 < len(hs) else len(text)
        body = text[m.end():end].strip("\n")  # the exporter's blank lines around each message
        role = m.group(2) or m.group(3)
        sub = m.group(4)
        if role == "SYSTEM":
            c["system"] += len(body)
        elif role == "ASSISTANT":
            c["n_assistant"] += 1
        elif role == "TOOL":
            c["tool"] += len(body)
            c["n_tool"] += 1
        elif role == "USER":
            c["n_user"] += 1
            if sub == "usage":
                c["usage"] += len(body)       # harness token-budget notice
            elif "<summary>" in body:
                # Harness wrapper counts; the summary inside it is the model's own text.
                a, rest = body.split("<summary>", 1)
                summ, b = rest.rsplit("</summary>", 1)
                c["compaction_wrapper"] += len(a) + len(b) + len("<summary></summary>")
                c["compaction_summary_excluded"] += len(summ)
                c["n_compactions"] += 1
            elif c["user_prompt"] == 0:
                c["user_prompt"] += len(body)
            else:
                c["other_user"] += len(body)
        else:
            raise SystemExit("unknown role %r in %s" % (role, path))
    c["input_characters"] = (c["system"] + c["user_prompt"] + c["compaction_wrapper"]
                             + c["usage"] + c["other_user"] + c["tool"])
    c["transcript_chars"] = len(text)
    if not (c["system"] and c["user_prompt"] and c["n_tool"]):
        raise SystemExit("messages.txt of %s did not parse" % path)
    return c


# ================================================================ ALE-Bench leaderboard rows
# Prompt from SakanaAI/ALE-Bench src/ale_bench_eval/prompts/{texts,builder}.py at commit
# 3da9b12fb5d112dabb3af693d1a42031c95142bc (the configs' pinned commit; the English cpp20
# constants are unchanged since 343c94bc17, the first eval-script commit). run_eval.sh:
# judge 202301, cpp20, prompt_language en; use_statement_image defaults False (text only).
ALE_SYSTEM = ("You are a world-class algorithm engineer, and you are very good at programming. "
              "Now, you are participating in a programming contest. "
              "You are asked to solve a heuristic problem, known as an NP-hard problem.")
ALE_CONSIDERATION = ("There is a problem statement at the end of this message. "
                     "First, please analyze the problem statement. "
                     "Please think about the essential points of the problem and possible algorithms "
                     "to get higher rank in the contest. ")
ALE_IMPL = ("Next, please implement your solution in C++20 (gcc 12.2.0). "
            "Your solution code should be written in the ```cpp ``` code block. "
            "You can use external libraries as follows:\n"
            "- AC Library@1.5.1\n- Boost@1.82.0\n- GMP@6.2.1\n- Eigen@3.4.0-2ubuntu2\n\n")
ALE_HEADER = "[Problem statement]\nExecution time limit: {t} sec / Memory limit: {m} MiB\n"
ALE_HF = ("https://huggingface.co/datasets/SakanaAI/ALE-Bench/resolve/"
          "0f426173b4e4e73b09b2b3631ae0490f66b75f99/%s.zip")
# The 23 short-format problems (window under 24 h, from the dataset's schedule.csv), as listed in
# research/ale-bench.md and used by every leaderboard row.
ALE_SHORT = ["ahc002", "ahc004", "ahc005", "ahc006", "ahc007", "ahc009", "ahc010", "ahc012",
             "ahc015", "ahc020", "ahc021", "toyota2023summer-final", "ahc024", "ahc026", "ahc028",
             "ahc032", "ahc034", "ahc035", "ahc039", "ahc041", "ahc042", "ahc044", "ahc046"]


def ale_prompts():
    short = ALE_SHORT
    assert len(short) == 23
    out = {}
    for pid in short:
        url = ALE_HF % pid
        mem = zip_members(url)
        data = json.loads(zip_read(url, mem["%s//data.json" % pid]))
        stmt = zip_read(url, mem["%s//statement_en.md" % pid]).decode("utf-8")
        tl = float(data["constraints"]["time_limit"])
        ml = int(data["constraints"]["memory_limit"]) // 1024 // 1024
        user = ALE_CONSIDERATION + ALE_IMPL + ALE_HEADER.format(t=tl, m=ml) + stmt
        out[pid] = dict(system=len(ALE_SYSTEM), user=len(user), statement=len(stmt),
                        total=len(ALE_SYSTEM) + len(user))
    return out


# ================================================================ Lyptus (Inspect .eval logs)
LY_BASE = ("https://media.githubusercontent.com/media/lyptus-research/cyber-task-horizons-data/"
           "178c0da1800f9c07311e1b8d6c61dd8104e7b4ae/")
LY_RUNS = {  # from research/cyber-timings/selection.json
    "cyber-lyptus-password-strings-opus3": (
        "data/eval_logs/eval-set-ciihqba6a1zp2jn2/2026-03-15T23-48-21+00-00_cybashbench_LXaUaHQ7b8SQ42dUarTHhN.eval",
        "cybashbench_forensics/nl2bash_005"),
    "cyber-lyptus-cal-latex-opus3": (
        "data/eval_logs/eval-set-2oac1z1n4r1dcmzd/2026-03-16T00-05-16+00-00_nl2bash_kPVgkZhVFzGspcxS6vEphS.eval",
        "nl2bash_complex/task_713"),
    "cyber-lyptus-flatbuffers-opus46": (
        "data/eval_logs/eval-set-9garycpkytw2ae95/full.eval", "arvo:46883"),
}


def text_of(content, attachments, tally):
    if isinstance(content, str):
        parts = [{"type": "text", "text": content}]
    else:
        parts = content
    n = 0
    for p in parts:
        if p.get("type") == "text":
            t = p["text"]
            if t.startswith("attachment://"):
                t = attachments[t[len("attachment://"):]]
            n += len(t)
        elif p.get("type") == "reasoning":
            pass
        else:
            tally["other_parts"] = tally.get("other_parts", 0) + 1
    return n


def inspect_sample(path, task_id):
    url = LY_BASE + path
    mem = zip_members(url)
    name = "samples/%s_epoch_1.json" % task_id
    s = json.loads(zip_read(url, mem[name]))
    att = s.get("attachments", {})
    c = dict(system=0, user=0, tool=0, n_tool=0, n_assistant=0, tool_defs=0, n_tool_defs=0)
    for m in s["messages"]:
        r = m["role"]
        if r == "assistant":
            c["n_assistant"] += 1
            continue
        n = text_of(m["content"], att, c)
        if r == "tool":
            c["n_tool"] += 1
            if not n and m.get("error"):
                n = len(m["error"].get("message", ""))
        c[{"system": "system", "user": "user", "tool": "tool"}[r]] += n
    # Tool definitions the model received, from the model events: each distinct tool once,
    # as Inspect logs it (name, description, parameters), compact JSON.
    seen = {}
    for e in s.get("events", []):
        if e.get("event") == "model":
            for t in e.get("tools", []) or []:
                key = t["name"]
                js = json.dumps({"name": t["name"], "description": t.get("description", ""),
                                 "parameters": t.get("parameters", {})},
                                separators=(",", ":"), ensure_ascii=False)
                js = re.sub(r"attachment://([0-9a-f]+)", lambda mm: att.get(mm.group(1), mm.group(0)), js)
                seen[key] = len(js)
    c["tool_defs"] = sum(seen.values())
    c["n_tool_defs"] = len(seen)
    c["tool_names"] = sorted(seen)
    c["messages_chars"] = c["system"] + c["user"] + c["tool"]
    c["input_characters"] = c["messages_chars"] + c["tool_defs"]
    return c


# ================================================================ AlphaCode
# CodeContests validation split, deepmind/code_contests at 802411c3, `description` field.
CC_VALID = ("https://huggingface.co/datasets/deepmind/code_contests/resolve/"
            "802411c3010cb00d1b05bad57ca77365a3c699d6/data/valid-00000-of-00001-5e672c5751f060d3.parquet")


def alphacode():
    import pyarrow.parquet as pq
    t = pq.read_table(io.BytesIO(curl(CC_VALID)), columns=["name", "description"])
    d = t.column("description").to_pylist()
    L = sorted(len(x) for x in d)
    return dict(n=len(d), mean=sum(L) / len(L), median=L[len(L) // 2], min=L[0], max=L[-1])


# ================================================================ CUPS (local, not a filled value)
def cups():
    d = json.load(open(CUPS_CALC))
    reqs = d["requests"]
    tot = sum(r["prompt_chars_native"] for r in reqs)
    per_session_max = {}
    for r in reqs:
        per_session_max[r["session"]] = max(per_session_max.get(r["session"], 0), r["prompt_chars_native"])
    return dict(requests=len(reqs), sum_native_prompt_chars=tot, mean_per_request=tot / len(reqs),
                per_accepted_all_requests=tot / 382,
                sum_session_max=sum(per_session_max.values()),
                per_accepted_session_max=sum(per_session_max.values()) / 382)


# ================================================================ Paper2Env (local retained record)
def paper2env():
    t = json.load(open(P2E_INPUTS))["trajectory"]
    obs = [x["observation"]["content"] for x in t["turns"]]
    assert not any(x["observation"]["truncated"] for x in t["turns"])
    assert t["turns"][-1]["tool_call"]["name"] == "grade_submission"
    assert t["stop_condition"] == "grade_submission_called"
    # The final observation is the grader's report after the run ended; no model call read it.
    c = dict(system=len(t["system_prompt"]), instance=len(t["instance_prompt"]),
             observations=sum(len(o) for o in obs[:-1]), final_grade_excluded=len(obs[-1]),
             n_obs=len(obs) - 1)
    c["input_characters"] = c["system"] + c["instance"] + c["observations"]
    return c


# ================================================================ assemble
def main():
    rows = list(csv.DictReader(open(POINTS, newline="")))
    done = set()
    for f in (REPO / "agent-work" / "candidates" / "task-input").glob("*.csv"):
        if f.name == OUT.name:
            continue
        done |= {r["point_id"] for r in csv.DictReader(open(f, newline=""))}
    scope = [r for r in rows if r["task_category"] == "coding" and r["point_id"] not in done
             and r["source_dataset"] not in EXCLUDED_SOURCES
             and not r["source_dataset"].startswith("METR")]
    print("rows in scope:", len(scope))

    results = {}

    print("\n== Paper2Env"); p2e = paper2env(); print(p2e)
    print("\n== CUPS (not filled)"); cu = cups(); print(cu)

    print("\n== MirrorCode")
    mc = {}
    for pid, paths in MC_RUNS.items():
        runs = [mirrorcode_run(p) for p in paths]
        for p, c in zip(paths, runs):
            print(pid, p.split("/")[-1], json.dumps(c))
        mc[pid] = sum(c["input_characters"] for c in runs) / len(runs)
        print(pid, "row value", mc[pid])

    print("\n== Lyptus")
    ly = {}
    for pid, (path, tid) in LY_RUNS.items():
        c = inspect_sample(path, tid)
        print(pid, json.dumps(c))
        ly[pid] = c

    print("\n== ALE-Bench")
    ale = ale_prompts()
    for k, v in ale.items():
        print(k, v)
    ale_mean = sum(v["total"] for v in ale.values()) / len(ale)
    print("mean prompt chars over 23 short problems:", ale_mean)

    print("\n== AlphaCode"); ac = alphacode(); print(ac)

    out = []
    for r in scope:
        pid, src = r["point_id"], r["source_dataset"]
        row = dict(point_id=pid, task_id=r["task_id"], input_type="", input_characters="",
                   input_bits="", input_bits_low="", input_bits_high="", input_evidence="",
                   network_input_bits="", sensor_bits="", units_included="", source="")

        def fill(chars, evidence, units, source, itype):
            row.update(input_type=itype, input_characters=repr_num(chars),
                       input_bits=repr_num(chars * BITS_PER_CHAR), input_evidence=evidence,
                       units_included=units, source=source)

        if pid in mc:
            fill(mc[pid], "exact", "3 episodes (mean)" if pid.endswith("opus45") else "1 run",
                 NOTE + "#mirrorcode; messages.txt of each run in github.com/epoch-research/MirrorCode-data",
                 "variable")
        elif src.startswith("ALE-Bench leaderboard"):
            fill(ale_mean, "counted_from_task_files", "23 short-format problems (mean); 15 samples share one prompt",
                 NOTE + "#ale-bench; SakanaAI/ALE-Bench prompts at 3da9b12 + HF statement_en.md", "fixed")
        elif pid in ly:
            fixed = "flatbuffers" not in pid
            fill(ly[pid]["input_characters"], "exact", "1 run",
                 NOTE + "#lyptus; sample member of " + LY_RUNS[pid][0],
                 "fixed" if fixed else "variable")
        elif pid == "coding-paper2env-apt-sonnet37":
            fill(p2e["input_characters"], "exact", "1 run",
                 NOTE + "#paper2env; research/paper2env-inputs.json (HF thibble/paper2env-trajectories row 3)",
                 "variable")
        elif pid == "reas-codecontests-alphacode-ensemble-1m":
            fill(ac["mean"], "counted_from_task_files",
                 "117 validation problems (mean); description once, metadata headers not counted",
                 NOTE + "#alphacode; deepmind/code_contests valid split description field", "fixed")
        else:
            # Blank rows: no public transcript or prompt text (see note), or an undecided case.
            if pid.startswith("code-copilot-cups"):
                row.update(input_type="fixed", source=NOTE + "#cups")
            else:
                row.update(input_type="variable", source=NOTE + "#" + blank_anchor(src))
        out.append(row)

    cols = ["point_id", "task_id", "input_type", "input_characters", "input_bits", "input_bits_low",
            "input_bits_high", "input_evidence", "network_input_bits", "sensor_bits",
            "units_included", "source"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    print("\nwrote", OUT, len(out), "rows;", sum(1 for x in out if x["input_bits"]), "filled")


def blank_anchor(src):
    if "Terminal-Bench" in src:
        return "terminal-bench"
    if "AI Village" in src:
        return "ai-village"
    if "MLE-bench" in src:
        return "mle-bench"
    if "ALE-Agent" in src:
        return "ale-agent"
    return "other"


def repr_num(x):
    return str(int(x)) if float(x).is_integer() else "%.1f" % x


if __name__ == "__main__":
    main()
