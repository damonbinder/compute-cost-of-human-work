#!/usr/bin/env python3
"""Input size, in characters and bits, of the single-prompt text rows of points.csv.

Run from anywhere:

    python3 -B dataset/research/task-input/single_prompt_input.py

Dependencies: numpy, pyarrow, pandas, tiktoken, and Poppler's `pdftotext`.

For every row whose source_dataset is in SOURCES below, it rebuilds the text the
model was sent (system prompt, instructions, few-shot examples, question or
passage) from the retained run records or the public task files, counts its
characters, and writes agent-work/candidates/task-input/single-prompt.csv. Public
files are read in memory at pinned revisions; nothing is saved. Retained run
files are read from agent-work/sources/ (gitignored; their public origins are
in single-prompt.md). It never writes to the dataset CSVs.

Conversion: one bit per character of the text the solver was sent. Chat-format
role markers and special tokens (BOS/EOS, <|im_start|>, provider framing) are not
characters of the text and are not counted. The model's own output, and any
re-presentation of text it has already read, are not counted.
"""
import ast
import base64
import collections
import copy
import csv
import io
import json
from pathlib import Path
import re
import statistics
import subprocess
import urllib.request

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import tiktoken

REPO = Path(__file__).resolve().parents[3]
SOURCES = REPO / 'agent-work' / 'sources'
POINTS = REPO / 'dataset' / 'points.csv'
OUT = REPO / 'agent-work' / 'candidates' / 'task-input' / 'single-prompt.csv'
NOTE = 'research/task-input/single-prompt.md'
BITS_PER_CHAR = 1

IN_SCOPE = {
    'Cost-of-Pass', 'METR Time Horizon 1.1 / SWAA', 'GPT-4 technical report',
    'GPT-4 technical report / MMLU', 'Llama 3.1 evaluation / MMLU',
    'Llama 3.1 evaluation / TriviaQA', 'GPT-4 Passes the Bar Exam',
    'Capabilities of GPT-4 on Medical Challenge Problems',
    'BIG-bench known_unknowns / PaLM', 'SQuAD v1.1',
    'Virology Capabilities Test text-only subset', 'Ayers et al. 2023 patient questions',
    'LRM Token Economy', 'Minerva; MATH',
    'DrEternity GSM8K evaluation; GSM-Identity human study',
    'Max Woolf strawberry letter-count experiment (2025)', 'Natural Plan',
    'Internalize CoT Step by Step',
    # Second batch.
    'Epoch AI original output-length table / GPQA Diamond', '16x Eval: Clean markdown (Medium)',
    'PartialOrderEval / HumanEval', 'EvalPerf / HumanEval+', 'R2BERT / ASAP Prompt 2',
    'Benchmarking Large Language Models for News Summarization',
    'Lai et al. 2022 post-editing study / XSum', 'PEET BEA19', 'PEET CoNLL14',
    'ChatGPT or Grammarly; PEET CoNLL14', 'DivEMT', 'WMT newstest2017 / Microsoft Human Parity Data',
    'WMT2024 Chat Translation; DivEMT', 'Better Call GPT', 'RULER passkey retrieval (2024)',
    'Dubey et al.2024; Kamradt needle-in-a-haystack', 'Speak, Memory (2023)',
    'DeepSeek-Prover-V2; MiniF2F', 'Competitive Programming with Large Reasoning Models / Codeforces',
}
DERIVED = REPO / 'agent-work' / 'derived'

UA = {'User-Agent': 'python-urllib'}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=180).read()


def mean(xs):
    xs = list(xs)
    assert xs, 'empty average'
    return statistics.fmean(xs)


# --------------------------------------------------------------------------
# Cost-of-Pass: the logged prompts themselves.
COP_TASK = {
    'answer-a-short-social-context-question': 'BBQ',
    'solve-a-grade-school-arithmetic-word-problem': 'GSM8K',
    'add-two-integers-below-100': 'TwoDigitAddition',
}
COP_DIR = {
    'claude-3-5-sonnet-20240620': 'claude-3-5-sonnet-20240620',
    'gpt-4o-2024-05-13': 'gpt-4o-2024-05-13',
    'gpt-4o-mini-2024-07-18': 'gpt-4o-mini-2024-07-18',
    'o1-2024-12-17': 'o1-2024-12-17',
    'o1-mini-2024-09-12': 'o1-mini-2024-09-12',
    'o3-mini-2025-01-31': 'o3-mini-2025-01-31',
    'deepseek-r1': 'together_ai/deepseek-ai/DeepSeek-R1',
    'llama-3.3-70b-instruct': 'together_ai/meta-llama/Llama-3.3-70B-Instruct-Turbo',
    'llama-3.1-405b-instruct': 'together_ai/meta-llama/Meta-Llama-3.1-405B-Instruct-Turbo',
    'llama-3.1-8b-instruct': 'together_ai/meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo',
}


def cost_of_pass(row, log):
    task = COP_TASK[row['task_id']]
    path = SOURCES / 'cost-of-pass' / 'runs' / task / COP_DIR[row['model_id']] / 'full_records' / 'dataset.parquet'
    d = pd.read_parquet(path)
    assert len(d) == 1024 and d['completed'].all()
    assert all(len(p) == 1 for p in d['prompts']), 'expected one prompt per record'
    chars = [len(p[0]) for p in d['prompts']]
    c = mean(chars)
    log.append((row['point_id'], f'{task}: {len(d)} logged prompts, mean {c:.4f} characters, '
                f'mean native prompt tokens {d["num_prompt_tokens"].mean():.4f}, '
                f'{c / d["num_prompt_tokens"].mean():.3f} characters per native prompt token'))
    return dict(chars=c, evidence='exact', items=len(d),
                src=f'{NOTE}#cost-of-pass; https://huggingface.co/datasets/CostOfPass/benchmark/tree/main/{task}')


