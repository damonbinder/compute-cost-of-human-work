#!/usr/bin/env python3
"""Input size, in characters and bits, of the GAIA rows of points.csv, from the HAL traces.

    python3 -B dataset/research/task-input/gaia_input.py --runs RUN_ID [RUN_ID ...]
    python3 -B dataset/research/task-input/gaia_input.py --all
    python3 -B dataset/research/task-input/gaia_input.py --build-only

For each HAL run named, the script downloads the run's encrypted upload from the
public Hugging Face dataset agent-evals/hal_traces into memory, decrypts it as a
stream with HAL's published password (the Fernet scheme of
research/gaia/decrypt_hal_zip.py, unrolled into AES-CBC and HMAC so the
plaintext never has to be held whole), parses the call list as a stream, and
for every GAIA question counts the characters of each part of the text that
reached a model. Nothing from the trace is written to disk; only per-question
counts are written, to agent-work/derived/task-input/gaia-perquestion.csv,
after each run. It then rebuilds agent-work/candidates/task-input/gaia.csv for
every row whose run has been counted. It never writes to the dataset CSVs.

What is counted, per question (research/task-input/gaia.md):

  * Only the leaf LLM span of each call, as in research/gaia/extract_hal_usage.py
    (a usage-bearing span that no usage-bearing span names as parent).
  * Calls are grouped by kind, read off the first message: `main` (the code
    agent: the HAL Generalist Agent, or the Open Deep Research manager), `sub`
    (Open Deep Research's tool-calling search sub-agent), `planning` (initial
    and update planning prompts of either), `final` (smolagents' "agent got
    stuck" final-answer prompt), `inspector` (inspect_file_as_text's own LLM
    call), and `helper` (a call to a model other than the run's primary model,
    the GPT-4o image tool). Any other first message stops the run: a new format
    needs a look.
  * Agent calls (`main`, `sub`) are processed first, in time order. Each call's
    messages are compared with every earlier agent call; the longest common
    message prefix is context re-sent, and only the messages after it are new.
  * The other kinds are processed after, against every text already seen: a
    message equal to, or a prefix of, a text seen counts nothing; a message that
    extends a seen text counts only the extension. Sub-agent tool results are
    also checked this way, so outside text reaching both agents counts once.
  * Assistant messages never count. Images are hashed, and each distinct image
    per question counts once, at GPT-4o's input size for the detail level its
    billed tokens show (see high_detail below).

Counted (`input_bits`, as COLUMNS.md defines it): the main agent's system
prompt, question, tool results, harness follow-ups, planning and final-answer
prompts; the file inspector's file text and its fixed instruction; the image
helper's images at GPT-4o's input size; the search sub-agent's tool results. Recorded and not counted:
text the main model wrote for a helper or sub-agent (the inspector question, the
image-helper prompt, the manager-written sub-agent task) and the sub-agent's
own harness text (system prompt, task template, planning, follow-ups).

Conversion: 1 bit per character; images at the size GPT-4o was given after its
documented resize for the detail level applied, at 24 bits per pixel. The
decoded original, at its own bit depth, is kept as sensor bits.
"""
import argparse
import base64
import csv
import hashlib
import hmac
import io
import json
import re
import resource
import statistics
import sys
import time
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
POINTS = REPO / 'dataset' / 'points.csv'
META = REPO / 'agent-work' / 'sources' / 'gaia' / 'gaia-2023-validation' / 'metadata.parquet'
SUMMARIES = REPO / 'agent-work' / 'sources' / 'gaia' / 'hal-run-summaries'
PERQ = REPO / 'agent-work' / 'derived' / 'task-input' / 'gaia-perquestion.csv'
OUT = REPO / 'agent-work' / 'candidates' / 'task-input' / 'gaia.csv'
NOTE = 'research/task-input/gaia.md'
HF = 'https://huggingface.co/datasets/agent-evals/hal_traces/resolve/main/{}_UPLOAD.zip'

KINDS = [
    ('main', 'You are an expert assistant who can solve any task using code blobs'),
    ('sub', 'You are an expert assistant who can solve any task using tool calls'),
    ('planning', 'You are a world expert at analyzing a situation'),
    ('final', 'An agent tried to answer a user query but it got stuck'),
    ('inspector', 'You will have to write a short caption for this file'),
]
SUB_MARK = "You're a helpful agent named"
INSPECTOR_Q = 'then answer this question:'
INSPECTOR_FILE = 'Here is the complete file'
SUB_TASK = re.compile(r'\n---\nTask:\n(.*?)\n---\n', re.S)
REPORT_MARK = 'final answer from your managed agent'

