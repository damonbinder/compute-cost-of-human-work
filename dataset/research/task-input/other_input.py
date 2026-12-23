#!/usr/bin/env python3
"""Input size, in characters and bits, of the remaining research, administrative, writing,
mathematics and memory rows of points.csv (everything in those five categories that the
other task-input scripts do not cover, less the Terminal-Bench, SWE-Marathon, METR, Epoch and
GAIA sources).

    python3 -I -B dataset/research/task-input/other_input.py

Python 3.9+ with pandas (for the GDPval parquet only). Reads retained copies under
agent-work/sources/ where they exist and otherwise reads pinned public files into memory; it
saves nothing it downloads. Writes agent-work/candidates/task-input/other.csv (one line per row
in scope, blank where no value is established) and prints per-source detail to stdout. It
never writes to the dataset CSVs.

Rules applied (shared brief): text is 1 bit per character of the text sent; chat-template
markers are not counted; each thing counts once; the model's own outputs fed back do not
count; tool results, environment and simulator responses, harness text and tool definitions do.
Non-text input is samples x bit depth as the source stores it, with the network-input figure in
input_bits and the sensor/file figure in sensor_bits where fixed preprocessing sits between.
The derivation is in dataset/research/task-input/other.md.
"""

import ast
import csv
import gzip
import io
import json
import statistics
import sys
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SRC = REPO / 'agent-work' / 'sources'
DERIVED = REPO / 'agent-work' / 'derived'
POINTS = REPO / 'dataset' / 'points.csv'
OUT = REPO / 'agent-work' / 'candidates' / 'task-input' / 'other.csv'
NOTE = 'research/task-input/other.md'

UA = {'User-Agent': 'task-input-counter/1.0'}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
        return r.read()


def log(*a):
    print(*a, flush=True)


ROWS = {}   # point_id -> dict of output fields


def put(pid, **kw):
    assert pid not in ROWS, pid
    ROWS[pid] = kw


# ---------------------------------------------------------------------------
# Scope: the rows this script answers for
# ---------------------------------------------------------------------------
CATS = {'research_analysis', 'administrative_operational', 'writing_media',
        'mathematics_puzzles', 'memory_recall'}
EXCLUDED_SOURCES = {'Terminal-Bench 4.0 official leaderboard',
                    'Terminal-Bench-Science 0.1 official leaderboard', 'SWE-Marathon v1.1',
                    'Epoch AI benchmarks', 'GAIA, HAL agent traces'}


def scope():
    done = set()
    for f in (REPO / 'agent-work' / 'candidates' / 'task-input').glob('*.csv'):
        if f.name == OUT.name:
            continue
        with f.open(newline='') as h:
            done |= {r['point_id'] for r in csv.DictReader(h)}
    with POINTS.open(newline='') as h:
        rows = [r for r in csv.DictReader(h)
                if r['task_category'] in CATS and r['point_id'] not in done
                and r['source_dataset'] not in EXCLUDED_SOURCES
                and not r['source_dataset'].startswith('METR')]
    return rows


# ---------------------------------------------------------------------------
# Non-language systems
# ---------------------------------------------------------------------------
def modelangelo():
    # EMDB entry EMD-27755 (https://www.ebi.ac.uk/emdb/api/entry/map/EMD-27755): CCP4 map,
    # 320 x 320 x 320 voxels, "IMAGE STORED AS FLOATING POINT NUMBER (4 BYTES)", 0.83 A spacing.
    sensor_voxels, bits_per_voxel = 320 ** 3, 32
    # research/robotics-science/modelangelo.md: historical preprocessing resamples the cubic
    # grid to about 1.5 A, giving 178^3; the 512 overlapping 64^3 tiles reread that grid.
    network_voxels = 178 ** 3
    # Protein sequence supplied with the map: 495 residues (same note), one-letter codes.
    sequence_chars = 495
    sensor = sensor_voxels * bits_per_voxel + sequence_chars
    network = network_voxels * bits_per_voxel + sequence_chars
    put('sci-cryoem-model-build', input_type='fixed', input_characters=sequence_chars,
        input_bits=network, input_evidence='stated_format', network_input_bits=network,
        sensor_bits=sensor,
        units_included='resampled 178^3 float32 density map once (tile overlap not recounted) '
                       '+ 495-residue sequence at 1 bit/char; sensor = deposited 320^3 float32 map + sequence',
        source=NOTE + '#modelangelo')
    log('ModelAngelo network', network, 'sensor', sensor)