# --------------------------------------------------------------------------
# Natural Plan: the released five-shot prompt string of every record.
NATPLAN = ('https://raw.githubusercontent.com/google-deepmind/natural-plan/'
           'ca76db336072ff8931db43bc1ca8d381038cf073/data/calendar_scheduling.json')


def natural_plan(row, log):
    data = json.loads(fetch(NATPLAN))
    assert len(data) == 1000
    chars = [len(r['prompt_5shot']) for r in data.values()]
    for r in data.values():
        assert r['prompt_5shot'].count('TASK: ') == 6
    c = mean(chars)
    log.append((row['point_id'], f'1000 prompt_5shot strings, mean {c:.3f}, min {min(chars)}, max {max(chars)}'))
    return dict(chars=c, evidence='counted_from_task_files', items=1000, src=f'{NOTE}#natural-plan; {NATPLAN}')


# --------------------------------------------------------------------------
# SQuAD v1.1 dev: question plus its paragraph; BERT receives nothing else but
# special positions and padding.
SQUAD = 'https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json'
_squad = None


def squad(row, log):
    global _squad
    if _squad is None:
        d = json.loads(fetch(SQUAD))
        chars, qs, cs = [], [], []
        for art in d['data']:
            for para in art['paragraphs']:
                for qa in para['qas']:
                    chars.append(len(qa['question']) + len(para['context']))
                    qs.append(len(qa['question']))
                    cs.append(len(para['context']))
        assert len(chars) == 10570
        _squad = (mean(chars), mean(qs), mean(cs))
        log.append(('squad', f'10570 dev questions: question {_squad[1]:.3f} + paragraph {_squad[2]:.3f} '
                    f'= {_squad[0]:.3f} characters'))
    return dict(chars=_squad[0], evidence='counted_from_task_files', items=10570, src=f'{NOTE}#squad; {SQUAD}')


# --------------------------------------------------------------------------
# Internalize CoT: GPT-2 reads ' {digits} ' then the EOS separator.
ICOT = 'https://raw.githubusercontent.com/da03/Internalize_CoT_Step_by_Step/c2e3891d8d577beeaff03fa3b076d1e4db96cfe8'
ICOT_DIGITS = {'multiply-two-4-digit-integers': 4, 'multiply-two-5-digit-integers': 5,
               'multiply-two-7-digit-integers': 7, 'multiply-two-9-digit-integers': 9,
               'multiply-two-11-digit-integers': 11}


def implicit_cot(row, log):
    n = ICOT_DIGITS[row['task_id']]
    url = f'{ICOT}/data/{n}_by_{n}_mult/test_bigbench.txt'
    lines = [l.strip().split('||') for l in fetch(url).decode().splitlines()
             if l.strip() and len(l.strip().split('||')) == 2]
    assert len(lines) == 1000
    # src/data.py: sent = ' {} {} '.format(src, eos) + ...; generation reads up to the EOS.
    chars = [len(' {} '.format(src)) for src, _ in lines]
    c = mean(chars)
    assert c == 4 * n + 3, (n, c)
    log.append((row['point_id'], f'{n}x{n}: 1000 test inputs, {c:.0f} characters each (plus one EOS token)'))
    return dict(chars=c, evidence='counted_from_task_files', items=1000, src=f'{NOTE}#internalize-cot; {url}')


# --------------------------------------------------------------------------
# Minerva: Listing 2's four-shot prompt + 'Problem:\n{problem}\n\nSolution:\n'.
def minerva(row, log, cache={}):
    if not cache:
        s = SOURCES / 'minerva'
        text = (s / 'paper.txt').read_text()
        part = text[text.index('1 Problem:\n2 Find the domain'):text.index('Listing 2: 4-shot')]
        lines, n = [], 1
        for line in part.splitlines():
            m = re.match(r'^(\d+)(?: (.*))?$', line)
            if m and int(m[1]) == n:
                lines.append(m[2] or '')
                n += 1
        assert n == 52
        prefix = '\n'.join(lines) + '\n\nProblem:\n'
        math = []
        for f in sorted(s.glob('math-test-*.parquet')):
            math += pq.read_table(f).to_pylist()
        assert len(math) == 5000
        prompts = [prefix + x['problem'] + '\n\nSolution:\n' for x in math]
        full = mean(len(p) for p in prompts)
        # Left truncation to 1,024 input tokens (paper, section 2.3), applied with the
        # digit-split cl100k proxy the minerva note uses; PaLM's tokenizer is unreleased.
        definition = json.loads((s / 'tokenizer-definitions.json').read_text())['cl100k_base']
        ranks = {base64.b64decode(x.split()[0]): int(x.split()[1])
                 for x in (s / 'cl100k_base.tiktoken').read_bytes().splitlines()}
        enc = tiktoken.Encoding(name='cl100k_digits',
                                pat_str=definition['pattern'].replace(r'\p{N}{1,3}', r'\p{N}').replace(r'\p{N}+', r'\p{N}'),
                                mergeable_ranks=ranks, special_tokens={})
        clipped, ncap = [], 0
        for p in prompts:
            ids = enc.encode(p, disallowed_special=())
            if len(ids) > 1024:
                ncap += 1
                clipped.append(len(enc.decode(ids[-1024:])))
            else:
                clipped.append(len(p))
        cache.update(full=full, clipped=mean(clipped), ncap=ncap, prefix=len(prefix),
                     question=mean(len(x['problem']) for x in math))
        log.append(('minerva', f'5000 MATH test prompts: four-shot prefix {len(prefix)} characters, problems '
                    f'{cache["question"]:.3f}, full prompt {full:.3f}; {ncap} exceed 1024 proxy tokens, '
                    f'proxy-truncated mean {cache["clipped"]:.3f}'))
    return dict(chars=cache['full'], evidence='counted_from_task_files', items=5000,
                src=f'{NOTE}#minerva; https://arxiv.org/abs/2206.14858v2; '
                    f'https://huggingface.co/datasets/EleutherAI/hendrycks_math')


