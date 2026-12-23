#!/usr/bin/env python3
"""Input size, in characters and bits, of the nine ARC-AGI-3 rows of points.csv.

Standard library only. Two modes, run from anywhere:

    python3 -B dataset/research/task-input/arc3_input.py stream [--filter H:E] [--turns PATH]
    python3 -B dataset/research/task-input/arc3_input.py summarize

`stream` re-streams the public-demo replay recordings of the nine configurations
from https://arcprize.org/api/recordings/<game_id>/<guid> (NDJSON, one line per
environment step), at most three at a time, parsing line by line. Nothing of a
recording is saved. For every line it renders the text the ARC harness sent the
model for that observation, using the harness's own rendering code
(github.com/arcprize/arc-agi-3-benchmarking at eb6b8cd5, benchmarking/agent.py,
`build_frame_content`, `interpolate_frames`, `_get_actions`; benchmarking/base.py,
`is_reset_a_valid_action`, `_forced_action_for_frame`), and keeps only counts.
It appends one row per run to agent-work/derived/task-input/arc3-perrun.csv and
resumes from it. `--turns` additionally writes per-turn counts to PATH (used for
checks only; not a product file).

`summarize` reads that per-run file and the ARC-AGI-3 cost inversion
(agent-work/derived/arc-agi-3/calculations.json), and writes
agent-work/candidates/task-input/arc-agi-3.csv.

What reaches the model from outside, each thing once:
  - the system prompt, once per run;
  - for every recorded step except the last, that step's observation rendered
    as one user message: `State`, `Levels completed`, up to seven animation
    frames (interpolated as the harness does) each as 64 rows of integers, a
    `New Level:` marker on the first observation of a new level, and the
    available-action list. A step whose state is GAME_OVER is rendered and
    buffered without a model call (forced RESET) and reaches the model with
    the next call; the step after the final action ends the run and is never
    sent. Retries of a call resend the same message and are not counted again.
Not counted: the model's own replies and reasoning, the history the Standard
harness re-sends each call, and the Provider Adapter's compaction items.

Conversion: one bit per character of the text the solver was sent.
"""
import concurrent.futures as cf
import csv
import io
import json
import os
from pathlib import Path
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request

REPO = Path(__file__).resolve().parents[3]
RUNS = REPO / 'dataset' / 'research' / 'arc-agi-3' / 'astra-public-demo-runs.csv'
CALC = REPO / 'agent-work' / 'derived' / 'arc-agi-3' / 'calculations.json'
PERRUN = REPO / 'agent-work' / 'derived' / 'task-input' / 'arc3-perrun.csv'
OUT = REPO / 'agent-work' / 'candidates' / 'task-input' / 'arc-agi-3.csv'
NOTE = 'research/task-input/arc-agi-3.md'
TASK_ID = 'solve-one-unseen-arc-agi-3-environment-on-first-exposure'

API = 'https://arcprize.org/api/recordings/{game_id}/{guid}'
UA = 'Mozilla/5.0 (compatible; research-archive)'
BITS_PER_CHAR = 1
MAX_ANIMATION_FRAMES = 7
N_PUBLIC_DEMO = 25
N_SEMI_PRIVATE = 55

# The nine dataset rows: point_id -> (harness, effort).
ROWS = [
    ('game-arcagi3-astra-pa-high', 'provider_adapter', 'high'),
    ('game-arcagi3-astra-pa-max', 'provider_adapter', 'max'),
    ('game-arcagi3-astra-pa-xhigh', 'provider_adapter', 'xhigh'),
    ('game-arcagi3-astra-pa-medium', 'provider_adapter', 'medium'),
    ('game-arcagi3-astra-pa-low', 'provider_adapter', 'low'),
    ('game-arcagi3-astra-pa-none', 'provider_adapter', 'none'),
    ('game-arcagi3-astra-std-max', 'standard', 'max'),
    ('game-arcagi3-astra-std-xhigh', 'standard', 'xhigh'),
    ('game-arcagi3-astra-std-high', 'standard', 'high'),
]
CONFIGS = {(h, e) for _, h, e in ROWS}

# benchmarking/agent.py `_build_system_prompt` (textwrap.dedent keeps the
# trailing newline). The Provider Adapter's stateful adapter sets
# provides_continuous_conversation, which selects the shorter prompt.
SYSTEM_PROMPT = {
    'standard': ('You are playing a game. Your goal is to win. Include any context you '
                 'want to carry forward in your reply, along with the action you want '
                 'to take. The final action mentioned in your reply will be executed '
                 'next turn.\n'),
    'provider_adapter': ('You are playing a game. Your goal is to win. The final action '
                         'mentioned in your reply will be executed next turn.\n'),
}