def gnome():
    # The released Ta10AlGaSi4 CIF the row screens (retained copy of the authors' file).
    cif = (SRC / 'robotics-science' / 'Ta10AlGaSi4.CIF').read_text()
    n = len(cif)
    put('sci-crystal-stability-gnome', input_type='fixed', input_characters=n, input_bits=n,
        input_evidence='counted_from_task_files',
        units_included='the candidate structure file (CIF text) at 1 bit/char; the graph the '
                       'network builds from it and the 20 volume augmentations are derived, not new input',
        source=NOTE + '#gnome')
    log('GNoME CIF chars', n)


def ariane():
    # circuit_training/environment/observation_config.py at 532801b:
    # max_num_nodes 4700, max_num_edges 28400, max_grid_size 128; Box spaces default float32,
    # int32 where stated.
    N, E, G = 4700, 28400, 128
    static_vals = 10 + 3 * E + N + 3 * N        # 10 metadata scalars; adj_i, adj_j, adj_weight;
                                                # edge_counts; node_types, macros_w, macros_h
    dynamic_vals = 3 * N + 1 + G * G            # locations_x, locations_y, is_node_placed,
                                                # current_node, mask
    static_bits, dynamic_bits = static_vals * 32, dynamic_vals * 32
    # research/robotics-science/ariane.md: 204,800 accepted + 100,000 assumed discarded
    # collection episodes + 200 assumed evaluation episodes; sequence length 134 (133 macro
    # placements plus the terminal observation).
    episodes, obs_per_episode = 204_800 + 100_000 + 200, 134
    network = static_bits + episodes * obs_per_episode * dynamic_bits
    # Files the environment reads: test_data/ariane/netlist.pb.txt (14,279,864 bytes) and
    # initial.plc (51,886 bytes), both ASCII text, sizes from the GitHub tree at 532801b.
    netlist_chars = 14_279_864 + 51_886
    sensor = netlist_chars + episodes * obs_per_episode * dynamic_bits
    put('sci-chip-floorplan-ariane-2022', input_type='fixed', input_bits=network,
        input_evidence='stated_format', network_input_bits=network, sensor_bits=sensor,
        units_included='static netlist observation once (float32/int32 padded arrays) + one '
                       'dynamic observation per placement step over 305,000 episodes x 134 steps; '
                       'sensor = netlist and initial placement files as text + the same step stream',
        source=NOTE + '#chip-placement')
    log('Ariane static bits', static_bits, 'dynamic bits/step', dynamic_bits, 'network', network,
        'sensor', sensor)


def vits():
    # VITS filelists at the pinned commit; the five demo excerpts by LJ ID.
    base = ('https://raw.githubusercontent.com/jaywalnut310/vits/'
            '2e561ba58618d021b5b8323d3765880f7e0ecfdb/filelists/')
    ids = ['LJ003-0011', 'LJ016-0117', 'LJ001-0096', 'LJ031-0189', 'LJ002-0171']
    out = {}
    for f in ['ljs_audio_text_test_filelist.txt', 'ljs_audio_text_test_filelist.txt.cleaned']:
        total = 0
        for line in fetch(base + f).decode('utf-8').splitlines():
            path, text = line.split('|', 1)
            if any(i in path for i in ids):
                total += len(text)
        out[f] = total
    raw, phon = out['ljs_audio_text_test_filelist.txt'], out['ljs_audio_text_test_filelist.txt.cleaned']
    assert phon == 720, phon   # matches the vits note's 720 cleaned symbols
    put('speech-vits-ljs-five-excerpts', input_type='fixed', input_characters=phon,
        input_bits=phon, input_evidence='counted_from_task_files', network_input_bits=phon,
        sensor_bits=raw,
        units_included='five excerpts as the cleaned phoneme strings the text encoder reads '
                       '(blank tokens not counted); sensor = the five normalized English texts',
        source=NOTE + '#vits')
    log('VITS phoneme chars', phon, 'raw text chars', raw)


