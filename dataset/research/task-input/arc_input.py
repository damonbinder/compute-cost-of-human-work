#!/usr/bin/env python3
"""Input size, in characters and bits, of the ARC rows of points.csv.

Standard library only. Run from anywhere:

    python3 -B dataset/research/task-input/arc_input.py

It reads the public ARC-AGI-1 and ARC-AGI-2 evaluation grids from GitHub archives
at pinned commits, in memory (nothing is saved), rebuilds the exact ARC Prize
harness prompt for every puzzle, checks the rebuilt prompts against every
retained prompt (character for character where the text is retained, SHA256
where only its hash is), applies each row's own human-session weights, and
writes agent-work/candidates/task-input/arc.csv. It never writes to the dataset
CSVs.

Conversion: one bit per character of the text the solver was sent.
"""
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

REPO = Path(__file__).resolve().parents[3]
DERIVED = REPO / 'agent-work' / 'derived'
SOURCES = REPO / 'agent-work' / 'sources'
OUT = REPO / 'agent-work' / 'candidates' / 'task-input' / 'arc.csv'
NOTE = 'research/task-input/arc.md'

ARC1 = ('fchollet/ARC-AGI', '399030444e0ab0cc8b4e199870fb20b863846f34')
ARC2 = ('arcprize/ARC-AGI-2', 'f3283f727488ad98fe575ea6a5ac981e4a188e49')

BITS_PER_CHAR = 1


def fetch_eval(repo, commit):
    url = f'https://codeload.github.com/{repo}/zip/{commit}'
    req = urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})
    data = urllib.request.urlopen(req, timeout=120).read()
    z = zipfile.ZipFile(io.BytesIO(data))
    tasks = {}
    for name in z.namelist():
        if '/data/evaluation/' in name and name.endswith('.json'):
            tasks[Path(name).stem] = json.loads(z.read(name))
    return tasks


def grid(g):
    return json.dumps(g)  # '[[0, 0, 8], [..]]', identical to the harness's rendering


def build_prompt(task, test_index):
    """The ARC Prize benchmarking-harness prompt, as retained in the run files."""
    s = ('You are participating in a puzzle solving competition. You are an expert at '
         'solving puzzles.\n\nBelow is a list of input and output pairs with a pattern. '
         'Your goal is to identify the pattern or transformation in the training examples '
         'that maps the input to the output, then apply that pattern to the test input to '
         'give a final output.\n\nRespond in the format of the training output examples\n\n'
         '--Training Examples--\n')
    for i, ex in enumerate(task['train']):
        s += (f'--Example {i}-- \n\n INPUT: \n\n{grid(ex["input"])}\n\n'
              f'OUTPUT: \n\n{grid(ex["output"])}\n\n')
    s += ('\n--End of Training Examples--\n\n--Test Input--\n'
          f'{grid(task["test"][test_index]["input"])}\n--End of Test Input--\n\nYour response:')
    return s


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def weighted(cases, chars):
    """cases: {(task, test_index): n}. Returns weighted mean characters, sessions."""
    n = sum(cases.values())
    return sum(w * chars[c] for c, w in cases.items()) / n, n