# --------------------------------------------------------------------------
# Qwen2.5-Math GSM8K: evaluator system prompt + question as the user message.
def qwen_gsm8k(row, log):
    s = SOURCES / 'qwen-gsm8k'
    tree = ast.parse((s / 'eval_instruct.py').read_text())
    system = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', '') == 'SYSTEM_PROMPT' for t in node.targets):
            system = ast.literal_eval(node.value)
    assert system and system.startswith('You are a helpful math tutor.')
    qs = [json.loads(l)['question'] for l in (s / 'gsm8k-original-test.jsonl').read_text().splitlines() if l.strip()]
    assert len(qs) == 1319
    q = mean(len(x) for x in qs)
    c = len(system) + q
    log.append((row['point_id'], f'system prompt {len(system)} + 1319 questions mean {q:.4f} = {c:.4f} characters'))
    return dict(chars=c, evidence='counted_from_task_files', items=1319,
                src=f'{NOTE}#qwen-gsm8k; https://github.com/DrEternity/gsm8k-post-training/blob/'
                    f'bf15b2dbbd2f493b65c855e41180082f7acfa353/scripts/eval_instruct.py; '
                    f'https://github.com/openai/grade-school-math/blob/master/grade_school_math/data/test.jsonl')


# --------------------------------------------------------------------------
# LRM Token Economy: 'Please answer the following question: {q}\nAnswer:'.
LRM_TASK = {'answer-1-1-gpt-5-high': 'one_plus_one', 'answer-1-1-o3-mini-high': 'one_plus_one',
            'solve-a-four-person-bridge-question-gpt-5-high': 'bridge_torch_easy_10m',
            'solve-a-four-person-bridge-question-o3-mini-high': 'bridge_torch_easy_10m'}


def lrm(row, log):
    s = SOURCES / 'lrm-token-economy'
    tasks = {p['prompt_id']: p['prompt'] for p in json.loads((s / 'tasks.json').read_text())['prompts']}
    script = (s / 'query-script-aug23.py').read_text()
    assert 'prompt_text = f"Please answer the following question: {prompt}\\n"' in script
    assert 'prompt_text += "Answer:"' in script
    text = f'Please answer the following question: {tasks[LRM_TASK[row["task_id"]]]}\n' + 'Answer:'
    log.append((row['point_id'], f'{LRM_TASK[row["task_id"]]}: {len(text)} characters'))
    return dict(chars=len(text), evidence='counted_from_task_files', items=1,
                src=f'{NOTE}#lrm-token-economy; https://github.com/cpldcpu/LRMTokenEconomy/tree/'
                    f'11c9a66fb6c8745f765a176c3e2651e235c759b9')


# --------------------------------------------------------------------------
# Strawberry: one user message; no system prompt from the notebook.
STRAW_EXTRA_TEXT = {'kimi-k2-instruct', 'gpt-oss-120b', 'gpt-oss-20b'}