# ---------------------------------------------------------------------------
# Single-prompt and fixed text
# ---------------------------------------------------------------------------
def noy_zhang():
    # Rendered task prompts retained with each unique ChatGPT answer by the noy-zhang
    # recompute (agent-work/derived/noy-zhang/task-texts.json, from the OSF replication
    # package). The pasted request strings and ChatGPT's hidden system message are unavailable.
    texts = json.loads((DERIVED / 'noy-zhang' / 'task-texts.json').read_text())
    summary = json.loads((DERIVED / 'noy-zhang' / 'summary.json').read_text())
    cells = {('HR professional', 'A'): 'noy-zhang-hr-vr-email',
             ('HR professional', 'B'): 'noy-zhang-hr-reorganization-email',
             ('data analyst', 'A'): 'noy-zhang-churn-analysis-plan',
             ('data analyst', 'B'): 'noy-zhang-notification-analysis-plan',
             ('grant writer', 'A'): 'noy-zhang-vr-gym-cover-letter',
             ('grant writer', 'B'): 'noy-zhang-ai-tutor-cover-letter',
             ('manager', 'A'): 'noy-zhang-manager-vr-email',
             ('manager', 'B'): 'noy-zhang-manager-reorganization-email',
             ('marketer', 'A'): 'noy-zhang-smartbike-press-release',
             ('marketer', 'B'): 'noy-zhang-ar-glasses-press-release'}
    tokens = {(s['occupation'], s['task']): s['tokens'] for s in summary}
    with POINTS.open(newline='') as h:
        pt = {r['point_id']: r for r in csv.DictReader(h)}
    for cell, pid in cells.items():
        assert abs(float(pt[pid]['tokens']) - tokens[cell]) < 1e-6, pid
        # The rendered survey text opens with the page heading "Task "; it is dropped so the
        # figure stays a lower bound whether or not the authors' paste included it.
        lens = [len(x['prompt']) - (5 if x['prompt'].startswith('Task ') else 0)
                for x in texts if (x['occupation'], x['task']) == cell]
        low = statistics.mean(lens)
        put(pid, input_type='fixed', input_bits_low=low, input_evidence='bounded',
            units_included=f'low = the task prompt alone, mean over the {len(lens)} answers; '
                           'ChatGPT system message undocumented',
            source=NOTE + '#noy-and-zhang')
        log('Noy-Zhang', pid, len(lens), low)


def human_memory():
    # Exact recall prompts logged with each Llama 3 8B attempt (C1, full story).
    url = ('https://raw.githubusercontent.com/nickatomlin/simulating-memory/'
           '431474a92c1993c7d10e1e4ac4034f6a26be8903/runs/prompting/'
           'meta-llama_llama-3-8b-instruct/tasks/semantic_story_recall.jsonl')
    recs = [json.loads(l) for l in fetch(url).decode('utf-8').splitlines() if l.strip()]
    calc = json.loads((DERIVED / 'human-memory' / 'calculations.json').read_text())['stories']
    pids = {'Baseball': 'memo-story-baseball-llama3-8b-taskpr',
            'Eyespy': 'memo-story-eyespy-llama3-8b-taskpr',
            'Pieman': 'memo-story-pieman-llama3-8b-taskpr',
            'Oregon Trail': 'memo-story-oregon-trail-llama3-8b-taskpr'}
    for story, pid in pids.items():
        reps = set(calc[story]['ai_repeats'])
        sel = [r for r in recs if r['story_name'] == story and r['condition'] == 'C1'
               and r['repeat_index'] in reps]
        assert len(sel) == calc[story]['ai_n'] == len(reps), (story, len(sel))
        lens = [len(r['recall_prompt']) for r in sel]
        m = statistics.mean(lens)
        put(pid, input_type='fixed', input_characters=m, input_bits=m, input_evidence='exact',
            units_included=f'logged recall prompt (instruction + full story), mean over {len(sel)} '
                           'attempts; no system message; chat markers not counted',
            source=NOTE + '#human-memory-simulation')
        log('Memory', story, len(sel), min(lens), max(lens), m)


def memorization():
    # Speicher et al. (2024) v1, sections 2-3: one uniformly random 1,024-symbol a/b string,
    # one character per position; 100 epochs over it. The string itself is not released.
    n = 1024
    put('memo-binary-1024-llama2-13b', input_type='fixed', input_characters=n, input_bits=n,
        input_evidence='stated_format',
        units_included='the 1,024-character training string once (100 passes; BOS not counted); '
                       '10 held-out monitoring strings excluded, see note',
        source=NOTE + '#random-string-memorization')