# arcengine GameAction ids. ACTION6 is the only complex (x, y) action.
ACTION_NAMES = {0: 'RESET', 1: 'ACTION1', 2: 'ACTION2', 3: 'ACTION3', 4: 'ACTION4',
                5: 'ACTION5', 6: 'ACTION6', 7: 'ACTION7'}
COMPLEX = {'ACTION6'}

PERRUN_FIELDS = [
    'session_guid', 'harness', 'effort', 'environment', 'game_id', 'outcome',
    'lines', 'model_calls', 'messages', 'forced_observations', 'system_prompt_chars',
    'message_chars', 'input_characters', 'frame_block_chars', 'frames_sent',
    'frames_raw', 'max_frames_raw', 'messages_1f', 'messages_2f', 'messages_3f',
    'messages_4f', 'messages_5f', 'messages_6f', 'messages_7f', 'new_level_markers',
    'first_message_chars', 'first_call_input_tokens', 'gross_input_tokens',
    'cached_tokens', 'output_tokens', 'bytes',
]
TURN_FIELDS = ['session_guid', 'line', 'state', 'action_taken', 'forced',
               'frames_raw', 'frames_sent', 'message_chars', 'call_input_tokens',
               'call_cached_tokens', 'call_output_tokens']


# --- the harness's rendering, transcribed -----------------------------------

def interpolate_frames(grids):
    n = len(grids)
    target = MAX_ANIMATION_FRAMES
    if n <= target:
        return grids
    indices = [round(i * (n - 1) / (target - 1)) for i in range(target)]
    return [grids[i] for i in indices]


def actions_text(available, previous_action):
    """`_get_actions` + `_build_available_actions_text`.

    RESET is prepended when valid (an action has been taken and the previous
    action was not RESET) and removed when not valid. At every rendered step
    at least one action has been taken, so validity is previous != RESET.
    """
    names = [ACTION_NAMES[a] for a in available]
    reset_valid = previous_action != 'RESET'
    if 'RESET' not in names and reset_valid:
        names.insert(0, 'RESET')
    if not reset_valid:
        names = [n for n in names if n != 'RESET']
    lines = []
    for n in names:
        if n in COMPLEX:
            lines.append(f'- {n} x y  (where x and y are integers 0-63)')
        else:
            lines.append(f'- {n}')
    return '\n'.join(lines)


def build_frame_content(data, new_level):
    """`build_frame_content`. Returns (text, frames_sent, frame_block_chars)."""
    frames = interpolate_frames(data.get('frame') or [])
    parts = [f"State: {data['state']}\nLevels completed: {data['levels_completed']}"]
    block_chars = 0
    for i, frame in enumerate(frames):
        frame_lines = []
        if new_level and i == len(frames) - 1:
            frame_lines += ['', 'New Level:', '']
        frame_lines.append(f'Frame {i}:')
        frame_lines.extend(f'  {row}' for row in frame)
        part = '\n'.join(frame_lines)
        block_chars += len(part)
        parts.append(part)
    prev = ((data.get('action_input') or {}).get('id'))
    parts.append('Available actions:\n' + actions_text(data.get('available_actions') or [], prev))
    return '\n\n'.join(parts), len(frames), block_chars


def usage_of(data):
    raw = (data.get('action_input') or {}).get('reasoning')
    if not raw:
        return None
    try:
        env = json.loads(raw)
    except (ValueError, TypeError):
        return None
    u = env.get('usage') if isinstance(env, dict) else None
    return u if isinstance(u, dict) else None


# --- streaming --------------------------------------------------------------

class AuthRequired(Exception):
    pass


def stream_run(run, turn_writer=None, tries=5):
    url = API.format(game_id=run['game_id'], guid=run['session_guid'])
    for attempt in range(tries):
        try:
            return _stream_once(url, run, turn_writer)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise AuthRequired(f'{exc.code} on {url}') from exc
            err = exc
        except Exception as exc:  # noqa: BLE001 - retry transport errors
            err = exc
        wait = 10 * 2 ** attempt
        print(f"retry {attempt + 1} {run['session_guid']} in {wait}s: {err}", file=sys.stderr)
        time.sleep(wait)
    raise RuntimeError(f"gave up on {run['session_guid']}")