COUNTED = ['system_chars', 'question_chars', 'tool_result_chars', 'followup_chars',
           'planning_chars', 'final_prompt_chars', 'inspector_file_chars',
           'inspector_template_chars', 'sub_tool_result_chars']
PERQ_FIELDS = (['run_id', 'gaia_task_id', 'level', 'calls', 'agent_calls', 'agent_rewrites',
                'rewrite_chars'] + COUNTED +
               ['main_chars', 'manager_report_chars', 'report_echo_outside_chars',
                'report_echo_task_chars', 'report_other_chars', 'inspector_question_chars',
                'helper_text_chars', 'helper_images', 'helper_unique_images', 'helper_images_unsized',
                'helper_images_high', 'helper_images_low', 'helper_images_detail_unknown',
                'helper_detail_conflicts', 'helper_image_pixels', 'helper_image_sensor_bits',
                'helper_image_model_pixels', 'helper_image_bits', 'sub_calls', 'sub_system_chars',
                'sub_task_template_chars', 'sub_task_manager_chars', 'sub_followup_chars',
                'sub_planning_chars', 'counted_chars', 'input_bits'])


# ---------------------------------------------------------------- streaming decrypt

def download(run_id):
    req = urllib.request.Request(HF.format(run_id), headers={'User-Agent': 'research-script/1.0'})
    for attempt in range(5):
        try:
            buf = io.BytesIO()
            with urllib.request.urlopen(req, timeout=900) as r:
                while True:
                    c = r.read(1 << 22)
                    if not c:
                        break
                    buf.write(c)
            return buf
        except Exception as exc:  # noqa: BLE001
            if attempt == 4:
                raise
            print(f'  retry after {exc}', flush=True)
            time.sleep(15 * 2 ** attempt)


def _data_chunks(member):
    """The envelope's "encrypted_data" string value, in chunks."""
    head = b''
    while True:
        head += member.read(4096)
        i = head.find(b'"encrypted_data"')
        if i >= 0:
            j = head.find(b'"', head.index(b':', i) + 1)
            if j >= 0:
                rest = head[j + 1:]
                break
    while True:
        k = rest.find(b'"')
        if k >= 0:
            yield rest[:k]
            return
        if rest:
            yield rest
        rest = member.read(1 << 22)
        if not rest:
            raise ValueError('unterminated encrypted_data')


def _b64(chunks, urlsafe):
    dec = base64.urlsafe_b64decode if urlsafe else base64.b64decode
    carry = b''
    for c in chunks:
        c = carry + c.replace(b'\\n', b'').replace(b'\n', b'')
        n = len(c) // 4 * 4
        carry = c[n:]
        if n:
            yield dec(c[:n])
    if carry:
        yield dec(carry)


class DecryptStream(io.RawIOBase):
    """Fernet decryption as a stream: version|timestamp|IV|AES-128-CBC|HMAC-SHA256."""

    def __init__(self, zbuf):
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        zf = zipfile.ZipFile(zbuf)
        name = zf.namelist()[0]
        tail = b''
        with zf.open(name) as f:
            while True:
                c = f.read(1 << 24)
                if not c:
                    break
                tail = (tail + c)[-1024:]
        salt = base64.b64decode(re.search(rb'"salt"\s*:\s*"([^"]+)"', tail).group(1))
        key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt,
                         iterations=480000).derive(b'hal1234')
        self.enc = key[16:]
        self.mac = hmac.new(key[:16], digestmod=hashlib.sha256)
        self.raw = _b64(_b64(_data_chunks(zf.open(name)), False), True)
        self.hdr, self.dec, self.pend, self.last = b'', None, b'', b''
        self.out, self.done = bytearray(), False

    def readable(self):
        return True

    def _feed(self, body):
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        if self.dec is None:
            self.hdr += body
            if len(self.hdr) < 25:
                return
            self.mac.update(self.hdr[:25])
            self.dec = Cipher(algorithms.AES(self.enc), modes.CBC(self.hdr[9:25])).decryptor()
            body = self.hdr[25:]
        self.mac.update(body)
        pt = self.last + self.dec.update(body)
        self.out += pt[:-16]
        self.last = pt[-16:]

    def _pump(self):
        try:
            c = next(self.raw)
        except StopIteration:
            self._feed(self.pend[:-32])
            if not hmac.compare_digest(self.mac.digest(), self.pend[-32:]):
                raise ValueError('HMAC mismatch')
            pt = self.last + self.dec.finalize()
            self.out += pt[:-pt[-1]]
            self.done = True
            return
        self.pend += c
        if len(self.pend) > 64:
            self._feed(self.pend[:-32])
            self.pend = self.pend[-32:]

    def readinto(self, b):
        while len(self.out) < len(b) and not self.done:
            self._pump()
        n = min(len(b), len(self.out))
        b[:n] = self.out[:n]
        del self.out[:n]
        return n