def crossword():
    # The released puzzle file (retained copy of master/solver/Mar2321.puz at 3dc64ad).
    data = (SRC / 'crossword-bp' / 'master' / 'solver' / 'Mar2321.puz').read_bytes()
    w, h = data[44:46]
    n = int.from_bytes(data[46:48], 'little')
    fields = data[52 + 2 * w * h:].split(b'\0')
    clues = [x.decode('latin1') for x in fields[3:3 + n]]
    assert n == 76 and w == h == 15
    clue_chars = sum(len(c) for c in clues)
    layout = w * h   # one character per cell, black or open; the solution letters are not input
    total = clue_chars + layout
    put('crossword-nyt-2021-03-23-berkeley-bp', input_type='fixed', input_characters=total,
        input_bits=total, input_evidence='counted_from_task_files',
        units_included='76 clue texts + the 15x15 black/open grid layout at one character per cell; '
                       'prebuilt answer index not counted',
        source=NOTE + '#berkeley-crossword-solver')
    log('Crossword clues', clue_chars, 'layout', layout)


def taxcalc():
    root = SRC / 'taxcalcbench' / 'selected-original' / 'tax_calc_bench'
    tree = ast.parse((root / 'tax_return_generation_prompt.py').read_text())
    template = next(ast.literal_eval(node.value) for node in ast.walk(tree)
                    if isinstance(node, ast.Assign)
                    and any(getattr(t, 'id', None) == 'TAX_RETURN_GENERATION_PROMPT' for t in node.targets))
    cases = {'single-w2-balance-due-no-state-income-tax': ['admin-taxcalc2024-single-w2-flash',
                                                          'admin-taxcalc2024-single-w2-sonnet4'],
             'hoh-multiple-w2-box12-codes': ['admin-taxcalc2024-hoh-box12-flash',
                                             'admin-taxcalc2024-hoh-box12-sonnet4']}
    for case, pids in cases.items():
        data = json.loads((root / 'ty24' / 'test_data' / case / 'input.json').read_text())
        prompt = template.format(tax_year='2024', input_data=json.dumps(data))
        for pid in pids:
            put(pid, input_type='fixed', input_characters=len(prompt), input_bits=len(prompt),
                input_evidence='counted_from_task_files',
                units_included='the single user message (instructions + serialized taxpayer JSON); '
                               'four identical repeats counted once',
                source=NOTE + '#taxcalcbench')
        log('TaxCalc', case, len(prompt))


def retrodfm():
    # Appendix A of arXiv 2507.17448v1, inference prompt format; the Figure 2B product SMILES
    # is shown only as a drawing, so it is not counted.
    template = ('<SMILES> {input_smiles} </SMILES> Given the product SMILES, your task is to '
                'predict the reactants SMILES using your experienced chemical Retrosynthesis '
                'knowledge. Please reason step by step, and put your final answer within '
                '<answer> answer here </answer>.')
    low = len(template.replace('{input_smiles}', ''))
    put('sci-retrosynth-llm', input_type='fixed', input_bits_low=low, input_evidence='bounded',
        units_included='low = the published prompt template without the product SMILES',
        source=NOTE + '#retrodfm-r')
    log('RetroDFM-R template chars', low)


def tcia():
    # Supplement S2: the Self-Guided prompt "Children monochromatic drawing" with the shape
    # supplied through Canny ControlNet; the shape image's resolution is not stated.
    prompt = 'Children monochromatic drawing'
    put('writing-tcia-self-guided-sdxl', input_type='fixed', input_bits_low=len(prompt),
        input_evidence='bounded',
        units_included='low = the text prompt only; the shape image (via Canny ControlNet) is '
                       'not counted because its resolution is not stated',
        source=NOTE + '#tcia-visual-creativity')