def strawberry(row, log):
    nb = json.loads((SOURCES / 'strawberry' / 'letter-count.ipynb').read_text())
    src = '\n'.join(''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code')
    m = re.search(r'query = """\n(How many times does the letter r appear in strawberry)\n"""\.strip\(\)', src)
    assert m
    q = m[1]
    assert '"role": "user"' in src
    if row['model_id'] in STRAW_EXTRA_TEXT:
        # Native prompt counts (gpt-oss about 78, Kimi about 28 tokens) show that the
        # serving stack added text the notebook did not send; that text is not recorded.
        return dict(low=len(q), evidence='bounded', items=1,
                    src=f'{NOTE}#strawberry; https://github.com/minimaxir/llm-blueberry/blob/'
                        f'9038b39cdb58772e3be0a1327e1314c902a47620/llm_count_letters.ipynb')
    return dict(chars=len(q), evidence='counted_from_task_files', items=1,
                src=f'{NOTE}#strawberry; https://github.com/minimaxir/llm-blueberry/blob/'
                    f'9038b39cdb58772e3be0a1327e1314c902a47620/llm_count_letters.ipynb')


# --------------------------------------------------------------------------
# BIG-bench known_unknowns, five shots, through BIG-bench's own JsonTask code path
# (default_format_fn, make_nshot_dataset, random_seed=42), replicated here.
BB = 'https://raw.githubusercontent.com/google/BIG-bench/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench'


def bigbench(row, log):
    task = json.loads(fetch(f'{BB}/benchmark_tasks/known_unknowns/task.json'))
    assert task.get('append_choices_to_input') is True
    assert 'task_prefix' not in task and 'example_input_prefix' not in task and 'few_shot_example_separator' not in task
    in_pre, out_pre, ch_pre, sep = '\nQ: ', '\nA: ', '\n  choice: ', '\n'
    seen, examples = set(), []
    for x in task['examples']:
        k = json.dumps(x)
        if k not in seen:
            seen.add(k)
            examples.append(x)
    assert len(examples) == 46
    ds = []
    for sample in copy.deepcopy(examples):
        rng = np.random.RandomState(seed=42)
        choices = sample['target_scores']
        perm = rng.permutation(sorted(list(choices.keys())))
        sample['input'] = sample['input'] + ch_pre + ch_pre.join(perm)
        mx = max(choices.values())
        sample['target'] = [[k for k, v in choices.items() if v == mx][0]]
        sample['choice'] = list(choices.keys())
        sample['input'] = in_pre + sample['input'] + out_pre
        ds.append(sample)
    # make_nshot_dataset(ds, 5, random_seed=42, separator='\n', max_examples=46)
    rng = np.random.RandomState(seed=42)
    samples = copy.deepcopy(ds)
    query = rng.choice(samples, 46, replace=False)
    prompts = []
    for sample in query:
        valid = [x for x in samples if x != sample]
        shots = list(rng.choice(valid, 5, replace=False))
        context = sep.join([e['input'] + rng.choice(e['target']) for e in shots])
        prompts.append(context + sep + sample['input'])
    seed42 = mean(len(p) for p in prompts)
    # Expected length under uniform choice of the five shots, for comparison.
    demo = [len(x['input']) + len(x['target'][0]) for x in ds]
    uniform = mean(5 * (sum(demo) - demo[i]) / 45 + 5 + len(x['input']) for i, x in enumerate(ds))
    question = mean(len(x['input']) for x in examples)
    log.append((row['point_id'], f'46 questions; seed-42 five-shot prompts mean {seed42:.4f} characters; '
                f'uniform-shot expectation {uniform:.4f}; question text alone {question:.4f}'))
    return dict(chars=seed42, evidence='counted_from_task_files', items=46,
                src=f'{NOTE}#big-bench-known-unknowns; {BB}/benchmark_tasks/known_unknowns/task.json; {BB}/api/json_task.py')


# --------------------------------------------------------------------------
# USMLE Step 1 sample exam (June 2022 booklet, the one Nori et al. cite), with
# the chat template of Nori et al. Appendix C.
USMLE = ('https://web.archive.org/web/20230516103113id_/'
         'https://www.usmle.org/sites/default/files/2021-10/Step_1_Sample_Items.pdf')


def norm(t):
    return re.sub(r'\s+', ' ', t).strip()


def usmle(row, log):
    data = fetch(USMLE)
    # -layout keeps each answer option on the line with its letter; the default
    # reading order detaches option texts from their questions.
    text = subprocess.run(['pdftotext', '-layout', 'fd://0', '-'], input=data, capture_output=True,
                          check=True).stdout.decode()
    assert 'This booklet was updated June 2022.' in text
    text = text[text.index('BLOCK 1, ITEMS 1-40'):]
    text = text[:text.index('ANSWER FORM')]
    text = text.replace('\f', '\n')
    text = re.sub(r'(?m)^\s*USMLE STEP 1 SAMPLE TEST QUESTIONS\s*$', '', text)
    text = re.sub(r'(?m)^\s*BLOCK \d+, ITEMS [^\n]*', '', text)
    pages = re.findall(r'(?m)^\s*\d+\s*$', text)
    assert [int(p) for p in pages] == list(range(8, 52)), pages  # page numbers 8-51 only
    text = re.sub(r'(?m)^\s*\d+\s*$', '', text)
    ms = list(re.finditer(r'(?m)^\s*(\d+)\.\s+', text))
    assert [int(m[1]) for m in ms] == list(range(1, 120)), [m[1] for m in ms]
    qs = [norm(text[m.end():ms[i + 1].start() if i + 1 < len(ms) else len(text)]) for i, m in enumerate(ms)]
    system = 'You are a helpful assistant that answers multiple choice questions about medical knowledge.'
    prefill = '**Answer:**('
    chars = [len(system) + len('**Question:** ' + q) + len(prefill) for q in qs]
    c = mean(chars)
    log.append((row['point_id'], f'119 June-2022 Step 1 items: question+choices mean {mean(len(q) for q in qs):.4f}; '
                f'with system message, "**Question:** " and the "**Answer:**(" prefill {c:.4f} characters'))
    return dict(chars=c, evidence='counted_from_task_files', items=119,
                src=f'{NOTE}#usmle; https://arxiv.org/abs/2303.13375; {USMLE}')


# --------------------------------------------------------------------------
# MMLU (GPT-4 base, Llama 3.1 405B Instruct): prompt format undocumented, so the
# question and its four options alone, as a lower bound.
MMLU = ('https://huggingface.co/datasets/cais/mmlu/resolve/c30699e8356da336a370243923dbaf21066bb9fe/'
        'all/test-00000-of-00001.parquet')
_mmlu = None


def mmlu(row, log):
    global _mmlu
    if _mmlu is None:
        t = pq.read_table(io.BytesIO(fetch(MMLU))).to_pylist()
        assert len(t) == 14042
        per = [(r['subject'], len(r['question']) + sum(len(c) for c in r['choices'])) for r in t]
        assert all(len(r['choices']) == 4 for r in t)
        by = collections.defaultdict(list)
        for s, c in per:
            by[s].append(c)
        assert len(by) == 57
        _mmlu = {'question': mean(c for _, c in per), 'macro': mean(mean(v) for v in by.values())}
        log.append(('mmlu', f'14042 test questions, question+options: question-weighted {_mmlu["question"]:.4f}, '
                    f'subject-macro {_mmlu["macro"]:.4f} characters'))
    if row['point_id'] == 'lang-mmlu-parity-expert':
        return dict(low=_mmlu['macro'], evidence='bounded', items=14042,
                    src=f'{NOTE}#mmlu; https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/eval_details.md; '
                        f'https://huggingface.co/datasets/cais/mmlu')
    return dict(low=_mmlu['question'], evidence='bounded', items=14042,
                src=f'{NOTE}#mmlu; https://arxiv.org/abs/2303.08774; https://huggingface.co/datasets/cais/mmlu')


# --------------------------------------------------------------------------
# TriviaQA-Wiki validation: question text alone (five-shot wrapper undocumented).
TRIVIA = ('https://huggingface.co/datasets/mandarjoshi/trivia_qa/resolve/0f7faf33a3908546c6fd5b73a660e0f8ff173c2f/'
          'rc.wikipedia.nocontext/validation-00000-of-00001.parquet')


def trivia(row, log):
    t = pq.read_table(io.BytesIO(fetch(TRIVIA)), columns=['question', 'question_id']).to_pylist()
    assert len(t) == 7993 == len({r['question_id'] for r in t})
    q = mean(len(r['question'].strip()) for r in t)
    log.append((row['point_id'], f'7993 validation questions, mean {q:.4f} characters'))
    return dict(low=q, evidence='bounded', items=7993,
                src=f'{NOTE}#triviaqa; https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/eval_details.md; '
                    f'https://huggingface.co/datasets/mandarjoshi/trivia_qa/tree/0f7faf33a3908546c6fd5b73a660e0f8ff173c2f/rc.wikipedia.nocontext')


# ==========================================================================
# Second batch.

# Epoch GPQA rows from the output-length table: same 198 questions and the same
# gist template as the historical GPQA rows of epoch-qa.csv; reuse that figure.
def epoch_gpqa(row, log, cache={}):
    if not cache:
        p = REPO / 'agent-work' / 'candidates' / 'task-input' / 'epoch-qa.csv'
        with p.open(newline='') as f:
            hist = [r for r in csv.DictReader(f) if r['task_id'] == 'gpqa-diamond-question'
                    and r['input_evidence'] == 'counted_from_task_files']
        vals = {r['input_bits'] for r in hist}
        assert hist and len(vals) == 1, vals
        cache['v'] = float(vals.pop())
        cache['n'] = len(hist)
        log.append(('epoch-gpqa', f'{len(hist)} historical GPQA rows in epoch-qa.csv all carry {cache["v"]:.4f}'))
    return dict(chars=cache['v'], evidence='counted_from_task_files', items=198,
                src=f'{NOTE}#epoch-gpqa; research/task-input/epoch-qa.md; '
                    f'https://gist.github.com/tadamcz/a61515465e34a3c66f3a78673502bc3f')


# 16x Eval: the export keeps the full prompt each run sent.
SIXTEEN = ('https://raw.githubusercontent.com/paradite/eval-data/b1244027edc2d745bc88f14f81e5683a7b31a438/'
           'model-eval-results/latest/evals-Clean_markdown__Medium_-2025-07-24.json')


def sixteen_x(row, log):
    d = json.loads(fetch(SIXTEEN))
    run = re.search(r'run ([0-9a-f-]{36})', row['source_record'])[1]
    e = next(x for x in d['evals'] if x['id'] == run)
    c = len(e['fullPrompt'])
    log.append((row['point_id'], f'run {run}: fullPrompt {c} characters (task prompt {len(e["prompt"])} + three files); '
                f'native prompt tokens {e["usage"]["promptTokens"]}'))
    return dict(chars=c, evidence='exact', items=1, src=f'{NOTE}#16x-eval; {SIXTEEN}')


# HumanEval functions: EvalPerf (GPT-4o) and PartialOrderEval (Qwen2.5-Coder).
HE_TASK = {'code-function-duplicate-filter-gpt4o': 26, 'code-function-prime-factor-gpt4o': 59,
           'code-function-parentheses-gpt4o': 119, 'code-function-parentheses-qwen25coder7b': 119}


def _py_constants(path):
    out = {}
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign):
            try:
                v = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError):
                continue
            for t in node.targets:
                if isinstance(t, ast.Name):
                    out[t.id] = v
    return out