def _stream_once(url, run, turn_writer):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    agg = {k: 0 for k in PERRUN_FIELDS if k not in (
        'session_guid', 'harness', 'effort', 'environment', 'game_id', 'outcome')}
    agg['system_prompt_chars'] = len(SYSTEM_PROMPT[run['harness']])
    agg['first_message_chars'] = ''
    agg['first_call_input_tokens'] = ''
    turns = []
    pending = None          # the previous line's rendered observation
    last_levels = 0
    new_level = False
    last_state = ''
    with urllib.request.urlopen(req, timeout=300) as resp:
        if 'json' not in (resp.headers.get('content-type') or ''):
            raise AuthRequired(f"unexpected content-type {resp.headers.get('content-type')}")
        for line in io.TextIOWrapper(resp, encoding='utf-8'):
            agg['bytes'] += len(line.encode('utf-8'))
            line = line.strip()
            if not line:
                continue
            data = json.loads(line)['data']
            idx = agg['lines']
            agg['lines'] += 1
            u = usage_of(data)
            if u is not None:
                agg['model_calls'] += 1
                agg['gross_input_tokens'] += int(u.get('input_tokens') or 0)
                agg['cached_tokens'] += int((u.get('input_tokens_details') or {}).get('cached_tokens') or 0)
                agg['output_tokens'] += int(u.get('output_tokens') or 0)
                if agg['first_call_input_tokens'] == '':
                    agg['first_call_input_tokens'] = int(u.get('input_tokens') or 0)
            if pending is not None:
                # The previous observation was sent with this line's call (or,
                # if it was GAME_OVER, buffered and sent with the next call).
                if turn_writer is not None and u is not None:
                    turns[-1]['call_input_tokens'] = u.get('input_tokens')
                    turns[-1]['call_cached_tokens'] = (u.get('input_tokens_details') or {}).get('cached_tokens')
                    turns[-1]['call_output_tokens'] = u.get('output_tokens')
            # Render this line's observation; it is sent unless this is the last line.
            lc = int(data.get('levels_completed') or 0)
            if lc > last_levels:
                last_levels = lc
                new_level = True
            text, nsent, block = build_frame_content(data, new_level)
            marker = new_level and nsent > 0
            nraw = len(data.get('frame') or [])
            pending = dict(chars=len(text), nsent=nsent, nraw=nraw, block=block,
                           marker=marker, state=data['state'])
            last_state = data['state']
            # Commit the observation tentatively; the final line is removed below.
            agg['messages'] += 1
            agg['message_chars'] += len(text)
            agg['frame_block_chars'] += block
            agg['frames_sent'] += nsent
            agg['frames_raw'] += nraw
            agg['max_frames_raw'] = max(agg['max_frames_raw'], nraw)
            if 1 <= nsent <= 7:
                agg[f'messages_{nsent}f'] += 1
            agg['new_level_markers'] += int(marker)
            if data['state'] == 'GAME_OVER':
                agg['forced_observations'] += 1
            if agg['first_message_chars'] == '':
                agg['first_message_chars'] = len(text)
            if marker:
                new_level = False
            if turn_writer is not None:
                turns.append({'session_guid': run['session_guid'], 'line': idx,
                              'state': data['state'],
                              'action_taken': (data.get('action_input') or {}).get('id'),
                              'forced': int(data['state'] == 'GAME_OVER'),
                              'frames_raw': nraw, 'frames_sent': nsent,
                              'message_chars': len(text)})
    # The last line is the observation after the final action: never sent.
    if pending is not None:
        p = pending
        agg['messages'] -= 1
        agg['message_chars'] -= p['chars']
        agg['frame_block_chars'] -= p['block']
        agg['frames_sent'] -= p['nsent']
        agg['frames_raw'] -= p['nraw']
        if 1 <= p['nsent'] <= 7:
            agg[f'messages_{p["nsent"]}f'] -= 1
        agg['new_level_markers'] -= int(p['marker'])
        if p['state'] == 'GAME_OVER':
            agg['forced_observations'] -= 1
        if turns:
            turns.pop()
    agg['input_characters'] = agg['system_prompt_chars'] + agg['message_chars']
    row = {k: run[k] for k in ('session_guid', 'harness', 'effort', 'environment', 'game_id')}
    row['outcome'] = last_state
    row.update(agg)
    if turn_writer is not None:
        turn_writer('rows', turns)
    return row


