#!/usr/bin/env python3
"""Input size, in bits, of the games rows of points.csv (all but ARC-AGI-3).

Standard library only. Run from anywhere:

    python3 -B dataset/research/task-input/games_input.py

Writes agent-work/candidates/task-input/games.csv. Reads, from disk, points.csv
and three retained source files (agent-work/sources/searchless-chess/puzzles.csv,
agent-work/sources/stockfish13/local-observations.jsonl.gz and
agent-work/sources/portal-astra/session-scan.json). Reads, over the network and
in memory only, nothing is saved:
  - the GPT-3.5 Instruct games log, chess_gpt_eval at 9c704987, logs/games.csv;
  - the 14 BALROG Crafter submissions' 140 episode CSVs and JSONs, balrog-ai/experiments
    at 32574bb7.
The derivation of every figure is in research/task-input/games.md.

Conventions (COLUMNS.md, `input_bits`): text is 1 bit per character of the
exact text sent; images are pixels x channels x 8; a binary feature plane is one
bit per board point; each thing counts once; self-generated input (search
positions, the model's own moves and outputs fed back) does not count.
"""
import csv
import gzip
import io
import json
import re
import statistics
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
POINTS = REPO / 'dataset' / 'points.csv'
OUT = REPO / 'agent-work' / 'candidates' / 'task-input' / 'games.csv'
ARC3 = REPO / 'agent-work' / 'candidates' / 'task-input' / 'arc-agi-3.csv'
SRC = REPO / 'agent-work' / 'sources'
NOTE = 'research/task-input/games.md'
UA = 'Mozilla/5.0 (compatible; research-archive)'