def humaneval(row, log):
    import gzip
    s = SOURCES / 'humaneval-functions'
    he = {r['task_id']: r for r in map(json.loads, gzip.open(s / 'HumanEvalPlus-v0.1.10.jsonl.gz', 'rt'))}
    i = HE_TASK[row['point_id']]
    prompt = he[f'HumanEval/{i}']['prompt']
    if row['model_id'].startswith('qwen'):
        pc = _py_constants(s / 'partialorder-2-evaluation-code-generation-generations-generate_python.py')
        gen = {r['name']: r for r in json.loads((s / 'qwen-null-generations.json').read_text())}
        assert gen[f'humaneval_{i}']['prompt'] == prompt
        text = pc['SYSTEM_MESSAGE'] + pc['PROMPT_FORMAT'].format(prompt)
        src = (f'{NOTE}#humaneval; https://github.com/nuprl/partialordereval/tree/b11c1837cc33846355a02d38dc07a62202f7a780; '
               f'https://huggingface.co/datasets/nuprl-staging/partialordereval-generations/tree/eeb3b01269d0ca09c9bdafa3921520a8aaf8328a')
    else:
        system = 'You are a helpful assistant good at coding.'
        prefix = 'Please provide a self-contained Python script that solves the following problem in a markdown code block:'
        assert system in (s / 'historical-evalplus-gen-util-openai_request.py').read_text()
        assert prefix in (s / 'historical-evalplus-codegen.py').read_text()
        assert 'message = self.instruction_prefix + f"\\n```python\\n{prompt.strip()}\\n```"' in \
            (s / 'historical-evalplus-provider-openai.py').read_text()
        text = system + prefix + f'\n```python\n{prompt.strip()}\n```'
        src = (f'{NOTE}#humaneval; https://github.com/evalplus/evalplus/tree/886a88f43988e3ff3546b2361e67f938e1add769')
    log.append((row['point_id'], f'HumanEval/{i}: {len(text)} characters'))
    return dict(chars=len(text), evidence='counted_from_task_files', items=1, src=src)