def cmd_stream(args):
    filt, turns_path = None, None
    while args:
        if args[0] == '--filter':
            filt, args = args[1], args[2:]
        elif args[0] == '--turns':
            turns_path, args = args[1], args[2:]
        else:
            raise SystemExit(__doc__)
    runs = [r for r in csv.DictReader(open(RUNS, newline='', encoding='utf-8'))
            if (r['harness'], r['effort']) in CONFIGS]
    if filt:
        runs = [r for r in runs if f"{r['harness']}:{r['effort']}" == filt]
    done = set()
    if PERRUN.exists():
        with open(PERRUN, newline='', encoding='utf-8') as fh:
            done = {r['session_guid'] for r in csv.DictReader(fh)}
    todo = [r for r in runs if r['session_guid'] not in done]
    PERRUN.parent.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    new = not PERRUN.exists()
    fh = open(PERRUN, 'a', newline='', encoding='utf-8')
    w = csv.DictWriter(fh, fieldnames=PERRUN_FIELDS)
    if new:
        w.writeheader()
        fh.flush()
    tfh = tw = None
    if turns_path:
        tnew = not os.path.exists(turns_path)
        tfh = open(turns_path, 'a', newline='', encoding='utf-8')
        tw = csv.DictWriter(tfh, fieldnames=TURN_FIELDS)
        if tnew:
            tw.writeheader()

    def turn_writer(kind, payload):
        if kind == 'rows':
            with lock:
                tw.writerows(payload)
                tfh.flush()

    t0 = time.time()
    count = [0, 0]
    stop = threading.Event()

    def work(run):
        if stop.is_set():
            return None
        return stream_run(run, turn_writer if tw else None)

    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(work, r): r for r in todo}
        for fut in cf.as_completed(futs):
            r = futs[fut]
            try:
                row = fut.result()
            except AuthRequired as exc:
                stop.set()
                print(f'STOP: recordings endpoint refused access: {exc}', file=sys.stderr)
                for f in futs:
                    f.cancel()
                break
            if row is None:
                continue
            with lock:
                w.writerow(row)
                fh.flush()
            count[0] += 1
            count[1] += row['bytes']
            print(f"{count[0]}/{len(todo)} {r['harness']}/{r['effort']}/{r['environment']} "
                  f"lines={row['lines']} calls={row['model_calls']} msgs={row['messages']} "
                  f"chars={row['input_characters']} {count[1] / 1e9:.2f} GB "
                  f"{time.time() - t0:.0f}s", file=sys.stderr, flush=True)
    fh.close()
    if tfh:
        tfh.close()


# --- summary ----------------------------------------------------------------

def cmd_summarize():
    runs = list(csv.DictReader(open(PERRUN, newline='', encoding='utf-8')))
    calc = json.load(open(CALC, encoding='utf-8'))['configurations']
    out_rows = []
    print('| Point | Runs | Turns/env mean | Turns/env median | Frames/turn mean | '
          'Share of turns 1/2-6/7 frames | New chars/env, public-demo mean | '
          'New chars per gross input token | Semi-private gross input/env | Row chars/env |')
    for point, h, e in ROWS:
        sel = [r for r in runs if r['harness'] == h and r['effort'] == e]
        if len(sel) != N_PUBLIC_DEMO:
            raise SystemExit(f'{h}/{e}: {len(sel)} runs, expected {N_PUBLIC_DEMO}')
        msgs = [int(r['messages']) for r in sel]
        chars = [int(r['input_characters']) for r in sel]
        tot_msgs = sum(msgs)
        frames = sum(int(r['frames_sent']) for r in sel)
        hist = [sum(int(r[f'messages_{k}f']) for r in sel) for k in range(1, 8)]
        gross = sum(int(r['gross_input_tokens']) for r in sel)
        ratio = sum(chars) / gross
        sp_gross = calc[f'{h}|{e}']['per_environment']['gross_input_tokens']
        row_chars = ratio * sp_gross
        print(f'| {point} | {len(sel)} | {tot_msgs / len(sel):.1f} | {statistics.median(msgs):.0f} | '
              f'{frames / tot_msgs:.3f} | {hist[0] / tot_msgs:.3f}/{sum(hist[1:6]) / tot_msgs:.3f}/'
              f'{hist[6] / tot_msgs:.3f} | {sum(chars) / len(sel):.0f} | {ratio:.5f} | '
              f'{sp_gross:.0f} | {row_chars:.0f} |')
        out_rows.append({
            'point_id': point, 'task_id': TASK_ID, 'input_type': 'variable',
            'input_characters': row_chars, 'input_bits': row_chars * BITS_PER_CHAR,
            'input_bits_low': '', 'input_bits_high': '', 'input_evidence': 'transferred',
            'runs_included': len(sel),
            'source': f'{NOTE}; research/arc-agi-3.md',
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    print(f'wrote {OUT}')


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('stream', 'summarize'):
        raise SystemExit(__doc__)
    if sys.argv[1] == 'stream':
        cmd_stream(sys.argv[2:])
    else:
        cmd_summarize()