def main():
    arc1 = fetch_eval(*ARC1)
    arc2 = fetch_eval(*ARC2)
    assert len(arc1) == 400 and len(arc2) == 120
    chars1 = {(t, i): len(build_prompt(v, i)) for t, v in arc1.items() for i in range(len(v['test']))}
    chars2 = {(t, i): len(build_prompt(v, i)) for t, v in arc2.items() for i in range(len(v['test']))}
    report = collections.OrderedDict()

    # --- Verification 1: full retained prompt text (ARC-AGI-2 run files) ---
    full = collections.Counter()
    for path in sorted((SOURCES / 'arc-expansion').glob('*/*.json')):
        for pair in json.loads(path.read_text()):
            for slot in ('attempt_1', 'attempt_2'):
                a = pair.get(slot)
                if not a or not a.get('metadata'):
                    continue
                m = a['metadata']
                users = [c['message']['content'] for c in m['choices'] if c['message']['role'] == 'user']
                assert len(users) == 1
                task = arc2[m['task_id']]
                hits = [i for i in range(len(task['test'])) if build_prompt(task, i) == users[0]]
                assert len(hits) == 1, (path, slot)
                full['exact'] += 1
    report['retained_prompts_matched_exactly'] = full['exact']

    # --- Verification 2 and weights: ARC-AGI-1 rows (hash-checked) ---
    v1_files = {
        'arc-v1/calculations.json': 'research/arc-v1/arc-v1.md',
        'arc-v1-expansion/calculations.json': 'research/arc-v1-expansion/arc-v1-expansion.md',
        'arc-modern/calculations-v1-first.json': 'research/arc-modern/arc-modern-v1-first.md',
        'arc-modern/calculations-v1-remaining.json': 'research/arc-modern/arc-modern-remaining.md',
    }
    with (REPO / 'dataset' / 'points.csv').open(newline='') as f:
        points = {r['point_id']: r for r in csv.DictReader(f)}
    arc_rows = [p for p, r in points.items() if 'ARC' in r['source_dataset']]
    rows = {}
    hashes = collections.Counter()
    unweighted400 = sum(chars1[(t, 0)] for t in arc1) / 400
    report['arc1_unweighted_400_first_test_chars'] = unweighted400
    all_sessions = None
    for rel, note in v1_files.items():
        d = json.loads((DERIVED / rel).read_text())
        sessions = d['human_sessions']
        if all_sessions is None:
            all_sessions = {t: len(s) for t, s in sessions.items()}
        for p in d['points']:
            for t, v in p['included'].items():
                for r in v['responses']:
                    ok = sha(build_prompt(arc1[t], r['actual_index'])) == r['prompt_sha256']
                    hashes[(p['point_id'], ok)] += 1
            if p['point_id'] not in points:
                continue
            cases = {(t, 0): len(sessions[t]) for t in p['included']}
            mean, n = weighted(cases, chars1)
            assert n == p['human_attempts'] == int(points[p['point_id']]['human_attempts'])
            rows[p['point_id']] = dict(chars=mean, n=n, puzzles=len(cases), note=note,
                                       tools='tools' in json.dumps([r['kwargs'] for v in p['included'].values() for r in v['responses']]))
    all_mean, all_n = weighted({(t, 0): n for t, n in all_sessions.items()}, chars1)
    report['arc1_weighted_400_first_test_chars'] = (all_mean, all_n)

    # --- ARC-AGI-2 rows ---
    v2_pairs = {
        'reas-arcagi-v2-gpt52-xhigh': ('arc/verified-pairs.json', 'research/arc/arc.md'),
        'reas-arcagi-v2-gpt52-high': ('arc-settings/high/verified-pairs.json', 'research/arc-settings/arc-settings.md'),
        'reas-arcagi-v2-opus46-max': ('arc-expansion/claude-opus-4-6-thinking-120K-max/verified-pairs.json', 'research/arc-expansion/arc-expansion.md'),
        'reas-arcagi-v2-gpt54-high': ('arc-expansion/gpt-5-4-high/verified-pairs.json', 'research/arc-expansion/arc-expansion.md'),
    }
    union = {}
    for f in sorted(DERIVED.glob('arc*/**/verified-pairs.json')):
        for c in json.loads(f.read_text()):
            if c['human_n'] > 0:
                key = (c['task_id'], c['test_index'])
                assert union.setdefault(key, c['human_n']) == c['human_n']
    v2_own = {}
    for pid, (rel, note) in v2_pairs.items():
        sel = {(c['task_id'], c['test_index']): c['human_n'] for c in json.loads((DERIVED / rel).read_text())
               if c['complete_two'] and c['human_n'] > 0}
        summary = json.loads((DERIVED / rel).with_name('summary.json').read_text())
        assert sum(sel.values()) == summary['human_attempts']
        v2_own[pid] = (sel, note, False)
    c2 = json.loads((DERIVED / 'arc-modern' / 'calculations-v2.json').read_text())
    for p in c2['points']:
        sel = {(c['task_id'], c['test_index']): c['human_n'] for c in p['included']}
        assert sum(sel.values()) == p['human_attempts']
        for c in p['included']:
            for r in c['responses']:
                ok = sha(build_prompt(arc2[c['task_id']], r['actual_index'])) == r['prompt_sha256']
                hashes[(p['point_id'], ok)] += 1
        tools = 'tools' in json.dumps([r['kwargs'] for c in p['included'] for r in c['responses']])
        v2_own[p['point_id']] = (sel, 'research/arc-modern/arc-modern-remaining.md', tools)
    task_mean, task_n = weighted(union, chars2)
    assert task_n == 1240 and len(union) == 161
    report['arc2_task_level'] = dict(cases=len(union), tasks=len({t for t, _ in union}), views=task_n, chars=task_mean)
    report['arc2_row_own'] = {}
    for pid, (sel, note, tools) in v2_own.items():
        mean, n = weighted(sel, chars2)
        report['arc2_row_own'][pid] = dict(cases=len(sel), views=n, chars=mean)
        rows[pid] = dict(chars=task_mean, n=task_n, puzzles=len(union), note=note, tools=tools,
                         own=mean)
    report['hash_checks'] = {f'{k[0]}|{"match" if k[1] else "MISMATCH"}': v for k, v in sorted(hashes.items())}
    assert not any(not ok for (_, ok) in hashes if (_ in points)), 'prompt hash mismatch on a dataset row'

    # --- ARC-AGI-3: options only, nothing goes in the CSV ---
    a3 = json.loads((DERIVED / 'arc-agi-3' / 'calculations.json').read_text())
    frame_chars = 12608          # one rendered 64x64 frame block, research/arc-agi-3.md "The two harnesses"
    frame_pixel_bits = 64 * 64 * 4   # 16 colours = 4 bits per cell
    a3_map = {'game-arcagi3-astra-' + ('pa-' if h == 'provider_adapter' else 'std-') + e: k
              for k in a3['configurations'] for h, e in [k.split('|')]}
    report['arc3'] = {}
    for pid in arc_rows:
        if pid not in a3_map:
            continue
        cfg = a3['configurations'][a3_map[pid]]
        gross = cfg['scenarios']['central']['gross_input_tokens'] / a3['constants']['n_semi_private']
        ctx = cfg['donor_public_demo']['mean_context_tokens_per_call']
        calls = gross / ctx
        report['arc3'][pid] = dict(
            gross_input_tokens_per_env=gross, mean_context_per_call=ctx, calls_per_env=calls,
            new_frames_text_1_per_turn=calls * frame_chars, new_frames_text_7_per_turn=calls * 7 * frame_chars,
            pixels_bits_1_per_turn=calls * frame_pixel_bits, pixels_bits_7_per_turn=calls * 7 * frame_pixel_bits,
            donor_calls_per_run=cfg['donor_public_demo']['model_calls'] / cfg['donor_public_demo']['runs'])

    # --- CSV ---
    cols = ['point_id', 'task_id', 'input_characters', 'input_bits', 'input_bits_low', 'input_bits_high',
            'input_evidence', 'puzzles_included', 'source']
    out = []
    for pid in arc_rows:
        r = points[pid]
        row = dict.fromkeys(cols, '')
        row.update(point_id=pid, task_id=r['task_id'])
        if pid in rows:
            x = rows[pid]
            row['puzzles_included'] = x['puzzles']
            row['source'] = f'{NOTE}; {x["note"]}'
            if not x['tools']:
                row['input_characters'] = repr(x['chars'])
                row['input_bits'] = repr(x['chars'] * BITS_PER_CHAR)
                row['input_evidence'] = 'exact'
        else:
            row['puzzles_included'] = a3['constants']['n_semi_private']
            row['source'] = f'{NOTE}; research/arc-agi-3.md'
        out.append(row)
    with OUT.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator='\r\n')
        w.writeheader()
        w.writerows(out)
    report['rows'] = {pid: {k: v for k, v in x.items()} for pid, x in rows.items()}
    print(json.dumps(report, indent=1, default=str))


if __name__ == '__main__':
    main()