# text-davinci-002 newsletter summaries: 'Article: {a}\nSummarize the article in 25 words.\nSummary:'.
def davinci_news(row, log):
    rows = json.loads((SOURCES / 'freelance-news-summaries' / 'pairwise_evaluation_results.json').read_text())
    arts = {}
    for r in rows:
        assert arts.setdefault(r['article_id'], r['article_text']) == r['article_text']
    assert len(arts) == 76
    chars = [len(f'Article: {a}\nSummarize the article in 25 words.\nSummary:') for a in arts.values()]
    c = mean(chars)
    log.append((row['point_id'], f'76 articles, prompt mean {c:.4f} characters'))
    return dict(chars=c, evidence='counted_from_task_files', items=76,
                src=f'{NOTE}#news-summaries; https://arxiv.org/abs/2301.13848; '
                    f'https://github.com/Tiiiger/benchmark_llm_summarization/tree/4e87890ed070c7db3dd5c1125adb5bde0ccd2eb1')


# PEGASUS-XSum in Lai et al.: the article text alone, 120 task_id=1 articles.
LAI = ('https://raw.githubusercontent.com/vivlai/post-editing-effectiveness-summarization/'
       'e4e147ed9203f3bee90211a425cb044157a32ecf/summaries_and_ratings.p')


def pegasus_xsum(row, log):
    import sys
    import types
    sys.path.insert(0, str(REPO / 'dataset' / 'research' / 'news-summarization'))
    import read_pickle_data as rpd  # symbolic pickletools reader; never unpickles
    data = fetch(LAI)
    rpd.Path = lambda _p: types.SimpleNamespace(read_bytes=lambda: data)
    recs = [r for r in rpd.records('summaries_and_ratings.p') if r['task_id'] == 1]
    assert len(recs) == 720
    docs = {}
    for r in recs:
        assert docs.setdefault(r['text_id'], r['document']) == r['document']
    assert len(docs) == 120
    c = mean(len(d) for d in docs.values())
    log.append((row['point_id'], f'120 XSum articles, mean {c:.4f} characters'))
    return dict(chars=c, evidence='counted_from_task_files', items=120,
                src=f'{NOTE}#pegasus-xsum; https://github.com/vivlai/post-editing-effectiveness-summarization/tree/'
                    f'e4e147ed9203f3bee90211a425cb044157a32ecf')


# GECToR on PEET: the learner sentence alone (the $START token is not text).
def gec_peet(row, log):
    prefix = {'writing-gec-peet-conll14': ('C14', 1219), 'writing-gec-peet-bea19': ('B19', 4209)}[row['point_id']]
    with (SOURCES / 'gec-peet' / 'timing-records.csv').open(newline='') as f:
        sel = [r for r in csv.DictReader(f) if r['ID'].startswith(prefix[0] + '_') and r['ID'].endswith('_S')
               and r['use250'] == '1' and 3 <= len(r['SRC'].split()) <= 50]
    assert len(sel) == prefix[1], (prefix, len(sel))
    c = mean(len(r['SRC']) for r in sel)
    log.append((row['point_id'], f'{len(sel)} timed source sentences, mean {c:.4f} characters'))
    return dict(chars=c, evidence='counted_from_task_files', items=len(sel),
                src=f'{NOTE}#gec-on-peet; https://github.com/ankitvad/PEET_Scorer/tree/7d2330909212f0bdc0d29b2a1ccc4d120a6d7a21')


# ChatGPT GEC (Wu et al.): instruction + the sentence; ChatGPT's own system prompt
# and the message layout are undocumented, so this is a lower bound.
def chatgpt_gec(row, log):
    inp = json.loads((REPO / 'dataset' / 'research' / 'chatgpt-gec' / 'inputs.json').read_text())
    with (SOURCES / 'gec-peet' / 'timing-records.csv').open(newline='') as f:
        src = next(r['SRC'] for r in csv.DictReader(f) if r['ID'] == 'C14_17_S')
    assert src == inp['source_sentence']
    low = len(inp['instruction']) + len(src)
    log.append((row['point_id'], f'instruction {len(inp["instruction"])} + sentence {len(src)} = {low} characters (low)'))
    return dict(low=low, evidence='bounded', items=1, src=f'{NOTE}#chatgpt-gec; https://arxiv.org/abs/2303.13648')


# DivEMT mBART-50: the English source sentence (language tag and EOS are tokens).
DIVEMT = ('https://huggingface.co/datasets/GroNLP/divemt/resolve/refs%2Fconvert%2Fparquet/'
          'main/train/0000.parquet')
_divemt = {}