def fetch(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # retry, then fail loudly
            if k == tries - 1:
                raise RuntimeError(f'fetch failed: {url}: {e}')
            time.sleep(2 * (k + 1))


def log(*a):
    print(*a, file=sys.stderr, flush=True)


rows = {}  # point_id -> dict of output fields


def put(pid, **kw):
    rows[pid] = kw


# ---------------------------------------------------------------------------
# 1. DQN Atari, one minute of play (Mnih et al. 2015, Nature, Methods)
#    https://deepmind-media.storage.googleapis.com/dqn/DQNNaturePaper.pdf
DQN_FRAME_HZ = 60            # emulator frames per second (Methods)
DQN_SKIP = 4                 # agent acts on every 4th frame (Methods, frame skipping)
DQN_SIDE = 84                # preprocessed frame 84 x 84, luminance (Methods, preprocessing)
DQN_BITS = 8                 # luminance channel, 8 bits before float conversion
ATARI_W, ATARI_H = 160, 210  # "210 x 160 pixel images with a 128-colour palette" (Methods)
ATARI_PALETTE_BITS = 7       # log2(128)
SECONDS = 60
dqn_decisions = SECONDS * DQN_FRAME_HZ // DQN_SKIP                      # 900
dqn_network = dqn_decisions * DQN_SIDE * DQN_SIDE * DQN_BITS             # one new frame per decision
dqn_sensor = SECONDS * DQN_FRAME_HZ * ATARI_W * ATARI_H * ATARI_PALETTE_BITS
for pid in ['dqn_pong_minute', 'dqn_breakout_minute']:
    put(pid, input_type='fixed', input_bits=dqn_network, input_evidence='stated_format',
        network_input_bits=dqn_network, sensor_bits=dqn_sensor,
        units_included='900 new 84x84 8-bit luminance frames (one per decision; the 4-frame stack adds one new frame per step); sensor: 3600 emulator frames 210x160 at 7-bit palette',
        anchor='#dqn-atari')

# ---------------------------------------------------------------------------
# 2. AlphaGo Zero, one move (Silver et al. 2017, Methods, Neural network architecture)
AGZ_PLANES, GO_POINTS = 17, 19 * 19   # 19x19x17 binary feature planes
agz = AGZ_PLANES * GO_POINTS          # 6,137
for pid in ['game-go-alphagozero-1600', 'game-go-alphagozero-40block-policy',
            'game-go-alphagozero-40block-1600']:
    put(pid, input_type='fixed', input_bits=agz, input_evidence='stated_format',
        network_input_bits=agz,
        units_included='root position as 17 binary 19x19 planes (8 history steps x 2 colours + side to move); search positions excluded as self-generated',
        anchor='#alphago-zero')

# ---------------------------------------------------------------------------
# 3. AlphaZero chess, one 60-second decision (Silver et al. 2017 arXiv:1712.01815, Table S1)
#    119 planes of 8x8: 8 history steps x (12 piece + 2 repetition) = 112 binary,
#    plus colour (1, binary), P1/P2 castling (4, binary), total move count (1, integer),
#    no-progress count (1, integer). Integer bit depth not published -> bounded.
SQ = 64
az_binary = (8 * 14 + 1 + 4) * SQ                     # 117 binary planes = 7,488
NO_PROGRESS_MIN_BITS = 7                              # 0..100 plies needs 7 bits
az_low = az_binary + 2 * SQ * NO_PROGRESS_MIN_BITS    # both integer planes at >= 7 bits
az_high = az_binary + 2 * SQ * 32                     # both at 32-bit integers
put('game-chess-alphazero', input_type='fixed', input_bits_low=az_low, input_bits_high=az_high,
    input_evidence='bounded',
    units_included='root position as 119 8x8 planes: 117 binary, 2 integer-valued (move count, no-progress count) whose bit depth is not published; search positions excluded',
    anchor='#alphazero')

# ---------------------------------------------------------------------------
# 4. Maia-1500, one single-node decision. lc0 classic 112-plane input
#    (lc0 v0.26.0 src/neural/encoder.cc): 8 x 13 binary history planes, 4 castling,
#    1 side-to-move, 1 rule-50 plane filled with the integer ply count, 1 zero plane,
#    1 all-ones plane. Rule-50 count 0..100 -> 7 bits per square.
maia = (8 * 13 + 4 + 1 + 1 + 1) * SQ + SQ * 7          # 111 binary planes + rule-50 plane
put('game-chess-move-maia', input_type='fixed', input_bits=maia, input_evidence='stated_format',
    network_input_bits=maia,
    units_included='position as lc0 112-plane input: 111 binary 8x8 planes plus the rule-50 plane at 7 bits per square',
    anchor='#maia-1500')

# ---------------------------------------------------------------------------
# 5. PIGEON, one GeoGuessr guess: four 336x336 RGB views (models/super_guessr.py at 561f7edf,
#    reshape to (num_samples*4, 3, 336, 336); CLIP ViT-L/14-336 processor).
pigeon = 4 * 336 * 336 * 3 * 8
put('perc-geoguessr-pigeon', input_type='fixed', input_bits=pigeon, input_evidence='stated_format',
    network_input_bits=pigeon,
    units_included='four 336x336x3 8-bit views after CLIP resize and crop; the browser screenshots before preprocessing are not sized by the source',
    anchor='#pigeon')

# ---------------------------------------------------------------------------
# 6. Searchless Chess 270M, one complete Lichess puzzle.
#    Each solver decision gives the network the position as a fixed 77-character FEN
#    encoding (side 1 + board 64 + castling 4 + en passant 2 + halfmove 3 + fullmove 3),
#    scored against every legal action; the FEN counts once per decision.
#    Decisions per attempt: solver moves of each puzzle, stopping at the first wrong one,
#    with the per-decision accuracy 0.979859 calibrated in research/searchless-chess/searchless-chess.md#compute.
FEN_ENC = 1 + 64 + 4 + 2 + 3 + 3
P_CORRECT = 0.979859
puz = list(csv.DictReader((SRC / 'searchless-chess' / 'puzzles.csv').open(newline='')))
solver_moves = [len(r['Moves'].split()) // 2 for r in puz]
exp_dec = statistics.fmean(sum(P_CORRECT ** k for k in range(n)) for n in solver_moves)
full_dec = statistics.fmean(solver_moves)
std_fen = statistics.fmean(len(r['FEN']) for r in puz)
sl_chars = FEN_ENC * exp_dec
put('game-searchless270m-lichess-puzzle', input_type='variable', input_characters=sl_chars,
    input_bits=sl_chars, input_evidence='counted_from_task_files', network_input_bits=sl_chars,
    units_included=f'one 77-character FEN encoding per solver decision, {exp_dec:.4f} expected decisions per attempt; legal-action tokens and search none',
    anchor='#searchless-chess-270m', extra={'puzzles': len(puz), 'mean_solver_moves': full_dec,
                                           'expected_decisions': exp_dec, 'mean_standard_fen_chars': std_fen})

# ---------------------------------------------------------------------------
# 7. Stockfish 13, one complete puzzle attempt at 2,500 or 32,000 nodes per decision.
#    Counted from the commands actually sent (retained native log). Per attempt:
#    'ucinewgame', 'isready', the first 'position fen ... moves ...' command in full,
#    then for each later decision only the opponent's reply appended to it (the solver's
#    own previous move, also appended, is self-generated), and each 'go nodes N'.
#    Every command ends in a newline. The once-per-process 'uci'/'setoption' setup is
#    shared by 1,000 attempts and excluded (see note).
sf = {2500: [], 32000: []}
sf_full_resend = {2500: [], 32000: []}
sf_fen = []
with gzip.open(SRC / 'stockfish13' / 'local-observations.jsonl.gz', 'rt') as f:
    for line in f:
        d = json.loads(line)
        if d['type'] != 'puzzle':
            continue
        budget = d['node_budget_per_decision']
        chars = len('ucinewgame\n') + len('isready\n')
        resend = chars
        prev = None
        for dec in d['decisions']:
            cmd = dec['instrumented']['position_command']
            assert cmd == dec['baseline']['position_command']
            go = dec['instrumented']['go_command']
            if prev is None:
                chars += len(cmd) + 1
            else:
                tail = cmd[len(prev):].split()
                assert cmd.startswith(prev) and len(tail) == 2, (prev[-40:], cmd[-40:])
                chars += 1 + len(tail[1]) + 1        # ' <opponent reply>' and the newline
            resend += len(cmd) + 1 + len(go) + 1
            chars += len(go) + 1
            prev = cmd
            sf_fen.append(len(dec['fen']))
        sf[budget].append(chars)
        sf_full_resend[budget].append(resend)
for budget, pid in [(2500, 'game-stockfish13-puzzle-nodes2500'), (32000, 'game-stockfish13-puzzle-nodes32000')]:
    assert len(sf[budget]) == 1000
    c = statistics.fmean(sf[budget])
    put(pid, input_type='variable', input_characters=c, input_bits=c, input_evidence='exact',
        units_included='UCI text sent to the engine per attempt: full game history once, each opponent reply once, go commands; NNUE evaluations of search positions excluded',
        anchor='#stockfish-13', extra={'mean_chars': c, 'mean_chars_if_full_command_resent_counted': statistics.fmean(sf_full_resend[budget]),
                                      'mean_decision_fen_chars': statistics.fmean(sf_fen)})

# ---------------------------------------------------------------------------
# 8. GPT-3.5 Turbo Instruct, one post-opening move (window pre-move ply 15..75, 180 clean games).
#    Prompt = the logged PGN prefix up to the move, exactly as research/gpt35-chess/workload_review.py
#    rebuilds it. Retries resend the same prompt and count once.
GPT_URL = ('https://raw.githubusercontent.com/adamkarvonen/chess_gpt_eval/'
           '9c704987b2b45c363a22a2fedb6bbee8fd31c441/logs/games.csv')
MODEL = 'gpt-3.5-turbo-instruct'
log('fetching GPT-3.5 games log')
gtext = fetch(GPT_URL).decode('utf-8')
win_prompt, win_external = [], []
n_games = 0
for r in csv.DictReader(io.StringIO(gtext, newline='')):
    if MODEL not in (r['player_one'], r['player_two']):
        continue
    white = r['player_one'] == MODEL
    text = r['transcript']
    first = re.search(r'(?m)^1\.', text)
    # clean-format check without a chess library: each numbered line must start at
    # white's turn with the right move number (plies counted from SAN tokens)
    ply, clean = 0, True
    for ln in text.splitlines():
        m = re.match(r'^(\d+)\.\s*(.*)$', ln)
        if not m:
            continue
        if ply % 2 != 0 or int(m[1]) != ply // 2 + 1:
            clean = False
        ply += sum(1 for p in m[2].split() if p not in ('1-0', '0-1', '1/2-1/2', '*'))
    if not clean:
        continue
    n_games += 1
    header_len = len(text[:first.start()].removesuffix('\n'))
    ply = 0
    calls = []
    own_chars = 0  # characters of the model's own SAN (with leading space) in the prefix
    for m in re.finditer(r'\S+', text[first.start():]):
        raw = m.group()
        if re.fullmatch(r'\d+\.', raw) or raw in ('1-0', '0-1', '1/2-1/2', '*'):
            continue
        model_turn = (ply % 2 == 0) == white
        if model_turn:
            prefix = text[:first.start() + m.start()].rstrip(' ')
            calls.append((ply, len(prefix), own_chars))
            own_chars += 1 + len(raw)
        ply += 1
    for p, L, own in calls:
        if 15 <= p <= 75:
            win_prompt.append(L)
            win_external.append(L - own)
assert n_games == 180 and len(win_prompt) == 4823, (n_games, len(win_prompt))
g_chars = statistics.fmean(win_prompt)
put('game-chess-move-gpt35', input_type='fixed', input_characters=g_chars, input_bits=g_chars,
    input_evidence='exact',
    units_included='the full completion prompt for the move (PGN header and move list so far), counted once; retries resend it and are not recounted',
    anchor='#gpt-35-turbo-instruct',
    extra={'games': n_games, 'window_moves': len(win_prompt), 'mean_prompt_chars': g_chars,
           'mean_prompt_chars_without_models_own_prior_moves': statistics.fmean(win_external)})

# ---------------------------------------------------------------------------
# 9. BALROG Crafter, one episode. Partial transcripts: the episode CSVs log, per step,
#    the long-term context (the 'You see ... You face ...' text, with any invalid-action
#    notice prepended) of the observation returned after that step. Not logged: the
#    short-term context (status and inventory) sent with every call, and the reset
#    observation. Both are bounded from the format in balrog/environments/crafter/env.py
#    (BALROG b7afe79). Fixed harness text is counted once per episode.
EXP = 'https://raw.githubusercontent.com/balrog-ai/experiments/32574bb7d41256e2726899586ca1468a91cfc49f/submissions/'
INSTR_NEW = 1732   # get_instruction_prompt() at and after 4dfee35 (2025-07-18), retained file
INSTR_OLD = 1733   # before 4dfee35: 'Collect Sampling' in place of 'Collect Sapling'
NAIVE_SUFFIX = ('You always have to output one of the above actions at a time and no other text. '
                'You always have to output an action until the episode terminates.')
COT_SUFFIX = ('First, think about the best course of action.\n'
              'Then, you must choose exactly one of the listed actions and output it strictly in the following format:\n\n'
              '<|ACTION|>YOUR_CHOSEN_ACTION<|END|>\n\n'
              'Replace YOUR_CHOSEN_ACTION with the chosen action.')
# message scaffolding, each identical string counted once per episode
SCAFFOLD = len('Current Observation:') + 1 + 1 + 2 + len('Observation:') + 1
IMG_NOTE = 1 + len('Image observation provided.')
VITALS = ['health', 'food', 'drink', 'energy']
ITEMS = ['sapling', 'wood', 'stone', 'coal', 'iron', 'diamond', 'wood_pickaxe', 'stone_pickaxe',
         'iron_pickaxe', 'wood_sword', 'stone_sword', 'iron_sword']
status = 'Your status:\n' + '\n'.join(f'- {v}: 9/9' for v in VITALS)
ST_MIN = len(status) + 2 + min(len('You have nothing in your inventory.'),
                               len('Your inventory:\n') + min(len(f'- {i}: 1') for i in ITEMS))
ST_MAX = len(status) + 2 + len('Your inventory:\n' + '\n'.join(f'- {i}: 9' for i in ITEMS))
CRAFTER_OBJECTS = ['water', 'grass', 'stone', 'path', 'sand', 'tree', 'lava', 'coal', 'iron',
                   'diamond', 'table', 'furnace', 'cow', 'zombie', 'skeleton', 'arrow', 'plant']
LT_MAX = len('You see:\n' + '\n'.join(f'- {o} 7 steps to your north-west' for o in CRAFTER_OBJECTS)
             + '\n\n' + 'You face furnace at your front.')
IMG_BITS = 256 * 256 * 3 * 8      # envs.crafter_kwargs.size [256, 256], one image per call
BALROG = [
    ('game-balrog-crafter-gemini25pro', 'LLM/20250425_naive_Gemini-2.5-Pro-Exp-03-25', INSTR_OLD),
    ('game-balrog-crafter-grok4', 'LLM/20250713_naive_grok-4', INSTR_NEW),
    ('game-balrog-crafter-gemini25flash', 'LLM/20250719-naive_gemini-2.5-flash', INSTR_NEW),
    ('game-balrog-crafter-gpt5minimal', 'LLM/20250808_naive_gpt-5-minimal', INSTR_NEW),
    ('game-balrog-crafter-gemini3pro', 'LLM/20260203_naive_gemini-3-pro', INSTR_NEW),
    ('game-balrog-crafter-gemini3flash', 'LLM/20260213_naive_gemini-3-flash', INSTR_NEW),
    ('game-balrog-crafter-gemini31pro', 'LLM/20260221_naive_gemini-3.1-pro', INSTR_NEW),
    ('game-balrog-crafter-claudeopus45', 'LLM/20260224_naive_claude-opus-4.5', INSTR_NEW),
    ('game-balrog-crafter-claudeopus45thinking', 'LLM/20260224_naive_claude-opus-4.5-thinking', INSTR_NEW),
    ('game-balrog-crafter-gemini31prothinking', 'LLM/20260225_naive_gemini-3.1-pro-thinking', INSTR_NEW),
    ('game-balrog-crafter-vlm-claude35sonnet', 'VLM/20241103_Claude-3.5-Sonnet', INSTR_OLD),
    ('game-balrog-crafter-vlm-gemini25pro', 'VLM/20250425_naive_Gemini-2.5-Pro-Exp-03-25', INSTR_OLD),
    # game-balrog-crafter-deepseekr1 (LLM/20240410_robust_cot_DeepSeek-R1): the submission
    # publishes the episode JSONs but no episode CSVs, so no observation text; left blank.
    ('game-balrog-crafter-rekaflash3', 'LLM/20250313_robust_cot_Reka-Flash-3', INSTR_OLD),
]
balrog_detail = {}
for pid, run, instr in BALROG:
    lows, highs, logged, steps_all = [], [], [], []
    run_agent = json.loads(fetch(f'{EXP}{run}/summary.json'))['agent']   # used where an episode file has no agent block
    for e in range(10):
        base = f'{EXP}{run}/crafter/default/default_run_{e:02d}'
        meta = json.loads(fetch(base + '.json'))
        body = fetch(base + '.csv').decode('utf-8')
        recs = list(csv.reader(io.StringIO(body, newline=''), escapechar='˘'))
        # Released harness: the logged observation is the one returned AFTER the step's
        # action. The pre-release harness behind the 2024-11-03 VLM run logs columns in
        # another order and its code is not public, so which observation a row holds is
        # unknown there: the bounds then take the last row as unsent (low) and sent (high).
        header = recs[0]
        assert sorted(header) == sorted(['Step', 'Action', 'Reasoning', 'Observation', 'Reward', 'Done']), header
        released = header == ['Step', 'Action', 'Reasoning', 'Observation', 'Reward', 'Done']
        oi = header.index('Observation')
        recs = recs[1:]
        n = meta['num_steps']
        assert len(recs) == n, (pid, e, len(recs), n)
        ag = meta.get('agent', run_agent)
        agent = ag['type']
        suffix = COT_SUFFIX if agent == 'robust_cot' else NAIVE_SUFFIX
        assert agent in ('naive', 'robust_cot'), agent
        images = ag.get('max_image_history', 0) > 0
        fixed = instr + SCAFFOLD + 2 + len(suffix) + (IMG_NOTE if images else 0)
        sent_lt = sum(len(r[oi]) for r in recs[:-1])   # the last observation is never sent
        last_lt = 0 if released else len(recs[-1][oi])
        img = n * IMG_BITS if images else 0
        lows.append(fixed + sent_lt + n * ST_MIN + img)
        highs.append(fixed + sent_lt + last_lt + LT_MAX + n * ST_MAX + img)
        logged.append(sent_lt)
        steps_all.append(n)
    log(pid, 'done')
    put(pid, input_type='variable', input_bits_low=statistics.fmean(lows),
        input_bits_high=statistics.fmean(highs), input_evidence='bounded',
        units_included=('instruction prompt and harness text once; every observation sent, long-term text counted from the episode CSVs, '
                        'status/inventory text and the reset observation bounded from the format'
                        + ('; one 256x256x3 8-bit frame per call' if images else '')),
        anchor='#balrog-crafter',
        extra={'mean_steps': statistics.fmean(steps_all), 'mean_logged_text_sent': statistics.fmean(logged),
               'images': images})

# ---------------------------------------------------------------------------
# 10. GPT-6 Astra Portal run. From the sanitized session export (cozyblaze/portal-agent at
#     31311b8f, evidence/session.sanitized.jsonl), as scanned in research/portal-astra.md:
#     user messages 184 characters, tool-result text 581,837 characters; 3,262 screenshots,
#     2,571 at 1280x720 and 691 reduced to 640x360. The export omits host prompts, tool
#     definitions and 19,535 records, so the text is a lower bound.
scan = json.loads((SRC / 'portal-astra' / 'session-scan.json').read_text())
p_text = scan['characters']['message_user'] + scan['characters']['tool_result_text']
n_full = scan['images_by_resolution_request']['full_res']
n_small = scan['images_by_resolution_request']['default_360p']
assert n_full + n_small == scan['images_total'] == 3262
img_sent = n_full * 1280 * 720 * 24 + n_small * 640 * 360 * 24
img_sensor = (n_full + n_small) * 1280 * 720 * 24
put('game-portal-gpt6astra', input_type='variable', input_bits_low=p_text + img_sent,
    input_evidence='bounded', network_input_bits=img_sent, sensor_bits=img_sensor,
    units_included='lower bound: exported user messages and tool-result text, plus 3,262 screenshots as sent; host prompt, tool definitions and omitted records not counted; network and sensor columns are images only',
    anchor='#portal', extra={'text_chars': p_text})

# ---------------------------------------------------------------------------
# 11. Rows left blank, with input_type only (reasons in the note).
BLANK = {
    'game-gt-fuchs2020-minute': ('fixed', '#gran-turismo'),
    'game-gt-sophy-minute': ('fixed', '#gran-turismo'),
    'game-gt-sophy-maggiore-july2021-lap': ('fixed', '#gran-turismo'),
    'game-sc2-alphastar-minute': ('variable', '#alphastar'),
    'game-negotiation-fair2017-likelihood': ('variable', '#fair-negotiation'),
    'game-negotiation-fair2017-rl-rollouts': ('variable', '#fair-negotiation'),
    'game-pokemon-crystal-gemini3pro-red': ('variable', '#pokemon-crystal'),
    'game-factorio-gpt6astra': ('variable', '#factorio'),
    'game-balrog-crafter-deepseekr1': ('variable', '#balrog-crafter'),
}
for pid, (t, a) in BLANK.items():
    put(pid, input_type=t, anchor=a)

# ---------------------------------------------------------------------------
pts = list(csv.DictReader(POINTS.open(newline='')))
arc3 = {r['point_id'] for r in csv.DictReader(ARC3.open(newline=''))}
scope = [r for r in pts if r['task_category'] == 'games' and r['point_id'] not in arc3]
for r in scope:
    pid = r['point_id']
    if pid in rows:
        continue
    if pid.startswith('game-chess-move-arena-'):
        put(pid, input_type='fixed', anchor='#kaggle-game-arena')
    elif pid.startswith('game-textquests-'):
        put(pid, input_type='variable', anchor='#textquests')
    elif pid.startswith('game-ksp-'):
        put(pid, input_type='variable', anchor='#kerbal-space-program')
assert {r['point_id'] for r in scope} == set(rows), set(rows) ^ {r['point_id'] for r in scope}

ROW_NOTE = {}
for r in scope:
    src = r['compute_source'].split(';')
    ROW_NOTE[r['point_id']] = '; '.join(s.strip() for s in src if s.strip().startswith('research/')
                                       and 'attention-correction' not in s)


def fmt(x):
    if x is None or x == '':
        return ''
    if isinstance(x, float) and not x.is_integer():
        return repr(round(x, 3))
    return str(int(x))


cols = ['point_id', 'task_id', 'input_type', 'input_characters', 'input_bits', 'input_bits_low',
        'input_bits_high', 'input_evidence', 'network_input_bits', 'sensor_bits', 'units_included', 'source']
OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(cols)
    for r in scope:
        d = rows[r['point_id']]
        src = NOTE + d['anchor'] + ('; ' + ROW_NOTE[r['point_id']] if ROW_NOTE[r['point_id']] else '')
        w.writerow([r['point_id'], r['task_id'], d.get('input_type', ''), fmt(d.get('input_characters')),
                    fmt(d.get('input_bits')), fmt(d.get('input_bits_low')), fmt(d.get('input_bits_high')),
                    d.get('input_evidence', ''), fmt(d.get('network_input_bits')), fmt(d.get('sensor_bits')),
                    d.get('units_included', ''), src])

summary = {pid: {k: v for k, v in d.items() if k not in ('units_included',)} for pid, d in rows.items()}
summary['_constants'] = {'ST_MIN': ST_MIN, 'ST_MAX': ST_MAX, 'LT_MAX': LT_MAX, 'SCAFFOLD': SCAFFOLD,
                         'NAIVE_SUFFIX': len(NAIVE_SUFFIX), 'COT_SUFFIX': len(COT_SUFFIX)}
print(json.dumps(summary, indent=1, default=str))
log(f'wrote {OUT} with {len(scope)} rows')