# ---------------------------------------------------------------- compact calls

def image_info(url):
    m = re.match(r'data:image/[^;]+;base64,(.*)', url, re.S)
    if not m:
        raise SystemExit('image not inline: needs a look')
    raw = base64.b64decode(m.group(1))
    from PIL import Image
    im = Image.open(io.BytesIO(raw))
    depth = {'1': 1, 'L': 8, 'P': 8, 'RGB': 24, 'RGBA': 32, 'LA': 16, 'CMYK': 32,
             'I;16': 16, 'I': 32, 'F': 32}[im.mode]
    return (hashlib.sha1(raw).hexdigest(), im.size[0], im.size[1], depth)


# GPT-4o image handling, from OpenAI's vision guide
# (https://developers.openai.com/api/docs/guides/images-vision), the same rule
# as perception_input.py: high detail fits the image within 2048 x 2048, then
# scales the short side down to 768 (never enlarging), and bills 85 tokens plus
# 170 per 512-pixel tile; low detail is a 512 x 512 version billed at 85 tokens.
# The harness sends no `detail`, so the API default `auto` applies, and the
# guide does not say how `auto` chooses. Which one was applied is read off each
# call's billed prompt tokens.
def high_detail(w, h):
    s = min(1.0, 2048 / max(w, h))
    w, h = w * s, h * s
    s = min(1.0, 768 / min(w, h))
    return int(w * s), int(h * s)