def divemt(row, log):
    lang = row['point_id'].rsplit('-', 1)[1]
    if not _divemt:
        t = pq.read_table(io.BytesIO(fetch(DIVEMT)), columns=['item_id', 'lang_id', 'task_type', 'src_text']).to_pylist()
        excl = set(json.loads((SOURCES / 'divemt' / 'calculation-summary.json').read_text())['excluded_items'])
        assert len(excl) == 17
        for r in t:
            if r['task_type'] == 'ht' and r['item_id'] not in excl:
                _divemt.setdefault(r['lang_id'], {})[r['item_id']] = r['src_text']
    items = _divemt[lang]
    assert len(items) == 413, (lang, len(items))
    with (SOURCES / 'divemt' / 'paired-calculations.csv').open(newline='') as f:
        paired = {r['item_id'] for r in csv.DictReader(f) if r['lang'] == lang}
    assert paired == set(items)
    c = mean(len(s) for s in items.values())
    log.append((row['point_id'], f'{lang}: 413 English sources, mean {c:.4f} characters'))
    return dict(chars=c, evidence='counted_from_task_files', items=413,
                src=f'{NOTE}#divemt; https://huggingface.co/datasets/GroNLP/divemt')


# Microsoft Combo-6: the originally Chinese source sentence, read once.
def ms_combo6(row, log):
    d = json.loads((DERIVED / 'microsoft-translation' / 'calculations.json').read_text())
    rows = d['rows']
    assert len(rows) == 1000
    c = mean(len(r['source']) for r in rows)
    log.append((row['point_id'], f'1000 originally Chinese sentences, mean {c:.4f} characters'))
    return dict(chars=c, evidence='counted_from_task_files', items=1000,
                src=f'{NOTE}#microsoft-combo-6; https://github.com/MicrosoftTranslator/Translator-HumanParityData/tree/'
                    f'52e67aefc6a703d589cbe468f4935ac350d264fa')


# NLLB-3.3B WMT2024 chat: the English source turn, sentence-level, no context.
def nllb_chat(row, log):
    d = json.loads((DERIVED / 'nllb' / 'calculations.json').read_text())
    sel = d['selected']
    assert len(sel) == 389
    c = mean(len(r['source']) for r in sel)
    log.append((row['point_id'], f'389 English chat turns, mean {c:.4f} characters'))
    return dict(chars=c, evidence='counted_from_task_files', items=389,
                src=f'{NOTE}#nllb-chat; https://github.com/WMT-Chat-task/chat-task-2024-results/tree/'
                    f'394632f24291d1edcad035636b922c3e3d4dfb01')


# RULER passkey: the reconstructed prompts, with Llama-3.1 header tokens removed.
LLAMA_MARKUP = re.compile(r'<\|begin_of_text\|>|<\|start_header_id\|>\w+<\|end_header_id\|>\n\n|<\|eot_id\|>')


def ruler(row, log):
    d = json.loads((DERIVED / 'ruler' / 'calculations.json').read_text())
    p = next(x for x in d['points'] if x['point_id'] == row['point_id'])
    ex = p['reconstructed_example']['input']
    key0, ans0 = p['rows'][0]['key'], p['rows'][0]['answer']
    assert ex.count(key0) == 3 and ex.count(ans0) == 1
    text = LLAMA_MARKUP.sub('', ex)
    assert '<|' not in text
    base = len(text) - 3 * len(key0) - len(ans0)
    chars = [base + 3 * len(r['key']) + len(r['answer']) for r in p['rows']]
    assert len(chars) == 500 and {r['noise_repetitions'] for r in p['rows']} == {p['rows'][0]['noise_repetitions']}
    c = mean(chars)
    log.append((row['point_id'], f'500 reconstructed prompts, {p["rows"][0]["noise_repetitions"]} filler passages, '
                f'mean {c:.3f} characters'))
    return dict(chars=c, evidence='counted_from_task_files', items=500,
                src=f'{NOTE}#ruler; research/ruler/ruler.md; '
                    f'https://github.com/NVIDIA/RULER/blob/dbc6a83c2f60d034dfaab8e7af42dde1a5d2e3dc/scripts/data/synthetic/niah.py')


# Speak, Memory name cloze: the released two-example prompt around each passage.
GPT4BOOKS = 'https://raw.githubusercontent.com/bamman-group/gpt4-books/ef7b1a6c2c0810527a21024a01138ff7f323f11f'


def name_cloze(row, log):
    script = fetch(f'{GPT4BOOKS}/scripts/openai_predict_name_cloze.py').decode()
    fn = next(x for x in ast.parse(script).body if isinstance(x, ast.FunctionDef) and x.name == 'predict')
    template = ast.literal_eval(fn.body[0].value.left)
    assert '"role": "user", "content": text' in script and '"role": "system"' not in script
    files = json.loads((REPO / 'dataset' / 'research' / 'book-memory' / 'selected-files.json').read_text())
    assert len(files) == 91
    chars = []
    for path in files:
        for line in fetch(f'{GPT4BOOKS}/{path}').decode().splitlines():
            parts = line.split('\t')
            assert len(parts) == 4
            chars.append(len(template % parts[3]))
    assert len(chars) == 9057
    c = mean(chars)
    log.append((row['point_id'], f'9057 passages in 91 books; template {len(template % "")} characters; '
                f'prompt mean {c:.4f}'))
    return dict(chars=c, evidence='counted_from_task_files', items=9057,
                src=f'{NOTE}#name-cloze; https://github.com/bamman-group/gpt4-books/tree/ef7b1a6c2c0810527a21024a01138ff7f323f11f')