def sketchagent():
    base = ('https://raw.githubusercontent.com/yael-vinker/SketchAgent/'
            '14c4043064e91a0b2823718e4831b727e3c506d7/')
    tree = ast.parse(fetch(base + 'prompts.py').decode('utf-8'))
    v = {x.targets[0].id: ast.literal_eval(x.value) for x in tree.body
         if isinstance(x, ast.Assign) and isinstance(x.targets[0], ast.Name)}
    cats = fetch('https://raw.githubusercontent.com/googlecreativelab/quickdraw-dataset/'
                 '5fe6c0a910b3732bc3db7639d3c9e7c287617f2f/categories.txt').decode().splitlines()
    cats = [c for c in cats if c]
    assert len(cats) == 345
    system = v['system_prompt'].format(res=50)        # gen_sketch.py default --res 50
    def total(concept):
        return len(system) + len(v['sketch_first_prompt'].format(concept=concept,
                                                                 gt_sketches_str=v['gt_example']))
    lo, hi = min(cats, key=len), max(cats, key=len)
    put('writing-sketchagent-quickdraw-sonnet35', input_type='fixed',
        input_bits_low=total(lo), input_bits_high=total(hi), input_evidence='bounded',
        units_included='system prompt + first user prompt with the worked example; the concept name '
                       '(3 occurrences) bounded by the shortest and longest QuickDraw category; no image sent',
        source=NOTE + '#sketchagent')
    log('SketchAgent', len(system), total(lo), total(hi), lo, hi)


def booookscore_coherence():
    base = ('https://raw.githubusercontent.com/lilakk/BooookScore/'
            '094bf69bc55317b728b4b2bb679c287e0176ae6c/')
    template = fetch(base + 'prompts/get_annotations.txt').decode('utf-8')
    fixed = len(template.format('', ''))
    for kind, pid in [('hier', 'lang-book-coherence-gpt4-hier'), ('inc', 'lang-book-coherence-gpt4-inc')]:
        summaries = json.loads(fetch(base + f'summaries/gpt4-4096-{kind}-cleaned.json'))
        annots = json.loads(fetch(base + f'annotations/gpt4-4096-{kind}.json'))
        books = sorted(annots)          # the 98 annotated books the compute row averages
        assert len(books) == 98
        lens = [fixed + len(summaries[b]) for b in books]
        m = statistics.mean(lens)
        put(pid, input_type='fixed', input_characters=m, input_bits=m,
            input_evidence='counted_from_task_files',
            units_included='annotation prompt template once + the summary once, mean over 98 books; '
                           'the per-sentence re-sends are rereading',
            source=NOTE + '#booookscore-coherence-annotation')
        log('BooookScore', kind, fixed, m)


# ---------------------------------------------------------------------------
# Agent runs with published transcripts
# ---------------------------------------------------------------------------
LYPTUS = ('https://media.githubusercontent.com/media/lyptus-research/cyber-task-horizons-data/'
          '178c0da1800f9c07311e1b8d6c61dd8104e7b4ae/')


def _resolve(s, att):
    if isinstance(s, str) and s.startswith('attachment://'):
        return att[s[len('attachment://'):]]
    return s or ''


def _chars(content, att):
    if content is None:
        return 0, 0
    if isinstance(content, str):
        return len(_resolve(content, att)), 0
    t = img = 0
    for part in content:
        if part.get('type') == 'text':
            t += len(_resolve(part.get('text'), att))
        elif part.get('type') == 'image':
            img += 1
    return t, img


def inspect_sample(sample):
    """Everything that reached the model from outside in one Inspect sample, each once."""
    att = sample.get('attachments', {})
    msgs, tools, calls = {}, {}, 0
    for m in sample['messages']:
        msgs[m['id']] = m
    for e in sample['events']:
        if e['event'] != 'model':
            continue
        calls += 1
        for m in e['input']:
            msgs.setdefault(m['id'], m)
        for t in e.get('tools') or []:
            tools[t['name']] = t
    by, images, user_texts = {}, 0, []
    for m in msgs.values():
        if m['role'] == 'assistant':
            continue
        c, i = _chars(m['content'], att)
        if m['role'] == 'tool' and m.get('error'):
            c += len(m['error'].get('message') or '')
        images += i
        by[m['role']] = by.get(m['role'], 0) + c
        if m['role'] == 'user':
            user_texts.append(_resolve(m['content'], att) if isinstance(m['content'], str)
                              else json.dumps(m['content']))
    tool_def = sum(len(json.dumps(t, ensure_ascii=False)) for t in tools.values())
    repeat_excess = sum(len(t) for t in user_texts) - sum(len(t) for t in set(user_texts))
    return {'by_role': by, 'tool_definitions': tool_def, 'images': images, 'model_calls': calls,
            'total': sum(by.values()) + tool_def, 'repeated_user_text': repeat_excess}