def image_tokens(w, h, detail):
    if detail == 'low':
        return 85
    hw, hh = high_detail(w, h)
    return 85 + 170 * (-(-hw // 512)) * (-(-hh // 512))


def model_pixels(w, h, detail):
    if detail == 'low':
        return 512 * 512
    hw, hh = high_detail(w, h)
    return hw * hh


def applied_detail(call):
    """'high' or 'low' where exactly one is consistent with the billed prompt
    tokens (text at no more than one token per two characters, plus 20 for
    message overhead); otherwise None."""
    imgs = [i for _, _, im in call['msgs'] for i in im]
    if not imgs or any(i[1] is None for i in imgs) or call.get('prompt_tokens') is None:
        return None
    text = sum(len(t) for _, t, _ in call['msgs'])
    ok = []
    for d in ('high', 'low'):
        resid = call['prompt_tokens'] - sum(image_tokens(i[1], i[2], d) for i in imgs)
        if 0 <= resid <= text / 2 + 20:
            ok.append(d)
    return ok[0] if len(ok) == 1 else None


def compact(call, intern):
    msgs = []
    for m in call['inputs'].get('messages') or []:
        c = m.get('content')
        imgs = []
        if c is None:
            t = ''
        elif isinstance(c, str):
            t = c
        else:
            ts = []
            for p in c:
                typ = p.get('type')
                if typ == 'text':
                    ts.append(p.get('text') or '')
                elif typ == 'image_url':
                    u = p['image_url']['url']
                    if isinstance(u, dict) and u.get('_type') == 'CustomWeaveType':
                        # Later harness: Weave stored the image as a content
                        # object outside the trace; only its digest is here.
                        imgs.append(('weave:' + u['files']['content'], None, None, None))
                    else:
                        imgs.append(image_info(u))
                else:
                    raise SystemExit(f'unhandled content part {typ!r}')
            t = ''.join(ts)
        msgs.append((m['role'], intern.setdefault(t, t), tuple(imgs)))
    model, u = next(iter(call['summary']['usage'].items()))
    pt = u.get('prompt_tokens') if isinstance(u, dict) else None
    return dict(start=call['started_at'], model=model, msgs=msgs,
                prompt_tokens=int(pt) if pt is not None else None)


def stream_run(run_id):
    zbuf = download(run_id)
    nbytes = zbuf.getbuffer().nbytes
    import ijson
    stream = io.BufferedReader(DecryptStream(zbuf), buffer_size=1 << 20)
    spans = {}
    parents = set()
    intern = {}
    ncalls = 0
    for c in ijson.items(stream, 'raw_logging_results.item'):
        ncalls += 1
        if not (c.get('summary') or {}).get('usage'):
            continue
        if c.get('parent_id'):
            parents.add(c['parent_id'])
        tid = c.get('weave_task_id') or (c.get('attributes') or {}).get('weave_task_id')
        spans[c['id']] = (tid, compact(c, intern))
    by_task = defaultdict(list)
    for sid, (tid, cc) in spans.items():
        if sid not in parents:
            by_task[tid].append(cc)
    return by_task, nbytes, ncalls


# ---------------------------------------------------------------- counting

def kind_of(call, primary):
    if call['model'] != primary:
        return 'helper'
    first = call['msgs'][0][1] if call['msgs'] else ''
    for k, start in KINDS:
        if first.startswith(start):
            return k
    raise SystemExit(f'unclassified first message ({len(first)} characters)')


def is_sub_call(c):
    """A planning or final-answer call belongs to the sub-agent when its task
    message is the sub-agent's. The manager's later messages quote the
    sub-agent's task inside its reports, so only the task message is read."""
    for role, t, _ in c['msgs']:
        if t.startswith('New task:'):
            return SUB_MARK in t
    first = next((t for role, t, _ in c['msgs'] if role != 'system'), '')
    return SUB_MARK in first and REPORT_MARK not in first


def is_tool_result(role, t):
    return role in ('tool', 'tool-response') or t.startswith('Call id:') or t.startswith('Observation:')


def count_question(calls, primary):
    calls = sorted(calls, key=lambda c: c['start'])
    r = defaultdict(int)
    r['calls'] = len(calls)
    kinds = [(kind_of(c, primary), c) for c in calls]
    seen = []

    def new_chars(t):
        if any(s.startswith(t) for s in seen):
            return 0
        pre = max((len(s) for s in seen if t.startswith(s)), default=0)
        seen.append(t)
        return len(t) - pre

    prev, reports, sub_tools, sub_tasks = [], [], [], []
    for k, c in kinds:
        if k not in ('main', 'sub'):
            continue
        r['agent_calls'] += 1
        if k == 'sub':
            r['sub_calls'] += 1
        keys = [(role, t) for role, t, _ in c['msgs']]
        best, best_len = 0, 0
        for p in prev:
            n = 0
            while n < min(len(p), len(keys)) and p[n] == keys[n]:
                n += 1
            if n > best:
                best, best_len = n, len(p)
        rewrite = best > 1 and best < best_len
        r['agent_rewrites'] += rewrite
        prev.append(keys)
        for i in range(best, len(keys)):
            role, t, imgs = c['msgs'][i]
            if imgs:
                raise SystemExit('image in an agent thread: needs a look')
            if role == 'assistant':
                continue
            if rewrite:
                r['rewrite_chars'] += len(t)
            if k == 'main':
                seen.append(t)
                if i == 0:
                    r['system_chars'] += len(t)
                elif t.startswith('New task:'):
                    r['question_chars'] += len(t)
                elif is_tool_result(role, t):
                    r['tool_result_chars'] += len(t)
                    if REPORT_MARK in t:
                        r['manager_report_chars'] += len(t)
                        reports.append(t)
                else:
                    r['followup_chars'] += len(t)
            else:
                if i == 0:
                    seen.append(t)
                    r['sub_system_chars'] += len(t)
                elif t.startswith('New task:'):
                    seen.append(t)
                    sub_tasks.append(t)
                    m = SUB_TASK.search(t)
                    mgr = len(m.group(1)) if m else 0
                    r['sub_task_manager_chars'] += mgr
                    r['sub_task_template_chars'] += len(t) - mgr
                elif is_tool_result(role, t):
                    r['sub_tool_result_chars'] += new_chars(t)
                    sub_tools.append(t)
                else:
                    seen.append(t)
                    r['sub_followup_chars'] += len(t)
    # A sub-agent's report to the manager carries a summary of its own memory,
    # in which its tool results reappear as Python string reprs. That outside
    # text is already counted on the sub-agent; it is recorded here and not
    # counted again on the manager.
    for rep in reports:
        echo = 0
        for t in set(sub_tools):
            if repr(t) in rep:
                echo += len(repr(t))
        task_echo = sum(len(repr(t)) for t in set(sub_tasks) if repr(t) in rep)
        r['report_echo_outside_chars'] += echo
        r['report_echo_task_chars'] += task_echo
        r['report_other_chars'] += len(rep) - echo - task_echo
    images = {}
    for k, c in kinds:
        if k in ('main', 'sub'):
            continue
        sub = is_sub_call(c)
        detail = applied_detail(c) if k == 'helper' else None
        for role, t, imgs in c['msgs']:
            for h, w, ht, depth in imgs:
                if k != 'helper':
                    raise SystemExit('image outside the helper: needs a look')
                r['helper_images'] += 1
                if h in images and images[h][3] is not None and detail is not None \
                        and images[h][3] != detail:
                    r['helper_detail_conflicts'] += 1
                if h not in images or images[h][3] is None:
                    images[h] = (w, ht, depth, detail)
            if role == 'assistant':
                continue
            if k == 'helper':
                r['helper_text_chars'] += new_chars(t)
            elif k == 'inspector':
                if INSPECTOR_FILE in t[:200]:
                    r['inspector_file_chars'] += new_chars(t)
                else:
                    j = t.find(INSPECTOR_Q)
                    tmpl = t[:j + len(INSPECTOR_Q)] if j >= 0 else t
                    r['inspector_template_chars'] += new_chars(tmpl)
                    if j >= 0:
                        r['inspector_question_chars'] += len(t) - len(tmpl)
            elif k == 'planning':
                r['sub_planning_chars' if sub else 'planning_chars'] += new_chars(t)
            elif k == 'final':
                r['sub_followup_chars' if sub else 'final_prompt_chars'] += new_chars(t)
    r['helper_unique_images'] = len(images)
    sized = [v for v in images.values() if v[0] is not None]
    r['helper_images_unsized'] = len(images) - len(sized)
    r['helper_images_detail_unknown'] = sum(v[3] is None for v in sized)
    r['helper_images_high'] = sum(v[3] == 'high' for v in sized)
    r['helper_images_low'] = sum(v[3] == 'low' for v in sized)
    # sensor: the decoded file as sent, at its own bit depth (image part only)
    r['helper_image_pixels'] = sum(w * h for w, h, _, _ in sized)
    r['helper_image_sensor_bits'] = sum(w * h * d for w, h, d, _ in sized)
    # model input: GPT-4o's resize for the applied detail, at 24 bits per pixel
    r['helper_image_model_pixels'] = sum(model_pixels(w, h, d) for w, h, _, d in sized if d)
    r['helper_image_bits'] = 24 * r['helper_image_model_pixels']
    r['main_chars'] = sum(r[k] for k in COUNTED[:6]) - r['report_echo_outside_chars']
    r['counted_chars'] = sum(r[k] for k in COUNTED) - r['report_echo_outside_chars']
    r['input_bits'] = r['counted_chars'] + r['helper_image_bits']
    return r


# ---------------------------------------------------------------- runs and rows

def levels():
    import pandas as pd
    m = pd.read_parquet(META)
    return dict(zip(m['task_id'], m['Level'].astype(int)))


def summary(run_id):
    s = json.load(open(SUMMARIES / f'{run_id}.json'))
    tot = defaultdict(int)
    for models in s['per_task_usage'].values():
        for mod, u in models.items():
            tot[mod] += u.get('calls', 0)
    return max(tot, key=tot.get), set(s['per_task_usage'])


def row_runs():
    with open(POINTS, newline='') as fh:
        pts = [p for p in csv.DictReader(fh) if p['source_dataset'] == 'GAIA, HAL agent traces']
    return pts, sorted({re.search(r'HAL run (\S+),', p['source_record']).group(1) for p in pts})


def process_run(run_id, lv):
    primary, usage_tasks = summary(run_id)
    t0 = time.time()
    by_task, nbytes, ncalls = stream_run(run_id)
    t1 = time.time()
    rows = []
    for tid in sorted(t for t in by_task if t):
        if tid not in lv:
            raise SystemExit(f'task {tid} not in GAIA validation metadata')
        r = count_question(by_task[tid], primary)
        r.update(run_id=run_id, gaia_task_id=tid, level=lv[tid])
        rows.append(r)
    missing = usage_tasks - set(by_task)
    if missing:
        raise SystemExit(f'{len(missing)} usage tasks with no leaf call')
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
    print(f'OK {run_id}: {nbytes/1e6:.0f} MB, {ncalls} spans, stream {t1-t0:.0f} s, '
          f'count {time.time()-t1:.0f} s, {len(rows)} questions, peak RSS so far {rss:.0f} MB',
          flush=True)
    return rows


def write_perq(new_rows):
    old = []
    if PERQ.exists():
        with open(PERQ, newline='') as fh:
            old = list(csv.DictReader(fh))
    done = {r['run_id'] for r in new_rows}
    keep = [r for r in old if r['run_id'] not in done]
    PERQ.parent.mkdir(parents=True, exist_ok=True)
    tmp = PERQ.with_suffix('.tmp')
    with open(tmp, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=PERQ_FIELDS)
        w.writeheader()
        for r in keep + new_rows:
            w.writerow({k: r.get(k) or 0 for k in PERQ_FIELDS})
    tmp.replace(PERQ)


def build():
    pts, _ = row_runs()
    perq = defaultdict(dict)
    if PERQ.exists():
        with open(PERQ, newline='') as fh:
            for r in csv.DictReader(fh):
                perq[r['run_id']][r['gaia_task_id']] = r
    out = []
    for p in pts:
        run_id = re.search(r'HAL run (\S+),', p['source_record']).group(1)
        level = int(p['task_id'].split('-')[2])
        row = dict(point_id=p['point_id'], task_id=p['task_id'], input_type='variable',
                   input_characters='', input_bits='', input_bits_low='', input_bits_high='',
                   input_evidence='', questions_included='', source='',
                   main_agent_characters='', helper_text_characters='', helper_image_bits='',
                   inspector_characters='', subagent_outside_characters='',
                   helper_images_unsized='', sensor_bits='')
        if run_id in perq:
            _, usage_tasks = summary(run_id)
            qs = [r for t, r in perq[run_id].items() if int(r['level']) == level and t in usage_tasks]
            if len(qs) != int(p['ai_attempts']):
                raise SystemExit(f"{p['point_id']}: {len(qs)} questions vs ai_attempts {p['ai_attempts']}")

            def mean(f):
                return statistics.fmean(float(r[f]) for r in qs)
            unsized = sum(int(float(r['helper_images_unsized'] or 0))
                          + int(float(r.get('helper_images_detail_unknown') or 0)) for r in qs)
            if unsized:
                # Images Weave stored outside the trace: the counted text and
                # the sized images are a lower bound, and no upper bound is set.
                row.update(input_bits_low=mean('input_bits'), input_evidence='bounded',
                           helper_images_unsized=unsized)
            else:
                row.update(input_bits=mean('input_bits'), input_evidence='exact')
            row.update(
                input_characters=mean('counted_chars'), questions_included=len(qs),
                source=f"{NOTE}; https://huggingface.co/datasets/agent-evals/hal_traces file {run_id}_UPLOAD.zip",
                main_agent_characters=mean('main_chars'),
                helper_text_characters=mean('helper_text_chars'),
                helper_image_bits=mean('helper_image_bits'),
                sensor_bits=mean('helper_image_sensor_bits'),
                inspector_characters=mean('inspector_file_chars') + mean('inspector_template_chars'),
                subagent_outside_characters=mean('sub_tool_result_chars'))
        out.append(row)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', nargs='*', default=[])
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--skip-done', action='store_true')
    ap.add_argument('--build-only', action='store_true')
    a = ap.parse_args()
    if not a.build_only:
        lv = levels()
        runs = row_runs()[1] if a.all else a.runs
        done = set()
        if a.skip_done and PERQ.exists():
            with open(PERQ, newline='') as fh:
                done = {r['run_id'] for r in csv.DictReader(fh)}
        for i, run_id in enumerate(runs, 1):
            if run_id in done:
                print(f'skip {run_id} (done)', flush=True)
                continue
            print(f'[{i}/{len(runs)}] {run_id}', flush=True)
            try:
                write_perq(process_run(run_id, lv))
            except (Exception, SystemExit) as exc:  # noqa: BLE001
                print(f'FAIL {run_id}: {exc}', flush=True)
    for r in build():
        if r['input_characters'] != '':
            print(r['point_id'], r['questions_included'], r['input_evidence'],
                  round(r['input_bits'] or r['input_bits_low'], 1), flush=True)


if __name__ == '__main__':
    sys.exit(main())