# DeepSeek-Prover-V2: README CoT prompt around each MiniF2F test statement.
def prover(row, log):
    import zipfile
    s = SOURCES / 'deepseek-prover-v2'
    original = [json.loads(x) for x in (s / 'minif2f-v15.jsonl').read_text().splitlines()]
    original = [x for x in original if x['split'] == 'test']
    assert len(original) == 244
    z = zipfile.ZipFile(s / 'minif2f-solutions.zip')
    proofs = {Path(n).stem: z.read(n).decode() for n in z.namelist() if n.startswith('test/') and n.endswith('.lean')}
    assert len(proofs) == 217
    prompt = re.search(r'prompt = """\n(.*?)\n"""\.strip\(\)', (s / 'README.md').read_text(), re.S)[1]
    chars, kinds = [], collections.Counter()
    for q in original:
        if q['name'] in proofs:
            txt = proofs[q['name']]
            m = re.search(r':=\s*by\b', txt)
            stmt = txt[:m.end()] + '\n  sorry'
            kinds['v2'] += 1
        else:
            stmt = q['header'] + q['informal_prefix'] + q['formal_statement'] + '  sorry'
            kinds['v15'] += 1
        chars.append(len(prompt.format(stmt.strip())))
    c = mean(chars)
    log.append((row['point_id'], f'244 test statements ({kinds["v2"]} from V2 proofs, {kinds["v15"]} from V1.5 data); '
                f'prompt template {len(prompt.format(""))} characters; mean {c:.4f}'))
    return dict(chars=c, evidence='counted_from_task_files', items=244,
                src=f'{NOTE}#deepseek-prover-v2; https://github.com/deepseek-ai/DeepSeek-Prover-V2/tree/'
                    f'e598a57ea3284997d4a2a168a069fdd5064afbc8; https://github.com/deepseek-ai/DeepSeek-Prover-V1.5')


# --------------------------------------------------------------------------
# Rows that cannot be established: the evaluated question texts are not public.
def blank(anchor):
    def f(row, log):
        return dict(evidence='', items='', src=f'{NOTE}#{anchor}')
    return f


DISPATCH = {
    'Cost-of-Pass': cost_of_pass,
    'Natural Plan': natural_plan,
    'SQuAD v1.1': squad,
    'Internalize CoT Step by Step': implicit_cot,
    'Minerva; MATH': minerva,
    'DrEternity GSM8K evaluation; GSM-Identity human study': qwen_gsm8k,
    'LRM Token Economy': lrm,
    'Max Woolf strawberry letter-count experiment (2025)': strawberry,
    'BIG-bench known_unknowns / PaLM': bigbench,
    'Capabilities of GPT-4 on Medical Challenge Problems': usmle,
    'GPT-4 technical report / MMLU': mmlu,
    'Llama 3.1 evaluation / MMLU': mmlu,
    'Llama 3.1 evaluation / TriviaQA': trivia,
    'METR Time Horizon 1.1 / SWAA': blank('swaa'),
    'GPT-4 technical report': blank('gre-verbal'),
    'GPT-4 Passes the Bar Exam': blank('mbe'),
    'Virology Capabilities Test text-only subset': blank('vct'),
    'Ayers et al. 2023 patient questions': blank('patient-questions'),
    'Epoch AI original output-length table / GPQA Diamond': epoch_gpqa,
    '16x Eval: Clean markdown (Medium)': sixteen_x,
    'PartialOrderEval / HumanEval': humaneval,
    'EvalPerf / HumanEval+': humaneval,
    'R2BERT / ASAP Prompt 2': blank('asap-essay'),
    'Benchmarking Large Language Models for News Summarization': davinci_news,
    'Lai et al. 2022 post-editing study / XSum': pegasus_xsum,
    'PEET BEA19': gec_peet,
    'PEET CoNLL14': gec_peet,
    'ChatGPT or Grammarly; PEET CoNLL14': chatgpt_gec,
    'DivEMT': divemt,
    'WMT newstest2017 / Microsoft Human Parity Data': ms_combo6,
    'WMT2024 Chat Translation; DivEMT': nllb_chat,
    'Better Call GPT': blank('contract-review'),
    'RULER passkey retrieval (2024)': ruler,
    'Dubey et al.2024; Kamradt needle-in-a-haystack': blank('needle-in-a-haystack'),
    'Speak, Memory (2023)': name_cloze,
    'DeepSeek-Prover-V2; MiniF2F': prover,
    'Competitive Programming with Large Reasoning Models / Codeforces': blank('codeforces'),
}


def fmt(x):
    if x == '' or x is None:
        return ''
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return repr(x) if isinstance(x, float) else str(x)


def main():
    with POINTS.open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['source_dataset'] in IN_SCOPE]
    assert len(rows) == 151, len(rows)
    log, out = [], []
    for row in rows:
        r = DISPATCH[row['source_dataset']](row, log)
        chars = r.get('chars', '')
        out.append({
            'point_id': row['point_id'], 'task_id': row['task_id'], 'input_type': 'fixed',
            'input_characters': fmt(chars),
            'input_bits': fmt(chars * BITS_PER_CHAR if chars != '' else ''),
            'input_bits_low': fmt(r['low'] * BITS_PER_CHAR if 'low' in r else ''),
            'input_bits_high': '',
            'input_evidence': r['evidence'], 'items_included': fmt(r['items']), 'source': r['src'],
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator='\r\n')
        w.writeheader()
        w.writerows(out)
    for k, v in log:
        print(f'{k}: {v}')
    print(f'wrote {len(out)} rows to {OUT}')


if __name__ == '__main__':
    main()