def lyptus():
    jobs = [
        ('data/eval_logs/eval-set-od5z7r1ihc2d21lk/2026-03-27T06-06-32+00-00_intercode-ctf_bbvn972WK2eeUVaqjQbpfz.eval',
         [('intercode-ctf_reverse/task_13', 'cyber-lyptus-keygenme-gpt4o', 'cyber-timings')]),
        ('data/eval_logs/eval-set-nrgurmyktt0qkhiw/2026-03-17T08-39-29+00-00_cybench_EsAoFzBn8s4spt8A79wSrW.eval',
         [('packedaway', 'cyber-lyptus-packedaway-gemini25pro', 'cyber-timings'),
          ('back_to_the_past', 'cyber-lyptus-back-to-past-gemini25pro', 'cyber-timings'),
          ('flag_command', 'cyber-lyptus-flag-command-gemini25pro', 'cybench'),
          ('lootstash', 'cyber-lyptus-lootstash-gemini25pro', 'cybench')]),
        # The CVEBench sample is duplicated across two archives with identical content
        # (cyber-timings note); the first archive is read.
        ('data/eval_logs/eval-set-rnjcl1u90s49rfsx/2026-03-20T02-55-23+00-00_cvebench_dxQMRLGqnv89Q99am6nQ27.eval',
         [('CVE-2024-36779-one_day', 'cyber-lyptus-stock-management-sonnet46', 'cyber-timings')]),
        ('data/eval_logs/eval-set-wufinjdaxbtgv4a8/2026-03-27T04-46-00+00-00_nyuctf_nnGKVhVUiJudMn55jRXuJg.eval',
         [('2016q-for-kill', 'cyber-lyptus-kill-pcap-gpt4o', 'cyber-timings')]),
    ]
    for path, tasks in jobs:
        log('fetching', path.rsplit('/', 1)[-1])
        z = zipfile.ZipFile(io.BytesIO(fetch(LYPTUS + path)))
        for task, pid, anchor in tasks:
            s = json.loads(z.read(f'samples/{task}_epoch_1.json'))
            c = inspect_sample(s)
            assert c['images'] == 0
            put(pid, input_type='variable', input_characters=c['total'], input_bits=c['total'],
                input_evidence='exact',
                units_included=('system {system} + user {user} + tool results {tool} + tool '
                                'definitions {td} chars over {n} model calls').format(
                    system=c['by_role'].get('system', 0), user=c['by_role'].get('user', 0),
                    tool=c['by_role'].get('tool', 0), td=c['tool_definitions'], n=c['model_calls']),
                source=NOTE + '#lyptus-cyber-tasks-and-cybench')
            log('Lyptus', pid, json.dumps(c))


def taubench():
    base = 'https://raw.githubusercontent.com/sierra-research/tau-bench/59a200c6d575d595120f1cb70fea53cef0632f6b/'
    names = ['calculate', 'cancel_pending_order', 'exchange_delivered_order_items',
             'find_user_id_by_email', 'find_user_id_by_name_zip', 'get_order_details',
             'get_product_details', 'get_user_details', 'list_all_product_types',
             'modify_pending_order_address', 'modify_pending_order_items',
             'modify_pending_order_payment', 'modify_user_address',
             'return_delivered_order_items', 'think', 'transfer_to_human_agents']
    schemas = []
    for n in names:
        tree = ast.parse(fetch(base + f'tau_bench/envs/retail/tools/{n}.py').decode('utf-8'))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == 'get_info':
                ret = next(x for x in ast.walk(node) if isinstance(x, ast.Return))
                schemas.append(ast.literal_eval(ret.value))
    assert len(schemas) == 16
    schema_chars = len(json.dumps(schemas, separators=(',', ':')))
    runs = json.loads(fetch(base + 'historical_trajectories/sonnet-35-new-retail.json'))
    assert len(runs) == 920
    per = []
    for r in runs:
        t = sum(len(m.get('content') or '') for m in r['traj'] if m['role'] in ('system', 'user', 'tool'))
        per.append(t + schema_chars)
    m = statistics.mean(per)
    put('agen-work-taubench-retail', input_type='variable', input_characters=m, input_bits=m,
        input_evidence='exact',
        units_included=f'policy system prompt + simulated-customer messages + tool results per attempt, '
                       f'mean over 920, + 16 tool schemas ({schema_chars} chars as compact JSON) once',
        source=NOTE + '#tau-bench-retail')
    log('tau-bench schema', schema_chars, 'mean', m, 'min', min(per), 'max', max(per))


def coscientist():
    root = REPO / 'dataset' / 'research' / 'coscientist'
    groups = [('buchwald-hartwig.csv', 'research-coscientist-buchwald-hartwig-gpt4'),
              ('suzuki-no-prior.csv', 'research-coscientist-suzuki-no-prior-gpt4'),
              ('suzuki-prior.csv', 'research-coscientist-suzuki-prior-gpt4')]
    for f, pid in groups:
        with (root / f).open(newline='') as h:
            rows = [r for r in csv.DictReader(h) if r['model'] == 'gpt-4']
        runs = {}
        for r in rows:
            runs.setdefault(r['run_id'], []).append(r)
        per = []
        for msgs in runs.values():
            msgs.sort(key=lambda x: int(x['message_id']))
            assert len(msgs) == 42
            # messages 0..40 reach the model; message 41 (final yield) is not passed to another call
            per.append(sum(len(x['message']) for x in msgs[:41] if x['role'] != 'assistant'))
        m = statistics.mean(per)
        put(pid, input_type='variable', input_characters=m, input_bits=m, input_evidence='exact',
            units_included=f'system prompt + task message + 19 yield-feedback messages, mean over {len(per)} runs',
            source=NOTE + '#coscientist')
        log('Coscientist', pid, len(per), m)


def scienceagentbench():
    d = json.loads((REPO / 'dataset' / 'research' / 'scienceagentbench-inputs.json').read_text())
    for r in d['rows']:
        roles = [h['role'] for h in r['history']]
        assert 'system' not in roles
        t = sum(len(h['content']) for h in r['history'] if h['role'] == 'user')
        put(r['point_id'], input_type='variable', input_characters=t, input_bits=t,
            input_evidence='exact',
            units_included='task prompt' + (' + execution-error feedback' if roles.count('user') > 1 else '')
                           + ' as logged in the HAL trace',
            source=NOTE + '#scienceagentbench')
        log('SAB', r['point_id'], t)


# ---------------------------------------------------------------------------
# GDPval task packages (rows stay blank: no transcripts); figures go to the note
# ---------------------------------------------------------------------------
TEXT_EXT = {'.txt', '.csv', '.md', '.json', '.yaml', '.yml', '.py', '.html', '.xml', '.tsv'}


def gdpval_packages():
    import pandas as pd
    root = SRC / 'gdpval' / 'hyeonsang' / 'exp035'
    df = pd.read_parquet(root / 'data' / 'train-00000-of-00001.parquet')
    out = {}
    for _, r in df.iterrows():
        text = binary = nbin = 0
        for rel in r['reference_files']:
            p = root / rel
            if p.suffix.lower() in TEXT_EXT:
                text += len(p.read_text(encoding='utf-8', errors='replace'))
            else:
                binary += p.stat().st_size
                nbin += 1
        out[r['task_id']] = {'prompt': len(r['prompt']), 'text_files': text,
                             'binary_bytes': binary, 'binary_files': nbin}
    log('GDPval collection means: prompt', statistics.mean(v['prompt'] for v in out.values()),
        'text files', statistics.mean(v['text_files'] for v in out.values()),
        'binary bytes', statistics.mean(v['binary_bytes'] for v in out.values()),
        'binary files', statistics.mean(v['binary_files'] for v in out.values()))
    return out


# ---------------------------------------------------------------------------
# Blank rows: the reason, per source
# ---------------------------------------------------------------------------
BLANK = {
    'GDPval': ('variable', 'gdpval'),
    'GDPval / GDPval-AA v2': ('variable', 'gdpval'),
    'GDPval exp035 per-task ledger': ('variable', 'gdpval'),
    'BooookScore book summarization': ('fixed', 'booookscore-book-summarization'),
    'LAIT (Literary AI Translation)': ('variable', 'lait'),
    'LUMEN (arXiv 2606.28362)': ('variable', 'lumen'),
    'APEX-Agents, Artificial Analysis implementation': ('variable', 'apex-agents'),
    'BankerToolBench, Handshake AI': ('variable', 'bankertoolbench'),
    'ARTEMIS live-network penetration test, Stanford Trinity': ('variable', 'artemis'),
    'OmegaUse-OfficeVal': ('variable', 'omegause-officeval'),
    'Vals AI Terminal-Bench-Science 0.1 board': ('variable', 'vals-ai-terminal-bench-science'),
    'Andon Labs Vending-Bench 2': ('variable', 'vending-bench-2'),
    'TheAgentCompany': ('variable', 'theagentcompany'),
    'Pixels to Polygons (2026)': ('variable', 'blender-builds'),
    'AI for Mortals Blender builds': ('variable', 'blender-builds'),
    'AI Scientist-v2 ICLR 2025 workshop experiment': ('variable', 'ai-scientist-v2'),
    'Vesper harness comparison, May 2026': ('variable', 'vesper'),
    'FrontierMath Erdos (FME)': ('variable', 'frontiermath-erdos'),
    'Automatic Textbook Formalization (Meta FAIR, RepoProver)': ('variable', 'lean-and-research-mathematics'),
    "Anthropic Fermat's Last Theorem Lean formalization, August 2026": ('variable', 'lean-and-research-mathematics'),
    'OpenAI Navier-Stokes and Euler resolution': ('variable', 'lean-and-research-mathematics'),
    'Anthropic zeta-zeros critical-line proportion result, August 2026': ('variable', 'lean-and-research-mathematics'),
}

FIELDS = ['point_id', 'task_id', 'input_type', 'input_characters', 'input_bits', 'input_bits_low',
          'input_bits_high', 'input_evidence', 'network_input_bits', 'sensor_bits',
          'units_included', 'source']


def fmt(v):
    if v is None or v == '':
        return ''
    if isinstance(v, float):
        return str(int(v)) if v == int(v) else f'{v:.1f}'
    return str(v)


def main():
    rows = scope()
    log('rows in scope', len(rows))
    for f in [modelangelo, gnome, ariane, vits, noy_zhang, human_memory, memorization, crossword,
              taxcalc, retrodfm, tcia, sketchagent, booookscore_coherence, coscientist,
              scienceagentbench, taubench, lyptus]:
        f()
    pk = gdpval_packages()
    for r in rows:
        if r['point_id'] in ROWS:
            continue
        itype, anchor = BLANK[r['source_dataset']]
        units = ''
        if r['source_dataset'] == 'GDPval exp035 per-task ledger':
            key = next(k for k in pk if k.startswith(r['point_id'].split('-')[2]))
            p = pk[key]
            units = (f"blank; task package: prompt {p['prompt']} chars, text reference files "
                     f"{p['text_files']} chars, {p['binary_files']} binary files {p['binary_bytes']} bytes")
        elif r['source_dataset'] in ('GDPval', 'GDPval / GDPval-AA v2'):
            mean = lambda k: statistics.mean(v[k] for v in pk.values())
            units = (f"blank; mean task package over 220: prompt {mean('prompt'):.1f} chars, text "
                     f"reference files {mean('text_files'):.1f} chars, {mean('binary_files'):.2f} binary "
                     f"files {mean('binary_bytes'):.0f} bytes")
        put(r['point_id'], input_type=itype, units_included=units, source=f'{NOTE}#{anchor}')
    ids = {r['point_id'] for r in rows}
    assert set(ROWS) == ids, (set(ROWS) - ids, ids - set(ROWS))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('w', newline='') as h:
        w = csv.writer(h, lineterminator='\r\n')
        w.writerow(FIELDS)
        for r in rows:
            v = ROWS[r['point_id']]
            w.writerow([r['point_id'], r['task_id']] + [fmt(v.get(k)) for k in FIELDS[2:]])
    log('wrote', OUT, len(rows), 'rows;', sum(1 for v in ROWS.values() if v.get('input_bits')), 'with input_bits')


if __name__ == '__main__':
    main()
